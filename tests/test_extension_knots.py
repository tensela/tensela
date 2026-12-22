"""The extension Knots and famous surfaces (src/tensela/bundled_extensions/knots): it comes with Tensela, off at
first, like Animation. Its nodes give common geometry: the Knot, a closed curve for the Pipe."""
from pathlib import Path

import numpy as np
import pytest

from tensela import extensions as E
from tensela.data import ShapeError
from tensela.graph import Graph


@pytest.fixture
def home(tmp_path, monkeypatch):
    from tensela import language
    monkeypatch.setattr(language, "LANGUAGE", "en")
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "share"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    yield tmp_path
    for ext_id in list(E.LOADED):
        E.unload(ext_id)


@pytest.fixture
def knots(home):
    found = {e.id: e for e in E.available()}
    E.load(found["knots"])
    g = Graph()
    g.node("Knot", "k")
    return g


def nearest_other(rings, skip=20):
    """How close a set of curves comes to itself, leaving out the points next to each other along a curve."""
    points = np.concatenate(rings)
    which = np.concatenate([np.full(len(r), i) for i, r in enumerate(rings)])
    along = np.concatenate([np.arange(len(r)) for r in rings])
    n = len(rings[0])
    d = np.linalg.norm(points[:, None] - points[None], axis=-1)
    gap = np.abs(along[:, None] - along[None])
    gap = np.minimum(gap, n - gap)
    return d[(which[:, None] != which[None]) | (gap > n // skip)].min()


def test_it_comes_with_tensela_and_is_off(home):
    found = {e.id: e for e in E.available()}
    assert "knots" in found and found["knots"].bundled and not found["knots"].problem
    assert found["knots"].permissions == {}
    assert "knots" not in E.LOADED


def test_the_trefoil_is_a_closed_curve_on_its_torus(knots):
    d = knots.value("k")
    assert d.kind.curve and d.kind.closed and d.values.shape == (400, 3)
    p = d.values
    ring = np.hypot(p[:, 0], p[:, 1])
    assert np.allclose(np.hypot(ring - 2.0, p[:, 2]), 0.8)                  # on the torus of 2 and 0.8
    angle = np.unwrap(np.arctan2(p[:, 1], p[:, 0]))
    assert round((angle[-1] - angle[0]) / (2 * np.pi)) == 2                  # twice round the axis
    assert nearest_other([p]) > 0.5                                         # it never touches itself


def test_p_and_q_sharing_a_factor_give_rings_linked(knots):
    knots.change("k", "p", 2)
    knots.change("k", "q", 4)
    d = knots.value("k")
    assert d.levels == ("curve",) and d.values.shape[:2] == (2, 400)
    assert nearest_other(list(d.values)) > 0.3
    knots.change("k", "p", 3)
    knots.change("k", "q", 6)
    assert knots.value("k").values.shape[0] == 3


def test_every_kind_goes_into_a_pipe(knots):
    knots.node("Pipe", "p", curves=knots.nodes["k"], radius=0.2)
    for shape in ("torus knot", "Lissajous", "figure eight"):
        knots.change("k", "shape", shape)
        knots.change("k", "radius", 2.0)
        assert knots.value("k").kind.closed
        assert knots.value("p").kind is not None
    knots.change("k", "shape", "torus knot")
    knots.change("k", "centre", (5.0, 1.0, 2.0))
    assert np.allclose(knots.value("k").values.mean(axis=0), (5.0, 1.0, 2.0), atol=1e-9)


def test_the_lissajous_and_the_eight_never_touch_themselves(knots):
    knots.change("k", "shape", "Lissajous")
    assert nearest_other([knots.value("k").values]) > 0.05
    knots.change("k", "frequencies", (3, 4, 5))
    assert nearest_other([knots.value("k").values]) > 0.05
    knots.change("k", "shape", "figure eight")
    assert nearest_other([knots.value("k").values]) > 0.2


@pytest.mark.parametrize("what, value, said", [
    ("q", 0, "whole number"),
    ("p", 2.5, "whole number"),
    ("tube", 2.0, "between 0 and the radius"),
    ("radius", 0, "greater than 0"),
])
def test_it_says_what_is_wrong(knots, what, value, said):
    knots.change("k", what, value)
    with pytest.raises(ShapeError, match=said):
        knots.value("k")


def test_the_lissajous_frequencies_must_share_no_factor(knots):
    knots.change("k", "shape", "Lissajous")
    knots.change("k", "frequencies", (2, 4, 5))
    with pytest.raises(ShapeError, match="share no factor"):
        knots.value("k")
    knots.change("k", "frequencies", (3, 2))
    with pytest.raises(ShapeError, match="three frequencies"):
        knots.value("k")


def test_it_speaks_spanish(home, monkeypatch):
    from tensela import language
    found = {e.id: e for e in E.available()}
    E.load(found["knots"])
    monkeypatch.setattr(language, "LANGUAGE", "es")
    assert language.tr("Knot") == "Nudo" and language.tr("figure eight") == "ocho"
    assert found["knots"].said("name") == "Nudos y superficies famosas"


def test_its_own_words_find_it(knots):
    from tensela.nodes import node_kind
    assert node_kind("Trébol").name == "Knot" and node_kind("torus knot").name == "Knot"
    assert node_kind("NURBS Curve").name == "NURBS Curve"           # «Nudos» still finds the knots of a NURBS


# --- Rings -----------------------------------------------------------------------------------------------------------

def test_the_rings_are_those_of_the_addon_they_come_from():
    """Points computed by the add-on for Blender it comes from, with the same settings (and the same seed)."""
    from tensela.bundled_extensions.knots.knots.rings import Rings, ribbons
    b, _ = ribbons(Rings(points=64))
    corner0 = b.reshape(4, 64, 4, 3)[:, :, 0, :]
    assert np.allclose(corner0[0, 0], (0.948247, -0.00384, 0.532831), atol=1e-5)
    assert np.allclose(corner0[0, 10], (0.160888, -0.517166, 0.946166), atol=1e-5)
    assert np.allclose(corner0[3, 63], (0.367394, 0.01993, -0.983134), atol=1e-5)
    b, _ = ribbons(Rings(points=64, count=6, alternate=True, seed=7, randomness=0.8, half_turns=3,
                         eccentricity=0.2, waves=3, twist_waves=5, thickness=0.0))
    band = b.reshape(6, 64, 2, 3)
    assert np.allclose(band[0, 0, 0], (1.269245, -0.024483, 0.250806), atol=1e-5)
    assert np.allclose(band[3, 17, 1], (0.051146, 0.121421, -0.822294), atol=1e-5)
    assert np.allclose(band[5, 63, 1], (0.581504, -0.00479, -1.02342), atol=1e-5)


@pytest.mark.parametrize("half_turns", [0, 1, 2, 3])
def test_a_ribbon_closes_on_itself(half_turns):
    import pyvista as pv
    from tensela.bundled_extensions.knots.knots.rings import Rings, ribbons
    for thickness, loops in ((0.01, 0), (0.0, 1 if half_turns % 2 else 2)):
        b, f = ribbons(Rings(count=1, randomness=0, half_turns=half_turns, thickness=thickness))
        m = pv.PolyData(b[0], np.hstack([[3, *t] for t in f]))
        edges = m.extract_feature_edges(boundary_edges=True, feature_edges=False, manifold_edges=False,
                                        non_manifold_edges=True)
        found = edges.connectivity().point_data["RegionId"].max() + 1 if edges.n_cells else 0
        assert found == loops                     # a body is closed; a band has two edges, a Möbius band one


@pytest.fixture
def rings(home):
    found = {e.id: e for e in E.available()}
    E.load(found["knots"])
    g = Graph()
    g.node("Rings", "r")
    return g


def test_rings_as_ribbons_and_as_curves(rings):
    d = rings.value("r")
    assert d.levels == ("ring",) and d.values.shape == (4, 256 * 4, 3) and d.kind.faces
    rings.change("r", "what", "curves")
    d = rings.value("r")
    assert d.kind.closed and d.values.shape == (4, 256, 3)
    assert np.allclose(np.linalg.norm(d.values, axis=-1).max(), 1.0, atol=0.15)
    rings.node("Pipe", "p", curves=rings.nodes["r"], radius=0.02)
    assert rings.value("p").kind is not None
    rings.change("r", "centre", (3.0, 0.0, 1.0))
    assert np.allclose(rings.value("r").values.reshape(-1, 3).mean(axis=0), (3.0, 0.0, 1.0), atol=0.1)


def test_the_same_seed_gives_the_same_rings(rings):
    first = rings.value("r").values.copy()
    rings.change("r", "seed", 5)
    assert not np.allclose(rings.value("r").values, first)
    rings.change("r", "seed", 0)
    assert np.allclose(rings.value("r").values, first)
    rings.change("r", "randomness", 0)
    rings.change("r", "count", 6)
    rings.change("r", "alternate", True)
    assert rings.value("r").values.shape[0] == 6


@pytest.mark.parametrize("what, value, said", [
    ("count", 0, "whole number"),
    ("count", 65, "64"),
    ("randomness", 1.5, "from 0 to 1"),
    ("half_turns", -1, "whole number"),
    ("radius", 0, "greater than 0"),
    ("step_in", 0.5, "no radius left"),
    ("width", 0, "greater than 0"),
])
def test_rings_say_what_is_wrong(rings, what, value, said):
    rings.change("r", what, value)
    with pytest.raises(ShapeError, match=said):
        rings.value("r")


# --- Famous surface --------------------------------------------------------------------------------------------------

@pytest.fixture
def surface(home):
    found = {e.id: e for e in E.available()}
    E.load(found["knots"])
    g = Graph()
    g.node("Famous surface", "s")
    return g


SURFACES = ("Möbius band", "Klein bottle", "torus", "Dupin cyclide", "catenoid", "helicoid", "Enneper", "Scherk",
            "Boy surface")


@pytest.mark.parametrize("shape", SURFACES)
def test_every_famous_surface_is_a_surface_with_its_u_and_v(surface, shape):
    surface.change("s", "shape", shape)
    d = surface.value("s")
    assert d.kind.name == "surface" and d.kind.grid
    rows, columns = d.kind.grid
    assert d.values.shape[-2:] == (rows * columns, 3) and np.isfinite(d.values).all()
    surface.node("Isocurves", "iso", surface=surface.nodes["s"])
    assert surface.value("iso").kind.curve


def test_the_torus_and_the_catenoid_are_what_their_formula_says(surface):
    surface.change("s", "shape", "torus")
    p = surface.value("s").values
    assert np.allclose(np.hypot(np.hypot(p[:, 0], p[:, 1]) - 2.0, p[:, 2]), 0.8)
    surface.change("s", "shape", "catenoid")
    p = surface.value("s").values
    r = np.hypot(p[:, 0], p[:, 1])
    assert np.allclose(r, 2.0 * np.cosh(p[:, 2] / 2.0))                     # the catenary, turned round its axis
    assert np.ptp(p[:, 2]) == pytest.approx(3.0)


def test_the_catenoid_bends_into_the_helicoid_without_stretching(surface):
    def lengths():
        d = surface.value("s")
        rows, columns = d.kind.grid
        g = d.values.reshape(rows, columns, 3)
        return np.concatenate([np.linalg.norm(np.diff(g, axis=0), axis=-1).ravel(),
                               np.linalg.norm(np.diff(g, axis=1), axis=-1).ravel()])
    first = lengths()
    for k in (0.3, 0.7, 1.0):
        surface.change("s", "to_helicoid", k)
        assert np.allclose(lengths(), first, rtol=2e-3)                      # the same surface, bent


def test_the_helicoid_rises_its_height_in_each_turn(surface):
    surface.change("s", "shape", "helicoid")
    surface.change("s", "height", 3.2)
    surface.change("s", "turns", 2)
    p = surface.value("s").values
    assert np.ptp(p[:, 2]) == pytest.approx(6.4) and np.hypot(p[:, 0], p[:, 1]).max() == pytest.approx(2.0)


def test_a_grid_panels_the_catenoid(surface):
    surface.node("Grid", "g", rectangle=surface.nodes["s"], columns=16, rows=6)
    assert surface.value("g").values.size


def test_scherk_is_a_checkerboard_of_saddles(surface):
    surface.change("s", "shape", "Scherk")
    d = surface.value("s")
    assert d.levels == ("tile",) and d.values.shape[0] == 5                  # 3 by 3, those of one colour
    surface.change("s", "arcs", 4)
    assert surface.value("s").values.shape[0] == 8


@pytest.mark.parametrize("shape, what, value, said", [
    ("torus", "tube", 2.5, "between 0 and the size"),
    ("Möbius band", "width", 5.0, "twice its size"),
    ("Dupin cyclide", "shrink", 1.2, "from 0 to 0.95"),
    ("catenoid", "height", 30.0, "8 times"),
    ("catenoid", "to_helicoid", 2, "from 0 to 1"),
    ("Scherk", "arcs", 0, "whole number"),
    ("torus", "size", 0, "greater than 0"),
])
def test_famous_surfaces_say_what_is_wrong(surface, shape, what, value, said):
    surface.change("s", "shape", shape)
    surface.change("s", what, value)
    with pytest.raises(ShapeError, match=said):
        surface.value("s")


def test_the_klein_bottle_takes_its_tube_and_stays_round_its_ring(surface):
    surface.change("s", "shape", "Klein bottle")
    surface.change("s", "tube", 1.2)
    p = surface.value("s").values
    away = np.hypot(np.hypot(p[:, 0], p[:, 1]) - 2.0, p[:, 2])
    assert away.max() == pytest.approx(1.2, rel=2e-3)                      # the eight reaches as far as its tube
    surface.change("s", "tube", 2.5)
    with pytest.raises(ShapeError, match="between 0 and the size"):
        surface.value("s")


# --- Minimal lattice -------------------------------------------------------------------------------------------------

@pytest.fixture
def lattice(home):
    found = {e.id: e for e in E.available()}
    E.load(found["knots"])
    g = Graph()
    g.node("Minimal lattice", "l")
    g.change("l", "size", 2.0)
    g.change("l", "detail", 10)
    return g


def _made():
    """The module that makes the lattices, as the extension loaded it."""
    import sys
    return next(m for n, m in sys.modules.items() if n.endswith("knots.lattice"))


def _open_edges(d):
    f = np.asarray(d.kind.faces)
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    _, count = np.unique(e, axis=0, return_counts=True)
    return int((count == 1).sum()), int((count > 2).sum())


@pytest.mark.parametrize("pattern", ("gyroid", "Schwarz P", "Schwarz D", "Neovius"))
def test_every_lattice_sheet_is_closed_and_fills_its_box(lattice, pattern):
    lattice.change("l", "pattern", pattern)
    d = lattice.value("l")
    assert _open_edges(d) == (0, 0)                                          # watertight: ready to print
    assert np.allclose(d.values.min(axis=0), (-1, -1, 0), atol=1e-6)        # the box sits on the ground
    assert np.allclose(d.values.max(axis=0), (1, 1, 2), atol=1e-6)


def test_the_skin_opens_only_on_the_faces_of_the_box(lattice):
    lattice.change("l", "what", "skin")
    d = lattice.value("l")
    f = np.asarray(d.kind.faces)
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    edges, count = np.unique(e, axis=0, return_counts=True)
    q = d.values[np.unique(edges[count == 1])]
    on_a_face = np.minimum(np.abs(q - (-1, -1, 0)).min(axis=1), np.abs(q - (1, 1, 2)).min(axis=1)) < 1e-6
    assert len(q) and on_a_face.all()


def test_one_side_is_closed_and_the_level_changes_how_much(lattice):
    lattice.change("l", "what", "one side")
    volumes = []
    for level in (-0.6, 0.0, 0.6):
        lattice.change("l", "level", level)
        d = lattice.value("l")
        assert _open_edges(d) == (0, 0)
        p, f = d.values, np.asarray(d.kind.faces)
        volumes.append(np.einsum("ij,ij->i", p[f[:, 0]], np.cross(p[f[:, 1]], p[f[:, 2]])).sum() / 6)
    assert volumes[0] < volumes[1] < volumes[2] and volumes[1] == pytest.approx(4.0, rel=0.05)   # half the box


def test_a_lattice_fills_a_sphere_and_a_wall(lattice):
    lattice.node("Sphere", "ball", radius=1.0)
    lattice.node("Minimal lattice", "inside", volume=lattice.nodes["ball"])
    lattice.change("inside", "cell", 0.5)
    lattice.change("inside", "detail", 10)
    d = lattice.value("inside")
    assert _open_edges(d) == (0, 0) and np.linalg.norm(d.values, axis=1).max() < 1.01
    lattice.change("l", "size", (4, 0.3, 2.5))
    lattice.change("l", "cell", 0.3)
    assert np.allclose(lattice.value("l").values.max(axis=0), (2, 0.15, 2.5), atol=1e-6)


@pytest.mark.parametrize("what, value, said", [
    ("cell", 0, "greater than 0"),
    ("thickness", 0.6, "half the cell"),
    ("level", 2, "from -0.9 to 0.9"),
    ("detail", 80, "48 points"),
    ("size", (1, 2), "three"),
])
def test_lattices_say_what_is_wrong(lattice, what, value, said):
    lattice.change("l", what, value)
    with pytest.raises(ShapeError, match=said):
        lattice.value("l")


def test_a_lattice_too_fine_is_refused_before_it_is_computed(lattice):
    lattice.change("l", "size", 40)
    lattice.change("l", "cell", 0.2)
    lattice.change("l", "thickness", 0.05)
    with pytest.raises(ShapeError, match="So many cells"):
        lattice.value("l")


def test_the_lattice_is_found_by_its_names(lattice):
    from tensela.nodes import node_kind
    assert node_kind("Giroide").name == node_kind("Gyroid").name == "Minimal lattice"


def test_the_cut_ends_of_a_sheet_are_sharp_and_follow_the_gyroid(lattice):
    """On the faces of the box, the edge of the cut end runs where the sheet's own two skins cross them."""
    made = _made()
    lattice.change("l", "detail", 16)                      # as the node comes: with fewer, its triangles cut the bends
    d = lattice.value("l")
    p, f = d.values, np.asarray(d.kind.faces)
    low, high = np.array([-1, -1, 0.0]), np.array([1, 1, 2.0])
    lying = np.zeros(len(f), dtype=bool)
    for axis in range(3):
        for face in (low[axis], high[axis]):
            lying |= (np.abs(p[f][:, :, axis] - face) < 1e-6).all(axis=1)
    on_a_face = (np.abs(p - low) < 1e-6).any(axis=1) | (np.abs(p - high) < 1e-6).any(axis=1)
    edge = np.intersect1d(np.unique(f[~lying]), np.flatnonzero(on_a_face))
    off = np.abs(np.abs(made._distance("gyroid", *(p[edge].T * 2 * np.pi), 0.0, 2 * np.pi)) - 0.05)
    assert len(edge) > 100 and off.mean() < 0.001 and np.percentile(off, 95) < 0.003      # the sheet is 0.1 thick


def test_a_lattice_leaves_no_loose_crumbs(lattice):
    """In this cube the gyroid only touches two corners: those bits would float, so they are not there."""
    made = _made()
    d = lattice.value("l")
    pieces = [piece.volume() for piece in made._solid(d.values, np.asarray(d.kind.faces)).decompose()]
    assert min(pieces) > made.CRUMB * max(pieces)


def test_bodies_that_overlap_are_filled_as_one(lattice):
    lattice.node("Series", "along", start=0.0, step=0.8, count=2)
    lattice.node("Point", "at", x=lattice.nodes["along"], y=0.0, z=0.0)
    lattice.node("Sphere", "balls", centre=lattice.nodes["at"], radius=0.6)
    lattice.node("Minimal lattice", "in both", volume=lattice.nodes["balls"])
    lattice.change("in both", "cell", 0.5)
    lattice.change("in both", "detail", 10)
    d = lattice.value("in both")
    assert _open_edges(d) == (0, 0)
    assert np.ptp(d.values[:, 0]) == pytest.approx(2.0, abs=0.03) and np.ptp(d.values[:, 1]) < 1.21


def test_a_straight_box_as_volume_is_cut_flat_like_the_lattice_s_own_box(lattice):
    lattice.node("Box", "box", width=3, depth=1, height=2)
    lattice.node("Minimal lattice", "in box", volume=lattice.nodes["box"])
    lattice.change("in box", "cell", 0.5)
    lattice.change("in box", "detail", 10)
    d = lattice.value("in box")
    assert _open_edges(d) == (0, 0)
    p = d.values
    assert np.allclose(p.min(axis=0), (-1.5, -0.5, -1)) and np.allclose(p.max(axis=0), (1.5, 0.5, 1))
    on_faces = np.isclose(np.abs(p[:, 0]), 1.5) | np.isclose(np.abs(p[:, 1]), 0.5) | np.isclose(np.abs(p[:, 2]), 1)
    near = (np.abs(p[:, 0]) > 1.49) | (np.abs(p[:, 1]) > 0.49) | (np.abs(p[:, 2]) > 0.99)
    assert near.sum() and (on_faces[near].mean() > 0.6)                     # the faces are flat, not stepped


WINDOW = r"""
import time
from PySide6.QtWidgets import QApplication
app = QApplication([]); app.setOrganizationName("Tensela"); app.setApplicationName("Tensela")
from tensela import language, places
language.LANGUAGE = "en"
places.preferences().setValue("extensions/on", ["knots"])
from tensela.ui import window
w = window.Window(); w._continue_without_saving = lambda: True; w.resize(1400, 1000); w.show()

def every(menu):
    out = []
    for a in menu.actions():
        out.append(a)
        if a.menu() is not None:
            out += every(a.menu())
    return out

def settle():
    for _ in range(8):
        w.wait_computation(); app.processEvents(); time.sleep(0.02)

for label, node, slider in (("Knots: open the sculpture", "ribbon", "twists.value"),
                            ("Knots: open the catenoid roof", "panels", "to helicoid.value"),
                            ("Knots: open the gyroid wall", "wall", "cell.value")):
    next(a for a in every(w._menu_extensions) if a.text() == label).trigger(); settle()
    assert node in w.project.graph.nodes and not w.last_errors, (label, w.last_errors)
    assert any(c.key == slider for c in w.project.controls), label
from tensela.ui import help as H
kind = w.project.graph.nodes["wall"].kind
assert H.node_url(kind).toString() == "https://tensela.com/manual/extensions/knots/"
print("ok")
"""


def test_in_the_window_its_three_examples_open_from_the_menu(tmp_path):
    import os
    import subprocess
    import sys
    pytest.importorskip("PySide6")
    script = tmp_path / "window.py"
    script.write_text(WINDOW, encoding="utf-8")
    env = {**os.environ, "XDG_CONFIG_HOME": str(tmp_path / "config"), "XDG_DATA_HOME": str(tmp_path / "share"),
           "XDG_CACHE_HOME": str(tmp_path / "cache"), "XDG_RUNTIME_DIR": str(tmp_path),
           "QT_QPA_PLATFORM": "offscreen", "PYTHONPATH": str(Path(__file__).resolve().parent.parent / "src")}
    env.pop("TENSELA_CALCULATE_HERE", None)
    env.pop(E.ENVIRONMENT, None)
    result = subprocess.run([sys.executable, str(script)], env=env, capture_output=True, text=True, timeout=240)
    assert "ok" in result.stdout, result.stdout[-2000:] + result.stderr[-4000:]
