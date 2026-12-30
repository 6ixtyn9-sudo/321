"""Pre-registered factor segments over settled frozen picks.

A ``SegmentSpec`` is a frozen, named subset definition registered in
code before its evidence accumulates (factor programme PR-2026-12-30-01
and PR-2026-12-30-02). ``render_segment`` always reports counts, but
hit rate / mean probability / delta / sigma stay suppressed below
``MIN_N_DISPLAY`` settled picks — a delta on single-digit n is noise,
and counts-only rendering keeps that visible instead of tempting a
tweak. At ``REVIEW_N`` the segment becomes reviewable against its
pre-registered promotion/closure triggers; promotion itself is a
human decision recorded as a versioned rule change, never automatic.

``backed_side`` is the single source of truth for which venue a pick
backs; derivation shadow flags and the factor census both key off it
so the two can never disagree on unknown selection codes.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

MIN_N_DISPLAY = 30
REVIEW_N = 50
HAIRCUT_DEEP_PP = -5.0
HAIRCUT_POSITIVE_PP = 5.0


def _number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def backed_side(row: dict) -> str | None:
    """``"home"``/``"away"`` when the row backs one venue, else None.

    Winner markets use ``home``/``away``; soccer 1x2/double-chance use
    ``1``/``1X``/``2``/``X2``. Everything else (totals, BTTS, draws,
    combos, unknown codes) is not a single backed venue-by-venue side
    and fails safe to None.
    """
    selection = row.get("selection")
    if selection in ("home", "1", "1X"):
        return "home"
    if selection in ("away", "2", "X2"):
        return "away"
    return None


def _stamp_adjustment_pp(row: dict) -> float | None:
    stamp = row.get("ticket") or {}
    return _number(stamp.get("adjustment_pp"))


def _record_adjustment_pp(row: dict) -> float | None:
    probability = _number(row.get("probability"))
    raw = _number(row.get("raw_probability"))
    if probability is None or raw is None:
        return None
    return (probability - raw) * 100


def _backed_rest_delta(row: dict) -> float | None:
    stamp = row.get("ticket") or {}
    rest_home = _number(stamp.get("rest_days_home"))
    rest_away = _number(stamp.get("rest_days_away"))
    side = backed_side(row)
    if rest_home is None or rest_away is None or side is None:
        return None
    return (rest_home - rest_away) if side == "home" else (rest_away - rest_home)


@dataclass(frozen=True)
class SegmentSpec:
    """One pre-registered subset over settled picks (see module docstring)."""

    id: str
    title: str
    predicate: Callable[[dict], bool]


def _haircut_deep_ticket(row: dict) -> bool:
    adjustment = _stamp_adjustment_pp(row)
    return adjustment is not None and adjustment <= HAIRCUT_DEEP_PP


def _haircut_positive_ticket(row: dict) -> bool:
    adjustment = _stamp_adjustment_pp(row)
    return adjustment is not None and adjustment >= HAIRCUT_POSITIVE_PP


def _haircut_deep_all(row: dict) -> bool:
    adjustment = _record_adjustment_pp(row)
    return adjustment is not None and adjustment <= HAIRCUT_DEEP_PP


def _rest_disadvantage(row: dict) -> bool:
    delta = _backed_rest_delta(row)
    return delta is not None and delta <= -1


def _rest_advantage(row: dict) -> bool:
    delta = _backed_rest_delta(row)
    return delta is not None and delta >= 1


SEGMENTS: tuple[SegmentSpec, ...] = (
    SegmentSpec(
        "PR-2026-12-30-01/deep",
        "Calibration haircut \u2264\u22125pp (ticket picks)",
        _haircut_deep_ticket,
    ),
    SegmentSpec(
        "PR-2026-12-30-01/positive",
        "Calibration boost \u2265+5pp (ticket picks)",
        _haircut_positive_ticket,
    ),
    SegmentSpec(
        "PR-2026-12-30-01/all-deep",
        "Calibration haircut \u2264\u22125pp (all picks)",
        _haircut_deep_all,
    ),
    SegmentSpec(
        "PR-2026-12-30-02/rest-disadvantage",
        "Backed team rest disadvantage \u2265\u22121 day",
        _rest_disadvantage,
    ),
    SegmentSpec(
        "PR-2026-12-30-02/rest-advantage",
        "Backed team rest advantage \u2265+1 day",
        _rest_advantage,
    ),
)


@dataclass(frozen=True)
class BenchmarkMonitorSpec:
    """Pre-registered monitor over benchmark scopes (not pick segments).

    Registered 2026-12-31 from the first visible BENCHMARK section:
    walk-forward calibrated Brier beat raw on the picked subset but
    lost on the full population in NBA/NFL. The monitor renders
    continuously per scope in benchmark output; a review trigger is
    not a tweak licence — promotion still requires a versioned rule
    change, and the decision-relevant comparison for the hit-rate
    product is the gate×calibration replay, not full-population on/off.
    """

    id: str
    title: str
    scope_pattern: str
    measure: str
    bar_per_selection: float
    min_n: int
    review_trigger: str
    promotion_path: str


CALIBRATION_HARM_BAR_PER_SELECTION = 0.0015
CALIBRATION_HARM_MIN_N = 300

CALIBRATION_HARM_MONITOR = BenchmarkMonitorSpec(
    id="PR-2026-12-31-01",
    title="Per-scope calibration harm (calibrated vs raw walk-forward Brier)",
    scope_pattern="{sport}:winner for nba/nfl/nhl",
    measure="paired per-fixture summed-Brier delta (calibrated − raw), day-cluster bootstrap CI",
    bar_per_selection=CALIBRATION_HARM_BAR_PER_SELECTION,
    min_n=CALIBRATION_HARM_MIN_N,
    review_trigger=(
        "calibrated worse than raw by ≥ bar (summed scale: bar × selections) with "
        "95% CI excluding 0 at n ≥ 300"
    ),
    promotion_path=(
        "versioned change freezing that scope at raw probabilities; interactions: "
        "(a) the 65% leg gate then applies to raw probability, "
        "(b) adjustment_pp becomes 0-by-construction there (haircut segments lose "
        "their subject in that scope), (c) gate×calibration four-arm replay must "
        "agree before any promotion — full-population on/off alone never promotes"
    ),
)

BENCHMARK_MONITORS: tuple[BenchmarkMonitorSpec, ...] = (CALIBRATION_HARM_MONITOR,)


def _settled(records) -> list[dict]:
    return [r for r in records or [] if isinstance(r, dict) and r.get("result") in ("win", "loss")]


def render_segment(spec: SegmentSpec, rows: list[dict]) -> dict:
    """Counts always; rates/delta/sigma only at n >= ``MIN_N_DISPLAY``."""
    wins = sum(row.get("result") == "win" for row in rows)
    n = len(rows)
    displayable = n >= MIN_N_DISPLAY
    hit_rate = mean_probability = delta_pp = sigma_pp = None
    if displayable:
        probabilities = [_number(row.get("probability")) for row in rows]
        probabilities = [p for p in probabilities if p is not None]
        if probabilities:
            mean_probability = sum(probabilities) / len(probabilities)
            hit_rate = wins / n
            delta_pp = (hit_rate - mean_probability) * 100
            sigma_pp = math.sqrt(mean_probability * (1 - mean_probability) / n) * 100
    if not displayable:
        display = f"collecting (n={n})"
    elif n >= REVIEW_N:
        display = "reviewable"
    else:
        display = "active"
    return {
        "id": spec.id,
        "title": spec.title,
        "n": n,
        "wins": wins,
        "losses": n - wins,
        "hit_rate": round(hit_rate, 4) if hit_rate is not None else None,
        "mean_probability": round(mean_probability, 4) if mean_probability is not None else None,
        "delta_pp": round(delta_pp, 1) if delta_pp is not None else None,
        "sigma_pp": round(sigma_pp, 1) if sigma_pp is not None else None,
        "display": display,
    }


def segment_metrics(records) -> list[dict]:
    """Render every registered segment over settled picks."""
    settled = _settled(records)
    return [render_segment(spec, [row for row in settled if spec.predicate(row)]) for spec in SEGMENTS]


def rest_stamp_coverage(records) -> dict:
    """How many settled picks carry stamped rest evidence at all.

    The rest segments can only ever collect on picks frozen while the
    stamp existed; this line keeps the denominator honest so a segment
    stuck at n<30 reads as "evidence not stamped yet", not "no effect".
    """
    settled = _settled(records)
    with_rest = 0
    for row in settled:
        stamp = row.get("ticket") or {}
        if _number(stamp.get("rest_days_home")) is not None and _number(stamp.get("rest_days_away")) is not None:
            with_rest += 1
    return {
        "settled": len(settled),
        "with_rest_days": with_rest,
        "coverage": round(with_rest / len(settled), 4) if settled else None,
    }
