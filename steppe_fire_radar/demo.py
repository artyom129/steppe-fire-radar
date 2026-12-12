"""Synthetic demo scenario, clearly labelled as such in the API and the UI.

Live data in winter often has no fires at all, so the demo shows what the radar does
on a hot, windy August afternoon. The places are real; the fires and the weather are not.
"""

from __future__ import annotations

import math
import random
from datetime import UTC, datetime, timedelta

from .firms import Hotspot
from .spread import Weather

DEMO_NOW = datetime(2026, 8, 21, 11, 40, tzinfo=UTC)

# (name, lat, lon, radius_km, pixels, weather)
SCENARIO = [
    ("Abay steppe, south-west of Ayagoz", 47.80, 80.12, 2.2, 38, Weather(33.0, 14.0, 34.0, 235.0)),
    ("Kostanay steppe", 52.55, 64.30, 1.0, 12, Weather(27.0, 30.0, 12.0, 290.0)),
    ("Ulytau, slow backing fire", 48.40, 67.10, 0.7, 7, Weather(29.0, 25.0, 4.0, 180.0)),
]
# A persistent heat source: detected on several days, so the radar labels it industrial.
FLARE = (46.12, 53.42)


def hotspots(now: datetime = DEMO_NOW) -> tuple[list[Hotspot], list[Hotspot]]:
    rng = random.Random(20260821)
    current: list[Hotspot] = []
    for _, lat, lon, radius, n, _w in SCENARIO:
        for k in range(n):
            ang = rng.uniform(0, 2 * math.pi)
            r = radius * math.sqrt(rng.random())
            dlat = r * math.cos(ang) / 111.2
            dlon = r * math.sin(ang) / (111.2 * math.cos(math.radians(lat)))
            when = now - timedelta(minutes=50) if k % 3 else now - timedelta(hours=12, minutes=20)
            current.append(
                Hotspot(lat + dlat, lon + dlon, when, "N20" if k % 2 else "N21", "nominal", rng.uniform(4, 60), "D")
            )
    history = []
    for day in range(5):
        when = now - timedelta(days=day, hours=1)
        flare = Hotspot(FLARE[0], FLARE[1], when, "N20", "high", 85.0, "N")
        history.append(flare)
        if day == 0:
            current.append(flare)
    return current, history


def weather_lookup(points):
    """Fixed weather: the scenario's own conditions for the nearest scenario fire."""
    out = []
    for lat, lon, _t in points:
        nearest = min(SCENARIO, key=lambda s: (s[1] - lat) ** 2 + (s[2] - lon) ** 2)
        w = nearest[5]
        # afternoon heat, then the wind eases and the air gets moister towards the evening
        hours = []
        for k in range(12):
            ease = max(0.0, (k - 4) / 8)
            hours.append(
                Weather(
                    w.temp_c - 6 * ease,
                    min(90, w.rh + 25 * ease),
                    w.wind_kmh * (1 - 0.4 * ease),
                    w.wind_from_deg + 3 * k,
                )
            )
        out.append(hours)
    return out
