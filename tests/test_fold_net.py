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
