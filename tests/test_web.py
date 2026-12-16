"""The web interface: page loads, API scans, bad input is rejected."""

import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from ksl import web
from tests.test_scanner import site  # noqa: F401  (local test website fixture)


@pytest.fixture(scope="module")
def app():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), web.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def get(url):
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def test_index_page(app):
    code, body = get(app + "/")
    assert code == 200 and b"Is this source still alive?" in body


def test_api_scan(app, site):
    from urllib.parse import quote
    code, body = get(f"{app}/api/scan?url={quote(site + '/fresh.html')}")
    data = json.loads(body)
    assert code == 200 and data["level"] == "fresh" and data["signals"]


def test_api_rejects_empty_and_bad_scheme(app):
    assert get(app + "/api/scan?url=")[0] == 400
    assert get(app + "/api/scan?url=file:///etc/passwd")[0] == 400
