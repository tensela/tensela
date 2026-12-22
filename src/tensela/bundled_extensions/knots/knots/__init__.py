"""Knots and famous surfaces: the shapes of mathematics that have a name of their own, for a sculpture, a bench, a
lamp, a roof or a screen. What comes out is common geometry: curves for the Pipe, surfaces for the Panels, meshes to
print.

    a node     Knot (Curves): torus (p times round the axis, q through the hole: 2 and 3 the trefoil), Lissajous
               (three waves, one for each axis), figure eight; its radius and, for the torus knot, its tube; a
               closed curve, or several linked when p and q share a factor
    a node     Rings (Curves): rings crossed like an armillary sphere, each waving out of its plane, with their
               randomness and its seed; their own ribbons, with a twist that oscillates along them, or their curves
    a node     Famous surface (Surfaces): the Möbius band, the Klein bottle, the torus, the Dupin cyclide, the catenoid
               (that bends into the helicoid with a slider), the helicoid, Enneper, Scherk and Boy, as surfaces of
               Tensela, with their u and v, for a Grid, Isocurves or Weave
    a node     Minimal lattice (Meshes): the gyroid, Schwarz P and D and Neovius, repeating every cell inside a box or
               any closed body: a sheet with its thickness, the skin alone, or one of its sides filled
"""
from __future__ import annotations

from math import gcd
from pathlib import Path

import numpy as np

from tensela.data import Data, ShapeError
from tensela.geometry import CLOSED_CURVE, kind_surface
from tensela.language import tr
from tensela.meshes import kind_mesh
from tensela.nodes import Input

from . import curves, famous, lattice as lattices
from .rings import Rings, curves as ring_curves, ribbons as ring_ribbons

SHAPES = ("torus knot", "Lissajous", "figure eight")


def _numbers(value, default) -> np.ndarray:
    if value is None:
        return np.asarray(default, float)
    return np.asarray(getattr(value, "values", value), float).ravel()


def _number(value, default) -> float:
    found = _numbers(value, default)
    return float(found[0]) if found.size else float(default)


def _centre(value) -> np.ndarray:
    if value is None:
        return np.zeros(3)
    found = np.asarray(getattr(value, "values", value), float).reshape(-1)
    return np.pad(found[:3], (0, max(0, 3 - found[:3].size)))


def _whole(value, default, what: str, least: int = 1) -> int:
    number = _number(value, default)
    if abs(number - round(number)) > 1e-9 or round(number) < least:
        raise ShapeError(tr("«{what}» is a whole number, {least} or more.").format(what=tr(what.replace("_", " ")),
                                                                                    least=least))
    return int(round(number))


def knot(shape="torus knot", p=2, q=3, radius=2.0, tube=0.8, frequencies=(3, 2, 7), phases=(6, 40, 0), centre=None,
         points=400, name=None) -> Data:
    radius = _number(radius, 2.0)
    if not radius > 0:
        raise ShapeError(tr("The radius must be greater than 0."))
    count = _whole(points, 400, "points", 16)
    if shape == "torus knot":
        p, q = _whole(p, 2, "p"), _whole(q, 3, "q")
        tube = _number(tube, 0.8)
        if not 0 < tube < radius:
            raise ShapeError(tr("The tube radius goes between 0 and the radius: if it is as big, the knot runs "
                                "into itself at the middle of the torus."))
        rings = curves.torus_knot(p, q, radius, tube, count)
    elif shape == "Lissajous":
        found = _numbers(frequencies, (3, 2, 7))
        turns = _numbers(phases, (6, 40, 0))
        if found.size != 3 or turns.size != 3:
            raise ShapeError(tr("A Lissajous knot takes three frequencies and three phases, one for each axis "
                                "(«3; 2; 7» and «6; 40; 0»)."))
        if np.any(found < 1) or np.any(np.abs(found - np.round(found)) > 1e-9):
            raise ShapeError(tr("The frequencies are whole numbers, 1 or more."))
        nx, ny, nz = (int(round(f)) for f in found)
        if gcd(nx, ny) != 1 or gcd(nx, nz) != 1 or gcd(ny, nz) != 1:
            raise ShapeError(tr("The three frequencies share no factor two by two (as 3, 2 and 7, or 3, 4 and 5): "
                                "if they do, the curve runs into itself and is not a knot."))
        rings = curves.lissajous_knot((nx, ny, nz), turns, radius, max(count, 600))
    elif shape == "figure eight":
        rings = curves.figure_eight(radius, count)
    else:
        raise ShapeError(tr("The shape can be: {options}.").format(options=", ".join(tr(k) for k in SHAPES)))
    where = _centre(centre)
    rings = [r + where for r in rings]
    if len(rings) == 1:
        return Data(rings[0], (), name, kind=CLOSED_CURVE)
    return Data(np.stack(rings), ("curve",), name, kind=CLOSED_CURVE)


RINGS_WHAT = ("ribbons", "curves")


def _between(value, default, what: str, low: float, high: float | None = None) -> float:
    number = _number(value, default)
    if not np.isfinite(number) or number < low or (high is not None and number > high):
        raise ShapeError((tr("«{what}» goes from {low} to {high}.") if high is not None else
                          tr("«{what}» is {low} or more.")).format(what=tr(what.replace("_", " ")), low=f"{low:g}",
                                                                   high=f"{high:g}" if high is not None else ""))
    return number


def rings(what="ribbons", count=4, radius=1.0, tilt=28.0, alternate=False, waves=2, amplitude=0.06,
          randomness=0.3, seed=0, width=0.18, thickness=0.01, half_turns=0, twist=45.0, centre=None,
          spread=360.0, start_turn=20.0, wave_shift=45.0, eccentricity=0.0, step_in=0.015, facing=65.0,
          twist_waves=0, points=256, name=None) -> Data:
    if what not in RINGS_WHAT:
        raise ShapeError(tr("«what» can be: {options}.").format(options=", ".join(tr(w) for w in RINGS_WHAT)))
    settings = Rings(
        count=_whole(count, 4, "count"), spread=_number(spread, 360.0), start=_number(start_turn, 20.0),
        tilt=_number(tilt, 28.0), alternate=bool(_number(alternate, 0)), waves=_whole(waves, 2, "waves", 0),
        amplitude=_number(amplitude, 0.06), shift=_number(wave_shift, 45.0), seed=_whole(seed, 0, "seed", 0),
        randomness=_between(randomness, 0.3, "randomness", 0.0, 1.0), radius=_number(radius, 1.0),
        eccentricity=_between(eccentricity, 0.0, "eccentricity", -0.9, 0.9), step_in=_number(step_in, 0.015),
        width=_number(width, 0.18), thickness=_between(thickness, 0.01, "thickness", 0.0),
        facing=_number(facing, 65.0), half_turns=_whole(half_turns, 0, "half_turns", 0),
        twist=_number(twist, 45.0), twist_waves=_whole(twist_waves, 0, "twist_waves", 0),
        points=_whole(points, 256, "points", 16))
    if settings.count > 64:
        raise ShapeError(tr("At most 64 rings."))
    if not settings.radius > 0:
        raise ShapeError(tr("The radius must be greater than 0."))
    if settings.radius - settings.step_in * (settings.count - 1) <= 0:
        raise ShapeError(tr("With so many rings, each one smaller than the one before by «step in», the last ones "
                            "have no radius left: fewer rings, or a smaller step."))
    where = _centre(centre)
    if what == "curves":
        return Data(ring_curves(settings) + where, ("ring",), name, kind=CLOSED_CURVE)
    if not settings.width > 0:
        raise ShapeError(tr("The width of the ribbon must be greater than 0."))
    bodies, faces = ring_ribbons(settings)
    return Data(bodies + where, ("ring",), name, kind=kind_mesh(faces, topology=False))


def famous_surface(shape="catenoid", size=2.0, centre=None, width=1.0, tube=0.8, shrink=0.5, height=3.0,
                   to_helicoid=0.0, turns=1.5, reach=1.4, arcs=3, divisions=48, name=None) -> Data:
    size = _number(size, 2.0)
    if not size > 0:
        raise ShapeError(tr("The size must be greater than 0."))
    n = _whole(divisions, 48, "divisions", 8)
    if n > 400:
        raise ShapeError(tr("At most 400 divisions."))
    if shape == "Möbius band":
        width = _number(width, 1.0)
        if not 0 < width < 2 * size:
            raise ShapeError(tr("The width of the band goes between 0 and twice its size: wider, it cuts itself at "
                                "the middle."))
        grids = famous.mobius(size, width, n)
    elif shape in ("torus", "Dupin cyclide", "Klein bottle"):
        tube = _number(tube, 0.8)
        if not 0 < tube < size:
            raise ShapeError(tr("The tube goes between 0 and the size: as big, the surface cuts itself at the middle."))
        if shape == "Klein bottle":
            grids = famous.klein(size, tube, n)
        else:
            shrink = _between(shrink, 0.5, "shrink", 0.0, 0.95) if shape == "Dupin cyclide" else 0.0
            grids = famous.cyclide(size, tube, shrink, n)
    elif shape in ("catenoid", "helicoid"):
        height = _number(height, 3.0)
        if not height > 0:
            raise ShapeError(tr("The height must be greater than 0."))
        if shape == "catenoid" and height / size > 8:
            raise ShapeError(tr("So tall for its size, the catenoid opens wider than a building: a height of up to "
                                "8 times the size."))
        if shape == "helicoid":
            grids = famous.helicoid(size, height, _between(turns, 1.5, "turns", 0.1, 20.0), n)
        else:
            grids = famous.catenoid(size, height, _between(to_helicoid, 0.0, "to helicoid", 0.0, 1.0), 1.0, n)
    elif shape == "Enneper":
        grids = famous.enneper(size, _between(reach, 1.4, "reach", 0.2, 3.0), n)
    elif shape == "Scherk":
        many = _whole(arcs, 3, "arcs", 1)
        if many > 12:
            raise ShapeError(tr("At most 12 arcs along each side."))
        grids = famous.scherk(size, many, n)
    elif shape == "Boy surface":
        grids = famous.boy(size, n)
    else:
        raise ShapeError(tr("The shape can be: {options}.").format(options=", ".join(tr(k) for k in famous.SHAPES)))
    rows, columns = grids[0].shape[:2]
    where = _centre(centre)
    points = np.stack([g.reshape(-1, 3) for g in grids]) + where
    if len(grids) == 1:
        return Data(points[0], (), name, kind=kind_surface(rows, columns))
    return Data(points, ("tile",), name, kind=kind_surface(rows, columns))


def _volume(volume):
    """The triangles of a closed body (all its elements joined), as (vertices, triangles) facing outwards."""
    from tensela.measures import _closed, _triangles
    from tensela.meshes import _body, _elements
    kind = volume.kind if isinstance(volume, Data) else None
    if kind is None or kind.faces is None:
        raise ShapeError(tr("The volume should be a closed body (a box, a sphere, an extrusion with caps)."))
    for p in _elements(volume):
        t = _triangles(kind, p)
        size = float(np.ptp(p.reshape(-1, 3), axis=0).max()) if p.size else 0.0
        if not len(t) or not _closed(t, size):
            raise ShapeError(tr("The volume should be a closed body (a box, a sphere, an extrusion with caps)."))
    mesh = _body(volume, "volume").to_mesh64()                                # joined, and facing outwards
    return np.array(mesh.vert_properties)[:, :3], np.array(mesh.tri_verts).astype(np.int64)


def minimal_lattice(pattern="gyroid", what="sheet", volume=None, size=3.0, centre=None, cell=1.0, thickness=0.1,
                    level=0.0, detail=16, name=None) -> Data:
    kind = str(pattern)
    if kind not in lattices.TYPES:
        raise ShapeError(tr("The pattern can be: {options}.").format(options=", ".join(tr(k) for k in lattices.TYPES)))
    what = str(what)
    if what not in lattices.WHAT:
        raise ShapeError(tr("It can give: {options}.").format(options=", ".join(tr(k) for k in lattices.WHAT)))
    cell = _number(cell, 1.0)
    if cell <= 0:
        raise ShapeError(tr("The cell must be greater than 0."))
    detail = _whole(detail, 16, "detail", 4)
    if detail > 48:
        raise ShapeError(tr("At most 48 points along each cell."))
    level = _between(level, 0.0, "level", -0.9, 0.9)
    thickness = _number(thickness, 0.1)
    if what == "sheet" and not 0 < thickness < cell / 2:
        raise ShapeError(tr("The thickness goes between 0 and half the cell: thicker, the sheet fills the cell."))
    body = None
    if volume is not None:
        body = _volume(volume)
        low, high = body[0].min(axis=0), body[0].max(axis=0)
    else:
        sides = _numbers(size, 3.0)
        sides = np.resize(sides, 3) if sides.size in (1, 3) else None
        if sides is None or (sides <= 0).any():
            raise ShapeError(tr("The size is a number, the side of a cube, or three: its width, depth and height."))
        base = _centre(centre)
        low = base - [sides[0] / 2, sides[1] / 2, 0.0]
        high = low + sides
    step = lattices.grid_step(kind, what, cell, thickness, detail)
    if np.prod(np.ceil((high - low) / step + 6)) > lattices.MAX_POINTS:
        raise ShapeError(tr("So many cells, so fine: raise the cell or lower the detail."))
    points, triangles = lattices.lattice(kind, what, cell, thickness, level, detail, low, high, body)
    if not len(triangles):
        raise ShapeError(tr("The lattice does not reach inside the volume: lower the cell or move the level."))
    return Data(points, (), name, kind=kind_mesh(triangles, topology=False))


def _opener(file):
    """Extensions → open one of the examples: a new project (unnamed: saving it asks where)."""
    return lambda window: window.open_(Path(__file__).with_name(file), as_new=True)


def register(tensela):
    tensela.icon("knot", "knot.svg")
    tensela.icon("rings", "rings.svg")
    tensela.icon("famous", "famous.svg")
    tensela.icon("lattice", "lattice.svg")
    tensela.action("Knots: open the sculpture", _opener("sculpture.tela"),
                   "A sculpture for a square: a trefoil knot made a ribbon, on its plinth", icon="knot")
    tensela.action("Knots: open the catenoid roof", _opener("roof.tela"),
                   "A pavilion of catenoid in panels, that bends into a helicoid with a slider", icon="famous")
    tensela.action("Knots: open the gyroid wall", _opener("wall.tela"),
                   "A lattice wall of gyroid standing on its floor, its cell and its level on sliders", icon="lattice")
    tensela.node(
        "Knot", "Curves",
        (Input("shape", SHAPES[0], single=True, options=SHAPES,
               help="torus knot: the curve winds on a torus, p times round its axis and q times through its hole · "
                    "Lissajous: three waves, one for each axis, each with its frequency and its phase · figure "
                    "eight: the knot with four crossings, the simplest after the trefoil"),
         Input("p", 2, single=True, visible_if=lambda e: e.get("shape", SHAPES[0]) == "torus knot",
               help="times the curve goes round the axis of the torus · 2 and 3: the trefoil · 2 and 5: the "
                    "cinquefoil, a star of five points · 3 and 4, 3 and 5…: more crossings · if p and q share a "
                    "factor (2 and 4, 3 and 6), several curves linked, one for each time it is shared"),
         Input("q", 3, single=True, visible_if=lambda e: e.get("shape", SHAPES[0]) == "torus knot",
               help="times the curve goes through the hole of the torus · 1, or p equal to 1: no knot, a ring that "
                    "waves"),
         Input("radius", 2.0, single=True,
               help="the size of the knot: of a torus knot, the radius from its centre to the middle of its tube; of "
                    "the others, how far it reaches from its centre"),
         Input("tube", 0.8, single=True, visible_if=lambda e: e.get("shape", SHAPES[0]) == "torus knot",
               help="how far the curve goes from the middle of the torus, between 0 and the radius: small, a flat "
                    "knot like a ring; near the radius, a tall one, nearly closing its hole"),
         Input("frequencies", (3, 2, 7), visible_if=lambda e: e.get("shape", SHAPES[0]) == "Lissajous",
               help="three whole numbers, one wave for each axis (x; y; z), that share no factor two by two: 3; 2; 7 "
                    "· 3; 4; 5 · 2; 3; 5 · the higher, the more crossings"),
         Input("phases", (6, 40, 0), visible_if=lambda e: e.get("shape", SHAPES[0]) == "Lissajous",
               help="where each wave starts, in degrees (x; y; z): they change how the curve crosses itself · some "
                    "make it run into itself: move one a little"),
         Input("centre", None, single=True, help="where the knot goes · empty: at the origin"),
         Input("points", 400, single=True, advanced=True,
               help="how many points the curve has: more, smoother, and slower in the Pipe")),
        "knot", knot,
        "A closed curve tied in a knot: on a torus (the trefoil, the star of five points, or several rings linked), "
        "of Lissajous or the figure eight. With a Pipe it becomes a sculpture, a bench or a lamp; with the Pipe as a "
        "ribbon and its twists, a band that ties itself.",
        icon="knot",
        synonyms=("Torus Knot", "Trefoil", "Trébol", "Nudo tórico", "Lissajous knot", "Nudo de Lissajous",
                  "Figure-eight knot", "Nudo en ocho", "Cinquefoil"))
    rings_ = lambda e: e.get("what", RINGS_WHAT[0]) == "ribbons"      # noqa: E731
    tensela.node(
        "Rings", "Curves",
        (Input("what", RINGS_WHAT[0], single=True, options=RINGS_WHAT,
               help="ribbons: a band along each ring, with its width, its thickness and its twist · curves: the "
                    "line of each ring, for a Pipe, a Loft or whatever takes curves"),
         Input("count", 4, single=True, help="how many rings: from 1 to 64"),
         Input("radius", 1.0, single=True, help="of the rings, from the centre"),
         Input("tilt", 28.0, single=True,
               help="degrees each ring leans: 0, all facing, one behind the other · 90, standing like the meridians "
                    "of a globe · in between, crossing each other"),
         Input("alternate", False, single=True, help="yes: the odd rings lean the other way, and they cross in X"),
         Input("waves", 2, single=True, help="times each ring waves out of its plane as it goes round: 0, flat"),
         Input("amplitude", 0.06, single=True, help="how high the waves go, as a part of the radius: 0.06, 6%"),
         Input("randomness", 0.3, single=True,
               help="from 0 to 1: how much each ring changes at random (its turn, its lean, its size, its waves, "
                    "the width of its ribbon) · 0, all alike"),
         Input("seed", 0, single=True, help="another whole number, other rings at random; the same, the same rings"),
         Input("width", 0.18, single=True, visible_if=rings_, help="of the ribbon"),
         Input("thickness", 0.01, single=True, visible_if=rings_,
               help="of the ribbon · 0: a band with no thickness, a single face"),
         Input("half_turns", 0, single=True, visible_if=rings_,
               help="times the ribbon turns half round along its ring · odd: a Möbius band, with a single side"),
         Input("twist", 45.0, single=True, visible_if=rings_,
               help="degrees the ribbon turns back and forth along its ring, so it is seen edge on, then face on · "
                    "0: always the same way"),
         Input("centre", None, single=True, help="where the rings go · empty: at the origin"),
         Input("spread", 360.0, single=True, advanced=True,
               help="degrees in which the rings are shared round the axis · 360, evenly; less, gathered on one side"),
         Input("start_turn", 20.0, single=True, advanced=True, help="degrees the whole set is turned round its axis"),
         Input("wave_shift", 45.0, single=True, advanced=True,
               help="degrees the waves move from one ring to the next"),
         Input("eccentricity", 0.0, single=True, advanced=True,
               help="from -0.9 to 0.9: the rings flattened into ellipses · 0, round"),
         Input("step_in", 0.015, single=True, advanced=True,
               help="how much smaller each ring is than the one before, so they do not cut each other"),
         Input("facing", 65.0, single=True, advanced=True, visible_if=rings_,
               help="degrees: how the ribbon faces · 0, a band like a cylinder · 90, flat like a washer"),
         Input("twist_waves", 0, single=True, advanced=True, visible_if=rings_,
               help="times the twist goes back and forth along a ring · 0: as many as the waves"),
         Input("points", 256, single=True, advanced=True,
               help="along each ring: more, smoother")),
        "rings", rings,
        "Rings crossed like an armillary sphere, each one waving out of its plane, with a randomness that repeats "
        "with its seed: as ribbons with a twist that turns them edge on and face on, or as curves. For a sculpture, "
        "a lamp, a pavilion's crown.",
        icon="rings",
        synonyms=("Armillary sphere", "Esfera armilar", "Anillos imposibles", "Impossible rings", "Ribbon rings",
                  "Anillos armilares"))
    is_ = lambda *shapes: (lambda e: e.get("shape", "catenoid") in shapes)      # noqa: E731
    tensela.node(
        "Famous surface", "Surfaces",
        (Input("shape", "catenoid", single=True, options=famous.SHAPES,
               help="Möbius band: a single side · Klein bottle: in its figure of eight, which never cuts itself · "
                    "torus · Dupin cyclide: a torus whose tube grows on one side · catenoid: the membrane between "
                    "two hoops, the soap film; it bends into the helicoid · helicoid: the spiral stair · Enneper: a "
                    "saddle that folds over itself · Scherk: a checkerboard of saddles, arcs up and down · Boy "
                    "surface: the projective plane, a single side and no edge"),
         Input("size", 2.0, single=True,
               help="metres: of the torus, the cyclide, the Klein bottle and the Möbius band, the radius to the middle "
                    "of the tube or the band · of the catenoid, the radius of its waist · of the helicoid, how far it reaches from "
                    "its axis · of Scherk, the side of each saddle · of the others, how far they reach from their "
                    "centre"),
         Input("centre", None, single=True, help="where it goes · empty: at the origin"),
         Input("width", 1.0, single=True, visible_if=is_("Möbius band"), help="of the band, across"),
         Input("tube", 0.8, single=True, visible_if=is_("torus", "Dupin cyclide", "Klein bottle"),
               help="the radius of the tube, smaller than the size · of the Klein bottle, how far its eight reaches"),
         Input("shrink", 0.5, single=True, visible_if=is_("Dupin cyclide"),
               help="from 0 to 0.95: how much thinner the tube is on one side than on the other · 0, a torus"),
         Input("height", 3.0, single=True, visible_if=is_("catenoid", "helicoid"),
               help="metres: of the catenoid, from one hoop to the other · of the helicoid, how much it rises in each "
                    "turn"),
         Input("to_helicoid", 0.0, single=True, visible_if=is_("catenoid"),
               help="from 0 to 1: the catenoid bends into the helicoid without stretching, the same surface with "
                    "its points moving · 0, the catenoid · 1, a helicoid (the one it makes: its turn as tall as the "
                    "catenoid's waist round)"),
         Input("turns", 1.5, single=True, visible_if=is_("helicoid"), help="of the spiral"),
         Input("reach", 1.4, single=True, visible_if=is_("Enneper"),
               help="from 0.2 to 3: how far it goes out · past 1.5 it folds over itself"),
         Input("arcs", 3, single=True, visible_if=is_("Scherk"), help="saddles along each side of the checkerboard"),
         Input("divisions", 48, single=True, advanced=True,
               help="of the surface, along u and v: more, smoother and slower")),
        "surface", famous_surface,
        "The surfaces with a name of their own, from their formula: the Möbius band, the Klein bottle, the torus, the "
        "Dupin cyclide, the catenoid that bends into the helicoid with a slider, Enneper, Scherk and Boy. Surfaces of "
        "Tensela, with their u and v: a Grid panels a catenoid roof on them, Isocurves and a Pipe make the steps and the "
        "handrail of a helicoid.",
        icon="famous",
        synonyms=("Möbius band", "Cinta de Möbius", "Banda de Möbius", "Klein bottle", "Botella de Klein", "Torus", "Toro", "Dupin cyclide",
                  "Cíclide", "Catenoid", "Catenoide", "Helicoid", "Helicoide", "Enneper", "Scherk", "Boy surface",
                  "Superficie de Boy", "Superficie famosa"))
    tensela.node(
        "Minimal lattice", "Meshes",
        (Input("pattern", lattices.TYPES[0], single=True, options=lattices.TYPES,
               help="gyroid: twisting channels, without a straight line or a plane · Schwarz P: straight channels "
                    "that cross at right angles · Schwarz D: like a diamond · Neovius: rounder chambers with small "
                    "openings"),
         Input("what", lattices.WHAT[0], single=True, options=lattices.WHAT,
               help="sheet: a closed sheet with its thickness, ready to print · skin: the surface alone, open where "
                    "it is cut · one side: one of its two sides filled, the other empty"),
         Input("volume", None,
               help="a closed body to fill (a box, a sphere, a piece of yours) · empty: a box of its size"),
         Input("size", 3.0, single=True,
               help="metres, without a volume: a number, the side of a cube, or three, its width, depth and height "
                    "(a wall: 4; 0.3; 2.5)"),
         Input("centre", None, single=True, help="without a volume, the middle of the base of the box · empty: at the "
                                                 "origin"),
         Input("cell", 1.0, single=True, help="metres: how often it repeats"),
         Input("thickness", 0.1, single=True, visible_if=lambda e: e.get("what", "sheet") == "sheet",
               help="metres, of the sheet: less than half the cell"),
         Input("level", 0.0, single=True,
               help="from -0.9 to 0.9: moves the surface to one side, wider channels on one side and narrower on the "
                    "other · 0, both alike"),
         Input("detail", 16, single=True, advanced=True,
               help="points along each cell: more, smoother and slower")),
        "mesh", minimal_lattice,
        "The minimal surfaces that repeat in the three directions, without an edge: the gyroid, Schwarz P and D and "
        "Neovius, filling a box or any closed body. A sheet with its thickness, closed and ready to print, the skin "
        "alone, or one of its sides filled: for a lattice wall, the shade of a lamp, a light filling.",
        icon="lattice",
        synonyms=("Gyroid", "Giroide", "TPMS", "Schwarz P", "Schwarz D", "Neovius", "Superficie mínima periódica",
                  "Periodic minimal surface", "Celosía de giroide"))
