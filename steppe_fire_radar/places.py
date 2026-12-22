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

# GeoNames still offers Soviet-era or misspelt names for these towns: id -> (Russian, Kazakh)
CURRENT_NAMES = {
    "1526384": ("Алматы", "Алматы"),
    "1526273": ("Астана", "Астана"),
    "1518980": ("Шымкент", "Шымкент"),
    "609655": ("Караганда", "Қарағанды"),
    "1519922": ("Кызылорда", "Қызылорда"),
    "608668": ("Уральск", "Орал"),
    "1520316": ("Усть-Каменогорск", "Өскемен"),
    "1517945": ("Туркестан", "Түркістан"),
    "1520172": ("Петропавловск", "Петропавл"),
    "1518262": ("Темиртау", "Теміртау"),
    "1522203": ("Кокшетау", "Көкшетау"),
    "1518542": ("Талдыкорган", "Талдықорған"),
    "1516589": ("Жезказган", "Жезқазған"),
    "1519691": ("Сарканд", "Сарқан"),
    "1521368": ("Байконур", "Байқоңыр"),
    "1520692": ("Сатпаев", "Сәтбаев"),
    "1521370": ("Риддер", "Риддер"),
    "1537939": ("Степногорск", "Степногорск"),
    "1516601": ("Житикара", "Жітіқара"),
    "1519948": ("Конаев", "Қонаев"),
    "1521315": ("Лисаковск", "Лисаковск"),
    "1519030": ("Шу", "Шу"),
    "1524385": ("Жетысай", "Жетісай"),
    "1526168": ("Арыс", "Арыс"),
    "1526265": ("Аральск", "Арал"),
    "1523741": ("Есик", "Есік"),
    "1524801": ("Шиели", "Шиелі"),
    "1519230": ("Шелек", "Шелек"),
    "608359": ("Шалкар", "Шалқар"),
    "1524889": ("Шардара", "Шардара"),
    "1524245": ("Калбатау", "Қалбатау"),
    "1521379": ("Ленгер", "Леңгір"),
    "1516519": ("Жосалы", "Жосалы"),
    "1517721": ("Урджар", "Үржар"),
    "1517060": ("Зайсан", "Зайсаң"),
    "1520947": ("Сарыкемер", "Сарыкемер"),
    "1524606": ("Державинск", "Державинск"),
    "13264187": ("Шубарсу", "Шұбарсу"),
}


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
                    name_kk=CURRENT_NAMES.get(r["id"], ("", r["name_kk"]))[1],
                    name_ru=CURRENT_NAMES.get(r["id"], (r["name_ru"], ""))[0],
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
