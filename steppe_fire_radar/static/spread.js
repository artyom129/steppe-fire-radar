/* The fire model of gridspread.py, in the browser: arrival time of the fire in every cell.
   Same formulas, same 368 directions, same fire breaks. tests/test_browser_model.py runs both
   on the same ground and compares them cell by cell. Sources are listed in gridspread.py. */

export const SAMPLES = 9;
export const MOVE_RADIUS = 12;
const N_COVER = 11, FOREST = 1, SHRUB = 2, GRASS = 3;
export const NON_BURNABLE = new Set([5, 7, 8]);
const SNOW_STOP_M = 0.02;
const PASTURE = {
  eaten_out: [0.027, 0.55, 0.1045, 0.3575],
  grazed: [0.054, 1.1, 0.209, 0.715],
  natural: [0.054, 1.4, 0.269, 0.838],
};
const LOAD_OF = { natural: 0.45, grazed: 0.3, eaten_out: 0.15 };
const GRASS_LIKE = { 0: "natural", 2: "natural", 3: "natural", 4: "grazed", 6: "eaten_out", 9: "natural", 10: "eaten_out" };
const HEAT = 18600, C3_LOAD = 1.36;
const BREACH_A = 1.36, BREACH_I = 0.00036, BREACH_OPEN = 0.99, BREACH_TREES = 0.38, BREACH_CUT = 0.5;

const LOADS = new Float64Array(N_COVER);
for (const [code, p] of Object.entries(GRASS_LIKE)) LOADS[code] = LOAD_OF[p];
LOADS[FOREST] = C3_LOAD;

function moistureCoeff(m, wind) {
  if (m <= 12) return Math.exp(-0.108 * m);
  return Math.max(0, wind <= 10 ? 0.684 - 0.0342 * m : 0.547 - 0.0228 * m);
}

export function curingCoeff(curing) {
  return curing < 20 ? 0 : 1.036 / (1 + 103.989 * Math.exp(-0.0996 * (curing - 20)));
}

export function grassRos({ wind, temp, rh }, curing, pasture = "natural") {
  const [backSlow, backFast, windSlow, windFast] = PASTURE[pasture];
  const base = wind < 5 ? backSlow + windSlow * wind : backFast + windFast * (wind - 5) ** 0.844;
  return base * moistureCoeff(Math.max(2, 9.58 - 0.205 * temp + 0.138 * rh), wind) * curingCoeff(curing);
}

export function forestRos({ wind, temp, rh }) {
  const h = Math.min(100, Math.max(0, rh));
  const m = Math.max(1, 0.942 * h ** 0.679 + 11 * Math.exp((h - 100) / 10) + 0.18 * (21.1 - temp) * (1 - Math.exp(-0.115 * h)));
  const isi = 0.208 * Math.exp(0.05039 * wind) * 91.9 * Math.exp(-0.1386 * m) * (1 + m ** 5.31 / 4.93e7);
  return 110 * (1 - Math.exp(-0.0444 * isi)) ** 3 * 0.06;
}

const eccentricity = (lb) => Math.sqrt(Math.max(0, 1 - lb ** -2));

function hourlyTables(weather) {
  const head = [], ecc = [], bearing = [];
  for (const w of weather) {
    const hr = new Float64Array(N_COVER), er = new Float64Array(N_COVER);
    bearing.push((((w.from + 180) % 360) * Math.PI) / 180);
    if ((w.snow || 0) < SNOW_STOP_M) {
      const e = eccentricity(w.wind < 5 ? 1 : Math.max(1, 1.1 * w.wind ** 0.464));
      for (const [code, p] of Object.entries(GRASS_LIKE)) {
        hr[code] = grassRos(w, 100, p) / curingCoeff(100);
        er[code] = e;
      }
      hr[FOREST] = forestRos(w);
      er[FOREST] = eccentricity(1 + 8.729 * (1 - Math.exp(-0.03 * w.wind)) ** 2.155);
    }
    head.push(hr);
    ecc.push(er);
  }
  return { head, ecc, bearing };
}

export function maxReachKm(weather) {
  return hourlyTables(weather).head.reduce((sum, row) => sum + Math.max(...row), 0);
}

const gcd = (a, b) => (b ? gcd(b, a % b) : Math.abs(a));

// Python rounds halves to even, Math.round rounds them up; the crossed cells must match
function roundHalfEven(x) {
  const f = Math.floor(x), d = x - f;
  if (d !== 0.5) return Math.round(x);
  return f % 2 === 0 ? f : f + 1;
}

const MOVES = [];
for (let dr = -MOVE_RADIUS; dr <= MOVE_RADIUS; dr++) {
  for (let dc = -MOVE_RADIUS; dc <= MOVE_RADIUS; dc++) {
    if (gcd(dr, dc) !== 1) continue;
    const m = Math.max(Math.abs(dr), Math.abs(dc)), via = [];
    for (let j = 1; j < m; j++) via.push([roundHalfEven((dr * j) / m), roundHalfEven((dc * j) / m)]);
    MOVES.push({ dr, dc, via });
  }
}

/* Binary heap on typed arrays: (time, cell). */
export class Heap {
  constructor(cap = 1 << 16) {
    this.k = new Float64Array(cap);
    this.v = new Int32Array(cap);
    this.n = 0;
  }
  push(key, val) {
    if (this.n === this.k.length) {
      const k = new Float64Array(this.n * 2), v = new Int32Array(this.n * 2);
      k.set(this.k); v.set(this.v);
      this.k = k; this.v = v;
    }
    const { k, v } = this;
    let i = this.n++;
    while (i > 0) {
      const p = (i - 1) >> 1;
      if (k[p] <= key) break;
      k[i] = k[p]; v[i] = v[p];
      i = p;
    }
    k[i] = key; v[i] = val;
  }
  pop() {
    const { k, v } = this;
    const val = v[0];
    this.topKey = k[0];
    const n = --this.n;
    if (n > 0) {
      const key = k[n], last = v[n];
      let i = 0;
      for (;;) {
        let c = 2 * i + 1;
        if (c >= n) break;
        if (c + 1 < n && k[c + 1] < k[c]) c++;
        if (k[c] >= key) break;
        k[i] = k[c]; v[i] = v[c];
        i = c;
      }
      k[i] = key; v[i] = last;
    }
    return val;
  }
}

/* Width of bare ground, in metres, that stops the head of the fire in every cell, for any hour from `since[i]` on.
   The same Wilson (1988) formula as in `simulate`, solved for the width; 0 where nothing burns. */
export function holdingWidth(win, weather, curing, since = null) {
  const { rows, cols, perDeg } = win, n = rows * cols;
  const { dx, dy } = cellSize(win);
  const { head } = hourlyTables(weather);
  const cc = curingCoeff(curing);
  const chance = 1 - (1 - BREACH_CUT) ** (100 / (Math.sqrt(dx * dy) * 1000)); // per 100 m, so that a whole cell holds
  const base = BREACH_A - Math.log(chance / (1 - chance));
  // hardest fire each cover can still see, hour by hour from the end of the forecast backwards
  const worst = Array.from({ length: weather.length + 1 }, () => new Float64Array(N_COVER));
  for (let h = weather.length - 1; h >= 0; h--) {
    for (let code = 0; code < N_COVER; code++) {
      let rate = head[h][code] * cc, fuel = LOADS[code];
      if (code === FOREST) {
        rate = head[h][FOREST];
        const grass = head[h][GRASS] * cc;
        if (grass > rate) { rate = grass; fuel = LOADS[GRASS]; }
      }
      worst[h][code] = Math.max(worst[h + 1][code], (HEAT * fuel * rate) / 3.6);
    }
  }
  const out = new Float64Array(n);
  for (let i = 0; i < n; i++) {
    const code = Math.floor(win.codes[i] / 10), share = NON_BURNABLE.has(code) ? 0 : 1 - (win.codes[i] % 10) / SAMPLES;
    const from = since ? Math.min(weather.length, Math.trunc(since[i])) : 0;
    const intensity = worst[from][code] * share;
    if (intensity > 0) out[i] = (base + BREACH_I * intensity) / (code === FOREST || code === SHRUB ? BREACH_TREES : BREACH_OPEN);
  }
  return out;
}

export function cellSize(win) {
  const dy = 111.195 / win.perDeg;
  return { dy, dx: dy * Math.cos(((win.north - win.rows / win.perDeg / 2) * Math.PI) / 180) };
}

/* win: { rows, cols, north, west, perDeg, codes (cover * 10 + unburnable samples), breaks (metres) }
   front: [[lat, lon], ...]; weather: [{ wind, from, temp, rh, snow }], one per hour. */
export function simulate(win, front, weather, curing, hours) {
  const { rows, cols, perDeg } = win;
  const n = rows * cols;
  const cc = curingCoeff(curing);
  const cover = new Uint8Array(n), share = new Float64Array(n), brk = Uint8Array.from(win.breaks);
  for (let i = 0; i < n; i++) {
    cover[i] = Math.floor(win.codes[i] / 10);
    share[i] = NON_BURNABLE.has(cover[i]) ? 0 : 1 - (win.codes[i] % 10) / SAMPLES;
  }
  const { dx, dy } = cellSize(win);
  const arrival = new Float64Array(n).fill(Infinity);
  const heap = new Heap();
  for (const [lat, lon] of front) {
    const r = Math.trunc((win.north - lat) * perDeg), c = Math.trunc((lon - win.west) * perDeg);
    if (r < 0 || r >= rows || c < 0 || c >= cols) continue;
    const i = r * cols + c;
    if (share[i] <= 0) { share[i] = 1; cover[i] = GRASS; }
    brk[i] = 0;
    if (arrival[i] !== 0) { arrival[i] = 0; heap.push(0, i); }
  }

  const H = Math.min(hours, weather.length);
  const { head, ecc, bearing } = hourlyTables(weather.slice(0, H));
  const dist = MOVES.map((m) => Math.hypot(m.dc * dx, m.dr * dy));
  const angle = MOVES.map((m) => Math.atan2(m.dc * dx, -m.dr * dy));
  const offsets = MOVES.map((m) => Int32Array.from([0, ...m.via.map(([a, b]) => a * cols + b)]));
  const cosHour = bearing.map((b) => Float64Array.from(angle, (a) => Math.cos(a - b)));
  const cellM = Math.sqrt(dx * dy) * 1000;
  const done = new Uint8Array(n);

  while (heap.n) {
    const idx = heap.pop(), ti = heap.topKey;
    if (done[idx]) continue;
    done[idx] = 1;
    if (ti > hours || share[idx] <= 0) continue;
    const r = Math.floor(idx / cols), c = idx - r * cols;
    const h = Math.min(Math.trunc(ti), H - 1);
    const headH = head[h], eccH = ecc[h], cosH = cosHour[h];
    for (let k = 0; k < MOVES.length; k++) {
      const rr = r + MOVES[k].dr, cc2 = c + MOVES[k].dc;
      if (rr < 0 || rr >= rows || cc2 < 0 || cc2 >= cols) continue;
      const to = rr * cols + cc2;
      if (done[to]) continue;
      const off = offsets[k], cos = cosH[k];
      let slow = 0, blocked = false;
      for (let j = 0; j < off.length; j++) {
        const p = idx + off[j], code = cover[p];
        let rate = headH[code] * cc, e = eccH[code], fuel = LOADS[code];
        if (code === FOREST) {
          rate = headH[FOREST];
          const grass = headH[GRASS] * cc;
          if (grass > rate) { rate = grass; e = eccH[GRASS]; fuel = LOADS[GRASS]; }
        }
        rate *= share[p];
        if (rate <= 0) { blocked = true; break; }
        const factor = (1 - e * cos) / (1 - e), w = brk[p];
        if (w > 0) {
          const intensity = (HEAT * fuel * rate) / factor / 3.6;
          const kw = code === FOREST || code === SHRUB ? BREACH_TREES : BREACH_OPEN;
          const p100 = 1 / (1 + Math.exp(-(BREACH_A + BREACH_I * intensity - kw * w)));
          if (1 - (1 - p100) ** (cellM / 100) < BREACH_CUT) { blocked = true; break; }
        }
        slow += factor / rate;
      }
      if (blocked) continue;
      const tn = ti + (dist[k] * slow) / off.length;
      if (tn < arrival[to]) { arrival[to] = tn; heap.push(tn, to); }
    }
  }
  return { arrival, dx, dy };
}

/* A window of the country grid around the front, padded by `reachKm`. */
export function cutWindow(grid, front, reachKm) {
  const lats = front.map((p) => p[0]), lons = front.map((p) => p[1]);
  const dLat = reachKm / 111.195;
  const dLon = reachKm / (111.195 * Math.cos(((lats.reduce((a, b) => a + b, 0) / lats.length) * Math.PI) / 180));
  const p = grid.perDeg;
  const r0 = Math.floor((grid.north - Math.max(...lats) - dLat) * p), r1 = Math.ceil((grid.north - Math.min(...lats) + dLat) * p);
  const c0 = Math.floor((Math.min(...lons) - dLon - grid.west) * p), c1 = Math.ceil((Math.max(...lons) + dLon - grid.west) * p);
  const rows = r1 - r0, cols = c1 - c0;
  const codes = new Uint8Array(rows * cols), breaks = new Uint8Array(rows * cols);
  const cs = Math.max(c0, 0), ce = Math.min(c1, grid.cols);
  if (cs < ce) {
    for (let r = Math.max(r0, 0); r < Math.min(r1, grid.rows); r++) {
      const from = r * grid.cols, to = (r - r0) * cols + cs - c0;
      codes.set(grid.codes.subarray(from + cs, from + ce), to);
      breaks.set(grid.breaks.subarray(from + cs, from + ce), to);
    }
  }
  return { rows, cols, north: grid.north - r0 / p, west: grid.west + c0 / p, perDeg: p, codes, breaks };
}

/* The first hour at which anything within `reach` cells of each cell burns. */
export function earliestNear(arrival, rows, cols, reach) {
  const pass = (src, lines, length, at) => {
    const out = new Float64Array(src.length);
    for (let l = 0; l < lines; l++) {
      for (let i = 0; i < length; i++) {
        let least = Infinity;
        for (let j = Math.max(0, i - reach); j <= Math.min(length - 1, i + reach); j++) least = Math.min(least, src[at(l, j)]);
        out[at(l, i)] = least;
      }
    }
    return out;
  };
  return pass(pass(arrival, rows, cols, (r, c) => r * cols + c), cols, rows, (c, r) => r * cols + c);
}

/* Arrival times moved to another window of the same country grid. */
export function onWindow(win, arrival, to) {
  const out = new Float64Array(to.rows * to.cols).fill(Infinity);
  const dr = Math.round((win.north - to.north) * win.perDeg), dc = Math.round((to.west - win.west) * win.perDeg);
  const left = Math.max(0, -dc), right = Math.min(to.cols, win.cols - dc);
  for (let r = Math.max(0, -dr); r < Math.min(to.rows, win.rows - dr) && left < right; r++) {
    const row = (r + dr) * win.cols + dc;
    out.set(arrival.subarray(row + left, row + right), r * to.cols + left);
  }
  return out;
}

/* Every cell under the line from one point to another, joined side to side, so no diagonal step slips between two
   of them. Points are in rows and columns of the grid. */
export function cellsUnder([r0, c0], [r1, c1], visit) {
  const R = Math.floor(r1), C = Math.floor(c1), sr = Math.sign(r1 - r0), sc = Math.sign(c1 - c0);
  const tr = 1 / Math.abs(r1 - r0), tc = 1 / Math.abs(c1 - c0);
  let r = Math.floor(r0), c = Math.floor(c0), left = Math.abs(R - r) + Math.abs(C - c);
  let nextR = (sr > 0 ? r + 1 - r0 : r0 - r) * tr, nextC = (sc > 0 ? c + 1 - c0 : c0 - c) * tc;
  visit(r, c);
  while (left-- > 0) {
    if (r !== R && c !== C && Math.abs(nextR - nextC) < 1e-6) visit(r, c + sc); // right through a corner: count both cells beside it
    if (c === C || (r !== R && nextR < nextC + 1e-6)) { r += sr; nextR += tr; } else { c += sc; nextC += tc; }
    visit(r, c);
  }
}

export function stripCells(win, points) {
  const at = ([lat, lon]) => [(win.north - lat) * win.perDeg, (lon - win.west) * win.perDeg], out = new Set();
  for (let k = 1; k < points.length; k++) {
    cellsUnder(at(points[k - 1]), at(points[k]), (r, c) => { if (r >= 0 && c >= 0 && r < win.rows && c < win.cols) out.add(r * win.cols + c); });
  }
  return [...out];
}

export function plough(win, strip) {
  for (const i of stripCells(win, strip.points)) win.breaks[i] = Math.max(win.breaks[i], strip.width);
}

/* Outline of the cells reached within `hour` as GeoJSON MultiPolygon coordinates.
   Marching squares on the arrival times; every ring keeps the burned side on its left. */
export function isochrone(win, arrival, hour, box = [0, win.rows - 1, 0, win.cols - 1]) {
  const { rows, cols, north, west, perDeg } = win;
  const at = (r, c) => (r < 0 || c < 0 || r >= rows || c >= cols ? 1e6 : Math.min(arrival[r * cols + c], 1e6));
  // a crossing lives on a grid edge: horizontal edges start at (r, c) going east, vertical ones going south
  const W = cols + 2;
  const key = (r, c, vertical) => ((r + 1) * W + c + 1) * 2 + (vertical ? 1 : 0);
  const pos = new Map(), next = new Map();
  const cross = (r, c, vertical) => {
    const k = key(r, c, vertical);
    if (!pos.has(k)) {
      const a = at(r, c), b = vertical ? at(r + 1, c) : at(r, c + 1), f = (hour - a) / (b - a);
      const rr = r + (vertical ? f : 0), c2 = c + (vertical ? 0 : f);
      pos.set(k, [west + (c2 + 0.5) / perDeg, north - (rr + 0.5) / perDeg]);
    }
    return k;
  };
  const [top, bottom, left, right] = box;
  for (let r = top - 1; r <= bottom; r++) {
    for (let c = left - 1; c <= right; c++) {
      const tl = at(r, c) <= hour, tr = at(r, c + 1) <= hour, br = at(r + 1, c + 1) <= hour, bl = at(r + 1, c) <= hour;
      const kind = (tl ? 8 : 0) | (tr ? 4 : 0) | (br ? 2 : 0) | (bl ? 1 : 0);
      if (kind === 0 || kind === 15) continue;
      const T = () => cross(r, c, false), B = () => cross(r + 1, c, false), L = () => cross(r, c, true), R = () => cross(r, c + 1, true);
      const link = (a, b) => next.set(b, a); // the table runs clockwise, GeoJSON wants the reverse
      switch (kind) {
        case 1: link(L(), B()); break;
        case 2: link(B(), R()); break;
        case 3: link(L(), R()); break;
        case 4: link(R(), T()); break;
        case 5: link(L(), B()); link(R(), T()); break; // saddle: the two corners stay apart
        case 6: link(B(), T()); break;
        case 7: link(L(), T()); break;
        case 8: link(T(), L()); break;
        case 9: link(T(), B()); break;
        case 10: link(T(), L()); link(B(), R()); break;
        case 11: link(T(), R()); break;
        case 12: link(R(), L()); break;
        case 13: link(R(), B()); break;
        case 14: link(B(), L()); break;
      }
    }
  }
  const outers = [], holes = [];
  while (next.size) {
    const start = next.keys().next().value, ring = [];
    let k = start;
    while (next.has(k)) {
      ring.push(pos.get(k));
      const to = next.get(k);
      next.delete(k);
      k = to;
    }
    if (ring.length < 3) continue;
    ring.push(ring[0]);
    const area = ringArea(ring);
    if (area > 0) outers.push({ ring, area, holes: [] });
    else holes.push(ring);
  }
  outers.sort((a, b) => a.area - b.area); // a hole belongs to the smallest ring around it
  for (const h of holes) outers.find((o) => inRing(h[0], o.ring))?.holes.push(h);
  return outers.map((o) => [o.ring, ...o.holes]);
}

function ringArea(ring) {
  let a = 0;
  for (let i = 1; i < ring.length; i++) a += ring[i - 1][0] * ring[i][1] - ring[i][0] * ring[i - 1][1];
  return a / 2;
}

function inRing([x, y], ring) {
  let inside = false;
  for (let i = 1; i < ring.length; i++) {
    const [x1, y1] = ring[i - 1], [x2, y2] = ring[i];
    if (y1 > y !== y2 > y && x < ((x2 - x1) * (y - y1)) / (y2 - y1) + x1) inside = !inside;
  }
  return inside;
}

/* Villages the fire reaches: the first hour it comes within the village's built-up radius, and `extra` km if it has any. */
export const builtRadiusKm = (population) => Math.min(8, 0.7 + 0.5 * Math.sqrt(Math.max(0, population) / 1000));

export function villagesReached(win, sim, places, hours) {
  const { rows, cols, north, west, perDeg } = win, { arrival, dx, dy } = sim;
  const out = [];
  for (const p of places) {
    const reach = builtRadiusKm(p.population) + (p.extra || 0);
    const r = (north - p.lat) * perDeg - 0.5, c = (p.lon - west) * perDeg - 0.5;
    const R = reach / dy, C = reach / dx;
    if (r + R < 0 || c + C < 0 || r - R >= rows || c - C >= cols) continue;
    let best = Infinity;
    for (let i = Math.max(0, Math.ceil(r - R)); i <= Math.min(rows - 1, r + R); i++) {
      for (let j = Math.max(0, Math.ceil(c - C)); j <= Math.min(cols - 1, c + C); j++) {
        if (Math.hypot((i - r) * dy, (j - c) * dx) <= reach) best = Math.min(best, arrival[i * cols + j]);
      }
    }
    if (best <= hours) out.push({ ...p, eta: best });
  }
  return out.sort((a, b) => a.eta - b.eta);
}

/* Rows and columns the fire touches within `hours`: [top, bottom, left, right]. */
export function reachedBox(win, arrival, hours) {
  let top = win.rows, bottom = -1, left = win.cols, right = -1;
  for (let r = 0, i = 0; r < win.rows; r++) {
    for (let c = 0; c < win.cols; c++, i++) {
      if (arrival[i] > hours) continue;
      if (r < top) top = r;
      if (r > bottom) bottom = r;
      if (c < left) left = c;
      if (c > right) right = c;
    }
  }
  return [top, bottom, left, right];
}

/* Burned area in km2 and what burned, in % (3% and up). */
export function burned(win, sim, hours) {
  const counts = new Map();
  let total = 0;
  for (let i = 0; i < sim.arrival.length; i++) {
    if (sim.arrival[i] > hours) continue;
    const code = Math.floor(win.codes[i] / 10);
    counts.set(code, (counts.get(code) || 0) + 1);
    total++;
  }
  const mix = [...counts].map(([code, n]) => [code, Math.round((100 * n) / total)]).filter(([, v]) => v >= 3).sort((a, b) => b[1] - a[1]);
  return { km2: total * sim.dx * sim.dy, mix };
}
