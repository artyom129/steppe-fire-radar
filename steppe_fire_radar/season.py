"""One fire season in numbers: fires, hotspot area, regions, months, the worst days and a daily time-lapse.

The input is the bundled FIRMS archive of a whole year (tools/build_season.py): vegetation fires
only, both VIIRS satellites, inside the border. Days are counted in Kazakhstan time (UTC+5).
Area is the number of distinct ~375 m cells that held a hotspot, times the cell area. It is a floor:
fire that crossed a cell between two passes leaves no hotspot, so the real burned area is larger.
"""

from __future__ import annotations

import gzip
import math
import threading
from collections import Counter, defaultdict
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

from .cluster import VIIRS_PIXEL_KM2, cluster
from .firms import Hotspot, parse_csv
from .places import DATA_DIR, Atlas

SEASON_DIR = DATA_DIR / "season"
LOCAL = timedelta(hours=5)  # Kazakhstan has used UTC+5 everywhere since March 2024
LARGE_KM2 = 10.0
TOP_DAYS = 5
TOP_FIRES = 8
FIRMS_URL = "https://firms.modaps.eosdis.nasa.gov/data/country/"


def years() -> list[int]:
    return sorted(int(p.name.split(".")[0]) for p in SEASON_DIR.glob("*.csv.gz"))


def load(year: int, path: Path | None = None) -> list[Hotspot]:
    path = path or SEASON_DIR / f"{year}.csv.gz"
    with gzip.open(path, "rt", encoding="utf-8", newline="") as fh:
        return parse_csv(fh.read(), in_bbox=False)


def local_day(h: Hotspot) -> date:
    return (h.acquired + LOCAL).date()


def _cells(hotspots: list[Hotspot]) -> set[tuple[int, int]]:
    # the same ~375 m grid as Fire.area_km2
    return {(round(h.lat / 0.0034), round(h.lon / 0.0048)) for h in hotspots}


def _nearest(atlas: Atlas, lat: float, lon: float) -> dict | None:
    for pad in (0.15, 0.4, 1.0):
        near = atlas.settlements_in_bbox(lat - pad, lon - pad * 1.5, lat + pad, lon + pad * 1.5)
        if near:
            k = math.cos(math.radians(lat))
            s = min(near, key=lambda s: (s.lat - lat) ** 2 + ((s.lon - lon) * k) ** 2)
            km = 111.195 * math.hypot(s.lat - lat, (s.lon - lon) * k)
            return {"id": s.id, "name": s.name, "name_kk": s.name_kk, "name_ru": s.name_ru, "km": round(km, 1)}
    return None


def _region_key(region: dict | None) -> str:
    return region["name_en"] if region else "-"


def summarize(hotspots: list[Hotspot], atlas: Atlas, year: int) -> dict:
    hotspots = sorted(hotspots, key=lambda h: h.acquired)
    start = date(year, 1, 1)
    n_days = (date(year + 1, 1, 1) - start).days

    fires = []
    for group in cluster(hotspots):
        lat = sum(h.lat for h in group) / len(group)
        lon = sum(h.lon for h in group) / len(group)
        first, last = local_day(group[0]), local_day(max(group, key=lambda h: h.acquired))
        fires.append(
            {
                "lat": round(lat, 4),
                "lon": round(lon, 4),
                "region": atlas.region_of(lat, lon),
                "first_day": first.isoformat(),
                "last_day": last.isoformat(),
                "days": (last - first).days + 1,
                "hotspot_count": len(group),
                "area_km2": round(len(_cells(group)) * VIIRS_PIXEL_KM2, 2),
                "bbox": [
                    round(min(h.lon for h in group), 4),
                    round(min(h.lat for h in group), 4),
                    round(max(h.lon for h in group), 4),
                    round(max(h.lat for h in group), 4),
                ],
            }
        )

    daily = [0] * n_days
    day_area: dict[int, set] = defaultdict(set)
    for h in hotspots:
        i = (local_day(h) - start).days
        if 0 <= i < n_days:
            daily[i] += 1
            day_area[i].add((round(h.lat / 0.0034), round(h.lon / 0.0048)))

    months = [{"month": m, "hotspots": 0, "fires": 0, "area_km2": 0.0} for m in range(1, 13)]
    for h in hotspots:
        months[local_day(h).month - 1]["hotspots"] += 1
    regions: dict[str, dict] = {}
    for f in fires:
        m = months[int(f["first_day"][5:7]) - 1]
        m["fires"] += 1
        m["area_km2"] += f["area_km2"]
        key = _region_key(f["region"])
        r = regions.setdefault(key, {"region": f["region"], "fires": 0, "large": 0, "area_km2": 0.0, "hotspots": 0})
        r["fires"] += 1
        r["large"] += f["area_km2"] >= LARGE_KM2
        r["area_km2"] += f["area_km2"]
        r["hotspots"] += f["hotspot_count"]
    for m in months:
        m["area_km2"] = round(m["area_km2"], 1)
    for r in regions.values():
        r["area_km2"] = round(r["area_km2"], 1)

    region_by_day: dict[int, Counter] = defaultdict(Counter)
    for f in fires:
        a = (date.fromisoformat(f["first_day"]) - start).days
        b = (date.fromisoformat(f["last_day"]) - start).days
        for i in range(a, b + 1):
            region_by_day[i][_region_key(f["region"])] += 1
    region_props = {k: r["region"] for k, r in regions.items()}
    worst = sorted(range(n_days), key=lambda i: (-daily[i], i))[:TOP_DAYS]
    worst_days = [
        {
            "day": (start + timedelta(days=i)).isoformat(),
            "index": i,
            "hotspots": daily[i],
            "area_km2": round(len(day_area[i]) * VIIRS_PIXEL_KM2, 1),
            "regions": [region_props[k] for k, _ in region_by_day[i].most_common(2) if k in region_props],
        }
        for i in worst
        if daily[i]
    ]

    largest = sorted(fires, key=lambda f: (-f["area_km2"], f["first_day"]))[:TOP_FIRES]
    for f in largest:
        f["near"] = _nearest(atlas, f["lat"], f["lon"])

    total_area = sum(f["area_km2"] for f in fires)
    active = [i for i, n in enumerate(daily) if n]
    return {
        "year": year,
        "start": start.isoformat(),
        "days": n_days,
        "totals": {
            "hotspots": len(hotspots),
            "fires": len(fires),
            "large_fires": sum(1 for f in fires if f["area_km2"] >= LARGE_KM2),
            "area_km2": round(total_area, 1),
            "fire_days": len(active),
            "first_day": (start + timedelta(days=active[0])).isoformat() if active else None,
            "last_day": (start + timedelta(days=active[-1])).isoformat() if active else None,
            "large_km2": LARGE_KM2,
        },
        "months": months,
        # a few points fall in slivers between the region polygons; they count in the totals only
        "regions": sorted((r for r in regions.values() if r["region"]), key=lambda r: (-r["area_km2"], -r["fires"])),
        "worst_days": worst_days,
        "largest_fires": largest,
        "daily": daily,
        "source": {
            "name": "NASA FIRMS, VIIRS (Suomi NPP and NOAA-20), standard processing",
            "url": FIRMS_URL,
            "kept": "vegetation fires (type 0), nominal and high confidence, inside the border",
        },
    }


def timelapse(hotspots: list[Hotspot], year: int) -> dict:
    """Columnar points for the map: one per ~375 m cell per day, coordinates in thousandths of a degree."""
    start = date(year, 1, 1)
    seen: set[tuple[int, int, int]] = set()
    lat, lon, day = [], [], []
    for h in sorted(hotspots, key=lambda h: h.acquired):
        i = (local_day(h) - start).days
        key = (round(h.lat / 0.0034), round(h.lon / 0.0048), i)
        if key in seen:
            continue
        seen.add(key)
        lat.append(round(h.lat * 1000))
        lon.append(round(h.lon * 1000))
        day.append(i)
    return {"scale": 1000, "lat": lat, "lon": lon, "day": day}


_lock = threading.Lock()


def report(atlas: Atlas, year: int) -> dict:
    """Cached; the lock stops the start-up warm-up and the first request from computing it twice."""
    with _lock:
        return _report(atlas, year)


@lru_cache(maxsize=4)
def _report(atlas: Atlas, year: int) -> dict:
    hotspots = load(year)
    return {**summarize(hotspots, atlas, year), "points": timelapse(hotspots, year)}
