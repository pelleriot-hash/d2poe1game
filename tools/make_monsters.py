"""Renders the monsters in monster_models.py for the game, in assets/monsters.

Needs Python with bpy (Blender), numpy, scipy, scikit-image and Pillow.
Run: python make_monsters.py [monster ...] [--sheets=walk,die] [--pack]      Without names it makes them all.
It uses all processor cores, or as many as PROCS in the environment says. The raw pictures are kept in a folder
"monsters" in the system's temporary folder. --pack only finishes and packs those again, which is quick.

Each monster gets four sheets, seen from 8 sides in the order of the characters' sheets: _stand and _walk, which are
loops, _attack (one blow, which lands 40% of the way through) and _die (from the last hit to lying on the ground).
Every picture is cut to what is drawn in it, and they are packed close together to save memory. Where each one lies is
written in data/monster_sheets.json.
"""
import json, math, os, sys, tempfile, time
from multiprocessing import get_context
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT, CELLS = os.path.join(HERE, "..", "assets", "monsters"), os.path.join(HERE, "..", "data", "monster_sheets.json")
RAW = os.path.join(tempfile.gettempdir(), "monsters")
UNIT = 64 * math.sqrt(2)         # pixels per tile
SIZE = 4 / 3                     # how much larger than modelled they are drawn, to match the characters' height
COLUMNS = {"stand": 16, "walk": 16, "attack": 16, "die": 14}
# Room for each picture before it is cut: width, height, and how far the feet are above the bottom.
ROOM = {"stand": (256, 272, 48), "walk": (272, 272, 48), "attack": (384, 352, 96), "die": (420, 380, 120)}
# Pixels in the sheet for each pixel of the game. 1.5 is sharp on a 2560 x 1440 screen. The priest is drawn larger.
DENSITY = {"priest": 2.0}
BRIGHT = {"shambler": 1.5, "skeleton": 1.35, "ghost": 1.75, "priest": 1.5}
SAMPLES, MARGIN, WIDEST = 18, 8, 4096
COARSE = float(os.environ.get("COARSE", "1.5"))


def density(who):
    return DENSITY.get(who, 1.5)


def when(sheet, col):
    n = COLUMNS[sheet]
    return (col + .5) / n if sheet == "attack" else col / (n - 1) if sheet == "die" else col / n


def strip(who, sheet, col):
    return os.path.join(RAW, "%s_%s_%02d.png" % (who, sheet, col))


def render(job):
    """One moment of a movement, from the given sides, next to each other in one picture."""
    who, sheet, col, rows, path = job
    import bpy
    from mathutils import Matrix, Vector
    from character_parts import to_blender
    from make_camp_art import scene
    from monster_models import meshes
    (w, h, feet), fine, began = ROOM[sheet], density(who), time.time()
    figure = meshes(who, sheet, when(sheet, col), COARSE)
    s = scene()
    s.render.threads_mode, s.render.threads = "FIXED", 1
    s.cycles.samples = SAMPLES
    s.cycles.use_denoising, s.cycles.denoiser, s.cycles.denoising_prefilter = True, "OPENIMAGEDENOISE", "FAST"
    c = math.cos(math.radians(30)) / math.sqrt(2)
    back, side = Vector((c, -c, .5)), Vector((1, 1, 0)).normalized()
    up, k = back.cross(side), UNIT * SIZE
    for o in to_blender(figure):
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
    s.render.resolution_x, s.render.resolution_y = round(wide * fine), round(h * fine)
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print(who, sheet, col, "%.0f s" % (time.time() - began), flush=True)
    return job


def finish(path, who, sheet, col, sides):
    """Sharp surfaces and drained colours, without the coarse grain of the older pictures, and a soft shadow below."""
    from make_camp_art import grim
    a = np.asarray(Image.open(path).convert("RGBA"), float) / 255
    colour = np.clip(grim(np.clip(a[..., :3] * BRIGHT[who], 0, 1)), 0, 1)
    colour = np.asarray(Image.fromarray((colour * 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(1.1, 95, 0)), float)
    top = np.clip((a[..., 3] - .12) / .7, 0, 1)
    h, w = top.shape
    one, fine, t = w / sides, density(who), when(sheet, col) if sheet == "die" else 0
    y, x = np.mgrid[0:h, 0:w] + .5
    x = x % one - one / 2
    ground = h - ROOM[sheet][2] * fine
    shade = .42 - .10 * t
    if who == "ghost":
        from monster_bodies import spectral
        colour, top, shade = spectral(colour, top, x / fine, (ground - y) / fine, sheet, t)
    size = (1 + .5 * t) * fine * SIZE
    dx, dy = (x + 2.5 * fine * SIZE) / (33 * size), (y - ground) / (15 * size)
    under = np.clip(1.25 - 1.25 * (dx * dx + dy * dy), 0, 1) ** .8 * shade
    alpha = top + under * (1 - top)
    colour = colour * (top / np.maximum(alpha, 1e-4))[..., None]
    out = np.concatenate([colour, alpha[..., None] * 255], -1).clip(0, 255).astype(np.uint8)
    out[out[..., 3] < 3] = 0
    return out


def cut(job):
    """The pictures of one moment, each cut to what is drawn, and where its corner is from the feet."""
    who, sheet, col = job
    a, fine = finish(strip(who, sheet, col), who, sheet, col, 8), density(who)
    h, one = a.shape[0], a.shape[1] // 8
    found = []
    for row in range(8):
        p = a[:, row * one:(row + 1) * one]
        ys, xs = np.where(p[..., 3] > 0)
        if min(xs.min(), ys.min(), one - 1 - xs.max(), h - 1 - ys.max()) == 0:
            print("cut off:", who, sheet, col, "row", row, flush=True)
        p = np.pad(p[ys.min():ys.max() + 1, xs.min():xs.max() + 1], ((MARGIN, MARGIN), (MARGIN, MARGIN), (0, 0)))
        found.append(((row, col), p, (round(float(xs.min() - MARGIN - one / 2), 1), round(float(ys.min() - MARGIN - (h - ROOM[sheet][2] * fine)), 1))))
    return found


def pack(who, sheet, pool):
    """Puts all pictures of a sheet on shelves, the highest first. Returns what the game needs to find them."""
    pictures = [q for found in pool.map(cut, [(who, sheet, c) for c in range(COLUMNS[sheet])]) for q in found]
    area = sum(p.shape[0] * p.shape[1] for _, p, _ in pictures)
    wide = min(WIDEST, max(int(math.sqrt(area * 1.04)) // 4 * 4 + 4, max(p.shape[1] for _, p, _ in pictures)))
    pictures.sort(key=lambda q: (-q[1].shape[0], q[0]))
    x = y = shelf = 0
    cells, places = {}, []
    for at, p, corner in pictures:
        h, w = p.shape[:2]
        if x + w > wide:
            x, y, shelf = 0, y + shelf, 0
        shelf = max(shelf, h)
        cells[at] = [x, y, w, h, *corner]
        places.append((x, y, p))
        x += w
    full = np.zeros((y + shelf, wide, 4), np.uint8)
    for x, y, p in places:
        full[y:y + p.shape[0], x:x + p.shape[1]] = p
    name = "%s_%s" % (who, sheet)
    Image.fromarray(full).save(os.path.join(OUT, name + ".png"), compress_level=9)
    print(name, full.shape[1], "x", full.shape[0], "%.0f MB in memory" % (full.size / 1e6), flush=True)
    return dict(image="res://assets/monsters/%s.png" % name, columns=COLUMNS[sheet], cells=[[cells[row, col] for col in range(COLUMNS[sheet])] for row in range(8)])


def write(made):
    """Adds what was made to data/monster_sheets.json, one line for each direction."""
    from monster_models import SECONDS
    known = json.load(open(CELLS)) if os.path.exists(CELLS) else {}
    for (who, sheet), about in made.items():
        known.setdefault(who, {}).update(density=density(who), stand_seconds=SECONDS[who]["stand"])
        known[who][sheet] = about
    short = lambda v: json.dumps(v, separators=(",", ":"))
    lines = []
    for who in sorted(known):
        k = known[who]
        sheets = []
        for sheet in COLUMNS:
            if sheet in k:
                rows = ",\n\t\t\t".join(short(r) for r in k[sheet]["cells"])
                sheets.append('\t\t"%s": { "image": "%s", "columns": %d, "cells": [\n\t\t\t%s\n\t\t] }' % (sheet, k[sheet]["image"], k[sheet]["columns"], rows))
        lines.append('\t"%s": {\n\t\t"density": %s,\n\t\t"stand_seconds": %s,\n%s\n\t}' % (who, k["density"], k["stand_seconds"], ",\n".join(sheets)))
    with open(CELLS, "w", newline="\n") as f:
        f.write("{\n" + ",\n".join(lines) + "\n}\n")


def main(names, sheets, only_pack):
    from monster_models import MONSTERS
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(RAW, exist_ok=True)
    names = names or list(MONSTERS)
    with get_context("spawn").Pool(int(os.environ.get("PROCS", os.cpu_count()))) as pool:
        if not only_pack:
            # A whole sheet goes to one process, because its pictures share the moving cloth.
            jobs = [[(who, sheet, col, tuple(range(8)), strip(who, sheet, col)) for col in range(COLUMNS[sheet])] for who in names for sheet in sheets]
            for _ in pool.imap_unordered(renders, jobs):
                pass
        write({(who, sheet): pack(who, sheet, pool) for who in names for sheet in sheets})


def renders(jobs):
    for job in jobs:
        render(job)


if __name__ == "__main__":
    options = [a for a in sys.argv[1:] if a.startswith("--")]
    chosen = [a.split("=")[1].split(",") for a in options if a.startswith("--sheets=")]
    main([a for a in sys.argv[1:] if not a.startswith("--")], chosen[0] if chosen else list(COLUMNS), "--pack" in options)
