"""Satellite greenness for the 2023 replay area, from MODIS Terra MOD13Q1 (250 m, 16-day NDVI).

Uses the ORNL DAAC MODIS web service (no key). Per pixel it keeps the snow-free season
minimum and maximum NDVI over 2018-2022 and the 2023 composites with the date each one was
published, so the replay can use only images that existed at the time.

Run:  python tools/build_greenness.py
"""

from __future__ import annotations

import gzip
import json
import time
from pathlib import Path

import httpx2 as httpx
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "replay" / "abay-2023" / "greenness.json.gz"
URL = "https://modis.ornl.gov/rst/api/v1/MOD13Q1/subset"
CENTER = (50.55, 80.85)  # the main fire, Semey Ormany
KM_NS, KM_EW = 40, 50
YEARS = range(2018, 2023)
SEASON = (97, 289)  # day of year, early April to mid October: snow-free
BLOCK = 4  # aggregate 4x4 pixels, about 1 km


def modis_dates(first: int, last: int) -> list[int]:
    return [d for d in range(1, 366, 16) if first <= d <= last]


def fetch(client: httpx.Client, year: int, days: list[int]) -> list[dict]:
    params = {
        "latitude": CENTER[0],
        "longitude": CENTER[1],
        "band": "250m_16_days_NDVI",
        "startDate": f"A{year}{days[0]:03d}",
        "endDate": f"A{year}{days[-1]:03d}",
        "kmAboveBelow": KM_NS,
        "kmLeftRight": KM_EW,
    }
    for attempt in range(4):
        try:
            r = client.get(URL, params=params)
            r.raise_for_status()
            data = r.json()
            return data, data["subset"]
        except (httpx.HTTPError, KeyError, ValueError):
            time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"NDVI request failed for {year} {days}")


def grid(meta: dict, values: list[int]) -> np.ndarray:
    arr = np.array(values, dtype=float).reshape(meta["nrows"], meta["ncols"]) * 0.0001
    arr[arr < -0.2] = np.nan  # fill values
    rows = meta["nrows"] // BLOCK * BLOCK
    cols = meta["ncols"] // BLOCK * BLOCK
    blocks = arr[:rows, :cols].reshape(rows // BLOCK, BLOCK, cols // BLOCK, BLOCK)
    return np.nanmean(blocks, axis=(1, 3))


def _no_nan(value):
    """Standard JSON has no NaN: cells without data become null."""
    if isinstance(value, float):
        return None if value != value else value
    if isinstance(value, list):
        return [_no_nan(v) for v in value]
    if isinstance(value, dict):
        return {k: _no_nan(v) for k, v in value.items()}
    return value


def main() -> None:
    season = modis_dates(*SEASON)
    stack = []
    meta = None
    with httpx.Client(timeout=300, headers={"User-Agent": "steppe-fire-radar greenness build"}) as client:
        for year in YEARS:
            for chunk in (season[:9], season[9:]):
                meta, subset = fetch(client, year, chunk)
                stack += [grid(meta, s["data"]) for s in subset]
                print(year, chunk[0], "->", len(stack), "grids")
        meta, recent = fetch(client, 2023, modis_dates(97, 177))
    hist = np.stack(stack)
    lo = np.nanpercentile(hist, 5, axis=0)  # robust season minimum and maximum
    hi = np.nanpercentile(hist, 95, axis=0)
    composites = [
        {
            "date": s["calendar_date"],
            "published": s["proc_date"][:4] + "-" + time.strftime("%m-%d", time.strptime(s["proc_date"][:7], "%Y%j")),
            "ndvi": np.round(grid(meta, s["data"]), 3).tolist(),
        }
        for s in recent
    ]
    # grid geometry in the MODIS sinusoidal projection (metres); rows run north to south
    out = {
        "source": "MODIS Terra MOD13Q1 v061 via ORNL DAAC, 250 m NDVI aggregated to ~1 km",
        "xll": float(meta["xllcorner"]),
        "yll": float(meta["yllcorner"]),
        "cell_m": float(meta["cellsize"]) * BLOCK,
        "pixel_rows": meta["nrows"],
        "block": BLOCK,
        "rows": len(lo),
        "cols": len(lo[0]),
        "years": [YEARS[0], YEARS[-1]],
        "min": np.round(lo, 3).tolist(),
        "max": np.round(hi, 3).tolist(),
        "composites": composites,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT, "wt", encoding="utf-8") as fh:
        json.dump(_no_nan(out), fh, separators=(",", ":"), allow_nan=False)
    print("rows x cols", out["rows"], out["cols"], "composites", [(c["date"], c["published"]) for c in composites])


if __name__ == "__main__":
    main()
