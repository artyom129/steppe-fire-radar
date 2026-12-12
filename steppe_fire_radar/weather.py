"""Hourly weather at fire locations from Open-Meteo (free, no key)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import httpx2 as httpx

from .spread import Weather

URL = "https://api.open-meteo.com/v1/forecast"
VARS = "temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m,snow_depth"
CHUNK = 100

Series = dict[datetime, Weather]


def parse(payload: dict | list) -> list[Series]:
    items = payload if isinstance(payload, list) else [payload]
    out = []
    for item in items:
        h = item["hourly"]
        series: Series = {}
        for i, t in enumerate(h["time"]):
            values = [h[k][i] for k in VARS.split(",")]
            if any(v is None for v in values[:4]):
                continue
            temp, rh, ws, wd, snow = values
            stamp = datetime.fromisoformat(t).replace(tzinfo=UTC)
            series[stamp] = Weather(temp_c=temp, rh=rh, wind_kmh=ws, wind_from_deg=wd, snow_m=snow or 0.0)
        out.append(series)
    return out


def fetch(client: httpx.Client, points: list[tuple[float, float]]) -> list[Series]:
    out: list[Series] = []
    for i in range(0, len(points), CHUNK):
        chunk = points[i : i + CHUNK]
        r = client.get(
            URL,
            params={
                "latitude": ",".join(f"{p[0]:.3f}" for p in chunk),
                "longitude": ",".join(f"{p[1]:.3f}" for p in chunk),
                "hourly": VARS,
                "wind_speed_unit": "kmh",
                "timezone": "GMT",
                "past_hours": 48,
                "forecast_hours": 16,
            },
        )
        r.raise_for_status()
        out.extend(parse(r.json()))
    return out


def hours_after(series: Series, start: datetime, count: int = 12) -> list[Weather]:
    """Weather for each of the `count` hours following `start` (nearest available hour)."""
    if not series:
        return []
    stamps = sorted(series)
    base = start.replace(minute=0, second=0, microsecond=0)
    out = []
    for k in range(count):
        target = base + timedelta(hours=k + 1)
        nearest = min(stamps, key=lambda s: abs(s - target))
        out.append(series[nearest])
    return out
