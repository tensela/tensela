"""The extension Origami (extensions/origami): folding patterns that fold with a slider. It comes apart from Tensela,
as a .zip, like Packaging."""
import zipfile
from pathlib import Path

import numpy as np
import pytest

from tensela import extensions as E
from tensela.data import ShapeError
from tensela.graph import Graph

HERE = Path(__file__).resolve().parent
FOLDER = HERE.parent / "extensions" / "origami"


def zipped(target: Path) -> Path:
    with zipfile.ZipFile(target, "w") as z:
        for f in sorted(FOLDER.rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts:
                z.write(f, f"origami/{f.relative_to(FOLDER)}")
    return target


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
def fold(home):
    E.load(E.install(zipped(home / "origami.zip")))
    g = Graph()

    def make(**inputs):
        name = f"o{len(g.nodes)}"
        g.node("Origami", name, **inputs)
        return g.value(name)
    return make


def _faces(data):
    points = np.asarray(data.values, float).reshape(-1, 3)
    return [points[list(face)] for face in data.kind.faces]


def test_miura_folds_rigidly_its_faces_never_bend(fold):
    flat = _faces(fold(what="sheet", columns=5, rows=4, angle=65))
    for moment in (0.1, 0.35, 0.6, 0.9):
        folded = _faces(fold(what="folded", columns=5, rows=4, angle=65, moment=moment))
        assert len(folded) == len(flat) == 20
        for f, g in zip(flat, folded):
            sides = lambda p: np.linalg.norm(np.roll(p, -1, axis=0) - p, axis=1)
            assert np.allclose(sides(f), sides(g), atol=1e-9)                 # every side keeps its length
            diagonal = lambda p: np.linalg.norm(p[2] - p[0])
            assert diagonal(f) == pytest.approx(diagonal(g), abs=1e-9)        # and every face its angles
            normal = np.cross(g[1] - g[0], g[3] - g[0])
            assert abs(np.dot(g[2] - g[0], normal)) < 1e-12                   # and stays flat


def test_it_starts_flat_and_folds_up_and_in(fold):
    flat = np.asarray(fold(what="folded", moment=0.0).values, float)
    assert np.allclose(flat[:, 2], 0)
    half = np.asarray(fold(what="folded", moment=0.5).values, float)
    closed = np.asarray(fold(what="folded", moment=1.0).values, float)
    assert np.ptp(half[:, 2]) > 0 and np.ptp(closed[:, 0]) < np.ptp(half[:, 0]) < np.ptp(flat[:, 0])
    assert np.ptp(closed[:, 0]) == pytest.approx(0, abs=1e-12)                # folded flat on itself
    assert np.allclose(half[:, :2].min(axis=0), -half[:, :2].max(axis=0))     # in the middle of the ground


def test_its_creases_are_mountains_or_valleys_on_their_layers(fold):
    mountains = fold(what="mountains", columns=4, rows=3)
    valleys = fold(what="valleys", columns=4, rows=3)
    inner = 4 * 2 + 3 * 3                     # along and across the zigzag, without the edge of the sheet
    m, v = np.asarray(mountains.values).shape[0], np.asarray(valleys.values).shape[0]
    assert m and v and m + v == inner
    assert mountains.operation == "mountain" and valleys.operation == "valley"
    # At each inner vertex of a Miura-ori meet three of one kind and one of the other (Maekawa: they differ by 2).
    ends = {}
    for kind, lines in (("m", mountains), ("v", valleys)):
        for seg in np.asarray(lines.values, float):
            for p in seg:
                key = tuple(np.round(p[:2], 9))
                ends.setdefault(key, []).append(kind)
    inner_vertices = [k for k, kinds in ends.items() if len(kinds) == 4]
    assert inner_vertices and all(abs(kinds.count("m") - kinds.count("v")) == 2 for kinds in
                                  (ends[k] for k in inner_vertices))


def test_the_cut_goes_round_the_sheet(fold):
    cut = fold(what="cut", columns=3, rows=2, length=0.1, width=0.08, angle=70)
    ring = np.asarray(cut.values, float)[0]
    assert np.allclose(ring[0], ring[-1]) and cut.operation == "cut"
    assert len(ring) == 2 * (3 + 2) + 1
    perimeter = np.linalg.norm(np.diff(ring, axis=0), axis=1).sum()
    assert perimeter == pytest.approx(2 * (3 * 0.08 + 2 * 0.1))


def test_with_thickness_each_face_is_a_plate(fold):
    paper = fold(what="folded", columns=3, rows=2, moment=0.4)
    plates = fold(what="folded", columns=3, rows=2, moment=0.4, thickness=0.004)
    assert len(plates.kind.faces) > len(paper.kind.faces)
    flat = np.asarray(fold(what="folded", columns=3, rows=2, moment=0.0, thickness=0.004).values,
                      float).reshape(-1, 3)
    assert np.ptp(flat[:, 2]) == pytest.approx(0.004)                         # flat: one plate thick


def test_with_thickness_it_folds_as_far_as_its_plates_let_it(fold):
    """Plates cannot fold flat on themselves: with thickness, the moment 1 is as far as they go, and every moment on
    the way gives its plates (no face left without its plate near the end)."""
    for moment in np.linspace(0, 1, 21):
        fold(what="folded", columns=12, rows=6, angle=50, moment=moment, thickness=0.006)
    paper = np.asarray(fold(what="folded", columns=12, rows=6, angle=50, moment=1.0).values, float)
    thick = np.asarray(fold(what="folded", columns=12, rows=6, angle=50, moment=1.0, thickness=0.006).values,
                       float).reshape(-1, 3)
    assert np.ptp(paper[:, 0]) == pytest.approx(0, abs=1e-12) and np.ptp(thick[:, 0]) > 0.05


@pytest.fixture
def facade(home):
    """A facade of 4 × 3 panels of 1 × 1 m, standing (in elevation), with an Origami on its panels."""
    E.load(E.install(zipped(home / "origami.zip")))
    g = Graph()
    g.node("Rectangle", "wall", width=4.0, height=3.0, plane="elevation")
    g.node("Grid", "panels", rectangle=g.nodes["wall"], columns=4, rows=3)

    def make(**inputs):
        name = f"o{len(g.nodes)}"
        g.node("Origami", name, **{"panels": g.nodes["panels"], "columns": 3, "rows": 2, **inputs})
        return g.value(name)
    return make


def test_on_panels_each_panel_gets_its_own_sheet_that_fills_it(facade):
    flat = facade(what="sheet")
    one = 3 * 2
    assert len(flat.kind.faces) == 12 * one
    p = np.asarray(flat.values, float)
    assert np.ptp(p[:, 1]) == pytest.approx(0, abs=1e-9)                    # on the wall, in elevation
    assert np.ptp(p[:, 0]) == pytest.approx(4.0) and np.ptp(p[:, 2]) == pytest.approx(3.0)
    for module in range(12):                                                  # each inside its own square metre
        q = p[module * 12:(module + 1) * 12]
        assert np.ptp(q[:, 0]) <= 1 + 1e-9 and np.ptp(q[:, 2]) <= 1 + 1e-9


def test_on_panels_each_folds_with_its_own_moment(facade):
    moments = [i / 11 for i in range(12)]
    folded = np.asarray(facade(what="folded", moment=moments).values, float)
    depth = [np.ptp(folded[k * 12:(k + 1) * 12, 1]) for k in range(12)]      # out of the wall: how much it opened
    assert depth[0] == pytest.approx(0, abs=1e-9) and all(a < b for a, b in zip(depth, depth[1:]))
    same = np.asarray(facade(what="folded", moment=0.5).values, float)
    assert np.allclose([np.ptp(same[k * 12:(k + 1) * 12, 1]) for k in range(12)], np.ptp(same[:12, 1]))


def test_on_panels_the_cut_and_the_creases_go_to_each_panel(facade):
    assert len(facade(what="cut").values) == 12
    m, v = facade(what="mountains"), facade(what="valleys")
    inner = (2 - 1) * 3 + (3 - 1) * 2
    assert len(m.values) + len(v.values) == 12 * inner and m.operation == 'mountain'
    plates = facade(what="folded", moment=0.6, thickness=0.004)
    assert len(plates.kind.faces) > 12 * 6


def test_on_panels_one_moment_each_or_a_single_one(facade):
    with pytest.raises(ShapeError, match="12 panels and 5 moments"):
        facade(what="folded", moment=[0.1, 0.2, 0.3, 0.4, 0.5])
    with pytest.raises(ShapeError, match="too narrow"):
        facade(what="sheet", angle=15, columns=1, rows=40)


@pytest.mark.parametrize("inputs, said", [
    (dict(angle=90), "from 15 to 85"),
    (dict(columns=0), "from 1 to 200"),
    (dict(length=0), "above 0"),
    (dict(thickness=-1), "below 0"),
])
def test_what_cannot_be_is_told(fold, inputs, said):
    with pytest.raises(ShapeError, match=said):
        fold(**inputs)


def _sides(data):
    """The length of every side of every face, in order."""
    return np.concatenate([np.linalg.norm(np.roll(p, -1, axis=0) - p, axis=1) for p in _faces(data)])


PAPER = {"Yoshimura": dict(columns=8, rows=5, length=0.10, width=0.08),
         "waterbomb": dict(columns=8, rows=6, length=0.10, width=0.08),
         "Kresling": dict(columns=8, rows=3, length=0.10, width=0.08)}


def test_the_yoshimura_rolls_rigidly_into_a_tube(fold):
    shape = PAPER["Yoshimura"]
    flat = _sides(fold(pattern="Yoshimura", what="sheet", **shape))
    for moment in (0.2, 0.5, 0.8, 1.0):
        folded = fold(pattern="Yoshimura", moment=moment, **shape)
        assert np.allclose(_sides(folded), flat, atol=1e-9)                   # its faces never bend
    points = np.asarray(folded.values, float).reshape(-1, 3)
    # Closed: round its axis (along y), a full turn; seen along it, a circle.
    across = points[:, [0, 2]] - (points[:, [0, 2]].min(0) + points[:, [0, 2]].max(0)) / 2
    radius = np.linalg.norm(across, axis=1)
    assert np.ptp(radius) / radius.mean() < 1e-6
    # With thickness, its faces are plates (it folds rigidly).
    plates = fold(pattern="Yoshimura", moment=0.5, thickness=0.004, **shape)
    assert len(plates.kind.faces) > len(folded.kind.faces)


def test_the_waterbomb_rolls_into_a_tube_bending_its_faces_a_little(fold):
    shape = PAPER["waterbomb"]
    flat = _sides(fold(pattern="waterbomb", what="sheet", **shape))
    worst = [np.abs(_sides(fold(pattern="waterbomb", moment=m, **shape)) / flat - 1).max() for m in (0.25, 0.5, 1.0)]
    assert 0 < worst[-1] < 0.02 and worst[0] < worst[-1]                     # paper gives a little, more as it closes
    # A tube, not an accordion: no two faces lie on each other (its rows could fold over one another along their
    # lines, keeping every side, and the sheet slipped into it).
    for columns, rows in ((8, 6), (4, 3), (16, 10)):
        rolled = _faces(fold(pattern="waterbomb", moment=0.8, **{**shape, "columns": columns, "rows": rows}))
        centres = np.array([f.mean(0) for f in rolled])
        corners = [set(map(tuple, np.round(f, 9))) for f in rolled]
        for i, c in enumerate(centres):
            near = np.where(np.linalg.norm(centres - c, axis=1) < 0.004)[0]
            assert all(j == i or corners[i] & corners[j] for j in near)
    # Not for plates: a thickness left from another pattern is not used (the panel hides it).
    paper = fold(pattern="waterbomb", moment=0.5, **shape)
    assert len(fold(pattern="waterbomb", moment=0.5, thickness=0.004, **shape).kind.faces) == len(paper.kind.faces)


def test_the_kresling_twists_from_its_open_tower_to_folded_flat(fold):
    shape = PAPER["Kresling"]
    flat = _sides(fold(pattern="Kresling", what="sheet", **shape))
    tower = fold(pattern="Kresling", moment=0.0, **shape)
    closed = fold(pattern="Kresling", moment=1.0, **shape)
    assert np.allclose(_sides(tower), flat, atol=1e-9)                       # both ends: every side true
    assert np.allclose(_sides(closed), flat, rtol=1e-3)                      # (folded, its stories a hair apart)
    halfway = np.abs(_sides(fold(pattern="Kresling", moment=0.5, **shape)) / flat - 1).max()
    assert 0 < halfway < 0.05                                                 # in between it gives, and snaps
    height = lambda d: np.ptp(np.asarray(d.values, float).reshape(-1, 3)[:, 2])
    assert height(tower) == pytest.approx(3 * 0.10)
    assert height(closed) == pytest.approx(3 * 0.03 * 0.10)                  # flat, its layers seen apart
    with pytest.raises(ShapeError, match="at most 0.20"):
        fold(pattern="Kresling", **{**shape, "length": 0.5})
    with pytest.raises(ShapeError, match="at least 3"):
        fold(pattern="Kresling", **{**shape, "columns": 2})


@pytest.mark.parametrize("pattern", ["Yoshimura", "waterbomb", "Kresling"])
def test_each_paper_pattern_has_its_cut_and_its_mountains_and_valleys(fold, pattern):
    shape = PAPER[pattern]
    cut = fold(pattern=pattern, what="cut", **shape)
    ring = np.asarray(cut.values, float).reshape(-1, 3)
    assert np.allclose(ring[0], ring[-1]) and len(ring) > 10                 # one closed edge round the sheet
    mountains = fold(pattern=pattern, what="mountains", **shape)
    valleys = fold(pattern=pattern, what="valleys", **shape)
    assert mountains.operation == "mountain" and valleys.operation == "valley"
    m, v = (len(np.asarray(d.values, float).reshape(-1, 2, 3)) for d in (mountains, valleys))
    assert m > 0 and v > 0
    flat = np.asarray(fold(pattern=pattern, what="sheet", **shape).values, float).reshape(-1, 3)
    assert np.allclose(flat[:, 2], 0)                                          # it is cut flat


def test_only_the_miura_goes_on_panels(fold, home):
    g = Graph()
    g.node("Rectangle", "wall", width=4.0, height=3.0, plane="elevation")
    g.node("Grid", "cells", rectangle=g.nodes["wall"], columns=4, rows=3)
    g.node("Origami", "o", pattern="Yoshimura", panels=g.nodes["cells"])
    with pytest.raises(ShapeError, match="only the Miura-ori"):
        g.value("o")


def test_the_example_opens_and_closes_with_the_sun(home):
    from tensela.project_file import open_
    E.load(E.install(zipped(home / "origami.zip")))
    project = open_(FOLDER / "origami" / "example.tela")
    g = project.graph
    for name in project.export:
        g.value(name)
    assert any(c.key == "hour.value" for c in project.controls)
    opening = {}
    for hour in (9.0, 17.0):
        g.change("hour", "value", hour)
        opening[hour] = np.asarray(g.value("opening").values, float).reshape(4, 10)[0]
    # In the morning the sun is on the east side, in the afternoon on the west: the sheets close where it falls.
    assert opening[9.0][0] != pytest.approx(opening[9.0][-1], abs=0.2)
    assert np.sign(opening[9.0][0] - opening[9.0][-1]) == -np.sign(opening[17.0][0] - opening[17.0][-1])
    assert len(g.value("cut").values) == 40                                   # a sheet to cut for each panel
    # They lie flat on the ground, so the cutting file takes them; each crease on its own sheet.
    from tensela.connectors.cutting import lying_flat
    kept, left_out = lying_flat([(name, g.value(name)) for name in ("cut", "mountains", "valleys")])
    assert len(kept) == 3 and not left_out
    rings = np.asarray(g.value("cut").values, float)
    boxes = [(r[:, :2].min(0) - 1e-9, r[:, :2].max(0) + 1e-9) for r in rings]
    for line in list(g.value("mountains").values) + list(g.value("valleys").values):
        line = np.asarray(line, float)[:, :2]
        assert any((line >= lo).all() and (line <= hi).all() for lo, hi in boxes)


WINDOW = r"""
import os, sys, time
from PySide6.QtWidgets import QApplication, QDialog
app = QApplication([]); app.setOrganizationName("Tensela"); app.setApplicationName("Tensela")
from tensela import language
language.LANGUAGE = "en"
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
    for _ in range(5):
        w.wait_computation(); app.processEvents(); time.sleep(0.02)

w.manage_extensions(); app.processEvents()
w._extensions_dialog._ask = lambda ext, replaces: QDialog.DialogCode.Accepted
w._extensions_dialog.install(sys.argv[1]); settle()
next(a for a in every(w._menu_extensions) if a.text() == "Origami: open an example").trigger(); settle()
assert "screen" in w.project.graph.nodes and not w.last_errors, w.last_errors
assert any(c.key == "hour.value" for c in w.project.controls)
from tensela.ui import help as H
assert H.node_url(w.project.graph.nodes["screen"].kind).toString() == "https://tensela.com/manual/extensions/origami/"
print("ok")
"""


def test_in_the_window_its_example_opens_from_the_menu(home):
    import os
    import subprocess
    import sys
    pytest.importorskip("PySide6")
    script = home / "window.py"
    script.write_text(WINDOW, encoding="utf-8")
    env = {**os.environ, "XDG_CONFIG_HOME": str(home / "config"), "XDG_DATA_HOME": str(home / "share"),
           "XDG_CACHE_HOME": str(home / "cache"), "XDG_RUNTIME_DIR": str(home), "QT_QPA_PLATFORM": "offscreen",
           "PYTHONPATH": str(HERE.parent / "src")}
    env.pop("TENSELA_CALCULATE_HERE", None)
    env.pop(E.ENVIRONMENT, None)
    result = subprocess.run([sys.executable, str(script), str(zipped(home / "origami.zip"))],
                            env=env, capture_output=True, text=True, timeout=180)
    assert "ok" in result.stdout, result.stdout[-2000:] + result.stderr[-4000:]
