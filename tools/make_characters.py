"""Renders the characters for the game, in assets/characters/<class>, and the weapons in their hands.

Needs Python with bpy (Blender), numpy, scipy, scikit-image and Pillow.
Run: python make_characters.py [class ...] [one_handed | two_handed] [body | weapons | weapon ...] [walk | stroll | attack | idle]
Without names it makes everything, which takes a while. It uses all processor cores.

Each class gets four sheets: walk, attack, two_handed_walk and two_handed_attack. Each weapon in
make_weapon_art.py gets a walk and an attack sheet per class, because each class holds it in another way. Beside
each sheet is a _depth sheet, see depth(), by which the game hides what is behind the body. hands.json says where the
palms are in every frame: x and y in pixels from its top left, and the depth in tiles. See "Characters" in README.md for the layout.
"""
import json, math, os, sys, tempfile
from multiprocessing import get_context
import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "characters")
UNIT = 64 * math.sqrt(2)         # pixels per tile
FEET = 24                        # they are this far above the bottom of a frame
SIZES = {"one_handed": ((160, 160), (208, 192)), "two_handed": ((192, 176), (272, 224))}
COARSE = 2.0                     # the models have less detail than in the menu
LARGER, SAMPLES = 2, 14
MIDDLE = .3                      # how much nearer the camera a point 0.6 above the feet is than the feet
BRIGHT = 1.45                    # they stand out a little from the ground
# How much bigger they are drawn in the world than their weapons. The classes that aren't rebuilt yet have 1.
SHARED = "nobleman"             # whose pictures of weapons other bodies use
WORLD = {"northborn": 1.25, "outcast": 1.25}


def size(class_id, style, sheet):
    """One frame, which grows with the character. WORLD and STATURE decide by how much."""
    from characters import STATURE
    grow = WORLD.get(class_id, 1.0) * max(STATURE.get(class_id, (1.0, 1.0)))
    return tuple(8 * math.ceil(side * grow / 8) for side in SIZES[style][sheet])


# Columns of each sheet. A class that plays recorded movements also has a "stroll" sheet, for walking
# rather than running, and smoother ones. They must match its entry in data/classes.json.
PLAIN = {"walk": 13, "attack": 10}
SMOOTH = {"walk": 17, "stroll": 21, "attack": 16, "idle": 24}      # "idle" is standing and breathing


def columns(class_id):
    from characters import RECORDED
    return SMOOTH if class_id in RECORDED else PLAIN


def frames(class_id, style):
    """Every column of the sheets: sheet, column, pose, time."""
    end = "" if style == "one_handed" else "_two_handed"
    out = []
    for action, count in columns(class_id).items():
        if action == "idle":
            out += [(action, i, "stand" + end, i / count) for i in range(count)]
        elif action == "attack":
            out += [(action, i, "attack" + end, (i + .5) / count) for i in range(count)]
        else:
            move = "walk" if action == "stroll" else "run"
            out += [(action, 0, "stand" + end, 0.0)]
            out += [(action, i + 1, move + end, i / (count - 1)) for i in range(count - 1)]
    return out


def column(job):
    """One pose from eight sides, as one picture for the body and one for each weapon."""
    class_id, style, sheet, col, name, t, body, weapons = job
    import bpy
    from mathutils import Matrix, Vector
    import characters, game_poses
    from character_rig import held_axis
    from make_camp_art import scene
    s = scene()
    s.render.threads_mode, s.render.threads = "FIXED", 1
    s.cycles.samples = SAMPLES
    w, h = size(class_id, style, int(sheet == "attack"))
    if body or class_id not in characters.RECORDED:
        meshes, bones = characters.meshes(class_id, name, t, COARSE)
    else:                                                # for what is held only the hands matter
        meshes, bones = [], characters.actor(class_id, COARSE).bones(name, t)[1]
    grow = WORLD.get(class_id, 1.0)
    meshes = [(p * grow, *rest) for p, *rest in meshes]
    objects = characters.to_blender(meshes)
    c = math.cos(math.radians(30)) / math.sqrt(2)
    back, side = Vector((c, -c, .5)), Vector((1, 1, 0)).normalized()
    up = back.cross(side)
    # The eight stand side by side. Each has its own distance from the camera, so no shadow reaches another.
    places = []
    for row in range(8):
        turn = Matrix.Rotation(math.radians(45 - 45 * row), 4, "Z")
        spot = side * ((row - 3.5) * w / UNIT) + up * ((FEET - h / 2) / UNIT) + back * (row * 7 - 25)
        places.append(Matrix.Translation(spot) @ turn)
    bodies = []
    for o in objects:
        for m in places:
            copy = bpy.data.objects.new("body", o.data)
            s.collection.objects.link(copy)
            copy.matrix_world = m
            bodies.append(copy)
        bpy.data.objects.remove(o)
    cam = s.camera
    cam.matrix_world = Matrix((side, up, back)).transposed().to_4x4()
    cam.location = back * 100
    cam.data.ortho_scale, cam.data.clip_end = w * 8 / UNIT, 500
    s.render.resolution_x, s.render.resolution_y = w * 8 * LARGER, h * LARGER

    def shoot():
        path = os.path.join(tempfile.gettempdir(), "character_%d.png" % os.getpid())
        s.render.filepath = path
        bpy.ops.render.render(write_still=True)
        a = np.asarray(Image.open(path).convert("RGBA"), float) / 255
        a[..., :3] *= a[..., 3:]
        a = a.reshape(h, LARGER, w * 8, LARGER, 4).mean((1, 3))
        a[..., :3] /= np.maximum(a[..., 3:], 1e-4)
        return a
    out = {}
    if body:
        out["body"] = shoot()
        out["depth"] = depth(s, w, h, back)
        flat_up, flat_side = np.array(up), np.array(side)
        for hand in "RL":
            palm = Vector(characters.grip(class_id, bones, COARSE, hand) * grow)
            spots = [np.array(Matrix.Rotation(math.radians(45 - 45 * row), 4, "Z") @ palm) for row in range(8)]
            out["hand" + hand] = [[round(w / 2 + float(p @ flat_side) * UNIT, 1), round(h - FEET - float(p @ flat_up) * UNIT, 1),
                                   round(float(p @ np.array(back)) - MIDDLE, 3)] for p in spots]
    if weapons:
        import make_weapon_art as armoury
        # Drawn whole. The game hides what the body, or the armour on it, has in front of it, by their depths.
        for o in bodies:
            bpy.data.objects.remove(o)
        if class_id in characters.RECORDED:
            flat = characters.actor(class_id, COARSE).flat(name, t)
        else:
            _, _, flat, _ = game_poses.held(name, t)
        along = held_axis(bones)
        palm = characters.grip(class_id, bones, COARSE) * grow
        z = Vector(along).normalized()
        n = Vector(flat)
        n = (n - n.dot(z) * z).normalized()
        hand = Matrix.Translation(Vector(palm) + z * characters.FIST_ROOM) @ Matrix((n.cross(z), n, z)).transposed().to_4x4()
        grips = {"": hand}
        if class_id in characters.RECORDED and style == "one_handed":
            # Its other hand does something else, so what is held there has pictures of its own.
            z = Vector(held_axis(bones, "L")).normalized()
            n = Vector((1, 0, 0))
            n = (n - n.dot(z) * z).normalized()
            palm = characters.grip(class_id, bones, COARSE, "L") * grow
            grips["_left"] = Matrix.Translation(Vector(palm) + z * characters.FIST_ROOM) @ Matrix((n.cross(z), n, z)).transposed().to_4x4()
        for item in weapons:
            weapon, _ = armoury.model(item)
            copies = [weapon] + [bpy.data.objects.new(item, weapon.data) for _ in range(7)]
            for o in copies[1:]:
                s.collection.objects.link(o)
            before = Matrix()
            for which, held in grips.items():
                weapon.data.transform(held @ before.inverted())      # in the mesh, so that depth() counts from the feet
                before = held
                for o, m in zip(copies, places):
                    o.matrix_world = m
                out[item + which] = shoot()
                out[item + which + "_depth"] = depth(s, w, h, back)
            for o in copies:
                bpy.data.objects.remove(o)
    return job, out


def depth(s, w, h, back):
    """How near the body is to the camera in each pixel: 0 is no body, else 128 + 127 for every tile
    it is nearer than the point 0.6 above the feet. Not averaged: the nearest place in a pixel counts."""
    import bpy
    m = bpy.data.materials.new("depth")
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    place, body, off, dot, value, glow = (n.new("ShaderNode" + k) for k in ("NewGeometry", "ObjectInfo", "VectorMath", "VectorMath", "Math", "Emission"))
    off.operation, dot.operation, value.operation = "SUBTRACT", "DOT_PRODUCT", "MULTIPLY_ADD"
    link(place.outputs["Position"], off.inputs[0])
    link(body.outputs["Location"], off.inputs[1])
    link(off.outputs[0], dot.inputs[0])
    dot.inputs[1].default_value = back
    link(dot.outputs["Value"], value.inputs[0])
    value.inputs[1].default_value, value.inputs[2].default_value = 127 / 255, (128 - 127 * MIDDLE) / 255
    link(value.outputs[0], glow.inputs["Color"])
    link(glow.outputs[0], next(x for x in n if x.type == "OUTPUT_MATERIAL").inputs["Surface"])
    r, view = s.render, s.view_layers[0]
    old = s.cycles.samples, s.cycles.filter_width, r.image_settings.color_depth
    s.cycles.samples, s.cycles.filter_width, r.image_settings.color_depth = 1, .01, "16"
    s.view_settings.view_transform = "Raw"
    view.material_override = m
    path = os.path.join(tempfile.gettempdir(), "depth_%d.png" % os.getpid())
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    from skimage.io import imread
    a = imread(path)
    a = a.astype(float) / np.iinfo(a.dtype).max
    view.material_override = None
    s.view_settings.view_transform = "Standard"
    s.cycles.samples, s.cycles.filter_width, r.image_settings.color_depth = old
    v = np.where(a[..., 3] > .5, np.clip(np.round(a[..., 0] * 255), 1, 255), 0)
    return v.reshape(h, LARGER, w * 8, LARGER).max((1, 3)).astype(np.uint8)


def shadow(w, h, grow):
    """A soft shadow under the feet."""
    y, x = np.mgrid[0:h, 0:w] + .5
    x, y = (x - w / 2 + 5) / (33 * grow), (y - (h - FEET)) / (15 * grow)
    return np.clip(1.25 - 1.25 * (x * x + y * y), 0, 1) ** .8 * .42


def finish(a, w, h, body, grow=1.0):
    from make_camp_art import grim, old_school
    if not body:                                         # the same tone as in make_weapon_art.py
        from PIL import ImageFilter
        im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(.8, 70, 0))
        a = np.asarray(im, float)
        a[..., :3] = np.round(grim(a[..., :3] / 255 * 1.35) * 255 / 5) * 5
        a[..., 3] = np.where(a[..., 3] > 100, 255, 0)
        a[a[..., 3] == 0] = 0
        return np.clip(a, 0, 255).astype(np.uint8)
    a = a.copy()
    a[..., :3] = np.clip(a[..., :3] * BRIGHT, 0, 1)
    a = old_school(a).astype(float)
    top = np.clip((a[..., 3:] - 60) / 130, 0, 1)
    under = np.tile(shadow(w, h, grow), (1, 8))[..., None]
    alpha = top + under * (1 - top)
    rgb = a[..., :3] * top / np.maximum(alpha, 1e-4)
    return np.clip(np.concatenate([rgb, alpha * 255], -1), 0, 255).astype(np.uint8)


def main(names):
    from class_models import CLASSES
    armoury = {"great_axe": "two_handed", "iron_sword": "one_handed", "steel_sword": "one_handed", "knights_sword": "one_handed",
               "iron_hatchet": "one_handed", "steel_axe": "one_handed", "battle_axe": "one_handed"}
    asked = {i: k for i, k in armoury.items() if i in names}
    ids = [c for c in CLASSES if c in names] or list(CLASSES)
    styles = [s for s in SIZES if s in names] or list(SIZES)
    body, held = "weapons" not in names and not asked, "body" not in names
    only = [a for a in SMOOTH if a in names] or list(SMOOTH)
    jobs = [(c, style, action, col, name, t, body, [i for i, k in (asked or armoury).items() if k == style and held])
            for c in ids for style in styles for action, col, name, t in frames(c, style) if action in only]
    sheets, depths, hands = {}, {}, {}
    # The cloth of a run or a swing is simulated once per process, so neighbours go to the same one.
    with get_context("spawn").Pool(os.cpu_count()) as pool:
        for job, out in pool.imap_unordered(column, jobs, chunksize=6):
            c, style, action, col = job[:4]
            count = columns(c)[action]
            w, h = size(c, style, int(action == "attack"))
            for what, a in out.items():
                full = ("two_handed_" if style == "two_handed" else "") + action
                if what.startswith("hand"):
                    rows = hands.setdefault(c, {}).setdefault(full, {}).setdefault({"R": "right", "L": "left"}[what[-1]], [[None] * count for _ in range(8)])
                    for row in range(8):
                        rows[row][col] = a[row]
                    continue
                if what.endswith("depth"):
                    held = what[:-len("depth")]          # "" for the body, "iron_sword_" for what it holds
                    d = depths.setdefault(c + "/" + (held + action if held else full) + "_depth", np.zeros((h * 8, w * count), np.uint8))
                    for row in range(8):
                        d[row * h:(row + 1) * h, col * w:(col + 1) * w] = a[:, row * w:(row + 1) * w]
                    continue
                name = (("two_handed_" if style == "two_handed" else "") if what == "body" else what + "_") + action
                key = c + "/" + name
                if key not in sheets:
                    sheets[key] = np.zeros((h * 8, w * count, 4), np.uint8)
                a = finish(a, w, h, what == "body", WORLD.get(c, 1.0))
                for row in range(8):
                    sheets[key][row * h:(row + 1) * h, col * w:(col + 1) * w] = a[:, row * w:(row + 1) * w]
            print(c, style, action, col, flush=True)
    for key, a in [*sheets.items(), *depths.items()]:
        path = os.path.join(OUT, key + ".png")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        Image.fromarray(a).save(path, optimize=True)
        c, name = key.split("/")
        if c == SHARED and name.rsplit("_", 1)[0] in armoury:    # also for classes without pictures of their own
            Image.fromarray(a).save(os.path.join(OUT, "..", "weapons", name + ".png"), optimize=True)
    for c, new in hands.items():
        path = os.path.join(OUT, c, "hands.json")
        every = json.load(open(path)) if os.path.exists(path) else {}
        every.update(new)
        with open(path, "w") as f:
            json.dump(every, f, separators=(",", ":"), sort_keys=True)


if __name__ == "__main__":
    main(sys.argv[1:])
