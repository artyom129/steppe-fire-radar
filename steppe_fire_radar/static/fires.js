/* Every fire that matters around the one on the screen, put on one piece of ground.

   To the satellite, hotspots more than 1.5 km apart are separate fires. To the people between them they are not: a road
   out must not run into the fire next door, and a strip has to hold each fire that comes to the village. */
import { cellSize, cutWindow, maxReachKm, onWindow, reachedBox, simulate, villagesReached } from "./spread.js";

const FAR_KM = 200, AROUND_KM = 40, KEEP = 40;
const runs = new Map(); // fires already worked out, the oldest first

/* One fire by itself: the hour it gets to each cell, cut down to the ground it burns. */
function runOf(grid, { front, weather, curing }) {
  const key = JSON.stringify([front, weather, curing]);
  if (!runs.has(key)) {
    const win = cutWindow(grid, front, Math.min(FAR_KM, maxReachKm(weather)) + 3), { arrival } = simulate(win, front, weather, curing, weather.length);
    const [top, bottom, left, right] = reachedBox(win, arrival, weather.length);
    const ground = { rows: bottom - top + 1, cols: right - left + 1, north: win.north - top / win.perDeg, west: win.west + left / win.perDeg, perDeg: win.perDeg };
    runs.set(key, { ground, arrival: onWindow(win, arrival, ground) });
    if (runs.size > KEEP) runs.delete(runs.keys().next().value);
  }
  return runs.get(key);
}

/* The hour the first of the fires gets to each cell, on the clock of the first fire. A fire counts for as long as its own forecast runs. */
function together(fires, each) {
  const arrival = new Float64Array(each[0].length).fill(Infinity);
  each.forEach((own, k) => {
    const { shift, weather } = fires[k];
    for (let i = 0; i < arrival.length; i++) if (own[i] <= weather.length && own[i] + shift < arrival[i]) arrival[i] = own[i] + shift;
  });
  return arrival;
}

/* The fires run again over changed ground. One that starts outside of it keeps the hours it came with. */
export function burnAll(win, fires) {
  const each = fires.map((f) => (f.joined ? simulate(win, f.front, f.weather, f.curing, f.weather.length).arrival : f.own));
  return { arrival: together(fires, each), each, ...cellSize(win) };
}

/* fires: [{ front, weather, curing, shift }], the one on the screen first. `shift`: hours from its last pass to the last
   pass of the other one. Fires that come to the same villages are joined: they share the window with their fronts in it.
   listed: the villages the server says are in the path of the first fire. */
export function gather(grid, places, fires, hours, listed = []) {
  const all = fires.map((f) => ({ ...f, shift: f.shift || 0, ...runOf(grid, f) })), [main] = all;
  const reached = (f, list) => villagesReached(f.ground, { arrival: f.arrival, ...cellSize(f.ground) }, list, Math.min(hours - f.shift, f.weather.length));
  const ours = [...reached(main, places), ...listed];
  for (const f of all) f.joined = f === main || reached(f, ours).length > 0;
  const corners = all.filter((f) => f.joined).flatMap(({ ground: g }) => [[g.north, g.west], [g.north - g.rows / g.perDeg, g.west + g.cols / g.perDeg]]);
  const win = cutWindow(grid, [...corners, ...listed.map((v) => [v.lat, v.lon])], AROUND_KM);
  const list = all.map(({ ground, arrival, ...f }) => ({ ...f, own: onWindow(ground, arrival, win) })).filter((f) => f.joined || f.own.some((t) => t + f.shift <= hours));
  const sim = { arrival: together(list, list.map((f) => f.own)), ...cellSize(win) };
  const near = places.filter((p) => p.lat < win.north && p.lat > win.north - win.rows / win.perDeg && p.lon > win.west && p.lon < win.west + win.cols / win.perDeg);
  return { win, sim, fires: list, near, villages: villagesReached(win, sim, near, hours) };
}

/* A village from the list as the cells see it. The list takes a village in a little sooner than the fire gets to its
   cells: at the very edge of a zone, or in a gap the fire runs around. Its ground is then taken wider, until they meet. */
export function aim({ win, sim, villages }, village, hours) {
  const found = villages.find((v) => v.id === village.id);
  if (found) return found;
  for (const extra of [0.4, 0.8, 1.2]) {
    const [v] = villagesReached(win, sim, [{ ...village, extra }], hours);
    if (v) return v;
  }
  return { ...village, eta: Math.min(village.eta ?? hours, hours), apart: true };
}
