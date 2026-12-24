"""The art drawn on the piece opened flat: its place on each face, and the template to draw it on."""

import re
import xml.etree.ElementTree as ET

import numpy as np
import pytest
from PIL import Image

from tensela import nets, pictures
from tensela.connectors.art_template import export_template, gather, svg
from tensela.data import Data, ShapeError
from tensela.folding import fold_net
from tensela.geometry import CURVE
from tensela.graph import Graph
from tensela.meshes import kind_mesh


def box(x=2.0, y=3.0, z=4.0, at=(0, 0, 0), turn=0.0):
    p = np.array([[a, b, c] for c in (0, z) for a, b in ((0, 0), (x, 0), (x, y), (0, y))], float)
    c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
    p = p @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]) + at
    return Data(p, (), "box", kind=kind_mesh(BOX))


BOX = ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))


def several(*boxes):
    return Data(np.stack([b.values for b in boxes]), ("piece",), "boxes", kind=boxes[0].kind)


def by_place(data, net=None):
    """Each corner of each face as (its place in space, on which plane, its place on the sheet)."""
    net = net or data.net
    v, c = data.values.reshape(-1, 3), net.corners.reshape(-1, 2)
    i, out = 0, {}
    for f in data.kind.faces:
        p = v[list(f)]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        n = n / np.linalg.norm(n)
        for k in range(len(f)):
            out[tuple(np.round([*p[k], *np.abs(n)], 5) + 0.0)] = c[i + k]
        i += len(f)
    return out


@pytest.fixture
def net_art(tmp_path):
    """An image whose colour says where it is: red across, green up."""
    y, x = np.mgrid[0:500, 0:375]
    a = np.stack([x / 374 * 255, (499 - y) / 499 * 255, np.zeros_like(x)], axis=-1).astype(np.uint8)
    Image.fromarray(a).save(tmp_path / "art.png")
    return str(tmp_path / "art.png")


@pytest.mark.parametrize("seen_from", ["outside", "inside"])
def test_the_body_and_its_fold_net_agree_on_where_each_corner_lies(seen_from):
    body = box()
    mine = by_place(body, nets.of(body))
    folded = by_place(fold_net(body, 'folded', seen_from, 1.0, 'in place'))
    assert len(mine) == 24 and mine.keys() == folded.keys()
    assert all(np.allclose(mine[k], folded[k], atol=1e-9) for k in mine)


def test_the_net_is_seen_from_outside_never_mirrored():
    body = box()
    net = nets.of(body)
    corners = net.corners.reshape(-1, 4, 2)
    for face, q in zip(BOX, corners):                    # (its faces turn anticlockwise seen from outside)
        x, y = q.T
        assert (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() > 0


def test_the_image_stays_with_its_face_as_the_net_folds(net_art):
    uv = [pictures.lay(fold_net(box(), 'folded', 'outside', m), net_art, 'on its flat net').picture.uv
          for m in (0.0, 0.5, 1.0)]
    assert np.allclose(uv[0], uv[1]) and np.allclose(uv[0], uv[2])
    assert uv[0].min() >= 0 and uv[0].max() <= 1


def test_the_page_drawn_whole_falls_exactly_on_the_net(net_art):
    body = box()
    net = nets.of(body)
    x0, y0, x1, y1 = net.page
    out = pictures.lay(body, net_art, 'on its flat net', fit='stretch to fill')
    there = (net.corners - [x0, y0]) / [x1 - x0, y1 - y0]
    assert np.allclose(out.picture.uv, there, atol=1e-6) and out.picture.corners and not out.picture.margin


@pytest.mark.parametrize("shape", ["extruded", "table"])
def test_a_body_in_triangles_or_with_feet_keeps_every_side(shape):
    g = Graph()
    if shape == "extruded":
        plan = g.node("Rectangle", "r", width=4.0, height=3.0)
        body = g.value(g.node("Extrude", "e", curve=plan, vector=(0, 0, 1.0), caps=True))
    else:                                                # its two feet are on the same plane, apart from each other
        plan = [(0, 0), (1, 0), (1, 2), (3, 2), (3, 0), (4, 0), (4, 3), (0, 3)]
        n = len(plan)
        p = np.array([(x, y, z) for y in (0, 1.5) for x, z in plan], float)
        body = Data(p, (), "table", kind=kind_mesh((tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1)),
                                                    *((i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)))))
    net = nets.of(body)
    i = 0
    v = body.values.reshape(-1, 3)
    for f in body.kind.faces:                            # every side keeps its length
        p, q = v[list(f)], net.corners.reshape(-1, 2)[i:i + len(f)]
        assert np.allclose(np.linalg.norm(p - np.roll(p, 1, 0), axis=1), np.linalg.norm(q - np.roll(q, 1, 0), axis=1),
                           atol=1e-6)
        i += len(f)


def test_equal_pieces_share_the_art_and_different_ones_go_side_by_side():
    alike = several(box(), box(at=(10, 0, 0)), box(at=(0, 20, 0), turn=30))
    net = nets.of(alike)
    assert np.allclose(net.corners[0], net.corners[1]) and np.allclose(net.corners[0], net.corners[2])
    assert net.page == pytest.approx(nets.of(box()).page)
    different = nets.of(several(box(), box(1, 1, 1, at=(10, 0, 0)), box(at=(20, 0, 0))))
    assert np.allclose(different.corners[0], different.corners[2])
    assert different.corners[1][:, 0].min() > different.corners[0][:, 0].max()
    assert len(different.cut) == 2 and {piece for piece, *_ in different.names} == {1, 2}


def test_moving_keeps_the_net_of_what_folds(net_art):
    g = Graph()
    body = g.node("Box", "b", width=2.0, depth=3.0, height=4.0)
    fold = g.node("Fold net", "f", body=body, what="folded", moment=0.5)
    moved_ = g.node("Move", "m", geometry=fold, vector=(5.0, 0, 0))
    moved = g.value(moved_)
    assert np.allclose(moved.net.corners, g.value(fold).net.corners)
    assert g.value(g.node("Image on faces", "i", geometry=moved_, file=net_art, share="on its flat net")).picture


@pytest.mark.parametrize("what", ["surface", "curve"])
def test_without_a_net_it_says_what_it_needs(what, net_art):
    p = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], float)
    data = Data(p, (), "x", kind=kind_mesh(((0, 1, 2, 3),)) if what == "surface" else CURVE)
    with pytest.raises(ShapeError, match="closed body|cuerpo cerrado"):
        nets.of(data)
    with pytest.raises(ShapeError):
        export_template("x.svg", [("x", data)])


def test_the_template_is_at_its_real_size_and_names_every_face(tmp_path):
    [path] = export_template(tmp_path / "t.svg", [("box", box(0.2, 0.3, 0.4))])
    root = ET.fromstring(path.read_text(encoding="utf-8"))
    net = nets.of(box(0.2, 0.3, 0.4))
    assert float(root.get("width")[:-2]) == pytest.approx((net.page[2] - net.page[0]) * 1000, abs=0.01)
    assert float(root.get("height")[:-2]) == pytest.approx((net.page[3] - net.page[1]) * 1000, abs=0.01)
    space = "{http://www.w3.org/2000/svg}"
    layers = {g.get("id"): g for g in root.iter(space + "g")}
    assert list(layers) == ["art", "names", "folds", "cut"] and len(layers["art"]) == 0
    assert len(layers["names"]) == 6 and len(layers["folds"]) == 5 and len(layers["cut"]) == 1


def test_the_names_read_upright_on_the_body():
    body = box()
    net = nets.of(body)
    corners = net.corners.reshape(-1, 4, 2)
    turns = {face: turn for _, (face, _), _, turn, _ in net.names}
    for face, k in (("front", 2), ("right side", 3), ("back", 4), ("left side", 5)):
        up = corners[k][3] - corners[k][0]               # from the foot of the wall to its top
        angle = np.degrees(np.arctan2(up[1], up[0])) - 90
        assert np.cos(np.radians(angle - turns[face])) == pytest.approx(1, abs=1e-6)


def test_the_same_net_shown_twice_gives_one_template(net_art, tmp_path):
    body = box()
    folded, flat = fold_net(body, 'folded', 'outside', 0.3), fold_net(body, 'net')
    seen = [("a", folded), ("b", flat), ("c", pictures.lay(body, net_art, 'on its flat net')), ("other", box(1, 1, 1))]
    assert len(gather(seen)) == 1                        # what brings its net goes before the loose bodies
    assert len(export_template(tmp_path / "t.svg", [("a", box()), ("b", box(1, 1, 1))])) == 2
    assert re.search(r'viewBox="0 0 [\d.]+ [\d.]+"', svg(nets.of(body)))
