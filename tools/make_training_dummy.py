"""Models and renders the training dummy in assets/targets with Blender.

Needs Python with bpy (Blender), numpy and Pillow. Run: python make_training_dummy.py

Units are tiles, z is up, and the camera is the game's: orthographic, tilted 30 degrees
down and turned 45 degrees to the tiles. x runs to the lower right of the screen and
y to the lower left, so Blender's y is the game's y mirrored.
"""
import math, os, random, tempfile
import bpy
import numpy as np
from mathutils import Vector
from PIL import Image, ImageFilter
from make_camp_art import grim

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "targets")
W, H = 168, 236                  # the ground under it is 32 pixels above the bottom
LARGER = 3
UNIT = 64 * math.sqrt(2) * 4 / 3 # pixels per tile edge, drawn larger to match the characters
random.seed(4)
V = Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def material(name, dark, light, rough, scale, stretch=(1, 1, 1), bump=0.4):
    """A colour that varies with noise, stretched along the grain."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    p = n["Principled BSDF"]; p.inputs["Roughness"].default_value = rough
    where = n.new("ShaderNodeTexCoord"); size = n.new("ShaderNodeMapping")
    size.inputs["Scale"].default_value = stretch
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale; noise.inputs["Detail"].default_value = 6
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.35, 0.68
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*dark, 1), (*light, 1)
    bumps = n.new("ShaderNodeBump"); bumps.inputs["Strength"].default_value = bump
    bumps.inputs["Distance"].default_value = 0.02
    link(where.outputs["Object"], size.inputs["Vector"]); link(size.outputs["Vector"], noise.inputs["Vector"])
    link(noise.outputs[0], ramp.inputs["Fac"]); link(ramp.outputs["Color"], p.inputs["Base Color"])
    link(noise.outputs[0], bumps.inputs["Height"]); link(bumps.outputs["Normal"], p.inputs["Normal"])
    return m


WOOD = material("wood", (.035, .02, .012), (.16, .095, .05), .85, 9, (4, 4, .5), .8)
SACK = material("sack", (.13, .085, .045), (.36, .26, .15), .95, 14, bump=.7)
STRAW = material("straw", (.24, .15, .04), (.62, .44, .16), .8, 20)
ROPE = material("rope", (.10, .065, .035), (.27, .19, .10), .9, 40)
LEATHER = material("leather", (.045, .018, .012), (.13, .05, .03), .6, 12)
STITCH = material("stitch", (.02, .012, .01), (.05, .03, .02), .9, 10)


def add(mat, smooth=True):
    o = bpy.context.object
    o.data.materials.append(mat)
    if smooth:
        bpy.ops.object.shade_smooth()
    return o


def pole(a, b, ra, rb, mat, sides=24):
    a, b = V(a), V(b)
    bpy.ops.mesh.primitive_cone_add(vertices=sides, radius1=ra, radius2=rb, depth=(b - a).length, location=(a + b) / 2)
    o = add(mat, sides > 8)
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = (b - a).to_track_quat("Z", "Y")
    return o


def lump(at, size, mat, turn=(0, 0, 0), rough=0.03, detail=2.5):
    """A stuffed bag: an egg shape with uneven sides."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=40, radius=1, location=at, rotation=turn)
    o = add(mat); o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    t = bpy.data.textures.new("lumps", "CLOUDS"); t.noise_scale = 1 / detail / 3
    d = o.modifiers.new("lumps", "DISPLACE"); d.texture, d.strength = t, rough; d.texture_coords = "GLOBAL"
    return o


def ring(at, radius, thick, mat, turn=(0, 0, 0), flat=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(major_radius=radius, minor_radius=thick, location=at, rotation=turn, major_segments=48)
    o = add(mat); o.scale = flat
    return o


def straws(at, along, count, length, spread, radius):
    along = V(along).normalized()
    for _ in range(count):
        off = V([random.gauss(0, 1) for _ in range(3)])
        side = (off - off.dot(along) * along) * radius * .6
        way = (along + V([random.gauss(0, spread) for _ in range(3)])).normalized()
        start = V(at) + side
        pole(start, start + way * length * random.uniform(.6, 1.15), .007, .004, STRAW, 5)


# It looks towards the bottom of the screen and holds its arms out sideways.
FRONT = V((1, -1, 0)).normalized(); SIDE = V((1, 1, 0)).normalized(); UP = V((0, 0, 1))
at = lambda f, s, u: FRONT * f + SIDE * s + UP * u
FACE = math.radians(-45)

# The post on its crossed feet.
pole((0, 0, 0), (0, 0, 1.12), .055, .045, WOOD)
for turn in (0, math.pi / 2):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, .035), rotation=(0, 0, turn))
    o = add(WOOD, False); o.scale = (.44, .075, .07)
    o.modifiers.new("worn", "BEVEL").width = .012
for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1)):
    pole((x * .19, y * .19, .05), (0, 0, .27), .022, .022, WOOD, 12)
# The arms: a pole through sleeves of sacking, with straw for hands.
pole(at(0, -.43, .80), at(0, .43, .83), .03, .028, WOOD)
for s in (-1, 1):
    z = .815 + s * .015
    lump(at(0, s * .24, z), (.15, .062, .066), SACK, (0, 0, math.radians(45)), .02, 4)
    straws(at(0, s * .36, z), SIDE * s, 34, .11, .28, .045)
    ring(at(0, s * .365, z), .042, .013, ROPE, (math.pi / 2, 0, FACE + math.pi / 2 + math.pi / 2))
# The body, tied in the middle, with straw coming out below.
lump(at(0, 0, .70), (.165, .165, .20), SACK, rough=.035)
lump(at(0, 0, .50), (.135, .135, .11), SACK, rough=.03)
straws((0, 0, .44), (0, 0, -1), 70, .15, .38, .10)
ring((0, 0, .565), .137, .015, ROPE); ring((0, 0, .59), .14, .014, ROPE)
# A leather patch over the chest, worn by many blows, and the cuts in it.
patch = lump(at(.03, 0, .72), (.147, .120, .125), LEATHER, (0, 0, FACE), .02)
for (s1, u1), (s2, u2) in (((-.06, .80), (.05, .69)), ((.07, .78), (.02, .70)), ((-.05, .69), (.0, .645))):
    lump(at(.172 - 1.2 * ((s1 + s2) / 2) ** 2, (s1 + s2) / 2, (u1 + u2) / 2), (.008, math.hypot(s2 - s1, u2 - u1) / 2, .009),
         STRAW, (math.atan2(u2 - u1, s2 - s1), 0, FACE), 0)
ring((0, 0, .905), .066, .016, ROPE)
# The head, a tied sack with stitched eyes and mouth.
lump(at(.01, 0, 1.03), (.108, .108, .125), SACK, rough=.02, detail=3)
straws((0, 0, 1.13), (0, 0, 1), 22, .08, .45, .035)
for s in (-1, 1):
    for t in (-1, 1):
        pole(at(.106, s * .042 - .018, 1.055 - .018 * t), at(.106, s * .042 + .018, 1.055 + .018 * t), .007, .007, STITCH, 8)
pole(at(.107, -.045, .985), at(.107, .045, .985), .006, .006, STITCH, 8)
for i in range(5):
    pole(at(.112, -.04 + .02 * i, .972), at(.112, -.04 + .02 * i, .998), .005, .005, STITCH, 8)


# The same sun and sky as the camp, see tools/make_camp_art.py.
sun = bpy.data.lights.new("sun", "SUN"); sun.energy, sun.angle, sun.color = 4.2, math.radians(3), (1, .93, .82)
o = bpy.data.objects.new("sun", sun); scene.collection.objects.link(o)
o.rotation_euler = V((.62, .30, .72)).to_track_quat("Z", "Y").to_euler()
scene.world = bpy.data.worlds.new("world"); scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.62, .72, .85, 1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value = .5

camera = bpy.data.cameras.new("camera"); camera.type = "ORTHO"; camera.ortho_scale = H / UNIT
eye = bpy.data.objects.new("camera", camera); scene.collection.objects.link(eye); scene.camera = eye
back = FRONT * math.cos(math.radians(30)) + UP * .5
eye.rotation_euler = (-back).to_track_quat("-Z", "Y").to_euler()
middle = (H / 2 - 32) / UNIT     # the ground point is this far below the middle of the image
eye.location = back * 10 + eye.rotation_euler.to_matrix() @ V((0, middle, 0))
scene.render.engine = "CYCLES"; scene.cycles.samples = 96; scene.cycles.device = "CPU"
scene.render.film_transparent = True
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x, scene.render.resolution_y = W * LARGER, H * LARGER

def render(width=W):
    scene.render.resolution_x = width * LARGER
    camera.ortho_scale = max(width, H) / UNIT
    big = os.path.join(tempfile.mkdtemp(), "dummy.png")
    scene.render.filepath = big
    bpy.ops.render.render(write_still=True)
    return Image.open(big).convert("RGBa").resize((width, H), Image.LANCZOS).convert("RGBA")

os.makedirs(OUT, exist_ok=True)
a = np.array(render().filter(ImageFilter.UnsharpMask(.8, 70, 0))).astype(float)
a[..., :3] += np.random.default_rng(1).normal(0, 2.5, (H, W, 1))      # old-game grain
a[..., :3] = grim(a[..., :3] / 255 * 1.15) * 255               # the dark tone of the whole game
a[..., :3] = np.round(a[..., :3] / 7) * 7
a[..., 3] = np.where(a[..., 3] > 110, 255, 0)                         # hard edges
Image.fromarray(np.clip(a, 0, 255).astype("uint8")).save(os.path.join(OUT, "training_dummy.png"))

# Only the shadow, on a wider image: the dummy itself is hidden from the camera.
for o in scene.objects:
    if o.type == "MESH":
        o.visible_camera = False
bpy.ops.mesh.primitive_plane_add(size=8)
bpy.context.object.is_shadow_catcher = True
a = np.array(render(W * 2)); a[..., :3] = 0; a[..., 3] = np.minimum(a[..., 3], 230)
a[a[..., 3] < 6] = 0
Image.fromarray(a).save(os.path.join(OUT, "training_dummy_shadow.png"))
