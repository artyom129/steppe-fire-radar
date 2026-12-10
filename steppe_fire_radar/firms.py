"""NASA FIRMS active fire hotspots.

The regional near-real-time CSV files need no API key. VIIRS on NOAA-20 and NOAA-21
gives 375 m pixels; Suomi NPP files are currently published empty, so they are not used.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from datetime import UTC, datetime

import httpx2 as httpx

BASE = "https://firms.modaps.eosdis.nasa.gov/data/active_fire"
SOURCES = {
    "N20": f"{BASE}/noaa-20-viirs-c2/csv/J1_VIIRS_C2_Russia_Asia_{{window}}.csv",
    "N21": f"{BASE}/noaa-21-viirs-c2/csv/J2_VIIRS_C2_Russia_Asia_{{window}}.csv",
}
# Kazakhstan bounding box with a margin; the exact border test happens later.
KZ_BBOX = (40.4, 46.4, 55.5, 87.4)  # south, west, north, east
# With a free MAP_KEY the area API returns only Kazakhstan: far smaller than the regional files.
AREA_URL = "https://firms.modaps.eosdis.nasa.gov/api/area/csv/{key}/{source}/46.4,40.4,87.4,55.5/{days}"
AREA_SOURCES = {"N20": "VIIRS_NOAA20_NRT", "N21": "VIIRS_NOAA21_NRT"}
WINDOW_DAYS = {"24h": 1, "48h": 2, "7d": 5}  # the area API serves at most 5 days


@dataclass(frozen=True)
class Hotspot:
    lat: float
    lon: float
    acquired: datetime
    satellite: str
    confidence: str  # low | nominal | high
    frp: float  # fire radiative power, MW
    daynight: str

    def to_dict(self) -> dict:
        return {
            "lat": self.lat,
            "lon": self.lon,
            "acquired": self.acquired.isoformat(),
            "satellite": self.satellite,
            "confidence": self.confidence,
            "frp": self.frp,
        }


_CONF = {"l": "low", "n": "nominal", "h": "high", "low": "low", "nominal": "nominal", "high": "high"}


def _confidence(raw: str) -> str:
    raw = raw.strip().lower()
    if raw in _CONF:
        return _CONF[raw]
    try:  # MODIS publishes a 0-100 number
        value = int(raw)
    except ValueError:
        return "low"
    return "low" if value < 30 else "high" if value >= 80 else "nominal"


def parse_csv(text: str, in_bbox: bool = True) -> list[Hotspot]:
    out: list[Hotspot] = []
    south, west, north, east = KZ_BBOX
    for row in csv.DictReader(io.StringIO(text)):
        try:
            lat = float(row["latitude"])
            lon = float(row["longitude"])
            hhmm = row["acq_time"].strip().zfill(4)
            acquired = datetime.strptime(f"{row['acq_date']} {hhmm}", "%Y-%m-%d %H%M").replace(tzinfo=UTC)
            frp = float(row.get("frp") or 0)
        except (KeyError, ValueError):
            continue
        if in_bbox and not (south <= lat <= north and west <= lon <= east):
            continue
        out.append(
            Hotspot(
                lat=lat,
                lon=lon,
                acquired=acquired,
                satellite=(row.get("satellite") or "").strip(),
                confidence=_confidence(row.get("confidence", "")),
                frp=frp,
                daynight=(row.get("daynight") or "").strip(),
            )
        )
    return out


def source_urls(window: str = "48h", map_key: str | None = None) -> dict[str, str]:
    if map_key:
        days = WINDOW_DAYS[window]
        return {n: AREA_URL.format(key=map_key, source=src, days=days) for n, src in AREA_SOURCES.items()}
    return {n: t.format(window=window) for n, t in SOURCES.items()}


def fetch(client: httpx.Client, window: str = "48h", map_key: str | None = None) -> tuple[list[Hotspot], list[str]]:
    """Download every source; a failing source is reported, not fatal."""
    hotspots: list[Hotspot] = []
    errors: list[str] = []
    for name, url in source_urls(window, map_key).items():
        try:
            r = client.get(url)
            r.raise_for_status()
        except httpx.HTTPError as exc:
            errors.append(f"{name}: {exc.__class__.__name__}")
            continue
        if not r.text.lstrip().startswith("latitude"):
            # the area API answers 200 with a plain message for a bad key or an exceeded limit
            errors.append(f"{name}: {r.text.strip()[:80] or 'empty response'}")
            continue
        hotspots.extend(parse_csv(r.text))
    return dedupe(hotspots), errors


def dedupe(hotspots: list[Hotspot]) -> list[Hotspot]:
    seen: set[tuple] = set()
    out = []
    for h in hotspots:
        key = (round(h.lat, 4), round(h.lon, 4), h.acquired, h.satellite)
        if key not in seen:
            seen.add(key)
            out.append(h)
    return out
