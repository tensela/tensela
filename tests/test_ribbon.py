"""Pipe: the ribbon section and the twists along the curve (a Möbius strip, a twisted bar, a rope)."""
import numpy as np
import pytest

from tensela import meshes
from tensela.data import ShapeError
from tensela.geometry import circle, line, point


def sections(d):
    n, k = d.kind.grid
    return np.asarray(d.values).reshape(n, k, 3)


def test_without_twists_nothing_changes():
    c = circle(radius=4)
    assert np.allclose(meshes.pipe(c, section='rectangular').values,
                       meshes.pipe(c, section='rectangular', twists=0).values)


def test_a_ribbon_with_half_a_turn_on_a_circle_is_a_moebius_strip():
    s = sections(meshes.pipe(circle(radius=4), section='ribbon', width=2.0, twists=0.5))
    first, last = s[0], s[-1]
    assert np.allclose(last, first[::-1], atol=1e-6)        # it comes back turned: the two edges are one
    assert np.isclose(np.linalg.norm(first[0] - first[-1]), 2.0, rtol=0.01)     # (the mitre widens it a little)
    assert np.ptp(s[..., 2]) > 1.9                            # half way round it stands up


def test_a_twisted_bar_on_a_line_turns_evenly():
    s = sections(meshes.pipe(line(point(0, 0, 0), point(0, 0, 10)), section='rectangular', width=1.0,
                             height=0.2, twists=1.0))
    assert len(s) >= 72                                       # the straight line is divided: 5° a section
    width = s[:, 1] - s[:, 0]                                 # one side of the section, along the bar
    angles = np.unwrap(np.arctan2(width[:, 1], width[:, 0]))
    assert np.isclose(abs(angles[-1] - angles[0]), 2 * np.pi, atol=1e-6)
    assert np.allclose(np.diff(angles), np.diff(angles).mean(), atol=1e-6)


def test_the_ribbon_needs_a_width():
    with pytest.raises(ShapeError):
        meshes.pipe(circle(radius=4), section='ribbon', width=0)


def test_a_round_section_needs_three_sides():
    with pytest.raises(ShapeError):
        meshes.pipe(circle(radius=4), sides=2)
    assert meshes.pipe(circle(radius=4), sides=3, radius=0.2).kind.grid[1] == 4


def test_only_a_band_closed_with_part_of_a_turn_has_a_single_side():
    assert getattr(meshes.pipe(circle(radius=4), section='ribbon', width=2, twists=0.5), "one_sided", False)
    assert not getattr(meshes.pipe(circle(radius=4), section='ribbon', width=2, twists=1), "one_sided", False)
    assert not getattr(meshes.pipe(line(point(0, 0, 0), point(0, 0, 9)), section='ribbon', width=2, twists=0.5),
                       "one_sided", False)


def test_an_extra_digit_in_the_turns_is_told_not_computed():
    with pytest.raises(ShapeError, match=r"5e\+06"):
        meshes.pipe(circle(radius=4), section='ribbon', width=2, twists=5e6)
