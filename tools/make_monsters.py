"""Renders the monsters in monster_models.py for the game, in assets/monsters.

Needs Python with bpy (Blender), numpy, scipy, scikit-image and Pillow.
Run: python make_monsters.py [monster ...]      Without names it makes them all. It uses all processor cores.

Each monster gets three sheets with 8 rows, in the order of the characters' sheets: _walk (standing, then one cycle of
walking), _attack (one blow, which lands 40% of the way through) and _die (from the last hit to lying on the ground).
"""
import math, os, sys, tempfile
from multiprocessing import get_context
import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "monsters")
UNIT = 64 * math.sqrt(2)         # pixels per tile
# Columns, width, height, and how far the feet are above the bottom. The same numbers are in data/monsters.json.
SHEETS = {"walk": (11, 192, 200, 32), "attack": (10, 256, 248, 53), "die": (9, 296, 280, 96)}
SIZE = 4 / 3                     # how much larger than modelled they are drawn, to match the characters' height
LARGER, SAMPLES = 2, 14
BRIGHT = {"shambler": 1.5, "skeleton": 1.2, "ghost": 1.5}


def column(job):
    """One pose from eight sides."""
    who, sheet, col = job
    import bpy
    from mathutils import Matrix, Vector
    import monster_models
    from character_parts import to_blender
    from make_camp_art import scene
    columns, w, h, feet = SHEETS[sheet]
    name, t = sheet, col / (columns - 1)
    if sheet == "walk":
        name, t = ("stand", 0.0) if col == 0 else ("walk", (col - 1) / (columns - 1))
    elif sheet == "attack":
        t = (col + .5) / columns
    s = scene()
    s.render.threads_mode, s.render.threads, s.cycles.samples = "FIXED", 1, SAMPLES
    c = math.cos(math.radians(30)) / math.sqrt(2)
    back, side = Vector((c, -c, .5)), Vector((1, 1, 0)).normalized()
    up = back.cross(side)
    for o in to_blender(monster_models.meshes(who, name, t)):
        for row in range(8):
            copy = bpy.data.objects.new("body", o.data)
            s.collection.objects.link(copy)
            spot = side * ((row - 3.5) * w / (UNIT * SIZE)) + up * ((feet - h / 2) / (UNIT * SIZE)) + back * (row * 7 - 25)
            copy.matrix_world = Matrix.Translation(spot) @ Matrix.Rotation(math.radians(45 - 45 * row), 4, "Z")
        bpy.data.objects.remove(o)
    cam = s.camera
    cam.matrix_world = Matrix((side, up, back)).transposed().to_4x4()
    cam.location = back * 100
    cam.data.ortho_scale, cam.data.clip_end = w * 8 / (UNIT * SIZE), 500
    s.render.resolution_x, s.render.resolution_y = w * 8 * LARGER, h * LARGER
    s.render.filepath = os.path.join(tempfile.gettempdir(), "monster_%d.png" % os.getpid())
    bpy.ops.render.render(write_still=True)
    a = np.asarray(Image.open(s.render.filepath).convert("RGBA"), float) / 255
    a[..., :3] *= a[..., 3:]
    a = a.reshape(h, LARGER, w * 8, LARGER, 4).mean((1, 3))
    a[..., :3] /= np.maximum(a[..., 3:], 1e-4)
    return job, finish(a, who, sheet, t, w, h, feet)


def finish(a, who, sheet, t, w, h, feet):
    from make_camp_art import old_school
    a = a.copy()
    a[..., :3] = np.clip(a[..., :3] * BRIGHT[who], 0, 1)
    a = old_school(a).astype(float)
    y, x = np.mgrid[0:h, 0:w * 8] + .5
    x = x % w - w / 2
    top = np.clip((a[..., 3:] - 60) / 130, 0, 1)
    if who == "ghost":                                   # cold, see-through, and gone towards the ground
        grey = a[..., :3].mean(-1, keepdims=True)
        a[..., :3] = (grey * .75 + a[..., :3] * .25) * [.80, .88, .93] + 4
        high = np.clip(((h - feet) - y + 6 * SIZE) / (50 * SIZE), 0, 1)[..., None]
        top = top * (.26 + .56 * np.clip(grey / 90, 0, 1)) * high ** .8
        if sheet == "die":
            from make_camp_art import noise2
            n = noise2(256, 70, 3)[y.astype(int) % 256, (x.astype(int) + 128) % 256][..., None]
            top = top * np.clip((n * .35 + 1.25 - 2.1 * t) * 2.2, 0, 1)
        shade = .16 * (1 - (t if sheet == "die" else 0))
    else:
        shade = .42 if sheet != "die" else .42 - .10 * t
    wide = 1 + (.5 * t if sheet == "die" else 0)
    dx, dy = (x + 5 * SIZE) / (33 * SIZE) / wide, (y - (h - feet)) / (15 * SIZE) / wide
    under = (np.clip(1.25 - 1.25 * (dx * dx + dy * dy), 0, 1) ** .8 * shade)[..., None]
    alpha = top + under * (1 - top)
    rgb = a[..., :3] * top / np.maximum(alpha, 1e-4)
    out = np.clip(np.concatenate([rgb, alpha * 255], -1), 0, 255).astype(np.uint8)
    out[out[..., 3] < 3] = 0
    return out


def main(names, sheets=SHEETS, columns=None):
    from monster_models import MONSTERS
    jobs = [(m, s, c) for m in MONSTERS if m in names or not names for s in sheets for c in range(SHEETS[s][0]) if columns is None or c in columns]
    made = {}
    with get_context("spawn").Pool(os.cpu_count()) as pool:
        for (who, sheet, col), a in pool.imap_unordered(column, jobs, chunksize=5 if columns is None else 1):
            n, w, h, _ = SHEETS[sheet]
            full = made.setdefault(who + "_" + sheet, np.zeros((h * 8, w * n, 4), np.uint8))
            for row in range(8):
                full[row * h:(row + 1) * h, col * w:(col + 1) * w] = a[:, row * w:(row + 1) * w]
            print(who, sheet, col, flush=True)
    return made


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, image in main(sys.argv[1:]).items():
        Image.fromarray(image).save(os.path.join(OUT, name + ".png"), optimize=True)
