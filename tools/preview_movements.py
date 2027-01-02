"""Shows a class standing, walking, running and striking in the game's own size and light, in a video, without making
all of its pictures first. Three sides take about five minutes.

Needs the Python of make_characters.py and ffmpeg. Run: python preview_movements.py class out.mp4 [rows]
rows are those of the character sheets (README.md), such as 7,2,3. What it holds is the short sword, one in each hand
for the Outcast.
"""
import math, os, pickle, subprocess, sys, tempfile
from multiprocessing import get_context
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
UNIT, FEET, W, H = 64 * math.sqrt(2), 24, 240, 232
COUNT = {"stand": 24, "walk": 20, "run": 16, "attack": 16}
SIZE, FPS = 1.5, 30              # as on a 2560 x 1440 screen: twice the size, times `camera_zoom` in data/game.json
TWO = ("outcast",)               # who has something in both hands
WAY = {0: (0, 1), 1: (-1, .5), 2: (-1, 0), 3: (-1, -.5), 4: (0, -1), 5: (1, -.5), 6: (1, 0), 7: (1, .5)}


def shot(job):
    """One moment from some sides, side by side."""
    class_id, rows, name, i, t = job
    import bpy
    import characters, make_characters as mc, make_weapon_art
    from mathutils import Matrix, Vector
    from character_rig import held_axis
    from make_camp_art import scene
    characters.RECORDED.setdefault(class_id, 1.0)
    s = scene()
    s.render.threads_mode, s.render.threads, s.cycles.samples = "FIXED", 1, mc.SAMPLES
    grow = mc.WORLD.get(class_id, 1.25)
    parts, bones = characters.meshes(class_id, name, t, mc.COARSE)
    objects = characters.to_blender([(p * grow, *rest) for p, *rest in parts])
    held = []
    for hand in "RL" if class_id in TWO else "R":
        z = Vector(held_axis(bones, hand)).normalized()
        n = Vector(characters.actor(class_id, mc.COARSE).flat(name, t)) if hand == "R" else Vector((1, 0, 0))
        n = (n - n.dot(z) * z).normalized()
        palm = Vector(characters.grip(class_id, bones, mc.COARSE, hand) * grow)
        held.append((make_weapon_art.model("short_sword")[0], Matrix.Translation(palm + z * characters.FIST_ROOM) @ Matrix((n.cross(z), n, z)).transposed().to_4x4()))
    c = math.cos(math.radians(30)) / math.sqrt(2)
    back, side, n = Vector((c, -c, .5)), Vector((1, 1, 0)).normalized(), len(rows)
    up = back.cross(side)
    bodies, weapons = [], []
    for k, row in enumerate(rows):
        m = Matrix.Translation(side * ((k - (n - 1) / 2) * W / UNIT) + up * ((FEET - H / 2) / UNIT) + back * (k * 7 - 25)) @ Matrix.Rotation(math.radians(45 - 45 * row), 4, "Z")
        for o, place, to in [(o, m, bodies) for o in objects] + [(o, m @ h, weapons) for o, h in held]:
            copy = bpy.data.objects.new("copy", o.data)
            s.collection.objects.link(copy)
            copy.matrix_world = place
            to.append(copy)
    for o in objects + [o for o, _ in held]:
        bpy.data.objects.remove(o)
    s.camera.matrix_world = Matrix((side, up, back)).transposed().to_4x4()
    s.camera.location = back * 100
    s.camera.data.ortho_scale, s.camera.data.clip_end = max(W * n, H) / UNIT, 500
    s.render.resolution_x, s.render.resolution_y = W * n * 2, H * 2
    s.render.filepath = path = os.path.join(tempfile.gettempdir(), "preview_%d.png" % os.getpid())

    def picture(body):
        bpy.ops.render.render(write_still=True)
        a = np.asarray(Image.open(path).convert("RGBA"), float) / 255
        a[..., :3] *= a[..., 3:]
        a = a.reshape(H, 2, W * n, 2, 4).mean((1, 3))
        a[..., :3] /= np.maximum(a[..., 3:], 1e-4)
        wide = np.zeros((H, W * 8, 4))
        wide[:, :W * n] = a
        return Image.fromarray(mc.finish(wide, W, H, body, grow if body else 1.0)[:, :W * n])
    for o in weapons:
        o.hide_render = True
    out = picture(True)
    for o in weapons:
        o.hide_render = False
    for o in bodies:
        o.is_holdout = True
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    out.alpha_composite(picture(False))
    return name, i, np.asarray(out)


def several(jobs):
    return [shot(job) for job in jobs]


def strides(class_id):
    """How many tiles one cycle of the run and of the walk covers: "stride" and "stroll_stride" in data/classes.json."""
    import characters, make_characters as mc, mocap
    a = characters.actor(class_id, 2.0)
    out = []
    for move in ("run", "walk"):
        clip, first, last = mocap.MOVES[move][:3]
        hips = mocap.retarget(a.rig, clip)[1]
        out.append(float(np.linalg.norm((hips[last] - hips[first])[:2])) * characters.RECORDED.get(class_id, 1.0) * mc.WORLD.get(class_id, 1.25))
    return out


def film(class_id, out, rows, right, left):
    run, walk = strides(class_id)
    wide, high = int(520 / SIZE), int(400 / SIZE)
    plan = [(name, label, k / FPS, cycle, stride) for name, label, seconds, cycle, stride in
            (("stand", "standing", 3.6, 3.6, 0), ("walk", "walking", 3.0, walk / 1.75, walk), ("run", "running", 2.6, run / 3.5, run),
             ("attack", "striking, 1 a second", 4.0, 1.0, 0), ("attack", "striking, 3 a second", 3.0, 1 / 3, 0)) for k in range(int(seconds * FPS))]
    dirt = np.asarray(Image.open(os.path.join(HERE, "..", "assets", "camp", "ground_dirt.png")).convert("RGB"), float)
    y, x = np.mgrid[0:high, 0:wide]
    light = np.clip(1.25 - .55 * (((x - wide / 2) / (wide * .62)) ** 2 + ((y - high * .62) / (high * .72)) ** 2), .5, 1.25)[..., None] * [.82, .74, .66]
    font = ImageFont.load_default(26)
    big = int(wide * SIZE) // 2 * 2, int(high * SIZE) // 2 * 2
    pipe = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (big[0] * len(rows), big[1]), "-r", str(FPS), "-i", "-",
                             "-c:v", "libx264", "-crf", "17", "-preset", "fast", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    gone = np.zeros((len(rows), 2))
    for name, label, t, cycle, stride in plan:
        u = t / cycle
        picture = Image.new("RGB", (big[0] * len(rows), big[1]))
        for q, row in enumerate(rows):
            way = np.array(WAY[row], float)
            tile = np.array([way[0] / 64 + way[1] / 32, way[1] / 32 - way[0] / 64]) / 2
            gone[q] += way / np.linalg.norm(tile) * stride / cycle / FPS         # the ground goes by as fast as he walks
            a, b = np.round(gone[q]).astype(int)
            ground = dirt[(y + b) % dirt.shape[0], (x + a) % dirt.shape[1]] * light
            other = name == "attack" and bool(left) and int(u) % 2 == 1          # the hands take turns, mirrored as in the game
            s = (left if other else right)[name, int(u % 1 * COUNT[name])][:, q * W:(q + 1) * W].astype(float)
            s = s[:, ::-1] if other else s
            im = Image.fromarray(np.clip(ground, 0, 255).astype(np.uint8)).convert("RGBA")
            im.alpha_composite(Image.fromarray(s.astype(np.uint8)), ((wide - W) // 2, high - H - 14))
            picture.paste(im.convert("RGB").resize(big, Image.BILINEAR), (q * big[0], 0))
        ImageDraw.Draw(picture).text((18, 12), label, font=font, fill=(225, 220, 210), stroke_width=2, stroke_fill=(0, 0, 0))
        pipe.stdin.write(picture.tobytes())
    pipe.stdin.close()
    pipe.wait()


def main(class_id, out, rows="7,2,3"):
    rows = [int(r) for r in rows.split(",")]
    other = [(8 - r) % 8 for r in rows] if class_id in TWO else []
    # One process for each movement, because its cloth is simulated once per process.
    group = lambda name, some, sides: [(class_id, sides, name, i, (i + .5) / COUNT[name] if name == "attack" else i / COUNT[name]) for i in some]
    jobs = [group("stand", range(24), rows), group("walk", range(20), rows), group("attack", range(8), rows + other), group("attack", range(8, 16), rows + other), group("run", range(16), rows)]
    right, left = {}, {}
    with get_context("spawn").Pool(os.cpu_count()) as pool:
        for done in pool.imap_unordered(several, jobs):
            for name, i, a in done:
                right[name, i] = a[:, :W * len(rows)]
                if name == "attack" and other:
                    left[name, i] = a[:, W * len(rows):]
    with open(out + ".pkl", "wb") as f:                     # so that film() can be run again without rendering
        pickle.dump((right, left), f)
    film(class_id, out, rows, right, left)


if __name__ == "__main__":
    main(*sys.argv[1:])
