"""The extension Timber (extensions/timber): light timber frame walls on a plan, with their studs and plates, their
corners and tees, their openings, blocking and sheathing, split into workshop panels with a drawing of each one. It
comes apart from Tensela, as a .zip, like Scaffold."""
import ast
import sys
import tomllib
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

from tensela import extensions as E
from tensela.data import Data, ShapeError
from tensela.geometry import CURVE
from tensela.graph import Graph

HERE = Path(__file__).resolve().parent
FOLDER = HERE.parent / "extensions" / "timber"
sys.path.insert(0, str(FOLDER))
import timber  # noqa: E402  (the pure part, without loading the extension)
from timber import system  # noqa: E402

LOCAL = "45 × 95 · 2.45–6.00"
B, D = system.SERIES[LOCAL]["section"]


def zipped(target: Path) -> Path:
    with zipfile.ZipFile(target, "w") as z:
        for f in sorted(FOLDER.rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts:
                z.write(f, f"timber/{f.relative_to(FOLDER)}")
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
def node(home):
    E.load(E.install(zipped(home / "timber.zip")))
    g = Graph()

    def make(**inputs):
        name = f"t{len(g.nodes)}"
        g.node("Timber frame", name, **inputs)
        return g.value(name)
    make.graph = g
    return make


def boxes(f):
    """Each piece as the box it takes: (kind, low corner, high corner); the walls here are square to the axes."""
    out = []
    for kind, _, c, e1, e2, size, _ in f.pieces:
        e1, e2 = np.asarray(e1, float), np.asarray(e2, float)
        half = (np.abs(e1) * size[0] + np.abs(e2) * size[1] + np.abs(np.cross(e1, e2)) * size[2]) / 2
        out.append((kind, np.asarray(c) - half, np.asarray(c) + half))
    return out


def overlaps(f):
    b = boxes(f)
    return [(b[i][0], b[j][0]) for i in range(len(b)) for j in range(i + 1, len(b))
            if np.all(np.minimum(b[i][2], b[j][2]) - np.maximum(b[i][1], b[j][1]) > 1e-6)]


def curves(*polylines):
    """Open polylines as one Data of several curves (inner walls)."""
    from tensela.data import Data
    from tensela.geometry import CURVE
    return Data(np.asarray(polylines, float), ("part",), "walls", kind=CURVE)


def plain(*args, **inputs):
    """Only the walls of package 1: without panels, sheathing nor blocking."""
    return timber.build(*args, panel=None, sheathing="none", blocking="none", **inputs)


def points(*xy):
    from tensela.data import Data
    from tensela.geometry import POINT
    return Data(np.array([[x, y, 0.0] for x, y in xy], float), ("point",), "openings", kind=POINT)


def rectangle(width, height):
    g = Graph()
    g.node("Rectangle", "r", width=width, height=height)
    return g.value("r")


# The pure part: where a plate is cut.

def test_a_plate_is_cut_on_studs_in_the_fewest_pieces_the_shortest_as_long_as_it_can_be():
    studs = [0.0225 + 0.6 * k for k in range(18)]
    cuts = system.split(0.0, 10.2, studs, 6.0)
    assert len(cuts) == 1 and cuts[0] in studs
    pieces = np.diff([0.0, *cuts, 10.2])
    assert pieces.max() <= 6.0 and pieces.min() > 4.0           # not 6.0 + 4.2: as even as the studs let it be
    assert system.split(0.0, 5.0, studs, 6.0) == []


def test_the_joints_of_the_second_top_plate_keep_away_from_those_below():
    studs = [0.0225 + 0.6 * k for k in range(30)]
    below = system.split(0.0, 17.0, studs, 6.0)
    above = system.split(0.0, 17.0, studs, 6.0, avoid=below, keep_from=0.6)
    assert len(above) <= len(below) + 1                        # one more piece at most, to keep the joints apart
    assert all(abs(a - b) >= 0.6 - 1e-9 for a in above for b in below)
    assert max(np.diff([0.0, *above, 17.0])) <= 6.0


# The node.

def test_a_house_has_its_four_walls_square_corners_and_nothing_overlaps():
    f = plain()                                          # a rectangle of 6 × 4 to the axes
    assert len(f.walls) == 4
    assert not overlaps(f)
    low = np.min([b[1] for b in boxes(f)], axis=0)
    high = np.max([b[2] for b in boxes(f)], axis=0)
    assert np.allclose(low, [-D / 2, -D / 2, 0.0]) and np.allclose(high, [6 + D / 2, 4 + D / 2, 2.44])


def test_the_studs_are_three_plates_shorter_than_the_wall_and_at_most_the_spacing_apart():
    f = plain(height=2.44, spacing=0.6)
    studs = f.of("stud")
    assert {round(p[1], 4) for p in studs} == {round(2.44 - 3 * B, 4)}
    for w in f.walls:
        along = sorted(float(np.dot(np.asarray(p[2][:2]) - w.a, w.d)) for p in studs
                       if abs(np.dot(np.asarray(p[2][:2]) - w.a, w.n)) < 1e-6)
        assert np.diff(along).max() <= 0.6 + 1e-9


def test_each_corner_has_three_studs_and_the_second_top_plate_ties_it():
    f = plain()
    for corner in ([0, 0], [6, 0], [6, 4], [0, 4]):
        near = [p for p in f.of("stud") if np.linalg.norm(np.asarray(p[2][:2]) - corner) < D + B]
        assert len(near) == 3
    # At each corner the wall that goes through on the plates below stops short on the cap, and the other way round.
    for w in f.walls:
        (m0, m1), (c0, c1) = w.reach("main"), w.reach("cap")
        assert np.isclose(m1 - w.length, D / 2) and np.isclose(c1 - w.length, -D / 2)     # it goes through
        assert np.isclose(m0, D / 2) and np.isclose(c0, -D / 2)                            # it stops against


def test_an_inner_wall_meets_the_outer_ones_in_tees_with_backing_studs():
    f = plain(rectangle(8, 5), inner=curves([[3, 0, 0], [3, 5, 0]]))
    inner = f.walls[-1]
    assert (inner.start.kind, inner.end.kind) == ("tee", "tee")
    assert np.allclose(inner.reach("main"), [D / 2, 5 - D / 2])         # from face to face
    hosts = [w for w in f.walls if w.backing]
    assert len(hosts) == 2
    assert not overlaps(f)
    backing = [p for p in f.of("stud") if abs(p[2][0] - 3) < D / 2 + B + 1e-6 and abs(p[2][0] - 3) > D / 2]
    assert len(backing) == 4                                     # two in each wall it meets


def test_a_wall_that_crosses_another_is_cut_into_two_tees():
    f = timber.build(rectangle(8, 5), inner=curves([[3, 0, 0], [3, 5, 0]], [[0, 2.5, 0], [8, 2.5, 0]]))
    across = [w for w in f.walls if np.isclose(w.a[1], 2.5) and np.isclose(w.b[1], 2.5)]
    assert len(across) == 2
    assert all((w.start.kind, w.end.kind) == ("tee", "tee") for w in across)
    assert not overlaps(f)


def test_no_plate_is_longer_than_the_longest_piece_and_its_joints_are_on_studs():
    from timber import frame
    for series in system.SERIES:
        longest = max(system.SERIES[series]["lengths"])
        f = plain(length=14, width=9, series=series)
        assert max(p[1] for p in f.pieces if p[0] != "stud") <= longest + 1e-9
        for w in f.walls:
            studs, _ = frame.studs(w, 0.6, f.section[0])
            layers = frame.plates(w, studs, longest, 0.6)
            for kind, pieces in layers.items():
                ends = w.reach("cap" if kind == "cap plate" else "main")
                joints = [s1 for s1, _ in [(p[1], 0) for p in pieces[:-1]]]
                assert np.isclose(pieces[0][0], ends[0]) and np.isclose(pieces[-1][1], ends[1])
                assert all(min(abs(j - s) for s in studs) < 1e-9 for j in joints)
            below = [p[1] for p in layers["top plate"][:-1]]
            above = [p[1] for p in layers["cap plate"][:-1]]
            assert all(abs(a - b) >= 0.6 - 1e-6 for a in above for b in below)


def test_the_other_series_and_ones_own_section_and_lengths():
    f = plain(series="38 × 89 · 2.44–4.88")
    assert f.section == (0.038, 0.089)
    own = plain(section=[0.05, 0.15], lengths=[3.0, 4.0], length=9)
    assert own.section == (0.05, 0.15)
    assert max(p[1] for p in own.pieces if p[0] != "stud") <= 4.0 + 1e-9


@pytest.mark.parametrize("inputs, message", [
    (dict(height=0.3), "too low"),
    (dict(height=7.0), "longest piece"),
    (dict(spacing=0.03), "spacing"),
    (dict(section=[0.001, 2.0]), "section"),
    (dict(lengths=[0, 3]), "lengths"),
])
def test_what_cannot_be_built_is_said(inputs, message):
    with pytest.raises(ShapeError, match=message):
        timber.build(**inputs)


def test_the_node_gives_its_pieces_their_axes_and_the_walls_as_bodies(node):
    bare = dict(panel_length=None, sheathing="none", blocking="none")
    every = node(**bare)
    studs = node(what="studs", **bare)
    plates = node(what="bottom and top plates", **bare)
    assert len(every.values) == len(studs.values) + len(plates.values)
    axes = node(what="axes")
    assert np.asarray(axes.values).shape[1:] == (2, 3)
    contour = node(what="contour", **bare)
    assert len(contour.values) == 4 * 8                        # four walls, a box each


def test_a_rectangle_or_curves_are_plans_and_other_things_are_not(node):
    g = node.graph
    plan = g.node("Rectangle", "plan", width=7, height=5)
    g.node("Timber frame", "house", base=plan)
    assert len(g.value("house").values)
    box = g.node("Box", "box")
    g.node("Timber frame", "wrong", base=box)
    with pytest.raises(Exception, match="curves"):
        g.value("wrong")


def test_every_text_has_its_spanish():
    source = "\n".join((FOLDER / "timber" / f).read_text(encoding="utf-8") for f in ("__init__.py", "floor.py", "clt.py", "parts.py", "panel.py"))
    spanish = tomllib.loads((FOLDER / "extension.toml").read_text(encoding="utf-8"))["translations"]["es"]
    texts = set()
    for n in ast.walk(ast.parse(source)):
        if isinstance(n, ast.Call):
            name = getattr(n.func, "id", getattr(n.func, "attr", ""))
            if name == "tr" and n.args and isinstance(n.args[0], ast.Constant):
                texts.add(n.args[0].value)
            if name == "Input":
                texts.add(n.args[0].value.replace("_", " "))
                for k in n.keywords:
                    if k.arg == "help":
                        texts.add(ast.literal_eval(k.value))
            if name == "node":
                texts.add(ast.literal_eval(n.args[0]))
                texts.add(ast.literal_eval(n.args[5]))
    texts |= set(timber.SERIES) | set(timber.WHAT) | set(timber.KINDS) | set(timber.SHEATHING) | set(timber.BLOCKING)
    texts |= (set(timber.FLOOR_WHAT) | set(timber.FLOOR_KINDS) | set(timber.DIRECTIONS) | set(timber.SUBFLOOR)
              | set(timber.BRIDGING))
    texts |= set(timber.CLT_WHAT) | set(timber.ELEMENTS) | {"wall panel", "slab panel", "roof panel"}
    texts |= set(timber.parts.COLUMNS) | {"Timber: pieces", "to buy", "The list of pieces of a Timber frame, a Timber "
                                          "floor or some CLT panels: how many of each, their m³, and what to buy"}
    from tensela.translations.es import TEXTS as core
    missing = sorted(t for t in texts if t not in spanish and t not in core)
    assert not missing, "\n".join(missing)
    # Its own words, not those of the core (where Tensela already says something else with them).
    shown = {**core, **{k: v for k, v in spanish.items() if k not in core}}
    assert shown["every piece"] == "todas las piezas" and shown["bottom and top plates"] == "soleras"
    assert shown["sheet"] == "plancha" and shown["header"] == "dintel" and shown["outside"] == "afuera"


def test_a_section_and_lengths_written_by_hand_in_the_field():
    f = timber.build(section="0.05; 0.15", lengths="3; 4")
    assert f.section == pytest.approx((0.05, 0.15))
    assert max(p[1] for p in f.of("bottom plate", "top plate", "cap plate")) <= 4.0 + 1e-9
    assert timber.build(section="0,05 0,15").section == pytest.approx((0.05, 0.15))
    with pytest.raises(ShapeError):
        timber.build(section="five")


def test_in_a_tee_the_cap_plate_laps_over_the_other_wall_and_that_one_leaves_it_room():
    f = plain(rectangle(8, 5), inner=curves([[3, 0, 0], [3, 5, 0]]))
    inner = [p for p in f.of("cap plate") if abs(p[2][0] - 3) < 1e-6 and abs(p[3][1]) > 0.9]  # along y, at x = 3
    ys = [(p[2][1] - p[1] / 2, p[2][1] + p[1] / 2) for p in inner]
    half = f.section[1] / 2
    assert min(a for a, _ in ys) == pytest.approx(-half) and max(b for _, b in ys) == pytest.approx(5 + half)
    assert not overlaps(f)


def test_where_two_walls_cross_their_caps_meet_on_the_axis_of_the_one_they_meet():
    f = timber.build(rectangle(8, 5), inner=curves([[3, 0, 0], [3, 5, 0]], [[0, 2.5, 0], [8, 2.5, 0]]))
    assert not overlaps(f)
    # With short lengths the caps are cut too, each stretch between tees on its own: no scraps beside a tee.
    f = timber.build(rectangle(8, 5), spacing=0.4, section="0.05 0.15", lengths="3 4",
                     inner=curves([[3, 0, 0], [3, 5, 0]], [[0, 2.5, 0], [8, 2.5, 0]]))
    assert not overlaps(f)
    assert min(p[1] for p in f.of("cap plate")) > 1.0


# Package 2: openings, blocking, sheathing, workshop panels and their drawings.

HOUSE = dict(openings=points((1.5, 0), (4.5, 0), (6, 2)), opening_width=[0.9, 1.2, 1.2],
             opening_height=[2.0, 1.1, 1.1], sill=[0, 0.9, 0.9])


def test_a_door_and_windows_are_framed_and_nothing_overlaps():
    f = timber.build(**HOUSE)
    kinds = Counter(p[0] for p in f.pieces)
    assert kinds["king stud"] == 6 and kinds["jack stud"] == 6 and kinds["header"] == 3 and kinds["sill"] == 2
    assert kinds["cripple stud"] > 0
    assert not overlaps(f)
    # The door: the bottom plate stops at it; its jacks reach its top, under the header.
    door = (1.05, 1.95)
    assert not any(p[2][1] < 0.1 and p[2][0] - p[1] / 2 < door[1] - 1e-6 and p[2][0] + p[1] / 2 > door[0] + 1e-6
                   for p in f.of("bottom plate"))
    jacks = [p for p in f.of("jack stud") if p[2][1] < 0.1 and p[2][0] < 2.1]
    assert len(jacks) == 2 and all(np.isclose(p[2][2] + p[1] / 2, 2.0) for p in jacks)
    # No common stud stands in an opening.
    for x0, x1, top in ((1.05, 1.95, 2.0), (3.9, 5.1, 2.0)):
        assert not any(p[2][1] < 0.1 and x0 < p[2][0] < x1 for p in f.of("stud"))


def test_a_header_is_deeper_the_wider_its_opening():
    from timber import members
    assert members.Opening(3, 0.9, 2, 0).header() == 0.145
    assert members.Opening(3, 1.5, 2, 0).header() == 0.195
    assert members.Opening(3, 2.4, 2, 0).header() == 0.295


@pytest.mark.parametrize("inputs, message", [
    (dict(openings=points((0.3, 0))), "corner"),
    (dict(openings=points((3, 0)), opening_height=2.3), "too tall"),
    (dict(openings=points((2, 0), (2.6, 0))), "too close"),
    (dict(openings=points((3, 2))), "away from every wall"),
    (dict(openings=points((3, 0)), sill=0.05), "sill"),
    (dict(panel=0.5), "two spacings"),
    (dict(sheet=[0.1, 2.44, 0.01]), "sheet"),
])
def test_what_cannot_be_opened_or_split_is_said(inputs, message):
    with pytest.raises(ShapeError, match=message):
        timber.build(**inputs)


def test_the_walls_are_split_into_workshop_panels_with_a_stud_of_each_on_the_joint():
    f = timber.build(length=8, width=5, panel=2.4)
    assert all(p1 - p0 <= 2.4 + 1e-9 for _, _, p0, p1 in f.panels)
    w = f.walls[0]
    joints = [p1 for name, i, p0, p1 in f.panels if i == 0][:-1]
    assert joints
    for j in joints:
        at_joint = [p for p in f.of("stud") if p[2][1] < 0.1 and abs(abs(p[2][0] - (w.a[0] + j)) - B / 2) < 1e-6]
        assert len(at_joint) == 2                                 # one stud of each panel
        # The bottom and top plates are cut there; the second top plate goes over it.
        for kind in ("bottom plate", "top plate"):
            assert not any(p[2][1] < 0.1 and abs(p[2][0] - j) < p[1] / 2 - 1e-6 for p in f.of(kind))
    assert not overlaps(f)
    whole = timber.build(length=8, width=5, panel=None)
    assert len(whole.panels) == 4


def test_the_sheathing_is_in_whole_sheets_outside_with_its_joints_on_studs_and_holes_at_the_openings():
    f = timber.build(**HOUSE)
    sheets = f.of("sheet")
    assert sheets and max(p[5][0] for p in sheets) <= 1.22 + 1e-9 and max(p[5][1] for p in sheets) <= 2.44 + 1e-9
    assert not overlaps(f)
    # Outside: beyond the face of each wall, never inside the house.
    t = 0.0111
    for p in sheets:
        x, y = p[2][:2]
        assert x < -D / 2 + 1e-9 or x > 6 + D / 2 - 1e-9 or y < -D / 2 + 1e-9 or y > 4 + D / 2 - 1e-9
    # The area: the walls outside, less the openings.
    area = sum(p[5][0] * p[5][1] for p in sheets)
    outside = 2 * (6 + D + t + 4 + D + t) * 2.44 - 2 * t * 2.44 * 2      # the corners, covered once
    holes = 0.9 * 2.0 + 2 * 1.2 * 1.1
    assert area == pytest.approx(outside - holes, rel=0.01)
    # Each piece remembers its whole sheet: as many sheets as the walls need, a sheet cut around a window is one.
    assert len({p[6]["sheet"] for p in sheets}) < len(sheets)


def test_blocking_goes_between_the_studs_at_mid_height_and_not_in_the_openings():
    f = timber.build(**HOUSE)
    blocks = f.of("blocking")
    mid = B + (2.44 - 3 * B) / 2
    assert blocks and all(np.isclose(p[2][2], mid) for p in blocks)
    assert all(p[1] <= 0.6 for p in blocks)
    assert not any(p[2][1] < 0.1 and 1.05 < p[2][0] < 1.95 for p in blocks)    # not across the door
    assert not timber.build(blocking="none").of("blocking")


def test_the_same_piece_has_the_same_mark():
    f = timber.build(**HOUSE)
    by_mark = {}
    for p in f.pieces:
        if p[0] != "sheet":
            by_mark.setdefault(p[6]["mark"], set()).add((p[0], round(p[1], 4)))
    assert all(len(v) == 1 for v in by_mark.values())
    assert sorted(by_mark) == list(range(1, len(by_mark) + 1))
    studs = {p[6]["mark"] for p in f.of("stud")}
    assert studs == {1}                                           # all the common studs are the same piece


def test_the_assembly_drawings_lie_flat_beside_the_frame(node):
    house = dict(openings=points((1.5, 0), (4.5, 0)), opening_width=[0.9, 1.2], opening_height=[2.0, 1.1],
                 sill=[0, 0.9])
    drawn = node(what="assembly drawings", **house)
    lines = np.asarray(drawn.values)
    assert lines.ndim == 3 and lines.shape[2] == 3
    assert np.allclose(lines[..., 2], 0.0)                        # flat on the ground
    assert lines[..., 0].min() > 6 + 1.0                          # beside the frame, not on it
    f = timber.build(**house)
    framing = [p for p in f.pieces if p[0] not in ("cap plate", "sheet")]
    closed = [s for s in lines if np.allclose(s[0], s[-1]) and len({tuple(np.round(q, 6)) for q in s}) == 4]
    assert len(closed) >= len(framing)                            # an outline for each piece (and more)
    panels = node(what="workshop panels")
    assert len(panels.values) == len(timber.build().panels) * 8


@pytest.mark.parametrize("empty", ["", "  ", 0, "0"])
def test_an_empty_or_zero_panel_length_is_one_panel_for_each_wall(node, empty):
    assert len(np.asarray(node(panel_length=empty, what="workshop panels").values)) == 4 * 8    # 8 corners each
    assert len(np.asarray(node(panel_length="3,6", what="workshop panels").values)) == 8 * 8


# --- The floor (package 3) ----------------------------------------------------------------------------------------

def _overlaps(f):
    """Pairs of pieces that overlap (on a plan along x and y: their boxes are aligned)."""
    boxes = []
    for p in f.pieces:
        c, e1, e2 = np.asarray(p[2]), np.asarray(p[3]), np.asarray(p[4])
        half = np.asarray(p[5]) / 2
        ext = np.abs(e1) * half[0] + np.abs(e2) * half[1] + np.abs(np.cross(e1, e2)) * half[2]
        boxes.append((p[0], c - ext + 1e-6, c + ext - 1e-6))
    return [(a[0], b[0]) for i, a in enumerate(boxes) for b in boxes[i + 1:]
            if np.all(a[1] < b[2]) and np.all(b[1] < a[2])]


L_PLAN = np.array([[0, 0, 0], [8, 0, 0], [8, 4, 0], [4, 4, 0], [4, 7, 0], [0, 7, 0]], float)
STAIR = np.array([[1, 4.5, 0], [3.6, 4.5, 0], [3.6, 5.5, 0], [1, 5.5, 0]], float)


def curves(*polylines, closed=False):
    from tensela.geometry import CLOSED_CURVE
    return Data(np.array(polylines, float), ("curve",), kind=CLOSED_CURVE if closed else CURVE)


def test_a_floor_on_the_house_of_6_by_4():
    f = timber.build_floor()
    count = Counter(p[0] for p in f.pieces)
    # The two rims of 6.10 m, longer than the longest piece (6.00), spliced on the end of a joist.
    assert count["rim joist"] == 6 and count["joist"] == 14 and count["bridging"] == 15
    rims = f.of("rim joist")
    assert max(p[1] for p in rims) <= 6.0 + 1e-9 and np.isclose(sum(p[1] for p in rims), 2 * 6.095 + 2 * 4.005)
    joist_x = {round(p[2][0], 4) for p in f.of("joist")}
    splices = {round(p[2][0] + s * p[1] / 2, 4) for p in rims if abs(p[3][0]) > 0.5 for s in (-1, 1)}
    assert splices - {-0.0475, 6.0475} <= joist_x
    assert f.depth == 0.245                                   # 4 m of span: a twentieth is 0.20
    assert not _overlaps(f)
    joists = f.of("joist")
    assert all(np.isclose(p[1], 4.095 - 2 * 0.045) for p in joists)      # from rim to rim, to the walls' outer face
    t = sorted(p[2][0] for p in joists)
    assert np.allclose(np.diff(t), 0.4)
    # The grid starts at one rim; the joist that would fall 5 mm from the other one is not there, and the last
    # bay is a little longer than the spacing.
    rims = (-0.0475 + 0.0225, 6.0475 - 0.0225)
    assert np.isclose(t[0] - rims[0], 0.4) and 0.4 < rims[1] - t[-1] <= 1.25 * 0.4
    assert all(np.isclose(p[2][2], 2.44 + 0.245 / 2) for p in joists)
    # The subfloor covers the floor to the outer face of the walls, in whole sheets but at the edges.
    sheets = f.of("sheet")
    assert np.isclose(sum(p[5][0] * p[5][1] for p in sheets), 6.095 * 4.095)
    assert max(p[5][0] for p in sheets) <= 2.44 + 1e-9 and max(p[5][1] for p in sheets) <= 1.22 + 1e-9
    assert all(np.isclose(p[2][2], 2.44 + 0.245 + 0.009) for p in sheets)


def test_a_joist_almost_against_a_trimmer_is_not_there():
    hole = curves([[2, 0.7, 0], [3, 0.7, 0], [3, 3.3, 0], [2, 3.3, 0]], closed=True)
    for spacing in (0.4, 0.6):
        f = timber.build_floor(hole=hole, spacing=spacing, depth=0.295)
        trimmers = {round(p[2][0], 4) for p in f.of("trimmer")}
        for p in f.of("joist") + f.of("tail joist"):
            assert all(abs(p[2][0] - t) - 0.045 >= min(0.1, 0.25 * spacing - 0.045) - 1e-9 for t in trimmers)
        assert not _overlaps(f)
    # At 0.6 the joist at 1.775 would be 3 cm from the trimmer: it is not there, and nothing else moves.
    edge = 1.775 + 0.045 / 2 + 0.03 + 2 * 0.045
    f = timber.build_floor(hole=curves([[edge, 0.7, 0], [3, 0.7, 0], [3, 3.3, 0], [edge, 3.3, 0]], closed=True),
                           spacing=0.6, depth=0.295)
    t = sorted(round(p[2][0], 3) for p in f.of("joist"))
    assert 1.775 not in t and 1.175 in t and 3.575 in t


def test_the_subfloor_joints_fall_on_joists_and_are_staggered():
    f = timber.build_floor()
    centres = {round(p[2][0], 4) for p in f.of("joist")} | {round(-0.0475 + 0.0225, 4), round(6.0475 - 0.0225, 4)}
    rows = {}
    for p in f.of("sheet"):
        x0, x1 = p[2][0] - p[5][0] / 2, p[2][0] + p[5][0] / 2
        rows.setdefault(round(p[2][1], 3), []).append((x0, x1))
    joints = []
    for row in rows.values():
        inner = sorted(x for a, b in row for x in (a, b) if -0.04 < x < 6.04)
        assert all(any(abs(x - c) < 1e-3 for c in centres) for x in inner)
        joints.append(set(round(x, 3) for x in inner))
    first, second = list(rows)[:2]
    assert joints[0] != joints[1]                            # each row starts with a different piece


def test_the_joists_go_the_short_way_or_the_long_way_with_a_support():
    with pytest.raises(ShapeError, match="span"):
        timber.build_floor(direction="longest span")         # 6 m: too long for any joist
    f = timber.build_floor(direction="longest span", supports=curves([[3, -1, 0], [3, 5, 0]]))
    assert f.span < 3.01 and f.depth == 0.195
    assert all(abs(p[3][0]) > 0.99 for p in f.of("joist"))   # along x
    assert not _overlaps(f)
    # Joists of 6 m: longer than 4.88 with the other series... the series of 38 cuts them on the support.
    g = timber.build_floor(direction="longest span", series=timber.SERIES[1], supports=curves([[3, -1, 0], [3, 5, 0]]))
    assert max(p[1] for p in g.of("joist")) < 3.1
    with pytest.raises(ShapeError, match="across the joists"):
        timber.build_floor(supports=curves([[3, -1, 0], [3, 5, 0]]))   # along the joists


def test_an_l_with_a_hole_for_a_stair():
    f = timber.build_floor(curves(L_PLAN, closed=True), supports=curves([[0, 3.5, 0], [8, 3.5, 0]]),
                           hole=curves(STAIR, closed=True))
    count = Counter(p[0] for p in f.pieces)
    assert count["rim joist"] == 8 and count["trimmer"] == 8 and count["header joist"] == 4
    assert count["tail joist"] > 0
    assert not _overlaps(f)
    outer = 8.095 * 4.095 + 4.095 * 3.0
    assert np.isclose(sum(p[5][0] * p[5][1] for p in f.of("sheet")), outer - 2.6 * 1.0)
    # Nothing in the hole.
    for p in f.pieces:
        x, y = p[2][:2]
        assert not (1.01 < x < 3.59 and 4.51 < y < 5.49)
    with pytest.raises(ShapeError, match="room around it"):
        timber.build_floor(hole=curves([[0, 1, 0], [1, 1, 0], [1, 2, 0], [0, 2, 0]], closed=True))


def test_the_sides_of_a_floor_go_at_right_angles():
    with pytest.raises(ShapeError, match="right angles"):
        timber.build_floor(curves([[0, 0, 0], [6, 0, 0], [5, 4, 0], [0, 4, 0]], closed=True))
    turned = L_PLAN @ np.array([[np.cos(0.4), np.sin(0.4), 0], [-np.sin(0.4), np.cos(0.4), 0], [0, 0, 1]])
    f = timber.build_floor(curves(turned, closed=True), supports=curves(
        np.array([[0, 3.5, 0], [8, 3.5, 0]]) @ np.array([[np.cos(0.4), np.sin(0.4), 0],
                                                       [-np.sin(0.4), np.cos(0.4), 0], [0, 0, 1]])))
    assert Counter(p[0] for p in f.pieces)["rim joist"] == 8


def test_the_floor_node_gives_its_pieces_axes_and_contour(home):
    E.load(E.install(zipped(home / "timber.zip")))
    g = Graph()
    g.node("Timber floor", "f")
    every = g.value("f")
    g.change(g.nodes["f"], "what", "framing")
    framing = g.value("f")
    g.change(g.nodes["f"], "what", "subfloor")
    subfloor = g.value("f")
    assert len(every.values) == len(framing.values) + len(subfloor.values)
    g.change(g.nodes["f"], "what", "axes")
    axes = np.asarray(g.value("f").values)
    assert axes.shape[1:] == (2, 3)
    # Every end of a joist's axis is on a rim's axis: the Bar analysis sees them joined.
    ends = {tuple(np.round(p, 5)) for a in axes for p in a}
    rims = [a for a in axes if abs(a[0][0] - a[1][0]) > 1 and abs(a[0][1] - a[1][1]) < 1e-9 or
            abs(a[0][1] - a[1][1]) > 1 and abs(a[0][0] - a[1][0]) < 1e-9]
    assert rims and len(ends) < 2 * len(axes)
    g.change(g.nodes["f"], "what", "contour")
    contour = g.value("f")
    assert np.allclose(np.ptp(np.asarray(contour.values), axis=0), [6.095, 4.095, 0.245 + 0.018])
    g.change(g.nodes["f"], "joist_depth", "0,295")
    g.change(g.nodes["f"], "what", "joists")
    assert np.isclose(np.ptp(np.asarray(g.value("f").values)[:, 2]), 0.295)


# --- CLT panels ---------------------------------------------------------------------------------------------------

def _point(*xyz):
    from tensela.geometry import POINT
    return Data(np.array(xyz, float), ("point",), kind=POINT)


def _hip_roof(z0=2.58, top=4.0):
    from tensela.meshes import kind_mesh
    p = np.array([[-0.05, -0.05, z0], [6.05, -0.05, z0], [6.05, 4.05, z0], [-0.05, 4.05, z0], [2.0, 2.0, top],
                  [4.0, 2.0, top]], float)
    return Data(p, (), kind=kind_mesh([(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)]))


def test_clt_on_the_house_of_6_by_4():
    c = timber.build_clt()
    count = Counter(p.kind for p in c.panels)
    assert count["wall panel"] == 4 and count["slab panel"] == 3
    assert [p.name for p in c.panels] == [f"P{k}" for k in range(1, 8)]
    walls = c.of("wall panel")
    assert np.isclose(sum(p.volume for p in walls), (2 * 6 + 2 * 4) * 2.44 * 0.1)   # at the corners, no overlap
    assert all(np.isclose(p.thickness, 0.1) for p in walls)
    slab = c.of("slab panel")
    assert np.isclose(sum(p.area for p in slab), 6.1 * 4.1)                       # to the outer face of the walls
    assert all(np.isclose(p.size[0], 6.1 / 3) and np.isclose(p.size[1], 4.1) for p in slab)
    assert all(np.isclose(p.points(p.rings[0], p.low)[:, 2], 2.44).all() for p in slab)
    assert clt_layers() == (3, 5, 7)


def clt_layers():
    return timber.clt.layers(0.1), timber.clt.layers(0.14), timber.clt.layers(0.24)


def test_clt_openings_are_cut_out_and_the_joints_keep_off_them():
    c = timber.build_clt(openings=_point([3, 0, 0], [0, 2, 0]), opening_width="1; 1,2", opening_height="2,1; 1,2",
                         sill="0; 0,9")
    areas = sorted(round(p.area, 3) for p in c.of("wall panel"))
    assert areas == sorted([round(6 * 2.44 - 2.1, 3), round(4 * 2.44 - 1.44, 3), round(6 * 2.44, 3),
                            round(4 * 2.44, 3)])
    window = [p for p in c.of("wall panel") if len(p.rings) == 2]
    assert len(window) == 1                                   # a window is a hole; a door, a notch in the outline
    # A wall of 14 m in two panels; its joint off the window in the middle, 30 cm from its side.
    c = timber.build_clt(length=14, openings=_point([7, 0, 0]), opening_width=1.2, opening_height=1.2, sill=0.9)
    front = [p for p in c.of("wall panel") if np.isclose(p.v[2], 1) and np.allclose(abs(p.u), [1, 0, 0])
             and np.isclose(p.origin[1], 0)]
    assert len(front) == 2 and all(p.size[0] <= 12 for p in front)
    xs = [a[0] for a, b in c.joints if np.isclose(a[1], 0) and np.isclose(a[2], 0)]
    assert len(xs) == 1 and (np.isclose(xs[0], 6.4 - 0.3) or np.isclose(xs[0], 7.6 + 0.3))
    with pytest.raises(ShapeError):
        timber.build_clt(openings=_point([3, 0, 0]), opening_height=2.6)            # higher than the wall


def test_clt_slab_with_a_hole_the_other_way():
    hole = curves([[2, 0.7, 0], [3, 0.7, 0], [3, 3.3, 0], [2, 3.3, 0]], closed=True)
    c = timber.build_clt(hole=hole, direction="longest span")
    slab = c.of("slab panel")
    assert len(slab) == 2 and all(np.isclose(p.size[1], 6.1) for p in slab)
    assert np.isclose(sum(p.area for p in slab), 6.1 * 4.1 - 2.6)
    assert len(timber.build_clt(elements="slab").of("wall panel")) == 0
    with pytest.raises(ShapeError):
        timber.build_clt(height=3.2)                          # higher than a panel is wide
    assert timber.build_clt(height=3.2, panel_width=3.5).of("wall panel")


def test_clt_a_hip_roof_from_the_faces_of_a_mesh():
    c = timber.build_clt(roof=_hip_roof())
    roof = c.of("roof panel")
    assert len(roof) == 10 and all(p.size[0] <= 2.95 + 1e-9 for p in roof)
    assert all(p.normal[2] > 0 for p in roof)                 # on top of the faces
    plan = sum(p.area * p.normal[2] for p in roof)            # seen from above, they cover the roof once
    assert np.isclose(plan, 6.1 * 4.1, rtol=1e-6)
    only = timber.build_clt(roof=_hip_roof(), elements="none")
    assert {p.kind for p in only.panels} == {"roof panel"}


def test_clt_node_outputs(home):
    E.load(E.install(zipped(home / "timber.zip")))
    g = Graph()
    g.node("CLT panels", "c")
    for what in timber.CLT_WHAT:
        g.change(g.nodes["c"], "what", what)
        assert (len(np.asarray(g.value("c").values)) > 0) == (what != "roof"), what     # no roof connected
    g.change(g.nodes["c"], "what", "joints")
    assert np.asarray(g.value("c").values).shape[1:] == (2, 3)
    g.change(g.nodes["c"], "wall_thickness", "0,12")
    g.change(g.nodes["c"], "what", "walls")
    assert len(np.asarray(g.value("c").values)) > 0


# --- The list of pieces and IFC -------------------------------------------------------------------------------------

def test_the_list_of_a_frame_counts_its_pieces_by_mark_and_what_to_buy():
    f = timber.build()
    rows = timber.parts.framing(f.pieces, f.board, f.stock)
    pieces = [r for r in rows if r["group"] == "pieces" and r["piece"] != "sheet"]
    assert sum(r["quantity"] for r in pieces) == len([p for p in f.pieces if p[0] != "sheet"])
    assert len({r["mark"] for r in pieces}) == len(pieces)                 # one row for each mark
    sheet = next(r for r in rows if r["piece"] == "sheet")
    assert sheet["quantity"] == len({p[6]["sheet"] for p in f.of("sheet")})  # whole sheets
    buy = [r for r in rows if r["group"] == "buy"]
    assert all(r["length"] in f.stock for r in buy)                        # lengths that are sold
    # The bought length holds every piece cut from it.
    assert sum(r["quantity"] * r["length"] for r in buy) >= sum(r["quantity"] * r["length"] for r in pieces)
    count, used, bought = timber.parts.totals(rows)
    assert bought >= used and count == sum(r["quantity"] for r in pieces) + sheet["quantity"]
    text = timber.parts.as_text(rows, ",")
    assert text.splitlines()[0] == "Piece,Mark,Section (mm),Length (m),Cuts (°),Quantity,m³"
    assert "Total to buy" in text


def test_the_list_of_a_floor_has_its_marks_and_of_clt_its_panels():
    fl = timber.build_floor()
    rows = timber.parts.framing(fl.pieces, fl.board, fl.stock)
    assert all(r["mark"].isdigit() for r in rows if r["group"] == "pieces" and r["piece"] != "sheet")
    assert all(r["length"] <= 6.0 + 1e-9 for r in rows if r["group"] == "buy")
    c = timber.build_clt()
    rows = timber.parts.panels(c.panels, timber.clt.layers)
    assert [r["mark"] for r in rows] == [p.name for p in c.panels]
    assert np.isclose(timber.parts.totals(rows)[1], round(sum(p.volume for p in c.panels), 3))
    assert timber.parts.table_rows(rows)[0][2] == "100 · 3 layers"


def _exported(home, kind, what, before=None, **inputs):
    """A node of Timber exported to IFC; `before`, the inputs of a Timber roof it goes on (a Roof covering)."""
    from tensela.connectors.ifc import export_ifc, proposed
    E.load(E.install(zipped(home / "timber.zip")))
    g = Graph()
    if before is not None:
        g.node("Timber roof", "roof", **before)
        inputs["roof"] = g.nodes["roof"]
    g.node(kind, "t", what=what, **inputs)
    data = g.value("t")
    assert proposed(kind, data) == "assembly"
    return export_ifc(home / "t.ifc", [("t", data, {})], "house", classes={"t": "assembly"}, kinds={"t": kind})


def test_to_ifc_each_piece_of_a_frame_its_element_and_its_type(home):
    text = _exported(home, "Timber frame", "every piece").read_text()
    assert "IFCELEMENTASSEMBLY(" in text and text.count("IFCMEMBER(") > 100 and text.count("IFCPLATE(") > 10
    assert "IFCMEMBERTYPE(" in text and "'stud 45x95 2.305 #1'" in text and "IFCRELDECLARES(" in text
    assert text.count("IFCMEMBERTYPE(") == len({p[6]["mark"] for p in timber.build().pieces if p[0] != "sheet"})
    assert "IFCMATERIAL('wood',$,'wood')" in text and "IFCMATERIAL('wood-based panel',$,'wood')" in text


def test_to_ifc_each_clt_panel_a_plate_named_by_its_tag(home):
    text = _exported(home, "CLT panels", "every panel").read_text()
    assert text.count("IFCPLATE(") == 7 and "'CLT wall panel 100 mm P1'" in text and "'P7'" in text
    assert text.count("IFCPLATETYPE(") == 2                               # walls of 100, slab of 140
    assert "IFCMATERIAL('CLT',$,'wood')" in text


def test_ifcopenshell_reads_the_timber_pieces(home):
    import json
    import subprocess
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from test_ifc import TYPES_SCRIPT, checker
    python = checker()
    if not python:
        pytest.skip("IfcOpenShell is not at hand (.venv-ifc: tools/ifc-check-requirements.txt)")
    for kind, what in (("CLT panels", "every panel"), ("Timber floor", "every piece")):
        path = _exported(home, kind, what)
        done = subprocess.run([python, "-c", TYPES_SCRIPT, str(path)], capture_output=True, text=True, timeout=300)
        assert done.returncode == 0, done.stderr[-3000:]
        found = json.loads(done.stdout.strip().splitlines()[-1])
        assert found["issues"] == [], (kind, found["issues"][:5])
        assert found["types"] and found["long"] == ["house", "Level 0"]
        assert all(m[1] in ("wood", "wood-based panel", "CLT") for m in found["materials"]), found["materials"][:5]
        for E_ in list(E.LOADED):
            E.unload(E_)


PANEL = r"""
import sys
from types import SimpleNamespace
from PySide6.QtWidgets import QApplication
app = QApplication([])
from tensela import language, extensions as E
language.LANGUAGE = "en"
from tensela.graph import Graph
E.load(E.install(sys.argv[1]))
g = Graph()
g.node("Timber frame", "house")
g.node("CLT panels", "clt")
g.value("house"); g.value("clt")
import importlib
module = E.LOADED["timber"][0]
PartsPanel = importlib.import_module(module.__name__ + ".panel").PartsPanel
panel = PartsPanel(SimpleNamespace(project=SimpleNamespace(graph=g)))
assert panel.title.text().startswith("house: ") and panel.title.text().endswith(" m³"), panel.title.text()
assert panel.tree.topLevelItemCount() > 10 and panel.note.text().startswith("To buy:"), panel.note.text()
panel.follow("clt")
assert panel.title.text() == "clt: 7 pieces, 8,38 m³" or panel.title.text() == "clt: 7 pieces, 8.38 m³", panel.title.text()
assert panel.tree.topLevelItem(0).text(1) == "P1"
print("ok")
"""


def test_its_panel_follows_the_chosen_node(home):
    import os
    import subprocess
    pytest.importorskip("PySide6")
    script = home / "panel.py"
    script.write_text(PANEL, encoding="utf-8")
    env = {**os.environ, "XDG_CONFIG_HOME": str(home / "config"), "XDG_DATA_HOME": str(home / "share"),
           "QT_QPA_PLATFORM": "offscreen", "PYTHONPATH": str(Path(__file__).resolve().parent.parent / "src")}
    env.pop(E.ENVIRONMENT, None)
    result = subprocess.run([sys.executable, str(script), str(zipped(home / "timber.zip"))], env=env,
                            capture_output=True, text=True, timeout=180)
    assert "ok" in result.stdout, result.stdout[-2000:] + result.stderr[-4000:]


def test_pieces_of_one_size_have_one_mark_whatever_their_last_decimal():
    f = timber.build_floor()                 # the rims of 6.10 m, spliced: 3.2225 and 3.2225000000000006 m
    by_size = {}
    for p in f.of("rim joist"):
        by_size.setdefault(round(p[1], 6), set()).add(p[6]["mark"])
    assert all(len(marks) == 1 for marks in by_size.values()), by_size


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
next(a for a in every(w._menu_extensions) if a.text() == "Timber: open the dwelling in modules").trigger(); settle()
assert "dwelling" in w.project.graph.nodes and not w.last_errors, w.last_errors
next(a for a in every(w._menu_extensions) if a.text() == "Timber: open the house (frame and CLT)").trigger(); settle()
assert {"frame house", "frame top", "clt house"} <= set(w.project.graph.nodes) and not w.last_errors, w.last_errors
next(a for a in every(w._menu_extensions) if a.text() == "Timber: open the house in L (roof in rafters)").trigger()
settle()
assert {"roof", "openings in the roof", "tiles"} <= set(w.project.graph.nodes) and not w.last_errors, w.last_errors
next(a for a in every(w._menu_extensions) if a.text() == "Timber: open the house (frame and CLT)").trigger(); settle()
next(a for a in every(w._menu_extensions) if a.text() == "Panel: Timber: pieces").trigger(); settle()
panel = w.show_extension_panel("Timber: pieces", "timber")
panel.follow("clt house")
assert panel.title.text().startswith("clt house: ") and panel.tree.topLevelItemCount() > 5, panel.title.text()
from tensela.connectors.ifc import classes_of, export_ifc, kinds_of
classes = classes_of(w.project)
assert classes["frame house"] == classes["clt house"] == "assembly", classes
text = export_ifc(sys.argv[2], w.project.visible_objects(), "house", classes, kinds_of(w.project)).read_text()
assert text.count("IFCELEMENTASSEMBLY(") > 3 and text.count("IFCMEMBER(") > 100 and "IFCMATERIAL('CLT'" in text
assert text.count("IFCROOF(") == 1 and ".TRUSS." in text      # the roof, its trusses each together
from tensela.ui import help as H
for kind in ("frame house", "frame top", "clt house"):
    url = H.node_url(w.project.graph.nodes[kind].kind).toString()
    assert url == "https://tensela.com/manual/extensions/timber/", url
print("ok")
"""


def test_in_the_window_its_examples_its_list_and_its_ifc(home):
    import os
    import subprocess
    pytest.importorskip("PySide6")
    script = home / "window.py"
    script.write_text(WINDOW, encoding="utf-8")
    env = {**os.environ, "XDG_CONFIG_HOME": str(home / "config"), "XDG_DATA_HOME": str(home / "share"),
           "XDG_CACHE_HOME": str(home / "cache"), "XDG_RUNTIME_DIR": str(home), "QT_QPA_PLATFORM": "offscreen",
           "PYTHONPATH": str(Path(__file__).resolve().parent.parent / "src")}
    env.pop("TENSELA_CALCULATE_HERE", None)
    env.pop(E.ENVIRONMENT, None)
    result = subprocess.run([sys.executable, str(script), str(zipped(home / "timber.zip")), str(home / "p.ifc")],
                            env=env, capture_output=True, text=True, timeout=240)
    assert "ok" in result.stdout, result.stdout[-2000:] + result.stderr[-4000:]


@pytest.mark.parametrize("example, controls", [("house.tela", {"length": (5.0, 9.0), "width": (3.0, 5.0)}),
                                               ("house-l.tela", {"pitch": (38.0, 50.0)}),
                                               ("modules.tela", {"length": (8.0, 16.0)})])
def test_each_example_computes_along_its_sliders(home, example, controls):
    from tensela.project_file import open_
    E.load(E.install(zipped(home / "timber.zip")))
    project = open_(FOLDER / "timber" / example)
    assert {(c.node, c.input_, c.minimum, c.maximum) for c in project.controls} == {
        (node, "value", lo, hi) for node, (lo, hi) in controls.items()}
    g = project.graph
    for control in project.controls:              # every step of each slider, as a person moves it
        steps = int(round((control.maximum - control.minimum) / control.step))
        for k in range(steps + 1):
            g.change(control.node, "value", round(control.minimum + k * control.step, 6))
            for name in project.export:
                data = g.value(name)
                assert data.parts, name
                assert "glass" in name or getattr(data, "ifc_parts", None), name     # (the glass: a shape)


def test_an_older_tensela_gets_the_pieces_as_it_reads_them(monkeypatch):
    """A Tensela older than 1.1.3 reads five fields of each piece: it gets those, without the tag or the material;
    1.1.3 reads seven, and leaves out the eighth (the assembly of a truss)."""
    from tensela.connectors import ifc
    f = timber.build()
    assert len(timber._ifc_framing(f, ("stud",))[0]) == 9 and timber._ifc_framing(f, ("stud",))[0][8] == "STUD"
    monkeypatch.delattr(ifc, "MATERIAL_CATEGORY")
    assert len(timber._ifc_framing(f, ("stud",))[0]) == 5
    assert len(timber._ifc_panels(timber.build_clt().panels)[0]) == 5


# --- The roof (0.2, package 1) --------------------------------------------------------------------------------------

from timber import roof as R  # noqa: E402

PLANS = {
    "rectangle": [(0, 0), (6, 0), (6, 4), (0, 4)],
    "square": [(0, 0), (5, 0), (5, 5), (0, 5)],
    "L": [(0, 0), (8, 0), (8, 4), (4, 4), (4, 8), (0, 8)],
    "T": [(0, 0), (9, 0), (9, 3), (6, 3), (6, 8), (3, 8), (3, 3), (0, 3)],
    "U": [(0, 0), (9, 0), (9, 7), (6, 7), (6, 3), (3, 3), (3, 7), (0, 7)],
    "trapezium": [(0, 0), (8, 0), (6.5, 4), (1, 5)],
    "hexagon": [(4 * np.cos(a), 4 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 7)[:-1]],
    "skewed L": [(0, 0), (9, 0), (9, 3.5), (4, 4.2), (3.6, 8), (0, 8)],
    "clockwise": [(0, 0), (0, 4), (6, 4), (6, 0)],
}


def _plan_area(p) -> float:
    return abs(R._area(np.asarray(p, float)[:, :2]))


@pytest.mark.parametrize("name", sorted(PLANS))
@pytest.mark.parametrize("gables", [False, True])
def test_the_slopes_of_a_roof_cover_its_eaves_each_one_flat_at_its_pitch(name, gables):
    pitch, height, overhang = 30.0, 2.44, 0.5
    r = R.build(np.array(PLANS[name], float), pitch, height, overhang, gables)
    eaves = r.eaves
    assert np.isclose(sum(_plan_area(poly) for _, poly in r.slopes), _plan_area(eaves))
    slope = np.tan(np.radians(pitch))
    m = len(eaves)
    for side, poly in r.slopes:                       # every point of a slope: as high as it is far from its eaves
        a, b = eaves[side, :2], eaves[(side + 1) % m, :2]
        d = (b - a) / np.linalg.norm(b - a)
        far = (poly[:, :2] - a) @ np.array([-d[1], d[0]])
        assert np.allclose(poly[:, 2], eaves[0, 2] + slope * far, atol=1e-6)
        assert far.min() > -1e-6
    assert np.isclose(eaves[0, 2], height - overhang * slope)
    for _, poly in r.gables:                          # the gables stand up, on the line of the walls
        assert np.ptp(poly[:, 2]) > 0.5 and np.isclose(poly[:, 2].min(), height)


def test_hips_over_outer_corners_valleys_over_inner_ones_and_a_ridge_on_top():
    def count(name, gables=False):
        return Counter(kind for kind, _, _ in R.build(np.array(PLANS[name], float), 30, 2.44, 0.4, gables).lines)
    assert count("rectangle") == Counter(hip=4, ridge=1, eaves=4)
    assert count("square") == Counter(hip=4, eaves=4)               # a pyramid: its four hips meet at a point
    assert count("rectangle", True) == Counter(verge=4, ridge=1, eaves=2)
    assert count("L")["valley"] == 1 and count("L")["hip"] == 5
    assert count("T")["valley"] == 2 and count("U")["valley"] == 2
    r = R.build(np.array(PLANS["rectangle"], float), 30, 2.44, 0.4, False)
    ridge = next((a, b) for kind, a, b in r.lines if kind == "ridge")
    assert np.allclose(sorted([ridge[0][0], ridge[1][0]]), [2.0, 4.0])      # 4 m wide: 2 m in from each end
    assert np.isclose(ridge[0][2], 2.44 + 2.0 * np.tan(np.radians(30)))   # over the line of the walls, 2 m up the slope


def test_the_gables_are_the_short_ends_or_the_tips_of_the_wings():
    def ends(name):
        return R.gable_sides(R.clean(np.array(PLANS[name], float)))
    assert ends("rectangle") == [1, 3]                 # the 4 m sides
    assert len(ends("L")) == 2 and len(ends("U")) == 2 and len(ends("T")) == 3
    assert len(ends("square")) == 2 and len(ends("hexagon")) == 2


def test_a_plan_with_too_wide_an_overhang_or_too_few_corners_is_refused():
    with pytest.raises(ValueError, match="overhang"):
        R.build(np.array(PLANS["U"], float), 30, 2.44, 1.6, False)
    with pytest.raises(ValueError):
        R.build(np.array([(0, 0), (1, 0)], float), 30, 2.44, 0.4, False)


def _l_plan(g):
    for i, (x, y) in enumerate(PLANS["L"]):
        g.node("Point", f"lp{i}", x=x, y=y)
    g.node("Merge", "lpoints", **{k: g.nodes[f"lp{i}"] for i, k in enumerate("abcdef")})
    g.node("Curve through points", "L", points=g.nodes["lpoints"], smooth=False, closed=True)
    return g.nodes["L"]


def test_the_roof_node_gives_its_slopes_gables_and_lines(home):
    E.load(E.install(zipped(home / "timber.zip")))
    g = Graph()
    plan = _l_plan(g)
    g.node("Timber roof", "hipped", base=plan, structure="shape only", what="slopes")
    slopes = g.value("hipped")
    assert not slopes.kind.curve and len(slopes.kind.faces) >= 6
    for what, shape, count in (("valleys", "hipped", 1), ("hips", "hipped", 5), ("eaves", "gabled", 4),
                               ("lines", "gabled", 12)):
        g.node("Timber roof", f"{what} {shape}", base=plan, shape=shape, what=what, structure="shape only")
        lines = g.value(f"{what} {shape}")
        assert lines.kind.curve and np.asarray(lines.values).shape == (count, 2, 3)
    g.node("Timber roof", "gables", base=plan, shape="gabled", what="gables", structure="shape only")
    assert len(g.value("gables").kind.faces) == 2                  # a triangle at the tip of each wing
    g.node("Timber roof", "bare", structure="shape only", what="slopes")
    assert len(g.value("bare").kind.faces) == 6                    # the 6 × 4 rectangle: two trapezia, two triangles
    g.node("CLT panels", "clt", base=plan, roof=g.nodes["hipped"], elements="none", what="roof")
    assert len(g.value("clt").parts) > 6                           # its slopes in CLT panels


@pytest.mark.parametrize("inputs, message", [
    (dict(pitch=80), "pitch"), (dict(overhang=5), "overhang"), (dict(shape="flat"), "shape"),
    (dict(what="gables"), "no gables"), (dict(pitch=2), "pitch"), (dict(what="valleys"), "no valleys"),
])
def test_the_roof_node_says_what_is_wrong(home, inputs, message):
    E.load(E.install(zipped(home / "timber.zip")))
    g = Graph()
    g.node("Timber roof", "r", **inputs)
    with pytest.raises(Exception, match=message):
        g.value("r")


def test_a_roof_needs_a_closed_plan(home):
    E.load(E.install(zipped(home / "timber.zip")))
    g = Graph()
    g.node("Line by direction", "wall", from_=(0, 0, 0), direction=(1, 0, 0), length=6)
    g.node("Timber roof", "r", base=g.nodes["wall"])
    with pytest.raises(Exception, match="closed curve"):
        g.value("r")


# --- The rafters (0.2, package 2) ------------------------------------------------------------------------------------

from timber import rafters as RF  # noqa: E402



def _rafters(name, gables=False, ties="ceiling joists", pitch=30.0, spacing=0.6):
    from timber import floor as F
    return RF.build(np.array(PLANS[name], float), pitch, 2.44, 0.4, gables, spacing, 0.045, 0.095,
                    F.DEPTHS["45 × 95 · 2.45–6.00"], None, ties)


def _closed(faces) -> bool:
    edges = Counter()
    for f in faces:
        for i in range(3):
            edges[tuple(sorted((f[i], f[(i + 1) % 3])))] += 1
    return all(v == 2 for v in edges.values())


@pytest.mark.parametrize("name", ["rectangle", "square", "L", "T", "U", "trapezium", "hexagon"])
@pytest.mark.parametrize("gables", [False, True])
def test_every_piece_of_a_roof_is_a_closed_body_under_the_top_of_the_roof(name, gables):
    r = _rafters(name, gables)
    assert r.of("common rafter", "jack rafter")
    for piece in r.pieces:
        points, faces = piece[6]["body"]
        assert _closed(faces), piece[0]
        for x in points:
            h = RF.height_at(r.shape, x)
            assert h is None or x[2] <= h + 1e-6, piece[0]


@pytest.mark.parametrize("name", ["rectangle", "L", "T", "U", "trapezium", "hexagon"])
def test_no_rafter_runs_into_the_ridge_a_hip_or_a_valley(name):
    r = _rafters(name)
    limas = [(a[:2], c[:2]) for kind, a, c in r.shape.lines if kind in ("ridge", "hip", "valley")]
    for piece in r.of("common rafter", "jack rafter", "valley jack", "cripple jack"):
        points = piece[6]["body"][0]
        assert all(RF._footprint_distance(points, a, c) >= 0.0225 - 1.1e-3 for a, c in limas)


def test_a_gabled_house_of_6_by_4_in_rafters():
    r = _rafters("rectangle", gables=True)
    count = Counter(p[0] for p in r.pieces)
    # every 60 cm from one gable wall to the other, on each slope, and the verge rafters out on the overhang
    assert count["common rafter"] == 22 and count["verge rafter"] == 4 and count["ridge"] == 1
    assert count["ceiling joist"] == 9 and count["gable stud"] > 0   # none over the gable walls: their studs tie
    assert (r.depth, r.deeper) == (0.145, 0.195)            # 2.77 m along the slope: a twenty-fourth, in a sold depth
    for piece in r.of("common rafter"):
        points = piece[6]["body"][0]
        assert np.isclose(points[:, 2], 2.44).sum() >= 4      # the seat of its birdsmouth on the top of the wall
        assert np.isclose(piece[1], 2.829, atol=0.005)       # from the eaves to the ridge, along the slope
    for piece in r.of("gable stud"):
        points = piece[6]["body"][0]
        assert np.isclose(points[:, 2].min(), 2.44)           # on the top of the gable wall


def test_the_jack_rafters_get_shorter_towards_the_corner_and_each_size_has_its_mark():
    r = _rafters("rectangle")
    front = sorted((p[2][0], p[1]) for p in r.of("jack rafter") if abs(p[3][1]) > 0.5 and p[2][1] < 2 and p[2][0] < 2)
    lengths = [length for _, length in front]
    assert len(lengths) >= 3 and lengths == sorted(lengths)   # from the corner in, each a little longer
    from timber import _mark
    _mark(r, RF.KINDS)
    marks = {}
    for p in r.pieces:
        marks.setdefault((p[0], round(p[1], 3), p[6]["cut"]), set()).add(p[6]["mark"])
    assert all(len(m) == 1 for m in marks.values())
    assert len({p[6]["mark"] for p in r.of("jack rafter")}) > 2


def test_a_wider_house_takes_deeper_rafters_and_collar_ties_go_high():
    r = RF.build(np.array([(0, 0), (12, 0), (12, 8), (0, 8)], float), 35, 2.44, 0.5, True, 0.6, 0.045, 0.095,
                 (0.145, 0.195, 0.245, 0.295), None, "collar ties")
    assert r.depth == 0.245 and r.deeper == 0.295
    ridge = max(a[2] for kind, a, _ in r.shape.lines if kind == "ridge")
    for piece in r.of("collar tie"):
        z = piece[6]["body"][0][:, 2]
        assert z.min() > 2.44 + (ridge - 2.44) / 2             # in the upper half
        assert z.max() < ridge


def test_the_roof_node_in_rafters_gives_its_pieces_its_list_and_its_ifc(home):
    E.load(E.install(zipped(home / "timber.zip")))
    g = Graph()
    plan = _l_plan(g)
    g.node("Timber roof", "roof", base=plan)
    every = g.value("roof")
    assert not every.kind.curve and len(every.ifc_parts) > 50
    rows = every.parts
    assert any(r["piece"] == "common rafter" for r in rows) and any(r["piece"] == "valley jack" for r in rows)
    assert any(r["group"] == "buy" for r in rows)
    for what in ("rafters", "ridge, hips and valleys", "ties", "axes"):
        g.node("Timber roof", what, base=plan, what=what)
        assert np.asarray(g.value(what).values).size > 0
    g.node("Timber roof", "studs", base=plan, what="gable studs")
    with pytest.raises(Exception, match="gable studs"):
        g.value("studs")                                       # a hipped roof has no gables
    # the top of the rafters is the roof: higher than the shape through the walls
    g.node("Timber roof", "raised", base=plan, what="slopes")
    g.node("Timber roof", "through the walls", base=plan, what="slopes", structure="shape only")
    assert np.asarray(g.value("raised").values)[:, 2].max() > np.asarray(g.value("through the walls").values)[:, 2].max()
    g.node("Timber roof", "nothing", base=plan, structure="shape only")
    with pytest.raises(Exception, match="no pieces"):
        g.value("nothing")


def _overlap(body_a, body_b) -> float:
    """How deep two convex bodies go into each other (0 if they do not), by separating axes."""
    (qa, fa), (qb, fb) = body_a, body_b
    if np.any(qa.max(0) < qb.min(0)) or np.any(qb.max(0) < qa.min(0)):
        return 0.0

    def normals(q, f):
        out = []
        for a, b, c in f:
            n = np.cross(q[b] - q[a], q[c] - q[a])
            if np.linalg.norm(n) > 1e-12:
                out.append(n / np.linalg.norm(n))
        return out

    def edges(q, f):
        out = []
        for a, b, c in f:
            for i, j in ((a, b), (b, c)):
                e = q[j] - q[i]
                if np.linalg.norm(e) > 1e-9:
                    out.append(e / np.linalg.norm(e))
        return out
    axes = normals(qa, fa) + normals(qb, fb)
    for x in edges(qa, fa)[::2]:
        for y in edges(qb, fb)[::2]:
            n = np.cross(x, y)
            if np.linalg.norm(n) > 1e-6:
                axes.append(n / np.linalg.norm(n))
    best = np.inf
    for n in axes:
        pa, pb = qa @ n, qb @ n
        best = min(best, min(pa.max(), pb.max()) - max(pa.min(), pb.min()))
        if best <= 0:
            return 0.0
    return best


@pytest.mark.parametrize("plan,gables", [
    ([(0, 0), (6, 0), (6, 4), (0, 4)], False),
    ([(0, 0), (8, 0), (8, 4), (4, 4), (4, 8), (0, 8)], False),
    ([(0, 0), (8, 0), (8, 4), (4, 4), (4, 8), (0, 8)], True),
    ([(0, 0), (9, 0), (9, 3), (6, 3), (6, 8), (3, 8), (3, 3), (0, 3)], True),
    ([(0, 0), (9, 0), (9, 7), (6, 7), (6, 3), (3, 3), (3, 7), (0, 7)], False),
])
def test_roof_members_meet_without_going_into_each_other(plan, gables):
    """Where the ridge, the hips and the valleys meet, none goes into another; a ridge in line is one piece; and
    the hips that meet at a ridge's end find it there."""
    from timber import floor, rafters
    r = rafters.build(np.array(plan, float), 30, 2.44, 0.4, gables, 0.6, 0.045, 0.095,
                      floor.DEPTHS["45 × 95 · 2.45–6.00"], None, "ceiling joists")
    members = r.of("ridge", "hip", "valley")
    for i, a in enumerate(members):
        for b in members[i + 1:]:
            assert _overlap(a[6]["body"], b[6]["body"]) < 2e-3, (a[0], b[0])
    if plan == [(0, 0), (9, 0), (9, 3), (6, 3), (6, 8), (3, 8), (3, 3), (0, 3)]:
        assert Counter(p[0] for p in members)["ridge"] == 2      # the long one in one piece, the wing's
    if plan == [(0, 0), (6, 0), (6, 4), (0, 4)]:
        ridge = r.of("ridge")[0]
        assert ridge[1] > 2.0 + 0.04                              # out to where the hips meet, past its line


# --- The trusses (0.2, package 3) ------------------------------------------------------------------------------------

def _trusses(plan, gables=False, kind="Fink", joints="gusset plates", spacing=0.6):
    from timber import floor as F, trusses as TR
    return TR.build(np.array(plan, float), 30, 2.44, 0.4, gables, spacing, 0.045, 0.095,
                    F.DEPTHS["45 × 95 · 2.45–6.00"], None, kind, joints)


@pytest.mark.parametrize("kind, posts, diagonals", [("Fink", 0, 4), ("Howe", 3, 2), ("Pratt", 3, 2),
                                                    ("king post", 1, 2)])
def test_each_kind_of_truss_has_its_webs_and_a_plate_on_each_side_of_each_joint(kind, posts, diagonals):
    r = _trusses([(0, 0), (6, 0), (6, 7), (0, 7)], True, kind)
    assert len(r.trusses) >= 12                                # every 60 cm along the 7 m, one over each gable wall
    for number in range(1, len(r.trusses) + 1):
        mine = Counter(p[0] for p in r.pieces if p[6].get("truss") == number)
        assert mine["top chord"] == 2 and mine["bottom chord"] == 1
        assert mine["truss post"] == posts and mine["truss diagonal"] == diagonals
        assert mine["gusset plate"] % 2 == 0 and mine["gusset plate"] >= 2 * (3 + posts + diagonals // 2)
    assert not r.of("ceiling joist", "collar tie", "gable stud")   # the trusses tie the walls; their webs, the gables


def test_trusses_with_six_panels_over_eight_metres():
    r = _trusses([(0, 0), (12, 0), (12, 9.5), (0, 9.5)], True, "Howe")
    mine = Counter(p[0] for p in r.pieces if p[6].get("truss") == 3)
    assert mine["truss post"] == 5 and mine["truss diagonal"] == 4


def test_nail_plates_are_thin_and_of_steel():
    r = _trusses([(0, 0), (6, 0), (6, 4), (0, 4)], True, "Fink", "nail plates")
    plates = r.of("nail plate")
    assert plates and not r.of("gusset plate")
    assert all(abs(p[5][1] - 0.002) < 1e-9 for p in plates)


def test_a_hipped_roof_in_trusses_has_a_girder_at_each_end_of_the_ridge_and_its_ends_in_rafters():
    r = _trusses([(0, 0), (6, 0), (6, 4), (0, 4)])
    assert len(r.trusses) == 5                                 # three in the 2 m of the ridge, two girders
    girders = [t for t in r.trusses if len(t.faces) == 1]      # their plates on the inner side only
    assert len(girders) == 2
    xs = sorted(float(t.origin[0]) for t in girders)
    assert 2.0 < xs[0] < 2.1 and 3.9 < xs[1] < 4.0             # just inside the ends of the ridge, off the hips
    assert not r.of("ridge")                                   # nothing bears on it any more: the trusses carry
    assert len(r.of("hip")) == 4 and len(r.of("jack rafter")) > 20
    assert r.of("raised plate")                                # the jack rafters sit as high as the bottom chords
    top = 2.44 + r.depth
    for p in r.of("raised plate"):
        q = p[6]["body"][0]
        assert abs(q[:, 2].min() - 2.44) < 1e-9 and abs(q[:, 2].max() - top) < 1e-9


def test_a_t_in_trusses_has_them_in_its_body_and_its_wing_and_rafters_where_they_meet():
    r = _trusses(PLANS["T"], True)
    along_x = [t for t in r.trusses if abs(t.g[0]) < 1e-6]     # across the body
    along_y = [t for t in r.trusses if abs(t.g[1]) < 1e-6]     # across the wing
    assert len(along_x) >= 8 and len(along_y) >= 8
    assert r.of("valley jack") and r.of("ridge")               # where the wing meets the body: rafters on a ridge


@pytest.mark.parametrize("name, gables", [("rectangle", False), ("rectangle", True), ("L", False), ("T", True),
                                          ("U", False)])
@pytest.mark.parametrize("kind", ["Fink", "Howe"])
def test_no_piece_of_a_roof_in_trusses_goes_into_another(name, gables, kind):
    m3 = pytest.importorskip("manifold3d")
    plan = [(0, 0), (6, 0), (6, 4), (0, 4)] if name == "rectangle" else PLANS[name]
    r = _trusses(plan, gables, kind)

    def solid(p):
        q, f = p[6]["body"]
        return m3.Manifold(m3.Mesh(vert_properties=np.asarray(q, np.float32), tri_verts=np.asarray(f, np.uint32)))
    solids = [solid(p) for p in r.pieces]
    assert all(s.status() == m3.Error.NoError and s.volume() > 0 for s in solids)
    boxes = [(p[6]["body"][0].min(0), p[6]["body"][0].max(0)) for p in r.pieces]
    for i in range(len(solids)):
        for j in range(i + 1, len(solids)):
            (a0, a1), (b0, b1) = boxes[i], boxes[j]
            if np.any(a1 < b0 + 1e-6) or np.any(b1 < a0 + 1e-6):
                continue
            assert (solids[i] ^ solids[j]).volume() < 2e-7, (r.pieces[i][0], r.pieces[j][0])


def test_the_roof_node_in_trusses_gives_its_pieces_its_drawings_its_list_and_its_ifc(home):
    E.load(E.install(zipped(home / "timber.zip")))
    g = Graph()
    g.node("Timber roof", "roof", shape="gabled", structure="trusses")
    every = g.value("roof")
    rows = every.parts
    assert any(r["piece"] == "top chord" for r in rows) and any(r["piece"] == "gusset plate" for r in rows)
    bought = [r for r in rows if r["group"] == "buy"]
    assert bought and sum(r["quantity"] for r in bought) > 20
    names = [part[1] for part in every.ifc_parts]
    assert any(n.startswith("gusset plate 15 mm") for n in names)
    for what in ("trusses", "joint plates", "axes"):
        g.node("Timber roof", what, shape="gabled", structure="trusses", what=what)
        assert np.asarray(g.value(what).values).size > 0
    g.node("Timber roof", "drawings", shape="gabled", structure="trusses", what="truss drawings")
    drawn = g.value("drawings")
    assert drawn.kind.curve and np.asarray(drawn.values)[..., 0].min() > 6.0   # beside the roof
    g.node("Timber roof", "no drawings", what="truss drawings")
    with pytest.raises(Exception, match="no trusses"):
        g.value("no drawings")
    g.node("Timber roof", "pratt", structure="trusses", truss="Pratt", truss_joints="nail plates", spacing=1.2)
    assert any(r["piece"] == "nail plate" for r in g.value("pratt").parts)


# --- The openings of a roof: skylights and dormers ------------------------------------------------------------------

from timber import openings as OP  # noqa: E402

OPENINGS_PLAN = [(0, 0), (10, 0), (10, 7), (0, 7)]


def _opened(structure, openings, plan=OPENINGS_PLAN, pitch=40):
    from timber import floor, rafters, trusses
    D = floor.DEPTHS["45 × 95 · 2.45–6.00"]
    if structure == "rafters":
        return rafters.build(np.array(plan, float), pitch, 2.44, 0.4, False, 0.6, 0.045, 0.095, D, None,
                             "ceiling joists", openings=openings)
    return trusses.build(np.array(plan, float), pitch, 2.44, 0.4, False, 0.6, 0.045, 0.095, D, None, "Fink",
                         "gusset plates", openings=openings)


def _no_clash(pieces):
    m3 = pytest.importorskip("manifold3d")

    def solid(p):
        q, f = p[6]["body"]
        return m3.Manifold(m3.Mesh(vert_properties=np.asarray(q, np.float32), tri_verts=np.asarray(f, np.uint32)))
    solids = [solid(p) for p in pieces]
    assert all(s.status() == m3.Error.NoError and s.volume() > 0 for s in solids)
    boxes = [(p[6]["body"][0].min(0), p[6]["body"][0].max(0)) for p in pieces]
    for i in range(len(solids)):
        for j in range(i + 1, len(solids)):
            (a0, a1), (b0, b1) = boxes[i], boxes[j]
            if np.any(a1 < b0 + 1e-6) or np.any(b1 < a0 + 1e-6):
                continue
            assert (solids[i] ^ solids[j]).volume() < 2e-7, (pieces[i][0], pieces[j][0], pieces[i][2])


def test_a_skylight_cuts_the_rafters_onto_double_headers_between_double_trimmers():
    r = _opened("rafters", [OP.Opening("skylight", 3.0, 1.8, 0.8, 1.2)])
    kinds = Counter(p[0] for p in r.pieces)
    assert kinds["trimmer rafter"] == 4 and kinds["roof header"] == 4 and len(r.glass) == 1
    # no rafter through the glass: between the trimmers, nothing over the hole
    glass = r.glass[0]
    xs, ys = glass[:, 0], glass[:, 1]
    for p in r.of("common rafter", "jack rafter"):
        q = p[6]["body"][0]
        inside = (q[:, 0] > xs.min() + 1e-6) & (q[:, 0] < xs.max() - 1e-6) & \
                 (q[:, 1] > ys.min() + 1e-6) & (q[:, 1] < ys.max() - 1e-6)
        assert not inside.any()
    # the rafters it cuts, in two, and no tie for them
    assert sum(1 for p in r.pieces if p[6].get("split")) >= 2
    _no_clash(r.pieces)


@pytest.mark.parametrize("structure", ["rafters", "trusses"])
def test_dormers_of_two_slopes_and_of_one_stand_on_their_holes_without_clashes(structure):
    ops = [OP.Opening("skylight", 3.0, 1.8, 0.8, 1.2), OP.Opening("dormer", 6.5, 0.9, 1.4, 1.0, "gabled"),
           OP.Opening("dormer", 5.0, 6.1, 1.6, 1.1, "shed")]
    r = _opened(structure, ops)
    kinds = Counter(p[0] for p in r.pieces)
    for kind in ("dormer plate", "dormer stud", "dormer header", "dormer sill", "dormer rafter", "dormer jack",
                 "dormer ridge", "valley board"):
        assert kinds[kind] > 0, kind
    assert kinds["dormer header"] == 2 and kinds["valley board"] == 2 and kinds["dormer ridge"] == 1
    assert len(r.glass) == 3                                   # the skylight and the two windows
    _no_clash(r.pieces)


def test_with_trusses_the_ones_in_the_way_of_an_opening_give_way_to_rafters():
    plan = [(0, 0), (14, 0), (14, 7), (0, 7)]
    whole = _opened("trusses", [], plan)
    opened = _opened("trusses", [OP.Opening("dormer", 7.0, 1.0, 1.4, 1.0, "gabled")], plan)
    assert 0 < len(opened.trusses) < len(whole.trusses)
    _no_clash(opened.pieces)


@pytest.mark.parametrize("opening, message", [
    (OP.Opening("skylight", 30.0, 1.8, 0.8, 1.2), "on a slope"),
    (OP.Opening("skylight", 5.0, 3.3, 0.8, 1.2), "clear of the ridge"),
    (OP.Opening("skylight", 5.0, 0.1, 0.8, 1.2), "above the walls"),
    (OP.Opening("skylight", 5.0, 1.8, 8.0, 1.2), "between 0.3 and 4"),
    (OP.Opening("dormer", 5.0, 1.0, 1.4, 0.5, "gabled"), "at least"),
    (OP.Opening("dormer", 5.0, 1.0, 1.4, 1.0, "shed", 38), "shed dormer"),
])
def test_an_opening_that_does_not_fit_says_why(opening, message):
    with pytest.raises(ShapeError, match=message):
        _opened("rafters", [opening])


def test_two_openings_too_close_along_the_eaves_say_so():
    with pytest.raises(ShapeError, match="too close"):
        _opened("rafters", [OP.Opening("skylight", 3.0, 1.8, 0.8, 1.2), OP.Opening("skylight", 3.6, 2.4, 0.8, 0.6)])


def test_the_roof_node_gives_its_openings_its_glass_and_lists_them(home):
    E.load(E.install(zipped(home / "timber.zip")))
    g = Graph()
    g.node("Point", "sky", x=3.0, y=1.8)
    g.node("Point", "dormer", x=5.5, y=0.9)
    g.node("Timber roof", "bare", length=10.0, width=7.0, pitch=40.0)
    common = dict(roof=g.nodes["bare"], skylights=g.nodes["sky"], dormers=g.nodes["dormer"])
    g.node("Roof openings", "roof", **common)
    rows = g.value("roof").parts
    assert any(r["piece"] == "trimmer rafter" for r in rows) and any(r["piece"] == "dormer stud" for r in rows)
    names = [part[1] for part in g.value("roof").ifc_parts]
    assert any(n.startswith("valley board") for n in names)
    g.node("Roof openings", "openings", what="openings", **common)
    g.node("Roof openings", "glass", what="glass", **common)
    assert np.asarray(g.value("openings").values).size and np.asarray(g.value("glass").values).size
    g.node("Roof openings", "shed", dormer_roof="one slope", **common)
    assert any(r["piece"] == "dormer rafter" for r in g.value("shed").parts)
    g.node("Timber roof", "flat", length=10.0, width=7.0, pitch=40.0, structure="shape only")
    g.node("Roof openings", "on flat", **{**common, "roof": g.nodes["flat"]})
    with pytest.raises(Exception, match="rafters or trusses"):
        g.value("on flat")
    g.node("Roof openings", "none", roof=g.nodes["bare"])
    with pytest.raises(Exception, match="needs points"):
        g.value("none")
    g.node("Roof openings", "loose", skylights=g.nodes["sky"])
    with pytest.raises(Exception, match="takes a roof"):
        g.value("loose")
    g.node("Timber roof", "alone", what="openings")
    with pytest.raises(Exception, match="can be"):                 # its openings come with Roof openings
        g.value("alone")


def test_the_roof_nodes_go_in_any_order_and_build_again_only_what_changes(home):
    import time
    E.load(E.install(zipped(home / "timber.zip")))
    g = Graph()
    g.node("Point", "sky", x=3.0, y=1.8)
    g.node("Timber roof", "roof", length=10.0, width=7.0, pitch=40.0)
    g.node("Roof openings", "open", roof=g.nodes["roof"], skylights=g.nodes["sky"])
    g.node("Roof covering", "top", roof=g.nodes["open"], on_top="battens")
    g.node("Roof covering", "first", roof=g.nodes["roof"], on_top="battens")
    g.node("Roof openings", "then", roof=g.nodes["first"], skylights=g.nodes["sky"])
    rows = lambda n: sorted((r["piece"], r.get("quantity")) for r in g.value(n).parts)   # noqa: E731
    assert rows("top") == rows("then")                      # openings and then what goes on top, or the other way
    assert not any(r["piece"] == "batten" for r in g.value("roof").parts)
    assert not any(r["piece"] == "trimmer rafter" for r in g.value("first").parts)
    g.value("open")
    started = time.perf_counter()
    g.node("Roof covering", "sheets", roof=g.nodes["open"], on_top="sheathing")
    g.value("sheets")
    assert time.perf_counter() - started < 1.5               # the frame of the roof, kept: only the sheets are new


@pytest.mark.parametrize("structure", ["rafters", "trusses"])
def test_a_T_with_a_narrower_stem_has_its_valleys_meet_its_ridge_without_slivers(structure):
    from timber import roof
    plan = [(0, 0), (12, 0), (12, 4.5), (8, 4.5), (8, 10), (4, 10), (4, 4.5), (0, 4.5)]
    shape = roof.build(np.array(plan, float), 40, 2.44, 0.4, False)
    lines = Counter(kind for kind, *_ in shape.lines)
    assert lines["valley"] == 2 and lines["ridge"] == 2 and lines["hip"] == 6
    ends = [tuple(np.round(b, 6)) for kind, a, b in shape.lines if kind == "valley"]
    assert ends[0] == ends[1]                          # both valleys end where the ridge of the stem begins
    r = _opened(structure, [], plan)
    jacks = sorted(round(p[2][0], 3) for p in r.of("valley jack"))
    assert jacks and jacks == sorted(round(12 - x, 3) for x in jacks)    # as many on each side, in mirror
    _no_clash(r.pieces)
    _no_clash(_opened(structure, [OP.Opening("skylight", 9.0, 3.1, 0.8, 1.2)], plan).pieces)


# --- On top of a roof: purlins, battens or sheets; the cuts and the hangers in the list; the roof in IFC ------------

from timber import covering as CO  # noqa: E402

SERIES0 = "45 × 95 · 2.45–6.00"


def _covered(structure, on_top, openings=(), plan=OPENINGS_PLAN, pitch=40, gables=False):
    from timber import floor, rafters, trusses
    D = floor.DEPTHS[SERIES0]
    if structure == "rafters":
        r = rafters.build(np.array(plan, float), pitch, 2.44, 0.4, gables, 0.6, 0.045, 0.095, D, None,
                          "ceiling joists", openings=openings)
    else:
        r = trusses.build(np.array(plan, float), pitch, 2.44, 0.4, gables, 0.6, 0.045, 0.095, D, None, "Fink",
                          "gusset plates", openings=openings)
    top, sheets = CO.build(r, r.holes, 0.4, 0.095, 0.045, on_top, SERIES0)
    return r, top, sheets


ROOF_L = [(0, 0), (12, 0), (12, 7), (7, 7), (7, 13), (0, 13)]


@pytest.mark.parametrize("structure", ["rafters", "trusses"])
@pytest.mark.parametrize("on_top", ["purlins", "battens", "sheathing"])
def test_what_goes_on_top_meets_at_the_hips_and_valleys_without_clashing(structure, on_top):
    r, top, sheets = _covered(structure, on_top, plan=ROOF_L)
    kind = CO.KIND[on_top]
    assert top and {p[0] for p in top} == {kind}
    assert (sheets > 0) == (on_top == "sheathing")
    lowest = min(float(p[:, 2].min()) for _, p in r.shape.slopes)
    highest = max(float(p[:, 2].max()) for _, p in r.shape.slopes)
    for p in top:                                       # on the slopes, not under them nor floating
        z = p[6]["body"][0][:, 2]
        assert float(z.min()) >= lowest - 1e-6 and float(z.max()) <= highest + 0.1
    _no_clash(r.pieces + top)


def test_purlins_longer_than_the_longest_length_are_joined_over_a_rafter():
    r, top, _ = _covered("rafters", "purlins", plan=[(0, 0), (14, 0), (14, 6), (0, 6)], pitch=30, gables=True)
    longest = max(system.SERIES[SERIES0]["lengths"])
    assert all(p[1] <= longest + 1e-6 for p in top)
    rafters_x = sorted({round(float(p[2][0]), 4) for p in r.of("common rafter", "verge rafter")})
    ends = [float(e[0]) for p in top for e in p[6]["axis"]]
    joints = [x for x in ends if 0.5 < x < 13.5]
    assert joints and all(min(abs(x - c) for c in rafters_x) < 1e-3 for x in joints)


def test_on_top_goes_around_a_skylight_and_a_dormer_and_on_the_dormers_roof():
    ops = [OP.Opening("skylight", 3.0, 1.8, 0.8, 1.2), OP.Opening("dormer", 5.5, 0.9, 1.4, 1.1, "gabled", None)]
    for on_top in ("purlins", "sheathing"):
        r, top, _ = _covered("rafters", on_top, ops)
        _no_clash(r.pieces + top)
        h = r.holes[0][0]                                # the skylight: nothing on its hole
        for p in top:
            centre = np.asarray(p[2])[:2] - h.e0
            a, u = centre @ h.ed, centre @ h.g
            assert not (h.a0 + 0.05 < a < h.a1 - 0.05 and h.u0 + 0.05 < u < h.u1 - 0.05)
    r, top, _ = _covered("rafters", "purlins", ops)
    across = [p for p in top if abs(np.asarray(p[3])[:2] @ h.ed) < 0.1]     # on the dormer, along its slopes
    assert len(across) >= 4
    r, top, _ = _covered("rafters", "battens", [OP.Opening("dormer", 5.0, 0.9, 1.4, 1.1, "shed", None)])
    _no_clash(r.pieces + top)


def test_the_list_gives_the_cuts_of_each_end_and_the_hangers():
    from timber import parts
    r, top, _ = _covered("rafters", "none", [OP.Opening("skylight", 3.0, 1.8, 0.8, 1.2)])
    timber._mark(r, timber.ROOF_KINDS)
    common = next(p for p in r.pieces if p[0] == "common rafter" and not p[6].get("split"))
    assert parts.cuts(common) == ((40.0, 0.0), (40.0, 0.0))             # a plumb cut at each end
    jack = next(p for p in r.pieces if p[0] == "jack rafter")
    tail, top_end = parts.cuts(jack)
    assert tail == (40.0, 0.0) and top_end[0] == 40.0 and top_end[1] == 52.5      # and a cheek cut at the hip
    hangers = parts.hangers(r.pieces)
    jacks = len(r.of("jack rafter")) + len(r.of("valley jack")) + 2 * len(r.of("cripple jack"))
    skewed = sum(n for (kind, _), n in hangers.items() if kind == "skewed hanger")
    assert skewed >= jacks
    d = r.depth
    assert hangers[("joist hanger", (0.09, round(d, 4)))] == 4                # the double headers, at each end
    assert hangers[("joist hanger", (0.045, round(d, 4)))] == len([p for p in r.pieces if p[6].get("split")])
    rows = parts.framing(r.pieces, None, (2.45, 3.3, 3.6, 4.0, 4.88, 6.0))
    hung = [row for row in rows if row["group"] == "hangers"]
    assert hung and parts.totals(rows)[0] == sum(row["quantity"] for row in rows if row["group"] == "pieces")
    text = parts.as_text(rows, ",")
    assert ("40 · 40/52.5" in text or "40 · 40/52,5" in text) and "Skewed hanger" in text
    assert not parts.hangers(timber.build_floor().pieces)


def test_a_floor_with_a_hole_hangs_its_tail_joists_and_headers():
    from timber import parts
    fl = timber.build_floor(hole=curves([[2, 0.7, 0], [3, 0.7, 0], [3, 3.3, 0], [2, 3.3, 0]], closed=True))
    hangers = parts.hangers(fl.pieces)
    assert sum(n for (kind, (w, _)), n in hangers.items() if w > 0.08) == len(fl.of("header joist"))
    assert any(w < 0.08 for (_, (w, _)) in hangers)


def test_the_roof_node_puts_on_top_lists_and_exports_its_trusses_together(home):
    E.load(E.install(zipped(home / "timber.zip")))
    g = Graph()
    g.node("Timber roof", "frame", length=10.0, width=7.0, structure="trusses")
    assert not any(r["piece"] == "purlin" for r in g.value("frame").parts)
    g.node("Roof covering", "roof", roof=g.nodes["frame"])
    rows = g.value("roof").parts
    assert any(r["piece"] == "purlin" for r in rows)                       # purlins, as it comes
    parts_ = g.value("roof").ifc_parts
    groups = {part[7][0] for part in parts_ if len(part) > 7 and part[7]}
    assert groups and all(name.startswith("truss ") for name in groups)
    assert g.value("roof").ifc_whole == ("roof", "HIP_ROOF")
    g.node("Roof covering", "sheets", roof=g.nodes["frame"], on_top="sheathing", what="on top")
    assert any(r["piece"] == "sheet" for r in g.value("sheets").parts)
    g.node("Roof covering", "bare", roof=g.nodes["frame"], on_top="none", what="on top")
    with pytest.raises(Exception, match="Nothing goes on top"):
        g.value("bare")
    g.node("Roof covering", "wide", roof=g.nodes["frame"], on_top="battens", top_spacing=2.0)
    with pytest.raises(Exception, match="between 0.15 and 1.50"):
        g.value("wide")
    g.node("Timber roof", "shape", structure="shape only", what="slopes")
    g.node("Roof covering", "on the shape", roof=g.nodes["shape"])
    with pytest.raises(Exception, match="shape of a roof alone"):
        g.value("on the shape")
    text = _exported(home, "Timber roof", "every piece", structure="trusses", shape="gabled").read_text()
    assert "IFCROOF(" in text and ".GABLE_ROOF." in text and ".TRUSS." in text


def test_ifcopenshell_reads_the_roof_its_trusses_and_its_purlins(home):
    import json
    import subprocess
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from test_ifc import GROUPS_SCRIPT, checker
    python = checker()
    if not python:
        pytest.skip("IfcOpenShell is not at hand (.venv-ifc: tools/ifc-check-requirements.txt)")
    path = _exported(home, "Roof covering", "every piece",
                     before=dict(structure="trusses", shape="gabled", length=6.0, width=4.0))
    done = subprocess.run([python, "-c", GROUPS_SCRIPT, str(path)], capture_output=True, text=True, timeout=600)
    assert done.returncode == 0, done.stderr[-3000:]
    found = json.loads(done.stdout.strip().splitlines()[-1])
    assert found["issues"] == [], found["issues"][:5]
    assert found["roof"] == [["t", "GABLE_ROOF", "Level 0"]]
    assert all(g[1] == "TRUSS" and g[0].startswith("truss ") for g in found["groups"])
    assert any(p[1].startswith("purlin ") for p in found["parts"])
    what = {tuple(w) for w in found["what"]}
    assert {("top", "CHORD", "CHORD"), ("purlin", "PURLIN", "PURLIN"), ("gusset", "SHEET", "SHEET")} <= what


def test_the_cut_sheets_are_fitted_together_and_counted_as_whole_sheets():
    r, top, started = _covered("trusses", "sheathing")
    area = sum(p[6]["volume"] for p in top) / 0.015
    whole = 1.22 * 2.44
    sheets = len({p[6]["sheet"] for p in top})
    assert sheets == started
    assert area / whole < sheets < 1.25 * area / whole         # what covers the roof, and not a sheet for each cut
    by_sheet = Counter(p[6]["sheet"] for p in top)
    assert max(by_sheet.values()) >= 2                         # offcuts used together


def test_on_a_T_with_a_narrower_stem_the_sheets_meet_at_its_valleys_without_clashing():
    plan = [(0, 0), (11.77, 0), (11.77, 4.81), (7.47, 4.81), (7.47, 8.92), (4.1, 8.92), (4.1, 4.81), (0, 4.81)]
    r, top, _ = _covered("rafters", "sheathing", plan=plan, pitch=20)
    _no_clash(top)
