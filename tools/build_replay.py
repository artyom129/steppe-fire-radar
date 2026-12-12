"""Build the bundled replay of the June 2023 fire in Abay region.

FIRMS publishes one CSV per country and year (no key needed), sorted by date. The files are
~5 MB, so the script finds the wanted days by binary search over HTTP Range requests and
downloads only those bytes. Weather comes from the Open-Meteo historical archive (ERA5).

Run:  python tools/build_replay.py
"""

from __future__ import annotations

import csv
import gzip
import io
import json
from pathlib import Path

import httpx2 as httpx

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "replay" / "abay-2023"
FIRMS = "https://firms.modaps.eosdis.nasa.gov/data/country/{p}/2023/{p}_2023_Kazakhstan.csv"
PRODUCTS = ["viirs-snpp", "viirs-jpss1"]  # Suomi NPP and NOAA-20, standard (archive) processing
FIRST, LAST = "2023-06-07", "2023-06-15"
BBOX = (49.5, 78.5, 51.8, 83.0)  # south, west, north, east
WEATHER = "https://archive-api.open-meteo.com/v1/archive"
VARS = "temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m,snow_depth"
GRID_STEP = 0.25


def _range(client: httpx.Client, url: str, start: int, end: int) -> str:
    r = client.get(url, headers={"Range": f"bytes={start}-{end}"})
    r.raise_for_status()
    return r.content.decode("utf-8", "replace")


def _date_at(client, url, offset) -> str:
    chunk = _range(client, url, offset, offset + 400)
    return chunk.split("\n")[1].split(",")[5]  # first full line after the offset


def _offset(client, url, size, day) -> int:
    lo, hi = 0, size - 500
    while hi - lo > 2000:
        mid = (lo + hi) // 2
        if _date_at(client, url, mid) < day:
            lo = mid
        else:
            hi = mid
    return lo


def hotspots(client: httpx.Client) -> list[dict]:
    rows: list[dict] = []
    south, west, north, east = BBOX
    for product in PRODUCTS:
        url = FIRMS.format(p=product)
        size = int(client.head(url).headers["content-length"])
        header = _range(client, url, 0, 400).split("\n")[0]
        start = _offset(client, url, size, FIRST)
        end = _offset(client, url, size, "2023-06-16") + 3000
        body = _range(client, url, start, end).split("\n")[1:-1]  # drop partial first and last lines
        for r in csv.DictReader(io.StringIO(header + "\n" + "\n".join(body))):
            lat, lon = float(r["latitude"]), float(r["longitude"])
            if FIRST <= r["acq_date"] <= LAST and south <= lat <= north and west <= lon <= east:
                rows.append(r)
        print(product, "rows kept:", len(rows))
    return rows


def weather(client: httpx.Client) -> dict:
    south, west, north, east = BBOX
    points = []
    lat = south
    while lat <= north + 1e-9:
        lon = west
        while lon <= east + 1e-9:
            points.append((round(lat, 2), round(lon, 2)))
            lon += GRID_STEP
        lat += GRID_STEP
    series = []
    for i in range(0, len(points), 50):
        chunk = points[i : i + 50]
        r = client.get(
            WEATHER,
            params={
                "latitude": ",".join(str(p[0]) for p in chunk),
                "longitude": ",".join(str(p[1]) for p in chunk),
                "start_date": "2023-06-06",
                "end_date": "2023-06-16",
                "hourly": VARS,
                "wind_speed_unit": "kmh",
                "timezone": "GMT",
            },
        )
        r.raise_for_status()
        payload = r.json()
        for p, item in zip(chunk, payload if isinstance(payload, list) else [payload], strict=True):
            series.append({"lat": p[0], "lon": p[1], "hourly": item["hourly"]})
    return {"source": "Open-Meteo historical weather API (ERA5)", "points": series}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with httpx.Client(headers={"User-Agent": "steppe-fire-radar replay build"}, timeout=600) as client:
        rows = hotspots(client)
        wx = weather(client)
    rows.sort(key=lambda r: (r["acq_date"], r["acq_time"].zfill(4), r["latitude"], r["longitude"]))
    with gzip.open(OUT / "hotspots.csv.gz", "wt", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with gzip.open(OUT / "weather.json.gz", "wt", encoding="utf-8") as fh:
        json.dump(wx, fh, separators=(",", ":"))
    print(f"hotspots: {len(rows)}, weather points: {len(wx['points'])}")


if __name__ == "__main__":
    main()
