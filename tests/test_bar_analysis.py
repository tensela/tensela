"""Bar analysis: checked against the formulas of the structures books."""
from pathlib import Path

import numpy as np
import pytest

from tensela import frames as F
from tensela import geometry as geo
from tensela import language
from tensela import optimize as O
from tensela.data import Data, ShapeError
from tensela.graph import Graph
from tensela.project_file import open_
from tensela.sections import CATALOGUE, section

E = 210e9


@pytest.fixture(autouse=True)
def _english(monkeypatch):
    monkeypatch.setattr(language, "LANGUAGE", "en")


def _points(*p):
    return Data(np.array(p, float), ("p",), None, kind=geo.POINT)


def test_the_sections_measure_as_the_tables():
    ipe, heb = section("IPE 300"), section("heb300")
    assert ipe.area * 1e4 == pytest.approx(53.8, abs=0.1) and ipe.strong * 1e8 == pytest.approx(8356, rel=2e-3)
    assert heb.area * 1e4 == pytest.approx(149.1, abs=0.2) and heb.strong * 1e8 == pytest.approx(25170, rel=2e-3)
    assert section(10).name == "IPE 300" and len(CATALOGUE) == 56 and section(55).name == "HEB 600"
    assert section("rect 200x400").strong == pytest.approx(0.2 * 0.4 ** 3 / 12)
    assert section("tubo 200x100x8").area == pytest.approx(0.2 * 0.1 - 0.184 * 0.084)
    assert section("pipe 168x8").strong == pytest.approx(np.pi / 64 * (0.168 ** 4 - 0.152 ** 4))
    assert section("tubo redondo 168x8").area == section("caño 168x8").area == section("pipe 168x8").area
    for wrong in ("IPE 310", "beam 3", 56):
        with pytest.raises(ShapeError):
            section(wrong)


def test_a_cantilever_with_a_load_at_its_end():
    line, s, L, P = geo.line((0, 0, 0), (4, 0, 0)), section("IPE 300"), 4.0, 10000.0
    common = dict(supports=_points((0, 0, 0)), loads=_points((4, 0, 0)), load=P, self_weight=False)
    assert float(F.bar_analysis(line, **common, show='largest displacement').values) == pytest.approx(
        P * L ** 3 / (3 * E * s.strong), rel=1e-6)
    assert F.bar_analysis(line, **common, show='moments').values[0] == pytest.approx(P * L, rel=1e-6)
    assert float(F.bar_analysis(line, **common, show='largest utilization').values) == pytest.approx(
        100 * P * L / s.modulus_strong / 275e6, rel=1e-6)
    assert np.allclose(F.bar_analysis(line, **common, show='reactions').values, [[0, 0, P]], atol=1e-3)
    bent = np.asarray(F.bar_analysis(line, **common, scale=1.0).values)[0]
    assert bent[-1, 2] == pytest.approx(-P * L ** 3 / (3 * E * s.strong), rel=1e-6) and bent[0, 2] == 0


def test_a_simply_supported_beam_under_a_spread_load():
    line, s, L, q = geo.line((0, 0, 0), (6, 0, 0)), section("IPE 300"), 6.0, 5000.0
    common = dict(supports=_points((0, 0, 0), (6, 0, 0)), support='pinned', load_per_metre=q, self_weight=False)
    middle = np.asarray(F.bar_analysis(line, **common, scale=1.0).values)[0][F.SAMPLES // 2]
    assert -middle[2] == pytest.approx(5 * q * L ** 4 / (384 * E * s.strong), rel=1e-6)
    assert F.bar_analysis(line, **common, show='moments').values[0] == pytest.approx(q * L ** 2 / 8, rel=1e-6)
    assert np.allclose(F.bar_analysis(line, **common, show='reactions').values[:, 2], q * L / 2)
    # Its two ends are held: the largest move is in the middle, and the automatic scale draws it a twentieth of 6 m.
    sag = 5 * q * L ** 4 / (384 * E * s.strong)
    assert float(F.bar_analysis(line, **common, show='largest displacement').values) == pytest.approx(sag, rel=1e-6)
    drawn = np.asarray(F.bar_analysis(line, **common).values)[0][F.SAMPLES // 2]
    assert -drawn[2] == pytest.approx(0.05 * L, rel=1e-6)


def test_a_bar_far_too_weak_bends_a_lot_but_is_not_loose():
    common = dict(supports=_points((0, 0, 0)), support='clamped', loads=_points((4, 0, 0)), load=40000.0,
                  section_='IPE 80', self_weight=False)
    tip = float(F.bar_analysis(geo.line((0, 0, 0), (4, 0, 0)), **common, show='largest displacement').values)
    assert tip == pytest.approx(40000.0 * 4 ** 3 / (3 * E * section("IPE 80").strong), rel=1e-3)
    assert tip > 4                                             # more than the beam is long: still bending


def test_a_pulled_bar_its_weight_and_its_own_weight():
    line, s = geo.line((0, 0, 0), (4, 0, 0)), section("IPE 300")
    pull = Data(np.array([[10000.0, 0, 0]]), ("p",), None, kind=geo.VECTOR)
    common = dict(supports=_points((0, 0, 0)), loads=_points((4, 0, 0)), load=pull, self_weight=False)
    assert F.bar_analysis(line, **common, show='axial forces').values[0] == pytest.approx(10000)   # tension +
    assert float(F.bar_analysis(line, **common, show='largest displacement').values) == pytest.approx(
        10000 * 4 / (E * s.area))
    alone = dict(supports=_points((0, 0, 0)))
    assert float(F.bar_analysis(line, **alone, show='total weight').values) == pytest.approx(7850 * s.area * 4)
    q = 7850 * 9.81 * s.area
    assert float(F.bar_analysis(line, **alone, show='largest displacement').values) == pytest.approx(
        q * 4 ** 4 / (8 * E * s.strong), rel=1e-6)


def test_a_grid_of_bars_and_what_is_loose():
    g = Graph()
    g.node("Rectangle", "r", width=10.0, height=10.0)
    g.node("Mesh surface", "m", surface=g.nodes["r"], count_u=10, count_v=10)
    corners = _points((0, 0, 0), (10, 0, 0), (0, 10, 0), (10, 10, 0))
    used = F.bar_analysis(g.value("m"), supports=corners, support='pinned', section_='tube 200x100x8',
                          show='utilization')
    assert used.levels == ("bar",) and len(used.values) == 220 and used.values.max() > 0
    two = _points((0, 0, 0), (10, 0, 0))
    sideways = Data(np.array([[100.0, 0, -1000]]), ("p",), None, kind=geo.VECTOR)
    with pytest.raises(ShapeError, match="moves freely"):
        F.bar_analysis(geo.line((0, 0, 0), (10, 0, 0)), supports=two, support='roller', loads=_points((5, 0, 0)),
                       load=sideways)
    with pytest.raises(ShapeError, match="Nothing holds"):
        F.bar_analysis(geo.line((0, 0, 0), (10, 0, 0)))


SCRIPT = '''
import json, os, sys
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
app = QApplication([])
app.setOrganizationName("Tensela")
app.setApplicationName("Tensela")
from tensela.ui import window
w = window.Window()
w._continue_without_saving = lambda: True
w.show()


def check():
    try:
        w.open_(sys.argv[1])
        w.wait_computation()
        app.processEvents()
        assert "bars" not in w.project.export                  # it gives a number: nothing to see
        w._change_text("bars", "show", "deformed")
        w.wait_computation()
        app.processEvents()
        assert "bars" in w.project.export, w.project.export     # now a bent beam: seen at once
        print("ok", flush=True)
    except BaseException:
        import traceback
        traceback.print_exc()
    os._exit(0)


QTimer.singleShot(800, check)
QTimer.singleShot(60000, lambda: os._exit(3))
app.exec()
'''


def test_from_a_number_to_the_deformed_shape_it_is_seen_in_the_window(tmp_path):
    import json
    import os
    import subprocess
    import sys
    pytest.importorskip("PySide6")
    pytest.importorskip("pyvista")
    project = {"parametrico": 1, "export": ["axis"], "nodes": {
        "axis": {"type": "Line", "from": [0, 0, 3], "to": [6, 0, 3]},
        "ends": {"type": "Point", "x": [0.0, 6.0], "z": 3.0},
        "bars": {"type": "Bar analysis", "shape": {"node": "axis"}, "supports": {"node": "ends"},
                 "support": "pinned", "load_per_metre": 5000, "show": "moments"}}}
    (tmp_path / "beam.json").write_text(json.dumps(project))
    env = {**os.environ, "XDG_CONFIG_HOME": str(tmp_path), "QT_QPA_PLATFORM": "offscreen"}
    script = tmp_path / "beam.py"
    script.write_text(SCRIPT)
    done = subprocess.run([sys.executable, str(script), str(tmp_path / "beam.json")], env=env, capture_output=True,
                          text=True, timeout=120)
    assert "ok" in done.stdout, done.stderr[-3000:]


def _column(spans=0, factor=2.0, section_="HEA 200", material="steel S275", show="buckling", load=300e3):
    """A column of 4 m, clamped at its foot and free at its top, pushed down at its top."""
    line = Data(np.array([[0.0, 0.0, 0.0], [0.0, 0.0, 4.0]]), (), None, kind=geo.CURVE)
    return F.bar_analysis(line, spans=spans, supports=_points((0, 0, 0)), support="clamped",
                          loads=_points((0, 0, 4)), load=load, self_weight=False, material=material,
                          section_=section_, show=show, buckling_length=factor)


def _chi(relative, alpha, plateau=0.2):
    phi = 0.5 * (1 + alpha * (relative - plateau) + relative ** 2)
    return min(1.0, 1 / (phi + np.sqrt(phi ** 2 - relative ** 2)))


def test_a_column_in_compression_buckles_as_euler_and_the_curve_of_the_code_say():
    """A cantilever column (buckling length 2 × 4 m): its use is P ÷ (χ A f), with χ of curve c about the weak axis of
    a HEA (Eurocode 3) and curve b about the strong one; its slenderness, 8 m over its radius of gyration."""
    sec = section("HEA 200")
    le, fy = 8.0, 275e6
    chi = min(_chi(np.sqrt(sec.area * fy * le ** 2 / (np.pi ** 2 * E * sec.weak)), 0.49),
              _chi(np.sqrt(sec.area * fy * le ** 2 / (np.pi ** 2 * E * sec.strong)), 0.34))
    used = _column().values
    assert np.allclose(used, 100 * 300e3 / (chi * sec.area * fy), rtol=1e-6)
    assert float(used.max()) > 100 * 300e3 / (sec.area * fy) * 2         # far more than its strength alone says
    assert np.allclose(_column(show="slenderness").values, le / np.sqrt(sec.weak / sec.area))
    assert float(_column(show="utilization").values.max()) == pytest.approx(float(used.max()))


def test_a_column_in_ten_spans_buckles_as_one():
    """Divided in ten bars, the column is still one member: the same buckling, not ten short bars."""
    assert np.allclose(_column(spans=10).values, float(_column().values.max()), rtol=1e-6)
    assert np.allclose(_column(spans=10, show="slenderness").values, float(_column(show="slenderness").values.max()))


def test_the_buckling_length_factor_counts():
    assert float(_column(factor=1.0).values.max()) < float(_column(factor=2.0).values.max())
    with pytest.raises(ShapeError, match="buckling length"):
        _column(factor=0)


def test_without_compression_nothing_changes():
    """A beam clamped at both ends under a load and a bar hanging from its top: no compression, no buckling, and the
    utilization is that of their strength, as before."""
    beam = Data(np.array([[0.0, 0.0, 0.0], [6.0, 0.0, 0.0]]), (), None, kind=geo.CURVE)
    kw = dict(supports=_points((0, 0, 0), (6, 0, 0)), support="clamped", loads=_points((3, 0, 0)), load=20e3,
              self_weight=False, section_="IPE 300", spans=2)
    assert np.allclose(F.bar_analysis(beam, show="buckling", **kw).values, 0.0)
    hanging = Data(np.array([[0.0, 0.0, 0.0], [0.0, 0.0, -3.0]]), (), None, kind=geo.CURVE)
    pulled = F.bar_analysis(hanging, supports=_points((0, 0, 0)), support="clamped", loads=_points((0, 0, -3)),
                            load=50e3, self_weight=False, section_="pipe 168x8", show="utilization")
    sec = section("pipe 168x8")
    assert float(pulled.values.max()) == pytest.approx(100 * 50e3 / (sec.area * 275e6), rel=1e-6)


def test_timber_buckles_by_its_own_curve():
    """A timber column: Eurocode 5, with E 0.05 (2/3 of the mean) and β c = 0.2 for solid timber."""
    sec, fc, e05 = section("rect 200x200"), 24e6, 11e9 * 0.67
    relative = np.sqrt(sec.area * fc * 8.0 ** 2 / (np.pi ** 2 * e05 * sec.weak))
    k = 0.5 * (1 + 0.2 * (relative - 0.3) + relative ** 2)
    chi = 1 / (k + np.sqrt(k ** 2 - relative ** 2))
    used = _column(section_="rect 200x200", material="timber C24", load=50e3).values
    assert np.allclose(used, 100 * 50e3 / (chi * sec.area * fc), rtol=1e-6)


def test_the_whole_buckles_at_the_load_of_euler():
    """The buckling factor of a cantilever column: its critical load (π² E I ÷ (2 L)², about its weak axis) over its
    load, whether it is one bar or ten; double the load, half the factor."""
    sec = section("HEA 200")
    exact = np.pi ** 2 * E * sec.weak / (4 * 4.0 ** 2) / 100e3
    for spans in (0, 10):
        assert float(_column(spans=spans, show="buckling factor", load=100e3).values) == pytest.approx(exact, rel=1e-3)
    assert float(_column(show="buckling factor", load=200e3).values) == pytest.approx(exact / 2, rel=1e-3)


def test_the_buckling_shape_is_drawn_and_a_pulled_structure_does_not_buckle():
    shape = _column(spans=4, show="buckling shape")
    assert shape.kind.curve and shape.values.shape[0] == 4
    top = shape.values[-1, -1]
    assert np.hypot(top[0], top[1]) > 0.05                       # its top goes sideways, the foot stays
    assert np.allclose(shape.values[0, 0], [0, 0, 0], atol=1e-9)
    hanging = Data(np.array([[0.0, 0.0, 0.0], [0.0, 0.0, -3.0]]), (), None, kind=geo.CURVE)
    with pytest.raises(ShapeError, match="compression"):
        F.bar_analysis(hanging, supports=_points((0, 0, 0)), support="clamped", loads=_points((0, 0, -3)),
                       load=50e3, self_weight=False, show="buckling factor")


def test_a_frame_that_sways_buckles_sooner_than_its_columns_alone():
    """A portal frame clamped at its feet, loaded at the top of both columns: it buckles swaying sideways, with a
    factor between that of a column free at its top (k = 2) and one held at it (k = 0.7)."""
    sec = section("HEA 200")
    frame = Data(np.array([[0.0, 0.0, 0.0], [0.0, 0.0, 4.0], [6.0, 0.0, 4.0], [6.0, 0.0, 0.0]]), (), None,
                 kind=geo.CURVE)
    factor = float(F.bar_analysis(frame, spans=0, supports=_points((0, 0, 0), (6, 0, 0)), support="clamped",
                                  loads=_points((0, 0, 4), (6, 0, 4)), load=100e3, self_weight=False,
                                  section_="HEA 200", show="buckling factor").values)
    cantilever = np.pi ** 2 * E * sec.weak / (2.0 * 4.0) ** 2 / 100e3
    held = np.pi ** 2 * E * sec.weak / (0.7 * 4.0) ** 2 / 100e3
    assert cantilever * 0.95 < factor < held
