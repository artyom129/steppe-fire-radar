import gzip
import json
import re

import numpy as np
import pytest
from fastapi.testclient import TestClient

from steppe_fire_radar import landcover
from steppe_fire_radar.web import Settings, create_app


@pytest.fixture
def client(tmp_path, atlas):
    app = create_app(Settings(db_path=str(tmp_path / "t.db"), live=False, replay=False, season=False), atlas)
    with TestClient(app) as c:
        yield c


def test_page_and_static(client):
    r = client.get("/")
    assert r.status_code == 200 and "Steppe Fire Radar" in r.text
    assert r.headers["x-frame-options"] == "DENY"
    assert client.get("/static/app.js").status_code == 200


def test_demo_snapshot_and_fire(client):
    snap = client.get("/api/snapshot", params={"source": "demo"}).json()
    fire_id = snap["fires"][0]["id"]
    fire = client.get(f"/api/fires/{fire_id}", params={"source": "demo"}).json()
    assert fire["level"] == "critical"
    assert client.get("/api/fires/nope", params={"source": "demo"}).status_code == 404


def test_live_before_first_download_is_503(client):
    r = client.get("/api/snapshot")
    assert r.status_code == 503
    assert "still running" in r.json()["detail"]


def test_bad_source_rejected(client):
    assert client.get("/api/snapshot", params={"source": "x"}).status_code == 422


def test_geo_and_health(client):
    assert len(client.get("/api/regions").json()["features"]) == 20
    assert client.get("/api/border").json()["type"] == "Feature"
    h = client.get("/api/health").json()
    assert h["status"] == "ok" and h["live_enabled"] is False


def test_check_point_api(client):
    r = client.get("/api/check", params={"lat": 52.55, "lon": 64.31, "source": "demo"}).json()
    assert r["level"] == "critical"
    assert r["fires"][0]["eta_hours"] == 1
    calm = client.get("/api/check", params={"lat": 43.25, "lon": 76.9, "source": "demo"}).json()
    assert calm == {**calm, "level": "none", "fires": []}
    assert client.get("/api/check", params={"lat": 10, "lon": 70}).status_code == 422


def test_config_without_bot(client):
    assert client.get("/api/config").json()["telegram_bot"] is None


def test_config_with_bot_name(tmp_path, atlas):
    settings = Settings(
        db_path=str(tmp_path / "b.db"), live=False, season=False, telegram_token="1:x", telegram_bot="@steppe_radar_bot"
    )
    app = create_app(settings, atlas)
    app.state.bot.run_forever = lambda: None  # no network in tests
    with TestClient(app) as c:
        assert c.get("/api/config").json()["telegram_bot"] == "steppe_radar_bot"
        assert c.get("/api/health").json()["telegram_bot"] is True


def test_replay_endpoint_can_be_turned_off(client):
    assert client.get("/api/replay").status_code == 404


def test_service_worker_lists_files_that_exist(client):
    r = client.get("/sw.js")
    assert r.status_code == 200 and r.headers["cache-control"] == "no-cache"
    assert "__BUILD__" not in r.text and "__FILES__" not in r.text
    files = json.loads(re.search(r"const FILES = (\[.*?\]);", r.text).group(1))
    assert {"/", "/static/app.js", "/static/worker.js", "/static/spread.js"} <= set(files)
    assert all(client.get(f).status_code == 200 for f in files)


def test_page_loads_nothing_from_other_sites_but_the_map(client):
    page = client.get("/").text + client.get("/static/app.js").text + client.get("/static/app.css").text
    hosts = set(re.findall(r"https://([a-z0-9.-]+)", page))
    assert hosts <= {"tiles.openfreemap.org", "t.me"}


def test_manifest_icons(client):
    m = client.get("/manifest.webmanifest").json()
    assert m["display"] == "standalone"
    for icon in m["icons"]:
        body = client.get(icon["src"]).content
        side = int(icon["sizes"].split("x")[0])
        assert body[:8] == b"\x89PNG\r\n\x1a\n"
        assert (int.from_bytes(body[16:20]), int.from_bytes(body[20:24])) == (side, side)


def test_offline_ground_is_the_server_grid(client):
    r = client.get("/api/offline/ground")
    rows, cols = int(r.headers["x-grid-rows"]), int(r.headers["x-grid-cols"])
    raw = np.frombuffer(gzip.decompress(r.content), dtype=np.uint8)
    grid = landcover.default()
    assert raw.size == rows * cols * 2
    assert np.array_equal(raw[: rows * cols].reshape(rows, cols), grid.codes)
    assert np.array_equal(raw[rows * cols :].reshape(rows, cols), grid.breaks)


def test_offline_roads(client):
    r = client.get("/api/offline/roads")
    assert r.status_code == 200 and "max-age" in r.headers["cache-control"]
    raw = gzip.decompress(r.content)
    size = int.from_bytes(raw[:4], "little")
    head = json.loads(raw[4 : 4 + size])
    width = {"i4": 4, "u2": 2, "u1": 1}
    assert len(raw) == 4 + size + sum(width[kind] * n for _, kind, n in head["arrays"])
    assert "OpenStreetMap" in head["source"] and "KAZ01" in head["refs"]


def test_offline_places(client, atlas):
    got = client.get("/api/offline/places").json()
    assert len(got["places"]) == len(atlas.settlements)
    assert got["fields"][:2] == ["id", "name"] and len(got["places"][0]) == len(got["fields"])
