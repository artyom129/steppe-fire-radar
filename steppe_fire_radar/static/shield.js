/* Where to plough: the shortest strip that keeps a fire away from a village.

   The fire spreads cell to cell, so every way it can take to the village is a path on the grid.
   Cutting all of them as cheaply as possible is a minimum cut, and the maximum flow finds it exactly
   (Ford and Fulkerson 1956; Dinic 1970). Lakes, towns, and roads or rivers wide enough to hold this fire cost
   nothing, so the strip joins them up. Edge weights follow Boykov and Kolmogorov (2003), which makes the
   cost of a cut its length on the ground instead of a count of cells.

   How wide the strip has to be comes from the same Wilson (1988) formula the fire model uses, for the
   head of the fire in the worst hour still ahead. The plan is then run through the fire model itself:
   it is offered only if the village stays out of the fire. */
import { burnAll } from "./fires.js";
import { builtRadiusKm, cellSize, cellsUnder, earliestNear, holdingWidth, MOVE_RADIUS, NON_BURNABLE, stripCells, villagesReached } from "./spread.js";

const DIRS = [[-1, -1], [-1, 0], [-1, 1], [0, -1], [0, 1], [1, -1], [1, 0], [1, 1]]; // 7 - k points back
const NEVER = 1e12, WET = 1e6, BUILT = 5;
const ROUGH = new Set([1, 9]); // forest and reeds: a tractor does not get through
const MORE_WORK = 1.3;
export const MARGIN_H = 0.5; // the strip is finished at least half an hour before the fire gets to it
export const TRACTOR = { swath: 3, speed: 8, count: 1, delay: 0.5 }; // a 3 m disc harrow at 8 km/h, half an hour to get going

/* Metres of strip one cut edge stands for, by direction (Cauchy-Crofton weights on a grid of dx by dy km). */
function edgeMetres(dx, dy) {
  const diagonal = Math.hypot(dx, dy), tilt = Math.atan2(dy, dx), area = dx * dy * 1000;
  const across = (area * tilt) / (2 * dx), down = (area * (Math.PI / 2 - tilt)) / (2 * dy), slant = (area * Math.PI) / 4 / (2 * diagonal);
  return DIRS.map(([r, c]) => (r && c ? slant : r ? down : across));
}

/* Dinic's maximum flow on the 8-neighbour grid. cap[i * 8 + k] is what can pass from cell i in direction k.
   Returns the cells on the village's side of the cheapest cut, or null when no cut exists. */
export function minCut(rows, cols, cap, source, sink) {
  const n = rows * cols, step = DIRS.map(([r, c]) => r * cols + c);
  const level = new Int32Array(n), arc = new Uint8Array(n), queue = new Int32Array(n), path = new Int32Array(n);
  const inside = (i, k) => {
    const c = (i % cols) + DIRS[k][1], r = Math.floor(i / cols) + DIRS[k][0];
    return r >= 0 && c >= 0 && r < rows && c < cols;
  };
  const targets = [], starts = [];
  for (let i = 0; i < n; i++) { if (sink[i]) targets.push(i); else if (source[i]) starts.push(i); }
  let flow = 0;
  for (;;) {
    level.fill(-1);
    let head = 0, tail = 0, reached = false;
    for (const i of targets) { level[i] = 0; queue[tail++] = i; }
    while (head < tail) {
      const x = queue[head++];
      if (source[x]) { reached = true; continue; }
      for (let k = 0; k < 8; k++) {
        if (!inside(x, k)) continue;
        const y = x + step[k];
        if (level[y] >= 0 || cap[y * 8 + 7 - k] <= 0) continue;
        level[y] = level[x] + 1;
        queue[tail++] = y;
      }
    }
    if (!reached) return { flow, side: level };
    arc.fill(0);
    for (const s of starts) {
      if (level[s] < 0) continue;
      let depth = 0, x = s;
      for (;;) {
        if (sink[x]) {
          let push = Infinity;
          for (let d = 0; d < depth; d++) push = Math.min(push, cap[path[d]]);
          if (flow + push >= NEVER) return null;
          flow += push;
          let back = 0;
          for (let d = depth - 1; d >= 0; d--) {
            const e = path[d], from = e >> 3, k = e & 7;
            cap[e] -= push;
            cap[(from + step[k]) * 8 + 7 - k] += push;
            if (cap[e] <= 0) back = d;
          }
          depth = back;
          x = path[back] >> 3;
          continue;
        }
        let moved = false;
        for (; arc[x] < 8; arc[x]++) {
          const k = arc[x];
          if (cap[x * 8 + k] <= 0 || !inside(x, k)) continue;
          const y = x + step[k];
          if (level[y] !== level[x] - 1) continue;
          path[depth++] = x * 8 + k;
          x = y;
          moved = true;
          break;
        }
        if (moved) continue;
        level[x] = -1; // a dead end
        if (!depth) break;
        const e = path[--depth];
        x = e >> 3;
        arc[x]++;
      }
    }
  }
}

/* Cells to keep safe: the built-up radius, as in villagesReached, and every built-up cell of the map joined to it. */
function markVillages(win, villages) {
  const { rows, cols, north, west, perDeg } = win, { dx, dy } = cellSize(win), out = new Uint8Array(rows * cols), stack = [];
  for (const p of villages) {
    const reach = builtRadiusKm(p.population) + (p.extra || 0);
    const r = (north - p.lat) * perDeg - 0.5, c = (p.lon - west) * perDeg - 0.5, R = reach / dy, C = reach / dx;
    for (let i = Math.max(0, Math.ceil(r - R)); i <= Math.min(rows - 1, r + R); i++) {
      for (let j = Math.max(0, Math.ceil(c - C)); j <= Math.min(cols - 1, c + C); j++) {
        if (Math.hypot((i - r) * dy, (j - c) * dx) <= reach) { out[i * cols + j] = 1; stack.push(i * cols + j); }
      }
    }
  }
  while (stack.length) {
    const i = stack.pop(), r = Math.floor(i / cols), c = i % cols;
    for (const [dr, dc] of DIRS) {
      const rr = r + dr, cc = c + dc, j = rr * cols + cc;
      if (rr < 0 || cc < 0 || rr >= rows || cc >= cols || out[j] || Math.floor(win.codes[j] / 10) !== BUILT) continue;
      out[j] = 1;
      stack.push(j);
    }
  }
  return out;
}

/* Passes of the plough each cell needs before it holds every fire that can come to it. 0: a lake, a town, a wide road.
   since: for each fire, the hour from which its weather counts in a cell. */
function passesNeeded(win, fires, since, hours, swath, lit) {
  const need = new Float64Array(win.breaks.length), out = new Float64Array(need.length);
  fires.forEach((f, k) => {
    const width = holdingWidth(win, f.weather.slice(0, Math.max(1, Math.ceil(hours - f.shift))), f.curing, since[k]);
    for (let i = 0; i < need.length; i++) if (width[i] > need[i]) need[i] = width[i];
  });
  for (let i = 0; i < need.length; i++) out[i] = lit[i] ? 1 : !need[i] || need[i] < win.breaks[i] ? 0 : Math.ceil((Math.floor(need[i]) + 1 - win.breaks[i]) / swath);
  return out;
}

/* What it costs to plough here: nothing where the ground holds the fire by itself, and no price is enough for ground
   that burns before the work is done, for forest and reeds. */
const priceOf = ({ passes, lost, rough }, i) => (!passes[i] ? 0 : lost[i] || rough[i] ? NEVER : passes[i]);

/* The cheapest cut between the burning cells and the villages.
   burns: cells the fire can get to at all; lost: cells it takes before the strip is ready. */
function cheapestCut(win, state) {
  const { passes, burns, lost, village } = state, { rows, cols } = win, n = rows * cols, { dx, dy } = cellSize(win), metres = edgeMetres(dx, dy);
  const cap = new Float64Array(n * 8);
  for (let i = 0; i < n; i++) if (village[i] && lost[i]) return null;
  for (let r = 0, a = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++, a++) {
      if (!burns[a] || !passes[a]) continue; // the fire never comes here, or cannot leave
      for (let k = 0; k < 8; k++) {
        const rr = r + DIRS[k][0], cc = c + DIRS[k][1];
        if (rr < 0 || cc < 0 || rr >= rows || cc >= cols) continue;
        const b = rr * cols + cc;
        if (!burns[b] && !village[b]) continue; // houses do not burn on the grid, yet fire must not come up to them
        // ploughed in the cheaper of the two cells, but never in the village itself
        const cost = village[b] ? priceOf(state, a) : Math.min(priceOf(state, a), priceOf(state, b));
        cap[a * 8 + k] = cost >= NEVER ? NEVER : cost * metres[k];
      }
    }
  }
  const full = cap.slice();
  const cut = minCut(rows, cols, cap, lost, village);
  if (!cut) return null;
  const pieces = [];
  for (let r = 0, a = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++, a++) {
      if (cut.side[a] >= 0) continue;
      for (let k = 0; k < 8; k++) {
        if (full[a * 8 + k] <= 0) continue;
        const b = a + DIRS[k][0] * cols + DIRS[k][1];
        if (cut.side[b] < 0) continue;
        const inA = village[b] || priceOf(state, a) <= priceOf(state, b);
        pieces.push({ r, c, k, cell: inA ? a : b });
      }
    }
  }
  return { cost: cut.flow, pieces, side: cut.side };
}

const NUDGE = 0.12; // the line runs this far, in cells, inside the ground it ploughs

/* The cut as chains of cells joined side to side, each with a point of the line in it. Every cut side of a cell is
   a short border; borders that meet are one strip. */
function toPaths(win, pieces, state) {
  const { passes, burns, village, wet } = state;
  const { cols, rows } = win, W = cols + 1, ends = new Map(), borders = [], slips = new Map();
  const at = (r, c) => r * W + c, row = (i) => Math.floor(i / cols), col = (i) => i % cols;
  const add = (p, q, cell) => {
    const id = borders.push({ p, q, cell }) - 1;
    for (const x of [p, q]) ends.set(x, [...(ends.get(x) || []), id]);
  };
  for (const { r, c, k, cell } of pieces) {
    if (k === 1) add(at(r, c), at(r, c + 1), cell);
    else if (k === 6) add(at(r + 1, c), at(r + 1, c + 1), cell);
    else if (k === 3) add(at(r, c), at(r + 1, c), cell);
    else if (k === 4) add(at(r, c + 1), at(r + 1, c + 1), cell);
    else { // a diagonal step slips past a corner
      const x = at(r + (DIRS[k][0] > 0), c + (DIRS[k][1] > 0));
      if (!slips.has(x)) slips.set(x, { cell, ends: [r * cols + c, (r + DIRS[k][0]) * cols + c + DIRS[k][1]] });
    }
  }
  const price = (i) => (village[i] ? NEVER : wet[i] ? WET : priceOf(state, i));
  const near = (cell, x) => { // the corner x, moved a little into the cell
    const r = Math.floor(x / W), c = x % W;
    return { cell, r: r + (row(cell) >= r ? NUDGE : -NUDGE), c: c + (col(cell) >= c ? NUDGE : -NUDGE) };
  };
  const centre = (cell) => ({ cell, r: row(cell) + 0.5, c: col(cell) + 0.5 });
  const around = (x) => {
    const r = Math.floor(x / W), c = x % W;
    return [[r - 1, c - 1], [r - 1, c], [r, c - 1], [r, c]].filter(([a, b]) => a >= 0 && b >= 0 && a < rows && b < cols).map(([a, b]) => a * cols + b);
  };
  const turn = (path, x, to) => { // round the corner x: two cells that touch only there get a third one between them
    const last = path.at(-1)?.cell;
    if (last != null) {
      const down = (row(to.cell) - row(last)) * cols, right = col(to.cell) - col(last);
      if (down && right) path.push(near(price(last + down) <= price(last + right) ? last + down : last + right, x));
    }
    path.push(to);
  };
  // the strip has to reach the road or the shore it leans on, or run out where the fire does not come
  const anchor = (x, cell) => {
    const side = (i) => (row(i) === row(cell) || col(i) === col(cell) ? 0 : 1);
    const wall = around(x).filter((i) => passes[i] === 0 && !village[i]).sort((a, b) => side(a) - side(b))[0];
    if (wall != null) return wet[wall] ? near(wall, x) : centre(wall); // the shore, or the road somewhere in the cell
    const calm = around(x).filter((i) => !burns[i] && !village[i]).sort((a, b) => side(a) - side(b))[0];
    return calm == null ? null : near(calm, x);
  };

  const paths = [], used = new Uint8Array(borders.length);
  const walk = (first, from) => {
    const path = [], start = ends.get(from).length % 2 ? anchor(from, borders[first].cell) : null;
    let id = first, x = from;
    if (start) path.push(start);
    while (id != null) {
      used[id] = 1;
      const b = borders[id], y = b.p === x ? b.q : b.p;
      turn(path, x, near(b.cell, x));
      path.push(near(b.cell, y));
      x = y;
      id = ends.get(x).find((j) => !used[j]);
    }
    path.closed = x === from;
    const stop = path.closed ? path[0] : anchor(x, path.at(-1).cell);
    if (stop) turn(path, x, stop);
    paths.push(path);
  };
  for (const [x, ids] of ends) if (ids.length % 2) for (const id of ids) if (!used[id]) walk(id, x);
  borders.forEach((b, id) => { if (!used[id]) walk(id, b.p); });
  // two walls that touch only at a corner: no border shows the gap between them, only the step that slips through
  for (const [x, slip] of slips) {
    if (ends.has(x)) continue;
    const [one, two] = around(x).filter((i) => !slip.ends.includes(i));
    paths.push([centre(one), near(slip.cell, x), centre(two)]);
  }
  return paths;
}

/* Pull the chain tight like a rope: the cheapest line through its corners that stays off the houses, the water, the forest
   and the burnt ground. The price of a leg is its length times the passes its hardest cell needs. Null if there is no such line.
   A rope hooked round a peg cannot be pulled past it: `pegs` are the villages and the fire, and no leg may sweep
   half a turn or more around one of them. */
function pull(win, path, state) {
  const { passes, village, wet, pegs } = state;
  const { dx, dy } = cellSize(win);
  if (path.closed) { // start a ring at its northernmost corner, which stays a corner of the tight line too
    const loop = path.slice(0, -1), top = loop.reduce((best, p, i) => (p.r < loop[best].r ? i : best), 0);
    path = [...loop.slice(top), ...loop.slice(0, top + 1)];
  }
  const n = path.length, cost = new Float64Array(n).fill(Infinity), from = new Int32Array(n), legs = new Array(n);
  const swept = pegs.map(([r, c]) => {
    const turned = new Float64Array(n);
    for (let i = 1; i < n; i++) {
      const a = Math.atan2(path[i - 1].r - r, path[i - 1].c - c), b = Math.atan2(path[i].r - r, path[i].c - c);
      turned[i] = turned[i - 1] + Math.atan2(Math.sin(b - a), Math.cos(b - a));
    }
    return turned;
  });
  cost[0] = 0;
  const shores = new Set([path[0].cell, path[n - 1].cell]); // the line may end at the water, not cross it
  for (let i = 0; i < n - 1; i++) {
    if (cost[i] === Infinity) continue;
    for (let j = i + 1; j < Math.min(n, i + 60); j++) {
      const a = path[i], b = path[j], km = Math.hypot((b.c - a.c) * dx, (b.r - a.r) * dy);
      let hard = 1, blocked = swept.some((t) => Math.abs(t[j] - t[i]) >= Math.PI);
      if (blocked) continue;
      cellsUnder([a.r, a.c], [b.r, b.c], (r, c) => {
        const x = r * win.cols + c;
        if (village[x] || priceOf(state, x) >= NEVER || (wet[x] && j > i + 1 && !shores.has(x))) blocked = true;
        else if (passes[x] > hard) hard = passes[x];
      });
      const total = cost[i] + km * hard + 0.03; // a turn costs the driver a little too
      if (!blocked && total < cost[j]) { cost[j] = total; from[j] = i; legs[j] = { km, passes: hard }; }
    }
  }
  if (cost[n - 1] === Infinity) return null;
  const out = [];
  for (let j = n - 1; j > 0; j = from[j]) out.unshift({ ...legs[j], a: path[from[j]], b: path[j] });
  return out;
}

/* Strips as a driver needs them: points, length, width, passes. */
function toStrips(win, paths, state, swath) {
  const strips = [], point = (p) => [win.north - p.r / win.perDeg, win.west + p.c / win.perDeg];
  for (const path of paths) {
    const legs = pull(win, path, state);
    if (!legs) return null;
    const runs = [];
    for (const leg of legs) {
      if (runs.at(-1)?.passes === leg.passes) { runs.at(-1).points.push(leg.b); runs.at(-1).km += leg.km; } else runs.push({ passes: leg.passes, km: leg.km, points: [leg.a, leg.b] });
    }
    for (let j = 0; j < runs.length;) { // a short stretch takes the passes of a harder one beside it
      const host = [runs[j - 1], runs[j + 1]].filter((r) => r && r.passes > runs[j].passes).sort((a, b) => a.passes - b.passes)[0];
      if (!host || runs[j].km >= 0.8) { j++; continue; }
      const [one, two] = host === runs[j - 1] ? [host, runs[j]] : [runs[j], host];
      runs.splice(runs.indexOf(one), 2, { passes: host.passes, km: one.km + two.km, points: [...one.points, ...two.points.slice(1)] });
      j = 0;
    }
    for (const run of runs) {
      const points = run.points.map(point), cells = stripCells(win, points), dug = cells.filter((i) => state.passes[i] > 0);
      const beside = dug.length > 0 && dug.filter((i) => win.breaks[i] > 0).length > dug.length / 2; // widens a road too narrow to hold
      strips.push({ points, km: run.km, passes: run.passes, width: run.passes * swath, beside, cells });
    }
  }
  return strips;
}

const sum = (list, f) => list.reduce((a, x) => a + f(x), 0);

/* The window with the strips in the ground. A strip beside a road adds to the bare width the road already has. */
export function withStrips(win, strips) {
  const breaks = win.breaks.slice();
  for (const s of strips) for (const i of stripCells(win, s.points)) breaks[i] = Math.max(breaks[i], Math.min(255, win.breaks[i] + s.width));
  return { ...win, breaks };
}

/* Strips with these passes, from the one that is quickest to plough to ones nearer to the village, where the fire comes
   later. `least` is the smallest job there is, even when there is no time for it. */
function search(ground, state, { arrival, hours, ready, rate, swath }) {
  const { lost, lit, rough } = state, plans = [], take = (done) => { for (let i = 0; i < lost.length; i++) lost[i] = lit[i] || arrival[i] <= done + MARGIN_H ? 1 : 0; };
  let done = ready + 0.1, least = null;
  for (let tries = 0; done < hours && tries < 24; tries++) {
    take(done);
    const cut = cheapestCut(ground, state);
    if (!cut) break;
    const strips = toStrips(ground, toPaths(ground, cut.pieces, state), state, swath);
    if (!strips) { done += 0.25; continue; }
    const km = sum(strips, (s) => s.km), work = sum(strips, (s) => s.km * s.passes) / rate;
    least ??= { km, work };
    // more time for the work, less ground left for it: on to the hour at which even the cheapest cut could be done
    if (ready + work > done + 1e-9) { done = Math.max(done + 0.1, ready + cut.cost / 1000 / rate); continue; }
    const fireAt = Math.min(hours, ...strips.flatMap((s) => s.cells.map((i) => arrival[i]))), startBy = fireAt - MARGIN_H - work;
    if (startBy < ready - 1e-9) { done += 0.1; continue; } // the fire comes round to one end of it too soon
    plans.push({ strips, km, work, fireAt, startBy });
    if (work > plans[0].work * MORE_WORK) break;
    done = Math.max(done + 0.5, fireAt - MARGIN_H);
  }
  let why = "late";
  if (!plans.length && !least) { // is it the fire that is too close, or the forest that is in the way
    take(ready + 0.1);
    if (cheapestCut(ground, { ...state, rough: new Uint8Array(rough.length) })) why = "rough";
  }
  return { plans, least, why };
}

/* When there is no time for the cheapest cut: plain arcs close to the village on the side the fire comes from. They are
   shorter than a line that goes from road to road, and the driver sees the whole of it. The least work first. */
function arcs(win, { passes, rough, wet, village: homes }, arrival, village, { hours, ready, rate, swath }) {
  const k = Math.cos((village.lat * Math.PI) / 180), core = builtRadiusKm(village.population) + (village.extra || 0), out = [];
  const around = (km, turn) => [village.lat + (km * Math.cos(turn)) / 111.195, village.lon + (km * Math.sin(turn)) / (111.195 * k)];
  const cellAt = ([lat, lon]) => Math.floor((win.north - lat) * win.perDeg) * win.cols + Math.floor((lon - win.west) * win.perDeg);
  let from = 0, first = Infinity;
  for (let turn = 0; turn < 2 * Math.PI; turn += 0.1) { const t = arrival[cellAt(around(core + 0.3, turn))]; if (t < first) { first = t; from = turn; } }
  for (const beyond of [0.45, 0.9, 1.6, 3]) {
    for (const half of [40, 70, 110, 180]) {
      const points = [];
      for (let a = -half; a <= half; a += 5) points.push(around(core + beyond, from + (a * Math.PI) / 180));
      const cells = stripCells(win, points);
      if (cells.some((i) => rough[i] || wet[i] || homes[i])) continue;
      const hard = cells.reduce((m, i) => Math.max(m, passes[i]), 0), km = ((core + beyond) * half * Math.PI) / 90, work = (km * hard) / rate;
      const fireAt = cells.reduce((m, i) => Math.min(m, arrival[i]), hours), startBy = fireAt - MARGIN_H - work;
      if (hard && startBy >= ready) out.push({ strips: [{ points, km, passes: hard, width: hard * swath, beside: false, cells }], km, work, fireAt, startBy });
    }
  }
  return out.sort((a, b) => a.work - b.work).slice(0, 6);
}

/* A strip against fires that are already burning.
   sim: the fires without the strip. villages: who to protect, all of them at once.
   now: hours since the start of the forecast at which the call for a tractor goes out.
   One fire is given as { front, weather, curing }, several as `fires` from static/fires.js. */
export function planStrip(win, sim, { fires, front, weather, curing, hours, villages, tractor = TRACTOR, now = 0 }) {
  fires ??= [{ front, weather, curing, shift: 0, own: sim.arrival, joined: true }];
  const n = win.rows * win.cols, { arrival } = sim, breaks = win.breaks.slice(), lit = new Uint8Array(n);
  for (const f of fires) if (f.joined) for (let i = 0; i < n; i++) if (f.own[i] <= 0) lit[i] = 1;
  for (let i = 0; i < n; i++) if (lit[i]) breaks[i] = 0; // a satellite saw it burn: neither the road nor the bare ground there holds the fire any more
  const ground = { ...win, breaks };
  const fronts = fires.filter((f) => f.joined).flatMap((f) => f.front), cover = (set) => Uint8Array.from(win.codes, (code) => (set.has(Math.floor(code / 10)) ? 1 : 0));
  const state = {
    lit, lost: new Uint8Array(n), village: markVillages(win, villages), rough: cover(ROUGH), wet: cover(NON_BURNABLE),
    pegs: pegsOf(win, [...villages.map((v) => [v.lat, v.lon]), ...fronts.filter((_, i) => i % Math.ceil(fronts.length / 40) === 0)]),
  };
  const ready = now + tractor.delay, limits = { arrival, hours, ready, rate: tractor.speed * tractor.count, swath: tractor.swath };
  let cheapest = null;
  // First by the hour the fire comes to each cell. The model also steps over cells, up to twelve at once, in the weather
  // of the hour the step begins: if that carries it across, every cell counts from the hour the fire is a step away.
  for (const step of [0, MOVE_RADIUS]) {
    const since = fires.map((f) => (step ? earliestNear(f.own, win.rows, win.cols, step) : f.own)), burns = new Uint8Array(n);
    since.forEach((own, k) => { for (let i = 0; i < n; i++) if (own[i] + fires[k].shift <= hours) burns[i] = 1; });
    const ways = { ...state, burns, passes: passesNeeded(ground, fires, since, hours, tractor.swath, lit) }, { plans, least, why } = search(ground, ways, limits);
    if (least?.km > 0.05) cheapest = least;
    // a little more ploughing is worth it when it leaves more time to start
    const worth = plans.length ? plans.filter((p) => p.work <= plans[0].work * MORE_WORK).sort((a, b) => b.startBy - a.startBy) : villages.length === 1 ? arcs(ground, ways, arrival, villages[0], limits) : [];
    for (const plan of worth) {
      if (plan.km < 0.05) continue; // roads and water alone are not a plan
      const fenced = withStrips(win, plan.strips), after = burnAll(fenced, fires);
      if (villagesReached(win, after, villages, hours).length) continue;
      return { ok: true, ...plan, strips: plan.strips.map(({ cells, ...s }) => s), finish: ready + plan.work, sim: after, win: fenced };
    }
    if (!plans.length) return { ok: false, why, cheapest };
  }
  return { ok: false, why: "leaks", cheapest };
}

const pegsOf = (win, points) => points.map(([lat, lon]) => [(win.north - lat) * win.perDeg, (lon - win.west) * win.perDeg]);
