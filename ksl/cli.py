"""KSL command line tool.

    ksl scan https://example.com/page
    ksl scan https://example.com/page --json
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

    args = p.parse_args(argv)
    if args.cmd == "scan":
        url = args.url if "://" in args.url else "https://" + args.url
        res = scan(url, max_links=args.max_links)
        print(to_json(res) if args.json else format_report(res))
        return 2 if res.error else 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
