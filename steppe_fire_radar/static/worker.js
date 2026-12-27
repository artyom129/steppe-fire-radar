/* Heavy work off the page's thread: the ground grid, the fire model and the offline map tiles. */
import { decodeRoads, escapes } from "./escape.js";
import { aim, gather } from "./fires.js";
import { planStrip } from "./shield.js";
import { burned, cutWindow, isochrone, maxReachKm, plough, reachedBox, simulate, villagesReached } from "./spread.js";

const FRAME_H = 0.25, MAX_REACH_KM = 120, ROADS_KM = 40, ZONES_H = [1, 3, 6, 12];
let ready = null, roads = null, kept = { key: "" };

async function load(version) {
  const [ground, places] = await Promise.all([
    fetch(`/api/offline/ground?v=${version}`), fetch(`/api/offline/places?v=${version}`),
  ]);
  if (!ground.ok || !places.ok) throw new Error("no ground data");
  const h = (k) => Number(ground.headers.get(`x-grid-${k}`));
  const grid = { rows: h("rows"), cols: h("cols"), north: h("north"), west: h("west"), perDeg: h("per-deg") };
  const cells = grid.rows * grid.cols, all = new Uint8Array(cells * 2);
  const reader = ground.body.pipeThrough(new DecompressionStream("gzip")).getReader();
  let at = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    all.set(value, at);
    at += value.length;
  }
  if (at !== all.length) throw new Error("ground data is cut short");
  grid.codes = all.subarray(0, cells);
  grid.breaks = all.subarray(cells);
  const rows = (await places.json()).places;
  return { grid, places: rows.map(([id, name, name_kk, name_ru, lat, lon, population]) => ({ id, name, name_kk, name_ru, lat, lon, population })) };
}

function ensure(version) {
  ready ??= load(version).catch((e) => { ready = null; throw e; });
  return ready;
}

function ensureRoads(version) {
  roads ??= (async () => {
    const res = await fetch(`/api/offline/roads?v=${version}`);
    if (!res.ok) throw new Error("no road data");
    return decodeRoads(await new Response(res.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer());
  })().catch((e) => { roads = null; throw e; });
  return roads;
}

const inside = (win, places) => places.filter((p) => p.lat < win.north && p.lat > win.north - win.rows / win.perDeg && p.lon > win.west && p.lon < win.west + win.cols / win.perDeg);
const windowFor = (grid, front, weather) => cutWindow(grid, front, Math.min(MAX_REACH_KM, maxReachKm(weather)) + 3);

/* The fires around the one on the screen, worked out once and kept for the questions that follow about its villages. */
async function around({ version, fires, listed, hours }) {
  const { grid, places } = await ensure(version), key = JSON.stringify([fires, hours]);
  if (kept.key !== key) kept = { key, world: gather(grid, places, fires, hours, listed) };
  return kept.world;
}

/* Which way out of a village in the path of the fire, and which numbered roads nearby it cuts. */
async function exits({ village, now, ...args }) {
  const [world, network] = await Promise.all([around(args), ensureRoads(args.version)]), { hours } = args;
  const { win, sim, near, fires } = world, target = aim(world, village, hours);
  const km = ([lat, lon]) => 111.195 * Math.hypot(lat - village.lat, (lon - village.lon) * Math.cos((village.lat * Math.PI) / 180));
  const found = escapes(network, win, sim, { hours, now, villages: [target], places: near.some((p) => p.id === village.id) ? near : [...near, village] });
  return { way: found.ways[0], roads: found.roads.filter((r) => km(r.at) <= ROADS_KM), eta: target.eta, others: fires.length - 1 };
}

/* Where to plough so that no fire comes to the village, and what the fires do then. */
async function shield({ village, tractor, now, ...args }) {
  const world = await around(args), { hours } = args, { win, sim, fires } = world, target = aim(world, village, hours);
  const about = { eta: target.eta, others: fires.length - 1 };
  if (target.apart || target.eta <= now) return { ok: false, why: target.apart ? "apart" : "here", ...about };
  const { sim: after, win: fenced, ...plan } = planStrip(win, sim, { fires, hours, villages: [target], tractor, now });
  if (!plan.ok) return { ...plan, ...about };
  const all = [...world.villages.filter((v) => v.id !== target.id), target], still = new Set(villagesReached(fenced, after, all, hours).map((v) => v.id));
  const zones = {};
  fires.forEach((f, k) => {
    if (!f.joined) return;
    const box = reachedBox(fenced, after.each[k], hours);
    zones[f.id] = ZONES_H.filter((h) => h <= hours).map((hour) => ({ hour, polygons: isochrone(fenced, after.each[k], hour, box) }));
  });
  return { ...plan, ...about, zones, saved: all.filter((v) => !still.has(v.id)).map((v) => v.id) };
}

async function run({ version, front, weather, curing, strip, hours }) {
  const { grid, places } = await ensure(version);
  const [[lat, lon]] = front;
  const r = Math.floor((grid.north - lat) * grid.perDeg), c = Math.floor((lon - grid.west) * grid.perDeg);
  const cover = r < 0 || c < 0 || r >= grid.rows || c >= grid.cols ? 0 : Math.floor(grid.codes[r * grid.cols + c] / 10);
  if (cover === 0) return { cover, frames: [], villages: [], spared: [], burned: { km2: 0, mix: [] } }; // no ground data here
  const win = windowFor(grid, front, weather.slice(0, hours)), near = inside(win, places);
  const free = strip ? villagesReached(win, simulate(win, front, weather, curing, hours), near, hours) : null;
  if (strip) plough(win, strip);
  const sim = simulate(win, front, weather, curing, hours);
  const villages = villagesReached(win, sim, near, hours);
  const box = reachedBox(win, sim.arrival, hours);
  const times = sim.arrival.filter((v) => v <= hours).sort();
  const frames = [];
  for (let t = FRAME_H, n = 0; t <= hours; t += FRAME_H) {
    while (n < times.length && times[n] <= t) n++;
    frames.push({ hour: t, polygons: isochrone(win, sim.arrival, t, box), km2: n * sim.dx * sim.dy });
  }
  const still = new Set(villages.map((v) => v.id));
  return { cover, frames, villages, spared: free ? free.filter((v) => !still.has(v.id)) : [], burned: burned(win, sim, hours) };
}

/* The bundled ground as map tiles: what grows where, water, towns, roads. Works with no network. */
const INK = {
  0: [21, 26, 20], 1: [24, 48, 34], 2: [45, 50, 31], 3: [40, 42, 27], 4: [56, 49, 29], 5: [92, 86, 76],
  6: [44, 41, 33], 7: [120, 128, 130], 8: [16, 42, 53], 9: [30, 54, 48], 10: [38, 46, 34],
};
const SIZE = 256;

async function tile({ version, z, x, y }) {
  const { grid } = await ensure(version);
  const px = new ImageData(SIZE, SIZE), n = 2 ** z;
  const col = new Int32Array(SIZE);
  for (let i = 0; i < SIZE; i++) col[i] = Math.floor((((x + (i + 0.5) / SIZE) / n) * 360 - 180 - grid.west) * grid.perDeg);
  for (let j = 0; j < SIZE; j++) {
    const lat = (Math.atan(Math.sinh(Math.PI * (1 - (2 * (y + (j + 0.5) / SIZE)) / n))) * 180) / Math.PI;
    const row = Math.floor((grid.north - lat) * grid.perDeg);
    if (row < 0 || row >= grid.rows) continue;
    for (let i = 0; i < SIZE; i++) {
      if (col[i] < 0 || col[i] >= grid.cols) continue;
      const k = row * grid.cols + col[i], code = Math.floor(grid.codes[k] / 10);
      if (code === 0) continue;
      const road = z >= 8 && grid.breaks[k] > 0 && code !== 8, ink = INK[code], o = (j * SIZE + i) * 4;
      px.data[o] = ink[0] + (road ? 26 : 0);
      px.data[o + 1] = ink[1] + (road ? 24 : 0);
      px.data[o + 2] = ink[2] + (road ? 20 : 0);
      px.data[o + 3] = 255;
    }
  }
  return createImageBitmap(px);
}

const JOBS = { run, tile, exits, shield, places: async ({ version }) => (await ensure(version)).places, load: async ({ version }) => { await ensure(version); return true; } };

onmessage = async ({ data: { id, job, args } }) => {
  try {
    const result = await JOBS[job](args);
    postMessage({ id, result }, result instanceof ImageBitmap ? [result] : []);
  } catch (e) {
    postMessage({ id, error: String(e?.message || e) });
  }
};
