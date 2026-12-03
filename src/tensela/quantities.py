"""The quantities of each element of a building, for the IFC export (docs/plan-cantidades-ifc.md): what a BIM program
reads to list and add up the cubic metres of the slabs, the square metres of a facade or the metres of the beams.

Each class of IFC has its group of quantities, with the names of the standard (Qto_SlabBaseQuantities…, checked
against the templates of IFC4). They are measured on the geometry of the element as Tensela has it, with the same
volume and area as the nodes Volume and Area: they are net quantities (what the form has, with its holes). The volume
only when the element is a closed body; a surface without thickness has its area and nothing more.

    element_quantities("slab", data.kind, points)  ->  ("Qto_SlabBaseQuantities", [("NetVolume", "VOLUME", 4.8), …])
"""
from __future__ import annotations

import numpy as np

from .measures import _closed, _closed_by_indices, _triangles

#: The group of quantities of each class (as CLASSES in connectors/ifc.py).
GROUPS = {
    "slab": "Qto_SlabBaseQuantities",
    "wall": "Qto_WallBaseQuantities",
    "roof": "Qto_RoofBaseQuantities",
    "column": "Qto_ColumnBaseQuantities",
    "beam": "Qto_BeamBaseQuantities",
    "member": "Qto_MemberBaseQuantities",
    "plate": "Qto_PlateBaseQuantities",
    "covering": "Qto_CoveringBaseQuantities",
    "railing": "Qto_RailingBaseQuantities",
    "proxy": "Qto_BuildingElementProxyQuantities",
}
#: A face belongs to the side seen from a direction when its normal turns less than this from it (60°).
FACING = 0.5


class _Element:
    """The measures of one element: its triangles, welded, and what is asked of them."""

    def __init__(self, kind, points: np.ndarray):
        p = np.asarray(points, dtype=float)
        self.t = _triangles(kind, p)
        self.size = float(np.ptp(p.reshape(-1, 3), axis=0).max()) if p.size else 0.0
        self.closed = bool(len(self.t)) and (
            (not kind.polygon and bool(kind.faces) and _closed_by_indices(kind.faces)) or _closed(self.t, self.size))
        self.vectors = np.cross(self.t[:, 1] - self.t[:, 0], self.t[:, 2] - self.t[:, 0]) / 2   # area × normal
        self.areas = np.linalg.norm(self.vectors, axis=1)
        self.area = float(self.areas.sum())
        if self.closed:
            origin = self.t.reshape(-1, 3).mean(axis=0)
            a, b, c = self.t[:, 0] - origin, self.t[:, 1] - origin, self.t[:, 2] - origin
            self.volume = abs(float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6))
        else:
            self.volume = None
        keys = np.round(self.t.reshape(-1, 3) / max(self.size * 1e-7, 1e-12)).astype(np.int64)
        _, first, ids = np.unique(keys, axis=0, return_index=True, return_inverse=True)
        self.ids = ids.reshape(-1, 3)                       # the corners of each triangle, welded
        self.points = self.t.reshape(-1, 3)[first]          # each welded corner once

    def facing(self, direction) -> np.ndarray:
        """The triangles whose normal looks towards `direction` (on a closed body); on an open surface, all of them."""
        if not self.closed:
            return np.ones(len(self.t), dtype=bool)
        normals = self.vectors / np.maximum(self.areas, 1e-300)[:, None]
        return normals @ np.asarray(direction, dtype=float) > FACING

    def outline(self, chosen: np.ndarray) -> float:
        """The length of the outer border of some triangles: their edges used once, joined in loops; the longest."""
        edges = np.concatenate([self.ids[chosen][:, [0, 1]], self.ids[chosen][:, [1, 2]], self.ids[chosen][:, [2, 0]]])
        edges = edges[edges[:, 0] != edges[:, 1]]
        if not len(edges):
            return 0.0
        edges.sort(axis=1)
        unique, count = np.unique(edges, axis=0, return_counts=True)
        border = unique[count == 1]
        if not len(border):
            return 0.0
        parent = {}

        def root(i):
            while parent.setdefault(i, i) != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        for a, b in border:
            parent[root(int(a))] = root(int(b))
        lengths: dict[int, float] = {}
        for a, b in border:                                # each loop, the sum of its edges
            r = root(int(a))
            lengths[r] = lengths.get(r, 0.0) + float(np.linalg.norm(self.points[a] - self.points[b]))
        return max(lengths.values())

    def plan_rectangle(self) -> tuple[float, float]:
        """The sides (long, short) of the smallest rectangle that holds the element seen from above (the rotating
        calipers on its hull in plan)."""
        hull = _hull(self.points[:, :2])
        if len(hull) < 3:
            extent = np.ptp(self.points[:, :2], axis=0) if len(self.points) else np.zeros(2)
            return float(extent.max()), float(extent.min())
        best = None
        for a, b in zip(hull, np.roll(hull, -1, axis=0)):
            edge = b - a
            length = np.linalg.norm(edge)
            if length < 1e-12:
                continue
            u = edge / length
            v = np.array([-u[1], u[0]])
            su, sv = np.ptp(hull @ u), np.ptp(hull @ v)
            if best is None or su * sv < best[0]:
                best = (su * sv, max(su, sv), min(su, sv))
        return (best[1], best[2]) if best else (0.0, 0.0)

    def axes(self) -> tuple[np.ndarray, np.ndarray]:
        """The directions of the element, from the longest to the shortest (the principal axes of its corners), and
        its extent along each."""
        centred = self.points - self.points.mean(axis=0)
        _, vectors = np.linalg.eigh(centred.T @ centred)
        vectors = vectors[:, ::-1].T                        # longest first
        extents = np.ptp(centred @ vectors.T, axis=0)
        return vectors, extents

    def height(self) -> float:
        return float(np.ptp(self.points[:, 2])) if len(self.points) else 0.0


def _turn(a, b, c) -> float:
    """Which way a → b → c turns in the plane (positive: to the left)."""
    return float((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))


def _hull(p: np.ndarray) -> np.ndarray:
    """The convex hull of points in a plane (monotone chain), anticlockwise."""
    p = np.unique(np.round(p, 9), axis=0)
    if len(p) < 3:
        return p
    p = p[np.lexsort((p[:, 1], p[:, 0]))]

    def half(points):
        chain = []
        for q in points:
            while len(chain) >= 2 and _turn(chain[-2], chain[-1], q) <= 0:
                chain.pop()
            chain.append(q)
        return chain

    lower, upper = half(p), half(p[::-1])
    return np.array(lower[:-1] + upper[:-1])


def element_quantities(cls: str, kind, points) -> tuple[str, list[tuple[str, str, float]]] | None:
    """The group of quantities of one element of class `cls` (slab, wall…): (its name, [(quantity, LENGTH/AREA/VOLUME,
    value)…]), only with the values that make sense for it (positive and finite). None for a curve, a class without a
    group, or an element without faces."""
    if cls not in GROUPS or kind is None or kind.curve or kind.faces is None:
        return None
    e = _Element(kind, points)
    if not len(e.t) or e.area <= 0:
        return None
    q: list[tuple[str, str, float]] = []
    volume = e.volume

    def add(name: str, measure: str, value) -> None:
        if value is not None and np.isfinite(value) and value > 1e-12:
            q.append((name, measure, float(value)))

    up = np.array([0.0, 0.0, 1.0])
    if cls == "slab":
        top = e.facing(up)
        top_area = float(e.areas[top].sum())
        long, short = e.plan_rectangle()
        add("Width", "LENGTH", volume / top_area if volume and top_area else e.height())
        add("Length", "LENGTH", long)
        add("Depth", "LENGTH", short)
        add("Perimeter", "LENGTH", e.outline(top))
        add("NetArea", "AREA", top_area)
        add("NetVolume", "VOLUME", volume)
    elif cls == "wall":
        top = e.facing(up)
        footprint = float(e.vectors[top][:, 2].clip(min=0).sum()) if e.closed else 0.0
        height = e.height()
        perimeter = e.outline(top) if e.closed else 0.0
        # A wall seen from above is a long thin band, straight or curved: its area is length × width and its border
        # twice the length plus twice the width; from those two, the width (the smaller root) and the length.
        half = perimeter / 2
        disc = half * half - 4 * footprint
        width = (half - np.sqrt(disc)) / 2 if footprint > 0 and disc >= 0 else None
        length = footprint / width if width else max(e.plan_rectangle())
        add("Length", "LENGTH", length)
        add("Width", "LENGTH", width)
        add("Height", "LENGTH", height)
        add("NetFootprintArea", "AREA", footprint)
        add("NetSideArea", "AREA", volume / width if volume and width else e.area / (2 if not e.closed else 1))
        add("NetVolume", "VOLUME", volume)
    elif cls == "roof":
        outer = e.facing(up)
        add("NetArea", "AREA", float(e.areas[outer].sum()))
        add("ProjectedArea", "AREA", float(np.abs(e.vectors[outer][:, 2]).sum()))
    elif cls in ("column", "beam", "member"):
        _, extents = e.axes()
        length = float(extents[0])
        section = volume / length if volume and length else None
        add("Length", "LENGTH", length)
        add("CrossSectionArea", "AREA", section)
        add("OuterSurfaceArea", "AREA", e.area - 2 * section if section else None)
        add("NetSurfaceArea", "AREA", e.area)
        add("NetVolume", "VOLUME", volume)
    elif cls in ("plate", "covering"):
        vectors, extents = e.axes()
        thickness = float(extents[2])
        face = e.facing(vectors[2]) if e.closed else np.ones(len(e.t), dtype=bool)
        if e.closed and not face.any():                    # the normal of the thickness pointed inwards
            face = e.facing(-vectors[2])
        area = volume / thickness if volume and thickness > 1e-9 else float(e.areas[face].sum())
        add("Width", "LENGTH", thickness if e.closed else None)
        if cls == "plate":
            add("Perimeter", "LENGTH", e.outline(face))
        add("NetArea", "AREA", area)
        if cls == "plate":
            add("NetVolume", "VOLUME", volume)
    elif cls == "railing":
        _, extents = e.axes()
        add("Length", "LENGTH", float(extents[0]))
    elif cls == "proxy":
        add("NetSurfaceArea", "AREA", e.area)
        add("NetVolume", "VOLUME", volume)
    return (GROUPS[cls], q) if q else None
