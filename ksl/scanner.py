"""KSL scanner: check how fresh and maintained a web page is.

Fetches one page (respecting robots.txt), measures simple, explainable
signals, and returns a 0-100 score with the reasons behind it.

Only measurements are kept. Page text is processed in memory and discarded.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
import urllib.robotparser
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from urllib.parse import quote, urljoin, urlparse

from . import __version__

USER_AGENT = f"KSLBot/{__version__} (+https://github.com/mstfylmz/getksl.org)"
TIMEOUT = 10

AD_DOMAINS = (
    "doubleclick.net", "googlesyndication.com", "googleadservices.com",
    "adnxs.com", "taboola.com", "outbrain.com", "criteo.com",
    "amazon-adsystem.com", "adsrvr.org", "pubmatic.com", "rubiconproject.com",
)
AFFILIATE_PATTERNS = (
    re.compile(r"amzn\.to/"),
    re.compile(r"[?&](tag|ref|aff|affiliate|aff_id)="),
    re.compile(r"/(go|recommends|out)/"),
)
CONTACT_WORDS = ("contact", "about", "iletisim", "hakkimizda", "hakkinda", "impressum")
YEAR_RE = re.compile(r"\b(19[9]\d|20[0-4]\d)\b")
COPYRIGHT_RE = re.compile(
    r"(?:©|&copy;|\(c\)|copyright)\s*(?:\d{4}\s*[-–]\s*)?(\d{4})", re.I
)


# ---------------------------------------------------------------- parsing

class _PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []
        self.srcs: list[str] = []
        self.meta: dict[str, str] = {}
        self.times: list[str] = []
        self.jsonld: list[str] = []
        self.title = ""
        self._text: list[str] = []
        self._skip = 0
        self._in_title = False
        self._in_jsonld = False

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag in ("script", "style", "noscript"):
            self._skip += 1
            if tag == "script" and a.get("type", "").lower() == "application/ld+json":
                self._in_jsonld = True
            if a.get("src"):
                self.srcs.append(a["src"])
        elif tag == "a" and a.get("href"):
            self.links.append(a["href"])
        elif tag in ("iframe", "img") and a.get("src"):
            self.srcs.append(a["src"])
        elif tag == "meta":
            key = (a.get("property") or a.get("name") or a.get("itemprop") or "").lower()
            if key and a.get("content"):
                self.meta[key] = a["content"]
        elif tag == "time" and a.get("datetime"):
            self.times.append(a["datetime"])
        elif tag == "title":
            self._in_title = True

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self._skip:
            self._skip -= 1
            self._in_jsonld = False
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_jsonld:
            self.jsonld.append(data)
        elif self._in_title:
            self.title += data
        elif not self._skip:
            self._text.append(data)

    @property
    def text(self) -> str:
        return re.sub(r"\s+", " ", " ".join(self._text)).strip()


# ---------------------------------------------------------------- network

def ascii_url(url: str) -> str:
    """Convert international domain names (e.g. mustafayılmaz.com) to punycode
    and percent-encode non-ASCII paths, so urllib can request them."""
    p = urlparse(url)
    host = p.hostname or ""
    try:
        host_ascii = host.encode("idna").decode("ascii")
    except UnicodeError:
        host_ascii = host
    netloc = host_ascii + (f":{p.port}" if p.port else "")
    path = quote(p.path, safe="/%:@!$&'()*+,;=-._~")
    query = quote(p.query, safe="=&%+/:,;-._~")
    return p._replace(netloc=netloc, path=path, query=query).geturl()


def _request(url: str, method: str = "GET"):
    url = ascii_url(url)
    req = urllib.request.Request(url, method=method, headers={"User-Agent": USER_AGENT})
    return urllib.request.urlopen(req, timeout=TIMEOUT)


def robots_allowed(url: str) -> bool:
    p = urlparse(ascii_url(url))
    rp = urllib.robotparser.RobotFileParser()
    try:
        with _request(f"{p.scheme}://{p.netloc}/robots.txt") as r:
            rp.parse(r.read().decode("utf-8", "replace").splitlines())
    except urllib.error.HTTPError as e:
        return e.code not in (401, 403)  # missing robots.txt means allowed
    except (urllib.error.URLError, OSError):
        return True
    return rp.can_fetch(USER_AGENT, ascii_url(url))


def link_ok(url: str) -> bool:
    for method in ("HEAD", "GET"):
        try:
            with _request(url, method) as r:
                return r.status < 400
        except urllib.error.HTTPError as e:
            if method == "HEAD" and e.code in (403, 405, 501):
                continue  # some servers reject HEAD; retry with GET
            return e.code < 400 or e.code == 429
        except (urllib.error.URLError, OSError, ValueError):
            return False
    return False


# ---------------------------------------------------------------- result

@dataclass
class Signal:
    name: str
    points: int
    detail: str


@dataclass
class ScanResult:
    url: str
    scanned_at: str
    score: int = 0
    level: str = ""
    http_status: int | None = None
    signals: list[Signal] = field(default_factory=list)
    facts: dict = field(default_factory=dict)
    error: str = ""

    def add(self, name: str, points: int, detail: str):
        self.signals.append(Signal(name, points, detail))

    def to_dict(self) -> dict:
        return asdict(self)


def _level(score: int) -> str:
    if score >= 75:
        return "fresh"
    if score >= 50:
        return "aging"
    return "stale"


def _parse_date(value: str) -> date | None:
    value = value.strip()
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
    except ValueError:
        pass
    try:
        return parsedate_to_datetime(value).date()
    except (TypeError, ValueError):
        pass
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", value)
    if m:
        try:
            return date(int(m[1]), int(m[2]), int(m[3]))
        except ValueError:
            return None
    return None


def _modified_date(parser: _PageParser, headers) -> tuple[date | None, str]:
    for key in ("article:modified_time", "og:updated_time", "datemodified",
                "last-modified", "dcterms.modified"):
        if key in parser.meta and (d := _parse_date(parser.meta[key])):
            return d, f"meta {key}"
    for block in parser.jsonld:
        m = re.search(r'"dateModified"\s*:\s*"([^"]+)"', block)
        if m and (d := _parse_date(m[1])):
            return d, "JSON-LD dateModified"
    if parser.times:
        dates = [d for t in parser.times if (d := _parse_date(t))]
        if dates:
            return max(dates), "<time> element"
    if headers.get("Last-Modified") and (d := _parse_date(headers["Last-Modified"])):
        return d, "HTTP Last-Modified"
    return None, ""


# ---------------------------------------------------------------- scan

def scan(url: str, max_links: int = 25, today: date | None = None) -> ScanResult:
    today = today or date.today()
    res = ScanResult(url=url, scanned_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))

    if not robots_allowed(url):
        res.error = "robots.txt disallows KSLBot for this URL; not scanned"
        return res

    try:
        with _request(url) as r:
            res.http_status = r.status
            headers = r.headers
            final_url = r.geturl()
            body = r.read(5_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace")
    except urllib.error.HTTPError as e:
        res.http_status = e.code
        res.add("http_status", -100, f"page returns HTTP {e.code}")
        res.score, res.level = 0, "stale"
        return res
    except (urllib.error.URLError, OSError, ValueError) as e:
        res.error = f"could not fetch page: {e}"
        return res

    p = _PageParser()
    p.feed(body)
    text = p.text
    words = len(text.split())
    score = 100

    # 1. HTTPS
    if urlparse(final_url).scheme != "https":
        score -= 10
        res.add("https", -10, "page is not served over HTTPS")

    # 2. Last modified date
    mod, source = _modified_date(p, headers)
    if mod:
        age = (today - mod).days / 365.25
        res.facts["last_modified"] = mod.isoformat()
        res.facts["last_modified_source"] = source
        if age > 5:
            pts = -25
        elif age > 3:
            pts = -15
        elif age > 1.5:
            pts = -5
        else:
            pts = 5
        score += pts
        res.add("last_modified", pts, f"last updated {mod.isoformat()} ({age:.1f} years ago, from {source})")
    else:
        score -= 5
        res.add("last_modified", -5, "no modification date published")

    # 3. Outdated year in title (e.g. "Best laptops 2019")
    title_years = [int(y) for y in YEAR_RE.findall(p.title)]
    res.facts["title"] = p.title.strip()[:200]
    if title_years and max(title_years) < today.year - 1:
        score -= 20
        res.add("title_year", -20, f"title targets an old year ({max(title_years)})")

    # 4. Copyright footer
    cr = [int(y) for y in COPYRIGHT_RE.findall(body)]
    if cr:
        last = max(cr)
        res.facts["copyright_year"] = last
        if today.year - last >= 3:
            score -= 10
            res.add("copyright_year", -10, f"footer copyright ends in {last}")

    # 5. Years mentioned in text
    years = [int(y) for y in YEAR_RE.findall(text) if int(y) <= today.year]
    if years:
        res.facts["newest_year_in_text"] = max(years)
        if today.year - max(years) >= 4 and not mod:
            score -= 10
            res.add("text_years", -10, f"newest year mentioned in text is {max(years)}")

    # 6. Broken links (sample)
    seen, check = set(), []
    for href in p.links:
        full = urljoin(final_url, href.split("#")[0])
        if urlparse(full).scheme in ("http", "https") and full not in seen and full != final_url:
            seen.add(full)
            check.append(full)
    check = check[:max_links]
    if check:
        with ThreadPoolExecutor(max_workers=5) as ex:
            ok = list(ex.map(link_ok, check))
        broken = [u for u, good in zip(check, ok) if not good]
        ratio = len(broken) / len(check)
        res.facts["links_checked"] = len(check)
        res.facts["broken_links"] = broken
        pts = -25 if ratio >= 0.3 else -15 if ratio >= 0.15 else -5 if broken else 0
        if pts:
            score += pts
            res.add("broken_links", pts, f"{len(broken)} of {len(check)} checked links are broken ({ratio:.0%})")

    # 7. Ads and affiliate links
    ad_hits = sum(1 for s in p.srcs if any(d in s for d in AD_DOMAINS))
    aff_hits = sum(1 for h in p.links if any(rx.search(h) for rx in AFFILIATE_PATTERNS))
    res.facts["ad_resources"] = ad_hits
    res.facts["affiliate_links"] = aff_hits
    per_1000 = (ad_hits + aff_hits) / max(words, 1) * 1000
    if per_1000 > 15:
        score -= 15
        res.add("ads", -15, f"heavy ads/affiliate links ({ad_hits} ad resources, {aff_hits} affiliate links)")
    elif per_1000 > 5:
        score -= 5
        res.add("ads", -5, f"noticeable ads/affiliate links ({ad_hits + aff_hits})")

    # 8. Thin content
    res.facts["word_count"] = words
    if words < 150:
        score -= 10
        res.add("thin_content", -10, f"very little text ({words} words)")

    # 9. Contact / about page
    has_contact = any(w in h.lower() for h in p.links for w in CONTACT_WORDS) or "mailto:" in body
    if has_contact:
        score += 5
        res.add("contact", 5, "has a contact or about page")
    else:
        score -= 5
        res.add("contact", -5, "no contact or about page found")

    # Info only: generator (CMS)
    if "generator" in p.meta:
        res.facts["generator"] = p.meta["generator"][:100]

    res.score = max(0, min(100, score))
    res.level = _level(res.score)
    return res


def format_report(res: ScanResult) -> str:
    lines = [f"KSL scan: {res.url}"]
    if res.error:
        lines.append(f"  ! {res.error}")
        return "\n".join(lines)
    lines.append(f"  Score: {res.score}/100  ({res.level.upper()})")
    for s in sorted(res.signals, key=lambda s: s.points):
        sign = "+" if s.points > 0 else ""
        lines.append(f"  {sign}{s.points:>4}  {s.detail}")
    broken = res.facts.get("broken_links") or []
    for u in broken[:10]:
        lines.append(f"         broken: {u}")
    lines.append("  Automated measurement, not a judgement of the site's owners.")
    return "\n".join(lines)


def to_json(res: ScanResult) -> str:
    return json.dumps(res.to_dict(), indent=2, ensure_ascii=False)
