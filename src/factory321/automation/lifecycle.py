"""Rule-lifecycle evidence for the ticket layer (Phase 0: render-only).

Design doc: ``321-auto-sunset-sunrise-design-2027-01-01.md``. This module
computes and renders the tier panel the auto-sunset/auto-sunrise engine
would run on. In Phase 0 it renders only — nothing here issues, gates,
suspends or changes any rule pointer, and no derivation reads anything
this module produces.

Two red-team corrections are baked into the evidence definitions and must
not be undone silently:

* Basis consistency. The sunset test compares a tier's settled hit rate
  with its book-implied rate on a *devigged* basis. Derived double-chance
  prices are margin-free by construction (their implied is already
  devigged); direct moneyline prices carry the book's vig, so a perfectly
  calibrated tier on direct prices sits below ``1/decimal`` by the vig —
  pooling both bases biases the test toward false sunsets. New stamps
  therefore carry ``implied_devig``; legacy derived stamps are
  back-computable (implied = 1/decimal); legacy direct stamps are neither
  and are excluded from the devigged statistic, rendered separately.
* Population consistency. The panel population is *qualified priced
  settled legs* (the rule's own pool), tiered by the frozen ``anchor``
  flag (legacy stamps resolved to the same semantics as derivation's
  ``_ticket_anchor``). Issued-leg statistics (the legs that actually rode
  tickets) render alongside, never pooled into the test population —
  issuance is a best-EV-selected subset and biases deviations upward.

Pre-registered operating point (frozen before any cover-era leg settled;
see the design doc for derivations, and
``scripts/lifecycle_calibration.py`` for the simulation that calibrated
them): margin 2pp, n_min 60 effective legs, DEFF 1.5, evidence half-life
90 days, feasibility floor 2 tickets per trailing 14 days. Changing any
of these constants is a pre-registered event, never a tuning knob.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from datetime import UTC, date, datetime

from .source import SAST

# --- pre-registered constants (design doc §3.2; do not tune after peeking) ---
SUNSET_MARGIN_PP = 2.0  # fire only if tier is >2pp below devigged implied
SUNSET_N_MIN = 60.0  # minimum effective settled legs per tier
SUNSET_DEFF = 1.5  # design effect for same-day leg clustering
EVIDENCE_HALF_LIFE_DAYS = 90.0
SUNSET_Z_CRIT = -1.645  # one-sided 95% quantile
FEASIBILITY_MIN_TICKETS_14D = 2


def tier_of(stamp: dict | None) -> bool:
    """Whether a stamped leg counts as an anchor (>= min_probability) leg.

    Canonical resolution shared by derivation and the lifecycle panel.
    Cover-legged stamps carry the frozen ``anchor`` flag. Legacy hit-rate
    stamps carry no such field, but their ``qualifies`` already meant the
    leg cleared the probability gate, so they count as anchors; EV-rule
    stamps (no ``min_probability``) never do — their legs qualified on EV
    at unknown probability and must not anchor a cover ticket.
    """
    stamp = stamp or {}
    anchor = stamp.get("anchor")
    if isinstance(anchor, bool):
        return anchor
    min_probability = stamp.get("min_probability")
    return (
        bool(stamp.get("qualifies"))
        and isinstance(min_probability, (int, float))
        and not isinstance(min_probability, bool)
    )


def devigged_implied(odds: dict | None) -> float | None:
    """Margin-free implied probability of the priced selection, or None.

    Derived double-chance prices are devigged by construction, so their
    implied is simply 1/decimal. Direct winner/1x2 prices are normalised
    against every captured side of the same moneyline (the same
    proportional devig the DC derivation uses). Anything that cannot be
    devigged — missing counterpart, a book sum at or below 1.0 (bad or
    mid-priced data) — returns None and stays out of the devigged
    statistic: fail-closed, never a silent vig-biased number.
    """
    if not odds:
        return None
    decimal = odds.get("decimal")
    if not isinstance(decimal, (int, float)) or isinstance(decimal, bool) or decimal <= 1.0:
        return None
    if odds.get("derived"):
        return round(1.0 / float(decimal), 6)
    selection_label = odds.get("selection")
    # Only winner (2-way) and 1x2 (3-way) legs carry direct prices; the
    # selection label identifies the market. Devigging needs every side
    # of that market captured — a two-way normalisation of a three-way
    # market would overstate the probability, so partial captures refuse.
    if selection_label in ("home", "away"):
        required_sides = 2
    elif selection_label in ("1", "X", "2"):
        required_sides = 3
    else:
        return None  # unknown market or missing label: not devigable
    moneyline = odds.get("moneyline") or {}
    sides = [
        moneyline[key]
        for key in ("home", "away", "draw")
        if isinstance(moneyline.get(key), (int, float))
        and not isinstance(moneyline.get(key), bool)
        and moneyline[key] > 1.0
    ]
    if len(sides) < required_sides:
        return None  # counterpart not captured: not devigable
    book_sum = sum(1.0 / float(side) for side in sides)
    if book_sum <= 1.0:
        return None  # arbitrage or bad data: refuse
    return round((1.0 / float(decimal)) / book_sum, 6)


def _sast_day(kickoff_utc) -> date | None:
    if not kickoff_utc:
        return None
    try:
        moment = datetime.fromisoformat(str(kickoff_utc))
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return moment.astimezone(SAST).date()


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _parse_day(text) -> date | None:
    if not text:
        return None
    try:
        return date.fromisoformat(str(text))
    except ValueError:
        return None


def sunset_statistic(deviations: list[tuple[float, float]], now=None) -> dict:
    """Decayed, day-clustered one-sided statistic for one rule x tier cell.

    ``deviations`` are ``(age_days, d)`` pairs with d = hit - devigged
    implied in probability units. Render-only: the result describes what
    the Phase 1 engine *would* compute; nothing acts on it here.
    """
    n_raw = len(deviations)
    if not deviations:
        return {
            "n_raw": 0,
            "n_eff": 0.0,
            "mean_dev": None,
            "se": None,
            "z": None,
            "p_below_margin": None,
            "would_fire": False,
            "reason": "no evidence",
        }
    weights = [0.5 ** (age / EVIDENCE_HALF_LIFE_DAYS) for age, _ in deviations]
    sw = sum(weights)
    sww = sum(w * w for w in weights)
    n_eff = (sw * sw / sww) if sww > 0 else 0.0
    dbar = sum(w * d for w, (_, d) in zip(weights, deviations)) / sw
    var = sum(w * (d - dbar) ** 2 for w, (_, d) in zip(weights, deviations)) / sw
    if n_eff <= 0 or var <= 0:
        return {
            "n_raw": n_raw,
            "n_eff": round(n_eff, 2),
            "mean_dev": round(dbar, 4),
            "se": None,
            "z": None,
            "p_below_margin": None,
            "would_fire": False,
            "reason": "degenerate variance",
        }
    se = math.sqrt(var * SUNSET_DEFF / n_eff)
    margin = SUNSET_MARGIN_PP / 100.0
    z = (dbar + margin) / se
    p_below = 0.5 * (1.0 + math.erf(-(dbar + margin) / (se * math.sqrt(2.0))))
    would_fire = bool(n_eff >= SUNSET_N_MIN and z < SUNSET_Z_CRIT)
    reason = (
        "n_min reached (advisory only)"
        if n_eff >= SUNSET_N_MIN
        else f"below n_min ({SUNSET_N_MIN:.0f})"
    )
    return {
        "n_raw": n_raw,
        "n_eff": round(n_eff, 2),
        "mean_dev": round(dbar, 4),
        "se": round(se, 4),
        "z": round(z, 3),
        "p_below_margin": round(p_below, 4),
        "would_fire": would_fire,
        "reason": reason,
    }


def tier_panel(
    records: list[dict],
    issued_tickets: Iterable[dict] | None = None,
    now=None,
    active_rule: str | None = None,
) -> dict:
    """Render-only evidence panel for the rule lifecycle (Phase 0).

    ``records`` are ledger fixture rows; ``issued_tickets`` are
    ``{"date": "YYYY-MM-DD", "rule": ..., "fixture_ids": [...]}`` entries
    the caller derives from the same stamps (runner passes
    ``derive_tickets`` output attributed to the rule that governed each
    pool's derivation). ``active_rule`` names the currently issuing rule
    version — only it can starve, so only it gets governor framing.
    """
    issued_tickets = list(issued_tickets or [])
    if isinstance(now, datetime):
        now_day = (now.astimezone(SAST) if now.tzinfo else now).date()
    else:
        now_day = now if isinstance(now, date) else None

    qualified: list[dict] = []
    excluded_direct = 0
    for row in records:
        stamp = row.get("ticket") or {}
        decimal = stamp.get("decimal")
        if not stamp or not stamp.get("qualifies") or row.get("result") not in ("win", "loss"):
            continue
        if not stamp.get("priced") or not _is_number(decimal):
            continue
        hit = 1.0 if row["result"] == "win" else 0.0
        implied = stamp.get("implied_devig")
        if not _is_number(implied):
            implied = round(1.0 / float(decimal), 6) if stamp.get("derived") else None
        if implied is None:
            # Legacy direct leg: vig-in price, no captured counterpart —
            # not devigable, so excluded from the test population rather
            # than silently pooled with devigged evidence.
            excluded_direct += 1
            continue
        qualified.append(
            {
                "rule": stamp.get("rule") or "unknown",
                "tier": "anchor" if tier_of(stamp) else "filler",
                "hit": hit,
                "implied": float(implied),
                "dev": hit - float(implied),
                "kickoff_day": _sast_day(row.get("kickoff_utc")),
                "fixture_id": row.get("fixture_id"),
            }
        )

    def _cell(rows: list[dict], rule: str, tier: str) -> dict:
        devs = []
        for row in rows:
            age = (
                (now_day - row["kickoff_day"]).days
                if (now_day is not None and row["kickoff_day"] is not None)
                else 0
            )
            devs.append((float(max(age, 0)), row["dev"]))
        stat = sunset_statistic(devs)
        n = len(rows)
        wins = sum(row["hit"] for row in rows)
        return {
            "rule": rule,
            "tier": tier,
            "n": n,
            "wins": int(wins),
            "hit_rate": round(wins / n, 4),
            "avg_implied": round(sum(row["implied"] for row in rows) / n, 4),
            "mean_dev": round(sum(row["dev"] for row in rows) / n, 4),
            "statistic": stat,
        }

    cells = []
    for rule in sorted({row["rule"] for row in qualified}):
        for tier in ("anchor", "filler"):
            rows = [row for row in qualified if row["rule"] == rule and row["tier"] == tier]
            if rows:
                cells.append(_cell(rows, rule, tier))
    for tier in ("anchor", "filler"):
        rows = [row for row in qualified if row["tier"] == tier]
        if rows:
            cells.append(_cell(rows, "all rules", tier))

    issued_ids = {fid for ticket in issued_tickets for fid in (ticket.get("fixture_ids") or [])}
    issued = []
    issued_rows = [row for row in qualified if row["fixture_id"] in issued_ids]
    for tier in ("anchor", "filler"):
        rows = [row for row in issued_rows if row["tier"] == tier]
        if rows:
            n = len(rows)
            wins = sum(row["hit"] for row in rows)
            issued.append(
                {
                    "tier": tier,
                    "n": n,
                    "wins": int(wins),
                    "hit_rate": round(wins / n, 4),
                    "avg_implied": round(sum(row["implied"] for row in rows) / n, 4),
                    "mean_dev": round(sum(row["dev"] for row in rows) / n, 4),
                }
            )

    trailing = []
    stamp_rules = {
        (row.get("ticket") or {}).get("rule") or "unknown" for row in records if row.get("ticket")
    }
    issued_rules = {ticket.get("rule") or "unknown" for ticket in issued_tickets}
    for rule in sorted(stamp_rules | issued_rules):
        count = sum(
            1
            for ticket in issued_tickets
            if ticket.get("rule") == rule
            and (
                now_day is None
                or _parse_day(ticket.get("date")) is None
                or (now_day - _parse_day(ticket["date"])).days <= 14
            )
        )
        trailing.append({"rule": rule, "tickets_14d": count})

    # Rules with a qualified priced pool but nothing settled yet (the
    # cover era today): their cells cannot exist until legs settle, and
    # the panel must say so instead of omitting them silently.
    pending = {}
    for row in records:
        stamp = row.get("ticket") or {}
        if (
            stamp.get("qualifies")
            and stamp.get("priced")
            and _is_number(stamp.get("decimal"))
            and row.get("result") not in ("win", "loss")
        ):
            pending[stamp.get("rule") or "unknown"] = (
                pending.get(stamp.get("rule") or "unknown", 0) + 1
            )

    return {
        "phase": "render-only",
        "population": "qualified priced settled legs; tier per frozen anchor flag (legacy resolved); implied = devigged",
        "cells": cells,
        "issued_legs": issued,
        "basis": {
            "devigged": len(qualified),
            "direct_vig_excluded": excluded_direct,
            "note": "legacy direct legs carry vig-in prices with no captured counterpart; devigged implied is uncomputable, so they are excluded from the test population (not pooled into it)",
        },
        "trailing_issuance_14d": trailing,
        "pending_by_rule": pending,
        "active_rule": active_rule,
        "advisory": f"statistical sunset armed at n_eff >= {SUNSET_N_MIN:.0f} legs with margin {SUNSET_MARGIN_PP:.0f}pp (DEFF {SUNSET_DEFF}, half-life {EVIDENCE_HALF_LIFE_DAYS:.0f}d); feasibility floor {FEASIBILITY_MIN_TICKETS_14D} tickets/14d; nothing here acts — Phase 0 renders only",
    }


def render_tier_panel(panel: dict | None) -> list[str]:
    """Report lines for the tier panel section (empty if nothing to show)."""
    if not panel:
        return []
    lines = ["TIER PANEL — RULE LIFECYCLE (RENDER-ONLY, PHASE 0)", panel.get("population", "")]
    cells = panel.get("cells") or []
    for cell in cells:
        stat = cell.get("statistic") or {}
        stat_text = f"n_eff {stat.get('n_eff', 0):.1f}"
        if stat.get("se") is not None:
            stat_text += f" · se {stat['se'] * 100:.1f}pp · z {stat.get('z'):+.2f}"
        verdict = (
            "ADVISORY: would fire (render-only — nothing acts)"
            if stat.get("would_fire")
            else f"no action ({stat.get('reason')})"
        )
        lines.append(
            f"  {cell['rule']} · {cell['tier']}: n={cell['n']} W{cell['wins']} "
            f"hit {cell['hit_rate']:.1%} vs implied(devig) {cell['avg_implied']:.1%} "
            f"dev {cell['mean_dev'] * 100:+.1f}pp · {stat_text} · {verdict}"
        )
    if not cells:
        lines.append(
            "  no qualified priced settled legs on the devigged basis yet — tests cannot run (correct fail-closed state)"
        )
    basis = panel.get("basis") or {}
    lines.append(
        f"  basis: {basis.get('devigged', 0)} devigged legs testable · "
        f"{basis.get('direct_vig_excluded', 0)} legacy direct legs excluded (vig-in, no counterpart captured)"
    )
    issued = panel.get("issued_legs") or []
    if issued:
        parts = [
            f"{leg['tier']} n={leg['n']} hit {leg['hit_rate']:.1%} dev {leg['mean_dev'] * 100:+.1f}pp"
            for leg in issued
        ]
        lines.append(
            "  issued legs (on derived tickets; best-EV-selected so deviations run high — rendered alongside, never pooled into the test): "
            + " · ".join(parts)
        )
    active = panel.get("active_rule")
    for row in panel.get("trailing_issuance_14d") or []:
        if row["rule"] == active:
            flag = (
                ""
                if row["tickets_14d"] >= FEASIBILITY_MIN_TICKETS_14D
                else " (below feasibility floor — the governor would fire in Phase 1 only with >=3d tenure and a non-empty priced pool)"
            )
            lines.append(
                f"  feasibility advisory · {row['rule']} (active rule): {row['tickets_14d']} ticket(s) issued in trailing 14 days{flag}"
            )
        else:
            lines.append(
                f"  issuance reference · {row['rule']} (inactive rule): {row['tickets_14d']} ticket(s) issued in trailing 14 days"
            )
    for rule, count in sorted((panel.get("pending_by_rule") or {}).items()):
        lines.append(
            f"  awaiting settlement · {rule}: {count} qualified priced legs not yet settled — tests cannot run until they settle"
        )
    lines.append(f"  {panel.get('advisory', '')}")
    return lines
