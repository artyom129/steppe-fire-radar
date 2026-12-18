"""Replay of the June 2023 fire in Abay region, pass by pass, and how much warning it would have given.

The scoring uses only satellite observations, never the model's own output:
  * a settlement is *reached* when a hotspot is detected within ARRIVE_KM of it;
  * it was *warned* if an earlier pass put it inside a +1/+2/+3 hour zone;
  * lead time = reached - warned.
"""

from __future__ import annotations

import csv
import gzip
import json
import statistics
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path

import numpy as np

from .firms import Hotspot, parse_csv
from .geo import EARTH_KM
from .greenness import GreennessGrid
from .pipeline import HORIZONS, analyze
from .places import DATA_DIR, Atlas
from .weather import hours_after, parse

REPLAY_DIR = DATA_DIR / "replay" / "abay-2023"
ARRIVE_KM = 1.0
SEEN_KM = 30.0  # a fire this close had already been seen: a warning was possible
PASS_GAP = timedelta(minutes=20)
FIRMS_DELAY_H = 3  # near-real-time data reaches users about 3 hours after the pass
WARN_LEVELS = {"critical", "high", "watch", "later"}

EVENT = {
    "id": "abay-2023",
    "title": {
        "ru": "Пожар в «Семей орманы», июнь 2023",
        "kk": "«Семей орманы» өрті, 2023 жылғы маусым",
        "en": "Semey Ormany fire, June 2023",
    },
    "facts": {
        "started": "2023-06-08",
        "contained": "2023-06-14T21:00:00+06:00",
        "area_ha": 63333,
        "deaths": 14,
    },
}


def load_hotspots(path: Path = REPLAY_DIR / "hotspots.csv.gz") -> list[Hotspot]:
    with gzip.open(path, "rt", encoding="utf-8", newline="") as fh:
        text = fh.read()
    rows = list(csv.DictReader(text.splitlines()))
    # the archive marks static land sources (type 2) and offshore (3): not wildfire
    keep = "\n".join(
        [text.splitlines()[0]] + [line for line, r in zip(text.splitlines()[1:], rows, strict=True) if r["type"] == "0"]
    )
    return [h for h in parse_csv(keep, in_bbox=False) if h.confidence != "low"]


def load_weather(path: Path = REPLAY_DIR / "weather.json.gz"):
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        data = json.load(fh)
    points = [(p["lat"], p["lon"]) for p in data["points"]]
    series = parse([{"hourly": p["hourly"]} for p in data["points"]])
    return points, series


def passes(hotspots: list[Hotspot]) -> list[datetime]:
    times = sorted({h.acquired for h in hotspots})
    out: list[datetime] = []
    for t in times:
        if out and t - out[-1] <= PASS_GAP:
            out[-1] = t  # same overpass, later granule
        else:
            out.append(t)
    return out


def _lookup(points, series):
    def lookup(requests):
        out = []
        for lat, lon, t in requests:
            i = min(range(len(points)), key=lambda k: (points[k][0] - lat) ** 2 + (points[k][1] - lon) ** 2)
            out.append(hours_after(series[i], t))
        return out

    return lookup


def _lite(fire: dict) -> dict:
    return {
        "id": fire["id"],
        "lat": fire["lat"],
        "lon": fire["lon"],
        "level": fire["level"],
        "hotspot_count": fire["hotspot_count"],
        "last_seen": fire["last_seen"],
        # the map draws "polygons"; the single outer "ring" is kept only where there are none
        "cones": [{k: v for k, v in c.items() if k != "ring" or not c.get("polygons")} for c in fire["cones"]],
        "steps": fire["steps"][:1],
        "curing": fire["curing"],
        "curing_source": fire["curing_source"],
        "curing_image": fire["curing_image"],
        "model": fire["model"],
        "cover": fire["cover"],
        "cover_mix": fire["cover_mix"],
        "threats": [
            {k: t[k] for k in ("id", "name", "name_kk", "name_ru", "lat", "lon", "level", "eta_hours", "distance_km")}
            for t in fire["threats"]
            if t["level"] in WARN_LEVELS
        ][:40],
    }


def run(
    atlas: Atlas,
    curing: float | None = None,
    horizons: tuple[int, ...] = HORIZONS,
    satellite: bool = False,
    landcover: bool = True,
    breaks: bool = True,
) -> dict:
    hotspots = load_hotspots()
    points, series = load_weather()
    lookup = _lookup(points, series)
    grid = GreennessGrid.load(REPLAY_DIR / "greenness.json.gz") if satellite else None
    frames = []
    warned: dict[str, tuple[datetime, int]] = {}
    for t in passes(hotspots):
        seen = [h for h in hotspots if h.acquired <= t]
        history = [h for h in seen if t - h.acquired <= timedelta(days=5)]
        snap = analyze(
            seen,
            history,
            lookup,
            atlas,
            t,
            source="replay",
            curing=curing,
            horizons=horizons,
            curing_lookup=grid.curing_at if grid else None,
            curing_field=grid.curing_field if grid else None,
            landcover=landcover,
            breaks=breaks,
        )
        if not snap["fires"]:
            continue
        for fire in snap["fires"]:
            for th in fire["threats"]:
                if th["level"] in WARN_LEVELS and th["id"] not in warned:
                    warned[th["id"]] = (t, th["eta_hours"])
        frames.append(
            {
                "at": t.isoformat(),
                "curing": snap["curing"],
                "hotspots": len([h for h in seen if t - h.acquired <= timedelta(hours=24)]),
                "fires": [_lite(f) for f in snap["fires"] if not f["industrial"]],
            }
        )
    return {"frames": frames, "score": score(atlas, hotspots, warned)}


def score(atlas: Atlas, hotspots: list[Hotspot], warned: dict[str, tuple[datetime, int]]) -> dict:
    south = min(h.lat for h in hotspots) - 0.1
    north = max(h.lat for h in hotspots) + 0.1
    west = min(h.lon for h in hotspots) - 0.15
    east = max(h.lon for h in hotspots) + 0.15
    ordered = sorted(hotspots, key=lambda h: h.acquired)
    lat = np.radians([h.lat for h in ordered])
    lon = np.radians([h.lon for h in ordered])
    villages = []
    for s in atlas.settlements_in_bbox(south, west, north, east):
        d = _distances_km(np.radians(s.lat), np.radians(s.lon), lat, lon)
        reached = _first(ordered, d <= ARRIVE_KM)
        first_near = _first(ordered, d <= SEEN_KM)
        w = warned.get(s.id)
        if reached is None and w is None:
            continue
        if reached is None:
            outcome, lead = "false_alarm", None
        elif w and w[0] < reached:
            outcome, lead = "warned", (reached - w[0]).total_seconds() / 3600
        elif first_near == reached:
            outcome, lead = "unseen", None  # the first hotspot anywhere near was already at the village
        else:
            outcome, lead = "missed", None
        villages.append(
            {
                **s.to_dict(),
                "outcome": outcome,
                "reached_at": reached.isoformat() if reached else None,
                "warned_at": w[0].isoformat() if w else None,
                "lead_hours": round(lead, 1) if lead is not None else None,
            }
        )
    leads = [v["lead_hours"] for v in villages if v["outcome"] == "warned"]
    count = {k: sum(1 for v in villages if v["outcome"] == k) for k in ("warned", "missed", "unseen", "false_alarm")}
    reached = count["warned"] + count["missed"] + count["unseen"]
    villages.sort(
        key=lambda v: (["warned", "missed", "unseen", "false_alarm"].index(v["outcome"]), v["reached_at"] or "~")
    )
    return {
        "reached": reached,
        **count,
        "median_lead_hours": round(statistics.median(leads), 1) if leads else None,
        "max_lead_hours": round(max(leads), 1) if leads else None,
        "warned_after_delay": sum(1 for x in leads if x > FIRMS_DELAY_H),
        "arrive_km": ARRIVE_KM,
        "firms_delay_hours": FIRMS_DELAY_H,
        "villages": villages,
    }


def _distances_km(lat0, lon0, lat, lon):
    a = np.sin((lat - lat0) / 2) ** 2 + np.cos(lat0) * np.cos(lat) * np.sin((lon - lon0) / 2) ** 2
    return 2 * EARTH_KM * np.arcsin(np.minimum(1.0, np.sqrt(a)))


def _first(ordered: list[Hotspot], mask) -> datetime | None:
    idx = np.flatnonzero(mask)
    return ordered[idx[0]].acquired if idx.size else None


EXPERIMENTS = [
    {"key": "v2.0", "horizons": (1, 2, 3), "curing": None, "fuel": "calendar", "model": "ellipse"},
    {"key": "v3.0", "horizons": HORIZONS, "curing": None, "fuel": "satellite", "model": "ellipse"},
    {"key": "v4.0", "horizons": HORIZONS, "curing": None, "fuel": "satellite", "model": "landcover-no-breaks"},
    {"key": "calendar", "horizons": HORIZONS, "curing": None, "fuel": "calendar", "model": "landcover"},
    {"key": "satellite", "horizons": HORIZONS, "curing": None, "fuel": "satellite", "model": "landcover"},
    {"key": "dry", "horizons": HORIZONS, "curing": 100, "fuel": "dry", "model": "landcover"},
]
VARIANTS = ("calendar", "satellite", "dry")
DEFAULT_VARIANT = "satellite"


def _headline(score: dict) -> dict:
    return {k: v for k, v in score.items() if k != "villages"}


@lru_cache(maxsize=1)
def report(atlas: Atlas) -> dict:
    """Everything the replay page needs: hotspots, frames for both fuel assumptions, scores, experiments."""
    runs = {
        e["key"]: run(
            atlas,
            curing=e["curing"],
            horizons=e["horizons"],
            satellite=e["fuel"] == "satellite",
            landcover=e["model"].startswith("landcover"),
            breaks=e["model"] == "landcover",
        )
        for e in EXPERIMENTS
    }
    hotspots = load_hotspots()
    return {
        "event": EVENT,
        "hotspots": [[round(h.lat, 4), round(h.lon, 4), int(h.acquired.timestamp() // 60)] for h in hotspots],
        "default_variant": DEFAULT_VARIANT,
        "variants": {key: {"frames": runs[key]["frames"], "score": runs[key]["score"]} for key in VARIANTS},
        "experiments": [
            {
                "key": e["key"],
                "horizons": list(e["horizons"]),
                "curing": e["curing"],
                "fuel": e["fuel"],
                "model": e["model"],
                **_headline(runs[e["key"]]["score"]),
            }
            for e in EXPERIMENTS
        ],
    }
