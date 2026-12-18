"""Bundle a grid of narrow fire breaks of Kazakhstan: roads, railways, rivers and canals from OpenStreetMap (ODbL).

These lines are far narrower than a land cover cell (~300 m), so WorldCover does not see them.
Each cell of the same 1/250 degree grid as data/landcover.npz stores the width in metres of the
widest bare strip that crosses it (0 = none). Widths are typical values per OSM class; a river
or canal with a `width` tag uses it. Widths are capped at 15 m, the widest break in the field
experiments the breach model comes from (Wilson 1988).

Only lines inside Kazakhstan are taken (OSM relation 214665). Overpass is asked tile by tile
(4 x 4 degrees, only tiles touching the border), two at a time
across public Overpass servers; raw answers are cached so a failed run resumes.

Needs rasterio (only for this script):  pip install rasterio==1.5.2
Run:  python tools/build_breaks.py [cache_dir]
"""

from __future__ import annotations

import gzip
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx2 as httpx
import numpy as np
from rasterio import features
from rasterio.transform import from_origin
from shapely.geometry import LineString, box, mapping, shape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "breaks.npz"
OVERPASS = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
)
UA = {"User-Agent": "steppe-fire-radar data build"}
PER_DEG = 250
SOUTH, NORTH, WEST, EAST = 40, 56, 46, 88
TILE = 4
MAX_WIDTH_M = 15
BORDER_MARGIN_DEG = 0.25

# bare strip a fire has to cross, metres: carriageway plus graded shoulders, or rail ballast bed
ROAD_WIDTH = {"motorway": 15, "trunk": 15, "primary": 12, "secondary": 9, "tertiary": 7}
RAIL_WIDTH = 8
WATER_WIDTH = {"river": 15, "canal": 10}

QUERY = (
    "[out:json][timeout:900];area(id:3600214665)->.kz;("
    'way["highway"~"^(motorway|trunk|primary|secondary|tertiary)(_link)?$"](area.kz)({s},{w},{n},{e});'
    'way["railway"="rail"](area.kz)({s},{w},{n},{e});'
    'way["waterway"~"^(river|canal)$"](area.kz)({s},{w},{n},{e});'
    ");out tags geom qt;"
)


def width_of(tags: dict) -> int:
    if "highway" in tags:
        return ROAD_WIDTH.get(tags["highway"].removesuffix("_link"), 0)
    if tags.get("railway") == "rail":
        return RAIL_WIDTH
    kind = tags.get("waterway")
    if kind in WATER_WIDTH:
        m = re.match(r"^\s*(\d+(?:\.\d+)?)\s*(m)?\s*$", tags.get("width", ""))
        return min(MAX_WIDTH_M, max(1, round(float(m.group(1))))) if m else WATER_WIDTH[kind]
    return 0


def fetch_box(client: httpx.Client, s: float, w: float, size: float) -> list[dict]:
    """Ways in one box; a box the servers keep refusing is split into four."""
    query = QUERY.format(s=s, w=w, n=s + size, e=w + size)
    tries = 3 if size > 1 else 9
    for attempt in range(tries):
        server = OVERPASS[attempt % len(OVERPASS)]
        try:
            r = client.post(server, data={"data": query})
            if r.status_code == 200:
                return r.json()["elements"]
            print(f"  {s},{w} ({size} deg): HTTP {r.status_code} from {server}, retry", flush=True)
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            print(f"  {s},{w} ({size} deg): {exc!r} from {server}, retry", flush=True)
        time.sleep(20 * (attempt + 1))
    if size <= 1:
        raise RuntimeError(f"box {s},{w} failed")
    half = size / 2
    out: list[dict] = []
    for ds in (0, half):
        for dw in (0, half):
            out += fetch_box(client, s + ds, w + dw, half)
    return out


def fetch_tile(client: httpx.Client, s: int, w: int, cache: Path) -> dict:
    path = cache / f"osm_{s}_{w}.json.gz"
    if path.exists():
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            return json.load(fh)
    data = {"elements": fetch_box(client, s, w, TILE)}  # a way split across boxes comes twice: harmless here
    tmp = path.with_suffix(".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8") as fh:
        json.dump(data, fh)
    tmp.replace(path)  # a run killed mid-write leaves no broken cache file
    return data


def main() -> None:
    cache = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "tools" / ".osm-cache"
    cache.mkdir(parents=True, exist_ok=True)
    rows, cols = (NORTH - SOUTH) * PER_DEG, (EAST - WEST) * PER_DEG
    transform = from_origin(WEST, NORTH, 1 / PER_DEG, 1 / PER_DEG)
    grid = np.zeros((rows, cols), dtype=np.uint8)
    counts: dict[int, int] = {}
    border = json.loads((ROOT / "data" / "kz_border.geojson").read_text(encoding="utf-8"))
    area = shape(border.get("geometry", border)).buffer(BORDER_MARGIN_DEG)
    tiles = [
        (s, w)
        for s in range(SOUTH, NORTH, TILE)
        for w in range(WEST, EAST, TILE)
        if area.intersects(box(w, s, w + TILE, s + TILE))
    ]
    print(len(tiles), "tiles", flush=True)
    with httpx.Client(headers=UA, timeout=1000) as client, ThreadPoolExecutor(2) as pool:
        jobs = [pool.submit(fetch_tile, client, s, w, cache) for s, w in tiles]
        for (s, w), job in zip(tiles, jobs, strict=True):
            t = time.time()
            data = job.result()
            by_width: dict[int, list] = {}
            for el in data.get("elements", []):
                width = width_of(el.get("tags", {}))
                pts = [(p["lon"], p["lat"]) for p in el.get("geometry") or [] if p]
                if width and len(pts) >= 2:
                    by_width.setdefault(width, []).append(mapping(LineString(pts)))
            for width, shapes in by_width.items():
                burned = features.rasterize(
                    shapes, out_shape=(rows, cols), transform=transform, all_touched=True, dtype=np.uint8
                )
                grid = np.where(burned > 0, np.maximum(grid, width), grid).astype(np.uint8)
                counts[width] = counts.get(width, 0) + len(shapes)
            print(f"tile {s},{w}: {sum(len(v) for v in by_width.values())} ways, {time.time() - t:.0f}s", flush=True)
    inside = features.rasterize([mapping(area)], out_shape=(rows, cols), transform=transform, dtype=np.uint8)
    grid[inside == 0] = 0
    meta = {
        "source": "OpenStreetMap contributors (ODbL), roads, railways, rivers and canals; width in metres per cell",
        "per_deg": PER_DEG,
        "north": NORTH,
        "west": WEST,
        "built": time.strftime("%Y-%m-%d"),
    }
    np.savez_compressed(OUT, width=grid, meta=json.dumps(meta))
    print("ways by width:", dict(sorted(counts.items())))
    print("cells with a break:", int((grid > 0).sum()), "saved", OUT, OUT.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
