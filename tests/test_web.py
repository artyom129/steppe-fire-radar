import pytest
from fastapi.testclient import TestClient

from steppe_fire_radar.web import Settings, create_app


@pytest.fixture
def client(tmp_path, atlas):
    app = create_app(Settings(db_path=str(tmp_path / "t.db"), live=False), atlas)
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
