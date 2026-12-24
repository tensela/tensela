"""The image of the faces, taken to Blender and to OBJ (nodes: Image on faces)."""

import json
import subprocess

import numpy as np
import pytest
from PIL import Image

from tensela.connectors.blender import export_blend, find_blender, prepare
from tensela.connectors import textures
from tensela.connectors.obj import export_obj
from tensela.data import ShapeError
from tensela.geometry import box
from tensela.pictures import lay

RED, GREEN, BLUE, YELLOW = (200, 40, 40), (40, 160, 60), (40, 70, 190), (240, 200, 40)


@pytest.fixture
def four(tmp_path):
    """Twice as wide as high: red and green above, blue and yellow below."""
    a = np.zeros((40, 80, 3), np.uint8)
    a[:20, :40], a[:20, 40:], a[20:, :40], a[20:, 40:] = RED, GREEN, BLUE, YELLOW
    Image.fromarray(a).save(tmp_path / "four.png")
    return str(tmp_path / "four.png")


def _read(filepath):
    """The faces of an OBJ: (material, vertices, places or None), and the material file as a dictionary."""
    vertices, places, faces, material = [], [], [], None
    for line in filepath.read_text(encoding="utf-8").splitlines():
        what, *rest = line.split() or [""]
        if what == "v":
            vertices.append([float(x) for x in rest])
        elif what == "vt":
            places.append([float(x) for x in rest])
        elif what == "usemtl":
            material = rest[0]
        elif what == "mtllib":
            library = filepath.with_name(rest[0])
        elif what == "f":
            pairs = [c.split("/") for c in rest]
            faces.append((material, np.array([vertices[int(p[0]) - 1] for p in pairs]),
                          np.array([places[int(p[1]) - 1] for p in pairs]) if len(pairs[0]) > 1 else None))
    materials = {}
    for line in library.read_text(encoding="utf-8").splitlines():
        what, *rest = line.split() or [""]
        if what == "newmtl":
            now = materials[rest[0]] = {}
        elif what in ("Kd", "map_Kd"):
            now[what] = rest
    return faces, materials


def _seen(folder, materials, face, x, z):
    """The colour an OBJ shows at a point of a face on the plane x, z, with an image that is always tiled."""
    material, vertices, places = face
    if places is None:
        return tuple(round(float(c) * 255) for c in materials[material]["Kd"])
    across, up = vertices[:, 0], -vertices[:, 2] if np.ptp(vertices[:, 1]) < 1e-9 else vertices[:, 1]
    fit, *_ = np.linalg.lstsq(np.c_[across, up, np.ones(len(across))], places, rcond=None)
    u, v = np.array([x, z, 1.0]) @ fit
    image = Image.open(folder / materials[material]["map_Kd"][0]).convert("RGB")
    return image.getpixel((int((u % 1) * image.width), int((1 - v % 1) * image.height) % image.height))


def _near(a, b):
    return max(abs(p - q) for p, q in zip(a, b)) <= 4


def _front(faces):
    """The face of a box that looks to the south (in the OBJ, y is up and z looks at the south)."""
    return next(f for f in faces if np.allclose(f[1][:, 2], f[1][:, 2].max()) and np.ptp(f[1][:, 2]) < 1e-9
                and f[1][:, 2].max() > 0.9)


def test_the_obj_takes_the_image_and_its_materials(tmp_path, four):
    data = lay(box(2, 2, 2, name="my box"), four, share="on each piece")
    faces, materials = _read(export_obj(tmp_path / "my house.obj", data))
    assert (tmp_path / "my_house.mtl").exists()
    image = tmp_path / materials[faces[0][0]]["map_Kd"][0]
    assert image.name == "my_house_four.png" and image.read_bytes() == open(four, "rb").read()      # the same file
    front = _front(faces)
    for (x, z), color in {(-0.5, 0.5): RED, (0.5, 0.5): GREEN, (-0.5, -0.5): BLUE, (0.5, -0.5): YELLOW}.items():
        z = z + front[1][:, 1].mean()
        assert _near(_seen(tmp_path, materials, front, x + front[1][:, 0].mean(), z), color)


def test_on_its_edge_it_does_not_take_the_opposite_one(tmp_path, four):
    faces, _ = _read(export_obj(tmp_path / "b.obj", lay(box(2, 2, 2), four, share="on each piece")))
    places = np.concatenate([f[2] for f in faces])
    assert places.min() > 0 and places.max() < 1
    repeated, _ = _read(export_obj(tmp_path / "r.obj", lay(box(2, 2, 2), four, share="repeated", width=0.5)))
    assert np.concatenate([f[2] for f in repeated]).max() > 3           # (this one does tile)


def test_the_margin_goes_in_the_copy_with_the_colour_of_the_piece(tmp_path, four):
    data = lay(box(2, 2, 2), four, share="on each piece", scale=0.5)
    faces, materials = _read(export_obj(tmp_path / "b.obj", data, colors=["#d08030"]))
    front = _front(faces)
    x, z = front[1][:, 0].mean(), front[1][:, 1].mean()
    assert _near(_seen(tmp_path, materials, front, x - 0.9, z + 0.9), (0xd0, 0x80, 0x30))
    assert _near(_seen(tmp_path, materials, front, x - 0.4, z + 0.3), RED)
    assert _near(_seen(tmp_path, materials, front, x + 0.4, z - 0.3), YELLOW)
    places = np.concatenate([f[2] for f in faces])
    assert places.min() >= 0 and places.max() <= 1


def test_the_faces_without_image_have_their_colour(tmp_path, four):
    data = lay(box(2, 2, 2), four, share="repeated", width=1.0, faces="the walls")
    faces, materials = _read(export_obj(tmp_path / "b.obj", data, colors=["#336699"]))
    without = [f for f in faces if f[2] is None]
    assert len(faces) == 6 and len(without) == 2
    assert all(_near(_seen(tmp_path, materials, f, 0, 0), (0x33, 0x66, 0x99)) for f in without)


def test_what_goes_without_image_does_not_take_that_of_another(tmp_path, four):
    data = lay(box(2, 2, 2, name="a"), four)
    faces, materials = _read(export_obj(tmp_path / "b.obj", data, box(1, 1, 1, name="a"), colors=["#ffffff", "#ff0000"]))
    assert len(materials) == 2 and all(f[2] is None and materials[f[0]]["Kd"][0] == "1.0000" for f in faces[6:])


def test_an_obj_without_images_is_only_the_form(tmp_path):
    text = export_obj(tmp_path / "b.obj", box(1, 1, 1), colors=["#ff0000"]).read_text()
    assert "mtl" not in text and [p.name for p in tmp_path.iterdir()] == ["b.obj"]


def test_the_original_is_never_written_over(tmp_path, four):
    """An image with the very name the copy would have, beside the OBJ."""
    image = Image.open(four).convert("RGBA")
    image.putalpha(100)
    image.save(tmp_path / "b_x.png")
    before = (tmp_path / "b_x.png").read_bytes()
    textures.beside(tmp_path / "b_x.png", tmp_path / "b_x", "#ff0000", np.zeros((4, 2)), False)
    assert (tmp_path / "b_x.png").read_bytes() == before


def test_two_images_with_the_same_name_from_two_folders(tmp_path, four):
    (tmp_path / "other").mkdir()
    Image.new("RGB", (10, 10), (1, 2, 3)).save(tmp_path / "other" / "four.png")
    export = export_obj(tmp_path / "b.obj", lay(box(2, 2, 2), four, name="a"),
                        lay(box(2, 2, 2), tmp_path / "other" / "four.png", name="b"),
                        lay(box(2, 2, 2), four, name="c"))
    _, materials = _read(export)
    images = {name: m["map_Kd"][0] for name, m in materials.items()}
    assert images["a"] == images["c"] != images["b"]
    assert Image.open(tmp_path / images["b"]).size == (10, 10)


def test_a_photo_kept_lying_down_is_seen_upright(tmp_path, four):
    from tensela import images
    exif = Image.Exif()
    exif[0x0112] = 6                                     # «turn it a quarter»: as many phones keep them
    Image.open(four).transpose(Image.Transpose.ROTATE_90).save(tmp_path / "phone.jpg", exif=exif, quality=95)
    assert images.read(str(tmp_path / "phone.jpg")).shape[:2] == (40, 80)
    data = lay(box(2, 2, 2), tmp_path / "phone.jpg", share="on each piece")
    faces, materials = _read(export_obj(tmp_path / "b.obj", data))
    copy = Image.open(tmp_path / materials[faces[0][0]]["map_Kd"][0])
    assert copy.size == (80, 40) and copy.getexif().get(0x0112, 1) == 1 and _near(copy.getpixel((10, 5)), RED)


def test_an_image_that_is_gone_is_said(tmp_path, four):
    data = lay(box(1, 1, 1), four)
    (tmp_path / "four.png").unlink()
    with pytest.raises(ShapeError, match="no se puede leer"):
        export_obj(tmp_path / "b.obj", data)
    with pytest.raises(ShapeError, match="no se puede leer"):
        prepare([("b", data, {})], tmp_path)


def test_what_blender_receives(tmp_path, four):
    objects = [("cover", lay(box(2, 2, 2), four, share="on each piece"), {}),
               ("whole", lay(box(2, 2, 2), four, share="on each piece", fit="whole image"), {}),
               ("walls", lay(box(2, 2, 2), four, share="repeated", faces="the walls"), {}),
               ("bare", box(1, 1, 1), {})]
    z = np.load(prepare(objects, tmp_path), allow_pickle=False)
    meta = [o.get("image") for o in json.loads(str(z["meta"]))["objects"]]
    assert [m and (m["outside"], m["over_color"]) for m in meta] == [
        ("EXTEND", False), ("CLIP", True), ("REPEAT", False), None]
    assert z["u0"].shape == (24, 2) and z["b2"].sum() == 2 and np.abs(z["u2"]).max() < 100


def _there_is_blender():
    try:
        return bool(find_blender())
    except ShapeError:
        return False


@pytest.mark.skipif(not _there_is_blender(), reason="Blender no está instalado")
def test_the_blend_keeps_the_image_inside(tmp_path, four):
    objects = [("walls", lay(box(2, 2, 2), four, share="repeated", faces="the walls"), {"color": "#336699"}),
               ("whole", lay(box(2, 2, 2), four, share="on each piece", fit="whole image"), {})]
    filepath = export_blend(tmp_path / "b.blend", objects)
    (tmp_path / "four.png").unlink()
    check = (
        "import bpy, json\n"
        "i = bpy.data.images['four.png']\n"
        "o = {o.name: [len(o.data.materials), [p.material_index for p in o.data.polygons],"
        " max(c for d in o.data.uv_layers[0].data for c in d.uv),"
        " o.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Base Color'].is_linked]"
        " for o in bpy.data.objects}\n"
        "views = {s.shading.type for w in bpy.data.screens for a in w.areas for s in a.spaces if s.type == 'VIEW_3D'}\n"
        "print('JSON', json.dumps([bool(i.packed_file), list(i.size), list(i.pixels[:3]), o, sorted(views)]))"
    )
    output = subprocess.run([find_blender(), "-b", str(filepath), "--python-expr", check],
                            capture_output=True, text=True, timeout=120).stdout
    packed, size, pixel, found, views = json.loads(next(l for l in output.splitlines() if l.startswith("JSON "))[5:])
    assert packed and size == [80, 40] and pixel == pytest.approx([c / 255 for c in BLUE], abs=0.01)
    assert found["walls"][0] == 2 and sum(found["walls"][1]) == 2 and found["walls"][2] > 1.5 and found["walls"][3]
    assert found["whole"][0] == 1 and found["whole"][3]
    assert views == ["MATERIAL"]
