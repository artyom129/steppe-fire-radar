"""Build the bundled reference data in data/.

Sources (all open):
  * settlements: GeoNames KZ dump (CC BY 4.0) https://download.geonames.org/export/dump/KZ.zip
  * regions and border: OpenStreetMap (ODbL) via Overpass + polygons.openstreetmap.fr

Run:  python tools/build_data.py path/to/KZ.txt
"""

from __future__ import annotations

import csv
import gzip
import json
import re
import sys
import time
from pathlib import Path

import httpx2 as httpx
from shapely.geometry import Point, mapping, shape
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
UA = {"User-Agent": "steppe-fire-radar data build"}

OVERPASS = "https://overpass-api.de/api/interpreter"
REGIONS_QUERY = (
    '[out:json][timeout:240];area["ISO3166-1"="KZ"][admin_level=2]->.kz;'
    'rel(area.kz)["boundary"="administrative"]["admin_level"="4"];out tags;'
)
KZ_RELATION = 214665
POLY_URL = "https://polygons.openstreetmap.fr/get_geojson.py?id={id}&params=0.004000-0.001000-0.001000"
POLY_REFRESH = "https://polygons.openstreetmap.fr/index.py?id={id}"

# GeoNames feature codes kept as inhabited places. Dropped: PPLQ abandoned,
# PPLH historical, PPLW destroyed, PPLX section of a place, PPLCH historical capital.
KEEP = {"PPL", "PPLA", "PPLA2", "PPLA3", "PPLA4", "PPLC", "PPLF", "PPLL", "PPLR", "PPLS"}
KK_LETTERS = re.compile("[әғқңөұүһіӘҒҚҢӨҰҮҺІ]")
CYRILLIC = re.compile("^[А-Яа-яЁёӘәҒғҚқҢңӨөҰұҮүҺһІі0-9 .\\-()]+$")


def fetch_polygon(client: httpx.Client, rel_id: int):
    for attempt in range(4):
        r = client.get(POLY_URL.format(id=rel_id))
        if r.status_code == 200 and r.text.strip().startswith("{"):
            return shape(r.json())
        client.get(POLY_REFRESH.format(id=rel_id))  # asks the service to build it
        time.sleep(3 + attempt * 3)
    raise RuntimeError(f"no polygon for relation {rel_id}")


def build_regions(client: httpx.Client):
    for attempt in range(5):
        tags = client.post(OVERPASS, data={"data": REGIONS_QUERY}, headers={"Accept": "application/json"})
        if tags.status_code == 200:
            break
        time.sleep(10 * (attempt + 1))
    tags.raise_for_status()
    features = []
    for el in tags.json()["elements"]:
        t = el["tags"]
        geom = fetch_polygon(client, el["id"])
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "iso": t.get("ISO3166-2"),
                    "name_kk": t.get("name:kk") or t.get("name"),
                    "name_ru": t.get("name:ru") or t.get("name"),
                    "name_en": t.get("name:en") or t.get("name"),
                },
                "geometry": mapping(geom.simplify(0.005, preserve_topology=True)),
            }
        )
        print("region", t.get("ISO3166-2"), t.get("name:en"))
    return features


def pick_names(name: str, alternates: str) -> tuple[str, str]:
    kk = ru = ""
    for alt in alternates.split(","):
        alt = alt.strip()
        if not alt or not CYRILLIC.match(alt):
            continue
        if KK_LETTERS.search(alt):
            kk = kk or alt
        else:
            ru = ru or alt
    return kk or ru or name, ru or kk or name


def build_settlements(kz_txt: Path, regions: list[dict]):
    shapes = [shape(f["geometry"]) for f in regions]
    tree = STRtree(shapes)
    rows = []
    with kz_txt.open(encoding="utf-8") as fh:
        for line in fh:
            c = line.rstrip("\n").split("\t")
            if c[6] != "P" or c[7] not in KEEP:
                continue
            lat, lon = float(c[4]), float(c[5])
            pt = Point(lon, lat)
            idx = sorted((i for i in tree.query(pt) if shapes[i].covers(pt)), key=lambda i: shapes[i].area)
            if not idx:
                continue  # outside Kazakhstan polygons (border noise)
            kk, ru = pick_names(c[1], c[3])
            rows.append(
                {
                    "id": c[0],
                    "name": c[1],
                    "name_kk": kk,
                    "name_ru": ru,
                    "lat": f"{lat:.5f}",
                    "lon": f"{lon:.5f}",
                    "population": c[14] or "0",
                    "kind": c[7],
                    "region": regions[idx[0]]["properties"]["iso"],
                }
            )
    return rows


def main() -> None:
    kz_txt = Path(sys.argv[1])
    DATA.mkdir(exist_ok=True)
    with httpx.Client(headers=UA, timeout=300, follow_redirects=True) as client:
        regions = build_regions(client)
        border = fetch_polygon(client, KZ_RELATION).simplify(0.01, preserve_topology=True)
    (DATA / "regions.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": regions}, ensure_ascii=False), encoding="utf-8"
    )
    (DATA / "kz_border.geojson").write_text(
        json.dumps({"type": "Feature", "properties": {}, "geometry": mapping(border)}), encoding="utf-8"
    )
    rows = build_settlements(kz_txt, regions)
    with gzip.open(DATA / "settlements.csv.gz", "wt", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"settlements: {len(rows)}")


if __name__ == "__main__":
    main()
