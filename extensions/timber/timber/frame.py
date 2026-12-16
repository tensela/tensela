"""The walls of a timber frame on a plan: each straight stretch of a curve is a wall, its axis on the curve. Where two
walls meet at a corner one goes through and the other stops against it (and the other way round on the second top
plate, to tie the corner); a wall that ends against another one makes a tee, with two backing studs in the one it
meets and its second top plate lapping over that one; and a wall that crosses another one is cut into two tees.
Then each wall gets its studs and plates."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from . import system

#: Turns smaller than this (the sine of the angle) are taken as straight: the two walls just meet end to end.
STRAIGHT = 0.26
#: How near (in metres, besides half the depth of a wall) an end must be to another wall to meet it.
NEAR = 0.02


@dataclass
class End:
    """How a wall ends: free, at a joint (end to end with another one), going through a corner, stopping against a
    corner (butt) or against another wall (tee). `through` and `butt` are how far past the point it reaches when it
    goes through, and how far short of it it stops when it butts: the second top plate swaps them at a corner."""
    kind: str = "free"
    through: float = 0.0
    butt: float = 0.0
    other: object = field(default=None, repr=False, compare=False)   # the wall it meets at a corner


@dataclass
class Wall:
    a: np.ndarray
    b: np.ndarray
    z: float
    start: End = field(default_factory=End)
    end: End = field(default_factory=End)
    backing: list = field(default_factory=list)      # where other walls meet it in a tee: (s, half width they take)
    outside: float = 0.0                              # the side its sheathing goes on: +1 that of n, -1 the other, 0 none

    @property
    def length(self) -> float:
        return float(np.linalg.norm(self.b - self.a))

    @property
    def d(self) -> np.ndarray:
        return (self.b - self.a) / self.length

    @property
    def n(self) -> np.ndarray:
        d = self.d
        return np.array([-d[1], d[0]])

    def reach(self, layer: str) -> tuple[float, float]:
        """From where to where it goes along its axis (0 at a, its length at b), in a layer: «main» (the bottom plate,
        the studs, the first top plate) or «cap» (the second top plate, which swaps the corners)."""
        def one(e: End) -> float:
            if e.kind in ("through", "butt") and layer == "cap":
                return e.butt * -1 if e.kind == "through" else e.through
            if e.kind == "tee" and layer == "cap":           # it laps over the top plate of the wall it meets
                return e.through
            if e.kind == "through":
                return e.through
            if e.kind in ("butt", "tee"):
                return -e.butt
            return 0.0
        return -one(self.start), self.length + one(self.end)


def _cross(u, v) -> float:
    return float(u[0] * v[1] - u[1] * v[0])


def _on_line(point, direction, origin, along) -> float:
    """Where the line point + t·direction meets the line origin + u·along: t (None if they are parallel)."""
    det = _cross(direction, along)
    if abs(det) < 1e-12:
        return None
    return _cross(origin - point, along) / det


def plans(curves, closed_flags, sheathed=None) -> list[Wall]:
    """The walls of some polylines (in plan, each at the height of its first point). Those `sheathed` take their
    sheathing outside: out of a closed plan, on the right of an open one (its other side if it is turned)."""
    walls: list[Wall] = []
    corners = []
    sheathed = sheathed if sheathed is not None else [False] * len(curves)
    for points, closed, sheathe in zip(curves, closed_flags, sheathed):
        p = np.asarray(points, float)
        z = float(p[0, 2]) if p.shape[1] > 2 else 0.0
        q = _straight(p[:, :2], closed)
        if len(q) < 2:
            continue
        first = len(walls)
        outside = 0.0
        if sheathe:
            area = 0.5 * float(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]))
            outside = 1.0 if closed and len(q) > 2 and area < 0 else -1.0      # n is the left of each wall
        pairs = list(zip(q, np.roll(q, -1, axis=0))) if closed and len(q) > 2 else list(zip(q[:-1], q[1:]))
        for a, b in pairs:
            if np.linalg.norm(b - a) > 1e-6:
                walls.append(Wall(np.array(a, float), np.array(b, float), z, outside=outside))
        count = len(walls) - first
        for i in range(count - 1 + (closed and count > 2)):
            corners.append((first + i, first + (i + 1) % count))
    return walls, corners


def _straight(p, closed) -> np.ndarray:
    """The polyline without repeated points and without points where it goes straight on."""
    keep = np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-6]
    p = p[keep]
    if closed and len(p) > 2 and np.linalg.norm(p[0] - p[-1]) < 1e-6:
        p = p[:-1]
    changed = True
    while changed and len(p) > 2:
        changed = False
        n = len(p)
        for i in range(n):
            if not closed and i in (0, n - 1):
                continue
            u, v = p[i] - p[i - 1], p[(i + 1) % n] - p[i]
            if abs(_cross(u, v)) < 1e-9 * np.linalg.norm(u) * np.linalg.norm(v) + 1e-12 and np.dot(u, v) > 0:
                p = np.delete(p, i, axis=0)
                changed = True
                break
    return p


def build(walls: list[Wall], corners, depth: float) -> list[Wall]:
    """The ends of the walls: their corners, the walls that cross (cut into two tees), the tees."""
    half = depth / 2
    walls = _cut_crossings(walls, half)
    for i, j in corners:
        _corner(walls[i], walls[j], half)
    _meet_loose_ends(walls, half)
    return walls


def _corner(w1: Wall, w2: Wall, half: float) -> None:
    """w1 ends where w2 starts: w1 goes through and w2 stops against its inner face; on the second top plate, the
    other way round (a joint, if they go almost straight on)."""
    d1, d2 = w1.d, w2.d
    s = _cross(d1, d2)
    if abs(s) < STRAIGHT:
        w1.end, w2.start = End("joint"), End("joint")
        return
    side = 1.0 if s > 0 else -1.0                      # w2 goes off to this side of w1 (+: its left)
    v = w1.b
    inner1, outer1 = v + side * half * w1.n, v - side * half * w1.n
    inner2, outer2 = v + side * half * w2.n, v - side * half * w2.n

    def at(direction, origin, along):
        t = _on_line(v, direction, origin, along)
        return max(float(t), 0.0) if t is not None else half

    w1.end = End("through", through=at(d1, outer2, d2), butt=at(-d1, inner2, d2), other=w2)
    w2.start = End("butt", through=at(-d2, outer1, d1), butt=at(d2, inner1, d1), other=w1)


def _cut_crossings(walls: list[Wall], half: float) -> list[Wall]:
    """A wall that crosses an earlier one through the middle of both is cut there into two walls (two tees)."""
    out = list(walls)
    j = 1
    while j < len(out):
        cut = False
        for i in range(j):
            a, b = out[j], out[i]
            t = _on_line(a.a, a.d, b.a, b.d)
            if t is None:
                continue
            u = _on_line(b.a, b.d, a.a, a.d)
            margin = half * 2 + NEAR
            if margin < t < a.length - margin and margin < u < b.length - margin:
                point = a.a + t * a.d
                out[j:j + 1] = [Wall(a.a, point, a.z, start=a.start, outside=a.outside),
                                Wall(point, a.b, a.z, end=a.end, outside=a.outside)]
                cut = True
                break
        if not cut:
            j += 1
    return out


def _meet_loose_ends(walls: list[Wall], half: float) -> None:
    """A free end on another wall: on its free end, a corner (the other goes through); on its length, a tee, its
    second top plate lapping over the top plate of the other one, whose second top plate leaves it room."""
    tees = []
    for k, w in enumerate(walls):
        for which in ("start", "end"):
            if getattr(w, which).kind != "free":
                continue
            point = w.a if which == "start" else w.b
            outward = -w.d if which == "start" else w.d
            for m, host in enumerate(walls):
                if m == k:
                    continue
                t = float(np.dot(point - host.a, host.d))
                off = float(np.dot(point - host.a, host.n))
                if abs(off) > half + NEAR or not -half - NEAR <= t <= host.length + half + NEAR:
                    continue
                near_end = min(t, host.length - t)
                if near_end <= half + NEAR:            # on its end: a corner, if that end is free
                    host_which = "start" if t < host.length / 2 else "end"
                    if getattr(host, host_which).kind != "free" or abs(_cross(host.d, w.d)) < STRAIGHT:
                        continue
                    _loose_corner(host, host_which, w, which, half)
                    break
                sine = abs(_cross(host.d, w.d))
                if sine < STRAIGHT:
                    continue
                side = 1.0 if np.dot(-outward, host.n) > 0 else -1.0   # the side of host the wall comes from
                face = host.a + t * host.d + side * half * host.n - off * host.n
                stop = _on_line(point, -outward, face, host.d)
                far = _on_line(point, outward, face - 2 * side * half * host.n, host.d)
                setattr(w, which, End("tee", butt=abs(stop) if stop is not None else half,
                                      through=abs(far) if far is not None else half))
                host.backing.append((t, half / sine))
                tees.append((w, which, host, t, off))
                break
    # Two walls that meet one from each side at the same place (a wall cut where another crosses it): their second
    # top plates meet on its axis, instead of each going to its far face.
    for w, which, host, t, off in tees:
        if sum(1 for _, _, h, u, _ in tees if h is host and abs(u - t) < NEAR) > 1:
            getattr(w, which).through = abs(off)


def _loose_corner(host: Wall, host_which: str, w: Wall, which: str, half: float) -> None:
    """Two walls of different curves that meet at their ends: the host goes through, the other stops against it."""
    if host_which == "end" and which == "start":
        _corner(host, w, half)
        return
    # Turn them so that the corner reads «host ends, w starts», set it, and turn the ends back.
    h = Wall(host.b, host.a, host.z) if host_which == "start" else Wall(host.a, host.b, host.z)
    v = Wall(w.b, w.a, w.z) if which == "end" else Wall(w.a, w.b, w.z)
    _corner(h, v, half)
    setattr(host, host_which, h.end)
    setattr(w, which, v.start)
    h.end.other, v.start.other = w, host


# --- The pieces of a wall ---------------------------------------------------------------------------------------

def studs(wall: Wall, spacing: float, width: float) -> tuple[list[float], list[str]]:
    """Where its studs go along its axis, and what each one is: the ends, the corners (a second stud where the wall
    it goes through meets it), the backing of a tee, and the common ones every `spacing` from its start (on axis),
    except where they would touch one of those."""
    s0, s1 = wall.reach("main")
    special = [(s0 + width / 2, "end"), (s1 - width / 2, "end")]
    for e, at, sign in ((wall.start, 0.0, 1.0), (wall.end, wall.length, -1.0)):
        if e.kind == "through":
            special.append((at + sign * (e.butt + width / 2), "corner"))
    for t, taken in wall.backing:
        special += [(t - taken - width / 2, "backing"), (t + taken + width / 2, "backing")]
    special = [(s, k) for s, k in special if s0 + width / 2 - 1e-9 <= s <= s1 - width / 2 + 1e-9]
    out = sorted(special)
    k = 1
    while True:
        s = s0 + width / 2 + k * spacing
        if s > s1 - width / 2 - 1e-9:
            break
        if all(abs(s - t) >= width - 1e-9 for t, _ in special):
            out.append((s, "stud"))
        k += 1
    out.sort()
    merged = []
    for s, kind in out:
        if merged and abs(s - merged[-1][0]) < 1e-6:
            continue
        merged.append((s, kind))
    return [s for s, _ in merged], [k for _, k in merged]


def plates(wall: Wall, at_studs, longest: float, spacing: float, joints=(), doors=()) -> dict[str, list]:
    """The bottom plate, the top plate and the second top plate (the cap), each cut where it is longer than the
    longest piece, the joints on studs, those of the cap away from those of the top plate. The bottom and top plates
    are cut at the `joints` of the workshop panels too (the cap ties them on site, over them), and the bottom plate
    leaves the `doors` open ((from, to) along the axis)."""
    out = {}
    s0, s1 = wall.reach("main")
    edges = [s0, *[j for j in joints if s0 < j < s1], s1]
    cuts = []
    for a, b in zip(edges[:-1], edges[1:]):
        cuts += system.split(a, b, at_studs, longest) + [b]
    cuts = cuts[:-1]
    out["top plate"] = _pieces(s0, s1, cuts)
    out["bottom plate"] = _without(out["top plate"], doors)
    c0, c1 = wall.reach("cap")
    # Where a wall meets it in a tee, that one's cap laps over it: its own cap is in stretches between them, each one
    # cut like the plates below.
    stretches = _without([(c0, c1)], [(t - taken, t + taken) for t, taken in wall.backing])
    caps = []
    for a, b in stretches:
        caps += _pieces(a, b, system.split(a, b, at_studs, longest, avoid=cuts, keep_from=spacing - 1e-6))
    out["cap plate"] = caps
    return out


def _without(pieces, gaps):
    """Pieces (from, to) without the gaps (from, to)."""
    for g0, g1 in sorted(gaps):
        pieces = [(a, b) for p, q in pieces for a, b in ((p, min(q, g0)), (max(p, g1), q)) if b - a > 1e-6]
    return pieces


def sheathing_reach(wall: Wall, depth: float, thickness: float) -> tuple[float, float]:
    """From where to where its sheathing goes along its axis: at a corner the wall that goes through covers the edge
    of the other one's (to the outer face of its sheathing), the other one stops against its sheathing; elsewhere,
    as far as its plates."""
    half = depth / 2
    out = list(wall.reach("main"))
    mid = wall.a + wall.outside * (half + thickness / 2) * wall.n
    for k, e in enumerate((wall.start, wall.end)):
        other = e.other
        if e.kind not in ("through", "butt") or other is None or not other.outside:
            continue
        off = half + (thickness if e.kind == "through" else 0.0)
        u = _on_line(mid, wall.d, other.a + other.outside * off * other.n, other.d)
        if u is not None:
            out[k] = float(u)
    return out[0], out[1]


def _pieces(start, end, cuts):
    edges = [start, *cuts, end]
    return list(zip(edges[:-1], edges[1:]))
