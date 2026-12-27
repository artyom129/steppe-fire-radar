"""Bundle the road network of Kazakhstan from OpenStreetMap (ODbL), to tell which way out of a village stays open.

Everything from motorways down to unclassified village roads is kept. Streets and field tracks are kept only where
they are the link: the shortest way from a village to the network, or between two parts of it that no road joins.
Nodes with nothing to decide (one way in, one way out, same road) are folded into the line between their neighbours.

Source: the country extract from Geofabrik (kazakhstan-latest.osm.pbf, about 230 MB), read locally.
Needs osmium (only for this script):  pip install osmium==4.4.0
Run:  python tools/build_roads.py path/to/kazakhstan-latest.osm.pbf
"""

from __future__ import annotations

import gzip
import heapq
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import osmium
import shapely

from steppe_fire_radar.places import Atlas

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "roads.bin.gz"
SCALE = 10_000  # 1e-4 degree, about 10 m
SIMPLIFY_DEG = 0.0006  # about 50 m, far below a cell of the fire grid
VILLAGE_ACCESS_KM = 3.0  # a village further than this from any road or track has no road here
CLASSES = ("motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "track")
MAIN = 6  # classes below this index are always kept
ALIAS = {"living_street": "residential", "road": "unclassified"}
CLOSED = {"no", "private"}


def dist_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot((a[0] - b[0]) * 111.195, (a[1] - b[1]) * 111.195 * math.cos(math.radians((a[0] + b[0]) / 2)))


def read(path: str) -> tuple[list[tuple[int, str, list[int]]], dict[int, tuple[float, float]]]:
    ways, where = [], {}
    reader = osmium.FileProcessor(path).with_locations().with_filter(osmium.filter.KeyFilter("highway"))
    for way in reader:
        if not way.is_way():
            continue
        kind = way.tags["highway"].removesuffix("_link")
        kind = ALIAS.get(kind, kind)
        if kind not in CLASSES or way.tags.get("access") in CLOSED or way.tags.get("ice_road") == "yes":
            continue
        nodes = []
        for n in way.nodes:
            if n.location.valid():
                nodes.append(n.ref)
                where[n.ref] = (n.lat, n.lon)
        if len(nodes) > 1:
            ways.append((CLASSES.index(kind), way.tags.get("ref", "").split(";")[0].strip(), nodes))
    return ways, where


def split(ways, where):
    """Edges between junctions: (a, b, class, ref, km, nodes)."""
    uses = defaultdict(int)
    for _, _, nodes in ways:
        for n in nodes:
            uses[n] += 1
        uses[nodes[0]] += 1
        uses[nodes[-1]] += 1
    edges = []
    for kind, ref, nodes in ways:
        start, km = 0, 0.0
        for i in range(1, len(nodes)):
            km += dist_km(where[nodes[i - 1]], where[nodes[i]])
            if uses[nodes[i]] > 1:
                if nodes[start] != nodes[i]:
                    edges.append((nodes[start], nodes[i], kind, ref, km, nodes[start : i + 1]))
                start, km = i, 0.0
    return edges


def links(edges, where, places) -> set[int]:
    """Streets and tracks worth keeping: from villages to the network, and between parts of the network."""
    around = defaultdict(list)
    for i, e in enumerate(edges):
        around[e[0]].append(i)
        around[e[1]].append(i)
    core = {n for e in edges if e[2] < MAIN for n in e[:2]}
    km, via, root = dict.fromkeys(core, 0.0), {}, {n: n for n in core}
    heap = [(0.0, n) for n in core]
    heapq.heapify(heap)
    while heap:
        d, n = heapq.heappop(heap)
        if d > km[n]:
            continue
        for i in around[n]:
            a, b, kind, _, length, _ = edges[i]
            if kind < MAIN:
                continue
            m, nd = (b if a == n else a), d + length
            if nd < km.get(m, math.inf):
                km[m], via[m], root[m] = nd, i, root[n]
                heapq.heappush(heap, (nd, m))

    keep: set[int] = set()

    def trace(n):
        while n in via and via[n] not in keep:
            keep.add(via[n])
            a, b = edges[via[n]][:2]
            n = b if a == n else a

    # from each village without a proper road beside it: the way to the network
    grid = defaultdict(list)
    for n in km:
        lat, lon = where[n]
        grid[int(lat * 25), int(lon * 25)].append(n)
    lone = 0
    for p in places:
        r, c = int(p.lat * 25), int(p.lon * 25)
        near = [n for i in range(r - 1, r + 2) for j in range(c - 2, c + 3) for n in grid[i, j]]
        best = min(near, key=lambda n: dist_km(where[n], (p.lat, p.lon)) * 2 + km[n], default=None)
        if best is None or dist_km(where[best], (p.lat, p.lon)) > VILLAGE_ACCESS_KM:
            lone += 1
            continue
        trace(best)
    print(f"{lone} villages have no road or track within {VILLAGE_ACCESS_KM:g} km")

    # parts of the network that only a street or a track joins
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for e in edges:
        if e[2] < MAIN:
            parent[find(e[0])] = find(e[1])
    joints = sorted(
        (km[e[0]] + e[4] + km[e[1]], i)
        for i, e in enumerate(edges)
        if e[2] >= MAIN and e[0] in root and e[1] in root and root[e[0]] != root[e[1]]
    )
    joined = 0
    for length, i in joints:
        if length > 40:
            break
        a, b = edges[i][:2]
        if find(root[a]) != find(root[b]):
            parent[find(root[a])] = find(root[b])
            keep.add(i)
            trace(a)
            trace(b)
            joined += 1
    print(f"{len(keep)} street and track edges kept, {joined} of them join parts of the network")
    return keep


def fold(edges):
    """Merge edges through nodes where the same road simply goes on."""
    around = defaultdict(set)
    for i, e in enumerate(edges):
        around[e[0]].add(i)
        around[e[1]].add(i)
    edges = dict(enumerate(edges))
    for n in list(around):
        if len(around[n]) != 2:
            continue
        i, j = around[n]
        a, b = edges[i], edges[j]
        if a[2:4] != b[2:4] or a[0] == a[1] or b[0] == b[1]:
            continue
        left = a[5] if a[5][-1] == n else a[5][::-1]
        right = b[5] if b[5][0] == n else b[5][::-1]
        if left[0] == right[-1]:
            continue  # a loop
        edges[i] = (left[0], right[-1], a[2], a[3], a[4] + b[4], left + right[1:])
        del edges[j]
        around[right[-1]].discard(j)
        around[right[-1]].add(i)
        del around[n]
    return list(edges.values())


def main() -> None:
    ways, where = read(sys.argv[1])
    print(f"{len(ways)} ways, {len(where)} points")
    edges = split(ways, where)
    keep = links(edges, where, Atlas().settlements)
    edges = fold([e for i, e in enumerate(edges) if e[2] < MAIN or i in keep])
    lines = shapely.linestrings(
        np.array([(where[n][1], where[n][0]) for e in edges for n in e[5]]),
        indices=np.repeat(np.arange(len(edges)), [len(e[5]) for e in edges]),
    )
    lines = shapely.simplify(lines, SIMPLIFY_DEG, preserve_topology=False)

    # nodes along a space-filling order, so that deltas are small and the file packs well
    ends = {n for e in edges for n in e[:2]}
    nodes = sorted(ends, key=lambda n: (int(where[n][0] * 2), int(where[n][1] * 2), where[n]))
    index = {n: i for i, n in enumerate(nodes)}
    refs = sorted({e[3] for e in edges})
    ref_index = {r: i for i, r in enumerate(refs)}
    order = sorted(range(len(edges)), key=lambda i: (index[edges[i][0]], index[edges[i][1]]))

    lat = np.array([round(where[n][0] * SCALE) for n in nodes], dtype="<i4")
    lon = np.array([round(where[n][1] * SCALE) for n in nodes], dtype="<i4")
    a = np.array([index[edges[i][0]] for i in order], dtype="<i4")
    b = np.array([index[edges[i][1]] for i in order], dtype="<i4")
    count, dlat, dlon = [], [], []
    for i in order:
        inner = np.round(shapely.get_coordinates(lines[i])[1:-1] * SCALE).astype(np.int64)
        count.append(len(inner))
        prev = (lon[index[edges[i][0]]], lat[index[edges[i][0]]])
        for x, y in inner:
            dlon.append(x - prev[0])
            dlat.append(y - prev[1])
            prev = (x, y)
    arrays = {
        "lat": np.diff(lat, prepend=np.int32(0)).astype("<i4"),
        "lon": np.diff(lon, prepend=np.int32(0)).astype("<i4"),
        "a": np.diff(a, prepend=np.int32(0)).astype("<i4"),
        "b": (b - a).astype("<i4"),
        "dlat": np.array(dlat, dtype="<i4"),
        "dlon": np.array(dlon, dtype="<i4"),
        "metres": np.array([round(edges[i][4] * 1000) for i in order], dtype="<i4"),
        "ref": np.array([ref_index[edges[i][3]] for i in order], dtype="<u2"),
        "count": np.array(count, dtype="<u2"),
        "kind": np.array([edges[i][2] for i in order], dtype="u1"),
    }
    head = {
        "scale": SCALE,
        "classes": CLASSES,
        "refs": refs,
        "arrays": [[k, v.dtype.str.lstrip("<|"), len(v)] for k, v in arrays.items()],
        "source": "OpenStreetMap contributors, ODbL",
    }
    text = json.dumps(head, ensure_ascii=False, separators=(",", ":")).encode()
    text += b" " * (-(len(text) + 4) % 4)  # the arrays start on a 4-byte boundary
    body = len(text).to_bytes(4, "little") + text + b"".join(v.tobytes() for v in arrays.values())
    OUT.write_bytes(gzip.compress(body, 9, mtime=0))
    km = sum(e[4] for e in edges)
    print(f"{len(nodes)} nodes, {len(edges)} edges, {len(dlat)} inner points, {km:,.0f} km of roads")
    print(f"{OUT.name}: {OUT.stat().st_size / 1e6:.2f} MB, {len(body) / 1e6:.1f} MB unpacked")


if __name__ == "__main__":
    main()
