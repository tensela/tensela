"""Export to IFC (ISO 16739), the open standard of the programs of building models: Revit, ArchiCAD, FreeCAD, Bonsai,
Allplan… (docs/plan-ifc.md).

Tensela writes the file itself, in IFC4 (the part of it the Reference View uses to hand geometry to another program),
as it writes DXF and OBJ: no library travels with it. The tests open each file with IfcOpenShell and validate it.

What goes in:

- the spatial structure every program expects: the project, the site, the building and its storeys;
- each visible node as building elements, one for each element of its list (the 24 floors of a tower are 24
  elements), named after the node and its place in the levels (`slabs floor 7`); its faces as a polygonal face set
  (`IfcPolygonalFaceSet`: each face as it is, without triangulating), in metres, Z up as in Tensela;
- of the class each node says (slab, wall, roof, column, beam, member, plate, covering, railing or generic): chosen in
  its panel and kept with the project (`view[node]["ifc"]`), or the one Tensela proposes by the kind of node and the
  shape of its elements (`proposed`);
- a node that gives its pieces (`Data.ifc_parts`: a list of `(class, name, points, polygons, properties[, tag[,
  material[, group[, what]]]])`, as the Scaffold and Timber extensions do), each piece its own element of its own class (a
  vertical, a member; a platform, a plate), with its properties (its length, its weight), all of them together as an
  assembly (`IfcElementAssembly`) named after the node, or as the element its node says it is (`Data.ifc_whole`:
  `("roof", "HIP_ROOF")`, an `IfcRoof`); the pieces of one group (`("truss 3", "TRUSS")`) together inside it, an
  assembly of their own; the pieces of one name of one type, numbered, and of their material; what each piece is
  (`"RAFTER"`, `"STUD"`…), where IFC lists it for its class (`PREDEFINED`);
- curves as annotations (`IfcAnnotation`, a 3D polyline): axes, outlines, the lines of a drawing;
- the storeys of the building from the level «floor» of the lists, the colour of each node, the properties «Tensela»
  of each element (its node and place) and the place of the site from the project's Sun.

The file is text (STEP, ISO 10303-21): one entity per line, `#12=IFCCARTESIANPOINT((0.,0.,0.));`.
"""

from __future__ import annotations

import math
import time
import uuid
from pathlib import Path

import numpy as np

from ..data import Data, ShapeError
from ..geometry import real_faces
from ..language import tr
from ..quantities import element_quantities

#: The characters of IFC's compressed GUIDs (22 of them for the 128 bits of a UUID).
_GUID_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_$"


def guid(value: uuid.UUID | None = None) -> str:
    """A GlobalId of IFC: a UUID in 22 characters (the first carries 2 bits, the rest 6 each)."""
    number = (value or uuid.uuid4()).int
    chars = []
    for _ in range(22):
        chars.append(_GUID_CHARS[number % 64])
        number //= 64
    return "".join(reversed(chars))


class _Ref(str):
    """A reference to an entity of the file (#12)."""


class _Enum(str):
    """A value of an enumeration (.ELEMENT.)."""


DERIVED = _Enum("*")          # an attribute IFC derives itself
UNSET = None                  # an optional attribute left empty ($)


def _text(value: str) -> str:
    """A string of STEP: between quotes, the quote doubled, a backslash doubled, and what is not plain ASCII as
    \\X2\\…\\X0\\ (its UTF-16 code units in hexadecimal)."""
    out = []
    for char in value:
        code = ord(char)
        if char == "'":
            out.append("''")
        elif char == "\\":
            out.append("\\\\")
        elif 32 <= code < 127:
            out.append(char)
        else:
            units = char.encode("utf-16-be", "surrogatepass")     # (a lone surrogate from a JSON: as it is)
            out.append("\\X2\\" + units.hex().upper() + "\\X0\\")
    return "'" + "".join(out) + "'"


def _real(x: float) -> str:
    """A real of STEP: always with its point (1. , 0.25), without «-0.»."""
    x = round(float(x), 9) + 0.0
    if not math.isfinite(x):                          # «nan.» or «inf.» would break the file: the callers skip them
        raise ValueError(f"not a finite number: {x}")
    text = repr(x)
    if "e" in text or "E" in text:
        mantissa, exponent = text.lower().split("e")
        if "." not in mantissa:
            mantissa += "."
        return f"{mantissa}E{int(exponent)}"
    return text if "." in text else text + "."


def _value(value) -> str:
    if value is None:
        return "$"
    if isinstance(value, _Ref):
        return value
    if isinstance(value, _Enum):
        return value if value == "*" else f".{value}."
    if isinstance(value, bool):
        return ".T." if value else ".F."
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    if isinstance(value, (float, np.floating)):
        return _real(value)
    if isinstance(value, str):
        return _text(value)
    if isinstance(value, (list, tuple)):
        return "(" + ",".join(_value(v) for v in value) + ")"
    raise TypeError(f"no STEP form for {value!r}")


class _File:
    """The entities of the file, numbered as they are added."""

    def __init__(self):
        self.lines: list[str] = []

    def add(self, entity: str, *attributes) -> _Ref:
        number = len(self.lines) + 1
        self.lines.append(f"#{number}={entity}({','.join(_value(a) for a in attributes)});")
        return _Ref(f"#{number}")


#: The classes of IFC a node may be, in the order of the panel: (the entity, its name for a person).
CLASSES = {
    "slab": ("IFCSLAB", "a slab"),
    "wall": ("IFCWALL", "a wall"),
    "roof": ("IFCROOF", "a roof"),
    "column": ("IFCCOLUMN", "a column"),
    "beam": ("IFCBEAM", "a beam"),
    "member": ("IFCMEMBER", "a member (fins, mullions, ribs)"),
    "plate": ("IFCPLATE", "a plate (panels)"),
    "covering": ("IFCCOVERING", "a covering"),
    "railing": ("IFCRAILING", "a railing"),
    "assembly": ("IFCELEMENTASSEMBLY", "its pieces, each its own element"),
    "proxy": ("IFCBUILDINGELEMENTPROXY", "generic"),
    "none": ("", "left out"),
}
#: The kinds of node whose class does not depend on the shape of their elements.
BY_KIND = {
    "Frame": "plate", "Thicken": "plate", "Ribs": "member", "Sections": "member", "Bevel": "member",
    "Hypar": "roof", "Equilibrium": "roof", "Shadow": "none",
}


#: The kinds of assembly IFC lists, for a group of pieces (`IfcElementAssemblyTypeEnum`); any other, user defined.
ASSEMBLIES = ("ACCESSORY_ASSEMBLY", "ARCH", "BEAM_GRID", "BRACED_FRAME", "GIRDER", "REINFORCEMENT_UNIT",
              "RIGID_FRAME", "SLAB_FIELD", "TRUSS")
#: What a piece can say it is, as IFC lists it for its class (`IfcMemberTypeEnum`, `IfcPlateTypeEnum`,
#: `IfcBeamTypeEnum`): a stud, a rafter, a purlin… Any other is left «not defined».
PREDEFINED = {"IFCMEMBER": ("BRACE", "CHORD", "COLLAR", "MEMBER", "MULLION", "PLATE", "POST", "PURLIN", "RAFTER",
                            "STRINGER", "STRUT", "STUD"),
              "IFCPLATE": ("CURTAIN_PANEL", "SHEET"),
              "IFCBEAM": ("BEAM", "JOIST", "HOLLOWCORE", "LINTEL", "SPANDREL", "T_BEAM")}
#: The kinds of roof IFC lists (`IfcRoofTypeEnum`), for a node whose pieces make a roof.
ROOFS = ("FLAT_ROOF", "SHED_ROOF", "GABLE_ROOF", "HIP_ROOF", "HIPPED_GABLE_ROOF", "GAMBREL_ROOF", "MANSARD_ROOF",
         "BARREL_ROOF", "RAINBOW_ROOF", "BUTTERFLY_ROOF", "PAVILION_ROOF", "DOME_ROOF", "FREEFORM")

#: The category IFC suggests for each material a piece can say it is of.
MATERIAL_CATEGORY = {"wood": "wood", "wood-based panel": "wood", "CLT": "wood", "steel": "steel",
                     "aluminium": "aluminium", "concrete": "concrete", "glass": "glass", "plastic": "plastic"}


def proposed(kind: str | None, data: Data) -> str:
    """The class Tensela proposes for a node: by its kind (a Frame, Thicken's panels: plates; Ribs, Sections: members;
    a hyperbolic paraboloid, a hanging vault: a roof; a shadow is left out); a node that gives its pieces
    (`Data.ifc_parts`, a Scaffold of its extension), each piece its own element, together; or else by the shape of its
    elements, all of them: thin and lying, slabs; thin and standing, walls; slender and standing, columns; slender and lying, beams.
    Surfaces without thickness, and what it cannot tell, generic."""
    if kind in BY_KIND:
        return BY_KIND[kind]
    if getattr(data, "ifc_parts", None):
        return "assembly"
    if data.kind is None or data.kind.faces is None or data.kind.curve:
        return "proxy"
    values = np.asarray(data.values, dtype=float)
    positions = [tuple(int(p) for p in pos) for pos in np.argwhere(data.mask)] if data.levels else [()]
    sizes = []
    for pos in positions:
        points = values[pos].reshape(-1, 3)
        points = points[np.isfinite(points).all(axis=1)]
        if len(points):
            sizes.append(points.max(axis=0) - points.min(axis=0))
    if not sizes or all(min(size) < 1e-6 for size in sizes):
        return "proxy"                            # surfaces without thickness (a sheet, a plan): no element of a building
    guesses = set()
    for dx, dy, dz in sizes:
        low, high = sorted((dx, dy))
        if dz <= 0.5 * low and dz < 1.0:
            guesses.add("slab")
        elif low <= 0.35 * high and low < 0.6 and dz >= 2.0:
            guesses.add("wall")
        elif high <= 0.8 and dz >= 2.0 * high:
            guesses.add("column")
        elif dz <= 0.8 and high > 3.0 * max(low, dz):
            guesses.add("beam")
        else:
            guesses.add("proxy")
    return guesses.pop() if len(guesses) == 1 else "proxy"


def classes_of(project, objects: list | None = None) -> dict[str, str]:
    """The class of each visible node of a project: the one chosen in its panel, or the proposed one. `objects`: the
    visible ones already computed (the window's), or else they are computed."""
    found = {}
    for name, data, style in (objects if objects is not None else project.visible_objects()):
        chosen = project.view.get(name, {}).get("ifc")
        node = project.graph.nodes.get(name)
        found[name] = chosen if chosen in CLASSES else proposed(getattr(getattr(node, "kind", None), "name", None),
                                                                 data)
    return found


def _label(data: Data, pos: tuple[int, ...]) -> str:
    """The place of an element in the levels, as the user sees it: «floor 7», «row 6 column 4»."""
    return " ".join(f"{level} {p + data.starts.get(level, 0)}" for level, p in zip(data.levels, pos))


def _polygonal_faces(kind, values: np.ndarray) -> list[list[int]]:
    """The faces of one element, numbered from 1 as IFC wants, without repeated corners nor faces that collapse."""
    faces = []
    for face in real_faces(kind, values):
        clean = []
        for index in face:
            index = int(index)
            if not clean or index != clean[-1]:
                clean.append(index)
        if len(clean) > 1 and clean[0] == clean[-1]:
            clean.pop()
        if len(set(clean)) >= 3:
            faces.append([i + 1 for i in clean])
    return faces


#: The names of a level that are the storeys of a building: each element of it goes in its storey.
STOREY_LEVELS = {"floor", "floors", "storey", "storeys", "story", "level", "levels", "piso", "pisos", "nivel",
                 "niveles", "planta", "plantas"}
#: The colour of a node that has none of its own (the grey of the 3D view).
DEFAULT_COLOUR = "#8a96a3"


def _typed(kind: str, value) -> _Ref:
    """A value of a SELECT, written with its type: IFCLABEL('slabs')."""
    return _Ref(f"{kind}({_value(value)})")


def _angle(degrees: float) -> list[int]:
    """An angle as IFC's compound measure: degrees, minutes, seconds and millionths of a second, all with its sign."""
    sign = -1 if degrees < 0 else 1
    micro = round(abs(degrees) * 3600 * 1_000_000)
    d, rest = divmod(micro, 3600 * 1_000_000)
    m, rest = divmod(rest, 60 * 1_000_000)
    sec, millionths = divmod(rest, 1_000_000)
    return [sign * int(d), sign * int(m), sign * int(sec), sign * int(millionths)]


def _rgb(colour: str) -> tuple[float, float, float]:
    text = (colour or DEFAULT_COLOUR).lstrip("#")
    if len(text) != 6:
        text = DEFAULT_COLOUR.lstrip("#")
    return tuple(int(text[i:i + 2], 16) / 255 for i in (0, 2, 4))


def location_of(project) -> tuple[float, float] | None:
    """(latitude, longitude) of the project's place, if it has a Sun whose place is written (not connected)."""
    from ..sun import place
    for node in project.graph.nodes.values():
        if node.kind.name != "Sun":
            continue
        values = [node.inputs.get(k) for k in ("location", "latitude", "longitude", "time_zone")]
        if any(hasattr(v, "kind") and hasattr(v, "graph") for v in values):     # connected to another node
            continue
        try:
            lat, lon, _ = place(*values)
        except (ShapeError, TypeError, ValueError, KeyError):
            continue
        return float(lat), float(lon)
    return None


def kinds_of(project, objects: list | None = None) -> dict[str, str]:
    """The kind of node of each visible geometry (Extrude, Frame…), for its properties."""
    return {name: project.graph.nodes[name].kind.name
            for name, _, _ in (objects if objects is not None else project.visible_objects())
            if name in project.graph.nodes}


def export_project(filepath, project, objects: list | None = None, name: str = "Tensela project") -> Path:
    """A project to IFC as it is seen: its visible nodes, each of its class (the nodes left out, out), with the
    properties of their kind and the place of its Sun."""
    objects = objects if objects is not None else project.visible_objects()
    classes = classes_of(project, objects)
    kept = [o for o in objects if classes.get(o[0]) != "none" or (o[1].kind is not None and o[1].kind.curve)]
    return export_ifc(filepath, kept, name, classes, kinds_of(project, objects), location_of(project))


def _storey_level(data: Data) -> int | None:
    for i, level in enumerate(data.levels or ()):
        if str(level).strip().lower() in STOREY_LEVELS:
            return i
    return None


def _welded(values: np.ndarray, faces: list[list[int]]) -> tuple[np.ndarray, list[list[int]]]:
    """The corners at the same place made one (some shapes repeat them face by face), numbered from 0."""
    scale = float(np.nanmax(np.abs(values))) if np.isfinite(values).any() else 1.0
    step = max(scale, 1.0) * 1e-9
    seen: dict[tuple, int] = {}
    points: list[np.ndarray] = []
    mapping = {}
    for face in faces:
        for i in face:
            if i not in mapping:
                key = tuple(np.round(values[i - 1] / step).astype(np.int64))
                if key not in seen:
                    seen[key] = len(points)
                    points.append(values[i - 1])
                mapping[i] = seen[key]
    welded = []
    for face in faces:
        clean = []
        for i in face:
            j = mapping[i]
            if not clean or j != clean[-1]:
                clean.append(j)
        if len(clean) > 1 and clean[0] == clean[-1]:
            clean.pop()
        if len(set(clean)) >= 3:
            welded.append(clean)
    return np.array(points, dtype=float).reshape(-1, 3), welded


def _plane(points: np.ndarray, face: list[int]) -> tuple[np.ndarray, float] | None:
    """The plane of a face (Newell's normal, of length 1, and its distance from the origin), or None if it has no
    area."""
    corners = points[face]
    following = np.roll(corners, -1, axis=0)
    normal = np.array([np.sum((corners[:, 1] - following[:, 1]) * (corners[:, 2] + following[:, 2])),
                       np.sum((corners[:, 2] - following[:, 2]) * (corners[:, 0] + following[:, 0])),
                       np.sum((corners[:, 0] - following[:, 0]) * (corners[:, 1] + following[:, 1]))])
    length = float(np.linalg.norm(normal))
    if length < 1e-12:
        return None
    normal /= length
    return normal, float(normal @ corners.mean(axis=0))


def _loops(edges: set[tuple[int, int]]) -> list[list[int]] | None:
    """The closed loops that some edges make, or None if a corner has other than two of them (a region that touches
    itself at a point: then its faces stay as they were)."""
    neighbours: dict[int, list[int]] = {}
    for a, b in edges:
        neighbours.setdefault(a, []).append(b)
        neighbours.setdefault(b, []).append(a)
    if any(len(n) != 2 for n in neighbours.values()):
        return None
    loops, left = [], set(neighbours)
    while left:
        start = left.pop()
        loop, before, here = [start], None, start
        while True:
            nxt = neighbours[here][0] if neighbours[here][0] != before else neighbours[here][1]
            if nxt == start:
                break
            loop.append(nxt)
            left.discard(nxt)
            before, here = here, nxt
        loops.append(loop)
    return loops


def _without_straight_corners(points: np.ndarray, loop: list[int]) -> list[int]:
    """A loop without the corners that sit on a straight line between their neighbours (the same shape, fewer
    points)."""
    kept = list(loop)
    changed = True
    while changed and len(kept) > 3:
        changed = False
        for k in range(len(kept)):
            a, b, c = points[kept[k - 1]], points[kept[k]], points[kept[(k + 1) % len(kept)]]
            ab, bc = b - a, c - b
            if np.linalg.norm(np.cross(ab, bc)) <= 1e-9 * max(np.linalg.norm(ab) * np.linalg.norm(bc), 1e-30) \
                    and ab @ bc > 0:
                del kept[k]
                changed = True
                break
    return kept


def _merged_faces(values: np.ndarray, faces: list[list[int]]) -> tuple[np.ndarray, list[tuple[list[int], list]]]:
    """The faces of an element with those that lie on the same plane and touch made one polygon (the cap of a slab,
    a straight side): each as (its outline, its holes), numbered from 0 over the points returned. The facets of a curved
    surface stay as they are: each one is on a plane of its own."""
    points, welded = _welded(values, faces)
    planes = [_plane(points, face) for face in welded]
    size = float(np.ptp(points, axis=0).max()) if len(points) else 1.0
    by_edge: dict[tuple[int, int], list[int]] = {}
    for k, face in enumerate(welded):
        for a, b in zip(face, face[1:] + face[:1]):
            by_edge.setdefault((min(a, b), max(a, b)), []).append(k)

    def same(k: int, m: int) -> bool:
        p, q = planes[k], planes[m]
        return p is not None and q is not None and abs(p[0] @ q[0]) > 1 - 1e-9 and \
            abs(p[1] - (q[1] if p[0] @ q[0] > 0 else -q[1])) <= 1e-7 * max(size, 1.0)

    group = list(range(len(welded)))                    # union-find of the faces on one plane that touch

    def root(k: int) -> int:
        while group[k] != k:
            group[k] = group[group[k]]
            k = group[k]
        return k
    for shared in by_edge.values():
        if len(shared) == 2 and same(*shared):
            group[root(shared[0])] = root(shared[1])
    regions: dict[int, list[int]] = {}
    for k in range(len(welded)):
        regions.setdefault(root(k), []).append(k)

    result = []
    for members in regions.values():
        if len(members) == 1:
            result.append((welded[members[0]], []))
            continue
        count: dict[tuple[int, int], int] = {}
        for k in members:
            face = welded[k]
            for a, b in zip(face, face[1:] + face[:1]):
                key = (min(a, b), max(a, b))
                count[key] = count.get(key, 0) + 1
        loops = _loops({e for e, c in count.items() if c == 1})
        reference = next((planes[k] for k in members if planes[k] is not None), None)
        if not loops or reference is None:
            result.extend((welded[k], []) for k in members)
            continue
        normal = reference[0]
        if planes[members[0]] is not None and planes[members[0]][0] @ normal < 0:
            normal = -normal

        def signed_area(loop: list[int]) -> float:
            corners = points[loop]
            return 0.5 * float(np.cross(corners, np.roll(corners, -1, axis=0)).sum(axis=0) @ normal)
        loops = [_without_straight_corners(points, loop) for loop in loops]
        loops.sort(key=lambda loop: -abs(signed_area(loop)))
        outer = loops[0] if signed_area(loops[0]) > 0 else loops[0][::-1]
        holes = [loop if signed_area(loop) < 0 else loop[::-1] for loop in loops[1:]]
        result.append((outer, holes))
    return points, result


def export_ifc(filepath, objects: list[tuple[str, Data, dict]], project_name: str = "Tensela project",
               classes: dict[str, str] | None = None, kinds: dict[str, str] | None = None,
               location: tuple[float, float] | None = None) -> Path:
    """Writes the geometries in an IFC4 file.

    `objects`: (name, data, style) as `Project.visible_objects()` gives them. Each element of a geometry with faces is
    a building element of the class `classes` gives its node (`classes_of`; without it, generic); «none» leaves the
    node out. Each element of a curve is an annotation. Points and what is not geometry are left out.

    - The storeys: the elements of a list with a level «floor» (or «piso», «level», «nivel»…) go each in the storey of
      their floor, at the height of its lowest point; the rest, in «Level 0». Their geometry is written relative to
      their storey, as IFC expects.
    - The colour of each node in the 3D view (`style["color"]`, its opacity as transparency).
    - The properties «Tensela» of each element (Node, NodeKind, Place, MadeWith: names without spaces, as IFC writes
      its own and as FreeCAD takes them).
    - The faces of an element that lie on one plane and touch, one polygon (`_merged_faces`); the slabs of a storey,
      floor slabs (FLOOR).
    - `location`: (latitude, longitude) of the site (`location_of`: the project's Sun)."""
    from .. import __version__
    classes, kinds = classes or {}, kinds or {}

    items = []                                   # (name, data, style, label, values, storey key)
    for name, data, style in objects:
        if data.kind is None or not (data.kind.faces is not None or data.kind.curve):
            continue
        if not data.kind.curve and classes.get(name, "proxy") == "none":
            continue
        if not data.kind.curve and classes.get(name) == "assembly" and getattr(data, "ifc_parts", None):
            items.append((name, data, style or {}, name, None, None))      # its pieces, written as they come
            continue
        positions = [tuple(int(p) for p in pos) for pos in np.argwhere(data.mask)] if data.levels else [()]
        floor = _storey_level(data)
        for pos in positions:
            values = np.asarray(data.values[pos], dtype=float)
            key = None
            if floor is not None:
                level = data.levels[floor]
                key = f"{level} {pos[floor] + data.starts.get(level, 0)}"
            items.append((name, data, style or {}, f"{name} {_label(data, pos)}".strip(), values, key))
    if not items:
        raise ShapeError(tr("There is nothing to export to IFC: no geometry with faces nor curves is visible."))

    f = _File()
    origin = f.add("IFCCARTESIANPOINT", [0.0, 0.0, 0.0])
    up = f.add("IFCDIRECTION", [0.0, 0.0, 1.0])
    east = f.add("IFCDIRECTION", [1.0, 0.0, 0.0])
    world = f.add("IFCAXIS2PLACEMENT3D", origin, up, east)
    north = f.add("IFCDIRECTION", [0.0, 1.0])
    context = f.add("IFCGEOMETRICREPRESENTATIONCONTEXT", UNSET, "Model", 3, 1.0e-5, world, north)
    body = f.add("IFCGEOMETRICREPRESENTATIONSUBCONTEXT", "Body", "Model", DERIVED, DERIVED, DERIVED, DERIVED, context,
                 UNSET, _Enum("MODEL_VIEW"), UNSET)
    annotation = f.add("IFCGEOMETRICREPRESENTATIONSUBCONTEXT", "Annotation", "Model", DERIVED, DERIVED, DERIVED,
                       DERIVED, context, UNSET, _Enum("MODEL_VIEW"), UNSET)
    units = [f.add("IFCSIUNIT", DERIVED, _Enum("LENGTHUNIT"), UNSET, _Enum("METRE")),
             f.add("IFCSIUNIT", DERIVED, _Enum("AREAUNIT"), UNSET, _Enum("SQUARE_METRE")),
             f.add("IFCSIUNIT", DERIVED, _Enum("VOLUMEUNIT"), UNSET, _Enum("CUBIC_METRE")),
             f.add("IFCSIUNIT", DERIVED, _Enum("PLANEANGLEUNIT"), UNSET, _Enum("RADIAN")),
             f.add("IFCSIUNIT", DERIVED, _Enum("MASSUNIT"), _Enum("KILO"), _Enum("GRAM"))]
    unit_assignment = f.add("IFCUNITASSIGNMENT", units)
    project = f.add("IFCPROJECT", guid(), UNSET, project_name, UNSET, UNSET, UNSET, UNSET, [context],
                    unit_assignment)

    latitude = _angle(location[0]) if location else UNSET
    longitude = _angle(location[1]) if location else UNSET
    site_place = f.add("IFCLOCALPLACEMENT", UNSET, world)
    site = f.add("IFCSITE", guid(), UNSET, "Site", UNSET, UNSET, site_place, UNSET, UNSET, _Enum("ELEMENT"),
                 latitude, longitude, UNSET, UNSET, UNSET)
    building_place = f.add("IFCLOCALPLACEMENT", site_place, world)
    building = f.add("IFCBUILDING", guid(), UNSET, "Building", UNSET, UNSET, building_place, UNSET,
                     project_name, _Enum("ELEMENT"), UNSET, UNSET, UNSET)
    f.add("IFCRELAGGREGATES", guid(), UNSET, UNSET, UNSET, project, [site])
    f.add("IFCRELAGGREGATES", guid(), UNSET, UNSET, UNSET, site, [building])

    # The storeys: each floor at the height of the lowest point of its elements, in order of height.
    heights: dict[str, float] = {}
    for *_, values, key in items:
        if values is None:
            continue
        finite = values[np.isfinite(values).all(axis=1)] if values.ndim == 2 else values
        if key is not None and len(finite):
            heights[key] = min(heights.get(key, np.inf), float(finite[:, 2].min()))
    if any(key is None for *_, key in items):
        heights.setdefault("Level 0", 0.0)
    storeys = {}                                  # key → (entity, its placement, its elevation)
    for key in sorted(heights, key=lambda k: (heights[k], k)):
        elevation = round(heights[key], 6) + 0.0
        point = f.add("IFCCARTESIANPOINT", [0.0, 0.0, elevation])
        place = f.add("IFCLOCALPLACEMENT", building_place, f.add("IFCAXIS2PLACEMENT3D", point, up, east))
        storeys[key] = (f.add("IFCBUILDINGSTOREY", guid(), UNSET, key, UNSET, UNSET, place, UNSET, key,
                              _Enum("ELEMENT"), elevation), place, elevation)
    f.add("IFCRELAGGREGATES", guid(), UNSET, UNSET, UNSET, building, [s[0] for s in storeys.values()])

    surface_styles, curve_styles, shared = {}, {}, {}

    def surface_style(name: str, style: dict) -> _Ref:
        if name not in surface_styles:
            colour = f.add("IFCCOLOURRGB", UNSET, *_rgb(style.get("color")))
            transparency = round(1.0 - float(style.get("opacity", 1.0)), 4) + 0.0
            shading = f.add("IFCSURFACESTYLESHADING", colour, transparency)
            surface_styles[name] = f.add("IFCSURFACESTYLE", name, _Enum("BOTH"), [shading])
        return surface_styles[name]

    def curve_style(name: str, style: dict) -> _Ref:
        if name not in curve_styles:
            colour = f.add("IFCCOLOURRGB", UNSET, *_rgb(style.get("color")))
            curve_styles[name] = f.add("IFCCURVESTYLE", name, UNSET, UNSET, colour, UNSET)
        return curve_styles[name]

    def properties(element: _Ref, name: str, label: str, extra=()) -> None:
        if name not in shared:
            shared[name] = [
                f.add("IFCPROPERTYSINGLEVALUE", "Node", UNSET, _typed("IFCLABEL", name), UNSET),
                f.add("IFCPROPERTYSINGLEVALUE", "NodeKind", UNSET, _typed("IFCLABEL", kinds.get(name, "")), UNSET),
                f.add("IFCPROPERTYSINGLEVALUE", "MadeWith", UNSET, _typed("IFCLABEL", "Tensela " + __version__),
                      UNSET)]
        place = label[len(name):].strip()
        values = list(shared[name])
        if place:
            values.append(f.add("IFCPROPERTYSINGLEVALUE", "Place", UNSET, _typed("IFCLABEL", place), UNSET))
        for key, measure, value in extra:                # what a piece says of itself: its length, its weight
            values.append(f.add("IFCPROPERTYSINGLEVALUE", key, UNSET, _typed(measure, value), UNSET))
        pset = f.add("IFCPROPERTYSET", guid(), UNSET, "Tensela", UNSET, values)
        f.add("IFCRELDEFINESBYPROPERTIES", guid(), UNSET, UNSET, UNSET, [element], pset)

    measure_entity = {"LENGTH": "IFCQUANTITYLENGTH", "AREA": "IFCQUANTITYAREA", "VOLUME": "IFCQUANTITYVOLUME"}

    def quantities(element: _Ref, cls: str, kind, points) -> None:
        """Its group of quantities (Qto_SlabBaseQuantities…), measured on its geometry (quantities.py)."""
        found = element_quantities(cls, kind, points)
        if found is None:
            return
        group, values = found
        items = [f.add(measure_entity[measure], name, UNSET, UNSET, float(value), UNSET)
                 for name, measure, value in values]
        qto = f.add("IFCELEMENTQUANTITY", guid(), UNSET, group, UNSET, "BaseQuantities", items)
        f.add("IFCRELDEFINESBYPROPERTIES", guid(), UNSET, UNSET, UNSET, [element], qto)

    def body_of(name: str, style: dict, local: np.ndarray, faces: list[list[int]], merge: bool = True
                ) -> _Ref | None:
        """The shape of an element: its faces (counted from 1) as a polygonal face set, the faces on one plane that
        touch as one polygon (with its holes, if it has them): the cap of a slab without the diagonals of its
        triangles. Without `merge`, its faces as they come (polygons already). A face with a corner that is not a
        number (a formula that divides by zero) is left out."""
        faces = [face for face in faces if np.isfinite(local[[i - 1 for i in face]]).all()]
        if not faces:
            return None
        if merge:
            points, merged = _merged_faces(local, faces)
        else:
            points, merged = local, [([i - 1 for i in face], []) for face in faces]
        coordinates = f.add("IFCCARTESIANPOINTLIST3D", [[float(c) for c in point] for point in points])
        polygons = []
        for outline, holes in merged:
            if holes:
                polygons.append(f.add("IFCINDEXEDPOLYGONALFACEWITHVOIDS", [i + 1 for i in outline],
                                      [[i + 1 for i in hole] for hole in holes]))
            else:
                polygons.append(f.add("IFCINDEXEDPOLYGONALFACE", [i + 1 for i in outline]))
        face_set = f.add("IFCPOLYGONALFACESET", coordinates, UNSET, polygons, UNSET)
        f.add("IFCSTYLEDITEM", face_set, [surface_style(name, style)], UNSET)
        shape = f.add("IFCSHAPEREPRESENTATION", body, "Body", "Tessellation", [face_set])
        return f.add("IFCPRODUCTDEFINITIONSHAPE", UNSET, UNSET, [shape])

    types: dict[tuple, tuple] = {}                 # (class, name) → (the type, the elements of it)
    materials: dict[str, list] = {}                # a material's name → the pieces and types of it
    material_of_type: dict[tuple, str] = {}

    def assembly(name: str, data: Data, style: dict, placement: _Ref, elevation: float) -> _Ref | None:
        """A node that gives its pieces: each one an element of its class, inside an assembly named after the node.
        The pieces of one name are of one type (IfcMemberType «vertical 3.00»…), to count and choose them by it;
        each is numbered within it («vertical 3.00 #2», its Tag 2), or takes the tag it brings («P3»); and of the
        material it says it is of («wood», «steel»…), if it says one. The pieces of one group (the members of a
        truss) go together in an assembly of their own, inside the node's; and the node's is a roof if it says so."""
        from ..meshes import kind_mesh
        pieces = []
        groups: dict[tuple, list] = {}
        seen: dict[tuple, int] = {}
        many = {}
        for part in data.ifc_parts:
            key = (part[0], part[1])
            many[key] = many.get(key, 0) + 1
        for part in data.ifc_parts:                                  # its faces, polygons counted from 0
            cls, label, points, faces, extra = part[:5]
            tag = str(part[5]) if len(part) > 5 and part[5] is not None else None
            material = str(part[6]) if len(part) > 6 and part[6] else None
            cls = cls if cls in CLASSES and cls not in ("assembly", "none") else "proxy"
            what = str(part[8]).upper() if len(part) > 8 and part[8] else ""      # a stud, a rafter…
            what = what if what in PREDEFINED.get(CLASSES[cls][0], ()) else "NOTDEFINED"
            points = np.asarray(points, dtype=float).reshape(-1, 3)
            product = body_of(name, style, points - np.array([0.0, 0.0, elevation]),
                              [[int(i) + 1 for i in face] for face in faces], merge=False)
            if product is None:
                continue
            key = (part[0], label)
            seen[key] = seen.get(key, 0) + 1
            if tag is None:
                tag = str(seen[key])
                title = f"{label} #{tag}" if many[key] > 1 else label
            else:
                title = f"{label} {tag}"
            here = f.add("IFCLOCALPLACEMENT", placement, world)
            piece = f.add(CLASSES[cls][0], guid(), UNSET, title, UNSET, UNSET, here, product, tag, _Enum(what))
            if (cls, label) not in types:
                # (GlobalId, OwnerHistory, Name, Description, ApplicableOccurrence, HasPropertySets,
                # RepresentationMaps, Tag, ElementType, PredefinedType)
                types[(cls, label)] = (f.add(CLASSES[cls][0] + "TYPE", guid(), UNSET, label, UNSET, UNSET, UNSET,
                                             UNSET, UNSET, UNSET, _Enum(what)), [])
            types[(cls, label)][1].append(piece)
            if material:
                materials.setdefault(material, []).append(piece)
                if material_of_type.setdefault((cls, label), material) == material and \
                        types[(cls, label)][0] not in materials[material]:
                    materials[material].append(types[(cls, label)][0])
            triangles = np.array([(face[0], face[i], face[i + 1]) for face in faces for i in range(1, len(face) - 1)],
                                 dtype=np.int64)
            quantities(piece, cls, kind_mesh(triangles, topology=False), points)
            properties(piece, name, f"{name} {label}", extra)
            together = part[7] if len(part) > 7 and part[7] else None
            if together:
                groups.setdefault((str(together[0]), str(together[1]) if len(together) > 1 else ""), []).append(piece)
            else:
                pieces.append(piece)
        for (title, kind), its in groups.items():
            # (GlobalId, OwnerHistory, Name, Description, ObjectType, ObjectPlacement, Representation, Tag,
            # AssemblyPlace, PredefinedType)
            listed = kind.upper() in ASSEMBLIES
            sub = f.add("IFCELEMENTASSEMBLY", guid(), UNSET, title, UNSET, UNSET if listed else (kind or title),
                        placement, UNSET, UNSET, _Enum("NOTDEFINED"), _Enum(kind.upper() if listed else "USERDEFINED"))
            f.add("IFCRELAGGREGATES", guid(), UNSET, UNSET, UNSET, sub, its)
            pieces.append(sub)
        if not pieces:
            return None
        whole = getattr(data, "ifc_whole", None)
        if whole and whole[0] == "roof":
            # (GlobalId, OwnerHistory, Name, Description, ObjectType, ObjectPlacement, Representation, Tag,
            # PredefinedType)
            shape = str(whole[1]).upper() if len(whole) > 1 else ""
            group = f.add("IFCROOF", guid(), UNSET, name, UNSET, kinds.get(name) or "Roof", placement, UNSET, UNSET,
                          _Enum(shape if shape in ROOFS else "NOTDEFINED"))
        else:
            # (GlobalId, OwnerHistory, Name, Description, ObjectType, ObjectPlacement, Representation, Tag,
            # AssemblyPlace, PredefinedType): put together where it stands, of a kind IFC does not list (its kind
            # of node says which)
            group = f.add("IFCELEMENTASSEMBLY", guid(), UNSET, name, UNSET, kinds.get(name) or "Assembly", placement,
                          UNSET, UNSET, _Enum("SITE"), _Enum("USERDEFINED"))
        f.add("IFCRELAGGREGATES", guid(), UNSET, UNSET, UNSET, group, pieces)
        return group

    contained: dict[str, list[_Ref]] = {key: [] for key in storeys}
    for name, data, style, label, values, key in items:
        storey_key = key if key is not None else "Level 0"
        _, storey_place, elevation = storeys[storey_key]
        placement = f.add("IFCLOCALPLACEMENT", storey_place, world)
        if values is None:                                         # its pieces
            element = assembly(name, data, style, placement, elevation)
            if element is None:
                continue
            properties(element, name, label)
            contained[storey_key].append(element)
            continue
        local = values - np.array([0.0, 0.0, elevation])          # relative to its storey
        if data.kind.curve:
            order = list(range(len(local))) + ([0] if data.kind.closed else [])
            points = [f.add("IFCCARTESIANPOINT", [float(c) for c in local[i]]) for i in order
                      if np.isfinite(local[i]).all()]
            if len(points) < 2:
                continue
            curve = f.add("IFCPOLYLINE", points)
            f.add("IFCSTYLEDITEM", curve, [curve_style(name, style)], UNSET)
            shape = f.add("IFCSHAPEREPRESENTATION", annotation, "Annotation", "Curve3D", [curve])
            product = f.add("IFCPRODUCTDEFINITIONSHAPE", UNSET, UNSET, [shape])
            element = f.add("IFCANNOTATION", guid(), UNSET, label, UNSET, UNSET, placement, product)
        else:
            product = body_of(name, style, local, _polygonal_faces(data.kind, values))
            if product is None:
                continue
            cls = classes.get(name, "proxy")
            cls = "proxy" if cls == "assembly" else cls                  # (a node that does not give its pieces)
            entity = CLASSES.get(cls, CLASSES["proxy"])[0] or "IFCBUILDINGELEMENTPROXY"
            # (all of them: GlobalId, OwnerHistory, Name, Description, ObjectType, ObjectPlacement, Representation,
            # Tag, PredefinedType)
            kind = "FLOOR" if entity == "IFCSLAB" and key is not None else "NOTDEFINED"   # a slab of a floor
            element = f.add(entity, guid(), UNSET, label, UNSET, UNSET, placement, product, UNSET, _Enum(kind))
            quantities(element, cls, data.kind, values)
        properties(element, name, label)
        contained[storey_key].append(element)
    if not any(contained.values()):
        raise ShapeError(tr("There is nothing to export to IFC: no geometry with faces nor curves is visible."))
    for key, elements in contained.items():
        if elements:
            f.add("IFCRELCONTAINEDINSPATIALSTRUCTURE", guid(), UNSET, UNSET, UNSET, elements, storeys[key][0])
    for kind, elements in types.values():
        f.add("IFCRELDEFINESBYTYPE", guid(), UNSET, UNSET, UNSET, elements, kind)
    for material, objects in materials.items():
        # (Name, Description, Category): its category, one of those IFC suggests, where there is one
        entity = f.add("IFCMATERIAL", material, UNSET, MATERIAL_CATEGORY.get(material, UNSET))
        f.add("IFCRELASSOCIATESMATERIAL", guid(), UNSET, UNSET, UNSET, objects, entity)
    if types:
        f.add("IFCRELDECLARES", guid(), UNSET, UNSET, UNSET, project, [kind for kind, _ in types.values()])

    filepath = Path(filepath)
    stamp = time.strftime("%Y-%m-%dT%H:%M:%S")
    header = [
        "ISO-10303-21;",
        "HEADER;",
        "FILE_DESCRIPTION(('ViewDefinition [ReferenceView_V1.2]'),'2;1');",
        f"FILE_NAME({_text(filepath.name)},{_text(stamp)},(''),(''),{_text('Tensela ' + __version__)},"
        f"{_text('Tensela ' + __version__)},'');",
        "FILE_SCHEMA(('IFC4'));",
        "ENDSEC;",
        "DATA;",
    ]
    filepath.write_text("\n".join(header + f.lines + ["ENDSEC;", "END-ISO-10303-21;"]) + "\n", encoding="utf-8")
    return filepath
