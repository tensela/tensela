"""What goes on top of the rafters or the trusses: purlins for sheet metal, battens for tiles, or sheets of plywood or
OSB. Each is laid on the slopes and cut where the slopes meet: at a hip, a valley or a ridge, each one cut to meet the
one of the other slope on the plane halfway between the two (its top cut back at a valley, reaching over at a hip).
Around a skylight they stop at its trimmers and headers; around a dormer, at its walls and where its roof meets the
slope; and the roof of a dormer gets its own.

The purlins and the battens run along the eaves, from the eaves to the ridge; those longer than the longest length
that is sold are joined over a rafter. The sheets go in rows along the eaves, their ends on the rafters, the joints of
one row away from those of the next.

Each slope is worked out in its own plane, in two coordinates: s along the eaves and t up the slope, in the plane."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import roof, system
from .rafters import _piece

#: What can go on top, and the kind of each piece.
ON_TOP = ("purlins", "battens", "sheathing", "none")
KINDS = ("purlin", "batten", "sheet")
KIND = {"purlins": "purlin", "battens": "batten", "sheathing": "sheet"}
#: The usual spacing, from axis to axis up the slope: purlins for sheet metal, battens for clay tiles (their gauge).
SPACING = {"purlins": 0.9, "battens": 0.34}
#: The shortest purlin or batten worth cutting, and the smallest piece of a sheet.
SHORTEST = 0.2
SMALLEST = 0.01
#: A side of a piece shorter than this is left out of its outline (m).
TINY = 0.005
#: What the saw takes from a sheet at each cut (m).
SAW = 0.004
#: The pieces a purlin or a sheet can be joined over: what carries them, up the slope.
CARRIERS = ("common rafter", "verge rafter", "jack rafter", "valley jack", "cripple jack", "trimmer rafter",
            "top chord", "dormer rafter", "dormer jack")
_SCALE = 1000.0                                       # (the 2D library works best in millimetres)


@dataclass
class Face:
    """A slope in its plane: s along the eaves, t up the slope, from origin; its outline and what is left out of it,
    and the lines where it meets another slope (with the normal of that one)."""
    origin: np.ndarray
    ea: np.ndarray
    eu: np.ndarray
    n: np.ndarray
    poly: np.ndarray
    holes: list = field(default_factory=list)
    joints: list = field(default_factory=list)           # (p, q, the other's normal), in (s, t)

    def to3(self, s, t, h=0.0) -> np.ndarray:
        return self.origin + self.ea * s + self.eu * t + self.n * h

    def to2(self, p) -> np.ndarray:
        d = np.asarray(p, float) - self.origin
        return np.array([d @ self.ea, d @ self.eu])


def _area(p) -> float:
    p = np.asarray(p, float)
    return 0.5 * float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]))


def _ccw(p) -> np.ndarray:
    p = np.asarray(p, float)
    return p if _area(p) >= 0 else p[::-1].copy()


def _face(origin, ea, n, points3) -> Face:
    """A face on the plane through origin with its normal n (up), its eaves along ea (horizontal)."""
    n = np.asarray(n, float) / np.linalg.norm(n)
    if n[2] < 0:
        n = -n
    ea = np.asarray(ea, float)
    ea = ea - n * (ea @ n)
    ea = ea / np.linalg.norm(ea)
    eu = np.cross(n, ea)
    f = Face(np.asarray(origin, float), ea, eu, n, np.zeros((0, 2)))
    f.poly = _ccw([f.to2(p) for p in points3])
    return f


# --- The slopes ----------------------------------------------------------------------------------------------------

def faces(shape, holes, overhang: float, wall_depth: float, b: float, thick: float = 0.0) -> list[Face]:
    """The slopes of a roof (the top of its rafters), each with its skylights and dormers left out, and the roofs of
    its dormers (thick: of what goes on them)."""
    eaves = shape.eaves
    m = len(eaves)
    out, by_side = [], {}
    for side, poly in shape.slopes:
        e0, e1 = eaves[side], eaves[(side + 1) % m]
        ed = np.r_[(e1 - e0)[:2], 0.0]
        n = np.cross(poly[1] - poly[0], poly[2] - poly[0])
        k = 2
        while np.linalg.norm(n) < 1e-12 and k + 1 < len(poly):
            k += 1
            n = np.cross(poly[1] - poly[0], poly[k] - poly[0])
        f = _face(np.r_[e0[:2], e0[2]], ed, n, poly)
        by_side[side] = f
        out.append(f)
    _shared(out)
    extra = []
    for side, here in holes.items():
        f = by_side.get(side)
        if f is None:
            continue
        for h in here:
            extra += _opening(f, h, overhang, wall_depth, b, thick)
    return out + extra


def _shared(fs: list[Face]) -> None:
    """Where two slopes meet along a side of each: the joint, on both."""
    for i, f in enumerate(fs):
        k = len(f.poly)
        for a in range(k):
            A, B = f.to3(*f.poly[a]), f.to3(*f.poly[(a + 1) % k])
            along = B - A
            length = np.linalg.norm(along)
            if length < 1e-9:
                continue
            along = along / length
            for j, g in enumerate(fs):
                if i == j:
                    continue
                q = len(g.poly)
                for c in range(q):
                    C, D = g.to3(*g.poly[c]), g.to3(*g.poly[(c + 1) % q])
                    if np.linalg.norm(np.cross(along, C - A)) > 1e-6 or np.linalg.norm(np.cross(along, D - A)) > 1e-6:
                        continue
                    lo, hi = sorted((float((C - A) @ along), float((D - A) @ along)))
                    lo, hi = max(lo, 0.0), min(hi, length)
                    if hi - lo > 1e-6:
                        f.joints.append((f.to2(A + along * lo), f.to2(A + along * hi), g.n))


def _opening(f: Face, h, overhang: float, wall_depth: float, b: float, thick: float) -> list[Face]:
    """A skylight or a dormer on the face f: what it leaves out of it, and the roof of a dormer."""
    o = h.opening
    cos = 1 / math.sqrt(1 + h.tan * h.tan)

    def st(a, u):                                        # (a along the eaves, u up the slope in plan) to (s, t)
        return np.array([a, u / cos])

    if o.kind == "skylight":
        f.holes.append(_ccw([st(h.a0, h.u0), st(h.a1, h.u0), st(h.a1, h.u1), st(h.a0, h.u1)]))
        return []
    wd = wall_depth
    ovh = min(overhang, 0.3)
    half = o.width / 2 + wd / 2
    ac, uc, z_ft, tan_d = h.ac, h.uc, h.z_ft, h.tan_d
    cos_d = 1 / math.sqrt(1 + tan_d * tan_d)
    dv = h.depth / cos_d
    uf0 = uc - wd / 2
    ed3 = np.r_[h.ed, 0.0]
    g3 = np.r_[h.g, 0.0]
    if o.shape == "gabled":
        def u_v(x):                                      # where the roof of the dormer meets the slope, at x
            return max(uf0, (z_ft + x * tan_d + dv - h.z_eave) / h.tan)
        u_front = uf0 - ovh
        # (what goes on the dormer leans out past its eaves, square to its slope: the slope's stops that much short,
        # along the line of the valley)
        lean = thick * tan_d * cos_d + 0.001
        out = half + ovh + lean
        under = [(ac - out, uf0), (ac + out, uf0), (ac + out, u_v(-ovh - lean)), (ac, u_v(half)),
                 (ac - out, u_v(-ovh - lean))]
        f.holes.append(_ccw([st(a, u) for a, u in under]))
        made = []
        for direction in (1, -1):
            a_out = ac - direction * half
            ea_dir = ed3 * direction

            def p3(x, u, a_out=a_out, ea_dir=ea_dir):
                xy = np.r_[h.e0, 0.0] + ed3 * a_out + ea_dir * x + g3 * u
                return np.r_[xy[:2], z_ft + x * tan_d + dv]
            corners = [p3(-ovh, u_front), p3(half, u_front), p3(half, u_v(half)), p3(-ovh, u_v(-ovh))]
            n = np.cross(corners[1] - corners[0], corners[3] - corners[0])
            d = _face(p3(-ovh, 0.0), g3, n, corners)
            made.append(d)
            # its valley with the slope, on both
            valley = (p3(half, u_v(half)), p3(-ovh, u_v(-ovh)))
            d.joints.append((d.to2(valley[0]), d.to2(valley[1]), f.n))
            f.joints.append((f.to2(valley[0]), f.to2(valley[1]), d.n))
        for d, other in ((made[0], made[1]), (made[1], made[0])):       # its ridge, between its two slopes
            top = [d.to3(*p) for p in d.poly]
            ridge = sorted(top, key=lambda p: -p[2])[:2]
            d.joints.append((d.to2(ridge[0]), d.to2(ridge[1]), other.n))
        return made
    # a shed dormer: its roof from its front to where it meets the slope, flush with it
    u_t = uf0 - ovh
    u_top = (z_ft - uf0 * tan_d + dv - h.z_eave) / (h.tan - tan_d)

    def p3(a, u):
        xy = h.e0 + h.ed * a + h.g * u
        return np.r_[xy, z_ft + (u - uf0) * tan_d + dv]
    corners = [p3(ac - half, u_t), p3(ac + half, u_t), p3(ac + half, u_top), p3(ac - half, u_top)]
    n = np.cross(corners[1] - corners[0], corners[3] - corners[0])
    d = _face(p3(0.0, u_t), ed3, n, corners)
    f.holes.append(_ccw([st(ac - half, uf0), st(ac + half, uf0), st(ac + half, u_top), st(ac - half, u_top)]))
    top = (p3(ac - half, u_top), p3(ac + half, u_top))
    d.joints.append((d.to2(top[0]), d.to2(top[1]), f.n))
    f.joints.append((f.to2(top[0]), f.to2(top[1]), d.n))
    return [d]


# --- The pieces ----------------------------------------------------------------------------------------------------

def _region(f: Face):
    from manifold3d import CrossSection, FillRule
    region = CrossSection([f.poly * _SCALE], FillRule.Positive)
    if f.holes:
        region = region - CrossSection([_ccw(x) * _SCALE for x in f.holes], FillRule.Positive)
    return region


def _cut(region, lo_s, hi_s, lo_t, hi_t) -> list[np.ndarray]:
    """What of the region lies in a rectangle: its outlines (each anticlockwise, without holes)."""
    from manifold3d import CrossSection, FillRule
    rect = np.array([(lo_s, lo_t), (hi_s, lo_t), (hi_s, hi_t), (lo_s, hi_t)]) * _SCALE
    out = []
    for p in (region ^ CrossSection([rect], FillRule.Positive)).to_polygons():
        p = np.asarray(p, float) / _SCALE
        keep = np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-7]
        p = p[keep]
        if len(p) >= 3 and np.linalg.norm(p[0] - p[-1]) <= 1e-7:
            p = p[:-1]
        if len(p) >= 3 and _area(p) > 1e-8:
            out.append(_simplified(p))
    return out


def _simplified(p: np.ndarray) -> np.ndarray:
    """Without the points that lie on a straight line between their neighbours."""
    changed = True
    while changed and len(p) > 3:
        changed = False
        for i in range(len(p)):
            a, c, e = p[i - 1], p[i], p[(i + 1) % len(p)]
            u, v = c - a, e - c
            if abs(u[0] * v[1] - u[1] * v[0]) <= 1e-9 * max(np.linalg.norm(u) * np.linalg.norm(v), 1e-12) \
                    and u @ v > 0:
                p = np.delete(p, i, axis=0)
                changed = True
                break
    # A side of almost nothing (where the cut passes a hair from a corner of the slope): its corner that juts out
    # left out, so that the outline only shrinks and its top is cut cleanly.
    changed = True
    while changed and len(p) > 3:
        changed = False
        n = len(p)
        for i in range(n):
            j = (i + 1) % n
            if np.linalg.norm(p[j] - p[i]) >= TINY:
                continue
            for k in (i, j):
                a, c, e = p[k - 1], p[k], p[(k + 1) % n]
                if (c - a)[0] * (e - c)[1] - (c - a)[1] * (e - c)[0] > 0:      # a corner that juts out
                    p = np.delete(p, k, axis=0)
                    changed = True
                    break
            if changed:
                break
    return p


def _slants(f: Face, loop: np.ndarray, h: float) -> list[float]:
    """How far the top of each side of a piece is set in from its bottom (in the plane): 0 for a square cut; at a
    joint with another slope, as far as the plane halfway between the two. A side along two joints (where a valley
    goes on as the seam of two parts of one slope) takes the one that sets it in the most, so as not to clash."""
    k = len(loop)
    out = []
    for i in range(k):
        p, q = loop[i], loop[(i + 1) % k]
        found = []
        along = q - p
        length = np.linalg.norm(along)
        if length > 1e-9:
            along = along / length
            for a, c, other in f.joints:
                line = c - a
                if np.linalg.norm(line) < 1e-9:
                    continue
                line = line / np.linalg.norm(line)
                off_p = abs(line[0] * (p - a)[1] - line[1] * (p - a)[0])
                off_q = abs(line[0] * (q - a)[1] - line[1] * (q - a)[0])
                if off_p > 1e-6 or off_q > 1e-6:
                    continue
                lo, hi = sorted((float((p - a) @ line), float((q - a) @ line)))
                if hi < -1e-6 or lo > float(np.linalg.norm(c - a)) + 1e-6:
                    continue
                inward2 = np.array([-along[1], along[0]])             # into the piece (anticlockwise)
                inward = f.ea * inward2[0] + f.eu * inward2[1]
                below = float(inward @ other)
                found.append(h * (1 - float(f.n @ other)) / below if abs(below) > 1e-9 else 0.0)
        out.append(max(found) if found else 0.0)
    return out


def _cross(a: np.ndarray, b: np.ndarray) -> float:
    return float(a[0] * b[1] - a[1] * b[0])


def _convex(loop: np.ndarray) -> bool:
    k = len(loop)
    turns = [_cross(loop[(i + 1) % k] - loop[i], loop[(i + 2) % k] - loop[(i + 1) % k]) for i in range(k)]
    return all(t >= -1e-12 for t in turns) or all(t <= 1e-12 for t in turns)


def _clipped(polygon: np.ndarray, point: np.ndarray, inward: np.ndarray) -> np.ndarray:
    """What of a convex polygon lies on the inner side of the line through point (inward: its normal into it)."""
    out = []
    n = len(polygon)
    for i in range(n):
        a, b = polygon[i], polygon[(i + 1) % n]
        da, db = float((a - point) @ inward), float((b - point) @ inward)
        if da >= 0:
            out.append(a)
        if (da >= 0) != (db >= 0):
            out.append(a + (b - a) * (da / (da - db)))
    return np.array(out) if out else np.zeros((0, 2))


def _inside_poly(poly: np.ndarray, x: np.ndarray) -> bool:
    inside = False
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        if (a[1] > x[1]) != (b[1] > x[1]):
            if x[0] < a[0] + (x[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]):
                inside = not inside
    return inside


def _near_joints(f: Face, loop: np.ndarray, h: float) -> list[tuple]:
    """The joints of the face close to a piece that its outline does not run along, moved in by their slant (point,
    direction into the face): where three slopes meet, the top of a piece reaching over one joint must not cross
    the next."""
    out = []
    lo, hi = loop.min(axis=0) - 0.1, loop.max(axis=0) + 0.1
    for a, c, other in f.joints:
        line = c - a
        length = float(np.linalg.norm(line))
        if length < 1e-9:
            continue
        if np.any(np.maximum(a, c) < lo) or np.any(np.minimum(a, c) > hi):
            continue
        line = line / length
        inward = np.array([-line[1], line[0]])
        middle = (a + c) / 2
        if not _inside_poly(f.poly, middle + inward * 1e-4):
            inward = -inward
        if np.any((loop - a) @ inward < -1e-6):        # the piece lies across it: not a side of this piece
            continue
        into = f.ea * inward[0] + f.eu * inward[1]
        below = float(into @ other)
        d = h * (1 - float(f.n @ other)) / below if abs(below) > 1e-9 else 0.0
        out.append((a + inward * d, inward))
    return out


def _top(loop: np.ndarray, slants: list[float], others: list[tuple] = ()) -> np.ndarray:
    """The outline of the top of a piece: each side moved in by its slant. A convex piece is cut by each moved side
    in turn, so that a side of almost nothing (where three slopes meet) does not throw a corner far out."""
    k = len(loop)
    lines = []
    for i in range(k):
        p, q = loop[i], loop[(i + 1) % k]
        along = (q - p) / np.linalg.norm(q - p)
        inward = np.array([-along[1], along[0]])
        lines.append((p + inward * slants[i], along))
    hull = None
    if _convex(loop) and _area(loop) > 0:
        lo, hi = loop.min(axis=0) - 1.0, loop.max(axis=0) + 1.0
        hull = np.array([lo, [hi[0], lo[1]], hi, [lo[0], hi[1]]])
        for point, along in lines:
            hull = _clipped(hull, point, np.array([-along[1], along[0]]))
            if len(hull) < 3:
                return hull
        for point, inward in others:
            cut = _clipped(hull, point, inward)
            if len(cut) >= 3 and _area(cut) > 1e-12:
                hull = cut
    out = []
    reach = 3 * max(abs(x) for x in slants) + 1e-3
    for j in range(k):
        (p1, d1), (p2, d2) = lines[j - 1], lines[j]
        det = d1[0] * d2[1] - d1[1] * d2[0]
        r = p2 - p1
        corner = p1 + d1 * ((r[0] * d2[1] - r[1] * d2[0]) / det) if abs(det) >= 1e-9 else None
        if corner is None or np.linalg.norm(corner - loop[j]) > reach:
            corner = (p1 + d1 * float((loop[j] - p1) @ d1) + p2) / 2      # two sides almost in line: between both
        out.append(corner)
    if hull is not None:                                # each corner kept on the top, one for each of the loop
        out = [x if _within(hull, x) else _nearest(hull, x) for x in out]
    return np.array(out)


def _within(polygon: np.ndarray, x: np.ndarray) -> bool:
    n = len(polygon)
    sign = np.sign(_area(polygon))
    return all(sign * _cross(polygon[(i + 1) % n] - polygon[i], x - polygon[i]) >= -1e-9 for i in range(n))


def _nearest(polygon: np.ndarray, x: np.ndarray) -> np.ndarray:
    best, far = x, math.inf
    n = len(polygon)
    for i in range(n):
        a, b = polygon[i], polygon[(i + 1) % n]
        ab = b - a
        t = min(1.0, max(0.0, float((x - a) @ ab) / max(float(ab @ ab), 1e-18)))
        c = a + ab * t
        d = float(np.linalg.norm(x - c))
        if d < far:
            best, far = c, d
    return best


def _body(f: Face, loop: np.ndarray, h: float) -> tuple[np.ndarray, np.ndarray] | None:
    """A piece of the outline loop in the face, as high as h, its sides cut as the joints ask."""
    top = _top(loop, _slants(f, loop, h), _near_joints(f, loop, h))
    if _area(top) <= 1e-9:
        return None
    k = len(loop)
    points = np.array([f.to3(*p) for p in loop] + [f.to3(*p, h) for p in top])
    tri = roof.triangles(np.column_stack([loop, np.zeros(k)]))
    if not tri:
        return None
    faces = []
    for a, b, c in tri:
        if _area(loop[[a, b, c]]) < 0:
            b, c = c, b
        faces.append((a, c, b))                                     # the bottom, facing down
        faces.append((k + a, k + b, k + c))                         # the top, facing up
    for i in range(k):
        j = (i + 1) % k
        faces.append((i, j, k + j))
        faces.append((i, k + j, k + i))
    return points, np.array(faces, np.int64)


def _supports(f: Face, pieces) -> list[float]:
    """Where along the eaves the rafters (or the top chords) under the face are: the places a joint can go."""
    out = []
    horizontal = f.ea[:2] / np.linalg.norm(f.ea[:2])
    for kind, _, centre, along, _, _, info in pieces:
        if kind not in CARRIERS:
            continue
        a3 = np.asarray(along, float)
        flat = np.linalg.norm(a3[:2])
        if flat < 1e-9 or abs(a3[:2] @ horizontal) > 0.05 * flat:
            continue
        s, t = f.to2(centre)
        if _inside((s, t), f.poly):
            out.append(float(s))
    return sorted(set(round(s, 6) for s in out))


def _inside(x, poly) -> bool:
    x, y = x
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


def _angles(f: Face, loop: np.ndarray, slants: list[float], h: float) -> tuple:
    """The cuts at the two ends of a purlin (along s): each its angle in the plane of the slope and its bevel, in
    degrees from square."""
    out = []
    for end in (min, max):
        k = len(loop)
        s_end = end(loop[:, 0])
        best = None
        for i in range(k):
            p, q = loop[i], loop[(i + 1) % k]
            mid = (p + q) / 2
            score = abs(mid[0] - s_end)
            along = q - p
            if np.linalg.norm(along) < 1e-9 or abs(along[1]) < 1e-9:
                continue
            if best is None or score < best[0]:
                best = (score, along, slants[i])
        if best is None:
            out.append((0.0, 0.0))
            continue
        _, along, slant = best
        miter = math.degrees(math.atan2(abs(along[0]), abs(along[1])))
        bevel = math.degrees(math.atan2(abs(slant), h))
        out.append((round(miter * 2) / 2, round(bevel * 2) / 2))
    return tuple(out)


def build(r, holes, overhang: float, wall_depth: float, b: float, on_top: str, series: str, spacing=None,
          longest=None, first_sheet: int = 0) -> tuple[list, int]:
    """The purlins, the battens or the sheets on a roof r (rafters.Rafters, of rafters or trusses), and how many
    sheets were started."""
    if on_top not in KIND:
        return [], 0
    chosen = system.SERIES[series]
    longest = longest or max(chosen["lengths"])
    kind = KIND[on_top]
    out = []
    sheets = first_sheet
    units: list[tuple[float, list]] = []                # (area, pieces) of each cell of a row of sheets
    thick = chosen["roof sheet"][2] if kind == "sheet" else chosen[kind][1]
    for f in faces(r.shape, holes, overhang, wall_depth, b, thick):
        region = _region(f)
        if region.is_empty():
            continue
        lo_s, lo_t = f.poly.min(axis=0)
        hi_s, hi_t = f.poly.max(axis=0)
        joins = _supports(f, r.pieces)
        if kind == "sheet":
            w, length, thick = chosen["roof sheet"]
            before = []
            t = lo_t
            while t < hi_t - 1e-6:
                cuts = system.split(lo_s, hi_s, joins, length, avoid=before, keep_from=0.3)
                stops = sorted(set(cuts) | {x for hole in f.holes for x in (hole[:, 0].min(), hole[:, 0].max())
                                            if lo_s + 1e-6 < x < hi_s - 1e-6})
                edges = [lo_s - 1e-3, *stops, hi_s + 1e-3]
                for s0, s1 in zip(edges, edges[1:]):
                    pieces = _cut(region, s0, s1, t, min(t + w, hi_t + 1e-3))
                    pieces = [p for p in pieces if _area(p) > SMALLEST * 0.01]
                    if not pieces:
                        continue
                    unit = []
                    units.append((sum(abs(_area(loop)) for loop in pieces), unit))
                    for loop in pieces:
                        body = _body(f, loop, thick)
                        if body is None:
                            continue
                        mid_t = float(loop[:, 1].mean())
                        a = f.to3(float(loop[:, 0].min()), mid_t, thick / 2)
                        c = f.to3(float(loop[:, 0].max()), mid_t, thick / 2)
                        if np.linalg.norm(c - a) < 1e-6:
                            continue
                        piece = _piece("sheet", body, (a, c), float(np.ptp(loop[:, 1])), thick, sheet=0,
                                       volume=round(abs(_area(loop)) * thick, 6))
                        out.append(piece)
                        unit.append(piece)
                before = cuts
                t += w
            continue
        w, h = chosen[kind]
        step = float(spacing) if spacing else SPACING[on_top]
        rise = hi_t - lo_t
        if rise < w:
            continue
        n = max(1, math.ceil((rise - w) / step - 1e-9))
        for k in range(n + 1):
            t = lo_t + w / 2 + k * (rise - w) / n
            for loop in _cut(region, lo_s - 1, hi_s + 1, t - w / 2, t + w / 2):
                s0, s1 = float(loop[:, 0].min()), float(loop[:, 0].max())
                parts = [loop]
                if s1 - s0 > longest + 1e-9:
                    stops = system.split(s0, s1, joins, longest)
                    edges = [s0 - 1e-3, *stops, s1 + 1e-3]
                    from manifold3d import CrossSection, FillRule
                    one = CrossSection([loop * _SCALE], FillRule.Positive)
                    parts = [p for e0, e1 in zip(edges, edges[1:]) for p in _cut(one, e0, e1, t - w, t + w)]
                for part in parts:
                    a0, a1 = float(part[:, 0].min()), float(part[:, 0].max())
                    if a1 - a0 < SHORTEST:
                        continue
                    slants = _slants(f, part, h)
                    body = _body(f, part, h)
                    if body is None:
                        continue
                    a, c = f.to3(a0, t, h / 2), f.to3(a1, t, h / 2)
                    piece = _piece(kind, body, (a, c), w, h, cut=_angles(f, part, slants, h))
                    out.append(piece)
    if units:
        sheets = _numbered(units, chosen["roof sheet"][0] * chosen["roof sheet"][1], sheets)
    return out, sheets - first_sheet


def _numbered(units: list, whole: float, start: int) -> int:
    """Give each sheet its number. A cell that takes a whole sheet is one; the cut ones (the ends of a row, along a
    hip or a valley, by an opening) are fitted together on sheets, the largest first, as offcuts are used in the
    works: the end of a row and the start of the next from one sheet, and two pieces cut along a hip (all its hips
    slope alike) from one sheet turned round. Each cut takes the width of the saw. Gives the last number."""
    n = start
    bins: list[list] = []                               # [area left, number]
    for area, unit in sorted(units, key=lambda u: -u[0]):
        if not unit:
            continue
        area += SAW * math.sqrt(whole)
        if area >= 0.98 * whole:
            n += 1
            number = n
        else:
            room = next((b for b in bins if b[0] >= area - 1e-9), None)
            if room is None:
                n += 1
                room = [whole, n]
                bins.append(room)
            room[0] -= area
            number = room[1]
        for piece in unit:
            piece[6]["sheet"] = number
    return n

