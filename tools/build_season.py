"""Build the bundled hotspots of one fire season (a calendar year) in Kazakhstan.

FIRMS publishes one CSV per country and year with no key. Standard (archive) processing
reaches the server several months after the year ends, so the latest full year is used.
Both VIIRS satellites of that year are merged: Suomi NPP and NOAA-20.

Kept: vegetation fires only (type 0; type 2 is a static land source such as a gas flare,
type 3 is offshore), nominal and high confidence, points inside the Kazakhstan border.

Run:  python tools/build_season.py 2025 [--raw DIR]
      --raw reuses CSV files already downloaded into DIR (named <product>_<year>.csv).
"""

from __future__ import annotations

import argparse
import csv
import gzip
import io
import sys
from pathlib import Path

import httpx2 as httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from steppe_fire_radar.places import Atlas  # noqa: E402

URL = "https://firms.modaps.eosdis.nasa.gov/data/country/{p}/{y}/{p}_{y}_Kazakhstan.csv"
PRODUCTS = ["viirs-snpp", "viirs-jpss1"]
FIELDS = ["latitude", "longitude", "acq_date", "acq_time", "satellite", "confidence", "frp", "daynight"]


def read(product: str, year: int, raw: Path | None) -> str:
    if raw and (raw / f"{product}_{year}.csv").exists():
        return (raw / f"{product}_{year}.csv").read_text(encoding="utf-8")
    with httpx.Client(headers={"User-Agent": "steppe-fire-radar season build"}, timeout=1200) as client:
        r = client.get(URL.format(p=product, y=year))
        r.raise_for_status()
        return r.text


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("year", type=int)
    ap.add_argument("--raw", type=Path)
    args = ap.parse_args()
    atlas = Atlas()
    rows: list[dict] = []
    for product in PRODUCTS:
        kept = 0
        for r in csv.DictReader(io.StringIO(read(product, args.year, args.raw))):
            if r["type"] != "0" or r["confidence"] == "l":
                continue
            lat, lon = float(r["latitude"]), float(r["longitude"])
            if not atlas.in_kazakhstan(lat, lon):
                continue
            row = {k: r[k] for k in FIELDS}
            row["latitude"], row["longitude"] = f"{lat:.4f}", f"{lon:.4f}"
            rows.append(row)
            kept += 1
        print(product, "kept:", kept)
    rows.sort(key=lambda r: (r["acq_date"], r["acq_time"].zfill(4), r["latitude"], r["longitude"]))
    out = ROOT / "data" / "season" / f"{args.year}.csv.gz"
    out.parent.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    # mtime=0 keeps the file byte-identical between builds
    with open(out, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as fh:
        fh.write(buf.getvalue().encode("utf-8"))
    print(f"{out.relative_to(ROOT)}: {len(rows)} hotspots, {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
