"""Regularised, point-in-time soccer probabilities and walk-forward diagnostics."""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import date, datetime, time

from .calibration import (
    COMBO_MARKETS,
    Calibration,
    Observation,
    historical_observations,
)
from .source import SAST, Fixture, normalise_team

# Identity string: frozen ledger records carry this exact value and
# _is_current_model compares against it, so it must never be renamed
# for branding (presentation says 321). Version bumps stamp
# model_version_at_issuance in runner.load_state instead.
MODEL_VERSION = "soccer-model"
MODEL_STATUS = "not_proven_optimal"
# Walk-forward replay showed the raw model was overconfident only in the top
# bands (70-80% selections observed far less often), while mid bands were
# near-calibrated. Shrink a market distribution toward its league baseline
# when its leading selection exceeds 60%, ramping to a 40% shrink at 80%.
TOP_SHRINK_THRESHOLD = 0.60
TOP_SHRINK_FULL = 0.80
TOP_SHRINK_MAX = 0.40
HALF_LIFE_DAYS = 120.0
PRIOR_GAMES = 4.0
MIN_LEAGUE = 30
MIN_VENUE = 3
MAX_GOALS = 12
FORM_GAMES = 5
FORM_DAYS = 60
FORM_HALF_LIFE = 28.0
FORM_PRIOR = 4.0
MAX_FORM_BLEND = 0.30
MARKETS = ("1x2", "double_chance", "over25", "btts", *COMBO_MARKETS)
RESULTS = ("1", "X", "2")
THRESHOLDS = {"1x2": 0.55, "double_chance": 0.72, "over25": 0.62, "btts": 0.62, **{market: 0.45 for market in COMBO_MARKETS}}
MIN_EDGE = 0.05
COMBO_MIN_EDGE = 0.08
COMBO_LEG_MIN = 0.60
# Nominal probability gates for the goals markets are expressed in
# raw-model space. Calibration compresses overconfident bands toward their
# observed rates (a raw 70% Over/Under band historically lands near 57%),
# so applying the nominal 62% gate directly to calibrated probabilities
# makes Over/Under and BTTS almost unreachable, while double chance —
# whose calibrated values remain high because they sum two calibrated
# singles — crowds them out of the one-pick ranking regardless of edge.
# For these markets the nominal gate is mapped through the market's own
# calibration curve instead: it auto-relaxes exactly when supported
# calibration evidence compresses that band, and returns to nominal when
# the band is unsupported (raw). It never exceeds nominal, never falls
# below the floor, and the calibrated baseline-edge gates (5 pp singles,
# 8 pp combos) still apply unchanged.
ADAPTIVE_THRESHOLD_MARKETS = ("over25", "btts", *COMBO_MARKETS)
ADAPTIVE_THRESHOLD_FLOORS = {"over25": 0.52, "btts": 0.52, **{market: 0.40 for market in COMBO_MARKETS}}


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
    form: dict | None = None
    base_probabilities: dict[str, dict[str, float]] | None = None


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
    selection_evidence: dict | None = None


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _adaptive_threshold(market: str, nominal: float, calibration: Calibration | None) -> float:
    """Map a nominal probability gate through supported calibration evidence.

    Returns the nominal gate unchanged when no calibration is available or
    the market is not adaptive. Otherwise the gate relaxes to the
    calibrated value of the nominal raw probability, clamped to
    ``[floor, nominal]`` so supported evidence can only relax it so far.
    """
    if calibration is None or market not in ADAPTIVE_THRESHOLD_MARKETS:
        return nominal
    mapped = calibration.probability("soccer", market, nominal)
    return max(ADAPTIVE_THRESHOLD_FLOORS[market], min(nominal, mapped))


def _weight(day: date, reference: date, half_life: float = HALF_LIFE_DAYS) -> float:
    age = (reference - day).days
    return 0.5 ** (max(age, 0) / half_life)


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
            venue_scale = 1.0 if row.neutral_site else scale
            home_lam = rate * attack[home] * defence[away] * venue_scale
            away_lam = rate * attack[away] * defence[home] / venue_scale
            scored[home] += weight * row.score[0]
            scored[away] += weight * row.score[1]
            conceded[home] += weight * row.score[1]
            conceded[away] += weight * row.score[0]
            expected_scored[home] += weight * home_lam
            expected_scored[away] += weight * away_lam
            expected_conceded[home] += weight * away_lam
            expected_conceded[away] += weight * home_lam
            if not row.neutral_site:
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
    selected = [row for row in rows if _team(row, side) == team and not row.neutral_site]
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
    matrix = [[max(value, 0.0) for value in row] for row in matrix]
    total = sum(map(sum, matrix))
    return [[value / total for value in row] for row in matrix]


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
            venue_scale = 1.0 if row.neutral_site else scale
            home_rate = rate * attack.get(home, 1.0) * defence.get(away, 1.0) * venue_scale
            away_rate = rate * attack.get(away, 1.0) * defence.get(home, 1.0) / venue_scale
            tau = _tau(*row.score, home_rate, away_rate, candidate)
            if tau <= 0:
                value = float("-inf")
                break
            value += _weight(row.day, reference) * math.log(tau)
        value -= 12 * candidate * candidate  # prior at zero; never fit an extreme low-score correction
        if value > likelihood:
            best, likelihood = candidate, value
    return round(best * len(rows) / (len(rows) + 100), 4)


def _result(home: int, away: int) -> str:
    return "1" if home > away else "X" if home == away else "2"


def combo_parts(market: str, selection: str) -> tuple[str, str]:
    if market not in COMBO_MARKETS:
        raise ValueError(f"unknown combo market {market!r}")
    if " & " in selection:
        # Exact labels carry the derived line ("1 & Over 3.5"): parse by shape.
        result_raw, leg = (part.strip() for part in selection.split(" & ", 1))
        result = {"1": "1", "home": "1", "homewin": "1", "x": "X", "draw": "X", "2": "2", "away": "2", "awaywin": "2"}.get(result_raw.lower())
        if result is not None and market == "1x2_btts" and leg in {"Yes", "No"}:
            return result, leg
        if result is not None and market == "1x2_over25":
            try:
                _totals_leg(leg)
            except ValueError:
                pass
            else:
                return result, leg
    # Alias inputs without a carried line are ambiguous for totals combos
    # (the line is derived per league); only BTTS aliases remain fuzzy.
    if market != "1x2_btts":
        raise ValueError(f"unknown selection {selection!r} for {market}")
    compact = "".join(character for character in selection.lower() if character.isalnum())
    for candidate in (f"{result} & {goal}" for result in RESULTS for goal in ("Yes", "No")):
        result, leg = candidate.split(" & ")
        names = {"1": ("1", "home", "homewin"), "X": ("x", "draw"), "2": ("2", "away", "awaywin")}[result]
        aliases = set()
        for name in names:
            aliases.add(name + "".join(character for character in leg.lower() if character.isalnum()))
            aliases.add(name + "btts" + leg.lower())
        if compact in aliases:
            return result, leg
    raise ValueError(f"unknown selection {selection!r} for {market}")


def _totals_line(mean_total: float) -> float:
    """Derived soccer total line: mean goals floored to .5 (never pushes)."""
    return math.floor(mean_total) + 0.5


def _reference_total_line(rows: list[Fixture], reference: date) -> float:
    """Point-in-time line from the league's recency-weighted mean total goals.

    No universal constant: most leagues land on 2.5, high-scoring ones
    on 3.5, defensive ones on 1.5 — the same .5-floored convention as
    the winner_total reference line. Raises on an empty history;
    forecasts require >= MIN_LEAGUE rows, so that path is unreachable.
    """
    weighted = 0.0
    weight_sum = 0.0
    for row in rows:
        assert row.score is not None
        weight = _weight(row.day, reference)
        weighted += weight * (row.score[0] + row.score[1])
        weight_sum += weight
    if not weight_sum:
        raise ValueError("cannot derive a totals line without scored history")
    return _totals_line(weighted / weight_sum)


def _totals_leg(selection: str) -> tuple[str, float]:
    """Parse an Over/Under totals label ("Over 3.5") into (kind, line)."""
    kind, _, line_text = selection.partition(" ")
    try:
        line = float(line_text)
    except ValueError:
        raise ValueError(f"unknown totals selection {selection!r}") from None
    if kind not in {"Over", "Under"} or line <= 0 or round(line * 2) % 2 == 0 or abs(line * 2 - round(line * 2)) > 1e-9:
        raise ValueError(f"unknown totals selection {selection!r}")
    return kind, line


def _score_combo(market: str, home: int, away: int, total_line: float) -> str:
    result = _result(home, away)
    if market == "1x2_over25":
        leg = f"Over {total_line:g}" if home + away > total_line else f"Under {total_line:g}"
        return f"{result} & {leg}"
    if market == "1x2_btts":
        return f"{result} & {'Yes' if home and away else 'No'}"
    raise ValueError(f"unknown combo market {market!r}")


def joint_distribution(market: str, values: dict[str, float], singles: dict[str, float], binary: dict[str, float]) -> dict[str, float]:
    """Preserve joint evidence while fitting calibrated 1X2 and goal marginals."""
    if market not in COMBO_MARKETS:
        raise ValueError(f"unknown combo market {market!r}")
    selections = [f"{leg} & {goal}" for leg in RESULTS for goal in binary]
    result = {selection: max(0.0, values.get(selection, 0.0)) for selection in selections}
    if not sum(result.values()):
        return {selection: singles[leg] * binary[goal] for selection in selections for leg, goal in [combo_parts(market, selection)]}
    for selection in selections:
        leg, goal = combo_parts(market, selection)
        if not singles[leg] or not binary[goal]:
            result[selection] = 0.0
    for leg in RESULTS:
        group = [selection for selection in selections if combo_parts(market, selection)[0] == leg]
        if singles[leg] and not sum(result[selection] for selection in group):
            for selection in group:
                goal = combo_parts(market, selection)[1]
                result[selection] = singles[leg] * binary[goal]
    for goal, target in binary.items():
        group = [selection for selection in selections if combo_parts(market, selection)[1] == goal]
        if target and not sum(result[selection] for selection in group):
            for selection in group:
                leg = combo_parts(market, selection)[0]
                result[selection] = singles[leg] * target
    for _ in range(50):
        for leg in RESULTS:
            group = [selection for selection in selections if combo_parts(market, selection)[0] == leg]
            total = sum(result[selection] for selection in group)
            if total:
                for selection in group:
                    result[selection] *= singles[leg] / total
        for goal, target in binary.items():
            group = [selection for selection in selections if combo_parts(market, selection)[1] == goal]
            total = sum(result[selection] for selection in group)
            if total:
                for selection in group:
                    result[selection] *= target / total
        if all(abs(sum(result[selection] for selection in selections if combo_parts(market, selection)[0] == leg) - singles[leg]) < 1e-12 for leg in RESULTS):
            break
    if any(abs(sum(result[selection] for selection in selections if combo_parts(market, selection)[0] == leg) - singles[leg]) > 1e-9 for leg in RESULTS):
        return {selection: singles[leg] * binary[goal] for selection in selections for leg, goal in [combo_parts(market, selection)]}
    return result


def _matrix_probabilities(matrix: list[list[float]], total_line: float) -> dict[str, dict[str, float]]:
    win = sum(matrix[h][a] for h in range(MAX_GOALS + 1) for a in range(MAX_GOALS + 1) if h > a)
    draw = sum(matrix[k][k] for k in range(MAX_GOALS + 1))
    loss = sum(matrix[h][a] for h in range(MAX_GOALS + 1) for a in range(MAX_GOALS + 1) if h < a)
    over = sum(matrix[h][a] for h in range(MAX_GOALS + 1) for a in range(MAX_GOALS + 1) if h + a > total_line)
    btts = sum(matrix[h][a] for h in range(1, MAX_GOALS + 1) for a in range(1, MAX_GOALS + 1))
    probabilities = {"1x2": {"1": win, "X": draw, "2": loss}, "double_chance": {"1X": win + draw, "X2": draw + loss, "12": win + loss}, "over25": {f"Over {total_line:g}": over, f"Under {total_line:g}": 1 - over}, "btts": {"Yes": btts, "No": 1 - btts}}
    legs_by_market = {"1x2_over25": (f"Over {total_line:g}", f"Under {total_line:g}"), "1x2_btts": ("Yes", "No")}
    for market in COMBO_MARKETS:
        probabilities[market] = {f"{result} & {leg}": 0.0 for result in RESULTS for leg in legs_by_market[market]}
        for h in range(MAX_GOALS + 1):
            for a in range(MAX_GOALS + 1):
                probabilities[market][_score_combo(market, h, a, total_line)] += matrix[h][a]
    return probabilities




def _league_baseline(rows: list[Fixture], reference: date, total_line: float) -> dict[str, dict[str, float]]:
    # Smoothed empirical league frequencies, not a bookmaker or a claimed edge.
    line = total_line
    combo_selections = {
        "1x2_over25": [f"{result} & {goal}" for result in RESULTS for goal in (f"Over {line:g}", f"Under {line:g}")],
        "1x2_btts": [f"{result} & {goal}" for result in RESULTS for goal in ("Yes", "No")],
    }
    counts = {"1": 1.0, "X": 1.0, "2": 1.0, "over": 1.0, "under": 1.0, "yes": 1.0, "no": 1.0}
    joint = {market: {selection: 0.0 for selection in combo_selections[market]} for market in COMBO_MARKETS}
    for row in rows:
        assert row.score is not None
        home, away = row.score
        weight = _weight(row.day, reference)
        counts["1" if home > away else "X" if home == away else "2"] += weight
        counts["over" if home + away > line else "under"] += weight
        counts["yes" if home and away else "no"] += weight
        for market in COMBO_MARKETS:
            joint[market][_score_combo(market, home, away, line)] += weight
    total = counts["1"] + counts["X"] + counts["2"]
    home, draw, away = (counts[key] / total for key in ("1", "X", "2"))
    over = counts["over"] / (counts["over"] + counts["under"])
    btts = counts["yes"] / (counts["yes"] + counts["no"])
    baseline = {"1x2": {"1": home, "X": draw, "2": away}, "double_chance": {"1X": home + draw, "X2": draw + away, "12": home + away}, "over25": {f"Over {line:g}": over, f"Under {line:g}": 1 - over}, "btts": {"Yes": btts, "No": 1 - btts}}
    for market, binary_market in (("1x2_over25", "over25"), ("1x2_btts", "btts")):
        prior = {selection: baseline["1x2"][leg] * baseline[binary_market][goal] for selection in combo_selections[market] for leg, goal in [combo_parts(market, selection)]}
        values = {selection: joint[market][selection] + FORM_PRIOR * prior[selection] for selection in combo_selections[market]}
        baseline[market] = joint_distribution(market, values, baseline["1x2"], baseline[binary_market])
    return baseline


def _form_sample(rows: list[Fixture], team: str, side: str, reference: date, venue: bool = False, *, total_line: float) -> dict | None:
    selected = []
    seen = set()
    for row in sorted(rows, key=lambda item: (item.day, item.kickoff.timestamp() if item.kickoff and item.kickoff.tzinfo else 0, item.fixture_id), reverse=True):
        if (reference - row.day).days > FORM_DAYS or row.fixture_id in seen:
            continue
        if _team(row, "home") == _team(row, "away"):
            continue
        role = "home" if _team(row, "home") == team else "away" if _team(row, "away") == team else None
        if role is None or venue and (role != side or row.neutral_site):
            continue
        seen.add(row.fixture_id)
        selected.append((row, role))
        if len(selected) == FORM_GAMES:
            break
    if not selected:
        return None
    values = {key: 0.0 for key in ("wins", "draws", "losses", "over25", "btts", "scored", "conceded", "goals_for", "goals_against")}
    counts = {"wins": 0, "draws": 0, "losses": 0}
    effective = 0.0
    matches = []
    for row, role in selected:
        assert row.score is not None
        own, opponent = row.score if role == "home" else row.score[::-1]
        weight = _weight(row.day, reference, FORM_HALF_LIFE)
        effective += weight
        result = "wins" if own > opponent else "draws" if own == opponent else "losses"
        counts[result] += 1
        matches.append({"fixture_id": row.fixture_id, "day": row.day.isoformat(), "opponent": row.away if role == "home" else row.home, "role": role, "home": own if side == "home" else opponent, "away": opponent if side == "home" else own, "weight": weight})
        for key, value in {result: 1, "over25": int(own + opponent > total_line), "btts": int(bool(own and opponent)), "scored": int(bool(own)), "conceded": int(bool(opponent)), "goals_for": own, "goals_against": opponent}.items():
            values[key] += weight * value
    rates = {key: value / effective for key, value in values.items()}
    return {"games": len(selected), "effective_games": effective, "counts": counts, **rates, "matches": matches}


def _form_metric(samples: dict, metric: str, prior: float) -> float:
    recent, venue = samples["recent"], samples["venue"]
    if not recent and not venue:
        return prior
    def shrunk(sample: dict | None) -> float:
        return (sample[metric] * sample["effective_games"] + FORM_PRIOR * prior) / (sample["effective_games"] + FORM_PRIOR) if sample else prior
    venue_share = 0.65 * min(1.0, venue["effective_games"] / 1.5) if venue else 0.0
    return (1 - venue_share) * shrunk(recent) + venue_share * shrunk(venue) if recent else shrunk(venue)


def _form_matrix(samples: dict, base: list[list[float]]) -> list[list[float]]:
    combined = [[0.0 for _ in range(MAX_GOALS + 1)] for _ in range(MAX_GOALS + 1)]
    for team in samples.values():
        recent, venue = team["recent"], team["venue"]
        if not recent and not venue:
            for h in range(MAX_GOALS + 1):
                for a in range(MAX_GOALS + 1):
                    combined[h][a] += base[h][a] / 2
            continue
        venue_share = 0.65 * min(1.0, venue["effective_games"] / 1.5) if venue else 0.0
        components = ((recent, 1 - venue_share), (venue, venue_share)) if recent else ((venue, 1.0),)
        for sample, share in components:
            if not sample or not share:
                continue
            empirical = [[0.0 for _ in range(MAX_GOALS + 1)] for _ in range(MAX_GOALS + 1)]
            for match in sample["matches"]:
                empirical[min(match["home"], MAX_GOALS)][min(match["away"], MAX_GOALS)] += match["weight"]
            for h in range(MAX_GOALS + 1):
                for a in range(MAX_GOALS + 1):
                    combined[h][a] += share * (empirical[h][a] + FORM_PRIOR * base[h][a]) / (sample["effective_games"] + FORM_PRIOR) / 2
    total = sum(map(sum, combined))
    return [[value / total for value in row] for row in combined] if total else base


def _form(fixture: Fixture, rows: list[Fixture], reference: date, baseline: dict[str, dict[str, float]], rate: float, base: list[list[float]], total_line: float) -> dict:
    home, away = normalise_team(fixture.home), normalise_team(fixture.away)
    samples = {"home": {"recent": _form_sample(rows, home, "home", reference, total_line=total_line), "venue": None if fixture.neutral_site else _form_sample(rows, home, "home", reference, venue=True, total_line=total_line)}, "away": {"recent": _form_sample(rows, away, "away", reference, total_line=total_line), "venue": None if fixture.neutral_site else _form_sample(rows, away, "away", reference, venue=True, total_line=total_line)}}
    recent = [team["recent"] for team in samples.values()]
    venues = [team["venue"] for team in samples.values()]
    confidence = 0.0
    if all(sample and sample["games"] >= 3 for sample in recent):
        recent_coverage = min(1.0, min(sample["effective_games"] for sample in recent) / 2.5)
        venue_coverage = min(1.0, min(sample["effective_games"] if sample else 0.0 for sample in venues) / 1.5)
        confidence = recent_coverage * (0.70 + 0.30 * venue_coverage)
    weight = MAX_FORM_BLEND * confidence
    signal = _matrix_probabilities(_form_matrix(samples, base), total_line) if weight else baseline
    scoring_prior = 1 - math.exp(-rate)
    scoring = {f"{side}_{metric}": _form_metric(team, metric, scoring_prior) for side, team in samples.items() for metric in ("scored", "conceded")}
    goals = {f"{side}_{metric}": _form_metric(team, metric, rate) for side, team in samples.items() for metric in ("goals_for", "goals_against")}
    goals["expected_total"] = (goals["home_goals_for"] + goals["away_goals_against"] + goals["away_goals_for"] + goals["home_goals_against"]) / 2
    return {"window_games": FORM_GAMES, "window_days": FORM_DAYS, "half_life_days": FORM_HALF_LIFE, "confidence": confidence, "blend_weight": weight, "neutral_site": fixture.neutral_site, "home": samples["home"], "away": samples["away"], "probabilities": signal, "goals": goals, "scoring": scoring}


def _blend_form(base: dict[str, dict[str, float]], form: dict) -> dict[str, dict[str, float]]:
    weight = form["blend_weight"]
    if not weight:
        return base
    return {market: {selection: (1 - weight) * probability + weight * form["probabilities"][market][selection] for selection, probability in values.items()} for market, values in base.items()}


def _shrink_top_band(
    raw: dict[str, dict[str, float]], baseline: dict[str, dict[str, float]]
) -> dict[str, dict[str, float]]:
    """Shrink overconfident leading selections toward the league baseline.

    Mid-range probabilities (at or below ``TOP_SHRINK_THRESHOLD``) are left
    untouched because replay showed those bands were already near-calibrated.
    Each market stays a distribution: a convex mix with a baseline
    distribution that sums to one.
    """
    def shrink(values: dict[str, float], market: str) -> dict[str, float]:
        top = max(values.values()) if values else 0.0
        if top <= TOP_SHRINK_THRESHOLD or not values:
            return dict(values)
        ramp = min(1.0, (top - TOP_SHRINK_THRESHOLD) / (TOP_SHRINK_FULL - TOP_SHRINK_THRESHOLD))
        amount = TOP_SHRINK_MAX * ramp
        base = baseline.get(market, {})
        uniform = 1.0 / len(values)
        mixed = {
            selection: (1 - amount) * probability + amount * base.get(selection, uniform)
            for selection, probability in values.items()
        }
        total = sum(mixed.values())
        return (
            {selection: value / total for selection, value in mixed.items()}
            if total > 0
            else dict(values)
        )

    # Shrink the primary marginals, then rebuild derived markets from them
    # so joint coherence (combo marginals == 1X2 / goals marginals) holds.
    result: dict[str, dict[str, float]] = {}
    for market in ("1x2", "over25", "btts"):
        if market in raw:
            result[market] = shrink(raw[market], market)
    for market, values in raw.items():
        if market not in result:
            result[market] = dict(values)
    if "double_chance" in raw and {"1", "X", "2"} <= result.get("1x2", {}).keys():
        singles = result["1x2"]
        result["double_chance"] = {"1X": singles["1"] + singles["X"], "X2": singles["X"] + singles["2"], "12": singles["1"] + singles["2"]}
    for market, binary_market in (("1x2_over25", "over25"), ("1x2_btts", "btts")):
        if market in raw and "1x2" in result and binary_market in result:
            result[market] = joint_distribution(market, raw[market], result["1x2"], result[binary_market])
        elif market in raw:
            result[market] = shrink(raw[market], market)
    return result


def forecast(fixture: Fixture, history: Iterable[Fixture], as_of_day: date | None = None, calibration: Calibration | None = None) -> Forecast | None:
    reference = min(fixture.day, as_of_day) if as_of_day else fixture.day
    rows = [row for row in prior_results(history, reference) if row.league == fixture.league]
    if len(rows) < MIN_LEAGUE:
        return None
    home, away = normalise_team(fixture.home), normalise_team(fixture.away)
    home_venue = sum(_team(row, "home") == home and not row.neutral_site for row in rows)
    away_venue = sum(_team(row, "away") == away and not row.neutral_site for row in rows)
    home_total = sum(home in (_team(row, "home"), _team(row, "away")) for row in rows)
    away_total = sum(away in (_team(row, "home"), _team(row, "away")) for row in rows)
    if min(home_total if fixture.neutral_site else home_venue, away_total if fixture.neutral_site else away_venue) < MIN_VENUE:
        return None
    rate, factor, attack, defence = _fit(rows, reference)
    home_adjust, _ = _venue(rows, home, "home", reference, attack, defence, rate, factor)
    away_adjust, _ = _venue(rows, away, "away", reference, attack, defence, rate, factor)
    scale = 1.0 if fixture.neutral_site else math.sqrt(factor)
    home_rate = _clamp(rate * attack.get(home, 1.0) * defence.get(away, 1.0) * scale * (1.0 if fixture.neutral_site else home_adjust), 0.25, 3.8)
    away_rate = _clamp(rate * attack.get(away, 1.0) * defence.get(home, 1.0) / scale * (1.0 if fixture.neutral_site else away_adjust), 0.25, 3.8)
    rho = _rho(rows, reference, rate, factor, attack, defence)
    matrix = _matrix(home_rate, away_rate, rho)
    total_line = _reference_total_line(rows, reference)
    base = _matrix_probabilities(matrix, total_line)
    baseline = _league_baseline(rows, reference, total_line)
    form = _form(fixture, rows, reference, baseline, rate, matrix, total_line)
    raw = _shrink_top_band(_blend_form(base, form), baseline)
    probabilities = calibration.transform("soccer", raw) if calibration else raw
    return Forecast(probabilities, baseline, home_rate, away_rate, rho, len(rows), home_venue, away_venue, home_total, away_total, raw, calibration, form, base)


def calibrated_forecast(value: Forecast, calibration: Calibration | None) -> Forecast:
    if calibration is None:
        return value
    raw = value.raw_probabilities or value.probabilities
    return replace(value, probabilities=calibration.transform("soccer", raw), raw_probabilities=raw, calibration=calibration)


def _selection_bonus(value: Forecast, market: str, selection: str) -> tuple[float, str] | None:
    probabilities = value.probabilities
    singles = probabilities.get("1x2", {})
    draw = singles.get("X", 0.0)
    form = value.form if value.form and value.form.get("blend_weight") else None
    if market == "double_chance" and selection == "12" and (draw > 0.24 or form and form["probabilities"]["1x2"]["X"] > 0.30):
        return None
    if market in COMBO_MARKETS:
        result, leg = combo_parts(market, selection)
        binary_market = "over25" if market == "1x2_over25" else "btts"
        leg_gate = _adaptive_threshold(binary_market, COMBO_LEG_MIN, value.calibration)
        if (draw < 0.25 if result == "X" else singles.get(result, 0.0) < 0.50) or probabilities.get(binary_market, {}).get(leg, 0.0) < leg_gate:
            return None
        bonus, rule = 0.08, "joint score model; both legs supported"
    elif market == "double_chance" and selection in {"1X", "X2"} and singles:
        favorite = "1" if selection == "1X" else "2"
        favorite_probability = singles.get(favorite, 0.0)
        favorite_edge = favorite_probability - value.baseline.get("1x2", {}).get(favorite, 0.0)
        edge = probabilities[market][selection] - value.baseline[market][selection]
        if 0.50 <= favorite_probability < 0.65 and draw >= 0.18 and edge >= favorite_edge - 0.10:
            bonus, rule = 0.08, "draw protection for a modest favorite"
        elif favorite_probability >= 0.65 and favorite_edge >= MIN_EDGE:
            bonus, rule = -0.04, "clear favorite; outright is preferred"
        else:
            bonus, rule = 0.0, "highest evidence-adjusted edge"
    else:
        bonus, rule = 0.0, "highest evidence-adjusted edge"
    if form:
        leg = combo_parts(market, selection)[1] if market in COMBO_MARKETS else selection
        goals = form["goals"]["expected_total"]
        scoring = form["scoring"]
        if market == "1x2" and selection in {"1", "2"}:
            side = "home" if selection == "1" else "away"
            if _form_metric(form[side], "wins", value.baseline["1x2"][selection]) >= 0.65:
                bonus += 0.025
                rule = "recent and venue win pattern supports the favorite"
        if market == "1x2" and selection == "X" and min(_form_metric(form[side], "draws", draw) for side in ("home", "away")) >= 0.25:
            bonus += 0.025
            rule = "both teams have recent draw evidence"
        _totals_kind, _totals_line = "", 2.5
        if market in {"over25", "1x2_over25"}:
            try:
                _totals_kind, _totals_line = _totals_leg(leg)
            except ValueError:
                pass
        if (_totals_kind == "Over" and goals >= _totals_line + 0.3) or (_totals_kind == "Under" and goals <= _totals_line - 0.35):
            bonus += 0.025
            rule = "recent scoring pattern supports the goals leg"
        if market in {"btts", "1x2_btts"} and (leg == "Yes" and min(scoring.values()) >= 0.60 or leg == "No" and max(1 - scoring["home_scored"], 1 - scoring["away_scored"], 1 - scoring["home_conceded"], 1 - scoring["away_conceded"]) >= 0.60):
            bonus += 0.025
            rule = "recent scoring and conceding pattern supports BTTS"
    return bonus, rule


def combo_forecasts(value: Forecast) -> list[dict]:
    result = []
    for market in COMBO_MARKETS:
        if market not in value.probabilities or market not in value.baseline:
            continue
        options = []
        for selection, probability in value.probabilities[market].items():
            baseline = value.baseline[market].get(selection)
            if baseline is None:
                continue
            edge = probability - baseline
            bonus = _selection_bonus(value, market, selection)
            form = value.form if value.form and value.form.get("blend_weight") else None
            form_edge = form["probabilities"][market][selection] - baseline if form and market in form["probabilities"] else 0.0
            threshold = _adaptive_threshold(market, THRESHOLDS[market], value.calibration)
            qualifies = probability >= threshold and edge >= COMBO_MIN_EDGE and bonus is not None and form_edge >= -0.12
            score = edge + 0.5 * _clamp(form_edge, -0.20, 0.20) + (bonus[0] if bonus else 0.0)
            options.append({"market": market, "selection": selection, "probability": probability, "baseline": baseline, "edge": edge, "form_edge": form_edge, "rank_score": score, "qualifies": qualifies, "threshold": threshold, "nominal_threshold": THRESHOLDS[market], "rule": bonus[1] if bonus else "component markets do not both support this combo"})
        if options:
            result.append(max(options, key=lambda item: (item["qualifies"], item["rank_score"], item["probability"])))
    return result


def pick(forecast_value: Forecast | None, calibration: Calibration | None = None) -> Pick | None:
    if forecast_value is None:
        return None
    if calibration is not None:
        forecast_value = calibrated_forecast(forecast_value, calibration)
    calibration = forecast_value.calibration
    raw = forecast_value.raw_probabilities or forecast_value.probabilities
    candidates = []
    for market in MARKETS:
        if market not in forecast_value.probabilities or market not in forecast_value.baseline:
            continue
        for selection, probability in forecast_value.probabilities[market].items():
            baseline = forecast_value.baseline[market].get(selection)
            if baseline is None:
                continue
            edge = probability - baseline
            threshold = _adaptive_threshold(market, THRESHOLDS[market], calibration)
            if probability < threshold or edge < (COMBO_MIN_EDGE if market in COMBO_MARKETS else MIN_EDGE):
                continue
            bonus = _selection_bonus(forecast_value, market, selection)
            if bonus is None:
                continue
            form = forecast_value.form if forecast_value.form and forecast_value.form.get("blend_weight") else None
            form_edge = form["probabilities"][market][selection] - baseline if form and market in form["probabilities"] else 0.0
            if market in COMBO_MARKETS and form_edge < -0.12:
                continue
            score = edge + 0.5 * _clamp(form_edge, -0.20, 0.20) + bonus[0]
            candidates.append((score, edge, probability, -MARKETS.index(market), market, selection, baseline, form_edge, bonus, threshold))
    if not candidates:
        return None
    candidates.sort(key=lambda item: item[:4], reverse=True)
    score, edge, probability, _, market, selection, baseline, form_edge, bonus, threshold = candidates[0]
    raw_probability = raw[market][selection]
    info = calibration.selection_info("soccer", market, raw_probability, probability) if calibration else None
    adjusted = bool(info and info["applied"])
    reasons = [
        f"{forecast_value.league_games} prior league results; home venue {forecast_value.home_venue_games}, away venue {forecast_value.away_venue_games}",
        f"Expected goals: home {forecast_value.expected_home:.2f}, away {forecast_value.expected_away:.2f}; 120-day decay and venue shrinkage",
    ]
    form = forecast_value.form
    if form:
        home, away = form["home"], form["away"]
        home_recent, away_recent = home["recent"], away["recent"]
        home_venue, away_venue = home["venue"], away["venue"]
        reasons.append(f"Recent form: home {home_recent['games'] if home_recent else 0}/5, away {away_recent['games'] if away_recent else 0}/5; matching venue {home_venue['games'] if home_venue else 0}/5 and {away_venue['games'] if away_venue else 0}/5; dynamic blend {form['blend_weight']:.1%} (28-day decay).")
    reasons.append(f"Selection: {bonus[1]}; form edge {form_edge * 100:+.1f} pp." if form and form.get("blend_weight") else f"Selection: {bonus[1]}; recent/venue form unavailable, seasonal model used.")
    reasons.append(f"Model {probability:.1%} versus {baseline:.1%} prior league baseline; edge {edge:.1%} ({'calibrated from historical outcomes; not proven optimal' if adjusted else 'not calibrated'})")
    if adjusted:
        reasons.append(f"Raw model {raw_probability:.1%}; reliability adjustment {info['adjustment_pp']:+.1f} pp")
    if threshold < THRESHOLDS[market]:
        reasons.append(f"Calibration-adaptive probability gate: effective {threshold:.1%} versus nominal {THRESHOLDS[market]:.1%} for {market}; the calibrated baseline-edge gate is unchanged.")
    combos = []
    for combo_market in COMBO_MARKETS:
        choice = next((item for item in candidates if item[4] == combo_market), None)
        if choice:
            combos.append({"market": combo_market, "selection": choice[5], "probability": choice[2], "baseline": choice[6], "edge": choice[1]})
    evidence = {"mode": "recent_venue" if form and form.get("blend_weight") else "seasonal", "rule": bonus[1], "form_edge": form_edge, "market_bonus": bonus[0], "rank_score": score, "combo_candidates": combos, "combo_forecasts": combo_forecasts(forecast_value), "ranked_markets": [{"market": item[4], "selection": item[5], "probability": item[2], "baseline": item[6], "edge": item[1], "form_edge": item[7], "rank_score": item[0], "threshold": item[9]} for item in candidates[:6]]}
    return Pick(market, selection, probability, baseline, edge, reasons, raw_probability, info, evidence)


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
        kind, line = _totals_leg(selection)
        return (home + away > line) if kind == "Over" else (home + away < line)
    if market == "btts":
        if selection not in {"Yes", "No"}:
            raise ValueError(f"unknown selection {selection!r}")
        return bool(home and away) if selection == "Yes" else not bool(home and away)
    if market in COMBO_MARKETS:
        result, leg = combo_parts(market, selection)
        return _result(home, away) == result and outcome("over25" if market == "1x2_over25" else "btts", leg, score)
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
            if market not in calibrated.probabilities or market not in value.baseline:
                continue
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
