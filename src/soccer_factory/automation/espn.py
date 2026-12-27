"""Dynamic global ESPN fallback when SoccerStats is unavailable."""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

from .source import (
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

HISTORY_DAYS = 120
ESPN_LIMIT = 1000


@dataclass
class EspnData:
    directory: list[League] = field(default_factory=list)
    rows: dict[str, list[Fixture]] = field(default_factory=dict)
    snapshots: dict[str, Snapshot] = field(default_factory=dict)
    raw: dict[str, Snapshot] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    history_available: bool = True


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


def _month_url(day: date) -> str:
    return f"{ESPN_BASE}/all/scoreboard?dates={day:%Y%m}&limit={ESPN_LIMIT}"


def _snapshot(url: str, data: dict, now: datetime) -> Snapshot:
    content = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return Snapshot(url, now, content, hashlib.sha256(content).hexdigest())


def _league(final: Final) -> League:
    name = final.league_name.strip() or f"ESPN league {final.league_id}"
    name = name.split(",", 1)[0].strip() or name
    return League(f"espn:{final.league_id}", name, f"espn/{final.league_id}", "espn")


def _fixture(final: Final) -> Fixture:
    status = final.status
    if status == "void":
        detail = final.detail.lower()
        status = "abandoned" if "abandon" in detail else "cancelled"
    return Fixture(
        f"espn:{final.league_id}", final.event_id, final.home, final.away, final.day,
        final.kickoff, status, final.score, source_url=f"https://www.espn.com/soccer/match/_/gameId/{final.event_id}",
        kickoff_confidence="explicit_utc" if final.kickoff else "unknown",
    )


def _valid(final: Final) -> bool:
    return bool(final.league_id and final.event_id and final.kickoff and final.home and final.away)


def _status_rank(status: str) -> int:
    return {"unknown": 0, "scheduled": 1, "live": 2, "finished": 3, "postponed": 4, "cancelled": 4, "abandoned": 4}.get(status, 0)


def _merge(current: dict[str, Fixture], rows: list[Fixture]) -> None:
    for row in rows:
        previous = current.get(row.fixture_id)
        if previous is None or _status_rank(row.status) >= _status_rank(previous.status):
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
                    events[league_id][event_id] = by_id[event_id]
            sources[league_id][snapshot.url] = snapshot.sha256
    return {league_id: _snapshot(f"{ESPN_BASE}/all/scoreboard#league={league_id}", {"league_id": league_id, "sources": sources[league_id], "events": list(events[league_id].values())}, snapshots[0][0].fetched_at) for league_id in sources}


def _read(client: Client, url: str) -> tuple[Snapshot, dict]:
    snapshot = client.get(url)
    return snapshot, _payload(snapshot)


def discover(client: Client, target: date, days: int, now: datetime, workers: int) -> tuple[EspnData, list[tuple[Snapshot, list[Final]]]]:
    data = EspnData()
    dates = [target - timedelta(days=1) + timedelta(days=offset) for offset in range(days + 2)]

    def fetch(day: date):
        try:
            snapshot, payload = _read(client, espn_url(day))
            return day, snapshot, parse_espn(payload, day, snapshot.url), None
        except SourceError as exc:
            return day, None, [], str(exc)

    fetched = _parallel(dates, fetch, workers)
    successful = []
    for day, snapshot, finals, error in fetched:
        if error:
            data.warnings.append(error)
            continue
        successful.append((snapshot, finals))
        if len(_payload(snapshot)["events"]) >= ESPN_LIMIT:
            data.warnings.append(f"ESPN global scoreboard reached {ESPN_LIMIT} events on {day}; coverage may be truncated")
    if not successful:
        raise SourceError("ESPN global scoreboard unavailable for the requested dates")
    if len(successful) < len(dates):
        data.warnings.append(f"ESPN global discovery: {len(successful)}/{len(dates)} date scoreboards available")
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
    data.directory = list(leagues.values())
    data.rows = {key: list(value.values()) for key, value in rows.items()}
    data.raw["espn-discovery.json"] = _snapshot(f"{ESPN_BASE}/all/scoreboard", {"dates": [day.isoformat() for day, snapshot, _, error in fetched if snapshot], "sources": {snapshot.url: snapshot.sha256 for snapshot, _ in successful}}, now)
    for league_id, evidence in _evidence(successful, {league.path.rsplit("/", 1)[-1] for league in data.directory}).items():
        data.snapshots[f"espn:{league_id}"] = evidence
    return data, successful


def _months(first: date, last: date) -> list[date]:
    current = first.replace(day=1)
    result = []
    while current <= last:
        result.append(current)
        current = (current.replace(day=28) + timedelta(days=4)).replace(day=1)
    return result


def add_history(data: EspnData, daily: list[tuple[Snapshot, list[Final]]], client: Client, leagues: list[League], now: datetime, workers: int) -> None:
    if not leagues:
        return
    selected = {league.path.rsplit("/", 1)[-1] for league in leagues if league.source == "espn"}
    if not selected:
        return
    today = now.astimezone(SAST).date()
    first = today - timedelta(days=HISTORY_DAYS)
    months = _months(first, today)

    def fetch_month(month: date):
        try:
            snapshot, payload = _read(client, _month_url(month))
            return month, snapshot, payload, None
        except SourceError as exc:
            return month, None, {}, str(exc)

    monthly = _parallel(months, fetch_month, workers)
    successful = []
    history_success = False
    split = set()
    for month, snapshot, payload, error in monthly:
        if error:
            data.warnings.append(error)
            split.add(month)
            continue
        successful.append((snapshot, parse_espn(payload, month, snapshot.url)))
        history_success = True
        if len(payload["events"]) >= ESPN_LIMIT:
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


def raw_paths(output: Path, data: EspnData) -> None:
    for name, snapshot in data.raw.items():
        path = output / "raw" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(snapshot.content)
