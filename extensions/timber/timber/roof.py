"""The shape of a roof on a plan: every slope rising from its wall at the same pitch, the hips where two slopes meet
over an outer corner, the valleys over an inner one, and the ridges on top. It is the straight skeleton of the plan:
each side of the plan moves inwards at the same speed (a gable side does not move, so its slope is a wall), and where
the moving sides meet they draw the lines of the roof. Our own, because the core does not have it.

The plan is a closed polygon without holes (a rectangle, an L, a T, a U, any angles). Its heights: each point of a
slope is as high as the time its side took to get there, times the tangent of the pitch.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

EPS = 1e-9


@dataclass
class Roof:
    """The slopes (each: the side it rises from and its polygon, 3D), the gables (vertical faces) and its lines, each
    (kind, start, end): ridge, hip, valley, verge (the sloping edge of a gable), eaves."""
    slopes: list = field(default_factory=list)
    gables: list = field(default_factory=list)
    lines: list = field(default_factory=list)
    eaves: np.ndarray | None = None
    pitch: float = 30.0


def _area(p: np.ndarray) -> float:
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def clean(points) -> np.ndarray:
    """A closed polygon in plan: without the last point if it repeats the first, nor points repeated or in line with
    their neighbours; counterclockwise."""
    p = np.asarray(points, float)[:, :2].copy()
    if len(p) > 1 and np.linalg.norm(p[0] - p[-1]) < 1e-7:
        p = p[:-1]
    changed = True
    while changed and len(p) >= 3:
        changed = False
        for i in range(len(p)):
            a, b, c = p[i - 1], p[i], p[(i + 1) % len(p)]
            ab, bc = b - a, c - b
            if np.linalg.norm(ab) < 1e-7 or abs(ab[0] * bc[1] - ab[1] * bc[0]) < 1e-9 * max(
                    np.linalg.norm(ab) * np.linalg.norm(bc), 1e-12) and np.dot(ab, bc) > 0:
                p = np.delete(p, i, axis=0)
                changed = True
                break
    if len(p) < 3:
        raise ValueError("a plan needs at least three corners")
    if _area(p) < 0:
        p = p[::-1].copy()
    return p


def offset(p: np.ndarray, distance: float) -> np.ndarray:
    """The polygon moved outwards by a distance, its corners mitred (the line of the eaves, for an overhang)."""
    if abs(distance) < EPS:
        return p.copy()
    n = len(p)
    out = []
    for i in range(n):
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        d1 = (b - a) / np.linalg.norm(b - a)
        d2 = (c - b) / np.linalg.norm(c - b)
        n1 = np.array([d1[1], -d1[0]])                  # outward, for a counterclockwise polygon
        n2 = np.array([d2[1], -d2[0]])
        m = n1 + n2
        k = 1.0 + float(np.dot(n1, n2))
        out.append(b + m * distance / k if k > 1e-6 else b + n1 * distance)
    return np.array(out)


def gable_sides(p: np.ndarray) -> list[int]:
    """The sides that end the roof in a gable, for a roof «with gables»: those with both corners outer and no
    longer than either side next to them (the short ends of a rectangle, the tips of the wings of an L). On a square,
    the two along y."""
    n = len(p)
    turn = [_cross(p[i] - p[i - 1], p[(i + 1) % n] - p[i]) > 0 for i in range(n)]   # outer corner at i
    length = [float(np.linalg.norm(p[(i + 1) % n] - p[i])) for i in range(n)]
    ends = [i for i in range(n) if turn[i] and turn[(i + 1) % n]
            and length[i] <= length[i - 1] + 1e-9 and length[i] <= length[(i + 1) % n] + 1e-9]
    if len(ends) == n:                                  # every side alike (a square, a hexagon): two opposite ends,
        d = [(p[(i + 1) % n] - p[i]) / length[i] for i in range(n)]       # the most along y
        first = max(range(n), key=lambda i: (round(abs(d[i][1]), 9), -i))
        ends = sorted([first, min(range(n), key=lambda i: float(np.dot(d[i], d[first])))])
    return ends


def _cross(a, b) -> float:
    return float(a[0] * b[1] - a[1] * b[0])


class _Vertex:
    __slots__ = ("p", "a", "b", "node", "reflex", "v")

    def __init__(self, p, a, b, node, reflex):
        self.p, self.a, self.b, self.node, self.reflex, self.v = np.asarray(p, float), a, b, node, reflex, None


def skeleton(p: np.ndarray, weights) -> tuple[list, list]:
    """The straight skeleton of a counterclockwise polygon, each side moving inwards at its weight (0: it stays, a
    gable). Its nodes (x, y, t) and its arcs (from, to, the two sides on either side, traced by an inner corner)."""
    n = len(p)
    w = np.asarray(weights, float)
    direction = np.array([(p[(i + 1) % n] - p[i]) / np.linalg.norm(p[(i + 1) % n] - p[i]) for i in range(n)])
    normal = np.stack([-direction[:, 1], direction[:, 0]], axis=1)          # inwards
    c = np.einsum("ij,ij->i", normal, p)
    size = float(np.max(np.ptp(p, axis=0)))
    tol = 1e-9 * max(size, 1.0)
    nodes = [(float(x), float(y), 0.0) for x, y in p]
    arcs = []

    def reflex(a, b) -> bool:
        return _cross(direction[a], direction[b]) < -1e-12

    polygons = [[_Vertex(p[i], (i - 1) % n, i, i, reflex((i - 1) % n, i)) for i in range(n)]]
    t = 0.0

    def velocity(vx: _Vertex) -> np.ndarray:
        na, nb = normal[vx.a], normal[vx.b]
        det = na[0] * nb[1] - na[1] * nb[0]
        if abs(det) < 1e-12:
            return na * w[vx.a] if np.dot(na, nb) > 0 else np.zeros(2)
        return np.array([(w[vx.a] * nb[1] - w[vx.b] * na[1]) / det, (na[0] * w[vx.b] - nb[0] * w[vx.a]) / det])

    def node(point) -> int:
        nodes.append((float(point[0]), float(point[1]), t))
        return len(nodes) - 1

    def close(poly) -> None:
        """A wavefront that has shrunk to nothing: its corners join where they are."""
        ids = []
        for vx in poly:
            if np.linalg.norm(vx.p - np.array(nodes[vx.node][:2])) > tol or abs(nodes[vx.node][2] - t) > tol:
                k = next((j for j in ids if np.linalg.norm(np.array(nodes[j][:2]) - vx.p) < 1e3 * tol
                          and abs(nodes[j][2] - t) < 1e3 * tol), None)
                k = node(vx.p) if k is None else k
                arcs.append((vx.node, k, vx.a, vx.b, vx.reflex))
                ids.append(k)
            else:
                ids.append(vx.node)
        m = len(poly)
        for i in range(m):                              # each stretch left belongs to the side it came from
            j = (i + 1) % m
            if ids[i] != ids[j]:
                arcs.append((ids[i], ids[j], poly[i].b, poly[i].b, False))

    def degenerate(poly) -> bool:
        if len(poly) <= 2:
            return True
        q = np.array([vx.p for vx in poly])
        return abs(_area(q)) < 1e-7 * max(size, 1.0) ** 2

    for _ in range(20 * n * n + 100):
        polygons = [poly for poly in polygons if poly]
        if not polygons:
            break
        best = None                                     # (time, kind, polygon, i, j or edge)
        for pi, poly in enumerate(polygons):
            for vx in poly:
                vx.v = velocity(vx)
            m = len(poly)
            for i in range(m):                          # a side shrinks to nothing
                a, b = poly[i], poly[(i + 1) % m]
                d, dv = b.p - a.p, a.v - b.v
                vv = float(np.dot(dv, dv))
                if vv < 1e-18:
                    continue
                tau = float(np.dot(d, dv)) / vv
                if tau < -tol or np.linalg.norm(d - dv * tau) > 1e3 * tol:
                    continue
                if best is None or tau < best[0] - tol:
                    best = (max(tau, 0.0), "edge", pi, i, None)
            for i, r in enumerate(poly):                # an inner corner reaches another side
                if not r.reflex:
                    continue
                for j in range(m):
                    if j == i or (j + 1) % m == i or j == (i - 1) % m:
                        continue
                    u, u1 = poly[j], poly[(j + 1) % m]
                    k = u.b
                    rate = w[k] - float(np.dot(normal[k], r.v))
                    dist = float(np.dot(normal[k], r.p)) - c[k] - w[k] * t
                    if rate <= 1e-12:
                        continue
                    tau = dist / rate
                    if tau < -tol:
                        continue
                    q = r.p + r.v * tau
                    pu, pu1 = u.p + u.v * tau, u1.p + u1.v * tau
                    e = pu1 - pu
                    ee = float(np.dot(e, e))
                    if ee < 1e-18:
                        continue
                    s = float(np.dot(q - pu, e)) / ee
                    if s < -1e-7 or s > 1 + 1e-7:
                        continue
                    if best is None or tau < best[0] - tol:
                        best = (max(tau, 0.0), "split", pi, i, j)
        if best is None:
            for poly in polygons:
                close(poly)
            break
        tau, kind, pi, i, j = best
        for poly in polygons:
            for vx in poly:
                vx.p = vx.p + vx.v * tau
        t += tau
        poly = polygons[pi]
        m = len(poly)
        if kind == "edge":
            a, b = poly[i], poly[(i + 1) % m]
            k = node((a.p + b.p) / 2)
            arcs.append((a.node, k, a.a, a.b, a.reflex))
            arcs.append((b.node, k, b.a, b.b, b.reflex))
            new = _Vertex((a.p + b.p) / 2, a.a, b.b, k, reflex(a.a, b.b))
            if (i + 1) % m == 0:
                rest = poly[1:i] + [new]
            else:
                rest = poly[:i] + [new] + poly[i + 2:]
            pieces = [rest]
        else:
            r, u = poly[i], poly[j]
            k = node(r.p)
            arcs.append((r.node, k, r.a, r.b, True))
            v1 = _Vertex(r.p, u.b, r.b, k, reflex(u.b, r.b))
            v2 = _Vertex(r.p, r.a, u.b, k, reflex(r.a, u.b))
            order = poly[i:] + poly[:i]                 # r first
            jj = (j - i) % m
            one = [v1] + order[1:jj + 1]                # r's next … u
            two = [v2] + order[jj + 1:]                 # u1 … r's previous
            pieces = [one, two]
        keep = []
        for piece in pieces:
            if degenerate(piece):
                close(piece)
            else:
                keep.append(piece)
        polygons = polygons[:pi] + keep + polygons[pi + 1:]
    return nodes, arcs


def _loops(n_sides: int, nodes, arcs) -> list[list[int]]:
    """The face of each side: its own side and the arcs around it, in order (node ids)."""
    out = []
    for side in range(n_sides):
        start, end = side, (side + 1) % n_sides
        links: dict[int, list[int]] = {}
        for a, b, f1, f2, _ in arcs:
            if side in (f1, f2) and a != b:
                links.setdefault(a, []).append(b)
                links.setdefault(b, []).append(a)
        loop, prev, here = [start], end, start
        for _ in range(len(arcs) + 2):
            choices = [x for x in links.get(here, []) if x != prev]
            if not choices:
                break
            nxt = choices[0]
            if len(choices) > 1:                        # the one that turns most to keep the face on the left
                nxt = max(choices, key=lambda x: -_cross(np.subtract(nodes[here][:2], nodes[prev][:2]),
                                                          np.subtract(nodes[x][:2], nodes[here][:2])))
            if nxt == end:
                loop.append(end)
                break
            loop.append(nxt)
            prev, here = here, nxt
        out.append(loop)
    return out


def build(plan, pitch: float, height: float, overhang: float, gables: bool) -> Roof:
    """The roof on a closed plan: its slopes at the pitch (degrees) through the line of the walls at their height,
    reaching out the overhang; with gables, its short ends are walls."""
    p = clean(plan)
    eaves = offset(p, overhang)
    turned = any(np.dot(eaves[(i + 1) % len(p)] - eaves[i], p[(i + 1) % len(p)] - p[i]) <= 0 for i in range(len(p)))
    if turned or _area(eaves) <= 0 or not _simple(eaves):
        raise ValueError("the overhang is too wide for the plan")
    ends = gable_sides(p) if gables else []
    weights = [0.0 if i in ends else 1.0 for i in range(len(p))]
    slope = math.tan(math.radians(pitch))
    base = height - overhang * slope
    roof = Roof(pitch=pitch, eaves=np.column_stack([eaves, np.full(len(eaves), base)]))
    nodes, arcs = skeleton(eaves, weights)
    xyz = np.array([[x, y, base + t * slope] for x, y, t in nodes])
    loops = _loops(len(eaves), nodes, arcs)
    for side, loop in enumerate(loops):
        poly = _unspiked(xyz[loop])
        (roof.gables if side in ends else roof.slopes).append((side, poly))
    seen = set()
    for a, b, f1, f2, inner in arcs:
        if a == b or (min(a, b), max(a, b)) in seen:
            continue
        seen.add((min(a, b), max(a, b)))
        pa, pb = xyz[a], xyz[b]
        if np.linalg.norm(pa - pb) < 1e-7:
            continue
        if f1 in ends or f2 in ends:
            kind = "verge"
        elif abs(pa[2] - pb[2]) < 1e-7:
            kind = "ridge"
        else:
            kind = "valley" if inner else "hip"
        roof.lines.append((kind, pa, pb))
    roof.lines = _unfolded(roof.lines)
    m = len(eaves)
    for i in range(m):
        if i not in ends:
            roof.lines.append(("eaves", roof.eaves[i], roof.eaves[(i + 1) % m]))
    if gables:                                  # the gable walls themselves, on the line of the walls
        wall = skeleton(p, weights)
        wxyz = np.array([[x, y, height + t * slope] for x, y, t in wall[0]])
        wloops = _loops(len(p), *wall)
        roof.gables = [(side, wxyz[wloops[side]]) for side in ends]
    return roof


def _unspiked(poly: np.ndarray) -> np.ndarray:
    """A slope without the spikes that events at the same moment leave: a corner that goes out along a line and
    straight back over it, a face of no area (as where both valleys of a T with a narrower stem meet its ridge)."""
    q = [np.asarray(v, float) for v in poly]
    changed = True
    while changed and len(q) > 3:
        changed = False
        n = len(q)
        for i in range(n):
            a, v, c = q[i - 1], q[i], q[(i + 1) % n]
            d1, d2 = v - a, c - v
            l1, l2 = np.linalg.norm(d1), np.linalg.norm(d2)
            if l1 < 1e-9 or l2 < 1e-9:
                del q[i]
                changed = True
                break
            if np.dot(d1, d2) < -(1 - 1e-9) * l1 * l2:      # straight back
                del q[i]
                changed = True
                break
    return np.array(q)


def _unfolded(lines: list) -> list:
    """The lines without the ones that lie over another: of two that meet at a point and run on one line, one over
    the other, the shorter goes; if they are of two kinds (a valley under a sliver of hip), the longer also ends
    where the shorter began."""
    lines = list(lines)
    changed = True
    while changed:
        changed = False
        for i, (k1, a1, b1) in enumerate(lines):
            for j, (k2, a2, b2) in enumerate(lines):
                if i == j:
                    continue
                for p1, q1 in ((a1, b1), (b1, a1)):          # the longer one, from p1 to the shared end q1
                    for p2, q2 in ((a2, b2), (b2, a2)):
                        if np.linalg.norm(q1 - q2) > 1e-7:
                            continue
                        d1, d2 = q1 - p1, q2 - p2
                        l1, l2 = np.linalg.norm(d1), np.linalg.norm(d2)
                        if l2 >= l1 - 1e-9 or np.linalg.norm(np.cross(d1, d2)) > 1e-7 * l1 * l2 or d1 @ d2 <= 0:
                            continue
                        if k1 != k2:                         # a sliver: the longer ends where it begins
                            lines[i] = (k1, p1, p2)
                        del lines[j]                         # (of one kind: the same line twice)
                        changed = True
                        break
                    if changed:
                        break
                if changed:
                    break
            if changed:
                break
    return lines


def _simple(p: np.ndarray) -> bool:
    """No two sides of the polygon cross."""
    n = len(p)
    for i in range(n):
        a, b = p[i], p[(i + 1) % n]
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            c, d = p[j], p[(j + 1) % n]
            if (_cross(b - a, c - a) * _cross(b - a, d - a) < 0) and (_cross(d - c, a - c) * _cross(d - c, b - c) < 0):
                return False
    return True


def triangles(poly: np.ndarray) -> list[tuple[int, int, int]]:
    """A flat polygon in triangles (by ears), in the plane it lies on."""
    q = np.asarray(poly, float)
    n = len(q)
    if n < 3:
        return []
    normal = np.zeros(3)
    for i in range(n):                                  # Newell
        a, b = q[i], q[(i + 1) % n]
        normal += [(a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1])]
    if np.linalg.norm(normal) < 1e-12:
        return []
    normal /= np.linalg.norm(normal)
    u = np.cross(normal, [0, 0, 1] if abs(normal[2]) < 0.9 else [1, 0, 0])
    u /= np.linalg.norm(u)
    v = np.cross(normal, u)
    flat = np.column_stack([q @ u, q @ v])
    if _area(flat) < 0:
        flat[:, 1] *= -1
    idx = list(range(n))
    out = []
    guard = 0
    while len(idx) > 3 and guard < 10 * n:
        guard += 1
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = flat[i0], flat[i1], flat[i2]
            if _cross(b - a, c - b) <= 1e-12:
                continue
            if any(_inside(flat[x], a, b, c) for x in idx if x not in (i0, i1, i2)):
                continue
            out.append((i0, i1, i2))
            idx.pop(k)
            break
        else:
            break
    if len(idx) == 3:
        out.append(tuple(idx))
    return out


def _inside(p, a, b, c) -> bool:
    return _cross(b - a, p - a) > 1e-12 and _cross(c - b, p - b) > 1e-12 and _cross(a - c, p - c) > 1e-12
