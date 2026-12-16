"""Grass dryness (curing) from satellite greenness instead of the calendar.

Relative greenness (Burgan and Hartford 1993) places the current NDVI of a pixel between that
pixel's own seasonal minimum and maximum over several past years:

    RG = (NDVI - NDVI_min) / (NDVI_max - NDVI_min)
    curing = 100 * (1 - RG)

NDVI is the MODIS Terra MOD13Q1 16-day composite. A composite is used only after its
publication date, so a forecast never sees an image that did not exist yet.
"""

from __future__ import annotations

import gzip
import json
import math
import queue
import sqlite3
import threading
from collections.abc import Callable
from datetime import date, datetime
from pathlib import Path

import numpy as np

EARTH_SINUSOIDAL_M = 6371007.181  # sphere radius of the MODIS sinusoidal grid
MIN_RANGE = 0.05  # below this the pixel has no seasonal signal to compare against
CuringLookup = Callable[[float, float, datetime], "tuple[float, str] | None"]


def relative_greenness(ndvi: float, lo: float, hi: float) -> float | None:
    if any(math.isnan(v) for v in (ndvi, lo, hi)) or hi - lo < MIN_RANGE:
        return None
    return min(1.0, max(0.0, (ndvi - lo) / (hi - lo)))


def curing_from_greenness(rg: float) -> float:
    return round(min(100.0, max(20.0, 100.0 * (1.0 - rg))), 1)


class GreennessGrid:
    """A bundled NDVI grid: seasonal min/max per ~1 km cell plus dated composites."""

    def __init__(self, data: dict) -> None:
        self.cell = data["cell_m"]
        self.x0 = data["xll"]
        self.y_top = data["yll"] + data["pixel_rows"] * data["cell_m"] / data["block"]
        self.lo = np.array(data["min"], dtype=float)
        self.hi = np.array(data["max"], dtype=float)
        self.composites = sorted(
            (
                (date.fromisoformat(c["published"]), c["date"], np.array(c["ndvi"], dtype=float))
                for c in data["composites"]
            ),
            key=lambda c: c[0],
        )

    @classmethod
    def load(cls, path: Path) -> GreennessGrid:
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            return cls(json.load(fh))

    def _cell(self, lat: float, lon: float) -> tuple[int, int] | None:
        x = EARTH_SINUSOIDAL_M * math.radians(lon) * math.cos(math.radians(lat))
        y = EARTH_SINUSOIDAL_M * math.radians(lat)
        col = int((x - self.x0) // self.cell)
        row = int((self.y_top - y) // self.cell)
        if 0 <= row < self.lo.shape[0] and 0 <= col < self.lo.shape[1]:
            return row, col
        return None

    def curing_at(self, lat: float, lon: float, when: datetime, radius: int = 2) -> tuple[float, str] | None:
        """Curing around a point from the latest composite published by `when`, or None."""
        cell = self._cell(lat, lon)
        known = [c for c in self.composites if c[0] <= when.date()]
        if cell is None or not known:
            return None
        _, image_date, ndvi = known[-1]
        r, c = cell
        window = np.s_[max(0, r - radius) : r + radius + 1, max(0, c - radius) : c + radius + 1]
        with np.errstate(all="ignore"):
            rg = relative_greenness(
                float(np.nanmean(ndvi[window])), float(np.nanmean(self.lo[window])), float(np.nanmean(self.hi[window]))
            )
        if rg is None:
            return None
        return curing_from_greenness(rg), image_date

    @staticmethod
    def _smooth(a: np.ndarray, radius: int) -> np.ndarray:
        """NaN-aware mean over a (2r+1)^2 window, the same window curing_at uses."""
        rows, cols = a.shape
        pad = np.pad(a, radius, constant_values=np.nan)
        total = np.zeros_like(a)
        count = np.zeros_like(a)
        for dr in range(2 * radius + 1):
            for dc in range(2 * radius + 1):
                v = pad[dr : dr + rows, dc : dc + cols]
                ok = ~np.isnan(v)
                total[ok] += v[ok]
                count[ok] += 1
        with np.errstate(all="ignore"):
            return np.where(count > 0, total / count, np.nan)

    def curing_field(self, lats: np.ndarray, lons: np.ndarray, when: datetime, radius: int = 2) -> np.ndarray | None:
        """Curing on a lat/lon grid (rows = lats, cols = lons); NaN outside the bundled area."""
        known = [c for c in self.composites if c[0] <= when.date()]
        if not known:
            return None
        ndvi = self._smooth(known[-1][2], radius)
        lo, hi = self._smooth(self.lo, radius), self._smooth(self.hi, radius)
        with np.errstate(all="ignore"):
            rg = np.clip((ndvi - lo) / (hi - lo), 0.0, 1.0)
            cure = np.clip(100.0 * (1.0 - rg), 20.0, 100.0)
        cure[~((hi - lo) >= MIN_RANGE)] = np.nan
        lat2, lon2 = np.meshgrid(np.asarray(lats, dtype=float), np.asarray(lons, dtype=float), indexing="ij")
        x = EARTH_SINUSOIDAL_M * np.radians(lon2) * np.cos(np.radians(lat2))
        y = EARTH_SINUSOIDAL_M * np.radians(lat2)
        col = np.floor((x - self.x0) / self.cell).astype(int)
        row = np.floor((self.y_top - y) / self.cell).astype(int)
        inside = (row >= 0) & (row < cure.shape[0]) & (col >= 0) & (col < cure.shape[1])
        out = np.full(lat2.shape, np.nan)
        out[inside] = cure[row[inside], col[inside]]
        return np.round(out, 1)


# ---------- live: small areas around new fires, fetched in the background ----------

ORNL_URL = "https://modis.ornl.gov/rst/api/v1/MOD13Q1/subset"
SEASON_DAYS = [d for d in range(1, 366, 16) if 97 <= d <= 289]  # early April to mid October
CLIMATE_YEARS = 5
CACHE_DAYS = 16  # one MODIS composite period
CELL_DEG = 0.1


def _area(client, lat: float, lon: float, start: str, end: str, km: int = 2) -> list[dict]:
    r = client.get(
        ORNL_URL,
        params={
            "latitude": f"{lat:.4f}",
            "longitude": f"{lon:.4f}",
            "band": "250m_16_days_NDVI",
            "startDate": start,
            "endDate": end,
            "kmAboveBelow": km,
            "kmLeftRight": km,
        },
    )
    r.raise_for_status()
    return r.json()["subset"]


def _mean_ndvi(values: list[int]) -> float:
    arr = np.array(values, dtype=float) * 0.0001
    arr = arr[arr > -0.2]
    return float(arr.mean()) if arr.size else float("nan")


def _published(proc_date: str) -> date:
    return datetime.strptime(proc_date[:7], "%Y%j").date()


def fetch_curing(client, lat: float, lon: float, when: datetime) -> tuple[float, str] | None:
    """Curing for a ~5x5 km area from the ORNL DAAC service. About 11 requests."""
    history = []
    for year in range(when.year - CLIMATE_YEARS, when.year):
        for chunk in (SEASON_DAYS[:9], SEASON_DAYS[9:]):
            for s in _area(client, lat, lon, f"A{year}{chunk[0]:03d}", f"A{year}{chunk[-1]:03d}"):
                history.append(_mean_ndvi(s["data"]))
    doy = when.timetuple().tm_yday
    start = max(1, doy - 64)
    recent = [
        s
        for s in _area(client, lat, lon, f"A{when.year}{start:03d}", f"A{when.year}{doy:03d}")
        if _published(s["proc_date"]) <= when.date()
    ]
    if not recent or not history:
        return None
    hist = np.array(history)
    lo, hi = float(np.nanpercentile(hist, 5)), float(np.nanpercentile(hist, 95))
    rg = relative_greenness(_mean_ndvi(recent[-1]["data"]), lo, hi)
    return (curing_from_greenness(rg), recent[-1]["calendar_date"]) if rg is not None else None


class LiveGreenness:
    """Answers from a SQLite cache at once; unknown cells are queued and fetched in a background thread."""

    def __init__(self, db_path: str, client_factory, fetch=fetch_curing) -> None:
        self.db_path = db_path
        self.client_factory = client_factory
        self.fetch = fetch
        self.queue: queue.Queue = queue.Queue()
        self.pending: set[str] = set()
        self._lock = threading.Lock()
        with self._db() as db:
            db.execute(
                "create table if not exists greenness "
                "(cell text primary key, curing real, image text, computed_at text)"
            )

    def _db(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path, timeout=10)

    @staticmethod
    def cell(lat: float, lon: float) -> str:
        return f"{round(lat / CELL_DEG) * CELL_DEG:.1f},{round(lon / CELL_DEG) * CELL_DEG:.1f}"

    def lookup(self, lat: float, lon: float, when: datetime) -> tuple[float, str] | None:
        key = self.cell(lat, lon)
        with self._db() as db:
            row = db.execute("select curing, image, computed_at from greenness where cell = ?", (key,)).fetchone()
        if row and (when - datetime.fromisoformat(row[2])).days < CACHE_DAYS:
            return (row[0], row[1]) if row[0] is not None else None
        with self._lock:
            if key not in self.pending:
                self.pending.add(key)
                self.queue.put((key, lat, lon, when))
        return None

    def work_once(self, timeout: float | None = None) -> bool:
        try:
            key, lat, lon, when = self.queue.get(timeout=timeout)
        except queue.Empty:
            return False
        try:
            with self.client_factory() as client:
                result = self.fetch(client, lat, lon, when)
        except Exception:  # the calendar stays in use; try again next time the fire is seen
            result = "error"
        if result != "error":
            curing, image = result if result else (None, None)
            with self._db() as db:
                db.execute(
                    "insert into greenness (cell, curing, image, computed_at) values (?, ?, ?, ?) "
                    "on conflict(cell) do update set curing = excluded.curing, image = excluded.image, "
                    "computed_at = excluded.computed_at",
                    (key, curing, image, when.isoformat()),
                )
        with self._lock:
            self.pending.discard(key)
        return True

    def run_forever(self) -> None:
        while True:
            self.work_once()
