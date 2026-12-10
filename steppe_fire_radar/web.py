"""FastAPI app: the map page and a small JSON API."""

from __future__ import annotations

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import __version__, service
from .places import Atlas

log = logging.getLogger("steppe_fire_radar")
STATIC = Path(__file__).resolve().parent / "static"


@dataclass
class Settings:
    db_path: str = field(default_factory=lambda: os.environ.get("SFR_DB", "radar.db"))
    live: bool = field(default_factory=lambda: os.environ.get("SFR_LIVE", "1") != "0")
    refresh_minutes: float = field(default_factory=lambda: float(os.environ.get("SFR_REFRESH_MINUTES", "15")))


def create_app(settings: Settings | None = None, atlas: Atlas | None = None) -> FastAPI:
    settings = settings or Settings()
    atlas = atlas or Atlas()
    store = service.Store(settings.db_path)
    state = {"last_error": None, "last_attempt": None}
    history = service.HistoryCache()

    def refresh_once() -> None:
        state["last_attempt"] = datetime.now(UTC).isoformat()
        try:
            with service.http_client() as client:
                store.save(service.live_snapshot(atlas, client, history=history))
            state["last_error"] = None
        except Exception as exc:  # keep serving the previous snapshot
            state["last_error"] = exc.__class__.__name__
            log.exception("live refresh failed")

    async def refresher() -> None:
        while True:
            await asyncio.to_thread(refresh_once)
            await asyncio.sleep(settings.refresh_minutes * 60)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        store.save(service.demo_snapshot(atlas))
        task = asyncio.create_task(refresher()) if settings.live else None
        yield
        if task:
            task.cancel()

    app = FastAPI(title="Steppe Fire Radar", version=__version__, lifespan=lifespan)
    app.state.store = store
    app.state.refresh_once = refresh_once

    @app.middleware("http")
    async def headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        return response

    def snapshot(source: str) -> dict:
        snap = store.latest(source)
        if snap is None:
            raise HTTPException(503, detail="The first satellite download is still running. Try again in a minute.")
        return snap

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(STATIC / "index.html")

    @app.get("/api/snapshot")
    def get_snapshot(source: str = Query("live", pattern="^(live|demo)$")) -> JSONResponse:
        return JSONResponse(snapshot(source), headers={"Cache-Control": "no-cache"})

    @app.get("/api/fires/{fire_id}")
    def get_fire(fire_id: str, source: str = Query("live", pattern="^(live|demo)$")) -> dict:
        for fire in snapshot(source)["fires"]:
            if fire["id"] == fire_id:
                return fire
        raise HTTPException(404, detail="No fire with this id in the latest snapshot.")

    @app.get("/api/regions")
    def regions() -> JSONResponse:
        return JSONResponse(atlas.regions_geojson, headers={"Cache-Control": "public, max-age=86400"})

    @app.get("/api/border")
    def border() -> JSONResponse:
        return JSONResponse(atlas.border_geojson, headers={"Cache-Control": "public, max-age=86400"})

    @app.get("/api/health")
    def health() -> dict:
        live = store.latest("live")
        return {
            "status": "ok",
            "version": __version__,
            "live_enabled": settings.live,
            "live_generated_at": live["generated_at"] if live else None,
            "last_attempt": state["last_attempt"],
            "last_error": state["last_error"],
        }

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app
