"""The extension Packaging (extensions/packaging): the boxes by their code, as their die-cut blank and folded. It
comes apart from Tensela (not in bundled_extensions), as a .zip."""
import queue
import zipfile
from pathlib import Path

import numpy as np
import pytest

from tensela import extensions as E
from tensela.data import ShapeError
from tensela.graph import Graph

HERE = Path(__file__).resolve().parent
FOLDER = HERE.parent / "extensions" / "packaging"
T = 0.004                                    # single wall corrugated


def zipped(target: Path) -> Path:
    with zipfile.ZipFile(target, "w") as z:
        for f in sorted(FOLDER.rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts:
                z.write(f, f"packaging/{f.relative_to(FOLDER)}")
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
def box(home):
    E.load(E.install(zipped(home / "packaging.zip")))
    g = Graph()

    def make(**inputs):
        settings = dict(style="slotted box (FEFCO 0201)", length=0.30, width=0.20, height=0.15, thickness=T)
        settings.update(inputs)
        name = f"c{len(g.nodes)}"
        g.node("Carton", name, **settings)
        return g.value(name)
    return make


def test_its_card_only_computes(home):
    ext, _ = E.look_inside(zipped(home / "packaging.zip"))
    assert ext.id == "packaging" and not ext.problem and not ext.permissions
    assert ext.minimum == "1.0" and ext.texts["es"]["name"] == "Packaging"


def test_folded_it_measures_inside_what_was_asked(box):
    closed = box(what="folded", moment=1.0)
    size = np.ptp(closed.values, axis=0)
    # A wall each side takes one thickness; the bottom and the lid, two layers each.
    assert np.allclose(sorted(size), sorted([0.30 + 2 * T, 0.20 + 2 * T, 0.15 + 4 * T]), atol=1e-9)
    assert np.isclose(closed.values[:, 2].min(), 0.0) and np.isclose(size[2], 0.15 + 4 * T)


def test_measured_outside_it_takes_that_room(box):
    closed = box(what="folded", measured="outside")
    assert np.allclose(sorted(np.ptp(closed.values, axis=0)), sorted([0.30, 0.20, 0.15]), atol=1e-9)


def test_at_moment_0_it_lies_flat_as_its_dieline(box):
    flat = box(what="folded", moment=0.0)
    dieline = box(what="dieline")
    # One sheet: the board it stands on (one thickness under its crease) and the rest centred on theirs.
    assert np.isclose(np.ptp(flat.values[:, 2]), 1.5 * T)
    assert np.allclose(np.ptp(flat.values[:, :2], axis=0), np.ptp(dieline.values[:, :2], axis=0))
    tube = box(what="folded", moment=0.40)                     # the walls round into a tube, lying on the front
    # Its height is the width between creases, plus the board under the front, and the big flaps of the back
    # (still unfolded, centred on their crease).
    assert np.isclose(np.ptp(tube.values[:, 2]), T + (0.20 + T) + T / 2)


def test_the_dieline_has_its_panels_and_the_blank_its_size(box):
    dieline = box(what="dieline")
    assert len(dieline.kind.faces) == 13                       # 4 walls, 8 flaps, the glue flap
    a, b = 0.30 + T, 0.20 + T                                  # between the creases of each wall
    width, height = np.ptp(dieline.values[:, :2], axis=0)
    assert np.isclose(width, 0.035 + 2 * a + 2 * b) and np.isclose(height, 0.15 + 2 * T + b)
    assert np.allclose(dieline.values[:, 2], 0.0)


def test_the_cut_is_one_outline_with_its_slots(box):
    cut = box(what="cut")
    assert cut.kind.closed and cut.values.shape[0] == 1
    ring = cut.values[0, :, :2]
    x, y = ring[:, 0], ring[:, 1]
    area = 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
    dieline = box(what="dieline")
    panels = sum(0.5 * abs(np.dot(p[:, 0], np.roll(p[:, 1], -1)) - np.dot(p[:, 1], np.roll(p[:, 0], -1)))
                 for p in (dieline.values[list(f), :2] for f in dieline.kind.faces))
    assert np.isclose(area, panels)
    # Three slots above and three below, each as wide as the board, down to the crease.
    a, b = 0.30 + T, 0.20 + T
    for x0 in (a, a + b, 2 * a + b):
        assert np.any(np.isclose(x, x0 - T / 2) & np.isclose(y, 0.0))
        assert np.any(np.isclose(x, x0 + T / 2) & np.isclose(y, 0.15 + 2 * T))


def test_the_creases_go_to_be_marked(box):
    creases = box(what="creases")
    assert creases.values.shape == (12, 2, 3) and creases.operation == "score"
    assert not creases.kind.closed


def test_it_says_what_is_wrong(box):
    with pytest.raises(ShapeError, match="above 0"):
        box(length=0.0)
    with pytest.raises(ShapeError, match="too small"):
        box(measured="outside", height=0.01)
    with pytest.raises(ShapeError, match="style"):
        box(style="hat box")


def test_it_computes_in_the_process_that_computes(home, monkeypatch):
    from tensela import calculator as C
    E.install(zipped(home / "packaging.zip"))
    E.load_these(["packaging"])
    monkeypatch.setenv(E.ENVIRONMENT, E.for_the_calculator())
    replies = queue.Queue()
    calc = C.Calculator(lambda r: r.get("op") != "at" and replies.put(r))
    try:
        g = Graph()
        g.node("Carton", "c", what="folded", moment=0.6)
        calc.send(C.request(g, 1, 1, None, "en"))
        reply = replies.get(timeout=60)
        assert not reply["errors"] and reply["values"]["c"].kind is not None
        assert reply["values"]["c"].packaging["style"] == "slotted box (FEFCO 0201)"   # for the printer, as it came
    finally:
        calc.close()


def test_it_copies_pastes_and_duplicates(box):
    from tensela.project_file import fragment, paste_fragment
    g = Graph()
    g.node("Carton", "carton", what="cut", length=0.40)
    frag = fragment(g, ["carton"])
    assert frag["nodes"]["carton"]["extension"] == "packaging"
    pasted = paste_fragment(g, frag)["carton"]
    duplicated = paste_fragment(g, frag, with_inputs=True)["carton"]
    for name in (pasted, duplicated):
        assert g.nodes[name].inputs["length"] == 0.40
        assert g.value(name).kind.closed
    # Pasted where the extension is not: kept, saying which extension it needs.
    E.unload("packaging")
    elsewhere = Graph()
    name = paste_fragment(elsewhere, frag)["carton"]
    with pytest.raises(Exception, match="packaging"):
        elsewhere.value(name)


RTE = "reverse tuck end carton (ECMA A20.20.03.01)"
STE = "straight tuck end carton (ECMA A20.20.03.03)"
CARD = 0.0005                                # the usual card of the cartons, when the thickness is 0


@pytest.mark.parametrize("style", [RTE, STE])
def test_a_carton_folded_measures_inside_what_was_asked(box, style):
    closed = box(style=style, what="folded", length=0.08, width=0.04, height=0.12, thickness=0.0)
    size = np.ptp(closed.values, axis=0)
    assert np.allclose(sorted(size), sorted([0.08 + 2 * CARD, 0.04 + 2 * CARD, 0.12 + 4 * CARD]), atol=1e-9)
    assert np.isclose(closed.values[:, 2].min(), 0.0)
    flat = box(style=style, what="folded", moment=0.0, length=0.08, width=0.04, height=0.12, thickness=0.0)
    assert np.isclose(np.ptp(flat.values[:, 2]), 1.5 * CARD)          # one sheet


def test_the_thickness_and_the_glue_flap_of_0_are_the_usual_ones_of_the_style(box):
    shipping = box(what="folded", thickness=0.0)
    assert np.isclose(np.ptp(shipping.values[:, 2]), 0.15 + 4 * 0.004)          # single wall corrugated
    blank = box(style=RTE, what="dieline", length=0.08, width=0.04, height=0.12, thickness=0.0)
    a, b = 0.08 + CARD, 0.04 + CARD
    assert np.isclose(np.ptp(blank.values[:, 0]), 0.015 + 2 * a + 2 * b)          # a glue flap of card: 15 mm


def test_the_lids_hang_from_opposite_walls_or_both_from_the_back(box):
    measures = dict(what="dieline", length=0.08, width=0.04, height=0.12, thickness=CARD, tuck=0.012)
    a, b, d = 0.08 + CARD, 0.04 + CARD, 0.12 + 2 * CARD
    for style, bottom in ((RTE, (0.0, a)), (STE, (a + b, 2 * a + b))):
        dieline = box(style=style, **measures)
        assert len(dieline.kind.faces) == 13                  # 4 walls, 2 lids, 2 tucks, 4 dust flaps, the glue flap
        x, y = dieline.values[:, 0], dieline.values[:, 1]
        assert np.isclose(np.ptp(y), d + 2 * b + 2 * 0.012)  # a lid and its tuck at each end
        below = x[y < -b]                                     # the bottom tuck
        assert bottom[0] < below.min() < below.max() < bottom[1]
        above = x[y > d + b]                                  # the top one, always from the back
        assert a + b < above.min() < above.max() < 2 * a + b


def test_the_tuck_is_cut_free_at_its_ends_to_lock(box):
    measures = dict(style=RTE, length=0.08, width=0.04, height=0.12, thickness=CARD)
    cut = box(what="cut", **measures)
    assert cut.kind.closed and cut.values.shape[0] == 1
    ring = cut.values[0, :, :2]
    dieline = box(what="dieline", **measures)
    area = lambda p: 0.5 * abs(np.dot(p[:, 0], np.roll(p[:, 1], -1)) - np.dot(p[:, 1], np.roll(p[:, 0], -1)))
    panels = sum(area(dieline.values[list(f), :2]) for f in dieline.kind.faces)
    assert area(ring) < panels                               # the slits, taken out
    # The friction locks: the crease of the top tuck is cut 3 mm along from each end of the tuck.
    a, b, d = 0.08 + CARD, 0.04 + CARD, 0.12 + 2 * CARD
    end = a + b + CARD / 2 + CARD + 0.003                    # the lid's side, the tuck's side, the slit
    assert np.any(np.isclose(ring[:, 0], end) & np.isclose(ring[:, 1], d + b + CARD / 2))
    creases = box(what="creases", **measures)
    assert creases.values.shape == (12, 2, 3)


def test_the_tuck_slides_in_without_going_through_the_wall(box):
    import sys
    package = sys.modules["tensela_extension_packaging"]
    blanks, folding = package.blanks, package.folding
    for width in (0.02, 0.04, 0.15):
        blank = blanks.tuck_end(0.08, width, 0.12, CARD, 0.015)
        tuck, wall = blank.panel("top tuck"), blank.panel("front")
        lo, hi = wall.outline.min(axis=0), wall.outline.max(axis=0)
        for moment in np.linspace(0.75, 1.0, 51):
            where = folding.moves(blank, moment)
            ring = np.column_stack([tuck.outline, np.zeros(len(tuck.outline)), np.ones(len(tuck.outline))])
            local = ring @ where[tuck.name].T @ np.linalg.inv(where["front"]).T
            within = (local[:, 0] > lo[0]) & (local[:, 0] < hi[0]) & (local[:, 1] > lo[1]) & (local[:, 1] < hi[1])
            # The printed side of the wall is +z in its own frame: the tuck never comes out past it.
            assert np.all(local[within, 2] < 0.5 * CARD), (width, moment)


def test_the_tuck_shows_only_for_the_cartons(box):
    from tensela.nodes import node_kind
    tuck = node_kind("Carton").input_("tuck")
    assert not tuck.visible_if({"style": "slotted box (FEFCO 0201)"}) and tuck.visible_if({"style": RTE})


def test_a_carton_says_what_is_wrong(box):
    with pytest.raises(ShapeError, match="tuck"):
        box(style=RTE, tuck=-0.01)
    with pytest.raises(ShapeError, match="would not go in"):
        box(style=RTE, height=0.02, tuck=0.03)
    for style in (RTE, "slotted box (FEFCO 0201)"):          # test 207: a glue flap of 20 cm on a box 4 cm wide
        with pytest.raises(ShapeError, match="stick out"):
            box(style=style, width=0.04, glue_flap=0.2)
    box(style=RTE, width=0.04, glue_flap=0.03)                 # narrower than the side: it fits
    narrow = box(what="dieline", width=0.03)                   # the usual 35 mm would not fit: it narrows
    assert np.isclose(np.ptp(narrow.values[:, 0]), 0.8 * 0.03 + 2 * (0.30 + T) + 2 * (0.03 + T))


MAILER = "mailer box (FEFCO 0427)"
FLUTE = 0.0015                               # the usual E flute of the mailer, when the thickness is 0


def test_the_mailer_folded_measures_inside_what_was_asked(box):
    measures = dict(style=MAILER, length=0.25, width=0.18, height=0.08, thickness=0.0)
    closed = box(what="folded", **measures)
    # Across: two doubled sides with the ears between (six boards); front to back and bottom to lid, two.
    assert np.allclose(np.ptp(closed.values, axis=0), [0.25 + 6 * FLUTE, 0.18 + 2 * FLUTE, 0.08 + 2 * FLUTE])
    assert np.isclose(closed.values[:, 2].min(), 0.0)
    outside = box(what="folded", measured="outside", **{**measures, "thickness": FLUTE})
    assert np.allclose(np.ptp(outside.values, axis=0), [0.25, 0.18, 0.08])
    flat = box(what="folded", moment=0.0, **measures)
    assert np.isclose(np.ptp(flat.values[:, 2]), FLUTE)                 # one sheet


def test_the_mailer_is_one_piece_with_its_slots(box):
    measures = dict(style=MAILER, length=0.25, width=0.18, height=0.08, thickness=FLUTE)
    dieline = box(what="dieline", **measures)
    # The base, the front, the back, 4 ears, 2 sides and their insides with 2 tabs each, the lid, its 2 flaps, the tuck.
    assert len(dieline.kind.faces) == 19
    cut = box(what="cut", **measures)
    # One piece, as Lay flat reads it: its outline and then its holes, the 4 slots for the tabs.
    assert cut.levels == ("carton", "contour") and cut.values.shape[:2] == (1, 5)
    creases = box(what="creases", **measures)
    assert creases.values.shape[0] == 14                     # the tabs go on from their panel: not marked


def test_the_mailer_has_no_glue_flap_and_the_cartons_their_tuck(box):
    from tensela.nodes import node_kind
    kind = node_kind("Carton")
    assert not kind.input_("glue_flap").visible_if({"style": MAILER})
    assert kind.input_("glue_flap").visible_if({"style": RTE})
    assert kind.input_("tuck").visible_if({"style": MAILER})
    box(style=MAILER, width=0.04, glue_flap=0.2)             # no glue flap: what it says does not matter
    with pytest.raises(ShapeError, match="too small"):
        box(style=MAILER, measured="outside", length=0.008, thickness=0.0015)


def _crossings(blank, t, moments):
    """How much of one board's thickness an edge of another goes into (1: right through), at the worst moment;
    not between panels that share a crease, nor within 0.6 thickness of an outline (the corners of boards drawn
    centred on their creases overlap so much, as the bend of a real board does)."""
    import sys
    from matplotlib.path import Path as Outline
    folding = sys.modules["tensela_extension_packaging"].folding
    family = {(p.name, p.parent) for p in blank.panels} | {(p.parent, p.name) for p in blank.panels}
    worst = {}
    for moment in moments:
        where = folding.moves(blank, moment)
        boards = {}
        for p in blank.panels:
            done = 1.0 if p.parent is None else folding.progress(moment, p.when)
            boards[p.name] = [f + done * (s - f) for s, f in zip(p.layer, (-0.5, 0.5))]
        for p in blank.panels:
            ring = np.array([a + (b - a) * k / 8 for a, b in zip(p.outline, np.roll(p.outline, -1, 0)) for k in range(8)])
            m = where[p.name]
            base = np.column_stack([ring, np.zeros(len(ring)), np.ones(len(ring))]) @ m.T
            inward = np.append(m[:3, :3] @ [0.0, 0.0, -1.0], 0.0)
            columns = np.stack([base + s * t * inward for s in np.linspace(*boards[p.name], 5)], axis=1)
            for q in blank.panels:
                if q is p or (p.name, q.name) in family:
                    continue
                local = columns @ np.linalg.inv(where[q.name]).T
                inside = Outline(q.outline).contains_points(local[:, 2, :2])
                if not inside.any():
                    continue
                middle = local[inside, 2, :2]
                edges = list(zip(q.outline, np.roll(q.outline, -1, 0)))
                far = np.min([np.linalg.norm(middle - (a + np.clip((middle - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)[:, None]
                                                       * (b - a)), axis=1) for a, b in edges], axis=0)
                z0, z1 = -boards[q.name][1] * t, -boards[q.name][0] * t
                z = local[inside, :, 2]
                cover = np.maximum(0.0, np.minimum(z.max(axis=1), z1) - np.maximum(z.min(axis=1), z0)) / t
                cover[far < 0.6 * t] = 0.0
                if cover.max() > worst.get((p.name, q.name), (0.0,))[0]:
                    worst[(p.name, q.name)] = (float(cover.max()), float(moment))
    return {k: v for k, v in worst.items() if v[0] > 0.55}


@pytest.mark.parametrize("style, measures, t", [
    ("slotted_box", (0.30, 0.20, 0.15), 0.004),
    ("tuck_end", (0.08, 0.04, 0.12), CARD),
    ("straight_tuck_end", (0.08, 0.04, 0.12), CARD),
    ("mailer", (0.25, 0.18, 0.08), FLUTE),
    ("mailer", (0.15, 0.10, 0.15), FLUTE)])
def test_no_board_goes_through_another_as_it_folds(box, style, measures, t):
    import sys
    blanks = sys.modules["tensela_extension_packaging"].blanks
    blank = getattr(blanks, style)(*measures, t, 0.015)
    assert _crossings(blank, t, np.linspace(0.0, 1.0, 41)) == {}


def test_copies_side_by_side_go_on_sheets_with_their_creases_and_names(box, home):
    measures = dict(style=MAILER, length=0.25, width=0.18, height=0.08, thickness=FLUTE)
    cut = box(what="cut", copies=3, **measures)
    assert cut.values.shape[:2] == (3, 5)
    assert box(what="creases", copies=3, **measures).values.shape[0] == 3 * 14
    assert len(box(what="dieline", copies=2, **measures).kind.faces) == 2 * 19
    # On sheets: the pieces with their slots, and the creases and names moved with them.
    g = Graph()
    for node, what in (("cut", "cut"), ("creases", "creases"), ("names", "names")):
        g.node("Carton", node, what=what, copies=4, **measures)
    g.node("Lay flat", "laid", width=1.3, height=1.2)
    g.change("laid", "pieces", g.nodes["cut"])
    for marks in ("creases", "names"):
        g.node("Marks on pieces", f"{marks} laid")
        g.change(f"{marks} laid", "laid", g.nodes["laid"])
        g.change(f"{marks} laid", "marks", g.nodes[marks])
    laid = g.value("laid")
    assert laid.layout.count == 4
    assert g.value("creases laid").values.shape[0] == 4 * 14
    assert g.value("names laid").operation == "engrave"


def test_the_bleed_the_safe_area_and_the_names(box):
    measures = dict(length=0.30, width=0.20, height=0.15, thickness=T)
    bleed = box(what="bleed", bleed=0.003, **measures)
    dieline = box(what="dieline", **measures)
    assert bleed.kind.closed and bleed.operation == "sheet"    # in the cutting file: a line not cut
    assert np.allclose(np.ptp(bleed.values[0, :, :2], axis=0), np.ptp(dieline.values[:, :2], axis=0) + 0.006)
    safe = box(what="safe area", safe_area=0.004, **measures)
    assert safe.values.shape[0] == 4                          # the four walls, the faces of this box
    a = 0.30 + T
    front = safe.values[0, :, :2]
    assert np.isclose(np.ptp(front[:, 0]), a - 0.008)
    names = box(what="names", **measures)
    assert names.operation == "engrave" and not names.kind.closed
    inside = names.values[..., :2]
    assert inside[..., 0].min() > 0 and inside[..., 0].max() < 2 * a + 2 * (0.20 + T)
    with pytest.raises(ShapeError, match="safe area"):
        box(what="safe area", safe_area=0.2, **measures)


def test_the_dieline_for_the_printer(box, home):
    import sys
    export = sys.modules["tensela_extension_packaging"].export
    shown = box(what="folded", length=0.30, width=0.20, height=0.15, thickness=T)
    again = box(what="cut", length=0.30, width=0.20, height=0.15, thickness=T)       # the same box: once
    other = box(style=RTE, length=0.08, width=0.04, height=0.12, thickness=0.0)
    written = export.dieline(home / "box.svg", [("a", shown, {}), ("b", again, {}), ("c", other, {})])
    assert [f.name for f in written] == ["box_1.svg", "box_2.svg"]
    text = written[0].read_text()
    for layer in ("Art (draw here)", "Bleed", "Safe area", "Names of the faces", "Creases", "Cut", "Measures"):
        assert f'inkscape:label="{layer}"' in text
    assert "Inside: 300 × 200 × 150 mm · outside: 308 × 208 × 166 mm" in text
    assert ">FRONT<" in text and ">REAR<" in text and ">LEFT SIDE<" in text
    assert "board of 4 mm" in written[0].read_text() and "board of 0.5 mm" in written[1].read_text()
    with pytest.raises(ShapeError, match="Carton"):
        export.dieline(home / "none.svg", [])


def test_the_example_opens_and_computes(box):
    from tensela.project_file import open_
    project = open_(FOLDER / "packaging" / "example.tela")
    for name in project.export:
        project.graph.value(name)
    assert any(project.graph.nodes[n].kind.name == "Lay flat" for n in project.graph.nodes)


WINDOW = r"""
import os, sys, time
from pathlib import Path
from PySide6.QtWidgets import QApplication, QDialog
app = QApplication([]); app.setOrganizationName("Tensela"); app.setApplicationName("Tensela")
from tensela import language
language.LANGUAGE = "en"
from tensela import extensions as E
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
next(a for a in every(w._menu_extensions) if a.text() == "Packaging: open an example").trigger(); settle()
graph = w.project.graph
assert "on the sheet" in graph.nodes and not w.last_errors, w.last_errors
assert graph.nodes["on the sheet"]._value.layout.count == 4
assert any(c.key == "mailer.moment" for c in w.project.controls)
entry = next(e for e in E.exports() if e.label == "Dieline for the printer")
written = entry.function(sys.argv[2], w.project.visible_objects(computed_only=True))
assert len(written) == 1 and "Mailer box (FEFCO 0427)" in Path(written[0]).read_text()
from tensela.ui.widgets import ActionTile
from tensela.ui import help as H
w.editor.select("mailer"); app.processEvents()                  # its ▶, as any node with a moment
tiles = [t for t in w.panel_node.findChildren(ActionTile) if t.isVisible()]
assert len(tiles) == 1 and tiles[0].isEnabled(), tiles
w.PLAY_SECONDS = 0.4
seen, original = [], graph.change
def change(node, input_, value):
    if input_ == "moment":
        seen.append(value)
    return original(node, input_, value)
graph.change = change
tiles[0].clicked.emit()
for _ in range(600):
    app.processEvents(); w.wait_computation()
    if w._playing is None:
        break
    time.sleep(0.01)
assert w._playing is None and seen and seen[0] == 0.0 and seen[-1] == 1.0, seen
graph.change = original
assert H.node_url(graph.nodes["mailer"].kind).toString() == "https://tensela.com/manual/extensions/packaging/"   # F1
print("ok")
"""


def test_in_the_window_the_example_and_the_dieline_for_the_printer(home):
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
    result = subprocess.run([sys.executable, str(script), str(zipped(home / "packaging.zip")), str(home / "box.svg")],
                            env=env, capture_output=True, text=True, timeout=180)
    assert "ok" in result.stdout, result.stdout[-2000:] + result.stderr[-4000:]


def test_the_art_of_the_dieline_goes_with_each_panel(box, home):
    import re
    import sys
    from PIL import Image
    from tensela import pictures
    export = sys.modules["tensela_extension_packaging"].export
    Image.new("RGB", (400, 300), "red").save(home / "art.png")
    flat, folded = box(what="dieline"), box(what="folded", moment=0.6)
    assert flat.net.page == folded.net.page and np.allclose(flat.net.corners, flat.values[:, :2])
    # The page is that of the dieline for the printer: the art drawn there is the one it takes.
    width, height = map(float, re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', export.svg(folded.packaging)).groups())
    x0, y0, x1, y1 = folded.net.page
    assert np.allclose([width, height], [(x1 - x0) * 1000, (y1 - y0) * 1000], atol=0.01)
    # One face of each board is printed, and every side keeps its length on the page.
    assert (~folded.net.bare).sum() == len(flat.kind.faces)
    i = 0
    for face, bare in zip(folded.kind.faces, folded.net.bare):
        p, q = folded.values[list(face)], folded.net.corners[i:i + len(face)]
        if not bare:
            assert np.allclose(np.linalg.norm(p - np.roll(p, 1, 0), axis=1),
                               np.linalg.norm(q - np.roll(q, 1, 0), axis=1), atol=1e-9)
        i += len(face)
    laid = pictures.lay(folded, home / "art.png", "on its flat net").picture
    assert laid.bare and (laid.uv[:, 0] > pictures.BARE / 2).any()
    assert np.allclose(box(what="dieline", copies=3).net.corners.reshape(3, -1, 2), flat.net.corners)


@pytest.mark.parametrize("style", ["slotted box (FEFCO 0201)", RTE, "mailer box (FEFCO 0427)"])
def test_the_names_of_the_template_read_upright_on_the_closed_box(box, style):
    closed = box(style=style, what="folded", moment=1.0, length=0.2, width=0.12, height=0.1, thickness=0.0)
    turns = {face: turn for _, (face, _), _, turn, _ in closed.net.names}
    assert {"front", "rear", "left side", "right side"} <= set(turns)
    i, seen = 0, 0
    middles = {face: centre for _, (face, _), centre, _, _ in closed.net.names}
    for face, bare in zip(closed.kind.faces, closed.net.bare):
        p, q = closed.values[list(face)], closed.net.corners[i:i + len(face)]
        i += len(face)
        name = next((n for n, c in middles.items() if not bare and np.allclose((q.min(0) + q.max(0)) / 2, c)), None)
        if name in ("front", "rear", "left side", "right side"):
            up = np.linalg.lstsq(p - p.mean(0), q - q.mean(0), rcond=None)[0].T @ [0, 0, 1.0]
            angle = np.degrees(np.arctan2(up[1], up[0])) - 90 - turns[name]
            assert np.cos(np.radians(angle)) == pytest.approx(1, abs=1e-6), name
            seen += 1
    assert seen == 4
