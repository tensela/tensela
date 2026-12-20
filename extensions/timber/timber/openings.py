"""Openings in a roof of rafters or trusses: skylights in the plane of a slope and dormers out of it.

A skylight is a rectangle on a slope: the rafters it cuts end on a double header above and below it, and a double
trimmer rafter on each side carries the headers, as around the hole of a Timber floor. A dormer stands on a hole like
it: its front wall on the lower header, with its window, its cheek walls on the trimmers, and its own roof, gabled or
shed. A gabled dormer meets the slope in two valleys, its jack rafters there on a valley board laid on the slope (as
on site); the rafters of a shed dormer are hung on the upper header, their tops flush with the slope.

Each opening is worked out in the plane of its slope, in two coordinates: a along the eaves, from their first corner,
and u up the slope, in plan, from the eaves."""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from tensela.data import ShapeError
from tensela.language import tr

from . import rafters as R

#: The kinds of the pieces of the openings.
KINDS = ("trimmer rafter", "roof header", "dormer plate", "dormer stud", "dormer header", "dormer sill",
         "dormer rafter", "dormer jack", "dormer ridge", "valley board")
#: The roofs of a dormer.
SHAPES = ("gabled", "shed")
#: The thickness of a valley board, laid flat on the slope.
BOARD = 0.022
#: From the top of the bottom plate of a dormer's front wall to its window.
SILL = 0.2
#: The depth of the header over a window, by its width (as in a Timber frame).
HEADERS = (0.145, 0.195, 0.245, 0.295)
#: Room kept between the framing of an opening and the next rafter, or a ridge, a hip or a valley.
NARROW = 0.1
#: The shortest piece worth cutting.
SHORTEST = 0.12


@dataclass
class Opening:
    kind: str                   # "skylight" or "dormer"
    x: float
    y: float
    width: float                # a skylight: along the eaves; a dormer: between the axes of its cheek walls
    size: float                 # a skylight: its length along the slope; a dormer: the height of its front wall
    shape: str = "gabled"
    pitch: float | None = None


@dataclass
class Hole:
    """An opening placed on its slope: the hole in the rafters, between the inner faces of its trimmers (a0, a1) and
    of its headers (u0, u1)."""
    opening: Opening
    side: int
    e0: np.ndarray
    ed: np.ndarray
    g: np.ndarray
    z_eave: float
    tan: float
    a0: float
    a1: float
    u0: float
    u1: float
    # a dormer
    ac: float = 0.0             # the middle of its front, along the eaves
    uc: float = 0.0             # the axis of its front wall, up the slope
    z_ft: float = 0.0           # the top of its front wall
    tan_d: float = 0.0
    depth: float = 0.145        # of its rafters
    reach: float = 0.0          # how far up the slope its roof goes

    def zm(self, u: float) -> float:
        """The top of the roof, up the slope."""
        return self.z_eave + u * self.tan

    def at(self, a: float, u: float, z: float = 0.0) -> np.ndarray:
        p = self.e0 + self.ed * a + self.g * u
        return np.array([p[0], p[1], z])

    def trimmers(self, b: float) -> list[float]:
        """The axes of the trimmer rafters: double on each side."""
        return [self.a0 - 3 * b / 2, self.a0 - b / 2, self.a1 + b / 2, self.a1 + 3 * b / 2]

    def inside(self, a: float, b: float) -> bool:
        """A rafter at a, cut by the hole (not too close to a trimmer to be worth it)."""
        return a - b / 2 >= self.a0 + NARROW / 2 - 1e-9 and a + b / 2 <= self.a1 - NARROW / 2 + 1e-9

    def zone(self, a: float, b: float) -> bool:
        """A rafter at a in the way of the trimmers (or left too close to them)."""
        return a + b / 2 > self.a0 - 2 * b - NARROW and a - b / 2 < self.a1 + 2 * b + NARROW


# --- Placing them --------------------------------------------------------------------------------------------------

def _depth_for(length: float, depths) -> float:
    return next((x for x in depths if x >= length / R.RAFTER_SPAN - 1e-9), depths[-1])


def _deeper(d: float, depths) -> float:
    return next((x for x in depths if x > d + 1e-9), d)


def place(openings, shape, eaves, pitch, b, overhang, wall_depth, depths) -> dict[int, list[Hole]]:
    """Each opening on the slope its point lies on, in plan; the hole it needs in the rafters."""
    tan = math.tan(math.radians(pitch))
    cos = 1 / math.sqrt(1 + tan * tan)
    m = len(eaves)
    out: dict[int, list[Hole]] = {}
    for o in openings:
        found = next(((side, poly) for side, poly in shape.slopes if R._in_polygon((o.x, o.y), poly[:, :2])), None)
        if found is None:
            raise ShapeError(tr("The point of a skylight or a dormer must be on a slope of the roof, in plan."))
        side, poly = found
        e0, e1 = eaves[side, :2], eaves[(side + 1) % m, :2]
        ed = (e1 - e0) / np.linalg.norm(e1 - e0)
        g = np.array([-ed[1], ed[0]])
        rel = np.array([o.x, o.y]) - e0
        ac, uc = float(rel @ ed), float(rel @ g)
        base = dict(opening=o, side=side, e0=e0, ed=ed, g=g, z_eave=float(eaves[side, 2]), tan=tan)
        if o.kind == "skylight":
            if not (0.3 <= o.width <= 4.0 and 0.3 <= o.size <= 6.0):
                raise ShapeError(tr("A skylight must be between 0.3 and 4 m wide and between 0.3 and 6 m long."))
            half = o.size * cos / 2
            h = Hole(a0=ac - o.width / 2, a1=ac + o.width / 2, u0=uc - half, u1=uc + half, **base)
            outline = [(h.a0 - 2 * b, h.u0 - 2 * b), (h.a1 + 2 * b, h.u0 - 2 * b), (h.a1 + 2 * b, h.u1 + 2 * b),
                       (h.a0 - 2 * b, h.u1 + 2 * b)]
        else:
            h = _dormer(o, base, ac, uc, pitch, b, overhang, wall_depth, depths)
            spread = (o.width + wall_depth) / 2 + min(overhang, 0.3)
            lo_a, hi_a = min(h.a0 - 2 * b, ac - spread), max(h.a1 + 2 * b, ac + spread)
            if o.shape == "gabled":     # its roof narrows up to where its ridge meets the slope
                tails = (h.z_ft - min(overhang, 0.3) * h.tan_d - BOARD - h.z_eave) / tan
                side_u = max(h.u1 + 2 * b, tails)
                outline = [(lo_a, h.u0 - 2 * b), (hi_a, h.u0 - 2 * b), (hi_a, side_u), (ac, max(h.reach, side_u)),
                           (lo_a, side_u)]
            else:
                outline = [(lo_a, h.u0 - 2 * b), (hi_a, h.u0 - 2 * b), (hi_a, h.u1 + 2 * b), (lo_a, h.u1 + 2 * b)]
        corners = [h.at(a, u)[:2] for a, u in outline]
        lo_u = min(u for _, u in outline)
        lo_a, hi_a = min(a for a, _ in outline), max(a for a, _ in outline)
        q = poly[:, :2]
        n = len(q)
        clear = lo_u >= overhang + wall_depth / 2 + 0.05 and all(R._in_polygon(c, q) for c in corners)
        z = poly[:, 2]
        tops = [i for i in range(n) if not (abs(z[i] - h.z_eave) < 1e-6 and abs(z[(i + 1) % n] - h.z_eave) < 1e-6)]
        # (the eaves of the slope aside) clear of its ridge, hips and valleys by a piece's width
        clear = clear and all(R._segment_distance(c, q[i], q[(i + 1) % n]) >= b + 1e-9 for c in corners for i in tops)
        # no corner of the slope inside it (a hip or a valley through it)
        shrunk = np.array(outline)
        shrunk = shrunk + (shrunk.mean(axis=0) - shrunk) * 1e-6
        if any(R._in_polygon((float((p - e0) @ ed), float((p - e0) @ g)), shrunk) for p in q):
            clear = False
        # its trimmers, from the eaves to the top, clear of a corner up there (where a hip meets the ridge): they
        # would end against two pieces at once
        for i in range(n):
            at = float((q[i] - e0) @ ed)
            if abs(z[i] - h.z_eave) > 1e-6 and any(lo - 1e-3 < at < hi + 1e-3 for lo, hi in
                                                   ((h.a0 - 2 * b, h.a0), (h.a1, h.a1 + 2 * b))):
                clear = False
        if not clear:
            raise ShapeError(tr("A skylight or a dormer must lie on one slope, above the walls and clear of the ridge, "
                                "the hips and the valleys: move its point or make it smaller."))
        for other in out.get(side, []):
            if lo_a < other.a1 + 2 * b + NARROW and other.a0 - 2 * b - NARROW < hi_a:
                raise ShapeError(tr("Two openings on one slope are too close along the eaves: each needs its own "
                                    "trimmer rafters, from the eaves to the top."))
        out.setdefault(side, []).append(h)
    return out


def _dormer(o, base, ac, uc, pitch, b, overhang, wd, depths) -> Hole:
    tan = base["tan"]
    cos = 1 / math.sqrt(1 + tan * tan)
    w, height = o.width, o.size
    if o.shape not in SHAPES:
        raise ShapeError(tr("«dormer shape» can be: {options}.").format(options=", ".join(tr(s) for s in SHAPES)))
    if not 0.6 <= w <= 4.0:
        raise ShapeError(tr("A dormer must be between 0.6 and 4 m wide, between the axes of its cheek walls."))
    if o.shape == "gabled":
        p = pitch if o.pitch is None else o.pitch
        if not 10 <= p <= 60:
            raise ShapeError(tr("The pitch of a gabled dormer must be between 10° and 60°."))
    else:
        top = pitch - 5
        p = min(15.0, top) if o.pitch is None else o.pitch
        if not 5 <= p <= top:
            raise ShapeError(tr("The pitch of a shed dormer must be between 5° and {most}°, 5° less than the "
                                "roof's.").format(most=f"{max(top, 5):g}"))
    tan_d = math.tan(math.radians(p))
    cos_d = math.cos(math.radians(p))
    h = Hole(a0=ac - w / 2 + b, a1=ac + w / 2 - b, u0=uc + b, u1=uc + b, ac=ac, uc=uc, tan_d=tan_d, **base)
    h.z_ft = h.zm(uc) + height
    ovh = min(overhang, 0.3)
    tpv = b / cos
    # its window: as wide as the front lets, from SILL over the bottom plate to the header under the top plate
    window = w - wd - 2 * b
    header = next((x for x in HEADERS if x >= window / 8 - 1e-9), HEADERS[-1])
    foot = h.zm(uc + wd / 2) + b
    tallest = h.z_ft - b - header - (foot + SILL)
    if window < 0.3 or tallest < 0.3:
        least = (foot + SILL + 0.3 + header + b) - h.zm(uc)
        raise ShapeError(tr("The front wall of a dormer must be at least {least} m tall, for its window "
                            "(and the dormer at least 0.8 m wide).").format(least=f"{least:.2f}"))
    if o.shape == "gabled":
        half = w / 2 + wd / 2
        d = _depth_for((half + ovh) / cos_d, depths)
        h.depth = d
        h.u1 = (h.z_ft - b - tpv - h.z_eave) / tan              # where its cheek walls end, their plates meeting
        dv = d / cos_d
        z_rt = h.z_ft + dv + (half - b / 2) * tan_d
        h.reach = (z_rt - h.z_eave) / tan
    else:
        u_fo = uc - wd / 2
        d = depths[0]
        for _ in range(2):
            dv = d / cos_d
            u_m = (h.z_ft + dv - u_fo * tan_d - h.z_eave) / (tan - tan_d)
            d = max(d, _depth_for((u_m - u_fo + ovh) / cos_d, depths))
        h.depth = d
        h.u1 = u_m
        h.reach = u_m
    if h.u1 - h.u0 < 0.3:
        raise ShapeError(tr("A dormer this low hardly comes out of the slope: a taller front wall."))
    return h


# --- Cutting the rafters -------------------------------------------------------------------------------------------

def _clip(poly, skew, a, b, c, new):
    """The profile kept where a·u + b·z + c ≥ 0, each vertex with its skew; a new vertex (on the line) gets new(p, q),
    from the edge it cuts."""
    out = []
    n = len(poly)
    for k in range(n):
        p, q = poly[k], poly[(k + 1) % n]
        fp, fq = a * p[0] + b * p[1] + c, a * q[0] + b * q[1] + c
        if fp >= -1e-12:
            out.append((tuple(p), tuple(skew[k])))
        if (fp >= -1e-12) != (fq >= -1e-12):
            t = fp / (fp - fq)
            x = (p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1]))
            out.append((x, new(p, q)))
    clean = []
    for x, s in out:
        if not clean or abs(x[0] - clean[-1][0][0]) > 1e-7 or abs(x[1] - clean[-1][0][1]) > 1e-7:
            clean.append((x, s))
    while len(clean) > 1 and abs(clean[0][0][0] - clean[-1][0][0]) <= 1e-7 and \
            abs(clean[0][0][1] - clean[-1][0][1]) <= 1e-7:
        clean.pop()
    return [x for x, _ in clean], [s for _, s in clean]


def _square(p, q):
    return (0.0, 0.0)


def split(piece, hole: Hole, b: float) -> list:
    """A rafter cut by a hole: what is left below its lower header and above its upper one."""
    info = piece[6]
    s, g, prof, skew, z_eave, tan, d = info["frame"]
    dv = d * math.sqrt(1 + tan * tan)
    out = []
    for below in (True, False):
        if below:
            q, k = _clip(prof, skew, -1.0, 0.0, hole.u0 - 2 * b, _square)
        else:
            q, k = _clip(prof, skew, 1.0, 0.0, -(hole.u1 + 2 * b), _square)
        if len(q) < 3:
            continue
        us = [x[0] for x in q]
        ua, ub = min(us), max(us)
        if ub - ua < SHORTEST:
            continue
        body = R.prism(s, g, q, b, k)
        axis = (np.r_[s + g * ua, z_eave + ua * tan - dv / 2], np.r_[s + g * ub, z_eave + ub * tan - dv / 2])
        cut = info.get("cut", (0, 0))
        out.append(R._piece(piece[0], body, axis, b, d, cut=(cut[0], 0) if below else (0, cut[1]),
                            heel=info.get("heel") if below else None, split=True,
                            frame=(s, g, q, k, z_eave, tan, d)))
    return out


# --- The pieces ----------------------------------------------------------------------------------------------------

def _sound(prof, skew, width) -> bool:
    """Whether a profile cut along a slope still makes a body: its two faces, each moved by the skew to its side,
    simple and turning the same way (a small corner of a piece, cut askew, can fold over itself: it is left out)."""
    def area(q):
        return 0.5 * sum(x0 * z1 - x1 * z0 for (x0, z0), (x1, z1) in zip(q, q[1:] + q[:1]))

    def simple(q):
        n = len(q)
        for i in range(n):
            p1, p2 = np.array(q[i]), np.array(q[(i + 1) % n])
            for j in range(i + 2, n):
                if (j + 1) % n == i:
                    continue
                p3, p4 = np.array(q[j]), np.array(q[(j + 1) % n])
                d1, d2 = p2 - p1, p4 - p3
                den = d1[0] * d2[1] - d1[1] * d2[0]
                if abs(den) < 1e-15:
                    continue
                t = ((p3 - p1)[0] * d2[1] - (p3 - p1)[1] * d2[0]) / den
                v = ((p3 - p1)[0] * d1[1] - (p3 - p1)[1] * d1[0]) / den
                if 1e-9 < t < 1 - 1e-9 and 1e-9 < v < 1 - 1e-9:
                    return False
        return True
    near = [(x - width / 2 * su, z - width / 2 * sz) for (x, z), (su, sz) in zip(prof, skew)]
    far = [(x + width / 2 * su, z + width / 2 * sz) for (x, z), (su, sz) in zip(prof, skew)]
    near_area, far_area = area(near), area(far)
    return (near_area * far_area > 0 and min(abs(near_area), abs(far_area)) > 1e-5
            and simple(near) and simple(far))


def _along_u(h, a_mid, prof, width, skew=None):
    """A body of a profile (u, z) up the slope, centred at a_mid along the eaves, width wide along them."""
    return R.prism(h.e0 + h.ed * a_mid, h.g, prof, width, skew)


def _along_a(h, u_mid, prof, width, skew=None):
    """A body of a profile (a, z) along the eaves, centred at u_mid up the slope, width wide up it."""
    return R.prism(h.e0 + h.g * u_mid, h.ed, prof, width, skew)


def _slab(bottom: np.ndarray, thick: float):
    """A convex polygon (3D, counterclockwise from above) raised by thick: a board laid flat."""
    n = len(bottom)
    points = np.vstack([bottom, bottom + np.array([0.0, 0.0, thick])])
    faces = []
    for k in range(1, n - 1):
        faces.append((0, k + 1, k))
        faces.append((n, n + k, n + k + 1))
    for k in range(n):
        j = (k + 1) % n
        faces += [(k, j, n + j), (k, n + j, n + k)]
    return points, np.array(faces, np.int64)


def headers(h: Hole, b: float, d: float, dv: float) -> list:
    """The double headers across the hole, below and above it, between the inner trimmers."""
    out = []
    am = (h.a0 + h.a1) / 2
    for lo in (h.u0 - 2 * b, h.u0 - b, h.u1, h.u1 + b):
        hi = lo + b
        prof = [(lo, h.zm(lo) - dv), (hi, h.zm(hi) - dv), (hi, h.zm(hi)), (lo, h.zm(lo))]
        um = lo + b / 2
        axis = (h.at(h.a0, um, h.zm(um) - dv / 2), h.at(h.a1, um, h.zm(um) - dv / 2))
        # (a double header hangs on a hanger at each end, one for both of its pieces)
        out.append(R._piece("roof header", _along_u(h, am, prof, h.a1 - h.a0), axis, b, d,
                            hangers=[("joist hanger", 2 * b, d)]))
    return out


def glass(h: Hole, wall_depth: float, b: float) -> list[np.ndarray]:
    """The glass: a skylight in the plane of the slope; the window of a dormer in its front."""
    if h.opening.kind == "skylight":
        return [np.array([h.at(a, u, h.zm(u)) for a, u in ((h.a0, h.u0), (h.a1, h.u0), (h.a1, h.u1),
                                                           (h.a0, h.u1))])]
    w = h.opening.width
    lo, hi = h.ac - w / 2 + wall_depth / 2 + b, h.ac + w / 2 - wall_depth / 2 - b
    window = hi - lo
    header = next((x for x in HEADERS if x >= window / 8 - 1e-9), HEADERS[-1])
    foot = h.zm(h.uc + wall_depth / 2) + b
    z0, z1 = foot + SILL, h.z_ft - b - header
    u = h.uc - wall_depth / 2
    return [np.array([h.at(lo, u, z0), h.at(hi, u, z0), h.at(hi, u, z1), h.at(lo, u, z1)])]


def dormer(h: Hole, b: float, wd: float, spacing: float, overhang: float, depths) -> list:
    """The pieces of a dormer: its front wall and its cheek walls, and its roof."""
    o = h.opening
    w = o.width
    tan, tan_d = h.tan, h.tan_d
    cos = 1 / math.sqrt(1 + tan * tan)
    cos_d = 1 / math.sqrt(1 + tan_d * tan_d)
    tpv = b / cos
    ovh = min(overhang, 0.3)
    d = h.depth
    dv = d / cos_d
    out = []
    ac, uc, z_ft = h.ac, h.uc, h.z_ft
    L, Rt = ac - w / 2 - wd / 2, ac + w / 2 + wd / 2        # the ends of the front wall
    Li, Ri = ac - w / 2 + wd / 2, ac + w / 2 - wd / 2       # the inner faces of the cheek walls
    uf0, uf1 = uc - wd / 2, uc + wd / 2
    foot = h.zm(uf1) + b                                    # the top of the bottom plate of the front wall

    def piece(kind, body, a, c, width, depth, **info):
        out.append(R._piece(kind, body, (a, c), width, depth, **info))

    def stud_u(a, z0, z1):                                  # a stud of the front wall, at a
        prof = [(uf0, z0), (uf1, z0), (uf1, z1), (uf0, z1)]
        piece("dormer stud", _along_u(h, a, prof, b), h.at(a, uc, z0), h.at(a, uc, z1), b, wd)

    # The front wall: its bottom plate on the lower header, bevelled to the slope; its top plate; its studs, the
    # header over the window, the sill and the short studs under it.
    prof = [(uf0, h.zm(uf0)), (uf1, h.zm(uf1)), (uf1, foot), (uf0, foot)]
    zmid = (h.zm(uc) + foot) / 2
    piece("dormer plate", _along_u(h, ac, prof, Rt - L), h.at(L, uc, zmid), h.at(Rt, uc, zmid), wd, b)
    lo, hi = (Li, Ri) if o.shape == "gabled" else (L, Rt)   # gabled: the cheek walls' top plates over the corners
    prof = [(uf0, z_ft - b), (uf1, z_ft - b), (uf1, z_ft), (uf0, z_ft)]
    piece("dormer plate", _along_u(h, (lo + hi) / 2, prof, hi - lo), h.at(lo, uc, z_ft - b / 2),
          h.at(hi, uc, z_ft - b / 2), wd, b)
    window = Ri - Li - 2 * b
    hd = next((x for x in HEADERS if x >= window / 8 - 1e-9), HEADERS[-1])
    zh = z_ft - b - hd
    for a in (L + b / 2, Rt - b / 2, Li - b / 2, Ri + b / 2):
        stud_u(a, foot, z_ft - b)
    for a in (Li + b / 2, Ri - b / 2):
        stud_u(a, foot, zh)
    prof = [(uf0, zh), (uf1, zh), (uf1, z_ft - b), (uf0, z_ft - b)]
    piece("dormer header", _along_u(h, ac, prof, Ri - Li), h.at(Li, uc, zh + hd / 2), h.at(Ri, uc, zh + hd / 2),
          wd, hd)
    zs = foot + SILL
    prof = [(uf0, zs - b), (uf1, zs - b), (uf1, zs), (uf0, zs)]
    piece("dormer sill", _along_u(h, ac, prof, window), h.at(Li + b, uc, zs - b / 2), h.at(Ri - b, uc, zs - b / 2),
          wd, b)
    k = 1
    while Li + b + k * spacing + b / 2 <= Ri - b - 1e-9:
        stud_u(Li + b + k * spacing, foot, zs - b)
        k += 1
    if window <= spacing + 1e-9:
        stud_u(ac, foot, zs - b)

    # The cheek walls, on the trimmers: a bottom plate on the slope, a top plate under the dormer's roof, studs.
    if o.shape == "gabled":
        u_end = h.u1

        def under(u):
            return z_ft - b
        top_from = uf0 - ovh
    else:
        def zb(u):
            return z_ft + (u - uf0) * tan_d
        u_end = (z_ft - uf0 * tan_d - b - tpv - h.z_eave) / (tan - tan_d)

        def under(u):
            return zb(u) - b
        top_from = uf1
    for sign in (-1, 1):
        ak = ac + sign * w / 2
        prof = [(uf1, h.zm(uf1)), (u_end, h.zm(u_end)), (u_end, h.zm(u_end) + tpv), (uf1, h.zm(uf1) + tpv)]
        piece("dormer plate", _along_u(h, ak, prof, wd), h.at(ak, uf1, h.zm(uf1) + tpv / 2),
              h.at(ak, u_end, h.zm(u_end) + tpv / 2), wd, b)
        prof = [(top_from, under(top_from)), (u_end, under(u_end)), (u_end, under(u_end) + b),
                (top_from, under(top_from) + b)]
        piece("dormer plate", _along_u(h, ak, prof, wd), h.at(ak, top_from, under(top_from) + b / 2),
              h.at(ak, u_end, under(u_end) + b / 2), wd, b)
        u = uf1 + b / 2
        while u + b / 2 <= u_end + 1e-9:
            z0a, z0b = h.zm(u - b / 2) + tpv, h.zm(u + b / 2) + tpv
            z1a, z1b = under(u - b / 2), under(u + b / 2)
            if min(z1a - z0a, z1b - z0b) >= 0.1:
                prof = [(u - b / 2, z0a), (u + b / 2, z0b), (u + b / 2, z1b), (u - b / 2, z1a)]
                piece("dormer stud", _along_u(h, ak, prof, wd), h.at(ak, u, z0a), h.at(ak, u, z1a), b, wd)
            u += spacing

    if o.shape == "gabled":
        out += _gabled_roof(h, b, wd, spacing, ovh, d, dv, depths, L, Li, Ri, Rt, uf0, uf1, u_end)
    else:
        out += _shed_roof(h, b, wd, spacing, ovh, d, dv)
    return out


def _gabled_roof(h, b, wd, spacing, ovh, d, dv, depths, L, Li, Ri, Rt, uf0, uf1, u_end) -> list:
    out = []
    w = h.opening.width
    tan, tan_d, z_ft, ac, uc = h.tan, h.tan_d, h.z_ft, h.ac, h.uc
    half = w / 2 + wd / 2
    a_end = half - b / 2                                    # against the ridge

    def bottom(x):
        return z_ft + x * tan_d

    seat = min(wd, d / (3 * tan_d))
    z_rt = bottom(a_end) + dv
    dr = min(_deeper(d, depths), z_rt - z_ft - 0.005)
    # where its rafters go, up the slope: the barge pair out at the front, one pair over the front wall, then at the
    # spacing as far as the roof of the dormer reaches
    us = ([uf0 - ovh + b / 2] if ovh >= b else []) + [uc]
    u = uc + spacing
    while u + b / 2 < h.reach:
        us.append(u)
        u += spacing
    for u in us:
        sat = uf0 - ovh - 1e-9 <= u - b / 2 and u + b / 2 <= u_end + 1e-9
        for direction in (1, -1):
            a_out = ac - direction * half                   # the outer face of its cheek wall
            if sat:
                prof = [(-ovh, bottom(-ovh)), (0.0, z_ft), (seat, z_ft), (seat, bottom(seat)), (a_end, bottom(a_end)),
                        (a_end, bottom(a_end) + dv), (-ovh, bottom(-ovh) + dv)]
            else:
                prof = [(-ovh, bottom(-ovh)), (a_end, bottom(a_end)), (a_end, bottom(a_end) + dv),
                        (-ovh, bottom(-ovh) + dv)]
            skew = [(0.0, 0.0)] * len(prof)
            # on the slope (and on its valley board): what would go into it is cut off, the cut following the slope
            # across the rafter's width
            s = float(direction)

            def new(p, q, s=s):
                du, dz = q[0] - p[0], q[1] - p[1]
                return (s * tan * du / dz if abs(dz) > 1e-12 else 0.0, s * tan)
            floor = h.zm(u) + BOARD
            if min(z for _, z in prof) < floor - 1e-9:
                prof, skew = _clip(prof, skew, 0.0, 1.0, -floor, new)
            if len(prof) < 3:
                continue
            xs = [x for x, _ in prof]
            if max(xs) - min(xs) < SHORTEST or not _sound(prof, skew, b):
                continue
            origin = h.e0 + h.ed * a_out + h.g * u
            body = R.prism(origin, h.ed * direction, prof, b, skew)
            x0 = min(xs)
            ea = h.ed * direction
            a = np.r_[origin + ea * x0, bottom(x0) + dv / 2]
            c = np.r_[origin + ea * a_end, bottom(a_end) + dv / 2]
            out.append(R._piece("dormer rafter" if sat else "dormer jack", body, (a, c), b, d,
                                cut=(0, 0) if sat else (1, 0)))
    # Its ridge, from the barge rafters back to where it meets the slope, its end on the valley boards.
    u_front = uf0 - ovh
    u_far = (z_rt - h.z_eave) / tan
    prof = [(u_front, z_rt - dr), (u_far, z_rt - dr), (u_far, z_rt), (u_front, z_rt)]
    prof, _ = _clip(prof, [(0.0, 0.0)] * 4, -tan, 1.0, -(h.z_eave + BOARD), _square)
    if len(prof) >= 3:
        ux = [x for x, _ in prof]
        out.append(R._piece("dormer ridge", _along_u(h, ac, prof, b), (h.at(ac, min(ux), z_rt - dr / 2),
                            h.at(ac, max(ux), z_rt - dr / 2)), b, dr))
    # The valley boards: under the ends of its jack rafters, laid on the slope, from the tails at its sides to the
    # ridge.
    step = tan / tan_d                                       # how fast the valley moves along the eaves, up the slope

    def a_cut(u):                                           # inwards of it, a rafter clears the slope and the board
        return (h.zm(u) + BOARD - z_ft) / tan_d
    span = dv / tan_d
    u_lo = (z_ft - ovh * tan_d - BOARD - h.z_eave) / tan
    for direction in (1, -1):
        a_out = ac - direction * half
        poly = [(a_cut(u_lo) - span, u_lo), (a_cut(u_lo), u_lo), (a_cut(u_far), u_far), (a_cut(u_far) - span, u_far)]
        poly = [(x, y) for x, y in poly]
        from .trusses import _clip as clip2
        poly = clip2(poly, 1.0, 0.0, ovh)                   # not past the tails
        poly = clip2(poly, -1.0, 0.0, half)                 # nor past the middle
        if len(poly) < 3:
            continue
        ea = h.ed * direction
        pts = np.array([np.r_[h.e0 + h.ed * a_out + ea * x + h.g * y, h.zm(y)] for x, y in poly])
        if R._cross(pts[1, :2] - pts[0, :2], pts[2, :2] - pts[0, :2]) < 0:
            pts = pts[::-1].copy()
        v = ea * step + h.g
        v = v / np.linalg.norm(v)
        nrm = np.array([-v[1], v[0]])
        length = float(np.ptp(pts[:, :2] @ v))
        width = float(np.ptp(pts[:, :2] @ nrm))
        centre = pts.mean(axis=0)
        a = np.r_[centre[:2] - v * length / 2, centre[2]]
        c = np.r_[centre[:2] + v * length / 2, centre[2]]
        width = next((x for x in depths if x >= width - 1e-6), width)
        out.append(R._piece("valley board", _slab(pts, BOARD), (a, c), width, BOARD))
    # The studs of its front gable, on the top plate, up to the rafters over the front wall (or the ridge).
    k = 0
    while True:
        done = True
        for direction in ((1,) if k == 0 else (1, -1)):
            a = ac + direction * k * spacing
            if a - b / 2 < L + wd + 1e-9 or a + b / 2 > Rt - wd - 1e-9:
                continue
            done = False
            if k == 0:
                tops = (z_rt - dr, z_rt - dr)
            else:
                xa = (a - b / 2) - L if direction < 0 else Rt - (a + b / 2)
                xb = (a + b / 2) - L if direction < 0 else Rt - (a - b / 2)
                tops = (bottom(xa), bottom(xb)) if direction < 0 else (bottom(xb), bottom(xa))
            if min(tops) - z_ft < 0.1:
                continue
            prof = [(a - b / 2, z_ft), (a + b / 2, z_ft), (a + b / 2, tops[1]), (a - b / 2, tops[0])]
            body = _along_a(h, uc, prof, wd)
            out.append(R._piece("dormer stud", body, (h.at(a, uc, z_ft), h.at(a, uc, min(tops))), b, wd))
        if done and k > 0:
            break
        k += 1
        if k > 50:
            break
    return out


def _shed_roof(h, b, wd, spacing, ovh, d, dv) -> list:
    out = []
    w = h.opening.width
    tan, tan_d, z_ft, ac, uc = h.tan, h.tan_d, h.z_ft, h.ac, h.uc
    uf0 = uc - wd / 2
    u_t, u_m = uf0 - ovh, h.u1

    def zb(u):
        return z_ft + (u - uf0) * tan_d
    seat = min(wd, d / (3 * tan_d))
    n = max(1, math.ceil(w / spacing - 1e-9))
    for i in range(n + 1):
        a = ac - w / 2 + i * w / n
        prof = [(u_t, zb(u_t)), (uf0, z_ft), (uf0 + seat, z_ft), (uf0 + seat, zb(uf0 + seat)), (u_m, zb(u_m)),
                (u_m, zb(u_m) + dv), (u_t, zb(u_t) + dv)]
        skew = [(0.0, 0.0)] * len(prof)
        on_trimmer = a - b / 2 < h.a0 + 1e-9 or a + b / 2 > h.a1 - 1e-9
        if on_trimmer:                                      # over a trimmer: it sits on it, cut to the slope
            prof, skew = _clip(prof, skew, -tan, 1.0, -h.z_eave, _square)
        if len(prof) < 3:
            continue
        out.append(R._piece("dormer rafter", _along_u(h, a, prof, b, skew), (h.at(a, u_t, zb(u_t) + dv / 2),
                            h.at(a, u_m, zb(u_m) + dv / 2)), b, d, cut=(0, 0, 1) if on_trimmer else (0, 0),
                            hangers=[] if on_trimmer else [("joist hanger", b, d)]))
    return out
