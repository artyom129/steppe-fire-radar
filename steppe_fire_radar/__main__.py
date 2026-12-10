"""Command line: serve the map, or print a snapshot.

python -m steppe_fire_radar serve [--host 127.0.0.1] [--port 8000]
python -m steppe_fire_radar snapshot [--demo]
"""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__, service
from .places import Atlas


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="steppe_fire_radar", description="Steppe fire radar for Kazakhstan")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    serve = sub.add_parser("serve", help="run the web map")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    snap = sub.add_parser("snapshot", help="print the current analysis as JSON")
    snap.add_argument("--demo", action="store_true", help="use the built-in synthetic scenario")
    args = parser.parse_args(argv)

    if args.cmd == "serve":
        import uvicorn

        from .web import create_app

        uvicorn.run(create_app(), host=args.host, port=args.port)
        return 0

    atlas = Atlas()
    if args.demo:
        result = service.demo_snapshot(atlas)
    else:
        with service.http_client() as client:
            result = service.live_snapshot(atlas, client)
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
