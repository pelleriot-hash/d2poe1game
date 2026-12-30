"""Renders the characters for the game, in assets/characters/<class>, and the weapons in their hands.

Needs Python with bpy (Blender), numpy, scipy, scikit-image and Pillow.
Run: python make_characters.py [class ...] [one_handed | two_handed] [body | weapons]
Without names it makes everything, which takes a while. It uses all processor cores.

Each class gets four sheets: walk, attack, two_handed_walk and two_handed_attack. Each weapon in
make_weapon_art.py gets a walk and an attack sheet per class, because the bodies differ and hide
different parts of it. See "Characters" in README.md for the layout.
"""
import math, os, sys, tempfile
from multiprocessing import get_context
import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "characters")
UNIT = 64 * math.sqrt(2)         # pixels per tile
FEET = 24                        # they are this far above the bottom of a frame
SIZES = {"one_handed": ((160, 160), (208, 192)), "two_handed": ((192, 176), (272, 224))}
COARSE = 2.0                     # the models have less detail than in the menu
LARGER, SAMPLES = 2, 14
BRIGHT = 1.45                    # they stand out a little from the ground


def frames(style):
    """Every column of the walking and the attack sheet: sheet, column, pose, time."""
    end = "" if style == "one_handed" else "_two_handed"
    walk = [(0, 0, "stand" + end, 0.0)] + [(0, i + 1, "run" + end, i / 12) for i in range(12)]
    return walk + [(1, i, "attack" + end, (i + .5) / 10) for i in range(10)]


def column(job):
    """One pose from eight sides, as one picture for the body and one for each weapon."""
    class_id, style, sheet, col, name, t, body, weapons = job
    import bpy
    from mathutils import Matrix, Vector
    import characters, game_poses
    from make_camp_art import scene
    s = scene()
    s.render.threads_mode, s.render.threads = "FIXED", 1
    s.cycles.samples = SAMPLES
    w, h = SIZES[style][sheet]
    meshes, bones = characters.meshes(class_id, name, t, COARSE)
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
    if weapons:
        import make_weapon_art as armoury
        for o in bodies:
            o.is_holdout = True
            o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
        grip, along, flat, _ = game_poses.held(name, t)
        palm = characters.grip(class_id, bones, COARSE)
        z = Vector(along).normalized()
        n = Vector(flat)
        n = (n - n.dot(z) * z).normalized()
        hand = Matrix.Translation(Vector(palm)) @ Matrix((n.cross(z), n, z)).transposed().to_4x4()
        for item in weapons:
            weapon, _ = armoury.model(item)
            copies = [weapon] + [bpy.data.objects.new(item, weapon.data) for _ in range(7)]
            for o, m in zip(copies, places):
                if o is not weapon:
                    s.collection.objects.link(o)
                o.matrix_world = m @ hand
            out[item] = shoot()
            for o in copies:
                bpy.data.objects.remove(o)
    return job, out


def shadow(w, h):
    """A soft shadow under the feet."""
    y, x = np.mgrid[0:h, 0:w] + .5
    x, y = (x - w / 2 + 5) / 33, (y - (h - FEET)) / 15
    return np.clip(1.25 - 1.25 * (x * x + y * y), 0, 1) ** .8 * .42


def finish(a, w, h, body):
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
    under = np.tile(shadow(w, h), (1, 8))[..., None]
    alpha = top + under * (1 - top)
    rgb = a[..., :3] * top / np.maximum(alpha, 1e-4)
    return np.clip(np.concatenate([rgb, alpha * 255], -1), 0, 255).astype(np.uint8)


def main(names):
    from class_models import CLASSES
    armoury = {"great_axe": "two_handed", "short_sword": "one_handed"}
    ids = [c for c in CLASSES if c in names] or list(CLASSES)
    styles = [s for s in SIZES if s in names] or list(SIZES)
    body, held = "weapons" not in names, "body" not in names
    jobs = [(c, style, sheet, col, name, t, body, [i for i, k in armoury.items() if k == style and held])
            for c in ids for style in styles for sheet, col, name, t in frames(style)]
    sheets = {}
    # The cloth of a run or a swing is simulated once per process, so neighbours go to the same one.
    with get_context("spawn").Pool(os.cpu_count()) as pool:
        for job, out in pool.imap_unordered(column, jobs, chunksize=6):
            c, style, sheet, col = job[:4]
            w, h = SIZES[style][sheet]
            for what, a in out.items():
                action = ("walk", "attack")[sheet]
                name = (("two_handed_" if style == "two_handed" else "") if what == "body" else what + "_") + action
                key = c + "/" + name
                if key not in sheets:
                    sheets[key] = np.zeros((h * 8, w * (13, 10)[sheet], 4), np.uint8)
                a = finish(a, w, h, what == "body")
                for row in range(8):
                    sheets[key][row * h:(row + 1) * h, col * w:(col + 1) * w] = a[:, row * w:(row + 1) * w]
            print(c, style, action, col, flush=True)
    for key, a in sheets.items():
        path = os.path.join(OUT, key + ".png")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        Image.fromarray(a).save(path, optimize=True)


if __name__ == "__main__":
    main(sys.argv[1:])
