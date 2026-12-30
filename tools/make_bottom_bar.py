"""Sculpts and renders the bar at the bottom of the screen, in assets/ui: the demon and the
angel that hold the globes, and the carved stone and iron that joins them.

The figures are built from smoothly blended solids and the bar from a height map. Both are
turned into meshes and rendered together with Blender, so they share light and shadow.
Needs Python with bpy (Blender), numpy, scipy, scikit-image and Pillow.
The figures are in globe_figures.py and the sculpting tools in clay.py.
Run: python make_bottom_bar.py [output folder]
or, for a quick look at one figure: python make_bottom_bar.py demon | angel [output folder]

Units: the globe is a ball of radius 1 around the origin. x is right, y is away, z is up.
"""
import math, os, sys
import numpy as np
from scipy.ndimage import gaussian_filter
from clay import Clay, V, curve, rotation
from globe_figures import angel, demon
from make_window_art import clouds

WIDTH, HEIGHT = 1280, 230       # pixels of the finished image, which is the bottom of the screen
SCALE = 62.0                    # pixels per unit, so also the radius of the globes
DEMON, ANGEL = (165, 158), (1115, 158)      # where the middles of the globes are in the image
BAR = 84                        # height of the bar itself
SIDE = 128                      # width of the repeating piece for wide screens
# Hollows in the bar for things the game draws: x, y from the top of the bar, width, height.
HOLLOWS = [(232, 8, 200, 70), (848, 8, 200, 70), (460, 58, 360, 14)]
LARGER = 2                      # the images are made this much larger, to stay sharp on big screens
STEP = 0.013                    # size of the grid the figures are sculpted on


def pedestal():
    """Broken rock under a globe and the figure at its left."""
    c = Clay(STEP, (-2.7, -1.4, -1.45), (1.6, 1.2, -0.7))
    rng = np.random.default_rng(3)
    c.blob((0, 0.1, -1.24), (1.35, 0.95, 0.24), k=0.1)
    c.blob((-1.5, 0.1, -1.24), (1.15, 0.95, 0.24), k=0.1)
    for i in range(34):
        x, a = rng.uniform(-2.4, 1.2), rng.uniform(-1, 1)
        c.blob((x, -0.75 + 0.18 * a, -1.17 + rng.uniform(-0.05, 0.07)), rng.uniform(0.08, 0.2, 3), rng.uniform(0, 90, 3), k=0.03)
    return c.mesh(wear=1)


def skull(c):
    """A small horned skull for the middle of the bar."""
    c.blob((0, 0, 0.1), (0.25, 0.25, 0.24), k=0.05)
    c.blob((0, -0.1, -0.1), (0.155, 0.16, 0.13), k=0.06)
    c.blob((0.15, -0.13, -0.02), (0.07, 0.09, 0.05), k=0.04)
    c.blob((0.1, -0.24, 0.045), (0.07, 0.1, 0.06), (0, -14, 0), k=0.02, cut=True)
    c.limb((0, -0.29, -0.03), (0.018, -0.29, -0.08), 0.022, 0.032, 0.015, cut=True)
    c.limb((0.02, -0.25, 0.115), (0.18, -0.19, 0.15), 0.028, 0.025, 0.03)
    for x in (0.022, 0.066, 0.108):
        c.limb((x, -0.25 + x * 0.4, -0.16), (x, -0.25 + x * 0.4, -0.25), 0.024, 0.016, 0.006)
    c.tube([(0.2, 0, 0.18), (0.4, 0, 0.26), (0.62, -0.02, 0.2), (0.78, -0.04, 0.32)], [0.085, 0.07, 0.045, 0.006], 0.04)


def tail(c):
    """The demon's tail, which comes out behind the globe and lies along the bar."""
    path = [(0.7, 0.6, -0.4), (1.2, 0.1, 0.05), (1.6, -0.15, 0.3), (2.1, -0.05, 0.27), (2.6, -0.2, 0.3),
            (3.05, -0.2, 0.22), (3.45, -0.22, 0.38), (3.85, -0.2, 0.3)]
    c.tube(path, [0.2, 0.18, 0.15, 0.13, 0.11, 0.09, 0.07, 0.045], 0.05, 10)
    line = curve(path, 10)
    for i in range(12, len(line) - 6, 3):
        size = np.interp(i, [0, len(line)], [0.2, 0.05])
        c.limb(line[i] + V([0, 0, size * 0.6]), line[i] + V([0.05, 0, size * 1.5 + 0.05]), size * 0.35, 0.005, 0.03)
    tip = line[-1]
    c.sheet([tip, tip + V([0.2, 0, 0.19]), tip + V([0.55, 0, 0.06])], [tip, tip + V([0.16, 0, -0.14]), tip + V([0.55, 0, 0.06])], 0.022, 0.02, 30)


def train(c):
    """The angel's robe, which flows along the bar and hangs over its edge. x is mirrored afterwards."""
    rng = np.random.default_rng(5)
    for i in range(7):
        y, reach = 0.35 - 0.1 * i, 3.0 - 0.24 * abs(i - 2)
        rise = 0.55 - 0.06 * i
        c.tube([(0.75, y, rise), (1.3, y, 0.34 + 0.05 * rng.random()), (1.9, y, 0.25 + 0.06 * rng.random()),
                ((1.9 + reach) / 2, y, 0.23 + 0.05 * rng.random()), (reach, y, 0.2)], [0.14, 0.1, 0.085, 0.07, 0.02], 0.07, 8)
    for i in range(28):         # the hem, which must stay clear of the hollow for the skills
        x = 1.05 + i * 0.06
        long = np.interp(x, [1.0, 1.05, 1.2, 2.7], [0.5, 0.3, 0.1, 0.05]) + rng.uniform(0, 0.03)
        c.tube([(x, -0.15, 0.27), (x + 0.02, -0.27, 0.2), (x + 0.03, -0.27, 0.2 - long)], [0.075, 0.07, 0.055], 0.07, 5)


def carve(width, period=None):
    """The height map of the bar in pixels, and its colours. Two samples per pixel."""
    n = 2
    y, x = (np.mgrid[:BAR * n, :width * n] + 0.5) / n
    size = (period or width) * n
    noise = lambda power, low: np.tile(clouds(size, power, low), (1, width * n // size))[:BAR * n]
    many = size / 256
    rough, fine = noise(1.4, 3 * many), noise(0.7, 16 * many)
    bump = lambda d, half, high: high * np.sqrt(np.clip(1 - (d / half) ** 2, 0, 1))
    stone = rough * 1.0 + fine * 0.22
    height, iron = stone.copy(), np.zeros_like(x)

    def metal(shape):
        nonlocal height, iron
        on = shape > 0
        height = np.where(on, np.maximum(shape + 1.5 + rough * 0.35 + fine * 0.25, height), height)
        iron = np.maximum(iron, on)
    if period is None:
        # A braid between the skull and the pillars, cut into the stone.
        for start in (0, 1, 2):
            t = x / 13 + start * 2 * math.pi / 3
            for sign in (1,):
                d = (y - 33 - 13 * np.sin(t)) / np.sqrt(1 + np.cos(t) ** 2)
                on = (np.abs(x - 640) < 188) & (np.abs(x - 640) > 34) & (np.abs(d) < 4.2)
                height = np.where(on, np.maximum(height, bump(d, 4.2, 4.5) + 2.2 * np.sin(1.5 * t) + 1 + fine * 0.3), height)
        for left, top, wide, high in HOLLOWS:
            dx, dy = np.maximum(left - x, x - left - wide), np.maximum(top - y, y - top - high)
            d = np.maximum(dx, dy)
            metal(np.where((d > 0) & (d < 5), bump(d - 2.5, 2.6, 3.0), 0))
            height = np.where(d <= 0, -7 + fine * 0.18 + rough * 0.4, height)
        for place in (224, 441, 839, 1056):         # iron pillars with rivets
            metal(np.where(np.abs(x - place) < 7, 2.5 + bump(x - place, 7.2, 3.5), 0))
            for up in (18, 42, 66):
                metal(bump(np.hypot(x - place, y - up), 4.4, 9.0))
    metal(np.where(y < 7, bump(y - 3.5, 3.7, 7.0), 0))
    metal(np.where(y > BAR - 7, bump(y - BAR + 3.5, 3.7, 6.0), 0))
    for place in range(16, width, 32):              # studs on the top rail
        if period or not any(abs(place - c) < 14 for c in (224, 441, 640, 839, 1056)):
            metal(np.where(y < 8, bump(np.hypot(x - place, y - 3.5), 4.2, 9.5), 0))
    rust = np.clip(rough * 0.45 + 0.4, 0, 1)[..., None]
    colour = V([0.055, 0.047, 0.041]) * (1 + 0.18 * rough[..., None])
    colour = np.where(iron[..., None] > 0, V([0.12, 0.108, 0.095]) * (1 - rust) + V([0.115, 0.06, 0.035]) * rust, colour)
    return height, np.clip(colour, 0, 1)


def slab(height, colour, middle):
    """Turns a height map into a mesh that stands at the bottom of the image."""
    rows, columns = height.shape
    height = np.vstack([height[:1] * 0 - 30, height])           # the top edge goes back into the dark
    colour = np.vstack([colour[:1], colour])
    y, x = np.mgrid[:rows + 1, :columns].astype(float)
    y = np.maximum(y - 1, 0)
    v = np.stack([(x / 2 - middle) / SCALE, 0.05 - height / SCALE, (DEMON[1] - HEIGHT + BAR - y / 2) / SCALE], -1).reshape(-1, 3)
    i = (np.arange(rows)[:, None] * columns + np.arange(columns - 1)).ravel()
    return v, np.stack([i, i + columns, i + columns + 1, i + 1], -1), colour.reshape(-1, 3)


LOOKS = {
    # colour in the hollows, colour on the surfaces (None: its own), colour on worn edges, metal, roughness
    "skin": ((0.006, 0.002, 0.002), (0.075, 0.02, 0.014), (0.46, 0.2, 0.12), 0.1, 0.5),
    "wing": ((0.012, 0.003, 0.003), (0.095, 0.013, 0.01), (0.34, 0.1, 0.06), 0.05, 0.5),
    "horn": ((0.02, 0.013, 0.008), (0.17, 0.125, 0.085), (0.62, 0.52, 0.38), 0.0, 0.38),
    "gold": ((0.05, 0.022, 0.006), (0.62, 0.36, 0.1), (1.0, 0.76, 0.38), 0.95, 0.3),
    "marble": ((0.05, 0.036, 0.027), (0.32, 0.265, 0.21), (0.62, 0.55, 0.46), 0.0, 0.45),
    "robe": ((0.012, 0.014, 0.022), (0.085, 0.09, 0.115), (0.42, 0.42, 0.42), 0.0, 0.6),
    "feather": ((0.012, 0.012, 0.016), (0.21, 0.2, 0.185), (0.62, 0.59, 0.54), 0.0, 0.6),
    "hair": ((0.03, 0.016, 0.007), (0.2, 0.12, 0.055), (0.58, 0.4, 0.22), 0.0, 0.5),
    "rock": ((0.01, 0.009, 0.008), (0.07, 0.06, 0.052), (0.24, 0.21, 0.17), 0.0, 0.75),
    "bone": ((0.02, 0.013, 0.008), (0.2, 0.165, 0.115), (0.5, 0.44, 0.33), 0.0, 0.6),
    "bar": ((0.006, 0.005, 0.005), None, (0.3, 0.26, 0.21), 0.25, 0.55),
}


def material(name, bpy):
    """Old stone or bronze: dirt gathers in the hollows and edges are worn bright."""
    deep, base, worn, metal, rough = LOOKS[name]
    stone = bpy.data.materials.new(name)
    stone.use_nodes = True
    nodes, link = stone.node_tree.nodes, stone.node_tree.links.new
    shader = nodes["Principled BSDF"]
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Roughness"].default_value = rough
    hollow = nodes.new("ShaderNodeAmbientOcclusion"); hollow.inputs["Distance"].default_value = 0.22
    edges = nodes.new("ShaderNodeNewGeometry")
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.5, 0.6
    link(edges.outputs["Pointiness"], ramp.inputs["Fac"])
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 9; noise.inputs["Detail"].default_value = 8
    mixes = []
    for a, b in ((deep, base), (None, worn)):
        m = nodes.new("ShaderNodeMix"); m.data_type = "RGBA"
        if a: m.inputs[6].default_value = (*a, 1)
        m.inputs[7].default_value = (*(b or (0, 0, 0)), 1)
        mixes.append(m)
    if base is None:            # the bar brings its own colours
        own = nodes.new("ShaderNodeVertexColor"); own.layer_name = "colour"
        link(own.outputs["Color"], mixes[0].inputs[7])
    power = nodes.new("ShaderNodeMath"); power.operation = "POWER"; power.inputs[1].default_value = 2.2
    link(hollow.outputs["AO"], power.inputs[0]); link(power.outputs[0], mixes[0].inputs[0])
    link(mixes[0].outputs[2], mixes[1].inputs[6])
    times = nodes.new("ShaderNodeMath"); times.operation = "MULTIPLY"
    link(ramp.outputs["Color"], times.inputs[0]); link(noise.outputs["Fac"], times.inputs[1])
    link(times.outputs[0], mixes[1].inputs[0])
    link(mixes[1].outputs[2], shader.inputs["Base Color"])
    if base is not None:
        bump = nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.3; bump.inputs["Distance"].default_value = 0.03
        grain = nodes.new("ShaderNodeTexNoise"); grain.inputs["Scale"].default_value = 22; grain.inputs["Detail"].default_value = 6
        link(grain.outputs["Fac"], bump.inputs["Height"]); link(bump.outputs["Normal"], shader.inputs["Normal"])
    return stone


def render(parts, wide, high, middle, path, samples, left=0, glows=()):
    """parts: (look, vertices, faces, colours or None). middle: the pixel at the world's x = 0.
    left: the first pixel to render. glows: (place, size, colour, strength)."""
    import bpy, mathutils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    looks = {}
    for look, v, f, colours in parts:
        mesh = bpy.data.meshes.new(look)
        sides = f.shape[1]
        mesh.vertices.add(len(v)); mesh.vertices.foreach_set("co", v.astype(np.float32).ravel())
        mesh.loops.add(f.size); mesh.loops.foreach_set("vertex_index", f.astype(np.int32).ravel())
        mesh.polygons.add(len(f)); mesh.polygons.foreach_set("loop_start", np.arange(0, f.size, sides, dtype=np.int32))
        mesh.update(calc_edges=True)
        mesh.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
        if colours is not None:
            layer = mesh.color_attributes.new("colour", "FLOAT_COLOR", "POINT")
            layer.data.foreach_set("color", np.c_[colours, np.ones(len(colours))].ravel())
        looks.setdefault(look, None)
        looks[look] = looks[look] or material(look, bpy)
        mesh.materials.append(looks[look])
        scene.collection.objects.link(bpy.data.objects.new(look, mesh))

    def ball(place, size, colour, strength):
        m = bpy.data.materials.new("glow"); m.use_nodes = True
        p = m.node_tree.nodes["Principled BSDF"]
        p.inputs["Emission Color"].default_value = (*colour, 1)
        p.inputs["Emission Strength"].default_value = strength
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=size, location=place)
        bpy.ops.object.shade_smooth()
        bpy.context.object.data.materials.append(m)
        return bpy.context.object

    def lamp(place, at, power, size, colour):
        data = bpy.data.lights.new("lamp", "AREA")
        data.energy, data.size, data.color = power, size, colour
        o = bpy.data.objects.new("lamp", data); o.location = place
        o.rotation_euler = (mathutils.Vector(at) - o.location).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(o)

    for place, size, colour, strength in glows or ():
        ball(place, size, colour, strength)
    # The globes leave holes in the picture and throw their colour on what is near.
    d, a = (DEMON[0] - middle) / SCALE, (ANGEL[0] - middle) / SCALE
    if left < DEMON[0] < left + wide and glows is not None:
        ball((d, 0, 0), 1.0, (1.0, 0.05, 0.03), 0.9).is_holdout = True
        lamp((d + 3.2, 1.8, 3.6), (d - 1, 0, 0.8), 260, 1.0, (1.0, 0.45, 0.25))
        lamp((d - 4.5, -2, 2.5), (d - 1.6, 0, 0.6), 90, 1.0, (1.0, 0.7, 0.45))
    if left < ANGEL[0] < left + wide and glows is not None:
        ball((a, 0, 0), 1.0, (0.08, 0.25, 1.0), 0.9).is_holdout = True
        lamp((a - 3.2, 1.8, 3.6), (a + 1, 0, 0.8), 260, 1.0, (0.5, 0.68, 1.0))
        lamp((a + 4.5, -2, 2.5), (a + 1.6, 0, 0.6), 60, 1.0, (0.85, 0.9, 1.0))
    for way, power, colour in (((3.5, 4, -4.4), 3.6, (1.0, 0.9, 0.78)), ((0, 6, 0.1), 0.35, (0.8, 0.85, 1.0))):
        data = bpy.data.lights.new("sun", "SUN")
        data.energy, data.color, data.angle = power, colour, 0.2
        o = bpy.data.objects.new("sun", data)
        o.rotation_euler = mathutils.Vector(way).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(o)

    down = math.radians(8)
    camera = bpy.data.cameras.new("camera"); camera.type = "ORTHO"
    camera.ortho_scale = max(wide, high) / SCALE
    camera.shift_x = (left + wide / 2 - middle) / max(wide, high)
    camera.shift_y = (high - (HEIGHT - DEMON[1]) - high / 2) / max(wide, high)
    view = bpy.data.objects.new("camera", camera)
    view.location = (0, -10 * math.cos(down), 10 * math.sin(down))
    view.rotation_euler = (math.pi / 2 - down, 0, 0)
    scene.collection.objects.link(view)
    scene.camera = view
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    scene.render.film_transparent = True
    scene.render.resolution_x, scene.render.resolution_y = wide * LARGER, high * LARGER
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def finish(big, out, globes=()):
    """Adds the shadow the hands throw on the globes."""
    from PIL import Image, ImageFilter
    a = np.array(Image.open(big).convert("RGBA")).astype(float) / 255
    n = LARGER
    y, x = (np.mgrid[:a.shape[0], :a.shape[1]] + 0.5) / n
    ball = sum((np.clip((SCALE - np.hypot(x - g[0], y - g[1])) * n + 0.5, 0, 1) for g in globes), np.zeros(x.shape))
    shadow = np.clip(gaussian_filter(np.roll(a[..., 3], (4 * n, 2 * n), (0, 1)), 3.5 * n), 0, 1) * 0.75 * ball
    alpha = a[..., 3] + shadow * (1 - a[..., 3])
    rgb = a[..., :3] * (a[..., 3] / np.maximum(alpha, 1e-4))[..., None]
    rgb = np.clip(rgb, 0, 1) ** 1.25 * 1.06          # deeper shadows, for a grimmer look
    done = Image.fromarray((np.clip(np.dstack([rgb, alpha]), 0, 1) * 255).astype("uint8"))
    done.filter(ImageFilter.UnsharpMask(1.2, 60, 0)).save(out)


def place(mesh, at, flip=False):
    v, f = mesh
    return v * ([-1, 1, 1] if flip else [1, 1, 1]) + V(at), f[:, ::-1] if flip else f, None


def figure(make, globe):
    """The parts and glows of the demon, or of the angel, who is made the same way round and then flipped."""
    x, flip = (globe[0] - WIDTH / 2) / SCALE, make is angel
    meshes, glows = make(STEP)
    parts = [(look, *place(mesh, (x, 0, 0), flip)) for look, mesh in meshes] + [("rock", *place(pedestal(), (x, 0, 0), flip))]
    return parts, [((x + at[0] * (-1 if flip else 1), at[1], at[2]), *rest) for at, *rest in glows]


def everything():
    """All parts of the bar and its figures, and what glows."""
    parts, glows = figure(demon, DEMON)
    more, others = figure(angel, ANGEL)
    parts += more + [("bar", *slab(*carve(WIDTH), WIDTH / 2))]
    for make, look, globe in ((tail, "skin", DEMON), (train, "robe", ANGEL)):
        clay = Clay(STEP, (0.5, -0.7, -1.2), (4.6, 0.9, 0.9))
        make(clay)
        parts.append((look, *place(clay.mesh(scales=0.012 if make is tail else 0), ((globe[0] - WIDTH / 2) / SCALE, 0, 0), make is train)))
    clay = Clay(STEP / 1.5, (-0.12, -0.5, -0.4), (0.9, 0.4, 0.5))
    skull(clay)
    parts.append(("bone", *place(clay.mesh(True), (0, -0.12, 0.02))))
    return parts, glows + others


if __name__ == "__main__":
    args = sys.argv[1:]
    folder = next((a for a in args if a not in ("demon", "angel")), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "ui"))
    if "demon" in args or "angel" in args:      # a quick look at one figure
        STEP = 0.016
        which, globe, left = (demon, DEMON, 0) if "demon" in args else (angel, ANGEL, WIDTH - 236)
        parts, glows = figure(which, globe)
        render(parts, 236, HEIGHT, WIDTH / 2, "/tmp/figure_%s.png" % which.__name__, 14, left, glows)
        finish("/tmp/figure_%s.png" % which.__name__, os.path.join(folder, which.__name__ + "_test.png"), [(globe[0] - left, globe[1])])
    else:
        parts, glows = everything()
        render(parts, WIDTH, HEIGHT, WIDTH / 2, "/tmp/bar_large.png", 48, 0, glows)
        finish("/tmp/bar_large.png", os.path.join(folder, "bottom_bar.png"), (DEMON, ANGEL))
        height, colour = carve(SIDE * 3, SIDE)
        render([("bar", *slab(height, colour, SIDE * 1.5))], SIDE, BAR + 4, SIDE / 2, "/tmp/side_large.png", 48, 0, None)
        finish("/tmp/side_large.png", os.path.join(folder, "bottom_bar_side.png"))
