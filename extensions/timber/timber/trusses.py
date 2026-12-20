"""A roof in trusses: on any plan, a truss over each pair of common rafters across a ridge, and the rest (the hipped
ends, the corners of an L, a T or a U) in rafters, as on site.

Each truss is in one vertical plane: its top chords on the slopes, its bottom chord on the top of the walls, its webs
between them (king post, Fink, Howe or Pratt), and at each joint a gusset plate on each side (of plywood or OSB) or a
nail plate. The top of the roof is the top of the top chords; the rafters that are left sit, like the trusses, on the
bottom chord's height: on a raised plate on the walls. Where hips meet at the end of a ridge, a girder truss carries
them; the ridge is left only where rafters still bear on it, between the trusses.

A truss is drawn in its plane, (u, z): u along the floor from the eaves of its first slope, z up. Each piece keeps its
profile there, to draw each truss flat."""

from __future__ import annotations

import math

import numpy as np

from tensela.data import ShapeError
from tensela.language import tr

from . import rafters, roof
from .rafters import _cross, _left, _piece, prism

TYPES = ("Fink", "Howe", "Pratt", "king post")
JOINTS = ("gusset plates", "nail plates")
KINDS = ("top chord", "bottom chord", "truss post", "truss diagonal", "gusset plate", "nail plate", "raised plate")
#: Thickness and reach of a joint plate along each piece: plywood or OSB of 15 mm, or a steel nail plate.
PLATES = {"gusset plates": (0.015, 0.25), "nail plates": (0.002, 0.12)}
#: Over this span (between the heels), a Howe or a Pratt truss has six panels, not four.
SIX_PANELS = 8.0


def _clip(poly, a, b, c):
    """The polygon kept where a·u + b·z + c ≥ 0."""
    out = []
    n = len(poly)
    for k in range(n):
        p, q = poly[k], poly[(k + 1) % n]
        fp, fq = a * p[0] + b * p[1] + c, a * q[0] + b * q[1] + c
        if fp >= 0:
            out.append(p)
        if (fp >= 0) != (fq >= 0):
            t = fp / (fp - fq)
            out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    clean = []
    for x in out:                                  # without a point twice
        if not clean or abs(x[0] - clean[-1][0]) > 1e-7 or abs(x[1] - clean[-1][1]) > 1e-7:
            clean.append(x)
    while len(clean) > 1 and abs(clean[0][0] - clean[-1][0]) <= 1e-7 and abs(clean[0][1] - clean[-1][1]) <= 1e-7:
        clean.pop()
    return clean


def _hull(points):
    pts = sorted(set((round(p[0], 9), round(p[1], 9)) for p in points))
    if len(pts) < 3:
        return pts

    def half(seq):
        h = []
        for p in seq:
            while len(h) >= 2 and ((h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) -
                                   (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0])) <= 0:
                h.pop()
            h.append(p)
        return h
    lo, hi = half(pts), half(pts[::-1])
    return lo[:-1] + hi[:-1]


def _area(poly) -> float:
    return 0.5 * sum(poly[k][0] * poly[(k + 1) % len(poly)][1] - poly[(k + 1) % len(poly)][0] * poly[k][1]
                     for k in range(len(poly)))


# --- One truss -----------------------------------------------------------------------------------------------------

class Truss:
    """One truss in its plane: its pieces (each with its profile in (u, z)), where it stands."""

    def __init__(self, origin, g, za, zb, span, heel_a, heel_b, height, bottom, depth, web, tan, width, kind,
                 joints, faces=(-1, 1)):
        self.origin, self.g, self.span = np.asarray(origin, float), np.asarray(g, float), float(span)
        self.across = _left(self.g)
        self.height, self.bottom, self.width = height, bottom, width
        self.heel_a, self.heel_b = heel_a, span - heel_b          # u of the outer faces of the walls
        self.za, self.zb, self.tan = za, zb, tan
        cos = 1 / math.sqrt(1 + tan * tan)
        self.dv = depth / cos
        self.depth, self.web, self.kind, self.joints, self.faces = depth, web, kind, joints, faces
        self.top = height + bottom                                 # the top of the bottom chord
        self.apex = (zb - za + span * tan) / (2 * tan)            # u where the slopes meet
        self.pieces = []                                           # (kind, profile, across offset, width)
        self._chords()
        self._webs()
        self._plates()

    # the slopes and the undersides of the top chords
    def z_top(self, u):
        return min(self.za + u * self.tan, self.zb + (self.span - u) * self.tan)

    def z_axis(self, u):
        """On the axis of the top chords."""
        return self.z_top(u) - self.dv / 2

    def _chords(self):
        t, dv, H, top = self.tan, self.dv, self.height, self.top
        za, zb, span, m = self.za, self.zb, self.span, self.apex
        ha, hb = self.heel_a, self.heel_b
        sa = (top - (za - dv)) / t                                 # where each underside reaches the bottom chord
        sb = span - (top - (zb - dv)) / t
        self.pieces.append(("top chord", [(0.0, za - dv), (ha, za + ha * t - dv), (ha, top), (sa, top),
                                          (m, za + m * t - dv), (m, za + m * t), (0.0, za)], 0.0, self.width))
        self.pieces.append(("top chord", [(span, zb - dv), (hb, zb + (span - hb) * t - dv), (hb, top), (sb, top),
                                          (m, zb + (span - m) * t - dv), (m, zb + (span - m) * t), (span, zb)],
                            0.0, self.width))
        self.pieces.append(("bottom chord", [(ha, H), (hb, H), (hb, top), (ha, top)], 0.0, self.width))
        self.chord_axis = H + self.bottom / 2
        # the joints at the heels: where the axes of the chords meet
        self.heel_nodes = ((self.chord_axis - za + dv / 2) / t, span - (self.chord_axis - zb + dv / 2) / t)

    def _nodes(self):
        ua, ub = self.heel_nodes
        L = ub - ua
        m = self.apex
        apex = (m, self.z_axis(m))

        def bottom(u):
            return (u, self.chord_axis)

        def top(u):
            return (u, self.z_axis(u))
        webs = []
        if self.kind == "king post":
            c = bottom(m)
            webs = [(c, apex), (c, top(ua + (m - ua) / 2)), (c, top(m + (ub - m) / 2))]
        elif self.kind == "Fink":
            b1, b2 = bottom(ua + L / 3), bottom(ua + 2 * L / 3)
            webs = [(b1, top(ua + (m - ua) / 2)), (b1, apex), (b2, apex), (b2, top(m + (ub - m) / 2))]
        else:
            n = 4 if L <= SIX_PANELS else 6
            us = [ua + k * L / n for k in range(n + 1)]
            us[n // 2] = m

            def tp(k):
                return apex if k == n // 2 else top(us[k])
            for k in range(1, n):
                webs.append((bottom(us[k]), tp(k)))
            for k in range(1, n // 2):
                if self.kind == "Howe":                            # up towards the middle
                    webs.append((bottom(us[k]), tp(k + 1)))
                    webs.append((bottom(us[n - k]), tp(n - k - 1)))
                else:                                              # Pratt: down towards the middle
                    webs.append((tp(k), bottom(us[k + 1])))
                    webs.append((tp(n - k), bottom(us[n - k - 1])))
        return webs

    def _webs(self):
        webs = self._nodes()
        self.nodes = {}
        for k, (p, q) in enumerate(webs):
            for end in (p, q):
                self.nodes.setdefault((round(end[0], 6), round(end[1], 6)), []).append(k)
        t, dv, span = self.tan, self.dv, self.span
        for k, (p, q) in enumerate(webs):
            e = np.subtract(q, p)
            e /= np.linalg.norm(e)
            nrm = np.array([-e[1], e[0]])
            w = self.web / 2
            far = 3.0
            poly = [tuple(np.add(p, -e * far + nrm * w)), tuple(np.add(p, -e * far - nrm * w)),
                    tuple(np.add(q, e * far - nrm * w)), tuple(np.add(q, e * far + nrm * w))]
            poly = _clip(poly, 0.0, 1.0, -self.top)                                   # over the bottom chord
            poly = _clip(poly, t, -1.0, self.za - dv)                                 # under the top chords
            poly = _clip(poly, -t, -1.0, self.zb + span * t - dv)
            for end in (p, q):                     # mitred against the other webs at the same joint
                key = (round(end[0], 6), round(end[1], 6))
                mine = e if end is p else -e
                for j in self.nodes[key]:
                    if j == k:
                        continue
                    op, oq = webs[j]
                    other = np.subtract(oq, op)
                    other /= np.linalg.norm(other)
                    if (round(oq[0], 6), round(oq[1], 6)) == key:
                        other = -other
                    d = mine - other
                    if np.linalg.norm(d) < 1e-9:
                        continue
                    poly = _clip(poly, d[0], d[1], -(d[0] * end[0] + d[1] * end[1]))
            if len(poly) >= 3 and abs(_area(poly)) > 1e-6:
                upright = abs(e[0]) < 1e-6
                self.pieces.append(("truss post" if upright else "truss diagonal", poly, 0.0, self.width))
        self.web_axes = webs

    def _plates(self):
        thick, reach = PLATES[self.joints]
        joints = {}
        # every joint, to keep each plate short of the next one along its piece
        ends = [np.array(x) for x in {(round(q[0], 9), round(q[1], 9)) for w in self.web_axes for q in w}]
        ends += [np.array([u, self.chord_axis]) for u in self.heel_nodes]
        ends.append(np.array([self.apex, self.z_axis(self.apex)]))

        def room(node, d):
            """How far the next joint is along d."""
            best = np.inf
            for q in ends:
                v = q - node
                along = float(np.dot(v, d))
                if along > 1e-6 and abs(float(v[0] * d[1] - v[1] * d[0])) < 1e-6:
                    best = min(best, along)
            return best

        def add(node, direction, depth):
            d = np.asarray(direction, float)
            d = d / np.linalg.norm(d)
            heel = any(abs(node[0] - u) < 1e-6 and abs(node[1] - self.chord_axis) < 1e-6 for u in self.heel_nodes)
            far = min(reach * (1.6 if heel else 1.0), 0.45 * room(np.asarray(node, float), d))
            joints.setdefault((round(node[0], 6), round(node[1], 6)), []).append((d, depth, far))
        ua, ub = self.heel_nodes
        m = self.apex
        sa = np.array([1.0, self.tan]) / math.hypot(1.0, self.tan)
        sb = np.array([-1.0, self.tan]) / math.hypot(1.0, self.tan)
        add((ua, self.chord_axis), (1, 0), self.bottom)
        add((ua, self.chord_axis), sa, self.depth)
        add((ub, self.chord_axis), (-1, 0), self.bottom)
        add((ub, self.chord_axis), sb, self.depth)
        add((m, self.z_axis(m)), -sa, self.depth)
        add((m, self.z_axis(m)), -sb, self.depth)
        for p, q in self.web_axes:
            e = np.subtract(q, p)
            e /= np.linalg.norm(e)
            add(p, e, self.web)
            add(q, -e, self.web)
            for end in (p, q):
                key = (round(end[0], 6), round(end[1], 6))
                if abs(end[1] - self.chord_axis) < 1e-6:          # on the bottom chord: both ways along it
                    if not any(abs(abs(d[0]) - 1) < 1e-9 and abs(d[1]) < 1e-9 for d, _, _ in joints[key]):
                        add(end, (1, 0), self.bottom)
                        add(end, (-1, 0), self.bottom)
                elif abs(end[0] - m) > 1e-6:                       # on a top chord: both ways along it
                    s = sa if end[0] < m else sb
                    if not any(abs(abs(float(np.dot(d, s))) - 1) < 1e-9 for d, _, _ in joints[key]):
                        add(end, s, self.depth)
                        add(end, -s, self.depth)
        t, span = self.tan, self.span
        self.plates = []
        made = []
        for key, members in joints.items():
            node = np.array(key)
            pts = []
            for d, depth, far in members:
                n = np.array([-d[1], d[0]])
                for a in (0.0, far):
                    for w in (-depth / 2, depth / 2):
                        pts.append(tuple(node + d * a + n * w))
            poly = _hull(pts)
            poly = _clip(poly, t, -1.0, self.za)                   # under the top of the roof
            poly = _clip(poly, -t, -1.0, self.zb + span * t)
            poly = _clip(poly, 0.0, 1.0, -self.height)             # over the walls
            poly = _clip(poly, 1.0, 0.0, -self.heel_a)             # between the outer faces of the walls
            poly = _clip(poly, -1.0, 0.0, self.heel_b)
            if len(poly) >= 3 and abs(_area(poly)) > 1e-6:
                made.append((node, poly))
        # two plates that would lap (joints close together, on a short or flat truss): each cut back halfway
        for i, (node, poly) in enumerate(made):
            for j, (other, theirs) in enumerate(made):
                if i == j or len(poly) < 3:
                    continue
                lap = poly
                for k in range(len(theirs)):
                    p0, p1 = np.asarray(theirs[k]), np.asarray(theirs[(k + 1) % len(theirs)])
                    d = (p1 - p0) * (1 if _area(theirs) > 0 else -1)
                    lap = _clip(lap, -d[1], d[0], d[1] * p0[0] - d[0] * p0[1])
                    if len(lap) < 3:
                        break
                if len(lap) < 3 or abs(_area(lap)) < 1e-8:
                    continue
                e = node - other
                e = e / np.linalg.norm(e)
                mid = (node + other) / 2
                poly = _clip(poly, e[0], e[1], -float(np.dot(mid, e)) - 0.0015)
            made[i] = (node, poly)
        kind = "gusset plate" if self.joints == "gusset plates" else "nail plate"
        for node, poly in made:
            if len(poly) >= 3 and abs(_area(poly)) > 1e-6:
                for side in self.faces:
                    self.pieces.append((kind, poly, side * (self.width / 2 + thick / 2), thick))
        self.thickness = thick

    def bodies(self, number):
        """The pieces, in 3D: (kind, length, centre, along, across, sizes, info), with their profile kept."""
        out = []
        for kind, poly, offset, width in self.pieces:
            body = prism(self.origin + self.across * offset, self.g, poly, width, None)
            q = np.asarray(poly)
            if kind in ("truss post", "truss diagonal"):
                e = np.subtract(*[np.asarray(x) for x in self._axis_of(q)])
            elif kind == "bottom chord":
                e = np.array([1.0, 0.0])
            elif kind == "top chord":
                e = np.array([1.0, self.tan]) if q[:, 0].mean() < self.apex else np.array([-1.0, self.tan])
            else:
                e = np.array([1.0, 0.0])
            e = e / np.linalg.norm(e)
            proj = q @ e
            lo, hi = q[np.argmin(proj)], q[np.argmax(proj)]
            centre = q.mean(axis=0)
            a2 = centre + e * (proj.min() - centre @ e)
            b2 = centre + e * (proj.max() - centre @ e)
            if np.linalg.norm(b2 - a2) < 1e-9:
                continue

            def to3(x):
                xy = self.origin + self.g * x[0] + self.across * offset
                return np.r_[xy, x[1]]
            n2 = np.array([-e[1], e[0]])
            deep = float(np.ptp(q @ n2))
            piece = _piece(kind, body, (to3(a2), to3(b2)), width, deep, cut=(), truss=number,
                           profile=[tuple(map(float, x)) for x in poly], side=float(np.sign(offset)))
            out.append(piece)
        return out

    @staticmethod
    def _axis_of(q):
        """The two far ends of a web's profile, along its length."""
        d = q[:, None, :] - q[None, :, :]
        i, j = np.unravel_index(np.argmax((d ** 2).sum(-1)), (len(q), len(q)))
        return q[j], q[i]

    def slab(self):
        """Where the truss stands, across: from its plane, the half thickness on each side (plates included)."""
        lo = -self.width / 2 - (self.thickness if -1 in self.faces else 0.0)
        hi = self.width / 2 + (self.thickness if 1 in self.faces else 0.0)
        return lo, hi


# --- The roof ------------------------------------------------------------------------------------------------------

def depth_of(p, pitch, overhang, gables, wall_depth, depths) -> float:
    """The depth of the chords: each top chord is held in its middle, so half the length of a rafter counts; the
    depth of the studs while it is enough."""
    half = rafters.longest(p, pitch, overhang, gables) / 2
    if half / rafters.RAFTER_SPAN <= wall_depth + 1e-9:
        return wall_depth
    return rafters._depth_for(half, depths)


def build(plan, pitch, height, overhang, gables, spacing, width, wall_depth, depths, depth=None, kind="Fink",
          joints="gusset plates", openings=()) -> rafters.Rafters:
    p = roof.clean(plan)
    b = float(width)
    d = float(depth) if depth else depth_of(p, pitch, overhang, gables, wall_depth, depths)
    bottom = d
    web = wall_depth
    tan = math.tan(math.radians(pitch))
    # The rafters as if the walls were a bottom chord higher: the trusses take the place of the common ones.
    r = rafters.build(p, pitch, height + bottom, overhang, gables, spacing, b, wall_depth, depths, d, "none",
                      studs=False, openings=openings)
    thick = PLATES[joints][0]
    trusses = []
    used = set()
    for pair in r.pairs:
        (sa, ga, za, ha, ia), (sb, gb, zb, hb, ib) = pair
        if ha is None or hb is None:
            continue
        span = float(np.dot(sb - sa, ga))
        trusses.append(dict(origin=sa, g=ga, za=za, zb=zb, span=span, ha=ha, hb=hb, ids=(ia, ib), faces=(-1, 1)))
    girders = _girders(r, trusses, b, thick)
    for t in girders:                                  # a truss too close to a girder truss is left out
        trusses = [x for x in trusses if not _close(x, t, b + 2 * thick + rafters.NARROW)]
    trusses += girders
    trusses = _apart(trusses, b + 2 * thick + 0.003, girders)
    for t in trusses:
        used.update(t["ids"])
    out = rafters.Rafters(shape=r.shape, depth=d, deeper=r.deeper, members=r.members, cuts=r.cuts)
    out.gables = r.gables
    built = []
    for k, t in enumerate(trusses):
        built.append(Truss(t["origin"], t["g"], t["za"], t["zb"], t["span"], t["ha"], t["hb"], height, bottom, d,
                           web, tan, b, kind, joints, t["faces"]))
    out.trusses = built
    # What is left of the rafters: not the ones the trusses replace, nor any in the way of a truss.
    keep = []
    for piece in r.pieces:
        info = piece[6]
        if id(info) in used or piece[0] == "ridge":
            continue
        if piece[0] in ("common rafter", "jack rafter", "valley jack", "cripple jack", "verge rafter", "hip",
                        "valley") and any(_hits(piece, t) for t in built):
            continue
        keep.append(piece)
    for piece in keep:                 # the framing of an opening cannot go through a truss
        if piece[0] in ("trimmer rafter", "roof header") and any(_hits(piece, t) for t in built):
            raise ShapeError(tr("A skylight or a dormer is in the way of a truss (the one that carries the hips at a "
                                "hipped end): move it along the eaves."))
    out.glass = r.glass
    if girders:                        # the hips hang on the girder trusses
        for piece in keep:
            if piece[0] == "hip":
                piece[6]["hangers"] = [("skewed hanger", b, piece[5][2])]
    out.holes = r.holes
    out.pieces = keep
    out.pieces += _ridges(r, built, keep, b, tan)
    for k, t in enumerate(built):
        out.pieces += t.bodies(k + 1)
    out.pieces += _raised_plates(p, built, keep, height, bottom, wall_depth, b)
    out.axes = [(x[0], *x[6]["axis"]) for x in out.pieces if x[0] not in ("gusset plate", "nail plate")]
    return out


def _strip(t, half):
    """The plan of a truss, eaves to eaves, as wide as half on each side."""
    o, g = np.asarray(t["origin"], float), np.asarray(t["g"], float)
    n = _left(g)
    e = o + g * t["span"]
    return [tuple(o - n * half), tuple(e - n * half), tuple(e + n * half), tuple(o + n * half)]


def _apart(trusses, wide, first) -> list:
    """No two trusses in each other's way (where two slopes of a plan come close or cross): the girders first, then
    the longest; a truss in the way of one kept is left out, and its rafters stay."""
    order = [t for t in trusses if any(t is x for x in first)] + \
        sorted((t for t in trusses if not any(t is x for x in first)), key=lambda t: -t["span"])
    kept = []
    for t in order:
        mine = _strip(t, wide / 2)
        clear = True
        for k in kept:
            poly = mine
            other = _strip(k, wide / 2)
            for j in range(4):
                p0, p1 = np.asarray(other[j]), np.asarray(other[(j + 1) % 4])
                d = p1 - p0
                # keep the side of the edge where the other strip is (it goes round anticlockwise)
                poly = _clip(poly, -d[1], d[0], -(-d[1] * p0[0] + d[0] * p0[1]))
                if len(poly) < 3:
                    break
            if len(poly) >= 3 and abs(_area(poly)) > 1e-6:
                clear = False
                break
        if clear:
            kept.append(t)
    return kept


def _close(a, b, gap) -> bool:
    """Two trusses in parallel planes closer than gap."""
    if abs(_cross(a["g"], b["g"])) > 1e-6:
        return False
    return abs(float(np.dot(np.asarray(b["origin"]) - a["origin"], _left(a["g"])))) < gap


#: A ridge shorter than this has no girder truss at its ends: there is no room for two.
SHORT_RIDGE = 1.2


def _girders(r, trusses, b, thick) -> list:
    """A truss at each end of a ridge where hips meet (and no other ridge goes on): it carries them. Its plates on
    the inner side only; its outer face just off the hips."""
    out = []
    hips = [m for m in r.members if m[0] == "hip"]
    ridges = [m for m in r.members if m[0] == "ridge"]
    hip_pieces = r.of("hip")
    for ridge in ridges:
        _, a, c = ridge
        along = (c[:2] - a[:2]) / np.linalg.norm(c[:2] - a[:2])
        mine = [t for t in trusses if abs(abs(float(np.dot(t["g"], along)))) < 1e-6 and
                rafters._segment_distance(t["origin"] + t["g"] * (t["span"] / 2), a[:2], c[:2]) < 1e-3]
        if not mine or float(np.linalg.norm(c[:2] - a[:2])) < SHORT_RIDGE:
            continue                                   # (a ridge almost a point: the hips meet on the truss there)
        for end, inward in ((a, along), (c, -along)):
            if not any(np.linalg.norm(h[1][:2] - end[:2]) < 1e-6 or np.linalg.norm(h[2][:2] - end[:2]) < 1e-6
                       for h in hips):
                continue
            if any(o is not ridge and rafters._segment_distance(end[:2], o[1][:2], o[2][:2]) < 1e-6
                   for o in ridges):
                continue
            reach = 0.0
            for h in hip_pieces:                       # the hips that meet here: how far their ends reach past it
                ends = [np.asarray(x, float)[:2] for x in h[6]["axis"]]
                if min(np.linalg.norm(x - end[:2]) for x in ends) > 0.3:
                    continue
                q = h[6]["body"][0][:, :2]
                past = (q - end[:2]) @ inward
                past = past[past < 0.5]
                if past.size:
                    reach = max(reach, float(past.max()))
            centre = end[:2] + inward * (max(reach, 0.0) + 1e-3 + b / 2)
            length = float(np.linalg.norm(c[:2] - a[:2]))
            if float(np.dot(centre - end[:2], inward)) > length / 2 + 1e-6:
                continue                               # a ridge too short for a girder truss at each end
            near = min(mine, key=lambda t: abs(float(np.dot(np.asarray(t["origin"]) - centre, along))))
            shift = float(np.dot(centre - near["origin"], along))
            g = near["origin"]
            side = 1 if float(np.dot(_left(near["g"]), inward)) > 0 else -1
            out.append(dict(near, origin=g + along * shift, ids=(), faces=(side,)))
    return out


def _hits(piece, truss) -> bool:
    """A rafter, a hip or a valley in the way of a truss (with its plates)."""
    q = piece[6]["body"][0]
    rel = q[:, :2] - truss.origin
    w = rel @ truss.across
    lo, hi = truss.slab()
    if w.max() <= lo + 1e-3 or w.min() >= hi - 1e-3:
        return False
    u = rel @ truss.g
    if u.max() <= 1e-3 or u.min() >= truss.span - 1e-3:
        return False
    return True


def _ridges(r, built, keep, b, tan) -> list:
    """The ridge, only where rafters or valleys still bear on it: between the trusses, its ends against their sides
    (plates included)."""
    out = []
    for i, member in enumerate(r.members):
        kind, a, c = member
        if kind != "ridge":
            continue
        along = (c[:2] - a[:2]) / np.linalg.norm(c[:2] - a[:2])
        length = float(np.linalg.norm(c[:2] - a[:2]))
        (u0, k0, *e0), (u1, k1, *e1) = [tuple(x) for x in r.cuts[i]]
        stops = []
        for t in built:                                # every truss it passes through, plates included
            lo, hi = t.slab()
            o = np.asarray(t.origin, float)
            u_lo, u_hi = -1.0, length + 1.0
            for nrm, c0 in ((t.g, float(np.dot(o, t.g))), (-t.g, -float(np.dot(o, t.g)) - t.span),
                            (t.across, float(np.dot(o, t.across)) + lo), (-t.across, -float(np.dot(o, t.across)) - hi)):
                # inside where nrm·x ≥ c0 along a + along·u
                f0 = float(np.dot(nrm, a[:2])) - c0
                df = float(np.dot(nrm, along))
                if abs(df) < 1e-12:
                    if f0 < 0:
                        u_lo, u_hi = 1.0, 0.0
                    continue
                u = -f0 / df
                if df > 0:
                    u_lo = max(u_lo, u)
                else:
                    u_hi = min(u_hi, u)
            if u_hi > u_lo + 1e-6 and u_hi > -1.0 + 1e-9:
                stops.append([u_lo, u_hi])
        bear = []
        for piece in keep:
            if piece[0] in ("common rafter", "valley jack", "verge rafter", "jack rafter", "cripple jack"):
                ax = piece[6]["axis"]
                upper = ax[0] if ax[0][2] > ax[1][2] else ax[1]
                if rafters._segment_distance(upper[:2], a[:2] - along * b, c[:2] + along * b) < b + 0.01:
                    bear.append(float(np.dot(upper[:2] - a[:2], along)))
            elif piece[0] == "valley":
                for x in piece[6]["axis"]:
                    if rafters._segment_distance(x[:2], a[:2], c[:2]) < b:
                        bear.append(float(np.dot(x[:2] - a[:2], along)))
        if not stops:
            if bear:
                out.append(_ridge_piece(r, i, r.cuts[i], b, tan))
            continue
        spans = set()
        for at in bear:
            below = [s[1] for s in stops if s[1] <= at + 1e-9]
            above = [s[0] for s in stops if s[0] >= at - 1e-9]
            lo = max(below) if below else None
            hi = min(above) if above else None
            spans.add((lo, hi))
        for lo, hi in sorted(spans, key=lambda x: (x[0] is not None, x[0] or 0)):
            start = r.cuts[i][0] if lo is None else (lo, 0.0)
            end = r.cuts[i][1] if hi is None else (hi, 0.0)
            if end[0] - start[0] < rafters.SHORTEST:
                continue
            out.append(_ridge_piece(r, i, [start, end], b, tan))
    return out


def _ridge_piece(r, i, cuts, b, tan):
    piece = rafters.member_piece(r.members[i], [tuple(x) for x in cuts], r.shape, b, r.deeper, tan)
    piece[6]["member"] = i
    return piece


def _block(poly, z0, z1):
    """A body of a convex polygon in plan, from z0 up to z1."""
    q = [tuple(map(float, x)) for x in poly]
    if _area(q) < 0:
        q = q[::-1]
    n = len(q)
    points = np.array([(x, y, z0) for x, y in q] + [(x, y, z1) for x, y in q])
    faces = [(0, k + 1, k) for k in range(1, n - 1)] + [(n, n + k, n + k + 1) for k in range(1, n - 1)]
    for k in range(n):
        j = (k + 1) % n
        faces += [(k, j, n + j), (k, n + j, n + k)]
    return points, np.array(faces)


def _raised_plates(p, built, keep, height, bottom, wall_depth, b) -> list:
    """Along the walls, where rafters sit: a raised plate as high as the bottom chords, between the trusses, mitred
    at the corners of the walls."""
    out = []
    top = height + bottom
    seats = []
    for piece in keep:
        if piece[0] in ("common rafter", "jack rafter", "valley jack", "verge rafter", "cripple jack",
                        "trimmer rafter"):
            q = piece[6]["body"][0]
            at = q[np.abs(q[:, 2] - top) < 1e-6]
            if len(at):
                seats.append(at[:, :2])
    for a, d, length, quad in rafters.wall_bands(p, wall_depth):
        if any(abs(_cross(t.g, d)) < 1e-6 and
               abs(float(np.dot(t.origin - a, _left(d)))) < wall_depth / 2 + max(-t.slab()[0], t.slab()[1])
               for t in built):
            continue                                           # a truss on this wall: its bottom chord is the plate
        pieces = [[tuple(x) for x in quad]]
        for t in built:
            lo, hi = t.slab()
            nt = _left(t.g)
            # only a truss that passes over this wall
            ends = [t.origin + t.g * (t.heel_a - wall_depth), t.origin + t.g * (t.heel_b + wall_depth)]
            if not _crosses(ends, quad):
                continue
            c = float(np.dot(t.origin, nt))
            cut = []
            for poly in pieces:
                below = _clip(poly, -nt[0], -nt[1], c + lo - 0.003)          # n·x ≤ c + lo − 3 mm
                above = _clip(poly, nt[0], nt[1], -(c + hi + 0.003))         # n·x ≥ c + hi + 3 mm
                cut += [x for x in (below, above) if len(x) >= 3 and abs(_area(x)) > 1e-6]
            pieces = cut
        for poly in pieces:
            along_ = [float(np.dot(np.asarray(x) - a, d)) for x in poly]
            if max(along_) - min(along_) < rafters.SHORTEST:
                continue
            if not any(_inside(x, poly) for q in seats for x in q):
                continue
            body = _block(poly, height, top)
            s0, s1 = min(along_), max(along_)
            axis = (np.r_[a + d * s0, height + bottom / 2], np.r_[a + d * s1, height + bottom / 2])
            out.append(_piece("raised plate", body, axis, wall_depth, bottom, cut=()))
    return out


def _inside(x, poly) -> bool:
    """A point in a convex polygon, or on its edge."""
    sign = 0
    n = len(poly)
    for k in range(n):
        p0, p1 = np.asarray(poly[k]), np.asarray(poly[(k + 1) % n])
        c = _cross(p1 - p0, np.asarray(x) - p0)
        if abs(c) < 1e-9:
            continue
        if sign == 0:
            sign = 1 if c > 0 else -1
        elif (c > 0) != (sign > 0):
            return False
    return True


def _crosses(seg, poly) -> bool:
    """A segment passes through a convex polygon."""
    a, c = np.asarray(seg[0]), np.asarray(seg[1])
    if _inside(a, poly) or _inside(c, poly):
        return True
    n = len(poly)
    for k in range(n):
        p0, p1 = np.asarray(poly[k]), np.asarray(poly[(k + 1) % n])
        d1, d2 = _cross(c - a, p0 - a), _cross(c - a, p1 - a)
        d3, d4 = _cross(p1 - p0, a - p0), _cross(p1 - p0, c - p0)
        if d1 * d2 <= 0 and d3 * d4 <= 0:
            return True
    return False