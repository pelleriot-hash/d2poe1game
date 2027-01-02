"""Renders the weapons for the inventory and for the characters' hands.

WB's rule: a weapon in the inventory looks the same as in the hand. So each weapon is one
Blender model, in tools/weapons, and both pictures are made from it. See docs/art_style.md.

Needs Python with bpy (Blender), numpy, scipy, scikit-image and Pillow.
Run: python make_weapon_art.py [weapon or type ...] [icon | hand]
Without names it makes everything, which takes hours. The images go to assets/weapons.
`python make_weapon_art.py look file.png [weapon or type ...]` puts quick icons in one picture instead.

<id>.png is the icon. <id>_hand.png is the weapon in the hand, for all characters: 8 rows for the
facings, and 11 columns, first as it is carried and then the 10 frames of a swing. The hand is in the
middle of each cell. Its alpha channel isn't how solid the weapon is but how near: 0 is nothing there,
else 128 + 127 for every tile it is nearer to the camera than the hand. The game compares that with the
depth sheets of the characters, to hide what is behind the body.
"""
import math, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import bpy
import numpy as np
from mathutils import Matrix, Vector as V
from PIL import Image, ImageFilter
from scipy.ndimage import grey_dilation

import item_look
import make_placeholders as mannequin
import weapons
from make_camp_art import grim
from weapon_parts import Materials

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "weapons")
UNIT = 64 * math.sqrt(2)         # pixels per tile edge
CELL = 64                        # pixels per space in the bag
LEAN, TILT, YAW = 10, 30, -28    # how a weapon lies in the bag, in degrees
STRETCH = 1.2                    # and how much taller than wide it is drawn
WEAPONS = weapons.load()


def lamp(kind, towards, energy, size, colour):
    data = bpy.data.lights.new("lamp", kind); data.energy, data.color = energy, colour
    if kind == "SUN":
        data.angle = size
    o = bpy.data.objects.new("lamp", data); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = V(towards).to_track_quat("Z", "Y").to_euler()


SLIM = .6                        # how thick hafts and grips are against how they were first modelled


def slim(part):
    """Thins what is round and close around the long axis: hafts, grips, their wrapping and rings. Blades,
    heads and guards are wider or flat, and stay as they are."""
    m = part.matrix_world
    p = np.array([m @ v.co for v in part.data.vertices])
    low, high = p.min(0), p.max(0)
    size, middle = high - low, (high + low) / 2
    if np.abs(p[:, :2]).max() > .04 or np.abs(middle[:2]).max() > .006 or size[1] < .7 * size[0]:
        return
    cap = high[2] < .07                           # a pommel keeps more of its weight
    part.data.transform(m.inverted() @ Matrix.Diagonal((.8 if cap else SLIM,) * 2 + (1, 1)) @ m)


def model(name):
    """Adds a weapon to the current scene, as one mesh with the grip at the origin.

    The head or blade points along +z and the cutting edge along +x, in tiles. Returns the
    object and how it is held: "style", and "cells", its size in the bag. With shown=0 its edge points right there. Other tools can use this too.
    """
    scene = bpy.context.scene
    before = set(scene.objects)
    build, about = WEAPONS[name]
    build(Materials())
    parts = [o for o in scene.objects if o not in before]
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[-1]
    bpy.ops.object.convert(target="MESH")
    bpy.context.view_layer.update()
    for o in bpy.context.selected_objects:
        if about.get("slim", True):                   # newer models have their true thickness
            slim(o)
    bpy.ops.object.join()
    weapon = bpy.context.object
    bpy.ops.object.transform_apply()
    weapon.data.transform(Matrix.Translation((0, 0, -about["grip"] / 1000)))
    if about.get("front") == -1:                      # one-sided details were modelled on -y; the picture looks from +y
        weapon.data.transform(Matrix.Scale(-1, 4, (0, 1, 0))); weapon.data.flip_normals()
    weapon.name = name
    return weapon, about


def setup(name):
    """An empty scene with only the weapon in it."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    weapon, about = model(name)
    scene.render.engine = "CYCLES"; scene.cycles.device = "CPU"
    scene.render.threads_mode, scene.render.threads = "FIXED", 1
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("world"); scene.world.use_nodes = True
    return scene, weapon, about


def sky(colour, strength):
    n = bpy.context.scene.world.node_tree.nodes["Background"]
    n.inputs[0].default_value, n.inputs[1].default_value = (*colour, 1), strength


def photo(scene, w, h, unit, back, up, samples, larger):
    """Renders w x h pixels, first `larger` times as big, looking along -back, with the origin in the middle."""
    camera = bpy.data.cameras.new("camera"); camera.type = "ORTHO"; camera.ortho_scale = max(w, h) / unit
    camera.clip_end = 5000
    eye = bpy.data.objects.new("camera", camera); scene.collection.objects.link(eye); scene.camera = eye
    back, up = V(back).normalized(), V(up).normalized()
    side = up.cross(back)
    eye.matrix_world = Matrix((side, up, back)).transposed().to_4x4()
    eye.location = back * 1000
    scene.render.resolution_x, scene.render.resolution_y = w * larger, h * larger
    scene.cycles.samples = samples
    path = os.path.join(tempfile.mkdtemp(), "photo.png")
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return Image.open(path).convert("RGBa").resize((w, h), Image.LANCZOS).convert("RGBA")


def save(im, name, light, threshold, folder=OUT, near=None):
    """The dark tone, grain and hard edges the whole game has. With near, the alpha channel holds that."""
    a = np.array(im.filter(ImageFilter.UnsharpMask(.8, 70, 0))).astype(float)
    a[..., :3] = grim(a[..., :3] / 255 * light) * 255
    a[..., :3] = np.round(a[..., :3] / 5) * 5
    a[..., 3] = np.where(a[..., 3] > threshold, 255, 0)
    if near is not None:
        a[..., 3] = np.where((a[..., 3] > 0) & (near > -8), np.clip(np.round(128 + 127 * near), 1, 255), 0)
    a[a[..., 3] == 0] = 0
    os.makedirs(folder, exist_ok=True)
    Image.fromarray(np.clip(a, 0, 255).astype("uint8")).save(os.path.join(folder, name + ".png"), optimize=True)


def points(o):
    p = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", p)
    return p.reshape(-1, 3)


def icon(name, folder=OUT, samples=40):
    """The weapon as it lies in the bag: leaning, turned a little to the side and seen from slightly above."""
    scene, weapon, about = setup(name)
    w, h = about["cells"][0] * CELL, about["cells"][1] * CELL
    p = points(weapon)
    low, high = p.min(0), p.max(0)
    turn = Matrix.Rotation(math.radians(-LEAN), 3, "Y") @ Matrix.Rotation(math.radians(TILT), 3, "X") @ Matrix.Rotation(math.radians(about.get("shown", 180) + YAW), 3, "Z")
    turn = np.array(turn)
    middle = turn @ ((low + high) / 2)
    q = p @ turn.T - middle
    far = 1.9 * (high[2] - low[2])
    weapon.matrix_world = Matrix.Translation(V(-middle)) @ Matrix(turn.tolist()).to_4x4()
    # A camera with perspective, far away, framed tightly around the weapon.
    seen = q[:, ::2] / (q[:, 1:2] + far)
    low, high = seen.min(0), seen.max(0)
    step = max((high[0] - low[0]) / (w * .95), (high[1] - low[1]) / (h / STRETCH * .97))     # per pixel
    camera = bpy.data.cameras.new("camera"); camera.sensor_fit, camera.sensor_width = "HORIZONTAL", 36
    camera.lens = 36 / (step * w)
    camera.shift_x, camera.shift_y = (low + high) / 2 / (step * w)
    eye = bpy.data.objects.new("camera", camera); scene.collection.objects.link(eye); scene.camera = eye
    eye.location, eye.rotation_euler = (0, -far, 0), (math.pi / 2, 0, 0)
    item_look.lights(scene, (0, 0, 0), h)
    scene.render.resolution_x, scene.render.resolution_y = w * 3, round(h * 3 / STRETCH)
    scene.cycles.samples = samples
    path = os.path.join(tempfile.mkdtemp(), "icon.png")
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    os.makedirs(folder, exist_ok=True)
    item_look.finish(Image.open(path), w, h).save(os.path.join(folder, name + ".png"), optimize=True)


def nearness(scene, w, h, back, larger):
    """How far each pixel is towards the camera, in tiles. The nearest place in a pixel counts."""
    m = bpy.data.materials.new("nearness"); m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    place, copy, off, dot, value, glow = (n.new("ShaderNode" + k) for k in ("NewGeometry", "ObjectInfo", "VectorMath", "VectorMath", "Math", "Emission"))
    off.operation, dot.operation, value.operation = "SUBTRACT", "DOT_PRODUCT", "MULTIPLY_ADD"
    link(place.outputs["Position"], off.inputs[0]); link(copy.outputs["Location"], off.inputs[1]); link(off.outputs[0], dot.inputs[0])
    dot.inputs[1].default_value = back
    link(dot.outputs["Value"], value.inputs[0])
    value.inputs[1].default_value, value.inputs[2].default_value = .25, .5
    link(value.outputs[0], glow.inputs["Color"])
    link(glow.outputs[0], next(x for x in n if x.type == "OUTPUT_MATERIAL").inputs["Surface"])
    r = scene.render
    scene.cycles.samples, scene.cycles.filter_width, r.image_settings.color_depth = 1, .01, "16"
    scene.view_settings.view_transform = "Raw"
    scene.view_layers[0].material_override = m
    r.filepath = os.path.join(tempfile.mkdtemp(), "nearness.png")
    bpy.ops.render.render(write_still=True)
    from skimage.io import imread
    a = imread(r.filepath).astype(float) / 65535
    near = np.where(a[..., 3] > .5, a[..., 0] * 4 - 2, -9)
    return near.reshape(h, larger, w, larger).max((1, 3))


def hand(name):
    """All frames in one picture: every pose stands in its own place in front of the camera."""
    scene, weapon, about = setup(name)
    still, swing = mannequin.frames(about["style"])
    columns = 1 + mannequin.SWING_FRAMES
    # The game's camera. Its y runs to the lower left of the screen, so Blender's is mirrored.
    blender = lambda p: V((p[0], -p[1], p[2]))
    c = math.cos(math.radians(30)) / math.sqrt(2)
    back, side = V((c, -c, .5)), V((1, 1, 0)).normalized()
    up = back.cross(side)
    far = np.linalg.norm(points(weapon), axis=1).max()
    copies = []
    for row in range(8):
        poses = still[row * (mannequin.FRAMES + 1):][:1] + swing[row * mannequin.SWING_FRAMES:][:mannequin.SWING_FRAMES]
        for col, args in enumerate(poses):
            _, _, along, flat = mannequin.pose(*args)
            z = blender(along).normalized()
            n = blender(flat); n = (n - n.dot(z) * z).normalized()
            copy = bpy.data.objects.new("weapon", weapon.data); scene.collection.objects.link(copy)
            copies.append((row, col, copy, Matrix((n.cross(z), n, z)).transposed()))
    corners = points(weapon)
    reach = max(np.abs((corners @ np.array(m).T) @ np.array([side, up]).T).max() for _, _, _, m in copies)
    cell = 2 * math.ceil(reach * UNIT + 2)
    w, h = columns * cell, 8 * cell
    for i, (row, col, copy, m) in enumerate(copies):
        # Each has its own distance from the camera, which can't be seen but keeps shadows of others off it.
        place = side * (((col + .5) * cell - w / 2) / UNIT) + up * ((h / 2 - (row + .5) * cell) / UNIT) + back * (far * 3 * ((i * 37) % 88 - 44))
        copy.matrix_world = Matrix.Translation(place) @ m.to_4x4()
    weapon.hide_render = True
    # The camp's sun and sky.
    lamp("SUN", (.62, .30, .72), 4.2, math.radians(3), (1, .93, .82))
    sky((.62, .72, .85), .9)
    picture = photo(scene, w, h, UNIT, back, up, 12, 2)
    near = nearness(scene, w, h, back, 2)
    for _ in range(2):                                   # edges that only the finer picture caught
        near = np.where(near < -8, grey_dilation(near, 3), near)
    save(picture, name + "_hand", 1.35, 100, near=near)


def look(path, names):
    """Quick icons side by side on the dark blue of the inventory."""
    folder = tempfile.mkdtemp()
    run([("icon", n, folder) for n in names])
    pictures = [Image.open(os.path.join(folder, n + ".png")) for n in names]
    rows, x, y, tall = [], 8, 8, 0
    for im in pictures:
        if x + im.width > 1500:
            x, y, tall = 8, y + tall + 12, 0
        rows.append((im, x, y)); x += im.width + 14; tall = max(tall, im.height)
    sheet = Image.new("RGB", (max(x + im.width for im, x, _ in rows) + 8, y + tall + 8), (24, 26, 36))
    for im, x, y in rows:
        sheet.paste(im, (x, y), im)
    sheet.save(path)


def run(jobs):
    """One weapon per processor core, each in a fresh Blender."""
    def one(job):
        done = subprocess.run([sys.executable, os.path.abspath(__file__), "one", *job], capture_output=True, text=True)
        print(job[0], job[1], "done" if done.returncode == 0 else "FAILED\n" + done.stderr[-1500:], file=sys.stderr, flush=True)
        return done.returncode
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        if any(list(pool.map(one, jobs))):
            sys.exit("Some weapons failed.")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["one"]:                              # what run() starts
        _, what, name, *folder = args
        if what == "icon":
            icon(name, *(folder and (folder[0], 14)))
        else:
            hand(name)
        sys.exit()
    path = args.pop(1) if args[:1] == ["look"] else None
    known = {*WEAPONS, *(a["kind"] for _, a in WEAPONS.values()), "icon", "hand", "look"}
    if set(args) - known:
        sys.exit("No such weapon: " + ", ".join(set(args) - known))
    names = [n for n, (_, a) in WEAPONS.items() if n in args or a["kind"] in args] or list(WEAPONS)
    if path:
        look(path, names)
    else:
        run([(what, n) for n in names for what in ("icon", "hand") if what in args or not {"icon", "hand"} & set(args)])
