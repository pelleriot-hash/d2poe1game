"""Renders the new monsters in monster_bodies.py as single pictures, to judge them before they go into the game.

Needs Python with bpy (Blender), numpy, scipy, scikit-image and Pillow.
Run: python make_monster_samples.py <folder> <monster> [sheets] [columns] [directions] [density]
     python make_monster_samples.py /tmp/samples priest walk,attack,stand,die all 1 2

Writes <folder>/<monster>_<sheet>_<column>.png, finished and with the soft shadow under the feet. Directions are the
rows of the game's sheets (1 is down-left). Density 2 is twice the size the game draws at today, for sharp pictures on
large screens. PROCS in the environment sets how many frames are made at a time (4), COARSE how rough the cloth is (1.5).
"""
import math, os, sys, time
from multiprocessing import get_context
import numpy as np
from PIL import Image, ImageFilter

UNIT, SIZE = 64 * math.sqrt(2), 4 / 3        # as in make_monsters.py
COLUMNS = {"stand": 16, "walk": 16, "attack": 16, "die": 14}
# Width, height, and how far the feet are above the bottom, at density 1.
FRAME = {"stand": (224, 264, 40), "walk": (256, 264, 40), "attack": (360, 344, 84), "die": (400, 320, 104)}
BRIGHT = {"priest": 1.5, "skeleton": 1.35}
SAMPLES = 18


def models():
    """monster_models with the new bodies in place of the old."""
    import monster_bodies as new
    import monster_models as all_of_them
    for who in new.MONSTERS:
        all_of_them.MONSTERS[who] = new.MONSTERS[who]
        all_of_them.STRIDE[who] = new.STRIDE[who]
        all_of_them.SECONDS[who] = new.SECONDS[who]
    return all_of_them


def finish(path, who, sheet, t, density, rows):
    """Sharp surfaces and drained colours, without the coarse grain of the older pictures, and a soft shadow."""
    from make_camp_art import grim
    a = np.asarray(Image.open(path).convert("RGBA"), float) / 255
    colour = np.clip(grim(np.clip(a[..., :3] * BRIGHT[who], 0, 1)), 0, 1)
    colour = np.asarray(Image.fromarray((colour * 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(1.1, 95, 0)), float)
    top = np.clip((a[..., 3] - .12) / .7, 0, 1)
    h, w = top.shape
    feet, gone = FRAME[sheet][2] * density, t if sheet == "die" else 0
    y, x = np.mgrid[0:h, 0:w] + .5
    size = (1 + .5 * gone) * density * SIZE
    one = w / len(rows)
    dx, dy = (x % one - one / 2 + 2.5 * density * SIZE) / (33 * size), (y - (h - feet)) / (15 * size)
    under = np.clip(1.25 - 1.25 * (dx * dx + dy * dy), 0, 1) ** .8 * (.42 - .10 * gone)
    alpha = top + under * (1 - top)
    colour = colour * (top / np.maximum(alpha, 1e-4))[..., None]
    picture = np.concatenate([colour, alpha[..., None] * 255], -1).clip(0, 255).astype(np.uint8)
    Image.fromarray(picture).save(path)


def column(job):
    folder, who, sheet, col, rows, density, coarse = job
    import bpy
    from mathutils import Matrix, Vector
    from character_parts import to_blender
    from make_camp_art import scene
    n, (w, h, feet), began = COLUMNS[sheet], FRAME[sheet], time.time()
    t = (col + .5) / n if sheet == "attack" else col / (n - 1) if sheet == "die" else col / n
    meshes = models().meshes(who, sheet, t, coarse)
    s = scene()
    s.render.threads_mode, s.render.threads = "FIXED", 1
    s.cycles.samples = SAMPLES
    s.cycles.use_denoising, s.cycles.denoiser, s.cycles.denoising_prefilter = True, "OPENIMAGEDENOISE", "FAST"
    c = math.cos(math.radians(30)) / math.sqrt(2)
    back, side = Vector((c, -c, .5)), Vector((1, 1, 0)).normalized()
    up, k = back.cross(side), UNIT * SIZE
    for o in to_blender(meshes):
        for i, row in enumerate(rows):
            body = bpy.data.objects.new("body", o.data)
            s.collection.objects.link(body)
            spot = side * ((i - (len(rows) - 1) / 2) * w / k) + up * ((feet - h / 2) / k) + back * (i * 7 - 25)
            body.matrix_world = Matrix.Translation(spot) @ Matrix.Rotation(math.radians(45 - 45 * row), 4, "Z")
        bpy.data.objects.remove(o)
    cam = s.camera
    cam.matrix_world = Matrix((side, up, back)).transposed().to_4x4()
    cam.location = back * 100
    wide = w * len(rows)
    cam.data.ortho_scale, cam.data.clip_end = max(wide, h) / k, 500
    s.render.resolution_x, s.render.resolution_y = int(wide * density), int(h * density)
    path = os.path.join(folder, "%s_%s_%02d.png" % (who, sheet, col))
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
    finish(path, who, sheet, t, density, rows)
    print(who, sheet, col, "%.0f s" % (time.time() - began), flush=True)


if __name__ == "__main__":
    folder, who = os.path.abspath(sys.argv[1]), sys.argv[2]
    sheets, cols, rows, density = (sys.argv[3:] + ["walk,attack,stand,die", "all", "1", "2"][len(sys.argv) - 3:])[:4]
    os.makedirs(folder, exist_ok=True)
    jobs = [(folder, who, sheet, col, [int(r) for r in rows.split(",")], float(density),
             float(os.environ.get("COARSE", "1.5")))
            for sheet in sheets.split(",")
            for col in (range(COLUMNS[sheet]) if cols == "all" else [int(c) for c in cols.split(",")])]
    # Neighbouring frames go to the same process, because they share the moving cloth.
    with get_context("spawn").Pool(int(os.environ.get("PROCS", "4"))) as pool:
        for _ in pool.imap_unordered(column, jobs, chunksize=8):
            pass
