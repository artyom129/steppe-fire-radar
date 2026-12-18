"""Hotspots + weather -> fires with spread cones and settlements at risk."""

from __future__ import annotations

import math
from collections.abc import Callable
from datetime import datetime, timedelta

import numpy as np
from shapely.geometry import MultiPoint, MultiPolygon, Point, Polygon

from . import __version__, gridspread
from . import landcover as lc
from .cluster import Fire, build_fires
from .firms import Hotspot
from .geo import LocalFrame
from .greenness import CuringLookup
from .places import Atlas
from .spread import MONTHLY_CURING, SNOW_STOP_M, Weather, cones, hourly_steps

# Zones are drawn at these hours. VIIRS passes over Kazakhstan come in a morning and a night
# cluster about 11 hours apart, so the forecast has to reach the next pass: hence 12 hours.
HORIZONS = (1, 3, 6, 12)
HORIZON_HOURS = HORIZONS[-1]
ZONE_LEVELS = ("critical", "high", "watch", "later")
ACTIVE_HOURS = 24
NEAR_KM = 10.0
BORDER_MARGIN_DEG = 0.2
LEVELS = [*ZONE_LEVELS, "near"]
LEVEL_RANK = {name: i for i, name in enumerate(LEVELS)} | {"none": 9, "industrial": 10}

MAX_REACH_KM = 200.0
WeatherLookup = Callable[[list[tuple[float, float, datetime]]], list[list[Weather]]]
# curing for every cell of a grid: (latitudes, longitudes, time) -> 2D array with NaN where unknown
CuringField = Callable[[np.ndarray, np.ndarray, datetime], "np.ndarray | None"]


def _coords(frame: LocalFrame, coords) -> list[list[float]]:
    out = []
    for x, y in coords:
        lat, lon = frame.to_latlon(x, y)
        out.append([round(lon, 4), round(lat, 4)])
    return out


def _parts(shape: Polygon | MultiPolygon) -> list[Polygon]:
    return [p for p in getattr(shape, "geoms", [shape]) if isinstance(p, Polygon) and not p.is_empty]


def _filled(shape: Polygon | MultiPolygon) -> Polygon | MultiPolygon:
    """The zone without holes: a town or lake the fire runs around is still in its way."""
    parts = [Polygon(p.exterior) for p in _parts(shape)]
    return parts[0] if len(parts) == 1 else MultiPolygon(parts)


def _ring_latlon(frame: LocalFrame, poly: Polygon | MultiPolygon) -> list[list[float]]:
    """Outer ring of the largest part (older clients draw only this)."""
    biggest = max(_parts(poly), key=lambda p: p.area)
    return _coords(frame, biggest.simplify(0.05).exterior.coords)  # 50 m is far below the model's precision


def _polygons_latlon(frame: LocalFrame, shape: Polygon | MultiPolygon) -> list[list[list[list[float]]]]:
    """GeoJSON MultiPolygon coordinates: every part with its holes (lakes, towns, fire breaks)."""
    out = []
    for part in _parts(shape.simplify(0.1)):
        holes = [_coords(frame, h.coords) for h in part.interiors if Polygon(h).area >= 0.5]
        out.append([_coords(frame, part.exterior.coords), *holes])
    return out


def settlement_radius_km(population: int) -> float:
    """Rough built-up radius around a settlement's point: the fire threatens it at the edge, not the centre.

    0.7 km for a village (or unknown size), ~1.2 km at 1,000 people, ~3.6 km at 33,000, at most 8 km.
    """
    return min(8.0, 0.7 + 0.5 * math.sqrt(max(0, population) / 1000))


def _threats(fire: Fire, frame: LocalFrame, zones: list[Polygon], atlas: Atlas, horizons=HORIZONS) -> list[dict]:
    outer = zones[-1].buffer(NEAR_KM)
    minx, miny, maxx, maxy = outer.bounds
    south, west = frame.to_latlon(minx, miny)
    north, east = frame.to_latlon(maxx, maxy)
    front = MultiPoint([frame.to_xy(h.lat, h.lon) for h in fire.front]).convex_hull
    found = []
    for s in atlas.settlements_in_bbox(south, west, north, east):
        pt = Point(frame.to_xy(s.lat, s.lon))
        reach = settlement_radius_km(s.population)
        level, eta = None, None
        for level_name, hour, zone in zip(ZONE_LEVELS, horizons, zones, strict=False):
            if zone.distance(pt) <= reach:
                level, eta = level_name, hour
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


def _grid_zones(
    grid: lc.LandCover,
    frame: LocalFrame,
    front: list[tuple[float, float]],
    weather: list[Weather],
    curing: float,
    horizons: tuple[int, ...],
    curing_field: CuringField | None,
    when: datetime,
    breaks: bool = True,
) -> tuple[list[Polygon | MultiPolygon], dict[str, int]]:
    head, _, _ = gridspread.hourly_tables(weather)
    reach = min(MAX_REACH_KM, gridspread.max_reach_km(head, len(weather))) + 3.0
    lats = [p[0] for p in front]
    lons = [p[1] for p in front]
    dlat = reach / 111.195
    dlon = reach / (111.195 * math.cos(math.radians(sum(lats) / len(lats))))
    window = grid.window(min(lats) - dlat, min(lons) - dlon, max(lats) + dlat, max(lons) + dlon)
    cure: np.ndarray | float = curing
    if curing_field is not None:
        field = curing_field(window.lat_centers(), window.lon_centers(), when)
        if field is not None:
            cure = np.where(np.isnan(field), curing, field)
    spread = gridspread.simulate(window, front, weather, cure, horizons[-1], breaks=breaks)
    seed = MultiPoint([frame.to_xy(*p) for p in front]).convex_hull.buffer(0.2)
    zones = [z.union(seed) for z in gridspread.zones(spread, list(horizons), frame)]
    return zones, spread.cover_mix(horizons[-1])


def analyze(
    hotspots: list[Hotspot],
    history: list[Hotspot],
    weather_lookup: WeatherLookup,
    atlas: Atlas,
    now: datetime,
    source: str = "live",
    curing: float | None = None,
    notes: list[str] | None = None,
    horizons: tuple[int, ...] = HORIZONS,
    curing_lookup: CuringLookup | None = None,
    curing_field: CuringField | None = None,
    landcover: lc.LandCover | None | bool = True,
    breaks: bool = True,
) -> dict:
    cover_grid = lc.default() if landcover is True else (landcover or None)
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
            "curing": None,
            "curing_source": None,
            "curing_image": None,
            "model": None,
            "cover": None,
            "cover_mix": {},
        }
        if not fire.industrial:
            weather = list(series[wildfires.index(fire)]) if series else []
            if weather:
                # beyond the forecast we have, keep the last known hour (persistence)
                weather += [weather[-1]] * (horizons[-1] - len(weather))
                frame = LocalFrame(lat, lon)
                fire_cure, cure_from, image = cure, "fixed" if curing is not None else "calendar", None
                if curing is None and curing_lookup is not None:
                    found = curing_lookup(lat, lon, fire.last_seen)
                    if found is not None:
                        fire_cure, image = found
                        cure_from = "satellite"
                item["curing"], item["curing_source"], item["curing_image"] = fire_cure, cure_from, image
                hours = horizons[-1]
                front = [(h.lat, h.lon) for h in fire.front]
                if cover_grid is not None:
                    cover = cover_grid.cover_at(lat, lon)
                    steps = gridspread.steps_for_cover(weather[:hours], fire_cure, cover)
                    zones, mix = _grid_zones(
                        cover_grid,
                        frame,
                        front,
                        weather[:hours],
                        fire_cure,
                        horizons,
                        curing_field,
                        fire.last_seen,
                        breaks,
                    )
                    item["model"], item["cover"], item["cover_mix"] = "landcover", lc.COVER[cover], mix
                else:
                    steps = hourly_steps(weather[:hours], fire_cure)
                    zones = cones([frame.to_xy(*p) for p in front], steps, keep=set(horizons))
                    item["model"] = "ellipse"
                threats = _threats(fire, frame, [_filled(z) for z in zones], atlas, horizons)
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
                    {
                        "hour": h,
                        "at": (fire.last_seen + timedelta(hours=h)).isoformat(),
                        "ring": _ring_latlon(frame, z),
                        "polygons": _polygons_latlon(frame, z),
                    }
                    for h, z in zip(horizons, zones, strict=True)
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
        "horizon_hours": horizons[-1],
        "horizons": list(horizons),
        "fires": out,
        "stats": {
            "fires": sum(1 for f in out if not f["industrial"]),
            "industrial": sum(1 for f in out if f["industrial"]),
            "hotspots": len(usable),
            "settlements_at_risk": counts,
        },
        "notes": notes or [],
    }
