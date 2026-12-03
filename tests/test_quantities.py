"""The quantities of each element for the IFC (docs/plan-cantidades-ifc.md, package 1): measured on shapes whose
measures are known, and the same volume and area as the nodes Volume and Area."""

import numpy as np
import pytest

from tensela.data import Data
from tensela.geometry import box, circle, extrude, rotate
from tensela.measures import area, volume
from tensela.quantities import element_quantities


def q(cls, data):
    group, values = element_quantities(cls, data.kind, data.values)
    return group, {name: value for name, _, value in values}


def turned(data, degrees, axis="vertical"):
    return rotate(data, degrees, axis=axis)


def test_a_slab_rotated_in_plan():
    slab = turned(box(6, 4, 0.25), 30)                       # 6 × 4 m, 25 cm thick, turned 30°
    group, v = q("slab", slab)
    assert group == "Qto_SlabBaseQuantities"
    assert v["Width"] == pytest.approx(0.25)
    assert (v["Length"], v["Depth"]) == (pytest.approx(6), pytest.approx(4))
    assert v["Perimeter"] == pytest.approx(20)
    assert v["NetArea"] == pytest.approx(24)
    assert v["NetVolume"] == pytest.approx(6)
    assert v["NetVolume"] == pytest.approx(float(volume(slab).values))   # as the node Volume


def test_a_square_slab_keeps_its_sides():
    _, v = q("slab", turned(box(5, 5, 0.2), 45))
    assert (v["Length"], v["Depth"]) == (pytest.approx(5), pytest.approx(5))


def test_a_slab_with_a_hole_is_net():
    from tensela.meshes import boolean
    slab = boolean(box(10, 10, 0.3), box(2, 3, 1))           # a shaft of 2 × 3 m through it
    _, v = q("slab", slab)
    assert v["NetArea"] == pytest.approx(100 - 6)
    assert v["NetVolume"] == pytest.approx((100 - 6) * 0.3)
    assert v["Perimeter"] == pytest.approx(40)               # the outer border, not the shaft's
    assert v["Width"] == pytest.approx(0.3)


def test_a_round_slab():
    disc = extrude(circle(radius=3), (0, 0, 0.2), caps=True)
    _, v = q("slab", disc)
    exact = float(area(extrude(circle(radius=3), (0, 0, 0.2), caps=True)).values)
    assert v["NetArea"] == pytest.approx(np.pi * 9, rel=0.01)
    assert v["Width"] == pytest.approx(0.2)
    assert v["NetVolume"] == pytest.approx(float(volume(disc).values))
    assert exact == pytest.approx(v["NetArea"] * 2 + v["Perimeter"] * 0.2, rel=1e-6)


def test_a_straight_wall_and_a_curved_one():
    wall = turned(box(5, 0.2, 3), 20)
    group, v = q("wall", wall)
    assert group == "Qto_WallBaseQuantities"
    assert v["Length"] == pytest.approx(5, rel=1e-6) and v["Width"] == pytest.approx(0.2, rel=1e-6)
    assert v["Height"] == pytest.approx(3)
    assert v["NetFootprintArea"] == pytest.approx(1.0)
    assert v["NetSideArea"] == pytest.approx(15)
    assert v["NetVolume"] == pytest.approx(3)
    # A quarter of a ring, radius 10 m, 30 cm thick: its length along the middle line, π/2 × 10.
    from tensela.meshes import boolean
    ring = boolean(extrude(circle(radius=10.15), (0, 0, 3), caps=True), extrude(circle(radius=9.85), (0, 0, 3), caps=True))
    quarter = boolean(ring, box(30, 30, 10, centre=(15, 15, 0)), 'intersection')
    _, v = q("wall", quarter)
    assert v["Width"] == pytest.approx(0.3, rel=0.02)
    assert v["Length"] == pytest.approx(np.pi / 2 * 10, rel=0.02)


def test_a_column_and_an_inclined_beam():
    column = extrude(circle(radius=0.2), (0, 0, 3), caps=True)
    group, v = q("column", column)
    assert group == "Qto_ColumnBaseQuantities"
    assert v["Length"] == pytest.approx(3)
    assert v["CrossSectionArea"] == pytest.approx(np.pi * 0.04, rel=0.01)
    assert v["OuterSurfaceArea"] == pytest.approx(2 * np.pi * 0.2 * 3, rel=0.01)
    beam = turned(turned(box(8, 0.3, 0.5), 15, axis="y"), 40)  # 8 m, 30 × 50 cm, sloping and turned
    group, v = q("beam", beam)
    assert group == "Qto_BeamBaseQuantities"
    assert v["Length"] == pytest.approx(8)
    assert v["CrossSectionArea"] == pytest.approx(0.15)
    assert v["NetVolume"] == pytest.approx(1.2)


def test_a_vertical_panel_is_a_plate():
    panel = turned(box(1.2, 0.02, 2.4), 60)                  # a facade panel, 2 cm thick
    group, v = q("plate", panel)
    assert group == "Qto_PlateBaseQuantities"
    assert v["Width"] == pytest.approx(0.02)
    assert v["NetArea"] == pytest.approx(1.2 * 2.4)
    assert v["Perimeter"] == pytest.approx(2 * (1.2 + 2.4))
    assert v["NetVolume"] == pytest.approx(1.2 * 2.4 * 0.02)


def test_an_open_surface_has_area_but_no_volume():
    from tensela.geometry import rectangle
    sheet = rectangle(4, 3)                                  # a roof without thickness
    group, v = q("roof", sheet)
    assert group == "Qto_RoofBaseQuantities"
    assert v["NetArea"] == pytest.approx(12) and v["ProjectedArea"] == pytest.approx(12)
    _, v = q("proxy", sheet)
    assert "NetVolume" not in v and v["NetSurfaceArea"] == pytest.approx(12)


def test_a_pitched_roof_projects_less_than_it_measures():
    roof = turned(box(10, 6, 0.2), 30, axis="x")             # a slab sloping 30°
    _, v = q("roof", roof)
    assert v["NetArea"] == pytest.approx(60, rel=1e-6)
    assert v["ProjectedArea"] == pytest.approx(60 * np.cos(np.radians(30)), rel=1e-6)


def test_curves_and_unknown_classes_have_none():
    from tensela.geometry import line
    assert element_quantities("member", line((0, 0, 0), (1, 0, 0)).kind, line((0, 0, 0), (1, 0, 0)).values) is None
    assert element_quantities("none", box(1, 1, 1).kind, box(1, 1, 1).values) is None
