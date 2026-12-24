"""Export to OBJ (step 1.3): the simplest connector; any 3D program opens it.

The engine works with Z up; OBJ uses Y up. On writing, (x, y, z) → (x, z, -y), so Blender and the others import it
upright with their default options.

If something carries an image on its faces, two more files go beside the OBJ: its materials (.mtl) and a copy of each
image. An OBJ only knows how to tile an image, so what it cannot say (a margin, a transparent part) goes in the copy.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from ..data import Data, ShapeError
from ..language import tr
from ..geometry import real_faces
from . import textures

COLOR = "#8a96a3"      # of what comes without one (the same as in the .blend)
UNITS = {"m": 1.0, "cm": 100.0, "mm": 1000.0, "in": 1 / 0.0254, "ft": 1 / 0.3048}  # feet and inches: 1" = 25.4 mm


def export_obj(filepath, *data_items: Data, unit: str = "m", by_element: bool = False,
               colors: list[str] | None = None) -> Path:
    """Writes one or more geometric data in an OBJ file.

    Each data is an object of the file, with its name. With `by_element`, each element is also a group with its place in
    the levels (`sun_fins_row6_column4`), so it can be picked on its own in the destination. Only the elements that exist
    are exported (not the padding of the variable levels). `colors`: that of each data («#rrggbb»), for the materials
    that are written when there is an image.
    """
    if unit not in UNITS:
        raise ShapeError(tr("I don't know the unit “{unit}”. Options: {options}.").format(
            unit=unit, options=", ".join(UNITS)))
    scale = UNITS[unit]
    if not data_items:
        raise ShapeError(tr("There is nothing to export."))

    filepath = Path(filepath)
    lines = [f"# Tensela. Unit: {unit}. Y axis up (OBJ convention)."]
    next_ = 1  # OBJ numbers the vertices from 1
    materials = _Materials(filepath) if any(getattr(d, "picture", None) is not None for d in data_items) else None
    if materials:
        lines.append(f"mtllib {materials.path.name}")
    for k, data in enumerate(data_items, start=1):
        if data.kind is None or (data.kind.faces is None and not data.kind.curve):
            what = tr("“{kind}”").format(kind=tr(data.kind.name)) if data.kind is not None else tr("a number")
            raise ShapeError(tr("“{name}” cannot be exported to OBJ: it is {what}, not a geometry with faces nor a "
                                "curve.").format(name=data._name(), what=what))
        name = _clean(data._name(f"objeto {k}"))
        lines.append(f"o {name}")
        skin = materials.skin(name, data, (colors[k - 1] if colors else None) or COLOR) if materials else None
        if skin:
            lines += skin.places

        vertices = data.values * scale
        by_element_vertices = vertices.shape[-2]
        for pos in np.argwhere(data.mask) if data.levels else [()]:
            pos = tuple(int(p) for p in pos)
            if by_element and data.levels:
                lines.append(f"g {name}_{_label(data, pos)}")
            for x, y, z in vertices[pos]:
                lines.append(f"v {_n(x)} {_n(z)} {_n(-y)}")
            if data.kind.curve:  # a curve is an OBJ line («l»)
                order = list(range(by_element_vertices)) + ([0] if data.kind.closed else [])
                lines.append("l " + " ".join(str(next_ + i) for i in order))
            else:
                for face in real_faces(data.kind, data.values[pos]):     # without the padding of the polygons
                    if skin:
                        lines += skin.face([next_ + i for i in face])
                    else:
                        lines.append("f " + " ".join(str(next_ + i) for i in face))
            next_ += by_element_vertices

    filepath.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if materials:
        materials.path.write_text("\n".join(materials.lines) + "\n", encoding="utf-8")
    return filepath


class _Materials:
    """The .mtl of an OBJ, and the copies of the images it names (beside it, without spaces: not every program reads
    them)."""

    def __init__(self, filepath: Path):
        self.stem = _clean(filepath.stem)
        self.path = filepath.with_name(f"{self.stem}.mtl")
        self.lines = ["# Tensela"]
        self.names: set[str] = set()
        self.files: set[str] = set()
        self.copies: dict[tuple, Path] = {}        # the images copied as they are: once, though several nodes use them
        self.placed = 0                            # how many places (vt) the file has so far

    def _new(self, name: str, color: str | None, image: Path | None = None) -> str:
        n, free = 2, name
        while free in self.names:
            free, n = f"{name}_{n}", n + 1
        self.names.add(free)
        r, g, b = (int(color.lstrip("#")[k:k + 2], 16) / 255 for k in (0, 2, 4)) if color else (1, 1, 1)
        self.lines += ["", f"newmtl {free}", f"Kd {r:.4f} {g:.4f} {b:.4f}"]
        if image is not None:
            self.lines.append(f"map_Kd {image.name}")
        return free

    def skin(self, name: str, data: Data, color: str) -> "_Skin":
        if getattr(data, "picture", None) is None or data.kind.faces is None:
            return _Skin(self._new(name, color))
        lengths, uv, bare = textures.by_face(data)
        seen, file = uv[np.repeat(~bare, lengths)], data.picture.file
        plain = self._new(name + "_color", color) if bare.any() else None
        if not len(seen):
            return _Skin(plain or self._new(name, color))
        margin = textures.outside(data, seen)
        key = (file, color if textures.is_clear(file) else None)          # (the colour is seen through it)
        if key in self.copies and not margin:
            copy = self.copies[key]
            seen = seen if data.picture.repeat else textures.within(seen, textures.size(copy))
        else:
            stem = f"{self.stem}_{_clean(Path(file).stem)}"
            if margin or stem in self.files:                   # this one is only for this node
                stem = f"{stem}_{name}"
            n, free = 2, stem
            while free in self.files:
                free, n = f"{stem}_{n}", n + 1
            stem = free
            self.files.add(stem)
            copy, seen = textures.beside(file, self.path.with_name(stem), color, seen, margin,
                                         data.picture.repeat)
            if not margin:
                self.copies[key] = copy
        first = self.placed + 1
        self.placed += len(seen)
        return _Skin(plain, self._new(name, None, copy), [f"vt {_n(u)} {_n(v)}" for u, v in seen], bare, first)


class _Skin:
    """The material of each face of an object, in order, and its place in the image."""

    def __init__(self, plain: str | None, pictured: str | None = None, places=(), bare=(), first: int = 1):
        self.plain, self.pictured = plain, pictured
        self.places, self.bare, self.next = list(places), bare, first
        self.count, self.current = 0, None

    def face(self, vertices: list[int]) -> list[str]:
        pictured = self.pictured is not None and not self.bare[self.count]
        self.count += 1
        material = self.pictured if pictured else self.plain
        lines = [] if material == self.current else [f"usemtl {material}"]
        self.current = material
        if not pictured:
            return lines + ["f " + " ".join(map(str, vertices))]
        lines.append("f " + " ".join(f"{i}/{self.next + k}" for k, i in enumerate(vertices)))
        self.next += len(vertices)
        return lines


def _label(data: Data, pos: tuple[int, ...]) -> str:
    """row 6, column 4 → 'row6_column4' (with the numbering the user sees)."""
    return "_".join(
        f"{_clean(n)}{p + data.starts.get(n, 0)}" for n, p in zip(data.levels, pos)
    )


def _clean(text: str) -> str:
    """OBJ names have no spaces."""
    return "_".join(text.split())


def _n(x: float) -> str:
    """Six decimals, without '-0.000000'."""
    return f"{round(float(x), 6) + 0.0:.6f}"
