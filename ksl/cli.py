"""KSL command line tool.

    ksl scan https://example.com/page
    ksl scan https://example.com/page --json
    ksl serve            # web interface at http://127.0.0.1:8137
"""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .scanner import format_report, scan, to_json


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="ksl", description="KSL - Knowledge Source Layer")
    p.add_argument("--version", action="version", version=f"ksl {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("scan", help="score how fresh and maintained a web page is")
    s.add_argument("url")
    s.add_argument("--json", action="store_true", help="machine-readable output")
    s.add_argument("--max-links", type=int, default=25, help="how many links to check (default 25)")

    w = sub.add_parser("serve", help="open the KSL web interface on this computer")
    w.add_argument("--port", type=int, default=8137)
    w.add_argument("--max-links", type=int, default=25)

    args = p.parse_args(argv)
    if args.cmd == "serve":
        from .web import serve
        serve(port=args.port, max_links=args.max_links)
        return 0
    if args.cmd == "scan":
        url = args.url if "://" in args.url else "https://" + args.url
        res = scan(url, max_links=args.max_links)
        print(to_json(res) if args.json else format_report(res))
        return 2 if res.error else 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
