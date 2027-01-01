"""Models and renders the campfire scene of the "new character" screen, in assets/menu.

Needs Python with bpy (Blender), numpy, scipy and Pillow.
Run: python make_menu_art.py scene            the camp at night, without anyone in it
     python make_menu_art.py flame            the campfire's flames
     python make_menu_art.py figures [ids]    the classes, standing around the fire
     add --draft for a quick, rough look

One camera sees everything, so the figures are rendered in their own place in the picture, lit by the same fire.
Where each class stands is in PLACES. The game reads the positions of the pictures from data/menu.json.

Units are those of make_camp_art.py, but seen straight on: x is to the right, y is towards the viewer, z is up.
"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_camp_art as camp
from make_camp_art import Model, noise2

V = np.array
OUT = os.path.join(HERE, "..", "assets", "menu")
DATA = os.path.join(HERE, "..", "data", "menu.json")
DRAFT = "--draft" in sys.argv
W, H = 2580, 1080                 # wide enough for a 21:9 screen. Other screens cut off the sides
FAR, EYE = 9.0, 1.12              # the camera's distance from the middle of the scene, and its height
PIXELS = 432.0                    # pixels per unit in the middle of the scene
FEET = 770                        # how far down the picture the ground is there
STEP = 0.62                       # how far they step forward: STEP_DISTANCE in characters.py
FIRE = V([0.0, 0.95, 0.0])
WARM, COLD = (1.0, 0.45, 0.15), (0.45, 0.60, 1.0)

#         class id     stands at       turned to the fire, in degrees
PLACES = {
    "nobleman": ((-1.72, 0.10), 24),
    "northborn": ((-0.88, -0.18), 12),
    "acolyte": ((0.0, -0.38), 0),
    "mystic": ((0.88, -0.18), -12),
    "outcast": ((1.72, 0.10), -24),
}
# How strongly the chosen one is lit from the front, and how much of the fire's light reaches it.
# Dark clothes need more, and the Acolyte stands right behind the fire.
LIT = {"nobleman": (1000, 1.4), "northborn": (640, 1.0), "acolyte": (420, 0.5), "mystic": (820, 1.0), "outcast": (1150, 1.4)}


def piece(name):
    """The model of something from the camp."""
    got = []
    real, camp.render = camp.render, lambda n, model, *a, **k: got.append(model)
    camp.PIECES[name](name)
    camp.render = real
    return got[0]


# ---------------------------------------------------------------- the place

def height(x, y):
    """The ground: level around the fire, uneven farther away."""
    d = np.hypot(x - FIRE[0], (y - FIRE[1]) * 0.8)
    far = np.clip((d - 2.2) / 5, 0, 1)
    return far * (0.22 * np.sin(x * 0.7 + 1) * np.cos(y * 0.45) + 0.10 * np.sin(x * 1.9 + y * 1.3)) + 0.05 * far * -y * 0.35


def ground():
    m = Model(5)
    r = m.r
    big, small, tiny = noise2(512, 14, 1), noise2(512, 70, 2), noise2(512, 200, 3)

    def look(n, x, y, scale):
        return n[(np.asarray(x) * scale).astype(int) % 512, (np.asarray(y) * scale).astype(int) % 512]

    def bare(x, y):                                      # 1 on the trodden earth, 0 in the grass
        d = np.hypot(x, (y - 0.4) * 1.15) + 0.35 * look(big, x, y, 40)
        return np.clip((2.75 - d) / 0.7, 0, 1)

    def patch(x0, x1, y0, y1, n, k):
        def at(u, v):
            x, y = x0 + u * (x1 - x0), y0 + v * (y1 - y0)
            return np.stack([x, y, height(x, y) + look(big, x, y, 40) * 0.018 + look(small, x, y, 60) * 0.011
                             + look(tiny, x, y, 90) * 0.006], -1)

        def tone(u, v):
            x, y = x0 + u * (x1 - x0), y0 + v * (y1 - y0)
            return np.clip(0.85 + 0.13 * look(big, x, y, 40) + 0.08 * look(small, x, y, 60), 0.3, 1.5)
        m.sheet(at, n, k, "dirt", tone)
    patch(-5, 5, -3, 4, 900, 640)
    patch(-26, 26, -34, -2.98, 260, 200)

    def blades(count, x, y0, y1, size, width, mat, lean, low, high):
        p = np.stack([r.uniform(-x, x, count), r.uniform(y0, y1, count)], 1)
        keep = r.random(count) > bare(p[:, 0], p[:, 1]) * 1.02
        p = p[keep]
        q = np.concatenate([p, height(p[:, 0], p[:, 1])[:, None] - 0.005], 1)
        m.blades(q, size, width, mat, lean, r.uniform(low, high, len(q)))
    blades(120000, 5, -3, 3.6, 0.11, 0.016, "grass", 0.9, 0.5, 1.3)
    blades(9000, 5, -3, 3.6, 0.16, 0.012, "straw", 1.2, 0.25, 0.7)
    blades(120000, 13, -16, -3, 0.17, 0.03, "grass", 0.8, 0.5, 1.2)
    for _ in range(900):
        x, y = r.uniform(-3, 3), r.uniform(-2, 3)
        s = 0.008 + 0.05 * r.random() ** 5
        m.stone((x, y, height(x, y) + s * 0.2), (s, s * 0.8, s * 0.6), "stone", tone=r.uniform(0.5, 1.1))
    return m


def ruin():
    """What is left of a chapel: a broken window arch between two piers."""
    m = Model(8)
    r = m.r

    def wall(x0, x1, top, z0=0.0, y=0.0, seed=0):
        z = z0
        while z < 4.2:
            x = x0 + r.uniform(0, 0.1)
            while x < x1:
                w = r.uniform(0.2, 0.36)
                if z < top(x + w / 2) + r.uniform(-0.12, 0.12):
                    m.box((x + w / 2, y + r.uniform(-0.025, 0.025), z + 0.1), (w - 0.015, 0.42, 0.19), "block",
                          (0, 0, r.uniform(-2, 2)), 0.012, r.uniform(0.55, 1.1), 0.02)
                x += w
            z += 0.2
    wall(-2.7, -0.95, lambda x: 3.0 + 0.5 * math.sin(x * 5) - 1.3 * max(0, -1.6 - x))
    wall(0.95, 2.9, lambda x: 1.9 + 0.35 * math.sin(x * 6) - 1.0 * max(0, x - 1.7))
    for side in (-1, 1):                                 # two arcs that would meet in a point
        for ring, (radius, size) in enumerate(((1.9, 0.2), (2.14, 0.16))):
            for i in range(14):
                a = math.radians(3 + i * 4.3)
                if side > 0 and i > 6 + ring:            # this half has fallen
                    break
                x, z = side * (radius * math.cos(a) - 0.95), 1.75 + radius * math.sin(a)
                m.box((x, 0.05 * ring, z), (size, 0.34 + 0.1 * (1 - ring), 0.15), "block", (0, side * -math.degrees(a) * -1, 0),
                      0.008, r.uniform(0.7, 1.15), 0.015)
        for z in np.arange(0, 1.75, 0.22):
            m.box((side * 0.93, 0.04, z + 0.11), (0.22, 0.5, 0.21), "block", (0, 0, r.uniform(-2, 2)), 0.01, r.uniform(0.7, 1.1), 0.02)
    m.log((-0.32, 0, 0.0), (-0.32, 0, 0.9), 0.06, 0.05, "stone", wobble=0.05)
    for _ in range(46):                                  # rubble
        x = r.normal(0.9, 1.2)
        s = r.uniform(0.07, 0.22)
        m.stone((x, r.uniform(0.2, 1.3), s * 0.35), (s, s * 0.85, s * 0.7), "block", flat=True)
    return m


def grave(seed, cross):
    m = Model(seed)
    if cross:
        m.box((0, 0, 0.36), (0.1, 0.08, 0.78), "stone", (3, 5, 4), 0.004)
        m.box((0.01, 0, 0.53), (0.38, 0.08, 0.1), "stone", (3, 8, 4), 0.004)
    else:
        m.box((0, 0, 0.22), (0.34, 0.09, 0.5), "stone", (7, -5, 4), 0.006, 0.9, 0.05)
        m.stone((0, 0.01, 0.46), (0.17, 0.045, 0.1), "stone", tone=0.9)
    m.tufts([(m.r.normal(0, 0.2), m.r.uniform(0.02, 0.15), 0) for _ in range(9)], 0.16)
    return m


def place():
    """Everything but the people and the flames."""
    m = ground()
    r = np.random.default_rng(4)

    def put(model, x, y, turn=0.0, scale=1.0, sink=0.0):
        m.join(model, (x, y, float(height(x, y)) - sink), turn, scale)
    put(piece("campfire"), FIRE[0], FIRE[1], 20, 0.8)
    put(piece("log_seat"), -2.85, 1.25, -34, 0.75)
    put(piece("log_seat"), 2.85, 1.25, 34, 0.75)
    put(piece("firewood"), 2.45, 0.55, 15, 0.8)
    put(piece("big_tent"), -4.5, -2.7, 62)
    put(piece("small_tent"), 4.05, -1.7, 128, 1.15)
    put(piece("wagon"), 6.1, -4.3, 20)
    put(piece("weapon_rack"), -3.0, -1.35, 18, 0.9)
    put(piece("barrels"), 2.95, -1.15, 30, 0.85)
    put(piece("boulder"), -3.4, 0.9, 0, 0.8)
    put(piece("boulder"), 3.7, 1.35, 140, 0.8)
    put(ruin(), 0.1, -12.0, -4, 0.72, 0.1)
    for i, (x, y, c) in enumerate(((-1.75, -3.7, 1), (-2.5, -4.6, 0), (1.55, -3.9, 0), (2.35, -4.7, 1), (0.75, -5.0, 0))):
        put(grave(80 + i, c), x, y, r.uniform(-20, 20), 1.0)
    dead = [piece("dead_tree1"), piece("dead_tree2")]
    for i, (x, y, s) in enumerate(((-3.3, -5.2, 1.25), (3.9, -5.8, 1.35), (-7.0, -4.0, 1.3), (7.7, -6.6, 1.5), (-5.6, -9.5, 1.7),
                                   (6.4, -11.5, 1.7))):
        put(dead[i % 2], x, y, r.uniform(0, 360), s, 0.05)
    pine = piece("pine")
    for i in range(26):
        x = -15 + i * 1.2 + r.uniform(-0.5, 0.5)
        if abs(x) > 5.5:
            put(pine, x, -17 - r.uniform(0, 7), r.uniform(0, 360), r.uniform(1.0, 1.5) * (0.75 if abs(x) < 4 else 1), 0.1)
    for x, y in ((-3.0, -2.2), (2.6, -2.9), (-5.2, 0.6), (5.0, 0.3), (0.9, -6.3), (-1.2, -6.2)):
        put(piece("bush"), x, y, r.uniform(0, 360), 0.8)
    for x, y in ((-2.7, 2.35), (2.9, 2.5), (-4.1, 1.9), (4.4, 2.2)):
        put(piece("fern"), x, y, r.uniform(0, 360))
    return m


# ---------------------------------------------------------------- the camera and the lights

def light(kind, name, energy, colour, at=(0, 0, 0), to=None, size=0.1, angle=40):
    """Positions as in the models: y is towards the viewer."""
    import bpy
    from mathutils import Vector
    l = bpy.data.lights.new(name, kind)
    l.energy, l.color = energy, colour
    if kind == "SUN":
        l.angle = math.radians(size)
    else:
        l.shadow_soft_size = size
    if kind == "SPOT":
        l.spot_size, l.spot_blend = math.radians(angle), 0.9
    o = bpy.data.objects.new(name, l)
    o.location = (at[0], -at[1], at[2])
    if to is not None:
        way = Vector((to[0] - at[0], -(to[1] - at[1]), to[2] - at[2]))
        o.rotation_euler = way.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)
    return o


def stage():
    import bpy
    s = camp.scene()
    for name in ("sun", "fill"):
        bpy.data.objects.remove(bpy.data.objects[name])
    s.cycles.use_denoising = True
    s.cycles.denoiser = "OPENIMAGEDENOISE"
    s.cycles.max_bounces = 3
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (0.30, 0.42, 0.70, 1)
    s.world.node_tree.nodes["Background"].inputs[1].default_value = 0.22
    cam = s.camera.data
    cam.type = "PERSP"
    cam.sensor_fit, cam.sensor_width = "HORIZONTAL", 36
    cam.lens = 36 * PIXELS * FAR / W
    cam.shift_y = (H / 2 - (FEET - EYE * PIXELS)) / W * -1
    cam.clip_end = 200
    s.camera.location = (0, -FAR, EYE)
    s.camera.rotation_euler = (math.radians(90), 0, 0)
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = W, H, 100
    return s


def on_picture(p):
    """Where a point of the scene is in the picture, in pixels."""
    p = np.asarray(p, float)
    k = PIXELS * FAR / (FAR - p[..., 1])
    return np.stack([W / 2 + p[..., 0] * k, FEET - EYE * PIXELS + (EYE - p[..., 2]) * k], -1)


def lights():
    return {
        "moon": light("SUN", "moon", 2.4, COLD, (-4, -6, 5), (0, 0, 0), 4),
        "fire": light("POINT", "fire", 150, WARM, FIRE + [0, 0, 0.62], None, 0.14),
    }


def shoot(samples, box=None, percent=100):
    """Renders the picture, or only the box (left, top, right, bottom) of it. Colours are linear."""
    import bpy
    s = bpy.context.scene
    s.cycles.samples = samples
    s.render.resolution_percentage = percent
    s.render.use_border = s.render.use_crop_to_border = box is not None
    if box is not None:
        s.render.border_min_x, s.render.border_max_x = box[0] / W, box[2] / W
        s.render.border_min_y, s.render.border_max_y = 1 - box[3] / H, 1 - box[1] / H
    path = "/tmp/menu_%d.png" % os.getpid()
    s.render.image_settings.color_depth = "16"
    s.view_settings.view_transform = "Raw"
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
    # Blender reads its own picture back with all sixteen bits of it.
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = "Non-Color"
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1].astype(float)


def shown(c):
    """From light to screen colours, rolling off softly where it is bright."""
    c = np.clip(c, 0, None)
    c = np.where(c > 0.5, 0.5 + 0.5 * (1 - np.exp(-(c - 0.5) / 0.5)), c)
    return np.where(c < 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def finish(c):
    """The game's grim tone, and the slightly crisp, dithered look of its other pictures."""
    im = Image.fromarray((np.clip(camp.grim(c), 0, 1) * 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.UnsharpMask(1.0, 60, 0)), float) / 255


def save(name, a, quality=90):
    os.makedirs(OUT, exist_ok=True)
    a = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(a).save(os.path.join(OUT, name + ".webp"), quality=quality, method=6, exact=False)
    print("made", name, a.shape, flush=True)


def remember(key, value):
    data = json.load(open(DATA)) if os.path.exists(DATA) else {}
    data[key] = value
    with open(DATA, "w") as f:
        json.dump(data, f, indent="\t")
        f.write("\n")


def distance_map():
    """How far away everything is, to put mist between the trees."""
    import bpy
    m = bpy.data.materials.new("distance")
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    n.clear()
    cam, div = n.new("ShaderNodeCameraData"), n.new("ShaderNodeMath")
    div.operation, div.inputs[1].default_value = "DIVIDE", 40
    glow, out = n.new("ShaderNodeEmission"), n.new("ShaderNodeOutputMaterial")
    link(cam.outputs["View Z Depth"], div.inputs[0])
    link(div.outputs[0], glow.inputs[0])
    link(glow.outputs[0], out.inputs[0])
    layer = bpy.context.view_layer
    layer.material_override = m
    bpy.context.scene.cycles.use_denoising = False
    a = shoot(16, None, 50 if DRAFT else 100)
    bpy.context.scene.cycles.use_denoising = True
    layer.material_override = None
    return np.where(a[..., 3] > 0.01, a[..., 0] / np.maximum(a[..., 3], 0.01), 1) * 40, a[..., 3]


def sky(h, w):
    """Torn clouds with the moon behind them."""
    y, x = np.mgrid[0:h, 0:w] / h
    c = 0
    for i, s in enumerate((3, 6, 12, 24, 48)):           # stretched sideways, as if by wind
        n = np.asarray(Image.fromarray(noise2(512, s, 30 + i, 1.0).astype(np.float32)).resize((w, h * 2), 3))[h // 2:h // 2 + h]
        c = c + n / (1.7 ** i)
    c = np.tanh(c * 0.7)
    moon = np.exp(-(((x - w / h * 0.54) / 0.50) ** 2 + ((y - 0.10) / 0.24) ** 2))
    v = np.clip(0.030 + 0.014 * c + moon * (0.13 + 0.08 * c), 0.004, 1)
    return v[..., None] * V([0.62, 0.78, 1.0])


def make_scene():
    s = stage()
    camp.to_blender(place())
    lamp = lights()
    n, size = (12, 50) if DRAFT else (48, 100)
    far, solid = distance_map()
    lamp["fire"].hide_render = True
    cold = shoot(n, None, size)
    lamp["fire"].hide_render, lamp["moon"].hide_render = False, True
    s.world.node_tree.nodes["Background"].inputs[1].default_value = 0
    warm = shoot(n, None, size)
    h, w = far.shape
    mist = (1 - np.exp(-np.clip(far - 10, 0, None) / 22)) * 0.9
    y = (np.arange(h) / h)[:, None]
    haze = V([0.030, 0.045, 0.072]) * (0.55 + 0.75 * np.exp(-((y - 0.30) / 0.16) ** 2))[..., None]
    base = cold[..., :3] * (1 - mist[..., None]) + haze * mist[..., None] * solid[..., None]
    base = base + sky(h, w) * (1 - solid[..., None])
    glow = warm[..., :3] * (1 - mist[..., None] * 0.8)
    # The fire's light is a picture of its own, added on top, so that it can waver in the game.
    both, dark = finish(shown(base + glow)), finish(shown(base))
    save("scene", dark, 92)
    save("scene_firelight", np.clip(both - dark, 0, 1), 92)
    if DRAFT:
        Image.fromarray((np.clip(both, 0, 1) * 255).astype(np.uint8)).save("/tmp/scene_draft.png")


# ---------------------------------------------------------------- the classes

FRAMES = {"idle": 24, "selected": 40, "hold": 24}      # pictures of each movement; the game blends from one to the next


def points_of(objects):
    """Every corner of the figure, in the models' coordinates."""
    out = []
    for o in objects:
        if o.type == "MESH":
            c = np.empty(len(o.data.vertices) * 3, np.float32)
            o.data.vertices.foreach_get("co", c)
            c = np.c_[c.reshape(-1, 3), np.ones(len(c) // 3)] @ np.asarray(o.matrix_world).T
            out.append(c[:, :3] * [1, -1, 1])
    return np.concatenate(out)


def stand_in(class_id, pose, t):
    """A dummy, for working on the scene without the real figures."""
    m = Model(3)
    up = 0.35 * {"idle": 0, "selected": t, "hold": 1}[pose]
    m.lathe((0, 0, 0), [(0.2, 0), (0.17, 0.4), (0.13, 0.62), (0.2, 0.9), (0.06, 0.98)], "blue", 24, tone=1.0)
    m.stone((0, 0, 1.06), 0.09, "clay", tone=1.0)
    m.log((0.2, 0, 0.88), (0.3, 0.12, 0.6 + up), 0.05, mat="blue")
    m.log((0.3, 0.14, 0.4 + up), (0.3, 0.14, 1.1 + up), 0.02, mat="steel")
    return camp.to_blender(m)


def path_of(class_id):
    """Where a class stands, and where it steps to, straight ahead."""
    (x, y), turn = PLACES[class_id]
    step = STEP
    if "--stand-ins" not in sys.argv:
        import characters
        step = characters.travel(class_id)
    return (x, y), (x + step * math.sin(math.radians(turn)), y + step * math.cos(math.radians(turn)))


def to_viewer(class_id, pose, t):
    """The way from a class's face to whoever looks at the screen, as its own model sees it."""
    done = {"idle": 0.0, "selected": t, "hold": 1.0}[pose]
    way = min(done / 0.62, 1.0)
    way = way * way * (3 - 2 * way)
    (x0, y0), (x1, y1) = path_of(class_id)
    x, y = x0 + (x1 - x0) * way, y0 + (y1 - y0) * way
    yaw = math.atan2(-x, FAR - y) - math.radians(PLACES[class_id][1] * (1 - 0.6 * way))
    return (math.sin(yaw), -math.cos(yaw), math.atan2(EYE - 1.2, FAR - y) - 0.07)


def pose_figure(class_id, pose, t):
    """Puts a class in its place for one frame. Returns its objects and how brightly it is lit, from 0 to 1."""
    import bpy
    from mathutils import Matrix
    try:
        if "--stand-ins" in sys.argv:
            raise ImportError
        import characters
        if class_id in characters.RECORDED:
            characters.actor(class_id).look = to_viewer(class_id, pose, t)
            characters.actor(class_id).veer = -math.radians(0.6 * PLACES[class_id][1])
        objects = characters.figure(class_id, pose, t)
    except ImportError:
        objects = stand_in(class_id, pose, t)
    done = {"idle": 0.0, "selected": t, "hold": 1.0}[pose]
    ease = lambda x: x * x * (3 - 2 * x)
    way = ease(min(done / 0.62, 1.0))                    # the same as in stepping() of characters.py, or the feet slide
    (x0, y0), (x1, y1) = path_of(class_id)
    turn = PLACES[class_id][1]
    x, y = x0 + (x1 - x0) * way, y0 + (y1 - y0) * way
    bpy.context.view_layer.update()
    move = Matrix.Translation((x, -y, 0)) @ Matrix.Rotation(math.radians(turn * (1 - 0.6 * way)), 4, "Z")
    for o in objects:
        if o.parent is None:
            o.matrix_world = move @ o.matrix_world
    bpy.context.view_layer.update()
    return objects, ease(done)


def clear(objects):
    import bpy
    for o in objects:
        data = o.data
        bpy.data.objects.remove(o)
        if data is not None and data.users == 0 and isinstance(data, bpy.types.Mesh):
            bpy.data.meshes.remove(data)


def even(box, step):
    """The box, grown so that all its edges are whole multiples of step."""
    return [int(math.floor(box[0] / step) * step), int(math.floor(box[1] / step) * step),
            int(math.ceil(box[2] / step) * step), int(math.ceil(box[3] / step) * step)]


def sheet(pictures):
    n, (h, w) = len(pictures), pictures[0].shape[:2]
    columns = min(n, 4096 // w)
    out = np.zeros((h * math.ceil(n / columns), w * columns, 4))
    for i, a in enumerate(pictures):
        out[i // columns * h:(i // columns + 1) * h, i % columns * w:(i % columns + 1) * w] = a
    return out, columns


def make_figure(class_id, only=None):
    import bpy
    s = stage()
    s.world.node_tree.nodes["Background"].inputs[1].default_value = 0.30
    lamp = lights()
    lamp["moon"].data.energy = 3.2
    (x0, y0), (x1, y1) = path_of(class_id)
    key = light("SPOT", "key", 0, (1.0, 0.80, 0.60), (x1 - 1.1 if x1 <= 0 else x1 + 1.1, y1 + 3.2, 2.7), (x1, y1, 0.72), 0.35, 34)
    bpy.ops.mesh.primitive_plane_add(size=60)
    floor = bpy.context.object
    floor.is_shadow_catcher = True
    entry = {}
    samples = 10 if DRAFT else 20
    for pose, count in FRAMES.items():
        if only and pose != only:
            continue
        times = [i / (count - 1) if pose == "selected" else i / count for i in range(count)]
        if DRAFT:
            times = times[::max(1, count // 3)]
        low, high = V([1e9, 1e9]), V([-1e9, -1e9])
        for t in times[::3] + times[-1:]:                  # the frames between them hardly differ
            objects, _ = pose_figure(class_id, pose, t)
            p = on_picture(points_of(objects))
            low, high = np.minimum(low, p.min(0)), np.maximum(high, p.max(0))
            clear(objects)
        box = even([low[0] - 14, max(low[1] - 14, 0), high[0] + 14, min(high[1] + 14, H)], 4)
        under = even([box[0] - 140, on_picture((x0, y0 - 1.2, 0))[1], box[2] + 140, box[3] + 40], 4)
        bodies, shadows = [], []
        for t in times:
            objects, lit = pose_figure(class_id, pose, t)
            lamp["fire"].data.energy = (62 + 40 * lit) * LIT[class_id][1]     # in the dark until chosen
            key.data.energy = LIT[class_id][0] * lit
            lamp["moon"].hide_render = key.hide_render = False
            floor.hide_render = True
            a = shoot(samples, box)
            colour = a[..., :3] / np.maximum(a[..., 3:], 1e-3)
            bodies.append(np.concatenate([finish(shown(colour)), a[..., 3:]], -1))
            floor.hide_render = False
            lamp["moon"].hide_render = key.hide_render = True
            for o in objects:
                o.visible_camera = False
            a = shoot(samples, under, 25)
            shadows.append(np.concatenate([a[..., :3] * 0, a[..., 3:] * 0.75], -1))
            clear(objects)
        a, columns = sheet(bodies)
        b, shadow_columns = sheet(shadows)
        save("%s_%s" % (class_id, pose), a, 88)
        save("%s_%s_shadow" % (class_id, pose), b, 70)
        entry[pose] = {"at": box[:2], "size": [box[2] - box[0], box[3] - box[1]], "frames": len(times), "columns": columns,
                       "shadow_at": under[:2], "shadow_size": [under[2] - under[0], under[3] - under[1]],
                       "shadow_columns": shadow_columns}
    entry["depth"] = [y0, y1]
    if "--stand-ins" not in sys.argv:
        import characters
        if class_id in characters.RECORDED:
            entry["step_seconds"] = 2.2                   # long, heavy paces take their time
    with open("/tmp/menu_%s.json" % class_id, "w") as f:
        json.dump(entry, f)


def collect():
    """Tells the game where the finished pictures belong."""
    remember("size", [W, H])
    remember("middle", [W // 2, int(on_picture(FIRE)[1])])
    known = json.load(open(DATA)).get("figures", {})
    for class_id in PLACES:
        path = "/tmp/menu_%s.json" % class_id
        if os.path.exists(path):
            known[class_id] = json.load(open(path))
    remember("figures", known)


def make_flame():
    camp.OUT = OUT
    camp.flame("flame_menu")
    path = os.path.join(OUT, "flame_menu.png")
    a = np.asarray(Image.open(path), float) / 255
    os.remove(path)
    up = 1 - np.arange(a.shape[0])[:, None] / a.shape[0]
    a[..., 3] *= np.clip((up - 0.03) / 0.16, 0, 1) ** 0.8  # nothing to see below the wood
    save("flame", a)


if __name__ == "__main__":
    what = [a for a in sys.argv[1:] if not a.startswith("--")]
    if what[:1] == ["scene"]:
        make_scene()
    elif what[:1] == ["flame"]:
        make_flame()
    elif what[:1] == ["figures"]:
        for class_id in what[1:] or PLACES:
            make_figure(class_id)
        collect()
    else:
        print(__doc__)
