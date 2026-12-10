"""Weave."""
import numpy as np
import pytest

from tensela import language
from tensela import weave as W
from tensela.data import ShapeError
from tensela.graph import Graph


@pytest.fixture(autouse=True)
def _english(monkeypatch):
    monkeypatch.setattr(language, "LANGUAGE", "en")


def _cells(shape='squares', columns=6, rows=4):
    g = Graph()
    g.node("Rectangle", "r", width=6.0, height=4.0)
    g.node("Grid", "c", rectangle=g.nodes["r"], columns=columns, rows=rows, shape=shape)
    return g.value("c")


def _strands(data):
    """Each strand as its points, without the padding."""
    out = []
    for p in np.asarray(data.values):
        keep = np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-12]
        out.append(p[keep])
    return out


@pytest.mark.parametrize('shape', ['squares', 'triangles', 'hexagons', 'diamonds'])
def test_each_strand_goes_over_and_under_in_turns(shape):
    strands = W.weave(_cells(shape), lift=0.05, show='strands')
    assert strands.kind.curve and not strands.kind.closed                    # a cloth: the strands end at its border
    for p in _strands(strands):
        heights = np.round(p[::W.SAMPLES, 2], 9)                            # at each crossing, in order
        assert np.all(np.abs(heights) == pytest.approx(0.05))
        assert np.all(np.sign(heights[1:]) != np.sign(heights[:-1]))


def test_two_strands_cross_at_the_middle_of_each_inner_edge_one_above_the_other():
    cells = _cells('squares', 3, 2)
    crossings = np.asarray(W.weave(cells, show='crossings').values)
    assert len(crossings) == 7                                               # the inner edges of 3 × 2 squares
    points = np.vstack([p[::W.SAMPLES] for p in _strands(W.weave(cells, lift=0.1, show='strands'))])
    for c in crossings:
        here = points[np.linalg.norm(points[:, :2] - c[:2], axis=1) < 1e-9]
        assert sorted(np.round(here[:, 2], 9)) == [-0.1, 0.1]


def test_on_squares_with_no_bend_the_strands_run_straight_on_the_diagonal():
    for p in _strands(W.weave(_cells(), show='flat strands')):
        d = p[-1] - p[0]
        assert abs(abs(d[0]) - abs(d[1])) < 1e-9                             # at 45°
        assert np.allclose(np.cross(p - p[0], d)[:, 2], 0, atol=1e-9)        # in a straight line


def test_a_box_gives_four_rings_that_never_end():
    g = Graph()
    g.node("Box", "b")
    rings = W.weave(g.value("b"), show='strands')
    assert rings.kind.closed and len(rings.values) == 4                      # the four hexagons of a woven cube
    assert all(len(p) == 6 * W.SAMPLES for p in _strands(rings))


def test_ribbons_lie_flat_on_a_flat_grid_and_have_their_width():
    ribbons = W.weave(_cells(), width=0.2, lift=0.05)
    v = np.asarray(ribbons.values)
    assert ribbons.kind.faces and np.abs(v[:, 2]).max() == pytest.approx(0.05)
    a, b, c, d = ribbons.kind.faces[W.SAMPLES // 2]
    assert np.linalg.norm(v[a] - v[d]) == pytest.approx(0.2)                 # across the ribbon, half way
    across = [np.linalg.norm(v[a] - v[d]) for a, b, c, d in ribbons.kind.faces]
    assert np.allclose(across, 0.2)                                          # the same all along


def test_by_itself_a_ribbon_is_narrow_in_small_cells_and_wide_in_big_ones():
    g = Graph()
    g.node("Rectangle", "r", width=6.0, height=4.0)
    g.node("Grid", "c", rectangle=g.nodes["r"], columns=[0, 0.05, 0.1, 0.6, 1], rows=8)
    ribbons = W.weave(g.value("c"))
    v = np.asarray(ribbons.values)
    across = [np.linalg.norm(v[a] - v[d]) for a, b, c, d in ribbons.kind.faces]
    assert max(across) > 2 * min(across)


def test_it_weaves_the_cells_of_a_voronoi_and_a_bend_curves_the_strands():
    g = Graph()
    g.node("Rectangle", "r", width=6.0, height=4.0)
    g.node("Random points", "p", region=g.nodes["r"], count=30, seed=3)
    g.node("Voronoi", "v", points=g.nodes["p"], boundary=g.nodes["r"])
    straight = W.weave(g.value("v"), show='strands')
    curved = W.weave(g.value("v"), bend=0.8, show='strands')
    assert len(straight.values) == len(curved.values) > 5
    assert not np.allclose(straight.values, curved.values)


def test_it_says_what_it_needs():
    g = Graph()
    g.node("Point", "p")
    with pytest.raises(ShapeError, match='faces'):
        W.weave(g.value("p"))
    with pytest.raises(ShapeError, match='show'):
        W.weave(_cells(), show='knots')


def test_by_itself_no_two_ribbons_cut_through_each_other_on_the_voronoi_skin():
    pv = pytest.importorskip("pyvista")
    from pathlib import Path
    import tensela
    from tensela.project_file import open_
    cells = open_(Path(tensela.__file__).parent / "templates" / "voronoi-skin.tela").graph.value("cells")
    strands = []
    original = W._ribbons
    try:
        W._ribbons = lambda found, name: (strands.extend(found), original(found, name))[1]
        W.weave(cells)
    finally:
        W._ribbons = original
    ribbons = []
    for strand in strands:
        one = original([strand], None)
        ribbons.append(pv.PolyData(np.asarray(one.values), np.hstack([[4, *f] for f in one.kind.faces])).triangulate())
    for a in range(len(ribbons)):
        for b in range(a + 1, len(ribbons)):
            assert ribbons[a].collision(ribbons[b], contact_mode=0)[1] == 0
