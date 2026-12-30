"""Models the life and mana flasks and renders their inventory pictures, and the faint shape in an empty flask slot.

Each grade has its own bottle, the same one for life and mana. The bottles are turned on a lathe: SHAPES has their
outlines. Needs Python with bpy (Blender), numpy, scipy and Pillow. Give it ids such as giant_life_flask to make only those.
"""
import math
import os
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Matrix, Vector as V
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_camp_art import grim

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
W, H = 64, 128
GLASS = {"life": (0.20, 0.004, 0.005), "mana": (0.010, 0.035, 0.19)}
IRON, BRASS, SILVER = (0.16, 0.16, 0.17), (0.34, 0.21, 0.07), (0.42, 0.42, 0.44)

# For each grade: the outline from the foot to the neck as (radius, height), the sides (0 is round),
# the metal, and the heights of metal rings. A flask is 2 high and 1 wide.
SHAPES = {
    "small": ([(.20, .30), (.31, .36), (.35, .55), (.32, .78), (.17, .98), (.13, 1.12)], 0, None, []),
    "medium": ([(.24, .22), (.34, .28), (.37, .50), (.36, .85), (.19, 1.08), (.14, 1.26)], 0, IRON, []),
    "large": ([(.30, .16), (.37, .22), (.37, .95), (.33, 1.08), (.17, 1.22), (.14, 1.38)], 0, IRON, [.30]),
    "greater": ([(.17, .16), (.33, .30), (.42, .58), (.36, .88), (.18, 1.10), (.13, 1.40)], 0, IRON, []),
    "grand": ([(.30, .14), (.36, .20), (.40, .70), (.34, 1.05), (.18, 1.22), (.14, 1.42)], 6, IRON, [.24]),
    "giant": ([(.20, .12), (.38, .26), (.44, .56), (.42, .82), (.24, 1.12), (.15, 1.24), (.15, 1.44)], 0, BRASS, [.70]),
    "colossal": ([(.34, .10), (.42, .16), (.44, .92), (.38, 1.12), (.20, 1.26), (.16, 1.46)], 0, BRASS, [.24, .96]),
    "sacred": ([(.10, .26), (.24, .40), (.38, .72), (.40, .94), (.28, 1.16), (.14, 1.28), (.13, 1.48)], 0, BRASS, [.94]),
    "hallowed": ([(.16, .20), (.40, .44), (.44, .66), (.30, .92), (.16, 1.10), (.20, 1.22), (.13, 1.34), (.13, 1.50)], 8, BRASS, [.60]),
    "sanctified": ([(.12, .24), (.22, .34), (.30, .62), (.38, .98), (.34, 1.16), (.16, 1.28), (.13, 1.50)], 6, SILVER, [1.02]),
    "divine": ([(.14, .22), (.36, .38), (.45, .66), (.42, .90), (.22, 1.10), (.14, 1.22), (.14, 1.52)], 0, SILVER, [.50, .84]),
    "eternal": ([(.10, .26), (.30, .44), (.45, .76), (.36, 1.02), (.18, 1.18), (.21, 1.28), (.13, 1.40), (.13, 1.54)], 8, SILVER, [.44, .78]),
}


def material(name, colour, rough, metal=0.0, coat=0.0, bump=0.0, glow=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    b = n["Principled BSDF"]
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = coat, 0.06
    noise = n.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 5 if glow else 14, 6
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.32, 0.68
    ramp.color_ramp.elements[0].color = (*[c * 0.3 for c in colour], 1)
    ramp.color_ramp.elements[1].color = (*colour, 1)
    link(noise.outputs["Fac"], ramp.inputs["Fac"]); link(ramp.outputs["Color"], b.inputs["Base Color"])
    if glow:                                             # light that comes through the liquid, less at the edges
        facing = n.new("ShaderNodeLayerWeight"); facing.inputs["Blend"].default_value = 0.35
        turn = n.new("ShaderNodeMath"); turn.operation, turn.use_clamp = "MULTIPLY_ADD", True
        turn.inputs[1].default_value, turn.inputs[2].default_value = -glow * 1.5, glow
        link(facing.outputs["Facing"], turn.inputs[0]); link(turn.outputs[0], b.inputs["Emission Strength"])
        link(ramp.outputs["Color"], b.inputs["Emission Color"])
    if bump:
        dents = n.new("ShaderNodeBump"); dents.inputs["Strength"].default_value, dents.inputs["Distance"].default_value = bump, 0.02
        link(noise.outputs["Fac"], dents.inputs["Height"]); link(dents.outputs["Normal"], b.inputs["Normal"])
    return m


def smooth_outline(points, steps=10):
    """Points on a smooth line through all the given ones."""
    p = [points[0], *points, points[-1]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for t in np.linspace(0, 1, steps, endpoint=False):
            out.append(tuple(.5 * (2 * b[i] + (c[i] - a[i]) * t + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * t * t
                                   + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * t ** 3) for i in (0, 1)))
    return out + [points[-1]]


def turned(outline, mat, sides=0):
    """A closed solid around the z axis. With `sides` it has that many flat faces."""
    count = sides or 64
    outline = [(0.0, outline[0][1]), *outline, (0.0, outline[-1][1])]
    verts, faces = [], []
    for r, z in outline:
        verts += [(r * math.cos(2 * math.pi * (i + .5) / count), r * math.sin(2 * math.pi * (i + .5) / count), z) for i in range(count)]
    for k in range(len(outline) - 1):
        for i in range(count):
            j = (i + 1) % count
            faces.append((k * count + i, k * count + j, (k + 1) * count + j, (k + 1) * count + i))
    mesh = bpy.data.meshes.new("turned"); mesh.from_pydata(verts, [], faces); mesh.update()
    o = bpy.data.objects.new("turned", mesh); bpy.context.scene.collection.objects.link(o)
    mesh.materials.append(mat)
    for f in mesh.polygons:
        f.use_smooth = not sides
    return o


def radius_at(outline, height):
    return float(np.interp(height, [z for _, z in outline], [r for r, _ in outline]))


def bottle(grade, kind):
    points, sides, metal, rings = SHAPES[grade]
    outline = smooth_outline(points)
    glass = material("glass", GLASS[kind], 0.16, coat=1.0, glow=0.6)
    cork = material("cork", (0.13, 0.075, 0.035), 0.9, bump=0.8)
    turned(outline, glass, sides)
    neck, top = points[-1]
    band = material("band", metal, 0.38, 1.0, bump=0.5) if metal else material("cord", (0.10, 0.065, 0.035), 0.95, bump=1.0)
    lip = [(neck, top - .10), (neck + .05, top - .08), (neck + .06, top - .02), (neck + .02, top + .01)]
    turned(lip, band, sides)
    if metal in (BRASS, SILVER):                         # a stopper of metal with a knob
        turned(smooth_outline([(neck * .7, top), (neck * .95, top + .06), (.05, top + .13), (.095, top + .21), (.07, top + .28), (.02, top + .32)]), band)
    else:
        turned([(neck * .85, top - .02), (neck * .98, top + .14), (neck * .85, top + .17)], cork)
    if metal:
        for z in rings:
            r = radius_at(outline, z)
            turned([(radius_at(outline, z - .045) * .97, z - .045), (r + .028, z - .035), (r + .034, z), (r + .028, z + .035), (radius_at(outline, z + .045) * .97, z + .045)], band, sides)
        foot, low = points[0]
        turned([(foot + .07, low - .07), (foot + .08, low - .03), (foot + .02, low + .03), (radius_at(outline, low + .07) * .98, low + .07)], band, sides)
        if metal == SILVER:                              # strips up the side, like a cage
            for i in range(8 if sides == 8 else 6):
                angle = 2 * math.pi * (i + (0.5 if not sides else 0.0)) / (8 if sides == 8 else 6)
                curve = bpy.data.curves.new("strip", "CURVE"); curve.dimensions, curve.bevel_depth = "3D", 0.017
                line = curve.splines.new("POLY"); shown = outline[2:-12]; line.points.add(len(shown) - 1)
                for p, (r, z) in zip(line.points, shown):
                    p.co = (r * math.cos(angle), r * math.sin(angle), z, 1)
                o = bpy.data.objects.new("strip", curve); bpy.context.scene.collection.objects.link(o); curve.materials.append(band)


def lamp(towards, energy, size, colour):
    data = bpy.data.lights.new("lamp", "AREA"); data.energy, data.color, data.size = energy, colour, size
    o = bpy.data.objects.new("lamp", data); bpy.context.scene.collection.objects.link(o)
    o.location = V(towards) + V((0, 0, .8))
    o.rotation_euler = V(towards).to_track_quat("Z", "Y").to_euler()


def render(grade, kind):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bottle(grade, kind)
    scene.render.engine = "CYCLES"; scene.cycles.device = "CPU"; scene.cycles.samples = 48
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("world"); scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes["Background"]
    sky.inputs[0].default_value, sky.inputs[1].default_value = (0.5, 0.55, 0.65, 1), 0.25
    lamp((-2.0, -2.4, 1.8), 95, 0.8, (1.0, 0.93, 0.84))
    lamp((2.4, -0.6, 0.6), 30, 0.7, (0.7, 0.8, 1.0))
    camera = bpy.data.cameras.new("camera"); camera.type = "ORTHO"; camera.ortho_scale = 2.0
    eye = bpy.data.objects.new("camera", camera); scene.collection.objects.link(eye); scene.camera = eye
    back = V((0, -1, 0.16)).normalized()
    side = V((1, 0, 0))
    eye.matrix_world = Matrix((side, back.cross(side), back)).transposed().to_4x4()
    top = SHAPES[grade][0][-1][1] + (.32 if SHAPES[grade][2] in (BRASS, SILVER) else .17)
    eye.location = V((0, 0, (top + SHAPES[grade][0][0][1] - .07) / 2)) + back * 10
    scene.render.resolution_x, scene.render.resolution_y = W * 4, H * 4
    scene.render.filepath = os.path.join(tempfile.mkdtemp(), "flask.png")
    bpy.ops.render.render(write_still=True)
    return Image.open(scene.render.filepath).convert("RGBa").resize((W, H), Image.LANCZOS).convert("RGBA")


def save_icon(name):
    grade, kind = name.split("_")[:2]
    a = np.asarray(render(grade, kind), float) / 255
    c = Image.fromarray((np.clip(grim(a[..., :3]), 0, 1) * 255).astype("uint8")).filter(ImageFilter.UnsharpMask(0.8, 60, 0))
    im = Image.fromarray(np.dstack([np.asarray(c), a[..., 3] * 255]).astype("uint8"))
    # A dark edge, so that it stands out on any background.
    edge = Image.new("RGBA", im.size, (6, 5, 5, 0))
    edge.putalpha(im.getchannel("A").filter(ImageFilter.MaxFilter(3)))
    edge.alpha_composite(im)
    edge.save(os.path.join(ASSETS, "flasks", name + ".png"))


def slot():
    """The faint shape in an empty slot, in the colours of make_item_art.py."""
    alpha = render("medium", "life").getchannel("A").point(lambda a: int(a * 0.42))
    lit = np.linspace(1.15, 0.75, H)[:, None, None] * np.ones((H, W, 1)) * [104, 92, 74]
    Image.fromarray(np.dstack([lit, np.asarray(alpha)]).astype("uint8")).save(os.path.join(ASSETS, "ui", "slots", "flask.png"))


if __name__ == "__main__":
    os.makedirs(os.path.join(ASSETS, "flasks"), exist_ok=True)
    for flask in sys.argv[1:] or [f"{grade}_{kind}_flask" for kind in GLASS for grade in SHAPES]:
        save_icon(flask)
    if not sys.argv[1:]:
        slot()
