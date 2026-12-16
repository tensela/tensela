"""Cross-laminated timber (CLT): walls on a plan, a slab on top of them and the slopes of a roof, each one cut into
panels that can be carried on a lorry. A wall is one panel from end to end if it fits, else as few equal ones as it
takes, their joints kept off the openings; a slab or a slope is cut into strips as wide as a panel can be, side by
side, each one as long as the span (and cut again if it is longer than a panel). The openings and the holes are cut
out of the panels. Each panel is a flat outline (with its holes) in its own plane, and a thickness."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from tensela.data import ShapeError
from tensela.language import tr
from tensela.strokes import text_width

from . import frame

#: How far a joint between two wall panels keeps from the side of an opening, for the lintel to bear on the panel.
MARGIN = 0.3
#: Smaller pieces than this (in m²) are left out: slivers of the strips at the corners of a plan.
SLIVER = 0.01
#: More panels than these are too many to draw at once.
MOST_PANELS = 2000
_MM = 1000.0


def layers(thickness: float) -> int:
    """How many layers a panel of this thickness usually has: 3 up to 120 mm, 5 up to 200 mm, 7 above."""
    return 3 if thickness <= 0.12 + 1e-9 else 5 if thickness <= 0.2 + 1e-9 else 7


@dataclass
class Panel:
    name: str
    kind: str                       # "wall panel", "slab panel", "roof panel"
    origin: np.ndarray              # its plane: origin + x·u + y·v
    u: np.ndarray
    v: np.ndarray
    rings: list                     # its outline, then its holes, in (x, y) of its plane
    low: float                      # its two faces, along the normal u × v
    high: float

    @property
    def normal(self) -> np.ndarray:
        return np.cross(self.u, self.v)

    @property
    def thickness(self) -> float:
        return self.high - self.low

    @property
    def area(self) -> float:
        return float(sum(_area(r) for r in self.rings))

    @property
    def volume(self) -> float:
        return self.area * self.thickness

    @property
    def size(self) -> tuple[float, float]:
        q = self.rings[0]
        return float(np.ptp(q[:, 0])), float(np.ptp(q[:, 1]))

    def points(self, ring: np.ndarray, at: float) -> np.ndarray:
        return self.origin + ring[:, :1] * self.u + ring[:, 1:2] * self.v + at * self.normal


@dataclass
class CLT:
    panels: list = field(default_factory=list)
    joints: list = field(default_factory=list)      # (start, end): where two panels meet

    def of(self, *kinds):
        return [p for p in self.panels if p.kind in kinds]


def _area(r: np.ndarray) -> float:
    return 0.5 * float(np.sum(r[:, 0] * np.roll(r[:, 1], -1) - np.roll(r[:, 0], -1) * r[:, 1]))


def _section(rings):
    from manifold3d import CrossSection, FillRule
    return CrossSection([np.asarray(r, float) for r in rings], FillRule.Positive)


def _rect(x0, x1, y0, y1):
    from manifold3d import CrossSection
    return CrossSection([np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], float)])


def _parts(cs) -> list[list[np.ndarray]]:
    """Each separate region of a cross-section: its outline (anticlockwise), then its holes (clockwise)."""
    out = []
    for part in cs.decompose():
        rings = [np.asarray(r, float) for r in part.to_polygons() if len(r) >= 3]
        if not rings:
            continue
        rings.sort(key=lambda r: -abs(_area(r)))
        if sum(_area(r) for r in rings) < SLIVER:
            continue
        rings = [r if (_area(r) > 0) == (k == 0) else r[::-1] for k, r in enumerate(rings)]
        out.append(rings)
    return out


def _even(lo: float, hi: float, most: float) -> list[float]:
    """The cuts of lo..hi in as few equal parts as keep each one no longer than `most`."""
    n = max(1, math.ceil((hi - lo) / most - 1e-9))
    return [lo + k * (hi - lo) / n for k in range(1, n)]


# --- The walls ----------------------------------------------------------------------------------------------------

def wall_joints(s0: float, s1: float, longest: float, openings) -> list[float]:
    """Where a wall is cut into panels: as few equal ones as fit in `longest`, each joint moved off an opening (at
    least MARGIN from its sides) if it fell on one."""
    zones = sorted((o.u0 - MARGIN, o.u1 + MARGIN) for o in openings)
    out, start = [], s0
    for target in _even(s0, s1, longest):
        if target <= start + 1e-9:
            continue
        place = target
        for z0, z1 in zones:
            if z0 < place < z1:
                left, right = z0, z1
                ok = [p for p in (left, right) if start + MARGIN <= p <= start + longest + 1e-9
                      and p <= s1 - MARGIN and not any(a < p < b for a, b in zones)]
                if not ok:
                    raise ShapeError(tr("A wall cannot be cut into CLT panels of up to {length} m: an opening is in "
                                        "the way. Longer panels.").format(length=f"{longest:.2f}"))
                place = min(ok, key=lambda p: abs(p - target))
        out.append(place)
        start = place
    if s1 - start > longest + 1e-9:
        raise ShapeError(tr("A wall cannot be cut into CLT panels of up to {length} m: an opening is in the way. "
                            "Longer panels.").format(length=f"{longest:.2f}"))
    return out


def walls(clt: CLT, walls_: list, placed: dict, height: float, thickness: float, longest: float) -> None:
    """A panel for each stretch of each wall, standing on its axis, from its foot to `height`, its openings cut out."""
    up = np.array([0.0, 0.0, 1.0])
    for i, w in enumerate(walls_):
        s0, s1 = w.reach("main")
        openings = placed.get(i, ())
        cuts = wall_joints(s0, s1, longest, openings)
        u = np.r_[w.d, 0.0]
        origin = np.r_[w.a, w.z]
        holes = [_rect(o.u0, o.u1, o.sill, o.top) for o in openings]
        for p0, p1 in zip([s0, *cuts], [*cuts, s1]):
            region = _rect(p0, p1, 0.0, height)
            for h in holes:
                region = region - h
            for rings in _parts(region):
                clt.panels.append(Panel("", "wall panel", origin, u, up, rings, -thickness / 2, thickness / 2))
        for c in cuts:
            clt.joints.append((np.r_[w.a + c * w.d, w.z], np.r_[w.a + c * w.d, w.z + height]))


# --- The slab and the roof: in strips ---------------------------------------------------------------------------------

def strips(clt: CLT, kind: str, region, origin, u, v, low, high, width: float, longest: float) -> None:
    """A region of a plane (x along u, y along v) in strips along v, each as wide as `width` can be (all alike), each
    cut again across if it is longer than `longest`; and the joints between them."""
    if region.is_empty():
        return
    x_lo, y_lo, x_hi, y_hi = region.bounds()
    xs = _even(x_lo, x_hi, width)
    edges = [x_lo, *xs, x_hi]
    n = np.cross(u, v)

    def at(x, y):
        return origin + x * u + y * v + high * n

    for x0, x1 in zip(edges[:-1], edges[1:]):
        for rings in _parts(region ^ _rect(x0, x1, y_lo - 1, y_hi + 1)):
            outline = rings[0]
            ys = _even(float(outline[:, 1].min()), float(outline[:, 1].max()), longest)
            piece = _section(rings)
            bands = [float(outline[:, 1].min()), *ys, float(outline[:, 1].max())]
            for y0, y1 in zip(bands[:-1], bands[1:]):
                for part in _parts(piece ^ _rect(x0 - 1, x1 + 1, y0, y1)):
                    clt.panels.append(Panel("", kind, origin, u, v, part, low, high))
            for y in ys:
                for a, b in _crossing(piece, y, along_x=True):
                    clt.joints.append((at(a, y), at(b, y)))
    for x in xs:
        for a, b in _crossing(region, x, along_x=False):
            clt.joints.append((at(x, a), at(x, b)))


def _crossing(cs, value: float, along_x: bool) -> list[tuple[float, float]]:
    """Where the line y = value (along_x) or x = value crosses a region: its stretches inside."""
    x_lo, y_lo, x_hi, y_hi = cs.bounds()
    e = 1e-4
    cut = _rect(x_lo - 1, x_hi + 1, value - e, value + e) if along_x else _rect(value - e, value + e, y_lo - 1, y_hi + 1)
    out = []
    for part in (cs ^ cut).decompose():
        a0, b0, a1, b1 = part.bounds()
        out.append((a0, a1) if along_x else (b0, b1))
    return out


def slab(clt: CLT, outline: np.ndarray, holes: list, level: float, thickness: float, width: float,
         longest: float, shortest: bool, out: float) -> None:
    """The slab on a closed plan, to `out` past it (the outer face of the walls), at `level`: in strips across the
    shortest span (or the longest)."""
    from manifold3d import JoinType
    p = np.asarray(outline, float)[:, :2]
    edges = np.roll(p, -1, axis=0) - p
    lengths = np.linalg.norm(edges, axis=1)
    x_dir = edges[int(np.argmax(lengths))] / lengths.max()
    y_dir = np.array([-x_dir[1], x_dir[0]])
    origin2 = p[0]
    local = np.c_[(p - origin2) @ x_dir, (p - origin2) @ y_dir]
    if _area(local) < 0:
        local = local[::-1]
    region = _section([local])
    if out > 0:
        region = region.offset(out, JoinType.Miter)
    for h in holes:
        q = np.asarray(h, float)[:, :2]
        q = np.c_[(q - origin2) @ x_dir, (q - origin2) @ y_dir]
        region = region - _section([q if _area(q) > 0 else q[::-1]])
    x_lo, y_lo, x_hi, y_hi = region.bounds()
    # Strips across the span: their length along it. «shortest»: the span is the shorter extent.
    span_along_y = (y_hi - y_lo <= x_hi - x_lo) == shortest
    u2, v2 = (x_dir, y_dir) if span_along_y else (y_dir, -x_dir)
    if not span_along_y:
        region = region.transform(np.array([[0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]]))
    strips(clt, "slab panel", region, np.r_[origin2, level], np.r_[u2, 0.0], np.r_[v2, 0.0], 0.0, thickness,
           width, longest)


def roof(clt: CLT, points: np.ndarray, faces, thickness: float, width: float, longest: float) -> None:
    """The flat faces of a mesh, those in one plane joined: each plane a slope, in strips running down it, the panels
    on top of the face (on the side it looks to, upwards if it slopes)."""
    groups: dict = {}
    for face in faces:
        q = points[list(face)]
        if len(q) < 3:
            continue
        n = np.zeros(3)
        for a, b in zip(q, np.roll(q, -1, axis=0)):          # Newell's normal
            n += np.array([(a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1])])
        size = np.linalg.norm(n)
        if size < 1e-12:
            continue
        n = n / size
        if n[2] < -1e-6:
            n = -n
        d = float(n @ q.mean(axis=0))
        key = (*np.round(n, 3), round(d, 3))
        groups.setdefault(key, (n, d, []))[2].append(q)
    for n, d, polys in groups.values():
        if abs(n[2]) > 1 - 1e-6:
            u = np.array([1.0, 0.0, 0.0])
        else:
            u = np.cross([0.0, 0.0, 1.0], n)
            u /= np.linalg.norm(u)
        v = np.cross(n, u)
        origin = n * d
        region = None
        for q in polys:
            flat = np.c_[(q - origin) @ u, (q - origin) @ v]
            one = _section([flat if _area(flat) > 0 else flat[::-1]])
            region = one if region is None else region + one
        strips(clt, "roof panel", region, origin, u, v, 0.0, thickness, width, longest)


def name(clt: CLT) -> None:
    """P1, P2…: the walls first, then the slab, then the roof."""
    order = {"wall panel": 0, "slab panel": 1, "roof panel": 2}
    for k, p in enumerate(sorted(clt.panels, key=lambda p: order[p.kind])):
        p.name = f"P{k + 1}"
    clt.panels.sort(key=lambda p: int(p.name[1:]))
    if len(clt.panels) > MOST_PANELS:
        raise ShapeError(tr("That is too many panels to draw at once: wider or longer panels, or a smaller plan."))


# --- To draw them ---------------------------------------------------------------------------------------------------

def bodies(panels: list) -> tuple[np.ndarray, list]:
    """Each panel with its thickness: its two faces triangulated in its plane, and its edges round each contour."""
    from manifold3d import triangulate
    vertices, faces = [], []
    count = 0
    for p in panels:
        solid = np.vstack(p.rings)
        m = len(solid)
        vertices += [p.points(solid, p.low), p.points(solid, p.high)]
        tris = np.asarray(triangulate([r * _MM for r in p.rings]), dtype=np.int64)
        faces += [tuple(count + m + i for i in t) for t in tris]
        faces += [tuple(count + i for i in t[::-1]) for t in tris]
        offset = 0
        for r in p.rings:
            k = len(r)
            faces += [(count + offset + i, count + offset + (i + 1) % k, count + m + offset + (i + 1) % k,
                       count + m + offset + i) for i in range(k)]
            offset += k
        count += 2 * m
    if not vertices:
        return np.zeros((0, 3)), []
    return np.vstack(vertices), faces


def outlines(clt: CLT, label) -> list[np.ndarray]:
    """Each panel flat on the ground beside the building, in rows: its outline and its holes, its name, and its
    length × width × thickness in centimetres above. The lines, in 2D."""
    lines = []
    if not clt.panels:
        return lines
    every = np.vstack([p.points(r, 0.0) for p in clt.panels for r in p.rings])
    x0, y0 = float(every[:, 0].max()) + 2.0, float(every[:, 1].max())
    x, base, row_height = x0, y0, 0.0
    for p in clt.panels:
        q = p.rings[0]
        lo = q.min(axis=0)
        w, h = np.ptp(q, axis=0)
        if x > x0 and x + w > x0 + 30.0:
            x, base, row_height = x0, base - row_height - 1.2, 0.0
        for r in p.rings:
            flat = r - lo + [x, base - h]
            lines.append(np.vstack([flat, flat[:1]]))
        text = f"{p.name}  {round(w * 100)} x {round(h * 100)} x {round(p.thickness * 100)}"
        size = min(0.16, 0.16 * w / max(text_width(text, 0.16), 1e-9))       # as wide as the panel, at most
        lines += label(text, size, x + w / 2, base + 0.1 + size)
        x += w + 0.8
        row_height = max(row_height, h + 0.6)
    return lines


__all__ = ["CLT", "Panel", "bodies", "layers", "name", "outlines", "roof", "slab", "strips", "walls",
           "wall_joints", "frame"]
