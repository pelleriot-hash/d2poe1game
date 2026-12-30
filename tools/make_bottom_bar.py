"""Sculpts and renders the bar at the bottom of the screen, in assets/ui: the demon and the
angel that hold the globes, and the carved stone and iron that joins them.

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
from scipy.spatial import cKDTree
from clay import Clay, V
from globe_figures import angel, demon
from make_window_art import clouds

WIDTH, HEIGHT = 1280, 230       # pixels of the finished image, which is the bottom of the screen
SCALE = 62.0                    # pixels per unit, so also the radius of the globes
DEMON, ANGEL = (165, 158), (1115, 158)      # where the middles of the globes are in the image
BAR = 84                        # height of the bar itself
CORNER = 152                    # height of the raised ends
SIDE = 128                      # width of the repeating piece for wide screens
# Hollows in the bar for things the game draws: x, y from the top of the bar, width, height.
HOLLOWS = [(232, 8, 200, 70), (848, 8, 200, 70), (460, 58, 360, 14)]
LARGER = 2                      # the images are made this much larger, to stay sharp on big screens
STEP = 0.0105                   # size of the grid the figures are sculpted on


def ring():
    """The iron ring that holds a globe, bound with thorny branches."""
    c = Clay(STEP, (-1.35, -0.45, -1.35), (1.35, 0.35, 1.35))
    at = lambda a, r, y=0.0: V([math.cos(a) * r, y, math.sin(a) * r])
    turns = np.linspace(0, 2 * math.pi, 121)
    for a, b in zip(turns, turns[1:]):
        c.limb(at(a, 1.055), at(b, 1.055), 0.042, 0.042, 0.01)
        c.limb(at(a, 1.1, -0.045), at(b, 1.1, -0.045), 0.016, 0.016, 0.006)
        c.limb(at(a, 1.03, -0.07), at(b, 1.03, -0.07), 0.014, 0.014, 0.006)
    for a in turns[::4]:
        c.limb(at(a, 1.03, -0.07), at(a, 1.1, -0.05), 0.013, 0.013, 0.006)
    rng = np.random.default_rng(6)
    for turn in (0.0, 2.1, 4.2):        # branches wound around its lower half
        angles = np.linspace(math.radians(195), math.radians(375), 40)
        path = [at(a, 1.075 + 0.055 * math.cos(9 * a + turn), -0.02 - 0.09 * math.sin(9 * a + turn)) for a in angles]
        c.tube(path, [0.012, 0.03, 0.034, 0.03, 0.012], 0.006, 3)
        for p, a in list(zip(path, angles))[3::4]:
            c.limb(p, p + at(a + rng.uniform(-0.8, 0.8), 0.1, -0.05), 0.02, 0.003, 0.008)
    return c.mesh(wear=0.4)


def branches(c):
    """Dead, thorny wood that grows from the figure along the top of the bar."""
    rng = np.random.default_rng(12)
    for y, high, reach, thick in ((-0.12, 0.27, 4.3, 0.058), (0.02, 0.33, 3.3, 0.046), (-0.2, 0.2, 2.7, 0.04), (0.1, 0.25, 3.8, 0.036)):
        xs = np.linspace(0.8, reach, 13)
        path = [(x, y + rng.uniform(-0.05, 0.05), high + rng.uniform(-0.055, 0.055) - 0.05 * (x > reach - 0.4)) for x in xs]
        c.tube(path, [thick, thick * 0.9, thick * 0.6, 0.006], 0.008, 6)
        for i in range(1, 12):
            p, side = V(path[i]), rng.choice([-1, 1])
            size = thick * np.interp(i, [0, 12], [1, 0.45])
            c.tube([p, p + V([0.05, -0.02, 0.05 * side]), p + V([0.13, -0.03, 0.13 * side if side > 0 else -0.08])], [size * 0.6, size * 0.4, 0.003], 0.008, 4)
            if i % 3 == 1:
                twig = p + V([0.32, -0.03, 0.17 + 0.1 * rng.random()])
                c.tube([p, (p + twig) / 2 + V([0, 0, -0.03]), twig], [size * 0.55, size * 0.4, 0.004], 0.008, 5)


def finial(c):
    """The small gothic spire on top of a pillar."""
    c.limb((0, 0, -0.1), (0, 0, 0.06), 0.085, 0.075, 0.01)
    c.limb((0, 0, 0.05), (0, 0, 0.4), 0.062, 0.004, 0.01)
    for z in (0.12, 0.2, 0.28):
        for x, y in ((1, 0), (-1, 0), (0, -1)):
            size = 0.075 * (1 - z * 1.7)
            c.tube([(0, 0, z), (x * (size + 0.03), y * (size + 0.03), z + 0.005), (x * (size + 0.045), y * (size + 0.045), z + 0.04)], [0.024, 0.02, 0.008], 0.008, 4)


def skull(c):
    """An old skull without its jaw, for the middle of the bar."""
    c.blob((0, 0.04, 0.12), (0.2, 0.25, 0.2), k=0.04)
    c.blob((0, -0.1, 0.13), (0.15, 0.13, 0.13), k=0.05)            # forehead
    c.blob((0, -0.1, -0.06), (0.1, 0.12, 0.13), k=0.05)            # upper jaw
    c.tube([(0.05, -0.2, -0.045), (0.125, -0.165, -0.035), (0.175, -0.05, -0.005), (0.18, 0.06, 0.01)], [0.02, 0.036, 0.026, 0.018], 0.02, 6)
    c.tube([(0.015, -0.215, 0.09), (0.07, -0.222, 0.105), (0.14, -0.165, 0.075), (0.165, -0.12, 0.02)], [0.018, 0.024, 0.024, 0.02], 0.018, 6)
    c.blob((0.075, -0.2, 0.035), (0.05, 0.1, 0.044), (0, 14, 0), k=0.014, cut=True)
    c.blob((0.17, 0.0, 0.08), (0.03, 0.09, 0.07), k=0.03, cut=True)            # temple
    c.tube([(0, -0.225, 0.045), (0, -0.25, 0.005)], [0.016, 0.014], 0.012, 4)
    c.limb((0.005, -0.25, -0.02), (0.02, -0.24, -0.065), 0.01, 0.02, 0.008, cut=True)
    c.blob((0.1, -0.13, -0.115), (0.035, 0.06, 0.035), k=0.02, cut=True)        # under the cheekbone
    for i, x in enumerate((0.013, 0.037, 0.058, 0.074)):
        y = -0.215 + 14 * x * x
        c.limb((x, y, -0.13), (x, y + 0.004, -0.185 + 0.006 * i), 0.0135, 0.009, 0.004)
    c.tube([(0.03, -0.2, 0.26), (0.055, -0.17, 0.2), (0.045, -0.2, 0.15), (0.075, -0.2, 0.12)], [0.003, 0.006, 0.006, 0.003], 0.004, 5, cut=True)


def spiral(x, y, size, turn, way, turns=1.35):
    """Points and thicknesses of a curl of ironwork that starts at x, y."""
    t = np.linspace(0, 1, 60)
    r = size * (1 - t) ** 0.8
    a = turn + way * t * turns * 2 * math.pi
    middle = V([x, y]) - V([math.cos(turn), math.sin(turn)]) * size
    return np.stack([middle[0] + r * np.cos(a), middle[1] + r * np.sin(a)], -1), np.interp(t, [0, 0.3, 0.92, 1], [1.1, 2.0, 1.2, 2.2])


def filigree(left, top, wide, high):
    """Gothic ironwork that fills a panel: two crossing stems with curls and leaves, the same above and below."""
    points, sizes = [], []
    count = max(1, round(wide / 26))
    step = wide / count
    t = np.linspace(0, 1, int(wide * 2))
    for side in (-1, 1):
        points.append(np.stack([left + t * wide, side * high * 0.3 * np.sin(t * count * math.pi)], -1)); sizes.append(np.full(len(t), 2.0))
        for i in range(count):
            x = left + (i + 0.5) * step
            for way in (-1, 1):         # a curl on each side of the point, and leaves between them
                p, r = spiral(x + way * step * 0.2, side * high * 0.2, high * 0.15, 0 if way < 0 else math.pi, way * side)
                points.append(p); sizes.append(r * 0.8)
                s = np.linspace(0, 1, 16)[:, None]
                p = V([left + i * step, side * high * 0.12]) + s * V([way * step * 0.18, side * high * 0.3]) + np.sin(s * 3) * V([way * 1.5, 0])
                points.append(p); sizes.append(2.1 * np.sin(s[:, 0] * 2.7 + 0.4))
            s = np.linspace(0, 1, 16)
            points.append(np.stack([0 * s + x, side * high * (0.3 + 0.17 * s)], -1)); sizes.append(2.6 * np.sin(s * 2.7 + 0.4))
    p, s = np.concatenate(points), np.concatenate(sizes)
    p[:, 1] += top + high / 2
    keep = (p[:, 0] > left) & (p[:, 0] < left + wide) & (p[:, 1] > top) & (p[:, 1] < top + high) & (s > 0.3)
    return p[keep], s[keep]


def contour(x):
    """How high the stonework stands at a distance x from the end of the bar."""
    return BAR + 66 * np.clip(1 - x / 205, 0, 1) ** 1.3


def carve(width, period=None):
    """The height map of the bar in pixels, its colours, and which part of it is there."""
    n = LARGER
    tall = BAR if period else CORNER
    y, x = (np.mgrid[:tall * n, :width * n] + 0.5) / n
    y -= tall - BAR             # 0 is the top of the bar, and the ends rise above it
    size = (period or width) * n
    noise = lambda power, low: np.tile(clouds(size, power, low), (1, width * n // size))[:tall * n]
    many = size / 256
    rough, fine = noise(1.4, 3 * many), noise(0.7, 16 * many)
    bump = lambda d, half, high: high * np.sqrt(np.clip(1 - (d / half) ** 2, 0, 1))
    end = np.minimum(x, width - x)
    top = np.zeros_like(x) if period else BAR - contour(end)
    split = np.exp(-(cracked(size, int(9 * many))[:tall * n] if period is None else 0 * x) * 3)
    fine = gaussian_filter(fine, 1.2, mode="wrap") * 1.2
    height = rough * 0.55 + fine * 0.13 - (1 - split) * 0.9
    iron, bronze = np.zeros_like(x, bool), np.zeros_like(x, bool)

    def metal(shape, on=None, gold=False):
        nonlocal height, iron, bronze
        on = shape > 0 if on is None else on
        height = np.where(on, np.maximum(shape + 1.0 + rough * 0.3 + fine * 0.2, height), height)
        if gold:
            bronze = bronze | on
        else:
            iron = iron | on

    def moulded(d, depth, wide=6.0):
        """A stepped stone frame around a hollow. d is the distance outside of it."""
        nonlocal height
        height = np.where((d > 0) & (d < wide), 2.6 + bump(d - wide * 0.62, wide * 0.4, 2.2) + fine * 0.2, height)
        metal(bump(d - 1.1, 1.3, 2.2), gold=True)
        height = np.where(d <= 0, -depth + fine * 0.06 + rough * 0.12, height)

    def ironwork(left, up, wide, high, depth=5.5):
        nonlocal height
        inside = (x > left) & (x < left + wide) & (y > up) & (y < up + high)
        height = np.where(inside, -depth + fine * 0.2, height)
        p, s = filigree(left + 2, up + 1, wide - 4, high - 2)
        d, i = cKDTree(p).query(np.stack([x[inside], y[inside]], -1))
        shape = np.zeros_like(x)
        shape[inside] = s[i] * 1.7 * np.sqrt(np.clip(1 - (d / s[i]) ** 2, 0, 1))
        height = np.where(shape > 0, -depth + 2.4 + shape * 1.5, height)
        iron[shape > 0] = True

    def panel(left, up, wide, high):
        """Ironwork in a thin frame."""
        nonlocal height
        ironwork(left, up, wide, high)
        d = np.maximum(np.maximum(left - x, x - left - wide), np.maximum(up - y, y - up - high))
        height = np.where((d > 0) & (d < 3.4), 2.2 + bump(d - 2.0, 1.6, 2.0), height)
        metal(bump(d - 0.9, 1.1, 2.0), gold=True)

    if period:
        for left in range(0, width, period):
            panel(left + 9, 14, period - 18, 56)
    if period is None:
        # Gothic windows in the raised ends, and in the outer panel below them.
        for place in (28, 62, 96):
            for middle in (place, width - place):
                base = 74.0
                head = -34.0 + place * 0.3
                d = lancet(x - middle, y, 11.0, head, base)
                height = np.where((d > 0) & (d < 4), 2.5 + bump(d - 2, 2.2, 2.5), height)
                height = np.where(d <= 0, -8 + fine * 0.3, height)
                for part in (-5.2, 5.2):
                    e = lancet(x - middle - part, y, 4.0, head + 17, base)
                    height = np.where((d <= 0) & (e > 0) & (e < 1.6), -2.5, height)
                height = np.where((d <= 0) & (np.abs(np.hypot(x - middle, y - head - 9) - 4.5) < 1.1), -2.5, height)
        # Hollows for the buttons, the skills and the XP bar.
        for left, up, wide, high in HOLLOWS:
            dx, dy = np.maximum(left - x, x - left - wide), np.maximum(up - y, y - up - high)
            moulded(np.maximum(dx, dy), 7, 4.5 if high < 20 else 5.0)
        # Ironwork over the XP bar, on both sides of the skull.
        for left in (454, 672):
            panel(left, 11, 154, 36)
        for place in (224, 441, 839, 1056, 6, 1274):        # buttresses
            d = np.abs(x - place)
            height = np.where(d < 8, 4.5 - (d > 5.4) * 2.0 + fine * 0.25 + rough * 0.35, height)
            e = lancet(x - place, y, 2.8, 13, 70)
            height = np.where(e <= 0, 0.5, height)
            for up in (6, 38, 77):
                height = np.where((d < 9) & (np.abs(y - up) < 2.6), 7.0 + bump(y - up, 2.8, 1.5), height)
    # Mouldings along the top and the bottom, with a line of bronze.
    edge = y - top
    height = np.where(edge < 7.5, 2.0 + bump(edge - 2.6, 2.8, 4.0) + bump(edge - 6.3, 1.3, 2.0) + rough * 0.35 + fine * 0.2, height)
    height = np.where(y > BAR - 6, 1.5 + bump(y - BAR + 3, 3.2, 3.6) + rough * 0.35 + fine * 0.2, height)
    metal(np.where(edge < 7, bump(edge - 4.9, 0.9, 2.5), 0), gold=True)
    notch = np.abs((x % 8) - 4)
    height = np.where((np.abs(edge - 2.6) < 2.6) & (notch > 3.4), height - 2.2, height)
    chips = noise(1.0, 8 * many)
    height = np.where((chips > 2.0) & (edge < 9), height - 3.0 * np.clip(chips - 2.0, 0, 1), height)
    stone = V([0.15, 0.15, 0.155]) * (1 + 0.3 * rough[..., None])
    metals = V([0.2, 0.2, 0.205]) * (1 + 0.15 * rough[..., None])
    golds = V([0.36, 0.25, 0.115]) * (1 + 0.2 * rough[..., None])
    colour = np.where(bronze[..., None], golds, np.where(iron[..., None], metals, stone))
    return height, np.clip(colour, 0, 1), edge > 0


def cracked(n, cells):
    """How near each point is to a crack, repeating at the edges: 0 is nowhere near."""
    rng = np.random.default_rng(21)
    points = rng.random((cells * cells // 6, 2)) * n
    wobble = clouds(n, 1.6, 6) * 7, clouds(n, 1.6, 6) * 7
    y, x = np.mgrid[:CORNER * LARGER, :n].astype(float)
    d, _ = cKDTree(points).query(np.stack([y + wobble[0][:len(y)], x + wobble[1][:len(y)]], -1), k=2)
    return np.exp(-((d[..., 1] - d[..., 0]) / 2.2) ** 2) * np.clip(clouds(n, 1.8, 4)[:len(y)] * 1.1, 0, 1)


def lancet(x, y, half, top, bottom):
    """The distance to a pointed gothic arch, negative inside. `top` is its tip."""
    spring = top + half * 1.73
    arch = np.hypot(np.abs(x) + half, y - spring) - 2 * half
    straight = np.abs(x) - half
    return np.maximum(np.where(y < spring, arch, straight), y - bottom)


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
    "wood": ((0.004, 0.0035, 0.003), (0.085, 0.078, 0.07), (0.42, 0.39, 0.34), 0.0, 0.6),
    "bone": ((0.005, 0.0045, 0.004), (0.2, 0.19, 0.17), (0.5, 0.48, 0.43), 0.0, 0.5),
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
    """The parts of the demon or the angel, with the ring of the globe and the branches."""
    x, flip = (globe[0] - WIDTH / 2) / SCALE, make is angel
    clay = Clay(STEP, (0.6, -0.5, -0.1), (4.5, 0.4, 0.75))
    branches(clay)
    meshes = make(STEP) + [("iron", ring()), ("wood", clay.mesh(wear=0.4))]
    return [(look, *place(mesh, (x, 0, 0), flip)) for look, mesh in meshes]


def stonework():
    """The bar itself, with its spires and the skull."""
    parts = [("bar", *slab(*carve(WIDTH), WIDTH / 2))]
    spire = Clay(STEP / 2, (-0.2, -0.2, -0.15), (0.2, 0.2, 0.45))
    finial(spire)
    for at in (6, 441, 839, 1274):
        high = contour(min(at, WIDTH - at)) - (HEIGHT - DEMON[1])
        parts.append(("iron", *place(spire.mesh(wear=0.2), ((at - WIDTH / 2) / SCALE, 0.1, high / SCALE))))
    clay = Clay(STEP / 2, (-0.05, -0.4, -0.4), (0.3, 0.35, 0.4))
    skull(clay)
    parts.append(("bone", *place(clay.mesh(True, wear=0.2), (0, 0.0, -0.13))))
    return parts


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
