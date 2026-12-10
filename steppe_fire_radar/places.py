"""Bundled reference data: Kazakhstan border, the 20 current regions and 13k settlements."""

from __future__ import annotations

import csv
import gzip
import json
from collections import defaultdict
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from shapely import prepared
from shapely.geometry import Point, shape
from shapely.strtree import STRtree

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
CELL = 0.25  # degrees, grid index cell


@dataclass(frozen=True)
class Settlement:
    id: str
    name: str
    name_kk: str
    name_ru: str
    lat: float
    lon: float
    population: int
    kind: str
    region: str

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "name_kk": self.name_kk,
            "name_ru": self.name_ru,
            "lat": self.lat,
            "lon": self.lon,
            "population": self.population,
            "region": self.region,
        }


class Atlas:
    def __init__(self, data_dir: Path = DATA_DIR) -> None:
        self.data_dir = data_dir

    @cached_property
    def border_geojson(self) -> dict:
        return json.loads((self.data_dir / "kz_border.geojson").read_text(encoding="utf-8"))

    @cached_property
    def regions_geojson(self) -> dict:
        return json.loads((self.data_dir / "regions.geojson").read_text(encoding="utf-8"))

    @cached_property
    def _border(self):
        return prepared.prep(shape(self.border_geojson["geometry"]))

    @cached_property
    def _regions(self):
        feats = self.regions_geojson["features"]
        shapes = [shape(f["geometry"]) for f in feats]
        return STRtree(shapes), shapes, [f["properties"] for f in feats]

    def in_kazakhstan(self, lat: float, lon: float) -> bool:
        return self._border.covers(Point(lon, lat))

    def region_of(self, lat: float, lon: float) -> dict | None:
        tree, shapes, props = self._regions
        pt = Point(lon, lat)
        # cities of republican status (Astana, Almaty, Shymkent) sit inside their oblast polygons
        hits = [i for i in tree.query(pt) if shapes[i].covers(pt)]
        return props[min(hits, key=lambda i: shapes[i].area)] if hits else None

    @cached_property
    def settlements(self) -> list[Settlement]:
        with gzip.open(self.data_dir / "settlements.csv.gz", "rt", encoding="utf-8", newline="") as fh:
            return [
                Settlement(
                    id=r["id"],
                    name=r["name"],
                    name_kk=r["name_kk"],
                    name_ru=r["name_ru"],
                    lat=float(r["lat"]),
                    lon=float(r["lon"]),
                    population=int(r["population"] or 0),
                    kind=r["kind"],
                    region=r["region"],
                )
                for r in csv.DictReader(fh)
            ]

    @cached_property
    def _grid(self) -> dict[tuple[int, int], list[Settlement]]:
        grid: dict[tuple[int, int], list[Settlement]] = defaultdict(list)
        for s in self.settlements:
            grid[(int(s.lat // CELL), int(s.lon // CELL))].append(s)
        return grid

    def settlements_in_bbox(self, south: float, west: float, north: float, east: float) -> list[Settlement]:
        out = []
        for i in range(int(south // CELL), int(north // CELL) + 1):
            for j in range(int(west // CELL), int(east // CELL) + 1):
                for s in self._grid.get((i, j), ()):
                    if south <= s.lat <= north and west <= s.lon <= east:
                        out.append(s)
        return out
