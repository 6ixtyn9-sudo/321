"""ESPN scoreboards, fixture identities and public HTTP transport."""

from __future__ import annotations

import hashlib
import re
import time
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta, timezone
from urllib.parse import quote, unquote, urlparse

import requests

from .sports import SPORTS

SAST = timezone(timedelta(hours=2), "SAST")
ESPN_API_ROOT = "https://site.api.espn.com/apis/site/v2/sports"
ESPN_WEB_ROOT = "https://site.web.api.espn.com/apis/site/v2/sports"
ESPN_BASE = f"{ESPN_API_ROOT}/soccer"
ESPN_WEB_BASE = f"{ESPN_WEB_ROOT}/soccer"
DEFAULT_LEAGUES = "all"
# ESPN uid sport marker for soccer (`s:600~l:<league>~e:<event>` on every
# soccer scoreboard event). The soccer board is the global ESPN scoreboard,
# which aggregates all sports, so the soccer parse path admits only events
# ESPN itself marks as soccer. This is ESPN's own id, not a product name:
# never rename it (the 321 branding lives in presentation only).
SOCCER_ESPN_SPORT_ID = "600"
# Generic non-league competition label ESPN uses for exhibition matches.
_GENERIC_FRIENDLY = re.compile(r"(?:club\s+)?friendl(?:y|ies)", re.IGNORECASE)
_NON_REG = re.compile(r"\b(?:AET|ET|PEN|PENS|PENALTIES|SHOOT[ -]?OUT|EXTRA[ -]?TIME|AFTER[ -]?PENALTIES)\b", re.IGNORECASE)


@dataclass(frozen=True)
class League:
    key: str
    name: str
    path: str
    source: str = "espn"

    @property
    def url(self) -> str:
        sport = SPORTS.get(self.key.removeprefix("espn:"))
        return f"{ESPN_API_ROOT}/{sport.path}/scoreboard" if sport else f"{ESPN_BASE}/all/scoreboard"


@dataclass(frozen=True)
class Fixture:
    league: str
    fixture_id: str
    home: str
    away: str
    day: date
    kickoff: datetime | None
    status: str
    score: tuple[int, int] | None = None
    half_time: tuple[int, int] | None = None
    source_url: str = ""
    kickoff_confidence: str = "unknown"
    neutral_site: bool = False
    odds: dict | None = None

    @property
    def key(self) -> str:
        return f"{self.league}:{self.fixture_id}"


@dataclass(frozen=True)
class Snapshot:
    url: str
    fetched_at: datetime
    content: bytes
    sha256: str
    transport: str = "direct"


@dataclass(frozen=True)
class Final:
    home: str
    away: str
    day: date
    status: str
    score: tuple[int, int] | None
    source_url: str
    event_id: str = ""
    detail: str = ""
    league_id: str = ""
    league_name: str = ""
    kickoff: datetime | None = None
    home_aliases: tuple[str, ...] = ()
    away_aliases: tuple[str, ...] = ()
    neutral_site: bool = False
    odds: dict | None = None


class SourceError(RuntimeError):
    pass


class Client:
    def __init__(self, timeout: int = 18, sleep: Callable[[float], None] = time.sleep):
        self.timeout = timeout
        self.sleep = sleep
        self.session = requests.Session()

    @staticmethod
    def _headers() -> dict[str, str]:
        return {"User-Agent": requests.utils.default_user_agent(), "Accept": "application/json,text/plain,*/*;q=0.8"}

    def _request(self, url: str) -> Snapshot:
        for attempt in range(3):
            try:
                response = self.session.get(url, headers=self._headers(), timeout=self.timeout)
                if response.status_code in (401, 403, 404):
                    raise SourceError(f"{url}: HTTP {response.status_code}")
                if response.status_code in (408, 425, 429, 500, 502, 503, 504) and attempt < 2:
                    retry_after = response.headers.get("Retry-After", "")
                    delay = float(retry_after) if retry_after.isdigit() else 2 ** (attempt + 1)
                    self.sleep(min(delay, 10))
                    continue
                response.raise_for_status()
                if not response.content:
                    raise SourceError(f"empty response: {url}")
                return Snapshot(url, datetime.now(UTC), response.content, hashlib.sha256(response.content).hexdigest())
            except SourceError as exc:
                if "HTTP 401" in str(exc) or "HTTP 403" in str(exc) or "HTTP 404" in str(exc):
                    raise
                if attempt == 2:
                    raise SourceError(f"{url}: {exc}") from exc
                self.sleep(2 ** (attempt + 1))
            except requests.RequestException as exc:
                if attempt == 2:
                    raise SourceError(f"{url}: {exc}") from exc
                self.sleep(2 ** (attempt + 1))
        raise AssertionError("unreachable")

    def get(self, url: str) -> Snapshot:
        if urlparse(url).hostname not in {"site.api.espn.com", "site.web.api.espn.com"}:
            raise SourceError("only ESPN scoreboard endpoints are supported")
        try:
            return self._request(url)
        except SourceError as exc:
            if url.startswith(ESPN_API_ROOT + "/") and "HTTP 403" in str(exc):
                alternate = ESPN_WEB_ROOT + url[len(ESPN_API_ROOT):]
                try:
                    return self._request(alternate)
                except SourceError as alternate_exc:
                    raise SourceError(f"{exc}; alternate ESPN host: {alternate_exc}") from alternate_exc
            raise


def normalise_team(value: str) -> str:
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()
    value = re.sub(r"[^a-z0-9]+", " ", value).strip()
    value = re.sub(r"\b(?:afc|fc|football club|club)\b", " ", value)
    value = re.sub(r"\butd\b", "united", value)
    value = re.sub(r"\b(?:nottm|notts)\b", "nottingham", value)
    value = re.sub(r"\bst\b", "saint", value)
    value = re.sub(r"\bman(?= (?:city|united)\b)", "manchester", value)
    return re.sub(r"\s+", " ", value).strip()


def team_matches(left: str, right: str, aliases: tuple[str, ...] = ()) -> bool:
    from difflib import SequenceMatcher

    target = normalise_team(left)
    options = {normalise_team(value) for value in (right, *aliases) if value}
    if target in options:
        return True
    for option in options:
        if not target or not option:
            continue
        if min(len(target), len(option)) >= 6 and SequenceMatcher(None, target, option).ratio() >= 0.88:
            return True
    return False


def league_from_path(path: str, name: str = "") -> League | None:
    path = unquote(path).strip("/")
    for sport in SPORTS.values():
        if path in {f"espn/{sport.key}", f"espn/{sport.path}"}:
            return League(f"espn:{sport.key}", name or sport.label, f"espn/{sport.path}")
    if re.fullmatch(r"espn/\d+", path):
        league_id = path.rsplit("/", 1)[-1]
        return League(f"espn:{league_id}", name or f"ESPN league {league_id}", f"espn/{league_id}")
    return None


def filter_leagues(leagues: list[League], value: str = "all") -> list[League]:
    tokens = [token.strip().lower() for token in value.split(",") if token.strip()]
    if not tokens or tokens == ["all"]:
        return leagues
    if "all" in tokens:
        raise ValueError("league filter 'all' cannot be combined with other filters")
    return [league for league in leagues if any(token in f"{league.key} {league.name}".lower() for token in tokens)]


def espn_url(day: date, sport: str = "soccer") -> str:
    if sport == "soccer":
        return f"{ESPN_BASE}/all/scoreboard?dates={day:%Y%m%d}&limit=1000"
    config = SPORTS.get(sport)
    if config is None:
        raise ValueError(f"unsupported ESPN sport: {sport}")
    return f"{ESPN_API_ROOT}/{config.path}/scoreboard?dates={day:%Y%m%d}&limit=1000"


def _score_value(value: object, sport: str = "soccer") -> int | None:
    if isinstance(value, dict):
        value = value.get("value", value.get("displayValue"))
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    text = str(value).strip()
    if not re.fullmatch(r"\d{1,2}" if sport == "soccer" else r"\d{1,3}", text):
        return None
    return int(text)


def _american_decimal(value: object) -> float | None:
    """American moneyline (+130 / -150) -> decimal, or None if unusable."""
    if isinstance(value, bool) or value is None:
        return None
    try:
        american = float(str(value).strip())
    except (TypeError, ValueError):
        return None
    if american >= 100:
        price = 1 + american / 100
    elif american <= -100:
        price = 1 + 100 / abs(american)
    else:
        return None
    return price if 1.0 < price <= 1000 else None


def _price_decimal(value: object) -> float | None:
    """Decimal price from a numeric value or a fractional string ('7/8' -> 1.875)."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        price = float(value)
        return price if 1.0 < price <= 1000 else None
    text = str(value).strip()
    if "/" in text:
        numerator, _, denominator = text.partition("/")
        try:
            price = 1 + float(numerator) / float(denominator)
        except (ValueError, ZeroDivisionError):
            return None
        return price if 1.0 < price <= 1000 else None
    try:
        price = float(text)
    except ValueError:
        return None
    return price if 1.0 < price <= 1000 else None


def _book_label(offer: dict) -> str:
    provider = offer.get("provider") if isinstance(offer.get("provider"), dict) else {}
    name = str(provider.get("displayName") or provider.get("name") or provider.get("id") or "").strip()
    lowered = name.lower().replace(" ", "").replace("-", "")
    if "draftkings" in lowered:
        return "DraftKings"
    if "bet365" in lowered:
        return "Bet365"
    return name or "ESPN book"


def _team_price(node: object, key: str) -> float | None:
    if not isinstance(node, dict):
        return None
    inner = node.get(key)
    if isinstance(inner, dict):
        inner = inner.get("value")
    return _price_decimal(inner)


def _phased_price(value: object) -> float | None:
    """One phased moneyline leaf, decoded by format, never magnitude.

    US winner boards publish American leaves ("-150", "+130", JSON
    ints); soccer boards publish the same phased shape
    (moneyline.<side>.<phase>.odds, draw included as a side) with
    decimal leaves ("1.85", 150.0). Magnitude cannot disambiguate the
    two -- a decimal 150.0 longshot read as American +150 becomes 2.5,
    silently inflating EV and potentially qualifying a leg the true
    price would not -- so the encoding is chosen by the leaf's format:
    signed strings are American; fractional strings, decimal-point
    strings and JSON floats are decimal at any magnitude; JSON ints
    and unsigned integer strings are American-shaped (decimal books
    format with a point). A negative float can only be American,
    since decimal prices are never negative.
    """
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, str):
        text = value.strip()
        if text[:1] in ("+", "-"):
            return _american_decimal(text)
        if "/" in text or "." in text:
            return _price_decimal(text)
        return _american_decimal(text) or _price_decimal(text)
    if isinstance(value, int):
        return _american_decimal(value) or _price_decimal(value)
    if isinstance(value, float):
        return _american_decimal(value) if value < 0 else _price_decimal(value)
    return _price_decimal(value)


def _offer_moneyline(offer: dict) -> dict[str, float]:
    moneyline = offer.get("moneyline") if isinstance(offer.get("moneyline"), dict) else {}
    # Phased shape (DraftKings): one phase must price both sides —
    # never mix a home close with an away open into a fictional quote.
    for phase in ("close", "open"):
        prices: dict[str, float] = {}
        for side in ("home", "away"):
            node = moneyline.get(side)
            node = node.get(phase) if isinstance(node, dict) else None
            price = _phased_price(node.get("odds")) if isinstance(node, dict) else None
            if price is not None:
                prices[side] = price
        if len(prices) == 2:
            draw_node = moneyline.get("draw")
            draw_node = draw_node.get(phase) if isinstance(draw_node, dict) else None
            draw = _phased_price(draw_node.get("odds")) if isinstance(draw_node, dict) else None
            if draw is not None:
                prices["draw"] = draw
            return prices
    # Flat American variant.
    home_node = offer.get("homeTeamOdds") if isinstance(offer.get("homeTeamOdds"), dict) else {}
    away_node = offer.get("awayTeamOdds") if isinstance(offer.get("awayTeamOdds"), dict) else {}
    home = _american_decimal(home_node.get("moneyLine"))
    away = _american_decimal(away_node.get("moneyLine"))
    if home is not None and away is not None:
        prices = {"home": home, "away": away}
        draw = _american_decimal((offer.get("drawOdds") or {}).get("moneyLine")) if isinstance(offer.get("drawOdds"), dict) else None
        if draw is not None:
            prices["draw"] = draw
        return prices
    # Bet365 variant: decimal/fractional prices under each side's odds.value.
    home = _team_price(home_node, "odds")
    away = _team_price(away_node, "odds")
    if home is not None and away is not None:
        prices = {"home": home, "away": away}
        draw = _team_price(offer.get("drawOdds"), "value") or _price_decimal(offer.get("drawOdds"))
        if draw is not None:
            prices["draw"] = draw
        return prices
    return {}


def _moneyline_odds(competition: dict) -> dict | None:
    """First ESPN book offer on the event with a usable moneyline, as decimals.

    Covers the provider shapes ESPN actually publishes (phased/flat American,
    Bet365 decimal/fractional). The raw odds payloads are still stripped from
    stored evidence snapshots; the ledger stamps the selection price at freeze.
    """
    offers = [offer for offer in (competition.get("odds") or []) if isinstance(offer, dict)]
    for offer in offers:
        prices = _offer_moneyline(offer)
        if prices:
            return {"book": _book_label(offer), **prices}
    return None


def espn_summary_url(fixture: Fixture) -> str:
    """Per-event summary endpoint (Bullion ``summary_url``, adapted).

    Winner sports use their fixed ESPN path (``basketball/nba`` …); soccer
    fixtures carry their numeric ESPN league id, which is the segment the
    site API expects (``soccer/<league-id>/summary``). A wrong segment is a
    404 SourceError at the caller, never a guessed price.
    """
    sport = SPORTS.get(fixture.league.removeprefix("espn:"))
    segment = sport.path if sport else f"soccer/{fixture.league.removeprefix('espn:')}"
    return f"{ESPN_API_ROOT}/{segment}/summary?event={quote(str(fixture.fixture_id), safe='')}"


def parse_summary_odds(payload: object, fixture: Fixture) -> dict | None:
    """Moneyline from a summary ``pickcenter``/``odds`` container (Bullion).

    Bullion's live finding, ported: scoreboard ``odds`` arrays are empty for
    events whose summary carries a populated ``pickcenter``, so reading only
    the scoreboard declares fixtures unpriceable that ESPN has priced. The
    decoders are 321's own (``_offer_moneyline`` covers the phased, flat
    American and Bet365 shapes); what is ported is the container fallback
    plus fail-closed identity checks Bullion applies around it:

    - a summary header id, when present, must equal the requested event
      id (absent ids fall back to the kickoff + teams checks);
    - the competition must still be ``pre`` (a post/in summary's prices are
      not freeze-time prices);
    - both competitors must match the fixture's teams;
    - a summary kickoff, when present, must equal the fixture kickoff.

    Any mismatch returns ``None``: a price for the wrong event is worse
    than no price. Callers fetch this at most once per fixture per run.
    """
    if not isinstance(payload, dict):
        return None
    header = payload.get("header") if isinstance(payload.get("header"), dict) else {}
    competitions = header.get("competitions") if isinstance(header.get("competitions"), list) else []
    if not competitions or not isinstance(competitions[0], dict):
        return None
    competition = competitions[0]
    # A present-but-different event id is a hard reject. An absent id is
    # not: Bullion notes the header id shape is unproven for some sports,
    # so identity then rests on the kickoff + both-teams checks below
    # (and a payload with neither id nor date is rejected outright).
    competition_id = str(competition.get("id") or "")
    if competition_id and competition_id != str(fixture.fixture_id):
        return None
    status = competition.get("status") if isinstance(competition.get("status"), dict) else {}
    kind = status.get("type") if isinstance(status.get("type"), dict) else {}
    state = str(kind.get("state") or "").lower()
    if state and state != "pre":
        return None
    raw_date = competition.get("date")
    if not competition_id and raw_date is None:
        return None
    if raw_date is not None and fixture.kickoff is not None:
        try:
            summary_kickoff = datetime.fromisoformat(str(raw_date))
        except ValueError:
            return None
        if summary_kickoff.tzinfo is None or summary_kickoff != fixture.kickoff:
            return None

    def summary_team(row: object) -> str:
        if not isinstance(row, dict):
            return ""
        raw_info = row.get("team")
        info = raw_info if isinstance(raw_info, dict) else {}
        return next((str(info.get(key) or "") for key in ("displayName", "shortDisplayName", "name") if info.get(key)), "")

    competitors = competition.get("competitors") if isinstance(competition.get("competitors"), list) else []
    home = next((row for row in competitors if isinstance(row, dict) and row.get("homeAway") == "home"), None)
    away = next((row for row in competitors if isinstance(row, dict) and row.get("homeAway") == "away"), None)
    if home is None or away is None:
        return None
    if not team_matches(fixture.home, summary_team(home)) or not team_matches(fixture.away, summary_team(away)):
        return None
    for container in ("pickcenter", "odds"):
        offers = payload.get(container)
        if not isinstance(offers, list):
            continue
        for offer in offers:
            if isinstance(offer, dict):
                prices = _offer_moneyline(offer)
                if prices:
                    return {"book": _book_label(offer), **prices}
    return None


def parse_espn(payload: dict, day: date, source_url: str, sport: str = "soccer", stats: dict | None = None) -> list[Final]:
    if sport != "soccer" and sport not in SPORTS:
        raise ValueError(f"unsupported ESPN sport: {sport}")
    if not isinstance(payload, dict) or not isinstance(payload.get("events"), list):
        raise SourceError(f"ESPN {sport} scoreboard: invalid payload")
    finals = []
    for event in payload["events"]:
        if not isinstance(event, dict):
            continue
        competitions = event.get("competitions") or []
        if not competitions or not isinstance(competitions[0], dict):
            continue
        competition = competitions[0]
        uid = str(competition.get("uid") or event.get("uid") or "")
        sport_marker = re.search(r"(?:^|~)s:(\d+)", uid)
        if sport == "soccer":
            # Allowlist, not denylist: keyed on "is this a soccer event".
            # Events without a sport marker pass through for compatibility
            # with payloads whose uids omit the marker.
            if sport_marker and sport_marker.group(1) != SOCCER_ESPN_SPORT_ID:
                if stats is not None:
                    stats["sport_marker_rejected"] = stats.get("sport_marker_rejected", 0) + 1
                continue
        else:
            season = event.get("season") or {}
            if isinstance(season, dict):
                # ESPN shapes differ per sport: season.type may be an int, a
                # slug, or a dict carrying id/type/slug (hockey uses e.g.
                # {"id": "2", "type": "Regular Season", ...}). Accept the
                # event if ANY representation names an allowed season type;
                # reject only when every representation is non-playing
                # (preseason/offseason). The previous code preferred the
                # dict's "type" label, so "Regular Season" (with a space,
                # absent from the allowed set) silently rejected every
                # NHL event while NBA/NFL payloads happened to pass.
                raw_type = season.get("type")
                candidates = [raw_type.get(key) for key in ("slug", "id", "type")] if isinstance(raw_type, dict) else [raw_type, season.get("slug")]
                normalized = {str(value).strip().lower().replace(" ", "-") for value in candidates if value is not None}
                if normalized and not normalized & {"2", "3", "regular", "regular-season", "postseason", "post-season", "playoffs"}:
                    if stats is not None:
                        stats["season_rejected"] = stats.get("season_rejected", 0) + 1
                    continue
            # Winner-sport boards are fetched from per-sport ESPN paths
            # (basketball/nba, football/nfl, hockey/nhl), so events are
            # sport-scoped by construction. Reject only when the uid marker
            # positively identifies a DIFFERENT registered sport. An
            # exact-match allowlist silently zeroed NHL coverage live
            # (2026-12-28 run: 38/38 hockey events sport-marker-rejected
            # because the real NHL marker is not the assumed id "7"), while
            # the verified NBA/NFL boards were unaffected either way.
            known_marker_ids = {SOCCER_ESPN_SPORT_ID, *(record.espn_id for record in SPORTS.values())}
            if sport_marker and sport_marker.group(1) in known_marker_ids and sport_marker.group(1) != SPORTS[sport].espn_id:
                if stats is not None:
                    stats["sport_marker_rejected"] = stats.get("sport_marker_rejected", 0) + 1
                continue
        status = competition.get("status") or event.get("status") or {}
        if not isinstance(status, dict):
            continue
        kind = status.get("type") or {}
        if not isinstance(kind, dict):
            continue
        name = str(kind.get("name") or "").lower().replace("_", " ")
        detail = " ".join(str(kind.get(key) or "") for key in ("description", "shortDetail", "detail"))
        state = str(kind.get("state") or "").lower()
        competitors = competition.get("competitors") or []
        if not isinstance(competitors, list) or len(competitors) != 2:
            continue
        home = next((row for row in competitors if isinstance(row, dict) and row.get("homeAway") == "home"), None)
        away = next((row for row in competitors if isinstance(row, dict) and row.get("homeAway") == "away"), None)
        if not home or not away:
            continue

        def team(row: dict) -> tuple[str, tuple[str, ...]]:
            info = row.get("team") or {}
            if not isinstance(info, dict):
                return "", ()
            aliases = tuple(dict.fromkeys(str(info.get(key) or "") for key in ("displayName", "shortDisplayName", "name", "abbreviation") if info.get(key)))
            return (aliases[0] if aliases else "", aliases)

        home_name, home_aliases = team(home)
        away_name, away_aliases = team(away)
        if not home_name or not away_name:
            continue
        uid = " ".join(str(value or "") for value in (competition.get("uid"), event.get("uid")))
        league_id_match = re.search(r"~l:(\d+)", uid)
        event_league = event.get("league") if isinstance(event.get("league"), dict) else {}
        competition_league = competition.get("league") if isinstance(competition.get("league"), dict) else {}
        league_info = event_league or competition_league
        league_id = sport if sport != "soccer" else league_id_match.group(1) if league_id_match else str(league_info.get("id") or "")
        league_name = SPORTS[sport].label if sport != "soccer" else str(league_info.get("name") or league_info.get("displayName") or competition.get("altGameNote") or "")
        if not league_name:
            season = event.get("season") or {}
            league_name = str(season.get("slug") or "") if isinstance(season, dict) else ""
        if sport == "soccer" and league_name and _GENERIC_FRIENDLY.fullmatch(league_name.strip()):
            # Friendlies are exhibition matches ESPN aggregates under one
            # generic label, not a league. Modelling them as a single
            # competition would fit one rating table and baseline across
            # every unrelated club friendly. Drop them at parse time so
            # they never reach discovery, history or calibration pools.
            continue
        kickoff = None
        raw_date = competition.get("date") or event.get("date")
        if isinstance(raw_date, str):
            try:
                kickoff = datetime.fromisoformat(raw_date)
                if kickoff.tzinfo is None:
                    kickoff = None
            except ValueError:
                pass
        event_id = str(event.get("id") or "")

        def final(status: str, score: tuple[int, int] | None = None, *, home_name: str = home_name, away_name: str = away_name, kickoff: datetime | None = kickoff, day: date = day, source_url: str = source_url, event_id: str = event_id, detail: str = detail, league_id: str = league_id, league_name: str = league_name, home_aliases: tuple[str, ...] = home_aliases, away_aliases: tuple[str, ...] = away_aliases, neutral_site: bool = competition.get("neutralSite") is True, competition: dict = competition) -> Final:
            odds = _moneyline_odds(competition)
            return Final(home_name, away_name, kickoff.astimezone(SAST).date() if kickoff else day, status, score, source_url, event_id, detail, league_id, league_name, kickoff, home_aliases, away_aliases, neutral_site, odds)

        if "postpon" in name or "postpon" in detail.lower():
            finals.append(final("postponed"))
            continue
        if any(token in name or token in detail.lower() for token in ("cancel", "abandon", "forfeit")):
            finals.append(final("void"))
            continue
        if sport == "soccer" and _NON_REG.search(name.replace("_", " ") + " " + detail.replace("_", " ")):
            explicit = competition.get("regulationScore") or competition.get("regulation_score")
            if not isinstance(explicit, dict):
                finals.append(final("unknown"))
                continue
            home_score = _score_value(explicit.get("home"), sport)
            away_score = _score_value(explicit.get("away"), sport)
        else:
            home_score = _score_value(home.get("score"), sport)
            away_score = _score_value(away.get("score"), sport)
        explicit_final = kind.get("completed") is True or "final" in name or "full time" in name or "full time" in detail.lower()
        if state == "post" and explicit_final and kind.get("completed") is not False and home_score is not None and away_score is not None:
            if sport in {"nba", "nhl"} and home_score == away_score:
                finals.append(final("unknown"))
                continue
            finals.append(final("finished", (home_score, away_score)))
        elif state == "in":
            finals.append(final("live"))
        elif state == "pre":
            finals.append(final("scheduled"))
    return finals
