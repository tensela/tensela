"""An image laid on the faces of a geometry: the Image on faces node.

The geometry does not change. Its Data carries a `picture` beside its points: the file, and for each vertex the place
of the image it takes (u from left to right, v from bottom to top, from 0 to 1). When each face takes the image its
own way (a brick at its real size on the four walls of a house), the place goes by the corners of the faces instead.
The 3D view draws it; the nodes that only move or stretch the pieces (`KEEPS`) hand it on, stuck to them.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from . import images
from .data import Data, ShapeError, align
from .language import tr

#: How the image is shared out among the pieces.
SHARES = ('over everything', 'on each piece', 'repeated', 'on its flat net')
#: From where it is laid.
PLANES = ('automatic', 'plan', 'elevation', 'side elevation', 'along the surface')
#: What is done when the image and the place do not have the same proportions.
FITS = ('cover', 'stretch to fill', 'whole image')

#: Turned over, as in a mirror.
MIRRORS = ('no', 'left to right', 'top to bottom')
#: Which faces take it; the others keep the colour of the piece.
FACES = ('all faces', 'only the front', 'front and back', 'the walls', 'floors and roofs')

#: The place of a face without image: far from any other, so that the view knows it.
BARE = -10000.0

#: From where a flat piece is looked at, when nothing else says it: the south, a little from the right and above.
TOWARDS = np.array([0.2, -1.0, 0.5])

#: The nodes that keep the image of what they receive: they move the same vertices of the same pieces.
KEEPS = {'Move': 'geometry', 'Rotate': 'geometry', 'Scale': 'geometry', 'Scale by axis': 'geometry',
         'Twist': 'geometry', 'Orient': 'geometry'}


@dataclass(frozen=True)
class Picture:
    file: str                    # the path of the image, complete
    uv: np.ndarray               # levels of the geometry × vertices (or corners) × 2
    margin: bool = False         # whether part of the faces is outside the image (they keep their colour)
    repeat: bool = False         # whether it repeats, like a wallpaper
    corners: bool = False        # whether `uv` goes by the corners of the faces (those of kind.faces, in a row)
    bare: bool = False           # whether some faces go without image (their uv is BARE)


def _face_areas(elements: np.ndarray, faces) -> np.ndarray:
    """The area of each face as a vector, towards where it looks (N × F × 3)."""
    areas = np.zeros((len(elements), len(faces), 3))
    for k in {len(f) for f in faces}:
        which = [i for i, f in enumerate(faces) if len(f) == k]
        p = elements[:, np.array([faces[i] for i in which])]                       # N × F × k × 3
        p = p - p[:, :, :1]
        areas[:, which] = np.cross(p, np.roll(p, -1, axis=2)).sum(axis=2) / 2
    return areas


def _units(vectors: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The directions of some vectors, and their lengths."""
    size = np.linalg.norm(vectors, axis=-1)
    return vectors / np.where(size > 1e-15, size, 1.0)[..., None], size


def _outwards(elements: np.ndarray) -> np.ndarray:
    """For each piece, away from the middle of them all; a loose one, towards the south (N × 3)."""
    centres = elements.mean(axis=1)
    out = centres - centres.mean(axis=0)
    out[:, 2] = 0
    far = np.linalg.norm(out, axis=1, keepdims=True)
    return np.divide(out, far, out=np.zeros_like(out), where=far > 1e-9) + 0.1 * TOWARDS


def _own_axes(elements: np.ndarray, faces) -> tuple[np.ndarray, np.ndarray]:
    """For each piece (N × V × 3), the two directions its image is laid on (across, up): those of its biggest flat
    side, upright, read from outside (away from the middle of them all; a loose one, from the south)."""
    normals, size = _units(_face_areas(elements, faces))
    # The candidates: the directions of its biggest faces. What counts is all the area that looks that way (the lid of
    # a slab comes in many triangles, each one smaller than a side).
    top = np.argsort(-size, axis=1, kind="stable")[:, :12]
    candidates = np.take_along_axis(normals, top[..., None], axis=1)
    looks = np.abs(np.einsum("nfi,nci->nfc", normals, candidates)) > 0.999
    score = (size[..., None] * looks).sum(axis=1)
    towards = _outwards(elements)
    side = np.einsum("nci,ni->nc", candidates, towards)
    # Equal sides (a cube): an upright one before a lid, and of those the one that looks that way.
    score = score * (1 + 1e-3 * np.abs(side) - 0.02 * (np.abs(candidates[..., 2]) > 0.95))
    best = np.argmax(score, axis=1)[:, None]
    normal = np.take_along_axis(candidates, best[..., None], axis=1)[:, 0]
    normal = normal * np.where(np.take_along_axis(side, best, axis=1) < 0, -1.0, 1.0)
    lying = np.abs(normal[:, 2:]) > 0.95
    north = np.array([0.0, 1.0, 0.0])
    if len(faces) <= 6 and all(len(f) == 4 for f in faces):           # a tile turned on the floor: the image, with it
        north = np.cross([0.0, 0.0, 1.0], _own_direction(elements, faces))
    up = np.where(lying, north, np.array([0.0, 0.0, 1.0]))
    normal = np.where(lying & (normal[:, 2:] < 0), -normal, normal)                 # a slab is read from above
    up = up - (up * normal).sum(axis=1, keepdims=True) * normal
    up /= np.maximum(np.linalg.norm(up, axis=1, keepdims=True), 1e-12)
    return np.cross(up, normal), up


def _own_planes(normals: np.ndarray, size: np.ndarray) -> np.ndarray:
    """Which faces take the image on their own plane (N × F): the flat sides of a body. The facets of a curve do not
    (each one would start the image again): they take it from the nearest of the three axes of the piece."""
    n, f = size.shape
    if f > 64:                                   # a big mesh: by directions, not face by face
        result = np.zeros((n, f), bool)
        for i in range(n):
            directions, group = np.unique(np.round(normals[i], 3) + 0.0, axis=0, return_inverse=True)
            if len(directions) <= 600:
                area = np.bincount(group.reshape(-1), weights=size[i], minlength=len(directions))
                result[i] = _flat_sides(directions[None], area[None])[0][group.reshape(-1)]
        return result
    step = max(1, 20_000_000 // (f * f))
    return np.concatenate([_flat_sides(normals[i:i + step], size[i:i + step]) for i in range(0, n, step)])


def _flat_sides(normals, size):
    cosine = np.einsum("nfi,ngi->nfg", normals, normals)
    there = size[:, None, :] > 1e-15
    area = (size[:, None, :] * (cosine > 0.9998)).sum(axis=2)
    curved = ((cosine > 0.82) & (cosine < 0.9998) & there).any(axis=2)           # a neighbour within 35 degrees
    return ~curved | (area > 0.1 * size.sum(axis=1, keepdims=True))


def _own_direction(elements: np.ndarray, faces) -> np.ndarray:
    """The horizontal direction each piece is drawn along (N × 3): that of the foot of its walls. It turns with the
    piece, so what lies on its roof and its floor turns too. Thin pieces (the slabs of a floor) share the first one's."""
    n = len(elements)
    of_edge: dict[tuple[int, int], list[int]] = {}
    for f, face in enumerate(faces):
        for i, j in zip(face, (*face[1:], face[0])):
            of_edge.setdefault((min(i, j), max(i, j)), []).append(f)
    edges = sorted(of_edge)
    ends = np.array(edges)
    vectors = elements[:, ends[:, 1]] - elements[:, ends[:, 0]]                                 # N × E × 3
    length = np.linalg.norm(vectors, axis=-1)
    level = (np.abs(vectors[..., 2]) <= 1e-3 * length) & (length > 1e-9)
    normals, size = _units(_face_areas(elements, faces))
    upright = (np.abs(normals[..., 2]) < 0.1) & (size > 1e-15)
    of_wall = np.zeros_like(level)
    for place in range(max(len(v) for v in of_edge.values())):
        which = [e for e, edge in enumerate(edges) if len(of_edge[edge]) > place]
        of_wall[:, which] |= upright[:, [of_edge[edges[e]][place] for e in which]]
    usable = np.where((level & of_wall).any(axis=1, keepdims=True), level & of_wall, level)
    longest = np.where(usable, length, 0).max(axis=1, keepdims=True)
    # The first long one, not the longest: making a house wider does not turn its roof all at once.
    first = np.argmax(usable & (length >= 0.3 * longest * (1 - 1e-6)), axis=1)
    direction = vectors[np.arange(n), first] * np.array([1.0, 1.0, 0.0])
    direction, size_ = _units(direction)
    direction = np.where((usable.any(axis=1) & (size_ > 1e-9))[:, None], direction, np.array([1.0, 0.0, 0.0]))
    flat = elements[..., :2] - elements[..., :2].mean(axis=1, keepdims=True)
    thin = np.ptp(elements[..., 2], axis=1) < 0.1 * np.linalg.norm(flat, axis=-1).max(axis=1)
    return np.where(thin[:, None], direction[:1], direction)


def _each_face(elements: np.ndarray, faces) -> tuple[np.ndarray, np.ndarray]:
    """For each corner of each face (N × corners), its place in metres on the plane of its face (across, up): a
    material that covers every side at its real size, with its rows level from side to side. It starts at the first
    corner of the first piece, on the ground of the whole, and goes with them when they turn."""
    normals, size = _units(_face_areas(elements, faces))
    along = _own_direction(elements, faces)
    upwards = np.array([0.0, 0.0, 1.0])
    own = _own_planes(normals, size)
    if not own.all():
        main = np.cross(*_own_axes(elements, faces))
        second, long = _units(np.cross(upwards, main))
        second = np.where(long[:, None] > 0.2, second, along)
        second, _ = _units(second - (second * main).sum(axis=1, keepdims=True) * main)
        axes = np.stack([main, second, np.cross(main, second)], axis=1)                          # N × 3 × 3
        cosine = np.einsum("nfi,nai->nfa", normals, axes)
        nearest = np.argmax(np.round(np.abs(cosine), 6), axis=2)            # (half way between two: always the same)
        snapped = np.take_along_axis(axes, nearest[..., None], axis=1) \
            * np.sign(np.take_along_axis(cosine, nearest[..., None], axis=2) + 1e-15)
        normals = np.where(own[..., None], normals, snapped)
    lying = np.abs(normals[..., 2:]) > 0.98
    up = np.where(lying, np.cross(upwards, along)[:, None], upwards)
    up, _ = _units(up - (up * normals).sum(axis=-1, keepdims=True) * normals)
    right = np.cross(up, normals)
    where = np.repeat(np.arange(len(faces)), [len(f) for f in faces])
    start = np.array([*elements[0, 0, :2], elements[..., 2].min()])
    p = elements[:, np.concatenate([np.asarray(f) for f in faces])] - start
    return np.einsum("nci,nci->nc", p, right[:, where]), np.einsum("nci,nci->nc", p, up[:, where])


def _wanted(elements: np.ndarray, faces, which: str, front: np.ndarray) -> np.ndarray:
    """Which faces take the image (N × F). `front`: towards who looks at it (N × 3)."""
    normals, size = _units(_face_areas(elements, faces))
    if which == 'the walls':
        return np.abs(normals[..., 2]) < 0.5
    if which == 'floors and roofs':
        return np.abs(normals[..., 2]) >= 0.5
    looks = np.einsum("nfi,ni->nf", normals, front)
    closed = np.linalg.norm((normals * size[..., None]).sum(axis=1), axis=1) < 1e-6 * np.maximum(size.sum(axis=1), 1e-15)
    if which == 'only the front':                # an open piece (a panel) is its own front, whatever way it was drawn
        return np.where(closed[:, None], looks, np.abs(looks)) >= 0.5
    return np.abs(looks) >= 0.5


def _along_surface(points: np.ndarray, grid: tuple[int, int]) -> tuple[np.ndarray, np.ndarray, float, float]:
    """The image following a surface (its rows × columns): (u, v, how wide, how high), upright and not mirrored."""
    p = points.reshape(*grid, 3)

    def way(q):                                  # q: steps along the first axis
        step = np.linalg.norm(np.diff(q, axis=0), axis=2).mean(axis=1)
        total = np.r_[0.0, np.cumsum(step)]
        return total / max(total[-1], 1e-12), float(total[-1]), float(np.abs(np.diff(q[..., 2], axis=0)).sum())
    down, height, rise_rows = way(p)
    across, width, rise_columns = way(p.transpose(1, 0, 2))
    v, u = np.repeat(down[:, None], grid[1], axis=1), np.repeat(across[None], grid[0], axis=0)
    mirrored = False
    if rise_columns / grid[0] > rise_rows / grid[1]:                              # its columns are the ones that rise
        u, v, width, height, mirrored = v, u, height, width, True
    top, bottom = p[..., 2][v > 0.5], p[..., 2][v < 0.5]
    if len(top) and len(bottom) and top.mean() < bottom.mean() - 1e-9:
        v, mirrored = 1 - v, not mirrored
    # It reads from outside: the side its curve swells to (a flat one, from the south).
    front = np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0)) * (-1.0 if mirrored else 1.0)
    out = (front * (p - p.mean(axis=(0, 1)))).sum()
    if abs(out) < 1e-3 * np.linalg.norm(front, axis=-1).sum() * np.linalg.norm(np.ptp(p, axis=(0, 1))):
        out = front.sum(axis=(0, 1)) @ TOWARDS
    if out < 0:
        u = 1 - u
    return u.reshape(-1), v.reshape(-1), width, height


def _fitted(width, height, picture_ratio: float, fit: str):
    """How big the image is (across, up) once fitted to a place `width` × `height`."""
    if fit == 'stretch to fill':
        return width, height
    if fit == 'cover':
        across = np.maximum(width, height * picture_ratio)
    else:
        across = np.minimum(width, height * picture_ratio)
        across = np.where(across > 1e-9, across, np.maximum(width, height * picture_ratio))
        across = across / 1.012                  # a hair inside: its edge does not run down the other faces
    return across, across / picture_ratio


def _by_piece(geometry: Data, there: np.ndarray, **numbers) -> dict[str, np.ndarray]:
    """Each number for each piece (N × 1): the same for all, or one for each (a list with the levels of the pieces)."""
    from .geometry import _data
    given = {what: _data(value) for what, value in numbers.items()}
    aligned = align(geometry, *given.values())
    if aligned.levels != geometry.levels:
        extra = next(n for n in aligned.levels if n not in geometry.levels)
        what = next(w for w, d in given.items() if extra in d.levels)
        raise ShapeError(tr('“{what}” takes one number, or one for each piece: “{level}” is not a level of the '
                            'geometry.').format(what=tr(what), level=tr(extra)))
    result = {}
    for what, values in zip(given, aligned.values[1:]):
        result[what] = np.asarray(values, dtype=float).reshape(-1)[there][:, None]
        if what in ("width", "scale") and (result[what] <= 0).any():
            raise ShapeError(tr('“{what}” must be greater than zero.').format(what=tr(what)))
    return result


def lay(geometry: Data, file, share: str = 'over everything', plane: str = 'automatic', fit: str = 'cover',
        width=1.0, scale=1.0, across=0.0, up=0.0, turn=0.0, mirror: str = 'no', faces: str = 'all faces',
        name: str | None = None) -> Data:
    """The same geometry with an image on its faces.

    `share`: one image **over everything** (each piece takes its part, as from a projector), the whole image **on
    each piece**, **repeated** at its real size (`width`, in metres), like a material, or **on its flat net**: drawn on
    the piece opened flat (the page of the template, see `nets`), it falls in its place on the body. `plane`: from where it is
    laid. **automatic**: over everything, on the flattest side of the whole; on each piece, on its own biggest side,
    whatever way it is turned; repeated, each face on its own plane (and a curved surface, along it). **along the
    surface** follows a curved surface instead of projecting on it. `fit`: **cover** (what is left over is cut off),
    **stretch to fill**, or **whole image** (with the colour of the piece around it).

    To arrange it: `scale` (about its centre), `across` and `up` (metres), `turn` (degrees, anticlockwise) and
    `mirror`. The numbers can be one for each piece. `faces`: which ones take it.
    """
    if not isinstance(geometry, Data) or geometry.kind is None or geometry.kind.faces is None or geometry.kind.curve:
        raise ShapeError(tr('The image needs faces: a surface, a mesh, a body or some panels.'))
    for what, value, options in (("share", share, SHARES), ("plane", plane, PLANES), ("fit", fit, FITS),
                                 ("mirror", mirror, MIRRORS), ("faces", faces, FACES)):
        if value not in options:
            raise ShapeError(tr("«{what}» can be: {options}.").format(
                what=tr(what), options=", ".join(tr(o) for o in options)))
    pixels = images.read(file)
    ratio = pixels.shape[1] / pixels.shape[0]
    values = np.asarray(geometry.values, dtype=float)
    lead = values.shape[:-2]
    everything = values.reshape(-1, *values.shape[-2:])
    there = geometry.mask.reshape(-1) if geometry.levels else np.ones(1, bool)
    elements = everything[there]
    kind, grid = geometry.kind, geometry.kind.grid
    repeat, by_net = share == 'repeated', share == 'on its flat net'
    net = None
    if by_net:                                   # (from where it is laid and on which faces: the net says it)
        from .nets import of
        net, plane, faces = of(geometry), 'automatic', 'all faces'
    if plane == 'along the surface' and grid is None:
        raise ShapeError(tr('“along the surface” needs a surface (from sections, from points…); this is '
                            '{what}.').format(what=tr(kind.name)))
    number = _by_piece(geometry, there, **({"width": width} if repeat else {"scale": scale}), across=across, up=up,
                       turn=turn)
    corners, some = False, False
    uv = np.full((*everything.shape[:-1], 2), 0.5, dtype=np.float32)
    if len(elements):
        # Where each vertex (or corner) falls, in metres (a across, b up), and the place the image is fitted to.
        everywhere = elements.reshape(-1, 3)
        low, high_ = everywhere.min(axis=0), everywhere.max(axis=0)
        seen_from = plane if plane in ('plan', 'elevation', 'side elevation') else None
        if seen_from is None and faces in ('only the front', 'front and back'):
            size = high_ - low                   # the front of a volume is a façade, not its roof (but that of a slab is)
            if size[2] > 0.1 * min(size[0], size[1]):
                seen_from = 'elevation' if size[1] <= size[0] else 'side elevation'
        flattest = images._axes(low, high_, seen_from)
        front = np.broadcast_to(np.cross(np.eye(3)[flattest[0]], np.eye(3)[flattest[1]]), (len(elements), 3))
        follow = plane == 'along the surface' or (repeat and plane == 'automatic' and grid is not None
                                                  and not all(_flat(e) for e in elements))
        if by_net:
            corners = True
            a, b = np.moveaxis(net.corners.reshape(len(everything), -1, 2)[there], -1, 0)
            low_a, low_b = net.page[0], net.page[1]
            wide, high = net.page[2] - low_a, net.page[3] - low_b
        elif follow:
            laid = [_along_surface(piece, grid) for piece in elements]
            wide, high = (np.array([one[k] for one in laid])[:, None] for k in (2, 3))
            a, b = np.array([one[0] for one in laid]) * wide, np.array([one[1] for one in laid]) * high
            low_a = low_b = np.zeros_like(wide)
        else:
            each = share == 'on each piece'
            if repeat and plane == 'automatic':
                corners = True
                a, b = _each_face(elements, kind.faces)
            elif each and plane == 'automatic':
                right, upwards = _own_axes(elements, kind.faces)
                a, b = np.einsum("nvi,ni->nv", elements, right), np.einsum("nvi,ni->nv", elements, upwards)
                front = np.cross(right, upwards)
            else:
                a, b = elements[..., flattest[0]], elements[..., flattest[1]]
            axis = 1 if each else None
            low_a, low_b = a.min(axis=axis, keepdims=True), b.min(axis=axis, keepdims=True)
            wide, high = a.max(axis=axis, keepdims=True) - low_a, b.max(axis=axis, keepdims=True) - low_b
            if corners:
                low_a = low_b = 0.0              # (already from the corner of the whole)
        if repeat:                               # it starts at the corner of the place
            size_a, size_b, middle = number["width"], number["width"] / ratio, 0.0
        else:
            size_a, size_b = _fitted(wide, high, ratio, fit)
            size_a, size_b, middle = size_a * number["scale"], size_b * number["scale"], 0.5
        a = a - low_a - middle * wide - number["across"]
        b = b - low_b - middle * high - number["up"]
        angle = np.radians(number["turn"])
        u, v = a * np.cos(angle) + b * np.sin(angle), b * np.cos(angle) - a * np.sin(angle)
        u, v = (-u if mirror == 'left to right' else u), (-v if mirror == 'top to bottom' else v)
        u, v = middle + u / np.maximum(size_a, 1e-12), middle + v / np.maximum(size_b, 1e-12)
        if repeat:                               # whole images less, the same drawing: near zero, without steps
            u, v = u - np.floor(u.min(axis=1, keepdims=True)), v - np.floor(v.min(axis=1, keepdims=True))
        places_ = np.stack([u, v], axis=-1)
        if faces != 'all faces' or (by_net and net.bare is not None):
            wanted = np.broadcast_to(~net.bare, (len(elements), len(kind.faces))) if by_net else \
                _wanted(elements, kind.faces, faces, front)
            some = not bool(wanted.all())
            if some:
                if not corners:
                    places_, corners = places_[:, np.concatenate([np.asarray(f) for f in kind.faces])], True
                places_[~np.repeat(wanted, [len(f) for f in kind.faces], axis=1)] = BARE
        if corners:
            uv = np.full((len(everything), places_.shape[1], 2), 0.5, dtype=np.float32)
        uv[there] = places_
    out = Data(geometry.values, geometry.levels, name, geometry.variables, geometry.starts, geometry.kind,
               geometry.holes)
    for extra in ("one_sided", "shade", "net"):
        if hasattr(geometry, extra):
            setattr(out, extra, getattr(geometry, extra))
    if net is not None:
        out.net = net                            # (the template of what is seen, the same one)
    margin = not repeat and bool((uv < -1e-4).any() or (uv > 1 + 1e-4).any())
    out.picture = Picture(str(images.resolve(str(file).strip()).resolve()), uv.reshape(*lead, uv.shape[-2], 2),
                          margin, repeat, corners, some)
    return out


def _flat(points: np.ndarray) -> bool:
    """Whether some points are all on one plane."""
    spread = np.linalg.svd(points - points.mean(axis=0), compute_uv=False)
    return bool(spread[2] <= 1e-6 * max(spread[0], 1e-12))


def carry(out: Data, source) -> Data:
    """The image of `source` on `out`, which are the same pieces moved (it may have more levels: copies of them), and the
    flat net it brings."""
    picture, net = getattr(source, "picture", None), getattr(source, "net", None)
    if (picture is None and net is None) or out is source or out.kind != source.kind or not set(source.levels) <= set(out.levels):
        return out
    sizes = dict(zip(out.levels, out.values.shape))
    if any(sizes[n] != s for n, s in zip(source.levels, source.values.shape)) \
            or out.values.shape[-2] != source.values.shape[-2]:
        return out
    # Its levels in the order of `out`, and one more place for each new level.
    order = [source.levels.index(n) for n in out.levels if n in source.levels]

    def copied(places: np.ndarray) -> np.ndarray:
        places = places.transpose(*order, len(order), len(order) + 1)
        places = places.reshape(*(sizes[n] if n in source.levels else 1 for n in out.levels), *places.shape[-2:])
        return np.broadcast_to(places, (*out.values.shape[:-2], *places.shape[-2:]))
    if picture is not None:
        out.picture = replace(picture, uv=copied(picture.uv))
    if net is not None:
        out.net = replace(net, corners=copied(net.corners))
    return out


def places(data: Data) -> np.ndarray:
    """The place in the image of each vertex drawn (n × 2), in the order the view draws them; if it goes by the corners
    of the faces, that of each corner, in the order of its faces (those of the same number of sides together)."""
    picture = data.picture
    uv = np.asarray(picture.uv[data.mask] if data.levels else picture.uv[None], dtype=np.float32)
    if not picture.corners:
        return uv.reshape(-1, 2)
    if data.kind.polygon:
        from .geometry import real_corners
        vertices = np.asarray(data.values[data.mask] if data.levels else data.values[None], dtype=float)
        found = [uv[i, [place for place, _ in face]] for i, piece in enumerate(vertices)
                 for face in real_corners(data.kind, piece)]
        return np.concatenate(found) if found else np.zeros((0, 2), np.float32)
    lengths = [len(f) for f in data.kind.faces]
    starts = np.r_[0, np.cumsum(lengths)]
    return np.concatenate([uv[:, np.concatenate([np.arange(starts[i], starts[i] + k)
                                                 for i, n in enumerate(lengths) if n == k])].reshape(-1, 2)
                           for k in sorted(set(lengths))])
