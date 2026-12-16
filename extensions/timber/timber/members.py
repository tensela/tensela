"""The pieces of one wall, in its own plane: along its axis (u, from its first point) and up (z, from its foot). The
studs and plates, the framing around each opening (king and jack studs, the header, the sill, the short studs above
and below), the blocking between studs, the sheathing in whole sheets cut around the openings, and the workshop
panels the wall is split into, each piece in one of them."""
from __future__ import annotations

from dataclasses import dataclass

from tensela.data import ShapeError
from tensela.language import tr

from . import frame, system

#: The depth of a header, by the width of its opening: the smallest one of these that is at least an eighth of it.
HEADERS = (0.145, 0.195, 0.245, 0.295)


@dataclass
class Member:
    kind: str
    u0: float
    u1: float
    z0: float
    z1: float
    panel: int = 0
    sheet: int = -1                 # the whole sheet a piece of sheathing is cut from (in its wall)

    @property
    def upright(self) -> bool:
        return self.kind.endswith("stud")


@dataclass
class Opening:
    u: float                        # its middle, along the axis of its wall
    width: float
    height: float
    sill: float                     # 0: a door

    @property
    def u0(self) -> float:
        return self.u - self.width / 2

    @property
    def u1(self) -> float:
        return self.u + self.width / 2

    @property
    def top(self) -> float:
        return self.sill + self.height

    def header(self) -> float:
        return next((h for h in HEADERS if h >= self.width / 8 - 1e-9), HEADERS[-1])


@dataclass
class WallPieces:
    members: list
    panels: list                    # (from, to) along the axis, each workshop panel
    studs: list                     # the centres of its full-height studs (where joints can go)


def pieces(wall: frame.Wall, b: float, depth: float, height: float, spacing: float, longest: float,
           openings=(), blocking=True, panel=None, sheet=None) -> WallPieces:
    """The pieces of `wall`: its studs (b along it, `depth` across), its plates, its openings framed, its blocking (a
    row at mid height, and one under each horizontal joint of the sheathing), its sheathing (`sheet`: width, height
    and thickness of a whole sheet; None, none) and its workshop panels (`panel`: their longest length; None, the whole
    wall in one)."""
    s0, s1 = wall.reach("main")
    top_of_studs = height - 2 * b
    openings = sorted(openings, key=lambda o: o.u)
    specials = _specials(wall, spacing, b)
    zones = [(o.u0 - 2 * b, o.u1 + 2 * b) for o in openings]
    for o, (z0, z1) in zip(openings, zones):
        if not (o.width > 0.1 and o.height > 0.1 and o.sill >= 0):
            raise ShapeError(tr("An opening must be wider and taller than 0.1 m, and its sill at 0 (a door) or "
                                "above."))
        if any(s - b / 2 < z1 - 1e-9 and s + b / 2 > z0 + 1e-9 for s in specials) or z0 < s0 - 1e-9 \
                or z1 > s1 + 1e-9:
            raise ShapeError(tr("An opening runs into a corner, a tee or the end of its wall: move it along the "
                                "wall, or make it narrower."))
        if o.top + o.header() > top_of_studs + 1e-9:
            raise ShapeError(tr("An opening is too tall for its wall: its top and its header ({header} m) must fit "
                                "under the top plates, at {top} m.").format(header=f"{o.header():.3f}",
                                                                          top=f"{top_of_studs:.2f}"))
        if 0 < o.sill < 2 * b + 0.05:
            raise ShapeError(tr("A window needs its sill at least {sill} m up (a door, sill 0).")
                             .format(sill=f"{2 * b + 0.05:.2f}"))
    for (_, a1), (b0, _) in zip(zones[:-1], zones[1:]):
        if a1 > b0 + 1e-9:
            raise ShapeError(tr("Two openings are too close together: each one needs its two studs on each side."))

    joints = _joints(s0, s1, spacing, b, panel, zones, specials)
    grid = []
    k = 1
    while s0 + b / 2 + k * spacing <= s1 - b / 2 - 1e-9:
        grid.append(s0 + b / 2 + k * spacing)
        k += 1

    full = list(specials)
    for j in joints:
        full += [j - b / 2, j + b / 2]
    kings = [x for o in openings for x in (o.u0 - 1.5 * b, o.u1 + 1.5 * b)]
    taken = full + kings
    for g in grid:
        if all(abs(g - t) >= b - 1e-9 for t in taken) and not any(z0 < g + b / 2 and g - b / 2 < z1 for z0, z1 in zones):
            full.append(g)
    full = _unique(full)

    members = [Member("stud", s - b / 2, s + b / 2, b, top_of_studs) for s in full]
    doors = []
    for o in openings:
        hd = o.header()
        members += [Member("king stud", o.u0 - 2 * b, o.u0 - b, b, top_of_studs),
                    Member("king stud", o.u1 + b, o.u1 + 2 * b, b, top_of_studs),
                    Member("jack stud", o.u0 - b, o.u0, b, o.top),
                    Member("jack stud", o.u1, o.u1 + b, b, o.top),
                    Member("header", o.u0 - b, o.u1 + b, o.top, o.top + hd)]
        if top_of_studs - (o.top + hd) > 0.05:
            members += [Member("cripple stud", g - b / 2, g + b / 2, o.top + hd, top_of_studs)
                        for g in grid if o.u0 - b <= g - b / 2 and g + b / 2 <= o.u1 + b]
        if o.sill > 0:
            members.append(Member("sill", o.u0, o.u1, o.sill - b, o.sill))
            if o.sill - 2 * b > 0.05:
                members += [Member("cripple stud", g - b / 2, g + b / 2, b, o.sill - b)
                            for g in grid if o.u0 <= g - b / 2 and g + b / 2 <= o.u1]
        else:
            doors.append((o.u0, o.u1))

    at_studs = full + kings
    plates = frame.plates(wall, at_studs, longest, spacing, joints, doors)
    for kind, z0 in (("bottom plate", 0.0), ("top plate", height - 2 * b), ("cap plate", height - b)):
        members += [Member(kind, a, c, z0, z0 + b) for a, c in plates[kind]]

    rows = []
    if blocking:
        rows.append(b + (top_of_studs - b) / 2)
    if sheet is not None and wall.outside:
        z = sheet[1]
        while z < height - 1e-6:
            if all(abs(z - r) > 2 * b for r in rows) and b * 1.5 < z < top_of_studs - b / 2:
                rows.append(z)
            z += sheet[1]
    for z in rows:
        members += _blocking(members, openings, s0, s1, z, b)

    edges = [s0, *joints, s1]
    panels = list(zip(edges[:-1], edges[1:]))
    if sheet is not None and wall.outside:
        members += _sheathing(wall, depth, height, sheet, joints, sorted(at_studs), openings)
    for m in members:
        middle = (m.u0 + m.u1) / 2
        m.panel = next((k for k, (a, c) in enumerate(panels) if middle < c), len(panels) - 1)
    return WallPieces(members, panels, sorted(at_studs))


def _specials(wall, spacing, b) -> list[float]:
    """The studs that go where they go: at the ends, the corners and the tees."""
    places, kinds = frame.studs(wall, spacing, b)
    return [s for s, k in zip(places, kinds) if k != "stud"]


def _unique(values):
    out = []
    for v in sorted(values):
        if not out or abs(v - out[-1]) > 1e-6:
            out.append(v)
    return out


def _joints(s0, s1, spacing, b, panel, zones, specials) -> list[float]:
    """Where the wall is split into workshop panels: none if `panel` is None, or each panel as long as it can be up to
    `panel`, its joint on the spacing of the studs (two studs there, one of each panel), not through an opening nor on
    a corner or a tee."""
    if panel is None:
        return []
    if not panel >= 2 * spacing:
        raise ShapeError(tr("The workshop panels must be at least two spacings long ({length} m).")
                         .format(length=f"{2 * spacing:.2f}"))
    joints, start = [], s0
    while s1 - start > panel + 1e-9:
        ok = []
        k = 1
        while s0 + k * spacing <= start + panel + 1e-9:
            p = s0 + k * spacing
            if p - start >= spacing - 1e-9 and s1 - p >= spacing - 1e-9 \
                    and not any(z0 < p + b and p - b < z1 for z0, z1 in zones) \
                    and all(abs(p - s) >= 1.5 * b - 1e-9 for s in specials):
                ok.append(p)
            k += 1
        if not ok:
            raise ShapeError(tr("A wall cannot be split into workshop panels of up to {length} m: an opening or a tee "
                                "is in the way. Longer panels, or empty: each wall in one.")
                             .format(length=f"{panel:.2f}"))
        joints.append(ok[-1])
        start = ok[-1]
    return joints


def _blocking(members, openings, s0, s1, z, b) -> list[Member]:
    """A row of blocking at height `z`: a piece between each two uprights it meets, none in an opening."""
    lo, hi = z - b / 2, z + b / 2
    taken = [(m.u0, m.u1) for m in members if m.z0 < hi - 1e-9 and m.z1 > lo + 1e-9
             and not m.kind.endswith("plate")]
    taken += [(o.u0, o.u1) for o in openings
              if (o.sill - b if o.sill > 0 else 0.0) < hi and o.top + o.header() > lo]
    taken.sort()
    out, at = [], s0
    for a, c in taken + [(s1, s1)]:
        if a - at > 0.1:                 # in a narrower gap there is nothing to nail
            out.append(Member("blocking", at, a, lo, hi))
        at = max(at, c)
    return out


def _sheathing(wall, depth, height, sheet, joints, studs, openings) -> list[Member]:
    """Its sheathing outside, in whole sheets standing up from its foot, each joint on a stud (and at each joint of
    the panels), cut around the openings: the pieces, each with the number of the sheet it comes from."""
    width, tall, thickness = sheet
    a, c = frame.sheathing_reach(wall, depth, thickness)
    edges = [a, *joints, c]
    columns = []
    for p, q in zip(edges[:-1], edges[1:]):
        at = p
        while q - at > 1e-6:
            if q - at <= width + 1e-9:
                columns.append((at, q))
                break
            fit = [s for s in studs if at + 0.3 <= s <= at + width + 1e-9]
            nxt = fit[-1] if fit else at + width
            columns.append((at, nxt))
            at = nxt
    rows, z = [], 0.0
    while height - z > 1e-6:
        rows.append((z, min(height, z + tall)))
        z += tall
    out, number = [], 0
    holes = [(o.u0, o.u1, o.sill, o.top) for o in openings]
    for u0, u1 in columns:
        for z0, z1 in rows:
            for p in _cut(u0, u1, z0, z1, holes):
                out.append(Member("sheet", *p, sheet=number))
            number += 1
    return out


def _cut(u0, u1, z0, z1, holes) -> list[tuple[float, float, float, float]]:
    """A rectangle without the holes in it, in as few rectangles as its strips between the holes' edges give."""
    xs = sorted({u0, u1, *[x for h in holes for x in h[:2] if u0 < x < u1]})
    strips = []
    for x0, x1 in zip(xs[:-1], xs[1:]):
        spans = [(z0, z1)]
        for h0, h1, g0, g1 in holes:
            if h0 < x1 - 1e-9 and h1 > x0 + 1e-9:
                spans = [(p, r) for s, t in spans for p, r in ((s, min(t, g0)), (max(s, g1), t)) if r - p > 1e-6]
        if strips and strips[-1][2] == spans and abs(strips[-1][1] - x0) < 1e-9:
            strips[-1][1] = x1
        else:
            strips.append([x0, x1, spans])
    return [(x0, x1, p, r) for x0, x1, spans in strips for p, r in spans]
