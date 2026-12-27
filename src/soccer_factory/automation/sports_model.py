"""Point-in-time, regularised winner probabilities for NBA and NFL."""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import replace
from datetime import date, datetime, time

from .calibration import Calibration, Observation, historical_observations
from .model import Forecast, Pick, prior_results
from .source import SAST, Fixture, normalise_team
from .sports import SPORTS, league_sport

MODEL_VERSION = "espn-winner-v1.0"
MODEL_STATUS = "experimental_unvalidated"
MIN_LEAGUE = 30
HALF_LIFE_DAYS = 120.0
MIN_PROBABILITY = 0.60
MIN_EDGE = 0.05


def _weight(day: date, reference: date) -> float:
    return 0.5 ** (max(0, (reference - day).days) / HALF_LIFE_DAYS)


def _team(row: Fixture, side: str) -> str:
    return normalise_team(row.home if side == "home" else row.away)


def _winner(score: tuple[int, int]) -> str:
    return "home" if score[0] > score[1] else "away" if score[1] > score[0] else "draw"


def winner_outcome(selection: str, score: tuple[int, int]) -> bool:
    if selection not in {"home", "away", "draw"}:
        raise ValueError(f"unknown winner selection {selection!r}")
    return selection == _winner(score)


def _ratings(rows: list[Fixture], reference: date, sport: str) -> tuple[dict[str, float], dict[str, int]]:
    ratings = defaultdict(lambda: 1500.0)
    games = defaultdict(int)
    config = SPORTS[sport]
    for row in rows:
        assert row.score is not None
        home, away = _team(row, "home"), _team(row, "away")
        advantage = 0.0 if row.neutral_site else config.home_advantage
        expected = 1 / (1 + 10 ** ((ratings[away] - ratings[home] - advantage) / 400))
        actual = 1.0 if row.score[0] > row.score[1] else 0.0 if row.score[0] < row.score[1] else 0.5
        margin = abs(row.score[0] - row.score[1])
        multiplier = min(1.5, 1 + math.log1p(margin) / 10)
        weight = _weight(row.day, reference)
        k = (20.0 if sport == "nba" else 24.0) * multiplier * weight
        change = k * (actual - expected)
        ratings[home] += change
        ratings[away] -= change
        games[home] += 1
        games[away] += 1
    return dict(ratings), dict(games)


def _baseline(rows: list[Fixture], reference: date, sport: str) -> dict[str, float]:
    counts = {"home": 1.0, "away": 1.0}
    if sport == "nfl":
        counts["draw"] = 1.0
    for row in rows:
        assert row.score is not None
        key = _winner(row.score)
        if key in counts:
            counts[key] += _weight(row.day, reference)
    total = sum(counts.values())
    return {key: value / total for key, value in counts.items()}


def _points(rows: list[Fixture], team: str, reference: date) -> float:
    points = weighted = 0.0
    for row in rows:
        assert row.score is not None
        if _team(row, "home") == team:
            points += _weight(row.day, reference) * row.score[0]
            weighted += _weight(row.day, reference)
        elif _team(row, "away") == team:
            points += _weight(row.day, reference) * row.score[1]
            weighted += _weight(row.day, reference)
    if not weighted:
        return 0.0
    league = sum(_weight(row.day, reference) * (row.score[0] + row.score[1]) / 2 for row in rows) / sum(_weight(row.day, reference) for row in rows)
    return (points + 4 * league) / (weighted + 4)


def forecast(fixture: Fixture, history: Iterable[Fixture], as_of_day: date | None = None, calibration: Calibration | None = None) -> Forecast | None:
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
    advantage = 0.0 if fixture.neutral_site else SPORTS[sport].home_advantage
    home_probability = 1 / (1 + 10 ** ((ratings.get(away, 1500.0) - ratings.get(home, 1500.0) - advantage) / 400))
    baseline = _baseline(rows, reference, sport)
    probabilities = {"home": home_probability, "away": 1 - home_probability}
    if sport == "nfl":
        draw = baseline["draw"]
        probabilities = {"home": home_probability * (1 - draw), "away": (1 - home_probability) * (1 - draw), "draw": draw}
    home_venue = sum(_team(row, "home") == home for row in rows)
    away_venue = sum(_team(row, "away") == away for row in rows)
    raw = {"winner": probabilities}
    adjusted = calibration.transform(sport, raw) if calibration else raw
    return Forecast(adjusted, {"winner": baseline}, _points(rows, home, reference), _points(rows, away, reference), 0.0, len(rows), home_venue, away_venue, games[home], games[away], raw, calibration)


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
    probabilities, baseline = value.probabilities["winner"], value.baseline["winner"]
    choices = [(probability - baseline[selection], probability, selection) for selection, probability in probabilities.items() if probability >= MIN_PROBABILITY and probability - baseline[selection] >= MIN_EDGE]
    if not choices:
        return None
    edge, probability, selection = max(choices)
    raw = (value.raw_probabilities or value.probabilities)["winner"][selection]
    info = calibration.selection_info(sport, "winner", raw, probability) if calibration else None
    adjusted = bool(info and info["applied"])
    reasons = [
        f"{value.league_games} prior league results; team samples {value.home_total_games} and {value.away_total_games}",
        f"120-day weighted Elo; home advantage and score margin; expected points {value.expected_home:.1f} / {value.expected_away:.1f}",
        f"Model {probability:.1%} versus {baseline[selection]:.1%} prior league baseline; edge {edge:.1%} ({'calibrated from historical outcomes; experimental' if adjusted else 'not calibrated'})",
    ]
    if adjusted:
        reasons.append(f"Raw model {raw:.1%}; reliability adjustment {info['adjustment_pp']:+.1f} pp")
    return Pick("winner", selection, probability, baseline[selection], edge, reasons, raw, info)


def calibration_observations(fixtures: Iterable[Fixture], sport: str, as_of_day: date | None = None, *, include_as_of: bool = False) -> list[Observation]:
    return historical_observations(fixtures, sport, forecast, lambda market, selection, score: winner_outcome(selection, score), as_of_day, include_as_of=include_as_of)


def benchmark(fixtures: Iterable[Fixture], as_of_day: date | None = None, observations: list[Observation] | None = None, calibration_cache: dict | None = None) -> dict:
    rows = sorted((row for row in fixtures if row.status == "finished" and row.score is not None and (as_of_day is None or row.day <= as_of_day)), key=lambda row: (row.day, row.fixture_id))
    sport = league_sport(rows[0].league) if rows else "nba"
    observations = calibration_observations(rows, sport, as_of_day, include_as_of=True) if observations is None else observations
    cache = calibration_cache if calibration_cache is not None else {}
    totals = {"model": 0.0, "raw": 0.0, "baseline": 0.0, "n": 0}
    selected = {"model": 0.0, "raw": 0.0, "baseline": 0.0, "n": 0, "wins": 0}
    raw_selected = {"model": 0.0, "raw": 0.0, "baseline": 0.0, "n": 0, "wins": 0}
    for fixture in rows:
        assert fixture.score is not None
        value = forecast(fixture, rows)
        if value is None:
            continue
        key = (sport, fixture.day)
        if key not in cache:
            cache[key] = Calibration.fit(observations, sports=(sport,), before_day=fixture.day, as_of=datetime.combine(fixture.day, time.min, SAST))
        calibrated = calibrated_forecast(value, sport, cache[key])
        totals["model"] += sum((probability - int(winner_outcome(selection, fixture.score))) ** 2 for selection, probability in calibrated.probabilities["winner"].items())
        totals["raw"] += sum((probability - int(winner_outcome(selection, fixture.score))) ** 2 for selection, probability in value.probabilities["winner"].items())
        totals["baseline"] += sum((probability - int(winner_outcome(selection, fixture.score))) ** 2 for selection, probability in value.baseline["winner"].items())
        totals["n"] += 1
        for choice, record in ((pick(calibrated, sport=sport), selected), (pick(value, sport=sport), raw_selected)):
            if choice:
                actual = int(winner_outcome(choice.selection, fixture.score))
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

    result = {"winner": summary(totals)}
    for key, record in (("selected", selected), ("raw_selected", raw_selected)):
        result[key] = summary(record)
        result[key]["wins"] = record["wins"]
        result[key]["hit_rate"] = round(record["wins"] / record["n"], 4) if record["n"] else None
    return result
