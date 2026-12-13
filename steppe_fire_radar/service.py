"""Builds snapshots (live or demo) and keeps the latest ones in SQLite."""

from __future__ import annotations

import json
import os
import sqlite3
import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx2 as httpx

from . import __version__, demo, firms, weather
from .pipeline import analyze
from .places import Atlas

KEEP_SNAPSHOTS = 96


class Store:
    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        self._lock = threading.Lock()
        with self._connect() as db:
            db.execute(
                "create table if not exists snapshots ("
                " id integer primary key, source text not null, generated_at text not null, body text not null)"
            )

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=10)

    def save(self, snapshot: dict) -> None:
        with self._lock, self._connect() as db:
            db.execute(
                "insert into snapshots (source, generated_at, body) values (?, ?, ?)",
                (snapshot["source"], snapshot["generated_at"], json.dumps(snapshot, ensure_ascii=False)),
            )
            db.execute(
                "delete from snapshots where source = ? and id not in "
                "(select id from snapshots where source = ? order by id desc limit ?)",
                (snapshot["source"], snapshot["source"], KEEP_SNAPSHOTS),
            )

    def latest(self, source: str = "live") -> dict | None:
        with self._connect() as db:
            row = db.execute(
                "select body from snapshots where source = ? order by id desc limit 1", (source,)
            ).fetchone()
        return json.loads(row[0]) if row else None


def http_client() -> httpx.Client:
    return httpx.Client(
        timeout=httpx.Timeout(60, connect=15),
        headers={"User-Agent": f"steppe-fire-radar/{__version__}"},
        follow_redirects=True,
    )


class HistoryCache:
    """The multi-day file only feeds the flare filter, so it is refreshed every few hours."""

    def __init__(self, max_age: timedelta = timedelta(hours=6)) -> None:
        self.max_age = max_age
        self.fetched_at: datetime | None = None
        self.hotspots: list[firms.Hotspot] = []

    def get(self, client: httpx.Client, now: datetime, map_key: str | None) -> tuple[list[firms.Hotspot], list[str]]:
        if self.fetched_at and now - self.fetched_at < self.max_age:
            return self.hotspots, []
        hotspots, errors = firms.fetch(client, "7d", map_key)
        if not errors:
            self.hotspots, self.fetched_at = hotspots, now
        return (hotspots or self.hotspots), errors


def live_snapshot(
    atlas: Atlas,
    client: httpx.Client,
    now: datetime | None = None,
    history: HistoryCache | None = None,
    map_key: str | None = None,
    curing_lookup=None,
) -> dict:
    now = now or datetime.now(UTC)
    map_key = map_key if map_key is not None else os.environ.get("SFR_FIRMS_MAP_KEY") or None
    current, errors = firms.fetch(client, "48h", map_key)
    past, history_errors = (history or HistoryCache()).get(client, now, map_key)
    notes = [f"FIRMS source unavailable: {e}" for e in errors + history_errors]

    def lookup(points):
        try:
            series = weather.fetch(client, [(lat, lon) for lat, lon, _ in points])
        except httpx.HTTPError as exc:
            notes.append(f"Open-Meteo unavailable: {exc.__class__.__name__}")
            return [[] for _ in points]
        return [weather.hours_after(s, t) for s, (_, _, t) in zip(series, points, strict=True)]

    return analyze(current, past, lookup, atlas, now, source="live", notes=notes, curing_lookup=curing_lookup)


def demo_snapshot(atlas: Atlas) -> dict:
    current, history = demo.hotspots()
    return analyze(
        current,
        history,
        demo.weather_lookup,
        atlas,
        demo.DEMO_NOW,
        source="demo",
        notes=["Demo scenario: real places, synthetic fires and weather."],
    )
