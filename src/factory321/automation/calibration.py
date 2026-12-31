"""Point-in-time probability reliability and feedback for automation models."""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta

from .source import SAST, Fixture, normalise_team, team_matches
from .sports import SPORTS, league_sport

VERSION = "reliability-full-band"


def compatible_version(value: object) -> bool:
    if value == VERSION:
        return True
    if not isinstance(value, str) or not value.startswith("reliability-"):
        return False
    suffix = value.removeprefix("reliability-")
    return len(suffix) > 1 and suffix[0].isalpha() and suffix[1:].replace(".", "", 1).isdigit()


def compact_summary(summary: object) -> dict:
    """Return the ledger-storable subset of a calibration summary.

    The full summary carries pairwise comparison tables that are diagnostic
    only; persisting them in the append-only ledger every run bloats the
    durable record. ``Calibration.from_summary`` only needs the scope bins,
    counts and provenance fields retained here, so a compacted summary
    restores exactly the same curves.
    """
    if not isinstance(summary, dict):
        return {}
    compact: dict = {}
    for key, value in summary.items():
        if key == "scopes" and isinstance(value, dict):
            scopes = {}
            for scope, data in value.items():
                if not isinstance(data, dict):
                    continue
                scopes[scope] = {
                    field: data[field]
                    for field in ("sport", "market", "status", "fixtures", "observations", "sources", "market_counts", "bins", "restored")
                    if field in data
                }
            compact[key] = scopes
        elif key in ("version", "soccer_model_version", "as_of", "restored_scopes"):
            compact[key] = value
    return compact
MIN_FIXTURES = 20
MIN_BIN = 10
PRIOR_STRENGTH = 10.0
UNKNOWN_SETTLEMENT_GRACE = timedelta(hours=6)
BAND_WIDTH = 10
BIN_COUNT = 100 // BAND_WIDTH + 1
BOUNDARY_FADE_POWER = 4
COMBO_MARKETS = ("1x2_over25", "1x2_btts")
# Totals-combo labels carry the derived line ("1 & Over 3.5") and are
# validated by shape; only the line-free BTTS combo set is constant.
COMBO_SELECTIONS = {"1x2_btts": tuple(f"{result} & {leg}" for result in ("1", "X", "2") for leg in ("Yes", "No"))}
MARKETS = {
    "soccer": ("1x2", "double_chance", "over25", "btts", *COMBO_MARKETS),
    "nba": ("winner", "winner_total"),
    "nfl": ("winner", "winner_total"),
    "nhl": ("winner", "winner_total"),
}
SELECTIONS = {
    "1x2": {"1", "X", "2"}, "double_chance": {"1X", "X2", "12"},
    "over25": set(), "btts": {"Yes", "No"},  # over25 labels carry the derived line; shape-validated below
    **{market: set(selections) for market, selections in COMBO_SELECTIONS.items()},
    "winner": {"home", "away", "draw"},
    # winner_total labels carry the forecast-time derived line (e.g.
    # "home & Over 227.5"); validated by shape in _valid_selection.
    "winner_total": set(),
}


@dataclass(frozen=True)
class Observation:
    sport: str
    market: str
    selection: str
    probability: float
    actual: bool
    fixture_key: str
    day: date
    home: str
    away: str
    kickoff: datetime | None = None
    source: str = "walk_forward"
    settled_at: datetime | None = None
    issued_at: datetime | None = None


@dataclass(frozen=True)
class Bin:
    label: int
    n: int = 0
    wins: int = 0
    probability_sum: float = 0.0

    @property
    def rate(self) -> float | None:
        return self.wins / self.n if self.n else None

    @property
    def eligible(self) -> bool:
        return self.n >= MIN_BIN

    @property
    def adjusted(self) -> float | None:
        if not self.eligible:
            return None
        return (self.wins + PRIOR_STRENGTH * self.label / 100) / (self.n + PRIOR_STRENGTH)

    def summary(self) -> dict:
        mean = self.probability_sum / self.n if self.n else None
        return {
            "label": self.label, "n": self.n, "wins": self.wins,
            "win_rate": round(self.rate, 6) if self.rate is not None else None,
            "mean_probability": round(mean, 6) if mean is not None else None,
            "probability_sum": round(self.probability_sum, 12),
            "calibrated": round(self.adjusted, 6) if self.adjusted is not None else None,
            "observed_error_pp": round((self.rate - mean) * 100, 6) if mean is not None else None,
            "adjustment_pp": round((self.adjusted - self.label / 100) * 100, 6) if self.adjusted is not None else None,
        }


def probability_bin(probability: float) -> int:
    if not _valid_probability(probability):
        raise ValueError("calibration probability must be between 0 and 1")
    # Compare against explicit boundaries: multiplying a value immediately below
    # 0.05 (for example) can round back to 0.5 and incorrectly move it up a band.
    for index in range(BIN_COUNT - 1):
        boundary = (index * BAND_WIDTH + BAND_WIDTH / 2) / 100
        if probability < boundary:
            return index
    return BIN_COUNT - 1


def band_range(index: int) -> tuple[float, float]:
    return max(0.0, (index * BAND_WIDTH - BAND_WIDTH / 2) / 100), min(1.0, (index * BAND_WIDTH + BAND_WIDTH / 2) / 100)


def _valid_probability(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= 1 and math.isfinite(value)


def _timestamp(value: object) -> datetime | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        return datetime.fromisoformat(value)
    raise TypeError("timestamp must be an ISO string or datetime")


def _valid_winner_total_selection(sport: str, selection: str) -> bool:
    """Shape check for winner_total labels carrying a derived line.

    Labels look like "home & Over 227.5": side & kind & a positive .5
    line (integer totals can never push on a .5 line). Draw combos
    exist only in the NFL, the only winner sport with draws.
    """
    try:
        side, leg = (part.strip() for part in selection.split("&", 1))
        kind, line_text = leg.split(None, 1)
        line = float(line_text)
    except (ValueError, AttributeError):
        return False
    if kind not in {"Over", "Under"} or line <= 0 or round(line * 2) % 2 == 0 or abs(line * 2 - round(line * 2)) > 1e-9:
        return False
    if side in {"home", "away"}:
        return True
    return side == "draw" and sport == "nfl"


def _valid_totals_leg(leg: str) -> bool:
    """Shape check for totals labels carrying a derived line ("Over 3.5")."""
    kind, sep, line_text = leg.partition(" ")
    if not sep or kind not in {"Over", "Under"}:
        return False
    try:
        line = float(line_text)
    except ValueError:
        return False
    return line > 0 and round(line * 2) % 2 == 1 and abs(line * 2 - round(line * 2)) <= 1e-9


def _combo_values_complete(market: str, values) -> bool:
    """True when a combo dict holds the full results x legs cartesian set."""
    if market == "1x2_btts":
        return set(values) == set(COMBO_SELECTIONS[market])
    if market != "1x2_over25":
        return False
    legs_by_result: dict[str, set[str]] = {}
    for selection in values:
        parts = selection.split(" & ")
        if len(parts) != 2 or parts[0] not in {"1", "X", "2"} or not _valid_totals_leg(parts[1]):
            return False
        legs_by_result.setdefault(parts[0], set()).add(parts[1])
    if set(legs_by_result) != {"1", "X", "2"}:
        return False
    leg_sets = list(legs_by_result.values())
    return (
        len(values) == 6
        and all(legs == leg_sets[0] for legs in leg_sets)
        and len(leg_sets[0]) == 2
        and len({leg.split(None, 1)[1] for leg in leg_sets[0]}) == 1
    )


def _valid_selection(sport: str, market: str, selection: str) -> bool:
    if not (isinstance(sport, str) and isinstance(market, str) and isinstance(selection, str) and market in MARKETS.get(sport, ())):
        return False
    if market == "winner_total":
        return sport in SPORTS and _valid_winner_total_selection(sport, selection)
    if market == "over25":
        return _valid_totals_leg(selection)
    if market == "1x2_over25":
        parts = selection.split(" & ")
        return len(parts) == 2 and parts[0] in {"1", "X", "2"} and _valid_totals_leg(parts[1])
    return selection in SELECTIONS.get(market, set()) and not (sport in {"nba", "nhl"} and market == "winner" and selection == "draw")


def _ranks(values: dict[int, float]) -> dict[int, int]:
    """Competition ranks: equal rates share a rank; higher rates rank first."""
    result = {}
    previous = None
    rank = 0
    for position, (index, value) in enumerate(sorted(values.items(), key=lambda item: (-round(item[1], 12), item[0])), 1):
        rounded = round(value, 12)
        if rounded != previous:
            rank = position
            previous = rounded
        result[index] = rank
    return result


def _named_event(item: Observation) -> bool:
    return isinstance(item.home, str) and isinstance(item.away, str) and bool(normalise_team(item.home) and normalise_team(item.away))


def _team_identity(left: str, right: str) -> bool:
    left_numbers = set(re.findall(r"\d+", normalise_team(left)))
    right_numbers = set(re.findall(r"\d+", normalise_team(right)))
    if left_numbers and right_numbers and left_numbers != right_numbers:
        return False
    return team_matches(left, right)


def _same_event(left: Observation, right: Observation) -> bool:
    if left.sport != right.sport or left.day != right.day:
        return False
    if left.fixture_key and right.fixture_key:
        if left.fixture_key == right.fixture_key:
            return True
        if left.fixture_key.startswith("espn:") and right.fixture_key.startswith("espn:"):
            if left.fixture_key.rsplit(":", 1)[0] != right.fixture_key.rsplit(":", 1)[0]:
                return False
        elif not left.fixture_key.startswith("espn:") and not right.fixture_key.startswith("espn:"):
            return False
    if not _named_event(left) or not _named_event(right) or not _team_identity(left.home, right.home) or not _team_identity(left.away, right.away):
        return False
    if left.kickoff and right.kickoff and left.kickoff.tzinfo and right.kickoff.tzinfo:
        return abs((left.kickoff - right.kickoff).total_seconds()) <= 15 * 60
    return True


def merge_observations(*groups: Iterable[Observation]) -> list[Observation]:
    """Prefer frozen selected probabilities; count an event/market/selection once."""
    result = []
    by_key = defaultdict(list)
    conflicts = set()
    for group in groups:
        for observation in group:
            if not _valid_probability(observation.probability) or not (observation.fixture_key or _named_event(observation)):
                continue
            candidates = by_key[(observation.sport, observation.day, observation.market, observation.selection)]
            match = next((index for index in candidates if _same_event(result[index], observation)), None)
            if match is None:
                index = len(result)
                result.append(observation)
                candidates.append(index)
                continue
            current = result[match]
            if observation.actual != current.actual:
                conflicts.add(match)
                continue
            if match in conflicts:
                continue
            if observation.source == "frozen" and current.source != "frozen":
                result[match] = observation
            elif observation.source == current.source == "frozen":
                new_time = observation.issued_at if observation.issued_at and observation.issued_at.tzinfo is not None else None
                current_time = current.issued_at if current.issued_at and current.issued_at.tzinfo is not None else None
                if new_time and (not current_time or new_time < current_time):
                    result[match] = observation
    return [observation for index, observation in enumerate(result) if index not in conflicts]


def frozen_raw_probability(row: dict) -> float | None:
    """Prefer unrounded raw audit; an uncalibrated frozen probability is raw."""
    market, selection = row.get("market"), row.get("selection")
    if not isinstance(market, str) or not isinstance(selection, str):
        return None
    raw = row.get("raw_probabilities")
    if isinstance(raw, dict) and isinstance(raw.get(market), dict):
        probability = raw[market].get(selection)
        if _valid_probability(probability):
            return float(probability)
    audit = row.get("calibration") if isinstance(row.get("calibration"), dict) else {}
    for probability in (audit.get("raw_probability"), row.get("raw_probability")):
        if _valid_probability(probability):
            return float(probability)
    probability = row.get("probability")
    if not audit.get("applied") and _valid_probability(probability):
        return float(probability)
    return None


def _score_matches(row: dict, sport: str, market: str, selection: str) -> bool:
    score = row.get("score")
    if score is None:
        return True
    if not isinstance(score, (list, tuple)) or len(score) != 2 or not all(isinstance(value, int) and not isinstance(value, bool) and value >= 0 for value in score):
        return False
    if sport == "soccer":
        from .model import outcome
        actual = outcome(market, selection, tuple(score))
    else:
        from .sports_model import winner_outcome
        actual = winner_outcome(selection, tuple(score))
    return actual == (row.get("result") == "win")


def frozen_observations(records: Iterable[dict], as_of: datetime | None = None) -> list[Observation]:
    """Use only graded, previously frozen raw selections; never rewrite a receipt."""
    if as_of is not None and as_of.tzinfo is None:
        raise ValueError("calibration as-of must include a timezone")
    observations = []
    for row in records:
        if not isinstance(row, dict) or row.get("result") not in ("win", "loss"):
            continue
        league = row.get("league")
        if league is not None and not isinstance(league, str):
            continue
        sport = row.get("sport") or league_sport(league or "")
        market, selection = row.get("market"), row.get("selection")
        if not _valid_selection(sport, market, selection) or not _score_matches(row, sport, market, selection):
            continue
        if sport == "soccer":
            # Picks issued by a superseded soccer model stay in the ledger as
            # live evidence, but their outcomes must not feed calibration for
            # a materially different model version.
            from .model import MODEL_VERSION

            issued_version = row.get("model_version_at_issuance") or row.get("model_version")
            if issued_version is not None and issued_version != MODEL_VERSION:
                continue
        probability = frozen_raw_probability(row)
        if probability is None:
            continue
        try:
            kickoff = _timestamp(row["kickoff_utc"])
            if kickoff is None or kickoff.tzinfo is None:
                continue
            settled_at = _timestamp(row.get("settled_at"))
            issued_at = _timestamp(row.get("issued_at"))
            if issued_at is not None and (issued_at.tzinfo is None or issued_at.astimezone(UTC) >= kickoff.astimezone(UTC)):
                continue
            if settled_at is not None and (settled_at.tzinfo is None or settled_at.astimezone(UTC) < kickoff.astimezone(UTC)):
                continue
        except (KeyError, TypeError, ValueError):
            continue
        if as_of is not None:
            as_of = as_of.astimezone(UTC)
            if issued_at is not None and issued_at.astimezone(UTC) > as_of:
                continue
            if settled_at is not None and settled_at.astimezone(UTC) > as_of:
                continue
            if settled_at is None and (kickoff.astimezone(SAST).date() >= as_of.astimezone(SAST).date() or kickoff.astimezone(UTC) > as_of - UNKNOWN_SETTLEMENT_GRACE):
                continue
            if kickoff.astimezone(UTC) > as_of:
                continue
        fixture_id = row.get("fixture_id")
        key = f"{league}:{fixture_id}" if league and fixture_id is not None and str(fixture_id) else ""
        observation = Observation(
            sport, market, selection, probability, row["result"] == "win", key, kickoff.astimezone(SAST).date(),
            row.get("home", ""), row.get("away", ""), kickoff, "frozen", settled_at, issued_at,
        )
        if key or _named_event(observation):
            observations.append(observation)
    return observations


def historical_observations(
    fixtures: Iterable[Fixture], sport: str, forecast_fn: Callable, outcome_fn: Callable,
    as_of_day: date | None = None, *, include_as_of: bool = False,
) -> list[Observation]:
    """Replay raw forecasts; only earlier dates can train a historical prediction."""
    rows = sorted((row for row in fixtures if row.status == "finished" and row.score is not None and (as_of_day is None or row.day < as_of_day or include_as_of and row.day == as_of_day)), key=lambda row: (row.day, row.kickoff.isoformat() if row.kickoff else "", row.fixture_id))
    prior = defaultdict(list)
    result = []
    for fixture in rows:
        history = [row for row in prior[fixture.league] if row.day < fixture.day]
        prior[fixture.league].append(fixture)
        if not history:
            continue
        value = forecast_fn(fixture, history, as_of_day=fixture.day)
        if value is None:
            continue
        probabilities = value.raw_probabilities or value.probabilities
        assert fixture.score is not None
        for market, selections in probabilities.items():
            if market not in MARKETS.get(sport, ()):
                continue
            for selection, probability in selections.items():
                if not _valid_selection(sport, market, selection) or not _valid_probability(probability):
                    continue
                result.append(Observation(sport, market, selection, float(probability), bool(outcome_fn(market, selection, fixture.score)), fixture.key, fixture.day, fixture.home, fixture.away, fixture.kickoff))
    return result


@dataclass
class Curve:
    sport: str
    market: str
    bins: list[Bin]
    fixtures: int
    sources: dict[str, int]
    market_counts: dict[str, int] | None = None

    @property
    def n(self) -> int:
        return sum(item.n for item in self.bins)

    def _estimate(self, index: int) -> tuple[float, float, str]:
        item = self.bins[index]
        return (item.adjusted, float(item.n), "direct") if item.eligible else (item.label / 100, float(item.n), "raw")

    @property
    def active(self) -> bool:
        return self.fixtures >= MIN_FIXTURES and any(item.eligible for item in self.bins)

    @property
    def expected_calibration_error(self) -> float | None:
        """Weighted mean |observed − mean raw| over populated bins (same formula as summary())."""
        if not self.n:
            return None
        return sum(abs(item.rate - item.probability_sum / item.n) * item.n for item in self.bins if item.n) / self.n

    def ranks(self) -> tuple[dict[int, int], dict[int, int]]:
        if not self.active:
            return {}, {}
        observed = {index: item.rate for index, item in enumerate(self.bins) if item.eligible}
        calibrated = {index: item.adjusted for index, item in enumerate(self.bins) if item.eligible}
        return _ranks(observed), _ranks(calibrated)

    def value(self, probability: float) -> float:
        if not _valid_probability(probability):
            raise ValueError("calibration probability must be between 0 and 1")
        index = probability_bin(probability)
        if not self.active or not self.bins[index].eligible:
            return probability
        center = index * BAND_WIDTH / 100
        anchor = self.bins[index].adjusted
        if probability == center:
            return anchor
        neighbor = index + (1 if probability > center else -1)
        if not 0 <= neighbor < len(self.bins):
            return anchor
        if self.bins[neighbor].eligible:
            fraction = abs(probability - center) * 100 / BAND_WIDTH
            target = self.bins[neighbor].adjusted
        else:
            # Fade to raw at the shared boundary, so unsupported bands remain raw
            # and the transition does not jump at a half-up boundary.
            boundary = (index + neighbor) * BAND_WIDTH / 200
            fraction = (abs(probability - center) * 200 / BAND_WIDTH) ** BOUNDARY_FADE_POWER
            target = boundary
        return max(0.0, min(1.0, anchor * (1 - fraction) + target * fraction))

    def support(self, probability: float) -> float:
        if not self.active:
            return 0.0
        item = self.bins[probability_bin(probability)]
        return float(item.n) if item.eligible else 0.0

    def _band_data(self, index: int, observed_ranks: dict, calibrated_ranks: dict) -> dict:
        item = self.bins[index]
        estimate, support, mode = self._estimate(index)
        data = item.summary()
        data.update(
            range=list(band_range(index)), effective_observations=round(support, 4),
            evidence=mode if self.active else "insufficient_sample",
            calibrated=round(estimate, 6) if self.active and mode == "direct" else None,
            adjustment_pp=data["adjustment_pp"] if self.active else None,
            observed_rank=observed_ranks.get(index), calibrated_rank=calibrated_ranks.get(index),
        )
        return data

    def _comparison(self, lower_index: int, higher_index: int, observed_ranks: dict, calibrated_ranks: dict) -> dict:
        lower, higher = self.bins[lower_index], self.bins[higher_index]
        observed = self.active and lower.eligible and higher.eligible
        difference = round((lower.rate - higher.rate) * 100, 12) if observed else None
        calibrated_difference = round((lower.adjusted - higher.adjusted) * 100, 12) if observed else None
        return {
            "lower_label": lower.label, "higher_label": higher.label,
            "lower": self._band_data(lower_index, observed_ranks, calibrated_ranks), "higher": self._band_data(higher_index, observed_ranks, calibrated_ranks),
            "status": "observed" if observed else "insufficient_sample",
            "direction": "lower_wins_less" if observed and difference < 0 else "lower_wins_more" if observed and difference > 0 else "equal" if observed else "insufficient_sample",
            "calibrated_direction": "lower_less" if observed and calibrated_difference < 0 else "lower_more" if observed and calibrated_difference > 0 else "equal" if observed else "insufficient_sample",
            "observed_difference_pp": round(difference, 6) if difference is not None else None,
            "calibrated_lower": round(lower.adjusted, 6) if observed else None,
            "calibrated_higher": round(higher.adjusted, 6) if observed else None,
            "calibrated_difference_pp": round(calibrated_difference, 6) if calibrated_difference is not None else None,
            "rank_inversion": difference > 0 if observed else None,
            "calibrated_rank_inversion": calibrated_difference > 0 if observed else None,
        }

    def summary(self) -> dict:
        observed_ranks, calibrated_ranks = self.ranks()
        bins = [self._band_data(index, observed_ranks, calibrated_ranks) for index in range(len(self.bins))]
        adjacent = [self._comparison(index, index + 1, observed_ranks, calibrated_ranks) for index in range(len(self.bins) - 1)]
        inversions, calibrated_inversions, pairwise = [], [], []
        for lower_index in range(len(self.bins)):
            for higher_index in range(lower_index + 1, len(self.bins)):
                comparison = self._comparison(lower_index, higher_index, observed_ranks, calibrated_ranks)
                compact = {key: comparison[key] for key in ("lower_label", "higher_label", "status", "direction", "calibrated_direction", "observed_difference_pp", "calibrated_lower", "calibrated_higher", "calibrated_difference_pp", "rank_inversion", "calibrated_rank_inversion")}
                for side in ("lower", "higher"):
                    compact[side] = {key: comparison[side][key] for key in ("n", "wins", "win_rate", "calibrated", "observed_rank", "calibrated_rank")}
                pairwise.append(compact)
                if comparison["rank_inversion"]:
                    inversions.append(comparison)
                if comparison["calibrated_rank_inversion"]:
                    calibrated_inversions.append(comparison)
        comparison = adjacent[5]
        fifty_sixty = {
            "50": comparison["lower"], "60": comparison["higher"],
            "direction": "insufficient_sample" if comparison["direction"] == "insufficient_sample" else "50_wins_less" if comparison["direction"] == "lower_wins_less" else "50_wins_more" if comparison["direction"] == "lower_wins_more" else "equal",
            "observed_difference_pp": comparison["observed_difference_pp"],
            "calibrated_50": comparison["calibrated_lower"], "calibrated_60": comparison["calibrated_higher"],
            "rank_inversion": comparison["rank_inversion"], "calibrated_rank_inversion": comparison["calibrated_rank_inversion"],
        }
        errors = [abs(item.rate - item.probability_sum / item.n) * item.n for item in self.bins if item.n]
        direct_errors = [abs(item.rate - item.probability_sum / item.n) for item in self.bins if item.eligible and self.active]
        return {
            "sport": self.sport, "market": self.market, "status": "active" if self.active else "insufficient_sample",
            "fixtures": self.fixtures, "observations": self.n, "sources": self.sources,
            "market_counts": self.market_counts,
            "bins": bins, "band_comparisons": adjacent, "pairwise_comparisons": pairwise,
            "eligible_pair_count": sum(row["status"] == "observed" for row in pairwise),
            "rank_inversions": inversions, "calibrated_rank_inversions": calibrated_inversions,
            "rank_inversion_count": len(inversions), "calibrated_rank_inversion_count": len(calibrated_inversions),
            "expected_calibration_error": round(sum(errors) / self.n, 6) if self.n else None,
            "max_calibration_error": round(max(direct_errors), 6) if direct_errors else None,
            "supported_bands": sum(item["evidence"] == "direct" for item in bins),
            "direct_bands": sum(item["evidence"] == "direct" for item in bins),
            "observed_bands": sum(item["n"] > 0 for item in bins),
            "ranked_bands": len(observed_ranks), "50_vs_60": fifty_sixty,
        }


class Calibration:
    def __init__(self, curves: dict[tuple[str, str], Curve], restored: set[tuple[str, str]] | None = None):
        self.curves = curves
        self.restored = restored or set()

    @classmethod
    def fit(cls, observations: Iterable[Observation], *, sports: Iterable[str] = MARKETS, before_day: date | None = None, as_of: datetime | None = None) -> Calibration:
        if as_of is not None and as_of.tzinfo is None:
            raise ValueError("calibration as-of must include a timezone")
        if isinstance(sports, str):
            sports = (sports,)
        grouped = defaultdict(list)
        eligible = []
        for item in observations:
            if not _valid_probability(item.probability) or not _valid_selection(item.sport, item.market, item.selection):
                continue
            if before_day is not None and item.day >= before_day:
                continue
            if item.kickoff is not None and item.kickoff.tzinfo is None:
                continue
            if item.source == "frozen" and (item.settled_at is not None and (item.settled_at.tzinfo is None or item.kickoff and item.settled_at.astimezone(UTC) < item.kickoff.astimezone(UTC)) or item.issued_at is not None and (item.issued_at.tzinfo is None or item.kickoff and item.issued_at.astimezone(UTC) >= item.kickoff.astimezone(UTC))):
                continue
            if as_of is not None:
                current = as_of.astimezone(UTC)
                if item.kickoff and item.kickoff.tzinfo is not None and item.kickoff.astimezone(UTC) > current:
                    continue
                if item.source == "frozen":
                    if item.issued_at is not None and item.issued_at.astimezone(UTC) > current:
                        continue
                    if item.settled_at is not None and (item.settled_at.tzinfo is None or item.settled_at.astimezone(UTC) > current or item.kickoff and item.kickoff.tzinfo is not None and item.settled_at.astimezone(UTC) < item.kickoff.astimezone(UTC)):
                        continue
                    if item.settled_at is None and (item.day >= current.astimezone(SAST).date() or item.kickoff and item.kickoff.tzinfo is not None and item.kickoff.astimezone(UTC) > current - UNKNOWN_SETTLEMENT_GRACE):
                        continue
                elif datetime.combine(item.day + timedelta(days=1), time.min, SAST).astimezone(UTC) > current or item.kickoff and item.kickoff.tzinfo is not None and item.kickoff.astimezone(UTC) > current - UNKNOWN_SETTLEMENT_GRACE:
                    continue
            eligible.append(item)
        for item in merge_observations(eligible):
            grouped[(item.sport, item.market)].append(item)
            if item.sport == "soccer" and item.market in MARKETS["soccer"] and item.market not in COMBO_MARKETS:
                grouped[(item.sport, "all")].append(item)
        curves = {}
        for sport in sports:
            markets = MARKETS.get(sport, ()) + (("all",) if sport == "soccer" else ())
            for market in markets:
                items = grouped[(sport, market)]
                values = [[0, 0, 0.0] for _ in range(BIN_COUNT)]
                for item in items:
                    index = probability_bin(item.probability)
                    values[index][0] += 1
                    values[index][1] += int(item.actual)
                    values[index][2] += item.probability
                unique = []
                seen_keys = set()
                by_day = defaultdict(lambda: defaultdict(list))
                for item in items:
                    if item.fixture_key and item.fixture_key in seen_keys:
                        continue
                    source = "espn" if item.fixture_key.startswith("espn:") else "other" if item.fixture_key else "unknown"
                    candidates = by_day[item.day]["unknown"] + by_day[item.day]["other"] + by_day[item.day]["espn"]
                    if any(_same_event(item, previous) for previous in candidates):
                        if item.fixture_key:
                            seen_keys.add(item.fixture_key)
                        continue
                    unique.append(item)
                    by_day[item.day][source].append(item)
                    if item.fixture_key:
                        seen_keys.add(item.fixture_key)
                curves[(sport, market)] = Curve(sport, market, [Bin(index * BAND_WIDTH, *value) for index, value in enumerate(values)], len(unique), dict(Counter(item.source for item in items)), dict(Counter(item.market for item in items)))
        return cls(curves)

    @classmethod
    def from_summary(cls, summary: dict) -> Calibration:
        if not isinstance(summary, dict) or not compatible_version(summary.get("version")) or not isinstance(summary.get("scopes"), dict):
            return cls({})
        curves = {}
        for scope, data in summary["scopes"].items():
            if not isinstance(scope, str) or ":" not in scope or not isinstance(data, dict):
                continue
            sport, market = scope.split(":", 1)
            if sport not in MARKETS or market not in MARKETS[sport] and not (sport == "soccer" and market == "all"):
                continue
            if sport == "soccer":
                from .model import MODEL_VERSION
                # Soccer feedback belongs to the exact model that produced it.
                # A model change (for example the top-band shrink) must
                # not inherit reliability curves fitted to a different raw
                # probability distribution.
                if summary.get("soccer_model_version") != MODEL_VERSION:
                    continue
            bins = data.get("bins")
            if not isinstance(bins, list) or len(bins) != BIN_COUNT:
                continue
            parsed = []
            for index, item in enumerate(bins):
                if not isinstance(item, dict) or item.get("label") != index * BAND_WIDTH:
                    break
                n, wins = item.get("n"), item.get("wins")
                if not isinstance(n, int) or isinstance(n, bool) or not isinstance(wins, int) or isinstance(wins, bool) or not 0 <= wins <= n:
                    break
                mean = item.get("mean_probability")
                probability_sum = item.get("probability_sum")
                if not isinstance(probability_sum, (int, float)) or isinstance(probability_sum, bool) or not math.isfinite(probability_sum) or not 0 <= probability_sum <= n + 1e-9:
                    probability_sum = mean * n if _valid_probability(mean) else index * BAND_WIDTH / 100 * n
                parsed.append(Bin(index * BAND_WIDTH, n, wins, probability_sum))
            if len(parsed) != BIN_COUNT:
                continue
            fixtures = data.get("fixtures")
            total = sum(item.n for item in parsed)
            if not isinstance(fixtures, int) or isinstance(fixtures, bool) or fixtures < 0 or fixtures > total or total and not fixtures:
                continue
            sources = data.get("sources")
            market_counts = data.get("market_counts")
            if isinstance(market_counts, dict):
                market_counts = {key: count for key, count in market_counts.items() if isinstance(key, str) and isinstance(count, int) and not isinstance(count, bool) and count >= 0}
            else:
                market_counts = {market: sum(item.n for item in parsed)} if market in MARKETS[sport] else None
            curves[(sport, market)] = Curve(sport, market, parsed, fixtures, sources if isinstance(sources, dict) else {}, market_counts)
        return cls(curves)

    def with_prior(self, prior: Calibration) -> Calibration:
        curves = dict(self.curves)
        restored = set(self.restored)
        for key, old in prior.curves.items():
            current = curves.get(key)
            if old.active and (current is None or not current.active):
                curves[key] = old
                restored.add(key)
        return Calibration(curves, restored)

    def curve(self, sport: str, market: str) -> Curve | None:
        return self.curves.get((sport, market))

    def effective_curve(self, sport: str, market: str) -> Curve | None:
        curve = self.curve(sport, market)
        if curve and curve.active:
            return curve
        pooled = self.curve(sport, "all") if sport == "soccer" and market not in COMBO_MARKETS else None
        return pooled if pooled and pooled.active else curve

    def probability(self, sport: str, market: str, probability: float) -> float:
        if not _valid_probability(probability):
            raise ValueError("calibration probability must be between 0 and 1")
        curve = self.effective_curve(sport, market)
        return curve.value(probability) if curve else probability

    @staticmethod
    def _normalise(values: dict[str, float]) -> dict[str, float]:
        total = math.fsum(values.values())
        if not total or not all(math.isfinite(value) for value in values.values()):
            return values
        return {key: value / total for key, value in values.items()}

    def _distribution(self, curve: Curve, values: dict[str, float]) -> dict[str, float]:
        supported = {key: curve.support(value) for key, value in values.items() if curve.support(value)}
        if not supported:
            return values
        anchor = min(supported, key=lambda key: (-supported[key], -curve.value(values[key]), -values[key], key))
        target = curve.value(values[anchor])
        others = {key: curve.value(value) if supported.get(key) else value for key, value in values.items() if key != anchor}
        total = math.fsum(others.values())
        if not total:
            return {key: target if key == anchor else (1 - target) / len(others) for key in values} if others else {anchor: target}
        return {key: target if key == anchor else others[key] * (1 - target) / total for key in values}

    def _double_singles(self, curve: Curve, singles: dict[str, float], doubles: dict[str, float], opposite: dict[str, str]) -> dict[str, float]:
        supported = {key: curve.support(value) for key, value in doubles.items() if curve.support(value)}
        if not supported:
            return singles
        anchor = min(supported, key=lambda key: (-supported[key], -curve.value(doubles[key]), -doubles[key], key))
        target = curve.value(doubles[anchor])
        excluded = next(key for key, selection in opposite.items() if selection == anchor)
        others = {key: value for key, value in singles.items() if key != excluded}
        total = math.fsum(others.values())
        if not total:
            return {key: 1 - target if key == excluded else target / len(others) for key in singles}
        return {key: 1 - target if key == excluded else value * target / total for key, value in singles.items()}

    def _binary(self, sport: str, market: str, values: dict[str, float]) -> dict[str, float]:
        curve = self.effective_curve(sport, market)
        if not curve or len(values) != 2:
            return values
        ordered = sorted(values, key=lambda key: (-values[key], -curve.support(values[key]), key))
        supported = {key: curve.support(values[key]) for key in ordered if curve.support(values[key])}
        if not supported:
            return values
        anchor = min(ordered, key=lambda item: (-supported.get(item, 0.0), -values[item], item))
        # Each supported outcome provides evidence for its complement as well.
        targets = [(curve.value(values[key]) if key == anchor else 1 - curve.value(values[key]), support) for key, support in supported.items()]
        probability = math.fsum(target * support for target, support in targets) / math.fsum(supported.values())
        return {item: probability if item == anchor else 1 - probability for item in values}

    def transform(self, sport: str, probabilities: dict[str, dict[str, float]]) -> dict[str, dict[str, float]]:
        if any(not _valid_probability(value) for values in probabilities.values() for value in values.values()):
            raise ValueError("calibration probabilities must be between 0 and 1")
        result = {market: dict(values) for market, values in probabilities.items()}
        if sport == "soccer" and "1x2" in probabilities and "double_chance" in probabilities and set(probabilities["1x2"]) == {"1", "X", "2"} and set(probabilities["double_chance"]) == {"1X", "X2", "12"}:
            singles = probabilities["1x2"]
            doubles = probabilities["double_chance"]
            opposite = {"1": "X2", "X": "12", "2": "1X"}
            direct_single, direct_double = self.curve(sport, "1x2"), self.curve(sport, "double_chance")
            curve_single, curve_double = self.effective_curve(sport, "1x2"), self.effective_curve(sport, "double_chance")
            single_support = sum(curve_single.support(singles[key]) for key in singles) if curve_single else 0.0
            double_support = sum(curve_double.support(doubles[opposite[key]]) for key in singles if opposite[key] in doubles) if curve_double else 0.0
            if direct_single and direct_single.active and not (direct_double and direct_double.active):
                double_support = 0.0
            elif direct_double and direct_double.active and not (direct_single and direct_single.active):
                single_support = 0.0
            if single_support or double_support:
                single_values = self._distribution(curve_single, singles) if single_support else singles
                double_values = self._double_singles(curve_double, singles, doubles, opposite) if double_support else singles
                if single_support and double_support:
                    single_values = {key: (single_values[key] * single_support + double_values[key] * double_support) / (single_support + double_support) for key in singles}
                else:
                    single_values = single_values if single_support else double_values
                result["1x2"] = self._normalise(single_values)
                result["double_chance"] = {"1X": result["1x2"]["1"] + result["1x2"]["X"], "X2": result["1x2"]["X"] + result["1x2"]["2"], "12": result["1x2"]["1"] + result["1x2"]["2"]}
        elif sport == "soccer" and "1x2" in probabilities:
            curve = self.effective_curve(sport, "1x2")
            if curve and any(curve.support(value) for value in probabilities["1x2"].values()):
                result["1x2"] = self._distribution(curve, probabilities["1x2"])
        elif sport == "soccer" and "double_chance" in probabilities:
            curve = self.effective_curve(sport, "double_chance")
            doubles = probabilities["double_chance"]
            if curve and set(doubles) == {"1X", "X2", "12"}:
                singles = {
                    "1": (doubles["1X"] + doubles["12"] - doubles["X2"]) / 2,
                    "X": (doubles["1X"] + doubles["X2"] - doubles["12"]) / 2,
                    "2": (doubles["X2"] + doubles["12"] - doubles["1X"]) / 2,
                }
                if all(value >= -1e-12 for value in singles.values()) and any(curve.support(value) for value in doubles.values()):
                    singles = self._normalise({key: max(0.0, value) for key, value in singles.items()})
                    singles = self._double_singles(curve, singles, doubles, {"1": "X2", "X": "12", "2": "1X"})
                    result["double_chance"] = {"1X": singles["1"] + singles["X"], "X2": singles["X"] + singles["2"], "12": singles["1"] + singles["2"]}
                elif not any(curve.support(value) for value in doubles.values()):
                    result["double_chance"] = dict(doubles)
            elif curve:
                result["double_chance"] = {key: curve.value(value) for key, value in doubles.items()}
        for market in ("over25", "btts") if sport == "soccer" else ():
            if market in probabilities:
                result[market] = self._binary(sport, market, probabilities[market])
        if sport == "soccer":
            from .model import joint_distribution
            for market, binary_market in (("1x2_over25", "over25"), ("1x2_btts", "btts")):
                if market not in probabilities:
                    continue
                values = probabilities[market]
                curve = self.curve(sport, market)
                if curve and curve.active and _combo_values_complete(market, values):
                    values = self._distribution(curve, values)
                if "1x2" in result and binary_market in result and _combo_values_complete(market, values):
                    values = joint_distribution(market, values, result["1x2"], result[binary_market])
                result[market] = values
        if sport in SPORTS and "winner" in probabilities:
            values = probabilities["winner"]
            if len(values) == 2:
                result["winner"] = self._binary(sport, "winner", values)
            else:
                curve = self.effective_curve(sport, "winner")
                if curve and any(curve.support(value) for value in values.values()):
                    result["winner"] = self._distribution(curve, values)
        if sport in SPORTS:
            for market in ("winner_total",):
                if market in probabilities:
                    curve = self.curve(sport, market)
                    if curve and curve.active:
                        result[market] = self._distribution(curve, probabilities[market])
        return result

    def selection_info(self, sport: str, market: str, raw: float, final: float) -> dict:
        if not _valid_probability(raw) or not _valid_probability(final):
            raise ValueError("calibration probabilities must be between 0 and 1")
        effective = self.effective_curve(sport, market)
        linked = []
        if sport == "soccer" and market in {"1x2", "double_chance"}:
            linked = [key for key in ("1x2", "double_chance") if key != market and self.curve(sport, key) and self.curve(sport, key).active]
        elif sport == "soccer" and market in COMBO_MARKETS:
            linked = [key for key in ("1x2", "over25" if market == "1x2_over25" else "btts") if self.curve(sport, key) and self.curve(sport, key).active]
        index = probability_bin(raw)
        _, effective_support, evidence = effective._estimate(index) if effective else (raw, 0.0, "raw")
        direct_target = effective.value(raw) if effective else raw
        direct_applied = abs(direct_target - raw) > 1e-12
        linked_applied = abs(final - direct_target) > 1e-12
        applied = abs(final - raw) > 1e-12
        adjustment_source = "unchanged" if not applied else "direct_and_linked" if direct_applied and linked_applied else "linked" if linked_applied else "direct" if direct_applied else "unchanged"
        observed_ranks, calibrated_ranks = effective.ranks() if effective else ({}, {})
        return {
            "version": VERSION, "scope": f"{sport}:{market}", "status": "active" if effective and effective.active else "insufficient_sample",
            "observations": effective.n if effective else 0, "fixtures": effective.fixtures if effective else 0,
            "bin": index * BAND_WIDTH, "bin_range": list(band_range(index)), "bin_observations": effective.bins[index].n if effective else 0,
            "effective_bin_observations": round(effective_support, 4),
            "evidence": evidence if effective and effective.active else "insufficient_sample",
            "observed_rank": observed_ranks.get(index), "calibrated_rank": calibrated_ranks.get(index),
            "raw_probability": raw, "calibrated_probability": final, "adjustment_pp": round((final - raw) * 100, 6),
            "direct_calibrated_probability": direct_target, "linked_adjustment_pp": round((final - direct_target) * 100, 6),
            "applied": applied, "adjustment_source": adjustment_source, "linked_scopes": linked,
            "fallback_scope": f"{sport}:all" if effective and effective.market == "all" else None,
            "restored": bool(effective and (sport, effective.market) in self.restored),
        }

    def summary(self, as_of: datetime | None = None) -> dict:
        if as_of is not None and as_of.tzinfo is None:
            raise ValueError("calibration as-of must include a timezone")
        from .model import MODEL_VERSION
        scopes = {}
        for (sport, market), curve in self.curves.items():
            data = curve.summary()
            data["restored"] = (sport, market) in self.restored
            scopes[f"{sport}:{market}"] = data
        return {
            "version": VERSION, "method": "full-band 0–100% reliability with 10-point anchors; unsupported bands retain raw, adjacent supported anchors interpolate, and raw forecasts are never trained on their own outcomes",
            **({"soccer_model_version": MODEL_VERSION} if any(sport == "soccer" for sport, _ in self.curves) else {}),
            "band_width": BAND_WIDTH, "bin_count": BIN_COUNT, "probability_range": [0.0, 1.0], "boundary_fade_power": BOUNDARY_FADE_POWER,
            "minimum_fixtures": MIN_FIXTURES, "minimum_bin_observations": MIN_BIN, "prior_strength": PRIOR_STRENGTH,
            "unknown_settlement_grace_hours": int(UNKNOWN_SETTLEMENT_GRACE.total_seconds() // 3600),
            "as_of": as_of.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z") if as_of else None,
            "restored_scopes": [f"{sport}:{market}" for sport, market in sorted(self.restored)], "scopes": scopes,
        }
