"""Tests run against a local web server, so they need no internet."""

import functools
import http.server
import threading
from datetime import date

import pytest

from ksl import scanner

TODAY = date(2026, 12, 16)

FRESH = """<html><head><title>How to brew tea</title>
<meta property="article:modified_time" content="2026-11-01T10:00:00Z"></head>
<body><p>{text}</p><a href="/about.html">About</a> <a href="/ok.html">ok</a>
<footer>&copy; 2020-2026 Tea Site</footer></body></html>"""

STALE = """<html><head><title>Best laptops 2019</title>
<meta property="article:modified_time" content="2019-03-01"></head>
<body><p>{text}</p>
<a href="/gone1.html">a</a> <a href="/gone2.html">b</a> <a href="/ok.html">c</a>
<a href="https://amzn.to/abc">buy</a> <a href="/x?tag=aff">buy</a>
<script src="https://pagead2.googlesyndication.com/ads.js"></script>
<footer>&copy; 2019 Laptop Deals</footer></body></html>"""

WORDS = " ".join(["word"] * 300)


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    root = tmp_path_factory.mktemp("site")
    (root / "fresh.html").write_text(FRESH.format(text=WORDS))
    (root / "stale.html").write_text(STALE.format(text=WORDS))
    (root / "about.html").write_text("<p>about</p>")
    (root / "ok.html").write_text("<p>ok</p>")
    (root / "robots.txt").write_text("User-agent: *\nDisallow: /private/\n")
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(root))
    handler.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def test_fresh_page_scores_high(site):
    r = scanner.scan(f"{site}/fresh.html", today=TODAY)
    assert r.level == "fresh", r.signals
    assert r.facts["last_modified"] == "2026-11-01"
    assert r.facts["broken_links"] == []


def test_stale_page_scores_low(site):
    r = scanner.scan(f"{site}/stale.html", max_links=3, today=TODAY)  # stay offline
    names = {s.name for s in r.signals}
    assert r.level == "stale", r.signals
    assert {"last_modified", "title_year", "broken_links", "copyright_year"} <= names
    assert len(r.facts["broken_links"]) >= 2


def test_robots_txt_is_respected(site):
    r = scanner.scan(f"{site}/private/page.html", today=TODAY)
    assert "robots.txt" in r.error


def test_missing_page(site):
    r = scanner.scan(f"{site}/nope.html", today=TODAY)
    assert r.http_status == 404 and r.score == 0


def test_international_domain_names():
    assert scanner.ascii_url("https://mustafayılmaz.com/hakkımda?q=ü") == \
        "https://xn--mustafaylmaz-84b.com/hakk%C4%B1mda?q=%C3%BC"
    assert scanner.ascii_url("http://127.0.0.1:8000/a b") == "http://127.0.0.1:8000/a%20b"
