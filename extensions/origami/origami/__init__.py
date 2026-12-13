"""Origami: the classic folding patterns, parametric and folding with a slider, for kinetic facades, folded roofs,
vaults, screens and lamps.

    a node     Origami (Fabrication): pattern (Miura-ori, Yoshimura, waterbomb, Kresling), columns, rows, the cell
               (length, width and, for the Miura-ori, angle); what: folded (with its moment, which the ▶ of the
               panel plays), sheet, cut, mountains, valleys; thickness, to fold plates instead of paper (the
               patterns that fold rigidly); panels, to put one Miura sheet in each panel of a facade, each with its
               own moment
    an action  Origami: open an example
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np

from tensela.data import Data, ShapeError
from tensela.geometry import CLOSED_CURVE, CURVE
from tensela.language import tr
from tensela.meshes import kind_mesh
from tensela.nodes import Input

from . import patterns

PATTERNS = ("Miura-ori", "Yoshimura", "waterbomb", "Kresling")
#: The patterns whose faces never bend as they fold: they can be plates.
RIGID = ("Miura-ori", "Yoshimura")
WHAT = ("folded", "sheet", "cut", "mountains", "valleys")
#: The moment where the creases are told mountains from valleys: any between flat and closed does.
_SOME_FOLD = 0.25


def _number(value) -> float:
    return float(np.asarray(getattr(value, "values", value), float).ravel()[0])


def _sheet(pattern: str, columns: int, rows: int, length: float, width: float, angle: float,
           moment: float) -> patterns.Sheet:
    """The pattern at its moment (0 as it is cut, or for the Kresling, its open tower; 1 closed)."""
    if pattern == "Yoshimura":
        return patterns.yoshimura(columns, rows, width, length, moment)
    if pattern == "waterbomb":
        return patterns.waterbomb(columns, rows, width / 2, length / 2, moment)
    if pattern == "Kresling":
        return patterns.kresling(columns, rows, width, length, moment)
    return patterns.miura(columns, rows, length, width, np.radians(angle), moment * np.pi / 2)


def _flat(pattern: str, columns: int, rows: int, length: float, width: float, angle: float) -> patterns.Sheet:
    """The pattern as it is cut."""
    if pattern == "Kresling":
        return patterns.kresling_flat(columns, rows, width, length)
    return _sheet(pattern, columns, rows, length, width, angle, 0.0)


def _centred(points: np.ndarray) -> np.ndarray:
    """In the middle of the ground, on it: it folds in place, not towards a corner."""
    out = points.copy()
    out[:, :2] -= (points[:, :2].min(axis=0) + points[:, :2].max(axis=0)) / 2
    out[:, 2] -= points[:, 2].min()
    return out


#: How much of a face its plate may lose at the creases before it stops folding: a plate of some thickness cannot
#: fold flat on itself, it stops when its neighbours close on it.
_KEPT = 0.25


def _dihedral(sheet: patterns.Sheet) -> float:
    """The sharpest angle between two faces that meet at a crease (radians: pi flat, 0 closed)."""
    normals = patterns.normals(sheet)
    turns = [np.arccos(np.clip(np.dot(normals[f], normals[g]), -1.0, 1.0))
             for _, _, f, g in patterns.creases(sheet)]
    return float(np.pi - max(turns, default=0.0))


@lru_cache(maxsize=64)
def _furthest(pattern: str, columns: int, rows: int, length: float, width: float, angle: float,
              thickness: float) -> float:
    """The moment as far as plates of `thickness` let it go: where the sharpest crease sets its plates back by a
    quarter of the narrowest face (beyond, they would close on their neighbours)."""
    from tensela.plates import setback
    flat = _sheet(pattern, columns, rows, length, width, angle, 0.0)
    q = flat.points[flat.faces[0]]
    area = np.linalg.norm(np.cross(q, np.roll(q, -1, axis=0)).sum(0)) / 2
    narrowest = area / max(np.linalg.norm(q - np.roll(q, -1, axis=0), axis=1))
    # A small sheet folds as the whole one (the Yoshimura's turn depends on its columns, not its rows).
    small = columns if pattern == "Yoshimura" else min(columns, 2)
    low, high = 0.0, 1.0
    for _ in range(40):
        middle = (low + high) / 2
        alpha = _dihedral(_sheet(pattern, small, min(rows, 2), length, width, angle, middle))
        if setback(alpha, thickness, 0.0) <= _KEPT * narrowest:
            low = middle
        else:
            high = middle
    return low


def _module(pattern, columns, rows, length, width, angle, what, moment, thickness):
    """One sheet of the pattern centred on the ground: (points, faces) folded or flat, the rings of its cut, or the
    segments of its mountains or valleys."""
    if what == "folded":
        furthest = _furthest(pattern, columns, rows, length, width, angle, thickness) if thickness > 0 else 1.0
        folded = _sheet(pattern, columns, rows, length, width, angle, float(np.clip(moment, 0.0, 1.0)) * furthest)
        return _centred(folded.points), folded.faces
    flat = _flat(pattern, columns, rows, length, width, angle)
    points = _centred(flat.points)
    if what == "sheet":
        return points, flat.faces
    if what == "cut":
        return [patterns.outline(patterns.Sheet(points, flat.faces, columns, rows, flat.plain))]
    mountains = patterns.mountains(_sheet(pattern, columns, rows, length, width, angle, _SOME_FOLD))
    return [points[[p, q]] for p, q, _, _ in patterns.creases(flat) if ((p, q) in mountains) == (what == "mountains")]


def _frames(panels):
    """For each panel (a cell of a Grid, a face of a mesh): its centre, its two directions in its plane (the first
    along its first side) and its normal, and how long it is along each direction."""
    from tensela.weave import _polygons
    out = []
    for polygon in _polygons(panels):
        n = np.cross(polygon, np.roll(polygon, -1, axis=0)).sum(0)                 # Newell
        if np.linalg.norm(n) < 1e-12:
            raise ShapeError(tr("A panel has no area: the panels need some size."))
        n = n / np.linalg.norm(n)
        u = polygon[1] - polygon[0]
        u = u - n * (u @ n)
        u = u / np.linalg.norm(u)
        v = np.cross(n, u)
        q = polygon - polygon.mean(0)
        su, sv = q @ u, q @ v
        centre = polygon.mean(0) + u * (su.min() + su.max()) / 2 + v * (sv.min() + sv.max()) / 2
        out.append((centre, u, v, n, float(np.ptp(su)), float(np.ptp(sv))))
    return out


def origami(pattern, columns, rows, length, width, angle, what, moment, thickness, panels=None, name=None) -> Data:
    """The node: a folding pattern, flat or folded; on panels, one sheet in each, folding with its own moment."""
    if pattern not in PATTERNS:
        raise ShapeError(tr("The pattern can be: {options}.").format(options=", ".join(tr(p) for p in PATTERNS)))
    if what not in WHAT:
        raise ShapeError(tr("«what» can be: {options}.").format(options=", ".join(tr(q) for q in WHAT)))
    columns, rows = int(round(_number(columns))), int(round(_number(rows)))
    length, width, angle = _number(length), _number(width), _number(angle)
    thickness = _number(thickness)
    if not (1 <= columns <= 200 and 1 <= rows <= 200):
        raise ShapeError(tr("The columns and the rows go from 1 to 200."))
    if pattern == "Miura-ori" and not 15 <= angle <= 85:
        raise ShapeError(tr("The angle of the cell goes from 15 to 85 degrees: at 90 the cells are rectangles, and "
                            "a sheet of rectangles does not fold in one gesture."))
    if thickness < 0:
        raise ShapeError(tr("The thickness cannot be below 0 (0 is paper)."))
    if pattern not in RIGID:
        thickness = 0.0          # they bend their faces a little, as paper does: no plates (the panel hides it)
    if panels is not None and pattern != "Miura-ori":
        raise ShapeError(tr("On panels, only the Miura-ori: the other patterns roll into tubes."))
    if pattern == "Kresling":
        if columns < 3:
            raise ShapeError(tr("A Kresling needs at least 3 columns: they are the sides of its polygon."))
        limit = patterns.kresling_limit(columns, width)
        if width > 0 and length >= limit:
            raise ShapeError(tr("A story of this Kresling can be at most {limit} m tall: lower the length, or give it "
                                "wider sides or more of them.").format(limit=f"{limit:.3f}"))
    moments = np.asarray(getattr(moment, "values", moment), float).ravel()
    if not len(moments) or not np.all(np.isfinite(moments)):
        raise ShapeError(tr("The moment must be a number, or one number for each panel."))
    if panels is None:
        if length <= 0 or width <= 0:
            raise ShapeError(tr("A cell needs a length and a width above 0."))
        pieces = [(_module(pattern, columns, rows, length, width, angle, what, moments[0], thickness), None)]
    else:
        frames = _frames(panels)
        if len(moments) not in (1, len(frames)):
            raise ShapeError(tr("There are {panels} panels and {moments} moments: give one moment for each panel, or "
                                "a single one for all.").format(panels=len(frames), moments=len(moments)))
        gamma = np.radians(angle)
        pieces, cells = [], []
        for i, frame in enumerate(frames):
            # The cells that fill the panel: the zigzag along its first side, the rows across.
            side = frame[4] / (columns * np.sin(gamma))
            across = (frame[5] - side * np.cos(gamma)) / rows
            if across <= 0:
                raise ShapeError(tr("A panel is too narrow for that many columns and that angle: try fewer columns or "
                                    "a larger angle."))
            m = moments[i] if len(moments) > 1 else moments[0]
            cells.append((round(across, 9), round(side, 9)))
            pieces.append((_module(pattern, columns, rows, round(across, 9), round(side, 9), angle, what, m,
                                   thickness), frame))

    def placed(points, frame):
        if frame is None:
            return points
        centre, u, v, n, _, _ = frame
        return centre + points[..., :1] * u + points[..., 1:2] * v + points[..., 2:3] * n

    if what in ("cut", "mountains", "valleys") and panels is not None:
        # To cut, each panel's sheet lies flat on the ground, in the order of the panels (as many to a row as the
        # Grid has), side by side: ready for the cutting file, or for a Lay flat to put them on its sheets.
        flat = [[np.asarray(line, float) for line in piece] for piece, _ in pieces]
        # Each sheet where its own cut goes, so its mountains and valleys land on it.
        corners = [np.concatenate(_module(pattern, columns, rows, a, b, angle, "cut", 0.0, 0.0)).reshape(-1, 3)
                   for a, b in cells]
        size = np.max([c.max(0) - c.min(0) for c in corners], axis=0)
        gap = max(0.1 * float(size[:2].min()), 0.005)
        shape = np.asarray(getattr(panels, "values", ())).shape
        across = shape[1] if len(shape) == 4 else int(np.ceil(np.sqrt(len(flat))))
        rings = []
        for i, (lines, c) in enumerate(zip(flat, corners)):
            row, column = divmod(i, across)
            at = np.array([column * (size[0] + gap), -row * (size[1] + gap), 0.0]) - c.min(0) * (1, 1, 0)
            rings += [line + at for line in lines]
        result = Data(np.stack(rings), ("sheet" if what == "cut" else "crease",), name,
                      **({"starts": {"sheet": 1}} if what == "cut" else {}),
                      kind=CLOSED_CURVE if what == "cut" else CURVE)
        result.operation = {"cut": "cut", "mountains": "mountain", "valleys": "valley"}[what]
        return result

    if what in ("folded", "sheet"):
        points, faces, start = [], [], 0
        for (p, f), frame in pieces:
            points.append(placed(p, frame))
            faces += [tuple(start + k for k in face) for face in f]
            start += len(p)
        mesh = Data(np.concatenate(points), (), name, kind=kind_mesh(faces))
        if what == "folded" and thickness > 0:
            from tensela.plates import plates
            return plates(mesh, thickness=thickness, gap=0.0, show='plates', name=name)
        return mesh
    if what == "cut":
        rings = [placed(r, frame) for piece, frame in pieces for r in piece]
        result = Data(np.stack(rings), ("sheet",), name, starts={"sheet": 1}, kind=CLOSED_CURVE)
        result.operation = 'cut'
        return result
    segments = [placed(s, frame) for piece, frame in pieces for s in piece]
    result = Data(np.stack(segments), ("crease",), name, kind=CURVE)
    # In the cutting file, marked, never cut through, as in origami: mountains on one layer, valleys on another.
    result.operation = 'mountain' if what == "mountains" else 'valley'
    return result


def register(tensela):
    tensela.icon("origami", "origami/origami.svg")
    tensela.node(
        "Origami", "Fabrication",
        (Input("pattern", PATTERNS[0], single=True, options=PATTERNS,
               help="Miura-ori: parallelograms in zigzag, it opens and closes in a single gesture · Yoshimura: "
                    "diamonds that roll into a vault, then a tube · waterbomb: bases with an X that roll into a "
                    "tube, bending a little as paper does · Kresling: a tower of triangles that twists as it folds "
                    "flat"),
         Input("columns", 8, single=True,
               help="Miura-ori: cells along the zigzag · Yoshimura and waterbomb: bases along the lines, round the "
                    "tube when it closes · Kresling: the sides of its polygon"),
         Input("rows", 6, single=True,
               help="Miura-ori: cells across the zigzag · Yoshimura: rows of triangles · waterbomb: rows of bases · "
                    "Kresling: stories"),
         Input("length", 0.10, single=True,
               help="Miura-ori: a cell's side across the zigzag · Yoshimura: the height of a row of triangles · "
                    "waterbomb: the height of a base · Kresling: the height of a story, open"),
         Input("width", 0.08, single=True,
               help="Miura-ori: a cell's side along the zigzag · Yoshimura: the base of a triangle · waterbomb: the "
                    "width of a base · Kresling: a side of its polygon"),
         Input("angle", 70.0, single=True,
               help="of the cell, in degrees, between its two sides: from 15 to 85 · near 90 the zigzag is gentle and "
                    "the sheet folds tall; lower, it folds flatter and wider",
               visible_if=lambda e: e.get("pattern", PATTERNS[0]) == "Miura-ori"),
         Input("what", "folded", single=True, options=WHAT,
               help="folded: the pattern up to its moment, in 3D · sheet: the pattern flat · cut: the edge of the "
                    "sheet, to cut · mountains: the creases that fold up, seen from above · valleys: those that fold "
                    "down"),
         Input("moment", 0.5,
               help="0: flat (the Kresling, its tower open) · 1: closed (the Miura-ori folded flat on itself, the "
                    "Yoshimura and the waterbomb rolled into a tube, the Kresling folded flat, its stories a hair "
                    "apart; with thickness, as far as its plates let it) · in between, on its way (the ▶ of the "
                    "panel plays it from 0 to 1) · on panels, one number for each panel (from an Attractor, the "
                    "sun…): each opens its own way",
               visible_if=lambda e: e.get("what", "folded") == "folded"),
         Input("thickness", 0.0, single=True,
               help="0: paper · above 0: each face a plate of that thickness, set back at its creases so they meet "
                    "as it folds (card, polypropylene, aluminium composite) · only the Miura-ori and the Yoshimura, "
                    "whose faces never bend",
               visible_if=lambda e: e.get("what", "folded") == "folded"
               and e.get("pattern", PATTERNS[0]) in RIGID),
         Input("panels", None,
               help="empty: one sheet on the ground · connected (the cells of a Grid, the faces of a mesh, on a facade "
                    "or a roof): one Miura sheet in each panel, its cells sized to fill it, folding with its own "
                    "moment; its cut, mountains and valleys lie flat on the ground, one sheet for each panel, ready "
                    "to cut",
               visible_if=lambda e: e.get("pattern", PATTERNS[0]) == "Miura-ori")),
        "origami", origami,
        "A folding pattern that folds with a slider: flat, folded up to its moment, and its creases as mountains and "
        "valleys for the cutting file. The Miura-ori and the Yoshimura fold with their faces flat, so they can be "
        "rigid plates; the waterbomb and the Kresling bend them a little, as paper does. On the panels of a facade, "
        "one Miura sheet in each, opening with its own moment.",
        icon="origami")
    tensela.action("Origami: open an example", open_example,
                   "A curved facade of Miura sheets that close where the sun falls square and open in the shade, "
                   "with the hour of the day as a slider.",
                   icon="origami")


def open_example(window) -> None:
    """Extensions → Origami: open an example: a new project (unnamed: saving it asks where)."""
    window.open_(Path(__file__).with_name("example.tela"), as_new=True)
