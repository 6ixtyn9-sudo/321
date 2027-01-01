"""Human-readable picks tickets and reports for the automation runner.

Every function here is a pure formatter over ledger records and the run
report dict; all state, settlement and file-writing orchestration stays in
``runner``. ``runner`` re-exports the names its callers and tests use.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from datetime import date, datetime
from itertools import combinations
from math import prod

from .calibration import COMBO_MARKETS
from .lifecycle import tier_of
from .segments import MIN_N_DISPLAY, backed_side
from .source import SAST, team_matches
from .sports import SPORTS, league_sport, sport_label

__all__ = [
    "DEFAULT_FREEZE_BEFORE_MINUTES",
    "DEFAULT_FREEZE_OPENS_BEFORE_HOURS",
    "LATE_FREEZE_BEFORE_MINUTES",
    "_auto_ticket",
    "_calibration_lines",
    "_combo_note",
    "_edge",
    "_freeze_opens_window",
    "_freeze_window",
    "_group_picks",
    "_markdown",
    "_pick_label",
    "_plain_latest",
    "_plain_picks",
    "_report_picks_files",
    "_same_event_identity",
    "_ticket_counts",
    "_ticket_coverage",
    "_ticket_day",
    "_ticket_line",
    "_ticket_performance",
    "_ticket_reasons",
    "_ticket_scope",
    "_ticket_sports",
    "_ticket_stamp",
    "_ticket_table",
    "_ticket_unique",
    "local_text",
    "ticket_document",
]

DEFAULT_FREEZE_BEFORE_MINUTES = 60
DEFAULT_FREEZE_OPENS_BEFORE_HOURS = 12
# Missed-scan catch-up cutoff: after a detected scan gap, a pick whose
# freeze window was missed may freeze until this many minutes before kickoff.
LATE_FREEZE_BEFORE_MINUTES = 15


def local_text(value: datetime) -> str:
    return value.astimezone(SAST).strftime("%Y-%m-%d %H:%M SAST")


def _freeze_window(minutes: int) -> str:
    return f"{minutes} minute{'s' if minutes != 1 else ''}"


def _freeze_opens_window(hours: int) -> str:
    return f"{hours} hour{'s' if hours != 1 else ''}"


def _same_event_identity(record: dict, league: str, home: str, away: str, kickoff: datetime | None) -> bool:
    if not str(record.get("league", "")).startswith("espn:") or not league.startswith("espn:") or record.get("league") != league:
        return False
    if league_sport(record.get("league", "")) != league_sport(league):
        return False
    if not team_matches(record["home"], home) or not team_matches(record["away"], away) or not kickoff or not record.get("kickoff_utc"):
        return False
    try:
        stored = datetime.fromisoformat(record["kickoff_utc"])
        # Same league + both teams + same SAST kickoff day IS the same
        # match, however far ESPN moved kickoff (or re-issued the event
        # under a new ID): a team pair cannot play twice in one league on
        # one SAST day. A >15m shift must never freeze a duplicate record.
        return stored.tzinfo is not None and kickoff.tzinfo is not None and stored.astimezone(SAST).date() == kickoff.astimezone(SAST).date()
    except (TypeError, ValueError):
        return False


def _pick_label(row: dict) -> str:
    market, selection = row["market"], row["selection"]
    if market == "winner":
        if selection == "home":
            return f"Match winner: {row['home']}"
        if selection == "away":
            return f"Match winner: {row['away']}"
        return "Match winner: draw"
    if market == "winner_total":
        side, leg = (part.strip() for part in selection.split("&", 1))
        if side == "draw":
            return f"Draw + {leg}"
        who = row["home"] if side == "home" else row["away"]
        return f"{who} to win + {leg}"
    if market == "1x2":
        return {"1": f"{row['home']} to win", "X": "Draw", "2": f"{row['away']} to win"}.get(selection, selection)
    if market == "double_chance":
        return {"1X": f"{row['home']} or draw", "X2": f"{row['away']} or draw", "12": f"{row['home']} or {row['away']} (no draw)"}.get(selection, selection)
    if market == "over25":
        from .model import _totals_leg

        kind, line = _totals_leg(selection)
        return f"Over {line:g} goals ({int(line) + 1} or more)" if kind == "Over" else f"Under {line:g} goals (0–{int(line)})"
    if market == "btts":
        return "Both teams to score: yes" if selection == "Yes" else "Both teams to score: no"
    if market in {"1x2_over25", "1x2_btts"}:
        from .model import _totals_leg, combo_parts
        result, leg = combo_parts(market, selection)
        result_label = {"1": f"{row['home']} to win", "X": "Draw", "2": f"{row['away']} to win"}[result]
        leg_label = (f"Over {_totals_leg(leg)[1]:g} goals" if leg.startswith("Over") else f"Under {_totals_leg(leg)[1]:g} goals") if market == "1x2_over25" else ("BTTS Yes" if leg == "Yes" else "BTTS No")
        return f"{result_label} + {leg_label}"
    return f"{market}: {selection}"


def _edge(row: dict) -> float:
    return row.get("edge", row["probability"] - row["baseline"])


def _group_picks(rows: list[dict]) -> dict[date, dict[str, list[dict]]]:
    grouped = defaultdict(lambda: defaultdict(list))
    for row in rows:
        kickoff = datetime.fromisoformat(row["kickoff_utc"]).astimezone(SAST)
        sport = row.get("sport") or league_sport(row["league"])
        grouped[kickoff.date()][sport].append(row)
    for sports in grouped.values():
        for picks in sports.values():
            picks.sort(key=lambda row: (row["kickoff_utc"], row.get("league_name", row["league"]), row["home"], row["away"]))
    return dict(sorted(grouped.items()))


def _plain_picks(rows: list[dict], day: date, now: str, status: str | None = None) -> str:
    rows = _ticket_unique(rows)
    lines = ["321 SPORTS PICKS", f"Kickoff date: {day.strftime('%A %d %B %Y')} (SAST)", f"Generated: {now}", "", "FROZEN PICKS", ""]
    if not rows:
        lines.append({"unavailable": "UNAVAILABLE — source coverage failed; no-pick not established.", "not_scanned": "NO FROZEN PICKS — no prediction scan was run for this date."}.get(status, "No qualifying picks for this date."))
    for sport, picks in _ticket_sports(rows).items():
        lines.extend([sport_label(sport).upper(), "─" * len(sport_label(sport))])
        if sport in SPORTS:
            lines.append("EXPERIMENTAL — probability feedback active; not independently validated on live outcomes." if any((row.get("calibration") or {}).get("applied") for row in picks) else "EXPERIMENTAL — not calibrated or validated on live outcomes.")
        lines.extend(_ticket_table(picks))
        lines.append("")
    lines.extend(["Model probabilities are not guarantees; no sport is claimed optimal. Edge is model minus the prior league baseline, in percentage points.", "Odds are a single book's ESPN-published prices captured at freeze (or by a later pre-deadline price capture, stamped price_captured_at in the ledger) where available (double-chance prices are implied by devigging the captured 1x2 moneyline, not quoted book prices; no closing line, so CLV is not measured); ROI is a hypothetical flat stake on priced records only, not placed bets. 321 soccer is regulation only; NBA, NFL and NHL winners include overtime."])
    return "\n".join(lines).rstrip() + "\n"


def _ticket_day(row: dict) -> date:
    return datetime.fromisoformat(row["kickoff_utc"]).astimezone(SAST).date()


def _ticket_unique(rows: list[dict]) -> list[dict]:
    unique = []
    for row in sorted(rows, key=lambda item: (item.get("issued_at") or "", item.get("league", ""), item.get("fixture_id", ""))):
        if any(existing["league"] == row["league"] and existing["fixture_id"] == row["fixture_id"] or _same_event_identity(existing, row["league"], row["home"], row["away"], datetime.fromisoformat(row["kickoff_utc"])) for existing in unique):
            continue
        unique.append(row)
    return unique


def _ticket_sports(rows: list[dict]) -> dict[str, list[dict]]:
    grouped = defaultdict(list)
    for row in _ticket_unique(rows):
        grouped[row.get("sport") or league_sport(row["league"])].append(row)
    for picks in grouped.values():
        picks.sort(key=lambda row: (row["kickoff_utc"], row.get("league_name", row["league"]), row["home"], row["away"], row["fixture_id"]))
    return dict(sorted(grouped.items()))


def _ticket_scope(report: dict, rows: list[dict] | None = None) -> str:
    if rows:
        sports = list(_ticket_sports(rows))
        leagues = "published frozen picks"
    else:
        sports = report.get("sports") or ["soccer"]
        leagues = report.get("league_filter") or "all"
    labels = [sport_label(sport) for sport in sports]
    return f"Scope: {', '.join(labels)} | leagues: {leagues}"


def _ticket_counts(rows: list[dict]) -> dict:
    counts = Counter(row.get("result", "pending") for row in rows)
    return {"picks": len(rows), "pending": counts["pending"], "held": counts["hold"], "won": counts["win"], "lost": counts["loss"], "void": counts["void"]}


def _combo_note(rows: list[dict]) -> str | None:
    soccer = [row for row in rows if (row.get("sport") or league_sport(row["league"])) == "soccer"]
    if not soccer:
        return None
    prefix = "Combo markets evaluated: 1X2 + Over/Under (derived line) and 1X2 + BTTS."
    selected = sum(row.get("market") in COMBO_MARKETS for row in soccer)
    if selected:
        return f"{prefix} Frozen combo picks: {selected}."
    forecasts = [item for row in soccer for item in (row.get("selection_evidence") or {}).get("combo_forecasts", []) if isinstance(item, dict)]
    candidates = [item for row in soccer for item in (row.get("selection_evidence") or {}).get("combo_candidates", []) if isinstance(item, dict)]
    if not forecasts and not candidates:
        return f"{prefix} Historical combo evidence is unavailable for these picks."
    qualifying = sum(bool(item.get("qualifies")) for item in forecasts) if forecasts else len(candidates)
    if qualifying:
        return f"{prefix} {qualifying} qualifying combo candidate(s) were evaluated; the higher-ranked frozen selection is shown (one market per fixture)."
    return f"{prefix} None met the gates for these fixtures (calibration-adaptive probability gates, 8 pp edge, with component support)."


def _ticket_stamp(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return local_text(datetime.fromisoformat(value))
    except (TypeError, ValueError):
        return None


_STATUS_TEXT = {"win": "🟢 WON", "loss": "🔴 LOST", "hold": "🟡 HELD", "void": "⚫ VOID", "pending": "⚪ PENDING"}


def _status_text(row: dict) -> str:
    return _STATUS_TEXT.get(row.get("result", "pending"), str(row.get("result", "pending")).upper())


def _clean(value: object) -> str:
    return str(value).replace("|", "/")


def _ticket_fields(row: dict) -> tuple[list[str], list[str]]:
    kickoff = datetime.fromisoformat(row["kickoff_utc"]).astimezone(SAST)
    original = row.get("original_kickoff_utc")
    moved = bool(original and original != row["kickoff_utc"])
    time = kickoff.strftime("%H:%M") + (f" ({kickoff:%Y-%m-%d})" if moved else "")
    core = [f"{time} SAST", str(row.get("league_name", row["league"])), f"{row['home']} vs {row['away']}", _pick_label(row), f"Model {row['probability']:.1%}", f"Baseline {row['baseline']:.1%}", f"Edge {_edge(row) * 100:+.1f} pp", _status_text(row)]
    extras = []
    if row.get("score") is not None:
        extras.append(f"score {'–'.join(map(str, row['score']))}")
    if row.get("settlement_source"):
        extras.append(str(row["settlement_source"]))
    odds = row.get("odds") or {}
    if isinstance(odds.get("decimal"), (int, float)):
        extras.append(f"@{float(odds['decimal']):.3f} {odds.get('book') or 'ESPN book'}")
    if row.get("_ticket_leg"):
        extras.append("ticket leg")
    if row.get("hold_reason"):
        extras.append(str(row["hold_reason"]))
    if moved:
        extras.append(f"rescheduled from {_ticket_stamp(original)}")
    extras.append(f"ID {row['league']}:{row['fixture_id']}")
    calibration = row.get("calibration") or {}
    if calibration.get("applied") and row.get("raw_probability") is not None:
        extras.append(f"raw {row['raw_probability']:.1%}; calibration {calibration.get('adjustment_pp', 0):+.1f} pp")
    return core, extras


def _ticket_line(row: dict) -> str:
    core, extras = _ticket_fields(row)
    return " | ".join([*core, *extras])


_TICKET_COLUMNS = ("Kickoff (SAST)", "League", "Match", "Selection", "Model", "Baseline", "Edge", "Status")


def _ticket_table(picks: list[dict]) -> list[str]:
    rows = [_ticket_fields(row) for row in picks]
    widths = [len(column) for column in _TICKET_COLUMNS]
    for core, _extras in rows:
        widths = [max(width, len(value)) for width, value in zip(widths, core)]

    def render(values: list[str]) -> str:
        return " | ".join(value.ljust(width) for value, width in zip(values, widths))

    separator = "─┼─".join("─" * width for width in widths)
    lines = [render(list(_TICKET_COLUMNS)), separator]
    for core, extras in rows:
        line = render(core)
        if extras:
            line += " | " + " | ".join(extras)
        lines.append(line)
    return lines


def _benchmark_extra_lines(report: dict) -> list[str]:
    """Ablation/monitor lines that belong in both text reports: rest arms,
    goalie oracle, per-scope calibration monitor (PR-2026-12-31-01) and
    the gate×calibration replay. All deltas are summed-Brier scale."""

    def fmt(delta: object, ci: object) -> str:
        if isinstance(delta, (int, float)) and isinstance(ci, (list, tuple)) and len(ci) == 2:
            return f"{delta:+.6f} [{ci[0]:+.6f}, {ci[1]:+.6f}]"
        return "not measured"

    lines: list[str] = []
    rest = report.get("rest_ablation") or {}
    for sport, data in (rest.get("sports") or {}).items():
        lines.append(
            f"Rest ablation {sport} (summed Brier Δ vs registered spec): rest_off {fmt((data.get('rest_off') or {}).get('mean_brier_delta'), (data.get('rest_off') or {}).get('ci95'))} · rest_cap3 {fmt((data.get('rest_cap3') or {}).get('mean_brier_delta'), (data.get('rest_cap3') or {}).get('ci95'))} · n={data.get('n')}"
        )
    if rest:
        lines.append(f"Rest ablation verdict: {rest.get('verdict')}")
    oracle = report.get("goalie_oracle") or {}
    if oracle:
        capped = oracle.get("arms", {}).get("oracle_capped") or {}
        diagnostic = oracle.get("arms", {}).get("oracle_diagnostic_3pp") or {}
        lines.append(
            f"Goalie oracle (summed Brier Δ vs model): capped {fmt(capped.get('mean_brier_delta'), capped.get('ci95'))} · diagnostic3pp {fmt(diagnostic.get('mean_brier_delta'), diagnostic.get('ci95'))} · n={oracle.get('n')} of {oracle.get('fixtures')} — {oracle.get('verdict')}"
        )
    for data in (report.get("benchmark") or {}).values():
        monitor = data.get("calibration_monitor") if isinstance(data, dict) else None
        if monitor:
            state = "REVIEW TRIGGERED" if monitor.get("review_triggered") else "monitoring"
            bar = monitor.get("bar_summed")
            bar_text = f"{bar:g}" if isinstance(bar, (int, float)) and not isinstance(bar, bool) else bar
            lines.append(
                f"Calibration monitor {monitor.get('id')} {monitor.get('scope')}: calibrated−raw Δ {fmt(monitor.get('mean_brier_delta_calibrated_minus_raw'), monitor.get('ci95'))} · n={monitor.get('n')} · bar {bar_text} ({monitor.get('selections_per_fixture')} selections/fixture) · {state}"
            )
    replay = report.get("gate_calibration_replay") or {}
    for sport, data in (replay.get("sports") or {}).items():
        arms = data.get("arms") or {}

        def arm_text(name: str, arms: dict = arms) -> str:
            arm = arms.get(name) or {}
            return f"hit {arm.get('hit_rate') if arm.get('hit_rate') is not None else '—'} / Brier {arm.get('mean_brier_summed') if arm.get('mean_brier_summed') is not None else '—'} (n={arm.get('n')})"

        lines.append(
            f"Gate×calibration replay {sport} (gate ≥{replay.get('gate')}): gated+calibrated {arm_text('gated_calibrated')} · gated+raw {arm_text('gated_raw')} · full+calibrated {arm_text('full_calibrated')} · full+raw {arm_text('full_raw')}"
        )
        lines.append(
            f"Gate×calibration fixed-subset {sport}: cal-gated picks scored raw {arm_text('calibrated_gated_raw_scored')} · raw-gated picks scored calibrated {arm_text('raw_gated_calibrated_scored')}"
        )
    return lines


def _calibration_lines(report: dict) -> list[str]:
    calibration = report.get("calibration", {})
    if not calibration:
        return []
    lines = [f"Full-band reliability: 0–100% in {calibration.get('band_width', 10)}-point anchors; {calibration.get('minimum_fixtures', 20)} distinct fixtures and {calibration.get('minimum_bin_observations', 10)} observations per band. Unsupported bands retain raw; adjacent supported anchors interpolate. Ranks are highest first among supported bands; ties share a rank.", "Counts in this section are fixtures contributing walk-forward observations to each scope's fit (plus frozen picks in live runs); they differ from BENCHMARK-table n by sample design — compare deltas within a section, not n across sections."]
    for scope, data in calibration.get("scopes", {}).items():
        sources = data.get("sources", {})
        restored = " | restored from prior ledger calibration" if data.get("restored") else ""
        markets = data.get("market_counts")
        market_text = " | markets: " + ", ".join(f"{key} {count}" for key, count in markets.items()) if markets and scope == "soccer:all" else ""
        live_note = " | live frozen evidence: none (replay only; not live accuracy)" if not sources.get('frozen') else ""
        lines.append(f"{scope}: {data['status']} | {data['fixtures']} fixtures, {data['observations']} selection-outcome observations | frozen {sources.get('frozen', 0)}, walk-forward {sources.get('walk_forward', 0)}{market_text}{restored}{live_note}")
        bands = data.get("bins", [])
        for start in range(0, len(bands), 4):
            parts = []
            for item in bands[start:start + 4]:
                label = f"{item['label']}%"
                if item["n"]:
                    text = f"{label} {item['wins']}/{item['n']} ({item['win_rate']:.1%} observed)"
                else:
                    text = f"{label} n=0"
                if item.get("mean_probability") is not None and item.get("observed_error_pp") is not None:
                    text += f", mean raw {item['mean_probability']:.1%}, gap {item['observed_error_pp']:+.1f} pp"
                if item.get("calibrated") is not None:
                    adjustment = item.get("adjustment_pp")
                    if adjustment is None:
                        adjustment = (item["calibrated"] - item["label"] / 100) * 100
                    observed_rank = item.get("observed_rank") or "—"
                    calibrated_rank = item.get("calibrated_rank") or "—"
                    text += f" → {item['calibrated']:.1%} ({adjustment:+.1f} pp; obs rank {observed_rank}, adj rank {calibrated_rank})"
                elif item["n"]:
                    text += "; raw (insufficient band evidence)"
                else:
                    text += "; raw"
                parts.append(text)
            if parts:
                lines.append("  Bands: " + "; ".join(parts))
        ece, maximum = data.get("expected_calibration_error"), data.get("max_calibration_error")
        if ece is not None:
            suffix = f" | max direct-band gap: {maximum * 100:.1f} pp" if maximum is not None else ""
            lines.append(f"  Full-band ECE (descriptive): {ece * 100:.1f} pp{suffix} | supported bands: {data.get('supported_bands', 0)}/{len(bands)}.")
        comparisons = [row for row in data.get("band_comparisons", []) if row.get("status") == "observed"]
        if comparisons:
            details = []
            for row in comparisons:
                observed = ">" if row["direction"] == "lower_wins_more" else "<" if row["direction"] == "lower_wins_less" else "="
                calibrated_direction = row.get("calibrated_direction") or ("lower_more" if row.get("calibrated_difference_pp", 0) > 0 else "lower_less" if row.get("calibrated_difference_pp", 0) < 0 else "equal")
                adjusted = ">" if calibrated_direction == "lower_more" else "<" if calibrated_direction == "lower_less" else "="
                details.append(f"{row['lower_label']}% {observed} {row['higher_label']}% observed ({row['observed_difference_pp']:+.1f} pp); {adjusted} adjusted ({row.get('calibrated_difference_pp', 0):+.1f} pp)")
            for start in range(0, len(details), 3):
                lines.append("  Adjacent ranks: " + "; ".join(details[start:start + 3]))
        else:
            lines.append("  Adjacent ranks: insufficient direct evidence to compare bands.")
        if data.get("pairwise_comparisons"):
            lines.append(f"  Pairwise comparisons: {data.get('eligible_pair_count', 0)}/{len(data['pairwise_comparisons'])} eligible; full list omitted from this text report.")
        inversions = data.get("rank_inversions", [])
        if inversions:
            details = [f"{row['lower_label']}% {row['lower']['win_rate']:.1%} > {row['higher_label']}% {row['higher']['win_rate']:.1%} ({row['observed_difference_pp']:+.1f} pp; adjusted {row['calibrated_lower']:.1%} vs {row['calibrated_higher']:.1%})" for row in inversions]
            for start in range(0, len(details), 3):
                lines.append("  Observed rank inversions (all pairs): " + "; ".join(details[start:start + 3]))
        elif data.get("eligible_pair_count"):
            lines.append("  Observed rank inversions (all pairs): none among eligible bands.")
        calibrated_only = [row for row in data.get("calibrated_rank_inversions", []) if not row.get("rank_inversion")]
        if calibrated_only:
            details = [f"{row['lower_label']}% {row['calibrated_lower']:.1%} > {row['higher_label']}% {row['calibrated_higher']:.1%}" for row in calibrated_only]
            for start in range(0, len(details), 3):
                lines.append("  Adjusted-only rank inversions: " + "; ".join(details[start:start + 3]))
    return lines


def _ticket_coverage(report: dict) -> list[str]:
    issues = list(report.get("errors", []))
    issues.extend(warning for warning in report.get("warnings", []) if "historical scoreboards unavailable" in warning or "league discovery unavailable" in warning or "no fixtures parsed" in warning or "no competitions" in warning)
    return list(dict.fromkeys(issues))


def _ticket_reasons(report: dict, day: date) -> dict[str, int]:
    rows = report.get("no_predictions", [])
    reasons = [row.get("reason", "unknown") for row in rows if not row.get("day") or row["day"] == day.isoformat()]
    return dict(Counter(reasons))


def _provisional_picks(report: dict, day: date) -> list[dict]:
    rows = [row for row in report.get("no_predictions", []) if row.get("provisional") and row.get("day") == day.isoformat()]
    return sorted(rows, key=lambda row: (row.get("kickoff_utc") or "", row.get("league_name", row.get("league", "")), row.get("home", "")))


_PROVISIONAL_COLUMNS = ("Kickoff (SAST)", "League", "Match", "Selection", "Model", "Baseline", "Edge", "Price / EV", "Freeze opens")


def _provisional_fields(row: dict) -> list[str]:
    kickoff = datetime.fromisoformat(row["kickoff_utc"]).astimezone(SAST).strftime("%H:%M")
    stamp = row.get("ticket") or {}
    if isinstance(stamp.get("decimal"), (int, float)) and isinstance(stamp.get("ev"), (int, float)):
        price_ev = f"@{stamp['decimal']:.3f} ({stamp.get('book') or 'book'}) · EV {stamp['ev']:+.1%}"
    elif row.get("awaiting_price"):
        price_ev = "awaiting price"
    else:
        price_ev = "—"
    label = row.get("selection_label") or _pick_label(row)
    freeze_column = f"deadline {row['freeze_deadline_sast']}" if row.get("awaiting_price") and row.get("freeze_deadline_sast") else row.get("freeze_opens_sast")
    return [f"{kickoff} SAST", row.get("league_name", row.get("league", "")), f"{row['home']} vs {row['away']}", label, f"Model {row['probability']:.1%}", f"Baseline {row['baseline']:.1%}", f"Edge {_edge(row) * 100:+.1f} pp", price_ev, freeze_column or "freeze open"]


def _provisional_table(picks: list[dict]) -> list[str]:
    """Aligned provisional-picks table, formatted like the frozen tables."""
    rows = [_provisional_fields(row) for row in picks]
    widths = [len(column) for column in _PROVISIONAL_COLUMNS]
    for fields in rows:
        widths = [max(width, len(value)) for width, value in zip(widths, fields)]

    def render(values: list[str]) -> str:
        return " | ".join(value.ljust(width) for value, width in zip(values, widths))

    separator = "─┼─".join("─" * width for width in widths)
    return [render(list(_PROVISIONAL_COLUMNS)), separator, *[render(fields) for fields in rows]]


def _provisional_sections(provisional: list[dict]) -> list[str]:
    """Sport-grouped provisional tables, mirroring the frozen-picks layout."""
    lines: list[str] = []
    for sport, picks in _ticket_sports(provisional).items():
        label = sport_label(sport).upper()
        lines.extend([label, "─" * len(label), *_provisional_table(picks), ""])
    return lines


def _draft_block_lines(rows: list[dict], provisional: list[dict]) -> list[str]:
    """Draft-ticket block rendered after the provisional tables."""
    headlines, tickets, _combined = _draft_headline(rows, provisional)
    if tickets:
        return ["DRAFT TICKET — provisional legs are not frozen; only frozen stamps settle, drafts never do.", *headlines, ""]
    draft_none = _draft_none_line(provisional)
    return [draft_none, ""] if draft_none else []

def _build_ticket(legs: list[dict], index: int, strategy: str | None = None) -> dict:
    """One ticket dict from its selected (ranked) leg rows."""
    league_counts: dict[str, int] = {}
    for row in legs:
        league_counts[row.get("league", "")] = league_counts.get(row.get("league", ""), 0) + 1
    live = [row for row in legs if row.get("result") != "void"]
    combined = prod(float(row["ticket"]["decimal"]) for row in live) if live else None
    if not live:
        status, units = "void", 0.0
    elif any(row.get("result") == "loss" for row in live):
        status, units = "lost", -1.0
    elif any(row.get("result") in ("pending", "hold") for row in live):
        status, units = "open", 0.0
    else:
        status, units = "won", (combined or 0.0) - 1
    model_probability = prod(float(row["probability"]) for row in live) if live else 0.0
    # A ticket built under cover-legged stamps carries that rule's label
    # even when a legacy-stamped leg tops the ranking; purely legacy
    # tickets keep the top leg's stamped rule, as frozen.
    cover_leg = next(
        (row for row in legs if isinstance((row.get("ticket") or {}).get("min_anchors"), (int, float)) and not isinstance((row.get("ticket") or {}).get("min_anchors"), bool)),
        None,
    )
    return {
        "index": index,
        "strategy": strategy,
        "rule": (cover_leg or legs[0])["ticket"].get("rule"),
        "league_counts": league_counts,
        "legs": [{"league": row.get("league", ""), "league_name": row.get("league_name") or row.get("league", ""), "fixture_id": row.get("fixture_id", ""), "selection": row.get("selection", ""), "decimal": row["ticket"]["decimal"], "ev": row["ticket"]["ev"], "result": row.get("result")} for row in legs],
        "combined_odds": round(combined, 4) if combined is not None else None,
        "model_probability": round(model_probability, 6),
        "ev": round(model_probability * combined - 1, 6) if combined is not None else None,
        "status": status,
        "units": round(units, 4),
    }


SHADOW_FLAG_SPECS_VERSION = 1
HAIRCUT_DEEP_PP = -5.0  # PR-2026-12-30-01: adjustment_pp <= -5 (negative = haircut)


@dataclass(frozen=True)
class ShadowFlags:
    """Phase 0/1 shadow segmentation flags (factor programme §6(ii)).

    Computed from freeze stamps for metrics/benchmark callers only.
    Derivation NEVER reads these: with or without a shadow log the derived
    tickets are byte-identical (tested). ``None`` means the evidence was
    not recorded (stamps from before these fields existed) — never False.
    """

    haircut_deep: bool | None
    haircut_positive: bool | None
    rest_disadvantage: bool | None
    rest_advantage: bool | None


def _backed_home(row: dict) -> bool | None:
    """True/False when the row backs a single side's venue, else None.

    Delegates to ``segments.backed_side`` — the single source of truth
    shared with the factor census, so shadow flags and metrics can
    never disagree on which side a pick backs.
    """
    side = backed_side(row)
    return None if side is None else side == "home"


def compute_shadow_flags(stamp: dict, backed_home: bool | None) -> ShadowFlags:
    adjustment = stamp.get("adjustment_pp")
    if isinstance(adjustment, bool) or not isinstance(adjustment, (int, float)):
        adjustment = None
    rest_home, rest_away = stamp.get("rest_days_home"), stamp.get("rest_days_away")
    if isinstance(rest_home, bool) or not isinstance(rest_home, (int, float)):
        rest_home = None
    if isinstance(rest_away, bool) or not isinstance(rest_away, (int, float)):
        rest_away = None
    backed_delta = None
    if rest_home is not None and rest_away is not None and backed_home is not None:
        backed_delta = (rest_home - rest_away) if backed_home else (rest_away - rest_home)
    return ShadowFlags(
        haircut_deep=None if adjustment is None else adjustment <= HAIRCUT_DEEP_PP,
        haircut_positive=None if adjustment is None else adjustment >= 5.0,
        rest_disadvantage=None if backed_delta is None else backed_delta <= -1,
        rest_advantage=None if backed_delta is None else backed_delta >= 1,
    )


def derive_tickets(rows: list[dict], shadow_log: list | None = None) -> list[dict]:
    """Derive tickets from freeze stamps; optionally append shadow flags.

    ``shadow_log`` (metrics/benchmark callers only) receives one flag row
    per stamped input row. It is write-only side output: derivation never
    reads it, so passing or omitting it cannot change the tickets.
    """
    tickets = _derive_tickets_impl(rows)
    if shadow_log is not None:
        for row in rows:
            stamp = row.get("ticket") or {}
            shadow_log.append({
                "fixture_id": row.get("fixture_id", ""),
                "league": row.get("league", ""),
                "rule": stamp.get("rule"),
                "flags": asdict(compute_shadow_flags(stamp, _backed_home(row))),
            })
    return tickets


def _derive_tickets_impl(rows: list[dict]) -> list[dict]:
    """Assemble the day's tickets purely from freeze-time stamps (issue #28).

    Derivation never consults live rules or calibration: stamps recorded at
    freeze carry the rule version, EV, decimals and qualification, so a past
    ticket reproduces identically after any later rule change. Void legs are
    excluded from combined odds and the win requirement; all-void is void.

    Qualified legs are partitioned overflow-only: each ticket takes at
    most the stamped max_legs with at most max_per_league legs from one
    league *per ticket*; legs that overflow a filled ticket carry into
    the next, up to the stamped max_tickets. No leg enters any ticket
    without passing the stamped gate — partitioning qualifiers never
    relaxes the gate, whichever strategy a slot applies. Stamps frozen
    before overflow existed carry no max_tickets and derive exactly one
    ticket, as before.

    Days stamped with sport_strength (the settled-evidence strength of
    each leg's sport at freeze) fill their ticket slots with distinct
    strategies, one per slot, each drawing only from the qualifiers the
    earlier slots left behind:

    - ``anchor`` — the strongest stamped sport's core chunk (strength
      then EV, chunked at the per-league cap): the lowest-variance
      ticket, never diluted with legs from a weaker sport.
    - ``builder`` — the highest remaining EVs across all sports
      compounded into a fuller ticket: higher combined odds, lower
      hit rate.
    - ``price`` — the longest-priced remaining legs first: the
      high-odds slot, accepting the weakest EVs of the qualified pool.
    - ``overflow`` — any remaining slots keep the previous behaviour:
      single-sport chunks in strength+EV order.

    Stamps frozen before sport_strength existed carry no strength and
    derive exactly as they did when frozen (``legacy``): EV-ranked,
    sports mixed, one strategy for every slot.

    Days whose stamps carry ``cover_multiple`` (ticket-hitrate) instead
    qualify legs on model probability at freeze (raw probability for
    NBA winner legs; see the stamp's ``gate_source``) and derive
    money-first: each slot takes the cover-reaching subset (at least
    two legs, within caps) with the best combined EV multiple,
    prod(probability x decimal) — the previous probability-first greedy
    fill could strand a cover-reachable pool and bought legs regardless
    of their price edge, multiplying the book's margin into the
    ticket. Slots are anchor (strongest sport), builder (all sports)
    and overflow — there is no longest-price slot under this rule,
    since that is the book-disagreement chase on price alone. The
    floor is the most restrictive stamp of the day, mirroring the
    caps; a pool that cannot reach it derives no ticket.

    Cover-legged days (ticket-hitrate-cover stamps also carry
    ``min_anchors`` / ``filler_min_probability``) widen the pool with
    filler legs stamped at the lower filler gate, but every subset must
    still carry at least ``min_anchors`` anchor legs — the 65%-gated
    legs remain the ticket's spine. Stamps without the field (all
    legacy hit-rate days) derive unconstrained, exactly as frozen.
    """
    legs = [row for row in rows if ((stamp := row.get("ticket") or {}).get("qualifies") and stamp.get("ev") is not None)]
    if not legs:
        return []

    def _strength(row: dict):
        value = (row.get("ticket") or {}).get("sport_strength")
        return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None

    def _ev(row: dict) -> float:
        return float(row["ticket"]["ev"])

    def _decimal(row: dict) -> float:
        value = (row.get("ticket") or {}).get("decimal")
        return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else 0.0

    stamped_strength = any(_strength(row) is not None for row in legs)
    if stamped_strength:
        legs.sort(key=lambda row: (-(_strength(row) if _strength(row) is not None else float("-inf")), -_ev(row)))
    else:
        legs.sort(key=lambda row: -_ev(row))

    def _stamped_cap(key: str, default):
        # Caps are the most restrictive values ANY leg was stamped with —
        # never the top-EV leg's alone (a mixed-rule day must not let one
        # leg's looser caps override every other leg's stamped limits).
        values = [int(stamp[key]) for row in legs if isinstance((stamp := row.get("ticket") or {}).get(key), (int, float)) and not isinstance(stamp.get(key), bool)]
        return min(values) if values else default

    max_legs = _stamped_cap("max_legs", len(legs))
    max_per_league = _stamped_cap("max_per_league", None)
    max_tickets = _stamped_cap("max_tickets", 1)

    def _fill(ranked: list[dict], limit: int, sport=None):
        """Greedy fill in ranked order honouring the stamped caps."""
        selected: list[dict] = []
        deferred: list[dict] = []
        cap_counts: dict[str, int] = {}
        for row in ranked:
            league = row.get("league", "")
            if len(selected) >= limit or (max_per_league and cap_counts.get(league, 0) >= int(max_per_league)) or (sport is not None and row.get("sport") != sport):
                deferred.append(row)
                continue
            cap_counts[league] = cap_counts.get(league, 0) + 1
            selected.append(row)
        return selected, deferred

    # Hit-rate days (ticket-hitrate stamps carry cover_multiple): legs were
    # qualified on model probability, so each slot takes the best-EV
    # subset that pays enough — combined odds at/above the stamped
    # cover_multiple (the most restrictive stamp on the day) with at
    # least two legs. A pool that cannot reach the floor under the caps
    # derives no ticket that slot.
    cover_values = [float(stamp["cover_multiple"]) for row in legs if isinstance((stamp := row.get("ticket") or {}).get("cover_multiple"), (int, float)) and not isinstance(stamp.get("cover_multiple"), bool)]
    if cover_values:
        cover = max(cover_values)
        # Cover-legged days (ticket-hitrate-cover qualifier stamps carry
        # min_anchors): a ticket needs at least that many anchor legs;
        # other legs may be fillers stamped at the lower filler gate.
        # Legacy hit-rate days stamp no min_anchors and stay unconstrained.
        min_anchors = _min_anchors([row.get("ticket") or {} for row in legs])

        def _probability(row: dict) -> float:
            value = row.get("probability")
            return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else 0.0

        def _best_cover_subset(pool_rows: list[dict], sport=None) -> list[dict]:
            """Cover-reaching subset with the best combined EV multiple.

            Money objective (ticket-hitrate): among subsets of 2..max_legs
            legs honouring the per-league cap (and, on cover-legged days,
            carrying at least ``min_anchors`` anchor legs) whose combined
            odds reach the cover floor, choose the one maximizing
            prod(probability * decimal) — the ticket's EV multiple (joint
            probability x combined odds). Ties break on higher joint
            probability, then fewer legs, then leg identity, so derivation
            stays deterministic. The candidate pool is bounded to the 24
            highest per-leg EV contributions so the exhaustive search
            stays trivial at any realistic pool size (pools are single
            digits in practice).
            """
            candidates: list[dict] = []
            for row in pool_rows:
                if sport is not None and row.get("sport") != sport:
                    continue
                decimal = _decimal(row)
                probability = _probability(row)
                if decimal <= 1.0 or probability <= 0.0:
                    continue
                candidates.append(row)
            candidates.sort(key=lambda row: (-(_probability(row) * _decimal(row)), -_probability(row), str(row.get("fixture_id", ""))))
            candidates = candidates[:24]
            if len(candidates) < 2:
                return []
            best: list[dict] = []
            best_ev = best_joint = -1.0
            best_ids: tuple[str, ...] = ()
            for size in range(2, min(max_legs, len(candidates)) + 1):
                for combo in combinations(candidates, size):
                    if min_anchors and sum(1 for row in combo if _ticket_anchor(row.get("ticket") or {})) < min_anchors:
                        continue
                    if max_per_league and max(Counter(row.get("league", "") for row in combo).values()) > int(max_per_league):
                        continue
                    combined = prod(_decimal(row) for row in combo)
                    if combined < cover:
                        continue
                    joint = prod(_probability(row) for row in combo)
                    ev_multiple = joint * combined
                    ids = tuple(sorted(str(row.get("fixture_id", "")) for row in combo))
                    tied_ev = abs(ev_multiple - best_ev) <= 1e-12
                    tied_joint = abs(joint - best_joint) <= 1e-12
                    if (
                        ev_multiple > best_ev + 1e-12
                        or (tied_ev and joint > best_joint + 1e-12)
                        or (tied_ev and tied_joint and best and (size < len(best) or (size == len(best) and ids < best_ids)))
                    ):
                        best, best_ev, best_joint, best_ids = list(combo), ev_multiple, joint, ids
            return sorted(best, key=lambda row: (-_probability(row), str(row.get("fixture_id", ""))))

        by_probability = sorted(legs, key=lambda row: (-_probability(row), -(_strength(row) if _strength(row) is not None else float("-inf")), -_ev(row)))
        pool = list(legs)
        hitrate_tickets: list[dict] = []

        def _take_hitrate(strategy: str, sport=None) -> bool:
            if not pool or len(hitrate_tickets) >= max_tickets:
                return False
            pool_ids = {id(row) for row in pool}
            ordered = [row for row in by_probability if id(row) in pool_ids]
            selected = _best_cover_subset(ordered, sport=sport)
            if not selected:
                return False
            hitrate_tickets.append(_build_ticket(selected, len(hitrate_tickets) + 1, strategy))
            taken = {id(row) for row in selected}
            pool[:] = [row for row in pool if id(row) not in taken]
            return True

        if stamped_strength:
            strongest_sport = max((row for row in legs if _strength(row) is not None), key=lambda row: _strength(row)).get("sport")  # type: ignore[union-attr]
        else:
            strongest_sport = by_probability[0].get("sport")
        # Slot 1 — anchor: strongest stamped sport (else the top leg's
        # sport), best-EV cover-reaching subset within that sport only.
        _take_hitrate("anchor", sport=strongest_sport)
        # Slot 2 — builder: best-EV cover-reaching subset across sports.
        _take_hitrate("builder")
        # Remaining slots — overflow: keep taking the best remaining
        # EV subsets until the floor cannot be met or caps/pool run
        # out. There is deliberately no longest-price slot under this rule.
        while pool and len(hitrate_tickets) < max_tickets:
            if not _take_hitrate("overflow"):
                break
        return hitrate_tickets

    if not stamped_strength:
        # Legacy derivation (pre-strength stamps): EV-ranked, sports
        # mixed, reproduced exactly as frozen.
        tickets: list[dict] = []
        remaining = list(legs)
        while remaining and len(tickets) < max_tickets:
            selected, remaining = _fill(remaining, max_legs)
            if not selected:
                break
            tickets.append(_build_ticket(selected, len(tickets) + 1, "legacy"))
        return tickets

    # Stamped-strength days: one strategy per ticket slot, each drawing
    # only from the qualifiers the earlier slots left behind.
    ranked = list(legs)
    pool = list(ranked)
    tickets = []

    def _take(ranked_pool: list[dict], limit: int, strategy: str, sport=None) -> None:
        if not pool or len(tickets) >= max_tickets:
            return
        selected, _deferred = _fill(ranked_pool, limit, sport=sport)
        if not selected:
            return
        tickets.append(_build_ticket(selected, len(tickets) + 1, strategy))
        taken = {id(row) for row in selected}
        pool[:] = [row for row in pool if id(row) not in taken]

    # Slot 1 — anchor: the strongest stamped sport's core chunk.
    strongest_sport = ranked[0].get("sport")
    split_chunk = int(max_per_league) if max_per_league else max_legs
    _take([row for row in pool if row.get("sport") == strongest_sport], min(split_chunk, max_legs), "anchor")
    # Slot 2 — builder: highest remaining EVs across sports, filled.
    _take(sorted(pool, key=lambda row: -_ev(row)), max_legs, "builder")
    # Slot 3 — price: longest-priced remaining legs first.
    _take(sorted(pool, key=lambda row: -_decimal(row)), max_legs, "price")
    # Remaining slots — overflow: single-sport chunks in strength+EV
    # order, the strongest remaining sport chunked at the per-league cap.
    while pool and len(tickets) < max_tickets:
        pool_ids = {id(row) for row in pool}
        ordered = [row for row in ranked if id(row) in pool_ids]
        sport = ordered[0].get("sport")
        limit = min(split_chunk, max_legs) if sport == strongest_sport else max_legs
        before = len(tickets)
        _take(ordered, limit, "overflow", sport=sport)
        if len(tickets) == before:
            break
    return tickets


def derive_ticket(rows: list[dict]) -> dict | None:
    """First ticket for a date (legacy single-ticket accessor)."""
    tickets = derive_tickets(rows)
    return tickets[0] if tickets else None

def _format_ticket_headline(ticket: dict, *, draft: bool = False) -> str:
    leg_word = "leg" if len(ticket["legs"]) == 1 else "legs"
    combined_text = f"{ticket['combined_odds']:.3f}" if ticket["combined_odds"] is not None else "—"
    # Drafts never show the compounded EV: it multiplies per-leg model
    # edges the model cannot justify (no injury/rest/lineup inputs), and
    # presenting the product as one number invites reading it as edge.
    ev_text = "not shown (draft)" if draft else f"{ticket['ev']:+.1%}" if ticket["ev"] is not None else "—"
    index = int(ticket.get("index") or 1)
    label = f"TICKET ({ticket['rule']})" if index == 1 else f"TICKET {index} ({ticket['rule']})"
    strategy_text = f" · strategy: {ticket['strategy']}" if ticket.get("strategy") else ""
    ticket_line = f"{label}: {len(ticket['legs'])} {leg_word} · combined odds {combined_text} · model {ticket['model_probability']:.1%} · EV {ev_text} · flat 1u (paper){strategy_text}"
    league_names = {leg["league"]: leg.get("league_name") or leg["league"] for leg in ticket["legs"]}
    concentrated = ", ".join(f"{count}× {league_names.get(league, league)}" for league, count in sorted(ticket.get("league_counts", {}).items(), key=lambda item: -item[1]) if count > 1)
    return f"{ticket_line} · concentration: {concentrated}" if concentrated else ticket_line


def _stamped_gate_text(rows: list[dict]) -> str:
    """Gate wording from the stamps actually on the rows (rule-shaped).

    Hit-rate stamps gate on model probability plus the ticket-level
    combined-odds floor; EV-rule stamps keep the EV wording. Mixed days
    name the hit-rate gate (the stricter, newer claim) — derivation
    itself already applied each leg's own stamped gate.
    """
    stamps = [row.get("ticket") or {} for row in rows]

    def _values(key: str) -> list[float]:
        return [float(stamp[key]) for stamp in stamps if isinstance(stamp.get(key), (int, float)) and not isinstance(stamp.get(key), bool)]

    fillers = _values("filler_min_probability")
    if fillers:
        # Cover-legged day: name the tiered gate (the newer claim, as with
        # mixed hit-rate days below) — anchors carry the ticket, fillers
        # only top up the combined odds to the cover floor.
        probabilities = _values("min_probability")
        cover = max(_values("cover_multiple"), default=0.0)
        floor = f"; ticket combined odds >= {cover:g}x" if cover else ""
        source = " (raw probability gates NBA winner legs)" if any(stamp.get("gate_source") == "raw" for stamp in stamps) else ""
        anchor_gate = f"{min(probabilities):.0%}" if probabilities else "the anchor gate"
        return f"at least {_min_anchors(stamps)} legs model probability >= {anchor_gate}{source}, other legs >= {min(fillers):.0%}, calibration-active market, ECE <= 5.0pp at freeze{floor}"
    probabilities = _values("min_probability")
    if probabilities:
        cover = max(_values("cover_multiple"), default=0.0)
        floor = f"; ticket combined odds >= {cover:g}x" if cover else ""
        source = " (raw probability gates NBA winner legs)" if any(stamp.get("gate_source") == "raw" for stamp in stamps) else ""
        return f"model probability >= {min(probabilities):.0%}{source}, calibration-active market, ECE <= 5.0pp at freeze{floor}"
    evs = _values("min_ev")
    if evs:
        return f"EV >= {min(evs):+.0%}, calibration-active market, ECE <= 5.0pp at freeze"
    return "EV >= +5%, calibration-active market, ECE <= 5.0pp at freeze"


def _ticket_anchor(stamp: dict) -> bool:
    """Whether a stamped leg counts as an anchor (>= min_probability) leg.

    Cover-legged stamps carry the frozen ``anchor`` flag. Legacy hit-rate
    stamps carry no such field, but their ``qualifies`` already meant the
    leg cleared the probability gate, so they count as anchors; EV-rule
    stamps (no ``min_probability``) never do — their legs qualified on EV
    at unknown probability and must not anchor a cover ticket.
    """
    # Delegates to the canonical lifecycle resolution so derivation
    # and the Phase 0 tier panel can never disagree about a leg's tier.
    return tier_of(stamp) == "anchor"


def _min_anchors(stamps) -> int:
    """Most restrictive stamped ``min_anchors`` among stamps (0 = none).

    Only cover-legged stamps carry the field; legacy stamps return 0 and
    derivation stays exactly as before. Callers pass the qualifier stamps
    (mirroring how caps and the cover floor are read), except wording
    helpers that describe the day as a whole.
    """
    values = [
        int(stamp["min_anchors"])
        for stamp in stamps
        if isinstance(stamp.get("min_anchors"), (int, float)) and not isinstance(stamp.get("min_anchors"), bool)
    ]
    return max(values, default=0)


def _cover_diagnostic(rows: list[dict]) -> tuple[float | None, float | None, int, int, int]:
    """(max achievable odds, cover floor, anchors, fillers, min_anchors).

    Diagnostic for the none-today lines: distinguishes a gate failure
    (no qualified legs) from a floor failure (qualified legs whose pool
    cannot reach the stamped cover_multiple within max_legs /
    max_per_league caps). Brute force over subsets of the qualified
    priced pool — the same pool derivation sees (``qualifies`` and a
    stamped EV; see ``_derive_tickets_impl``) — never the wider
    eligible pool, whose unqualified legs must not inflate the figure.
    (The 40 largest prices; pool sizes in practice are single digits.)

    Cover-legged days (qualifier stamps carrying ``min_anchors``) further
    require that many anchor legs per subset, mirroring derivation; the
    anchor/filler counts describe the pool so the none lines can say
    which side of the cover rule failed. Legacy days report
    ``min_anchors`` 0 and derive the figure exactly as before.
    """
    stamps = [row.get("ticket") or {} for row in rows]

    def _cap(key: str, default):
        values = [int(s[key]) for s in stamps if isinstance(s.get(key), (int, float)) and not isinstance(s.get(key), bool)]
        return min(values) if values else default

    max_legs = _cap("max_legs", 4) or 4
    max_per_league = _cap("max_per_league", None)
    covers = [float(s["cover_multiple"]) for s in stamps if isinstance(s.get("cover_multiple"), (int, float)) and not isinstance(s.get("cover_multiple"), bool)]
    cover = max(covers) if covers else None
    qualifier_stamps = [
        stamp for stamp in stamps if stamp.get("qualifies") and stamp.get("ev") is not None
    ]
    min_anchors = _min_anchors(qualifier_stamps)
    pool: list[tuple[float, str, bool]] = []
    for row in rows:
        stamp = row.get("ticket") or {}
        decimal = stamp.get("decimal")
        if stamp.get("qualifies") and stamp.get("ev") is not None and isinstance(decimal, (int, float)) and not isinstance(decimal, bool) and decimal > 1:
            pool.append((float(decimal), str(row.get("league", "")), _ticket_anchor(stamp)))
    pool.sort(reverse=True)
    pool = pool[:40]
    anchors = sum(1 for _, _, anchor in pool if anchor)
    fillers = len(pool) - anchors
    best = 1.0
    found = False
    for size in range(2, min(max_legs, len(pool)) + 1):
        for combo in combinations(pool, size):
            if min_anchors and sum(1 for _, _, anchor in combo if anchor) < min_anchors:
                continue
            if max_per_league and max(Counter(league for _, league, _ in combo).values()) > int(max_per_league):
                continue
            found = True
            best = max(best, prod(decimal for decimal, _, _ in combo))
    if min_anchors and not found:
        # No subset satisfies caps + anchor minimum at all (e.g. every
        # anchor sits in one league capped below min_anchors): there is
        # no achievable multiple to report, unlike legacy days where the
        # 1.0 floor stands as before.
        best = None
    return best, cover, anchors, fillers, min_anchors


def _ticket_headlines(rows: list[dict]) -> tuple[list[str], list[dict]]:
    """(headlines, tickets) for a date's rows — the single source for the
    ticket lines embedded in PICKS files and the standalone ticket document.

    Empty headlines mean the rows carry no stamps at all (frozen before
    ticket pricing): no gate claim is made for them.
    """
    tickets = derive_tickets(rows)
    if tickets:
        return [_format_ticket_headline(ticket) for ticket in tickets], tickets
    if any((row.get("ticket") or {}).get("suspended") for row in rows):
        return ["TICKET: SUSPENDED — loss limit reached under the stamped rule; no new legs qualify."], []
    if any(row.get("ticket") for row in rows):
        priced_rows = [row for row in rows if (row.get("ticket") or {}).get("priced", (row.get("ticket") or {}).get("decimal") is not None)]
        if priced_rows:
            eligible_rows = sum(1 for row in priced_rows if (row.get("ticket") or {}).get("eligible"))
            qualified_rows = sum(1 for row in rows if (row.get("ticket") or {}).get("qualifies"))
            if not qualified_rows:
                return [f"TICKET: none today — {len(priced_rows)} priced, {eligible_rows} eligible, 0 qualified; no leg cleared the gate ({_stamped_gate_text(rows)})."], []
            best, cover, anchors, fillers, min_anchors = _cover_diagnostic(rows)
            if min_anchors:
                # Cover-legged day: name the tier split and which side of
                # the cover rule failed — anchor count or combined odds.
                qualified_text = f"{qualified_rows} qualified ({anchors} anchor, {fillers} filler)"
                counts_text = f"{len(priced_rows)} priced, {eligible_rows} eligible, {qualified_text}"
                if anchors < min_anchors:
                    return [f"TICKET: none today — {counts_text}; only {anchors} anchor leg(s) in the qualified pool — cover tickets need at least {min_anchors} ({_stamped_gate_text(rows)})."], []
                if best is None:
                    return [f"TICKET: none today — {counts_text}; no subset within the caps carries at least {min_anchors} anchor legs ({_stamped_gate_text(rows)})."], []
                if cover is not None and best < cover:
                    return [f"TICKET: none today — {counts_text}; qualified pool cannot reach the {cover:g}× cover floor within caps with at least {min_anchors} anchor legs (max achievable {best:.3f}×; {_stamped_gate_text(rows)})."], []
                if cover is not None:
                    return [f"TICKET: none today — {counts_text}; qualified pool reaches {best:.3f}× within caps with at least {min_anchors} anchor legs but no ticket was built from it (builder fill; {_stamped_gate_text(rows)})."], []
                return [f"TICKET: none today — {counts_text}; no ticket could be built from the qualified pool within caps ({_stamped_gate_text(rows)})."], []
            if cover is not None and best < cover:
                return [f"TICKET: none today — {len(priced_rows)} priced, {eligible_rows} eligible, {qualified_rows} qualified; qualified pool cannot reach the {cover:g}× cover floor within caps (max achievable {best:.3f}×; {_stamped_gate_text(rows)})."], []
            if cover is not None:
                return [f"TICKET: none today — {len(priced_rows)} priced, {eligible_rows} eligible, {qualified_rows} qualified; qualified pool reaches {best:.3f}× within caps but no ticket was built from it (builder fill; {_stamped_gate_text(rows)})."], []
            return [f"TICKET: none today — {len(priced_rows)} priced, {eligible_rows} eligible, {qualified_rows} qualified; no ticket could be built from the qualified pool within caps ({_stamped_gate_text(rows)})."], []
        stamped_rows = [row for row in rows if row.get("ticket")]
        if any(row.get("market") in ("winner", "1x2") for row in stamped_rows):
            return ["TICKET: none today — no price captured for any pick today; the odds feed returned no moneyline for these fixtures."], []
        markets = ", ".join(sorted({str(row.get("market")) for row in stamped_rows}))
        return [f"TICKET: none today — no priced picks today; all of today's assessed picks are unpriced ({markets} with no captured moneyline to price or derive from), so no leg could be assessed."], []
    return [], []


def _ticket_headline(rows: list[dict]) -> tuple[str, dict | None]:
    """(first headline, first ticket) — legacy single-ticket accessor."""
    headlines, tickets = _ticket_headlines(rows)
    return (headlines[0] if headlines else ""), (tickets[0] if tickets else None)

def _draft_combined(rows: list[dict], provisional: list[dict]) -> list[dict]:
    """Frozen rows plus this scan's provisional rows, deduped by fixture.

    Frozen rows win any collision (they carry the real freeze stamps);
    provisional rows are scan-time assessments only and normalize to
    pending so draft derivation can never report a result.
    """
    combined: dict[tuple[str, str], dict] = {}
    for row in provisional:
        combined[(row.get("league", ""), row.get("fixture_id", ""))] = {**row, "result": row.get("result") or "pending"}
    for row in rows:
        combined[(row.get("league", ""), row.get("fixture_id", ""))] = row
    return list(combined.values())


def _draft_headline(rows: list[dict], provisional: list[dict]) -> tuple[list[str], list[dict], list[dict]]:
    """(draft headlines, draft tickets, combined rows) from frozen + provisional rows.

    The draft tickets are the tickets that WOULD freeze from today's stamps
    if every provisional pick froze unchanged — known before freeze, like
    the regenerating draft slip in Edge Factory. They are presentation-only:
    never persisted to the ledger and never settled; freeze-time stamps
    remain the sole source of truth for the settled tickets.
    """
    if not provisional:
        return [], [], list(rows)
    combined = _draft_combined(rows, provisional)
    tickets = derive_tickets(combined)
    if not tickets:
        return [], [], combined
    headlines = []
    for ticket in tickets:
        headline = _format_ticket_headline(ticket, draft=True)
        index = int(ticket.get("index") or 1)
        if index == 1:
            headline = headline.replace("TICKET (", "TICKET (DRAFT ", 1)
        else:
            headline = headline.replace(f"TICKET {index} (", f"TICKET {index} (DRAFT ", 1)
        headlines.append(headline)
    return headlines, tickets, combined

def _draft_none_line(provisional: list[dict]) -> str | None:
    """Draft none-yet line, or None when provisional rows carry no stamps."""
    if not any(row.get("ticket") for row in provisional):
        return None
    stamps = [row.get("ticket") or {} for row in provisional]
    if any(stamp.get("suspended") for stamp in stamps):
        return "TICKET (DRAFT): SUSPENDED — loss limit reached under the stamped rule; no new legs qualify (provisional assessment)."
    priced = sum(1 for stamp in stamps if stamp.get("priced", stamp.get("decimal") is not None))
    eligible = sum(1 for stamp in stamps if stamp.get("eligible"))
    qualified = sum(1 for stamp in stamps if stamp.get("qualifies"))
    if qualified:
        best, cover, anchors, fillers, min_anchors = _cover_diagnostic(provisional)
        if min_anchors:
            counts_text = f"{len(provisional)} provisional pick(s) assessed · {priced} priced · {eligible} eligible · {qualified} qualified ({anchors} anchor, {fillers} filler)"
            if anchors < min_anchors:
                return f"TICKET (DRAFT): none yet — {counts_text}; only {anchors} anchor leg(s) in the qualified pool — cover tickets need at least {min_anchors} (each pick is re-decided and re-stamped at freeze)."
            if best is None:
                return f"TICKET (DRAFT): none yet — {counts_text}; no subset within the caps carries at least {min_anchors} anchor legs (each pick is re-decided and re-stamped at freeze)."
            if cover is not None and best < cover:
                return f"TICKET (DRAFT): none yet — {counts_text}; qualified pool cannot reach the {cover:g}× cover floor within caps with at least {min_anchors} anchor legs (max achievable {best:.3f}×; each pick is re-decided and re-stamped at freeze)."
            if cover is not None:
                return f"TICKET (DRAFT): none yet — {counts_text}; qualified pool reaches {best:.3f}× within caps with at least {min_anchors} anchor legs but no ticket was built from it yet (builder fill; each pick is re-decided and re-stamped at freeze)."
            return f"TICKET (DRAFT): none yet — {counts_text}; no ticket could be built from the qualified pool within caps yet (each pick is re-decided and re-stamped at freeze)."
        if cover is not None and best < cover:
            return f"TICKET (DRAFT): none yet — {len(provisional)} provisional pick(s) assessed · {priced} priced · {eligible} eligible · {qualified} qualified; qualified pool cannot reach the {cover:g}× cover floor within caps (max achievable {best:.3f}×; each pick is re-decided and re-stamped at freeze)."
        if cover is not None:
            return f"TICKET (DRAFT): none yet — {len(provisional)} provisional pick(s) assessed · {priced} priced · {eligible} eligible · {qualified} qualified; qualified pool reaches {best:.3f}× within caps but no ticket was built from it yet (builder fill; each pick is re-decided and re-stamped at freeze)."
        return f"TICKET (DRAFT): none yet — {len(provisional)} provisional pick(s) assessed · {priced} priced · {eligible} eligible · {qualified} qualified; no ticket could be built from the qualified pool within caps yet (each pick is re-decided and re-stamped at freeze)."
    return f"TICKET (DRAFT): none yet — {len(provisional)} provisional pick(s) assessed · {priced} priced · {eligible} eligible · 0 qualified; no leg has cleared the gate yet (each pick is re-decided and re-stamped at freeze)."


def _auto_ticket(rows: list[dict], day: date, report: dict, empty: dict | None = None, provenance: str | None = None, *, footer: bool = True) -> str:
    rows = _ticket_unique(rows)
    provisional = _provisional_picks(report, day)
    counts = _ticket_counts(rows)
    issues = _ticket_coverage(report) if not rows and not empty and report.get("action") != "settle" else []
    scope = {"sports": empty.get("sports"), "league_filter": empty.get("league_filter")} if empty and not rows else report
    lines = [f"=== {day.isoformat()} ===", f"Kickoff date: {day.strftime('%A %d %B %Y')} (SAST, UTC+02:00)", _ticket_scope(scope, rows)]
    if rows:
        lines.extend(["Status: FROZEN PICKS", f"Frozen picks: {counts['picks']} | pending {counts['pending']} | held {counts['held']} | won {counts['won']} | lost {counts['lost']} | void {counts['void']}"])
        stamps = sorted({row["issued_at"] for row in rows if row.get("issued_at")})
        if stamps:
            lines.append(f"Decision frozen at: {_ticket_stamp(stamps[0]) or stamps[0]}")
            if len(stamps) > 1:
                latest = _ticket_stamp(stamps[-1]) or stamps[-1]
                lines.append(f"Latest selection frozen at: {latest}")
        else:
            lines.append("Decision frozen at: unavailable; no timestamp was inferred.")
        headlines, tickets = _ticket_headlines(rows)
        if tickets:
            # The day-level combined line is the first ticket's product —
            # multiplying every priced pick (including gate-failed legs
            # and legs of other tickets) presents a parlay that does not exist.
            prices = [float(leg["decimal"]) for leg in tickets[0]["legs"] if leg.get("result") != "void" and isinstance(leg.get("decimal"), (int, float))]
            legs = f"{len(prices)} legs priced"
        else:
            prices = [float(row["odds"]["decimal"]) for row in rows if isinstance((row.get("odds") or {}).get("decimal"), (int, float))]
            legs = (f"{len(prices)}/{len(rows)} legs priced" if len(prices) < len(rows) else f"{len(prices)} legs priced") + "; all priced picks — not a ticket"
        if prices:
            lines.append(f"Combined odds: {prod(prices):.3f} ({legs})")
        leg_keys = {(leg["league"], leg["fixture_id"]) for one_ticket in tickets for leg in one_ticket["legs"]}
        if tickets:
            rows = [{**row, "_ticket_leg": True} if (row["league"], row["fixture_id"]) in leg_keys else row for row in rows]
        lines.extend(headlines)
    elif empty:
        if provisional:
            lines.append(f"Status: NO FROZEN PICKS YET — {len(provisional)} provisional pick(s) in this scan; each is re-decided when its freeze window opens")
            scanned = _ticket_stamp(report.get("as_of")) or report.get("as_of")
            if scanned:
                lines.append(f"Provisional scan recorded at: {scanned}")
        else:
            lines.extend(["Status: NO PICKS — no qualifying pre-match picks in the recorded scan", f"No-pick scan recorded at: {_ticket_stamp(empty.get('scanned_at')) or empty.get('scanned_at') or 'unknown'}", "Current scan diagnostics are in latest.txt; this date retains the prior successful no-pick scan."])
    elif issues:
        lines.append("Status: UNAVAILABLE — source coverage failed; this is not a no-pick decision.")
    elif report.get("action") == "settle":
        lines.append("Status: NO FROZEN PICKS — settlement-only scan; no prediction scan was run.")
    elif report.get("as_of") and day < datetime.fromisoformat(report["as_of"]).astimezone(SAST).date():
        lines.append("Status: NO FROZEN PICKS — past date; predictions are never issued retroactively.")
    else:
        lines.append("Status: NO PICKS — no qualifying pre-match picks in this scan.")
    if provenance:
        lines.append(f"Evidence: {provenance}")
    if issues:
        lines.append("Coverage: " + "; ".join(issues))
    lines.extend(["", "FROZEN PICKS" if rows else "PROVISIONAL PICKS" if provisional else "NO PICK DETAILS", ""])
    if rows:
        for sport, picks in _ticket_sports(rows).items():
            lines.extend([sport_label(sport).upper(), "─" * len(sport_label(sport))])
            if sport in SPORTS:
                lines.append("EXPERIMENTAL — probability feedback active; not independently validated on live outcomes." if any((row.get("calibration") or {}).get("applied") for row in picks) else "EXPERIMENTAL — not calibrated or validated on live outcomes.")
            else:
                lines.append("321 model: not proven optimal.")
                note = _combo_note(picks)
                if note:
                    lines.append(note)
            lines.extend(_ticket_table(picks))
            lines.append("")
        if provisional:
            lines.append("NOT FROZEN YET — provisional picks (re-decided when the freeze window opens; not graded)")
            lines.extend(_provisional_sections(provisional))
            lines.extend(_draft_block_lines(rows, provisional))
    else:
        reasons = dict((empty or {}).get("reasons") or _ticket_reasons(report, day))
        if provisional:
            for reason in [key for key in reasons if key.startswith("freeze opens")]:
                del reasons[reason]
            lines.append("NOT FROZEN YET — provisional picks (re-decided when the freeze window opens; not graded)")
            lines.extend(_provisional_sections(provisional))
            lines.extend(_draft_block_lines(rows, provisional))
        if reasons:
            for reason, count in reasons.items():
                lines.append(f"- {reason} ({count})")
        elif not provisional and not issues and report.get("action") != "settle":
            lines.append("No qualifying fixture was found in the requested scope; a later scan may discover new pre-match fixtures.")
        lines.append("")
    if footer:
        lines.extend(["Decision evidence: data/automation/ledger.json (fixture ID, selection, model, baseline, edge and issue timestamp).", "Frozen selections never rotate; empty or failed scans do not cancel published picks. Grades refresh from the ledger.", "Filters affect new scans; previously frozen picks stay visible. New distinct fixtures may be added only between freeze open and the freeze cutoff; existing decisions never change.", "Model probabilities are not guarantees; no sport is claimed optimal. Edge is model minus the prior league baseline, in percentage points.", "Status legend: 🟢 WON = graded win; 🔴 LOST = graded loss; ⚪ PENDING = no final; 🟡 HELD = source disagreement or ambiguity; ⚫ VOID = explicit cancellation/abandonment.", "Odds are a single book's ESPN-published prices captured at freeze (or by a later pre-deadline price capture, stamped price_captured_at in the ledger) where available (double-chance prices are implied by devigging the captured 1x2 moneyline, not quoted book prices; no closing line, so CLV is not measured); ROI is a hypothetical flat stake on priced records only, not placed bets. 321 soccer is regulation only; NBA, NFL and NHL winners include overtime."])
    return "\n".join(lines).rstrip() + "\n"


def _ticket_leg_line(leg: dict, by_key: dict, provisional_keys=frozenset()) -> str:
    row = by_key.get((leg["league"], leg["fixture_id"]), {})
    stamp = row.get("ticket") or {}
    try:
        kickoff = datetime.fromisoformat(row["kickoff_utc"]).astimezone(SAST).strftime("%H:%M")
    except (KeyError, TypeError, ValueError):
        kickoff = "—"
    match = f"{row.get('home', '?')} vs {row.get('away', '?')}"
    price = f"{stamp['decimal']:.3f} ({stamp.get('book') or 'book'})" if isinstance(stamp.get("decimal"), (int, float)) else "—"
    ev = f"{stamp['ev']:+.1%}" if isinstance(stamp.get("ev"), (int, float)) else "—"
    if (leg["league"], leg["fixture_id"]) in provisional_keys:
        status = "PROVISIONAL (not frozen)"
    else:
        status = _status_text(row) if row else "—"
        if row.get("score") is not None:
            status += f" ({'–'.join(map(str, row['score']))})"
    return f"{kickoff} | {match} | {_pick_label(row) if row else leg['selection']} | {float(row.get('probability') or 0):.1%} | @{price} | {ev} | {status}"


def _ticket_result_line(ticket: dict) -> str:
    if ticket["status"] == "won":
        return f"Result: WON · +{ticket['units']:.3f}u on flat 1u (paper)"
    if ticket["status"] == "lost":
        return "Result: LOST · -1.000u on flat 1u (paper)"
    if ticket["status"] == "void":
        return "Result: VOID · all legs void; no stake lost (paper)"
    return "Result: OPEN · awaiting settlement (paper)"


def ticket_document(rows: list[dict], day: date, empty: dict | None = None, report: dict | None = None) -> str:
    """Standalone per-date ticket artifact (PICKS_<date>_TICKET.txt).

    Pure rendering of the same stamp-based derivation as the PICKS file's
    ticket lines: no frozen ticket entity is persisted anywhere else, so the
    frozen section can never disagree with the ledger stamps it was derived
    from. When this scan carries provisional picks for the date, a DRAFT
    section previews the ticket from scan-time stamps (the same gate the
    freeze will re-stamp); drafts are presentation-only, never persisted,
    and never settle.
    """
    rows = _ticket_unique(rows)
    headline, ticket = _ticket_headline(rows)
    ticket_headlines, all_tickets = _ticket_headlines(rows)
    provisional = _provisional_picks(report, day) if report else []
    draft_headlines, draft_tickets, draft_rows = _draft_headline(rows, provisional)
    draft_none = _draft_none_line(provisional) if not draft_tickets else None
    frozen_leg_keys = {(leg["league"], leg["fixture_id"]) for one_ticket in all_tickets for leg in one_ticket["legs"]}
    draft_leg_keys = {(leg["league"], leg["fixture_id"]) for one_ticket in draft_tickets for leg in one_ticket["legs"]}
    show_draft = bool(draft_tickets and draft_leg_keys != frozen_leg_keys)
    lines = ["321 AUTO TICKET", "===============", f"Ticket date: {day.isoformat()} (SAST kickoff date)"]
    stamps = [row["ticket"] for row in rows if row.get("ticket")]
    rules = sorted({stamp.get("rule") for stamp in stamps if stamp.get("rule")})
    if rules:
        lines.append(f"Rule: {' · '.join(rules)} · flat 1u (paper) · leg gate: priced moneyline (winner/1x2 or derived double-chance), {_stamped_gate_text(rows)}")
    attempts = sorted({row["issued_at"] for row in rows if row.get("issued_at")})
    if attempts:
        lines.append(f"Decision frozen at: {_ticket_stamp(attempts[0]) or attempts[0]}")
        if len(attempts) > 1:
            lines.append(f"Latest selection frozen at: {_ticket_stamp(attempts[-1]) or attempts[-1]}")
    lines.append("")
    if ticket:
        by_key = {(row.get("league", ""), row.get("fixture_id", "")): row for row in rows}
        for ticket_headline, one_ticket in zip(ticket_headlines, all_tickets):
            lines.append(ticket_headline)
            combined_text = f"{one_ticket['combined_odds']:.3f}" if one_ticket["combined_odds"] is not None else "—"
            model_text = f"{one_ticket['model_probability']:.1%}" if one_ticket["combined_odds"] is not None else "—"
            ev_text = f"{one_ticket['ev']:+.1%}" if one_ticket["ev"] is not None else "—"
            lines.append(f"Combined odds: {combined_text} · Model probability: {model_text} · Ticket EV: {ev_text}")
            lines.append("")
            lines.append("LEGS (ranked from freeze-time stamps)")
            lines.append("Kickoff (SAST) | Match | Selection | Model | @Price | EV | Status")
            for leg in one_ticket["legs"]:
                lines.append(_ticket_leg_line(leg, by_key))
            lines.append("")
            lines.append(_ticket_result_line(one_ticket))
            lines.append("")
    elif headline and not show_draft:
        lines.append(headline)
    elif rows and not show_draft:
        lines.append("TICKET: none — picks for this date carry no ticket stamps (frozen before ticket pricing); no legs were assessed.")
    elif draft_none and not ticket:
        lines.append(draft_none)
    elif empty and not show_draft:
        lines.append("TICKET: none today — no frozen picks for this date (no qualifying pre-match picks in the recorded scan).")
    elif not show_draft:
        lines.append("TICKET: unavailable — no frozen picks recorded for this date; this is not a no-ticket decision.")
    if show_draft:
        lines.append("")
        lines.append(f"DRAFT TICKET ({draft_tickets[0]['rule']}) — known before freeze; regenerates each run and is re-decided at freeze. Only frozen stamps settle; a draft never settles.")
        if report and report.get("as_of"):
            lines.append(f"Draft assessed at: {_ticket_stamp(report['as_of']) or report['as_of']} (this scan)")
        by_key = {(row.get("league", ""), row.get("fixture_id", "")): row for row in draft_rows}
        provisional_keys = {(row.get("league", ""), row.get("fixture_id", "")) for row in provisional}
        for draft_headline, draft_ticket in zip(draft_headlines, draft_tickets):
            lines.append(draft_headline)
            combined_text = f"{draft_ticket['combined_odds']:.3f}" if draft_ticket["combined_odds"] is not None else "—"
            model_text = f"{draft_ticket['model_probability']:.1%}" if draft_ticket["combined_odds"] is not None else "—"
            ev_text = f"{draft_ticket['ev']:+.1%}" if draft_ticket["ev"] is not None else "—"
            lines.append(f"Combined odds: {combined_text} · Model probability: {model_text} · Ticket EV: {ev_text}")
            lines.append("")
            lines.append("LEGS (draft: frozen legs as marked; provisional legs not frozen)")
            lines.append("Kickoff (SAST) | Match | Selection | Model | @Price | EV | Status")
            for leg in draft_ticket["legs"]:
                lines.append(_ticket_leg_line(leg, by_key, provisional_keys))
            lines.append("")
    if stamps:
        priced = sum(1 for stamp in stamps if stamp.get("priced", stamp.get("decimal") is not None))
        eligible = sum(1 for stamp in stamps if stamp.get("eligible"))
        qualified = sum(1 for stamp in stamps if stamp.get("qualifies"))
        # Filler segment only on cover-legged days (stamps carrying the
        # filler gate): legacy days count qualified legs exactly as before.
        fillers = sum(
            1 for stamp in stamps
            if stamp.get("qualifies") and not _ticket_anchor(stamp)
            and isinstance(stamp.get("filler_min_probability"), (int, float)) and not isinstance(stamp.get("filler_min_probability"), bool)
        )
        filler_text = f" · {fillers} filler-eligible" if fillers else ""
        lines.append("")
        lines.append(f"Gate census (this date): {len(rows)} pick(s) · {priced} priced · {len(stamps) - priced} unpriced · {eligible} eligible · {qualified} qualified{filler_text}.")
    footer = "Prices are a single book's ESPN-published odds captured at freeze or by a later pre-deadline capture (double-chance legs use prices implied by devigging the captured 1x2 moneyline, not quoted book prices); no closing line is captured, so closing-line value is not measured. Derived from the stamps in data/automation/ledger.json (selection and probability frozen at issue; only the price stamp may be captured by a later pre-deadline scan) — identical derivation from those stamps on every run; a paper record, not placed bets."
    if show_draft:
        footer += " The DRAFT section above is a scan-time preview only; it is not derived from the ledger and never settles."
    lines.extend(["", footer])
    return "\n".join(lines).rstrip() + "\n"


def _report_picks_files(report: dict) -> list[str]:
    paths = report.get("picks_files") or [ticket["file"] for ticket in report.get("tickets", [])]
    if not paths and report.get("picks_file"):
        paths = [report["picks_file"]]
    paths = list(dict.fromkeys(paths))
    paths.extend(path for path in report.get("ticket_files", []) if path not in paths)
    return paths


def _plain_latest(report: dict) -> str:
    lines = ["321 SPORTS AUTOMATION REPORT", "=" * 28, f"Run: {report['as_of_sast']} | {report['action']} | {report['mode']} | horizon {report['days']} day(s)", _ticket_scope(report)]
    if report.get("provenance"):
        lines.append(f"Evidence: {report['provenance']}")
    lines.append({"ok": "Source: ESPN available.", "degraded": "Source: ESPN degraded - partial failures are listed under WARNINGS/ERRORS; published frozen picks are preserved.", "unavailable": "Source: ESPN unavailable - see ERRORS; published frozen picks are preserved and this is not a no-pick result."}.get(report.get("source_status", "ok"), "Source: ESPN status unknown."))
    scan_gap = report.get("scan_gap") or {}
    if scan_gap.get("late_freeze_enabled"):
        lines.append(f"Scan gap detected: previous scan at {scan_gap.get('previous_scan_at')} ({scan_gap.get('gap_hours')}h ago) — picks whose freeze window was missed may freeze late, until {LATE_FREEZE_BEFORE_MINUTES} minutes before kickoff; late freezes are flagged late_freeze_after_scan_gap in the ledger.")
    lines.extend(["", "PICKS FILES", "One human-readable file per SAST kickoff date.", f"New picks freeze between {_freeze_opens_window(report.get('freeze_opens_before_hours', DEFAULT_FREEZE_OPENS_BEFORE_HOURS))} and {_freeze_window(report.get('freeze_before_minutes', DEFAULT_FREEZE_BEFORE_MINUTES))} before kickoff; existing decisions never rotate."])
    lines.extend(_report_picks_files(report))
    for ticket in report.get("tickets", []):
        lines.append(f"{ticket['date']} | {ticket['status']} | {ticket['picks']} frozen pick(s) | {ticket['file']}")
    if not report.get("tickets") and report.get("action") == "benchmark":
        lines.append("Benchmark mode does not issue picks or write picks files.")
    lines.extend(["", "MODEL STATUS"])
    if "soccer" in report.get("sports", ["soccer"]):
        lines.append("321: not proven optimal.")
    if any(sport in report.get("sports", []) for sport in SPORTS):
        winner_sports = [sport for sport in report.get("sports", []) if sport in SPORTS]
        active = any(data.get("status") == "active" for scope, data in report.get("calibration", {}).get("scopes", {}).items() if scope.startswith(tuple(f"{sport}:" for sport in winner_sports)))
        label = "/".join(SPORTS[sport].label for sport in winner_sports)
        lines.append(f"{label}: experimental; probability feedback active, not independently validated on live outcomes." if active else f"{label}: experimental; not calibrated or validated on live outcomes.")
    lines.extend(["", "PROBABILITY CALIBRATION", *(_calibration_lines(report) or ["No reliability observations are available."]), "", "PREDICTIONS"])
    if report.get("predictions"):
        lines.append(f"{len(_ticket_unique(report['predictions']))} frozen pick(s) in this window; selections are listed once in their SAST kickoff-date file.")
    else:
        lines.append("UNAVAILABLE — source coverage failed; no-pick not established." if report.get("errors") else "Benchmark mode does not issue picks." if report.get("action") == "benchmark" else "No qualifying pre-match picks were issued in this window.")
    lines.extend(["", "SETTLEMENT"])
    if report.get("settlements"):
        for row in report["settlements"]:
            score = "–".join(map(str, row["score"])) if row.get("score") is not None else "—"
            lines.append(f"{row['home']} vs {row['away']} | {row['result']} | score {score} | {row.get('settlement_source') or row.get('hold_reason') or 'pending'}")
    else:
        lines.append("No frozen picks were due for settlement.")
    lines.extend(["", "COVERAGE / NO PREDICTION"])
    if report.get("errors"):
        lines.append("CURRENT COVERAGE: UNAVAILABLE — source coverage failed; published frozen picks are retained.")
    discovery = report.get("discovery", {})
    if discovery:
        lines.append(f"Discovered {discovery.get('directory_leagues', 0)} leagues; selected {discovery.get('selected_leagues', 0)}; source {discovery.get('source', 'unknown')}.")
    slug_boards = discovery.get("slug_boards") or {}
    if slug_boards:
        lines.append("Slug boards: " + "; ".join(f"{slug} {info['raw_events']} events/{info['parsed']} parsed" for slug, info in sorted(slug_boards.items())) + ".")
    for row in report.get("coverage", []):
        if row.get("status") == "ok":
            lines.append(f"{row.get('league_name', row['league'])}: {row['fixtures']} fixtures; {row['finished']} finished; {row['scheduled']} scheduled.")
        else:
            lines.append(f"{row.get('league_name', row['league'])}: {row.get('error') or row.get('status', 'unavailable')}.")
    for row in report.get("no_predictions", [])[:50]:
        lines.append(f"{row['home']} vs {row['away']} ({row.get('league_name', row['league'])}): {row['reason']}")
    if len(report.get("no_predictions", [])) > 50:
        lines.append(f"{len(report['no_predictions']) - 50} additional no-prediction entries are omitted from this text report.")
    for key, title in (("warnings", "WARNINGS"), ("errors", "ERRORS")):
        if report.get(key):
            lines.extend(["", title])
            lines.extend(f"- {item}" for item in report[key])
    benchmark_mode = report.get("action") == "benchmark"
    if benchmark_mode:
        # Benchmark isolation: no picks are issued, so live-accuracy and
        # factor-census sections would read as system failure. One line.
        lines.extend(["", "Benchmark replay issues no picks — live accuracy and factor census are not measured in this mode."])
    else:
        lines.extend(["", "LIVE ACCURACY (SETTLED FROZEN PICKS ONLY)"])
        overall = report["metrics"]["overall"]
        lines.append(f"Frozen picks: {overall['issued']} | won {overall['won']} | lost {overall['lost']} | pending/held {overall['pending']} | void {overall['void']}.")
        lines.append(f"Hit rate: {overall['hit_rate'] if overall['hit_rate'] is not None else 'not measured'} | model Brier: {overall['model_brier'] if overall['model_brier'] is not None else 'not measured'} | raw model Brier: {overall.get('raw_model_brier') if overall.get('raw_model_brier') is not None else 'not measured'} | baseline Brier: {overall['baseline_brier'] if overall['baseline_brier'] is not None else 'not measured'} | {overall['verdict']}.")
        evidence = report.get("accuracy_evidence") or {}
        if evidence:
            lines.append(f"Basis: {evidence.get('settled_frozen_picks', 0)} settled frozen pick(s) ({evidence.get('current_model_settled_frozen_picks', 0)} from the current model version); status {evidence.get('live_accuracy_status', 'unproven')}.")
            lines.append("Walk-forward replay and calibration sections above are historical diagnostics, not live accuracy.")
    if report.get("benchmark"):
        lines.extend(["", "BENCHMARK", "Brier summed over selections per fixture (winner markets: 2 selections, coinflip baseline 0.5). n = fixtures with a forecast and final result in the walk-forward replay; calibration-section counts fit the reliability curve on observations available before each day, so n differs by sample design — compare deltas within a section, not n across sections."])
        for league, data in report["benchmark"].items():
            market = "winner" if "winner" in data else "1x2"
            row = data[market]
            lines.append(f"{league} | {market} | model Brier (calibrated) {row['model_brier'] if row['model_brier'] is not None else 'not measured'} | raw model Brier {row.get('raw_model_brier') if row.get('raw_model_brier') is not None else 'not measured'} | baseline Brier {row['baseline_brier'] if row['baseline_brier'] is not None else 'not measured'} | n={row['n']}")
        lines.extend(_benchmark_extra_lines(report))
    factor_lines = [] if benchmark_mode else _factor_lines(report["metrics"])
    if factor_lines:
        lines.extend(["", "FACTOR CENSUS (SETTLED FROZEN PICKS)", *factor_lines])
        lines.append("Bucket deltas are actual win% minus mean model probability; buckets under n=30 show counts only (collecting) — deltas there are noise until n≥30, reviewable at n≥50. Window positions come from fetched history before kickoff, not official tables; with this many buckets some extremes are expected by chance.")
    lines.extend(["", "Odds are a single book's ESPN-published prices captured at freeze (or by a later pre-deadline price capture, stamped price_captured_at in the ledger) where available (double-chance prices are implied by devigging the captured 1x2 moneyline, not quoted book prices; no closing line, so CLV is not measured); ROI is a hypothetical flat stake on priced records only, not placed bets. Model probabilities are not guarantees; no sport is claimed optimal."])
    return "\n".join(lines).rstrip() + "\n"



def _factor_lines(metrics: dict) -> list[str]:
    """Render the factor buckets _metrics() computed over settled picks.

    Counts always render; win-rate deltas are suppressed below
    ``MIN_N_DISPLAY`` settled picks (the segment registry's collecting
    rule, applied to the exploratory census buckets too) so small-n
    noise never presents as a finding.
    """
    factors = (metrics or {}).get("factors") or {}
    sections = factors.get("sections") or []
    lines: list[str] = []
    for section in sections:
        lines.append(f"{section['title']}:")
        for bucket in section["buckets"]:
            counts = f"n={bucket['picks']} W{bucket['wins']}/L{bucket['losses']}"
            if bucket["picks"] < MIN_N_DISPLAY:
                lines.append(f"  {bucket['label']}: {counts} (collecting — delta hidden until n≥{MIN_N_DISPLAY})")
            else:
                lines.append(
                    f"  {bucket['label']}: {counts} "
                    f"win {bucket['win_rate']:.1%} vs model {bucket['mean_probability']:.1%} (delta {bucket['delta_pp']:+.1f}pp)"
                )
        if not section["buckets"]:
            lines.append("  no settled picks yet")
    segment_rows = factors.get("segments") or []
    if segment_rows:
        lines.append("Pre-registered segments:")
        for segment in segment_rows:
            counts = f"n={segment['n']} W{segment['wins']}/L{segment['losses']}"
            if segment["delta_pp"] is None:
                lines.append(f"  {segment['title']} [{segment['id']}]: {counts} ({segment['display']})")
            else:
                lines.append(
                    f"  {segment['title']} [{segment['id']}]: {counts} "
                    f"win {segment['hit_rate']:.1%} vs model {segment['mean_probability']:.1%} "
                    f"(delta {segment['delta_pp']:+.1f}pp, σ {segment['sigma_pp']:.1f}pp) [{segment['display']}]"
                )
    coverage = factors.get("rest_coverage") or {}
    if coverage.get("settled"):
        lines.append(
            f"Rest stamp coverage: {coverage['with_rest_days']}/{coverage['settled']} settled picks "
            f"carry rest_days ({coverage['coverage']:.0%})"
        )
    return lines

def _ticket_performance(metrics: dict, calibration: dict | None = None) -> str:
    overall = metrics["overall"]
    lines = ["321 AUTO TICKETS PERFORMANCE", "============================", f"Frozen picks: {overall['issued']} | won {overall['won']} | lost {overall['lost']} | pending/held {overall['pending']} | void {overall['void']}", f"Hit rate: {overall['hit_rate'] if overall['hit_rate'] is not None else 'not measured'} | model Brier: {overall['model_brier'] if overall['model_brier'] is not None else 'not measured'} | raw model Brier: {overall.get('raw_model_brier') if overall.get('raw_model_brier') is not None else 'not measured'} | baseline Brier: {overall['baseline_brier'] if overall['baseline_brier'] is not None else 'not measured'}", f"Verdict: {overall['verdict']}. Fewer than 30 comparable observations is insufficient sample."]
    if overall.get("priced_settled"):
        roi_text = f"{overall['flat_roi']:+.1%}" if overall.get("flat_roi") is not None else "not measured"
        lines.append(f"Flat-stake ROI (priced picks only): {overall.get('flat_roi_units', 0):+.2f}u on {overall.get('flat_roi_staked', 0)}u staked ({roi_text}) · {overall['priced_settled']} priced settled of {overall['settled']}")
    tickets = metrics.get("tickets") or {}
    if tickets.get("issued"):
        ticket_roi = f"{tickets['flat_roi']:+.1%}" if tickets.get("flat_roi") is not None else "not measured"
        lines.append(f"Tickets: {tickets.get('settled', 0)} settled of {tickets.get('issued', 0)} issued (won {tickets.get('won', 0)} / lost {tickets.get('lost', 0)} / open {tickets.get('open', 0)} / void {tickets.get('void', 0)}) · flat ROI {tickets.get('flat_roi_units', 0):+.2f}u on {tickets.get('flat_roi_staked', 0)}u ({ticket_roi}) · verdict {tickets.get('verdict', 'insufficient_sample')}")
    if tickets.get("suspended"):
        lines.append("TICKET STAKING SUSPENDED — cumulative ticket ROI breached the loss limit; new legs do not qualify under the current rule version.")
    for sport, row in metrics.get("by_sport", {}).items():
        if row.get("priced_settled"):
            sport_roi = f"{row['flat_roi']:+.1%}" if row.get("flat_roi") is not None else "not measured"
            lines.append(f"{sport_label(sport)} priced ROI: {row.get('flat_roi_units', 0):+.2f}u on {row.get('flat_roi_staked', 0)}u ({sport_roi}) · {row['priced_settled']} priced settled")
    for market, row in sorted(metrics.get("by_market", {}).items()):
        if row.get("priced_settled"):
            market_roi = f"{row['flat_roi']:+.1%}" if row.get("flat_roi") is not None else "not measured"
            lines.append(f"Market {market} priced ROI: {row.get('flat_roi_units', 0):+.2f}u on {row.get('flat_roi_staked', 0)}u ({market_roi}) · {row['priced_settled']} priced settled")
    for scope, row in sorted(metrics.get("ticket_eligibility", {}).items()):
        lines.append(f"Ticket eligibility {scope}: priced {row.get('priced', 0)} · unpriced {row.get('unpriced', 0)} · eligible {row.get('eligible', 0)} · qualified {row.get('qualified', 0)}")
    tier_lines = metrics.get("tier_panel_lines") or []
    if tier_lines:
        lines.extend(["", *tier_lines])
    probe = metrics.get("goalie_probe") or {}
    if probe.get("verdict"):
        lines.append(f"NHL goalie probe: {probe.get('stored_events', 0)} pre-kickoff events stored · {probe['verdict']}")
    for sport, row in metrics.get("by_sport", {}).items():
        lines.append(f"{sport_label(sport)}: {row['issued']} frozen | won {row['won']} | lost {row['lost']} | pending/held {row['pending']} | void {row['void']}")
    factor_lines = _factor_lines(metrics)
    if factor_lines:
        lines.extend(["", "FACTOR CENSUS (SETTLED PICKS)", *factor_lines])
        lines.append("Window positions are from fetched history before kickoff, not official tables; buckets under n=30 show counts only (collecting) — deltas there are small-n noise until n≥30, reviewable at n≥50.")
    if calibration:
        lines.extend(["", "PROBABILITY CALIBRATION", *_calibration_lines({"calibration": calibration})])
    lines.extend(["", "Prices are a single book's ESPN-published odds captured at freeze or by a later pre-deadline capture (double-chance legs use prices implied by devigging the captured 1x2 moneyline, not quoted book prices); no closing line is captured, so closing-line value is not measured. ROI is a hypothetical flat 1-unit stake per ticket (and per priced pick above), not placed bets. This is an analytical record, not a betting or profit claim."])
    return "\n".join(lines) + "\n"


def _markdown(report: dict) -> str:
    status = []
    if "soccer" in report.get("sports", ["soccer"]):
        status.append("321 is not proven optimal")
    if any(sport in report.get("sports", []) for sport in SPORTS):
        winner_sports = [sport for sport in report.get("sports", []) if sport in SPORTS]
        active = any(data.get("status") == "active" for scope, data in report.get("calibration", {}).get("scopes", {}).items() if scope.startswith(tuple(f"{sport}:" for sport in winner_sports)))
        label = "/".join(SPORTS[sport].label for sport in winner_sports)
        status.append(f"{label} are experimental; probability feedback is active but not independently validated on live outcomes" if active else f"{label} are experimental and not calibrated or validated on live outcomes")
    lines = ["# Sports automation report", "", f"Run: **{report['as_of_sast']}** · {report['action']} · {report['mode']} · horizon {report['days']} day(s)", ""]
    if status:
        lines.extend([f"Model status: {'; '.join(status)}.", ""])
    if report.get("sports"):
        lines.extend([f"Sports: {', '.join(sport_label(sport) for sport in report['sports'])}.", ""])
    lines.extend(["## Picks", "", "One human-readable file per SAST kickoff date:", *[f"- `{path}`" for path in _report_picks_files(report)], "", f"New picks freeze between {_freeze_opens_window(report.get('freeze_opens_before_hours', DEFAULT_FREEZE_OPENS_BEFORE_HOURS))} and {_freeze_window(report.get('freeze_before_minutes', DEFAULT_FREEZE_BEFORE_MINUTES))} before kickoff; existing decisions never rotate.", ""])
    if report["predictions"]:
        picks = sorted(_ticket_unique(report["predictions"]), key=lambda row: (row["kickoff_utc"], row.get("league_name", row["league"]), row["home"], row["away"]))
        lines.extend([f"**{len(picks)} frozen picks** in this window. Kickoffs are in South Africa Standard Time (SAST). Edge is model minus baseline in percentage points. Selections are also listed once in their kickoff-date file.", "", "| Kickoff (SAST) | League | Match | Selection | Model | Baseline | Edge | Status |", "|---|---|---|---|---|---|---|---|"])
        for row in picks:
            kickoff = datetime.fromisoformat(row["kickoff_utc"]).astimezone(SAST).strftime("%Y-%m-%d %H:%M")
            status = f"**{_status_text(row)}**"
            if row.get("score") is not None:
                status += f" ({'–'.join(map(str, row['score']))})"
            lines.append(f"| {kickoff} | {_clean(row.get('league_name', row['league']))} | {_clean(row['home'])} – {_clean(row['away'])} | {_clean(_pick_label(row))} | {row['probability']:.1%} | {row['baseline']:.1%} | {_edge(row) * 100:+.1f} pp | {status} |")
        lines.append("")
    else:
        lines.append("No pre-match picks were issued because source coverage failed." if report["errors"] else "No qualifying pre-match picks were issued in this window.")
    lines += ["", "## Settlement", ""]
    if report["settlements"]:
        lines += ["| Fixture | Result | Score | Source |", "|---|---|---|---|"]
        for row in report["settlements"]:
            score = "–".join(map(str, row["score"])) if row.get("score") else "—"
            lines.append(f"| {row['home']} – {row['away']} | **{_status_text(row)}** | {score} | {row.get('settlement_source') or row.get('hold_reason') or 'pending'} |")
    else:
        lines.append("No frozen picks were due for settlement.")
    factor_lines = [] if report.get("action") == "benchmark" else _factor_lines(report["metrics"])
    if factor_lines:
        lines += ["", "## Factor census (settled picks)", "", "```", *factor_lines, "```", ""]
    lines += ["", "## Coverage / no prediction", ""]
    discovery = report.get("discovery", {})
    if discovery:
        lines.append(f"Discovered **{discovery.get('directory_leagues', 0)}** ESPN leagues; selected **{discovery.get('selected_leagues', 0)}**; sports `{', '.join(sport_label(sport) for sport in report.get('sports', ['soccer']))}`; filter `{report.get('league_filter', 'all')}`.")
    if report["coverage"]:
        for row in report["coverage"]:
            if row.get("status") == "ok":
                lines.append(f"- **{row.get('league_name', row['league'])}**: {row['fixtures']} fixtures parsed; {row['finished']} finished; {row['scheduled']} scheduled; snapshot `{row['sha256'][:12]}`")
            else:
                lines.append(f"- **{row.get('league_name', row['league'])}**: unavailable ({row.get('error', 'unknown')})")
    if report["no_predictions"]:
        for row in report["no_predictions"][:50]:
            lines.append(f"- {row['home']} – {row['away']} ({row.get('league_name', row['league'])}): {row['reason']}")
        if len(report["no_predictions"]) > 50:
            lines.append(f"- … {len(report['no_predictions']) - 50} additional no-prediction entries are omitted from this text report.")
    if report.get("warnings"):
        lines += ["", "## Warnings", ""]
        lines.extend(f"- {warning}" for warning in report["warnings"])
    if report["errors"]:
        lines += ["", "## Errors", ""]
        lines.extend(f"- {error}" for error in report["errors"])
    lines += ["", "## Accuracy", "", "Historical Brier is a diagnostic, not a guarantee. Lower is better; `insufficient_sample` means fewer than 30 comparable observations.", ""]
    if report.get("action") == "benchmark":
        lines.append("Benchmark replay issues no picks — live accuracy and factor census are not measured in this mode.")
    else:
        overall = report["metrics"]["overall"]
        lines.append(f"Frozen picks: {overall['issued']} · won {overall['won']} · lost {overall['lost']} · pending/held {overall['pending']} · void {overall['void']}.")
        evidence = report.get("accuracy_evidence") or {}
        if evidence:
            lines.append(f"Live accuracy basis: settled frozen picks only ({evidence.get('settled_frozen_picks', 0)} settled, {evidence.get('current_model_settled_frozen_picks', 0)} from the current model version); status `{evidence.get('live_accuracy_status', 'unproven')}`. Walk-forward replay and calibration diagnostics are not live accuracy.")
    if report.get("calibration"):
        lines.extend(["", "## Probability calibration", ""])
        lines.extend(f"- {line}" for line in _calibration_lines(report))
    if report.get("benchmark"):
        lines += ["", "Brier summed over selections per fixture (winner markets: 2 selections, coinflip baseline 0.5). n counts fixtures with a forecast and result in the walk-forward replay; calibration-section counts differ by sample design.", "", "| League | Market | Model Brier (calibrated) | Raw model Brier | Baseline Brier | n |", "|---|---|---:|---:|---:|---:|"]
        for league, data in report["benchmark"].items():
            market = "winner" if "winner" in data else "1x2"
            row = data[market]
            lines.append(f"| {league} | {market} | {row['model_brier'] if row['model_brier'] is not None else '—'} | {row.get('raw_model_brier') if row.get('raw_model_brier') is not None else '—'} | {row['baseline_brier'] if row['baseline_brier'] is not None else '—'} | {row['n']} |")
        lines.extend(["", *[f"- {line}" for line in _benchmark_extra_lines(report)]])
    return "\n".join(lines) + "\n"
