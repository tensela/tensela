"""The view tells a surface with a single side (a Möbius strip, a Klein bottle), whatever node made it."""
import numpy as np

from tensela import meshes
from tensela import geometry as G
from tensela.data import Data
from tensela.geometry import circle
from tensela.surfaces import surface_nurbs
from tensela.ui.viewer import one_sided


def grid_surface(points):
    return surface_nurbs(Data(points, ("f", "c"), kind=G.POINT), degree_u=1, degree_v=1)


def moebius(turn=0.5):
    u, w = np.meshgrid(np.linspace(0, 2 * np.pi, 49), np.linspace(-1, 1, 7), indexing="ij")
    a = turn * u
    x = (4 + w * np.cos(a)) * np.cos(u)
    y = (4 + w * np.cos(a)) * np.sin(u)
    return grid_surface(np.stack([x, y, w * np.sin(a)], -1))


def test_a_moebius_strip_made_from_points_has_a_single_side():
    assert one_sided(moebius(0.5))
    assert not one_sided(moebius(1.0))                       # a whole turn: two sides


def test_the_usual_surfaces_have_two_sides():
    assert not one_sided(meshes.pipe(circle(radius=4), radius=0.5))      # a closed tube
    x, y = np.meshgrid(np.arange(5.0), np.arange(4.0), indexing="ij")
    assert not one_sided(grid_surface(np.stack([x, y, np.zeros_like(x)], -1)))
    assert one_sided(meshes.pipe(circle(radius=4), section='ribbon', width=2, twists=0.5))
