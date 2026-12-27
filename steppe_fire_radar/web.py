"""FastAPI app: the map page and a small JSON API."""

from __future__ import annotations

import asyncio
import logging
import os
import re
import threading
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from . import __version__, offline, replay, season, service
from .alerts import check_point
from .bot import Bot, BotStore, TelegramAPI
from .greenness import LiveGreenness
from .places import Atlas

log = logging.getLogger("steppe_fire_radar")
STATIC = Path(__file__).resolve().parent / "static"


@dataclass
class Settings:
    db_path: str = field(default_factory=lambda: os.environ.get("SFR_DB", "radar.db"))
    live: bool = field(default_factory=lambda: os.environ.get("SFR_LIVE", "1") != "0")
    refresh_minutes: float = field(default_factory=lambda: float(os.environ.get("SFR_REFRESH_MINUTES", "15")))
    telegram_token: str = field(default_factory=lambda: os.environ.get("SFR_TELEGRAM_TOKEN", ""))
    telegram_api: str = field(default_factory=lambda: os.environ.get("SFR_TELEGRAM_API", "https://api.telegram.org"))
    telegram_bot: str = field(default_factory=lambda: os.environ.get("SFR_TELEGRAM_BOT", ""))
    public_url: str = field(default_factory=lambda: os.environ.get("SFR_PUBLIC_URL", "http://127.0.0.1:8000"))
    replay: bool = field(default_factory=lambda: os.environ.get("SFR_REPLAY", "1") != "0")
    greenness: bool = field(default_factory=lambda: os.environ.get("SFR_GREENNESS", "1") != "0")
    season: bool = field(default_factory=lambda: os.environ.get("SFR_SEASON", "1") != "0")


def create_app(settings: Settings | None = None, atlas: Atlas | None = None) -> FastAPI:
    settings = settings or Settings()
    atlas = atlas or Atlas()
    store = service.Store(settings.db_path)
    state = {"last_error": None, "last_attempt": None}
    history = service.HistoryCache()
    greenness = LiveGreenness(settings.db_path, service.http_client) if settings.live and settings.greenness else None
    bot = (
        Bot(
            TelegramAPI(settings.telegram_token, base_url=settings.telegram_api),
            BotStore(settings.db_path),
            atlas,
            store.latest,
            settings.public_url,
        )
        if settings.telegram_token
        else None
    )

    def refresh_once() -> None:
        state["last_attempt"] = datetime.now(UTC).isoformat()
        try:
            with service.http_client() as client:
                snap = service.live_snapshot(
                    atlas, client, history=history, curing_lookup=greenness.lookup if greenness else None
                )
            store.save(snap)
            state["last_error"] = None
            if bot:
                state["alerts_sent"] = state.get("alerts_sent", 0) + bot.dispatch(snap)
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
        threading.Thread(target=offline.ground, name="ground", daemon=True).start()
        task = asyncio.create_task(refresher()) if settings.live else None
        if bot:
            threading.Thread(target=bot.run_forever, name="telegram-bot", daemon=True).start()
        if settings.replay:
            threading.Thread(target=replay.report, args=(atlas,), name="replay", daemon=True).start()
        if settings.season:
            for year in season.years()[-1:]:
                threading.Thread(target=season.report, args=(atlas, year), name="season", daemon=True).start()
        if greenness:
            threading.Thread(target=greenness.run_forever, name="greenness", daemon=True).start()
        yield
        if task:
            task.cancel()
        if bot:
            bot.stop()

    app = FastAPI(title="Steppe Fire Radar", version=__version__, lifespan=lifespan)
    app.state.store = store
    app.state.refresh_once = refresh_once
    app.state.bot = bot
    app.add_middleware(GZipMiddleware, minimum_size=2048)

    @app.middleware("http")
    async def headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        # OSM tile servers block browser requests that carry no Referer
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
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

    @app.get("/api/check")
    def check(
        lat: float = Query(..., ge=35, le=60),
        lon: float = Query(..., ge=40, le=95),
        source: str = Query("live", pattern="^(live|demo)$"),
    ) -> dict:
        """Is fire heading for this point? Every wildfire within 50 km, most dangerous first."""
        snap = snapshot(source)
        fires = [s.to_dict() for s in check_point(snap, lat, lon)]
        return {
            "generated_at": snap["generated_at"],
            "source": source,
            "level": fires[0]["level"] if fires else "none",
            "fires": fires,
        }

    @app.get("/api/config")
    def config() -> dict:
        name = (settings.telegram_bot or "").lstrip("@")
        username = name if re.fullmatch(r"[A-Za-z0-9_]{5,32}", name) else None
        return {
            "version": __version__,
            "telegram_bot": username if bot else None,
            "season_years": season.years() if settings.season else [],
        }

    @app.get("/api/replay")
    def get_replay() -> JSONResponse:
        if not settings.replay:
            raise HTTPException(404, detail="Replay is turned off on this server.")
        if replay.report.cache_info().currsize == 0:
            raise HTTPException(503, detail="The replay is still being computed. Try again in a minute.")
        return JSONResponse(replay.report(atlas), headers={"Cache-Control": "public, max-age=3600"})

    @app.get("/api/season")
    def get_season(year: int | None = Query(None, ge=2012, le=2100)) -> JSONResponse:
        """Season statistics and a day-by-day time-lapse of one year, the latest bundled one by default."""
        available = season.years() if settings.season else []
        if not available:
            raise HTTPException(404, detail="Season statistics are turned off on this server.")
        year = year or available[-1]
        if year not in available:
            raise HTTPException(404, detail=f"No season data for {year}. Available: {available}.")
        return JSONResponse(season.report(atlas, year), headers={"Cache-Control": "public, max-age=86400"})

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
            "telegram_bot": bool(bot),
            "alerts_sent": state.get("alerts_sent", 0),
        }

    @app.get("/sw.js", include_in_schema=False)
    def service_worker() -> Response:
        # served from the root so that it controls the whole site; browsers re-check it on every visit
        return Response(offline.service_worker(), media_type="text/javascript", headers={"Cache-Control": "no-cache"})

    @app.get("/manifest.webmanifest", include_in_schema=False)
    def manifest() -> JSONResponse:
        return JSONResponse(offline.MANIFEST, media_type="application/manifest+json")

    @app.get("/api/offline/ground")
    def offline_ground() -> Response:
        """Land cover, then fire breaks: one byte per cell, rows north to south, gzipped. Sizes are in X-Grid-*."""
        found = offline.ground()
        if found is None:
            raise HTTPException(404, detail="This server has no land cover grid.")
        body, headers = found
        # already gzipped as a file, so the middleware must not compress it again
        headers = {**headers, "Content-Encoding": "identity", "Cache-Control": "public, max-age=86400"}
        return Response(body, media_type="application/gzip", headers=headers)

    @app.get("/api/offline/roads")
    def offline_roads() -> Response:
        """Roads between junctions, gzipped: a JSON header with the list of arrays, then the arrays."""
        body = offline.roads()
        if body is None:
            raise HTTPException(404, detail="This server has no road network.")
        headers = {"Content-Encoding": "identity", "Cache-Control": "public, max-age=86400"}
        return Response(body, media_type="application/gzip", headers=headers)

    @app.get("/api/offline/places")
    def offline_places() -> JSONResponse:
        """Every settlement in Kazakhstan as compact rows."""
        return JSONResponse(offline.places(atlas), headers={"Cache-Control": "public, max-age=86400"})

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app
