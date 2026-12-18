"""Bundled land cover grid of Kazakhstan (ESA WorldCover 2021, folded to 1/250 degree).

Each cell is one byte: cover * 10 + how many of its 9 samples cannot burn. Built by
tools/build_landcover.py. Rows run north to south.

Narrow fire breaks (roads, railways, rivers and canals from OpenStreetMap) live on the same
grid in data/breaks.npz: the width in metres of the widest bare strip crossing each cell.
Built by tools/build_breaks.py.
"""

from __future__ import annotations

import json
import threading
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from .places import DATA_DIR

PATH = DATA_DIR / "landcover.npz"
BREAKS_PATH = DATA_DIR / "breaks.npz"

COVER = {
    0: "unknown",
    1: "forest",
    2: "shrub",
    3: "grass",
    4: "crop",
    5: "built",
    6: "sparse",
    7: "snow",
    8: "water",
    9: "wetland",
    10: "moss",
}
NON_BURNABLE = (5, 7, 8)
SAMPLES = 9


@dataclass(frozen=True)
class Window:
    cover: np.ndarray  # uint8 cover code per cell, rows north to south
    stop: np.ndarray  # uint8 non-burnable samples per cell, 0..9
    north: float  # latitude of the top edge
    west: float  # longitude of the left edge
    per_deg: int
    breaks: np.ndarray | None = None  # uint8 width in metres of a road, railway or river crossing the cell

    @property
    def shape(self) -> tuple[int, int]:
        return self.cover.shape

    def lat_centers(self) -> np.ndarray:
        return self.north - (np.arange(self.shape[0]) + 0.5) / self.per_deg

    def lon_centers(self) -> np.ndarray:
        return self.west + (np.arange(self.shape[1]) + 0.5) / self.per_deg

    def index(self, lat: float, lon: float) -> tuple[int, int] | None:
        r = int((self.north - lat) * self.per_deg)
        c = int((lon - self.west) * self.per_deg)
        if 0 <= r < self.shape[0] and 0 <= c < self.shape[1]:
            return r, c
        return None


class LandCover:
    def __init__(
        self,
        codes: np.ndarray,
        per_deg: int,
        north: float,
        west: float,
        source: str = "",
        breaks: np.ndarray | None = None,
    ) -> None:
        if breaks is not None and breaks.shape != codes.shape:
            raise ValueError("breaks grid does not match the land cover grid")
        self.codes = codes
        self.breaks = breaks
        self.per_deg = per_deg
        self.north = north
        self.west = west
        self.source = source

    @classmethod
    def load(cls, path: Path = PATH, breaks_path: Path | None = BREAKS_PATH) -> LandCover:
        breaks = None
        if breaks_path is not None and breaks_path.exists():
            with np.load(breaks_path) as data:
                breaks = data["width"]
        with np.load(path) as data:
            meta = json.loads(str(data["meta"]))
            return cls(data["codes"], meta["per_deg"], meta["north"], meta["west"], meta["source"], breaks)

    def window(self, south: float, west: float, north: float, east: float) -> Window:
        """Cells covering the box; parts outside the bundled grid are 'unknown'."""
        p = self.per_deg
        r0 = int(np.floor((self.north - north) * p))
        r1 = int(np.ceil((self.north - south) * p))
        c0 = int(np.floor((west - self.west) * p))
        c1 = int(np.ceil((east - self.west) * p))
        out = np.zeros((r1 - r0, c1 - c0), dtype=np.uint8)
        brk = np.zeros_like(out) if self.breaks is not None else None
        rows, cols = self.codes.shape
        rs, re, cs, ce = max(r0, 0), min(r1, rows), max(c0, 0), min(c1, cols)
        if rs < re and cs < ce:
            out[rs - r0 : re - r0, cs - c0 : ce - c0] = self.codes[rs:re, cs:ce]
            if brk is not None:
                brk[rs - r0 : re - r0, cs - c0 : ce - c0] = self.breaks[rs:re, cs:ce]
        return Window(out // 10, out % 10, self.north - r0 / p, self.west + c0 / p, p, brk)

    def cover_at(self, lat: float, lon: float) -> int:
        r = int((self.north - lat) * self.per_deg)
        c = int((lon - self.west) * self.per_deg)
        if 0 <= r < self.codes.shape[0] and 0 <= c < self.codes.shape[1]:
            return int(self.codes[r, c] // 10)
        return 0


_lock = threading.Lock()


@lru_cache(maxsize=1)
def _default() -> LandCover | None:
    return LandCover.load() if PATH.exists() else None


def default() -> LandCover | None:
    with _lock:
        return _default()
