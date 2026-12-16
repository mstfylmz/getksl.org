"""`ksl serve`: a local web interface for the KSL scanner.

Runs on your own computer (127.0.0.1 only) so it can fetch any page,
something a browser page alone cannot do because of CORS.
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from urllib.parse import parse_qs, urlparse

from .scanner import scan


def _index_html() -> bytes:
    return resources.files("ksl").joinpath("static/index.html").read_bytes()


def _normalize(url: str) -> str:
    url = url.strip()
    return url if "://" in url else "https://" + url


class Handler(BaseHTTPRequestHandler):
    server_version = "KSL"
    max_links = 25

    def log_message(self, fmt, *args):  # keep the terminal quiet
        pass

    def _send(self, code: int, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, data: dict):
        self._send(code, json.dumps(data, ensure_ascii=False).encode("utf-8"),
                   "application/json; charset=utf-8")

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            self._send(200, _index_html(), "text/html; charset=utf-8")
        elif parsed.path == "/api/scan":
            url = (parse_qs(parsed.query).get("url") or [""])[0]
            if not url.strip():
                return self._json(400, {"error": "Add a web page address to check."})
            url = _normalize(url)
            if urlparse(url).scheme not in ("http", "https"):
                return self._json(400, {"error": "Only http and https addresses can be checked."})
            res = scan(url, max_links=self.max_links)
            self._json(200, res.to_dict())
        elif parsed.path == "/api/health":
            self._json(200, {"ok": True})
        else:
            self._json(404, {"error": "Not found"})


def serve(host: str = "127.0.0.1", port: int = 8137, max_links: int = 25):
    Handler.max_links = max_links
    httpd = ThreadingHTTPServer((host, port), Handler)
    print(f"KSL is running at http://{host}:{port}  (Ctrl+C to stop)")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nKSL stopped.")
    finally:
        httpd.server_close()
