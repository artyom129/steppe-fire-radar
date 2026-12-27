"""What the browser needs to work with no signal: the ground grid, the villages, the app manifest."""

from __future__ import annotations

import gzip
import hashlib
import json
from functools import lru_cache
from pathlib import Path

from . import landcover
from .places import Atlas

STATIC = Path(__file__).resolve().parent / "static"
ROADS = Path(__file__).resolve().parents[1] / "data" / "roads.bin.gz"
KEPT = {".html", ".css", ".js", ".mjs", ".svg", ".png", ".woff2"}

MANIFEST = {
    "id": "/",
    "name": "Steppe Fire Radar",
    "short_name": "Fire Radar",
    "description": "Steppe fires in Kazakhstan, where they go next and which villages are in the way.",
    "start_url": "/",
    "scope": "/",
    "display": "standalone",
    "background_color": "#0d110e",
    "theme_color": "#0d110e",
    "icons": [
        {"src": "/static/icon-192.png", "sizes": "192x192", "type": "image/png"},
        {"src": "/static/icon-512.png", "sizes": "512x512", "type": "image/png"},
        {"src": "/static/icon-maskable.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
    ],
    "shortcuts": [{"name": "What if it burns here?", "url": "/?source=whatif"}],
}


@lru_cache(maxsize=1)
def ground() -> tuple[bytes, dict[str, str]] | None:
    """Land cover and fire breaks of the whole country, one byte per cell each, gzipped together."""
    grid = landcover.default()
    if grid is None or grid.breaks is None:
        return None
    rows, cols = grid.codes.shape
    headers = {"rows": rows, "cols": cols, "north": grid.north, "west": grid.west, "per-deg": grid.per_deg}
    body = gzip.compress(grid.codes.tobytes() + grid.breaks.tobytes(), 6, mtime=0)
    return body, {f"X-Grid-{k}": str(v) for k, v in headers.items()}


@lru_cache(maxsize=1)
def roads() -> bytes | None:
    """The road network as tools/build_roads.py packed it, gzipped; static/escape.js reads it."""
    return ROADS.read_bytes() if ROADS.exists() else None


def places(atlas: Atlas) -> dict:
    fields = ("id", "name", "name_kk", "name_ru", "lat", "lon", "population")
    return {"fields": fields, "places": [[getattr(s, f) for f in fields] for s in atlas.settlements]}


@lru_cache(maxsize=1)
def service_worker() -> str:
    """sw.js with the list of files to keep and a build id that changes when any of them does."""
    files = sorted(p for p in STATIC.rglob("*") if p.suffix in KEPT and p.name != "sw.js")
    digest = hashlib.sha256()
    for p in files:
        digest.update(p.relative_to(STATIC).as_posix().encode() + p.read_bytes())
    urls = ["/", "/manifest.webmanifest"]
    urls += [f"/static/{p.relative_to(STATIC).as_posix()}" for p in files if p.name != "index.html"]
    text = (STATIC / "sw.js").read_text(encoding="utf-8")
    return text.replace("__BUILD__", digest.hexdigest()[:12]).replace("__FILES__", json.dumps(urls))
