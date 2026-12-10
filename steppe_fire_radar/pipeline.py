"""Hotspots + weather -> fires with spread cones and settlements at risk."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta

from shapely.geometry import MultiPoint, Point, Polygon

from . import __version__
from .cluster import Fire, build_fires
from .firms import Hotspot
from .geo import LocalFrame
from .places import Atlas
from .spread import MONTHLY_CURING, SNOW_STOP_M, Weather, cones, hourly_steps

HORIZON_HOURS = 3
ACTIVE_HOURS = 24
NEAR_KM = 10.0
BORDER_MARGIN_DEG = 0.2
LEVELS = ["critical", "high", "watch", "near"]
LEVEL_RANK = {name: i for i, name in enumerate(LEVELS)} | {"none": 9, "industrial": 10}

WeatherLookup = Callable[[list[tuple[float, float, datetime]]], list[list[Weather]]]


def _ring_latlon(frame: LocalFrame, poly: Polygon) -> list[list[float]]:
    out = []
    for x, y in poly.exterior.coords:
        lat, lon = frame.to_latlon(x, y)
        out.append([round(lon, 5), round(lat, 5)])
    return out


def _threats(fire: Fire, frame: LocalFrame, zones: list[Polygon], atlas: Atlas) -> list[dict]:
    outer = zones[-1].buffer(NEAR_KM)
    minx, miny, maxx, maxy = outer.bounds
    south, west = frame.to_latlon(minx, miny)
    north, east = frame.to_latlon(maxx, maxy)
    front = MultiPoint([frame.to_xy(h.lat, h.lon) for h in fire.front]).convex_hull
    found = []
    for s in atlas.settlements_in_bbox(south, west, north, east):
        pt = Point(frame.to_xy(s.lat, s.lon))
        level, eta = None, None
        for hour, zone in enumerate(zones, start=1):
            if zone.covers(pt):
                level, eta = LEVELS[min(hour - 1, 2)], hour
                break
        if level is None and zones[-1].distance(pt) <= NEAR_KM:
            level = "near"
        if level is None:
            continue
        found.append(
            {
                **s.to_dict(),
                "level": level,
                "eta_hours": eta,
                "distance_km": round(front.distance(pt), 1),
            }
        )
    found.sort(key=lambda t: (LEVEL_RANK[t["level"]], t["distance_km"]))
    return found


def analyze(
    hotspots: list[Hotspot],
    history: list[Hotspot],
    weather_lookup: WeatherLookup,
    atlas: Atlas,
    now: datetime,
    source: str = "live",
    curing: float | None = None,
    notes: list[str] | None = None,
) -> dict:
    border = atlas._border.context.buffer(BORDER_MARGIN_DEG)
    usable = [
        h
        for h in hotspots
        if h.confidence != "low" and now - h.acquired <= timedelta(hours=48) and border.covers(Point(h.lon, h.lat))
    ]
    fires = [f for f in build_fires(usable, history) if now - f.last_seen <= timedelta(hours=ACTIVE_HOURS)]
    cure = curing if curing is not None else MONTHLY_CURING[now.month]

    wildfires = [f for f in fires if not f.industrial]
    series = weather_lookup([(*f.centroid, f.last_seen) for f in wildfires]) if wildfires else []

    out = []
    for fire in fires:
        lat, lon = fire.centroid
        region = atlas.region_of(lat, lon)
        item = {
            "id": fire.id,
            "lat": round(lat, 5),
            "lon": round(lon, 5),
            "region": region,
            "in_kazakhstan": atlas.in_kazakhstan(lat, lon),
            "first_seen": fire.first_seen.isoformat(),
            "last_seen": fire.last_seen.isoformat(),
            "age_hours": round((now - fire.last_seen).total_seconds() / 3600, 1),
            "hotspots": [h.to_dict() for h in fire.hotspots],
            "hotspot_count": len(fire.hotspots),
            "frp_mw": fire.frp,
            "area_km2": fire.area_km2,
            "industrial": fire.industrial,
            "cones": [],
            "threats": [],
            "steps": [],
            "level": "industrial" if fire.industrial else "none",
            "stopped_by": None,
        }
        if not fire.industrial:
            weather = series[wildfires.index(fire)] if series else []
            if weather:
                frame = LocalFrame(lat, lon)
                steps = hourly_steps(weather, cure)
                zones = cones([frame.to_xy(h.lat, h.lon) for h in fire.front], steps)
                threats = _threats(fire, frame, zones, atlas)
                item["steps"] = [
                    {
                        "hour": s.hour,
                        "at": (fire.last_seen + timedelta(hours=s.hour)).isoformat(),
                        "ros_kmh": round(s.ros_kmh, 2),
                        "lbr": round(s.lbr, 2),
                        "weather": s.weather.to_dict(),
                    }
                    for s in steps
                ]
                item["cones"] = [
                    {"hour": i, "at": (fire.last_seen + timedelta(hours=i)).isoformat(), "ring": _ring_latlon(frame, z)}
                    for i, z in enumerate(zones, start=1)
                ]
                stopped = all(s.ros_kmh == 0 for s in steps)
                if stopped:
                    item["stopped_by"] = "snow" if any(s.weather.snow_m >= SNOW_STOP_M for s in steps) else "fuel"
                    threats = [t for t in threats if t["level"] == "near"]
                item["threats"] = threats
                item["level"] = "none" if stopped or not threats else threats[0]["level"]
        out.append(item)

    out.sort(key=lambda f: (LEVEL_RANK[f["level"]], -f["frp_mw"]))
    counts = {lvl: sum(1 for f in out for t in f["threats"] if t["level"] == lvl) for lvl in LEVELS}
    return {
        "version": __version__,
        "source": source,
        "generated_at": now.isoformat(),
        "curing": cure,
        "horizon_hours": HORIZON_HOURS,
        "fires": out,
        "stats": {
            "fires": sum(1 for f in out if not f["industrial"]),
            "industrial": sum(1 for f in out if f["industrial"]),
            "hotspots": len(usable),
            "settlements_at_risk": counts,
        },
        "notes": notes or [],
    }
