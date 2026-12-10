# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Victor Crespo (3dvic.com · github.com/vicc3d)
"""The sheet the drawing goes on: a few papers, or an image of your own.

Each paper is its tone and its grain (and, for the ruled ones, its grid),
made at the drawing's size, so it scales with it. An image of your own (a
scanned sketchbook page, a texture) is either repeated, when it is small,
or stretched to cover the sheet, keeping its proportions.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

#: Key → (label, base colour).
PAPERS = {
    "cream": ("Cream", (247, 243, 234)),
    "white": ("White", (252, 252, 250)),
    "kraft": ("Kraft", (198, 172, 134)),
    "grey": ("Toned grey", (208, 207, 202)),
    "tracing": ("Tracing", (236, 240, 240)),
    "grid": ("Squared", (248, 247, 242)),
    "dots": ("Dotted", (248, 247, 242)),
    "blueprint": ("Blueprint", (24, 66, 128)),
    "blueprint_grid": ("Blueprint, squared", (24, 66, 128)),
}
#: The papers dark enough for a light ink: the white lines of a blueprint.
DARK = {"blueprint", "blueprint_grid"}
LIGHT_INK = (236, 242, 250)


def ink_for(kind: str, dark_ink) -> tuple:
    """The colour of the ink on a paper: light on the dark ones, else the usual dark ink."""
    return LIGHT_INK if kind in DARK else tuple(dark_ink)
#: Below this width an image of your own is repeated, not stretched.
TILE_BELOW = 1000


def _grain(h: int, w: int, seed: int, cell: int = 3) -> np.ndarray:
    rng = np.random.default_rng(seed)
    gh, gw = max(2, h // cell + 1), max(2, w // cell + 1)
    g = rng.normal(0.0, 1.0, (gh, gw))
    pad = np.pad(g, 1, mode="edge")
    g = sum(pad[i:i + gh, j:j + gw] for i in range(3) for j in range(3)) / 9.0
    return np.kron(g, np.ones((cell, cell)))[:h, :w]


def _fibres(h: int, w: int, seed: int, n: int) -> np.ndarray:
    """Short darker fibres, as in kraft paper."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w))
    for _ in range(n):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        a = rng.uniform(0, np.pi)
        L = rng.uniform(4, 22)
        t = np.linspace(0, L, int(L) + 1)
        xs = np.clip((x + t * np.cos(a)).astype(int), 0, w - 1)
        ys = np.clip((y + t * np.sin(a)).astype(int), 0, h - 1)
        out[ys, xs] -= rng.uniform(0.3, 1.0)
    return out


def make(kind: str, width: int, height: int, seed: int = 7,
         image: str = "") -> np.ndarray:
    """The sheet, (H, W, 3) floats 0..255."""
    if kind == "custom" and image:
        own = _from_image(image, width, height)
        if own is not None:
            return own
        kind = "cream"
    _label, base = PAPERS.get(kind, PAPERS["cream"])
    h, w = height, width
    rgb = np.array(base, dtype=np.float64)[None, None, :]
    if kind == "kraft":
        tone = 1.0 + 0.05 * _grain(h, w, seed) + 0.04 * _fibres(h, w, seed + 1, (w * h) // 900)
    elif kind == "tracing":
        cloud = _grain(h, w, seed, cell=max(3, w // 30))
        tone = 1.0 + 0.015 * _grain(h, w, seed + 1) + 0.025 * cloud
    elif kind == "white":
        tone = 1.0 + 0.015 * _grain(h, w, seed)
    elif kind in DARK:                            # a cyanotype: an even blue, a little cloudy
        cloud = _grain(h, w, seed, cell=max(3, w // 24))
        tone = 1.0 + 0.04 * _grain(h, w, seed + 1) + 0.06 * cloud
    else:
        tone = 1.0 + 0.035 * _grain(h, w, seed)
    sheet = rgb * tone[:, :, None]
    if kind in ("grid", "dots", "blueprint_grid"):
        step = max(6, int(round(h / 36)))         # about 5 mm on an A4
        ink = np.array((150, 175, 205) if kind != "blueprint_grid" else (62, 104, 164), dtype=np.float64)
        if kind in ("grid", "blueprint_grid"):
            lines = np.zeros((h, w), dtype=bool)
            lines[::step, :] = True
            lines[:, ::step] = True
            a = 0.35 if kind == "grid" else 0.6
        else:
            lines = np.zeros((h, w), dtype=bool)
            r = max(1, step // 12)
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    lines[(step // 2 + dy)::step, (step // 2 + dx)::step] = True
            a = 0.55
        sheet[lines] = sheet[lines] * (1 - a) + ink * a
    return np.clip(sheet, 0, 255).astype(np.float32)


#: ``(path, width, height) -> (H, W, 3) floats`` or None: how the host
#: lays an image of your own over the sheet (with Qt, in host.py).
IMAGE_COVER = None


def _from_image(path: str, width: int, height: int):
    """An image of your own as the sheet: repeated when small, else
    stretched to cover it (cropped to keep its proportions)."""
    if not Path(path).is_file():
        return None
    if IMAGE_COVER is None:
        return None
    return IMAGE_COVER(path, width, height)
