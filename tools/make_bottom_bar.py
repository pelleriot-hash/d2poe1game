"""Sculpts and renders the bar at the bottom of the screen, in assets/ui: the demon and the
angel that hold the globes, and the plain dark stone that joins them.

The figures are built from smoothly blended solids and the bar from a height map. Both are
turned into meshes and rendered together with Blender, so they share light and shadow.
Needs Python with bpy (Blender), numpy, scipy, scikit-image and Pillow.
The figures are in globe_figures.py and the sculpting tools in clay.py.
Run: python make_bottom_bar.py [output folder]
or, for a quick look at one part: python make_bottom_bar.py demon | angel | middle | sides [output folder]

Units: the globe is a ball of radius 1 around the origin. x is right, y is away, z is up.
"""
import math, os, sys
import numpy as np
from scipy.ndimage import gaussian_filter
from clay import Clay, V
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
STEP = 0.0105                   # size of the grid the figures are sculpted on


def ring():
    """The plain iron ring that holds a globe."""
    c = Clay(STEP, (-1.35, -0.45, -1.35), (1.35, 0.35, 1.35))
    at = lambda a, r, y=0.0: V([math.cos(a) * r, y, math.sin(a) * r])
    turns = np.linspace(0, 2 * math.pi, 121)
    for a, b in zip(turns, turns[1:]):
        c.limb(at(a, 1.06), at(b, 1.06), 0.05, 0.05, 0.01)
        c.limb(at(a, 1.03, -0.05), at(b, 1.03, -0.05), 0.014, 0.014, 0.006)
    return c.mesh(wear=0.15)


def carve(width, period=None):
    """The height map of the bar in pixels, and its colours: smooth dark slate, with thin worn
    gold only around what the player uses."""
    n = LARGER
    y, x = (np.mgrid[:BAR * n, :width * n] + 0.5) / n
    size = (period or width) * n
    noise = lambda power, low: np.tile(clouds(size, power, low), (1, width * n // size))[:BAR * n]
    many = size / 256
    rough, fine = noise(1.7, 2 * many), gaussian_filter(noise(0.8, 12 * many), 1.2, mode="wrap")
    bump = lambda d, half, high: high * np.sqrt(np.clip(1 - (d / half) ** 2, 0, 1))
    height = rough * 0.3 + fine * 0.04
    gold = np.zeros_like(x, bool)
    if period is None:
        for left, up, wide, high in HOLLOWS:
            d = np.maximum(np.maximum(left - x, x - left - wide), np.maximum(up - y, y - up - high))
            height = np.where(d <= 0, -6 + rough * 0.1, height)
            line = np.abs(d - 1.2) < 1.2
            height = np.where(line, 1.0 + bump(d - 1.2, 1.3, 1.8) + fine * 0.15, height)
            gold |= line
        for place in (224, 441, 839, 1056):         # plain joints between the slabs
            d = np.abs(x - place)
            height = np.where(d < 4, 1.5 + bump(d, 4.5, 2.5) + fine * 0.12, np.where(d < 5.2, -2.5, height))
    # One moulding along the top with a line of gold under it.
    height = np.where(y < 4.6, 1.5 + bump(y - 2.2, 2.6, 3.0) + rough * 0.2 + fine * 0.12, height)
    line = np.abs(y - 5.4) < 0.8
    height = np.where(line, 1.0 + bump(y - 5.4, 0.9, 1.4), height)
    gold |= line
    stone = V([0.12, 0.121, 0.126]) * (1 + 0.28 * rough[..., None])
    golds = V([0.36, 0.25, 0.115]) * (1 + 0.2 * rough[..., None])
    return height, np.clip(np.where(gold[..., None], golds, stone), 0, 1), np.ones_like(gold)


def slab(height, colour, there, middle):
    """Turns a height map into a mesh that stands at the bottom of the image."""
    rows, columns = height.shape
    y, x = np.mgrid[:rows, :columns].astype(float)
    back = there & ~np.vstack([np.zeros((1, columns), bool), there[:-1]])       # the top edge goes back into the dark
    height = np.where(back, -3, height)
    v = np.stack([(x / LARGER - middle) / SCALE, 0.12 - height / SCALE, (DEMON[1] - HEIGHT + (rows - y) / LARGER) / SCALE], -1).reshape(-1, 3)
    i = np.arange(rows * columns).reshape(rows, columns)
    whole = there[:-1, :-1] & there[1:, :-1] & there[:-1, 1:] & there[1:, 1:]
    f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1)[whole]
    return v, f, colour.reshape(-1, 3)


LOOKS = {
    # colour in the hollows, colour on the surfaces (None: its own), colour on worn edges, metal, roughness
    "figure": ((0.004, 0.004, 0.0045), (0.125, 0.127, 0.132), (0.5, 0.5, 0.49), 0.25, 0.5),
    "iron": ((0.003, 0.003, 0.0035), (0.1, 0.1, 0.103), (0.6, 0.6, 0.6), 0.75, 0.4),
    "bar": ((0.003, 0.003, 0.003), None, (0.42, 0.41, 0.39), 0.35, 0.45),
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
    hollow = nodes.new("ShaderNodeAmbientOcclusion"); hollow.inputs["Distance"].default_value = 0.28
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
    power = nodes.new("ShaderNodeMath"); power.operation = "POWER"; power.inputs[1].default_value = 2.6
    stain = nodes.new("ShaderNodeMath"); stain.operation = "MULTIPLY_ADD"       # uneven, as if weathered
    stain.inputs[1].default_value, stain.inputs[2].default_value = 1.7, 0.02
    link(noise.outputs["Fac"], stain.inputs[0])
    dirt = nodes.new("ShaderNodeMath"); dirt.operation = "MULTIPLY"; dirt.use_clamp = True
    link(hollow.outputs["AO"], power.inputs[0]); link(power.outputs[0], dirt.inputs[0]); link(stain.outputs[0], dirt.inputs[1])
    link(dirt.outputs[0], mixes[0].inputs[0])
    link(mixes[0].outputs[2], mixes[1].inputs[6])
    times = nodes.new("ShaderNodeMath"); times.operation = "MULTIPLY"
    link(ramp.outputs["Color"], times.inputs[0]); link(noise.outputs["Fac"], times.inputs[1])
    link(times.outputs[0], mixes[1].inputs[0])
    link(mixes[1].outputs[2], shader.inputs["Base Color"])
    if base is not None:
        bump = nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.3; bump.inputs["Distance"].default_value = 0.02
        grain = nodes.new("ShaderNodeTexNoise"); grain.inputs["Scale"].default_value = 34; grain.inputs["Detail"].default_value = 6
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
    # The globes leave holes in the picture and throw a little of their colour on what is near.
    d, a = (DEMON[0] - middle) / SCALE, (ANGEL[0] - middle) / SCALE
    for x, colour, side in ((d, (0.6, 0.03, 0.02), 1), (a, (0.03, 0.09, 0.55), -1)):
        if glows is not None and left < x * SCALE + middle < left + wide:
            ball((x, 0, 0), 1.0, colour, 0.22).is_holdout = True
            lamp((x + side * 2.6, 2.2, 3.4), (x - side, 0, 0.8), 170, 0.8, (0.8, 0.88, 1.0))
            lamp((x - side * 4.0, -1.5, 3.2), (x - side * 1.6, 0, 0.6), 130, 0.8, (0.85, 0.9, 1.0))
    for way, power, colour in (((2.6, 3.4, -4.6), 4.8, (1.0, 0.97, 0.92)), ((0, 6, 0.1), 0.16, (0.8, 0.85, 1.0))):
        data = bpy.data.lights.new("sun", "SUN")
        data.energy, data.color, data.angle = power, colour, 0.09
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
    a[-5:] = a[-6]              # the camera looks down a little, so the bar ends just above the bottom edge
    n = LARGER
    y, x = (np.mgrid[:a.shape[0], :a.shape[1]] + 0.5) / n
    ball = sum((np.clip((SCALE - np.hypot(x - g[0], y - g[1])) * n + 0.5, 0, 1) for g in globes), np.zeros(x.shape))
    shadow = np.clip(gaussian_filter(np.roll(a[..., 3], (4 * n, 2 * n), (0, 1)), 3.5 * n), 0, 1) * 0.75 * ball
    alpha = a[..., 3] + shadow * (1 - a[..., 3])
    rgb = a[..., :3] * (a[..., 3] / np.maximum(alpha, 1e-4))[..., None]
    # Nearly without colour, with black hollows and bright edges, like old pewter.
    grey = rgb @ V([0.3, 0.55, 0.15])
    rgb = grey[..., None] + (rgb - grey[..., None]) * 0.62
    soft = gaussian_filter(grey, 5 * n)
    detail = grey - gaussian_filter(grey, 1.5 * n)
    curve_ = np.clip(grey + 0.45 * (grey - soft) + 0.2 * detail, 0, 1)
    curve_ = 1.22 * curve_ ** 1.6
    rgb = rgb * (curve_ / np.maximum(grey, 1e-3))[..., None]
    rng = np.random.default_rng(2)
    rgb = rgb * (1 + 0.025 * rng.normal(size=grey.shape))[..., None]
    done = Image.fromarray((np.clip(np.dstack([rgb, alpha]), 0, 1) * 255).astype("uint8"))
    done.filter(ImageFilter.UnsharpMask(1.0, 35, 0)).save(out)


def place(mesh, at, flip=False):
    v, f = mesh
    return v * ([-1, 1, 1] if flip else [1, 1, 1]) + V(at), f[:, ::-1] if flip else f, None


def figure(make, globe):
    """The parts of the demon or the angel, with the ring of the globe."""
    x, flip = (globe[0] - WIDTH / 2) / SCALE, make is angel
    return [(look, *place(mesh, (x, 0, 0), flip)) for look, mesh in make(STEP) + [("iron", ring())]]


def stonework():
    """The bar itself."""
    return [("bar", *slab(*carve(WIDTH), WIDTH / 2))]


if __name__ == "__main__":
    args = sys.argv[1:]
    folder = next((a for a in args if a not in ("demon", "angel", "middle", "sides")), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "ui"))
    look = next((a for a in args if a in ("demon", "angel", "middle")), None)
    if look:                    # a quick look at one part
        STEP = 0.016
        left = {"demon": 0, "angel": WIDTH - 300, "middle": 430}[look]
        parts = stonework() + (figure(demon, DEMON) if look == "demon" else figure(angel, ANGEL) if look == "angel" else [])
        render(parts, 300, HEIGHT, WIDTH / 2, "/tmp/part_%s.png" % look, 12, left)
        finish("/tmp/part_%s.png" % look, os.path.join(folder, look + "_test.png"), [(g[0] - left, g[1]) for g in (DEMON, ANGEL)])
    else:
        if "sides" not in args:
            render(stonework() + figure(demon, DEMON) + figure(angel, ANGEL), WIDTH, HEIGHT, WIDTH / 2, "/tmp/bar_large.png", 40)
            finish("/tmp/bar_large.png", os.path.join(folder, "bottom_bar.png"), (DEMON, ANGEL))
        render([("bar", *slab(*carve(SIDE * 3, SIDE), SIDE * 1.5))], SIDE, BAR + 4, SIDE / 2, "/tmp/side_large.png", 40, 0, None)
        finish("/tmp/side_large.png", os.path.join(folder, "bottom_bar_side.png"))
