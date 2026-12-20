"""The export to IFC (connectors/ifc.py, docs/plan-ifc.md): the file Tensela writes itself, checked here by its text
and, where IfcOpenShell is at hand (the environment .venv-ifc, tools/ifc-check-requirements.txt, or the interpreter
TENSELA_IFC_PYTHON names), opened, validated against the schema of IFC4 and its geometry compared with Tensela's."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from tensela.connectors.ifc import _text, export_ifc, guid
from tensela.data import ShapeError
from tensela.project_file import open_

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "src" / "tensela" / "templates"


def checker() -> str | None:
    """The Python with IfcOpenShell, if there is one."""
    named = os.environ.get("TENSELA_IFC_PYTHON")
    if named:
        return named
    for candidate in (ROOT / ".venv-ifc" / "bin" / "python", ROOT / ".venv-ifc" / "Scripts" / "python.exe"):
        if candidate.is_file():
            return str(candidate)
    return None


def exported(tmp_path, recipe: str) -> tuple[Path, list]:
    project = open_(str(TEMPLATES / f"{recipe}.tela"))
    objects = project.visible_objects()
    return export_ifc(tmp_path / f"{recipe}.ifc", objects, recipe), objects


def test_the_ids_are_those_of_ifc():
    """22 characters of IFC's alphabet; the first carries only 2 bits (0 to 3); none repeats."""
    ids = {guid() for _ in range(2000)}
    assert len(ids) == 2000
    assert all(re.fullmatch(r"[0-3][0-9A-Za-z_$]{21}", i) for i in ids)


def test_texts_with_accents_and_quotes_go_as_step_says():
    assert _text("losa") == "'losa'"
    assert _text("l'été") == "'l''\\X2\\00E9\\X0\\t\\X2\\00E9\\X0\\'"
    assert _text("piso 7 · año") == "'piso 7 \\X2\\00B7\\X0\\ a\\X2\\00F1\\X0\\o'"


def test_each_element_of_a_list_is_one_element_with_its_place_in_the_name(tmp_path):
    """The 24 floors of the twisting tower are 24 elements, named after the node and the floor, numbered as Tensela
    shows them (its Series starts at 0)."""
    path, _ = exported(tmp_path, "twisting-tower")
    text = path.read_text(encoding="ascii")
    assert text.startswith("ISO-10303-21;") and "FILE_SCHEMA(('IFC4'));" in text
    names = re.findall(r"IFCBUILDINGELEMENTPROXY\('[^']*',\$,'([^']*)'", text)
    assert len(names) == 24
    assert names[0] == "slabs floor 0" and names[-1] == "slabs floor 23"
    for entity in ("IFCPROJECT(", "IFCSITE(", "IFCBUILDING("):
        assert text.count(entity) == 1
    assert text.count("IFCBUILDINGSTOREY(") == 24                    # one per floor (its level «floor»)


def test_curves_go_as_annotations(tmp_path):
    """The folds and the numbers of the paper house: lines, not solids."""
    path, _ = exported(tmp_path, "paper-house")
    text = path.read_text(encoding="ascii")
    assert text.count("IFCANNOTATION(") > 10 and "'Curve3D'" in text


def test_nothing_to_export_says_so(tmp_path):
    with pytest.raises(ShapeError, match="IFC"):
        export_ifc(tmp_path / "empty.ifc", [])


@pytest.mark.parametrize("recipe", ["twisting-tower", "breathing-facade", "hanging-vault", "paper-house", "hypar-roof",
                                    "rib-wall", "voronoi-skin", "sun-study"])
def test_ifcopenshell_opens_validates_and_builds_it(tmp_path, recipe):
    """IfcOpenShell (the library Bonsai and FreeCAD read IFC with) opens the file, finds nothing against the schema of
    IFC4 nor against its EXPRESS rules, builds every element, and the elements take the same room as in Tensela."""
    python = checker()
    if not python:
        pytest.skip("IfcOpenShell is not at hand (.venv-ifc: tools/ifc-check-requirements.txt)")
    from tensela.connectors.ifc import classes_of, kinds_of, location_of
    project = open_(str(TEMPLATES / f"{recipe}.tela"))
    classes = classes_of(project)
    objects = [o for o in project.visible_objects() if classes.get(o[0]) != "none"]
    path = export_ifc(tmp_path / f"{recipe}.ifc", objects, recipe, classes, kinds_of(project), location_of(project))
    corners = np.concatenate([np.asarray(d.values, dtype=float)[np.asarray(d.mask) if d.levels else ...].reshape(-1, 3)
                              for _, d, _ in objects if d.kind is not None and d.kind.faces is not None])
    corners = corners[np.isfinite(corners).all(axis=1)]
    script = r'''
import json, sys
import ifcopenshell, ifcopenshell.geom, ifcopenshell.validate
f = ifcopenshell.open(sys.argv[1])
logger = ifcopenshell.validate.json_logger()
ifcopenshell.validate.validate(f, logger, express_rules=True)    # also the rules of the standard
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)
low, high, built = [1e30] * 3, [-1e30] * 3, 0
for element in f.by_type("IfcBuildingElement"):
    shape = ifcopenshell.geom.create_shape(settings, element)
    v = shape.geometry.verts
    if shape.geometry.faces:
        built += 1
    for i in range(0, len(v), 3):
        for k in range(3):
            low[k], high[k] = min(low[k], v[i + k]), max(high[k], v[i + k])
print(json.dumps({"issues": [str(s.get("message", s)) for s in logger.statements], "schema": f.schema,
                  "elements": len(f.by_type("IfcBuildingElement")), "built": built, "low": low, "high": high}))
'''
    done = subprocess.run([python, "-c", script, str(path)], capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stderr[-3000:]
    found = json.loads(done.stdout.strip().splitlines()[-1])
    assert found["schema"] == "IFC4" and found["issues"] == []
    assert found["built"] == found["elements"] > 0
    assert np.allclose(found["low"], corners.min(axis=0), atol=1e-4)
    assert np.allclose(found["high"], corners.max(axis=0), atol=1e-4)


def test_tensela_proposes_a_class_by_the_kind_of_node_and_the_shape():
    """The tower's slabs, the façade's panels, the vault and the hypar as roofs, the hypar's columns, the ribs as
    members; a shadow is left out, and what it cannot tell (a whole building as one box, a sheet without thickness) is
    generic."""
    from tensela.connectors.ifc import classes_of
    found = {}
    for recipe in ("twisting-tower", "breathing-facade", "hanging-vault", "hypar-roof", "rib-wall", "voronoi-skin",
                   "sun-study", "paper-house"):
        found.update(classes_of(open_(str(TEMPLATES / f"{recipe}.tela"))))
    assert found["slabs"] == "slab" and found["frames"] == "plate" and found["vault"] == "roof"
    assert found["roof"] == "roof" and found["columns"] == "column" and found["ribs"] == "member"
    assert found["panels"] == "plate" and found["shadows"] == "none"
    assert found["building"] == "proxy" and found["edge"] == "proxy"


def test_the_class_chosen_in_the_panel_rules_and_none_leaves_it_out(tmp_path):
    from tensela.connectors.ifc import classes_of
    project = open_(str(TEMPLATES / "hypar-roof.tela"))
    text = export_ifc(tmp_path / "a.ifc", project.visible_objects(), classes=classes_of(project)).read_text()
    assert "IFCROOF(" in text and text.count("IFCCOLUMN(") >= 1 and "IFCBUILDINGELEMENTPROXY(" not in text
    project.view.setdefault("columns", {})["ifc"] = "member"
    project.view.setdefault("roof", {})["ifc"] = "none"
    text = export_ifc(tmp_path / "b.ifc", project.visible_objects(), classes=classes_of(project)).read_text()
    assert "IFCMEMBER(" in text and "IFCCOLUMN(" not in text and "IFCROOF(" not in text


WINDOW = r"""
import os, sys
from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QApplication, QComboBox
app = QApplication([]); app.setOrganizationName("Tensela"); app.setApplicationName("Tensela")
QSettings().setValue("preferences/language", "en")
from tensela import language
language.LANGUAGE = "en"
from tensela.ui import window
w = window.Window(); w._continue_without_saving = lambda: True; w.resize(1400, 900); w.show()

def run():
    w.open_(sys.argv[1]); w.wait_computation(); app.processEvents()
    w.editor.select("slabs"); app.processEvents()
    lists = [c for c in w.panel_node.findChildren(QComboBox) if c.count() and c.itemText(0).startswith("as proposed")]
    assert lists and lists[0].itemText(0) == "as proposed: a slab", [c.itemText(0) for c in lists]
    w.panel_node.change_ifc.emit("slabs", "covering"); app.processEvents()
    assert w.project.view["slabs"]["ifc"] == "covering"
    w.panel_node.change_ifc.emit("slabs", ""); app.processEvents()
    assert "ifc" not in w.project.view.get("slabs", {})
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


def test_the_panel_says_what_the_node_is_in_ifc(tmp_path):
    """The panel of a node with faces has «IFC»: the class Tensela proposes, or another, kept in the project."""
    env = {**os.environ, "XDG_CONFIG_HOME": str(tmp_path / "config"), "XDG_DATA_HOME": str(tmp_path / "share"),
           "QT_QPA_PLATFORM": "offscreen"}
    script = tmp_path / "panel.py"
    script.write_text(WINDOW)
    done = subprocess.run([sys.executable, str(script), str(TEMPLATES / "twisting-tower.tela")], env=env,
                          capture_output=True, text=True, timeout=120)
    assert "ok" in done.stdout, done.stdout[-1000:] + done.stderr[-3000:]


def test_each_floor_is_a_storey_at_its_height(tmp_path):
    """The tower's list has a level «floor»: each floor is a storey of the building, named as Tensela shows it, at the
    height of its slab, and each slab is in its storey with its geometry relative to it."""
    from tensela.connectors.ifc import classes_of
    project = open_(str(TEMPLATES / "twisting-tower.tela"))
    objects = project.visible_objects()
    data = objects[0][1]
    text = export_ifc(tmp_path / "t.ifc", objects, classes=classes_of(project)).read_text()
    storeys = re.findall(
        r"IFCBUILDINGSTOREY\('[^']*',\$,'([^']*)',\$,\$,#\d+,\$,'([^']*)',\.ELEMENT\.,([^)]*)\)", text)
    assert len(storeys) == 24
    assert [name for name, _, _ in storeys] == [f"floor {i}" for i in range(24)]
    assert all(name == long for name, long, _ in storeys)                    # its long name, the same
    bottoms = np.asarray(data.values, dtype=float)[..., 2].min(axis=-1)
    assert np.allclose([float(h) for _, _, h in storeys], np.sort(bottoms), atol=1e-6)
    assert text.count("IFCRELCONTAINEDINSPATIALSTRUCTURE(") == 24


def test_the_colour_and_the_properties_of_each_node_go_in(tmp_path):
    from tensela.connectors.ifc import classes_of, kinds_of
    project = open_(str(TEMPLATES / "hypar-roof.tela"))
    objects = project.visible_objects()
    text = export_ifc(tmp_path / "h.ifc", objects, classes=classes_of(project), kinds=kinds_of(project)).read_text()
    colours = re.findall(r"IFCCOLOURRGB\(\$,([^,]+),([^,]+),([^)]+)\)", text)
    first = objects[0][2]["color"].lstrip("#")
    assert any(np.allclose([float(c) for c in rgb], [int(first[i:i + 2], 16) / 255 for i in (0, 2, 4)], atol=1e-6)
               for rgb in colours)
    assert text.count("IFCSURFACESTYLE(") == 2                       # one per node, the roof and the columns
    assert "IFCLABEL('Hypar')" in text and "IFCLABEL('Pipe')" in text and "'Tensela'" in text


def test_the_site_is_where_the_sun_of_the_project_is(tmp_path):
    """The sun study is in Montevideo: the site of the file, at its latitude and longitude (south and west, negative)."""
    from tensela.connectors.ifc import _angle, location_of
    project = open_(str(TEMPLATES / "sun-study.tela"))
    lat, lon = location_of(project)
    assert -35.5 < lat < -34.5 and -56.5 < lon < -55.8
    text = export_ifc(tmp_path / "s.ifc", project.visible_objects(), location=(lat, lon)).read_text()
    assert _angle(-34.9) == [-34, -54, 0, 0]
    site = next(line for line in text.splitlines() if "IFCSITE(" in line)
    assert "(-34," in site and "(-56," in site
    assert location_of(open_(str(TEMPLATES / "twisting-tower.tela"))) is None      # without a Sun, no place


def test_the_terminal_writes_the_ifc_of_a_project(tmp_path):
    """tensela project.tela --ifc file.ifc: the project as it is seen, each node of its class (and no OBJ)."""
    out = tmp_path / "hypar.ifc"
    done = subprocess.run([sys.executable, "-m", "tensela", str(TEMPLATES / "hypar-roof.tela"), "--ifc", str(out)],
                          capture_output=True, text=True, timeout=300, cwd=tmp_path,
                          env={**os.environ, "PYTHONPATH": str(ROOT / "src")})
    assert done.returncode == 0, done.stderr[-2000:]
    text = out.read_text()
    assert "IFCROOF(" in text and "IFCCOLUMN(" in text
    assert not list(tmp_path.glob("*.obj"))
    assert "IFC4" in done.stdout


def test_the_window_has_export_ifc():
    """File → Export → IFC (BIM)…, beside the DXF and the OBJ."""
    source = (ROOT / "src" / "tensela" / "ui" / "window.py").read_text(encoding="utf-8")
    assert 'tr("&IFC (BIM)…"), QKeySequence(), self._ask_export_ifc' in source


def test_the_faces_on_one_plane_are_one_polygon(tmp_path):
    """The cap of each slab of the tower, one polygon (not its triangles); the façade's frames, a face with its
    opening as a hole; a curved vault keeps its facets."""
    from tensela.connectors.ifc import _merged_faces, _polygonal_faces
    project = open_(str(TEMPLATES / "twisting-tower.tela"))
    data = project.visible_objects()[0][1]
    values = np.asarray(data.values[(0,)], dtype=float)
    faces = _polygonal_faces(data.kind, values)
    points, merged = _merged_faces(values, faces)
    assert len(merged) < len(faces)
    flat = [outline for outline, holes in merged if np.ptp(points[outline][:, 2]) < 1e-9]
    assert len(flat) == 2                                         # the two caps, each one polygon
    text = export_ifc(tmp_path / "f.ifc", open_(str(TEMPLATES / "breathing-facade.tela")).visible_objects()).read_text()
    assert "IFCINDEXEDPOLYGONALFACEWITHVOIDS(" in text


def test_the_names_of_the_properties_have_no_spaces_and_floor_slabs_say_so(tmp_path):
    """NodeKind and MadeWith, as IFC writes its own and as FreeCAD takes them; the slabs of a storey are FLOOR."""
    from tensela.connectors.ifc import export_project
    text = export_project(tmp_path / "t.ifc", open_(str(TEMPLATES / "twisting-tower.tela"))).read_text()
    names = set(re.findall(r"IFCPROPERTYSINGLEVALUE\('([^']*)'", text))
    assert names == {"Node", "NodeKind", "Place", "MadeWith"}
    assert text.count(".FLOOR.);") == 24


def test_odd_values_do_not_break_the_file(tmp_path):
    """A corner that is not a number (a formula that divides by zero) leaves its face out instead of writing «nan.»;
    a name with a lone surrogate (it can come in a JSON) is written as it is."""
    from tensela.connectors import ifc
    from tensela.data import Data
    from tensela.geometry import box
    good = box(1, 1, 1)
    bad = box(1, 1, 1)
    values = np.array(bad.values, dtype=float)
    values[0] = np.nan
    bad = Data(values, bad.levels, "bad", kind=bad.kind)
    path = ifc.export_ifc(tmp_path / "odd.ifc", [("good", good, {}), ("bad \ud800", bad, {})])
    text = path.read_text(encoding="utf-8")
    assert "nan" not in text.lower() and "inf." not in text.lower()
    assert "\\X2\\D800\\X0\\" in text
    with pytest.raises(ValueError):
        ifc._real(float("nan"))


QUANTITY_SCRIPT = r'''
import json, sys
import ifcopenshell, ifcopenshell.util.element, ifcopenshell.util.pset
f = ifcopenshell.open(sys.argv[1])
template = ifcopenshell.util.pset.get_template("IFC4")
out, unknown = [], []
for element in f.by_type("IfcBuildingElement"):
    qtos = ifcopenshell.util.element.get_psets(element, qtos_only=True)
    for group, values in qtos.items():
        known = template.get_by_name(group)
        names = {p.Name for p in known.HasPropertyTemplates} if known else set()
        unknown += [f"{group}.{n}" for n in values if n != "id" and n not in names]
        if known is None:
            unknown.append(group)
    out.append({"name": element.Name, "class": element.is_a(), "qtos": qtos})
print(json.dumps({"elements": out, "unknown": unknown}))
'''


def test_each_element_carries_its_quantities_with_the_names_of_ifc4(tmp_path):
    """The 24 slabs of the tower each with its Qto_SlabBaseQuantities, its NetVolume the one of the node Volume and
    its NetArea the area of its top; in every recipe, every group and quantity is one IFC4 knows."""
    python = checker()
    if not python:
        pytest.skip("IfcOpenShell is not at hand (.venv-ifc: tools/ifc-check-requirements.txt)")
    from tensela.connectors.ifc import classes_of, kinds_of, location_of
    from tensela.measures import volume
    for recipe in ("twisting-tower", "breathing-facade", "hanging-vault", "paper-house", "hypar-roof", "rib-wall",
                   "voronoi-skin", "sun-study"):
        project = open_(str(TEMPLATES / f"{recipe}.tela"))
        classes = classes_of(project)
        objects = [o for o in project.visible_objects() if classes.get(o[0]) != "none"]
        path = export_ifc(tmp_path / f"{recipe}.ifc", objects, recipe, classes, kinds_of(project),
                          location_of(project))
        done = subprocess.run([python, "-c", QUANTITY_SCRIPT, str(path)], capture_output=True, text=True,
                              timeout=300)
        assert done.returncode == 0, done.stderr[-3000:]
        found = json.loads(done.stdout.strip().splitlines()[-1])
        assert found["unknown"] == [], (recipe, found["unknown"])
        assert any(e["qtos"] for e in found["elements"]), recipe
        if recipe == "twisting-tower":
            slabs = [e for e in found["elements"] if e["class"] == "IfcSlab"]
            assert len(slabs) == 24
            got = sorted(e["qtos"]["Qto_SlabBaseQuantities"]["NetVolume"] for e in slabs)
            data = dict((n, d) for n, d, _ in objects)["slabs"]
            want = sorted(np.asarray(volume(data).values, dtype=float).ravel())
            assert np.allclose(got, want, rtol=1e-9)
            first = slabs[0]["qtos"]["Qto_SlabBaseQuantities"]
            assert first["NetVolume"] == pytest.approx(first["NetArea"] * first["Width"], rel=1e-9)


ASSEMBLY_SCRIPT = r'''
import json, sys
import ifcopenshell, ifcopenshell.geom, ifcopenshell.validate, ifcopenshell.util.element as ue, ifcopenshell.util.shape as us
f = ifcopenshell.open(sys.argv[1])
logger = ifcopenshell.validate.json_logger()
ifcopenshell.validate.validate(f, logger, express_rules=True)
settings = ifcopenshell.geom.settings()
group = f.by_type("IfcElementAssembly")
pieces = ue.get_decomposition(group[0]) if group else []
volumes = [(p.Name, us.get_volume(ifcopenshell.geom.create_shape(settings, p).geometry)) for p in pieces]
print(json.dumps({"issues": [str(s.get("message", s)) for s in logger.statements],
                  "groups": [(g.Name, g.ObjectType, ue.get_container(g).Name) for g in group],
                  "pieces": sorted((p.is_a(), p.Name) for p in pieces), "volumes": volumes,
                  "psets": {p.Name: ue.get_psets(p).get("Tensela", {}) for p in pieces}}))
'''


def _two_pieces():
    """A data that gives its pieces: a tube (a square prism) and a plank, each its own class."""
    from tensela.data import Data
    from tensela.meshes import kind_mesh
    box = [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]]
    corners = np.array([[x, y, z] for z in (0, 1) for y in (0, 1) for x in (0, 1)], float)
    tube = corners * [0.05, 0.05, 2.0]
    plank = corners * [2.0, 0.3, 0.04] + [0, 0, 2.0]
    data = Data(np.vstack([tube, plank]), (), "stand", kind=kind_mesh(np.array([[0, 1, 2]]), topology=False))
    data.ifc_parts = [("member", "post 2.00", tube, box, [("Length", "IFCPOSITIVELENGTHMEASURE", 2.0),
                                                         ("Weight", "IFCMASSMEASURE", 9.8)]),
                      ("plate", "plank 2.00", plank, box, [("Piece", "IFCLABEL", "plank")])]
    return data


def test_a_node_that_gives_its_pieces_is_an_assembly_of_them(tmp_path):
    from tensela.connectors.ifc import proposed
    data = _two_pieces()
    assert proposed("Stand", data) == "assembly"
    text = export_ifc(tmp_path / "stand.ifc", [("stand", data, {})], classes={"stand": "assembly"},
                      kinds={"stand": "Stand"}).read_text()
    assert text.count("IFCMEMBER(") == 1 and text.count("IFCPLATE(") == 1
    assert "IFCELEMENTASSEMBLY(" in text and "'post 2.00'" in text and "IFCMASSMEASURE(9.8)" in text
    # chosen as another class, or as one by a node that gives no pieces: one element, as always
    text = export_ifc(tmp_path / "one.ifc", [("stand", data, {})], classes={"stand": "member"}).read_text()
    assert "IFCELEMENTASSEMBLY(" not in text and text.count("IFCMEMBER(") == 1
    plain = _two_pieces()
    del plain.ifc_parts
    text = export_ifc(tmp_path / "plain.ifc", [("stand", plain, {})], classes={"stand": "assembly"}).read_text()
    assert "IFCELEMENTASSEMBLY(" not in text and "IFCBUILDINGELEMENTPROXY(" in text


def test_ifcopenshell_reads_the_assembly_and_its_pieces(tmp_path):
    python = checker()
    if not python:
        pytest.skip("IfcOpenShell is not at hand (.venv-ifc: tools/ifc-check-requirements.txt)")
    path = export_ifc(tmp_path / "stand.ifc", [("stand", _two_pieces(), {})], classes={"stand": "assembly"},
                      kinds={"stand": "Stand"})
    done = subprocess.run([python, "-c", ASSEMBLY_SCRIPT, str(path)], capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stderr[-3000:]
    found = json.loads(done.stdout.strip().splitlines()[-1])
    assert found["issues"] == []
    assert found["groups"] == [["stand", "Stand", "Level 0"]]
    assert found["pieces"] == [["IfcMember", "post 2.00"], ["IfcPlate", "plank 2.00"]]
    volumes = dict(found["volumes"])
    assert np.isclose(volumes["post 2.00"], 0.05 * 0.05 * 2.0)                 # its faces look out: a positive room
    assert np.isclose(volumes["plank 2.00"], 2.0 * 0.3 * 0.04)
    assert found["psets"]["post 2.00"]["Weight"] == 9.8 and found["psets"]["plank 2.00"]["Piece"] == "plank"


TYPES_SCRIPT = r'''
import json, sys
import ifcopenshell, ifcopenshell.validate, ifcopenshell.util.element as ue
f = ifcopenshell.open(sys.argv[1])
logger = ifcopenshell.validate.json_logger()
ifcopenshell.validate.validate(f, logger, express_rules=True)
types = [(t.is_a(), t.Name, sorted(o.Name for o in ue.get_types(t))) for t in f.by_type("IfcTypeObject")]
declared = [t.Name for r in f.by_type("IfcRelDeclares") for t in r.RelatedDefinitions]
def material(o):
    m = ue.get_material(o, should_skip_usage=True)
    return [m.Name, m.Category] if m is not None else None
materials = sorted({(o.Name, *(material(o) or [None, None])) for o in [*f.by_type("IfcElement"), *f.by_type("IfcTypeObject")]
                    if not o.is_a("IfcElementAssembly")}, key=str)
print(json.dumps({"issues": [str(s.get("message", s)) for s in logger.statements], "types": sorted(types),
                  "declared": sorted(declared), "tags": sorted(e.Tag for e in f.by_type("IfcElement") if e.Tag),
                  "long": [f.by_type("IfcBuilding")[0].LongName, f.by_type("IfcBuildingStorey")[0].LongName],
                  "materials": materials}))
'''


def _posts_and_a_panel():
    """Three posts alike, of steel, and a panel that brings its own tag, of wood."""
    data = _two_pieces()
    post, plank = data.ifc_parts
    post = (*post, None, "steel")
    moved = [(post[0], post[1], np.asarray(post[2]) + [dx, 0, 0], post[3], post[4], None, "steel") for dx in (1.0, 2.0)]
    data.ifc_parts = [post, *moved, (*plank, "P3", "wood")]
    return data


def test_the_pieces_of_one_name_are_of_one_type_and_numbered(tmp_path):
    text = export_ifc(tmp_path / "stand.ifc", [("stand", _posts_and_a_panel(), {})], "Stand 1",
                      classes={"stand": "assembly"}).read_text()
    assert text.count("IFCMEMBERTYPE(") == 1 and text.count("IFCPLATETYPE(") == 1
    assert "'post 2.00 #1'" in text and "'post 2.00 #3'" in text and "'plank 2.00 P3'" in text
    assert text.count("IFCRELDEFINESBYTYPE(") == 2 and "IFCRELDECLARES(" in text
    assert "IFCMATERIAL('steel',$,'steel')" in text and "IFCMATERIAL('wood',$,'wood')" in text
    assert text.count("IFCRELASSOCIATESMATERIAL(") == 2                       # one for each material


def test_ifcopenshell_reads_the_types_tags_and_long_names(tmp_path):
    python = checker()
    if not python:
        pytest.skip("IfcOpenShell is not at hand (.venv-ifc: tools/ifc-check-requirements.txt)")
    path = export_ifc(tmp_path / "stand.ifc", [("stand", _posts_and_a_panel(), {})], "Stand 1",
                      classes={"stand": "assembly"})
    done = subprocess.run([python, "-c", TYPES_SCRIPT, str(path)], capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stderr[-3000:]
    found = json.loads(done.stdout.strip().splitlines()[-1])
    assert found["issues"] == []
    assert found["types"] == [["IfcMemberType", "post 2.00", ["post 2.00 #1", "post 2.00 #2", "post 2.00 #3"]],
                              ["IfcPlateType", "plank 2.00", ["plank 2.00 P3"]]]
    assert found["declared"] == ["plank 2.00", "post 2.00"]
    assert found["tags"] == ["1", "2", "3", "P3"]
    assert found["long"] == ["Stand 1", "Level 0"]
    # Each piece of its material, and its type too.
    assert found["materials"] == sorted([[f"post 2.00 #{k}", "steel", "steel"] for k in (1, 2, 3)] +
                                        [["post 2.00", "steel", "steel"], ["plank 2.00 P3", "wood", "wood"],
                                         ["plank 2.00", "wood", "wood"]], key=lambda r: str(tuple(r)))


GROUPS_SCRIPT = r'''
import json, sys
import ifcopenshell, ifcopenshell.validate, ifcopenshell.util.element as ue
f = ifcopenshell.open(sys.argv[1])
logger = ifcopenshell.validate.json_logger()
ifcopenshell.validate.validate(f, logger, express_rules=True)
def parts(e):
    return sorted([p.is_a(), p.Name] for r in e.IsDecomposedBy for p in r.RelatedObjects)
roof = f.by_type("IfcRoof")
print(json.dumps({"issues": [str(s.get("message", s)) for s in logger.statements],
                  "roof": [[r.Name, r.PredefinedType, ue.get_container(r).Name] for r in roof],
                  "parts": parts(roof[0]) if roof else [],
                  "groups": sorted([g.Name, g.PredefinedType, parts(g)] for g in f.by_type("IfcElementAssembly")),
                  "what": sorted({(e.Name.split(" ")[0], e.PredefinedType, ue.get_type(e).PredefinedType)
                                  for e in f.by_type("IfcMember") + f.by_type("IfcPlate")})}))
'''


def _two_trusses_on_a_roof():
    """The posts of two trusses, each truss its own group, and a plank loose, all of them a roof."""
    data = _posts_and_a_panel()
    first, second, third, plank = data.ifc_parts
    data.ifc_parts = [(*first, ("truss 1", "TRUSS")), (*second, ("truss 1", "TRUSS")), (*third, ("truss 2", "TRUSS")),
                      plank]
    data.ifc_whole = ("roof", "HIP_ROOF")
    return data


def test_a_piece_says_what_it_is_where_ifc_lists_it_for_its_class(tmp_path):
    data = _posts_and_a_panel()
    first, second, third, plank = data.ifc_parts
    data.ifc_parts = [(*first, None, "stud"), (*second, None, "RAFTER"), third, (*plank, None, "STUD")]
    text = export_ifc(tmp_path / "what.ifc", [("posts", data, {})], classes={"posts": "assembly"},
                      kinds={"posts": "Scaffold"}).read_text()
    # the first post and its type (the three posts are of one type, made by the first); the second post
    assert text.count(".STUD.") == 2 and text.count(".RAFTER.") == 1
    assert ".STUD.)" not in text.split("IFCPLATE(")[-1].split(";")[0]    # not a kind of plate: «not defined»


def test_the_pieces_of_a_group_go_together_and_a_node_can_be_a_roof(tmp_path):
    text = export_ifc(tmp_path / "roof.ifc", [("roof", _two_trusses_on_a_roof(), {})], classes={"roof": "assembly"},
                      kinds={"roof": "Timber roof"}).read_text()
    assert text.count("IFCROOF(") == 1 and ".HIP_ROOF." in text
    assert text.count("IFCELEMENTASSEMBLY(") == 2 and text.count(".TRUSS.") == 2
    assert "'truss 1'" in text and "'truss 2'" in text
    # without a group nor a whole: one assembly, as before
    text = export_ifc(tmp_path / "plain.ifc", [("stand", _posts_and_a_panel(), {})],
                      classes={"stand": "assembly"}).read_text()
    assert "IFCROOF(" not in text and text.count("IFCELEMENTASSEMBLY(") == 1


def test_ifcopenshell_reads_the_roof_and_its_trusses(tmp_path):
    python = checker()
    if not python:
        pytest.skip("IfcOpenShell is not at hand (.venv-ifc: tools/ifc-check-requirements.txt)")
    path = export_ifc(tmp_path / "roof.ifc", [("roof", _two_trusses_on_a_roof(), {})], classes={"roof": "assembly"},
                      kinds={"roof": "Timber roof"})
    done = subprocess.run([python, "-c", GROUPS_SCRIPT, str(path)], capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stderr[-3000:]
    found = json.loads(done.stdout.strip().splitlines()[-1])
    assert found["issues"] == []
    assert found["roof"] == [["roof", "HIP_ROOF", "Level 0"]]
    assert found["parts"] == [["IfcElementAssembly", "truss 1"], ["IfcElementAssembly", "truss 2"],
                              ["IfcPlate", "plank 2.00 P3"]]
    assert found["groups"] == [["truss 1", "TRUSS", [["IfcMember", "post 2.00 #1"], ["IfcMember", "post 2.00 #2"]]],
                               ["truss 2", "TRUSS", [["IfcMember", "post 2.00 #3"]]]]
