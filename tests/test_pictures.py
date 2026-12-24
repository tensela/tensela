"""An image on the faces (the node Image on faces), and its switch in the 3D view."""

import numpy as np
import pytest
from PIL import Image

from tensela import geometry as geo, pictures
from tensela.data import Data, ShapeError
from tensela.graph import Graph, NodeError
from tensela.project_file import open_, save


@pytest.fixture
def wide(tmp_path):
    """An image twice as wide as high: red on the left, blue on the right."""
    a = np.zeros((100, 200, 3), np.uint8)
    a[:, :100, 0] = a[:, 100:, 2] = 255
    Image.fromarray(a).save(tmp_path / "wide.png")
    return str(tmp_path / "wide.png")


def _panels(width=2.0, height=1.0, count=2):
    p = np.array([[0, 0, 0], [width, 0, 0], [width, 0, height], [0, 0, height]], float)
    return Data(np.stack([p + [width * i, 0, 0] for i in range(count)]), ("panel",), "p", kind=geo.RECTANGLE)


def test_over_everything_each_panel_takes_its_part(wide):
    uv = pictures.lay(_panels(), wide, fit="stretch to fill").picture.uv
    assert np.allclose(uv[0, :, 0], [0, .5, .5, 0]) and np.allclose(uv[1, :, 0], [.5, 1, 1, .5])
    assert np.allclose(uv[:, :, 1], [0, 0, 1, 1])                      # the top of the image, up


def test_on_each_piece_it_is_whole_whatever_way_it_is_turned(wide):
    g = Graph()
    box = g.node("Box", width=2, depth=1, height=1)
    for degrees in (0, 25, 90, 200):
        turned = g.value(g.node("Rotate", geometry=box, degrees=degrees))
        out = pictures.lay(turned, wide, "on each piece")
        uv, p = out.picture.uv, out.values
        assert np.allclose([uv.min(), uv.max()], [0, 1], atol=1e-5)
        # its long side carries the width of the image: 2 m from left to right
        left, right = uv[:, 0] < 0.01, uv[:, 0] > 0.99
        assert np.isclose(np.linalg.norm((p[left].mean(axis=0) - p[right].mean(axis=0))), 2)


def test_cover_cuts_and_whole_image_leaves_a_margin(wide):
    square = _panels(1, 1, 1)
    u = pictures.lay(square, wide, fit="cover").picture.uv[..., 0]
    assert np.allclose([u.min(), u.max()], [.25, .75])
    out = pictures.lay(square, wide, fit="whole image").picture
    assert out.margin and np.allclose([out.uv[..., 1].min(), out.uv[..., 1].max()], [-.5, 1.5], atol=0.02)


@pytest.mark.parametrize("backwards", (False, True))
def test_along_a_curved_surface_it_reads_from_outside(wide, backwards):
    angle = np.linspace(np.pi, 2 * np.pi, 21)[::-1 if backwards else 1]      # half a drum that swells to the south
    points = np.array([[[3 * np.cos(a), 3 * np.sin(a), z] for a in angle] for z in np.linspace(0, 2, 5)])
    data = Data(points.reshape(-1, 3), (), "drum", kind=geo.kind_surface(5, 21))
    uv = pictures.lay(data, wide, plane="along the surface", fit="stretch to fill").picture.uv
    x, z = data.values[:, 0], data.values[:, 2]
    assert uv[x < -2.9, 0].max() < 0.1 and uv[x > 2.9, 0].min() > 0.9        # from the south, left is left
    assert np.allclose(uv[:, 1], z / 2)
    with pytest.raises(ShapeError):
        pictures.lay(_panels(), wide, plane="along the surface")


def test_its_sliders_go_both_ways_and_only_for_what_it_uses(wide):
    from tensela.project_file import automatic_controls
    g = Graph()
    g.node("Image on faces", "i", geometry=g.node("Box"), file=wide, across=-4)
    of = {c.input_: c for c in automatic_controls(g) if c.node == "i"}
    assert (of["across"].minimum, of["across"].maximum) == (-8, 5) and of["up"].minimum < 0 and of["turn"].unit == "°"
    assert of["scale"].minimum > 0 and "width" not in of
    g.change("i", "share", "repeated")
    assert {"width"} == {c.input_ for c in automatic_controls(g) if c.node == "i"} & {"width", "scale"}


def _corners(data):
    """The faces of a loose piece with the place of each corner: (its points, its uv)."""
    uv, start = data.picture.uv, 0
    for face in data.kind.faces:
        yield data.values[list(face)], uv[start:start + len(face)]
        start += len(face)


@pytest.mark.parametrize("degrees", (0, 30))
def test_repeated_it_measures_what_it_says_on_every_side(wide, degrees):
    """2 m across (the image is twice as wide as high: 1 m up) on the six sides of a box, however it is turned."""
    g = Graph()
    box = g.value(g.node("Rotate", geometry=g.node("Box", width=4, depth=3, height=2.5), degrees=degrees))
    out = pictures.lay(box, wide, "repeated", width=2)
    assert out.picture.repeat and out.picture.corners and not out.picture.bare
    for points, uv in _corners(out):
        metres = np.linalg.norm(np.diff(points, axis=0), axis=1)
        assert np.allclose(np.linalg.norm(np.diff(uv, axis=0) * [2, 1], axis=1), metres, atol=1e-5)
        if np.ptp(points[:, 2]) > 1:                     # its rows, level: the same height, the same place
            whole = uv[:, 1] - points[:, 2]
            assert np.allclose(whole, np.round(whole[0]) + (whole[0] - np.round(whole[0])), atol=1e-5)


@pytest.mark.parametrize("shape", ("house", "gable", "drum", "slabs"))
def test_repeated_it_turns_with_the_piece(wide, shape):
    """The brick of the roof and of the floor too: turned or moved, each corner keeps its place in the image."""
    if shape == "house":
        p, faces, levels = np.array([[0, 0, 0], [8, 0, 0], [8, 5, 0], [0, 5, 0], [0, 0, 3], [8, 0, 3], [8, 5, 3],
                                     [0, 5, 3]], float), geo.BOX.faces, ()
    elif shape == "slabs":
        one = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, .03], [1, 0, .03], [1, 1, .03], [0, 1, .03]])
        p, faces, levels = np.stack([one + [i, 0, 0] for i in range(4)]), geo.BOX.faces, ("slab",)
    elif shape == "gable":
        p, levels = np.array([[0, 0, 0], [4, 0, 0], [4, 5, 0], [0, 5, 0], [0, 0, 2.5], [4, 0, 2.5], [4, 5, 2.5],
                              [0, 5, 2.5], [2, 0, 4], [2, 5, 4]], float), ()
        faces = ((0, 3, 2, 1), (1, 2, 6, 5), (3, 0, 4, 7), (0, 1, 5, 8, 4), (2, 3, 7, 9, 6), (5, 6, 9, 8), (7, 4, 8, 9))
    else:
        t, levels = np.linspace(0, 2 * np.pi, 48, endpoint=False), ()
        p = np.vstack([np.c_[2 * np.cos(t), 2 * np.sin(t), np.full(48, z)] for z in (0., 3.)])
        faces = tuple((i, (i + 1) % 48, 48 + (i + 1) % 48, 48 + i) for i in range(48)) \
            + (tuple(range(48))[::-1], tuple(range(48, 96)))
    kind, first = geo.Kind("mesh", faces), None
    for degrees in (0, 17, 90, 133, 180, 260, 341):
        a = np.radians(degrees)
        turned = p @ np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]]) + [3, -7, 0]
        uv = pictures.lay(Data(turned, levels, "p", kind=kind), wide, "repeated", width=2).picture.uv
        first = uv if first is None else first
        away = uv - first
        assert np.allclose(away, np.round(away), atol=1e-4), (shape, degrees)


def test_a_tile_turned_on_the_floor_takes_its_image_with_it(wide):
    g = Graph()
    tile = g.node("Box", width=2, depth=1, height=.05)
    still, turned = (pictures.lay(g.value(g.node("Rotate", geometry=tile, degrees=d)), wide, "on each piece").picture.uv
                     for d in (0, 35))
    assert np.allclose(still, turned, atol=1e-5)


def test_repeated_on_a_curve_it_goes_along(wide):
    angle = np.linspace(np.pi, 2 * np.pi, 81)
    points = np.array([[[3 * np.cos(a), 3 * np.sin(a), z] for a in angle] for z in (0, 1, 2)])
    data = Data(points.reshape(-1, 3), (), "drum", kind=geo.kind_surface(3, 81))
    uv = pictures.lay(data, wide, "repeated", width=2).picture.uv
    assert np.isclose(np.ptp(uv[:, 0]), 3 * np.pi / 2, atol=0.01) and np.isclose(np.ptp(uv[:, 1]), 2)


def test_the_facets_of_a_curve_do_not_start_the_image_again(wide):
    """A round body: its facets take it from few directions, not each one from its own plane."""
    n = 48
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ring = np.stack([np.cos(t), np.sin(t)], axis=1)
    points = np.vstack([np.c_[ring, np.zeros(n)], np.c_[ring, np.full(n, 3.0)]])
    faces = tuple((i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)) \
        + (tuple(range(n))[::-1], tuple(range(n, 2 * n)))
    out = pictures.lay(Data(points, (), "c", kind=geo.Kind("mesh", faces)), wide, "repeated", width=2)
    sides = [uv for (_, uv) in list(_corners(out))[:n]]
    breaks = sum(not np.allclose(a[1], b[0], atol=1e-5) for a, b in zip(sides, sides[1:] + sides[:1]))
    assert breaks <= 4


def test_moved_scaled_turned_and_mirrored(wide):
    square = _panels(2, 1, 1)                                             # the same proportions as the image
    lay = lambda **k: pictures.lay(square, wide, **k).picture
    assert np.allclose(lay().uv, [[[0, 0], [1, 0], [1, 1], [0, 1]]]) and not lay().margin
    moved = lay(across=0.5, up=0.25)
    assert np.allclose(moved.uv[0, 0], [-.25, -.25]) and moved.margin     # a quarter of the image to the right, and up
    assert np.allclose(lay(scale=2).uv[0, 0], [.25, .25])
    assert np.allclose(lay(mirror="left to right").uv[0, 0], [1, 0])
    assert np.allclose(lay(mirror="top to bottom").uv[0, 0], [0, 1])
    # a quarter of a turn anticlockwise: what was at the right of the image is seen above
    assert np.allclose(pictures.lay(_panels(2, 2, 1), wide, "on each piece", fit="stretch to fill", turn=90)
                       .picture.uv[0, 2], [1, 0])


def test_one_number_for_each_piece(wide):
    data = _panels(1, 1, 3)
    out = pictures.lay(data, wide, "on each piece", turn=Data([0., 90., 180.], ("panel",), "t")).picture.uv
    assert np.allclose(out[0, 0], out[2, 2]) and not np.allclose(out[0], out[1])
    with pytest.raises(ShapeError):
        pictures.lay(data, wide, turn=Data([0., 90.], ("other",), "t"))
    for wrong in (dict(scale=0), dict(share="repeated", width=-1)):
        with pytest.raises(ShapeError):
            pictures.lay(data, wide, **wrong)


@pytest.mark.parametrize("faces, how_many", (("only the front", 1), ("front and back", 2), ("the walls", 4),
                                             ("floors and roofs", 2)))
@pytest.mark.parametrize("share", [s for s in pictures.SHARES if s != "on its flat net"])      # (there the net says it)
def test_which_faces_take_it(wide, faces, how_many, share):
    g = Graph()
    house = g.value(g.node("Box", width=10, depth=8, height=3))
    out = pictures.lay(house, wide, share, "automatic" if share != "on each piece" else "elevation", faces=faces)
    dressed = [points for points, uv in _corners(out) if uv.min() > pictures.BARE / 2]
    assert len(dressed) == how_many and out.picture.bare
    if faces == "only the front":                                          # the façade to the south, not the roof
        assert np.allclose(dressed[0][:, 1], house.values[:, 1].min())
    slab = g.value(g.node("Box", "slab", width=10, depth=8, height=.2))
    top = [p for p, uv in _corners(pictures.lay(slab, wide, faces="only the front")) if uv.min() > pictures.BARE / 2]
    assert len(top) == 1 and np.ptp(top[0][:, 2]) < 1e-9


def test_polygons_with_different_sides_go_by_their_corners(wide):
    from tensela.ui.viewer import _by_corners, to_mesh
    g = Graph()
    cells = g.value(g.node("Thicken", rectangle=g.node("Voronoi", points=geo.point(
        Data([1., 3, 5, 2, 4.5], ("site",)), Data([1., .7, 1.2, 3, 3.1], ("site",)), 0.), boundary=g.node(
            "Rectangle", width=6, height=4)), thickness=.3))
    out = pictures.lay(cells, wide, "repeated", width=2)
    uv, mesh = pictures.places(out), to_mesh(out)
    loose = _by_corners(mesh, uv)
    assert loose.n_points == len(uv) and loose.n_cells == mesh.n_cells and np.isfinite(uv).all()


def test_the_form_does_not_change_and_moved_pieces_keep_the_image(wide):
    g = Graph()
    box = g.node("Box")
    laid = g.node("Image on faces", geometry=box, file=wide)
    assert np.array_equal(g.value(laid).values, g.value(box).values)
    moved = g.node("Move", geometry=laid, vector=g.node("Point", x=g.node("Series", count=3, step=4)))
    end = g.value(g.node("Scale", geometry=g.node("Rotate", geometry=moved, degrees=40), factor=2))
    assert end.levels and end.picture.uv.shape == (3, 8, 2)
    assert np.allclose(end.picture.uv, g.value(laid).picture.uv)
    by_corners = g.node("Image on faces", geometry=box, file=wide, share="repeated", faces="the walls")
    turned = g.value(g.node("Rotate", geometry=by_corners, degrees=40))
    assert turned.picture.bare and np.allclose(turned.picture.uv, g.value(by_corners).picture.uv)
    assert not hasattr(g.value(g.node("Centroid", geometry=laid)), "picture")


def test_what_it_cannot_take_is_said(wide):
    g = Graph()
    with pytest.raises(NodeError):
        g.value(g.node("Image on faces", geometry=g.node("Circle"), file=wide))
    with pytest.raises(NodeError):
        g.value(g.node("Image on faces", geometry=g.node("Box"), file="not-there.png"))


def test_the_view_draws_it_and_its_switch_takes_it_off(wide):
    import pyvista as pv
    from tensela.ui import viewer
    g = Graph()
    data = g.value(g.node("Image on faces", geometry=g.node("Box"), file=wide))
    seen = {}
    for style in ("solid", "model", "x-ray"):
        for on in (True, False):
            plotter = pv.Plotter(off_screen=True, window_size=(100, 100))
            viewer.prepare(plotter)
            actor = viewer.draw(plotter, "b", data, style_name_view=style, images=on, outlines=False)
            plotter.view_xz()
            image = plotter.screenshot(None)[..., :3].astype(int)
            seen[style, on] = (actor.texture is not None, image[50, 30], image[50, 70])
            plotter.close()
    for style in ("solid", "model"):
        there, left, right = seen[style, True]
        assert there and left[0] > 150 > left[2] and right[2] > 150 > right[0]
        assert not seen[style, False][0]
    assert not seen["x-ray", True][0]


@pytest.mark.parametrize("share", ("over everything", "repeated"))
def test_a_face_without_image_is_seen_with_its_colour(wide, share):
    import pyvista as pv
    from tensela.ui import viewer
    g = Graph()
    data = pictures.lay(g.value(g.node("Box")), wide, share, faces="the walls")
    plotter = pv.Plotter(off_screen=True, window_size=(100, 100))
    viewer.prepare(plotter, axes=False)
    viewer.draw(plotter, "b", data, color="#808080", outlines=False)
    plotter.view_xy()
    top = plotter.screenshot(None)[50, 50, :3].astype(int)
    plotter.view_xz()
    side = plotter.screenshot(None)[50, 30, :3].astype(int)
    plotter.close()
    assert np.ptp(top) < 12 and 80 < top.mean() < 200 and np.ptp(side) > 100


def test_a_file_that_disappears_leaves_the_piece_with_its_colour(wide):
    from pathlib import Path
    from tensela.ui import viewer
    g = Graph()
    data = g.value(g.node("Image on faces", geometry=g.node("Box"), file=wide))
    Path(wide).unlink()
    assert viewer._texture_image(data.picture, "#ffffff") is None


def test_the_project_keeps_the_switch_and_the_path(tmp_path, wide):
    from tensela.project_file import Project
    g = Graph()
    g.node("Image on faces", "i", geometry=g.node("Box"), file="wide.png")
    save(Project(g, ["i"], look={"style": "solid", "images": False}), tmp_path / "p.tela")
    again = open_(tmp_path / "p.tela")
    assert again.look["images"] is False
    assert again.graph.value("i").picture.file == str((tmp_path / "wide.png").resolve())


WINDOW = r"""
import os, sys
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
app = QApplication([]); app.setOrganizationName("Tensela"); app.setApplicationName("Tensela")
from tensela.ui import window
w = window.Window(); w._continue_without_saving = lambda: True; w.resize(1200, 800); w.show()

def textured():
    app.processEvents()
    return [a.texture is not None for a in w.viewer._actors.values()]

def run():
    w.open_(sys.argv[1]); w.wait_computation()
    assert w.viewer.images and textured() == [True]
    w.put_images(False)
    assert textured() == [False] and w.project.look["images"] is False
    assert all(not a.isChecked() for a in w._actions_images)
    w.put_style_name_view("model")
    assert textured() == [False]
    w.put_images(True)
    assert textured() == [True]
    print("ok", flush=True)
    os._exit(0)

def safely():
    try:
        run()
    except Exception:
        import traceback; traceback.print_exc(); os._exit(4)
QTimer.singleShot(500, safely)
QTimer.singleShot(60000, lambda: os._exit(3))
app.exec()
"""


def test_the_switch_in_the_window(tmp_path, wide):
    """«Images» in the style button: off, the pieces are drawn with their colour; it is saved with the project."""
    import os
    import subprocess
    import sys
    from tensela.project_file import Project
    pytest.importorskip("PySide6")
    g = Graph()
    g.node("Image on faces", "i", geometry=g.node("Box"), file="wide.png")
    save(Project(g, ["i"]), tmp_path / "p.tela")
    script = tmp_path / "images.py"
    script.write_text(WINDOW)
    env = {**os.environ, "XDG_CONFIG_HOME": str(tmp_path / "config"), "XDG_DATA_HOME": str(tmp_path / "share"),
           "QT_QPA_PLATFORM": "offscreen"}
    r = subprocess.run([sys.executable, "-W", "ignore", str(script), str(tmp_path / "p.tela")], env=env,
                       capture_output=True, text=True, timeout=100)
    assert r.returncode == 0 and "ok" in r.stdout, r.stdout[-2000:] + r.stderr[-3000:]
