"""Small geodesy helpers. Distances in kilometres, angles in degrees."""

from __future__ import annotations

import math

EARTH_KM = 6371.0088


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_KM * math.asin(min(1.0, math.sqrt(a)))


class LocalFrame:
    """Equirectangular projection around an origin; accurate to well under 1% within ~100 km."""

    def __init__(self, lat0: float, lon0: float) -> None:
        self.lat0 = lat0
        self.lon0 = lon0
        self.kx = math.radians(1) * EARTH_KM * math.cos(math.radians(lat0))
        self.ky = math.radians(1) * EARTH_KM

    def to_xy(self, lat: float, lon: float) -> tuple[float, float]:
        return (lon - self.lon0) * self.kx, (lat - self.lat0) * self.ky

    def to_latlon(self, x: float, y: float) -> tuple[float, float]:
        return self.lat0 + y / self.ky, self.lon0 + x / self.kx


def bearing_vector(bearing_deg: float) -> tuple[float, float]:
    """Unit (east, north) vector for a compass bearing."""
    r = math.radians(bearing_deg)
    return math.sin(r), math.cos(r)


def vector_to_bearing(x: float, y: float) -> float:
    return math.degrees(math.atan2(x, y)) % 360
