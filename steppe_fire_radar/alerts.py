"""Is a given point in a fire's way? Works on a snapshot, for villages and for any dropped pin."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from shapely.geometry import MultiPoint, MultiPolygon, Point, Polygon

from .geo import LocalFrame, vector_to_bearing
from .pipeline import LEVEL_RANK, NEAR_KM, ZONE_LEVELS

# Kazakhstan has used a single time zone, UTC+5, since 1 March 2024.
KZ_TZ = timezone(timedelta(hours=5))
WATCH_KM = 50.0  # /status lists fires up to this distance


@dataclass(frozen=True)
class PointStatus:
    fire_id: str
    level: str  # critical | high | watch | near | far
    eta_hours: int | None
    eta_at: datetime | None
    distance_km: float
    bearing_from_point: float  # where the fire is, seen from the point
    spread_bearing: float | None
    ros_kmh: float | None
    region: dict | None
    hotspots: int

    @property
    def rank(self) -> int:
        return LEVEL_RANK.get(self.level, 20)

    def to_dict(self) -> dict:
        return {
            "fire_id": self.fire_id,
            "level": self.level,
            "eta_hours": self.eta_hours,
            "eta_at": self.eta_at.isoformat() if self.eta_at else None,
            "distance_km": self.distance_km,
            "bearing_from_point": round(self.bearing_from_point),
            "spread_bearing": None if self.spread_bearing is None else round(self.spread_bearing),
            "ros_kmh": self.ros_kmh,
            "region": self.region,
            "hotspots": self.hotspots,
        }


def _polygon(frame: LocalFrame, ring: list[list[float]]) -> Polygon:
    return Polygon([frame.to_xy(lat, lon) for lon, lat in ring])


def _zone(frame: LocalFrame, cone: dict):
    """Outer rings only: a town or lake inside the zone is still in the fire's way."""
    parts = [_polygon(frame, p[0]) for p in cone.get("polygons") or []]
    if not parts:
        return _polygon(frame, cone["ring"])
    return parts[0] if len(parts) == 1 else MultiPolygon(parts)


def check_point(snapshot: dict, lat: float, lon: float, radius_km: float = WATCH_KM) -> list[PointStatus]:
    """Every active wildfire within `radius_km`, most dangerous first."""
    out = []
    for fire in snapshot["fires"]:
        if fire["industrial"]:
            continue
        frame = LocalFrame(fire["lat"], fire["lon"])
        pt = Point(frame.to_xy(lat, lon))
        front = MultiPoint([frame.to_xy(h["lat"], h["lon"]) for h in fire["hotspots"]]).convex_hull
        distance = front.distance(pt)
        if distance > radius_km:
            continue
        level, eta = "far", None
        running = bool(fire["cones"]) and not fire.get("stopped_by")
        if running:
            zones = [_zone(frame, c) for c in fire["cones"]]
            for level_name, cone, zone in zip(ZONE_LEVELS, fire["cones"], zones, strict=False):
                if zone.covers(pt):
                    level, eta = level_name, cone["hour"]
                    break
            if level == "far" and zones[-1].distance(pt) <= NEAR_KM:
                level = "near"
        elif distance <= NEAR_KM:
            level = "near"
        x, y = pt.x, pt.y
        step = fire["steps"][0] if fire["steps"] else None
        out.append(
            PointStatus(
                fire_id=fire["id"],
                level=level,
                eta_hours=eta,
                eta_at=datetime.fromisoformat(fire["last_seen"]) + timedelta(hours=eta) if eta else None,
                distance_km=round(distance, 1),
                bearing_from_point=vector_to_bearing(-x, -y) if (x or y) else 0.0,
                spread_bearing=(step["weather"]["wind_from_deg"] + 180) % 360 if step and running else None,
                ros_kmh=step["ros_kmh"] if step and running else None,
                region=fire["region"],
                hotspots=fire["hotspot_count"],
            )
        )
    out.sort(key=lambda s: (s.rank, s.distance_km))
    return out


COMPASS = {
    "ru": ["север", "северо-восток", "восток", "юго-восток", "юг", "юго-запад", "запад", "северо-запад"],
    "kk": [
        "солтүстік",
        "солтүстік-шығыс",
        "шығыс",
        "оңтүстік-шығыс",
        "оңтүстік",
        "оңтүстік-батыс",
        "батыс",
        "солтүстік-батыс",
    ],
    "en": ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"],
}


# "where is it": Russian needs the dative ("к западу от вас"), not the direction ("на запад")
SIDE = {
    "ru": [
        "к северу",
        "к северо-востоку",
        "к востоку",
        "к юго-востоку",
        "к югу",
        "к юго-западу",
        "к западу",
        "к северо-западу",
    ],
    "kk": [f"{w} жақта" for w in COMPASS["kk"]],
    "en": [f"to the {w}" for w in COMPASS["en"]],
}


def _octant(bearing: float) -> int:
    return int(math.floor((bearing % 360) / 45 + 0.5)) % 8


def compass(bearing: float, lang: str) -> str:
    """Direction of movement: на восток / шығыс / east."""
    return COMPASS[lang][_octant(bearing)]


def side(bearing: float, lang: str) -> str:
    """Where something is: к западу / батыс жақта / to the west."""
    return SIDE[lang][_octant(bearing)]
