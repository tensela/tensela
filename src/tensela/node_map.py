"""How the node finder shows the nodes when nothing is written yet: by section, and the long sections in parts.

A section is a category of the catalogue. Only the long ones are split here; a node of an extension goes under the
name of its extension, at the end of its section.
"""
from __future__ import annotations

from .nodes import CATALOG, ESSENTIALS, NodeType

#: {category: [(heading, nodes)]}, in the order they are shown.
PARTS: dict[str, list[tuple[str, tuple[str, ...]]]] = {
    'Values': [
        ('Give a value', ('Number', 'Yes or no', 'Point', 'Random')),
        ('Lists', ('Series', 'Repeat', 'Merge', 'Merge lists')),
        ('Calculate', ('Formula', 'Calculator', 'Function', 'Code')),
        ('See the result', ('Info',)),
    ],
    'Curves': [
        ('Draw', ('Line', 'Line by direction', 'Arc', 'Circle', 'Rounded rectangle', 'Curve through points',
                  'Transition curve', 'NURBS Curve', 'Drawn curve', 'Catenary', 'Arrow', 'Text')),
        ('From other shapes', ('Join nearest', 'Contour')),
        ('Change', ('Offset curve', 'Cut curve', 'Part of curve', 'Flip curve')),
        ('Take points and directions', ('Points on curve', 'Tangent')),
    ],
    'Surfaces': [
        ('From curves', ('Extrude', 'Loft', 'Cap', 'Revolve', 'Sweep', 'Edge surface', 'Network surface')),
        ('From points', ('Surface from points', 'NURBS Surface')),
        ('Cover a surface', ('Hypar', 'Weave', 'Diagrid', 'Space frame', 'Chebyshev net', 'Surface morph')),
        ('Bodies and members', ('Boolean', 'Pipe', 'Pipes', 'Ribs')),
        ('Change', ('Sub surface', 'Split surface', 'Flip surface', 'Unroll')),
        ('Points and lines on it', ('Surface points', 'Curve on surface', 'Isocurves', 'Geodesic', 'Intersection',
                                    'Closest point on surface', 'Surface curvature')),
    ],
    'Divide': [
        ('Divide into parts', ('Grid', 'Divide', 'Voronoi', 'Voronoi 3D')),
        ('Take its parts', ('Centre', 'Faces', 'Edges', 'Vertices')),
        ('Order the levels', ('Pick', 'Split', 'Join levels', 'Reorder')),
    ],
    'Measure': [
        ('Measure', ('Distance', 'Length', 'Area', 'Volume', 'Centroid', 'Coordinate', 'Normal', 'Measure vector',
                     'Closest point', 'Summarise')),
        ('Vary from place to place', ('Attractor', 'Remap', 'Graph', 'Image sampler')),
        ('Compare and choose', ('Compare', 'Combine conditions', 'Inside', 'Choose', 'Filter')),
    ],
    'Meshes': [
        ('Create', ('Mesh', 'Mesh surface', 'Triangulate', 'Delaunay')),
        ('Change', ('Edit mesh', 'Smooth mesh', 'Join meshes', 'Flip faces')),
        ('Take its parts', ('Mesh faces', 'Mesh edges')),
    ],
    'Transform': [
        ('Move and turn', ('Move', 'Rotate', 'Orient', 'Place', 'Project')),
        ('Change the shape', ('Scale', 'Scale by axis', 'Twist', 'Morph', 'Thicken', 'Frame')),
        ('Directions', ('Vector',)),
        ('Dress', ('Image on faces',)),
    ],
    'Fabrication': [
        ('Cut into pieces', ('Sections', 'Slots', 'Plates', 'Planarize', 'Fold net')),
        ('Finish the pieces', ('Bevel', 'Marks on pieces')),
        ('Prepare the files', ('Lay flat', 'Numbers and sheets', 'Print check')),
    ],
}

#: The first section: the nodes of almost every project.
MOST_USED = 'Most used'

Part = tuple[str, list[NodeType]]


def categories() -> list[str]:
    """The categories of the catalogue, in its order (those that only an extension uses, at the end)."""
    own = dict.fromkeys(t.category for t in CATALOG.values() if not t.extension)
    return [*own, *dict.fromkeys(t.category for t in CATALOG.values() if t.category not in own)]


def most_used() -> list[Part]:
    """The usual nodes, by category."""
    kinds = [CATALOG[n] for n in ESSENTIALS]
    return [(c, [t for t in kinds if t.category == c]) for c in dict.fromkeys(t.category for t in kinds)]


def parts(category: str) -> list[Part]:
    """The nodes of a category, in parts: [(heading, nodes)]. A short one is a single part without a heading."""
    from .extensions import LOADED
    of_it = [t for t in CATALOG.values() if t.category == category]
    own = {t.name: t for t in of_it if not t.extension}
    out: list[Part] = []
    for heading, names in PARTS.get(category, ()):
        out.append((heading, [own.pop(n) for n in names if n in own]))
    if own:                                         # a short section, or a node nobody has put in a part yet
        out.append(("", list(own.values())))
    for ext in dict.fromkeys(t.extension for t in of_it if t.extension):
        name = LOADED[ext][1].extension.said("name") if ext in LOADED else ext
        out.append((name, [t for t in of_it if t.extension == ext]))
    return out
