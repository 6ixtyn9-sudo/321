"""Freeze-time context stamps and the settled-pick factor census.

Two halves of the same loop:

- ``context_stamp`` runs at freeze time, over the same fetched history
  window the model already uses, and stamps what the table looked like
  *before kickoff*: window position/PPG, last-five form, venue splits,
  rest days, streaks and head-to-head. It changes no probability; it is
  evidence recorded alongside the decision, in the append-only spirit of
  the ticket stamp.
- ``factor_report`` mines settled frozen picks by those stamped factors
  (plus probability band, market, price-vs-model and calibration
  adjustment, which older records already carry) and reports, per bucket,
  how often picks actually won versus how often the model said they
  would. A bucket delta near zero means the model already prices that
  factor in; a persistent large delta is where a real common factor in
  wins/losses would show up. Nothing here adjusts a probability — it
  only measures, so any future model change is justified by stamped
  evidence rather than anecdote.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, time

from .source import SAST, normalise_team

CONTEXT_VERSION = 1
NO_STAMP = "no context stamp"
UNKNOWN = "unknown/no context stamp"


def _when(row) -> datetime | None:
    kickoff = getattr(row, "kickoff", None)
    if kickoff is not None:
        return kickoff
    day = getattr(row, "day", None)
    return datetime.combine(day, time.min, tzinfo=SAST) if day is not None else None


def _points(own: int, opponent: int, sport: str) -> float:
    if sport == "soccer":
        return 3 if own > opponent else 1 if own == opponent else 0
    return 1.0 if own > opponent else 0.5 if own == opponent else 0.0


def _result_letter(own: int, opponent: int) -> str:
    return "W" if own > opponent else "D" if own == opponent else "L"


def _empty_team(name: str) -> dict:
    return {
        "name": name,
        "played": 0,
        "won": 0,
        "drawn": 0,
        "lost": 0,
        "goals_for": 0,
        "goals_against": 0,
        "goal_difference": 0,
        "points": 0,
        "ppg": None,
        "position": None,
        "ppg_position": None,
        "season_progress": None,
        "last5": {"games": 0, "points": 0, "won": 0, "drawn": 0, "lost": 0, "goals_for": 0, "goals_against": 0, "results": ""},
        "venue": {"played": 0, "points": 0, "goals_for": 0, "goals_against": 0},
        "rest_days": None,
        "streak": None,
    }


def context_stamp(rows, fixture, sport: str) -> dict:
    """Table/form/rest context for one fixture, from finished history only.

    ``rows`` is the league's fetched fixture list (the same list the model
    forecasts from). Only matches strictly before this kickoff count, so
    the stamp is honest freeze-time evidence and can never leak the
    result being predicted. Positions are positions *within the fetched
    history window*, labelled as such — with a 120-day window they track
    recent league standing rather than reproducing the official table
    from round one.
    """
    kickoff = _when(fixture)
    home_key = normalise_team(fixture.home)
    away_key = normalise_team(fixture.away)
    stamp = {
        "version": CONTEXT_VERSION,
        "basis": "fetched_history_window_before_kickoff",
        "history_finished_games": 0,
        "league_teams": 0,
        "max_played": 0,
        "home": _empty_team(fixture.home),
        "away": _empty_team(fixture.away),
        "h2h": {"meetings": 0, "home_wins": 0, "draws": 0, "away_wins": 0, "last": None},
    }
    if kickoff is None:
        return stamp
    finished = []
    seen_ids = set()
    for row in rows or []:
        when = _when(row)
        if when is None or when >= kickoff or getattr(row, "fixture_id", None) == fixture.fixture_id:
            continue
        score = getattr(row, "score", None)
        status = getattr(row, "status", None)
        if score is None or (status is not None and status != "finished"):
            continue
        fixture_id = getattr(row, "fixture_id", "")
        if fixture_id and fixture_id in seen_ids:
            continue
        seen_ids.add(fixture_id)
        finished.append({
            "when": when,
            "day": getattr(row, "day", None).isoformat() if getattr(row, "day", None) is not None else when.astimezone(SAST).date().isoformat(),
            "home": row.home,
            "away": row.away,
            "home_key": normalise_team(row.home),
            "away_key": normalise_team(row.away),
            "home_goals": score[0],
            "away_goals": score[1],
        })
    finished.sort(key=lambda item: item["when"])

    table: dict[str, dict] = {}
    matches_by_team: dict[str, list[dict]] = defaultdict(list)
    for match in finished:
        for key, name, own, opponent, role in (
            (match["home_key"], match["home"], match["home_goals"], match["away_goals"], "home"),
            (match["away_key"], match["away"], match["away_goals"], match["home_goals"], "away"),
        ):
            entry = table.setdefault(key, {"name": name, "played": 0, "won": 0, "drawn": 0, "lost": 0, "goals_for": 0, "goals_against": 0, "points": 0.0})
            entry["played"] += 1
            entry["goals_for"] += own
            entry["goals_against"] += opponent
            entry["points"] += _points(own, opponent, sport)
            letter = _result_letter(own, opponent)
            entry[{"W": "won", "D": "drawn", "L": "lost"}[letter]] += 1
            matches_by_team[key].append({"when": match["when"], "role": role, "own": own, "opponent": opponent, "letter": letter})

    def _ranked(keyfn):
        ordered = sorted(table.items(), key=lambda item: (*keyfn(item[1]), item[1]["name"]))
        return {key: index + 1 for index, (key, _) in enumerate(ordered)}

    positions = _ranked(lambda e: (-e["points"], -(e["goals_for"] - e["goals_against"]), -e["goals_for"]))
    ppg_positions = _ranked(lambda e: (-(e["points"] / e["played"]) if e["played"] else 0.0, -e["points"]))

    def team_context(key: str, fallback_name: str, venue_role: str) -> dict:
        entry = table.get(key)
        team = _empty_team(entry["name"] if entry else fallback_name)
        if entry:
            team.update({
                "played": entry["played"],
                "won": entry["won"],
                "drawn": entry["drawn"],
                "lost": entry["lost"],
                "goals_for": entry["goals_for"],
                "goals_against": entry["goals_against"],
                "goal_difference": entry["goals_for"] - entry["goals_against"],
                "points": entry["points"],
                "ppg": round(entry["points"] / entry["played"], 3) if entry["played"] else None,
                "position": positions.get(key),
                "ppg_position": ppg_positions.get(key),
            })
        own_matches = matches_by_team.get(key, [])
        last5 = own_matches[-5:]
        team["last5"] = {
            "games": len(last5),
            "points": sum(_points(m["own"], m["opponent"], sport) for m in last5),
            "won": sum(m["letter"] == "W" for m in last5),
            "drawn": sum(m["letter"] == "D" for m in last5),
            "lost": sum(m["letter"] == "L" for m in last5),
            "goals_for": sum(m["own"] for m in last5),
            "goals_against": sum(m["opponent"] for m in last5),
            "results": "".join(m["letter"] for m in last5),
        }
        venue = [m for m in own_matches if m["role"] == venue_role]
        team["venue"] = {
            "played": len(venue),
            "points": sum(_points(m["own"], m["opponent"], sport) for m in venue),
            "goals_for": sum(m["own"] for m in venue),
            "goals_against": sum(m["opponent"] for m in venue),
        }
        if own_matches and own_matches[-1]["letter"]:
            streak_letter = own_matches[-1]["letter"]
            streak_count = 0
            for match in reversed(own_matches):
                if match["letter"] != streak_letter:
                    break
                streak_count += 1
            team["streak"] = {"result": streak_letter, "count": streak_count}
        if own_matches:
            # Rest since the last *played* match: a postponed fixture that
            # never happened exerts no effort and must not shorten it.
            team["rest_days"] = round((kickoff - own_matches[-1]["when"]).total_seconds() / 86400, 2)
        return team

    max_played = max((entry["played"] for entry in table.values()), default=0)
    home_ctx = team_context(home_key, fixture.home, "home")
    away_ctx = team_context(away_key, fixture.away, "away")
    for team in (home_ctx, away_ctx):
        if max_played and team["played"]:
            team["season_progress"] = round(team["played"] / max_played, 3)

    h2h_matches = [m for m in finished if {m["home_key"], m["away_key"]} == {home_key, away_key}]
    h2h = {"meetings": len(h2h_matches), "home_wins": 0, "draws": 0, "away_wins": 0, "last": None}
    for match in h2h_matches:
        home_goals, away_goals = (match["home_goals"], match["away_goals"]) if match["home_key"] == home_key else (match["away_goals"], match["home_goals"])
        if home_goals > away_goals:
            h2h["home_wins"] += 1
        elif home_goals < away_goals:
            h2h["away_wins"] += 1
        else:
            h2h["draws"] += 1
    if h2h_matches:
        last = h2h_matches[-1]
        h2h["last"] = {"day": last["day"], "home": last["home"], "away": last["away"], "score": [last["home_goals"], last["away_goals"]]}

    stamp.update({
        "history_finished_games": len(finished),
        "league_teams": len(table),
        "max_played": max_played,
        "home": home_ctx,
        "away": away_ctx,
        "h2h": h2h,
    })
    return stamp


def _backed_side(record: dict) -> str | None:
    selection = str(record.get("selection", ""))
    if record.get("market") == "winner":
        return selection if selection in ("home", "away") else None
    return {"1": "home", "1X": "home", "2": "away", "X2": "away"}.get(selection)


def _context_side(record: dict, side: str | None) -> dict | None:
    if side is None:
        return None
    context = record.get("context") or {}
    value = context.get(side)
    return value if isinstance(value, dict) and value else None


def _position_band(record: dict, side: str | None) -> str:
    team = _context_side(record, side)
    context = record.get("context") or {}
    position = team.get("position") if team else None
    league_teams = context.get("league_teams")
    if not isinstance(position, int) or not isinstance(league_teams, int) or not league_teams:
        return NO_STAMP
    share = position / league_teams
    return "top quartile" if share <= 0.25 else "bottom quartile" if share >= 0.75 else "middle half"


def _prob_band(record: dict) -> str:
    probability = record.get("probability") or 0.0
    if probability < 0.60:
        return "model <60%"
    if probability < 0.70:
        return "model 60-70%"
    if probability < 0.80:
        return "model 70-80%"
    return "model 80%+"


def _edge_band(record: dict) -> str:
    edge = record.get("edge")
    if not isinstance(edge, (int, float)):
        return "unknown"
    pp = edge * 100
    return "edge <10pp" if pp < 10 else "edge 10-20pp" if pp < 20 else "edge 20pp+"


def _calibration_band(record: dict) -> str:
    raw = record.get("raw_probability")
    probability = record.get("probability")
    if not isinstance(raw, (int, float)) or not isinstance(probability, (int, float)):
        return "unknown"
    adjustment = (probability - raw) * 100
    return "calibration <-2pp" if adjustment < -2 else "calibration -2..+2pp" if adjustment <= 2 else "calibration >+2pp"


def _price_band(record: dict) -> str:
    decimal = (record.get("odds") or {}).get("decimal")
    probability = record.get("probability")
    if not isinstance(decimal, (int, float)) or decimal <= 1 or not isinstance(probability, (int, float)):
        return "unpriced"
    diff = (probability - 1.0 / decimal) * 100
    return "model below price" if diff < 0 else "model 0-10pp above price" if diff <= 10 else "model >10pp above price"


def _backed_opponent(record: dict) -> tuple[str | None, str | None]:
    backed = _backed_side(record)
    opponent = {"home": "away", "away": "home"}.get(backed or "")
    return backed, opponent


def _position_gap(record: dict) -> str:
    backed, opponent = _backed_opponent(record)
    if backed is None:
        return "no single backed team"
    backed_ctx, opponent_ctx = _context_side(record, backed), _context_side(record, opponent)
    backed_pos = backed_ctx.get("position") if backed_ctx else None
    opponent_pos = opponent_ctx.get("position") if opponent_ctx else None
    if not isinstance(backed_pos, int) or not isinstance(opponent_pos, int):
        return NO_STAMP
    gap = opponent_pos - backed_pos
    return "backed 5+ places higher" if gap >= 5 else "opponent 5+ places higher" if gap <= -5 else "within 4 places"


def _motivation(record: dict) -> str:
    backed, opponent = _backed_opponent(record)
    if backed is None:
        return "no single backed team"
    backed_band = _position_band(record, backed)
    opponent_band = _position_band(record, opponent)
    if backed_band == NO_STAMP or opponent_band == NO_STAMP:
        return NO_STAMP
    backed_bottom = backed_band == "bottom quartile"
    opponent_bottom = opponent_band == "bottom quartile"
    if backed_bottom and opponent_bottom:
        return "both in bottom quartile"
    if opponent_bottom:
        return "opponent in bottom quartile, backed not"
    if backed_bottom:
        return "backed in bottom quartile, opponent not"
    return "neither in bottom quartile"


def _diff_band(backed_value, opponent_value, low: float, high: float) -> str:
    if not isinstance(backed_value, (int, float)) or not isinstance(opponent_value, (int, float)):
        return UNKNOWN
    diff = backed_value - opponent_value
    return f"under {low:g}" if diff < low else f"over {high:g}" if diff > high else f"{low:g}..{high:g}"


def _rest_band(record: dict) -> str:
    backed, opponent = _backed_opponent(record)
    if backed is None:
        return "no single backed team"
    backed_ctx, opponent_ctx = _context_side(record, backed), _context_side(record, opponent)
    return _diff_band(backed_ctx.get("rest_days") if backed_ctx else None, opponent_ctx.get("rest_days") if opponent_ctx else None, -2, 2)


def _last5_band(record: dict) -> str:
    backed, opponent = _backed_opponent(record)
    if backed is None:
        return "no single backed team"
    backed_ctx, opponent_ctx = _context_side(record, backed), _context_side(record, opponent)
    backed_points = (backed_ctx.get("last5") or {}).get("points") if backed_ctx else None
    opponent_points = (opponent_ctx.get("last5") or {}).get("points") if opponent_ctx else None
    return _diff_band(backed_points, opponent_points, -3, 3)


def _progress_band(record: dict) -> str:
    backed, _ = _backed_opponent(record)
    if backed is None:
        return "no single backed team"
    team = _context_side(record, backed)
    progress = team.get("season_progress") if team else None
    if not isinstance(progress, (int, float)):
        return UNKNOWN
    return "first half of window" if progress < 0.5 else "late window (0.8+)" if progress >= 0.8 else "middle of window"


def _h2h_band(record: dict) -> str:
    backed, _ = _backed_opponent(record)
    if backed is None:
        return "no single backed team"
    h2h = (record.get("context") or {}).get("h2h") or {}
    last = h2h.get("last")
    if not isinstance(last, dict) or not last.get("score"):
        return "never met in window" if h2h.get("meetings") == 0 else NO_STAMP
    score = last["score"]
    if score[0] == score[1]:
        return "last meeting drawn"
    last_home_is_record_home = normalise_team(str(last.get("home", ""))) == normalise_team(str(record.get("home", "")))
    winner_side = "home" if (score[0] > score[1]) == last_home_is_record_home else "away"
    return "backed won last meeting" if winner_side == backed else "opponent won last meeting"


_SECTIONS = (
    ("Sport", lambda r: str(r.get("sport") or "soccer"), ("soccer", "nba", "nfl", "nhl")),
    ("Market", lambda r: str(r.get("market") or "unknown"), ()),
    ("Model probability", _prob_band, ("model <60%", "model 60-70%", "model 70-80%", "model 80%+")),
    ("Backed side", lambda r: _backed_side(r) or "no single backed team", ("home", "away", "no single backed team")),
    ("Edge over baseline", _edge_band, ("edge <10pp", "edge 10-20pp", "edge 20pp+", "unknown")),
    ("Calibration adjustment", _calibration_band, ("calibration <-2pp", "calibration -2..+2pp", "calibration >+2pp", "unknown")),
    ("Price vs model", _price_band, ("model below price", "model 0-10pp above price", "model >10pp above price", "unpriced")),
    ("Opponent table position (window)", lambda r: _position_band(r, _backed_opponent(r)[1]), ("top quartile", "middle half", "bottom quartile", NO_STAMP)),
    ("Backed table position (window)", lambda r: _position_band(r, _backed_side(r)), ("top quartile", "middle half", "bottom quartile", NO_STAMP)),
    ("Table-position gap", _position_gap, ("backed 5+ places higher", "within 4 places", "opponent 5+ places higher", NO_STAMP, "no single backed team")),
    ("Motivation mismatch (window quartile)", _motivation, ("opponent in bottom quartile, backed not", "backed in bottom quartile, opponent not", "both in bottom quartile", "neither in bottom quartile", NO_STAMP, "no single backed team")),
    ("Rest advantage (backed minus opponent)", _rest_band, ("under -2", "-2..2", "over 2", UNKNOWN, "no single backed team")),
    ("Last-5 points advantage (backed minus opponent)", _last5_band, ("under -3", "-3..3", "over 3", UNKNOWN, "no single backed team")),
    ("Season progress at freeze (backed)", _progress_band, ("first half of window", "middle of window", "late window (0.8+)", UNKNOWN, "no single backed team")),
    ("Last head-to-head meeting", _h2h_band, ("backed won last meeting", "opponent won last meeting", "last meeting drawn", "never met in window", NO_STAMP, "no single backed team")),
)


def factor_report(records) -> dict:
    """Bucket settled picks and compare actual wins against model expectation."""
    settled = [r for r in records or [] if isinstance(r, dict) and r.get("result") in ("win", "loss")]
    sections = []
    lines: list[str] = []
    for title, keyfn, order in _SECTIONS:
        buckets: dict[str, list[dict]] = defaultdict(list)
        for record in settled:
            buckets[keyfn(record)].append(record)
        rank = {label: index for index, label in enumerate(order)}
        ordered_labels = sorted(buckets, key=lambda label: (rank.get(label, len(order)), label))
        section_buckets = []
        section_lines = [f"{title}:"]
        for label in ordered_labels:
            rows = buckets[label]
            wins = sum(row["result"] == "win" for row in rows)
            mean_probability = sum(float(row.get("probability") or 0.0) for row in rows) / len(rows)
            win_rate = wins / len(rows)
            delta_pp = (win_rate - mean_probability) * 100
            section_buckets.append({
                "label": label,
                "picks": len(rows),
                "wins": wins,
                "losses": len(rows) - wins,
                "win_rate": round(win_rate, 4),
                "mean_probability": round(mean_probability, 4),
                "delta_pp": round(delta_pp, 1),
            })
            marker = " †" if len(rows) < 10 else ""
            section_lines.append(
                f"  {label}: n={len(rows)} W{wins}/L{len(rows) - wins} win {win_rate:.1%} vs model {mean_probability:.1%} (delta {delta_pp:+.1f}pp){marker}"
            )
        if not buckets:
            section_lines.append("  no settled picks yet")
        sections.append({"title": title, "buckets": section_buckets})
        lines.extend(section_lines)
    return {"settled": len(settled), "sections": sections, "lines": lines}


def factor_census_text(records) -> str:
    report = factor_report(records)
    lines = [
        "321 FACTOR CENSUS — SETTLED FROZEN PICKS",
        "========================================",
        f"Settled picks analysed: {report['settled']} (win/loss only; pending, held and void excluded).",
        "Delta = actual win rate minus mean model probability (pp). Near zero: the model already prices the factor in.",
        "† fewer than 10 picks in the bucket: treat as noise until it grows.",
        "Context buckets use the freeze-time context stamped in each record (window table from the fetched",
        "history before kickoff). Records frozen before context stamping fall in the unstamped buckets.",
        "This census changes no probabilities; it is where a genuine common win/loss factor would appear.",
        "",
        *report["lines"],
    ]
    return "\n".join(lines).rstrip() + "\n"
