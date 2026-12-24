"""The flat net of a geometry as a sheet to draw on: each corner of each face, with its place on the page.

The art of a box or of a stand is drawn on the piece opened flat, and falls in its place when it is put together.
A page holds the net and a margin around; the image drawn on it covers the whole page. The page is the same for
whoever draws (File → Export → Template for the art) and for whoever lays the image (Image on faces, «on its flat
net»), so both agree.

Some geometries bring their net (`Data.net`): what Fold net gives, flat or folded, and what an extension folds (a
carton). A closed body with flat faces has the one Fold net would open.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

import numpy as np

from .data import Data, ShapeError
from .language import tr

#: Around the net, in metres: room for the art to go on past the cut.
MARGIN = 0.01
#: Faces with a name on the template, at most (a curve made of facets would fill it with names).
NAMES = 40


@dataclass(frozen=True)
class Net:
    corners: np.ndarray                    # levels of the geometry × corners of its faces (in a row) × 2, in metres
    page: tuple                            # x0, y0, x1, y1: what the image covers
    bare: np.ndarray | None = None         # which faces are not printed (the back of a board), or none
    cut: list = field(default_factory=list)      # the outlines, closed (2D)
    folds: list = field(default_factory=list)    # where it folds (2D segments)
    names: list = field(default_factory=list)    # (the piece or 0, the face, its middle, degrees it is turned, height)


def _page(rings: list) -> tuple:
    every = np.vstack(rings)
    return (*(every.min(axis=0) - MARGIN), *(every.max(axis=0) + MARGIN))


def _maps(net: dict) -> dict:
    """For each true face of an opened body, how a point of the body on it goes to the sheet: its two directions on
    the body (across and up the sheet), a point of it and where that one lies."""
    maps = {}
    for g in dict.fromkeys(net["face_of"]):
        mine = [k for k, h in enumerate(net["face_of"]) if h == g]
        on_body = np.vstack([net["corners3d"][k] for k in mine])
        on_sheet = np.vstack([net["polygons"][k] for k in mine])
        a, b = on_body.mean(axis=0), on_sheet.mean(axis=0)
        maps[g] = (np.linalg.lstsq(on_body - a, on_sheet - b, rcond=None)[0].T, a, b)
    return maps


def _inside(point: np.ndarray, rings: list) -> bool:
    """Whether a point is inside some outlines (their holes, outside)."""
    crossings = 0
    for r in rings:
        a, b = r, np.roll(r, -1, axis=0)
        over = (a[:, 1] > point[1]) != (b[:, 1] > point[1])
        with np.errstate(divide="ignore", invalid="ignore"):
            x = a[:, 0] + (point[1] - a[:, 1]) * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1])
        crossings += int((over & (point[0] < x)).sum())
    return crossings % 2 == 1


def _corners_on(v: np.ndarray, faces, net: dict, maps: dict) -> np.ndarray:
    """Where each corner of each face of the body `v` lies on its sheet: that of the true face it is part of."""
    tolerance = 1e-6 * net["size"]
    rings = {g: [net["polygons"][k] for k, h in enumerate(net["face_of"]) if h == g] for g in maps}
    normals = {g: np.cross(*m[0]) for g, m in maps.items()}
    out = []
    for face in faces:
        p = v[list(face)]
        flat = [g for g, (_, a, _) in maps.items() if np.abs((p - a) @ normals[g]).max() < tolerance]
        if not flat:                                     # (a face without area, across a corner: it is not seen)
            flat = list(maps)[:1]
        if len(flat) > 1:                                # two on the same plane (the feet of a table): the one it is in
            fans = [p[[0, j, j + 1]] for j in range(1, len(p) - 1)]
            middle = max(fans, key=lambda t: np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0]))).mean(axis=0)
            flat = [g for g in flat if _inside(maps[g][0] @ (middle - maps[g][1]) + maps[g][2], rings[g])] or flat
        across, a, b = maps[flat[0]]
        out.append((p - a) @ across.T + b)
    return np.vstack(out)


def _middle(ring: np.ndarray) -> np.ndarray:
    """A point well inside an outline: its centre, or that of its biggest triangle if the centre falls outside."""
    x, y = ring.T
    xn, yn = np.roll(x, -1), np.roll(y, -1)
    cross = x * yn - xn * y
    area = cross.sum() / 2
    if abs(area) > 1e-15:
        centre = np.array([((x + xn) * cross).sum(), ((y + yn) * cross).sum()]) / (6 * area)
        if _inside(centre, [ring]):
            return centre
    from .folding import _triangles
    ears = _triangles([ring])
    if not len(ears):
        return ring.mean(axis=0)
    e1, e2 = ears[:, 1] - ears[:, 0], ears[:, 2] - ears[:, 0]
    return ears[np.argmax(np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]))].mean(axis=0)


def _names(net: dict, maps: dict) -> list:
    """The name of each face where it lies, turned so that it reads upright on the body put together."""
    if len(maps) > NAMES:
        return []
    found = []
    for g, (across, _, _) in maps.items():
        normal = np.cross(*across)
        if abs(normal[2]) > 0.75:
            name, up = ('top' if normal[2] > 0 else 'underside'), np.array([0.0, 1.0, 0.0])
        else:
            sides = {'front': -normal[1], 'back': normal[1], 'right side': normal[0], 'left side': -normal[0]}
            name, up = max(sides, key=lambda s: round(sides[s], 6)), np.array([0.0, 0.0, 1.0])
        way = across @ up
        turn = float(np.degrees(np.arctan2(way[1], way[0]))) - 90.0
        ring = max((net["polygons"][k] for k, h in enumerate(net["face_of"]) if h == g),
                   key=lambda r: float(np.prod(np.ptp(r, axis=0))))
        c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        wide, high = np.ptp(ring @ np.array([[c, -s], [s, c]]), axis=0)        # as it is read
        found.append([name, _middle(ring), turn, wide, high])
    many, count, out = Counter(name for name, *_ in found), Counter(), []
    for name, centre, turn, wide, high in found:
        count[name] += 1
        label = (name, count[name] if many[name] > 1 else 0)
        out.append((label, centre, turn, float(min(0.18 * high, 0.09 * wide))))
    return out


def _alike(elements: np.ndarray) -> np.ndarray:
    """Which pieces are the same one, moved or turned (never mirrored): for each, a number."""
    n = len(elements)
    if n == 1:
        return np.zeros(1, int)
    p = elements - elements[:, :1]
    size = np.maximum(np.ptp(elements, axis=1).max(axis=1), 1e-12)
    # On its own axes: towards its farthest vertex, and towards the one farthest from that line.
    rows = np.arange(n)
    x = p[rows, np.argmax(np.round(np.linalg.norm(p, axis=2) / size[:, None], 6), axis=1)]
    x = x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-300)
    off = p - np.einsum("nvi,ni->nv", p, x)[..., None] * x[:, None]
    y = off[rows, np.argmax(np.round(np.linalg.norm(off, axis=2) / size[:, None], 6), axis=1)]
    y = y / np.maximum(np.linalg.norm(y, axis=1, keepdims=True), 1e-300)
    own = np.einsum("nvi,nai->nva", p, np.stack([x, y, np.cross(x, y)], axis=1))
    keys = np.round(own / (size.max() * 1e-6)).astype(np.int64).reshape(n, -1)
    return np.unique(keys, axis=0, return_inverse=True)[1].reshape(-1)


def _opened(geometry: Data, elements: np.ndarray, what_for, flattened=None) -> tuple[list, np.ndarray]:
    """The nets of some bodies, each different one once: a dict for each and, for each body, which one is its own.
    `what_for(v, net, maps)`: the places of the corners asked for. `flattened`: the bodies already opened."""
    from .folding import _a_net
    from .unrolling import _faces_y_welding, _flatten, _is_closed
    group = _alike(elements)
    first = [int(np.flatnonzero(group == k)[0]) for k in range(group.max() + 1)]
    order = np.argsort(first)                            # in the order of the pieces
    first = [first[k] for k in order]
    group = np.argsort(order)[group]
    needs = tr('«on its flat net» needs a closed body with flat faces (a box, a prism, a counter), or what a Fold '
               'net gives.')
    for v in elements[first] if flattened is None else ():
        faces, weld = _faces_y_welding(geometry, v)
        tri = weld[faces]
        tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
        if not len(tri) or not _is_closed(tri):
            raise ShapeError(needs)
    sheets, own = [], []
    opened = _flatten(geometry, elements[first]) if flattened is None else [flattened[i] for i in first]
    for v, x in zip(elements[first], opened):
        if not x.get("net"):
            raise ShapeError(needs)
        net, _ = _a_net(x, 'outside', 'in a row', 0.0, 0.0)
        maps = _maps(net)
        places = what_for(v, net, maps)
        for k, sheet in enumerate(sheets):               # another one that opens the same (turned some other way)
            if sheet["places"].shape == places.shape and np.allclose(sheet["places"], places, atol=1e-6 * x["size"]):
                own.append(k)
                break
        else:
            own.append(len(sheets))
            sheets.append(dict(net=net, places=places, maps=maps))
    return sheets, np.array(own)[group]


def _on_a_page(sheets: list, own: np.ndarray, there: np.ndarray, lead: tuple, bare=None) -> Net:
    """The different nets, one beside the other on a page, and each piece with the place of its own."""
    x, cut, folds, names, places = 0.0, [], [], [], []
    for k, sheet in enumerate(sheets):
        net, shift = sheet["net"], np.array([x, 0.0])
        cut += [r + shift for r in net["outline"]]
        folds += [seg + shift for _, (_, seg, _) in sorted(net["hinges"].items())]
        names += [(k + 1 if len(sheets) > 1 else 0, label, centre + shift, turn, height)
                  for label, centre, turn, height in _names(net, sheet["maps"])]
        places.append(sheet["places"] + shift)
        wide = float(np.vstack(net["polygons"])[:, 0].max())
        x += wide + max(2 * MARGIN, 0.05 * wide)
    corners = np.zeros((len(there), *places[0].shape))
    corners[there] = np.stack(places)[own]
    return Net(corners.reshape(*lead, *places[0].shape), _page(cut), bare, cut, folds, names)


def of(geometry: Data) -> Net:
    """The net of a geometry: the one it brings, or that of a closed body with flat faces (a list of bodies: one net
    for all those that are the same; the different ones, side by side on the same page)."""
    brought = getattr(geometry, "net", None) or getattr(geometry, "_own_net", None)
    if brought is not None:
        return brought
    values = np.asarray(geometry.values, dtype=float)
    there = geometry.mask.reshape(-1) if geometry.levels else np.ones(1, bool)
    elements = values.reshape(-1, *values.shape[-2:])[there]
    if not len(elements) or geometry.kind is None or geometry.kind.faces is None or geometry.kind.curve \
            or geometry.kind.grid is not None:
        raise ShapeError(tr('«on its flat net» needs a closed body with flat faces (a box, a prism, a counter), or '
                            'what a Fold net gives.'))
    faces = geometry.kind.faces
    sheets, own = _opened(geometry, elements, lambda v, net, maps: _corners_on(v, faces, net, maps))
    geometry._own_net = _on_a_page(sheets, own, there, values.shape[:-2])      # (kept: a slider of the image does not
    return geometry._own_net                                                   # open the body again)


def of_folded(geometry: Data, seen_from: str, flattened: list) -> Net:
    """The net carried by what Fold net gives of `geometry` (its faces, one after another, flat or folded)."""
    values = np.asarray(geometry.values, dtype=float)
    there = geometry.mask.reshape(-1) if geometry.levels else np.ones(1, bool)
    elements = values.reshape(-1, *values.shape[-2:])[there]

    def places(_, net, __):                                  # (seen from inside, each face goes the other way round)
        return np.vstack([p if seen_from == 'outside' else p[::-1] for p in net["polygons"]])
    sheets, own = _opened(geometry, elements, places, flattened)
    return _on_a_page(sheets, own, there, values.shape[:-2])
