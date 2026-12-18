from datetime import UTC, datetime, timedelta

import pytest

from steppe_fire_radar import replay
from steppe_fire_radar.firms import Hotspot


def test_bundled_data_loads():
    hotspots = replay.load_hotspots()
    assert len(hotspots) > 4000
    assert all(h.confidence != "low" for h in hotspots)
    points, series = replay.load_weather()
    assert len(points) == len(series) == 190
    assert min(h.acquired for h in hotspots).date().isoformat() == "2023-06-07"


def test_passes_merge_granules_of_one_overpass():
    t0 = datetime(2023, 6, 8, 20, 47, tzinfo=UTC)
    spots = [Hotspot(50, 80, t0 + timedelta(minutes=m), "N", "nominal", 1, "N") for m in (0, 1, 2, 50, 51)]
    assert replay.passes(spots) == [t0 + timedelta(minutes=2), t0 + timedelta(minutes=51)]


def test_score_outcomes(atlas):
    village = next(s for s in atlas.settlements if s.name_ru == "Аягоз")
    t0 = datetime(2023, 6, 8, 8, tzinfo=UTC)
    spot = Hotspot(village.lat, village.lon + 0.005, t0 + timedelta(hours=12), "N", "nominal", 5, "D")
    early = Hotspot(village.lat + 0.2, village.lon, t0, "N", "nominal", 5, "D")
    warned = {village.id: (t0, 12)}
    s = replay.score(atlas, [early, spot], warned)
    v = next(x for x in s["villages"] if x["id"] == village.id)
    assert v["outcome"] == "warned" and v["lead_hours"] == 12.0
    s = replay.score(atlas, [early, spot], {})
    assert next(x for x in s["villages"] if x["id"] == village.id)["outcome"] == "missed"
    s = replay.score(atlas, [spot], {})
    assert next(x for x in s["villages"] if x["id"] == village.id)["outcome"] == "unseen"


@pytest.mark.parametrize(
    ("curing", "satellite", "landcover", "breaks", "warned", "lead", "false_alarms"),
    [
        (None, True, False, False, 2, 14.7, 31),  # v3.0: one ellipse over dry grass everywhere
        (None, True, True, False, 3, 14.7, 22),  # v4.0: land cover, no roads
        (None, False, True, True, 0, None, 8),
        (None, True, True, True, 3, 14.7, 14),  # v4.1 default
        (100, False, True, True, 5, 14.7, 31),
    ],
    ids=["v3-ellipse", "v4.0", "calendar", "satellite", "dry"],
)
def test_abay_2023_known_answer(atlas, curing, satellite, landcover, breaks, warned, lead, false_alarms):
    result = replay.run(atlas, curing=curing, satellite=satellite, landcover=landcover, breaks=breaks)
    score = result["score"]
    assert score["reached"] == 9
    assert score["unseen"] == 3
    assert score["warned"] == warned
    assert score["median_lead_hours"] == lead
    assert score["false_alarm"] == false_alarms
    assert len(result["frames"]) > 40
