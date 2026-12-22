"""The minimal surfaces that repeat in the three directions (triply periodic): the gyroid, Schwarz P and D, Neovius.

Each one is the level surface of a field of sines and cosines, one period every cell. The field is sampled on a grid of
points and closed with marching cubes (VTK's flying edges, as the core's Pipes do), a little beyond the volume; then the
box or the closed body cuts it with an exact boolean, so the cut ends come out as sharp as a saw would leave them.
"""
from __future__ import annotations

import math

import numpy as np

TYPES = ("gyroid", "Schwarz P", "Schwarz D", "Neovius")
WHAT = ("sheet", "skin", "one side")

#: How far the level can move each field before the surface breaks into pieces (level 1 is this much).
_REACH = {"gyroid": 1.35, "Schwarz P": 0.95, "Schwarz D": 1.3, "Neovius": 2.5}

#: How much closer the points of the grid go in the patterns that bend tighter, to draw them as clean as the others.
_TIGHTER = {"Schwarz D": 1.5, "Neovius": 1.5}

#: The most points of the grid, about 100 a side: beyond, the field and the skin get slow and heavy.
MAX_POINTS = 8_000_000


def field(kind, x, y, z, slope=False):
    """The field of each type at the points (x, y, z), already turned into angles (2π each cell). With `slope`, also
    how it grows along each axis: (field, (n, 3))."""
    sx, sy, sz, cx, cy, cz = np.sin(x), np.sin(y), np.sin(z), np.cos(x), np.cos(y), np.cos(z)
    if kind == "gyroid":
        f = sx * cy + sy * cz + sz * cx
        g = (cx * cy - sz * sx, cy * cz - sx * sy, cz * cx - sy * sz)
    elif kind == "Schwarz P":
        f = cx + cy + cz
        g = (-sx, -sy, -sz)
    elif kind == "Schwarz D":
        f = sx * (sy * sz + cy * cz) + cx * (sy * cz + cy * sz)
        g = (cx * (sy * sz + cy * cz) - sx * (sy * cz + cy * sz),
             sx * (cy * sz - sy * cz) + cx * (cy * cz - sy * sz),
             sx * (sy * cz - cy * sz) + cx * (cy * cz - sy * sz))
    elif kind == "Neovius":
        f = 3 * (cx + cy + cz) + 4 * cx * cy * cz
        g = (-sx * (3 + 4 * cy * cz), -sy * (3 + 4 * cx * cz), -sz * (3 + 4 * cx * cy))
    else:
        raise ValueError(kind)
    return (f, np.stack(g, axis=-1)) if slope else f


def _distance(kind, x, y, z, level, scale, towards=False):
    """The field moved by its level and divided by how fast it grows: about the distance to the surface, in metres.
    With `towards`, also the direction in which it grows, one unit long."""
    f, g = field(kind, x, y, z, slope=True)
    size = np.sqrt((g * g).sum(axis=-1))
    d = (f - level * _REACH[kind]) / np.maximum(size, 0.25) / scale
    return (d, g / np.maximum(size, 1e-9)[:, None]) if towards else d


def _polydata(vertices, triangles):
    from vtkmodules.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
    from vtkmodules.vtkCommonCore import vtkPoints
    from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkPolyData
    poly = vtkPolyData()
    points = vtkPoints()
    points.SetData(numpy_to_vtk(np.ascontiguousarray(vertices, dtype=float), deep=True))
    poly.SetPoints(points)
    cells = vtkCellArray()
    offsets = np.arange(0, 3 * len(triangles) + 1, 3, dtype=np.int64)
    cells.SetData(numpy_to_vtkIdTypeArray(offsets, deep=True),
                  numpy_to_vtkIdTypeArray(np.ascontiguousarray(triangles, dtype=np.int64).ravel(), deep=True))
    poly.SetPolys(cells)
    return poly


def _region(body):
    """VTK's signed distance to the closed body: negative inside."""
    from vtkmodules.vtkFiltersCore import vtkImplicitPolyDataDistance
    distance = vtkImplicitPolyDataDistance()
    distance.SetInput(_polydata(*body))
    return distance


def _sampled(function, origin, step, tally, coarse=3):
    """An implicit function of VTK sampled on the grid, x the fastest. The distance to a body is slow to ask point by
    point: it is asked every `coarse` steps and filled in between, straight from one to the next (it changes evenly,
    so nothing is lost)."""
    from vtkmodules.util.numpy_support import vtk_to_numpy
    from vtkmodules.vtkImagingHybrid import vtkSampleFunction
    tally = np.asarray(tally, dtype=int)
    few = (tally - 1 + coarse - 1) // coarse + 1                 # the coarse nodes, every `coarse` fine ones
    top = origin + step * coarse * (few - 1)
    sample = vtkSampleFunction()
    sample.SetImplicitFunction(function)
    sample.SetModelBounds(origin[0], top[0], origin[1], top[1], origin[2], top[2])
    sample.SetSampleDimensions(*(int(t) for t in few))
    sample.ComputeNormalsOff()
    sample.SetOutputScalarTypeToDouble()
    sample.Update()
    block = vtk_to_numpy(sample.GetOutput().GetPointData().GetScalars()).astype(float)
    block = block.reshape(few[2], few[1], few[0])                # z, y, x
    for axis, n in ((0, tally[2]), (1, tally[1]), (2, tally[0])):
        at = np.arange(n) / coarse
        i = np.minimum(at.astype(int), block.shape[axis] - 2)
        w = (at - i).reshape([-1 if k == axis else 1 for k in range(3)])
        block = np.take(block, i, axis=axis) * (1 - w) + np.take(block, i + 1, axis=axis) * w
    return block.ravel()


def grid_step(kind, what, cell, thickness, detail):
    """How far apart the points of the grid go: `detail` along each cell (more if it bends tight), and closer for a very thin sheet, so that its
    two skins, each made of flat triangles, never touch."""
    step = cell / detail / _TIGHTER.get(kind, 1.0)
    return min(step, math.sqrt(thickness * cell / math.pi)) if what == "sheet" else step


def lattice(kind, what, cell, thickness, level, detail, low, high, body=None):
    """The skin of the lattice inside a box (low, high) or a closed body (vertices, triangles) within that box.

    Returns (points (n, 3), triangles (k, 3)), the triangles anticlockwise seen from outside. `what`: "sheet", a closed
    sheet of `thickness`; "skin", the surface alone, open where it is cut; "one side", one of its two sides filled.
    """
    step = grid_step(kind, what, cell, thickness, detail)
    low, high = np.asarray(low, float), np.asarray(high, float)
    k = 2 * math.pi / cell
    if body is not None and _is_box(body[0], low, high):
        body = None                                              # a box standing straight: the same as its bounds
    if what == "skin" and body is None:
        # The grid right on the box: marching cubes stops at its faces, a clean cut with nothing to clip.
        tally = np.maximum(np.ceil((high - low) / step).astype(int), 1) + 1
        spacing = (high - low) / (tally - 1)
        grid = _grid(low, spacing, tally)
        return _skin(_distance(kind, *(grid.T * k), level, k), None, low, spacing, tally)
    margin = 1.5 if what == "skin" else 2                        # in steps, all around the volume
    origin = low - margin * step - 0.0137 * step                 # off the cells: the field is often 0 right on them
    tally = np.ceil((high + margin * step - origin) / step).astype(int) + 1
    spacing = np.full(3, step)
    d = _distance(kind, *(_grid(origin, spacing, tally).T * k), level, k)
    if what == "skin":
        return _skin(d, _sampled(_region(body), origin, step, tally), origin, spacing, tally)
    from manifold3d import Manifold
    volume = Manifold.cube(tuple(high - low)).translate(tuple(low)) if body is None else _solid(*body)

    def side(offset):
        """What is on the low side of the surface moved by `offset`, as a body that goes on past the volume."""
        values = (d - offset).reshape(tally[::-1])
        for axis in range(3):                                    # closed on the outer layer, well outside the volume
            for end in (0, -1):
                layer = np.moveaxis(values, axis, 0)[end]
                np.maximum(layer, step / 2, out=layer)
        points, triangles = _skin(values.ravel(), None, origin, spacing, tally)
        if not len(triangles):
            return Manifold()
        near = ((points > low - 2 * step) & (points < high + 2 * step)).all(axis=1)
        even, off = _onto(kind, offset, level, k, step, _smoothed(points, triangles)[near])
        points[near] = np.where((off > 0.02 * step)[:, None], points[near], even)    # a cusp (Neovius) stays as cut
        return _solid(points, triangles)

    if what == "sheet":              # between its two skins, each one smooth: sharper than one skin all around it
        solid = (side(thickness / 2) ^ volume) - side(-thickness / 2)
    else:
        solid = side(0.0) ^ volume
    mesh = _without_crumbs(solid).to_mesh64()
    return np.array(mesh.vert_properties)[:, :3], np.array(mesh.tri_verts).astype(np.int64)


def _onto(kind, offset, level, k, step, points):
    """The points moved onto the surface itself, along its slope (marching cubes and the smoothing leave them near),
    and how far from it each one still is."""
    for _ in range(3):
        d, way = _distance(kind, *(points.T * k), level, k, towards=True)
        points = points - np.clip(d - offset, -0.3 * step, 0.3 * step)[:, None] * way
    return points, np.abs(_distance(kind, *(points.T * k), level, k) - offset)


def _solid(vertices, triangles):
    from manifold3d import Manifold, Mesh64
    return Manifold(Mesh64(vert_properties=np.ascontiguousarray(vertices, dtype=np.float64),
                           tri_verts=np.ascontiguousarray(triangles, dtype=np.uint64)))


#: A piece this much smaller than the largest one is a crumb: a corner of the volume that a wall of the lattice only
#: just touches. It would float loose, so it is left out.
CRUMB = 1e-3


def _without_crumbs(solid):
    pieces = solid.decompose()
    if len(pieces) < 2:
        return solid
    from manifold3d import Manifold
    sizes = np.array([piece.volume() for piece in pieces])
    return Manifold.compose([piece for piece, size in zip(pieces, sizes) if size > CRUMB * sizes.max()])


def _smoothed(points, triangles):
    """Marching cubes leaves slivers and the faces of its grid in the shading: each point goes a little towards its
    neighbours, which evens the triangles out. It also shrinks the shape a little: `_onto` puts it back in place."""
    from vtkmodules.util.numpy_support import vtk_to_numpy
    from vtkmodules.vtkFiltersCore import vtkSmoothPolyDataFilter
    smooth = vtkSmoothPolyDataFilter()
    smooth.SetInputData(_polydata(points, triangles))
    smooth.SetNumberOfIterations(3)
    smooth.SetRelaxationFactor(0.5)
    smooth.SetConvergence(0.0)
    smooth.FeatureEdgeSmoothingOff()
    smooth.BoundarySmoothingOff()
    smooth.Update()
    return vtk_to_numpy(smooth.GetOutput().GetPoints().GetData()).astype(float)


def _is_box(vertices, low, high):
    """Whether a body is a box standing straight: its corners, and only them, on the corners of its bounds."""
    tol = 1e-9 * max(float((high - low).max()), 1e-12)
    corners = np.array([[x, y, z] for x in (low[0], high[0]) for y in (low[1], high[1]) for z in (low[2], high[2])])
    each = np.abs(vertices[:, None, :] - corners[None]).max(axis=2).min(axis=1)
    return len(vertices) >= 8 and bool((each < tol).all()) and len(np.unique(np.round(vertices / tol), axis=0)) == 8


def _grid(origin, spacing, tally):
    """The points of the grid, x the fastest (as VTK wants them): z, y, x from outside in."""
    xs, ys, zs = (origin[i] + spacing[i] * np.arange(tally[i]) for i in range(3))
    return np.stack(np.meshgrid(xs, ys, zs, indexing="ij"), axis=-1).transpose(2, 1, 0, 3).reshape(-1, 3)


def _skin(values, cut, origin, spacing, tally):
    from vtkmodules.util.numpy_support import numpy_to_vtk, vtk_to_numpy
    from vtkmodules.vtkCommonDataModel import vtkImageData
    from vtkmodules.vtkFiltersCore import vtkFlyingEdges3D
    image = vtkImageData()
    image.SetDimensions(*(int(t) for t in tally))
    image.SetSpacing(*(float(c) for c in spacing))
    image.SetOrigin(*origin)
    image.GetPointData().SetScalars(numpy_to_vtk(np.ascontiguousarray(values), deep=True))
    skin = vtkFlyingEdges3D()
    skin.SetInputData(image)
    skin.SetValue(0, 0.0)
    skin.ComputeNormalsOff()
    skin.Update()
    mesh = skin.GetOutput()
    if mesh.GetNumberOfPoints() == 0:
        return np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64)
    if cut is not None:
        from vtkmodules.vtkFiltersCore import vtkCleanPolyData, vtkClipPolyData, vtkTriangleFilter
        from vtkmodules.vtkFiltersCore import vtkProbeFilter
        region = vtkImageData()                                  # the distance to the body, on the same grid
        region.SetDimensions(*(int(t) for t in tally))
        region.SetSpacing(*(float(c) for c in spacing))
        region.SetOrigin(*origin)
        region.GetPointData().SetScalars(numpy_to_vtk(np.ascontiguousarray(cut), deep=True))
        probe = vtkProbeFilter()                                 # read at each point of the skin
        probe.SetInputData(mesh)
        probe.SetSourceData(region)
        probe.Update()
        clip = vtkClipPolyData()
        clip.SetInputConnection(probe.GetOutputPort())
        clip.SetValue(0.0)
        clip.InsideOutOn()                                       # keep where the region is negative: inside
        clean = vtkCleanPolyData()                               # the clip leaves its new points apart: join them
        clean.SetInputConnection(clip.GetOutputPort())
        clean.SetTolerance(1e-9)
        clean.ConvertPolysToLinesOff()                           # a sliver stays a triangle: no crack where it was
        triangles = vtkTriangleFilter()
        triangles.SetInputConnection(clean.GetOutputPort())
        triangles.Update()
        mesh = triangles.GetOutput()
        if mesh.GetNumberOfPoints() == 0:
            return np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64)
    points = vtk_to_numpy(mesh.GetPoints().GetData()).astype(float)
    triangles = vtk_to_numpy(mesh.GetPolys().GetConnectivityArray()).reshape(-1, 3)
    triangles = triangles[(triangles[:, 0] != triangles[:, 1]) & (triangles[:, 1] != triangles[:, 2]) &
                          (triangles[:, 2] != triangles[:, 0])]
    return points, triangles[:, ::-1].copy()                     # outside, anticlockwise: the field grows outwards
