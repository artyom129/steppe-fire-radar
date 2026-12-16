"""Bundle a land cover grid of Kazakhstan from ESA WorldCover 2021 (10 m, CC BY 4.0).

WorldCover tiles are cloud-optimised GeoTIFFs on a public S3 bucket (no key). The script
reads each 3x3 degree tile at its 1/16 overview (1/750 degree, ~150 x 100 m) and folds
3 x 3 of those samples into one grid cell of 1/250 degree (~440 x 290 m at 50 N). A cell
stores its main burnable cover and how many of its 9 samples cannot burn (water, built-up,
snow), packed into one byte (a cell mostly water or town takes that cover): cover * 10 + non-burnable count.

Needs rasterio (only for this script):  pip install rasterio==1.5.2
Run:  python tools/build_landcover.py
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import rasterio
from rasterio import features
from rasterio.errors import RasterioIOError
from rasterio.transform import from_origin

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "landcover.npz"
URL = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{tile}_Map.tif"
PER_DEG = 250
SOUTH, NORTH, WEST, EAST = 40, 56, 46, 88
SAMPLES = 3  # overview pixels per cell side
TILE_PX = 3 * PER_DEG * SAMPLES  # 2250: a 3-degree tile read at 1/750 degree
BORDER_MARGIN_DEG = 0.25

# WorldCover code -> our cover code (see steppe_fire_radar/landcover.py)
LUT = np.zeros(256, dtype=np.uint8)
for wc, ours in {10: 1, 20: 2, 30: 3, 40: 4, 50: 5, 60: 6, 70: 7, 80: 8, 90: 9, 95: 1, 100: 10}.items():
    LUT[wc] = ours
BURNABLE = [1, 2, 3, 4, 6, 9, 10]
NON_BURNABLE = [5, 7, 8]


def tile_name(lat: int, lon: int) -> str:
    return f"{'N' if lat >= 0 else 'S'}{abs(lat):02d}{'E' if lon >= 0 else 'W'}{abs(lon):03d}"


def read_tile(lat: int, lon: int) -> np.ndarray | None:
    for attempt in range(4):
        try:
            with rasterio.open(URL.format(tile=tile_name(lat, lon))) as src:
                return src.read(1, out_shape=(TILE_PX, TILE_PX))
        except RasterioIOError as exc:
            if "404" in str(exc) or "does not exist" in str(exc) or "No such file" in str(exc):
                return None  # no tile: open water or outside the product
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"tile {tile_name(lat, lon)} failed")


def fold(px: np.ndarray) -> np.ndarray:
    """2250 x 2250 WorldCover samples -> 750 x 750 packed cells."""
    ours = LUT[px]
    n = TILE_PX // SAMPLES
    blocks = ours.reshape(n, SAMPLES, n, SAMPLES).transpose(0, 2, 1, 3).reshape(n, n, SAMPLES * SAMPLES)
    counts = np.stack([(blocks == c).sum(axis=2) for c in range(11)], axis=2)
    burn = counts[:, :, BURNABLE]
    stop = counts[:, :, NON_BURNABLE]
    main = np.where(
        stop.sum(axis=2) * 2 < SAMPLES * SAMPLES,  # mostly burnable: its main burnable cover
        np.asarray(BURNABLE, dtype=np.uint8)[burn.argmax(axis=2)],
        np.asarray(NON_BURNABLE, dtype=np.uint8)[stop.argmax(axis=2)],
    )
    main[counts[:, :, 1:].sum(axis=2) == 0] = 0  # no data at all
    return (main * 10 + stop.sum(axis=2)).astype(np.uint8)


def main() -> None:
    rows, cols = (NORTH - SOUTH) * PER_DEG, (EAST - WEST) * PER_DEG
    grid = np.zeros((rows, cols), dtype=np.uint8)
    lat0 = SOUTH // 3 * 3
    lon0 = WEST // 3 * 3
    for tlat in range(lat0, NORTH, 3):
        for tlon in range(lon0, EAST, 3):
            t = time.time()
            px = read_tile(tlat, tlon)
            if px is None:
                print(tile_name(tlat, tlon), "missing")
                continue
            cells = fold(px)
            # tile rows run north to south; our grid rows run north to south from NORTH
            r0 = (NORTH - (tlat + 3)) * PER_DEG
            c0 = (tlon - WEST) * PER_DEG
            n = cells.shape[0]
            rs, re = max(r0, 0), min(r0 + n, rows)
            cs, ce = max(c0, 0), min(c0 + n, cols)
            if rs < re and cs < ce:
                grid[rs:re, cs:ce] = cells[rs - r0 : re - r0, cs - c0 : ce - c0]
            print(tile_name(tlat, tlon), f"{time.time() - t:.1f}s")
    border = json.loads((ROOT / "data" / "kz_border.geojson").read_text(encoding="utf-8"))
    geoms = [f["geometry"] for f in border["features"]] if "features" in border else [border.get("geometry", border)]
    from shapely.geometry import mapping, shape

    area = shape(geoms[0])
    for g in geoms[1:]:
        area = area.union(shape(g))
    inside = features.rasterize(
        [mapping(area.buffer(BORDER_MARGIN_DEG))],
        out_shape=(rows, cols),
        transform=from_origin(WEST, NORTH, 1 / PER_DEG, 1 / PER_DEG),
        fill=0,
        default_value=1,
        dtype=np.uint8,
    )
    grid[inside == 0] = 0
    meta = {
        "source": "ESA WorldCover 10 m 2021 v200 (CC BY 4.0), 1/16 overview folded to 1/250 degree",
        "per_deg": PER_DEG,
        "north": NORTH,
        "west": WEST,
    }
    np.savez_compressed(OUT, codes=grid, meta=json.dumps(meta))
    print("saved", OUT, OUT.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
