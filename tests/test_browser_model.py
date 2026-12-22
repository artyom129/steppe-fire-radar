"""The model in the browser (static/spread.js) against the one on the server, cell by cell."""

import base64
import json
import math
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest
from shapely.geometry import MultiPolygon, Point

from steppe_fire_radar import gridspread, landcover
from steppe_fire_radar.spread import Weather

ROOT = Path(__file__).resolve().parents[1]
MODULE = (ROOT / "steppe_fire_radar" / "static" / "spread.js").as_uri()
SCRIPT = """
const { simulate, isochrone, reachedBox, maxReachKm } = await import(process.argv[1]);
let text = "";
for await (const chunk of process.stdin) text += chunk;
const q = JSON.parse(text);
const bytes = (s) => new Uint8Array(Buffer.from(s, "base64"));
const win = { ...q.win, codes: bytes(q.win.codes), breaks: bytes(q.win.breaks) };
const sim = simulate(win, q.front, q.weather, q.curing, q.hours);
console.log(JSON.stringify({
  arrival: Array.from(sim.arrival, (v) => (Number.isFinite(v) ? v : -1)),
  zones: q.zones.map((h) => isochrone(win, sim.arrival, h, reachedBox(win, sim.arrival, h))),
  reach: maxReachKm(q.weather),
}));
"""

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")

WINDY = [Weather(33, 20, 28 + h, 230 + 9 * h) for h in range(6)]
CASES = {
    "kostanay fields": (52.55, 64.31, WINDY, 95),
    "semey pine forest": (50.62, 80.85, WINDY, 90),
    "lake balkhash shore": (46.55, 74.9, WINDY, 100),
    "calm and green": (51.2, 71.0, [Weather(18, 60, 3, 90)] * 6, 55),
    "snow after two hours": (50.0, 73.0, [Weather(5, 50, 30, 270, 0.0 if h < 2 else 0.1) for h in range(6)], 100),
}


def run_js(window, front, weather, curing, hours, zones=()):
    codes = (window.cover * 10 + window.stop).astype(np.uint8)
    query = {
        "win": {
            "rows": window.shape[0],
            "cols": window.shape[1],
            "north": window.north,
            "west": window.west,
            "perDeg": window.per_deg,
            "codes": base64.b64encode(codes.tobytes()).decode(),
            "breaks": base64.b64encode(window.breaks.tobytes()).decode(),
        },
        "front": front,
        "weather": [
            {"wind": w.wind_kmh, "from": w.wind_from_deg, "temp": w.temp_c, "rh": w.rh, "snow": w.snow_m}
            for w in weather
        ],
        "curing": curing,
        "hours": hours,
        "zones": list(zones),
    }
    done = subprocess.run(
        ["node", "--input-type=module", "-e", SCRIPT, MODULE],
        input=json.dumps(query),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
    )
    assert done.returncode == 0, done.stderr
    out = json.loads(done.stdout)
    arrival = np.array(out["arrival"]).reshape(window.shape)
    return np.where(arrival < 0, np.inf, arrival), out


@pytest.mark.parametrize("name", CASES)
def test_same_arrival_times(name):
    lat, lon, weather, curing = CASES[name]
    window = landcover.default().window(lat - 0.35, lon - 0.55, lat + 0.35, lon + 0.55)
    front = [(lat, lon), (lat + 0.01, lon + 0.012)]
    ours = gridspread.simulate(window, front, weather, curing, 6).arrival
    theirs, out = run_js(window, front, weather, curing, 6)
    assert np.isfinite(ours).sum() > 2
    # past the horizon both keep half-finished times, so only the forecast itself is compared
    inside = ours <= 6
    assert np.array_equal(inside, theirs <= 6)
    np.testing.assert_allclose(theirs[inside], ours[inside], rtol=1e-9)
    head, _, _ = gridspread.hourly_tables(weather)
    assert out["reach"] == pytest.approx(gridspread.max_reach_km(head, 6))


def test_zone_outline_holds_exactly_the_burned_cells():
    lat, lon, weather, curing = CASES["lake balkhash shore"]
    window = landcover.default().window(lat - 0.35, lon - 0.55, lat + 0.35, lon + 0.55)
    arrival, out = run_js(window, [(lat, lon)], weather, curing, 6, zones=(1, 6))
    lats, lons = window.lat_centers(), window.lon_centers()
    for hour, coords in zip((1, 6), out["zones"], strict=True):
        zone = MultiPolygon([(p[0], p[1:]) for p in coords])
        assert zone.is_valid
        rows, cols = np.nonzero(arrival < math.inf)
        for r, c in zip(rows, cols, strict=True):
            if abs(arrival[r, c] - hour) > 1e-6:
                assert zone.contains(Point(lons[c], lats[r])) == (arrival[r, c] < hour)


@pytest.mark.parametrize("end", [(0.30, 0.02), (0.30, -0.17), (0.02, 0.45), (0.21, 0.33), (-0.30, 0.11)])
def test_wide_ploughed_strip_has_no_gaps(end):
    """A 60 m strip drawn at any angle across the whole window: nothing behind it may burn."""
    n = 120
    d_lat, d_lon = end
    lat, lon = 50.0, 70.0
    script = """
const { simulate, plough } = await import(process.argv[1]);
const n = +process.argv[2], [dLat, dLon] = [+process.argv[3], +process.argv[4]];
const win = { rows: n, cols: n, north: 50 + n / 500, west: 70 - n / 500, perDeg: 250,
  codes: new Uint8Array(n * n).fill(30), breaks: new Uint8Array(n * n) };
plough(win, { width: 60, points: [[50 - dLat * 3, 70 - dLon * 3], [50 + dLat * 3, 70 + dLon * 3]] });
const len = Math.hypot(dLat, dLon), front = [[50 - (dLon / len) * 0.04, 70 + (dLat / len) * 0.04]];
const weather = Array(12).fill({ wind: 45, from: 90 + 0, temp: 35, rh: 10, snow: 0 });
const { arrival } = simulate(win, front, weather, 100, 12);
console.log(JSON.stringify({ arrival: Array.from(arrival, (v) => +(v <= 12)), strip: Array.from(win.breaks, (v) => +(v > 0)) }));
"""
    done = subprocess.run(
        ["node", "--input-type=module", "-e", script, MODULE, str(n), str(d_lat), str(d_lon)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
    )
    assert done.returncode == 0, done.stderr
    out = json.loads(done.stdout)
    burned = np.array(out["arrival"]).reshape(n, n) == 1
    strip = np.array(out["strip"]).reshape(n, n) == 1
    lats = lat + n / 500 - (np.arange(n) + 0.5) / 250
    lons = lon - n / 500 + (np.arange(n) + 0.5) / 250
    side = (lons[None, :] - lon) * d_lat - (lats[:, None] - lat) * d_lon  # positive on the fire's side
    assert burned[(side > 0) & ~strip].sum() > 50
    assert not burned[(side < 0) & ~strip].any()
