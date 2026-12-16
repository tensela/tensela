"""The extension Scaffold (extensions/scaffold): the multidirectional scaffold that fills a volume, its bays fitted to
the lengths that exist. It comes apart from Tensela, as a .zip, like Origami."""
import ast
import sys
import tomllib
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

from tensela import extensions as E
from tensela.data import ShapeError
from tensela.graph import Graph

HERE = Path(__file__).resolve().parent
FOLDER = HERE.parent / "extensions" / "scaffold"
sys.path.insert(0, str(FOLDER))
from scaffold import system  # noqa: E402  (the pure part, without loading the extension)

LOCAL = system.SERIES["0.75–2.50"]


def zipped(target: Path) -> Path:
    with zipfile.ZipFile(target, "w") as z:
        for f in sorted(FOLDER.rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts:
                z.write(f, f"scaffold/{f.relative_to(FOLDER)}")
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
def scaffold(home):
    E.load(E.install(zipped(home / "scaffold.zip")))
    g = Graph()

    def make(**inputs):
        name = f"s{len(g.nodes)}"
        g.node("Scaffold", name, **inputs)
        return g.value(name)
    make.graph = g
    return make


def _members(make, **inputs):
    """(kind, length) of each member, from the axes and the bodies by kind: counted through the node itself."""
    axes = np.asarray(make(what="axes", **inputs).values, float)
    return axes, np.linalg.norm(axes[:, 1] - axes[:, 0], axis=1)


# The pure part: the bays, the levels, the stacks.

@pytest.mark.parametrize("span, bays", [
    (5.0, [2.5, 2.5]), (2.5, [2.5]), (10.0, [2.5] * 4), (3.6, [1.8, 1.8]), (7.3, [1.2, 1.2, 2.5, 1.2, 1.2]),
])
def test_a_span_is_filled_with_bays_that_exist(span, bays):
    got = system.fit(span, LOCAL["horizontals"])
    assert got == bays
    assert all(b in LOCAL["horizontals"] for b in got)


def test_with_two_lengths_the_fewer_ones_are_spread_evenly():
    assert system.spread(4, 2.5, 1, 1.2) == [2.5, 2.5, 1.2, 2.5, 2.5]
    assert system.spread(4, 2.5, 2, 1.2) == [2.5, 1.2, 2.5, 2.5, 1.2, 2.5]


@pytest.mark.parametrize("height, collar, levels", [
    (4.5, 0.5, [0.5, 2.5, 4.5]),
    (4.3, 0.3, [0.3, 2.3, 4.3]),
    (4.0, 0.5, [0.5, 2.0, 4.0]),        # a shorter lift at the bottom: the base cannot reach 2.0
    (6.0, 0.5, [0.5, 2.0, 4.0, 6.0]),
])
def test_the_levels_reach_the_top_with_full_lifts_and_the_base_takes_the_rest(height, collar, levels):
    assert system.levels(height, 2.0) == (collar, levels)


def test_a_vertical_is_stacked_with_the_fewest_pieces_the_longest_below():
    assert system.stack(4.0, LOCAL["verticals"]) == [3.0, 1.0]
    assert system.stack(5.5, LOCAL["verticals"]) == [3.0, 2.5]
    assert system.stack(3.5, system.SERIES["0.73–3.07"]["verticals"]) == [2.5, 1.0]


def test_every_bay_with_a_diagonal_has_it_in_the_table_and_it_is_a_little_shorter_than_between_rosettes():
    for series in system.SERIES.values():
        for bay, diagonal in series["diagonals"].items():
            assert bay in series["horizontals"]
            assert 0.9 * np.hypot(bay, 2.0) < diagonal <= np.hypot(bay, 2.0) + 0.01   # (the tables round)


# The node.

def test_it_fills_the_box_its_bays_fitted_and_centred(scaffold):
    axes, _ = _members(scaffold, length=7.3, width=2.5, height=4.5, diagonals="none")
    ends = axes.reshape(-1, 3)
    assert np.allclose(ends.min(0)[:2], [0.0, 0.0]) and np.allclose(ends.max(0)[:2], [7.3, 2.5])
    xs = np.unique(np.round(ends[:, 0], 6))
    assert np.allclose(np.diff(xs), [1.2, 1.2, 2.5, 1.2, 1.2])
    assert np.isclose(ends[:, 2].max(), 4.5)


def test_the_default_scaffold_is_counted_right(home):
    sys.path.insert(0, str(FOLDER))
    from scaffold import build
    count = Counter((kind, round(length, 2)) for kind, length, _, _ in build().members)
    # 2 × 1 bays of 2.50, levels at 0.5, 2.5 and 4.5: 6 verticals of 3.0 + 1.0, 21 horizontals, a diagonal every
    # other bay on the four faces in each of the two lifts.
    assert count == {("vertical", 3.0): 6, ("vertical", 1.0): 6, ("horizontal", 2.5): 21, ("diagonal", 3.2): 8}


def test_diagonals_only_go_in_bays_that_have_one(scaffold):
    sys.path.insert(0, str(FOLDER))
    from scaffold import build
    s = build(length=6.0, width=1.5, height=4.5, diagonals="every bay")
    bays = {round(abs(m[3][0] - m[2][0]) or abs(m[3][1] - m[2][1]), 2) for m in s.members if m[0] == "diagonal"}
    assert bays and bays <= set(LOCAL["diagonals"])


@pytest.mark.parametrize("what, level", [("pieces", None), ("verticals", None), ("horizontals", None),
                                         ("tubes", "none"),
                                         ("diagonals", None), ("bases", None), ("axes", "member"),
                                         ("rosettes", "rosette")])
def test_each_what_gives_geometry_the_other_nodes_use(scaffold, what, level):
    if level == "none":                                 # a box of lengths that exist: no tubes, and it says so
        with pytest.raises(ShapeError, match="no tubes"):
            scaffold(what=what)
        return
    d = scaffold(what=what)
    if level is None:
        assert d.kind.name == "mesh" and len(d.kind.faces) > 0
    else:
        assert d.levels == (level,)


def test_the_rosettes_are_every_half_metre_on_each_vertical(scaffold):
    r = np.asarray(scaffold(what="rosettes").values, float)
    one = np.sort(r[(np.isclose(r[:, 0], r[0, 0])) & np.isclose(r[:, 1], r[0, 1]), 2])
    assert np.allclose(np.diff(one), 0.5) and np.isclose(one[-1], 4.5)


def test_a_base_from_another_node_is_filled(scaffold):
    g = scaffold.graph
    g.node("Box", "volume", width=6.0, depth=3.0, height=4.5, centre=(0.0, 0.0, 2.25))
    corners = np.asarray(g.value("volume").values, float).reshape(-1, 3)
    g.node("Scaffold", "on", base=g.nodes["volume"], what="axes")
    ends = np.asarray(g.value("on").values, float).reshape(-1, 3)
    assert np.isclose(ends[:, 2].max(), corners[:, 2].max())
    # Centred on the box, within the few centimetres the lengths that exist leave over (3.0 = 1.95 + 1.10 = 3.05).
    assert np.allclose(ends[:, :2].min(0) + ends[:, :2].max(0), corners[:, :2].min(0) + corners[:, :2].max(0))
    assert np.all(np.abs((ends[:, :2].max(0) - ends[:, :2].min(0)) - (corners[:, :2].max(0) - corners[:, :2].min(0)))
                  <= 0.1)


def test_the_other_series_and_lengths_of_ones_own(scaffold):
    _, lengths = _members(scaffold, series="0.73–3.07", length=7.71, width=1.09, height=4.0, diagonals="none")
    assert np.any(np.isclose(lengths, 2.57))
    _, lengths = _members(scaffold, lengths=[1.0, 2.0], length=5.0, diagonals="none")
    assert set(np.round(lengths, 2)) <= {0.5, 1.0, 2.0, 2.5, 3.0}


def test_a_big_scaffold_is_quick(scaffold):
    import time
    t = time.perf_counter()
    d = scaffold(length=30.0, width=20.0, height=12.5, diagonals="every bay")
    assert len(d.kind.faces) > 50_000
    assert time.perf_counter() - t < 3.0


@pytest.mark.parametrize("inputs, said", [
    (dict(level_height=1.7), "multiple of 0.5"),
    (dict(height=0.5), "too low"),
    (dict(length=0.2), "too small"),
    (dict(lengths=[0.0]), "above 0"),
])
def test_what_cannot_be_is_told(scaffold, inputs, said):
    with pytest.raises(ShapeError, match=said):
        scaffold(**inputs)


def test_every_text_has_its_spanish():
    source = (FOLDER / "scaffold" / "__init__.py").read_text(encoding="utf-8")
    spanish = tomllib.loads((FOLDER / "extension.toml").read_text(encoding="utf-8"))["translations"]["es"]
    texts = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call):
            name = getattr(node.func, "id", getattr(node.func, "attr", ""))
            if name == "tr" and node.args and isinstance(node.args[0], ast.Constant):
                texts.add(node.args[0].value)
            if name == "Input":
                texts.add(node.args[0].value.replace("_", " "))
                for k in node.keywords:
                    if k.arg == "help":
                        texts.add(ast.literal_eval(k.value))
            if name == "node":
                texts.add(ast.literal_eval(node.args[0]))
                texts.add(ast.literal_eval(node.args[5]))
    import scaffold as module
    texts |= set(module.SERIES) | set(module.DIAGONALS) | set(module.WHAT) | set(module.PLATFORMS) \
        | set(module.RAILINGS) | set(module.BRACKETS)
    from tensela.translations.es import TEXTS as core   # the texts Tensela already translates
    missing = sorted(t for t in texts if t not in spanish and t not in core)
    assert not missing, "\n".join(missing)


# Package 2: along a plan, in front of a wall, on the ground.

def _build(**inputs):
    from scaffold import build
    return build(**inputs)


def _value(scaffold, node, **inputs):
    g = scaffold.graph
    g.node(node, f"n{len(g.nodes)}", **inputs)
    return g.value(f"n{len(g.nodes) - 1}")


def test_along_an_open_plan_the_first_row_keeps_the_separation(scaffold):
    arc = _value(scaffold, "Arc", start=(0.0, 0.0, 0.0), middle=(6.0, 3.0, 0.0), end=(12.0, 0.0, 0.0))
    s = _build(base=arc, width=1.1, height=4.5, separation=0.3)
    curve = np.asarray(arc.values, float)[:, :2]
    from scaffold import layout
    line, _ = layout.dense(curve, False)
    feet = np.array([f[:2] for f in s.feet])
    nearest = np.min(np.linalg.norm(feet[:, None, :] - line[None, :, :], axis=2), axis=1)
    first = nearest[nearest < 0.8]
    assert np.mean(np.isclose(first, 0.3, atol=0.01)) > 0.8            # the first row, at the separation (the last
                                                                       # bay may go on a little past the arc's end)
    assert np.any(np.isclose(nearest, 0.3 + 1.1, atol=0.02))           # the outer one, a width further
    inner = [m for m in s.members if m[0] in ("horizontal", "tube")]
    assert any(m[0] == "horizontal" for m in inner)


def test_round_a_building_every_corner_is_square_and_every_piece_exists(scaffold):
    # Sides of 7.5 and 5.0 m at the separation: 3 and 2 bays of 2.50.
    building = _value(scaffold, "Rectangle", width=7.1, height=4.6)
    s = _build(base=building, width=1.1, height=4.5, separation=0.2)
    kinds = Counter(m[0] for m in s.members)
    assert kinds["tube"] == 0
    feet = np.array([f[:2] for f in s.feet])
    # A corner module at each of the 4 corners: a column out on the diagonal, 1.1 m from both sides.
    assert np.isclose(feet[:, 0].min(), -0.2 - 1.1) and np.isclose(feet[:, 1].max(), 4.6 + 0.2 + 1.1)
    assert len(feet) == 10 * 2 + 4 * 2          # 10 stations of 2 rows; each corner, a square of 4 (2 more)


def test_round_a_tower_the_inner_ring_closes_with_lengths_that_exist(scaffold):
    tower = _value(scaffold, "Circle", radius=3.0)
    s = _build(base=tower, width=0.75, height=4.5)
    across = [m for m in s.members if m[0] == "horizontal" and np.isclose(m[1], 0.75)]
    assert across
    from scaffold import system
    inner = {round(m[1], 2) for m in s.members if m[0] == "horizontal"}
    assert inner <= set(system.SERIES["0.75–2.50"]["horizontals"])


def test_in_front_of_a_wall_on_the_side_it_faces_as_high_as_it(scaffold):
    foot = _value(scaffold, "Line", **{"from": (0.0, 0.0, 0.0), "to": (10.0, 0.0, 0.0)})
    g = scaffold.graph
    g.node("Extrude", "wall", curve=g.nodes[list(g.nodes)[-1]], vector=(0.0, 0.0, 6.5))
    wall = g.value("wall")
    s = _build(base=wall, width=1.1, separation=0.25)
    feet = np.array([f[:2] for f in s.feet])
    faces = np.cross([1.0, 0.0, 0.0], [0.0, 0.0, 1.0])                 # the side the extruded wall faces: -y
    assert np.all(np.sign(feet[:, 1]) == np.sign(faces[1]))
    assert np.isclose(np.abs(feet[:, 1]).min(), 0.25)
    assert np.isclose(max(m[3][2] for m in s.members if m[0] == "vertical"), 6.5)


def test_on_a_slope_each_base_reaches_its_ground_and_every_horizontal_meets_rosettes(scaffold):
    g = scaffold.graph
    g.node("Line", "slope", **{"from": (-7.0, -3.0, 0.0), "to": (7.0, -3.0, 2.5)})
    g.node("Extrude", "terrain", curve=g.nodes["slope"], vector=(0.0, 6.0, 0.0))
    g.node("Box", "volume", width=10.0, depth=2.5, height=6.0, centre=(0.0, 0.0, 3.0))
    s = _build(base=g.value("volume"), ground=g.value("terrain"))
    for x, y, ground, start in s.feet:
        assert np.isclose(ground, (x + 7.0) / 14.0 * 2.5, atol=1e-6)       # the terrain under it
        assert 0.30 - 1e-6 <= start - ground < 0.80                        # what a base can reach
    starts = {(round(f[0], 6), round(f[1], 6)): f[3] for f in s.feet}
    for kind, _, a, b in s.members:
        if kind == "horizontal":
            for x, y, z in (a, b):
                assert np.isclose(((z - starts[(round(x, 6), round(y, 6))]) / 0.5) % 1, 0, atol=1e-6) or \
                    np.isclose(((z - starts[(round(x, 6), round(y, 6))]) / 0.5) % 1, 1, atol=1e-6)
    assert len({round(f[3], 3) for f in s.feet}) > 1                       # the low ones start lower


def test_the_ground_must_be_a_surface(scaffold):
    with pytest.raises(ShapeError, match="surface or a mesh"):
        scaffold(ground=_value(scaffold, "Point"))


def test_a_big_round_plan_is_quick(scaffold):
    import time
    tower = _value(scaffold, "Circle", radius=40.0)
    t = time.perf_counter()
    scaffold(base=scaffold.graph.nodes[list(scaffold.graph.nodes)[-1]], width=1.1, height=12.5)
    assert time.perf_counter() - t < 5.0


def test_a_curve_drawn_the_other_way_gives_the_same_scaffold_on_its_other_side(scaffold):
    """A plan is a polyline (an Arc, 65 points): its offset must not jump back at the vertices on its inner side."""
    g = scaffold.graph
    g.node("Arc", "arc", start=(0.0, 0.0, 0.0), middle=(6.0, 3.0, 0.0), end=(12.0, 0.0, 0.0))
    g.node("Flip curve", "flip", curve=g.nodes["arc"])
    one = _build(base=g.value("arc"), width=1.1, height=6.0, separation=0.5)
    other = _build(base=g.value("flip"), width=1.1, height=6.0, separation=0.5)
    assert 0.5 * len(one.feet) <= len(other.feet) <= 2 * len(one.feet)
    y_one = np.array([f[1] for f in one.feet])
    y_other = np.array([f[1] for f in other.feet])
    assert y_other.min() < y_one.min()                                    # outside the arc, below it


# Package 3: platforms, railings, brackets.

def _slabs(s, kind):
    return Counter(m[1] for m in s.slabs if m[0] == kind)


def test_platforms_on_the_top_level_fill_every_bay_with_the_ones_that_fit_across():
    s = _build(length=7.3, width=1.2, height=6.0, platforms="top")
    # 7.30 = 1.20 · 1.20 · 2.50 · 1.20 · 1.20; across 1.20: 3 platforms of 0.30 in each bay.
    assert _slabs(s, "platform") == {1.2: 12, 2.5: 3}
    assert all(abs(m[2][2] - (6.0 + TUBE_AND_DECK)) < 1e-6 for m in s.slabs if m[0] == "platform")
    # Railings on every free edge: the two long sides and the two ends; their toe boards too.
    assert _slabs(s, "toe board") == {1.2: 10, 2.5: 2}
    rail = [m for m in s.members if m[0] == "horizontal" and m[2][2] in (6.5, 7.0)]
    assert len(rail) == 2 * (10 + 2)
    # Over the top platform the verticals go up 1 m more, for the railing.
    assert np.isclose(max(m[3][2] for m in s.members if m[0] == "vertical"), 7.0)


TUBE_AND_DECK = 0.0483 / 2 + 0.04 / 2


def test_with_platforms_only_the_bays_that_have_one_are_used():
    # 5.5 m would be 5 × 1.10 without platforms; 1.10 has no platform in this series.
    plain = _build(length=5.5, width=1.2, height=4.5, diagonals="none")
    decked = _build(length=5.5, width=1.2, height=4.5, diagonals="none", platforms="top")
    assert {m[1] for m in plain.members if m[0] == "horizontal" and m[2][1] == m[3][1]} == {1.1}
    assert 1.1 not in {m[1] for m in decked.members if m[0] == "horizontal" and m[2][1] == m[3][1]}


def test_where_the_series_has_them_platforms_hang_on_u_horizontals_and_the_width_is_theirs():
    s = _build(length=5.14, width=1.2, height=4.5, series="0.73–3.07", platforms="top")
    u = [m for m in s.members if m[0] == "u horizontal"]
    assert u and {m[1] for m in u} <= {0.73, 1.09}
    assert all(np.isclose(m[2][2], 4.5) for m in u)                    # only where the platforms are
    feet = np.array([f[:2] for f in s.feet])
    assert np.isclose(np.ptp(feet[:, 1]), 1.09)                        # the width, a U horizontal that exists


def test_every_level_leaves_out_the_foot_and_every_other_skips_one():
    every = _build(length=2.5, width=1.2, height=8.5, diagonals="none", platforms="every level")
    other = _build(length=2.5, width=1.2, height=8.5, diagonals="none", platforms="every other level")
    heights = lambda s: sorted({round(m[2][2] - TUBE_AND_DECK, 3) for m in s.slabs if m[0] == "platform"})
    assert heights(every) == [2.5, 4.5, 6.5, 8.5]                       # not the one at 0.5, the foot
    assert heights(other) == [4.5, 8.5]


def test_against_a_wall_close_by_there_is_no_railing_on_its_side(scaffold):
    g = scaffold.graph
    g.node("Line", "foot", **{"from": (0.0, 0.0, 0.0), "to": (5.0, 0.0, 0.0)})
    g.node("Extrude", "wall", curve=g.nodes["foot"], vector=(0.0, 0.0, 4.5))
    near = _build(base=g.value("wall"), width=1.2, separation=0.2, platforms="top")
    far = _build(base=g.value("wall"), width=1.2, separation=0.5, platforms="top")
    side = lambda s, y: [m for m in s.slabs if m[0] == "toe board" and np.isclose(abs(m[2][1]), y, atol=0.1)]
    assert not side(near, 0.2) and side(far, 0.5)


def test_brackets_inside_need_room_and_carry_their_platform(scaffold):
    g = scaffold.graph
    g.node("Line", "foot", **{"from": (0.0, 0.0, 0.0), "to": (5.0, 0.0, 0.0)})
    g.node("Extrude", "wall", curve=g.nodes["foot"], vector=(0.0, 0.0, 4.5))
    with pytest.raises(ShapeError, match="separation must be more than 0.44"):
        _build(base=g.value("wall"), width=1.2, separation=0.2, platforms="top", brackets="inner side")
    s = _build(base=g.value("wall"), width=1.2, separation=0.5, platforms="top", brackets="inner side")
    brackets = [m for m in s.members if m[0] == "bracket"]
    assert brackets and {m[1] for m in brackets} == {0.39}
    assert all(np.isclose(abs(m[3][1]), 0.5 - 0.39) for m in brackets)  # towards the wall, 11 cm from it
    on_brackets = [m for m in s.slabs if m[0] == "platform" and abs(m[2][1]) < 0.5]
    assert on_brackets


def test_brackets_outside_take_the_railing_out_to_their_ends():
    s = _build(length=5.0, width=1.2, height=4.5, platforms="top", brackets="outer side")
    brackets = [m for m in s.members if m[0] == "bracket"]
    assert {m[1] for m in brackets} == {0.73} and len(brackets) == 3
    y_out = max(f[1] for f in s.feet) + 0.73
    posts = [m for m in s.members if m[0] == "vertical" and np.isclose(m[2][1], y_out)]
    assert len(posts) == 3
    boards = [m for m in s.slabs if m[0] == "toe board"]
    assert not any(np.isclose(m[2][1], y_out - 0.73, atol=0.1) for m in boards)   # not on the scaffold's edge
    assert any(np.isclose(m[2][1], y_out, atol=0.1) for m in boards)
    # Across both ends of the brackets too: from the column to the post, at 0.5 and 1.0 m.
    ends = [m for m in s.members if m[0] in ("horizontal", "tube") and m[2][2] > 4.6
            and np.isclose(m[2][0], m[3][0]) and not np.isclose(m[2][1], m[3][1])
            and max(m[2][1], m[3][1]) > y_out - 0.01]
    assert len(ends) == 2 * 2


def test_round_a_building_platforms_go_round_its_corners_too(scaffold):
    building = _value(scaffold, "Rectangle", width=7.1, height=4.6)
    s = _build(base=building, width=1.2, height=4.5, separation=0.2, platforms="top")
    from scaffold import layout
    cells = sum(1 for m in s.slabs if m[0] == "platform") / 3
    assert cells == int(cells) and cells > 4 * 2                          # every cell, corners included


def test_contour_platforms_and_brackets_as_what(scaffold):
    contour = scaffold(platforms="top", what="contour")
    points = np.asarray(contour.values, float)
    assert np.isclose(points[:, 2].min(), 0.0) and np.isclose(points[:, 2].max(), 5.5)   # 4.5 and its railing
    assert scaffold(platforms="top", what="platforms").values.size
    with pytest.raises(ShapeError, match="no platforms"):
        scaffold(what="platforms")
    with pytest.raises(ShapeError, match="no platforms"):
        scaffold(platforms="top", what="brackets")


def test_at_the_open_end_of_a_plan_the_last_bay_is_a_length_that_exists_too(scaffold):
    """8 m in front of a wall, with platforms: 1.20 · 1.20 · 1.95 · 1.20 · 1.20 · 1.20 = 7.95, not a tube of 1.25 to
    reach the end (the bay would have no platform)."""
    g = scaffold.graph
    g.node("Line", "foot", **{"from": (0.0, 0.0, 0.0), "to": (8.0, 0.0, 0.0)})
    g.node("Extrude", "wall", curve=g.nodes["foot"], vector=(0.0, 0.0, 6.0))
    s = _build(base=g.value("wall"), width=0.75, separation=0.5, platforms="every level")
    assert not [m for m in s.members if m[0] == "tube"]
    cells = sum(1 for m in s.slabs if m[0] == "platform") / 2 / 3
    assert cells == 6


def test_every_face_of_the_contour_looks_out_of_the_scaffold(scaffold):
    for inputs in ({}, {"base": _value(scaffold, "Rectangle", width=7.1, height=4.6), "width": 1.2}):
        s = _build(**inputs)
        from scaffold import _contour
        points, faces = _contour(s)
        middle = np.array([f[:2] for f in s.feet]).mean(axis=0)
        for k in range(0, len(faces), 2):
            a, b, c = points[faces[k]]
            normal = np.cross(b - a, c - a)[:2]
            centre = (a[:2] + b[:2]) / 2
            if not inputs:                               # a box: every face away from its middle
                assert normal @ (centre - middle) > 0


def test_the_list_of_pieces_counts_every_piece_of_the_scaffold(scaffold):
    from scaffold import parts, scaffold as node
    d = node(None, None, 5.0, 2.5, 4.5, 0.2, 2.0, "0.73–3.07", None, "every other bay", "top", "on free edges",
             "outer side", "pieces")
    s = _build(series="0.73–3.07", platforms="top", brackets="outer side")
    rows = d.parts
    count = {}
    for kind, _length, n, _each in rows:
        count[kind] = count.get(kind, 0) + n
    assert count["vertical"] == len(s.of("vertical"))
    assert count["horizontal"] + count["u horizontal"] == len(s.of("horizontal", "u horizontal"))
    assert count["platform"] == sum(1 for m in s.slabs if m[0] == "platform")
    assert count["adjustable base"] == count["collar"] == len(s.feet)
    pieces, kg, missing = parts.totals(rows)
    assert pieces == sum(count.values()) and kg > 0 and not missing      # this series has every weight
    for kind, length, n, each in rows:                                   # the weight of each, from the table
        if kind == "vertical":
            assert each == system.SERIES["0.73–3.07"]["weight"]["vertical"][length]


def test_the_list_of_pieces_says_what_has_no_weight_instead_of_making_it_up(scaffold):
    from scaffold import parts, scaffold as node
    d = node(None, None, 5.0, 2.5, 4.5, 0.2, 2.0, "0.75–2.50", None, "every other bay", "top", "on free edges",
             "none", "pieces")
    rows = d.parts
    assert any(each is None for kind, _l, _n, each in rows if kind == "platform")
    pieces, kg, missing = parts.totals(rows)
    assert missing
    text = parts.as_text(rows, ";")
    assert text.splitlines()[0].count(";") == 4 and "*" in text


def test_the_list_of_pieces_goes_with_the_data_to_the_window(scaffold):
    import pickle
    from scaffold import scaffold as node
    for what in ("pieces", "axes", "rosettes", "contour"):
        d = node(None, None, 5.0, 2.5, 4.5, 0.2, 2.0, "0.75–2.50", None, "every other bay", "top", "on free edges",
                 "none", what)
        assert pickle.loads(pickle.dumps(d)).parts == d.parts


def test_to_ifc_each_piece_is_its_own_element_with_its_class_and_weight(scaffold, tmp_path):
    import json
    import subprocess
    from tensela.connectors.ifc import export_ifc, proposed
    from test_ifc import ASSEMBLY_SCRIPT, checker
    d = _value(scaffold, "Scaffold", platforms="top", brackets="outer side", series="0.73–3.07")
    assert proposed("Scaffold", d) == "assembly"
    assert len(d.ifc_parts) == sum(r[2] for r in d.parts if r[0] != "coupler")  # every piece of its list
    classes = {cls for cls, *_ in d.ifc_parts}
    # Of steel, all but the toe boards, which the catalogues do not say of what they are.
    assert {(p[4][0][2], p[6]) for p in d.ifc_parts if p[4][0][2] in ("vertical", "platform", "toe board")} == {
        ("vertical", "steel"), ("platform", "steel"), ("toe board", None)}
    assert classes == {"member", "plate", "proxy"}
    path = export_ifc(tmp_path / "s.ifc", [("scaffold 1", d, {})], classes={"scaffold 1": "assembly"},
                      kinds={"scaffold 1": "Scaffold"})
    python = checker()
    if not python:
        pytest.skip("IfcOpenShell is not at hand")
    done = subprocess.run([python, "-c", ASSEMBLY_SCRIPT, str(path)], capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stderr[-3000:]
    found = json.loads(done.stdout.strip().splitlines()[-1])
    assert found["issues"] == [] and found["groups"] == [["scaffold 1", "Scaffold", "Level 0"]]
    assert Counter(c for c, _ in found["pieces"]) == {"IfcMember": 230, "IfcPlate": 63, "IfcBuildingElementProxy": 48}
    assert all(v > 0 for _, v in found["volumes"])                           # every piece looks out
    # The verticals of 4 m are numbered, «vertical 4.00 #1», «#2»…: the first of them.
    assert found["psets"]["vertical 4.00 #1"]["Weight"] == system.SERIES["0.73–3.07"]["weight"]["vertical"][4.0]


def test_the_example_is_a_pavilion_with_its_canvas_and_its_pieces(scaffold):
    from tensela.project_file import open_
    project = open_(FOLDER / "scaffold" / "example.tela")
    g = project.graph
    for name in project.export:
        g.value(name)
    assert {c.key for c in project.controls} == {"length.value", "width.value", "height.value"}
    small = sum(r[2] for r in g.value("pavilion").parts)
    g.change("length", "value", 12.0)
    pavilion = g.value("pavilion")
    assert sum(r[2] for r in pavilion.parts) > small                           # longer, more pieces
    front = np.asarray(g.value("canvas front").values, float).reshape(-1, 3)
    assert front[:, 0].max() == pytest.approx(12.0)                            # the canvas follows it
    assert front[:, 2].max() == pytest.approx(4.5)                             # up to the platform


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
next(a for a in every(w._menu_extensions) if a.text() == "Scaffold: open an example").trigger(); settle()
assert "pavilion" in w.project.graph.nodes and not w.last_errors, w.last_errors
next(a for a in every(w._menu_extensions) if a.text() == "Panel: Scaffold: pieces").trigger(); settle()
panel = w.show_extension_panel("Scaffold: pieces", "scaffold")
panel.refresh()
assert panel.title.text().startswith("pavilion: ") and panel.tree.topLevelItemCount() > 5, panel.title.text()
from tensela.connectors.ifc import classes_of, export_ifc, kinds_of
classes = classes_of(w.project)
assert classes["pavilion"] == "assembly", classes
text = export_ifc(sys.argv[2], w.project.visible_objects(), "pavilion", classes, kinds_of(w.project)).read_text()
assert "IFCELEMENTASSEMBLY(" in text and text.count("IFCMEMBER(") > 50
from tensela.ui import help as H
assert H.node_url(w.project.graph.nodes["pavilion"].kind).toString() == "https://tensela.com/manual/extensions/scaffold/"
print("ok")
"""


def test_in_the_window_its_example_its_list_and_its_ifc(home):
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
    result = subprocess.run([sys.executable, str(script), str(zipped(home / "scaffold.zip")), str(home / "p.ifc")],
                            env=env, capture_output=True, text=True, timeout=180)
    assert "ok" in result.stdout, result.stdout[-2000:] + result.stderr[-4000:]
