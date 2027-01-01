"""Rule-lifecycle evidence panel (Phase 0, render-only).

Canonical tier resolution shared by ticket derivation and the
performance panel, the margin-free (devigged) implied basis for priced
legs, the pre-registered tier-sunset statistic, and the render-only
panel computation. Design: the auto-sunset/auto-sunrise lifecycle
document (2027-01-01, revised after adversarial review). Phase 0 acts
on nothing: it stamps ``implied_devig`` at freeze, renders tier
evidence every scan, and starts the evidence clock. Sunsets and
sunrises (Phases 1-2) are not implemented here.

Population discipline (pinned by the adversarial review):
- evidence unit = settled, priced, QUALIFIED leg (the rule's own pool),
  not all priced legs and not the best-EV-selected issued subset;
- tier = the frozen ``anchor`` stamp flag, legacy stamps resolved
  exactly as derivation resolves them (one canonical function);
- implied basis = devigged. Derived legs are margin-free by
  construction (1/decimal). Direct legs join the test population only
  when ``implied_devig`` was stamped at freeze/capture; legacy direct
  legs (vig-in ``1/decimal``, counterpart never stamped) are excluded
  and rendered as excluded — never silently pooled on a mixed basis.
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime

# Pre-registered operating point (simulation-calibrated; see
# scripts/lifecycle_calibration.py). Margin 2pp is the smallest margin
# whose daily-peeking false-sunset rate stays acceptable (~7% per
# 200-day horizon per tier test); margin 0 false-fires on peeking.
SUNSET_MARGIN = 0.02
SUNSET_N_MIN = 60
SUNSET_DEFF = 1.5
SUNSET_HALF_LIFE_DAYS = 90.0
SUNSET_Z_FIRE = -1.645
# Feasibility governor (Phase 1+): an active rule issuing nothing
# stands down — but only with a live pool behind it, so a quiet
# calendar week cannot sunset a healthy rule.
FEASIBILITY_MIN_TICKETS_14D = 2
FEASIBILITY_MIN_PRICED_STAMPS_14D = 10
WINDOW_DAYS = 14

_SIDE_MAP = {"home": "home", "away": "away", "1": "home", "X": "draw", "2": "away"}


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def tier_of(stamp: dict) -> str:
    """Canonical tier of a stamped leg: ``"anchor"`` or ``"filler"``.

    Cover-legged stamps carry the frozen ``anchor`` flag. Legacy
    hit-rate stamps carry no such field, but their ``qualifies``
    already meant the leg cleared the probability gate, so they count
    as anchors; EV-rule stamps (no ``min_probability``) never do.
    This is the single definition shared by derivation
    (``presentation._ticket_anchor``) and the lifecycle panel, so the
    two can never disagree about a leg's tier.
    """
    if not isinstance(stamp, dict):
        return "filler"
    anchor = stamp.get("anchor")
    if isinstance(anchor, bool):
        return "anchor" if anchor else "filler"
    min_probability = stamp.get("min_probability")
    if bool(stamp.get("qualifies")) and _is_number(min_probability):
        return "anchor"
    return "filler"


def devigged_implied(*, market: str, selection: str, decimal: float | None,
                     derived: bool, moneyline: dict | None) -> float | None:
    """Margin-free implied probability of a priced selection, or None.

    Derived legs (double-chance priced off the devigged 1x2) are
    margin-free by construction: ``1/decimal``. Direct legs normalise
    the selection's implied probability by the captured book sum over
    the FULL market — a 1x2 leg needs all three sides (a two-way
    normalisation would overstate the probability), a winner leg
    needs both sides (plus the draw side when captured, as in NFL).
    Any missing/invalid counterpart refuses (None) rather than
    guessing: excluded legs are rendered, never pooled.
    """
    if not _is_number(decimal) or decimal <= 1:
        return None
    if derived:
        return 1.0 / float(decimal)
    if not isinstance(moneyline, dict):
        return None
    side = _SIDE_MAP.get(selection)
    if side is None:
        return None
    if market == "1x2":
        required = ["home", "away", "draw"]
    elif market == "winner":
        required = ["home", "away"]
        if side == "draw" or "draw" in moneyline:
            required = ["home", "away", "draw"]
    else:
        return None
    implied: dict[str, float] = {}
    for key in required:
        price = moneyline.get(key)
        if not _is_number(price) or price <= 1:
            return None
        implied[key] = 1.0 / float(price)
    total = sum(implied.values())
    if total <= 0:
        return None
    return implied[side] / total


def stamped_implied_devig(stamp: dict) -> float | None:
    """Devigged implied probability resolvable from a frozen stamp.

    The stamped ``implied_devig`` field wins; derived (margin-free)
    legacy stamps resolve as ``1/decimal``. Direct legacy stamps have
    neither (their counterparts were captured in the odds snapshot
    but never stamped) and return None — excluded from the test
    population, rendered as excluded. Evidence only: derivation
    never reads this.
    """
    if not isinstance(stamp, dict):
        return None
    value = stamp.get("implied_devig")
    if _is_number(value) and 0 < float(value) < 1:
        return float(value)
    decimal = stamp.get("decimal")
    if stamp.get("derived") and _is_number(decimal) and decimal > 1:
        return 1.0 / float(decimal)
    return None


def _age_days(when: object, now: datetime) -> float:
    if isinstance(when, datetime):
        moment = when
    elif isinstance(when, str) and when:
        try:
            moment = datetime.fromisoformat(when)
        except ValueError:
            return 0.0
    else:
        return 0.0
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=now.tzinfo)
    return max(0.0, (now - moment).total_seconds() / 86400.0)


@dataclass(frozen=True)
class TierStatistic:
    """Weighted deviation of a tier's legs vs the devigged book."""

    tier: str
    n: int
    wins: int
    hit_rate: float
    avg_implied: float
    dev: float
    n_eff: float
    se: float
    z: float

    @property
    def would_sunset(self) -> bool:
        return self.n_eff >= SUNSET_N_MIN and self.z < SUNSET_Z_FIRE


def sunset_statistic(tier: str, legs: list[dict], now: datetime) -> TierStatistic:
    """Pre-registered tier test statistic (design §3.2).

    ``legs`` items carry ``hit`` (bool), ``implied`` (devigged float)
    and ``when`` (settlement/kickoff timestamp for the 90-day decay).
    Fires (``would_sunset``) iff n_eff >= 60 and the tier is more than
    the 2pp margin below the devigged book at one-sided 95%.
    """
    n = len(legs)
    if n == 0:
        return TierStatistic(tier, 0, 0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    weights = [0.5 ** (_age_days(leg.get("when"), now) / SUNSET_HALF_LIFE_DAYS) for leg in legs]
    deviations = [(1.0 if leg["hit"] else 0.0) - float(leg["implied"]) for leg in legs]
    sw = sum(weights)
    n_eff = sw * sw / sum(w * w for w in weights) if sw > 0 else 0.0
    dbar = sum(w * d for w, d in zip(weights, deviations)) / sw if sw > 0 else 0.0
    var = sum(w * (d - dbar) ** 2 for w, d in zip(weights, deviations)) / sw if sw > 0 else 0.0
    se = math.sqrt(var * SUNSET_DEFF / n_eff) if n_eff > 0 else 0.0
    if se > 0:
        z = (dbar + SUNSET_MARGIN) / se
    elif dbar + SUNSET_MARGIN > 0:
        z = math.inf
    elif dbar + SUNSET_MARGIN < 0:
        z = -math.inf
    else:
        z = 0.0
    wins = sum(1 for leg in legs if leg["hit"])
    avg_implied = sum(float(leg["implied"]) for leg in legs) / n
    return TierStatistic(tier, n, wins, wins / n, avg_implied, wins / n - avg_implied,
                         n_eff, se, z)


def _leg_when(record: dict) -> object:
    return record.get("settled_at") or record.get("kickoff_utc") or record.get("kickoff_sast")


def tier_panel(records: list[dict], *, now: datetime, active_rule: str | None,
               issued_leg_ids: set[str] | None = None,
               issuance_by_rule: dict[str, int] | None = None,
               priced_stamps_14d_by_rule: dict[str, int] | None = None) -> dict:
    """Compute the Phase 0 panel (population cells + render lines).

    Render-only: nothing here acts. ``issued_leg_ids`` (legs actually
    on derived tickets) render alongside the qualified-pool cells,
    never pooled into them — issued legs are best-EV-selected, so
    their deviations run high by construction.
    """
    legs_by_cell: dict[tuple[str | None, str], list[dict]] = defaultdict(list)
    legs_by_tier: dict[str, list[dict]] = defaultdict(list)
    issued_by_tier: dict[str, list[dict]] = defaultdict(list)
    pending_by_rule: Counter = Counter()
    excluded = 0
    issued_leg_ids = issued_leg_ids or set()
    for record in records:
        stamp = record.get("ticket") or {}
        if not stamp.get("qualifies"):
            continue
        decimal = stamp.get("decimal")
        if not _is_number(decimal):
            continue
        rule = stamp.get("rule")
        if record.get("result") not in ("win", "loss"):
            pending_by_rule[rule] += 1
            continue
        tier = tier_of(stamp)
        implied = stamped_implied_devig(stamp)
        if implied is None:
            excluded += 1
            continue
        leg = {"hit": record.get("result") == "win", "implied": implied, "when": _leg_when(record)}
        legs_by_cell[(rule, tier)].append(leg)
        legs_by_tier[tier].append(leg)
        if record.get("fixture_id") in issued_leg_ids:
            issued_by_tier[tier].append(leg)

    cells = {key: sunset_statistic(tier, legs, now) for key, legs in legs_by_cell.items() for tier in [key[1]]}
    all_rules = {tier: sunset_statistic(tier, legs, now) for tier, legs in legs_by_tier.items()}
    issued = {tier: sunset_statistic(tier, legs, now) for tier, legs in issued_by_tier.items() if legs}
    testable = sum(len(legs) for legs in legs_by_tier.values())

    lines = [
        "TIER PANEL — RULE LIFECYCLE (RENDER-ONLY, PHASE 0)",
        "qualified priced settled legs; tier per frozen anchor flag (legacy resolved); implied = devigged",
    ]
    for (rule, tier), stat in sorted(cells.items(), key=lambda item: (str(item[0][0]), item[0][1])):
        lines.append("  " + _cell_line(str(rule), stat))
    for tier in sorted(all_rules):
        lines.append("  " + _cell_line("all rules", all_rules[tier]))
    lines.append(f"  basis: {testable} devigged legs testable · {excluded} legacy direct legs excluded (vig-in, no counterpart stamped)")
    if issued:
        segments = " · ".join(
            f"{tier} n={stat.n} hit {stat.hit_rate:.1%} dev {stat.dev * 100:+.1f}pp"
            for tier, stat in sorted(issued.items()))
        lines.append(
            "  issued legs (on derived tickets; best-EV-selected so deviations run high — "
            f"rendered alongside, never pooled into the test): {segments}")
    issuance_by_rule = issuance_by_rule or {}
    priced_stamps_14d_by_rule = priced_stamps_14d_by_rule or {}
    for rule in _issuance_order(issuance_by_rule, pending_by_rule, cells):
        count = issuance_by_rule.get(rule, 0)
        if rule == active_rule:
            line = f"  feasibility advisory · {rule} (active rule): {count} ticket(s) issued in trailing 14 days"
            if priced_stamps_14d_by_rule.get(rule, 0) < FEASIBILITY_MIN_PRICED_STAMPS_14D:
                line += f" · pool quiet (<{FEASIBILITY_MIN_PRICED_STAMPS_14D} priced stamps/14d) — feasibility governor muted"
            lines.append(line)
        else:
            lines.append(f"  issuance reference · {rule} (inactive rule): {count} ticket(s) issued in trailing 14 days")
    for rule, count in sorted(pending_by_rule.items(), key=lambda item: str(item[0])):
        lines.append(f"  awaiting settlement · {rule}: {count} qualified priced legs not yet settled — tests cannot run until they settle")
    lines.append(
        f"statistical sunset armed at n_eff >= {SUNSET_N_MIN} legs with margin {SUNSET_MARGIN * 100:.0f}pp "
        f"(DEFF {SUNSET_DEFF:g}, half-life {SUNSET_HALF_LIFE_DAYS:g}d); feasibility floor "
        f"{FEASIBILITY_MIN_TICKETS_14D} tickets/14d; nothing here acts — Phase 0 renders only")

    return {"cells": cells, "all_rules": all_rules, "issued": issued,
            "testable": testable, "excluded": excluded,
            "pending_by_rule": dict(pending_by_rule), "lines": lines}


def _cell_line(rule: str, stat: TierStatistic) -> str:
    if stat.n_eff < SUNSET_N_MIN:
        action = f"no action (below n_min ({SUNSET_N_MIN}))"
    elif stat.would_sunset:
        action = "WOULD SUNSET (render-only)"
    else:
        action = "no action (tier clean)"
    return (f"{rule} · {stat.tier}: n={stat.n} W{stat.wins} hit {stat.hit_rate:.1%} vs "
            f"implied(devig) {stat.avg_implied:.1%} dev {stat.dev * 100:+.1f}pp · "
            f"n_eff {stat.n_eff:.1f} · se {stat.se * 100:.1f}pp · z {stat.z:+.2f} · {action}")


def _issuance_order(issuance_by_rule: dict, pending_by_rule: Counter, cells: dict) -> list[str]:
    """Rule versions to render issuance for: every known rule, legacy first."""
    known = ["ticket-legacy", "ticket-standard", "ticket-hitrate", "ticket-hitrate-cover"]
    order = [rule for rule in known if rule in issuance_by_rule]
    order.extend(sorted(set(issuance_by_rule) - set(order), key=str))
    return [rule for rule in order if rule is not None]
