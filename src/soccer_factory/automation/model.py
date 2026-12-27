"""Regularised, point-in-time soccer probabilities and walk-forward diagnostics."""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import date, datetime, time

from .calibration import Calibration, Observation, historical_observations
from .source import SAST, Fixture, normalise_team

MODEL_VERSION = "soccer-dc-v1.0"
MODEL_STATUS = "not_proven_optimal"
HALF_LIFE_DAYS = 120.0
PRIOR_GAMES = 4.0
MIN_LEAGUE = 30
MIN_VENUE = 3
MAX_GOALS = 12
MARKETS = ("1x2", "double_chance", "over25", "btts")
THRESHOLDS = {"1x2": 0.55, "double_chance": 0.72, "over25": 0.62, "btts": 0.62}
MIN_EDGE = 0.05


@dataclass(frozen=True)
class Forecast:
    probabilities: dict[str, dict[str, float]]
    baseline: dict[str, dict[str, float]]
    expected_home: float
    expected_away: float
    rho: float
    league_games: int
    home_venue_games: int
    away_venue_games: int
    home_total_games: int
    away_total_games: int
    raw_probabilities: dict[str, dict[str, float]] | None = None
    calibration: Calibration | None = None


@dataclass(frozen=True)
class Pick:
    market: str
    selection: str
    probability: float
    baseline: float
    edge: float
    reasons: list[str]
    raw_probability: float | None = None
    calibration: dict | None = None


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _weight(day: date, reference: date) -> float:
    age = (reference - day).days
    return 0.5 ** (max(age, 0) / HALF_LIFE_DAYS)


def prior_results(fixtures: Iterable[Fixture], reference: date, as_of_day: date | None = None) -> list[Fixture]:
    # No same-day results are used, even when a kickoff time is printed. The
    # current source may have updated a score after a target's decision time.
    cutoff = min(reference, as_of_day) if as_of_day else reference
    return sorted((fixture for fixture in fixtures if fixture.status == "finished" and fixture.score is not None and fixture.day < cutoff), key=lambda fixture: fixture.day)


def _team(fixture: Fixture, side: str) -> str:
    return normalise_team(fixture.home if side == "home" else fixture.away)


def _fit(rows: list[Fixture], reference: date) -> tuple[float, float, dict[str, float], dict[str, float]]:
    teams = {team for row in rows for team in (_team(row, "home"), _team(row, "away"))}
    if not rows:
        return 1.25, 1.10, {}, {}
    weights = [_weight(row.day, reference) for row in rows]
    total_weight = sum(weights)
    rate = sum(weight * (row.score[0] + row.score[1]) / 2 for row, weight in zip(rows, weights)) / total_weight
    rate = max(rate, 0.2)
    attack = {team: 1.0 for team in teams}
    defence = {team: 1.0 for team in teams}
    home_factor = 1.10
    prior_goals = PRIOR_GAMES * rate
    for _ in range(20):
        scale = math.sqrt(home_factor)
        scored = {team: 0.0 for team in teams}
        conceded = {team: 0.0 for team in teams}
        expected_scored = {team: 0.0 for team in teams}
        expected_conceded = {team: 0.0 for team in teams}
        home_goals = away_goals = home_expected = away_expected = total_goals = total_expected = 0.0
        for row, weight in zip(rows, weights):
            assert row.score is not None
            home, away = _team(row, "home"), _team(row, "away")
            home_lam = rate * attack[home] * defence[away] * scale
            away_lam = rate * attack[away] * defence[home] / scale
            scored[home] += weight * row.score[0]
            scored[away] += weight * row.score[1]
            conceded[home] += weight * row.score[1]
            conceded[away] += weight * row.score[0]
            expected_scored[home] += weight * home_lam
            expected_scored[away] += weight * away_lam
            expected_conceded[home] += weight * away_lam
            expected_conceded[away] += weight * home_lam
            home_goals += weight * row.score[0]
            away_goals += weight * row.score[1]
            home_expected += weight * home_lam / scale
            away_expected += weight * away_lam * scale
            total_goals += weight * (row.score[0] + row.score[1])
            total_expected += weight * (home_lam + away_lam)
        for team in teams:
            if attack[team] and defence[team]:
                attack_exposure = expected_scored[team] / attack[team]
                defence_exposure = expected_conceded[team] / defence[team]
                attack_target = (scored[team] + prior_goals) / (attack_exposure + prior_goals)
                defence_target = (conceded[team] + prior_goals) / (defence_exposure + prior_goals)
                attack[team] = _clamp(math.sqrt(attack[team] * attack_target), 0.50, 2.00)
                defence[team] = _clamp(math.sqrt(defence[team] * defence_target), 0.50, 2.00)
        mean_attack = sum(attack.values()) / len(attack)
        mean_defence = sum(defence.values()) / len(defence)
        attack = {team: value / mean_attack for team, value in attack.items()}
        defence = {team: value / mean_defence for team, value in defence.items()}
        if total_expected:
            rate *= math.sqrt(total_goals / total_expected)
        if home_expected and away_expected:
            ratio = (home_goals / home_expected) / (away_goals / away_expected)
            home_factor = _clamp(math.sqrt(home_factor * ratio), 1.0, 1.35)
    return rate, home_factor, attack, defence


def _venue(rows: list[Fixture], team: str, side: str, reference: date, attack: dict[str, float], defence: dict[str, float], rate: float, factor: float) -> tuple[float, int]:
    selected = [row for row in rows if _team(row, side) == team]
    if not selected:
        return 1.0, 0
    actual = expected = 0.0
    for row in selected:
        assert row.score is not None
        opponent = _team(row, "away" if side == "home" else "home")
        weight = _weight(row.day, reference)
        scale = math.sqrt(factor) if side == "home" else 1 / math.sqrt(factor)
        actual += weight * row.score[0 if side == "home" else 1]
        expected += weight * rate * attack.get(team, 1.0) * defence.get(opponent, 1.0) * scale
    # Six pseudo-games prevent a small venue sample from overpowering the fit.
    adjustment = (actual + 6 * rate) / (expected + 6 * rate) if expected else 1.0
    return _clamp(adjustment, 0.75, 1.25), len(selected)


def _poisson(rate: float, goals: int) -> float:
    return math.exp(-rate) * rate ** goals / math.factorial(goals)


def _tau(home: int, away: int, home_rate: float, away_rate: float, rho: float) -> float:
    if home == 0 and away == 0:
        return 1 - home_rate * away_rate * rho
    if home == 0 and away == 1:
        return 1 + home_rate * rho
    if home == 1 and away == 0:
        return 1 + away_rate * rho
    if home == 1 and away == 1:
        return 1 - rho
    return 1.0


def _matrix(home: float, away: float, rho: float) -> list[list[float]]:
    matrix = [[_poisson(home, h) * _poisson(away, a) * _tau(h, a, home, away, rho) for a in range(MAX_GOALS + 1)] for h in range(MAX_GOALS + 1)]
    total = sum(map(sum, matrix))
    if total <= 0:
        raise ValueError("score matrix has no probability mass")
    return [[max(value, 0.0) / total for value in row] for row in matrix]


def _rho(rows: list[Fixture], reference: date, rate: float, factor: float, attack: dict[str, float], defence: dict[str, float]) -> float:
    if len(rows) < 60:
        return 0.0
    best, likelihood = 0.0, float("-inf")
    scale = math.sqrt(factor)
    for index in range(-6, 7):
        candidate = index / 50
        value = 0.0
        for row in rows:
            assert row.score is not None
            home, away = _team(row, "home"), _team(row, "away")
            home_rate = rate * attack.get(home, 1.0) * defence.get(away, 1.0) * scale
            away_rate = rate * attack.get(away, 1.0) * defence.get(home, 1.0) / scale
            tau = _tau(*row.score, home_rate, away_rate, candidate)
            if tau <= 0:
                value = float("-inf")
                break
            value += _weight(row.day, reference) * math.log(tau)
        value -= 12 * candidate * candidate  # prior at zero; never fit an extreme low-score correction
        if value > likelihood:
            best, likelihood = candidate, value
    return round(best * len(rows) / (len(rows) + 100), 4)


def _probabilities(home: float, away: float, rho: float) -> dict[str, dict[str, float]]:
    matrix = _matrix(home, away, rho)
    win = sum(matrix[h][a] for h in range(MAX_GOALS + 1) for a in range(MAX_GOALS + 1) if h > a)
    draw = sum(matrix[k][k] for k in range(MAX_GOALS + 1))
    loss = 1 - win - draw
    over = sum(matrix[h][a] for h in range(MAX_GOALS + 1) for a in range(MAX_GOALS + 1) if h + a >= 3)
    btts = sum(matrix[h][a] for h in range(1, MAX_GOALS + 1) for a in range(1, MAX_GOALS + 1))
    return {
        "1x2": {"1": win, "X": draw, "2": loss},
        "double_chance": {"1X": win + draw, "X2": draw + loss, "12": win + loss},
        "over25": {"Over 2.5": over, "Under 2.5": 1 - over},
        "btts": {"Yes": btts, "No": 1 - btts},
    }


def _league_baseline(rows: list[Fixture], reference: date) -> dict[str, dict[str, float]]:
    # Smoothed empirical league frequencies, not a bookmaker or a claimed edge.
    counts = {"1": 1.0, "X": 1.0, "2": 1.0, "over": 1.0, "under": 1.0, "yes": 1.0, "no": 1.0}
    for row in rows:
        assert row.score is not None
        home, away = row.score
        weight = _weight(row.day, reference)
        counts["1" if home > away else "X" if home == away else "2"] += weight
        counts["over" if home + away >= 3 else "under"] += weight
        counts["yes" if home and away else "no"] += weight
    total = counts["1"] + counts["X"] + counts["2"]
    home, draw, away = (counts[key] / total for key in ("1", "X", "2"))
    over = counts["over"] / (counts["over"] + counts["under"])
    btts = counts["yes"] / (counts["yes"] + counts["no"])
    return {"1x2": {"1": home, "X": draw, "2": away}, "double_chance": {"1X": home + draw, "X2": draw + away, "12": home + away}, "over25": {"Over 2.5": over, "Under 2.5": 1 - over}, "btts": {"Yes": btts, "No": 1 - btts}}


def forecast(fixture: Fixture, history: Iterable[Fixture], as_of_day: date | None = None, calibration: Calibration | None = None) -> Forecast | None:
    reference = min(fixture.day, as_of_day) if as_of_day else fixture.day
    rows = [row for row in prior_results(history, reference) if row.league == fixture.league]
    if len(rows) < MIN_LEAGUE:
        return None
    home, away = normalise_team(fixture.home), normalise_team(fixture.away)
    home_venue = sum(_team(row, "home") == home for row in rows)
    away_venue = sum(_team(row, "away") == away for row in rows)
    home_total = sum(home in (_team(row, "home"), _team(row, "away")) for row in rows)
    away_total = sum(away in (_team(row, "home"), _team(row, "away")) for row in rows)
    if min(home_venue, away_venue) < MIN_VENUE:
        return None
    rate, factor, attack, defence = _fit(rows, reference)
    home_adjust, _ = _venue(rows, home, "home", reference, attack, defence, rate, factor)
    away_adjust, _ = _venue(rows, away, "away", reference, attack, defence, rate, factor)
    home_rate = _clamp(rate * attack.get(home, 1.0) * defence.get(away, 1.0) * math.sqrt(factor) * home_adjust, 0.25, 3.8)
    away_rate = _clamp(rate * attack.get(away, 1.0) * defence.get(home, 1.0) / math.sqrt(factor) * away_adjust, 0.25, 3.8)
    rho = _rho(rows, reference, rate, factor, attack, defence)
    raw = _probabilities(home_rate, away_rate, rho)
    probabilities = calibration.transform("soccer", raw) if calibration else raw
    return Forecast(probabilities, _league_baseline(rows, reference), home_rate, away_rate, rho, len(rows), home_venue, away_venue, home_total, away_total, raw, calibration)


def calibrated_forecast(value: Forecast, calibration: Calibration | None) -> Forecast:
    if calibration is None:
        return value
    raw = value.raw_probabilities or value.probabilities
    return replace(value, probabilities=calibration.transform("soccer", raw), raw_probabilities=raw, calibration=calibration)


def pick(forecast_value: Forecast | None, calibration: Calibration | None = None) -> Pick | None:
    if forecast_value is None:
        return None
    if calibration is not None:
        forecast_value = calibrated_forecast(forecast_value, calibration)
    calibration = forecast_value.calibration
    raw = forecast_value.raw_probabilities or forecast_value.probabilities
    candidates = []
    for market in MARKETS:
        for selection, probability in forecast_value.probabilities[market].items():
            baseline = forecast_value.baseline[market][selection]
            edge = probability - baseline
            if probability >= THRESHOLDS[market] and edge >= MIN_EDGE:
                candidates.append((edge, probability, -MARKETS.index(market), market, selection, baseline))
    if not candidates:
        return None
    edge, probability, _, market, selection, baseline = max(candidates)
    raw_probability = raw[market][selection]
    info = calibration.selection_info("soccer", market, raw_probability, probability) if calibration else None
    adjusted = bool(info and info["applied"])
    reasons = [
        f"{forecast_value.league_games} prior league results; home venue {forecast_value.home_venue_games}, away venue {forecast_value.away_venue_games}",
        f"Expected goals: home {forecast_value.expected_home:.2f}, away {forecast_value.expected_away:.2f}; 120-day decay and venue shrinkage",
        f"Model {probability:.1%} versus {baseline:.1%} prior league baseline; edge {edge:.1%} ({'calibrated from historical outcomes; not proven optimal' if adjusted else 'not calibrated'})",
    ]
    if adjusted:
        reasons.append(f"Raw model {raw_probability:.1%}; reliability adjustment {info['adjustment_pp']:+.1f} pp")
    return Pick(market, selection, probability, baseline, edge, reasons, raw_probability, info)


def outcome(market: str, selection: str, score: tuple[int, int]) -> bool:
    home, away = score
    if market == "1x2":
        if selection not in {"1", "X", "2"}:
            raise ValueError(f"unknown selection {selection!r}")
        return selection == ("1" if home > away else "X" if home == away else "2")
    if market == "double_chance":
        if selection not in {"1X", "X2", "12"}:
            raise ValueError(f"unknown selection {selection!r}")
        return selection in ({"1X", "12"} if home > away else {"1X", "X2"} if home == away else {"X2", "12"})
    if market == "over25":
        if selection not in {"Over 2.5", "Under 2.5"}:
            raise ValueError(f"unknown selection {selection!r}")
        return (home + away >= 3) if selection == "Over 2.5" else (home + away <= 2)
    if market == "btts":
        if selection not in {"Yes", "No"}:
            raise ValueError(f"unknown selection {selection!r}")
        return bool(home and away) if selection == "Yes" else not bool(home and away)
    raise ValueError(f"unknown market {market!r}")


def _brier(probabilities: dict[str, float], market: str, score: tuple[int, int]) -> float:
    value = sum((probability - int(outcome(market, selection, score))) ** 2 for selection, probability in probabilities.items())
    return value / len(probabilities) if market == "double_chance" else value


def calibration_observations(fixtures: Iterable[Fixture], as_of_day: date | None = None, *, include_as_of: bool = False) -> list[Observation]:
    return historical_observations(fixtures, "soccer", forecast, lambda market, selection, score: outcome(market, selection, score), as_of_day, include_as_of=include_as_of)


def benchmark(fixtures: Iterable[Fixture], as_of_day: date | None = None, observations: list[Observation] | None = None, calibration_cache: dict | None = None) -> dict:
    rows = sorted((row for row in fixtures if row.status == "finished" and row.score is not None and (as_of_day is None or row.day <= as_of_day)), key=lambda row: (row.day, row.fixture_id))
    observations = calibration_observations(rows, as_of_day, include_as_of=True) if observations is None else observations
    cache = calibration_cache if calibration_cache is not None else {}
    totals = {market: {"model": 0.0, "raw": 0.0, "baseline": 0.0, "n": 0} for market in MARKETS}
    selected = {"model": 0.0, "raw": 0.0, "baseline": 0.0, "n": 0, "wins": 0}
    raw_selected = {"model": 0.0, "raw": 0.0, "baseline": 0.0, "n": 0, "wins": 0}
    for fixture in rows:
        assert fixture.score is not None
        value = forecast(fixture, rows)
        if value is None:
            continue
        key = ("soccer", fixture.day)
        if key not in cache:
            cache[key] = Calibration.fit(observations, sports=("soccer",), before_day=fixture.day, as_of=datetime.combine(fixture.day, time.min, SAST))
        calibrated = calibrated_forecast(value, cache[key])
        for market in MARKETS:
            totals[market]["model"] += _brier(calibrated.probabilities[market], market, fixture.score)
            totals[market]["raw"] += _brier(value.probabilities[market], market, fixture.score)
            totals[market]["baseline"] += _brier(value.baseline[market], market, fixture.score)
            totals[market]["n"] += 1
        for choice, record in ((pick(calibrated), selected), (pick(value), raw_selected)):
            if choice:
                actual = int(outcome(choice.market, choice.selection, fixture.score))
                record["model"] += (choice.probability - actual) ** 2
                record["raw"] += (choice.raw_probability - actual) ** 2
                record["baseline"] += (choice.baseline - actual) ** 2
                record["n"] += 1
                record["wins"] += actual

    def summary(record: dict) -> dict:
        n = record["n"]
        if not n:
            return {"n": 0, "model_brier": None, "calibrated_model_brier": None, "raw_model_brier": None, "baseline_brier": None, "model_minus_baseline": None, "verdict": "insufficient_sample"}
        model, raw, baseline = record["model"] / n, record["raw"] / n, record["baseline"] / n
        return {"n": n, "model_brier": round(model, 5), "calibrated_model_brier": round(model, 5), "raw_model_brier": round(raw, 5), "baseline_brier": round(baseline, 5), "model_minus_baseline": round(model - baseline, 5), "verdict": "insufficient_sample" if n < 30 else "model_better" if model < baseline else "baseline_better" if baseline < model else "tie"}

    result = {market: summary(record) for market, record in totals.items()}
    for key, record in (("selected", selected), ("raw_selected", raw_selected)):
        result[key] = summary(record)
        result[key]["wins"] = record["wins"]
        result[key]["hit_rate"] = round(record["wins"] / record["n"], 4) if record["n"] else None
    return result
