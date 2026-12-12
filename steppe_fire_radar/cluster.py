"""Group hotspots into fires and flag persistent heat sources (gas flares, plants)."""

from __future__ import annotations

import hashlib
import math
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from .firms import Hotspot

LINK_KM = 1.5  # two VIIRS pixels with a gap
LINK_HOURS = 24
VIIRS_PIXEL_KM2 = 0.375 * 0.375
PERSIST_CELL = 0.01  # ~1 km
PERSIST_DAYS = 3


@dataclass
class Fire:
    hotspots: list[Hotspot]
    industrial: bool = False
    id: str = field(init=False)

    def __post_init__(self) -> None:
        first = min(self.hotspots, key=lambda h: (h.acquired, h.lat, h.lon))
        key = f"{first.acquired.isoformat()}|{first.lat:.3f}|{first.lon:.3f}"
        self.id = hashlib.sha1(key.encode()).hexdigest()[:10]

    @property
    def first_seen(self) -> datetime:
        return min(h.acquired for h in self.hotspots)

    @property
    def last_seen(self) -> datetime:
        return max(h.acquired for h in self.hotspots)

    @property
    def front(self) -> list[Hotspot]:
        """Hotspots from the latest satellite passes (within 2 h of the newest one)."""
        cutoff = self.last_seen - timedelta(hours=2)
        return [h for h in self.hotspots if h.acquired >= cutoff]

    @property
    def centroid(self) -> tuple[float, float]:
        pts = self.front
        return sum(h.lat for h in pts) / len(pts), sum(h.lon for h in pts) / len(pts)

    @property
    def frp(self) -> float:
        return round(sum(h.frp for h in self.front), 1)

    @property
    def area_km2(self) -> float:
        """Rough burning area: unique ~375 m cells touched, times the pixel area."""
        cells = {(round(h.lat / 0.0034), round(h.lon / 0.0048)) for h in self.hotspots}
        return round(len(cells) * VIIRS_PIXEL_KM2, 2)


class _DSU:
    def __init__(self, n: int) -> None:
        self.p = list(range(n))

    def find(self, a: int) -> int:
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[max(ra, rb)] = min(ra, rb)


def cluster(hotspots: list[Hotspot]) -> list[list[Hotspot]]:
    pts = sorted(hotspots, key=lambda h: (h.acquired, h.lat, h.lon))
    cell = 0.02  # degrees; larger than LINK_KM at these latitudes
    grid: dict[tuple[int, int], list[int]] = defaultdict(list)
    for i, h in enumerate(pts):
        grid[(int(h.lat // cell), int(h.lon // cell))].append(i)
    dsu = _DSU(len(pts))
    window = timedelta(hours=LINK_HOURS)
    # equirectangular distance: exact enough at 1.5 km and far cheaper than haversine
    ky = 111.195
    link2 = LINK_KM**2
    for i, h in enumerate(pts):
        ci, cj = int(h.lat // cell), int(h.lon // cell)
        kx = ky * math.cos(math.radians(h.lat))
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                for j in grid.get((ci + di, cj + dj), ()):
                    if j <= i:
                        continue
                    o = pts[j]
                    dy = (o.lat - h.lat) * ky
                    dx = (o.lon - h.lon) * kx
                    if (
                        dx * dx + dy * dy <= link2
                        and abs(o.acquired - h.acquired) <= window
                        and dsu.find(i) != dsu.find(j)
                    ):
                        dsu.union(i, j)
    groups: dict[int, list[Hotspot]] = defaultdict(list)
    for i, h in enumerate(pts):
        groups[dsu.find(i)].append(h)
    return sorted(groups.values(), key=lambda g: g[0].acquired)


def persistent_cells(history: list[Hotspot]) -> set[tuple[int, int]]:
    """Cells with detections on several distinct days: flares and industrial heat, not wildfire."""
    days: dict[tuple[int, int], set] = defaultdict(set)
    for h in history:
        days[(round(h.lat / PERSIST_CELL), round(h.lon / PERSIST_CELL))].add(h.acquired.date())
    return {c for c, d in days.items() if len(d) >= PERSIST_DAYS}


def is_persistent(h: Hotspot, cells: set[tuple[int, int]]) -> bool:
    ci, cj = round(h.lat / PERSIST_CELL), round(h.lon / PERSIST_CELL)
    return any((ci + a, cj + b) in cells for a in (-1, 0, 1) for b in (-1, 0, 1))


def build_fires(hotspots: list[Hotspot], history: list[Hotspot]) -> list[Fire]:
    cells = persistent_cells(history)
    fires = []
    for group in cluster(hotspots):
        industrial = bool(cells) and all(is_persistent(h, cells) for h in group)
        fires.append(Fire(hotspots=group, industrial=industrial))
    return fires
