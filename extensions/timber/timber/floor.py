"""A timber floor: joists on an outline, at their spacing, with the rim joists around, the bridging between them,
the trimmers and headers of a hole for a stair, and the subfloor in whole sheets. The outline has its sides at right
angles (a Rectangle, an L, a U); the joists go one way, the shortest span or the longest, and bear on the walls of
the outline and on the supports drawn under them.

Everything is worked out on the plane of the floor, in two coordinates: s along the joists and t across them."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from tensela.data import ShapeError
from tensela.language import tr

from . import system

#: The depths joists are sold in, for each series (its width is the width of the series).
DEPTHS = {"45 × 95 · 2.45–6.00": (0.145, 0.195, 0.245, 0.295),
          "38 × 89 · 2.44–4.88": (0.140, 0.184, 0.235, 0.286)}
#: The sheet of the subfloor: width, length, thickness (1.22 × 2.44 of 18 mm, plywood or OSB).
FLOOR_SHEET = (1.22, 2.44, 0.018)
#: A rule of thumb for the depth of a joist: a twentieth of its span.
SPAN_TO_DEPTH = 20.0
#: Under this, a gap gets no bridging: there is nothing to nail.
NARROW = 0.1


@dataclass
class Floor:
    """A timber floor: its pieces, each (kind, length, centre, along, across, sizes: along, across, up, and what it
    is: its mark, the sheet it is cut from), its axes and its outline."""
    pieces: list = field(default_factory=list)
    axes: list = field(default_factory=list)       # (kind, start, end)
    outline: np.ndarray = None                     # the outer edge of the floor, in 3D
    level: float = 0.0
    depth: float = 0.195
    thickness: float = 0.018
    span: float = 0.0

    def of(self, *kinds):
        return [p for p in self.pieces if p[0] in kinds]


# --- The outline ---------------------------------------------------------------------------------------------------

def _area(poly: np.ndarray) -> float:
    x, y = poly[:, 0], poly[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(np.roll(x, -1), y))


def _clean(poly: np.ndarray) -> np.ndarray:
    """Without repeated points, the closing point, nor points in the middle of a straight side."""
    out = []
    for p in poly:
        if not out or np.linalg.norm(p - out[-1]) > 1e-6:
            out.append(p)
    if len(out) > 1 and np.linalg.norm(out[0] - out[-1]) < 1e-6:
        out.pop()
    changed = True
    while changed and len(out) > 3:
        changed = False
        for i in range(len(out)):
            a, b, c = out[i - 1], out[i], out[(i + 1) % len(out)]
            u, v = b - a, c - b
            if abs(u[0] * v[1] - u[1] * v[0]) < 1e-9 * (np.linalg.norm(u) * np.linalg.norm(v) + 1e-12):
                out.pop(i)
                changed = True
                break
    return np.array(out, float)


def offset(poly: np.ndarray, d: float) -> np.ndarray:
    """A counter-clockwise polygon moved outwards by `d` (inwards if negative), each side parallel to its own."""
    n = len(poly)
    lines = []
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        t = (b - a) / np.linalg.norm(b - a)
        out = np.array([t[1], -t[0]])                 # outside of a counter-clockwise polygon: on the right
        lines.append((a + d * out, t))
    points = []
    for i in range(n):
        (p, t), (q, u) = lines[i - 1], lines[i]
        m = np.array([[t[0], -u[0]], [t[1], -u[1]]])
        k = np.linalg.solve(m, q - p)
        points.append(p + k[0] * t)
    return np.array(points, float)


def intervals(poly: np.ndarray, axis: int, value: float) -> list[tuple[float, float]]:
    """Where the line `axis` = `value` is inside the polygon: the stretches along the other axis."""
    other = 1 - axis
    hits = []
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        if (a[axis] <= value < b[axis]) or (b[axis] <= value < a[axis]):
            k = (value - a[axis]) / (b[axis] - a[axis])
            hits.append(a[other] + k * (b[other] - a[other]))
    hits.sort()
    return [(hits[i], hits[i + 1]) for i in range(0, len(hits) - 1, 2) if hits[i + 1] - hits[i] > 1e-9]


def _both(a: list, b: list) -> list[tuple[float, float]]:
    """Where two lists of stretches overlap."""
    out = []
    for x0, x1 in a:
        for y0, y1 in b:
            lo, hi = max(x0, y0), min(x1, y1)
            if hi - lo > 1e-9:
                out.append((lo, hi))
    return out


def _without(stretches: list, gaps: list) -> list[tuple[float, float]]:
    """The stretches, with the gaps taken out."""
    out = list(stretches)
    for g0, g1 in gaps:
        cut = []
        for a, b in out:
            if g1 <= a or g0 >= b:
                cut.append((a, b))
                continue
            if g0 > a:
                cut.append((a, g0))
            if g1 < b:
                cut.append((g1, b))
        out = cut
    return [(a, b) for a, b in out if b - a > 1e-9]


# --- The floor -----------------------------------------------------------------------------------------------------

@dataclass
class Hole:
    s0: float
    s1: float
    t0: float
    t1: float


def build(outline: np.ndarray, level: float, spacing: float, series: str, longest: float, width: float,
          wall_depth: float, depth=None, shortest=True, supports=(), holes=(), subfloor=True, sheet=None,
          bridging=True) -> Floor:
    """A floor on the outline (the plan of the walls under it, their axes on it, in 3D: only x and y count)."""
    poly = _clean(np.asarray(outline, float)[:, :2])
    if len(poly) < 3 or abs(_area(poly)) < 1e-6:
        raise ShapeError(tr("The outline of a floor must be one closed curve: the plan of the walls under it."))
    if not (spacing > 0 and width > 0 and longest > 0 and wall_depth >= 0):
        raise ShapeError(tr("The spacing, the section and the lengths of the joists must be greater than 0."))

    # The plane of the floor: x' along the longest side, y' across it; every side along one of them.
    sides = [poly[(i + 1) % len(poly)] - poly[i] for i in range(len(poly))]
    first = max(sides, key=np.linalg.norm)
    x_dir = first / np.linalg.norm(first)
    y_dir = np.array([-x_dir[1], x_dir[0]])
    for v in sides:
        u = v / np.linalg.norm(v)
        if min(abs(np.dot(u, x_dir)), abs(np.dot(u, y_dir))) > 1e-4:
            raise ShapeError(tr("The sides of a floor must be at right angles: a Rectangle, an L, a U."))
    origin = poly[0]
    local = np.c_[(poly - origin) @ x_dir, (poly - origin) @ y_dir]
    outer = offset(local if _area(local) > 0 else local[::-1], wall_depth / 2)
    extent = np.ptp(outer, axis=0)
    # s along the joists: the shortest span, or the longest.
    along = int(np.argmin(extent)) if shortest else int(np.argmax(extent))
    s_dir, t_dir = (x_dir, y_dir) if along == 0 else (y_dir, x_dir)
    Q = outer[:, [along, 1 - along]]
    if _area(Q) < 0:
        Q = Q[::-1]
    b = width
    inner = offset(Q, -b)
    s_lo, s_hi = float(Q[:, 0].min()), float(Q[:, 0].max())
    t_lo, t_hi = float(Q[:, 1].min()), float(Q[:, 1].max())

    def where(s, t, z):
        return np.r_[origin + s * s_dir + t * t_dir, z]

    def to_local(p):
        d = np.asarray(p, float)[:2] - origin
        return float(np.dot(d, s_dir)), float(np.dot(d, t_dir))

    # The supports: lines across the joists.
    rests = []                                      # (s, t0, t1)
    for line in supports:
        pts = [to_local(p) for p in np.asarray(line, float).reshape(-1, 3)]
        for (s0, t0), (s1, t1) in zip(pts, pts[1:]):
            if math.hypot(s1 - s0, t1 - t0) < 1e-6:
                continue
            if abs(s1 - s0) > 1e-3 * math.hypot(s1 - s0, t1 - t0):
                raise ShapeError(tr("The supports must be lines across the joists, under the floor."))
            rests.append(((s0 + s1) / 2, min(t0, t1), max(t0, t1)))

    # The holes, framed with a double trimmer on each side and a double header at each end.
    framed = []
    for h in holes:
        pts = np.array([to_local(p) for p in np.asarray(h, float).reshape(-1, 3)])
        hole = Hole(float(pts[:, 0].min()), float(pts[:, 0].max()), float(pts[:, 1].min()), float(pts[:, 1].max()))
        if hole.s1 - hole.s0 < 0.1 or hole.t1 - hole.t0 < 0.1:
            raise ShapeError(tr("A hole must be inside the floor, with room around it for its trimmers and headers."))
        for t in (hole.t0 - 2 * b, hole.t1 + 2 * b):
            if not any(a <= hole.s0 - 2 * b + 1e-9 and hole.s1 + 2 * b <= c + 1e-9
                       for a, c in intervals(inner, 1, t)) or not (t_lo + b <= t <= t_hi - b):
                raise ShapeError(tr("A hole must be inside the floor, with room around it for its trimmers and "
                                    "headers."))
        for other in framed:
            if not (hole.t0 - 2 * b >= other.t1 + 2 * b or other.t0 - 2 * b >= hole.t1 + 2 * b
                    or hole.s0 - 2 * b >= other.s1 + 2 * b or other.s0 - 2 * b >= hole.s1 + 2 * b):
                raise ShapeError(tr("Two holes are too close together: each needs its trimmers and headers."))
        framed.append(hole)

    # The joists: on the grid from the edge (the rim along it is the first), each between the inner faces.
    lines = []                                      # (kind, t, s0, s1)
    reserved = [(h.t0 - 2 * b, h.t1 + 2 * b) for h in framed]
    n = 1
    while True:
        t = t_lo + b / 2 + n * spacing
        n += 1
        if t + b / 2 > t_hi - b + 1e-9:
            break
        if any(r0 < t + b / 2 and t - b / 2 < r1 for r0, r1 in reserved):
            inside = [h for h in framed if h.t0 <= t - b / 2 and t + b / 2 <= h.t1]
            if not inside:
                continue                            # a trimmer goes there
            h = inside[0]
            for s0, s1 in _both(intervals(inner, 1, t - b / 2 + 1e-7), intervals(inner, 1, t + b / 2 - 1e-7)):
                for a, c in _without([(s0, s1)], [(h.s0 - 2 * b, h.s1 + 2 * b)]):
                    lines.append(("tail joist", t, a, c))
            continue
        for s0, s1 in _both(intervals(inner, 1, t - b / 2 + 1e-7), intervals(inner, 1, t + b / 2 - 1e-7)):
            if s1 - s0 > NARROW:
                lines.append(("joist", t, s0, s1))
    for h in framed:
        for t in (h.t0 - b / 2, h.t0 - 3 * b / 2, h.t1 + b / 2, h.t1 + 3 * b / 2):
            for s0, s1 in _both(intervals(inner, 1, t - b / 2 + 1e-7), intervals(inner, 1, t + b / 2 - 1e-7)):
                if s0 <= h.s0 and h.s1 <= s1:
                    lines.append(("trimmer", t, s0, s1))

    # A joist almost against a rim or a trimmer adds nothing: the board is nailed to that one a few cm away. It
    # goes, as long as the bay it leaves is not more than a quarter longer than the spacing.
    near = min(NARROW, 0.25 * spacing - b)

    def redundant(kind, t, s0, s1):
        if kind not in ("joist", "tail joist") or near <= 0:
            return False
        for side in (-1, 1):
            beyond = t + side * (b / 2 + near)
            free = sum(max(0.0, min(s1, c) - max(s0, a)) for a, c in intervals(inner, 1, beyond))
            if free < NARROW:
                return True                         # a rim within reach along the whole joist
        return any(k == "trimmer" and a <= s0 + 1e-6 and s1 <= c + 1e-6 and abs(T - t) - b < near
                   for k, T, a, c in lines)

    lines = [line for line in lines if not redundant(*line)]

    # The span: from rim to rim, or to a support, the longest; and with it the depth.
    def bearings(t, s0, s1):
        return sorted(s for s, a, c in rests if a - 1e-6 <= t <= c + 1e-6 and s0 + 1e-6 < s < s1 - 1e-6)

    span = 0.0
    for kind, t, s0, s1 in lines:
        points = [s0, *bearings(t, s0, s1), s1]
        span = max(span, *(q - p for p, q in zip(points, points[1:])))
    depths = DEPTHS.get(series, DEPTHS[next(iter(DEPTHS))])
    if depth is None:
        need = span / SPAN_TO_DEPTH
        fits = [d for d in depths if d >= need - 1e-9]
        if not fits:
            raise ShapeError(tr("A span of {span} m is too long for the deepest joist ({depth} mm): add a support "
                                "under it, a wall or a beam.").format(span=f"{span:.2f}",
                                                                     depth=f"{depths[-1] * 1000:.0f}"))
        depth = fits[0]
    if not depth > 0:
        raise ShapeError(tr("The spacing, the section and the lengths of the joists must be greater than 0."))
    d = depth
    f = Floor(level=level, depth=d, span=span)
    mid = level + d / 2
    S, T = np.r_[s_dir, 0.0], np.r_[t_dir, 0.0]

    def piece(kind, s0, s1, t, info=None):
        """A piece along the joists, from s0 to s1, its axis at t."""
        f.pieces.append((kind, s1 - s0, where((s0 + s1) / 2, t, mid), S, T, (s1 - s0, b, d), dict(info or {})))

    def across(kind, t0, t1, s, size_s=b, info=None):
        """A piece across the joists, from t0 to t1, its axis at s."""
        f.pieces.append((kind, t1 - t0, where(s, (t0 + t1) / 2, mid), T, -S, (t1 - t0, size_s, d), dict(info or {})))

    # Joists, cut where they are too long: on a support.
    ends = []
    for kind, t, s0, s1 in lines:
        stops = bearings(t, s0, s1)
        cuts = system.split(s0, s1, stops, longest)
        points = [s0, *cuts, s1]
        if any(q - p > longest + 1e-9 for p, q in zip(points, points[1:])):
            raise ShapeError(tr("A joist of {length} m is longer than the longest piece ({longest} m): add a "
                                "support under it, where it can be cut.").format(length=f"{s1 - s0:.2f}",
                                                                                 longest=f"{longest:.2f}"))
        for p, q in zip(points, points[1:]):
            # a tail joist hangs on the header at its end there
            hung = kind == "tail joist" and any(abs(q - (h.s0 - 2 * b)) < 1e-6 or abs(p - (h.s1 + 2 * b)) < 1e-6
                                                for h in framed)
            piece(kind, p, q, t, {"hangers": [("joist hanger", b, d)]} if hung else None)
        f.axes.append((kind, where(s0 - b / 2, t, mid), where(s1 + b / 2, t, mid)))
        ends += [(s0 - b / 2, t), (s1 + b / 2, t)]

    # The headers of each hole, double, from trimmer to trimmer.
    for h in framed:
        for s in (h.s0 - b / 2, h.s0 - 3 * b / 2, h.s1 + b / 2, h.s1 + 3 * b / 2):
            across("header joist", h.t0, h.t1, s, info={"hangers": [("joist hanger", 2 * b, d)]})
        for s in (h.s0 - b, h.s1 + b):
            f.axes.append(("header joist", where(s, h.t0 - b, mid), where(s, h.t1 + b, mid)))

    # The rim joists, one along each side: those across the joists go through at the corners, the others stop.
    n = len(Q)
    across_joists = []
    for i in range(n):
        a, c = Q[i], Q[(i + 1) % n]
        across_joists.append(abs(c[1] - a[1]) > abs(c[0] - a[0]))
    for i in range(n):
        a, c = Q[i], Q[(i + 1) % n]
        u = (c - a) / np.linalg.norm(c - a)
        inward = np.array([-u[1], u[0]])
        start, end = 0.0, float(np.linalg.norm(c - a))
        before = (a - Q[(i - 1) % n]) / np.linalg.norm(a - Q[(i - 1) % n])
        after = (Q[(i + 2) % n] - c) / np.linalg.norm(Q[(i + 2) % n] - c)
        through = across_joists[i]                    # the sides are at right angles: one of each at a corner
        for convex, sign in ((before[0] * u[1] - before[1] * u[0] > 0, -1), (u[0] * after[1] - u[1] * after[0] > 0, 1)):
            grow = (0.0 if convex else b) if through else (-b if convex else 0.0)
            if sign < 0:
                start -= grow
            else:
                end += grow
        e1 = u[0] * S + u[1] * T
        e2 = inward[0] * S + inward[1] * T
        # Its axis, cut where the joists and headers end on it.
        p0, p1 = a + inward * b / 2, c + inward * b / 2
        stops = sorted({round(float(np.dot(np.array(e) - p0, u)), 6) for e in ends
                        if abs(np.dot(np.array(e) - p0, inward)) < 1e-6 and
                        -1e-6 < np.dot(np.array(e) - p0, u) < np.linalg.norm(p1 - p0) + 1e-6})
        # Longer than the longest piece: spliced on the end of a joist (or, along the joists, in equal pieces).
        cuts = system.split(start, end, stops, longest)
        if not cuts and end - start > longest + 1e-9:
            n_ = math.ceil((end - start) / longest - 1e-9)
            cuts = [start + k * (end - start) / n_ for k in range(1, n_)]
        for r0, r1 in zip([start, *cuts], [*cuts, end]):
            centre2 = a + u * (r0 + r1) / 2 + inward * b / 2
            f.pieces.append(("rim joist", r1 - r0, where(centre2[0], centre2[1], mid), e1, e2, (r1 - r0, b, d), {}))
        marks = [0.0, *[x for x in stops if 1e-6 < x < np.linalg.norm(p1 - p0) - 1e-6], float(np.linalg.norm(p1 - p0))]
        for x0, x1 in zip(marks, marks[1:]):
            q0, q1 = p0 + u * x0, p0 + u * x1
            f.axes.append(("rim joist", where(q0[0], q0[1], mid), where(q1[0], q1[1], mid)))

    # Bridging: a row in the middle of each span up to 4 m, two or more if it is longer.
    if bridging:
        bounds = sorted({s_lo + b, s_hi - b, *(s for s, _, _ in rests)})
        rows = []
        for p, q in zip(bounds, bounds[1:]):
            count = max(1, math.ceil((q - p) / 4.0 - 0.0125)) if q - p > 1.2 else 0     # (4 m between axes)
            rows += [p + (q - p) * k / (count + 1) for k in range(1, count + 1)]
        joists = [(t, s0, s1) for kind, t, s0, s1 in lines]
        for s in rows:
            free = intervals(inner, 0, s)
            taken = [(t - b / 2, t + b / 2) for t, s0, s1 in joists if s0 - 1e-9 <= s <= s1 + 1e-9]
            taken += [(h.t0 - 2 * b, h.t1 + 2 * b) for h in framed if h.s0 - 2 * b <= s <= h.s1 + 2 * b]
            for t0, t1 in _without(free, sorted(taken)):
                if t1 - t0 > NARROW:
                    across("bridging", t0, t1, s)

    # The subfloor: whole sheets, the long side across the joists, staggered, each end joint on a joist.
    if subfloor:
        w, length, thick = sheet if sheet is not None else FLOOR_SHEET
        if not (w > 0 and length > 0 and thick > 0):
            raise ShapeError(tr("A sheet needs its width, its length and its thickness: three numbers greater than "
                                "0, in metres."))
        f.thickness = thick
        centres = sorted({round(t_lo + b / 2, 6), round(t_hi - b / 2, 6), *(round(t, 6) for _, t, _, _ in lines)})
        top = level + d + thick / 2
        number, row, s = 0, 0, s_lo
        cuts_s = sorted({*Q[:, 0], *(x for h in framed for x in (h.s0, h.s1))})
        while s < s_hi - 1e-6:
            s_end = min(s + w, s_hi)
            joints, at = [t_lo], t_lo
            first = True
            while at < t_hi - 1e-6:
                reach = at + (length / 2 if first and row % 2 else length)
                first = False
                options = [c for c in centres if at + 0.3 < c <= reach + 1e-9]
                at = t_hi if reach >= t_hi - 1e-9 else (options[-1] if options else reach)
                joints.append(min(at, t_hi))
            bands = [x for x in cuts_s if s + 1e-9 < x < s_end - 1e-9]
            edges = [s, *bands, s_end]
            ids, cut = {}, []
            for b0, b1 in zip(edges, edges[1:]):
                middle = (b0 + b1) / 2
                free = intervals(Q, 0, middle)
                free = _without(free, [(h.t0, h.t1) for h in framed if h.s0 <= middle <= h.s1])
                for k, (j0, j1) in enumerate(zip(joints, joints[1:])):
                    for i0, i1 in _both([(j0, j1)], free):
                        if i1 - i0 > 0.005:
                            if k not in ids:
                                number += 1
                                ids[k] = number
                            joined = next((c for c in cut if c[0] == ids[k] and abs(c[1] - i0) < 1e-9
                                           and abs(c[2] - i1) < 1e-9 and abs(c[4] - b0) < 1e-9), None)
                            if joined:                # the same piece of sheet, on from the band before
                                joined[4] = b1
                            else:
                                cut.append([ids[k], i0, i1, b0, b1])
            for n_, i0, i1, b0, b1 in cut:
                f.pieces.append(("sheet", i1 - i0, where((b0 + b1) / 2, (i0 + i1) / 2, top), T, -S,
                                 (i1 - i0, b1 - b0, thick), {"sheet": n_}))
            s, row = s_end, row + 1

    f.outline = np.array([where(x, y, level) for x, y in Q])
    return f
