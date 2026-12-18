"""Fire spread over a land cover grid: arrival time of the fire in every cell.

The ellipse model (spread.py) assumes the same dry grass everywhere. Here each cell has its
own cover: grass, shrub, crop and reed burn by the CSIRO grassland model; forest by the
Canadian FBP system, fuel type C-3 (mature pine, the usual stand-in for Scots pine), or
the grass under the trees, whichever is faster (on the 2023 replay C-3 alone ran at half
the observed daytime speed in the Semey pine forest);
water, built-up land and snow do not burn. A cell that is partly water or town spreads
slower in proportion to the share that can burn.

Arrival times come from a shortest-path search (Dijkstra) over 16 neighbours. The rate of
spread from a cell towards a neighbour follows the fire ellipse of that hour's wind:

    R(theta) = R_head * (1 - e) / (1 - e * cos(theta)),  e = sqrt(1 - 1/LB^2)

theta is the angle between the step and the spread direction. Weather changes every hour
and is taken at the time the fire leaves the cell, which keeps the search exact
(a later start never gives an earlier arrival).

Roads, railways, rivers and canals narrower than a cell (from OpenStreetMap) are partial
breaks. A step that leaves or crosses such a cell has to breach it. The chance that a grass
fire breaches a bare strip w metres wide, per 100 m of fire line, is Wilson's (1988) logistic fit

    P100 = 1 / (1 + exp(-(1.36 + 0.00036 * I - k * w))),  k = 0.99, or 0.38 with trees or shrubs within 20 m

with Byram's fireline intensity I = H * fuel load * rate of spread (kW/m), using the rate in the
direction of the step: the head of a fire jumps a road that stops its flanks. Over a cell of
length L the chance is 1 - (1 - P100)^(L / 100) (Swedosh et al. 2021). The search is
deterministic, so the fire crosses where that chance is at least one half: the median outcome.
Spotting by embers is not modelled.

Sources:
  * Wilson A.A.G. (1988) Width of firebreak that is necessary to stop grass fires: some field
    experiments. Can. J. For. Res. 18: 682-687. Coefficients as reprinted by Frost et al. (2022) Fire 5(3): 78.
  * Swedosh W. et al. (2021) Incorporating directionality in the modelling of firebreaks. MODSIM 2021.
  * Forestry Canada Fire Danger Group (1992) Development and structure of the Canadian Forest
    Fire Behavior Prediction System. Information Report ST-X-3. C-3 rate of spread, ISI, LB.
  * Van Wagner C.E. (1987) Development and structure of the Canadian Forest Fire Weather
    Index System. Forestry Technical Report 35. Equilibrium moisture, FFMC, ISI.
  * Finney M.A. (2002) Fire growth using minimum travel time methods. Can. J. For. Res. 32.
"""

from __future__ import annotations

import heapq
import math
from dataclasses import dataclass

import contourpy
import numpy as np
from numba import njit
from shapely.geometry import MultiPolygon, Polygon
from shapely.ops import unary_union

from .geo import LocalFrame
from .landcover import COVER, NON_BURNABLE, SAMPLES, Window
from .spread import (
    PASTURE,
    SNOW_STOP_M,
    Step,
    Weather,
    curing_coeff,
    head_ros_kmh,
    hourly_steps,
    length_to_breadth,
)

FOREST = 1
# cover code -> CSIRO pasture class for the grass-like covers
GRASS_LIKE = {0: "natural", 2: "natural", 3: "natural", 4: "grazed", 6: "eaten_out", 9: "natural", 10: "eaten_out"}
N_COVER = len(COVER)
assert set(GRASS_LIKE) | {FOREST} | set(NON_BURNABLE) == set(COVER) and all(p in PASTURE for p in GRASS_LIKE.values())

# FBP C-3 (Forestry Canada 1992)
C3_A, C3_B, C3_C = 110.0, 0.0444, 3.0

# Fire break breaching (Wilson 1988)
HEAT_KJ_KG = 18600.0  # heat yield of fine fuel
PASTURE_LOAD = {"natural": 0.45, "grazed": 0.30, "eaten_out": 0.15}  # kg/m2, assumed typical steppe loads
C3_LOAD = 1.36  # kg/m2: FBP C-3 surface fuel consumption at buildup index 50
BREACH_A, BREACH_I = 1.36, 0.00036
BREACH_W_OPEN, BREACH_W_TREES = 0.99, 0.38
BREACH_CUT = 0.5


def breach_probability(intensity_kw_m: float, width_m: float, trees: bool, length_m: float = 100.0) -> float:
    """Chance that a fire line `length_m` long breaches a bare strip (Wilson 1988, per 100 m, extended binomially)."""
    k = BREACH_W_TREES if trees else BREACH_W_OPEN
    p100 = 1 / (1 + math.exp(-(BREACH_A + BREACH_I * intensity_kw_m - k * width_m)))
    return 1 - (1 - p100) ** (length_m / 100)


def fuel_loads() -> np.ndarray:
    load = np.zeros(N_COVER)
    for code, pasture in GRASS_LIKE.items():
        load[code] = PASTURE_LOAD[pasture]
    load[FOREST] = C3_LOAD
    return load


def fine_fuel_moisture(temp_c: float, rh: float) -> float:
    """Equilibrium moisture of fine dead fuel when drying, % (Van Wagner 1987, eq. 2a).

    Rain is not tracked, so this is the dry case: on a wet day the real fuel is moister.
    """
    rh = min(100.0, max(0.0, rh))
    ed = 0.942 * rh**0.679 + 11 * math.exp((rh - 100) / 10) + 0.18 * (21.1 - temp_c) * (1 - math.exp(-0.115 * rh))
    return max(1.0, ed)


def initial_spread_index(moisture: float, wind_kmh: float) -> float:
    ff = 91.9 * math.exp(-0.1386 * moisture) * (1 + moisture**5.31 / 4.93e7)
    return 0.208 * math.exp(0.05039 * wind_kmh) * ff


def forest_ros_kmh(wind_kmh: float, temp_c: float, rh: float) -> float:
    """FBP C-3 head fire rate of spread, km/h, at the standard buildup (BUI effect = 1)."""
    isi = initial_spread_index(fine_fuel_moisture(temp_c, rh), wind_kmh)
    return C3_A * (1 - math.exp(-C3_B * isi)) ** C3_C * 0.06


def forest_lbr(wind_kmh: float) -> float:
    return 1.0 + 8.729 * (1 - math.exp(-0.030 * wind_kmh)) ** 2.155


def hourly_tables(weather: list[Weather]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Per hour and cover: head rate (km/h, grass at full curing), ellipse eccentricity; spread bearing."""
    hours = len(weather)
    head = np.zeros((hours, N_COVER))
    ecc = np.zeros((hours, N_COVER))
    bearing = np.zeros(hours)
    full = curing_coeff(100)
    for h, w in enumerate(weather):
        bearing[h] = math.radians(w.spread_bearing)
        if w.snow_m >= SNOW_STOP_M:
            continue
        grass_e = math.sqrt(max(0.0, 1 - length_to_breadth(w.wind_kmh) ** -2))
        for code, pasture in GRASS_LIKE.items():
            head[h, code] = head_ros_kmh(w.wind_kmh, w.temp_c, w.rh, 100, pasture) / full
            ecc[h, code] = grass_e
        head[h, FOREST] = forest_ros_kmh(w.wind_kmh, w.temp_c, w.rh)
        ecc[h, FOREST] = math.sqrt(max(0.0, 1 - forest_lbr(w.wind_kmh) ** -2))
    return head, ecc, bearing


def cell_factors(window: Window, curing: np.ndarray | float) -> tuple[np.ndarray, np.ndarray]:
    """Per cell: share that can burn (0 for water, towns, snow) and the grass curing coefficient."""
    cover = window.cover
    cure = np.broadcast_to(np.asarray(curing, dtype=float), cover.shape)
    cc = 1.036 / (1 + 103.989 * np.exp(-0.0996 * (cure - 20)))
    cc = np.where(cure < 20, 0.0, cc)
    share = 1 - window.stop / SAMPLES
    share = np.where(np.isin(cover, NON_BURNABLE), 0.0, share)
    return share.astype(np.float64), cc.astype(np.float64)


def lattice_moves(radius: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """All steps (dr, dc) with max(|dr|, |dc|) <= radius and no common divisor, plus the cells each passes over."""
    moves = [
        (dr, dc)
        for dr in range(-radius, radius + 1)
        for dc in range(-radius, radius + 1)
        if (dr or dc) and math.gcd(dr, dc) == 1
    ]
    span = max(max(abs(a), abs(b)) for a, b in moves)
    via = np.zeros((len(moves), span, 2), dtype=np.int64)
    count = np.zeros(len(moves), dtype=np.int64)
    for k, (dr, dc) in enumerate(moves):
        m = max(abs(dr), abs(dc))
        cells = {(round(dr * j / m), round(dc * j / m)) for j in range(1, m)}
        for i, (a, b) in enumerate(sorted(cells, key=lambda ab: abs(ab[0]) + abs(ab[1]))):
            via[k, i] = (a, b)
        count[k] = len(cells)
    return np.array(moves, dtype=np.int64), via, count


MOVE_RADIUS = 12  # 368 directions; at radius 5 a narrow wind ellipse came out ~40% too thin
MOVES, VIA, VIA_COUNT = lattice_moves(MOVE_RADIUS)
LOADS = fuel_loads()


@njit(cache=True)
def _arrival(  # pragma: no cover
    cover, share, cure, head, ecc, bearing, sources, dx, dy, t_max, moves, via, via_count, breaks, load
):
    rows, cols = cover.shape
    hours = head.shape[0]
    n = moves.shape[0]
    dist = np.empty(n)
    angle = np.empty(n)
    for k in range(n):
        east = moves[k, 1] * dx
        north = -moves[k, 0] * dy
        dist[k] = math.sqrt(east * east + north * north)
        angle[k] = math.atan2(east, north)
    cell_m = math.sqrt(dx * dy) * 1000.0  # fire line length a cell holds
    t = np.full((rows, cols), np.inf)
    done = np.zeros((rows, cols), dtype=np.bool_)
    heap = [(0.0, np.int64(0))]
    heap.pop()
    for s in sources:
        t.flat[s] = 0.0
        heap.append((0.0, np.int64(s)))
    heapq.heapify(heap)
    while heap:
        ti, idx = heapq.heappop(heap)
        r = idx // cols
        c = idx % cols
        if done[r, c]:
            continue
        done[r, c] = True
        if ti > t_max or share[r, c] <= 0.0:
            continue  # arrival recorded; nothing spreads out of a cell that cannot burn
        h = min(int(ti), hours - 1)
        b = bearing[h]
        for k in range(n):
            rr = r + moves[k, 0]
            cc = c + moves[k, 1]
            if rr < 0 or rr >= rows or cc < 0 or cc >= cols or done[rr, cc]:
                continue
            # slowness averaged over the start cell and every cell the step crosses
            slow = 0.0
            blocked = False
            for j in range(-1, via_count[k]):
                if j < 0:
                    pr, pc = r, c
                else:
                    pr, pc = r + via[k, j, 0], c + via[k, j, 1]
                code = cover[pr, pc]
                rate = head[h, code] * cure[pr, pc]
                e = ecc[h, code]
                fuel = load[code]
                if code == 1:  # forest: pine litter (C-3) or the grass under the trees, whichever runs faster
                    rate = head[h, 1]
                    grass = head[h, 3] * cure[pr, pc]
                    if grass > rate:
                        rate, e, fuel = grass, ecc[h, 3], load[3]
                rate *= share[pr, pc]
                if rate <= 0.0:
                    blocked = True
                    break
                factor = (1 - e * math.cos(angle[k] - b)) / (1 - e)
                w = breaks[pr, pc]
                if w > 0:  # a road, railway or river: breached by flame contact only if intense enough
                    intensity = HEAT_KJ_KG * fuel * rate / factor / 3.6  # kW/m, rate along the step in m/s
                    kw = BREACH_W_TREES if code == 1 or code == 2 else BREACH_W_OPEN
                    p100 = 1.0 / (1.0 + math.exp(-(BREACH_A + BREACH_I * intensity - kw * w)))
                    if 1.0 - (1.0 - p100) ** (cell_m / 100.0) < BREACH_CUT:
                        blocked = True
                        break
                slow += factor / rate
            if blocked:
                continue
            tn = ti + dist[k] * slow / (via_count[k] + 1)
            if tn < t[rr, cc]:
                t[rr, cc] = tn
                heapq.heappush(heap, (tn, np.int64(rr * cols + cc)))
    return t


@dataclass
class Spread:
    window: Window
    arrival: np.ndarray  # hours after the latest image, inf where the fire does not reach
    dx_km: float
    dy_km: float

    def arrival_at(self, lat: float, lon: float) -> float:
        idx = self.window.index(lat, lon)
        return float(self.arrival[idx]) if idx else math.inf

    def cover_mix(self, hours: float) -> dict[str, int]:
        """Share of each cover in the area reached within `hours`, in % (3% and up)."""
        reached = self.arrival <= hours
        if not reached.any():
            return {}
        codes, counts = np.unique(self.window.cover[reached], return_counts=True)
        total = counts.sum()
        out = {COVER[int(c)]: round(100 * n / total) for c, n in zip(codes, counts, strict=True)}
        return {k: v for k, v in sorted(out.items(), key=lambda kv: -kv[1]) if v >= 3}


def steps_for_cover(weather: list[Weather], curing: float, cover: int) -> list[Step]:
    """Hourly head rate at the fire itself, for the cover it burns in."""
    grass = hourly_steps(weather, curing, GRASS_LIKE.get(cover, "natural"))
    if cover != FOREST:
        return grass
    out = []
    for g, w in zip(grass, weather, strict=True):
        pine = 0.0 if w.snow_m >= SNOW_STOP_M else forest_ros_kmh(w.wind_kmh, w.temp_c, w.rh)
        out.append(g if g.ros_kmh >= pine else Step(hour=g.hour, weather=w, ros_kmh=pine, lbr=forest_lbr(w.wind_kmh)))
    return out


def max_reach_km(head: np.ndarray, hours: int) -> float:
    return float(head[:hours].max(axis=1).sum()) if hours else 0.0


def simulate(
    window: Window,
    front: list[tuple[float, float]],
    weather: list[Weather],
    curing: np.ndarray | float,
    hours: int,
    breaks: bool = True,
) -> Spread:
    head, ecc, bearing = hourly_tables(weather[:hours])
    share, cure = cell_factors(window, curing)
    lat_mid = window.north - window.shape[0] / window.per_deg / 2
    dy = 111.195 / window.per_deg
    dx = dy * math.cos(math.radians(lat_mid))
    sources = []
    cover = window.cover.astype(np.int64)
    brk = np.zeros(window.shape, dtype=np.uint8)
    if breaks and window.breaks is not None:
        brk = window.breaks.copy()
    for lat, lon in front:
        idx = window.index(lat, lon)
        if idx is None:
            continue
        r, c = idx
        if share[r, c] <= 0:  # a hotspot on a river pixel is still a burning cell
            share[r, c], cover[r, c] = 1.0, 3
        brk[r, c] = 0  # a fire seen on a road cell already burns on both sides of it
        sources.append(r * window.shape[1] + c)
    if not sources:
        return Spread(window, np.full(window.shape, np.inf), dx, dy)
    arrival = _arrival(
        cover,
        share,
        cure,
        head,
        ecc,
        bearing,
        np.array(sorted(set(sources)), dtype=np.int64),
        dx,
        dy,
        hours,
        MOVES,
        VIA,
        VIA_COUNT,
        brk,
        LOADS,
    )
    return Spread(window, arrival, dx, dy)


def zones(spread: Spread, hours: list[int], frame: LocalFrame) -> list[Polygon | MultiPolygon]:
    """Areas reached within each of `hours`, as polygons in the fire's local frame (km)."""
    w = spread.window
    lats = w.lat_centers()[::-1]  # contourpy wants increasing coordinates
    lons = w.lon_centers()
    z = np.where(np.isfinite(spread.arrival), spread.arrival, 1e6)[::-1]
    gen = contourpy.contour_generator(lons, lats, z, fill_type=contourpy.FillType.OuterOffset)
    out = []
    for h in hours:
        polys = []
        points, offsets = gen.filled(-1.0, float(h))
        for pts, offs in zip(points, offsets, strict=True):
            rings = [[frame.to_xy(lat, lon) for lon, lat in pts[a:b]] for a, b in zip(offs[:-1], offs[1:], strict=True)]
            if len(rings[0]) >= 4:
                polys.append(Polygon(rings[0], [r for r in rings[1:] if len(r) >= 4]).buffer(0))
        out.append(unary_union(polys) if polys else Polygon())
    return out
