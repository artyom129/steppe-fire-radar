import math

import pytest
from shapely.geometry import Point

from steppe_fire_radar import spread
from steppe_fire_radar.spread import Weather


def test_fuel_moisture_mcarthur():
    assert spread.fuel_moisture(30, 20) == pytest.approx(9.58 - 6.15 + 2.76)


def test_moisture_coefficient_branches():
    assert spread.moisture_coeff(8, 20) == pytest.approx(math.exp(-0.864))
    assert spread.moisture_coeff(14, 8) == pytest.approx(0.684 - 0.0342 * 14)
    assert spread.moisture_coeff(14, 30) == pytest.approx(0.547 - 0.0228 * 14)
    assert spread.moisture_coeff(40, 30) == 0.0


def test_curing_coefficient():
    assert spread.curing_coeff(10) == 0.0
    assert spread.curing_coeff(100) == pytest.approx(1.0, abs=0.01)
    assert spread.curing_coeff(50) < spread.curing_coeff(80) < spread.curing_coeff(100)


def test_head_ros_matches_cheney_natural_pasture():
    # wind 30 km/h, 30 C, 20 % RH, fully cured: hand-computed from the published equations
    m = 9.58 - 0.205 * 30 + 0.138 * 20
    expected = (1.4 + 0.838 * 25**0.844) * math.exp(-0.108 * m) * spread.curing_coeff(100)
    assert spread.head_ros_kmh(30, 30, 20, 100) == pytest.approx(expected)
    assert 5 < expected < 9


def test_ros_grows_with_wind_and_slow_branch():
    slow = spread.head_ros_kmh(3, 30, 20, 100)
    assert slow == pytest.approx(
        (0.054 + 0.269 * 3) * spread.moisture_coeff(spread.fuel_moisture(30, 20), 3) * spread.curing_coeff(100)
    )
    values = [spread.head_ros_kmh(w, 30, 20, 100) for w in (2, 10, 20, 40)]
    assert values == sorted(values)


def test_length_to_breadth_and_backing():
    assert spread.length_to_breadth(4) == 1.0
    assert spread.length_to_breadth(30) == pytest.approx(1.1 * 30**0.464)
    assert spread.backing_ratio(1.0) == pytest.approx(1.0)
    assert 0 < spread.backing_ratio(3.0) < 0.1


def test_ellipse_head_points_downwind():
    poly = spread.ellipse(10, 90, 3.0)  # spreading east
    minx, miny, maxx, maxy = poly.bounds
    assert maxx == pytest.approx(10, rel=0.02)
    assert minx > -1  # little backing spread
    assert poly.contains(Point(0, 0))
    assert maxy - miny == pytest.approx(2 * (10 + 10 * spread.backing_ratio(3.0)) / 2 / 3.0, rel=0.05)


def test_snow_stops_spread():
    w = Weather(5, 60, 30, 270, snow_m=0.1)
    assert all(s.ros_kmh == 0 for s in spread.hourly_steps([w, w], 100))


def test_cones_grow_each_hour():
    w = Weather(32, 15, 30, 225)  # wind from SW, fire runs NE
    steps = spread.hourly_steps([w, w, w], 100)
    zones = spread.cones([(0, 0), (0.3, 0.2), (-0.2, 0.4)], steps)
    assert zones[0].area < zones[1].area < zones[2].area
    assert zones[0].within(zones[2].buffer(1e-6))
    cx, cy = zones[2].centroid.coords[0]
    assert cx > 0 and cy > 0  # north-east of the front
