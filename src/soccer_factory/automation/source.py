"""Modern SoccerStats match lists and keyless ESPN fixtures, history and finals."""

from __future__ import annotations

import hashlib
import html
import re
import threading
import time
import unicodedata
import xml.etree.ElementTree as ET
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta, timezone
from urllib.parse import unquote, urljoin, urlparse

import requests
from bs4 import BeautifulSoup, Tag

from .sports import SPORTS

SAST = timezone(timedelta(hours=2), "SAST")
BASE = "https://www.soccerstats.com"
ESPN_API_ROOT = "https://site.api.espn.com/apis/site/v2/sports"
ESPN_WEB_ROOT = "https://site.web.api.espn.com/apis/site/v2/sports"
ESPN_BASE = f"{ESPN_API_ROOT}/soccer"
ESPN_WEB_BASE = f"{ESPN_WEB_ROOT}/soccer"
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
JINA_BASE = "https://r.jina.ai/"
JINA_MARKER = "Markdown Content:\n"
JINA_HEADERS = {"User-Agent": "EdgeFactory/1.0", "Accept": "text/plain", "X-No-Cache": "true"}


@dataclass(frozen=True)
class League:
    key: str
    name: str
    path: str
    source: str = "soccerstats"

    @property
    def url(self) -> str:
        if self.source == "espn":
            sport = SPORTS.get(self.key.removeprefix("espn:"))
            return f"{ESPN_API_ROOT}/{sport.path}/scoreboard" if sport else f"{ESPN_BASE}/all/scoreboard"
        return f"{BASE}{self.path}/matchlist"


DIRECTORY_URL = f"{BASE}/en-gb/leagues"
SITEMAP_URL = f"{BASE}/spsitemapssl.xml"
DEFAULT_LEAGUES = "all"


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


class SourceError(RuntimeError):
    pass


class JinaError(SourceError):
    def __init__(self, message: str, *, global_failure: bool = False):
        super().__init__(message)
        self.global_failure = global_failure


_CHALLENGE = re.compile(
    r"just a moment|attention required|verify (?:that )?you are human|checking your browser|"
    r"performing security verification|enable javascript and cookies to continue|challenge-platform|cf-chl|"
    r"(?:^|\n)\s*(?:access denied|request blocked|(?:error\s+)?(?:401|403|429)\s*[: -]\s*forbidden|403\s+forbidden)\b|"
    r"<title[^>]*>\s*(?:access denied|forbidden|error 403)", re.IGNORECASE,
)


def _challenge(content: bytes | str) -> bool:
    text = content.decode("utf-8", "replace") if isinstance(content, bytes) else content
    return bool(_CHALLENGE.search(text[:16000]))


def unwrap_reader(content: bytes | str, expected_url: str) -> str:
    """Validate Jina's default Markdown envelope before using its body."""
    text = content.decode("utf-8", "replace") if isinstance(content, bytes) else content
    text = text.replace("\r\n", "\n")
    if text.count(JINA_MARKER) != 1:
        raise JinaError("Jina Markdown: unexpected wrapper marker count")
    header, body = text.split(JINA_MARKER, 1)
    sources = [line.removeprefix("URL Source: ").strip() for line in header.splitlines() if line.startswith("URL Source: ")]
    if sources != [expected_url]:
        raise JinaError("Jina Markdown: source URL mismatch")
    warning = re.search(r"^Warning:\s*Target URL returned error (401|403|404|429|5\d\d)\b", header, re.IGNORECASE | re.MULTILINE)
    if warning:
        raise JinaError(f"Jina Markdown: upstream error (HTTP {warning.group(1)}) reported in reader warning")
    if _challenge(body):
        raise JinaError("Jina Markdown: upstream access challenge or block")
    if not body.strip():
        raise JinaError("Jina Markdown: empty body")
    return body.strip()


class Client:
    def __init__(self, timeout: int = 18, sleep: Callable[[float], None] = time.sleep):
        self.timeout = timeout
        self.sleep = sleep
        self.session = requests.Session()
        self._jina_lock = threading.Lock()
        self._jina_matchlist_failures = 0
        self._jina_matchlist_open = False
        self._jina_global_failure: str | None = None

    @staticmethod
    def _headers(url: str) -> dict[str, str]:
        if urlparse(url).hostname in {"soccerstats.com", "www.soccerstats.com"}:
            return {"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8", "Accept-Language": "en-GB,en;q=0.9", "Referer": f"{BASE}/en-gb/"}
        return {"User-Agent": requests.utils.default_user_agent(), "Accept": "application/json,text/plain,*/*;q=0.8"}

    def _request(self, url: str, *, jina: bool = False) -> Snapshot:
        endpoint = JINA_BASE + url if jina else url
        for attempt in range(3):
            try:
                response = self.session.get(endpoint, headers=JINA_HEADERS if jina else self._headers(url), timeout=max(self.timeout, 45) if jina else self.timeout)
                if response.status_code in (401, 403, 404):
                    if jina:
                        challenge = "; upstream access challenge" if _challenge(response.content) else ""
                        raise JinaError(f"Jina Markdown: {url}: HTTP {response.status_code}{challenge}", global_failure=response.status_code == 401)
                    raise SourceError(f"{url}: HTTP {response.status_code}")
                if response.status_code in (408, 425, 429, 500, 502, 503, 504) and attempt < 2:
                    retry_after = response.headers.get("Retry-After", "")
                    delay = float(retry_after) if retry_after.isdigit() else 2 ** (attempt + 1)
                    self.sleep(min(delay, 10))
                    continue
                if jina and response.status_code >= 400:
                    raise JinaError(f"Jina Markdown: {url}: HTTP {response.status_code}", global_failure=response.status_code == 429)
                response.raise_for_status()
                if not response.content:
                    raise JinaError("Jina Markdown: empty response") if jina else SourceError(f"empty response: {url}")
                if jina:
                    unwrap_reader(response.content, url)
                elif urlparse(url).hostname in {"soccerstats.com", "www.soccerstats.com"} and _challenge(response.content):
                    raise SourceError(f"{url}: access challenge or block (HTTP {response.status_code})")
                return Snapshot(url, datetime.now(UTC), response.content, hashlib.sha256(response.content).hexdigest(), "jina_markdown" if jina else "direct")
            except JinaError:
                raise
            except SourceError as exc:
                if "HTTP 401" in str(exc) or "HTTP 403" in str(exc) or "HTTP 404" in str(exc) or "access challenge" in str(exc):
                    raise
                if attempt == 2:
                    raise SourceError(f"{url}: {exc}") from exc
                self.sleep(2 ** (attempt + 1))
            except requests.RequestException as exc:
                if attempt == 2:
                    if jina:
                        raise JinaError(f"Jina Markdown: {url}: {exc}", global_failure=True) from exc
                    raise SourceError(f"{url}: {exc}") from exc
                self.sleep(2 ** (attempt + 1))
        raise AssertionError("unreachable")

    def _jina(self, url: str) -> Snapshot:
        matchlist = urlparse(url).path.endswith("/matchlist")
        with self._jina_lock:
            if self._jina_global_failure:
                raise JinaError(f"Jina Markdown: skipped after {self._jina_global_failure}")
            if matchlist and self._jina_matchlist_failures >= 2 and not self._jina_matchlist_open:
                raise JinaError("Jina Markdown: skipped after two matchlist probes failed")
            if not matchlist or not self._jina_matchlist_open:
                try:
                    snapshot = self._request(url, jina=True)
                except JinaError as exc:
                    if exc.global_failure:
                        self._jina_global_failure = str(exc)
                    if matchlist:
                        self._jina_matchlist_failures += 1
                    raise
                if matchlist:
                    self._jina_matchlist_open = True
                return snapshot
        return self._request(url, jina=True)

    def _get(self, url: str) -> Snapshot:
        return self._request(url)

    def get(self, url: str) -> Snapshot:
        try:
            return self._get(url)
        except SourceError as exc:
            if urlparse(url).hostname in {"soccerstats.com", "www.soccerstats.com"}:
                try:
                    return self._jina(url)
                except JinaError as jina_exc:
                    raise SourceError(f"SoccerStats direct: {exc}; {jina_exc}") from jina_exc
            if url.startswith(ESPN_API_ROOT + "/") and "HTTP 403" in str(exc):
                alternate = ESPN_WEB_ROOT + url[len(ESPN_API_ROOT):]
                try:
                    return self._get(alternate)
                except SourceError as alternate_exc:
                    raise SourceError(f"{exc}; alternate ESPN host: {alternate_exc}") from alternate_exc
            raise


_MONTHS = {name.lower(): index for index, name in enumerate(
    ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), 1
)}
_MONTHS.update({name.lower(): index for index, name in enumerate(
    ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"), 1
)})
_MATCH_PATH = re.compile(r"/matches/([^/]+)/([0-9]+)(?:/|$)")
_LEAGUE_PATH = re.compile(r"^/en-gb/leagues/([^/]+)/([^/]+)/([^/]+)/?$")
_DATE = re.compile(r"\b(?:(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+)?(\d{1,2})\s+([A-Za-z]{3,9})\b(?:\s*,?\s*(20\d{2}))?", re.IGNORECASE)
_ISO_DATE = re.compile(r"\b(20\d{2})-(\d{2})-(\d{2})\b")
_TIME = re.compile(r"(?<![\d:])([01]?\d|2[0-3]):([0-5]\d)(?!\d)")
_SCORE = re.compile(r"(?<!\d)(\d{1,2})\s*[:–-]\s*(\d{1,2})(?!\d)")
_NON_REG = re.compile(r"\b(?:AET|ET|PEN|PENS|PENALTIES|SHOOT[ -]?OUT|EXTRA[ -]?TIME|AFTER[ -]?PENALTIES)\b", re.IGNORECASE)
_SEASON = re.compile(r"\b(20\d{2})\s*[/–-]\s*(20\d{2})\b")
_MD_IMAGE = re.compile(r"!\[[^\]\n]*\]\([^\)\n]*\)")
_MD_LINK = re.compile(r"(?<!!)\[([^\]\n]*)\]\(\s*(<[^>\n]+>|[^\s)]+)(?:\s+[\"'][^\n]*?[\"'])?\s*\)")
_MD_PLAIN_URL = re.compile(r"(?<![\w(/=])https?://(?:www\.)?soccerstats\.com/[^\s<>\"'\])]+")
_SITEMAP_URL = re.compile(r"https?://(?:www\.)?soccerstats\.com/en-gb/leagues/[A-Za-z0-9_%./~-]+?(?=https?://|[<\s\"'\])]|$|\d+\.\d+(?=https?://|[<\s\"'\])]|$))")


def _markdown_text(value: str) -> str:
    value = re.sub(r"\\?<br\s*/?>", " ", value, flags=re.IGNORECASE)
    value = re.sub(r"\\([\\`*_{}\[\]()#+.!|>\-])", r"\1", value)
    value = re.sub(r"(?<!\w)(\*\*|__|`)(.+?)\1(?!\w)", r"\2", value)
    return " ".join(html.unescape(value).split())


def _markdown_inline(value: str) -> str:
    value = _MD_IMAGE.sub("", value)
    pieces = []
    position = 0
    for match in _MD_LINK.finditer(value):
        pieces.append(html.escape(_markdown_text(value[position:match.start()])))
        label = _markdown_text(match.group(1))
        href = html.unescape(match.group(2).strip("<>"))
        pieces.append(f'<a href="{html.escape(href, quote=True)}">{html.escape(label)}</a>')
        position = match.end()
    tail = value[position:]
    last = 0
    for match in _MD_PLAIN_URL.finditer(tail):
        pieces.append(html.escape(_markdown_text(tail[last:match.start()])))
        href = html.unescape(match.group())
        pieces.append(f'<a href="{html.escape(href, quote=True)}">{html.escape(href)}</a>')
        last = match.end()
    pieces.append(html.escape(_markdown_text(tail[last:])))
    return "".join(pieces)


def _markdown_html(body: str) -> str:
    output = []
    table = False
    for line in body.splitlines():
        stripped = line.strip()
        cells = re.split(r"(?<!\\)\|", stripped) if "|" in stripped else []
        if len(cells) >= 3 and (stripped.startswith("|") or stripped.endswith("|")):
            if stripped.startswith("|"):
                cells.pop(0)
            if stripped.endswith("|"):
                cells.pop()
            if all(re.fullmatch(r"\s*:?-{3,}:?\s*", cell) for cell in cells):
                continue
            if not table:
                output.append("<table>")
                table = True
            output.append("<tr>" + "".join(f"<td>{_markdown_inline(cell.strip())}</td>" for cell in cells) + "</tr>")
        else:
            if table:
                output.append("</table>")
                table = False
            heading = re.match(r"^(#{1,6})\s+(.+)$", stripped)
            if heading:
                level = len(heading.group(1))
                output.append(f"<h{level}>{_markdown_inline(heading.group(2))}</h{level}>")
            elif stripped:
                output.append(f"<div>{_markdown_inline(stripped)}</div>")
    if table:
        output.append("</table>")
    return "".join(output)


def _page_soup(content: bytes, expected_url: str) -> BeautifulSoup:
    text = content.decode("utf-8", "replace")
    if JINA_MARKER in text or text.startswith(("Title:", "URL Source:")):
        return BeautifulSoup(_markdown_html(unwrap_reader(content, expected_url)), "lxml")
    if not text.lstrip().startswith("<") and re.search(r"(?m)^\s*(?:#{1,6}\s|\|)|\[[^\]\n]+\]\([^\)]+\)", text):
        return BeautifulSoup(_markdown_html(text), "lxml")
    return BeautifulSoup(content, "lxml")


def normalise_team(value: str) -> str:
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()
    value = re.sub(r"[^a-z0-9]+", " ", value).strip()
    value = re.sub(r"\b(?:afc|fc|football club|club)\b", " ", value)
    value = re.sub(r"\butd\b", "united", value)
    value = re.sub(r"\b(?:nottm|notts)\b", "nottingham", value)
    value = re.sub(r"\bst\b", "saint", value)
    value = re.sub(r"\bman(?= (?:city|united)\b)", "manchester", value)
    return re.sub(r"\s+", " ", value).strip()


def _text(node: Tag | None) -> str:
    return " ".join(node.stripped_strings) if node else ""


def _clean_name(value: str) -> str:
    return re.sub(r"\s+", " ", value.replace("\u00a0", " ").replace("-", " - ")).strip(" -")


def _canonical_path(path: str) -> str:
    return unquote(path).replace(" ", "-").rstrip("/")


def league_from_path(path: str, name: str = "") -> League | None:
    path = _canonical_path(path)
    for sport in SPORTS.values():
        if path in {f"espn/{sport.key}", f"/espn/{sport.key}", f"espn/{sport.path}", f"/espn/{sport.path}"}:
            return League(f"espn:{sport.key}", name or sport.label, f"espn/{sport.path}", "espn")
    if re.fullmatch(r"/?espn/\d+", path):
        league_id = path.rsplit("/", 1)[-1]
        return League(f"espn:{league_id}", name or f"ESPN league {league_id}", f"espn/{league_id}", "espn")
    match = _LEAGUE_PATH.match(path)
    if not match or any(segment in {".", ".."} for segment in match.groups()):
        return None
    country, competition, _identifier = match.groups()
    key = "/".join(match.groups())
    return League(key, _clean_name(name) or f"{country.replace('-', ' ').title()} - {competition.replace('-', ' ').title()}", path)


def parse_directory(content: bytes) -> list[League]:
    soup = _page_soup(content, DIRECTORY_URL)
    found: dict[str, League] = {}
    for anchor in soup.find_all("a", href=True):
        path = _canonical_path(urlparse(urljoin(BASE, str(anchor["href"]))).path)
        league = league_from_path(path, _text(anchor))
        if not league:
            continue
        current = found.get(league.key)
        if current is None or len(league.name) > len(current.name):
            found[league.key] = league
    if not found:
        raise SourceError("SoccerStats league directory returned no league links; layout changed or access blocked")
    return list(found.values())


def parse_sitemap(content: bytes) -> list[League]:
    text = content.decode("utf-8", "replace")
    if JINA_MARKER in text or text.startswith(("Title:", "URL Source:")):
        text = unwrap_reader(content, SITEMAP_URL)
    if text.startswith("```"):
        text = re.sub(r"^```[^\n]*\n|\n```$", "", text).strip()
    if "&lt;" in text and "&gt;" in text and "<urlset" not in text:
        text = html.unescape(text)
    urls = []
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        if text.lstrip().startswith("<") and not text.lstrip().startswith(("<p", "<div", "<a", "<html")):
            raise SourceError("SoccerStats sitemap is not valid XML") from None
        urls = [match.group() for match in _SITEMAP_URL.finditer(text)]
    else:
        urls = [node.text.strip() for node in root.iter() if node.tag.rsplit("}", 1)[-1] == "loc" and node.text]
    found: dict[str, League] = {}
    for url in urls:
        path = _canonical_path(urlparse(url).path).removesuffix("/matchlist")
        league = league_from_path(path)
        if league and league.source == "soccerstats":
            found.setdefault(league.key, league)
    if not found:
        raise SourceError("SoccerStats sitemap returned no league paths")
    return list(found.values())


def filter_leagues(leagues: list[League], value: str = "all") -> list[League]:
    tokens = [token.strip().lower() for token in value.split(",") if token.strip()]
    if not tokens or tokens == ["all"]:
        return leagues
    if "all" in tokens:
        raise ValueError("league filter 'all' cannot be combined with other filters")
    selected = []
    for league in leagues:
        haystack = f"{league.key} {league.name}".lower()
        if any(token in haystack for token in tokens):
            selected.append(league)
    return selected


def _date(value: str, season: tuple[int, int] | None, reference: date) -> date | None:
    iso = _ISO_DATE.search(value)
    if iso:
        try:
            return date(*map(int, iso.groups()))
        except ValueError:
            return None
    match = _DATE.search(value)
    if not match:
        return None
    day, month, year = match.groups()
    month_number = _MONTHS.get(month.lower())
    if not month_number:
        return None
    if year:
        years = [int(year)]
    elif season and season[0] == season[1]:
        years = [season[0]]
    elif season:
        years = [season[0] if month_number >= 7 else season[1]]
    else:
        years = [reference.year - 1, reference.year, reference.year + 1]
    candidates = []
    for chosen_year in years:
        try:
            candidates.append(date(chosen_year, month_number, int(day)))
        except ValueError:
            continue
    return min(candidates, key=lambda item: abs((item - reference).days)) if candidates else None


def _season(soup: BeautifulSoup, reference: date) -> tuple[int, int] | None:
    for node in [*soup.select("option[selected]"), *soup.find_all(["h1", "h2", "title", "option", "a"])]:
        text = _text(node)
        match = _SEASON.search(text)
        if match and int(match.group(2)) == int(match.group(1)) + 1:
            return int(match.group(1)), int(match.group(2))
        single = re.fullmatch(r"\s*(20\d{2})\s*[★▼]?\s*", text)
        if single:
            return int(single.group(1)), int(single.group(1))
    for node in soup.find_all(["button", "span", "div"]):
        text = _text(node)
        match = re.fullmatch(r"\s*(20\d{2})\s*[/–-]\s*(20\d{2})\s*[★▼]?\s*", text)
        if match and int(match.group(2)) == int(match.group(1)) + 1:
            return int(match.group(1)), int(match.group(2))
        single = re.fullmatch(r"\s*(20\d{2})\s*[★▼]?\s*", text)
        if single:
            return int(single.group(1)), int(single.group(1))
    return None


def _teams(anchor: Tag, slug: str) -> tuple[str, str] | None:
    for value in (str(anchor.get("title") or ""), _text(anchor), str(anchor.get("aria-label") or "")):
        if " vs " in value.lower():
            parts = re.split(r"\s+vs\.?\s+", value, maxsplit=1, flags=re.IGNORECASE)
            if len(parts) == 2 and all(parts):
                return parts[0].strip(), parts[1].strip()
    parts = unquote(slug).split("-vs-", 1)
    if len(parts) == 2 and all(parts):
        return tuple(part.replace("-", " ").title() for part in parts)  # type: ignore[return-value]
    return None


def _zone(text: str) -> timezone | None:
    if re.search(r"\b(?:UTC|GMT|Z)\b", text, re.IGNORECASE):
        return UTC
    if re.search(r"\b(?:SAST|UTC\s*\+\s*0?2(?::00)?)\b", text, re.IGNORECASE):
        return SAST
    if re.search(r"\b(?:EST|UTC\s*-\s*0?5(?::00)?)\b", text, re.IGNORECASE):
        return timezone(timedelta(hours=-5), "EST")
    if re.search(r"\b(?:EDT|UTC\s*-\s*0?4(?::00)?)\b", text, re.IGNORECASE):
        return timezone(timedelta(hours=-4), "EDT")
    return None


def _kickoff(row: Tag, day: date) -> tuple[datetime | None, str]:
    for node in [row, *row.find_all(["time", "span", "a", "td"])]:
        for attr in ("datetime", "data-kickoff", "data-start", "data-date", "data-datetime", "data-timestamp", "data-time"):
            raw = str(node.get(attr) or "")
            if not raw:
                continue
            if re.fullmatch(r"\d{10}|\d{13}", raw):
                try:
                    return datetime.fromtimestamp(int(raw) / (1000 if len(raw) == 13 else 1), UTC), "explicit_utc"
                except (ValueError, OverflowError):
                    continue
            if re.match(r"20\d{2}-\d{2}-\d{2}[T ]", raw):
                try:
                    parsed = datetime.fromisoformat(raw)
                    if parsed.tzinfo:
                        return parsed.astimezone(UTC), "explicit_utc"
                except ValueError:
                    continue
    if _scores(row)[0] is not None and _scores(row)[1] is not None:
        return None, "unknown"
    for cell in row.find_all(["td", "th"], recursive=False):
        value = _text(cell)
        if not re.fullmatch(r"\d{1,2}:\d{2}(?:\s*(?:UTC|GMT|SAST|EST|EDT))?", value, re.IGNORECASE):
            continue
        if _SCORE.fullmatch(value) and len(value.split(":")[1]) == 1:
            continue
        match = _TIME.search(value)
        if not match:
            continue
        zone = _zone(value) or _zone(str(cell.get("title") or "")) or _zone(str(cell.get("data-timezone") or ""))
        explicit = bool(zone)
        # Modern /matchlist displays UTC (confirmed against UK fixtures); /dailymatches is a different view.
        zone = zone or UTC
        return datetime.combine(day, datetime.min.time()).replace(hour=int(match.group(1)), minute=int(match.group(2)), tzinfo=zone).astimezone(UTC), "explicit_utc" if explicit else "matchlist_utc"
    return None, "unknown"


def _status(text: str) -> str | None:
    lowered = text.lower()
    if re.search(r"\b(?:postponed|postp|pp)\b|\bp\s*[-–]\s*p\b", lowered):
        return "postponed"
    if re.search(r"\b(?:cancelled|canceled|canc)\b", lowered):
        return "cancelled"
    if re.search(r"\b(?:abandoned|abnd|abd)\b", lowered):
        return "abandoned"
    if re.search(r"\b(?:ft|full[ -]?time|finished)\b", lowered):
        return "finished"
    if re.search(r"\b(?:ht|half[ -]?time|live|in progress)\b|\b\d{1,3}\s*['’]", lowered):
        return "live"
    return None


def _scores(row: Tag) -> tuple[tuple[int, int] | None, tuple[int, int] | None]:
    score = half = None
    cells = row.find_all(["td", "th"], recursive=False)
    for index, cell in enumerate(cells):
        value = _text(cell)
        if not value:
            continue
        # The modern matchlist puts kickoff at column 2 and the fixture names
        # in column 3. Scores are in column 3 and use unpadded goals (e.g. 2:0).
        if index == 1 and len(cells) > 2 and re.fullmatch(r"\d{1,2}:\d{2}", value):
            later_fixture = any(" vs " in _text(later).lower() or any(_MATCH_PATH.search(urlparse(str(anchor.get("href") or "")).path) for anchor in later.find_all("a", href=True)) for later in cells[index + 1:])
            if later_fixture:
                continue
        if _NON_REG.search(value):
            continue
        if re.fullmatch(r"\(?\s*\d{1,2}\s*[:–-]\s*\d{1,2}\s*\)?", value):
            pair = _SCORE.search(value)
            if not pair:
                continue
            numbers = int(pair.group(1)), int(pair.group(2))
            if value.startswith("(") or "ht" in str(cell.get("class") or "").lower() or "half" in str(cell.get("class") or "").lower():
                half = numbers
            elif score is None:
                score = numbers
            elif half is None:
                half = numbers
        elif re.fullmatch(r"(?:FT|full[ -]?time)\s*[: ]*\s*\d{1,2}\s*[:–-]\s*\d{1,2}", value, re.IGNORECASE):
            pair = _SCORE.search(value)
            if pair:
                score = int(pair.group(1)), int(pair.group(2))
    return score, half


def parse_matchlist(content: bytes, league: League, reference: date) -> list[Fixture]:
    soup = _page_soup(content, league.url)
    season = _season(soup, reference)
    found: dict[str, Fixture] = {}
    for anchor in soup.find_all("a", href=True):
        href = urljoin(BASE, str(anchor["href"]))
        match = _MATCH_PATH.search(urlparse(href).path)
        path = _canonical_path(urlparse(href).path)
        if not match or not path.startswith(league.path + "/"):
            continue
        slug, source_id = match.groups()
        row = anchor.find_parent("tr")
        if row is None:
            continue
        if source_id in found:
            continue
        names = None
        for candidate in row.find_all("a", href=True):
            candidate_path = _MATCH_PATH.search(urlparse(str(candidate["href"])).path)
            if candidate_path and candidate_path.group(2) == source_id and "vs" in (str(candidate.get("title") or "") + " " + _text(candidate)).lower():
                names = _teams(candidate, slug)
                if names:
                    break
        names = names or _teams(anchor, slug)
        if not names:
            continue
        day = None
        for node in [row, *row.find_all(["td", "th", "time", "a", "span"])]:
            for attr in ("datetime", "data-date", "data-start", "data-kickoff", "title"):
                day = _date(str(node.get(attr) or ""), season, reference)
                if day:
                    break
            if day:
                break
            day = _date(_text(node), season, reference)
            if day:
                break
        if not day:
            continue
        kickoff, confidence = _kickoff(row, day)
        score, half = _scores(row)
        text = " ".join([_text(row), *(str(n.get("title") or "") for n in row.find_all(["td", "a", "span"]))])
        status = _status(text)
        if _NON_REG.search(text):
            status = "unknown"
            score = None
        elif status is None and score is not None:
            if day < reference and half is not None:
                status = "finished"  # historical Res. + HT is positive regulation evidence
            elif day < reference:
                status = "unknown"  # score without HT is not positive regulation evidence
            elif day == reference:
                status = "unknown"  # a visible score alone can be in progress; ESPN verifies today
            else:
                status = "unknown"
                score = None
        elif status is None:
            status = "scheduled" if day >= reference else "unknown"
        if status in {"postponed", "cancelled", "abandoned"}:
            score = half = None
        found[source_id] = Fixture(league.key, source_id, *names, day, kickoff, status, score, half, href, confidence)
    if not found:
        has_match_list = soup.find(string=re.compile(r"\bMatch List\b", re.IGNORECASE))
        has_league_links = any(_MATCH_PATH.search(urlparse(str(anchor.get("href") or "")).path) and _canonical_path(urlparse(str(anchor.get("href") or "")).path).startswith(league.path + "/") for anchor in soup.find_all("a", href=True))
        if has_match_list and not has_league_links:
            return []
        raise SourceError(f"SoccerStats returned no parseable {league.name} match-list rows; layout/league mismatch")
    return sorted(found.values(), key=lambda fixture: (fixture.day, fixture.kickoff or datetime.max.replace(tzinfo=UTC), fixture.fixture_id))


def espn_url(day: date, sport: str = "soccer") -> str:
    if sport == "soccer":
        return f"{ESPN_BASE}/all/scoreboard?dates={day:%Y%m%d}&limit=1000"
    config = SPORTS.get(sport)
    if config is None:
        raise ValueError(f"unsupported ESPN sport: {sport}")
    return f"{ESPN_API_ROOT}/{config.path}/scoreboard?dates={day:%Y%m%d}&limit=1000"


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


def parse_espn(payload: dict, day: date, source_url: str, sport: str = "soccer") -> list[Final]:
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
        if sport != "soccer":
            season = event.get("season") or {}
            if isinstance(season, dict):
                season_type = season.get("type")
                if isinstance(season_type, dict):
                    season_type = season_type.get("type", season_type.get("id"))
                if season_type is not None and str(season_type).lower() not in {"2", "3", "regular", "regular-season", "postseason", "post-season", "playoffs"}:
                    continue
            uid = str(competition.get("uid") or event.get("uid") or "")
            sport_marker = re.search(r"(?:^|~)s:(\d+)", uid)
            if sport_marker and sport_marker.group(1) != SPORTS[sport].espn_id:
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
        def final(status: str, score: tuple[int, int] | None = None, *, home_name: str = home_name, away_name: str = away_name, kickoff: datetime | None = kickoff, day: date = day, source_url: str = source_url, event_id: str = event_id, detail: str = detail, league_id: str = league_id, league_name: str = league_name, home_aliases: tuple[str, ...] = home_aliases, away_aliases: tuple[str, ...] = away_aliases, neutral_site: bool = competition.get("neutralSite") is True) -> Final:
            return Final(home_name, away_name, kickoff.astimezone(SAST).date() if kickoff else day, status, score, source_url, event_id, detail, league_id, league_name, kickoff, home_aliases, away_aliases, neutral_site)
        if "postpon" in name or "postpon" in detail.lower():
            finals.append(final("postponed"))
            continue
        if any(token in name or token in detail.lower() for token in ("cancel", "abandon", "forfeit")):
            finals.append(final("void"))
            continue
        if sport == "soccer" and _NON_REG.search(name + " " + detail.replace("_", " ")):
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
            if sport == "nba" and home_score == away_score:
                finals.append(final("unknown"))
                continue
            finals.append(final("finished", (home_score, away_score)))
        elif state == "in":
            finals.append(final("live"))
        elif state == "pre":
            finals.append(final("scheduled"))
    return finals
