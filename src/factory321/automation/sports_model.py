"""Point-in-time, regularised winner probabilities for NBA, NFL and NHL.

Each winner sport has its own dynamic brain (``SPECS``): its own recency
half-life, Elo K and margin handling, recent-form blend window/weight
(mirroring the soccer form blend), scoring-expectation shrinkage, and —
where the schedule makes it meaningful — a rest-day adjustment. The
mechanisms are shared; the parameters and features are per-sport, because
a 17-game weekly football season, an 82-game basketball season with
back-to-backs, and low-scoring hockey do not share the same statistics.

Winner markets are joined with total-points over/under combos
(``winner_total``) at a reference total line derived point-in-time from
recent league scoring (recency-weighted mean total floored to .5): the winner
probability comes from the blended ratings, the over probability from a
normal total model around the teams' shrunk scoring expectations, and the
joint from a Gaussian copula whose correlation is estimated from league
history. Baselines are historical joint frequencies, and combo picks face
the same evidence gates (with calibration-adaptive probability floors) as
soccer combos.
"""

from __future__ import annotations

import math
import random
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import date, datetime, time
from statistics import NormalDist

from .calibration import Calibration, Observation, historical_observations
from .model import Forecast, Pick, prior_results
from .source import SAST, Fixture, normalise_team
from .sports import SPORTS, league_sport

MODEL_VERSION = "winner-model"
MODEL_STATUS = "experimental_unvalidated"
MIN_LEAGUE = 30
HALF_LIFE_DAYS = 120.0
MIN_PROBABILITY = 0.60
MIN_EDGE = 0.05
WINNER_COMBO_MARKETS = ("winner_total",)
COMBO_MIN_PROBABILITY = 0.45
COMBO_MIN_EDGE = 0.08
COMBO_ADAPTIVE_FLOOR = 0.40
_ND = NormalDist()


@dataclass(frozen=True)
class WinnerSpec:
    """Per-sport brain parameters for the dynamic winner model."""

    half_life_days: float
    k_base: float
    margin_cap: float
    margin_scale: float
    form_window_days: int
    form_half_life: float
    form_games: int
    form_prior: float
    max_form_blend: float
    rest_elo_per_day: float
    points_prior: float
    rest_cap_days: int = 2


# NBA: 82 games, games every night or two, deep margin information,
# back-to-backs measurably tire teams. NFL: 17 games at a weekly cadence —
# seasons turn over fast (shorter half-life), margins are the least
# informative (garbage time, script effects) so they are damped hardest,
# scoring expectations shrink more, no rest term at a weekly cadence.
# NHL: 82 games but low-scoring — each extra goal carries more signal
# (margin_scale 5), team strength is persistent (long half-life), and
# back-to-backs matter less than in basketball.
SPECS = {
    "nba": WinnerSpec(120.0, 20.0, 1.5, 10.0, 28, 14.0, 8, 4.0, 0.35, 4.0, 4.0),
    "nfl": WinnerSpec(90.0, 20.0, 1.3, 16.0, 42, 21.0, 4, 3.0, 0.25, 0.0, 6.0),
    "nhl": WinnerSpec(150.0, 18.0, 1.7, 5.0, 35, 18.0, 8, 4.0, 0.30, 2.0, 4.0),
}


def _weight(day: date, reference: date, half_life: float) -> float:
    return 0.5 ** (max(0, (reference - day).days) / half_life)


def _team(row: Fixture, side: str) -> str:
    return normalise_team(row.home if side == "home" else row.away)


def _winner(score: tuple[int, int]) -> str:
    return "home" if score[0] > score[1] else "away" if score[1] > score[0] else "draw"


def winner_outcome(selection: str, score: tuple[int, int]) -> bool:
    if selection not in {"home", "away", "draw"}:
        raise ValueError(f"unknown winner selection {selection!r}")
    return selection == _winner(score)


def combo_outcome(market: str, selection: str, score: tuple[int, int]) -> bool:
    if market not in WINNER_COMBO_MARKETS:
        raise ValueError(f"unknown winner combo market {market!r}")
    try:
        side, leg = (part.strip() for part in selection.split("&", 1))
        kind, line_text = leg.split(None, 1)
        line = float(line_text)
    except (ValueError, AttributeError):
        raise ValueError(f"unknown combo selection {selection!r}") from None
    if side not in {"home", "away", "draw"} or kind not in {"Over", "Under"}:
        raise ValueError(f"unknown combo selection {selection!r}")
    won = score[0] == score[1] if side == "draw" else (score[0] > score[1]) if side == "home" else (score[1] > score[0])
    total = score[0] + score[1]
    return won and (total > line if kind == "Over" else total < line)


def _outcome(market: str, selection: str, score: tuple[int, int]) -> bool:
    return winner_outcome(selection, score) if market == "winner" else combo_outcome(market, selection, score)


def _ratings(rows: list[Fixture], reference: date, sport: str, half_life: float | None = None) -> tuple[dict[str, float], dict[str, int]]:
    ratings = defaultdict(lambda: 1500.0)
    games = defaultdict(int)
    config = SPORTS[sport]
    spec = SPECS[sport]
    decay = half_life if half_life is not None else spec.half_life_days
    for row in rows:
        assert row.score is not None
        home, away = _team(row, "home"), _team(row, "away")
        advantage = 0.0 if row.neutral_site else config.home_advantage
        expected = 1 / (1 + 10 ** ((ratings[away] - ratings[home] - advantage) / 400))
        actual = 1.0 if row.score[0] > row.score[1] else 0.0 if row.score[0] < row.score[1] else 0.5
        margin = abs(row.score[0] - row.score[1])
        multiplier = min(spec.margin_cap, 1 + math.log1p(margin) / spec.margin_scale)
        k = spec.k_base * multiplier * _weight(row.day, reference, decay)
        change = k * (actual - expected)
        ratings[home] += change
        ratings[away] -= change
        games[home] += 1
        games[away] += 1
    return dict(ratings), dict(games)


def _form_ratings(rows: list[Fixture], reference: date, sport: str) -> tuple[dict[str, float], dict[str, int]]:
    spec = SPECS[sport]
    recent = [row for row in rows if (reference - row.day).days <= spec.form_window_days]
    if not recent:
        return {}, {}
    return _ratings(recent, reference, sport, half_life=spec.form_half_life)


def _rest_days(rows: list[Fixture], reference: date, home: str, away: str) -> tuple[int | None, int | None]:
    """Days since each team's last finished game on/before ``reference``.

    ``None`` for a team with no prior game in ``rows`` — never 0, so
    "no evidence" stays distinguishable from "played yesterday" (the
    form=None ambiguity that made the 27-29 Dec NBA freezes unauditable).
    """

    def last_played(team: str) -> date | None:
        days = [row.day for row in rows if row.day <= reference and team in (_team(row, "home"), _team(row, "away"))]
        return max(days) if days else None

    home_last, away_last = last_played(home), last_played(away)
    return (
        (reference - home_last).days if home_last is not None else None,
        (reference - away_last).days if away_last is not None else None,
    )


def _rest_elo(rows: list[Fixture], reference: date, home: str, away: str, spec: WinnerSpec) -> float:
    if not spec.rest_elo_per_day:
        return 0.0
    home_days, away_days = _rest_days(rows, reference, home, away)
    if home_days is None or away_days is None:
        return 0.0
    cap = spec.rest_cap_days
    return max(-cap, min(cap, home_days - away_days)) * spec.rest_elo_per_day


def _baseline(rows: list[Fixture], reference: date, sport: str) -> dict[str, float]:
    counts = {"home": 1.0, "away": 1.0}
    if sport == "nfl":
        counts["draw"] = 1.0
    for row in rows:
        assert row.score is not None
        key = _winner(row.score)
        if key in counts:
            counts[key] += _weight(row.day, reference, SPECS[sport].half_life_days)
    total = sum(counts.values())
    return {key: value / total for key, value in counts.items()}


def _points(rows: list[Fixture], team: str, reference: date, sport: str) -> float:
    spec = SPECS[sport]
    points = weighted = 0.0
    for row in rows:
        assert row.score is not None
        if _team(row, "home") == team:
            points += _weight(row.day, reference, spec.half_life_days) * row.score[0]
            weighted += _weight(row.day, reference, spec.half_life_days)
        elif _team(row, "away") == team:
            points += _weight(row.day, reference, spec.half_life_days) * row.score[1]
            weighted += _weight(row.day, reference, spec.half_life_days)
    if not weighted:
        return 0.0
    league = sum(_weight(row.day, reference, spec.half_life_days) * (row.score[0] + row.score[1]) / 2 for row in rows) / sum(_weight(row.day, reference, spec.half_life_days) for row in rows)
    return (points + spec.points_prior * league) / (weighted + spec.points_prior)


def _total_stats(rows: list[Fixture], reference: date, sport: str) -> tuple[float, float, float]:
    weights, totals, margins = [], [], []
    for row in rows:
        assert row.score is not None
        weights.append(_weight(row.day, reference, SPECS[sport].half_life_days))
        totals.append(row.score[0] + row.score[1])
        margins.append(row.score[0] - row.score[1])
    total_weight = sum(weights)
    mean_total = sum(weight * value for weight, value in zip(weights, totals)) / total_weight
    mean_margin = sum(weight * value for weight, value in zip(weights, margins)) / total_weight
    var_total = sum(weight * (value - mean_total) ** 2 for weight, value in zip(weights, totals)) / total_weight
    var_margin = sum(weight * (value - mean_margin) ** 2 for weight, value in zip(weights, margins)) / total_weight
    covariance = sum(weight * (t - mean_total) * (m - mean_margin) for weight, t, m in zip(weights, totals, margins)) / total_weight
    rho = covariance / math.sqrt(var_total * var_margin) if var_total > 0 and var_margin > 0 else 0.0
    rho *= len(rows) / (len(rows) + 50)
    return mean_total, math.sqrt(var_total), max(-0.5, min(0.7, rho))


def _reference_line(mean_total: float) -> float:
    """Reference total line from a mean total: floored to .5 (never pushes)."""
    return math.floor(mean_total) + 0.5


def _reference_total_line(rows: list[Fixture], reference: date, sport: str) -> float:
    """Point-in-time reference line from the same weighted history as _total_stats."""
    return _reference_line(_total_stats(rows, reference, sport)[0])


def _copula_probability(lo: float | None, hi: float | None, rho: float, threshold: float) -> float:
    """P(lo < X < hi and Y > threshold) for standard normal (X, Y) with correlation rho."""
    if abs(rho) < 1e-12:
        p_x = (_ND.cdf(hi) if hi is not None else 1.0) - (_ND.cdf(lo) if lo is not None else 0.0)
        return p_x * (1 - _ND.cdf(threshold))
    start = lo if lo is not None else hi - 10.0
    stop = hi if hi is not None else lo + 10.0
    scale = math.sqrt(1 - rho * rho)
    steps = 200
    width = (stop - start) / steps
    total = 0.0
    for index in range(steps + 1):
        x = start + index * width
        weight = 0.5 if index in (0, steps) else 1.0
        total += weight * math.exp(-0.5 * x * x) * _ND.cdf((rho * x - threshold) / scale)
    return total * width / math.sqrt(2 * math.pi)


def _combo_baseline(rows: list[Fixture], reference: date, sport: str) -> dict[str, float]:
    line = _reference_total_line(rows, reference, sport)
    suffix = f"{line:g}"
    sides = ("home", "away", "draw") if sport == "nfl" else ("home", "away")
    counts = {f"{side} & {kind} {suffix}": 1.0 for side in sides for kind in ("Over", "Under")}
    for row in rows:
        assert row.score is not None
        side = "home" if row.score[0] > row.score[1] else "away" if row.score[1] > row.score[0] else "draw"
        kind = "Over" if row.score[0] + row.score[1] > line else "Under"
        counts[f"{side} & {kind} {suffix}"] += _weight(row.day, reference, SPECS[sport].half_life_days)
    total = sum(counts.values())
    return {key: value / total for key, value in counts.items()}


def _combo_probabilities(rows: list[Fixture], reference: date, sport: str, probabilities: dict[str, float], expected_total: float) -> dict[str, dict[str, float]]:
    config = SPORTS[sport]
    mean_total, sd_total, rho = _total_stats(rows, reference, sport)
    line = _reference_line(mean_total)
    sd_total = max(sd_total, config.total_sd_floor)
    p_over = _ND.cdf((expected_total - line) / sd_total)
    p_home = probabilities["home"]
    p_away = probabilities["away"]
    clamped_home = min(max(p_home, 1e-9), 1 - 1e-9)
    clamped_over = min(max(p_over, 1e-9), 1 - 1e-9)
    home_threshold = _ND.inv_cdf(1 - clamped_home)
    away_threshold = _ND.inv_cdf(clamped_home)
    over_threshold = _ND.inv_cdf(1 - clamped_over)
    home_over = min(max(_copula_probability(home_threshold, None, rho, over_threshold), 0.0), p_home)
    away_over = min(max(_copula_probability(None, away_threshold, rho, over_threshold), 0.0), p_away)
    suffix = f"{line:g}"
    selections = {
        f"home & Over {suffix}": home_over,
        f"away & Over {suffix}": away_over,
        f"home & Under {suffix}": p_home - home_over,
        f"away & Under {suffix}": p_away - away_over,
    }
    if "draw" in probabilities:
        p_draw = probabilities["draw"]
        draw_over = min(max(_copula_probability(away_threshold, home_threshold, rho, over_threshold), 0.0), p_draw)
        selections[f"draw & Over {suffix}"] = draw_over
        selections[f"draw & Under {suffix}"] = p_draw - draw_over
    return {"winner_total": selections}


def _combo_threshold(sport: str, market: str, calibration: Calibration | None) -> float:
    """Nominal combo probability gate, relaxed only on active calibration evidence (mirrors soccer)."""
    if calibration is None:
        return COMBO_MIN_PROBABILITY
    curve = calibration.curve(sport, market)
    if curve is None or not curve.active:
        return COMBO_MIN_PROBABILITY
    mapped = calibration.probability(sport, market, COMBO_MIN_PROBABILITY)
    return max(COMBO_ADAPTIVE_FLOOR, min(COMBO_MIN_PROBABILITY, mapped))


def combo_candidate(value: Forecast, sport: str) -> dict | None:
    """Best winner_total candidate by edge (diagnostic for no-pick fixtures).

    winner_total has never frozen a pick in production; this makes every
    near-miss self-describing in the report instead of a bare gate failure,
    so live runs accumulate evidence on whether candidates or gates bind.
    """
    probabilities = value.probabilities.get("winner_total") or {}
    baselines = value.baseline.get("winner_total") or {}
    best: dict | None = None
    for selection, probability in probabilities.items():
        if selection not in baselines:
            continue
        edge = probability - baselines[selection]
        if best is None or (edge, probability) > (best["edge"], best["probability"]):
            best = {"selection": selection, "probability": probability, "baseline": baselines[selection], "edge": edge}
    if best is not None:
        best["threshold"] = _combo_threshold(sport, "winner_total", value.calibration)
    return best


def forecast(fixture: Fixture, history: Iterable[Fixture], as_of_day: date | None = None, calibration: Calibration | None = None, spec: WinnerSpec | None = None) -> Forecast | None:
    sport = league_sport(fixture.league)
    if sport not in SPORTS:
        raise ValueError(f"winner model does not support sport: {sport}")
    reference = min(fixture.day, as_of_day) if as_of_day else fixture.day
    rows = sorted((row for row in prior_results(history, reference) if row.league == fixture.league), key=lambda row: (row.day, row.kickoff.isoformat() if row.kickoff else "", row.fixture_id))
    if len(rows) < MIN_LEAGUE:
        return None
    ratings, games = _ratings(rows, reference, sport)
    home, away = _team(fixture, "home"), _team(fixture, "away")
    if min(games.get(home, 0), games.get(away, 0)) < SPORTS[sport].min_team_games:
        return None
    # ``spec`` override exists for the rest ablation harness (and tests);
    # production callers pass nothing and get the registered spec.
    spec = spec or SPECS[sport]
    home_rating = ratings.get(home, 1500.0)
    away_rating = ratings.get(away, 1500.0)
    form_ratings, form_games = _form_ratings(rows, reference, sport)
    blend_weight = 0.0
    if form_games.get(home, 0) and form_games.get(away, 0):
        confidence = min(1.0, min(form_games[home], form_games[away]) / spec.form_games)
        blend_weight = spec.max_form_blend * confidence

        def shrunk_form(team: str) -> float:
            played = form_games.get(team, 0)
            return 1500.0 + (form_ratings.get(team, 1500.0) - 1500.0) * played / (played + spec.form_prior)

        home_rating = (1 - blend_weight) * home_rating + blend_weight * shrunk_form(home)
        away_rating = (1 - blend_weight) * away_rating + blend_weight * shrunk_form(away)
    rest_days_home, rest_days_away = _rest_days(rows, reference, home, away)
    rest_elo = 0.0 if fixture.neutral_site else _rest_elo(rows, reference, home, away, spec)
    advantage = (0.0 if fixture.neutral_site else SPORTS[sport].home_advantage) + rest_elo
    home_probability = 1 / (1 + 10 ** ((away_rating - home_rating - advantage) / 400))
    baseline = _baseline(rows, reference, sport)
    probabilities = {"home": home_probability, "away": 1 - home_probability}
    if sport == "nfl":
        draw = baseline["draw"]
        probabilities = {"home": home_probability * (1 - draw), "away": (1 - home_probability) * (1 - draw), "draw": draw}
    home_venue = sum(_team(row, "home") == home for row in rows)
    away_venue = sum(_team(row, "away") == away for row in rows)
    expected_home = _points(rows, home, reference, sport)
    expected_away = _points(rows, away, reference, sport)
    raw = {"winner": probabilities}
    baselines = {"winner": baseline}
    if sport in SPORTS:
        raw.update(_combo_probabilities(rows, reference, sport, probabilities, expected_home + expected_away))
        baselines["winner_total"] = _combo_baseline(rows, reference, sport)
    adjusted = calibration.transform(sport, raw) if calibration else raw
    form = None
    if blend_weight or rest_elo or (rest_days_home is not None and rest_days_away is not None):
        # Explicit rest evidence even when the term is zero (equal rest or a
        # spec with rest_elo_per_day == 0): rest_elo 0.0 alone cannot tell
        # "equal rest" from "rest not computed" (factor programme F5).
        form = {"blend_weight": blend_weight, "window_days": spec.form_window_days, "half_life_days": spec.form_half_life, "rest_elo": rest_elo, "rest_days_home": rest_days_home, "rest_days_away": rest_days_away, "rest_delta_days": (rest_days_home - rest_days_away) if rest_days_home is not None and rest_days_away is not None else None, "home_recent_games": form_games.get(home, 0), "away_recent_games": form_games.get(away, 0)}
    return Forecast(adjusted, baselines, expected_home, expected_away, 0.0, len(rows), home_venue, away_venue, games[home], games[away], raw, calibration, form=form)


def calibrated_forecast(value: Forecast, sport: str, calibration: Calibration | None) -> Forecast:
    if calibration is None:
        return value
    raw = value.raw_probabilities or value.probabilities
    return replace(value, probabilities=calibration.transform(sport, raw), raw_probabilities=raw, calibration=calibration)


def pick(value: Forecast | None, calibration: Calibration | None = None, sport: str | None = None) -> Pick | None:
    if value is None:
        return None
    sport = sport or ("nfl" if "draw" in value.probabilities["winner"] else "nba")
    if calibration is not None:
        value = calibrated_forecast(value, sport, calibration)
    calibration = value.calibration
    choices = []
    gates = (("winner", MIN_PROBABILITY, MIN_EDGE), ("winner_total", None, COMBO_MIN_EDGE))
    for market, nominal, gate_edge in gates:
        market_probabilities = value.probabilities.get(market)
        market_baseline = value.baseline.get(market)
        if not market_probabilities or market_baseline is None:
            continue
        threshold = nominal if nominal is not None else _combo_threshold(sport, market, calibration)
        for selection, probability in market_probabilities.items():
            if selection not in market_baseline:
                continue
            edge = probability - market_baseline[selection]
            if probability >= threshold and edge >= gate_edge:
                choices.append((edge, probability, market, selection, threshold))
    if not choices:
        return None
    edge, probability, market, selection, threshold = max(choices, key=lambda item: (item[0], item[1]))
    baseline = value.baseline[market]
    raw = (value.raw_probabilities or value.probabilities)[market][selection]
    info = calibration.selection_info(sport, market, raw, probability) if calibration else None
    adjusted = bool(info and info["applied"])
    reasons = [
        f"{value.league_games} prior league results; team samples {value.home_total_games} and {value.away_total_games}",
        f"{SPECS[sport].half_life_days:g}-day weighted {sport.upper()} Elo brain; home advantage and score margin; expected points {value.expected_home:.1f} / {value.expected_away:.1f}",
        f"Model {probability:.1%} versus {baseline[selection]:.1%} prior league baseline; edge {edge:.1%} ({'calibrated from historical outcomes; experimental' if adjusted else 'not calibrated'})",
    ]
    form_evidence = value.form or {}
    if form_evidence.get("blend_weight"):
        reasons.append(f"Dynamic recent-form blend {form_evidence['blend_weight']:.1%} ({form_evidence['window_days']}-day window, {form_evidence['half_life_days']:g}-day decay; recent games {form_evidence['home_recent_games']} / {form_evidence['away_recent_games']}); rest adjustment {form_evidence.get('rest_elo', 0.0):+.1f} Elo.")
    if market in WINNER_COMBO_MARKETS:
        reasons.append(f"Winner combined with total points: expected total {value.expected_home + value.expected_away:.1f} versus line {selection.rsplit(' ', 1)[-1]}; joint probability from a Gaussian copula fitted to league history.")
    if market in WINNER_COMBO_MARKETS and threshold < COMBO_MIN_PROBABILITY:
        reasons.append(f"Calibration-adaptive probability gate: effective {threshold:.1%} versus nominal {COMBO_MIN_PROBABILITY:.1%} for {market}; the calibrated baseline-edge gate is unchanged.")
    if adjusted:
        reasons.append(f"Raw model {raw:.1%}; reliability adjustment {info['adjustment_pp']:+.1f} pp")
    return Pick(market, selection, probability, baseline[selection], edge, reasons, raw, info)


def calibration_observations(fixtures: Iterable[Fixture], sport: str, as_of_day: date | None = None, *, include_as_of: bool = False) -> list[Observation]:
    return historical_observations(fixtures, sport, forecast, _outcome, as_of_day, include_as_of=include_as_of)


def benchmark(fixtures: Iterable[Fixture], as_of_day: date | None = None, observations: list[Observation] | None = None, calibration_cache: dict | None = None) -> dict:
    rows = sorted((row for row in fixtures if row.status == "finished" and row.score is not None and (as_of_day is None or row.day <= as_of_day)), key=lambda row: (row.day, row.fixture_id))
    sport = league_sport(rows[0].league) if rows else "nba"
    observations = calibration_observations(rows, sport, as_of_day, include_as_of=True) if observations is None else observations
    cache = calibration_cache if calibration_cache is not None else {}
    totals = {"model": 0.0, "raw": 0.0, "baseline": 0.0, "n": 0}
    selected = {"model": 0.0, "raw": 0.0, "baseline": 0.0, "n": 0, "wins": 0}
    raw_selected = {"model": 0.0, "raw": 0.0, "baseline": 0.0, "n": 0, "wins": 0}
    calibration_diffs: dict[date, list[float]] = defaultdict(list)
    n_selections = 0
    for fixture in rows:
        assert fixture.score is not None
        value = forecast(fixture, rows)
        if value is None:
            continue
        key = (sport, fixture.day)
        if key not in cache:
            cache[key] = Calibration.fit(observations, sports=(sport,), before_day=fixture.day, as_of=datetime.combine(fixture.day, time.min, SAST))
        calibrated = calibrated_forecast(value, sport, cache[key])
        n_selections = len(value.probabilities["winner"])
        calibrated_brier = sum((probability - int(winner_outcome(selection, fixture.score))) ** 2 for selection, probability in calibrated.probabilities["winner"].items())
        raw_brier = sum((probability - int(winner_outcome(selection, fixture.score))) ** 2 for selection, probability in value.probabilities["winner"].items())
        totals["model"] += calibrated_brier
        totals["raw"] += raw_brier
        calibration_diffs[fixture.day].append(calibrated_brier - raw_brier)
        totals["baseline"] += sum((probability - int(winner_outcome(selection, fixture.score))) ** 2 for selection, probability in value.baseline["winner"].items())
        totals["n"] += 1
        for choice, record in ((pick(calibrated, sport=sport), selected), (pick(value, sport=sport), raw_selected)):
            if choice:
                actual = int(_outcome(choice.market, choice.selection, fixture.score))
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

    def calibration_monitor() -> dict:
        """PR-2026-12-31-01 (see segments.CALIBRATION_HARM_MONITOR): paired
        calibrated−raw summed-Brier delta with day-cluster CI. Renders
        continuously; review_triggered follows the registered rule."""
        from .segments import CALIBRATION_HARM_MIN_N, CALIBRATION_HARM_MONITOR

        flat = [value for day in sorted(calibration_diffs) for value in calibration_diffs[day]]
        selections = n_selections or 2
        bar = summed_min_interesting_brier_delta(selections)
        if not flat:
            return {
                "id": CALIBRATION_HARM_MONITOR.id,
                "scope": f"{sport}:winner",
                "n": 0,
                "mean_brier_delta_calibrated_minus_raw": None,
                "ci95": None,
                "bar_summed": bar,
                "bar_per_selection": MIN_INTERESTING_BRIER_DELTA_PER_SELECTION,
                "selections_per_fixture": selections,
                "brier_scale": BRIER_SCALE,
                "min_n": CALIBRATION_HARM_MIN_N,
                "review_triggered": False,
            }
        rng = random.Random(REST_ABLATION_BOOTSTRAP_SEED)
        low, high = _cluster_bootstrap_ci(calibration_diffs, rng)
        mean = sum(flat) / len(flat)
        return {
            "id": CALIBRATION_HARM_MONITOR.id,
            "scope": f"{sport}:winner",
            "n": len(flat),
            "mean_brier_delta_calibrated_minus_raw": round(mean, 6),
            "ci95": [round(low, 6), round(high, 6)],
            "bar_summed": bar,
            "bar_per_selection": MIN_INTERESTING_BRIER_DELTA_PER_SELECTION,
            "selections_per_fixture": selections,
            "brier_scale": BRIER_SCALE,
            "min_n": CALIBRATION_HARM_MIN_N,
            "review_triggered": bool(mean >= bar and low > 0 and len(flat) >= CALIBRATION_HARM_MIN_N),
        }

    result = {"winner": summary(totals), "calibration_monitor": calibration_monitor()}
    for key, record in (("selected", selected), ("raw_selected", raw_selected)):
        result[key] = summary(record)
        result[key]["wins"] = record["wins"]
        result[key]["hit_rate"] = round(record["wins"] / record["n"], 4) if record["n"] else None
    return result


# Brier scale convention (pinned 2026-12-30): _winner_brier SUMS squared
# errors over selections, so ablation/monitor deltas for winner markets
# live on the summed scale (coinflip baseline = 0.5 for 2 selections,
# 2/3 for soccer 1x2). Registered promotion bars are per-selection
# (0.0015); every comparison against a summed delta must multiply by
# the selection count. A movable bar is exactly what the protocol
# forbids — the convention is pinned here and stated in every output.
MIN_INTERESTING_BRIER_DELTA_PER_SELECTION = 0.0015
BRIER_SCALE = "summed over selections per fixture"


def summed_min_interesting_brier_delta(selections: int) -> float:
    """Per-selection promotion bar restated on the summed-Brier scale:
    bar_summed = 0.0015 × selections_per_fixture — 0.003 for 2-selection
    winner markets, 0.0045 for 3-selection 1x2, 0.006 for 4-selection
    combos. Never compare a summed delta against the bare 0.0015."""
    return MIN_INTERESTING_BRIER_DELTA_PER_SELECTION * selections


REST_ABLATION_MIN_INTERESTING_BRIER_DELTA = summed_min_interesting_brier_delta(2)
REST_ABLATION_BOOTSTRAP_ITERATIONS = 2000
REST_ABLATION_BOOTSTRAP_SEED = 13
REST_ABLATION_SPORTS = ("nba", "nhl")
REST_ABLATION_MIN_N = 30


def _winner_brier(probabilities: dict[str, float], score: tuple[int, int]) -> float:
    """Summed over selections (see Brier scale convention above)."""
    return sum((probability - int(winner_outcome(selection, score))) ** 2 for selection, probability in probabilities.items())


def _cluster_bootstrap_ci(diffs_by_day: dict[date, list[float]], rng: random.Random) -> tuple[float, float]:
    """Mean-difference CI resampling whole days (fixtures sharing a day
    share rest conditions and slate-wide shocks, so they are not
    independent observations)."""
    days = sorted(diffs_by_day)
    means: list[float] = []
    for _ in range(REST_ABLATION_BOOTSTRAP_ITERATIONS):
        sample: list[float] = []
        for _ in range(len(days)):
            sample.extend(diffs_by_day[rng.choice(days)])
        means.append(sum(sample) / len(sample))
    means.sort()
    low = means[int(0.025 * len(means))]
    high = means[min(len(means) - 1, int(0.975 * len(means)))]
    return low, high


def _ablation_arm(diffs_by_day: dict[date, list[float]], rng: random.Random) -> dict:
    flat = [value for day in sorted(diffs_by_day) for value in diffs_by_day[day]]
    if not flat:
        return {"mean_brier_delta": None, "ci95": None}
    low, high = _cluster_bootstrap_ci(diffs_by_day, rng)
    return {
        "mean_brier_delta": round(sum(flat) / len(flat), 6),
        "ci95": [round(low, 6), round(high, 6)],
    }


def rest_ablation(fixtures: Iterable[Fixture]) -> dict:
    """Walk-forward rest-term ablation (pre-registered, PR-2026-12-30-02).

    Three arms per sport on the same finished fixtures, raw winner
    probabilities, paired per-fixture Brier differences against the
    registered spec: ``baseline`` (registered cap), ``rest_off``
    (``rest_elo_per_day=0``) and ``rest_cap3`` (cap widened from 2 to
    3 days). CIs come from a day-cluster bootstrap (seeded, 2000
    resamples). The rest row of the factor matrix flips only under
    the pre-registered rule: ``rest_off`` worsening Brier by at least
    ``REST_ABLATION_MIN_INTERESTING_BRIER_DELTA`` with its CI excluding
    0 in BOTH sports, or ``rest_cap3`` improving it by at least that
    much with its CI excluding 0 in the NBA. Anything else leaves the
    registered spec untouched — this harness never retunes on its own.
    """
    rows_by_sport: dict[str, list[Fixture]] = defaultdict(list)
    for row in fixtures:
        if row.status == "finished" and row.score is not None:
            sport = league_sport(row.league)
            if sport in REST_ABLATION_SPORTS:
                rows_by_sport[sport].append(row)
    sports: dict[str, dict] = {}
    for sport in REST_ABLATION_SPORTS:
        rows = sorted(rows_by_sport.get(sport, []), key=lambda row: (row.day, row.fixture_id))
        base = SPECS[sport]
        arms = {
            "baseline": base,
            "rest_off": replace(base, rest_elo_per_day=0.0),
            "rest_cap3": replace(base, rest_cap_days=3),
        }
        diffs: dict[str, dict[date, list[float]]] = {"rest_off": defaultdict(list), "rest_cap3": defaultdict(list)}
        n = 0
        for fixture in rows:
            assert fixture.score is not None
            briers: dict[str, float] = {}
            for name, spec in arms.items():
                value = forecast(fixture, rows, spec=spec)
                if value is None:
                    break
                briers[name] = _winner_brier(value.probabilities["winner"], fixture.score)
            if len(briers) != len(arms):
                continue
            diffs["rest_off"][fixture.day].append(briers["rest_off"] - briers["baseline"])
            diffs["rest_cap3"][fixture.day].append(briers["rest_cap3"] - briers["baseline"])
            n += 1
        rng = random.Random(REST_ABLATION_BOOTSTRAP_SEED)
        sports[sport] = {
            "n": n,
            "arms": list(arms),
            **{arm: _ablation_arm(diffs[arm], rng) for arm in ("rest_off", "rest_cap3")},
        }

    def worsens(arm_result: dict) -> bool:
        return (
            arm_result["mean_brier_delta"] is not None
            and arm_result["ci95"] is not None
            and arm_result["mean_brier_delta"] >= REST_ABLATION_MIN_INTERESTING_BRIER_DELTA
            and arm_result["ci95"][0] > 0
        )

    def improves(arm_result: dict) -> bool:
        return (
            arm_result["mean_brier_delta"] is not None
            and arm_result["ci95"] is not None
            and arm_result["mean_brier_delta"] <= -REST_ABLATION_MIN_INTERESTING_BRIER_DELTA
            and arm_result["ci95"][1] < 0
        )

    sufficient = {sport: sports[sport]["n"] >= REST_ABLATION_MIN_N for sport in REST_ABLATION_SPORTS}
    both_rest_off_worse = all(worsens(sports[sport]["rest_off"]) for sport in REST_ABLATION_SPORTS) and all(sufficient.values())
    cap3_better = improves(sports["nba"]["rest_cap3"]) and sufficient["nba"]
    flip = both_rest_off_worse or cap3_better
    if flip:
        verdict = "flip_rest_row: rest term is load-bearing (see sports); human spec change still required"
    elif not any(sufficient.values()):
        verdict = "insufficient coverage: fewer than 30 forecastable finished fixtures per sport"
    else:
        verdict = "rest row unchanged: no arm met the pre-registered flip rule"
    return {
        "min_interesting_brier_delta": REST_ABLATION_MIN_INTERESTING_BRIER_DELTA,
        "min_interesting_brier_delta_per_selection": MIN_INTERESTING_BRIER_DELTA_PER_SELECTION,
        "brier_scale": BRIER_SCALE,
        "bootstrap_iterations": REST_ABLATION_BOOTSTRAP_ITERATIONS,
        "bootstrap_seed": REST_ABLATION_BOOTSTRAP_SEED,
        "sports": sports,
        "flip_rest_row": flip,
        "verdict": verdict,
    }


GATE_CALIBRATION_GATE = 0.65
GATE_CALIBRATION_SPORTS = ("nba", "nhl")


def gate_calibration_replay(fixtures: Iterable[Fixture], gate: float = GATE_CALIBRATION_GATE) -> dict:
    """Four-arm replay: hit-rate gate (≥ ``gate`` on the favoured side)
    crossed with calibration on/off, on walk-forward replay (registered
    with PR-2026-12-31-01 as the decision-relevant comparison for any
    calibration promotion). Gated arms select on their own probability
    source, so the two gated subsets differ — reported, not hidden.
    Full-population arms are the calibration monitor's paired delta;
    gated arms answer what the ticket product actually depends on.
    Cross arms score one probability source on the other source's gated
    subset — ``calibrated_gated_raw_scored`` is the decision-critical
    fixed-subset line (raw scored on the picks calibration actually
    makes); gated-vs-gated arms alone must never be read as the product
    comparison, because their subsets differ.
    """
    rows_by_sport: dict[str, list[Fixture]] = defaultdict(list)
    for row in fixtures:
        if row.status == "finished" and row.score is not None:
            sport = league_sport(row.league)
            if sport in GATE_CALIBRATION_SPORTS:
                rows_by_sport[sport].append(row)
    sports: dict[str, dict] = {}
    for sport in GATE_CALIBRATION_SPORTS:
        rows = sorted(rows_by_sport.get(sport, []), key=lambda row: (row.day, row.fixture_id))
        observations = calibration_observations(rows, sport, include_as_of=True)
        cache: dict[tuple[str, date], Calibration] = {}
        arms: dict[str, dict] = {
            name: {"n": 0, "wins": 0, "brier": 0.0}
            for name in ("gated_calibrated", "gated_raw", "calibrated_gated_raw_scored", "raw_gated_calibrated_scored", "full_calibrated", "full_raw")
        }
        for fixture in rows:
            assert fixture.score is not None
            value = forecast(fixture, rows)
            if value is None:
                continue
            key = (sport, fixture.day)
            if key not in cache:
                cache[key] = Calibration.fit(observations, sports=(sport,), before_day=fixture.day, as_of=datetime.combine(fixture.day, time.min, SAST))
            calibrated = calibrated_forecast(value, sport, cache[key])
            cal_probs = calibrated.probabilities["winner"]
            raw_probs = value.probabilities["winner"]
            cal_favourite = max(cal_probs, key=lambda selection: cal_probs[selection])
            raw_favourite = max(raw_probs, key=lambda selection: raw_probs[selection])
            if cal_probs[cal_favourite] >= gate:
                record = arms["calibrated_gated_raw_scored"]
                record["n"] += 1
                record["wins"] += int(winner_outcome(cal_favourite, fixture.score))
                record["brier"] += _winner_brier(raw_probs, fixture.score)
            if raw_probs[raw_favourite] >= gate:
                record = arms["raw_gated_calibrated_scored"]
                record["n"] += 1
                record["wins"] += int(winner_outcome(raw_favourite, fixture.score))
                record["brier"] += _winner_brier(cal_probs, fixture.score)
            for name, probabilities, gated in (
                ("gated_calibrated", calibrated.probabilities["winner"], True),
                ("gated_raw", value.probabilities["winner"], True),
                ("full_calibrated", calibrated.probabilities["winner"], False),
                ("full_raw", value.probabilities["winner"], False),
            ):
                favourite = max(probabilities, key=lambda selection: probabilities[selection])
                if gated and probabilities[favourite] < gate:
                    continue
                record = arms[name]
                record["n"] += 1
                record["wins"] += int(winner_outcome(favourite, fixture.score))
                record["brier"] += _winner_brier(probabilities, fixture.score)
        summary_arms = {}
        for name, record in arms.items():
            n = record["n"]
            summary_arms[name] = {
                "n": n,
                "hit_rate": round(record["wins"] / n, 4) if n else None,
                "mean_brier_summed": round(record["brier"] / n, 6) if n else None,
            }
        sports[sport] = {"n_fixtures": len(rows), "arms": summary_arms}
    return {
        "gate": gate,
        "brier_scale": BRIER_SCALE,
        "sports": sports,
        "note": "gated arms select on their own probability source (calibrated vs raw subsets differ); cross arms score the other source on the same gated subset (fixed-subset comparison); full arms cover every forecastable fixture",
    }
