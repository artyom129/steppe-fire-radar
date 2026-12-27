/* Which way out of a village stays open, and until when.

   A road counts as cut half an hour before the modelled fire reaches a cell beside it. Two searches over
   the road network (Dijkstra 1959) answer the two questions people have. Forward from the village: the quickest way to
   a place the fire does not come near, and the last minute to set off on it. Backward from the safe side: the last
   minute at which any way out is left at all. */
import { cellSize, cellsUnder, earliestNear, Heap } from "./spread.js";

export const ROAD_MARGIN_H = 0.5;
// km/h, held down for smoke and a line of cars
const SPEED = { motorway: 60, trunk: 60, primary: 60, secondary: 50, tertiary: 50, unclassified: 35, residential: 25, track: 15 };
const SAFE_KM = 5, ACCESS_KM = 3, ACCESS_KMH = 20, NAMED = 5; // classes below NAMED are the roads people know by number
const BUILT = 5, HOMES_KM = 1.5;

/* The file made by tools/build_roads.py: a JSON header, then arrays of differences. */
export function decodeRoads(buffer) {
  const size = new DataView(buffer).getUint32(0, true);
  const head = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 4, size)));
  const types = { i4: Int32Array, u2: Uint16Array, u1: Uint8Array };
  const g = { refs: head.refs, scale: head.scale, speed: head.classes.map((c) => SPEED[c]) };
  let at = 4 + size;
  for (const [name, type, length] of head.arrays) {
    g[name] = new types[type](buffer, at, length);
    at += g[name].byteLength;
  }
  for (const a of [g.lat, g.lon, g.a]) for (let i = 1; i < a.length; i++) a[i] += a[i - 1];
  for (let e = 0; e < g.b.length; e++) g.b[e] += g.a[e];
  g.first = new Uint32Array(g.a.length + 1); // where the inner points of each road begin
  for (let e = 0, p = 0; e < g.a.length; e++) {
    let y = g.lat[g.a[e]], x = g.lon[g.a[e]];
    for (const end = p + g.count[e]; p < end; p++) {
      g.dlat[p] = y += g.dlat[p];
      g.dlon[p] = x += g.dlon[p];
    }
    g.first[e + 1] = p;
  }
  return g;
}

/* Roads inside the window as legs between junctions and villages, each with the hours at which the fire cuts it. */
function network(roads, win, sim, hours, places) {
  const { rows, cols, north, west, perDeg } = win, { dx, dy } = cellSize(win), { scale } = roads;
  const row = (lat) => (north - lat / scale) * perDeg, col = (lon) => (lon / scale - west) * perDeg;
  const inside = (r, c) => r >= 0 && c >= 0 && r < rows && c < cols;
  const beside = earliestNear(sim.arrival, rows, cols, 1); // a road that holds the fire is closed all the same while it burns along it
  const lines = new Map(), through = new Map(); // road -> its line; cell -> roads through it
  for (let e = 0; e < roads.a.length; e++) {
    const a = roads.a[e], b = roads.b[e], from = roads.first[e], to = roads.first[e + 1];
    let near = inside(row(roads.lat[a]), col(roads.lon[a])) || inside(row(roads.lat[b]), col(roads.lon[b]));
    for (let p = from; !near && p < to; p++) near = inside(row(roads.dlat[p]), col(roads.dlon[p]));
    if (!near) continue;
    const pts = [[row(roads.lat[a]), col(roads.lon[a])]];
    for (let p = from; p < to; p++) pts.push([row(roads.dlat[p]), col(roads.dlon[p])]);
    pts.push([row(roads.lat[b]), col(roads.lon[b])]);
    const share = [0], cuts = [];
    for (let i = 1; i < pts.length; i++) share.push(share[i - 1] + Math.hypot((pts[i][0] - pts[i - 1][0]) * dy, (pts[i][1] - pts[i - 1][1]) * dx));
    const total = share.at(-1) || 1;
    for (let i = 1; i < pts.length; i++) {
      share[i] /= total;
      const cells = [];
      cellsUnder(pts[i - 1], pts[i], (r, c) => cells.push(inside(r, c) ? r * cols + c : -1));
      cells.forEach((cell, j) => {
        if (cell < 0) return;
        const list = through.get(cell);
        if (!list) through.set(cell, [e]);
        else if (list.at(-1) !== e) list.push(e);
        const along = (f) => share[i - 1] + (f / cells.length) * (share[i] - share[i - 1]);
        if (beside[cell] <= hours) cuts.push({ from: along(j), till: along(j + 1), hour: beside[cell], cell });
      });
    }
    lines.set(e, { pts, share, cuts, km: roads.metres[e] / 1000 });
  }

  // a village stands on the nearest road within reach
  const stops = new Map(), access = new Map(), tall = Math.ceil(ACCESS_KM / dy), wide = Math.ceil(ACCESS_KM / dx);
  for (const p of places) {
    const r = (north - p.lat) * perDeg, c = (p.lon - west) * perDeg, near = new Set();
    for (let i = Math.floor(r) - tall; i <= r + tall; i++) {
      for (let j = Math.floor(c) - wide; j <= c + wide; j++) if (inside(i, j)) for (const e of through.get(i * cols + j) || []) near.add(e);
    }
    let best = null;
    for (const e of near) {
      const { pts, share } = lines.get(e);
      for (let i = 1; i < pts.length; i++) {
        const ux = (pts[i][1] - pts[i - 1][1]) * dx, uy = (pts[i][0] - pts[i - 1][0]) * dy;
        const vx = (c - pts[i - 1][1]) * dx, vy = (r - pts[i - 1][0]) * dy;
        const s = Math.max(0, Math.min(1, (ux * vx + uy * vy) / (ux * ux + uy * uy || 1))), km = Math.hypot(vx - s * ux, vy - s * uy);
        if (km <= ACCESS_KM && !(best?.km <= km)) best = { road: e, share: share[i - 1] + s * (share[i] - share[i - 1]), km };
      }
    }
    if (!best) continue;
    let close = Infinity; // the ground between the houses and the road burns too
    cellsUnder([r, c], pointAt(lines.get(best.road), best.share), (i, j) => { if (inside(i, j)) close = Math.min(close, beside[i * cols + j] - ROAD_MARGIN_H); });
    access.set(p.id, { km: best.km, close });
    stops.set(best.road, [...(stops.get(best.road) || []), { share: best.share, key: `v${p.id}` }]);
  }

  const index = new Map(), legs = [], where = [];
  const node = (key, line, share) => {
    if (!index.has(key)) { index.set(key, legs.length); legs.push([]); where.push(pointAt(line, share)); }
    return index.get(key);
  };
  for (const [e, line] of lines) {
    const speed = roads.speed[roads.kind[e]];
    const marks = [{ share: 0, key: roads.a[e] }, ...(stops.get(e) || []).sort((x, y) => x.share - y.share), { share: 1, key: roads.b[e] }];
    for (let i = 1; i < marks.length; i++) {
      const p = marks[i - 1], q = marks[i], km = (q.share - p.share) * line.km, time = km / speed;
      // a cell the road runs through counts for both legs when a village stands in the middle of it
      const cuts = line.cuts.filter((x) => x.till > p.share && x.from < q.share).map((x) => [((Math.max(p.share, Math.min(q.share, (x.from + x.till) / 2)) - p.share) * line.km) / speed, x.hour - ROAD_MARGIN_H]);
      const a = node(p.key, line, p.share), b = node(q.key, line, q.share);
      legs[a].push({ to: b, time, km, road: e, from: p.share, till: q.share, cuts });
      legs[b].push({ to: a, time, km, road: e, from: q.share, till: p.share, cuts: cuts.map(([at, close]) => [time - at, close]) });
    }
  }
  return { lines, legs, where, access, nodeOf: (id) => index.get(`v${id}`) };
}

function pointAt({ pts, share }, s) {
  let i = 1;
  while (i < pts.length - 1 && share[i] < s) i++;
  const f = share[i] > share[i - 1] ? (s - share[i - 1]) / (share[i] - share[i - 1]) : 0;
  return [pts[i - 1][0] + f * (pts[i][0] - pts[i - 1][0]), pts[i - 1][1] + f * (pts[i][1] - pts[i - 1][1])];
}

/* Quickest way from `start`, leaving at `now`, to the first node that will do. A cut leg cannot be entered. */
function quickest({ legs }, start, now, goal, fire = true) {
  const time = new Float64Array(legs.length).fill(Infinity), via = new Array(legs.length), heap = new Heap(1024);
  time[start] = now;
  heap.push(now, start);
  while (heap.n) {
    const u = heap.pop(), t = heap.topKey;
    if (t > time[u]) continue;
    if (goal(u)) {
      const route = [];
      for (let x = u; x !== start; x = via[x].from) route.unshift(via[x].leg);
      return { end: u, route };
    }
    for (const leg of legs[u]) {
      if (t + leg.time >= time[leg.to] || (fire && leg.cuts.some(([at, close]) => t + at >= close))) continue;
      time[leg.to] = t + leg.time;
      via[leg.to] = { leg, from: u };
      heap.push(time[leg.to], leg.to);
    }
  }
  return null;
}

/* Last minute to set off on this very route. */
const deadline = (route) => route.reduceRight((last, leg) => leg.cuts.reduce((m, [at, close]) => Math.min(m, close - at), last - leg.time), Infinity);

/* Last minute to set off from every node so that some way out is still open. */
function lastDepartures({ legs }, clear) {
  const last = new Float64Array(legs.length).fill(-Infinity), heap = new Heap(1024);
  for (let u = 0; u < legs.length; u++) if (clear[u]) { last[u] = Infinity; heap.push(-Infinity, u); }
  while (heap.n) {
    const u = heap.pop(), t = -heap.topKey;
    if (t < last[u]) continue;
    for (const leg of legs[u]) { // driven the other way, towards u
      const at = leg.cuts.reduce((m, [s, close]) => Math.min(m, close - (leg.time - s)), t - leg.time);
      if (at > last[leg.to]) { last[leg.to] = at; heap.push(-at, leg.to); }
    }
  }
  return last;
}

/* Cells the fire reaches, and everything within SAFE_KM of them. */
function dangerZone(win, sim, hours) {
  const { rows, cols } = win, { dx, dy } = cellSize(win), out = new Uint8Array(rows * cols), R = Math.ceil(SAFE_KM / dy), C = Math.ceil(SAFE_KM / dx);
  const burnt = (r, c) => r >= 0 && c >= 0 && r < rows && c < cols && sim.arrival[r * cols + c] <= hours;
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      if (!burnt(r, c)) continue;
      out[r * cols + c] = 1;
      if (burnt(r - 1, c) && burnt(r + 1, c) && burnt(r, c - 1) && burnt(r, c + 1)) continue; // only the edge reaches outwards
      for (let i = Math.max(0, r - R); i <= Math.min(rows - 1, r + R); i++) {
        for (let j = Math.max(0, c - C); j <= Math.min(cols - 1, c + C); j++) if (Math.hypot((i - r) * dy, (j - c) * dx) <= SAFE_KM) out[i * cols + j] = 1;
      }
    }
  }
  return out;
}

/* Is there a real village there: at least two built-up cells near the point on the map. */
function hasHomes(win, p) {
  const { rows, cols, north, west, perDeg, codes } = win, { dx, dy } = cellSize(win), r = Math.floor((north - p.lat) * perDeg), c = Math.floor((p.lon - west) * perDeg);
  const R = Math.ceil(HOMES_KM / dy), C = Math.ceil(HOMES_KM / dx);
  let homes = 0;
  for (let i = Math.max(0, r - R); i <= Math.min(rows - 1, r + R); i++) for (let j = Math.max(0, c - C); j <= Math.min(cols - 1, c + C); j++) homes += Math.floor(codes[i * cols + j] / 10) === BUILT ? 1 : 0;
  return homes >= 2;
}

const bearing = (win, [r0, c0], [r1, c1], { dx, dy } = cellSize(win)) => ((Math.atan2((c1 - c0) * dx, (r0 - r1) * dy) * 180) / Math.PI + 360) % 360;

/* The way out of each village in the path of the fire, and the numbered roads the fire will cut.
   Hours count from the start of the forecast, `now` is the hour at which people read this. */
export function escapes(roads, win, sim, { hours, now = 0, villages, places }) {
  const { rows, cols, north, west, perDeg } = win, net = network(roads, win, sim, hours, places), danger = dangerZone(win, sim, hours);
  // a road that leaves the window is judged by the edge it leaves through
  const within = (x, size) => Math.max(0, Math.min(size - 1, Math.floor(x))), clear = net.where.map(([r, c]) => !danger[within(r, rows) * cols + within(c, cols)]);
  const last = lastDepartures(net, clear), towns = new Map();
  for (const p of places) { const u = net.nodeOf(p.id); if (u != null && clear[u] && hasHomes(win, p)) towns.set(u, p); }
  const latLon = ([r, c]) => [north - r / perDeg, west + c / perDeg];

  const ways = villages.map((v) => {
    const start = net.nodeOf(v.id);
    if (start != null && clear[start]) return { id: v.id, road: true, open: true, clear: true }; // a big town: the fire touches its edge, the centre is far from it
    if (start == null || !quickest(net, start, now, (u) => clear[u], false)) return { id: v.id, road: false }; // the map knows no road out, fire or not
    const { km: off, close } = net.access.get(v.id), walk = off / ACCESS_KMH, urgent = v.eta - ROAD_MARGIN_H - walk <= now; // getting to the road takes time too
    const own = Math.min(close, urgent ? Infinity : v.eta - ROAD_MARGIN_H); // the fire at the village itself; when it is there, only the roads count
    const found = quickest(net, start, now + walk, (u) => towns.has(u)) || quickest(net, start, now + walk, (u) => clear[u]);
    const latest = Math.min(last[start], own) - walk;
    if (!found || latest <= now) return { id: v.id, road: true, open: false };
    const names = [], line = [];
    let km = 0, ahead = null;
    for (const leg of found.route) {
      const { pts, share } = net.lines.get(leg.road), lo = Math.min(leg.from, leg.till), hi = Math.max(leg.from, leg.till);
      const part = [pointAt(net.lines.get(leg.road), lo), ...pts.filter((_, i) => share[i] > lo && share[i] < hi), pointAt(net.lines.get(leg.road), hi)];
      line.push(...(leg.from <= leg.till ? part : part.reverse()));
      const ref = roads.refs[roads.ref[leg.road]];
      if (ref && names.at(-1)?.ref === ref) names.at(-1).km += leg.km; else if (ref) names.push({ ref, km: leg.km });
      km += leg.km;
      if (!ahead && km >= 2) ahead = line.at(-1);
    }
    return {
      id: v.id, road: true, open: true, urgent, km, time: found.route.reduce((a, leg) => a + leg.time, 0), to: towns.get(found.end) || null,
      by: [...new Set(names.filter((x) => x.km >= Math.min(3, km / 4)).map((x) => x.ref))], heading: bearing(win, net.where[start], ahead || line.at(-1)),
      until: Math.min(deadline(found.route), own) - walk, last: latest, roads: last[start] < own, line: line.map(latLon),
    };
  });

  const cut = new Map();
  for (const [e, { cuts }] of net.lines) {
    const ref = roads.refs[roads.ref[e]];
    if (!ref || roads.kind[e] >= NAMED) continue;
    for (const { hour, cell } of cuts) if (hour > now && !(cut.get(ref)?.hour <= hour)) cut.set(ref, { ref, hour, at: latLon([Math.floor(cell / cols) + 0.5, (cell % cols) + 0.5]) });
  }
  return { ways, roads: [...cut.values()].sort((a, b) => a.hour - b.hour) };
}
