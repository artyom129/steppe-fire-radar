from conftest import NOW, spot

from steppe_fire_radar import demo, service
from steppe_fire_radar.pipeline import analyze
from steppe_fire_radar.spread import Weather

HOT = Weather(33, 14, 34, 235)


def fixed(weather):
    return lambda points: [[weather] * 3 for _ in points]


def test_demo_known_answer(atlas):
    snap = service.demo_snapshot(atlas)
    assert snap["source"] == "demo"
    assert snap["stats"]["fires"] == 3
    assert snap["stats"]["industrial"] == 1
    top = snap["fires"][0]
    assert top["level"] == "critical"
    assert top["region"]["iso"] == "KZ-39"
    assert top["threats"][0]["name_ru"] == "Миалы"
    assert top["threats"][0]["eta_hours"] == 1
    abay = next(f for f in snap["fires"] if f["region"] and f["region"]["iso"] == "KZ-10")
    by_level = {}
    for t in abay["threats"]:
        by_level.setdefault(t["level"], set()).add(t["name_ru"])
    assert "Разъезд Номер Двадцать Два" in by_level["high"]
    assert {"Кошкентал", "Сергиополь"} <= by_level["watch"]
    assert "Аягоз" in by_level["near"]  # the Turksib railway and the highway around the town hold the fire
    assert abay["model"] == "landcover" and abay["cover"] == "grass" and abay["cover_mix"]["grass"] > 90
    assert [c["hour"] for c in abay["cones"]] == [1, 3, 6, 12]
    assert len(abay["steps"]) == 12
    assert all(len(c["ring"]) > 10 for c in abay["cones"])
    assert all(c["polygons"] and len(c["polygons"][0][0]) > 10 for c in abay["cones"])
    assert snap["fires"][-1]["level"] == "industrial"


def test_low_confidence_and_far_abroad_hotspots_are_dropped(atlas):
    spots = [spot(48.0, 70.0, conf="low"), spot(56.5, 60.0)]  # second one is in Russia, far from the border
    snap = analyze(spots, [], fixed(HOT), atlas, NOW)
    assert snap["fires"] == []


def test_old_fire_is_not_active(atlas):
    snap = analyze([spot(48.0, 70.0, minutes_ago=60 * 30)], [], fixed(HOT), atlas, NOW)
    assert snap["fires"] == []


def test_snow_keeps_fire_but_removes_threat_levels(atlas):
    snow = Weather(-15, 80, 20, 270, snow_m=0.2)
    near_village = [spot(52.55, 64.30), spot(52.552, 64.302)]
    snap = analyze(near_village, [], fixed(snow), atlas, NOW)
    (fire,) = snap["fires"]
    assert fire["stopped_by"] == "snow"
    assert fire["level"] == "none"
    assert all(t["level"] == "near" for t in fire["threats"])


def test_missing_weather_gives_no_cone(atlas):
    snap = analyze([spot(48.0, 70.0)], [], lambda pts: [[] for _ in pts], atlas, NOW)
    (fire,) = snap["fires"]
    assert fire["cones"] == [] and fire["level"] == "none"


def test_curing_from_month(atlas):
    assert analyze([], [], fixed(HOT), atlas, NOW)["curing"] == 95


def test_satellite_curing_is_used_and_labelled(atlas):
    lookup = lambda lat, lon, when: (97.0, "2023-05-09")  # noqa: E731
    snap = analyze([spot(48.0, 70.0)], [], fixed(HOT), atlas, NOW, source="demo", curing_lookup=lookup)
    (fire,) = snap["fires"]
    assert snap["source"] == "demo"
    assert (fire["curing"], fire["curing_source"], fire["curing_image"]) == (97.0, "satellite", "2023-05-09")
    fallback = analyze([spot(48.0, 70.0)], [], fixed(HOT), atlas, NOW, curing_lookup=lambda *a: None)
    assert fallback["fires"][0]["curing_source"] == "calendar"


def test_ellipse_model_without_land_cover(atlas):
    snap = analyze([spot(48.0, 70.0)], [], fixed(HOT), atlas, NOW, landcover=None)
    (fire,) = snap["fires"]
    assert fire["model"] == "ellipse" and fire["cover"] is None and fire["cones"]


def test_town_on_the_zone_edge_is_threatened(atlas):
    """A town's point sits in the middle of built-up land that never burns: the zone edge is what counts."""
    current, history = demo.hotspots()
    snap = analyze(current, history, demo.weather_lookup, atlas, demo.DEMO_NOW, source="demo", breaks=False)
    abay = next(f for f in snap["fires"] if f["region"] and f["region"]["iso"] == "KZ-10")
    ayagoz = next(t for t in abay["threats"] if t["name_ru"] == "Аягоз")
    assert ayagoz["level"] == "high"
