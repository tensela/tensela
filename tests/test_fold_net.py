"""Fold net (package 1 of docs/plan-plegados.md): each fold of the net says whether it is a mountain or a valley and
how many degrees it turns, and the net folds back into the body (at moment 1, the same body: turned, never mirrored).
"""
import sys
from pathlib import Path

import numpy as np
import pytest

from tensela.data import Data, ShapeError
from tensela.folding import fold_net
from tensela.meshes import kind_mesh
from tensela.unrolling import unroll

sys.path.insert(0, str(Path(__file__).parent))
from test_unroll_concave import PLANS, body  # noqa: E402
from test_unrolling import bodies  # noqa: E402


def corners(data: Data) -> np.ndarray:
    return np.unique(np.round(data.values.reshape(-1, 3), 6), axis=0)


def the_same_body(p: np.ndarray, q: np.ndarray) -> bool:
    """Whether `q` is `p` moved and turned, not mirrored: a way to pair their points keeping every distance, with a
    turn (a body with a mirror of its own, a box, also pairs mirrored: those are left aside)."""
    if len(p) != len(q):
        return False
    dp = np.linalg.norm(p[:, None] - p[None], axis=-1)
    dq = np.linalg.norm(q[:, None] - q[None], axis=-1)
    pairs: list = []

    def turned() -> bool:
        a, b = p - p.mean(axis=0), q[pairs] - q[pairs].mean(axis=0)
        u, _, vt = np.linalg.svd(a.T @ b)
        return bool(np.linalg.det(u @ vt) > 0)

    def go(i):
        if i == len(p):
            return turned()
        for j in range(len(q)):
            if j not in pairs and all(abs(dp[i, k] - dq[j, pairs[k]]) < 1e-6 for k in range(i)):
                pairs.append(j)
                if go(i + 1):
                    return True
                pairs.pop()
        return False
    return go(0)


def twisted_prism(turn=25.0, height=2.0):
    """A triangular prism with its top turned: a body without a mirror (a left hand is not a right one), its sides
    folded across a diagonal."""
    a = np.radians([90, 210, 330])
    b = a + np.radians(turn)
    points = np.vstack([np.column_stack([np.cos(a), np.sin(a), np.zeros(3)]) * [2, 2, 1],
                        np.column_stack([2 * np.cos(b), 2 * np.sin(b), np.full(3, height)])])
    faces = [(0, 2, 1), (3, 4, 5)]
    for i in range(3):
        j = (i + 1) % 3
        faces += [(i, j, j + 3), (i, j + 3, i + 3)]
    return Data(points, (), "twisted", kind=kind_mesh(faces))


def known_corners(name):
    if name == "caja":
        return np.array([[x, y, z] for x in (0, 2) for y in (0, 3) for z in (0, 4)], float)
    if name == "pirámide":
        return np.array([[0, 0, 0], [4, 0, 0], [4, 4, 0], [0, 4, 0], [2, 2, 5]], float)
    a = np.linspace(0, 2 * np.pi, 7)[:-1]
    ring = np.column_stack([3 * np.cos(a), 3 * np.sin(a)])
    return np.vstack([np.column_stack([ring, np.zeros(6)]), np.column_stack([ring, np.full(6, 5.0)])])


@pytest.mark.parametrize("seen_from", ["outside", "inside"])
@pytest.mark.parametrize("name", ["caja", "prisma", "pirámide"])
def test_folded_at_one_it_is_the_body_again(name, seen_from):
    folded = fold_net(bodies().value(name), 'folded', seen_from, 1.0)
    q = corners(folded)
    assert the_same_body(known_corners(name), q)
    assert q[:, 2].min() == pytest.approx(0, abs=1e-9)                 # standing on the table, rising from it


@pytest.mark.parametrize("seen_from", ["outside", "inside"])
def test_a_body_without_a_mirror_folds_into_itself_not_its_mirror(seen_from):
    twisted = twisted_prism()
    q = corners(fold_net(twisted, 'folded', seen_from, 1.0))
    assert the_same_body(twisted.values, q)
    assert not the_same_body(twisted.values * [1, 1, -1], q)           # its mirror is another body


def test_the_folds_of_a_box_are_mountains_seen_from_outside_and_valleys_from_inside():
    box = bodies().value("caja")
    assert np.allclose(fold_net(box, 'angles', 'outside').values, 90)
    assert np.allclose(fold_net(box, 'angles', 'inside').values, -90)
    assert fold_net(box, 'mountain').shape == fold_net(box, 'folds').shape == "pliegue 5"
    assert fold_net(box, 'valley', 'inside').shape == "pliegue 5"
    with pytest.raises(ShapeError, match="valle"):
        fold_net(box, 'valley', 'outside')


def test_the_angles_are_how_much_each_fold_turns():
    pyramid = bodies().value("pirámide")
    turns = sorted(fold_net(pyramid, 'angles').values)
    foot = 180 - np.degrees(np.arctan2(5, 2))                       # a side against the base: 111.8°
    assert turns[-3:] == pytest.approx([foot] * 3)
    hexagon = sorted(fold_net(bodies().value("prisma"), 'angles').values)
    assert hexagon == pytest.approx([60] + [90] * 6)                # wall to wall, 60°; wall to cap, 90°


def test_a_concave_body_has_valleys_seen_from_outside():
    ell = body(PLANS["L"], 1.0)
    angles = fold_net(ell, 'angles').values
    assert (angles < 0).sum() >= 1 and (angles > 0).sum() >= 1
    q = corners(fold_net(ell, 'folded', 'outside', 1.0))
    plan = np.asarray(PLANS["L"], float)
    walls = np.vstack([np.column_stack([plan, np.zeros(6)]), np.column_stack([plan, np.ones(6)])])
    assert the_same_body(walls, q)


def test_at_zero_it_is_the_flat_net():
    box = bodies().value("caja")
    flat = fold_net(box, 'folded', 'inside', 0.0)
    assert np.allclose(flat.values, fold_net(box, 'net', 'inside').values)
    half = corners(fold_net(box, 'folded', 'inside', 0.5))
    assert half[:, 2].max() > 0.5                                   # on its way: the walls half raised


def test_the_net_is_that_of_unroll_seen_from_each_side():
    box = bodies().value("caja")
    outline = fold_net(box, 'outline').values[0][:, :2]
    enclosed = abs((outline[:, 0] * np.roll(outline[:, 1], -1) - np.roll(outline[:, 0], -1) * outline[:, 1]).sum())
    assert enclosed / 2 == pytest.approx(2 * (2 * 3 + 3 * 4 + 2 * 4))
    assert len(fold_net(box, 'net').kind.faces) == len(unroll(box).kind.faces) == 6


def test_a_surface_is_not_a_fold_net():
    with pytest.raises(ShapeError, match="Desarrollar"):
        fold_net(Data(np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0.0]]), (), "t", kind=kind_mesh([(0, 1, 2)])))


# Package 2: glue tabs and the numbers of the edges.

def ring_area(q):
    q = q[:, :2]
    return abs((q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum()) / 2


def unique_ring(q):
    """A closed curve without the repeated points that pad it to the length of the longest."""
    keep = np.r_[True, np.abs(np.diff(q, axis=0)).max(axis=1) > 1e-12]
    return q[keep]


@pytest.mark.parametrize("name, joints", [("caja", 7), ("prisma", 11), ("pirámide", 4)])
def test_one_tab_per_joint_and_the_outline_goes_round_them(name, joints):
    from tensela.unrolling import _triangles_cross
    from tensela.folding import _triangles
    s = bodies().value(name)
    tabs = fold_net(s, 'tabs', tabs='one per joint', tab_width=0.2)
    assert tabs.shape == f"pestaña {joints}"                       # an edge of the body, a fold or a joint
    rings = [unique_ring(t)[:, :2] for t in tabs.values]
    outline = fold_net(s, 'outline', tabs='one per joint', tab_width=0.2)
    assert outline.shape == "borde 1 (de 1 a 1)"                     # still a single cut, numbered from 1
    net_area = sum(ring_area(p) for p in [unique_ring(o) for o in fold_net(s, 'outline').values])
    assert ring_area(unique_ring(outline.values[0])) == pytest.approx(net_area + sum(ring_area(r) for r in rings))
    faces = np.array(fold_net(s, 'net').values)[:, :2]
    net = [faces[list(f)] for f in fold_net(s, 'net').kind.faces]
    assert not _triangles_cross(_triangles(rings), _triangles(net), 1e-7)   # no tab lands on the net


def test_a_tab_is_a_trapezoid_and_a_triangle_on_a_short_side():
    from tensela.folding import _tab
    side = np.array([[0.0, 0.0], [1.0, 0.0]])
    t = _tab(side, np.array([0.0, -1.0]), 0.1, 45)
    assert len(t) == 4 and ring_area(t) == pytest.approx(0.1 * (1 + 0.8) / 2)
    assert t[:, 1].min() == pytest.approx(-0.1)                      # out of the face, not into it
    assert len(_tab(side, np.array([0.0, -1.0]), 0.8, 45)) == 3        # too wide for its side: a triangle


def test_the_same_number_on_the_two_sides_of_each_joint():
    from tensela.folding import _turns_into_another
    from tensela.strokes import text_strokes
    box = bodies().value("caja")
    numbers = fold_net(box, 'numbers', number=0.2)
    strokes = sum(2 * (len(text_strokes(str(k), 1)) + _turns_into_another(str(k))) for k in range(1, 8))
    assert numbers.shape == f"trazo {strokes}"
    outline = unique_ring(fold_net(box, 'outline').values[0])[:, :2]
    from tensela.folding import _inside
    points = np.vstack([q[:, :2] for q in numbers.values])
    assert all(_inside(p, outline) for p in points)                  # inside the net, near their edges
    with pytest.raises(ShapeError, match="alto"):
        fold_net(box, 'numbers', number=0)


@pytest.mark.parametrize("label, underlined", [("6", True), ("9", True), ("16", True), ("8", False), ("11", False),
                                               ("10", False), ("69", False), ("7", False)])
def test_six_and_nine_are_underlined(label, underlined):
    from tensela.folding import _turns_into_another
    assert _turns_into_another(label) == underlined


def test_in_the_cutting_file_the_folds_are_scored_the_numbers_engraved_and_the_outline_cut(tmp_path):
    from tensela.connectors.cutting import gather
    box = bodies().value("caja")
    items = [("outline", fold_net(box, 'outline', tabs='one per joint', tab_width=0.2)),
             ("folds", fold_net(box, 'folds')), ("numbers", fold_net(box, 'numbers', number=0.2))]
    lines, _ = gather(items)
    assert sum(op == "cut" for op, _, _ in lines) == 1                # only the outline is cut through
    assert sum(op == "score" for op, _, _ in lines) == len(items[1][1].values)
    assert sum(op == "engrave" for op, _, _ in lines) == len(items[2][1].values)


def test_the_operation_chosen_is_kept_in_the_project(tmp_path):
    from tensela import project_file
    from tensela.graph import Graph
    g = Graph()
    g.node("Box", "box", width=0.3, depth=0.2, height=0.1)
    g.node("Fold net", "folds", body=g.nodes["box"], what="folds")
    project_file.save(g, tmp_path / "p.tela")
    p = project_file.open_(tmp_path / "p.tela")
    p.view.setdefault("folds", {})["operation"] = "v-groove"
    project_file.save(p, tmp_path / "p.tela")
    assert project_file.open_(tmp_path / "p.tela").view["folds"]["operation"] == "v-groove"


# V-grooves, for a thick board (what was kept of package 4).

def groove_widths(g):
    q = g.values
    return [float(np.linalg.norm(np.cross(q[2 * i + 1, 0] - q[2 * i, 0], q[2 * i, 1] - q[2 * i, 0]))
                  / np.linalg.norm(q[2 * i, 1] - q[2 * i, 0])) for i in range(len(q) // 2)]


def test_a_v_groove_is_as_wide_as_its_fold_turns():
    box = bodies().value("caja")
    grooves = fold_net(box, 'grooves', 'inside', thickness=0.005)
    assert grooves.shape == "borde de ranura 10" and grooves.operation == "v-groove"     # two edges, five folds
    assert groove_widths(grooves) == pytest.approx([0.01] * 5)              # 90°: twice the depth
    skin = fold_net(box, 'grooves', 'inside', thickness=0.005, skin=0.001)
    assert groove_widths(skin) == pytest.approx([0.008] * 5)                # the skin is not cut
    hexagon = fold_net(bodies().value("prisma"), 'grooves', 'inside', thickness=0.005)
    assert sorted(groove_widths(hexagon)) == pytest.approx(sorted([2 * 0.005 * np.tan(np.radians(30))]
                                                                  + [0.01] * 6))   # 60° between walls
    folds = fold_net(box, 'folds', 'inside').values
    for k, fold in enumerate(folds):                                      # each fold between its two edges
        d = fold[1] - fold[0]
        n = np.cross([0, 0, 1], d / np.linalg.norm(d))
        sides = [float((grooves.values[2 * k + e, 0] - fold[0]) @ n) for e in (0, 1)]
        assert sorted(sides) == pytest.approx([-0.005, 0.005])


def test_where_two_grooves_meet_their_edges_stop_at_each_other():
    from tensela.folding import _outside_strips
    box = bodies().value("caja")
    grooves = fold_net(box, 'grooves', 'inside', thickness=0.1).values[:, :, :2]
    strips = []
    for k in range(len(grooves) // 2):
        a, b = grooves[2 * k], grooves[2 * k + 1]
        strips.append(np.array([a[0], a[1], b[1], b[0]]))
    for k, edge in enumerate(grooves):                                     # no edge goes into another groove
        others = [q for m, q in enumerate(strips) if m != k // 2]
        assert len(_outside_strips(edge, others, 1e-9)) == 1
        kept = _outside_strips(edge, others, 1e-9)[0]
        assert np.allclose(kept, edge)
    cut = _outside_strips(np.array([[0.0, 0.5], [3.0, 0.5]]), [np.array([[1.0, 0], [2, 0], [2, 1], [1, 1]])], 1e-9)
    assert [np.round(q[:, 0], 6).tolist() for q in cut] == [[0, 1], [2, 3]]   # split in two by a groove across


def test_with_tabs_the_folds_mark_where_each_tab_folds():
    box = bodies().value("caja")
    assert fold_net(box, 'folds', tabs='one per joint').shape == "pliegue 12"   # 5 of the net, 7 of the tabs
    assert np.allclose(fold_net(box, 'angles', tabs='one per joint').values, 90)
    tabs = fold_net(box, 'tabs', tabs='one per joint').values
    bases = fold_net(box, 'folds', tabs='one per joint').values[5:]
    for base, tab in zip(bases, tabs):                                     # each one along the side of its tab
        assert min(np.linalg.norm(tab - p, axis=1).min() for p in base) < 1e-9
    ell = body(PLANS["L"], 1.0)
    angles = fold_net(ell, 'angles', tabs='one per joint').values
    assert len(angles) == 18 and (angles < 0).sum() == 1


def test_the_grooves_go_where_the_fold_closes():
    box = bodies().value("caja")
    with pytest.raises(ShapeError, match="adentro"):                       # seen from outside, all mountains
        fold_net(box, 'grooves', 'outside')
    ell = body(PLANS["L"], 1.0)
    assert fold_net(ell, 'grooves', 'outside', thickness=0.01).mountains == 6   # the inner corner, from here
    with pytest.raises(ShapeError, match="espesor"):
        fold_net(box, 'grooves', 'inside', thickness=0.005, skin=0.005)


@pytest.mark.parametrize("name", ["caja", "prisma", "pirámide"])
def test_folded_in_place_lands_on_the_body_and_does_not_jump(name):
    """With «in place», the net folded all the way lies on the body itself (where it is, as it is turned); so a change
    of the body does not make the folded net jump around."""
    s = bodies().value(name)
    body = corners(s)
    for seen_from in ("outside", "inside"):
        folded = corners(fold_net(s, 'folded', seen_from, 1.0, place='in place'))
        assert np.min(np.linalg.norm(folded[:, None] - body[None], axis=-1), axis=1).max() < 1e-9
    flat = np.asarray(fold_net(s, 'folded', 'outside', 0.0, place='in place').values).reshape(-1, 3)
    span = np.ptp(flat, axis=0)
    assert np.sort(span)[0] < 1e-9                                   # open, it is flat (on the plane of its first face)


def test_without_tabs_it_says_how_to_have_them():
    with pytest.raises(ShapeError, match="una por unión"):
        fold_net(bodies().value("caja"), 'tabs')


WINDOW = r'''
import os, sys, time
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
app = QApplication([]); app.setOrganizationName("Tensela"); app.setApplicationName("Tensela")
from tensela.graph import Graph
from tensela import project_file
S = sys.argv[1]
g = Graph()
g.node("Box", "box", width=0.3, depth=0.2, height=0.1)
g.node("Fold net", "net", body=g.nodes["box"], what="folded", moment=0.0)
project_file.save(g, S + "/fold.tela")
from tensela.ui import window
w = window.Window(); w._continue_without_saving = lambda: True; w.resize(1400, 900); w.show()
w.PLAY_SECONDS = 1.0

def run():
    w.open_(S + "/fold.tela"); w.wait_computation(); app.processEvents()
    w.editor.select("net"); app.processEvents()
    from PySide6.QtWidgets import QLabel
    texts = [l.text() for l in w.panel_node.findChildren(QLabel)]
    assert "Verla plegarse" in texts, texts
    seen = []
    original = w.project.graph.change
    def change(node, input_, value):
        if input_ == "moment":
            seen.append(value)
        return original(node, input_, value)
    w.project.graph.change = change
    w.play_input("net", "moment", 0.0, 1.0)
    for _ in range(400):
        app.processEvents(); w.wait_computation()
        if w._playing is None:
            break
        time.sleep(0.01)
    assert len(seen) > 3 and seen[0] == 0.0 and seen[-1] == 1.0, seen
    v = w.project.graph.value("net").values
    assert abs(float(v[:, 2].max()) - 0.1) < 1e-9, v[:, 2].max()       # folded: the box again, 0.1 high
    w.project.graph.change("net", "what", "net"); w.wait_computation(); w.editor.select("box"); app.processEvents()
    w.editor.select("net"); app.processEvents()
    texts = [l.text() for l in w.panel_node.findChildren(QLabel)]
    assert "Verla plegarse" not in texts, texts                          # only when it shows it folded
    # What the cutting file does with lines on the ground: chosen in the panel, kept in the project.
    from PySide6.QtWidgets import QComboBox
    w.project.graph.change("net", "what", "folds"); w.wait_computation()
    if "net" not in w.project.export:
        w.panel_node.toggle_see.emit("net", True); app.processEvents()
    w.editor.select("box"); app.processEvents(); w.editor.select("net"); app.processEvents()
    lists = [c for c in w.panel_node.findChildren(QComboBox) if c.count() and c.itemText(0).startswith("como viene")]
    assert lists and lists[0].itemText(0) == "como viene: marcar", [c.itemText(0) for c in lists]
    w.panel_node.change_operation.emit("net", "v-groove"); app.processEvents()
    assert w.project.view["net"]["operation"] == "v-groove"
    w.panel_node.change_operation.emit("net", ""); app.processEvents()
    assert "operation" not in w.project.view["net"]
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
'''


def test_the_panel_plays_the_fold(tmp_path):
    """With «folded», the panel has a ▶ that takes the moment from 0 to 1: the net ends as the box."""
    import os
    import subprocess
    env = {**os.environ, "XDG_CONFIG_HOME": str(tmp_path / "config"), "XDG_DATA_HOME": str(tmp_path / "share"),
           "QT_QPA_PLATFORM": "offscreen"}
    script = tmp_path / "fold.py"
    script.write_text(WINDOW)
    done = subprocess.run([sys.executable, str(script), str(tmp_path)], env=env, capture_output=True, text=True,
                          timeout=120)
    assert "ok" in done.stdout, done.stderr[-3000:]
