"""Models the weapons and renders them for the inventory and for the character's hand.

WB's rule: a weapon in the inventory looks the same as in the hand. So each weapon is one
Blender model here, and both pictures are made from it. See docs/art_style.md.

Needs Python with bpy (Blender), numpy, scipy and Pillow.
Run: python make_weapon_art.py [great_axe | short_sword] [icon | walk | attack]
Without names it makes everything. The images go to assets/weapons.

A model stands upright along z with its lowest point at 0. x is across the blade and y
is through it. 1 is a tile, so a character is about 1.2 tall.
"""
import math, os, random, sys, tempfile
import bpy
import numpy as np
from mathutils import Matrix, Vector as V
from PIL import Image, ImageFilter
from scipy.ndimage import binary_dilation

import make_placeholders as mannequin
from make_camp_art import grim

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "weapons")
UNIT = 64 * math.sqrt(2)         # pixels per tile edge


def material(name, dark, light, rough, metal, scale, stretch=(1, 1, 1), bump=0.3, hollows=None):
    """A colour that varies with noise. With hollows, engraved places take that colour."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    p = n["Principled BSDF"]
    p.inputs["Roughness"].default_value, p.inputs["Metallic"].default_value = rough, metal
    where = n.new("ShaderNodeTexCoord"); size = n.new("ShaderNodeMapping")
    size.inputs["Scale"].default_value = stretch
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale; noise.inputs["Detail"].default_value = 6
    ramp = n.new("ShaderNodeValToRGB")
    for stop, at, colour in zip(ramp.color_ramp.elements, (.35, .68), (dark, light)):
        stop.position, stop.color = at, (*colour, 1)
    bumps = n.new("ShaderNodeBump")
    bumps.inputs["Strength"].default_value, bumps.inputs["Distance"].default_value = bump, 0.006
    link(where.outputs["Object"], size.inputs["Vector"]); link(size.outputs["Vector"], noise.inputs["Vector"])
    link(noise.outputs[0], ramp.inputs["Fac"]); link(noise.outputs[0], bumps.inputs["Height"])
    link(bumps.outputs["Normal"], p.inputs["Normal"])
    colour = ramp.outputs["Color"]
    if hollows:
        worn = n.new("ShaderNodeAttribute"); worn.attribute_name = "worn"
        mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (*hollows, 1)
        link(worn.outputs["Fac"], mix.inputs["Factor"]); link(colour, mix.inputs["B"])
        colour = mix.outputs["Result"]
    link(colour, p.inputs["Base Color"])
    return m


def materials():
    return {
        "steel": material("steel", (.13, .135, .14), (.33, .33, .335), .38, .7, 30, (1, 1, .4), .25, (.018, .017, .018)),
        "iron": material("iron", (.05, .05, .052), (.19, .185, .175), .45, .7, 40, bump=.5),
        "wood": material("wood", (.022, .012, .008), (.085, .045, .026), .7, 0, 40, (3, 3, .3), .7),
        "leather": material("leather", (.035, .013, .010), (.135, .052, .038), .75, 0, 45, bump=.6),
    }


def finish(o, mat, smooth=True):
    o.data.materials.append(mat)
    if smooth:
        for face in o.data.polygons:
            face.use_smooth = True
    return o


def turned(points, mat, sides=40):
    """A round piece, from (height, radius) points, as if turned on a lathe."""
    verts, faces = [], []
    for z, r in points:
        verts += [(r * math.cos(a), r * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, sides, False)]
    for i in range(len(points) - 1):
        for k in range(sides):
            l = (k + 1) % sides
            faces.append((i * sides + k, i * sides + l, (i + 1) * sides + l, (i + 1) * sides + k))
    mesh = bpy.data.meshes.new("turned"); mesh.from_pydata(verts, [], faces)
    o = bpy.data.objects.new("turned", mesh); bpy.context.scene.collection.objects.link(o)
    finish(o, mat)
    o.modifiers.new("crisp", "EDGE_SPLIT").split_angle = math.radians(40)
    return o


def wrap(low, high, radius, mat, strip=.017, seed=1):
    """Leather strips wound around a grip, a little uneven."""
    rng = random.Random(seed)
    z = low
    while z < high:
        bpy.ops.mesh.primitive_torus_add(major_radius=radius, minor_radius=strip * .62, location=(0, 0, z), major_segments=32,
                                         minor_segments=10, rotation=(rng.uniform(.12, .34), rng.uniform(-.1, .1), 0))
        finish(bpy.context.object, mat)
        z += strip * rng.uniform(.85, 1.1)
    turned([(low - .004, radius), (high + .004, radius)], mat)


def relief(inside, thickness, worn, box, step, mat):
    """A flat piece with the same relief on both sides: thickness and wear over a grid."""
    x0, x1, z0, z1 = box
    xs, zs = np.arange(x0, x1, step), np.arange(z0, z1, step)
    x, z = np.meshgrid(xs, zs)
    solid = inside(x, z)
    half = np.where(solid, thickness(x, z), 0.0)
    keep = binary_dilation(solid)
    index = np.full(x.shape, -1); index[keep] = np.arange(keep.sum())
    n = keep.sum()
    front = np.stack([x[keep], -half[keep], z[keep]], 1); back = front * (1, -1, 1)
    a, b, c, d = index[:-1, :-1], index[:-1, 1:], index[1:, 1:], index[1:, :-1]
    whole = (np.minimum(np.minimum(a, b), np.minimum(c, d)) >= 0) & (solid[:-1, :-1] | solid[1:, 1:] | solid[:-1, 1:] | solid[1:, :-1])
    quads = np.stack([a[whole], b[whole], c[whole], d[whole]], 1)
    mesh = bpy.data.meshes.new("relief")
    mesh.from_pydata(np.concatenate([front, back]).tolist(), [], np.concatenate([quads, quads[:, ::-1] + n]).tolist())
    mesh.attributes.new("worn", "FLOAT", "POINT").data.foreach_set("value", np.tile(worn(x, z)[keep], 2).astype(np.float32))
    o = bpy.data.objects.new("relief", mesh); bpy.context.scene.collection.objects.link(o)
    return finish(o, mat)


def bend(a, b, c, t):
    return (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c


def great_axe(m):
    """Two broad crescent blades with engraved feathers, on a long haft wound with red-brown leather."""
    length, middle, wide = 1.24, 1.02, .175        # wide: from the haft to the furthest edge
    # Half of the outline, in parts of `wide`: the neck, then the curve out to the horn.
    t = np.linspace(0, 1, 200)
    neck_x, neck_z = bend(.08, .56, .72, t), bend(.36, .22, 1.18, t)
    horn = V((.72, 1.18))
    # The cutting edge is part of a circle through both horns and (1, 0).
    centre = (1 - horn.x ** 2 - horn.y ** 2) / (2 * (1 - horn.x)); around = 1 - centre

    def parts(x, z):
        return np.abs(x) / wide, np.abs(z - middle) / wide

    def edge_gap(u, v):
        return around - np.hypot(u - centre, v)

    def side_gap(u, v):
        return np.interp(u, neck_x, neck_z, right=2.0) - v

    def inside(x, z):
        u, v = parts(x, z)
        return (edge_gap(u, v) > 0) & (side_gap(u, v) > 0)

    def engraving(u, v, z):
        """0 in a groove, 1 on a feather. Rows of feathers fan out from the haft to the horns."""
        r, a = np.hypot(u * 1.05, v), np.arctan2(z - middle, u * wide)
        row = r * 4.6
        shift = np.floor(row) % 2 * .5
        across = np.abs(((a * 3.4 + shift) % 1) - .5) * 2                    # 0 in the middle of a feather
        tip = (row + across ** 2 * .75) % 1
        barbs = .5 + .5 * np.cos((across * 2.0 + tip * 2.2) * 1.5 * math.pi)
        return np.clip(np.minimum(tip, 1 - tip) * 9, 0, 1) * (.55 + .45 * barbs) * np.clip(across * 9, .35, 1)

    def zones(x, z):
        u, v = parts(x, z)
        out, side = edge_gap(u, v), side_gap(u, v)
        # The engraved field stops at a plain rim, and the cutting edge is ground bright.
        field = (out > .22) & (side > .11) & (u > .16)
        return u, v, out, side, field

    def thickness(x, z):
        u, v, out, side, field = zones(x, z)
        body = .019 + .012 * np.clip(1 - u, 0, 1)
        grind = np.clip(out / .19, 0, 1)
        rim = np.clip(side / .05, 0, 1) ** .5
        cut = np.where(field, .0065 * (1 - engraving(u, v, z)) + .003, 0)
        return (body - cut) * np.minimum(grind, rim) + .0008

    def worn(x, z):
        u, v, out, side, field = zones(x, z)
        line = np.minimum(np.abs(out - .22), np.abs(side - .11)) < .018
        return np.where(field, .10 + .62 * engraving(u, v, z), np.where(line, .15, np.where(out < .19, 1.0, .72)))

    relief(inside, thickness, worn, (-.19, .19, middle - .215, middle + .215), .00125, m["steel"])
    # The haft, from the point at the bottom to the spike at the top.
    turned([(0, .001), (.03, .011), (.075, .021), (.08, .025), (.092, .025), (.094, .019), (.104, .019), (.106, .023), (.114, .023), (.115, .015)], m["iron"])
    turned([(.10, .0165), (1.17, .0165)], m["wood"])
    wrap(.122, .268, .0195, m["leather"], seed=2)
    collar = lambda z: turned([(z - .024, .017), (z - .023, .026), (z - .014, .026), (z - .012, .021), (z + .012, .021), (z + .014, .026), (z + .023, .026), (z + .024, .017)], m["iron"])
    for z in (.295, .585, .70):
        collar(z)
    wrap(.325, .560, .0195, m["leather"], seed=3)
    wrap(.728, .872, .0195, m["leather"], seed=4)
    collar(.90)
    turned([(middle - .085, .018), (middle - .08, .030), (middle - .066, .030), (middle - .06, .025), (middle + .06, .025), (middle + .066, .030), (middle + .08, .030), (middle + .085, .018)], m["iron"])
    turned([(1.13, .017), (1.131, .023), (1.142, .023), (1.144, .018), (length, .001)], m["iron"])
    return {"grip": .56, "style": "two_handed", "cells": (2, 8), "length": length}


def short_sword(m):
    """A plain, broad blade with a groove down the middle, an iron guard and a round pommel."""
    length, guard, wide = .60, .155, .033

    def half_width(z):
        return wide * np.clip((length - z) / .075, 0, 1) ** .75 * (1 - .12 * (z - guard) / length)

    def thickness(x, z):
        across = np.abs(x) / np.maximum(half_width(z), 1e-6)
        groove = .0035 * np.exp(-(x / .006) ** 2) * (z < length - .13)
        return .0095 * np.clip((1 - across) / .55, 0, 1) - groove + .0006

    worn = lambda x, z: np.where((np.abs(x) < .007) & (z < length - .13), .3, np.where(np.abs(x) > half_width(z) * .6, 1.0, .75))
    relief(lambda x, z: np.abs(x) < half_width(z), thickness, worn, (-.04, .04, guard, length), .0008, m["steel"])
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, guard))
    o = finish(bpy.context.object, m["iron"], False); o.scale = (.150, .034, .026)
    o.modifiers.new("worn", "BEVEL").width = .10
    wrap(.052, guard - .02, .0135, m["leather"], .015, 5)
    turned([(0, .001), (.003, .012), (.012, .021), (.024, .025), (.036, .021), (.046, .012), (.05, .001)], m["iron"])
    return {"grip": .10, "style": "one_handed", "cells": (1, 3), "length": length}


WEAPONS = {"great_axe": great_axe, "short_sword": short_sword}


def lamp(kind, towards, energy, size, colour):
    data = bpy.data.lights.new("lamp", kind); data.energy, data.color = energy, colour
    if kind == "SUN":
        data.angle = size
    o = bpy.data.objects.new("lamp", data); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = V(towards).to_track_quat("Z", "Y").to_euler()


def model(name):
    """Adds a weapon to the current scene, as one mesh with the grip at the origin.

    The head or blade points along +z and the cutting edge along +x, in tiles. Returns the
    object and what the weapon function says about it. Other tools can use this too.
    """
    scene = bpy.context.scene
    before = set(scene.objects)
    about = WEAPONS[name](materials())
    parts = [o for o in scene.objects if o not in before]
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[-1]
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.join()
    weapon = bpy.context.object
    bpy.ops.object.transform_apply()
    weapon.data.transform(Matrix.Translation((0, 0, -about["grip"])))
    weapon.name = name
    return weapon, about


def setup(name):
    """An empty scene with only the weapon in it."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    weapon, about = model(name)
    scene.render.engine = "CYCLES"; scene.cycles.device = "CPU"
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("world"); scene.world.use_nodes = True
    return scene, weapon, about


def sky(colour, strength):
    n = bpy.context.scene.world.node_tree.nodes["Background"]
    n.inputs[0].default_value, n.inputs[1].default_value = (*colour, 1), strength


def photo(scene, w, h, unit, back, up, samples, larger):
    """Renders w x h pixels, first `larger` times as big, looking along -back, with the origin in the middle."""
    camera = bpy.data.cameras.new("camera"); camera.type = "ORTHO"; camera.ortho_scale = max(w, h) / unit
    camera.clip_end = 5000
    eye = bpy.data.objects.new("camera", camera); scene.collection.objects.link(eye); scene.camera = eye
    back, up = V(back).normalized(), V(up).normalized()
    side = up.cross(back)
    eye.matrix_world = Matrix((side, up, back)).transposed().to_4x4()
    eye.location = back * 1000
    scene.render.resolution_x, scene.render.resolution_y = w * larger, h * larger
    scene.cycles.samples = samples
    path = os.path.join(tempfile.mkdtemp(), "photo.png")
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return Image.open(path).convert("RGBa").resize((w, h), Image.LANCZOS).convert("RGBA")


def save(im, name, light, threshold):
    """The dark tone, grain and hard edges the whole game has."""
    a = np.array(im.filter(ImageFilter.UnsharpMask(.8, 70, 0))).astype(float)
    a[..., :3] = grim(a[..., :3] / 255 * light) * 255
    a[..., :3] = np.round(a[..., :3] / 5) * 5
    a[..., 3] = np.where(a[..., 3] > threshold, 255, 0)
    a[a[..., 3] == 0] = 0
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(np.clip(a, 0, 255).astype("uint8")).save(os.path.join(OUT, name + ".png"))


def icon(name):
    scene, weapon, about = setup(name)
    w, h = about["cells"][0] * 64, about["cells"][1] * 64
    size = weapon.dimensions
    unit = min((w - 6) / size.x, (h - 10) / size.z)
    weapon.location.z = about["grip"] - about["length"] / 2
    lamp("SUN", (-.55, -.75, .65), 4.2, .1, (1, .95, .88))
    lamp("SUN", (.8, -.35, .1), 1.2, .3, (.6, .7, 1))
    sky((.62, .68, .8), .6)
    save(photo(scene, w, h, unit, (0, -1, 0), (0, 0, 1), 48, 3), name, 1.25, 110)


def sheet(name, attacking):
    """All frames in one picture: every pose stands in its own place in front of the camera."""
    scene, weapon, about = setup(name)
    style = about["style"]
    poses, (w, h) = mannequin.frames(style)[attacking], mannequin.SIZES[style][attacking]
    columns = len(poses) // 8
    # The game's camera. Its y runs to the lower left of the screen, so Blender's is mirrored.
    blender = lambda p: V((p[0], -p[1], p[2]))
    c = math.cos(math.radians(30)) / math.sqrt(2)
    back, side = V((c, -c, .5)), V((1, 1, 0)).normalized()
    up = back.cross(side)
    ball = np.array([(math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))
                     for b in np.linspace(-math.pi / 2, math.pi / 2, 6) for a in np.linspace(0, 2 * math.pi, 9, False)])
    skin = np.array([(i * 9 + k, i * 9 + (k + 1) % 9, (i + 1) * 9 + (k + 1) % 9, (i + 1) * 9 + k) for i in range(5) for k in range(9)])
    verts = []
    for i, args in enumerate(poses):
        balls, grip, along, flat = mannequin.pose(*args)
        # The feet are FEET pixels above the bottom of the frame. Each frame also has its own
        # distance from the camera, which can't be seen but keeps shadows from other frames off it.
        x = (i % columns + .5) * w - columns * w / 2
        y = 8 * h / 2 - (i // columns + 1) * h + mannequin.FEET
        place = side * (x / UNIT) + up * (y / UNIT) + back * (4.0 * ((i * 37) % len(poses)) - 2.0 * len(poses))
        z = blender(along).normalized()
        n = blender(flat); n = (n - n.dot(z) * z).normalized()
        copy = bpy.data.objects.new("weapon", weapon.data); scene.collection.objects.link(copy)
        copy.matrix_world = Matrix.Translation(place + blender(grip)) @ Matrix((n.cross(z), n, z)).transposed().to_4x4()
        for middle, radius, _ in balls:
            verts.append(ball * radius + np.array(place + blender(middle)))
    weapon.hide_render = True
    # The body isn't drawn, but it hides what is behind it.
    faces = np.concatenate([skin + i * len(ball) for i in range(len(verts))]).astype(np.int32)
    mesh = bpy.data.meshes.new("body")
    mesh.vertices.add(len(verts) * len(ball)); mesh.vertices.foreach_set("co", np.concatenate(verts).astype(np.float32).ravel())
    mesh.loops.add(faces.size); mesh.loops.foreach_set("vertex_index", faces.ravel())
    mesh.polygons.add(len(faces)); mesh.polygons.foreach_set("loop_start", np.arange(0, faces.size, 4, dtype=np.int32))
    mesh.update(calc_edges=True); mesh.validate()
    body = bpy.data.objects.new("body", mesh); scene.collection.objects.link(body)
    body.is_holdout = True; body.visible_shadow = body.visible_diffuse = body.visible_glossy = False
    # The camp's sun and sky.
    lamp("SUN", (.62, .30, .72), 4.2, math.radians(3), (1, .93, .82))
    sky((.62, .72, .85), .9)
    save(photo(scene, columns * w, 8 * h, UNIT, back, up, 12, 2), name + ("_attack" if attacking else "_walk"), 1.35, 100)


if __name__ == "__main__":
    for name in [n for n in WEAPONS if n in sys.argv] or WEAPONS:
        for what in [k for k in ("icon", "walk", "attack") if k in sys.argv] or ("icon", "walk", "attack"):
            icon(name) if what == "icon" else sheet(name, what == "attack")
