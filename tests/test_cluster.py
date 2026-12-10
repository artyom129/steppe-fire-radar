from datetime import timedelta

from conftest import NOW, spot

from steppe_fire_radar.cluster import build_fires, cluster


def test_neighbouring_pixels_join_distant_ones_do_not():
    a = [spot(48.0, 70.0), spot(48.005, 70.005), spot(48.01, 70.012)]
    b = [spot(48.3, 70.3)]
    groups = cluster(a + b)
    assert sorted(len(g) for g in groups) == [1, 3]


def test_old_and_new_passes_too_far_apart_in_time_stay_separate():
    groups = cluster([spot(48.0, 70.0, minutes_ago=30), spot(48.001, 70.001, minutes_ago=60 * 30)])
    assert len(groups) == 2


def test_fire_front_area_and_stable_id():
    hs = [spot(48.0, 70.0, minutes_ago=600), spot(48.002, 70.0, minutes_ago=60), spot(48.004, 70.0, minutes_ago=50)]
    (fire,) = build_fires(hs, [])
    assert len(fire.front) == 2
    assert fire.last_seen == NOW - timedelta(minutes=50)
    assert fire.area_km2 > 0
    (again,) = build_fires(list(reversed(hs)), [])
    assert again.id == fire.id


def test_flare_seen_on_many_days_is_industrial():
    history = [spot(46.12, 53.42, minutes_ago=60 * 24 * d + 30) for d in range(4)]
    fires = build_fires([spot(46.12, 53.42), spot(48.0, 70.0)], history)
    flags = {round(f.centroid[0], 2): f.industrial for f in fires}
    assert flags == {46.12: True, 48.0: False}
