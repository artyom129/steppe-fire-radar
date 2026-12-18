import math

import numpy as np
import pytest
from shapely.geometry import Point

from steppe_fire_radar import gridspread as gs
from steppe_fire_radar.geo import LocalFrame
from steppe_fire_radar.landcover import Window
from steppe_fire_radar.pipeline import settlement_radius_km
from steppe_fire_radar.spread import Weather, cones, hourly_steps

ORIGIN = (50.0, 80.6)


def grass_window(rows=300, cols=700):
    cover = np.full((rows, cols), 3, np.uint8)
    return Window(cover, np.zeros_like(cover), 50.6, 80.0, 250)


def test_fbp_c3_hand_computed():
    m = gs.fine_fuel_moisture(30, 20)
    expected_m = 0.942 * 20**0.679 + 11 * math.exp(-8) + 0.18 * (21.1 - 30) * (1 - math.exp(-2.3))
    assert m == pytest.approx(expected_m)
    isi = 0.208 * math.exp(0.05039 * 20) * 91.9 * math.exp(-0.1386 * m) * (1 + m**5.31 / 4.93e7)
    assert gs.initial_spread_index(m, 20) == pytest.approx(isi)
    assert gs.forest_ros_kmh(20, 30, 20) == pytest.approx(110 * (1 - math.exp(-0.0444 * isi)) ** 3 * 0.06)
    assert gs.forest_lbr(0) == 1.0 and gs.forest_lbr(40) > gs.forest_lbr(10)


def test_head_distance_matches_the_grass_model():
    weather = [Weather(30, 20, 25, 270)] * 3
    sim = gs.simulate(grass_window(), [ORIGIN], weather, 90.0, 3)
    expected = sum(s.ros_kmh for s in hourly_steps(weather, 90.0))
    east = sim.arrival_at(ORIGIN[0], ORIGIN[1] + 0.9 * expected / sim.dx_km / 250)
    assert east == pytest.approx(2.7, abs=0.15)  # 90 % of the head distance in 90 % of the time


def test_shape_close_to_the_wind_ellipse():
    for wind in (12, 40):
        weather = [Weather(30, 20, wind, 270)] * 6
        sim = gs.simulate(grass_window(), [ORIGIN], weather, 90.0, 6)
        area = (sim.arrival <= 6).sum() * sim.dx_km * sim.dy_km
        analytic = cones([(0, 0)], hourly_steps(weather, 90.0), keep={6})[-1].area
        assert 0.8 < area / analytic < 1.1


def test_river_stops_the_fire_and_partial_water_slows_it():
    win = grass_window()
    win.cover[:, 300:304] = 8  # a river 1 km wide, 10 km downwind
    sim = gs.simulate(win, [ORIGIN], [Weather(30, 20, 25, 270)] * 12, 90.0, 12)
    r, _ = win.index(*ORIGIN)
    assert math.isfinite(sim.arrival[r, 299]) and math.isinf(sim.arrival[r, 310])

    slow = grass_window()
    slow.stop[:] = 3  # a third of every cell is water
    base = gs.simulate(grass_window(), [ORIGIN], [Weather(30, 20, 25, 270)] * 6, 90.0, 6)
    part = gs.simulate(slow, [ORIGIN], [Weather(30, 20, 25, 270)] * 6, 90.0, 6)
    assert (part.arrival <= 6).sum() < (base.arrival <= 6).sum()


def test_forest_runs_at_least_as_fast_as_grass_under_it():
    weather = [Weather(30, 20, 25, 270)] * 3
    forest = grass_window()
    forest.cover[:] = 1
    green = 60.0  # green grass: the pine litter model is faster here
    f = gs.simulate(forest, [ORIGIN], weather, green, 3)
    g = gs.simulate(grass_window(), [ORIGIN], weather, green, 3)
    assert (f.arrival <= 3).sum() >= (g.arrival <= 3).sum()
    steps = gs.steps_for_cover(weather, green, gs.FOREST)
    assert steps[0].ros_kmh == pytest.approx(
        max(gs.forest_ros_kmh(25, 30, 20), hourly_steps(weather, green)[0].ros_kmh)
    )


def test_snow_stops_everything():
    sim = gs.simulate(grass_window(), [ORIGIN], [Weather(-10, 80, 30, 270, snow_m=0.3)] * 6, 100.0, 6)
    assert np.isfinite(sim.arrival).sum() == 1


def test_lake_shadows_the_fire_and_cover_mix():
    win = grass_window()
    r, c = win.index(*ORIGIN)
    win.cover[r - 8 : r + 8, c + 20 : c + 40] = 8  # a lake about 6 x 7 km downwind
    sim = gs.simulate(win, [ORIGIN], [Weather(30, 20, 12, 270)] * 12, 95.0, 12)
    frame = LocalFrame(*ORIGIN)
    z1, z12 = gs.zones(sim, [1, 12], frame)
    assert z1.area < z12.area and z12.covers(z1.buffer(-0.3))
    lake = frame.to_xy(ORIGIN[0], ORIGIN[1] + 30 / 250)
    assert not z12.covers(Point(lake))
    behind = sim.arrival_at(ORIGIN[0], ORIGIN[1] + 44 / 250)  # in the lake's shadow
    beside = min(sim.arrival_at(ORIGIN[0] + d / 250, ORIGIN[1] + 44 / 250) for d in (-12, 12))
    assert behind > beside
    mix = sim.cover_mix(12)
    assert mix["grass"] > 90 and sum(mix.values()) <= 101


def test_lattice_moves_are_primitive_and_list_crossed_cells():
    moves, via, count = gs.lattice_moves(3)
    assert len(moves) == len({tuple(m) for m in moves}) == 32
    assert (0, 3) not in {tuple(m) for m in moves}  # same direction as (0, 1)
    k = next(i for i, m in enumerate(moves) if tuple(m) == (1, 3))
    assert count[k] == 2 and {tuple(v) for v in via[k, :2]} == {(0, 1), (1, 2)}


def test_settlement_radius():
    assert settlement_radius_km(0) == 0.7
    assert settlement_radius_km(33479) == pytest.approx(0.7 + 0.5 * math.sqrt(33.479))
    assert settlement_radius_km(2_000_000) == 8.0


def test_breach_probability_matches_wilson():
    # values quoted from Wilson (1988) by later papers: 3 m at 2000 kW/m ~29 %, 8 m at 16 MW/m ~31 %
    assert gs.breach_probability(2000, 3, trees=False) == pytest.approx(0.29, abs=0.01)
    assert gs.breach_probability(16000, 8, trees=False) == pytest.approx(0.31, abs=0.01)
    assert gs.breach_probability(2000, 8, trees=True) > gs.breach_probability(2000, 8, trees=False)
    one = gs.breach_probability(5000, 4, trees=False)
    assert gs.breach_probability(5000, 4, trees=False, length_m=400) == pytest.approx(1 - (1 - one) ** 4)


def road_window(col=None, row=None, width=9):
    win = grass_window()
    brk = np.zeros_like(win.cover)
    if col is not None:
        brk[:, col] = width
    if row is not None:
        brk[row, :] = width
    return Window(win.cover, win.stop, win.north, win.west, win.per_deg, brk)


def test_head_fire_jumps_a_road_that_stops_the_flank():
    r, c = grass_window().index(*ORIGIN)
    win = road_window(col=c + 20, row=r - 8)  # a road 6 km downwind and one 3.5 km to the side
    weather = [Weather(32, 15, 45, 270)] * 8
    sim = gs.simulate(win, [ORIGIN], weather, 95.0, 8)
    free = gs.simulate(win, [ORIGIN], weather, 95.0, 8, breaks=False)
    assert math.isfinite(sim.arrival[r, c + 30])  # the head crossed
    beyond_side = np.s_[: r - 8, :]
    assert np.isfinite(free.arrival[beyond_side]).sum() > 500 and np.isinf(sim.arrival[beyond_side]).all()


def test_weak_fire_stops_at_the_road():
    r, c = grass_window().index(*ORIGIN)
    win = road_window(col=c + 10)
    weather = [Weather(22, 45, 8, 270)] * 12
    sim = gs.simulate(win, [ORIGIN], weather, 70.0, 12)
    assert math.isfinite(sim.arrival[r, c + 9]) and math.isinf(sim.arrival[r, c + 12])


def test_fire_seen_on_a_road_still_spreads():
    r, c = grass_window().index(*ORIGIN)
    win = road_window(col=c, width=15)
    sim = gs.simulate(win, [ORIGIN], [Weather(22, 45, 8, 270)] * 3, 70.0, 3)
    assert math.isfinite(sim.arrival[r, c + 3])
