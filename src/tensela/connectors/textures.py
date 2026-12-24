"""The image of the faces, for the files that take it to another program (.blend and OBJ).

What each corner of each face takes, in the order the exporters write the faces, and the image as the other program can
read it: upright, in a usual format and, where a program has no other way, with the colour of the piece already in it.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np

from ..data import Data, ShapeError
from ..geometry import real_corners
from ..language import tr
from ..pictures import BARE

#: The formats any 3D program reads; the others are written again as PNG.
USUAL = {"PNG": (".png",), "JPEG": (".jpg", ".jpeg"), "MPO": (".jpg", ".jpeg"), "BMP": (".bmp",),
         "TIFF": (".tif", ".tiff")}
#: The longest side of an image written with its margin around.
LONGEST = 8192


def by_face(data: Data) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """How many corners each face has, the place in the image of each corner (n × 2), and whether each face goes
    without image. Piece by piece, and in each one its faces in order."""
    picture = data.picture
    uv = np.asarray(picture.uv[data.mask] if data.levels else picture.uv[None], dtype=np.float64)
    if data.kind.polygon:
        pieces = data.values[data.mask] if data.levels else data.values[None]
        faces = [(e, [place if picture.corners else i for place, i in face])
                 for e, piece in enumerate(pieces) for face in real_corners(data.kind, piece)]
        lengths = np.array([len(f) for _, f in faces], dtype=np.int32)
        flat = np.concatenate([uv[e, f] for e, f in faces]) if faces else np.zeros((0, 2))
    else:
        lengths = np.tile(np.array([len(f) for f in data.kind.faces], dtype=np.int32), len(uv))
        flat = (uv if picture.corners else uv[:, np.concatenate([np.asarray(f) for f in data.kind.faces])]).reshape(-1, 2)
    starts = np.r_[0, np.cumsum(lengths)[:-1]] if len(lengths) else np.zeros(0, int)
    bare = flat[starts, 0] < BARE / 2
    flat = np.where(np.repeat(bare, lengths)[:, None], 0.0, flat)
    return lengths, flat, bare


def outside(data: Data, uv: np.ndarray) -> bool:
    """Whether part of the faces is outside the image (there they keep the colour of the piece)."""
    return not data.picture.repeat and bool((uv < -1e-4).any() or (uv > 1 + 1e-4).any())


def open_image(file):
    """The image, open, and whether it has transparent parts. A clear notice if it is gone."""
    from PIL import Image
    try:
        image = Image.open(file)
        image.load()
    except Exception as error:                     # noqa: BLE001 (moved, half written, not an image any more)
        raise ShapeError(tr('The image “{path}” cannot be read: it was moved, or it is not an image any more.').format(
            path=file)) from error
    clear = "A" in image.getbands() or "transparency" in image.info
    return image, clear and image.convert("RGBA").getchannel("A").getextrema()[0] < 255


def is_clear(file) -> bool:
    """Whether the image has transparent parts."""
    image, clear = open_image(file)
    image.close()
    return clear


def size(file) -> tuple[int, int]:
    """The width and the height of an image, in pixels."""
    from PIL import Image
    with Image.open(file) as image:
        return image.size


def _as_it_is(image) -> bool:
    """Whether the file can go as it is: a usual format, in screen colours, and not kept lying down (some phones do)."""
    return (image.format in USUAL and image.mode in ("RGB", "RGBA", "L", "LA", "P", "PA", "1")
            and image.getexif().get(0x0112, 1) == 1)


def _write(picture, target: Path, photo: bool) -> Path:
    """The image at `target`, with its extension: a photo as JPG (as PNG it weighs many times more), the rest PNG."""
    if photo:
        target = target.with_name(target.name + ".jpg")
        picture.convert("RGB").save(target, quality=95)
    else:
        target = target.with_name(target.name + ".png")
        picture.save(target)
    return target


def readable(file, folder, name: str) -> tuple[Path, bool]:
    """The image for a program that reads it well (Blender): the file itself or, if it is not usual, a copy in
    `folder`. And whether it has transparent parts."""
    from PIL import ImageOps
    image, clear = open_image(file)
    with image:
        if _as_it_is(image):
            return Path(file), clear
        upright = ImageOps.exif_transpose(image).convert("RGBA")
        return _write(upright, Path(folder) / name, image.format in ("JPEG", "MPO")), clear


def beside(file, target, color: str, uv: np.ndarray, margin: bool, repeat: bool = False) -> tuple[Path, np.ndarray]:
    """A copy of the image at `target` (its extension may change), for the programs that only know how to tile it. The
    same file when that is enough; if not (transparent parts, or a margin), with the `color` of the piece in it.
    Returns the copy and the places in it (see `within`)."""
    from PIL import Image, ImageOps
    target = Path(target)
    image, clear = open_image(file)
    with image:
        if not clear and not margin and _as_it_is(image):
            extension = Path(file).suffix.lower()
            target = target.with_name(target.name + (extension if extension in USUAL[image.format]
                                                     else USUAL[image.format][0]))
            if not (target.exists() and target.samefile(file)):
                shutil.copyfile(file, target)
            return target, uv if repeat else within(uv, image.size)
        picture, photo = ImageOps.exif_transpose(image).convert("RGBA"), image.format in ("JPEG", "MPO")
    base = tuple(int(color.lstrip("#")[k:k + 2], 16) for k in (0, 2, 4)) + (255,)
    width, height = picture.size
    left, below, right, above = 0, 0, 0, 0         # the margin on each side, in pixels
    if margin:
        low, high = np.minimum(uv.min(axis=0), 0.0), np.maximum(uv.max(axis=0), 1.0)
        size = max((high[0] - low[0]) * width, (high[1] - low[1]) * height)
        if size > LONGEST:
            width, height = (max(1, round(side * LONGEST / size)) for side in (width, height))
            picture = picture.resize((width, height), Image.Resampling.LANCZOS)
        left, right = int(np.ceil(-low[0] * width)) + 1, int(np.ceil((high[0] - 1) * width)) + 1
        below, above = int(np.ceil(-low[1] * height)) + 1, int(np.ceil((high[1] - 1) * height)) + 1
    paper = Image.new("RGBA", (left + width + right, below + height + above), base)
    paper.alpha_composite(picture, (left, above))
    if any(p.exists() and p.samefile(file) for p in (target.with_name(target.name + e) for e in (".png", ".jpg"))):
        target = target.with_name(target.name + "_2")          # never over the original
    target = _write(paper.convert("RGB"), target, photo)
    if margin:
        uv = (uv * (width, height) + (left, below)) / paper.size
    return target, uv if repeat or margin else within(uv, paper.size)


def within(uv: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    """The places, half a pixel inside the image: on its very edge, a program that tiles it blends the opposite one."""
    half = 0.5 / np.asarray(size, dtype=float)
    return np.clip(uv, half, 1 - half)
