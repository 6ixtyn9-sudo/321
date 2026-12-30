"""ESPN-only discovery and history for soccer, NBA, NFL and NHL automation."""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta
from pathlib import Path

from .source import (
    ESPN_API_ROOT,
    ESPN_BASE,
    SAST,
    Client,
    Final,
    Fixture,
    League,
    Snapshot,
    SourceError,
    espn_url,
    parse_espn,
)
from .sports import SPORTS, league_sport

HISTORY_DAYS = 120
ESPN_LIMIT = 1000
# Top European soccer competitions are also discovered from their own ESPN
# scoreboards, not only from the global soccer board: depending solely on
# the curated global board made membership of these leagues implicit and
# unverifiable. Events merge by league id and fixture id, so a league
# present on both boards is still discovered exactly once. These slugs are
# ESPN endpoint identifiers, not branding: never rename them.
SOCCER_LEAGUE_SLUGS = ("eng.1", "esp.1", "ita.1", "ger.1", "fra.1", "uefa.champions")


@dataclass
class EspnData:
    directory: list[League] = field(default_factory=list)
    rows: dict[str, list[Fixture]] = field(default_factory=dict)
    snapshots: dict[str, Snapshot] = field(default_factory=dict)
    raw: dict[str, Snapshot] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    history_available: bool = True
    sport_daily: dict[str, list[tuple[Snapshot, list[Final]]]] = field(default_factory=dict)
    sport_coverage: dict[str, bool] = field(default_factory=dict)
    sport_history: dict[str, bool] = field(default_factory=dict)
    slug_boards: dict[str, dict[str, int]] = field(default_factory=dict)


def _parallel(items, fetch, workers: int):
    if workers == 1:
        return [fetch(item) for item in items]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(fetch, items))


def _payload(snapshot: Snapshot) -> dict:
    try:
        data = json.loads(snapshot.content)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SourceError(f"{snapshot.url}: invalid ESPN JSON") from exc
    if not isinstance(data, dict) or not isinstance(data.get("events"), list):
        raise SourceError(f"{snapshot.url}: ESPN scoreboard has no events array")
    return data


def _month_url(day: date, slug: str | None = None) -> str:
    return f"{ESPN_BASE}/{slug or 'all'}/scoreboard?dates={day:%Y%m}&limit={ESPN_LIMIT}"


def _snapshot(url: str, data: dict, now: datetime) -> Snapshot:
    content = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return Snapshot(url, now, content, hashlib.sha256(content).hexdigest())


def _league(final: Final) -> League:
    sport = SPORTS.get(final.league_id)
    if sport:
        return League(f"espn:{sport.key}", sport.label, f"espn/{sport.path}", "espn")
    name = final.league_name.strip() or f"ESPN league {final.league_id}"
    name = name.split(",", 1)[0].strip() or name
    return League(f"espn:{final.league_id}", name, f"espn/{final.league_id}", "espn")


def _fixture(final: Final) -> Fixture:
    status = final.status
    if status == "void":
        detail = final.detail.lower()
        status = "abandoned" if "abandon" in detail else "cancelled"
    sport = SPORTS.get(final.league_id)
    source_url = f"https://www.espn.com/{sport.key}/game/_/gameId/{final.event_id}" if sport else f"https://www.espn.com/soccer/match/_/gameId/{final.event_id}"
    return Fixture(
        f"espn:{final.league_id}", final.event_id, final.home, final.away, final.day,
        final.kickoff, status, final.score, source_url=source_url,
        kickoff_confidence="explicit_utc" if final.kickoff else "unknown", neutral_site=final.neutral_site, odds=final.odds,
    )


def _valid(final: Final) -> bool:
    return bool(final.league_id and final.event_id and final.kickoff and final.home and final.away)


def _status_rank(status: str) -> int:
    return {"unknown": 0, "scheduled": 1, "live": 2, "finished": 3, "postponed": 4, "cancelled": 4, "abandoned": 4}.get(status, 0)


def _merge(current: dict[str, Fixture], rows: list[Fixture]) -> None:
    for row in rows:
        previous = current.get(row.fixture_id)
        if previous is None or _status_rank(row.status) >= _status_rank(previous.status):
            # The same soccer event arrives on several boards (global,
            # per-league slugs, neighbouring dates) and not every copy
            # carries moneyline odds: a later odds-less duplicate must
            # never strip odds an earlier copy captured. Winner boards
            # are single-source, which is why this only ever bit soccer.
            if previous is not None and previous.odds and not row.odds:
                row = replace(row, odds=previous.odds)
            current[row.fixture_id] = row


def _evidence(snapshots: list[tuple[Snapshot, list[Final]]], league_ids: set[str]) -> dict[str, Snapshot]:
    events = defaultdict(dict)
    sources = defaultdict(dict)
    for snapshot, finals in snapshots:
        ids = defaultdict(set)
        for row in finals:
            if row.league_id in league_ids and _valid(row):
                ids[row.league_id].add(row.event_id)
        if not ids:
            continue
        data = _payload(snapshot)
        by_id = {str(event.get("id") or ""): event for event in data["events"] if isinstance(event, dict)}
        for league_id, event_ids in ids.items():
            for event_id in event_ids:
                if event_id in by_id:
                    events[league_id][event_id] = _clean_event(by_id[event_id])
            sources[league_id][snapshot.url] = snapshot.sha256
    return {league_id: _snapshot(f"{ESPN_BASE}/all/scoreboard#league={league_id}", {"league_id": league_id, "sources": sources[league_id], "events": list(events[league_id].values())}, snapshots[0][0].fetched_at) for league_id in sources}


def _read(client: Client, url: str) -> tuple[Snapshot, dict]:
    snapshot = client.get(url)
    return snapshot, _payload(snapshot)


def _discover_soccer(data: EspnData, client: Client, target: date, days: int, now: datetime, workers: int) -> list[tuple[Snapshot, list[Final]]]:
    dates = [target - timedelta(days=1) + timedelta(days=offset) for offset in range(days + 2)]
    jobs = [(day, None) for day in dates] + [(day, slug) for day in dates for slug in SOCCER_LEAGUE_SLUGS]

    def fetch(job):
        day, slug = job
        url = espn_url(day) if slug is None else f"{ESPN_BASE}/{slug}/scoreboard?dates={day:%Y%m%d}&limit={ESPN_LIMIT}"
        try:
            snapshot, payload = _read(client, url)
            stats: dict = {}
            finals = parse_espn(payload, day, snapshot.url, stats=stats)
            return day, slug, snapshot, finals, None, len(payload.get("events") or []), stats
        except SourceError as exc:
            return day, slug, None, [], str(exc), 0, {}

    fetched = _parallel(jobs, fetch, workers)
    successful = []
    global_successful = 0
    global_totals = [0, 0, 0]
    slug_totals: dict[str, list[int]] = {}
    for day, slug, snapshot, finals, error, raw_events, stats in fetched:
        if slug is not None:
            totals = slug_totals.setdefault(slug, [0, 0, 0])
            totals[0] += raw_events
            totals[1] += len(finals)
            totals[2] += int(stats.get("sport_marker_rejected") or 0)
        else:
            # The global board is where nearly every live soccer league is
            # discovered, so it gets the same raw-vs-parsed health account
            # as the curated slugs — a per-job loop must not be able to
            # zero it silently while healthy slug boards keep the run green.
            global_totals[0] += raw_events
            global_totals[1] += len(finals)
            global_totals[2] += int(stats.get("sport_marker_rejected") or 0)
        if error:
            if error not in data.warnings:
                data.warnings.append(error)
            continue
        successful.append((snapshot, finals))
        if slug is None:
            global_successful += 1
            if len(_payload(snapshot)["events"]) >= ESPN_LIMIT:
                data.warnings.append(f"ESPN global scoreboard reached {ESPN_LIMIT} events on {day}; coverage may be truncated")
    if not global_successful:
        raise SourceError("ESPN global scoreboard unavailable for the requested dates")
    if global_successful < len(dates):
        data.warnings.append(f"ESPN global discovery: {global_successful}/{len(dates)} date scoreboards available")
    # A curated slug board that returns events but parses none must be loud,
    # not silently absent from coverage (the NHL zero-fixture failure shape):
    # without this, a broken parse on esp.1/ita.1/... is indistinguishable
    # from a genuine winter-break blank in the window.
    for slug, (raw_events, parsed, marker_rejected) in sorted(slug_totals.items()):
        if raw_events and not parsed:
            data.warnings.append(f"{slug} scoreboard returned {raw_events} events but no fixtures parsed for the scan window (sport-marker-rejected {marker_rejected}, parsed 0); coverage for this league is likely wrong")
    if global_totals[0] and not global_totals[1]:
        data.warnings.append(f"ESPN global soccer scoreboard returned {global_totals[0]} events but no fixtures parsed for the scan window (sport-marker-rejected {global_totals[2]}, parsed 0); coverage for soccer is likely wrong")
    # Always accounted, even when silent: a zero-event slug board must show
    # in coverage as accounted-for, never as an unexamined absence (issue #28 Q5).
    data.slug_boards = {slug: {"raw_events": totals[0], "parsed": totals[1]} for slug, totals in sorted(slug_totals.items())}
    leagues = {}
    rows = defaultdict(dict)
    for snapshot, finals in successful:
        for final in finals:
            if not _valid(final) or not target <= final.day < target + timedelta(days=days):
                continue
            league = _league(final)
            current = leagues.get(league.key)
            if current is None or (current.name.startswith("ESPN league ") and not league.name.startswith("ESPN league ")):
                leagues[league.key] = league
            _merge(rows[league.key], [_fixture(final)])
    data.directory.extend(leagues.values())
    data.rows.update({key: list(value.values()) for key, value in rows.items()})
    data.raw["espn-discovery.json"] = _snapshot(f"{ESPN_BASE}/all/scoreboard", {"dates": sorted({day.isoformat() for day, _, snapshot, _, error, _, _ in fetched if snapshot and error is None}), "sources": {snapshot.url: snapshot.sha256 for snapshot, _ in successful}}, now)
    for league_id, evidence in _evidence(successful, {league.path.rsplit("/", 1)[-1] for league in leagues.values()}).items():
        data.snapshots[f"espn:{league_id}"] = evidence
    return successful


def _clean_event(value):
    if isinstance(value, dict):
        return {key: _clean_event(item) for key, item in value.items() if key.lower() not in {"odds", "provider", "bookmakers", "betting"}}
    if isinstance(value, list):
        return [_clean_event(item) for item in value]
    return value


def _sport_evidence(data: EspnData, sport: str, snapshots: list[tuple[Snapshot, list[Final]]], now: datetime) -> None:
    config = SPORTS[sport]
    events = {}
    sources = {}
    for snapshot, finals in snapshots:
        sources[snapshot.url] = snapshot.sha256
        payload = _payload(snapshot)
        valid = {final.event_id for final in finals if _valid(final)}
        for event in payload["events"]:
            if isinstance(event, dict) and str(event.get("id") or "") in valid:
                events[str(event["id"])] = _clean_event(event)
    snapshot = _snapshot(f"{ESPN_API_ROOT}/{config.path}/scoreboard#league={sport}", {"sport": sport, "sources": sources, "events": list(events.values())}, now)
    data.snapshots[f"espn:{sport}"] = snapshot
    data.raw[f"espn-{sport}.json"] = snapshot


def _discover_sport(data: EspnData, sport: str, client: Client, target: date, days: int, now: datetime, workers: int) -> None:
    config = SPORTS[sport]
    dates = [target - timedelta(days=1) + timedelta(days=offset) for offset in range(days + 2)]

    def fetch(day: date):
        try:
            snapshot, payload = _read(client, espn_url(day, sport))
            day_stats: dict = {}
            finals = parse_espn(payload, day, snapshot.url, sport, stats=day_stats)
            return day, snapshot, finals, None, day_stats, len(payload["events"])
        except SourceError as exc:
            return day, None, [], str(exc), {}, 0

    fetched = _parallel(dates, fetch, workers)
    successful = []
    rows = {}
    stats: dict = {}
    raw_events = 0
    parsed = 0
    for day, snapshot, finals, error, day_stats, event_count in fetched:
        if error:
            data.warnings.append(f"{config.label}: {error}")
            continue
        successful.append((snapshot, finals))
        raw_events += event_count
        parsed += len(finals)
        for key, value in day_stats.items():
            stats[key] = stats.get(key, 0) + value
        if len(_payload(snapshot)["events"]) >= ESPN_LIMIT:
            data.warnings.append(f"{config.label}: scoreboard reached {ESPN_LIMIT} events on {day}; coverage may be truncated")
        _merge(rows, [_fixture(final) for final in finals if _valid(final) and target <= final.day < target + timedelta(days=days)])
    data.sport_coverage[sport] = bool(successful)
    data.sport_daily[sport] = successful
    if not successful:
        return
    if len(successful) < len(dates):
        data.warnings.append(f"{config.label}: {len(successful)}/{len(dates)} date scoreboards available")
    if not rows and raw_events:
        # The board answered but nothing survived parsing/windowing: say so
        # loudly instead of publishing a silent zero-fixture coverage line.
        data.warnings.append(f"{config.label}: scoreboard returned {raw_events} events but no fixtures parsed for the scan window (season-rejected {stats.get('season_rejected', 0)}, sport-marker-rejected {stats.get('sport_marker_rejected', 0)}, parsed {parsed}); coverage for this sport is likely wrong")
    data.directory.append(League(f"espn:{sport}", config.label, f"espn/{config.path}", "espn"))
    data.rows[f"espn:{sport}"] = list(rows.values())
    _sport_evidence(data, sport, successful, now)


def discover(client: Client, target: date, days: int, now: datetime, workers: int, sports: tuple[str, ...] = ("soccer",)) -> tuple[EspnData, list[tuple[Snapshot, list[Final]]]]:
    data = EspnData()
    daily = []
    if "soccer" in sports:
        try:
            daily = _discover_soccer(data, client, target, days, now, workers)
            data.sport_coverage["soccer"] = True
            if not data.directory:
                data.warnings.append("ESPN global soccer scoreboards discovered no competitions in the requested window")
        except SourceError as exc:
            data.warnings.append(str(exc))
            data.sport_coverage["soccer"] = False
    for sport in sports:
        if sport in SPORTS:
            _discover_sport(data, sport, client, target, days, now, workers)
    if not any(data.sport_coverage.values()):
        raise SourceError("; ".join(data.warnings) or "ESPN discovery unavailable for requested sports")
    if len(sports) > 1:
        sources = {}
        for snapshot, _ in daily:
            sources[snapshot.url] = snapshot.sha256
        for snapshots in data.sport_daily.values():
            for snapshot, _ in snapshots:
                sources[snapshot.url] = snapshot.sha256
        data.raw["espn-discovery.json"] = _snapshot(ESPN_API_ROOT, {"sports": list(sports), "available": data.sport_coverage, "sources": sources}, now)
    elif "soccer" not in sports:
        sources = {snapshot.url: snapshot.sha256 for snapshots in data.sport_daily.values() for snapshot, _ in snapshots}
        data.raw["espn-discovery.json"] = _snapshot(ESPN_API_ROOT, {"sports": list(sports), "available": data.sport_coverage, "sources": sources}, now)
    return data, daily


def _months(first: date, last: date) -> list[date]:
    current = first.replace(day=1)
    result = []
    while current <= last:
        result.append(current)
        current = (current.replace(day=28) + timedelta(days=4)).replace(day=1)
    return result


def add_history(data: EspnData, daily: list[tuple[Snapshot, list[Final]]], client: Client, leagues: list[League], now: datetime, workers: int, *, include_sports_history: bool = True) -> None:
    if not leagues:
        return
    if include_sports_history:
        for sport in SPORTS:
            if any(league.key == f"espn:{sport}" for league in leagues):
                _add_sport_history(data, sport, client, now, workers)
    selected = {league.path.rsplit("/", 1)[-1] for league in leagues if league.source == "espn" and league_sport(league.key) == "soccer"}
    if not selected:
        return
    today = now.astimezone(SAST).date()
    first = today - timedelta(days=HISTORY_DAYS)
    months = _months(first, today)

    month_jobs = [(month, None) for month in months] + [(month, slug) for month in months for slug in SOCCER_LEAGUE_SLUGS]

    def fetch_month(job):
        month, slug = job
        try:
            snapshot, payload = _read(client, _month_url(month, slug))
            return month, slug, snapshot, payload, None
        except SourceError as exc:
            return month, slug, None, {}, str(exc)

    monthly = _parallel(month_jobs, fetch_month, workers)
    successful = []
    history_success = False
    split = set()
    for month, slug, snapshot, payload, error in monthly:
        if error:
            data.warnings.append(error)
            if slug is None:
                split.add(month)
            continue
        successful.append((snapshot, parse_espn(payload, month, snapshot.url)))
        history_success = True
        if slug is None and len(payload["events"]) >= ESPN_LIMIT:
            split.add(month)
    if split:
        days = []
        for month in sorted(split):
            end = (month.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
            start = max(month, first - timedelta(days=1))
            end = min(end, today + timedelta(days=1))
            days.extend(start + timedelta(days=offset) for offset in range((end - start).days + 1))
        known = {snapshot.url.replace("site.web.api.espn.com", "site.api.espn.com") for snapshot, _ in daily}
        days = [day for day in days if espn_url(day) not in known]

        def fetch_day(day: date):
            try:
                snapshot, payload = _read(client, espn_url(day))
                return day, snapshot, payload, None
            except SourceError as exc:
                return day, None, {}, str(exc)

        for day, snapshot, payload, error in _parallel(days, fetch_day, workers):
            if error:
                data.warnings.append(error)
                continue
            if len(payload["events"]) >= ESPN_LIMIT:
                data.warnings.append(f"ESPN global scoreboard reached {ESPN_LIMIT} events on {day}; history may be incomplete")
            history_success = True
            successful.append((snapshot, parse_espn(payload, day, snapshot.url)))
    successful.extend(daily)
    data.history_available = history_success
    rows = defaultdict(dict)
    for key, values in data.rows.items():
        _merge(rows[key], values)
    for snapshot, finals in successful:
        for final in finals:
            if not _valid(final) or final.league_id not in selected or not first <= final.day <= today:
                continue
            if final.status != "finished":
                continue
            _merge(rows[f"espn:{final.league_id}"], [_fixture(final)])
    data.rows = {key: sorted(value.values(), key=lambda row: (row.day, row.kickoff or datetime.max.replace(tzinfo=SAST), row.fixture_id)) for key, value in rows.items()}
    for league_id, evidence in _evidence(successful, selected).items():
        data.snapshots[f"espn:{league_id}"] = evidence
        data.raw[f"espn-{league_id}.json"] = evidence
    data.raw["espn-history.json"] = _snapshot(f"{ESPN_BASE}/all/scoreboard#history", {"first": first.isoformat(), "last": today.isoformat(), "months": [month.isoformat() for month in months], "split_months": [month.isoformat() for month in sorted(split)], "sources": {snapshot.url: snapshot.sha256 for snapshot, _ in successful}}, now)


def _calendar_dates(data: EspnData, sport: str, first: date, today: date) -> set[date]:
    if sport != "nba":
        return set()
    dates = set()
    for snapshot, _ in data.sport_daily.get(sport, []):
        for league in _payload(snapshot).get("leagues", []):
            if not isinstance(league, dict) or league.get("calendarIsWhitelist") is not True:
                continue
            for value in league.get("calendar", []):
                if not isinstance(value, str):
                    continue
                try:
                    day = date.fromisoformat(value[:10])
                except ValueError:
                    continue
                if first <= day <= today:
                    dates.add(day)
    return dates


def _add_sport_history(data: EspnData, sport: str, client: Client, now: datetime, workers: int) -> None:
    if sport in data.sport_history:
        return
    config = SPORTS[sport]
    today = now.astimezone(SAST).date()
    first = today - timedelta(days=HISTORY_DAYS)
    known = {snapshot.url.replace("site.web.api.espn.com", "site.api.espn.com") for snapshot, _ in data.sport_daily.get(sport, [])}
    calendar = _calendar_dates(data, sport, first, today)
    calendar_start = min(calendar) if calendar else None
    dates = [first - timedelta(days=1) + timedelta(days=offset) for offset in range(HISTORY_DAYS + 2) if (not calendar or first - timedelta(days=1) + timedelta(days=offset) < calendar_start or first - timedelta(days=1) + timedelta(days=offset) in calendar) and espn_url(first - timedelta(days=1) + timedelta(days=offset), sport) not in known]

    def fetch(day: date):
        try:
            snapshot, payload = _read(client, espn_url(day, sport))
            return day, snapshot, parse_espn(payload, day, snapshot.url, sport), None
        except SourceError as exc:
            return day, None, [], str(exc)

    successful = list(data.sport_daily.get(sport, []))
    failures = []
    requested_success = 0
    for day, snapshot, finals, error in _parallel(dates, fetch, workers):
        if error:
            failures.append((day, error))
            continue
        requested_success += 1
        successful.append((snapshot, finals))
        if len(_payload(snapshot)["events"]) >= ESPN_LIMIT:
            data.warnings.append(f"{config.label}: scoreboard reached {ESPN_LIMIT} events on {day}; history may be incomplete")
    data.sport_history[sport] = requested_success > 0 or (not dates and bool(successful))
    if failures:
        unique = list(dict.fromkeys(error for _, error in failures))
        if len(failures) == len(dates) and not requested_success:
            data.warnings.append(f"{config.label}: historical scoreboards unavailable ({len(failures)} dates); {unique[0]}")
        else:
            data.warnings.append(f"{config.label}: {len(failures)} historical date(s) unavailable; {unique[0]}")
    rows = {}
    _merge(rows, data.rows.get(f"espn:{sport}", []))
    for _, finals in successful:
        _merge(rows, [_fixture(final) for final in finals if _valid(final) and first <= final.day <= today and final.status == "finished"])
    data.rows[f"espn:{sport}"] = sorted(rows.values(), key=lambda row: (row.day, row.kickoff or datetime.max.replace(tzinfo=SAST), row.fixture_id))
    _sport_evidence(data, sport, successful, now)
    data.raw[f"espn-{sport}-history.json"] = _snapshot(f"{ESPN_API_ROOT}/{config.path}/scoreboard#history", {"first": first.isoformat(), "last": today.isoformat(), "requested_dates": len(dates), "available": len(successful), "failed": len(failures), "sources": {snapshot.url: snapshot.sha256 for snapshot, _ in successful}}, now)


def raw_paths(output: Path, data: EspnData) -> None:
    for name, snapshot in data.raw.items():
        path = output / "raw" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(snapshot.content)
