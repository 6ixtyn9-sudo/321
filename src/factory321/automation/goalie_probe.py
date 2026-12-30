"""Pre-kickoff NHL goalie-information probe, run inside automation.

The freeze cutoff means any goalie-injury signal would have to be
visible in ESPN output well before puck drop. Before building
anything on that hope, the probe checks the premise on every live
``auto``/``predict`` run: for upcoming NHL fixtures inside the T-12h
window it fetches the summary payload (labelled T-2h once inside two
hours) and inventories goalie-shaped keys. Inventories accumulate in
the ledger state under ``goalie_probe`` so the assessment builds over
consecutive runs; finished or past-kickoff games are never fetched,
by construction of ``select_probe_fixtures``.

Candidate bar (pre-registered): a key present in at least 4 events
and at least 80% of all probed events, with at least one
starter/backup-plausible value. With no candidate after
``FEED_LIMITED_MIN_EVENTS`` events the probe closes as
feed-limited — no goalie factor gets built on a feed that does not
expose the information before kickoff. Inventories descend into
goalie-shaped subtrees (the live feed carries a top-level ``goalies``
object whose inner keys are the actual evidence) and keep a short
sample of string leaves, so stored evidence stays inspectable. The
probe is evidence-only: it never influences a probability, a pick,
or a ticket.

Adjudication record (2026-12-30, external adversarial review):
step-1 discriminations on the first 10 stored pairs show
``athletes[0]`` is exactly the season-GP leader in 10/10 —
GP-descending is a perfect-fitting free statistic, which kills the
"athletes[0] = starter" ordering hypothesis under its pre-registered
criterion; the ordering carries no starter semantics beyond GP. The
model-input path is decided by ``oracle_ablation`` on the walk-
forward benchmark (perfect starter knowledge, capped at the prior
20 Elo deviation): if the capped arm cannot beat baseline by
>= 0.003 summed Brier (= 0.0015 per selection; scale pinned in
sports_model) with its CI excluding 0, the goalie term is
permanently closed — the achievable effect is strictly smaller than
the oracle. The full-key census and team-endpoint discovery
(injuries/roster/depth-chart) accumulate here as observations only;
a structured injury designation is the only remaining candidate
signal, and even that would be evidence, never a probability input,
without clearing the same oracle bar.
"""

from __future__ import annotations

import json
import math
import random
import re
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta

from . import sports_model
from .source import ESPN_API_ROOT, Client, Fixture, espn_summary_url
from .sports import league_sport

GOALIE_KEY = re.compile(r"goalie|goaltender|goal_tender|starter|probable", re.IGNORECASE)
STARTER_KEY = re.compile(r"starter|probable", re.IGNORECASE)
PROBE_LEAD = timedelta(hours=12)
LATE_LEAD = timedelta(hours=2)
CANDIDATE_MIN_EVENTS = 4
FEED_LIMITED_MIN_EVENTS = 10
MAX_STORED_EVENTS = 60
PRUNE_AFTER = timedelta(days=7)
MAX_CENSUS_PATHS = 8000
# Summed scale (winner = 2 selections): 0.0015 per selection × 2 = 0.003.
# See sports_model.BRIER_SCALE convention (pinned 2026-12-30).
ORACLE_PROMOTION_BAR = sports_model.summed_min_interesting_brier_delta(2)
ORACLE_ELO_CAP = 20.0
ORACLE_DIAGNOSTIC_PP = 0.03


def _classify(value: object) -> str:
    if isinstance(value, str):
        lowered = value.lower()
        if "starter" in lowered or "starting" in lowered:
            return "starter-like string"
        if "backup" in lowered or "reserve" in lowered:
            return "backup-like string"
        return "string"
    if isinstance(value, bool):
        return "boolean-true" if value else "boolean-false"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    return "null"


def inventory_summary(payload: object) -> dict[str, str]:
    """Map every path at or under a goalie-shaped key to a value
    classification (type, starter/backup readability, and a short
    sample for string leaves so stored evidence stays inspectable)."""
    found: dict[str, str] = {}

    def record(path: str, value: object) -> None:
        classification = _classify(value)
        if isinstance(value, str):
            classification = f"{classification}: {value[:40]}"
        found[path] = classification

    def walk(node: object, path: str, inside: bool) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                child = f"{path}.{key}" if path else str(key)
                child_inside = inside or bool(GOALIE_KEY.search(str(key)))
                if child_inside:
                    record(child, value)
                walk(value, child, child_inside)
        elif isinstance(node, list):
            for index, value in enumerate(node):
                walk(value, f"{path}[{index}]", inside)

    walk(payload, "", False)
    return found


def _plausible(key: str, classification: str) -> bool:
    return (
        "starter-like" in classification
        or "backup-like" in classification
        or (bool(STARTER_KEY.search(key)) and "boolean-true" in classification)
    )


def assess(inventories: list[dict[str, str]]) -> dict:
    """Apply the pre-registered candidate bar to per-event inventories.

    A candidate key must be present in at least ``CANDIDATE_MIN_EVENTS``
    events and at least 80% of all probed events, with a plausible
    starter/backup value somewhere. No candidate is "collecting"
    until ``FEED_LIMITED_MIN_EVENTS`` events exist — closing on the
    first handful would repeat the shallow-inventory mistake.
    """
    events = len(inventories)
    threshold = max(CANDIDATE_MIN_EVENTS, math.ceil(0.8 * events)) if events else 0
    keys: set[str] = set().union(*(inv.keys() for inv in inventories)) if inventories else set()
    candidates = []
    for key in sorted(keys):
        present = sum(key in inv for inv in inventories)
        plausible = any(_plausible(key, inv.get(key, "")) for inv in inventories)
        if present >= threshold and plausible:
            candidates.append({"key": key, "events_present": present, "plausible_starter_backup_value": True})
    if candidates:
        verdict = "candidate: pre-kickoff goalie keys meet the bar; a stamped probe factor may be registered"
    elif events >= FEED_LIMITED_MIN_EVENTS:
        verdict = "feed-limited: no pre-kickoff goalie key met the bar; goalie factor closed"
    else:
        verdict = f"collecting: {events} pre-kickoff event(s) stored, no candidate yet"
    return {
        "events": events,
        "candidate_min_events": threshold,
        "candidates": candidates,
        "verdict": verdict,
    }


def select_probe_fixtures(fixtures: list[Fixture], now: datetime, limit: int = 5) -> list[tuple[Fixture, str]]:
    """Upcoming fixtures inside the T-12h probe window, pre-kickoff only.

    Finished games and fixtures whose kickoff has passed are excluded
    unconditionally — the probe must never learn from post-game output.
    """
    selected: list[tuple[Fixture, str]] = []
    for fixture in sorted(fixtures, key=lambda row: row.kickoff or datetime.max.replace(tzinfo=UTC)):
        if fixture.kickoff is None or fixture.status == "finished" or fixture.kickoff <= now:
            continue
        if now < fixture.kickoff - PROBE_LEAD:
            continue
        window = "T-2h" if now >= fixture.kickoff - LATE_LEAD else "T-12h"
        selected.append((fixture, window))
        if len(selected) >= limit:
            break
    return selected


def _store(state: dict) -> dict:
    """The persisted probe evidence dict inside ledger state (created on
    first use; an older ledger without the key simply starts empty)."""
    store = state.get("goalie_probe")
    if not isinstance(store, dict) or not isinstance(store.get("events"), dict):
        store = {"events": {}, "assessment": None}
        state["goalie_probe"] = store
    return store


def _prune(events: dict, now: datetime) -> None:
    for key, entry in list(events.items()):
        if not isinstance(entry, dict):
            del events[key]
            continue
        try:
            kickoff = datetime.fromisoformat(str(entry.get("kickoff_utc", "")))
        except ValueError:
            continue
        if kickoff.tzinfo is not None and kickoff < now - PRUNE_AFTER:
            del events[key]
    if len(events) > MAX_STORED_EVENTS:
        newest = sorted(events, key=lambda key: str(events[key].get("fetched_at", "")), reverse=True)[:MAX_STORED_EVENTS]
        for key in list(events):
            if key not in newest:
                del events[key]


def collect_probe_events(state: dict, fixtures: list[Fixture], client: Client, now: datetime, limit: int = 5) -> dict:
    """Fetch summaries for in-window fixtures, store inventories in
    ``state``, refresh the assessment, and return a run summary.

    Fail-soft per fixture: a fetch/parse error is recorded on that
    event entry and never propagates — the probe must not be able to
    break or delay the prediction run that hosts it.
    """
    store = _store(state)
    events: dict = store["events"]
    fetched: list[str] = []
    for fixture, window in select_probe_fixtures(fixtures, now, limit=limit):
        key = f"{fixture.fixture_id}@{window}"
        entry: dict = {
            "fixture_id": fixture.fixture_id,
            "kickoff_utc": fixture.kickoff.isoformat() if fixture.kickoff else None,
            "window": window,
            "fetched_at": now.isoformat(),
        }
        try:
            snapshot = client.get(espn_summary_url(fixture))
            payload = json.loads(snapshot.content)
            entry["inventory"] = inventory_summary(payload)
            census = store.setdefault("census", {})
            for path in full_key_census(payload):
                census[path] = census.get(path, 0) + 1
            _prune_census(census)
            discover_team_endpoints(client, payload, store, now)
        except Exception as error:  # noqa: BLE001 — fail-soft per fixture, by design
            entry["error"] = f"{type(error).__name__}: {error}"
        events[key] = entry
        fetched.append(key)
    _prune(events, now)
    inventories = [
        entry["inventory"]
        for entry in events.values()
        if isinstance(entry, dict) and isinstance(entry.get("inventory"), dict)
    ]
    assessment = assess(inventories)
    store["assessment"] = assessment
    return {
        "fetched": fetched,
        "stored_events": len(events),
        "census_paths": len(store.get("census", {})),
        "assessment": assessment,
    }


def full_key_census(payload: object) -> set[str]:
    """Every dotted key path in a payload (containers and leaves).

    Absence claims about starter designations are only as strong as
    the census behind them; the probe accumulates this census across
    events in ledger state before any "not stated anywhere" finding
    is earned.
    """
    paths: set[str] = set()

    def walk(node: object, path: str) -> None:
        if path:
            paths.add(path)
        if isinstance(node, dict):
            for key, value in node.items():
                walk(value, f"{path}.{key}" if path else str(key))
        elif isinstance(node, list):
            for index, value in enumerate(node):
                walk(value, f"{path}[{index}]")

    walk(payload, "")
    return paths


def _prune_census(census: dict) -> None:
    if len(census) > MAX_CENSUS_PATHS:
        keep = set(sorted(census, key=lambda path: (-census[path], path))[:MAX_CENSUS_PATHS])
        for path in list(census):
            if path not in keep:
                del census[path]


TEAM_ENDPOINT_TEMPLATES = (
    "roster:teams/{team_id}/roster",
    "depthchart:teams/{team_id}/depthchart",
    "depth-chart:teams/{team_id}/depth-chart",
)
# Verified live (2026-12-30): the league-wide injuries feed exists and
# groups goalie injuries by team; the per-team path does not.
LEAGUE_ENDPOINT_TEMPLATES = ("injuries:injuries",)


def _team_ids(payload: object) -> list[str]:
    goalies = payload.get("goalies") if isinstance(payload, dict) else None
    ids: list[str] = []
    if isinstance(goalies, dict):
        for side in ("homeTeam", "awayTeam"):
            node = goalies.get(side)
            if isinstance(node, dict) and isinstance(node.get("teamId"), (str, int)):
                ids.append(str(node["teamId"]))
    return ids


def discover_team_endpoints(client: Client, payload: object, store: dict, now: datetime) -> dict:
    """Fail-closed discovery of team-level goalie-relevant endpoints.

    Tries the candidate injuries/roster/depth-chart paths for each
    team in the payload; successes are cached in state and never
    re-fetched, failures are recorded by exception type and retried
    on later runs. Discovery only: no response content is parsed into
    evidence until a contract exists for the shape.
    """
    discovery = store.setdefault("team_discovery", {})
    attempted: list[str] = []

    def attempt(owner: str, label: str, url: str) -> None:
        entry: dict = {"attempted_at": now.isoformat()}
        try:
            snapshot = client.get(url)
            body = json.loads(snapshot.content)
            entry["status"] = "ok"
            entry["url"] = url
            entry["top_level_keys"] = sorted(body.keys())[:20] if isinstance(body, dict) else type(body).__name__
        except Exception as error:  # noqa: BLE001 — discovery is fail-closed and non-fatal
            entry["status"] = f"error:{type(error).__name__}"
        discovery.setdefault(owner, {})[label] = entry
        attempted.append(f"{owner}:{label}")

    team_ids = _team_ids(payload)
    if team_ids:
        league = discovery.get("_league", {})
        for template in LEAGUE_ENDPOINT_TEMPLATES:
            label, path = template.split(":", 1)
            if league.get(label, {}).get("status") != "ok":
                attempt("_league", label, f"{ESPN_API_ROOT}/hockey/nhl/{path}")
    for team_id in team_ids:
        per_team = discovery.setdefault(team_id, {})
        for template in TEAM_ENDPOINT_TEMPLATES:
            label, path = template.split(":", 1)
            if per_team.get(label, {}).get("status") == "ok":
                continue
            attempt(team_id, label, f"{ESPN_API_ROOT}/hockey/nhl/" + path.format(team_id=team_id))
    return {"attempted": attempted, "teams_known": sorted(discovery)}


def _numeric(value: object) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        text = value.strip().replace(",", "")
        try:
            return float(text)
        except ValueError:
            parts = text.split(":")
            if len(parts) == 2 and all(part.isdigit() for part in parts):
                return int(parts[0]) * 60 + int(parts[1])
    return None


def _athlete_facts(node: dict) -> dict:
    athlete_id = None
    for key in ("id", "athleteId", "guid", "uid"):
        if isinstance(node.get(key), (str, int)):
            athlete_id = str(node[key])
            break
    gp = minutes = None
    decision = None
    starter_flag = False
    statistics = node.get("statistics")
    if isinstance(statistics, list):
        for entry in statistics:
            if not isinstance(entry, dict):
                continue
            name = str(entry.get("name") or entry.get("abbreviation") or "").lower()
            if name in {"games", "gp", "gamesplayed", "games played"}:
                gp = _numeric(entry.get("displayValue", entry.get("value")))
    for key, value in node.items():
        lowered = str(key).lower()
        if "minute" in lowered or lowered in {"toi", "timeplayed", "time_played"}:
            minutes = _numeric(value)
        elif lowered == "decision" and isinstance(value, str):
            decision = value.upper()
        elif ("starter" in lowered or "probable" in lowered) and (
            value is True or (isinstance(value, str) and value.lower() in {"true", "yes", "starter"})
        ):
            starter_flag = True
    return {"id": athlete_id, "gp": gp, "minutes": minutes, "decision": decision, "starter_flag": starter_flag}


def _season_goalies(team_node: object) -> list[dict]:
    athletes = team_node.get("athletes") if isinstance(team_node, dict) else None
    goalies = [_athlete_facts(row) for row in athletes if isinstance(row, dict)] if isinstance(athletes, list) else []
    return [goalie for goalie in goalies if goalie["id"] is not None]


def _flagged(row: dict) -> bool:
    for key, value in row.items():
        lowered = str(key).lower()
        if ("starter" in lowered or "probable" in lowered) and (
            value is True or (isinstance(value, str) and value.lower() in {"true", "yes", "starter"})
        ):
            return True
    return False


def _boxscore_goalie_facts(payload: object) -> dict[str, dict[str, dict]]:
    """Finished-game boxscore goalie minutes by side and athlete id.

    Live shape (verified 2026-12-30 on a finished NHL summary): the
    summary opens with ``boxscore``; per team there is a ``goalies``
    stat category whose ``keys`` align with each athlete row's
    ``stats`` array (``timeOnIce`` is ``"59:42"`` text). NHL rows
    carry no starter flag, so actual-starter determination rests on
    time-on-ice as merged here.
    """
    boxscore = payload.get("boxscore") if isinstance(payload, dict) else None
    if not isinstance(boxscore, dict):
        return {"home": {}, "away": {}}
    side_by_team: dict[str, str] = {}
    for row in boxscore.get("teams") or []:
        if not isinstance(row, dict):
            continue
        team = row.get("team") if isinstance(row.get("team"), dict) else {}
        home_away = row.get("homeAway")
        if str(team.get("id", "")) and home_away in {"home", "away"}:
            side_by_team[str(team["id"])] = home_away
    found: dict[str, dict[str, dict]] = {"home": {}, "away": {}}
    for player_team in boxscore.get("players") or []:
        if not isinstance(player_team, dict):
            continue
        team = player_team.get("team") if isinstance(player_team.get("team"), dict) else {}
        side = side_by_team.get(str(team.get("id", "")))
        if side is None:
            continue
        for category in player_team.get("statistics") or []:
            if not isinstance(category, dict) or str(category.get("name") or "").lower() not in {"goalies", "goalie", "goaltenders"}:
                continue
            keys = [str(key) for key in category.get("keys") or []]
            labels = [str(label) for label in category.get("labels") or []]
            index = keys.index("timeOnIce") if "timeOnIce" in keys else labels.index("TOI") if "TOI" in labels else None
            for row in category.get("athletes") or []:
                if not isinstance(row, dict):
                    continue
                athlete = row.get("athlete") if isinstance(row.get("athlete"), dict) else row
                athlete_id = athlete.get("id", athlete.get("athleteId"))
                if not isinstance(athlete_id, (str, int)):
                    continue
                stats = row.get("stats") if isinstance(row.get("stats"), list) else []
                minutes = _numeric(stats[index]) if index is not None and index < len(stats) else None
                found[side][str(athlete_id)] = {"minutes": minutes, "starter_flag": _flagged(row) or _flagged(athlete)}
    return found


def _classify_side(goalies: list[dict]) -> dict:
    starter_id = source = None
    ambiguous = True
    flagged = [goalie for goalie in goalies if goalie["starter_flag"]]
    with_minutes = [goalie for goalie in goalies if goalie["minutes"] is not None]
    if len(flagged) == 1:
        starter_id, source, ambiguous = flagged[0]["id"], "flag", False
        if with_minutes:
            leader = max(with_minutes, key=lambda goalie: goalie["minutes"] or 0.0)
            if leader["id"] != starter_id and (leader["minutes"] or 0.0) > (flagged[0]["minutes"] or 0.0):
                ambiguous = True  # explicit flag and minutes disagree
    elif with_minutes:
        leader = max(with_minutes, key=lambda goalie: goalie["minutes"] or 0.0)
        total = sum(goalie["minutes"] or 0.0 for goalie in with_minutes)
        starter_id, source = leader["id"], "minutes"
        # A clear majority of minutes is required to call the starter;
        # a pulled-starter/relief split is ambiguous without period data.
        ambiguous = total <= 0 or (leader["minutes"] or 0.0) < 0.6 * total
    else:
        decided = [goalie for goalie in goalies if goalie["decision"] in {"W", "L", "OTL"}]
        if len(decided) == 1:
            # Decision holder is corroboration only — stays ambiguous and
            # is excluded from the oracle denominator by caller.
            starter_id, source = decided[0]["id"], "decision"
    return {"goalies": goalies, "starter_id": starter_id, "starter_source": source, "ambiguous": ambiguous}


def extract_goalie_facts(payload: object) -> dict:
    """Per-side goalie facts from a FINISHED summary payload.

    Starter determination precedence: explicit starter flag, then a
    clear minutes majority, then decision-holder (marked ambiguous —
    corroboration only). Season GP pairs come from the top-level
    ``goalies`` subtree; finished-game minutes come from the
    boxscore goalie category merged by athlete id (the top-level
    subtree carries season totals, not this game's TOI). Extraction
    source and ambiguity are always reported so the oracle run's
    ground-truth quality is visible; an extractor that cannot
    classify a side marks it ambiguous and the caller excludes it
    rather than guessing.
    """
    goalies_node = payload.get("goalies") if isinstance(payload, dict) else None
    boxscore = _boxscore_goalie_facts(payload)
    sides: dict[str, dict] = {}
    for side, key in (("home", "homeTeam"), ("away", "awayTeam")):
        goalies = _season_goalies(goalies_node.get(key) if isinstance(goalies_node, dict) else None)
        by_id = {goalie["id"]: goalie for goalie in goalies}
        for athlete_id, facts in boxscore[side].items():
            goalie = by_id.get(athlete_id)
            if goalie is None:
                goalie = {"id": athlete_id, "gp": None, "minutes": None, "decision": None, "starter_flag": False}
                goalies.append(goalie)
                by_id[athlete_id] = goalie
            if facts["minutes"] is not None:
                goalie["minutes"] = facts["minutes"]
            goalie["starter_flag"] = goalie["starter_flag"] or facts["starter_flag"]
        sides[side] = _classify_side(goalies)
    return sides


def _is_number_one(starter_id: str, team_goalies: set[str], appearances: Counter) -> bool:
    """True when the starter's prior appearances tie or lead his team's pool."""
    pool = set(team_goalies) | {starter_id}
    return appearances.get(starter_id, 0) >= max(appearances.get(goalie, 0) for goalie in pool)


def oracle_ablation(fixtures: list[Fixture], fetch_payload) -> dict:
    """Oracle goalie ablation on finished NHL fixtures (kill-first).

    Pre-registered adjudication (2026-12-30): arm (a) is the current
    model raw probabilities; arm (b) adds PERFECT starter knowledge —
    a capped 20 Elo differential when a team's actual starter is its
    season GP leader ("number one") — entering before any calibration
    relearns; arm (c) is an uncapped 3pp diagnostic shift, an upper
    bound that is never promotion-eligible. Deltas are paired
    per-fixture Brier differences (arm minus baseline) with the same
    day-cluster bootstrap as the rest ablation.

    Kill criterion: if the capped arm does not improve Brier by at
    least ``ORACLE_PROMOTION_BAR`` with its CI excluding 0, the
    goalie model-input hypothesis is permanently closed — the
    achievable effect is strictly smaller than the oracle. The
    pre-registered prediction from the external review is a null
    result (delta in [-0.0003, +0.0007]); only a shocking capped-arm
    win reopens the stamped-verification path.

    "Number one" is the team's games-played leader *as of that game*,
    reconstructed chronologically from this benchmark's own boxscores
    (appearances with TOI > 0 in earlier fetched games): finished
    summaries carry no season-GP block (that subtree exists only
    pre-game), and fetch-time GP would leak the future. The dataset
    begins at the season's first games, so prior-appearance counts
    are complete within it.

    Closure record (2026-12-30, run 52837966222): the first post-fix
    live run classified 531 of 636 finished NHL fixtures and the kill
    criterion fired -- capped arm delta +0.001655 (arm minus
    baseline, summed Brier; 95% CI [-0.001491, +0.004734]) included 0
    and fell short of the ORACLE_PROMOTION_BAR improvement, and the
    uncapped diagnostic arm was likewise null (+0.001898). The goalie
    model-input path is permanently closed; do not reopen it without
    a genuinely new registration. The games-played reconstruction
    fix (PR #53) moved classification from 0/636 to 531/636, so every
    pre-fix oracle number is void. Starter-ordering hypotheses
    (id/uid/GP sorts) remain stamp-only.
    """
    rows = sorted(
        (row for row in fixtures if row.status == "finished" and row.score is not None and league_sport(row.league) == "nhl"),
        key=lambda row: (row.day, row.fixture_id),
    )
    diffs: dict[str, dict] = {"oracle_capped": defaultdict(list), "oracle_diagnostic_3pp": defaultdict(list)}
    counts = {"fixtures": len(rows), "excluded_fetch": 0, "excluded_ambiguous": 0, "excluded_forecast": 0, "n": 0}
    sources: Counter = Counter()

    appearances: Counter = Counter()
    team_goalies: dict[str, set[str]] = defaultdict(set)

    for fixture in rows:
        payload = fetch_payload(fixture)
        if not isinstance(payload, dict):
            counts["excluded_fetch"] += 1
            continue
        facts = extract_goalie_facts(payload)
        home, away = facts["home"], facts["away"]
        home_one = _is_number_one(home["starter_id"], team_goalies[fixture.home], appearances) if home["starter_id"] else False
        away_one = _is_number_one(away["starter_id"], team_goalies[fixture.away], appearances) if away["starter_id"] else False
        # This game now counts toward every played goalie's appearances,
        # whatever happens below (forecast availability must not rewrite GP).
        for side_facts, team in ((home, fixture.home), (away, fixture.away)):
            for goalie in side_facts["goalies"]:
                team_goalies[team].add(goalie["id"])
                if goalie["minutes"] is not None and goalie["minutes"] > 0:
                    appearances[goalie["id"]] += 1
        if home["ambiguous"] or away["ambiguous"] or home["starter_id"] is None or away["starter_id"] is None:
            counts["excluded_ambiguous"] += 1
            continue
        value = sports_model.forecast(fixture, rows)
        if value is None:
            counts["excluded_forecast"] += 1
            continue
        assert fixture.score is not None
        probability = min(0.999, max(0.001, value.probabilities["winner"]["home"]))
        differential = int(home_one) - int(away_one)
        elo_diff = 400 * math.log10(probability / (1 - probability))
        capped = 1 / (1 + 10 ** (-(elo_diff + ORACLE_ELO_CAP * differential) / 400))
        diagnostic = min(0.99, max(0.01, probability + ORACLE_DIAGNOSTIC_PP * differential))
        baseline_brier = sports_model._winner_brier(value.probabilities["winner"], fixture.score)
        for arm, adjusted in (("oracle_capped", capped), ("oracle_diagnostic_3pp", diagnostic)):
            diffs[arm][fixture.day].append(sports_model._winner_brier({"home": adjusted, "away": 1 - adjusted}, fixture.score) - baseline_brier)
        sources[home["starter_source"] or "?"] += 1
        sources[away["starter_source"] or "?"] += 1
        counts["n"] += 1

    rng = random.Random(sports_model.REST_ABLATION_BOOTSTRAP_SEED)
    arms: dict[str, dict] = {}
    for arm, by_day in diffs.items():
        flat = [value for day in sorted(by_day) for value in by_day[day]]
        if flat:
            low, high = sports_model._cluster_bootstrap_ci(by_day, rng)
            arms[arm] = {"mean_brier_delta": round(sum(flat) / len(flat), 6), "ci95": [round(low, 6), round(high, 6)]}
        else:
            arms[arm] = {"mean_brier_delta": None, "ci95": None}
    capped_arm = arms["oracle_capped"]
    clears = (
        capped_arm["mean_brier_delta"] is not None
        and capped_arm["ci95"] is not None
        and capped_arm["mean_brier_delta"] <= -ORACLE_PROMOTION_BAR
        and capped_arm["ci95"][1] < 0
    )
    if counts["n"] < 30:
        verdict = f"insufficient coverage: {counts['n']} oracle-classifiable fixtures (< 30)"
        closed = False
    elif clears:
        verdict = "oracle clears the bar: stamped verification path may be registered (model input still requires the full promotion chain)"
        closed = False
    else:
        verdict = "goalie model input permanently closed: even perfect starter knowledge does not clear the promotion bar"
        closed = True
    return {
        "promotion_bar": ORACLE_PROMOTION_BAR,
        "promotion_bar_per_selection": sports_model.MIN_INTERESTING_BRIER_DELTA_PER_SELECTION,
        "brier_scale": sports_model.BRIER_SCALE,
        "gp_definition": "number one = most prior appearances (TOI > 0) for the team in earlier benchmark boxscores, as of that game",
        **counts,
        "extraction_sources": dict(sources),
        "arms": arms,
        "model_input_closed": closed,
        "verdict": verdict,
        "note": "delta = arm minus baseline (negative = improvement); diagnostic arm is an upper-bound check only, never promotion-eligible",
    }


def metrics_summary(state: dict) -> dict:
    """One-line probe status for metrics/presentation (defensive reads:
    state from before the probe existed yields an empty summary)."""
    store = state.get("goalie_probe") if isinstance(state, dict) else None
    if not isinstance(store, dict):
        return {"stored_events": 0, "verdict": None}
    assessment = store.get("assessment") if isinstance(store.get("assessment"), dict) else {}
    events = store.get("events") if isinstance(store.get("events"), dict) else {}
    return {"stored_events": len(events), "verdict": assessment.get("verdict")}
