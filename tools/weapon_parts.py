"""What the weapons in tools/weapons are built from: materials, plates, hafts, wraps, spikes and ornaments.

A weapon stands upright along z with its lowest point at 0. x is across the blade and y is through it.
Sizes are in thousandths of a tile, so a character is about 1200 tall. (`turned`, `wrap` and `relief` are
older and take tiles.) Flat pieces are drawn as paths, in the same letters as in an SVG picture:
M starts, L is a line, Q and C are curves, Z closes.
"""
import math, random, re
import bpy
import numpy as np
from mathutils import Vector as V
from scipy.ndimage import binary_dilation, gaussian_filter
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw

K = .001                         # tiles per unit

# Metals: two tones of the patina, the bare metal where it is worn, the dirt in the hollows, roughness, flecks of rust
METALS = {
    "steel": ((.070, .070, .071), (.175, .174, .170), (.52, .515, .50), (.012, .010, .008), .36, .10),
    "iron": ((.040, .038, .037), (.115, .108, .100), (.36, .345, .32), (.010, .008, .007), .46, .30),
    "dark_steel": ((.040, .041, .045), (.115, .116, .122), (.42, .42, .42), (.007, .006, .006), .34, .12),
    "black_steel": ((.012, .012, .014), (.042, .042, .047), (.22, .22, .225), (.004, .003, .003), .34, .05),
    "cold_steel": ((.082, .091, .099), (.200, .216, .229), (.55, .58, .60), (.014, .017, .020), .32, .03),
    "worn_steel": ((.066, .058, .050), (.180, .168, .152), (.50, .48, .45), (.014, .009, .006), .48, .55),
    "rust": ((.048, .024, .014), (.105, .058, .036), (.24, .20, .17), (.012, .006, .004), .68, 1.0),
    "rusty_iron": ((.085, .062, .046), (.200, .158, .122), (.48, .42, .36), (.016, .009, .005), .54, .72),
    "bright_steel": ((.150, .150, .149), (.310, .308, .300), (.66, .655, .64), (.016, .014, .012), .32, .02),
    "bronze": ((.060, .040, .020), (.165, .112, .058), (.46, .33, .18), (.010, .010, .007), .42, .0),
    "gold": ((.115, .078, .028), (.27, .188, .072), (.62, .47, .22), (.016, .010, .005), .36, .0),
    "old_gold": ((.090, .060, .030), (.230, .158, .082), (.55, .41, .23), (.010, .007, .004), .54, .0),
    "silver": ((.090, .088, .083), (.225, .221, .210), (.62, .61, .585), (.014, .013, .012), .32, .0),
}
# Woods: dark and light grain, how rough it is
WOODS = {
    "wood": ((.016, .008, .005), (.072, .036, .020), .62), "dark_wood": ((.006, .004, .003), (.034, .022, .015), .55),
    "pale_wood": ((.048, .032, .020), (.170, .125, .082), .70), "ash_wood": ((.030, .017, .009), (.135, .078, .040), .68), "grey_wood": ((.026, .022, .018), (.115, .102, .086), .80),
    "red_wood": ((.020, .006, .004), (.090, .028, .018), .48),
}
# Leather and cloth: dark, light, how rough it is, whether it is woven
HIDES = {
    "leather": ((.018, .008, .006), (.078, .031, .023), .62, 0), "black_leather": ((.006, .005, .004), (.036, .029, .025), .55, 0),
    "brown_leather": ((.022, .012, .007), (.085, .046, .027), .60, 0),
    "red_leather": ((.036, .008, .006), (.130, .027, .020), .55, 0),
    "tan_leather": ((.040, .022, .012), (.150, .088, .050), .68, 0), "rags": ((.040, .035, .029), (.150, .134, .112), .95, 1),
    "red_rags": ((.026, .005, .005), (.100, .021, .018), .95, 1), "blue_rags": ((.009, .013, .021), (.040, .056, .080), .95, 1),
    "string": ((.050, .040, .027), (.190, .158, .112), .9, 1), "fur": ((.028, .021, .016), (.135, .108, .080), .9, 0),
}
# Bone, horn and stone: dark, light, worn, hollows, how rough it is
SOLIDS = {
    "bone": ((.115, .090, .058), (.290, .245, .175), (.42, .37, .285), (.022, .013, .007), .5),
    "horn": ((.012, .009, .007), (.070, .052, .037), (.160, .125, .090), (.006, .004, .003), .38),
    "stone": ((.045, .044, .043), (.130, .127, .120), (.21, .205, .195), (.012, .011, .010), .9),
}
# Gems: dark, light
GEMS = {
    "red_gem": ((.040, .004, .005), (.12, .010, .012)), "blue_gem": ((.010, .026, .055), (.035, .080, .15)),
    "green_gem": ((.007, .034, .016), (.024, .095, .046)), "violet_gem": ((.026, .009, .044), (.080, .032, .13)),
    "pale_gem": ((.17, .19, .21), (.42, .46, .49)), "ember": ((.12, .014, .004), (.33, .048, .011)), "ghost": ((.10, .24, .30), (.25, .46, .54)),
}
GLOWS = {"ember": .55, "ghost": .4}


class Nodes:
    """Shorthand for building a material."""
    def __init__(self, name):
        self.m = bpy.data.materials.new(name); self.m.use_nodes = True
        self.n = self.m.node_tree.nodes; self.link = self.m.node_tree.links.new
        self.out = self.n["Principled BSDF"].inputs
        self.where = self.n.new("ShaderNodeTexCoord").outputs["Object"]

    def set(self, socket, value):
        if isinstance(value, (int, float)):
            socket.default_value = value
        elif isinstance(value, tuple):
            socket.default_value = (*value, 1) if len(value) < len(socket.default_value) else value
        else:
            self.link(value, socket)

    def noise(self, scale, stretch=(1, 1, 1), detail=6, turn=(0, 0, 0), rough=.55, warp=0):
        at = self.n.new("ShaderNodeMapping"); at.inputs["Scale"].default_value = stretch; at.inputs["Rotation"].default_value = turn
        self.link(self.where, at.inputs["Vector"])
        x = self.n.new("ShaderNodeTexNoise")
        x.inputs["Scale"].default_value, x.inputs["Detail"].default_value, x.inputs["Roughness"].default_value, x.inputs["Distortion"].default_value = scale, detail, rough, warp
        self.link(at.outputs["Vector"], x.inputs["Vector"])
        return x.outputs[0]

    def cells(self, scale, feature="DISTANCE_TO_EDGE"):
        x = self.n.new("ShaderNodeTexVoronoi"); x.feature = feature; x.inputs["Scale"].default_value = scale
        self.link(self.where, x.inputs["Vector"])
        return x.outputs["Distance"]

    def step(self, value, low, high):
        """0 below low, 1 above high. It falls when low is above high."""
        x = self.n.new("ShaderNodeMapRange"); x.interpolation_type = "SMOOTHSTEP"
        a, b, c, d = (low, high, 0, 1) if low < high else (high, low, 1, 0)
        for k, v in zip(("From Min", "From Max", "To Min", "To Max"), (a, b, c, d)):
            x.inputs[k].default_value = v
        self.set(x.inputs["Value"], value)
        return x.outputs["Result"]

    def math(self, how, a, b=0.0):
        x = self.n.new("ShaderNodeMath"); x.operation = how
        self.set(x.inputs[0], a); self.set(x.inputs[1], b)
        return x.outputs[0]

    def mix(self, by, a, b):
        x = self.n.new("ShaderNodeMix"); x.data_type = "RGBA"
        self.set(x.inputs["Factor"], by); self.set(x.inputs["A"], a); self.set(x.inputs["B"], b)
        return x.outputs["Result"]

    def attribute(self, name):
        x = self.n.new("ShaderNodeAttribute"); x.attribute_name = name
        return x.outputs["Fac"]

    def hidden(self, distance):
        """1 in corners and hollows, where dirt stays."""
        x = self.n.new("ShaderNodeAmbientOcclusion"); x.samples = 6; x.inputs["Distance"].default_value = distance
        return self.math("SUBTRACT", 1.0, x.outputs["AO"])

    def edges(self):
        """1 on ridges and corners that stick out, where things rub."""
        x = self.n.new("ShaderNodeNewGeometry")
        return self.step(x.outputs["Pointiness"], .505, .56)

    def bump(self, height, strength, distance, before=None):
        x = self.n.new("ShaderNodeBump"); x.inputs["Strength"].default_value, x.inputs["Distance"].default_value = strength, distance
        self.link(height, x.inputs["Height"])
        if before:
            self.link(before, x.inputs["Normal"])
        return x.outputs["Normal"]

    def finish(self, colour, rough, metal, normal=None):
        blood = self.attribute("blood")
        colour = self.mix(blood, colour, (.022, .0030, .0026))
        self.set(self.out["Base Color"], colour)
        self.set(self.out["Roughness"], self.math("ADD", rough, self.math("MULTIPLY", blood, .08)))
        self.set(self.out["Metallic"], self.math("MULTIPLY", metal, self.math("SUBTRACT", 1.0, blood)))
        if normal:
            self.link(normal, self.out["Normal"])
        return self.m


def material(name):
    """Old and used: bare metal on the edges, dirt in the hollows, scratches, stains, grain."""
    x = Nodes(name)
    if name in METALS:
        dark, light, bare, dirt, rough, rusty = METALS[name]
        worn = x.attribute("worn")
        clouds, fine = x.noise(11, detail=9, rough=.62), x.noise(75, detail=8, rough=.65)
        colour = x.mix(x.step(clouds, .36, .64), dark, light)
        colour = x.mix(x.math("MULTIPLY", x.step(fine, .50, .72), .45), colour, dark)
        # Scratches in three directions: noise pulled out into long, thin threads.
        lines = [x.step(x.noise(1, s, 2, (0, t, 0)), .635, .70) for s, t in (((360, 60, 22), .5), ((430, 60, 30), -.75), ((300, 60, 18), 1.35))]
        scratches = x.math("MAXIMUM", x.math("MAXIMUM", lines[0], lines[1]), lines[2])
        scratches = x.math("MULTIPLY", scratches, x.step(x.noise(19, detail=3), .44, .62))
        rub = x.math("MULTIPLY", x.edges(), x.step(fine, .30, .55))
        polish = x.math("MULTIPLY", x.step(worn, .84, 1.0), x.step(clouds, .25, .55))
        bright = x.math("MAXIMUM", x.math("MAXIMUM", x.math("MULTIPLY", scratches, .45), x.math("MULTIPLY", rub, .85)), x.math("MULTIPLY", polish, .42))
        colour = x.mix(bright, colour, bare)
        grime = x.math("MAXIMUM", x.step(x.hidden(.016), .22, .75), x.step(worn, .55, .08))
        spots = x.math("MULTIPLY", x.step(x.noise(26, detail=10, rough=.7), .60 - .12 * rusty, .72 - .10 * rusty), min(1, rusty * 1.2))
        if rusty:
            colour = x.mix(x.math("MULTIPLY", spots, .8), colour, x.mix(fine, (.030, .013, .007), (.115, .050, .024)))
        colour = x.mix(x.math("MULTIPLY", grime, .93), colour, dirt)
        r = x.math("ADD", x.math("MULTIPLY", x.math("SUBTRACT", fine, .5), .35), rough)
        r = x.math("ADD", r, x.math("MULTIPLY", x.math("MAXIMUM", grime, spots), .3))
        r = x.math("SUBTRACT", r, x.math("MULTIPLY", bright, .10))
        n = x.bump(clouds, .25, .006)
        n = x.bump(fine, .22, .0022, n)
        n = x.bump(x.math("SUBTRACT", 1.0, scratches), .22, .0008, n)
        pits = x.step(x.cells(120, "F1"), .10, .32)
        n = x.bump(pits, .10 + .30 * rusty, .0014, n)
        return x.finish(colour, r, x.math("SUBTRACT", .95, x.math("MULTIPLY", x.math("MAXIMUM", spots, x.math("MULTIPLY", grime, .8)), .85)), n)
    if name in WOODS:
        dark, light, rough = WOODS[name]
        grain, wide = x.noise(1, (190, 190, 7), 7, warp=.6), x.noise(1, (45, 45, 3.2), 5, warp=.8)
        cracks = x.step(x.noise(1, (150, 150, 3.4), 2), .335, .39)
        colour = x.mix(x.step(grain, .34, .66), dark, light)
        colour = x.mix(x.math("MULTIPLY", x.step(wide, .42, .66), .65), colour, dark)
        colour = x.mix(x.math("MULTIPLY", x.edges(), .4), colour, tuple(min(1, c * 1.9) for c in light))
        colour = x.mix(x.math("MULTIPLY", x.step(x.hidden(.02), .15, .7), .85), colour, tuple(c * .35 for c in dark))
        colour = x.mix(x.math("SUBTRACT", 1.0, cracks), colour, tuple(c * .3 for c in dark))
        return x.finish(colour, x.math("ADD", rough - .1, x.math("MULTIPLY", grain, .2)), 0.0, x.bump(cracks, .6, .003, x.bump(grain, .55, .0022)))
    if name in HIDES:
        dark, light, rough, woven = HIDES[name]
        stains, fine = x.noise(24, detail=8), x.noise(230 if woven else 120, detail=6, rough=.7)
        colour = x.mix(x.step(stains, .34, .68), dark, light)
        colour = x.mix(x.math("MULTIPLY", x.edges(), .55), colour, tuple(min(1, c * 1.8) for c in light))
        colour = x.mix(x.math("MULTIPLY", x.step(x.hidden(.012), .06, .42), .95), colour, tuple(c * .25 for c in dark))
        creases = x.step(x.cells(95 if not woven else 170), .0, .09)
        n = x.bump(creases, .30, .0012, x.bump(fine, .5 if woven else .3, .0018, x.bump(stains, .5, .004)))
        return x.finish(colour, x.math("ADD", rough - .12, x.math("MULTIPLY", stains, .24)), 0.0, n)
    if name in SOLIDS:
        dark, light, bare, dirt, rough = SOLIDS[name]
        stains, fine = x.noise(17, (1, 1, .6), 9, rough=.62), x.noise(85, (1, 1, .5), 7)
        colour = x.mix(x.step(stains, .34, .64), dark, light)
        colour = x.mix(x.math("MULTIPLY", x.edges(), .7), colour, bare)
        cracks = x.step(x.noise(1, (75, 75, 9) if name != "stone" else (38, 38, 30), 4, warp=.7), .355, .385)
        grime = x.math("MAXIMUM", x.step(x.hidden(.02), .15, .7), x.math("MAXIMUM", x.step(x.attribute("worn"), .6, .1), x.math("SUBTRACT", 1.0, cracks)))
        colour = x.mix(x.math("MULTIPLY", grime, .9), colour, dirt)
        return x.finish(colour, rough, 0.0, x.bump(cracks, .4, .002, x.bump(fine, .45, .002, x.bump(stains, .6, .006))))
    dark, light = GEMS[name]
    colour = x.mix(x.step(x.noise(30, detail=4), .3, .7), dark, light)
    if name in GLOWS:
        x.link(colour, x.out["Emission Color"]); x.out["Emission Strength"].default_value = GLOWS[name]
    return x.finish(colour, .8 if name in GLOWS else .12, 0.0)


class Materials(dict):
    """Makes each material when it is first asked for."""
    def __missing__(self, name):
        self[name] = material(name)
        return self[name]


# --- meshes ---------------------------------------------------------------------------------------

def mesh(verts, faces, mat, worn=.85, smooth=True, crisp=None, blood=0.0):
    data = bpy.data.meshes.new("part")
    data.from_pydata(np.asarray(verts, float).tolist(), [], [tuple(int(i) for i in f) for f in faces])
    for name, value in (("worn", worn), ("blood", blood)):
        data.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", np.broadcast_to(np.asarray(value, np.float32), len(verts)).copy())
    o = bpy.data.objects.new("part", data); bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat)
    if smooth:
        data.polygons.foreach_set("use_smooth", np.ones(len(data.polygons), bool))
    if crisp:
        o.modifiers.new("crisp", "EDGE_SPLIT").split_angle = math.radians(crisp)
    return o


def turned(points, mat, sides=40, at=(0, 0), oval=1.0, crisp=40):
    """A round piece, from (height, radius) points in tiles, as if turned on a lathe. Few sides make it faceted."""
    verts, faces = [], []
    for z, r in points:
        verts += [(at[0] + r * math.cos(a), at[1] + r * oval * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, sides, False)]
    for i in range(len(points) - 1):
        for k in range(sides):
            l = (k + 1) % sides
            faces.append((i * sides + k, i * sides + l, (i + 1) * sides + l, (i + 1) * sides + k))
    return mesh(verts, faces, mat, smooth=sides > 12, crisp=crisp if sides > 12 else None)


def lathe(points, mat, **more):
    """`turned` in units, with corners that are worn round, so that they catch the light."""
    p = np.array(points, float)
    out = [p[0]]
    for i in range(1, len(p) - 1):
        a, b = p[i - 1] - p[i], p[i + 1] - p[i]
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        if min(la, lb) < .3:
            out.append(p[i]); continue
        r = min(1.6, la * .3, lb * .3)
        s, e = p[i] + a / la * r, p[i] + b / lb * r
        out += [s, (s + e) / 4 + p[i] / 2, e]
    out.append(p[-1])
    more.setdefault("crisp", 60)
    return turned([(z * K, max(r, .05) * K) for z, r in out], mat, **more)


def wrap(low, high, radius, mat, strip=.017, seed=1):
    """Leather strips wound around a grip, a little uneven. In tiles."""
    return wound([(0, 0, low / K), (0, 0, high / K)], radius / K, mat, strip / K, seed)


def frame_along(points):
    """Points along a line, with two directions across it at each."""
    p = np.asarray(points, float)
    d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]
    a = np.cross(d, (0, 1, 0)); bad = np.linalg.norm(a, axis=1) < 1e-3
    a[bad] = np.cross(d[bad], (1, 0, 0))
    a /= np.linalg.norm(a, axis=1)[:, None]
    return p, a, np.cross(a, d)


def smooth_line(points, n=60):
    """A soft curve through a few points."""
    p = np.asarray(points, float)
    if len(p) == 2:
        return p[0] + (p[1] - p[0]) * np.linspace(0, 1, n)[:, None]
    q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    out = []
    for i in range(len(p) - 1):
        a, b, c, d = q[i:i + 4]
        t = np.linspace(0, 1, max(4, n // (len(p) - 1)), i == len(p) - 2)[:, None]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.concatenate(out)


def tube(points, radii, mat, sides=20, flat=1.0, n=60, worn=.85, crisp=None):
    """A bent rod through (x, y, z) points. radii: one, or some that are spread along it. flat: how thick through y."""
    p, a, b = frame_along(smooth_line(points, n))
    r = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, np.size(radii)), np.atleast_1d(radii))
    angle = np.linspace(0, 2 * math.pi, sides, False)
    rings = p[:, None] + r[:, None, None] * (np.cos(angle)[None, :, None] * a[:, None] + flat * np.sin(angle)[None, :, None] * b[:, None])
    faces = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k)
             for i in range(len(p) - 1) for k in range(sides)]
    verts = np.concatenate([rings.reshape(-1, 3), p[:1], p[-1:]])
    low, high = len(verts) - 2, len(verts) - 1
    faces += [(low, (k + 1) % sides, k) for k in range(sides)]
    faces += [(high, (len(p) - 1) * sides + k, (len(p) - 1) * sides + (k + 1) % sides) for k in range(sides)]
    return mesh(verts * K, faces, mat, worn, crisp=crisp, smooth=sides > 7)


def ribbon(points, radius, mat, width, pitch, thick=2.2, seed=1, flat=1.0, hand=1, start=0.0, lap=.35, sides=34):
    """A flat strap wound around a line. Each turn lies over the edge of the one before."""
    rng = np.random.default_rng(seed)
    path = smooth_line(points, 400)
    way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    turns = way[-1] / pitch
    n = max(12, int(turns * sides))
    k = np.linspace(0, turns, n)
    slow = lambda size, every: size * np.interp(k, np.arange(0, turns + 2 * every, every), rng.uniform(-1, 1, len(np.arange(0, turns + 2 * every, every))))
    at = np.clip(k * pitch + slow(pitch * .13, .8), 0, way[-1])
    p, a, b = frame_along(path)
    pick = lambda v: np.stack([np.interp(at, way, v[:, i]) for i in range(3)], 1)
    c, a, b = pick(p), pick(a), pick(b)
    d = np.cross(b, a)
    angle = 2 * math.pi * k * hand + start
    out = np.cos(angle)[:, None] * a + np.sin(angle)[:, None] * b * flat
    w = width / 2 * (1 + slow(.13, .45)); lift = slow(.8, .6) + .8
    # Across the strap: up one side and down the other, with round edges.
    shape = np.array([(-1, -.4), (-.97, .35), (-.85, .85), (-.5, 1.05), (0, 1.12), (.5, 1.05), (.85, .85), (.97, .35), (1, -.4), (0, -.5)])
    tip = np.minimum(1, np.minimum(k, turns - k) * 7 + .15)       # both ends are tucked under
    verts = c[:, None] + d[:, None] * (shape[None, :, 0] * (w * (.5 + .5 * tip))[:, None])[..., None] \
        + out[:, None] * (radius + (lift * tip)[:, None] + shape[None, :, 1] * thick * tip[:, None] + (shape[None, :, 0] + 1) * lap * thick)[..., None]
    m = len(shape)
    faces = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)]
    return mesh(verts.reshape(-1, 3) * K, faces, mat)


def wound(points, radius, mat, strip=17, seed=1, flat=1.0, cross=False):
    """Straps wound around a line, uneven like handwork. cross lays two more over them, crossing each other."""
    tube(points, radius, mat, flat=flat)
    ribbon(points, radius, mat, strip * 1.12, strip * .84, 2.6, seed, flat, lap=.55)
    if cross:
        for hand in (1, -1):
            ribbon(points, radius + 4.2, mat, strip * .55, strip * 3.6, 1.8, seed + hand, flat, hand, math.pi / 2 * hand, 0, 48)


def relief(inside, thickness, worn, box, step, mat, blood=None, y=0.0, tilt=0.0):
    """A flat piece with the same relief on both sides: thickness and wear over a grid. In tiles."""
    x0, x1, z0, z1 = box
    xs, zs = np.arange(x0, x1, step), np.arange(z0, z1, step)
    x, z = np.meshgrid(xs, zs)
    solid = inside(x, z)
    half = np.where(solid, thickness(x, z), 0.0)
    keep = binary_dilation(solid)
    index = np.full(x.shape, -1); index[keep] = np.arange(keep.sum())
    n = keep.sum()
    front = np.stack([x[keep], y - half[keep], z[keep]], 1); back = np.stack([x[keep], y + half[keep], z[keep]], 1)
    a, b, c, d = index[:-1, :-1], index[:-1, 1:], index[1:, 1:], index[1:, :-1]
    whole = (np.minimum(np.minimum(a, b), np.minimum(c, d)) >= 0) & (solid[:-1, :-1] | solid[1:, 1:] | solid[:-1, 1:] | solid[1:, :-1])
    quads = np.stack([a[whole], b[whole], c[whole], d[whole]], 1)
    return mesh(np.concatenate([front, back]), np.concatenate([quads, quads[:, ::-1] + n]), mat, np.tile(worn(x, z)[keep], 2),
                blood=0.0 if blood is None else np.tile(blood(x, z)[keep], 2))


def sculpt(field, box, step, mat, worn=None):
    """A solid shape where field(x, y, z) is below 0. In units."""
    from skimage.measure import marching_cubes
    axes = [np.arange(a, b + step, step) for a, b in box]
    f = field(*np.meshgrid(*axes, indexing="ij"))
    verts, faces, _, _ = marching_cubes(f, 0, spacing=(step,) * 3)
    verts += [a[0] for a in axes]
    return mesh(verts * K, faces[:, ::-1], mat, .85 if worn is None else worn(*verts.T))


# --- paths ----------------------------------------------------------------------------------------

def line(path, n=48):
    """The points of a path. Several M make several lines."""
    if not isinstance(path, str):                      # or simply its points
        return [np.asarray(path, float)]
    lines, here = [], None
    for letter, numbers in re.findall(r"([MLQCZ])([^MLQCZ]*)", path):
        v = np.array([float(i) for i in numbers.replace(",", " ").split()]).reshape(-1, 2)
        t = np.linspace(0, 1, n)[1:, None]
        if letter == "M":
            lines.append([v[0]]); here = v[0]; v = v[1:]; letter = "L"
        if letter == "L":
            for p in v:
                lines[-1] += list(here + (p - here) * t); here = p
        elif letter == "Q":
            for c, p in v.reshape(-1, 2, 2):
                lines[-1] += list((1 - t) ** 2 * here + 2 * t * (1 - t) * c + t * t * p); here = p
        elif letter == "C":
            for c, d, p in v.reshape(-1, 3, 2):
                lines[-1] += list((1 - t) ** 3 * here + 3 * t * (1 - t) ** 2 * c + 3 * t * t * (1 - t) * d + t ** 3 * p); here = p
        elif letter == "Z":
            start = lines[-1][0]
            lines[-1] += list(here + (start - here) * t); here = start
    return [np.array(l) for l in lines]


def samples(path, gap=.6):
    """Points close together on a path, for measuring how far away it is."""
    out = []
    for l in line(path):
        way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(l, axis=0), axis=1))])
        t = np.linspace(0, way[-1], max(2, int(way[-1] / gap)))
        out.append(np.stack([np.interp(t, way, l[:, 0]), np.interp(t, way, l[:, 1])], 1))
    return np.concatenate(out)


def far(points, x, z):
    return cKDTree(points).query(np.stack([x.ravel(), z.ravel()], 1))[0].reshape(x.shape)


# --- engravings: 0 in a groove, 1 on top. x and z are in units, from the middle of the plate -------

def feathers(size=40, spread=3.4):
    def f(x, z):
        r, a = np.hypot(x * 1.05, z) / size, np.arctan2(z, np.maximum(x, 1e-3))
        across = np.abs(((a * spread + np.floor(r) % 2 * .5) % 1) - .5) * 2
        tip = (r + across ** 2 * .75) % 1
        barbs = .5 + .5 * np.cos((across * 2.0 + tip * 2.2) * 1.5 * math.pi)
        return np.clip(np.minimum(tip, 1 - tip) * 9, 0, 1) * (.55 + .45 * barbs) * np.clip(across * 9, .35, 1)
    return f


def scales(size=22):
    def f(x, z):
        row = z / size
        across = np.abs(((x / size + np.floor(row) % 2 * .5) % 1) - .5) * 2
        tip = (row + across ** 2 * .6) % 1
        return np.clip(np.minimum(tip, 1 - tip) * 6, 0, 1) * (.5 + .5 * tip)
    return f


def knots(size=30, width=.33):
    """Bands woven over and under each other, as on northern carvings. Each has a line down its middle."""
    def f(x, z):
        u, v = (x + z) / size * 1.2, (x - z) / size * 1.2
        du, dv = np.abs(u % 1 - .5), np.abs(v % 1 - .5)
        over = (np.floor(u) + np.floor(v)) % 2 == 0
        band = lambda d: np.clip((width - d) * 14, 0, 1) * (1 - .45 * np.clip(1.6 - d * 18, 0, 1))
        top, under = np.where(over, du, dv), np.where(over, dv, du)
        return np.where(top < width, band(top), band(under) * (top > width + .07))
    return f


def flames(size=46):
    def f(x, z):
        w = z + 9 * np.sin(x / 17.) + 5 * np.sin(x / 7. + 1)
        a = np.abs(((w / size + .30 * np.sin(x / 31.)) % 1) - .5) * 2
        return np.clip(a * 4, 0, 1) * (.6 + .4 * a)
    return f


def lines(gap=12, turn=0.0):
    def f(x, z):
        d = x * math.cos(turn) + z * math.sin(turn)
        return np.clip(np.abs(((d / gap) % 1) - .5) * 5, 0, 1)
    return f


def beads(size=11):
    def f(x, z):
        row = np.round(z / size / .87)
        u = ((x / size + row % 2 * .5) % 1) - .5; v = z / size / .87 - row
        return np.clip(1.25 - np.hypot(u, v * .87) * 2.6, 0, 1) ** .5
    return f


def scrolls(size=36):
    """Curling vines."""
    def f(x, z):
        i, j = np.round(x / size), np.round(z / size)
        u, v = x / size - i, z / size - j
        r, a = np.hypot(u, v), np.arctan2(v, u) * np.where((i + j) % 2 > 0, 1, -1)
        return np.clip(np.abs(((r * 3.2 - a / 2 / math.pi) % 1) - .5) * 4.5 - .25, 0, 1)
    return f


def scratches(size=9, seed=0):
    """Hammered and never polished."""
    def f(x, z):
        rng = np.random.default_rng(seed)
        n = gaussian_filter(rng.normal(size=x.shape), size / 3.0)
        return np.clip(.62 + n / (n.std() + 1e-9) * .22, 0, 1)
    return f


def drawn(strokes):
    """An engraving made of strokes that lie over each other like shingles, the last on top.

    Each is (kind, path, width) with kind "feather", "vine" or "cord". The path of a feather starts at its root.
    """
    def f(x, z):
        top = np.zeros(x.shape)
        grid = np.stack([x.ravel(), z.ravel()], 1)
        for kind, path, width in strokes:
            p = samples(path, 1.0)
            near = np.nonzero(((grid > p.min(0) - width) & (grid < p.max(0) + width)).all(1))[0]
            if not len(near):
                continue
            d, i = cKDTree(p).query(grid[near])
            t = i / max(1, len(p) - 1)
            way = p[np.minimum(i + 1, len(p) - 1)] - p[np.maximum(i - 1, 0)]
            side = np.sign(way[:, 0] * (grid[near, 1] - p[i, 1]) - way[:, 1] * (grid[near, 0] - p[i, 0]))
            if kind == "feather":
                w = width / 2 * np.clip(t / .12 + .35, 0, 1) * np.sqrt(np.clip(1 - ((t - .70) / .33).clip(0) ** 2, 0, 1))
                q = d / np.maximum(w, 1e-3)
                barbs = .5 + .5 * np.cos((i - d * 1.25) / 3.1 * math.pi * 2 / 1.9)
                high = .40 + .30 * (1 - q) + .22 * barbs * (q > .18) + .28 * np.clip(1.25 - d / 1.3, 0, 1) + .10 * side * q
            elif kind == "cord":
                w = np.full(len(d), width / 2); q = d / w
                high = np.sqrt(np.clip(1 - q * q, 0, 1)) * (.72 + .28 * np.cos((i + side * d * 1.6) / width * math.pi * 2))
            else:
                w = width / 2 * (1 - .75 * t); q = d / np.maximum(w, .4)
                high = .35 + .65 * np.sqrt(np.clip(1 - q * q, 0, 1))
            whole = (i > 0) & (i < len(p) - 1) if kind == "cord" else True      # cords are drawn in pieces
            on = (q < 1) & whole
            rim = (q >= 1) & (d < w + 1.7) & whole                 # a dark line around each stroke
            flat = top.ravel()
            flat[near[rim]] *= .25
            flat[near[on]] = np.clip(high[on], 0, 1)
            top = flat.reshape(x.shape)
        return top
    return f


def braid(path, width, swing, period, strands=3):
    """Cords woven along a path, truly over and under each other."""
    p = samples(path, 1.0)
    d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]
    across = np.stack([-d[:, 1], d[:, 0]], 1)
    i = np.arange(len(p)); pieces = []
    for k in range(strands):
        a = i / period * 2 * math.pi + k * 2 * math.pi / strands
        line_ = p + across * (np.sin(a) * swing)[:, None]
        for start in range(0, len(p) - 3, 5):
            j = min(start + 2, len(p) - 1)
            pieces.append((math.sin(2 * a[j]), ("cord", line_[max(0, start - 3):start + 10], width)))
    return [s for _, s in sorted(pieces, key=lambda q: q[0])]


def langets(m, mat, low, high, radius, wide=13, nails=4, pattern=None):
    """Iron straps down the front and back of a haft, nailed on."""
    for y in (-1, 1):
        plate(m[mat], "M %f %f L %f %f L %f %f L 0 %f L %f %f L %f %f Z" % (-wide / 2, high, wide / 2, high, wide / 2, low + wide, low, -wide / 2, low + wide, -wide / 2, high),
              None, (0, 0), 3.2, 1, 9999, 1, 2, y=y * radius)
    studs(m["steel"], [(0, radius + 3, z) for z in np.linspace(low + wide * 1.3, high - 14, nails)], 5)


def tally(path, height=16, gap=7, seed=1, width=1.2, depth=4):
    """Rows of five scratched strokes, as if someone kept count along a path."""
    rng = random.Random(seed)
    p = samples(path, 1.0)
    out, i, k = [], int(gap), 0
    while i < len(p) - gap:
        d = p[min(i + 3, len(p) - 1)] - p[max(i - 3, 0)]; d /= np.linalg.norm(d)
        up = np.array([-d[1], d[0]])
        if k % 5 == 4:                                 # the fifth crosses the other four
            a, b = p[i] - d * gap * 4.6 - up * height * .32, p[i] - d * gap * .4 + up * height * .32
            i += int(gap * .9)
        else:
            j = lambda: rng.uniform(-.14, .14) * height
            a, b = p[i] - up * height / 2 + d * j() * .5 + up * j(), p[i] + up * height / 2 + d * j() * .5 + up * j()
            i += int(gap)
        out.append(([tuple(a), tuple(b)], width, depth)); k += 1
    return out


def spiral(x, z, size, turns=1.6, start=0.0, hand=1):
    """The points of a tendril that curls up around (x, z), from the outside in."""
    t = np.linspace(0, 1, 60)
    a = start + hand * turns * 2 * math.pi * t
    r = size * (1 - t * .88)
    return np.stack([x + r * np.cos(a), z + r * np.sin(a)], 1)


RUNES = ["M0 0 L0 10 M0 10 L4 7 M0 6 L4 3", "M0 0 L0 10 L5 0 L5 10", "M0 0 L0 10 M0 9 L5 6 L0 3", "M0 0 L5 10 M5 0 L0 10",
         "M0 0 L0 10 M0 5 L5 10 M0 5 L5 0", "M4 0 L0 5 L4 10", "M0 0 L0 10 M5 0 L5 10 M0 7 L5 4",
         "M2.5 0 L2.5 10 M0 4 L5 6", "M0 0 L0 10 L4 7.5 L0 5 L5 0", "M2.5 0 L0 5 L2.5 10 L5 5 Z"]


def runes(path, size=22, gap=1.35, seed=1, width=2.2, depth=5.0):
    """Runes in a row along a path, to use as grooves of a plate."""
    rng = random.Random(seed)
    p = samples(path, 1.0)
    out, i = [], int(size * .3)
    while i + size * .5 < len(p):
        d = p[min(i + 3, len(p) - 1)] - p[max(i - 3, 0)]; d /= np.linalg.norm(d)
        up = np.array([-d[1], d[0]])
        for l in line(rng.choice(RUNES), 6):
            l = (l - (2.5, 5)) * size / 10
            out.append((p[i] + l[:, :1] * d + l[:, 1:] * up, width, depth))
        i += int(size * .5 * gap + size * .15)
    return out


# --- parts of weapons -----------------------------------------------------------------------------

def plate(mat, path, edge=None, at=(0, 0), thick=17, thin=.55, reach=180, grind=30, rim=6, pattern=None, margin=14, cut=6,
          grooves=(), ridges=(), holes=None, nicks=0, nick=5, seed=1, mirror="", y=0, turn=0.0, step=1.0, blood=0.0, rough=.0):
    """A flat piece of metal: an axe head, a guard, a flange.

    path: its outline. edge: the part of the outline that is ground sharp, `grind` wide. thick: half its thickness at
    the middle, falling to `thin` of that at `reach` from there. pattern: an engraving, inside a plain border `margin`
    wide. grooves and ridges: lists of (path, width, depth). nicks: how many notches the edge has.
    mirror: "x", "z" or "xz" repeats it on the other side. at: where its middle is. turn: degrees around that.
    """
    rng = random.Random(seed)
    ca, sa = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    outline = line(path)
    all_ = np.concatenate(outline)
    reach_x, reach_z = [(-max(abs(a[0]), abs(a[1])) if k in mirror else a[0], max(abs(a[0]), abs(a[1])) if k in mirror else a[1])
                        for k, a in (("x", (all_[:, 0].min(), all_[:, 0].max())), ("z", (all_[:, 1].min(), all_[:, 1].max())))]
    corners = np.array([(a, b) for a in reach_x for b in reach_z]) @ np.array([[ca, sa], [-sa, ca]]) + at
    box = (corners[:, 0].min() - 4, corners[:, 0].max() + 4, corners[:, 1].min() - 4, corners[:, 1].max() + 4)

    def place(x, z):
        x, z = x / K - at[0], z / K - at[1]
        x, z = x * ca + z * sa, z * ca - x * sa
        return (np.abs(x) if "x" in mirror else x), (np.abs(z) if "z" in mirror else z)
    rims = samples(path)
    for k, axis in (("x", 0), ("z", 1)):
        if k in mirror:
            rims = rims[rims[:, axis] > 1.5]            # the line in the middle isn't an edge
    sharp = samples(edge) if edge else None
    bites = []
    if edge:                                           # many small dents, and a few deep ones that are wider than deep
        for i in range(nicks * 2):
            r = nick * (rng.uniform(.5, 1.0) if i < nicks else rng.uniform(.12, .35))
            a = rng.uniform(0, 2 * math.pi)
            p = sharp[rng.randrange(len(sharp))]
            bites += [(p + (math.cos(a) * r * o, math.sin(a) * r * o), r * rng.uniform(.6, 1)) for o in (-.4, .4)]
    memory = {}

    def parts(x, z):
        key = x.shape
        if key in memory:
            return memory[key]
        u, v = place(x, z)
        fine = 3                                       # the outline is drawn this much finer than the grid
        lo = np.array([u.min(), v.min()]) - 2; size = np.array([np.ptp(u), np.ptp(v)]) + 4
        s = fine / step
        im = Image.new("L", tuple((size * s).astype(int) + 2)); pen = ImageDraw.Draw(im)
        for l in outline:
            pen.polygon([tuple(p) for p in (l - lo) * s], fill=1)
        for l in line(holes) if holes else ():
            pen.polygon([tuple(p) for p in (l - lo) * s], fill=0)
        a = np.asarray(im)
        inside = a[np.clip(((v - lo[1]) * s).round().astype(int), 0, a.shape[0] - 1), np.clip(((u - lo[0]) * s).round().astype(int), 0, a.shape[1] - 1)] > 0
        side = far(rims, u, v)
        if holes:
            side = np.minimum(side, far(samples(holes), u, v))
        out = far(sharp, u, v) if edge else np.full(u.shape, 1e3)
        for p, r in bites:
            inside &= np.hypot(u - p[0], v - p[1]) > r
        ragged = gaussian_filter(np.random.default_rng(seed + 50).normal(size=u.shape), 3 / step); ragged /= ragged.std() + 1e-9
        inside &= np.minimum(out, side) > ragged * .35 + .1
        body = thick * (1 - (1 - thin) * np.clip(np.hypot(u, v) / reach, 0, 1))
        half = body * np.minimum(np.clip(out / grind, 0, 1), np.clip(side / rim, 0, 1) ** .5 if rim else 1)
        if edge:                                       # near the edge only the grind counts, not the rim
            q = np.clip(out / grind, 0, 1)
            half = np.where(out <= side + .8, body * (.80 * q ** 1.25 + .20 * np.clip(q / .16, 0, 1)), half)
        worn = np.where(out < grind * .30, 1.0, np.where(out < grind, .90, .78))
        worn = np.where(np.abs(out - grind) < .8, .5, worn)
        if rough:
            half = half * (1 - rough * .55 * (1 - scratches(15 / step, seed)(u, v)))
        if pattern:
            field = (out > grind + margin * .5) & (side > margin)
            t = pattern(u, v)
            half = np.where(field, half - cut * (1 - t) * .8 - cut * .3, half)
            worn = np.where(field, .10 + .62 * t, np.where((np.abs(side - margin) < 1.8) & (out > grind), .2, worn))
        for sign, some in ((1, grooves), (-1, ridges)):
            for p, width, depth in some:
                d = far(samples(p), u, v)
                hit = np.clip(1.35 - d / width, 0, 1)
                half = half - sign * depth * hit
                worn = np.where(hit > .3, 1 - .92 * hit if sign > 0 else .9, worn)
        half = np.maximum(half, .7)
        red = np.zeros(u.shape)
        if blood:
            n = gaussian_filter(np.random.default_rng(seed).normal(size=u.shape), (5 / step, 14 / step)); n /= n.std() + 1e-9
            red = np.clip((n * .30 + blood * 1.5 - np.minimum(out, 200) / (grind * 1.7)) * 1.5, 0, .85)
        memory[key] = inside, half * K, worn, red
        return memory[key]
    return relief(lambda x, z: parts(x, z)[0], lambda x, z: parts(x, z)[1], lambda x, z: parts(x, z)[2],
                  tuple(b * K for b in box), step * K, mat, lambda x, z: parts(x, z)[3], y * K)


def haft(mat, low, high, radius=16.5, oval=1.0):
    return lathe([(low, radius * .9), (low + 3, radius), (high - 3, radius), (high, radius * .9)], mat, oval=oval)


def collar(mat, z, height=48, radius=26, inner=17):
    """An iron ring with a lip at both ends."""
    h, m = height / 2, (radius + inner) / 2
    lathe([(z - h, inner), (z - h + 1, radius), (z - h + 10, radius), (z - h + 12, m), (z + h - 12, m), (z + h - 10, radius), (z + h - 1, radius), (z + h, inner)], mat)


def band(mat, z, height=10, radius=22):
    lathe([(z - height / 2, radius * .7), (z - height / 2 + 1.5, radius), (z + height / 2 - 1.5, radius), (z + height / 2, radius * .7)], mat)


def eye(mat, z, height=150, radius=27, oval=1.0):
    """The sleeve of an axe or hammer head, around the haft."""
    h = height / 2
    lathe([(z - h, radius * .6), (z - h + 3, radius * 1.12), (z - h + 14, radius * 1.12), (z - h + 18, radius * .94), (z + h - 18, radius * .94),
           (z + h - 14, radius * 1.12), (z + h - 3, radius * 1.12), (z + h, radius * .6)], mat, oval=oval)


def butt(mat, z=0, radius=25, point=0):
    """The cap at the bottom of a haft. With point, it ends in a spike that long. Returns where the haft begins."""
    if point:
        lathe([(z, .5), (z + point * .6, radius * .44), (z + point, radius * .84)], mat)
    z += point
    lathe([(z, radius * .8), (z + 4, radius), (z + 15, radius), (z + 18, radius * .78), (z + 28, radius * .78), (z + 31, radius * .92), (z + 38, radius * .92), (z + 40, radius * .6)], mat)
    return z + 30


def spike(mat, z, length, radius=18, sides=4):
    """A point on top, with flat sides."""
    lathe([(z, radius * 1.15), (z + 6, radius * 1.15), (z + 9, radius * .85), (z + length * .35, radius), (z + length, .6)], mat, sides=sides)


def cone(mat, start, end, radius, sides=16, bend=(0, 0, 0)):
    """A spike or horn from one point to another. bend pushes its middle aside."""
    a, b = np.array(start, float), np.array(end, float)
    mid = (a + b) / 2 + bend
    tube([a, mid, b], [radius, radius * .72, radius * .36, .6], mat, sides, n=24)


def studs(mat, places, radius=6, both=True):
    """Rivets, at (x, y, z). both puts them on the back too."""
    for x, y, z in places:
        for s in (1, -1) if both and y else (1,):
            ball(mat, (x, y * s, z), radius, (1, .6, 1))


def ball(mat, at, radius, stretch=(1, 1, 1), sides=16, worn=.85):
    a, b = np.meshgrid(np.linspace(0, 2 * math.pi, sides, False), np.linspace(-math.pi / 2, math.pi / 2, sides // 2 + 1))
    p = np.stack([np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), np.sin(b)], -1).reshape(-1, 3) * radius * np.array(stretch) + at
    faces = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for i in range(sides // 2) for k in range(sides)]
    return mesh(p * K, faces, mat, worn)


def block(mat, middle, size, bevel=5, turn=0.0, worn=.85):
    """A box with worn edges. turn: degrees around y."""
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
    for v in o.data.vertices:
        x, y, z = v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]
        v.co = V((x * c + z * s + middle[0], y + middle[1], z * c - x * s + middle[2])) * K
    for name, value in (("worn", worn), ("blood", 0)):
        o.data.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", [value] * 8)
    o.data.materials.append(mat)
    b = o.modifiers.new("worn", "BEVEL"); b.width, b.segments = bevel * K, 2
    return o


def ring(mat, middle, radius, wire, axis=(0, 1, 0), stretch=1.0):
    """A closed ring, seen from along `axis`."""
    d = np.array(axis, float); d /= np.linalg.norm(d)
    a = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)); a /= np.linalg.norm(a); b = np.cross(d, a)
    verts, faces, n, k = [], [], 28, 8
    for i in range(n):
        u = 2 * math.pi * i / n
        out = math.cos(u) * a + math.sin(u) * b
        for j in range(k):
            v = 2 * math.pi * j / k
            verts.append(np.array(middle) + (math.cos(u) * a + math.sin(u) * b * stretch) * radius + (out * math.cos(v) + d * math.sin(v)) * wire)
    faces = [(i * k + j, (i + 1) % n * k + j, (i + 1) % n * k + (j + 1) % k, i * k + (j + 1) % k) for i in range(n) for j in range(k)]
    return mesh(np.array(verts) * K, faces, mat)


def chain(mat, points, link=13, wire=2.6):
    p = samples_3d(points, link * 1.35)
    for i in range(len(p) - 1):
        d = p[i + 1] - p[i]; d /= np.linalg.norm(d)
        across = np.cross(d, (0, 1, 0)); across /= np.linalg.norm(across) + 1e-9
        axis = np.array((0, 1, 0)) if i % 2 else across * .8 + np.array((0, .6, 0))
        axis = axis - axis.dot(d) * d; axis /= np.linalg.norm(axis)
        side = np.cross(axis, d)
        t = np.linspace(0, 2 * math.pi, 17)[:-1]
        loop = (p[i] + p[i + 1]) / 2 + np.cos(t)[:, None] * d * link * .95 + np.sin(t)[:, None] * side * link * .55
        tube(np.concatenate([loop, loop[:2]]), wire, mat, 7, n=36)


def samples_3d(points, gap):
    p = smooth_line(points, 200)
    way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    t = np.arange(0, way[-1], gap)
    return np.stack([np.interp(t, way, p[:, i]) for i in range(3)], 1)


def strip(mat, points, width, seed=1, thick=1.6):
    """A hanging strip of cloth or leather, with a torn end."""
    rng = np.random.default_rng(seed)
    p, a, b = frame_along(smooth_line(points, 30))
    n = 9
    u = np.linspace(-1, 1, n)
    w = width / 2 * (1 + .12 * np.sin(np.linspace(0, 7, len(p)) + seed))
    fold = np.sin(u[None] * 3 + np.linspace(0, 5, len(p))[:, None] + seed) * width * .10
    top = p[:, None] + a[:, None] * (u[None, :, None] * w[:, None, None]) + b[:, None] * fold[..., None]
    d = p[-1] - p[-2]; d /= np.linalg.norm(d)
    top[-1] += rng.uniform(-.1, .7, n)[:, None] * width * d
    verts = np.concatenate([(top - b[:, None] * thick).reshape(-1, 3), (top + b[:, None] * thick).reshape(-1, 3)])
    m = len(p) * n
    faces = []
    for i in range(len(p) - 1):
        for j in range(n - 1):
            q = (i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j)
            faces += [q, tuple(m + k for k in q[::-1])]
    return mesh(verts * K, faces, mat)


def tuft(mat, z, radius, length=34, count=120, seed=1, down=1):
    """Fur around a haft, hanging down (or up, with down=-1)."""
    rng = np.random.default_rng(seed)
    verts, faces = [], []
    for _ in range(count * 3):
        a = rng.uniform(0, 2 * math.pi); out = np.array((math.cos(a), math.sin(a), 0)); side = np.array((-out[1], out[0], 0))
        root = out * radius * .8 + (0, 0, z + rng.uniform(-6, 6))
        l = length * rng.uniform(.6, 1.15)
        tip = root + out * rng.uniform(5, 15) - (0, 0, l * down) + side * rng.uniform(-7, 7)
        i = len(verts)
        verts += [root - side * 2, root + side * 2, (root + tip) / 2 + out * 6 + side * 1.5, (root + tip) / 2 + out * 6 - side * 1.5, tip]
        faces += [(i, i + 1, i + 2, i + 3), (i + 3, i + 2, i + 4)]
    return mesh(np.array(verts) * K, faces, mat, smooth=False)


def union(a, b, soft=0.0):
    if not soft:
        return np.minimum(a, b)
    h = np.clip(.5 + .5 * (b - a) / soft, 0, 1)
    return b + (a - b) * h - soft * h * (1 - h)


def egg(p, middle, size):
    """How far outside an ellipsoid, roughly."""
    q = [(a - m) / s for a, m, s in zip(p, middle, size)]
    r = np.sqrt(q[0] ** 2 + q[1] ** 2 + q[2] ** 2)
    return (r - 1) * min(size)


def skull(mat, at, size=40, face=-1, jaw=True, horns=None, eyes=None):
    """A skull that looks along y (towards the viewer with face=-1), `size` from the middle to the crown."""
    s = size / 40

    def f(x, y, z):
        x, y, z = np.abs(x) / s, y * face / s, z / s                   # y grows towards the face
        p = (x, y, z)
        d = egg(p, (0, -4, 10), (29, 33, 30))
        d = union(d, egg(p, (0, 14, -12), (19, 17, 20)), 9)            # cheeks and upper jaw
        d = union(d, egg(p, (19, 14, -7), (8, 13, 6)), 6)
        d = union(d, egg(p, (11, 24, 6), (13, 7, 5)), 5)               # brow
        if jaw:
            d = union(d, egg(p, (0, 13, -37), (14, 14, 9)), 4)
            d = union(d, egg(p, (16, 4, -28), (5, 11, 14)), 4)
        d = -union(-d, egg(p, (11.5, 30, -2), (8.5, 15, 8)), 2)        # eyes
        d = -union(-d, egg(p, (0, 32, -13), (4.5, 9, 7)), 2)
        d = -union(-d, egg(p, (24, 12, 2), (6, 11, 8)), 4)             # temples
        teeth = np.where((z < -22) & (z > -34) & (y > 12), .9 * np.clip(np.cos(x * 1.15) * 2 - 1, 0, 1), 0)
        gap = np.where((np.abs(z + 28.5) < 1.4) & (y > 8), 3.0, 0)
        return (d + teeth + gap) * s
    r = 48 * s
    o = sculpt(f, ((-r, r), (-r, r), (-r * 1.05, r)), 1.6 * max(s, .5), mat,
               lambda x, y, z: np.clip(.25 + (np.hypot(x, y * .9) / s - 12) / 26, .05, 1))
    o.data.transform(__import__("mathutils").Matrix.Translation(V(at) * K))
    if eyes:
        for x in (-11, 11):
            ball(eyes, (at[0] + x * s, at[1] + face * 19 * s, at[2] - 1.5 * s), 5.5 * s)
    if horns:
        for x in (-1, 1):
            tube([(at[0] + x * 22 * s, at[1], at[2] + 22 * s), (at[0] + x * 52 * s, at[1], at[2] + 34 * s), (at[0] + x * 62 * s, at[1], at[2] + 72 * s)], [10 * s, 7 * s, .8], horns, 14)
    return o


def shaft(mat, top, radius=14, foot="iron", m=None, low=0):
    """A short wooden haft with a cap at the bottom."""
    lathe([(low, radius * .9), (low + 4, radius * 1.45), (low + 16, radius * 1.45), (low + 20, radius * .9)], m[foot])
    haft(mat, low + 12, top, radius)


def disc(mat, at, radius, thick, rim=None, sides=32, worn=.85):
    """A round plate that faces the viewer, such as a wheel pommel. rim: a second material for its border."""
    a = np.linspace(0, 2 * math.pi, sides, False)
    rows = [(0, thick * .75), (radius * .62, thick * .75), (radius * .7, thick), (radius * .92, thick), (radius, thick * .6)]
    rows += [(r, -t) for r, t in rows[::-1]]
    verts = np.array([(r * math.cos(k), t, r * math.sin(k)) for r, t in rows for k in a]) + at
    faces = [(i * sides + k, (i + 1) * sides + k, (i + 1) * sides + (k + 1) % sides, i * sides + (k + 1) % sides) for i in range(len(rows) - 1) for k in range(sides)]
    o = mesh(verts * K, faces, mat, worn, crisp=35)
    if rim:
        ring(rim, at, radius * .95, thick * .5)
    return o


def cross(mat, z, width, height=20, thick=26, drop=0, ends=None):
    """A straight sword guard, or one whose arms bend up (drop below 0: down)."""
    for s in (-1, 1):
        tube([(0, 0, z), (s * width * .5, 0, z + drop * .3), (s * width, 0, z + drop)], [height * .6, height * .42, height * .5], mat, 12, thick / height, 24)
        if ends:
            ball(mat, (s * width, 0, z + drop), ends)
    block(mat, (0, 0, z), (height * 1.9, thick * 1.35, height * 1.25), 4)


def bow_guard(mat, points, radius=5):
    """A bar of a sword's guard."""
    return tube(points, radius, mat, 10, n=40)


def beast(mat, at, size=30, snout=(0, 1), ears=True, eyes=None):
    """The head of a wolf or dragon in profile. snout: which way it looks, as (x, z)."""
    s = size / 30
    c, d = snout
    n = math.hypot(c, d); c, d = c / n, d / n

    def f(x, y, z):
        u, w = (x * c + z * d) / s, (z * c - x * d) / s                # u along the snout, w up from it
        p = (u, np.abs(y) / s, w)
        q = egg(p, (0, 0, 0), (22, 17, 18))
        q = union(q, egg(p, (22, 0, -3), (20, 9, 8)), 8)
        q = union(q, egg(p, (18, 0, -14), (17, 7, 4)), 3)
        q = union(q, egg(p, (11, 8, 8), (8, 6, 5)), 4)
        if ears:
            q = union(q, egg(p, (-12, 10, 20), (6, 4, 15)), 4)
        q = -union(-q, egg(p, (17, 15, 4), (5, 6, 3)), 1)
        q = -union(-q, egg(p, (40, 5, 0), (3, 3, 2)), 1)
        mouth = np.where((u > 12), np.abs(w + 9 + .06 * u) - 1.6, 9)
        q = np.maximum(q, -mouth)
        return q * s
    r = 46 * s
    o = sculpt(f, ((-r, r),) * 3, 1.5 * max(s, .5), mat)
    o.data.transform(__import__("mathutils").Matrix.Translation(V(at) * K))
    if eyes:
        for y in (-1, 1):
            ball(eyes, (at[0] + (16 * c - 4 * d) * s, at[1] + y * 12.5 * s, at[2] + (16 * d + 4 * c) * s), 3 * s)
    return o


def feather(mat, at, length, width, turn=0, y=0, curve=8):
    """turn: degrees from hanging straight down."""
    h, w = length, width / 2
    plate(mat, "M 0 0 Q %f %f %f %f Q %f %f %f %f Q %f %f %f %f Q %f %f 0 0 Z" % (
        w * .9, -h * .1, w, -h * .4, w * 1.1, -h * .8, curve, -h, -w * .6, -h * .85, -w, -h * .5, -w * .9, -h * .2),
        None, at, 2.2, .8, length, 1, 2, y=y, turn=turn, step=1.0,
        grooves=[("M 0 0 Q 0 %f %f %f" % (-h * .6, curve, -h), 1.2, -1.5)] + [("M 0 %f L %f %f" % (-h * (.15 + .1 * i), w * s, -h * (.27 + .1 * i)), 1.0, 1.4) for i in range(7) for s in (-1, 1)])
