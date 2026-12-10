"""Grass fire spread: the CSIRO grassland model and its elliptical fire shape.

Sources:
  * Cheney N.P., Gould J.S., Catchpole W.R. (1998) Prediction of fire spread in grasslands.
    Int. J. Wildland Fire 8(1): 1-13. Head fire rate of spread, moisture function.
  * Cruz M.G. et al. (2015) curing function, as used in the CSIRO Spark model library.
  * McArthur A.G. (1966) dead grass fuel moisture from temperature and humidity.
  * Taylor (1997) length-to-breadth ratio curve fit, as used in CSIRO Spark.

The model was fitted on Australian grasslands. Kazakh steppe is a similar fuel (continuous
dry grass), but every number here is an estimate, not a replacement for emergency services.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from shapely.geometry import MultiPoint, Polygon
from shapely.ops import unary_union

from .geo import bearing_vector

# Pasture classes from Cheney et al. (1998): (backing slow, backing fast, wind slow, wind fast)
PASTURE = {
    "eaten_out": (0.027, 0.55, 0.1045, 0.3575),
    "grazed": (0.054, 1.1, 0.209, 0.715),
    "natural": (0.054, 1.4, 0.269, 0.838),
}

# Share of dead (cured) grass by month for Kazakh steppe. Dead grass from last season
# stays fully cured through winter and early spring (the spring fire season); green-up
# drops curing in May-June; by August the steppe is dry again. Snow cover stops spread.
MONTHLY_CURING = {1: 100, 2: 100, 3: 95, 4: 85, 5: 55, 6: 60, 7: 80, 8: 95, 9: 100, 10: 100, 11: 100, 12: 100}
SNOW_STOP_M = 0.02


def fuel_moisture(temp_c: float, rh: float) -> float:
    """McArthur (1966) dead grass moisture content, %."""
    return max(2.0, 9.58 - 0.205 * temp_c + 0.138 * rh)


def moisture_coeff(m: float, wind_kmh: float) -> float:
    if m <= 12:
        return math.exp(-0.108 * m)
    if wind_kmh <= 10:
        return max(0.0, 0.684 - 0.0342 * m)
    return max(0.0, 0.547 - 0.0228 * m)


def curing_coeff(curing: float) -> float:
    if curing < 20:
        return 0.0
    return 1.036 / (1 + 103.989 * math.exp(-0.0996 * (curing - 20)))


def head_ros_kmh(wind_kmh: float, temp_c: float, rh: float, curing: float, pasture: str = "natural") -> float:
    """Head fire rate of spread in km/h."""
    back_slow, back_fast, wind_slow, wind_fast = PASTURE[pasture]
    if wind_kmh < 5:
        base = back_slow + wind_slow * wind_kmh
    else:
        base = back_fast + wind_fast * (wind_kmh - 5) ** 0.844
    return base * moisture_coeff(fuel_moisture(temp_c, rh), wind_kmh) * curing_coeff(curing)


def length_to_breadth(wind_kmh: float) -> float:
    return 1.0 if wind_kmh < 5 else max(1.0, 1.1 * wind_kmh**0.464)


def backing_ratio(lbr: float) -> float:
    cc = math.sqrt(max(0.0, 1 - lbr**-2))
    return (1 - cc) / (1 + cc)


@dataclass(frozen=True)
class Weather:
    temp_c: float
    rh: float
    wind_kmh: float
    wind_from_deg: float  # meteorological: where the wind blows from
    snow_m: float = 0.0

    @property
    def spread_bearing(self) -> float:
        return (self.wind_from_deg + 180) % 360

    def to_dict(self) -> dict:
        return {
            "temp_c": round(self.temp_c, 1),
            "rh": round(self.rh),
            "wind_kmh": round(self.wind_kmh, 1),
            "wind_from_deg": round(self.wind_from_deg),
            "snow_m": round(self.snow_m, 3),
        }


@dataclass(frozen=True)
class Step:
    hour: int
    weather: Weather
    ros_kmh: float
    lbr: float


def hourly_steps(weather: list[Weather], curing: float, pasture: str = "natural") -> list[Step]:
    steps = []
    for i, w in enumerate(weather, start=1):
        ros = 0.0 if w.snow_m >= SNOW_STOP_M else head_ros_kmh(w.wind_kmh, w.temp_c, w.rh, curing, pasture)
        steps.append(Step(hour=i, weather=w, ros_kmh=ros, lbr=length_to_breadth(w.wind_kmh)))
    return steps


def ellipse(head_km: float, bearing_deg: float, lbr: float, n: int = 48) -> Polygon:
    """Fire area grown from a point at the origin: rear focus at ignition, head downwind."""
    back_km = head_km * backing_ratio(lbr)
    a = (head_km + back_km) / 2
    b = a / lbr
    offset = (head_km - back_km) / 2
    ux, uy = bearing_vector(bearing_deg)
    px, py = uy, -ux  # perpendicular
    pts = []
    for k in range(n):
        t = 2 * math.pi * k / n
        along = offset + a * math.cos(t)
        across = b * math.sin(t)
        pts.append((ux * along + px * across, uy * along + py * across))
    return Polygon(pts)


def cones(front_xy: list[tuple[float, float]], steps: list[Step], min_km: float = 0.2) -> list[Polygon]:
    """Cumulative spread zones after each hour, grown from the fire front.

    Each hour uses its own wind: the head distance accumulates, the direction is the
    rate-weighted mean of the hourly spread bearings, the shape uses the mean wind.
    The convex hull of the front plus an ellipse at each hull vertex equals the
    Minkowski sum of the (convex) front with the ellipse.
    """
    hull = MultiPoint(front_xy).convex_hull
    vertices = list(hull.exterior.coords) if isinstance(hull, Polygon) else list(MultiPoint(front_xy).geoms)
    vertices = [(p[0], p[1]) if isinstance(p, tuple) else (p.x, p.y) for p in vertices]
    out = []
    dist = vx = vy = wind_sum = 0.0
    for i, s in enumerate(steps, start=1):
        dist += s.ros_kmh
        ux, uy = bearing_vector(s.weather.spread_bearing)
        vx += ux * s.ros_kmh
        vy += uy * s.ros_kmh
        wind_sum += s.weather.wind_kmh
        bearing = math.degrees(math.atan2(vx, vy)) % 360 if (vx or vy) else s.weather.spread_bearing
        head = max(dist, min_km)
        shape = ellipse(head, bearing, length_to_breadth(wind_sum / i))
        parts = [hull.buffer(0.05)] + [_translate(shape, x, y) for x, y in vertices]
        out.append(unary_union(parts).convex_hull)
    return out


def _translate(poly: Polygon, dx: float, dy: float) -> Polygon:
    return Polygon([(x + dx, y + dy) for x, y in poly.exterior.coords])
