"""The sharper look of the camp, after a picture Pelle sent. Pictures go to assets/camp/sharp.

Uses the models of make_camp_art.py, but with
- pictures twice as large (two pixels for each of the game's), so that they stay sharp on a large window,
- surfaces with real grain: fibres and cracks in wood, chips in stone, weave and stains in cloth,
  worn light edges and dirt in the corners,
- a neutral daylight instead of a warm one. Warmth is left to the fires.
The cottages, the small tent, the fences, the torch, the ground and the roofs of the smithy and the store shed
have new models here.

Run like make_camp_art.py: python make_sharp_art.py [names ...]
"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageFilter
import make_camp_art as C
from make_camp_art import Model, V

C.OUT = os.path.join(C.OUT, "sharp")
DETAIL = 2                         # pixels for each of the game's
SAMPLES = int(os.environ.get("SAMPLES", 48))

WOOD = ("wood", "greywood", "oldwood", "plank", "shingle", "brownwood", "bark", "char", "cut")
STONE = ("stone", "block", "hearth", "fieldstone", "bridge_stone", "flag", "clay")
CLOTH = ("canvas", "cover", "sack", "red", "blue", "night", "linen", "hide", "drape")
COATS = ("coat", "red_coat", "white_coat", "black_coat", "bay", "muzzle")
EARTH = ("dirt", "soil", "wetmud", "ash")

#      dark, middle and light colour
COLOURS = {
    "wood": ("#17130f", "#4a4036", "#7d7061"),
    "greywood": ("#1a1714", "#544b41", "#8a7e6f"),
    "oldwood": ("#16110d", "#4a3c2f", "#7c6a56"),
    "plank": ("#16110d", "#473a2e", "#776755"),
    "shingle": ("#15110e", "#4b4138", "#7e7265"),
    "brownwood": ("#1a120c", "#4d3a2a", "#7a624b"),
    "bark": ("#120f0c", "#3f362d", "#70655a"),
    "cut": ("#2e251b", "#6b5a45", "#94806a"),
    "stone": ("#151515", "#454340", "#75726c"),
    "block": ("#1c1a18", "#575249", "#8b8578"),
    "hearth": ("#1b1a18", "#54504a", "#88837a"),
    "fieldstone": ("#1d1a17", "#5a544b", "#928a7d"),
    "flag": ("#151413", "#403c38", "#6d675f"),
    "canvas": ("#2a241b", "#6a5d4a", "#94866f"),
    "cover": ("#2b251d", "#6d6150", "#988b76"),
    "sack": ("#2a2319", "#675843", "#8f7e65"),
    "red": ("#1d0908", "#561a16", "#7c2e27"),
    "night": ("#0b0c16", "#1f2338", "#3a3f5a"),
    "rope": ("#2a2318", "#6a5a42", "#94846a"),
    "dirt": ("#14100c", "#3a3026", "#64574a"),
    "soil": ("#0f0d09", "#282319", "#443c2e"),
    "wetmud": ("#0d0b09", "#2a231c", "#4c4238"),
    "grass": ("#10130a", "#2c311c", "#4d5032"),
    "leaf": ("#10150b", "#2f3b20", "#56633a"),
    "straw": ("#221c12", "#5a4d35", "#85765a"),
    "iron": ("#0b0c0d", "#2f3133", "#7c7f82"),
    "hair_red": ("#180f09", "#43301f", "#674d36"),
    "coat": ("#120c09", "#33261c", "#54422f"),
    "red_coat": ("#1b120c", "#49341f", "#6d5138"),
    "white_coat": ("#3a342c", "#726a5d", "#9a9182"),
    "black_coat": ("#080706", "#1a1715", "#39322c"),
    "bay": ("#150e09", "#37261a", "#5a4431"),
    "muzzle": ("#2a1f1a", "#57443a", "#7a6355"),
    "water": ("#04070a", "#10181d", "#22303a"),
}
C.MATERIALS["oldwood"] = C.MATERIALS["greywood"]
for _n, _c in COLOURS.items():
    C.MATERIALS[_n] = _c + C.MATERIALS[_n][3:]
C.MATERIALS["shingle"] = C.MATERIALS["shingle"][:6] + (0.22, 0)          # moss on the roof

plain_material, plain_scene = C.material, C.scene


class Graph:
    """Short names for building a Blender material."""

    def __init__(self, tree):
        self.t, self.n, self.link = tree, tree.nodes, tree.links.new

    def put(self, socket, value):
        if hasattr(value, "links"):
            self.link(value, socket)
        else:
            socket.default_value = value

    def math(self, op, a, b=0.0, c=0.0, clamp=False):
        m = self.n.new("ShaderNodeMath")
        m.operation, m.use_clamp = op, clamp
        for s, v in zip(m.inputs, (a, b, c)):
            self.put(s, v)
        return m.outputs[0]

    def noise(self, where, scale, detail=5, rough=0.6, shift=0.0, warp=0.0):
        p = self.n.new("ShaderNodeMapping")
        self.put(p.inputs["Scale"], scale if isinstance(scale, tuple) else (scale,) * 3)
        p.inputs["Location"].default_value = (shift, shift * 0.7, shift * 1.3)
        self.link(where, p.inputs[0])
        t = self.n.new("ShaderNodeTexNoise")
        t.inputs["Scale"].default_value = 1.0
        t.inputs["Detail"].default_value = detail
        t.inputs["Roughness"].default_value = rough
        t.inputs["Distortion"].default_value = warp
        self.link(p.outputs[0], t.inputs["Vector"])
        return t.outputs[0]

    def span(self, x, a, b, lo=0.0, hi=1.0):
        """x from a to b becomes lo to hi, and no further."""
        m = self.n.new("ShaderNodeMapRange")
        for s, v in zip(m.inputs, (x, a, b, lo, hi)):
            self.put(s, v)
        return m.outputs[0]

    def crack(self, x, width):
        """1 along the lines where a noise crosses its middle, 0 elsewhere."""
        return self.span(self.math("ABSOLUTE", self.math("SUBTRACT", x, 0.5)), 0.0, width, 1.0, 0.0)

    def times(self, *all_):
        out = all_[0]
        for x in all_[1:]:
            out = self.math("MULTIPLY", out, x)
        return out

    def mix(self, amount, a, b):
        m = self.n.new("ShaderNodeMix")
        m.data_type = "RGBA"
        self.put(m.inputs[0], amount), self.put(m.inputs[6], a), self.put(m.inputs[7], b)
        return m.outputs[2]


def material(name):
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    kind = "wood" if name in WOOD else "stone" if name in STONE else "cloth" if name in CLOTH else "earth" if name in EARTH else "coat" if name in COATS \
        else "iron" if name == "iron" else None
    if kind is None:
        return plain_material(name)
    dark, mid, light, _, _, rough, moss, _ = C.MATERIALS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    g = Graph(m.node_tree)
    shader = g.n["Principled BSDF"]
    geo = g.n.new("ShaderNodeNewGeometry")
    spot, normal = geo.outputs["Position"], geo.outputs["Normal"]
    uv = g.n.new("ShaderNodeUVMap").outputs[0]
    deep = 0.012
    shiny = rough
    if kind == "wood":
        bands = g.noise(uv, (24, 1.7, 1), 7, 0.62, warp=0.3)
        fibre = g.noise(uv, (120, 5, 1), 3, 0.6, 3.1)
        wear = g.noise(spot, 5, 5, 0.65, 7.7)
        gaps = g.math("MAXIMUM", g.times(g.crack(g.noise(uv, (26, 1.1, 1), 3, 0.5, 9.3), 0.035), g.span(wear, 0.42, 0.6)),
                      g.times(g.crack(g.noise(uv, (55, 2.6, 1), 2, 0.5, 5.3), 0.05), 0.55))
        tint = g.math("ADD", g.math("MULTIPLY", bands, 0.62), g.math("ADD", g.times(fibre, 0.30), g.times(wear, 0.16)))
        tint = g.math("SUBTRACT", tint, 0.04)
        high = g.math("SUBTRACT", g.math("ADD", g.times(bands, 0.7), g.times(fibre, 0.45)), g.times(gaps, 0.9))
        grime, edge_light = 0.85, 0.5
    elif kind in ("stone", "iron"):
        big = g.noise(spot, 6, 9, 0.66)
        grain = g.noise(spot, 55, 4, 0.7, 3.3)
        pits = g.span(g.noise(spot, 28, 3, 0.6, 8.1), 0.30, 0.40, 1.0, 0.0)
        gaps = g.math("MAXIMUM", g.times(g.crack(g.noise(spot, 3.2, 4, 0.6, 1.9), 0.012), 0.7), g.times(pits, 0.6))
        tint = g.math("ADD", g.times(big, 0.66), g.times(grain, 0.36))
        high = g.math("SUBTRACT", g.math("ADD", big, g.times(grain, 0.4)), g.times(gaps, 0.6))
        grime, edge_light = 0.85, 0.45
        deep = 0.02
        if kind == "iron":
            shader.inputs["Metallic"].default_value = 0.6
    elif kind == "cloth":
        weave = g.math("ADD", g.noise(uv, (190, 16, 1), 2, 0.5), g.noise(uv, (16, 190, 1), 2, 0.5, 2.2))
        weave = g.math("MULTIPLY", weave, 0.5)
        stain = g.noise(spot, 3.2, 7, 0.68, 4.4, 0.4)
        worn = g.noise(spot, 14, 6, 0.7, 6.6)
        gaps = g.span(stain, 0.34, 0.46, 0.75, 0.0)
        tint = g.math("ADD", g.times(weave, 0.5), g.math("ADD", g.times(stain, 0.3), g.times(worn, 0.24)))
        high = g.math("ADD", g.times(weave, 0.6), g.times(worn, 0.5))
        grime, edge_light = 0.7, 0.2
        deep = 0.008
    elif kind == "coat":                                # short hair lying down and back, with mud and rubbed patches
        hair = g.noise(spot, (38, 120, 30), 4, 0.65, 1.7, 0.5)
        patch = g.noise(spot, 7, 6, 0.65, 5.1)
        gaps = g.span(g.noise(spot, 4, 7, 0.7, 9.9), 0.34, 0.44, 0.55, 0.0)
        tint = g.math("ADD", g.times(hair, 0.62), g.times(patch, 0.40))
        high = g.math("ADD", g.times(hair, 0.9), g.times(patch, 0.3))
        grime, edge_light = 0.75, 0.0
        deep = 0.012
    else:
        big = g.noise(spot, 5, 9, 0.7)
        grain = g.noise(spot, 42, 6, 0.75, 3.3)
        gaps = g.span(grain, 0.36, 0.44, 0.6, 0.0)
        tint = g.math("ADD", g.times(big, 0.55), g.times(grain, 0.48))
        high = g.math("ADD", g.times(big, 0.6), g.times(grain, 0.8))
        grime, edge_light = 0.8, 0.0
        deep = 0.03
        shiny = g.span(big, 0.38, 0.6, 0.35, 0.95)
    ramp = g.n.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.34, C.linear(dark)
    e[1].position, e[1].color = 0.68, C.linear(light)
    e.new(0.50).color = C.linear(mid)
    g.link(tint, ramp.inputs[0])
    colour = ramp.outputs[0]
    if moss:
        sep = g.n.new("ShaderNodeSeparateXYZ")
        g.link(normal, sep.inputs[0])
        patch = g.math("ADD", g.noise(spot, 3.0, 8, 0.7, 11.0), g.times(sep.outputs[2], 0.16))
        patch = g.span(patch, 0.84 - moss * 0.5, 0.92 - moss * 0.5)
        green = g.mix(g.noise(spot, 60, 3, 0.7), C.linear("#14180c"), C.linear("#4c5230"))
        colour = g.mix(g.times(patch, 0.85), colour, green)
    # worn, lighter edges, and dirt where things meet
    bevel = g.n.new("ShaderNodeBevel")
    bevel.samples = 6
    bevel.inputs["Radius"].default_value = 0.014
    dot = g.n.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    g.link(bevel.outputs[0], dot.inputs[0]), g.link(normal, dot.inputs[1])
    edge = g.times(g.span(dot.outputs["Value"], 0.99, 0.80), g.span(g.noise(spot, 24, 4, 0.7, 2.0), 0.38, 0.6))
    colour = g.mix(g.times(edge, edge_light), colour, C.linear(light))
    ao = g.n.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.16
    shade = g.span(ao.outputs["AO"], 0.15, 0.85, 1.0 - grime, 1.0)
    attr = g.n.new("ShaderNodeAttribute")
    attr.attribute_name = "tone"
    shade = g.times(shade, attr.outputs["Fac"], g.math("SUBTRACT", 1.0, g.times(gaps, 0.8)))
    mul = g.n.new("ShaderNodeVectorMath")
    mul.operation = "SCALE"
    g.link(colour, mul.inputs[0]), g.link(shade, mul.inputs["Scale"])
    g.link(mul.outputs[0], shader.inputs["Base Color"])
    g.put(shader.inputs["Roughness"], shiny)
    shader.inputs["Specular IOR Level"].default_value = 0.3
    b = g.n.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 1.0
    b.inputs["Distance"].default_value = deep
    g.link(high, b.inputs["Height"]), g.link(b.outputs[0], shader.inputs["Normal"])
    return m


def scene():
    import bpy
    s = plain_scene()
    s.cycles.samples = SAMPLES
    s.cycles.use_denoising = True                       # with the surfaces as a guide, so their grain is kept
    s.cycles.denoiser = "OPENIMAGEDENOISE"
    s.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    s.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
    s.cycles.filter_width = 1.2
    back = s.world.node_tree.nodes["Background"]
    back.inputs[0].default_value = (0.80, 0.86, 0.94, 1)
    back.inputs[1].default_value = 0.55
    for name, energy, colour in (("sun", 4.6, (1.0, 0.97, 0.92)), ("fill", 1.1, (0.88, 0.93, 1.0))):
        light = bpy.data.lights[name]
        light.energy, light.color = energy, colour
    return s


def grade(c):
    """Neutral and dark, with deep shadows and clear lights. What glows keeps its colour."""
    grey = (c @ V([0.35, 0.45, 0.20]))[..., None]
    out = np.clip(grey + (c - grey) * 0.92, 0, 1)
    out = out ** 1.18 * 1.12 * V([1.0, 0.975, 0.945])
    fire = np.clip((c[..., :1] - c[..., 2:3] - 0.45) / 0.2, 0, 1) * np.clip((c[..., :1] - 0.6) / 0.2, 0, 1)
    return np.clip(out * (1 - fire) + c * fire, 0, 1)


def finish(a, seed=0):
    im = Image.fromarray((grade(a[..., :3]) * 255).astype(np.uint8))
    c = np.asarray(im.filter(ImageFilter.UnsharpMask(1.0, 75, 0)), float)
    c += np.random.default_rng(seed).normal(0, 1.6, c.shape[:2])[..., None]      # a little grain
    alpha = np.clip((a[..., 3:] - 0.06) / 0.9, 0, 1) * 255
    return punch(np.concatenate([np.clip(c, 0, 255), alpha], -1).astype(np.uint8))


def punch(image, local=0.40, curve=0.28, gain=1.08):
    """Deepens the shadows and lifts the lights, like the picture: against what is nearby, and overall."""
    def blur(x):
        return np.asarray(Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14)), float)
    c, cover = image[..., :3].astype(float), image[..., 3] / 255
    light = c @ V([0.35, 0.45, 0.20])
    near = blur(light * cover) / np.maximum(blur(cover * 255) / 255, 0.05)
    x = np.clip((light + local * (light - near)) / 255, 0, 1)
    usual = 0.26                                         # the brightness that stays as it is
    x = np.where(x < usual, usual * (x / usual) ** (1 + curve), x + curve * 0.35 * (x - usual) * (1 - x))
    times = np.clip(gain * x * 255 / np.maximum(light, 1), 0.25, 1.9)[..., None]
    glow = np.clip((c[..., :1] - c[..., 2:3] - 115) / 50, 0, 1) * np.clip((c[..., :1] - 150) / 50, 0, 1)
    c = c * (times * (1 - glow) + glow)
    return np.concatenate([np.clip(c, 0, 255).astype(np.uint8), image[..., 3:]], -1)


def shoot(box, larger=DETAIL):
    """Like make_camp_art's, but keeps every pixel."""
    import bpy
    s = bpy.context.scene
    left, top, right, bottom = box
    shrunk = C.LARGER
    C.LARGER = 1
    w, h = right - left, bottom - top
    s.render.resolution_x, s.render.resolution_y = w * larger, h * larger
    s.render.resolution_percentage = 100
    s.camera.data.ortho_scale = max(w, h) / 90.5097
    s.camera.data.clip_end = 500
    x, y = (left + right) / 2 / 64, (top + bottom) / 2 / 32
    gx, gy = (x + y) / 2, (y - x) / 2
    d = 100
    s.camera.location = (gx + d * math.sin(math.radians(60)) / math.sqrt(2),
                         -gy - d * math.sin(math.radians(60)) / math.sqrt(2), d * math.cos(math.radians(60)))
    C.LARGER = shrunk
    path = "/tmp/sharp_%d.png" % os.getpid()
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return np.asarray(Image.open(path).convert("RGBA"), float) / 255


def crop(image, box):
    """Cuts away what is empty, in steps of whole game pixels."""
    ys, xs = np.nonzero(image[..., 3] > 2)
    k = DETAIL if image.shape[1] == (box[2] - box[0]) * DETAIL else 1
    if len(ys) == 0:
        return image[:k, :k], box[0], box[1]
    y0, y1, x0, x1 = ys.min() // k, ys.max() // k + 1, xs.min() // k, xs.max() // k + 1
    return image[y0 * k:y1 * k, x0 * k:x1 * k], box[0] + x0, box[1] + y0


# Pale things that would shine beside the rest.
DUST = {"wagon": 0.80, "sacks": 0.70, "clothesline": 0.86, "boulder": 0.82, "campfire": 0.85}
plain_save = C.save


def save(name, image, left, top):
    if name in DUST:
        glow = image[..., :1].astype(int) - image[..., 2:3] > 110
        image = image.copy()
        image[..., :3] = np.where(glow, image[..., :3], image[..., :3] * DUST[name])
    plain_save(name, image, left, top)


C.material, C.scene, C.shoot, C.old_school, C.crop, C.save = material, scene, shoot, finish, crop, save
plain_render, piece = C.render, C.piece


def render(name, model, rest=None, shadow=True, hole=None, feather=None, post=None):
    """Like make_camp_art's, with soft edges worked out for every one of the smaller pixels."""
    def finer(gx, gy):
        out = np.zeros((gx.shape[0] * DETAIL, gx.shape[1] * DETAIL))
        for i in range(DETAIL):
            for j in range(DETAIL):
                down, right = ((k + 0.5) / DETAIL - 0.5 for k in (i, j))
                out[i::DETAIL, j::DETAIL] = feather(gx + (down / 32 + right / 64) / 2, gy + (down / 32 - right / 64) / 2)
        return out
    plain_render(name, model, rest, shadow, hole, finer if feather else None, post)


C.render = render


def stream(n):
    """The stream lies below the ground, so the ground that catches the shadows must be open above it."""
    def opened(name, model, shadow, feather):
        render(name, model, shadow=shadow, feather=feather, hole=(-2.3, 2.3))
    C.render = opened
    plain_stream(n)
    C.render = render


plain_stream = C.PIECES["stream"]
C.PIECES["stream"] = C.PIECES["stream_bridged"] = stream


# ---------------------------------------------------------------- the new models

def board(m, a, b, width, thick, mat="plank", tone=None, warp=0.02, ends=True):
    """A rough board from a to b, standing on its edge: uneven edges, a slight bend and split ends."""
    r = m.r
    a, b = V(a, float), V(b, float)
    d = b - a
    length = np.linalg.norm(d)
    d /= length
    up = V([0, 0, 1.0]) - d * d[2]
    up /= np.linalg.norm(up)
    out = np.cross(d, up)
    n = max(4, int(length / 0.07))
    t = np.linspace(0, 1, n)
    seed = r.uniform(0, 9, 4)
    bend = np.sin(t * 3 + seed[0]) * warp
    top = width / 2 * (1 + 0.10 * np.sin(t * length * 5 + seed[1]) + r.normal(0, 0.035, n))
    low = width / 2 * (1 + 0.10 * np.sin(t * length * 4 + seed[2]) + r.normal(0, 0.035, n))
    c = thick / 2
    ring = []
    for o, h in ((c, -0.82), (c, 0.82), (c * 0.55, 1.0), (-c * 0.55, 1.0), (-c, 0.82), (-c, -0.82), (-c * 0.55, -1.0), (c * 0.55, -1.0)):
        side = top if h > 0 else low
        ring.append(a + d * (t * length)[:, None] + out * (o + bend)[:, None] + up * (h * side)[:, None])
    p = np.stack(ring, 1)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(8), indexing="ij")
    k = (j + 1) % 8
    f = np.stack([i * 8 + j, i * 8 + k, (i + 1) * 8 + k, (i + 1) * 8 + j], -1).reshape(-1, 4)
    across = V([-0.82, 0.82, 1, 1.1, 1.3, 2.9, 3.0, 3.1]) * width / 2 + seed[3]
    uv = np.stack(np.broadcast_arrays(across[None], (t * length)[:, None]), -1).reshape(-1, 2)
    tone = r.uniform(0.7, 1.15) if tone is None else tone
    m.add(p.reshape(-1, 3), f, mat, uv, tone, False)
    if ends:
        for row in (p[0], p[-1]):
            m.add(np.concatenate([row, [row.mean(0)]]), [[q, (q + 1) % 8, 8] for q in range(8)], "cut", None, tone * 0.8, False)


def post(m, x, y, h, rad, mat="greywood", tone=None):
    """A hewn post with a blunt, weathered top."""
    lean = m.r.uniform(-0.025, 0.025, 2)
    top = V([x + lean[0], y + lean[1], h])
    m.log((x, y, -0.05), top, rad, rad * 0.9, mat, sides=9, wobble=0.16, ends=None, tone=tone)
    m.log(top - [0, 0, 0.002], top + [0, 0, rad * 0.45], rad * 0.9, rad * 0.62, mat, sides=9, wobble=0.16, ends="cut", tone=tone)


def lashing(m, x, y, z, rad, turns=5):
    for k in range(turns):
        m.ring((x, y, z + k * 0.021), (m.r.uniform(-0.12, 0.12), m.r.uniform(-0.12, 0.12), 1), rad, 0.0125, n=18, tone=m.r.uniform(0.7, 1.1))
    a = m.r.uniform(0, 6.3)
    e = V([x + math.cos(a) * rad, y + math.sin(a) * rad, z])
    m.log(e, e + [math.cos(a) * 0.03, math.sin(a) * 0.03, -0.14], 0.011, 0.007, "rope", sides=5, ends=None)


def weeds(m, spots, size=0.15):
    for s in spots:
        m.blades(V(s) + np.concatenate([m.r.normal(0, 0.05, (16, 2)), np.zeros((16, 1))], 1), size, 0.011, "grass", 0.8)


# The wall around Saivon, after a second picture from Pelle: upright planks under a cap beam, square posts, stones along the foot.
# It takes the same room as the logs of the old look.
WALL_BACK, WALL_FRONT = 1.85, 1.22
POST = 2.45


def timber(m, centre, size, tone=None, mat="oldwood", turn=(0, 0, 0)):
    m.box(centre, size, mat, turn, jitter=0.007, tone=m.r.uniform(0.8, 1.1) if tone is None else tone, bevel=0.016)


def boards_up(m, x0, x1, z0, z1, y, thick=0.05, mat="oldwood"):
    """Upright planks side by side, each with its own width, colour and wear."""
    r, x = m.r, x0
    while x < x1 - 0.01:
        w = r.uniform(0.13, 0.21)
        if x1 - x - w < 0.09:
            w = x1 - x
        timber(m, (x + w / 2, y + r.uniform(-0.012, 0.012), (z0 + z1) / 2), (w - 0.012, thick, z1 - z0), r.uniform(0.55, 1.05), mat,
               (0, r.uniform(-0.35, 0.35), 0))
        x += w


def foot_stones(m, x0, x1, side, many=1.0):
    """Stones thrown up against the foot of a wall, in heaps with gaps between."""
    r = m.r
    x = x0 + r.uniform(0, 0.12)
    while x < x1:
        s = r.uniform(0.07, 0.135)
        if r.random() < 0.82 * many:
            m.stone((x, side * (0.13 + s * r.uniform(0.5, 1.0)), s * 0.45), (s * 1.15, s * 0.85, s * 0.8), "fieldstone", tone=r.uniform(0.5, 0.95))
            if r.random() < 0.45:
                m.stone((x + r.uniform(-0.08, 0.08), side * 0.13, s * 1.3), (s * 0.8, s * 0.6, s * 0.6), "fieldstone", tone=r.uniform(0.5, 0.9))
        else:
            x += r.uniform(0.05, 0.2)
        x += s * 1.55


def wall(seed, height, rubble=False):
    """Two tiles of wall along x, with a narrow post in the middle. Great posts stand where walls meet."""
    m = Model(seed)
    r = m.r
    boards_up(m, 0.0, 2.0, 0.02, height - 0.05, 0.0)
    for side in (1, -1):
        for z in ((0.24, 0.66) if height < 1.5 else (0.3, 1.22)):
            timber(m, (1.0, side * 0.05, z + r.uniform(-0.015, 0.015)), (2.02, 0.055, 0.1), r.uniform(0.8, 1.05), turn=(0, r.uniform(-0.4, 0.4), 0))
            for x in np.arange(0.28, 2, 0.44):
                m.stone((x + r.uniform(-0.05, 0.05), side * 0.08, z), (0.014, 0.009, 0.014), "iron", rough=0.05)
    cut = r.uniform(0.3, 1.7)                             # the cap beam is laid in two lengths
    for a, b in ((-0.02, cut - 0.006), (cut + 0.006, 2.02)):
        timber(m, ((a + b) / 2, 0, height), (b - a, 0.22, 0.13), r.uniform(0.95, 1.2), turn=(0, r.uniform(-0.3, 0.3), 0))
    timber(m, (1, 0, height / 2 + 0.05), (0.22, 0.27, height + 0.12), 0.95)
    timber(m, (1, 0, height + 0.14), (0.30, 0.35, 0.1), 1.15)
    timber(m, (1, 0, 0.09), (0.28, 0.33, 0.18), 0.8)
    foot_stones(m, 0.1, 0.8, 1)
    foot_stones(m, 1.22, 1.95, 1)
    if rubble:
        for _ in range(26):
            t = r.uniform(0, 1) ** 1.5
            x, s = np.clip(r.normal(1.0, 0.38), 0.2, 1.8), r.uniform(0.08, 0.15)
            m.stone((x, 0.17 + (1 - t) * 0.2, 0.05 + t * 0.4 * max(0, 1 - abs(x - 1))), (s, s * 0.9, s * 0.7), "fieldstone", tone=r.uniform(0.5, 0.95))
    weeds(m, [(r.uniform(0, 2), r.choice([-1, 1]) * r.uniform(0.14, 0.34), 0) for _ in range(20)], 0.14)
    return m


for _i in range(3):
    C.PIECES["palisade_x%d" % (_i + 1)] = lambda n, s=_i: render(n, wall(211 + s, WALL_BACK, s == 2))
    C.PIECES["palisade_y%d" % (_i + 1)] = lambda n, s=_i: render(n, wall(221 + s, WALL_BACK, s == 2).swapped())
for _i in range(2):
    C.PIECES["fence_x%d" % (_i + 1)] = lambda n, s=_i: render(n, wall(241 + s, WALL_FRONT))
    C.PIECES["fence_y%d" % (_i + 1)] = lambda n, s=_i: render(n, wall(251 + s, WALL_FRONT).swapped())


def great_post(seed, height=POST, stones=True):
    """A thick square post of planks between corner timbers, with an iron band, a foot and a heavy cap."""
    m = Model(seed)
    r = m.r
    half = 0.25
    m.box((0, 0, height / 2), (half * 1.84, half * 1.84, height), "char", tone=0.8)
    for side in (-1, 1):
        sheet = Model(seed + 7 + side)
        boards_up(sheet, -half + 0.06, half - 0.06, 0.1, height - 0.1, side * (half - 0.02), 0.04)
        m.join(sheet)
        m.join(sheet.swapped())
        for other in (-1, 1):
            timber(m, (side * half, other * half, height / 2), (0.1, 0.1, height - 0.04), r.uniform(0.95, 1.15))
    timber(m, (0, 0, 0.13), (0.66, 0.66, 0.26), 0.85)
    timber(m, (0, 0, 0.285), (0.60, 0.60, 0.05), 1.0)
    m.box((0, 0, height - 0.17), (0.625, 0.625, 0.075), "iron", jitter=0.002, tone=0.9)
    timber(m, (0, 0, height - 0.07), (0.64, 0.64, 0.07), 0.85)
    timber(m, (0, 0, height + 0.05), (0.74, 0.74, 0.17), 1.1)
    for side in (-1, 1):                                   # a frame around the top, with a sunken middle
        timber(m, (0, side * 0.3, height + 0.15), (0.72, 0.12, 0.05), 1.2)
        timber(m, (side * 0.3, 0, height + 0.15), (0.12, 0.48, 0.05), 1.15)
    if stones:
        for _ in range(9):
            a, s = r.uniform(-0.6, 2.2), r.uniform(0.06, 0.11)
            m.stone((math.cos(a) * 0.44, math.sin(a) * 0.44, s * 0.4), (s, s, s * 0.75), "fieldstone", tone=r.uniform(0.5, 0.9))
    weeds(m, [(r.choice([-1, 1]) * r.uniform(0.3, 0.45), r.uniform(-0.4, 0.4), 0) for _ in range(8)])
    return m


@piece
def wall_post(n):
    render(n, great_post(261))


@piece
def wall_post_banner(n):
    """With a red banner with a golden cross on its outer side."""
    m = great_post(262)
    m.log((-0.25, 0.37, POST - 0.3), (0.25, 0.37, POST - 0.3), 0.022, mat="iron", wobble=0)
    for x in (-0.16, 0.16):
        m.log((x, 0.25, POST - 0.3), (x, 0.37, POST - 0.3), 0.014, mat="iron", wobble=0)
    C.banner(m, 0, 0.37, POST - 0.3, 0.42, 1.5, "red", ragged=0.14)
    for centre, size in (((0, 0.395, 1.42), (0.05, 0.012, 0.52)), ((0, 0.395, 1.5), (0.24, 0.012, 0.05)),
                         ((-0.12, 0.395, 1.5), (0.03, 0.012, 0.13)), ((0.12, 0.395, 1.5), (0.03, 0.012, 0.13)),
                         ((0, 0.395, 1.69), (0.12, 0.012, 0.03)), ((0, 0.395, 1.16), (0.12, 0.012, 0.03))):
        m.box(centre, size, "gold", jitter=0.002, tone=1.7, bevel=0.004)
    render(n, m)


@piece
def palisade_post(n):
    """A small post for where two walls meet on the inside."""
    m = Model(263)
    timber(m, (0, 0, 1.0), (0.32, 0.32, 2.0))
    timber(m, (0, 0, 0.12), (0.4, 0.4, 0.24), 0.85)
    m.box((0, 0, 1.86), (0.35, 0.35, 0.06), "iron", jitter=0.002, tone=0.9)
    timber(m, (0, 0, 2.03), (0.44, 0.44, 0.13), 1.15)
    render(n, m)


C.PIECES["fence_post"] = wall_post


# The gate stands open. The way through runs along x, and the gate reaches 1.6 to both sides of it.
GATE = 1.62


@piece
def gate_arch(n):
    """Two jambs with a double arch over the way, high enough to walk under."""
    m = Model(264)
    r = m.r
    for side in (-1, 1):
        y = side * GATE
        timber(m, (0, y, 1.12), (0.3, 0.24, 2.24))
        timber(m, (0, y, 0.12), (0.38, 0.32, 0.24), 0.85)
        timber(m, (0, y, 2.22), (0.46, 0.34, 0.12), 1.1)
        m.box((0, y, 1.9), (0.325, 0.265, 0.06), "iron", jitter=0.002, tone=0.9)
    for x in (-0.15, 0.15):
        for low, high, reach, thick in ((2.24, 0.42, GATE + 0.06, 0.13), (2.32, 0.74, GATE + 0.16, 0.16)):
            ts = np.linspace(-1, 1, 12)
            pts = [V([x, t * reach, low + high * (1 - t * t)]) for t in ts]
            for a, b in zip(pts[:-1], pts[1:]):
                d = b - a
                timber(m, (a + b) / 2, (0.11, np.linalg.norm(d) + 0.025, thick), r.uniform(0.9, 1.15),
                       turn=(math.degrees(math.atan2(d[2], d[1])), 0, 0))
        for t in (-0.6, -0.3, 0, 0.3, 0.6):
            timber(m, (x, t * GATE, 2.44 + 0.55 * (1 - t * t)), (0.07, 0.08, 0.34 - 0.2 * abs(t)), 0.85)
    for t in (-0.75, -0.38, 0, 0.38, 0.75):
        timber(m, (0, t * (GATE + 0.16), 2.33 + 0.74 * (1 - t * t) + 0.07), (0.44, 0.1, 0.06), 1.05)
    render(n, m)


def gate_leaf(seed, length=1.5):
    """Half of the gate, along x from its hinge, with braces and iron bands on both sides."""
    m = Model(seed)
    r = m.r
    top = 2.0
    boards_up(m, 0.02, length, 0.09, top, 0.0, 0.055)
    for side in (1, -1):
        y = side * 0.05
        for x in (0.07, length - 0.05):
            timber(m, (x, y, top / 2 + 0.05), (0.12, 0.045, top - 0.08), 1.0)
        for z in (0.24, 1.08, top - 0.09):
            timber(m, (length / 2, y * 1.05, z), (length, 0.05, 0.12), r.uniform(0.9, 1.1))
        for z in (0.24, top - 0.09):
            m.box((length * 0.36, side * 0.079, z), (length * 0.7, 0.012, 0.045), "iron", tone=1.0)
            for x in np.linspace(0.1, length * 0.66, 5):
                m.stone((x, side * 0.087, z), 0.016, "iron", rough=0.05)
    m.ring((length - 0.16, 0.10, 1.1), (0, 1, 0.1), 0.06, 0.012, mat="iron")
    return m


def turned(model, degrees):
    m = Model()
    m.join(model, turn=degrees)
    return m


@piece
def gate_leaf_far(n):
    render(n, turned(gate_leaf(266), -7))


@piece
def gate_leaf_near(n):
    render(n, turned(gate_leaf(267), 7))


def rubble_wall(m, x0, x1, z0, z1, y, depth, gaps=()):
    """A wall facing +y of uneven stones in rough rows. gaps are (x0, x1, z0, z1) left open."""
    r = m.r
    m.box(((x0 + x1) / 2, y - 0.07, (z0 + z1) / 2), (x1 - x0 - 0.04, 0.05, z1 - z0), "wetmud", tone=0.9)
    z = z0
    while z < z1 - 0.03:
        h = min(r.uniform(0.13, 0.24), z1 - z)
        if z1 - z - h < 0.08:
            h = z1 - z
        x = x0
        while x < x1 - 0.02:
            w = min(r.uniform(0.14, 0.38), x1 - x)
            if x1 - x - w < 0.08:
                w = x1 - x
            inside = [g for g in gaps if x + w > g[0] and x < g[1] and z + h / 2 > g[2] and z + h / 2 < g[3]]
            if inside:
                if x < inside[0][0] - 0.05:
                    w = inside[0][0] - x
                else:
                    x = inside[0][1]
                    continue
            # a tall place for two flat stones now and then
            rows = [(z, h)] if h < 0.17 or r.random() < 0.7 else [(z, h * 0.5), (z + h * 0.5, h * 0.5)]
            for zz, hh in rows:
                m.box((x + w / 2, y + r.uniform(-0.015, 0.022), zz + hh / 2), (w - 0.022, depth, hh - 0.022), "fieldstone",
                      (0, r.uniform(-2.5, 2.5), 0), jitter=0.008, tone=r.uniform(0.5, 1.1), bevel=min(0.035, hh * 0.28))
            x += w
        z += h


def roof_side(m, x0, x1, low, high, rows, seed):
    """Split shingles from low = (y, z) up to high, each with its own length, tilt and wear."""
    r = np.random.default_rng(seed)
    low, high = V(low, float), V(high, float)
    d = high - low
    length = np.linalg.norm(d)
    d /= length
    nrm = V([-d[1], d[0]]) * (1 if d[0] < 0 else -1)
    nrm *= np.sign(nrm[1])
    for row in range(rows):
        x = x0 - r.uniform(0, 0.12)
        while x < x1:
            w = r.uniform(0.12, 0.27)
            slip = r.uniform(-0.035, 0.03) - (0.09 if r.random() < 0.04 else 0)
            if r.random() < 0.012:
                x += w
                continue
            s0 = row / rows * length + slip - 0.03
            s1 = s0 + length / rows * 1.75
            lift = 0.042 + r.uniform(0, 0.022)
            twist = r.uniform(-0.012, 0.012)
            tone = r.uniform(0.45, 1.15) * (0.85 + 0.3 * row / rows)
            n = 3
            pts, uv = [], []
            o = r.uniform(0, 9)
            chew = r.uniform(-0.03, 0.03, n + 1)          # the lower edge is ragged
            for j in range(n + 1):
                xx = x + 0.005 + (w - 0.010) * j / n
                for s, h in ((s0 + chew[j], lift), (s1, 0.006), (s0 + chew[j], lift - 0.026)):
                    q = low + d * s + nrm * h
                    pts.append([xx + twist * (s - s0) * 8, q[0], q[1]])
                    uv.append([o + xx - x + (0.3 if h < lift - 0.01 and s < s1 else 0), s])
            f = []
            for j in range(n):
                a, b = j * 3, (j + 1) * 3
                f += [[a, b, b + 1, a + 1], [a + 2, b + 2, b, a]]
            f += [[0, 1, 2, 2], [n * 3 + 2, n * 3 + 1, n * 3, n * 3]]
            if low[0] < high[0]:
                f = [q[::-1] for q in f]
            m.add(pts, f, "shingle", uv, tone, False)
            x += w


def lantern(m, x, y, z):
    m.log((x, y - 0.24, z + 0.36), (x, y, z + 0.36), 0.014, mat="iron", ends=None)
    m.log((x, y, z + 0.36), (x, y, z + 0.24), 0.006, mat="iron", ends=None)
    m.lathe((x, y, z), [(0, 0), (0.062, 0), (0.062, 0.02), (0, 0.02)], "iron", 6)
    m.lathe((x, y, z + 0.16), [(0, 0.08), (0.03, 0.05), (0.07, 0.0), (0.06, -0.01), (0, 0)], "iron", 6)
    for a in range(6):
        c, s = math.cos(a * math.pi / 3) * 0.052, math.sin(a * math.pi / 3) * 0.052
        m.log((x + c, y + s, z), (x + c, y + s, z + 0.16), 0.006, mat="iron", ends=None, sides=5)
    m.lathe((x, y, z + 0.02), [(0, 0), (0.03, 0.0), (0.032, 0.07), (0, 0.13)], "flame", 8, tone=1.0)


def cottage(n, turned=False):
    """The cottage in the same place and size as before, built of single stones and split shingles."""
    m = Model(301)
    r = m.r
    W, D, H, R = 1.6, 2.2, 1.55, 2.75
    mid = -D / 2
    door, window = (-0.98, -0.22, 0.0, 1.40), (0.36, 1.10, 0.66, 1.32)
    front, side = Model(302), Model(303)
    rubble_wall(front, -W, W, 0, H, -0.12, 0.24, (door, window))
    m.join(front)
    rubble_wall(side, -D, -0.02, 0, H, -0.12, 0.24)
    m.join(side.swapped(), at=(W, 0, 0))
    m.box((0, mid - 0.14, H / 2), (2 * W - 0.14, D - 0.24, H), "dark")
    m.box((-W + 0.1, mid, H / 2), (0.2, D, H), "fieldstone")
    m.box((0, -D + 0.1, H / 2), (2 * W, 0.2, H), "fieldstone")
    for k in range(7):                                   # larger corner stones
        for x, y, s in ((W - 0.09, -0.11, k % 2), (-W + 0.09, -0.11, (k + 1) % 2)):
            m.box((x - (0.05 if s else 0) * np.sign(x), y, k * 0.22 + 0.11), (0.38 if s else 0.25, 0.27 if s else 0.29, 0.20), "fieldstone",
                  (0, r.uniform(-2, 2), 0), jitter=0.010, tone=r.uniform(0.65, 1.0), bevel=0.035)
    # the door: upright boards, iron bands and a frame of beams
    x = door[0] + 0.06
    while x < door[1] - 0.07:
        w = min(r.uniform(0.10, 0.16), door[1] - 0.06 - x)
        m.box((x + w / 2, -0.10 + r.uniform(-0.006, 0.006), 0.70), (w - 0.010, 0.05, 1.30), "plank", jitter=0.006, tone=r.uniform(0.6, 0.95))
        x += w
    for z in (0.34, 1.04):
        m.box((-0.63, -0.066, z), (0.56, 0.02, 0.055), "iron", jitter=0.002)
        for xx in np.linspace(-0.86, -0.40, 5):
            m.stone((xx, -0.05, z), 0.016, "iron", rough=0.02)
    m.ring((-0.36, -0.045, 0.68), (0, 1, 0), 0.042, 0.009, "iron")
    for x in (-1.0, -0.20):
        board(m, (x, -0.02, 0.0), (x + 0.0001, -0.02, 1.38), 0.13, 0.22, "wood", 0.9)
    for x in (-1.0, -0.20):
        m.box((x, -0.02, 0.69), (0.12, 0.2, 1.38), "wood", jitter=0.008, tone=0.95)
    m.box((-0.6, 0.0, 1.45), (1.08, 0.26, 0.15), "wood", (0, 1.0, 0), jitter=0.012, tone=1.0, bevel=0.02)
    m.box((-0.62, 0.11, 0.045), (0.98, 0.42, 0.10), "fieldstone", jitter=0.014, tone=0.95, bevel=0.035)
    # the lit window, with small panes in lead
    x0, x1, z0, z1 = window
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    m.box((cx, -0.15, cz), (x1 - x0, 0.03, z1 - z0), "dark")
    nx, nz = 4, 4
    for i in range(nx):
        for j in range(nz):
            m.box((x0 + (i + 0.5) * (x1 - x0) / nx, -0.125, z0 + (j + 0.5) * (z1 - z0) / nz),
                  ((x1 - x0) / nx - 0.012, 0.02, (z1 - z0) / nz - 0.012), "glass", jitter=0.004,
                  tone=r.uniform(0.45, 1.05) * (0.8 + 0.25 * j / nz))
    for i in range(1, nx):
        x = x0 + i * (x1 - x0) / nx
        m.log((x, -0.108, z0), (x, -0.108, z1), 0.02 if i == 2 else 0.009, mat="wood" if i == 2 else "iron", ends=None, wobble=0.03)
    for j in range(1, nz):
        z = z0 + j * (z1 - z0) / nz
        m.log((x0, -0.106, z), (x1, -0.106, z), 0.009, mat="iron", ends=None, wobble=0.03)
    for x in (x0 - 0.02, x1 + 0.02):
        m.box((x, -0.05, cz), (0.075, 0.15, z1 - z0 + 0.10), "wood", jitter=0.008, tone=0.9)
    m.box((cx, -0.03, z1 + 0.05), (x1 - x0 + 0.24, 0.20, 0.10), "wood", (0, -0.8, 0), jitter=0.01, tone=0.95)
    m.box((cx, 0.0, z0 - 0.05), (x1 - x0 + 0.22, 0.24, 0.08), "fieldstone", jitter=0.012, tone=1.0, bevel=0.03)
    lantern(m, 0.06, 0.13, 1.0)
    # beams under the roof
    for a, b in (((-W - 0.1, -0.02, H + 0.03), (W + 0.1, -0.02, H + 0.03)), ((W + 0.01, -D - 0.1, H + 0.03), (W + 0.01, 0.08, H + 0.03))):
        m.box((V(a) + V(b)) / 2, np.maximum(np.abs(V(b) - V(a)), 0.14), "wood", jitter=0.012, tone=0.95, bevel=0.02)
    # the gable: upright boards behind a beam frame
    y = -D + 0.03
    while y < -0.04:
        w = r.uniform(0.09, 0.16)
        top = H + (R - H) * (1 - abs(y + w / 2 - mid) / (D / 2)) - 0.03
        if top > H + 0.12:
            m.box((W - 0.03 + r.uniform(-0.006, 0.006), y + w / 2, (H + top) / 2), (0.05, w - 0.012, top - H), "plank", jitter=0.006, tone=r.uniform(0.55, 1.0))
        y += w
    m.box((W + 0.03, mid, (H + R) / 2 - 0.05), (0.09, 0.12, R - H - 0.1), "wood", jitter=0.01, tone=1.0)
    m.box((W + 0.03, mid, H + 0.56), (0.08, D * 0.50, 0.09), "wood", jitter=0.01, tone=1.0)
    m.box((W + 0.01, mid - 0.34, H + 0.32), (0.05, 0.2, 0.22), "dark")
    for dz in (-0.13, 0.13):
        m.box((W + 0.03, mid - 0.34, H + 0.32 + dz), (0.07, 0.28, 0.045), "wood", jitter=0.006)
    # the roof
    for s in (1, -1):
        edge = mid + s * (D / 2 + 0.28)
        for k, x in enumerate(np.linspace(-W + 0.1, W - 0.1, 7)):         # rafter ends
            m.box((x, edge - s * 0.12, H - 0.13), (0.07, 0.34, 0.07), "wood", (-s * 41, 0, 0), jitter=0.006, tone=0.8)
        m.add([(-W - 0.17, edge, H - 0.17), (W + 0.17, edge, H - 0.17), (W + 0.17, mid, R), (-W - 0.17, mid, R)],
              [[0, 1, 2, 3]], "char", None, 0.7, False)
        roof_side(m, -W - 0.24, W + 0.20, (edge, H - 0.16), (mid, R + 0.05), 9, 310 + s)
        for x in (-W - 0.2, W + 0.2):                     # barge boards
            m.log((x, edge - s * -0.03, H - 0.20), (x, mid - s * 0.06, R + 0.09), 0.05, mat="wood", wobble=0.1, tone=1.05)
    for a, b in ((-W - 0.3, -0.2), (-0.28, W + 0.3)):     # ridge capped with two beams
        m.log((a, mid, R + 0.10), (b, mid, R + 0.10 + r.uniform(-0.02, 0.02)), 0.07, mat="wood", wobble=0.14, tone=1.05)
    # chimney of rough stones
    for k in range(8):
        z = 2.0 + k * 0.175
        turn = k % 2
        for dx, dy, sx, sy in (((0, 0.19, 0.54, 0.16), (0, -0.19, 0.54, 0.16), (0.19, 0, 0.16, 0.24), (-0.19, 0, 0.16, 0.24)) if turn else
                               ((0.19, 0, 0.16, 0.54), (-0.19, 0, 0.16, 0.54), (0, 0.19, 0.24, 0.16), (0, -0.19, 0.24, 0.16))):
            m.box((-0.85 + dx + r.uniform(-0.015, 0.015), mid - 0.3 + dy + r.uniform(-0.015, 0.015), z), (sx, sy, 0.16), "fieldstone",
                  (0, 0, r.uniform(-3, 3)), jitter=0.010, tone=r.uniform(0.5, 1.0), bevel=0.035)
    for dx, dy in ((0.2, 0.2), (-0.2, 0.18), (0.18, -0.2), (-0.19, -0.19), (0.0, 0.24)):
        m.box((-0.85 + dx, mid - 0.3 + dy, 3.42), (0.24, 0.2, 0.09), "fieldstone", (0, 0, r.uniform(-9, 9)), jitter=0.012, tone=r.uniform(0.6, 0.95), bevel=0.03)
    m.box((-0.85, mid - 0.3, 3.33), (0.26, 0.26, 0.02), "dark")
    for x in (-1.5, -1.3, -1.12, 1.3, 1.52):
        s = r.uniform(0.05, 0.1)
        m.stone((x, 0.10, 0.03), (s, s, s * 0.7), "fieldstone")
    weeds(m, [(x, 0.06 + r.uniform(0, 0.06), 0) for x in (-1.58, -1.42, -1.2, -1.05, 0.05, 0.25, 0.5, 0.72, 1.0, 1.25, 1.45, 1.6)]
          + [(W + 0.08 + r.uniform(0, 0.06), y, 0) for y in np.linspace(-0.1, -2.1, 12)], 0.16)
    render(n, m.swapped() if turned else m)


C.PIECES["cottage"] = cottage
C.PIECES["cottage_side"] = lambda n: cottage(n, turned=True)


@piece
def small_tent(n):
    """Worn cloth over a ridge pole, pulled out by ropes, with a ragged hem and seams."""
    m = Model(323)
    r = m.r
    L, W, H = 2.0, 0.85, 1.0
    shape = np.random.default_rng(5)
    rag = shape.normal(0, 1, 200)

    def cloth(s):
        def slope(u, v):
            x = (u - 0.5) * L
            pull = np.abs(np.cos(u * np.pi * 2)) ** 3       # tight at the pegs, slack between them
            z = (H - 0.10 * np.sin(u * np.pi)) * (1 - v) - 0.10 * np.sin(v * np.pi) * (1.1 - 0.5 * pull)
            # folds run from the ridge ends down to the pegs
            fold = 0.030 * np.sin(u * 26 + 7 * v * (u - 0.5) + s) * v ** 1.5 * (1.2 - pull)
            fold = fold + 0.022 * (1 - np.abs(np.sin((u - 0.5) * 9 + v * 4.5 * np.sign(u - 0.5) + s))) ** 4 * np.sin(v * np.pi)
            k = C.ripple(u * 1.4, v, 30 + s, 0.012) + fold
            hem = np.interp(u, np.linspace(0, 1, 60), rag[:60] if s > 0 else rag[60:120]) * 0.018 * v ** 8
            return np.stack([x + 0.07 * (v - 0.5) * np.sign(u - 0.5) * np.abs(2 * u - 1), s * (0.01 + W * v + hem) + s * k,
                             np.maximum(z + k * 0.8 + 0.05 * v ** 6 * (1 - pull), 0.012)], -1)
        return slope
    for s in (1, -1):
        slope = cloth(s)
        m.sheet(slope, 220, 110, "cover", C.dirty(31 + s, 0.55), (2, 1.3))
        for u in (0.345, 0.68):                          # seams
            pts = [slope(np.array(u), np.array(v)) + [0, s * 0.006, 0.006] for v in np.linspace(0.01, 0.98, 26)]
            m.path(pts, [0.0075] * 26, "sack", 5, 0.75)
        if s > 0:
            u0, v0, du, dv = 0.44, 0.42, 0.13, 0.26        # a patch with stitches
            m.sheet(lambda u, v: slope(u0 + u * du, v0 + v * dv) + V([0, 0.010, 0.010]), 14, 14, "sack", 0.85, (0.26, 0.34))
            for t in np.linspace(0.04, 0.96, 9):
                for u, v, a, b in ((t, 0, 0, 0.05), (t, 1, 0, 0.05), (0, t, 0.05, 0), (1, t, 0.05, 0)):
                    p = slope(np.array(u0 + (u - a) * du), np.array(v0 + (v - b) * dv)) + [0, 0.016, 0.016]
                    q = slope(np.array(u0 + (u + a) * du), np.array(v0 + (v + b) * dv)) + [0, 0.016, 0.016]
                    m.log(p, q, 0.005, mat="rope", sides=4, ends=None, tone=1.1)
        for u in (0.02, 0.5, 0.98):                      # ropes from the hem to pegs
            p = slope(np.array(u), np.array(0.97))
            q = V([p[0] * 1.03, s * (W + 0.15), 0.02])
            m.log(p, q, 0.009, mat="rope", ends=None, sides=5)
            m.log(q - [0, 0, 0.03], q + [0, s * 0.03, 0.11], 0.018, 0.02, "wood", sides=6)
    for s in (1, -1):                                    # the front, tied open
        def flap(u, v, s=s):
            half = 0.02 + W * v
            y = s * (half * (0.50 + 0.50 * u))
            return np.stack([L / 2 + 0.15 * (1 - u) * v + 0.035 * np.sin(u * 17 + v * 3) * v, y, H * (1 - v) + 0.01], -1)
        m.sheet(flap, 50, 60, "cover", C.dirty(35 + s, 0.55), (0.6, 1))
    m.add([(L / 2 - 0.55, -0.55, 0), (L / 2 - 0.55, 0.55, 0), (L / 2 - 0.55, 0, 0.93)], [[0, 1, 2, 2]], "dark")
    for x in (L / 2 + 0.01, -L / 2 - 0.01):
        s = 1 if x > 0 else -1
        m.log((x, 0, 0), (x + 0.02 * s, 0.01, H + 0.17), 0.032, 0.026, mat="wood", wobble=0.2)
        for k in range(4):
            m.ring((x + 0.015 * s, 0.01, H - 0.03 + k * 0.02), (0, 0.1, 1), 0.035, 0.010, n=12)
        m.log((x, 0, H), (x + s * 0.6, 0, 0.03), 0.010, mat="rope", ends=None, sides=6)
        m.log((x + s * 0.57, 0, -0.03), (x + s * 0.66, 0, 0.13), 0.02, mat="wood")
    m.log((-L / 2 - 0.08, 0, H - 0.02), (L / 2 + 0.08, 0, H - 0.02), 0.026, mat="wood")
    m.box((L / 2 - 0.12, 0.06, 0.04), (0.9, 0.46, 0.06), "sack", tone=0.8, bevel=0.02)   # the bed
    m.box((L / 2 - 0.14, 0.04, 0.075), (0.8, 0.40, 0.03), "blue", (0, 0, 4), jitter=0.012, tone=0.75, bevel=0.012)
    weeds(m, [(r.uniform(-1, 1), W + r.uniform(0.03, 0.16), 0) for _ in range(16)], 0.13)
    render(n, m)


@piece
def torch(n):
    """A peeled pole on three legs, with an iron basket holding the fuel."""
    m = Model(336)
    r = m.r
    for a in (0.6, 2.7, 4.8):
        m.log((math.cos(a) * 0.24, math.sin(a) * 0.24, 0), (-math.cos(a) * 0.04, -math.sin(a) * 0.04, 0.66), 0.028, 0.021, "greywood", wobble=0.2)
    for k in range(6):
        m.ring((0, 0, 0.47 + k * 0.022), (r.uniform(-0.15, 0.15), r.uniform(-0.15, 0.15), 1), 0.052, 0.0115, n=14, tone=r.uniform(0.7, 1.1))
    m.log((0, 0, 0.3), (0, 0, 1.24), 0.036, 0.030, "greywood", wobble=0.22)
    for z in (1.10, 1.20):
        m.ring((0, 0, z), (0, 0, 1), 0.036, 0.010, "iron", n=14)
    for k in range(7):
        a = k / 7 * 2 * math.pi
        c, s = math.cos(a), math.sin(a)
        m.path([(c * 0.03, s * 0.03, 1.19), (c * 0.075, s * 0.075, 1.25), (c * 0.095, s * 0.095, 1.34), (c * 0.105, s * 0.105, 1.43)], [0.008] * 4, "iron", 5)
    for z, q in ((1.265, 0.082), (1.35, 0.098)):
        m.ring((0, 0, z), (0, 0, 1), q, 0.008, "iron", n=20)
    for _ in range(16):
        a, d = r.uniform(0, 6.3), r.uniform(0, 0.055)
        m.stone((math.cos(a) * d, math.sin(a) * d, 1.26 + r.uniform(0, 0.10)), r.uniform(0.022, 0.035), "ember" if r.random() < 0.6 else "char")
    for _ in range(5):
        a = r.uniform(0, 6.3)
        s = r.uniform(0.03, 0.07)
        m.stone((math.cos(a) * 0.25, math.sin(a) * 0.25, 0.02), (s, s, s * 0.7))
    weeds(m, [(r.normal(0, 0.16), r.normal(0, 0.16), 0) for _ in range(4)], 0.11)
    render(n, m)


@piece
def smithy_roof_top(n):
    """The whole roof of Nicklas's workshop, with split shingles. It is drawn over everything inside, and fades when the character walks in.
    The spot is (17.9, 7.1) of the camp: the walls run from x -3.75 to 3.75 and from y -2.6 to 2.5 around it."""
    m = Model(121)
    x0, x1, back, front, ridge = -3.95, 3.95, -2.75, 2.72, -0.1
    low_back, low_front, top = 2.5, 2.3, 3.75
    for edge, low in ((back, low_back), (front, low_front)):
        s = 1 if edge > ridge else -1
        roof_side(m, x0, x1, (edge, low), (ridge, top + 0.02), 14, 420 + s)
        m.add([(x0 + 0.05, edge, low - 0.05), (x1 - 0.05, edge, low - 0.05), (x1 - 0.05, ridge, top - 0.05),
               (x0 + 0.05, ridge, top - 0.05)], [[0, 1, 2, 3]], "char", None, 0.9, False)
        for x in (x0, x1):
            m.log((x, edge, low), (x, ridge, top + 0.08), 0.07, mat="wood")
        m.log((x0, edge - s * 0.12, low - 0.04), (x1, edge - s * 0.12, low - 0.04), 0.075, mat="wood")
    m.log((x0 - 0.1, ridge, top + 0.1), (x1 + 0.1, ridge, top + 0.1), 0.095, mat="wood")
    for x in (x0 + 0.25, x1 - 0.25):                     # the gable ends, boarded, with a tie beam
        for k in range(10):
            z = 2.38 + k * 0.13
            t = (z + 0.07 - 2.38) / (top - 2.38)
            a, b = back + (ridge - back) * t + 0.1, front + (ridge - front) * t - 0.1
            if b - a > 0.15:
                m.box((x, (a + b) / 2, z), (0.07, b - a, 0.12), "plank", jitter=0.008, tone=m.r.uniform(0.6, 1.1))
        m.log((x, back + 0.15, 2.32), (x, front - 0.2, 2.3), 0.07, mat="wood")
        m.log((x + 0.04, ridge, 2.32), (x + 0.04, ridge, top), 0.055, mat="wood")
    cx, cy = -2.2, -1.5                                  # the forge's chimney comes out through the roof
    for k in range(8):
        z = 2.75 + k * 0.19
        for dx, dy, sx, sy in ((0, 0.24, 0.66, 0.18), (0, -0.24, 0.66, 0.18), (0.24, 0, 0.18, 0.3), (-0.24, 0, 0.18, 0.3)):
            m.box((cx + dx, cy + dy, z), (sx, sy, 0.18), "hearth", jitter=0.014, tone=m.r.uniform(0.55, 0.95), bevel=0.03)
    m.box((cx, cy, 4.27), (0.82, 0.82, 0.08), "hearth", tone=0.7, bevel=0.025)
    m.box((cx, cy, 4.3), (0.4, 0.4, 0.04), "dark")
    render(n, m, shadow=False)


@piece
def store_shed(n):
    """An open store under a shingled lean-to: crates, sacks and barrels, piled up."""
    m = Model(143)
    for x in (-1.25, 0.0, 1.25):
        m.log((x, -0.65, 0), (x, -0.65, 1.55), 0.06, mat="wood")
        m.log((x, 0.6, 0), (x, 0.6, 1.25), 0.055, mat="wood")
        m.log((x, -0.75, 1.58), (x, 0.75, 1.24), 0.04, mat="wood")
    m.planks((-1.3, -0.7, 0.05), (0, 0, 1.2), (2.6, 0, 0), 14)
    for x, y, z, s, turn in ((-0.95, -0.3, 0, 0.55, 5), (-0.98, -0.32, 0.55, 0.42, -12), (-0.35, -0.38, 0, 0.48, -6),
                             (0.95, -0.35, 0, 0.5, 9)):
        C.crate(m, x, y, s, z, turn)
    C.barrel(m, 0.3, -0.35, 1.15)
    C.barrel(m, 0.68, 0.1, 1.0)
    for x, y, z in ((-0.55, 0.18, 0), (-0.25, 0.28, 0), (-0.4, 0.2, 0.22), (1.05, 0.22, 0)):
        m.drape((x, y, z), (0.2, 0.17, 0.15))
    roof_side(m, -1.45, 1.42, (0.84, 1.28), (-0.86, 1.67), 8, 443)
    render(n, m)


# ---------------------------------------------------------------- ground

PATCH = C.PATCH


def ground_model(kind):
    m = Model({"grass": 370, "dirt": 371, "mud": 372, "cobble": 373}[kind])
    r = m.r
    n = 768
    big, small, tiny, lumps = C.noise2(n, 9, 1), C.noise2(n, 50, 2), C.noise2(n, 170, 3), C.noise2(n, 24, 4)
    height = {"grass": big * 0.02 + small * 0.012, "dirt": big * 0.018 + lumps * 0.010 + small * 0.010 + tiny * 0.007,
              "mud": big * 0.024 + lumps * 0.014 + small * 0.012 + tiny * 0.004,
              "cobble": big * 0.014 + small * 0.009 + tiny * 0.004}[kind]
    shade = {"grass": 0.85 + 0.12 * big, "dirt": 0.95 + 0.11 * big + 0.07 * lumps, "mud": 0.9 + 0.13 * big + 0.06 * lumps,
             "cobble": 0.8 + 0.1 * big}[kind]
    a = np.arange(n + 1) % n
    zz, tt = height[a][:, a], np.clip(shade, 0.45, 1.4)[a][:, a]
    m.sheet(lambda u, v: np.stack([u * PATCH, v * PATCH, zz], -1), n + 1, n + 1,
            {"grass": "soil", "dirt": "dirt", "mud": "wetmud", "cobble": "wetmud"}[kind], lambda u, v: tt)

    def where(count):
        p = r.uniform(0, PATCH, (count, 2))
        i = (p / PATCH * n).astype(int) % n
        return np.concatenate([p, height[i[:, 0], i[:, 1]][:, None] - 0.004], 1), big[i[:, 0], i[:, 1]], lumps[i[:, 0], i[:, 1]]

    def pebbles(count, size, more):
        for q in where(count)[0]:
            s = size + more * r.random() ** 5
            m.stone(q, (s, s * r.uniform(0.6, 1), s * 0.55), "fieldstone", tone=r.uniform(0.28, 0.62))

    def grass(count, thick, patchy):
        p, b, l = where(count)
        keep = b * 0.7 + l * 0.6 + r.normal(0, 0.3, len(b)) > patchy
        p, b = p[keep], b[keep]
        m.blades(p, thick, 0.0095, "grass", 1.0, r.uniform(0.4, 1.35, len(p)) * (0.95 + 0.12 * b))
    if kind == "grass":
        grass(260000, 0.075, -0.7)
        grass(60000, 0.12, 0.4)
        m.blades(where(14000)[0], 0.10, 0.008, "straw", 1.6, r.uniform(0.25, 0.7, 14000))
        p, b, l = where(9000)
        m.leaves(p[b > 0.5] + [0, 0, 0.045], 0.034)
        p, b, l = where(900)
        m.leaves(p[l > 0.9] + [0, 0, 0.09], 0.014, "bone", 2.0)      # tiny pale flowers
        pebbles(420, 0.016, 0.07)
    elif kind in ("dirt", "mud"):
        pebbles(2200 if kind == "dirt" else 1700, 0.009, 0.07)
        m.blades(where(9000)[0], 0.035, 0.009, "straw", 3.0, r.uniform(0.25, 0.8, 9000))
        grass(50000, 0.06, 1.0 if kind == "dirt" else 1.35)
        for q in where(150)[0]:
            a_ = r.uniform(0, 6.3)
            l = r.uniform(0.05, 0.16)
            m.log(q, q + [math.cos(a_) * l, math.sin(a_) * l, 0.01], 0.007, 0.004, "bark", sides=5, ends=None)
    else:
        step = PATCH / 24
        for i in range(24):
            for j in range(24):
                p = V([(i + 0.5 * (j % 2) + r.uniform(-0.17, 0.17)) * step, (j + r.uniform(-0.17, 0.17)) * step]) % PATCH
                q = (p / PATCH * n).astype(int) % n
                if big[q[0], q[1]] < -0.75 or r.random() < 0.13:
                    continue
                s = step * r.uniform(0.28, 0.50)
                m.stone((p[0], p[1], height[q[0], q[1]] - 0.012), (s, s * r.uniform(0.7, 1.0), 0.045), "fieldstone",
                        rough=0.10, tone=r.uniform(0.42, 0.85))
        pebbles(2600, 0.009, 0.06)
        grass(40000, 0.06, 1.1)
    if kind in ("mud", "cobble"):
        z = -0.026 if kind == "mud" else -0.021
        m.add([(0, 0, z), (PATCH, 0, z), (PATCH, PATCH, z), (0, PATCH, z)], [[0, 1, 2, 3]], "water", None, 1.5, False)
    return m


def ground(n):
    import bpy
    s = scene()
    s.cycles.samples = min(SAMPLES, 32)
    for o in C.to_blender(ground_model(n[7:])):
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                if dx or dy:
                    c = bpy.data.objects.new("copy", o.data)
                    c.location = (dx * PATCH, -dy * PATCH, 0)
                    s.collection.objects.link(c)
    w, h = PATCH * 128, PATCH * 64
    a = shoot((-w // 2, 0, w // 2, h))
    a[..., 3] = 1
    os.makedirs(C.OUT, exist_ok=True)
    Image.fromarray(finish(a)[..., :3]).save(os.path.join(C.OUT, n + ".png"), optimize=True)
    print("made", n, flush=True)


for _k in ("grass", "dirt", "mud", "cobble"):
    C.PIECES["ground_" + _k] = ground


import make_travel_art                                   # its models are rendered through make_camp_art, so they get this look too
for _k in ("waypoint", "waypoint_bowl"):
    C.PIECES[_k] = make_travel_art.PIECES[_k]


NEW = ("wall_post", "wall_post_banner", "gate_arch", "gate_leaf_far", "gate_leaf_near")      # things that the old look never had


def for_old_look(name):
    """Every object needs a picture in assets/camp too, so these get a smaller copy there."""
    from PIL import Image
    here, there = C.OUT, os.path.dirname(C.OUT.rstrip("/"))
    spots = json.load(open(os.path.join(here, "origins.json")))
    for n in (name, name + "_shadow"):
        image = Image.open(os.path.join(here, n + ".png"))
        if not n.endswith("_shadow"):
            image = image.resize((image.width // DETAIL, image.height // DETAIL), Image.LANCZOS)
        C.OUT = there
        plain_save(n, np.asarray(image), -spots[n][0], -spots[n][1])
        C.OUT = here


if __name__ == "__main__":
    for name in sys.argv[1:]:
        C.PIECES[name](name)
        if name in NEW:
            for_old_look(name)
