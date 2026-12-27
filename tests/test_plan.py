"""Where to plough (static/shield.js) and which way out (static/escape.js).

The planner lives in the browser, so its strips are checked by the other side: the fire model on the server."""

import base64
import gzip
import json
import math
import random
import re
import shutil
import subprocess
from collections import deque
from dataclasses import replace
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
import pytest

from steppe_fire_radar import gridspread, landcover, offline
from steppe_fire_radar.spread import Weather

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "steppe_fire_radar" / "static"
HOURS = 12
HEAD = """
const load = (name) => import(`${process.argv[1]}/${name}.js`);
let text = "";
for await (const chunk of process.stdin) text += chunk;
const q = JSON.parse(text);
const bytes = (s) => new Uint8Array(Buffer.from(s, "base64"));
const window = (w) => ({ ...w, codes: bytes(w.codes), breaks: bytes(w.breaks) });
const say = (x) => console.log(JSON.stringify(x, (_, v) => (v === Infinity ? "never" : v === -Infinity ? "gone" : v)));
"""

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")


def node(script: str, query) -> dict:
    done = subprocess.run(
        ["node", "--input-type=module", "-e", HEAD + script, STATIC.as_uri()],
        input=json.dumps(query),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def packed(window) -> dict:
    codes = (window.cover * 10 + window.stop).astype(np.uint8)
    return {
        "rows": window.shape[0],
        "cols": window.shape[1],
        "north": window.north,
        "west": window.west,
        "perDeg": window.per_deg,
        "codes": base64.b64encode(codes.tobytes()).decode(),
        "breaks": base64.b64encode(window.breaks.tobytes()).decode(),
    }


def js_weather(weather) -> list[dict]:
    return [
        {"wind": w.wind_kmh, "from": w.wind_from_deg, "temp": w.temp_c, "rh": w.rh, "snow": w.snow_m} for w in weather
    ]


# ---------- where to plough ----------

PLAN = """
const { planStrip, TRACTOR } = await load("shield");
const { simulate, villagesReached } = await load("spread");
const win = window(q.win), sim = simulate(win, q.front, q.weather, q.curing, q.hours);
const [village] = villagesReached(win, sim, [q.village], q.hours);
const plan = planStrip(win, sim, { ...q, villages: [village], tractor: { ...TRACTOR, count: q.tractors } });
const { sim: after, win: fenced, ...rest } = plan;
say({ ...rest, eta: village.eta, breaks: fenced ? Buffer.from(fenced.breaks).toString("base64") : null });
"""
# village, fire, weather, tractors: real places, all of them reached by the fire within the day
CASES = {
    "steppe village by a river": ((47.9511, 80.38035), (47.80, 80.12), Weather(33, 14, 34, 235), 95, 1),
    "farmland": ((52.5922, 64.49396), (52.55, 64.31), Weather(30, 20, 30, 235), 95, 1),
    "edge of a pine forest": ((50.66241, 81.04183), (50.62, 80.85), Weather(30, 20, 28, 235), 90, 1),
    # one step of the model can carry the fire over a cell that would burn only much later by itself
    "field the fire steps over": ((49.63711, 84.12215), (49.48817, 84.47337), Weather(22.1, 16, 36.3, 118), 86, 1),
}


def arrival_at(window, arrival, village, reach_km=0.7) -> float:
    lats, lons = window.lat_centers(), window.lon_centers()
    away = np.hypot(
        (lats[:, None] - village[0]) * 111.195,
        (lons[None, :] - village[1]) * 111.195 * math.cos(math.radians(village[0])),
    )
    return float(arrival[away <= reach_km].min())


@pytest.mark.parametrize("name", CASES)
def test_the_strip_saves_the_village_in_the_server_model_too(name):
    village, fire, wx, curing, tractors = CASES[name]
    window = landcover.default().window(fire[0] - 0.5, fire[1] - 0.8, fire[0] + 0.5, fire[1] + 0.8)
    weather, front = [wx] * HOURS, [fire]
    before = arrival_at(window, gridspread.simulate(window, front, weather, curing, HOURS).arrival, village)
    assert before < HOURS, "the case is pointless if the fire does not reach the village"
    plan = node(
        PLAN,
        {
            "win": packed(window),
            "front": front,
            "weather": js_weather(weather),
            "curing": curing,
            "hours": HOURS,
            "village": {"id": 1, "lat": village[0], "lon": village[1], "population": 0},
            "tractors": tractors,
        },
    )
    assert plan["ok"]
    breaks = np.frombuffer(base64.b64decode(plan["breaks"]), np.uint8).reshape(window.shape)
    assert (breaks >= window.breaks).all() and (breaks > window.breaks).any()
    after = gridspread.simulate(replace(window, breaks=breaks), front, weather, curing, HOURS).arrival
    assert arrival_at(window, after, village) > HOURS
    # one crew, 8 km/h: the hours are the ploughed kilometres, and there is time to do them
    drive = sum(s["km"] * s["passes"] for s in plan["strips"])
    assert plan["work"] == pytest.approx(drive / 8 / tractors)
    assert plan["startBy"] + plan["work"] + 0.5 == pytest.approx(plan["fireAt"])
    assert plan["startBy"] >= 0.5 and plan["fireAt"] <= plan["eta"]


def test_a_short_arc_when_there_is_no_time_for_the_cheapest_line():
    village, fire, now = (49.18333, 85.6), (48.86037, 85.19111), 7.5
    hours = "35.4/215/25.1/13 38.3/212/24.5/14 32.6/219/23.9/16 30/232/23.3/17 30.7/225/22.7/19 32.5/216/22.1/20"
    hours += " 29.2/208/21.5/22 23.4/213/20.9/23 20/223/20.3/25 14.4/216/19.7/26 11.7/229/19.1/28 10.3/239/18.5/29"
    weather = [
        Weather(float(t), float(rh), float(w), float(d)) for w, d, t, rh in (h.split("/") for h in hours.split())
    ]
    window = landcover.default().window(fire[0] - 0.5, fire[1] - 0.8, fire[0] + 0.5, fire[1] + 0.8)
    query = {"win": packed(window), "front": [fire], "weather": js_weather(weather), "curing": 92, "hours": HOURS}
    query |= {"village": {"id": 1, "lat": village[0], "lon": village[1], "population": 0}, "tractors": 1, "now": now}
    plan = node(PLAN, query)
    assert plan["ok"] and now + 0.5 <= plan["startBy"] and plan["work"] < 1
    breaks = np.frombuffer(base64.b64decode(plan["breaks"]), np.uint8).reshape(window.shape)
    after = gridspread.simulate(replace(window, breaks=breaks), [fire], weather, 92, HOURS).arrival
    assert arrival_at(window, after, village) > HOURS


def field(rows: int, cols: int, cover: int = 3) -> dict:
    """An even steppe, cells of 1/250 degree, no roads."""
    return {
        "rows": rows,
        "cols": cols,
        "north": 50 + rows / 500,
        "west": 70 - cols / 500,
        "perDeg": 250,
        "codes": np.full((rows, cols), cover * 10, np.uint8),
        "breaks": np.zeros((rows, cols), np.uint8),
    }


def sealed(win: dict) -> dict:
    return {**win, **{k: base64.b64encode(win[k].tobytes()).decode() for k in ("codes", "breaks")}}


def spot(win: dict, r: float, c: float) -> tuple[float, float]:
    return win["north"] - (r + 0.5) / 250, win["west"] + (c + 0.5) / 250


def test_the_strip_closes_the_gap_between_two_lakes():
    win = field(80, 160)
    win["codes"][:, 80] = 80  # a lake across the whole map
    win["codes"][38:41, 80] = 30  # with three cells of dry land in it
    lat, lon = spot(win, 39, 130)
    plan = node(
        PLAN,
        {
            "win": sealed(win),
            "front": [spot(win, 39, 30)],
            "weather": js_weather([Weather(30, 20, 30, 270)] * HOURS),
            "curing": 100,
            "hours": HOURS,
            "village": {"id": 1, "lat": lat, "lon": lon, "population": 0},
            "tractors": 1,
        },
    )
    assert plan["ok"]
    assert plan["km"] < 5 * 0.45  # three cells and the way to both shores
    west = win["west"] + 80 / 250
    assert all(abs(p[1] - west) < 2 / 250 for s in plan["strips"] for p in s["points"])


def test_no_strip_when_the_fire_is_too_close():
    win = field(80, 160)
    lat, lon = spot(win, 39, 40)
    query = {
        "win": sealed(win),
        "front": [spot(win, 39, 30)],
        "weather": js_weather([Weather(33, 15, 40, 270)] * HOURS),
        "curing": 100,
        "hours": HOURS,
        "village": {"id": 1, "lat": lat, "lon": lon, "population": 0},
        "tractors": 5,
    }
    assert node(PLAN, query)["ok"] is False


def max_flow(rows: int, cols: int, cap: list[float], sources: set[int], sinks: set[int]) -> float:
    """Edmonds-Karp, written to be obvious rather than fast."""
    steps = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
    left, total = list(cap), 0.0
    while True:
        via, queue, end = dict.fromkeys(sources), deque(sources), None
        while queue and end is None:
            i = queue.popleft()
            for k, (dr, dc) in enumerate(steps):
                r, c = i // cols + dr, i % cols + dc
                j = r * cols + c
                if 0 <= r < rows and 0 <= c < cols and j not in via and left[i * 8 + k] > 1e-12:
                    via[j] = (i, k)
                    queue.append(j)
                    if j in sinks:
                        end = j
                        break
        if end is None:
            return total
        path, j = [], end
        while via[j]:
            path.append((*via[j], j))
            j = via[j][0]
        push = min(left[i * 8 + k] for i, k, _ in path)
        for i, k, j in path:
            left[i * 8 + k] -= push
            left[j * 8 + 7 - k] += push
        total += push


def test_the_cut_is_the_cheapest_one():
    rng = random.Random(6)
    rows, cols, cases = 7, 8, []
    for _ in range(25):
        cap = [0.0] * (rows * cols * 8)
        for i in range(rows * cols):
            for k, (dr, dc) in enumerate([(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]):
                if 0 <= i // cols + dr < rows and 0 <= i % cols + dc < cols and rng.random() < 0.8:
                    cap[i * 8 + k] = round(rng.uniform(0.1, 5), 2)
        cells = rng.sample(range(rows * cols), 6)
        cases.append({"cap": cap, "source": cells[:3], "sink": cells[3:]})
    script = """
const { minCut } = await load("shield");
const mask = (cells) => { const m = new Uint8Array(q.rows * q.cols); for (const i of cells) m[i] = 1; return m; };
say(q.cases.map((c) => minCut(q.rows, q.cols, Float64Array.from(c.cap), mask(c.source), mask(c.sink)).flow));
"""
    flows = node(script, {"rows": rows, "cols": cols, "cases": cases})
    for case, flow in zip(cases, flows, strict=True):
        assert flow == pytest.approx(max_flow(rows, cols, case["cap"], set(case["source"]), set(case["sink"])))


# ---------- which way out ----------

ESCAPE = """
const { escapes } = await load("escape");
const win = window(q.win), n = win.rows * win.cols, arrival = new Float64Array(n).fill(Infinity);
for (const [i, hour] of q.burnt) arrival[i] = hour;
const g = q.roads, int = (a) => Int32Array.from(a), none = new Int32Array(0);
const roads = { scale: 10000, refs: ["", "A-1", "P-7"], speed: [60, 60, 60, 50, 50, 35, 25, 15], lat: int(g.lat), lon: int(g.lon), a: int(g.a), b: int(g.b),
  dlat: none, dlon: none, first: new Uint32Array(g.a.length + 1), metres: int(g.metres), kind: Uint8Array.from(g.kind), ref: Uint16Array.from(g.ref) };
say(escapes(roads, win, { arrival }, { hours: 12, now: q.now, villages: q.villages, places: q.places }));
"""


def crossroads(cut_hour: float, detour: bool = True, rows=range(28, 33), now: float = 0, home=range(29, 32)) -> dict:
    """A village with town West 17 km along the A-1 and town East 29 km along the P-7."""
    win = field(60, 400)
    spots = {"village": (30, 180), "west": (30, 121), "east": (30, 281)}
    places = []
    for number, (name, (r, c)) in enumerate(spots.items(), 1):
        lat, lon = spot(win, r, c)
        places.append({"id": number, "name": name, "lat": lat, "lon": lon, "population": 0})
        win["codes"][r - 1 : r + 2, c - 1 : c + 2] = 50
    burnt = [[r * 400 + 150, cut_hour] for r in rows]
    burnt += [[r * 400 + c, 11] for r in home for c in range(179, 182)]  # and the fire reaches the village itself
    lat = [round(p["lat"] * 10000) for p in places]
    lon = [round(p["lon"] * 10000) for p in places]
    metres = [round(math.dist((0, lon[0]), (0, x)) * 11.1195 * math.cos(math.radians(50))) for x in lon]
    roads = {"lat": lat, "lon": lon, "a": [0, 0], "b": [1, 2], "metres": metres[1:], "kind": [2, 3], "ref": [1, 2]}
    if not detour:
        roads.update(a=[0], b=[1], metres=metres[1:2], kind=[2], ref=[1])
    village = {**places[0], "eta": 11.0}
    query = {"win": sealed(win), "burnt": burnt, "roads": roads, "villages": [village], "places": places, "now": now}
    return node(ESCAPE, query)


def test_the_nearest_town_while_its_road_is_open():
    out = crossroads(cut_hour=4)
    [way] = out["ways"]
    assert way["to"]["name"] == "west" and way["by"] == ["A-1"]
    assert way["heading"] == pytest.approx(270, abs=2)
    # the fire is on the road at 4:00, half of the way there, and the road counts as cut at 3:30
    half = way["km"] / 2 / 60
    assert way["until"] == pytest.approx(3.5 - half, abs=0.02)
    # after that the other road is open until the fire is at the village itself
    assert way["last"] == pytest.approx(10.5, abs=0.02)
    assert [(r["ref"], r["hour"]) for r in out["roads"]] == [("A-1", 4), ("P-7", 11)]


def test_a_road_is_closed_while_the_fire_burns_along_it():
    [across], [along] = crossroads(cut_hour=4)["ways"], crossroads(cut_hour=4, rows=range(27, 30))["ways"]
    assert along["until"] == pytest.approx(across["until"], abs=0.02)


def test_a_longer_way_when_the_short_one_is_already_cut():
    [way] = crossroads(cut_hour=0.4)["ways"]
    assert way["to"]["name"] == "east" and way["by"] == ["P-7"]
    assert way["until"] == way["last"]


def test_the_only_road_sets_the_last_minute():
    [way] = crossroads(cut_hour=4, detour=False)["ways"]
    assert way["until"] == way["last"] < 3.5


def test_a_village_whose_only_road_is_cut():
    assert crossroads(cut_hour=0.4, detour=False)["ways"] == [{"id": 1, "road": True, "open": False}]


def test_leave_now_when_the_fire_is_at_the_door():
    """Too late to wait, and the road is still open: the answer is the road."""
    [way] = crossroads(cut_hour=12, detour=False, now=10.8, home=range(25, 28))["ways"]  # behind the gardens
    assert way["open"] and way["urgent"] and way["to"]["name"] == "west"
    [way] = crossroads(cut_hour=12, detour=False, now=10.8)["ways"]  # the street itself is about to burn
    assert way == {"id": 1, "road": True, "open": False}


def test_bundled_roads():
    """The file the browser downloads: sane, inside the country, and nearly all of it one network."""
    script = """
const { decodeRoads } = await load("escape");
const raw = bytes(q), g = decodeRoads(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.length));
say({ a: [...g.a], b: [...g.b], lat: [...g.lat], lon: [...g.lon], metres: [...g.metres], points: [Math.min(...g.dlat.slice(0, 50000)), Math.max(...g.dlon.slice(0, 50000))], refs: g.refs.length, last: g.first.at(-1) === g.dlat.length });
"""
    g = node(script, base64.b64encode(gzip.decompress(offline.roads())).decode())
    n = len(g["lat"])
    assert g["last"] and min(g["a"]) >= 0 and min(g["b"]) >= 0 and max(g["a"]) < n and max(g["b"]) < n
    assert min(g["lat"]) / 1e4 > 40 and max(g["lat"]) / 1e4 < 56
    assert min(g["lon"]) / 1e4 > 46 and max(g["lon"]) / 1e4 < 88
    assert g["points"][0] > 40e4 and g["points"][1] < 88e4
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in zip(g["a"], g["b"], strict=True):
        parent[find(a)] = find(b)
    sizes = np.bincount([find(i) for i in range(n)])
    assert sizes.max() / n > 0.97
    assert 150_000 < sum(g["metres"]) / 1000 < 250_000


# ---------- several fires at once ----------

AROUND = """
const { aim, gather } = await load("fires");
const { escapes } = await load("escape"), { planStrip, TRACTOR } = await load("shield");
const grid = window(q.win), world = gather(grid, q.places, q.fires, 12, [q.village]), { win, sim, fires, near } = world, village = aim(world, q.village, 12);
const out = { village, joined: fires.map((f) => f.joined) };
if (q.roads) {
  const g = q.roads, int = (a) => Int32Array.from(a), none = new Int32Array(0);
  const roads = { scale: 10000, refs: ["", "A-1", "P-7"], speed: [60, 60, 60], lat: int(g.lat), lon: int(g.lon), a: int(g.a), b: int(g.b),
    dlat: none, dlon: none, first: new Uint32Array(g.a.length + 1), metres: int(g.metres), kind: Uint8Array.from(g.kind), ref: Uint16Array.from(g.ref) };
  out.way = escapes(roads, win, sim, { hours: 12, now: 0, villages: [village], places: near }).ways[0];
}
if (q.tractors) {
  const { sim: _, win: fenced, ...plan } = planStrip(win, sim, { fires, hours: 12, villages: [village], tractor: { ...TRACTOR, count: q.tractors } });
  out.plan = plan;
}
say(out);
"""


def blaze(win: dict, r: float, c: float, weather: Weather, shift: float = 0) -> dict:
    return {"front": [spot(win, r, c)], "weather": js_weather([weather] * HOURS), "curing": 90, "shift": shift}


def test_the_way_out_keeps_clear_of_the_fire_next_door():
    """The nearest town lies south, and nothing of the fire on the card goes there. The other fire does."""
    win, wind = field(420, 700), Weather(25, 30, 25, 270)
    spots = {"village": (180, 350), "south": (260, 350), "north": (80, 350)}
    places = []
    for number, (name, (r, c)) in enumerate(spots.items(), 1):
        lat, lon = spot(win, r, c)
        places.append({"id": number, "name": name, "lat": lat, "lon": lon, "population": 0})
        win["codes"][r - 1 : r + 2, c - 1 : c + 2] = 50
    lat, lon = ([round(p[k] * 10000) for p in places] for k in ("lat", "lon"))
    metres = [round(abs(y - lat[0]) * 11.1195) for y in lat[1:]]
    roads = {"lat": lat, "lon": lon, "a": [0, 0], "b": [1, 2], "metres": metres, "kind": [2, 2], "ref": [1, 2]}
    query = {"win": sealed(win), "places": places, "village": places[0], "roads": roads}
    mine, other = blaze(win, 180, 300, wind), blaze(win, 262, 320, wind, shift=-0.8)
    alone, both = node(AROUND, query | {"fires": [mine]}), node(AROUND, query | {"fires": [mine, other]})
    assert alone["way"]["to"]["name"] == "south" and alone["way"]["by"] == ["A-1"]
    assert both["way"]["to"]["name"] == "north" and both["way"]["by"] == ["P-7"]
    assert both["joined"] == [True, False]  # it does not come to the village, so the strip need not hold it


def test_one_strip_against_two_fires():
    win = field(400, 640)
    lat, lon = spot(win, 200, 320)
    village = {"id": 1, "name": "village", "lat": lat, "lon": lon, "population": 0}
    west, north = Weather(25, 30, 25, 270), Weather(25, 30, 25, 0)
    # one is far away in the west and comes at the end of the day, the other is close by in the north
    fires = [blaze(win, 200, 135, west), blaze(win, 158, 320, north, shift=0.5)]
    query = {"win": sealed(win), "places": [village], "village": village, "tractors": 5}
    one, two = node(AROUND, query | {"fires": fires[:1]}), node(AROUND, query | {"fires": fires})
    assert two["joined"] == [True, True] and one["plan"]["ok"] and two["plan"]["ok"]

    from steppe_fire_radar.landcover import Window

    def reached(plan: dict, fire: dict, weather: Weather) -> bool:
        """The server's model, with the strip put into its ground cell by cell."""
        cells = node(CELLS, {"win": sealed(win), "strips": plan["strips"]})
        breaks = win["breaks"].copy()
        for i, width in cells:
            breaks.flat[i] = width
        ground = Window(win["codes"] // 10, win["codes"] % 10, win["north"], win["west"], 250, breaks)
        arrival = gridspread.simulate(ground, [fire["front"][0]], [weather] * HOURS, 90, HOURS).arrival
        return arrival_at(ground, arrival, (lat, lon)) <= HOURS

    assert not reached(one["plan"], fires[0], west) and reached(one["plan"], fires[1], north)
    assert not reached(two["plan"], fires[0], west) and not reached(two["plan"], fires[1], north)


CELLS = """
const { withStrips } = await load("shield"), win = window(q.win), { breaks } = withStrips(win, q.strips);
say([...breaks].flatMap((w, i) => (w !== win.breaks[i] ? [[i, w]] : [])));
"""


def test_a_village_at_the_very_edge_of_a_zone():
    """The server measures to the outline of the zone, the browser to the cells in it: the list must still get an answer."""
    win = field(200, 500)
    fire = blaze(win, 100, 200, Weather(25, 30, 25, 270))

    def ask(r: float, c: float) -> dict:
        lat, lon = spot(win, r, c)
        village = {"id": 1, "lat": lat, "lon": lon, "population": 0, "eta": 12}
        return node(AROUND, {"win": sealed(win), "places": [village], "fires": [fire], "village": village})["village"]

    inside = ask(100, 230)
    assert inside["eta"] < 12 and "extra" not in inside
    low, high = 20, 100  # rows: the fire does not come near the first one and burns the second
    assert ask(low, 230)["apart"] and ask(low, 230)["eta"] == 12
    while high - low > 1:
        middle = (low + high) // 2
        low, high = (middle, high) if ask(middle, 230).get("apart") or "extra" in ask(middle, 230) else (low, middle)
    edge = ask(low, 230)  # one cell further than the last village reached
    assert edge["extra"] == 0.4 and edge["eta"] <= 12


def test_which_fires_go_with_the_chosen_one():
    script = """
const { firesAround } = await load("plan");
say(firesAround(q[0], q));
"""

    def fire(name: str, lon: float, seen: str, wind: float, **more) -> dict:
        box = [[lon - 0.1, 49.9], [lon + 0.1, 49.9], [lon + 0.1, 50.1], [lon - 0.1, 50.1], [lon - 0.1, 49.9]]
        steps = [
            {"weather": {"wind_kmh": wind + h, "wind_from_deg": 0, "temp_c": 20, "rh": 30, "snow_m": 0}}
            for h in range(12)
        ]
        seen_at = f"2026-08-21T{seen}:00+00:00"
        spots = [
            {"lat": 50, "lon": lon, "acquired": seen_at},
            {"lat": 50, "lon": lon, "acquired": "2026-08-20T20:00:00+00:00"},
        ]
        return {"id": name, "lat": 50, "lon": lon, "last_seen": seen_at, "hotspots": spots, "steps": steps, "curing": 90,
                "industrial": False, "cones": [{"hour": 12, "ring": box}]} | more  # fmt: skip

    fires = [
        fire("mine", 70, "10:50", 0),
        fire("near", 70.6, "08:50", 100),
        fire("old", 69.5, "01:00", 200),
        fire("far", 74, "10:50", 0),
        fire("flare", 70.3, "10:50", 0, industrial=True),
        fire("no forecast", 70.3, "10:50", 0, steps=[]),
    ]
    mine, near, old = node(script, fires)
    assert [f["id"] for f in (mine, near, old)] == ["mine", "near", "old"]
    assert mine["shift"] == 0 and len(mine["front"]) == 1  # yesterday's hotspot is burnt ground, not the front
    # seen two hours earlier: its forecast ends two hours sooner, and the last two are the ones of the chosen fire
    assert near["shift"] == -2
    assert [w["wind"] for w in near["weather"]] == [*range(100, 112), 10, 11]
    assert len(old["weather"]) == 12  # ten hours earlier and not seen since: only its own forecast counts


# ---------- the card ----------


def test_track_for_a_navigator():
    script = """
const { gpx, sideOf } = await load("plan");
const north = [{ points: [[50.02, 69.99], [50.02, 70.01]] }], ring = [{ points: [[50.02, 69.97], [50.02, 70.03], [49.98, 70.03], [49.98, 69.97], [50.02, 69.97]] }];
const strips = [{ points: [[50.02, 69.99], [50.0212345, 70.01]], width: 12, passes: 4 }];
say({ file: gpx('Ак "Жар" <1>', strips, (w, n) => `${w} m x ${n}`), north: sideOf({ lat: 50, lon: 70 }, north), ring: sideOf({ lat: 50, lon: 70 }, ring) });
"""
    out = node(script, {})
    root = ElementTree.fromstring(out["file"].encode())
    ns = {"g": "http://www.topografix.com/GPX/1/1"}
    assert root.find("g:trk/g:name", ns).text == 'Ак "Жар" <1>: 12 m x 4'
    points = [(p.get("lat"), p.get("lon")) for p in root.iterfind(".//g:trkpt", ns)]
    assert points == [("50.02000", "69.99000"), ("50.02123", "70.01000")]
    assert out["north"] == 0 and out["ring"] is None


def test_every_language_says_everything():
    text = (STATIC / "plan.js").read_text(encoding="utf-8")
    blocks = [text[text.index(f"\n  {lang}: {{") :].split("\n  },", 1)[0] for lang in ("ru", "kk", "en")]
    keys = [set(re.findall(r"(?:^|[\s,{])([a-zA-Z]+): (?=[\"\[({])", b)) - {"ru", "kk", "en"} for b in blocks]
    assert keys[0] == keys[1] == keys[2] and len(keys[0]) > 30
    # every reason the planner gives for having no strip has its words
    reasons = set(re.findall(r'why(?:: | = )"(\w+)"', (STATIC / "shield.js").read_text(encoding="utf-8"))) | {"apart"}
    assert reasons == {"late", "rough", "leaks", "apart"}
    assert {r for r in reasons if r != "late"} | {f"{r}Text" for r in reasons} <= keys[0]
