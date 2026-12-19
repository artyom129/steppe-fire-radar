from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from steppe_fire_radar import season
from steppe_fire_radar.firms import Hotspot
from steppe_fire_radar.web import Settings, create_app


def hs(lat, lon, when, frp=5.0):
    return Hotspot(lat, lon, when, "N20", "nominal", frp, "D")


def test_bundled_season_loads():
    assert 2025 in season.years()
    hotspots = season.load(2025)
    assert len(hotspots) > 80000
    assert all(h.confidence != "low" for h in hotspots)
    assert min(h.acquired for h in hotspots).year == 2025


def test_local_day_is_kazakhstan_time():
    # 20:30 UTC on 31 March is already 1 April in Kazakhstan (UTC+5)
    assert season.local_day(hs(50, 70, datetime(2025, 3, 31, 20, 30, tzinfo=UTC))).isoformat() == "2025-04-01"


def test_summary_counts_fires_regions_months_and_worst_day(atlas):
    t0 = datetime(2025, 4, 3, 7, 0, tzinfo=UTC)
    # one fire of four hotspots near Kostanay over two days, one single hotspot in Kyzylorda region in August
    big = [hs(53.2 + i * 0.003, 63.6, t0 + timedelta(hours=12 * (i // 2))) for i in range(4)]
    lone = [hs(44.85, 65.5, datetime(2025, 8, 10, 8, tzinfo=UTC))]
    s = season.summarize(big + lone, atlas, 2025)
    assert s["totals"]["hotspots"] == 5
    assert s["totals"]["fires"] == 2
    assert s["totals"]["fire_days"] == 3
    assert s["totals"]["first_day"] == "2025-04-03" and s["totals"]["last_day"] == "2025-08-10"
    assert len(s["daily"]) == 365 and sum(s["daily"]) == 5
    assert s["months"][3]["fires"] == 1 and s["months"][3]["hotspots"] == 4
    assert s["months"][7]["fires"] == 1
    top = s["largest_fires"][0]
    assert top["region"]["name_en"] == "Kostanay Region"
    assert top["days"] == 2 and top["hotspot_count"] == 4
    assert top["near"] is not None and top["near"]["km"] < 30
    assert s["regions"][0]["region"]["name_en"] == "Kostanay Region"
    assert s["worst_days"][0]["day"] == "2025-04-03" and s["worst_days"][0]["hotspots"] == 2
    assert s["worst_days"][0]["index"] == 92


def test_area_counts_each_cell_once(atlas):
    t = datetime(2025, 9, 1, 8, tzinfo=UTC)
    same_cell = [hs(51.0, 70.0, t), hs(51.0, 70.0, t + timedelta(hours=3)), hs(51.0001, 70.0001, t)]
    s = season.summarize(same_cell, atlas, 2025)
    assert s["totals"]["fires"] == 1
    assert s["largest_fires"][0]["area_km2"] == pytest.approx(0.375**2, abs=0.01)


def test_timelapse_keeps_one_point_per_cell_per_day():
    t = datetime(2025, 7, 1, 8, tzinfo=UTC)
    pts = season.timelapse(
        [hs(51.0, 70.0, t), hs(51.0, 70.0, t + timedelta(hours=4)), hs(51.0, 70.0, t + timedelta(days=1))], 2025
    )
    assert pts["scale"] == 1000
    assert pts["lat"] == [51000, 51000] and pts["lon"] == [70000, 70000]
    assert pts["day"] == [181, 182]


def test_season_api(tmp_path, atlas, monkeypatch):
    fake = {"year": 2025, "totals": {"fires": 1}, "points": {"lat": [], "lon": [], "day": []}}
    monkeypatch.setattr(season, "report", lambda a, year: fake)
    app = create_app(Settings(db_path=str(tmp_path / "s.db"), live=False, replay=False, season=True), atlas)
    with TestClient(app) as c:
        assert c.get("/api/config").json()["season_years"][-1] == 2025
        assert c.get("/api/season").json()["totals"]["fires"] == 1
        assert c.get("/api/season", params={"year": 2025}).status_code == 200
        r = c.get("/api/season", params={"year": 2019})
        assert r.status_code == 404 and "2025" in r.json()["detail"]
        assert c.get("/api/season", params={"year": 1990}).status_code == 422


def test_season_can_be_turned_off(tmp_path, atlas):
    app = create_app(Settings(db_path=str(tmp_path / "o.db"), live=False, replay=False, season=False), atlas)
    with TestClient(app) as c:
        assert c.get("/api/season").status_code == 404
        assert c.get("/api/config").json()["season_years"] == []
