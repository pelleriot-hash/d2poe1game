"""Renders the inventory pictures of the armour, from the models in the folder armour.

Needs Python with bpy (Blender), numpy, scipy, scikit-image and Pillow.
Run: python make_armour_art.py [large] [draft] [id ...]
Without names it makes every piece, using all processor cores. The images go to assets/armour.
large makes a picture twice as big to look at, named <id>_large.png.
draft is quicker and a little less fine.
"""
import json, math, os, sys, tempfile
from multiprocessing import get_context
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("ARMOUR_OUT") or os.path.join(HERE, "..", "assets", "armour")
CELL = 96                                 # pixels per space in the bag
LARGER, SAMPLES = (1, 10) if "draft" in sys.argv else (2, 24)
# From where each slot is seen: degrees to the side and above. Light comes from the upper left.
VIEWS = {"helmet": (-24, 10), "shoulders": (0, 16), "chest": (0, 8), "gloves": (0, 4), "belt": (0, 24), "boots": (-30, 16)}


def surface(name):
    """The materials up close: worn metal with scratches, shine on the edges and dirt in the corners, creased leather, woven cloth."""
    import bpy
    from character_parts import MATERIALS, linear
    key = "armour_" + name
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    dark, mid, light, grain, bump, rough, metal = MATERIALS[name]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    shader = n["Principled BSDF"]
    def node(kind, **values):
        x = n.new("ShaderNode" + kind)
        for k, v in values.items():
            setattr(x, k, v)
        return x
    def attribute(name_):
        return node("Attribute", attribute_name=name_)
    rest, paint, tone = attribute("rest"), attribute("paint"), attribute("tone")
    def noise(scale, detail=4, stretch=None, rough_=.6):
        t = node("TexNoise")
        t.inputs["Scale"].default_value, t.inputs["Detail"].default_value, t.inputs["Roughness"].default_value = scale, detail, rough_
        where = rest.outputs["Vector"]
        if stretch:
            size = node("Mapping")
            size.inputs["Scale"].default_value, size.inputs["Rotation"].default_value = stretch[0], stretch[1]
            link(where, size.inputs["Vector"])
            where = size.outputs["Vector"]
        link(where, t.inputs["Vector"])
        return t.outputs[0]
    def fit(x, a, b, c, d):
        r = node("MapRange")
        for i, v in enumerate((a, b, c, d)):
            r.inputs[i + 1].default_value = v
        link(x, r.inputs[0])
        return r.outputs[0]
    def math_(what, x, y):
        q = node("Math", operation=what)
        for i, v in enumerate((x, y)):
            if isinstance(v, (int, float)):
                q.inputs[i].default_value = v
            else:
                link(v, q.inputs[i])
        return q.outputs[0]
    def mix(f, x, y, how="MIX"):
        q = node("Mix", data_type="RGBA", blend_type=how)
        for i, v in ((0, f), (6, x), (7, y)):
            if isinstance(v, (int, float)):
                q.inputs[i].default_value = v
            elif isinstance(v, (tuple, np.ndarray)):
                q.inputs[i].default_value = (*v, 1)
            else:
                link(v, q.inputs[i])
        return q.outputs[2]
    shiny = metal > 0
    if name == "gold":
        mid, light = "#76592a", "#b08d4c"
    base = mix(paint.outputs["Alpha"], tuple(linear(mid)), paint.outputs["Color"])
    spots = noise(16, 6)
    fine = noise(grain * (2.2 if shiny else 1.6), 5)
    base = mix(1.0, base, mix(fit(fine, .35, .65, 0, 1), (.80,) * 3 if shiny else (.55,) * 3, (1.12,) * 3 if shiny else (1.40,) * 3), "MULTIPLY")
    base = mix(1.0, base, mix(fit(spots, .35, .65, 0, 1), (.72, .70, .68), (1.12, 1.12, 1.12)), "MULTIPLY")
    close = node("AmbientOcclusion", samples=4)
    close.inputs["Distance"].default_value = .022
    open_ = close.outputs["AO"]
    edge = fit(node("NewGeometry").outputs["Pointiness"], .505, .56, 0, 1)
    hollow = fit(tone.outputs["Fac"], .45, 1.0, 1, 0)
    if shiny:
        # Old dirt and a little rust stay where nothing rubs.
        dirt = math_("MAXIMUM", math_("MULTIPLY", fit(open_, .35, .92, 1, 0), .85), math_("MULTIPLY", hollow, .92))
        rust = math_("MULTIPLY", fit(noise(38, 6), .54, .66, 0, 1), fit(spots, .46, .60, 0, .55))
        base = mix(rust, base, tuple(linear("#4a2c1c")))
        base = mix(dirt, base, tuple(linear("#15110e")))
        worn = math_("MINIMUM", math_("MULTIPLY", edge, fit(fine, .3, .6, .5, 1)), 1)
        base = mix(math_("MULTIPLY", worn, .7), base, tuple(np.minimum(linear(light) * 1.5, 1)))
        lines = math_("MAXIMUM", fit(noise(60, 2, ((1, 9, .5), (.5, .3, .9))), .64, .70, 0, 1), fit(noise(48, 2, ((8, 1, .6), (.2, .8, -.5))), .65, .71, 0, 1))
        r = math_("ADD", math_("ADD", fit(fine, .3, .7, rough - .14, rough + .06), math_("MULTIPLY", lines, .16)), math_("MULTIPLY", math_("MAXIMUM", dirt, rust), .35))
        link(r, shader.inputs["Roughness"])
        link(math_("MULTIPLY", math_("SUBTRACT", 1, math_("MAXIMUM", math_("MULTIPLY", dirt, .8), rust)), min(1, metal + .2)), shader.inputs["Metallic"])
        height = math_("SUBTRACT", math_("MULTIPLY", noise(55, 3), .8), math_("MULTIPLY", lines, .35))
        strength, deep = .30, .0022
    else:
        base = mix(math_("MULTIPLY", fit(open_, .30, .95, 1, 0), .80), base, tuple(linear("#0b0806")))
        leather = "leather" in name
        worn = node("VectorMath", operation="MULTIPLY_ADD")    # rubbed edges are a paler shade of the same colour
        link(base, worn.inputs[0])
        worn.inputs[1].default_value, worn.inputs[2].default_value = (2.1,) * 3, (.018, .016, .014)
        base = mix(math_("MULTIPLY", edge, .55 if leather else .25), base, worn.outputs[0])
        if leather:
            cells = node("TexVoronoi", feature="DISTANCE_TO_EDGE")
            cells.inputs["Scale"].default_value = 260
            link(rest.outputs["Vector"], cells.inputs["Vector"])
            height = math_("ADD", math_("MULTIPLY", fit(cells.outputs[0], 0, .25, 0, 1), .22), math_("MULTIPLY", noise(30, 5), 1.2))
            r = fit(spots, .3, .7, .36, .62)
            link(r, shader.inputs["Roughness"])
            strength, deep = .45, .003
        else:
            shader.inputs["Roughness"].default_value = rough
            height = math_("ADD", noise(grain * 2.5, 3), math_("MULTIPLY", noise(260, 1, ((1, 1, .15), (0, 0, 0))), .8))
            strength, deep = bump, .003
        shader.inputs["Specular IOR Level"].default_value = .35 if leather else .15
    shade = node("VectorMath", operation="SCALE")
    link(base, shade.inputs[0])
    link(fit(tone.outputs["Fac"], 0, 1.6, .02 if not shiny else .25, 1.6 if not shiny else 1.35), shade.inputs["Scale"])
    link(shade.outputs[0], shader.inputs["Base Color"])
    b = node("Bump")
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = strength, deep
    link(height, b.inputs["Height"])
    link(b.outputs[0], shader.inputs["Normal"])
    return m


def studio(s, focus):
    """Light for one small thing: a big soft lamp at the upper left, a cold one behind at the right, and a room to mirror."""
    import bpy
    from mathutils import Vector
    for o in [o for o in s.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o)
    def lamp(way, energy, size, colour, far=2.2):
        d = bpy.data.lights.new("lamp", "AREA")
        d.energy, d.size, d.color = energy, size, colour
        o = bpy.data.objects.new("lamp", d)
        s.collection.objects.link(o)
        o.location = Vector(focus) + Vector(way).normalized() * far
        o.rotation_euler = Vector(way).to_track_quat("Z", "Y").to_euler()
    lamp((-.75, -.85, .95), 74, 1.0, (1, .94, .86))
    lamp((1, -.25, .35), 30, .8, (.62, .74, 1))
    lamp((.2, -1, -.35), 7, 1.6, (.8, .85, 1))
    n, link = s.world.node_tree.nodes, s.world.node_tree.links.new
    back = n["Background"]
    where, split, ramp_ = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeValToRGB")
    link(where.outputs["Generated"], split.inputs[0])
    size = n.new("ShaderNodeMapRange")
    size.inputs[1].default_value = -1
    link(split.outputs[2], size.inputs[0])
    link(size.outputs[0], ramp_.inputs[0])
    e = ramp_.color_ramp.elements
    e[0].position, e[0].color = .30, (.006, .006, .006, 1)
    e[1].position, e[1].color = .95, (.42, .48, .58, 1)
    e.new(.52).color = (.03, .03, .033, 1)
    e.new(.62).color = (.34, .35, .37, 1)
    link(ramp_.outputs[0], back.inputs[0])
    back.inputs[1].default_value = .9


def slots():
    """The slot and size in the bag of every piece."""
    types = json.load(open(os.path.join(HERE, "..", "data", "armour.json")))["types"]
    return {id: (t["type"], t["size"]) for t in types.values() for id in t["pieces"]}


def laid_out(p, slot):
    """Puts a pair closer together: gloves with the fingers up and their backs to the viewer."""
    left = p[:, 0] > 0
    k = np.where(left, 1.0, -1.0)
    if slot == "gloves":
        c = np.array([.237, -.008, .56])
        x, y, z = p[:, 0] * k - c[0], p[:, 1] - c[1], p[:, 2] - c[2]
        lean = .30 * z                               # the forearm hangs at a slant, so set it upright
        x = x + lean
        a = math.radians(72)                         # from the outside of the hand to its back
        x, y = x * math.cos(a) + y * math.sin(a), -(x * math.sin(a) - y * math.cos(a))
        return np.stack([k * (.062 - x), y, -z], 1)
    if slot == "boots":
        return np.stack([p[:, 0] * 1.0 + k * .006, p[:, 1], p[:, 2]], 1)
    if slot == "shoulders":
        return p
    return p


def picture(id, zoom=1, threads=1):
    """Makes one picture. zoom above 1 makes a large one to look at, without the hard edges of the game."""
    import bpy
    from mathutils import Vector
    from armour import PIECES
    from character_parts import Builder, to_blender
    from make_camp_art import grim, scene
    slot, size = slots()[id]
    s = scene()
    s.render.threads_mode, s.render.threads = "FIXED", threads
    s.cycles.samples = SAMPLES
    b = Builder(seed=sum(map(ord, id)))
    PIECES[id](b)
    b.finish()
    bones = np.tile(np.eye(4), (40, 1, 1))
    for c in b.cloths:                               # let the cloth fall into place
        c["sim"].start(bones)
        for _ in range(60):
            c["sim"].step(bones, 1 / 60)
    meshes = [(laid_out(m[0], slot), *m[1:]) for m in b.posed(bones, [c["sim"].shape() for c in b.cloths], ("openL", "openR"))]
    for o, m in zip(to_blender(meshes, id), meshes):
        o.data.materials[0] = surface(m[3])
    side, up = (math.radians(x) for x in VIEWS[slot])
    back = np.array([math.sin(side) * math.cos(up), -math.cos(side) * math.cos(up), math.sin(up)])
    right = np.array([math.cos(side), math.sin(side), 0])
    top = np.cross(back, right) * -1
    top = top if top[2] > 0 else -top
    every = np.concatenate([m[0] for m in meshes])
    x, y = every @ right, every @ top
    w, h = size[0] * CELL, size[1] * CELL
    unit = min((w - 8) / np.ptp(x), (h - 8) / np.ptp(y))
    middle = right * (x.max() + x.min()) / 2 + top * (y.max() + y.min()) / 2
    from mathutils import Matrix
    cam = s.camera
    cam.matrix_world = Matrix((Vector(right), Vector(top), Vector(back))).transposed().to_4x4()
    cam.location = Vector(middle + back * 20)
    cam.data.ortho_scale, cam.data.clip_end = max(w, h) / unit, 100
    s.cycles.max_bounces, s.cycles.use_denoising = 4, True
    studio(s, middle)
    s.render.resolution_x, s.render.resolution_y = w * LARGER * zoom, h * LARGER * zoom
    s.render.filepath = os.path.join(tempfile.gettempdir(), "armour_%d.png" % os.getpid())
    bpy.ops.render.render(write_still=True)
    # Soft edges and all colours, like the pictures of the weapons.
    im = Image.open(s.render.filepath).convert("RGBa").resize((w * zoom, h * zoom), Image.LANCZOS).convert("RGBA")
    a = np.array(im.filter(ImageFilter.UnsharpMask(.7, 60, 0))).astype(float)
    a[..., :3] = grim(np.clip(a[..., :3] / 255 * 1.3, 0, 1)) * 255
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(np.clip(a, 0, 255).astype("uint8")).save(os.path.join(OUT, id + ("_large" if zoom > 1 else "") + ".png"), optimize=True)
    return id


def safe(job):
    id, zoom, threads = job
    try:
        return picture(id, zoom, threads), None
    except Exception:
        import traceback
        return id, traceback.format_exc()


if __name__ == "__main__":
    from armour import PIECES
    names, zoom = [n for n in sys.argv[1:] if n not in ("large", "draft")], 2 if "large" in sys.argv else 1
    wrong = [n for n in names if n not in PIECES]
    if wrong:
        sys.exit("No such piece: " + ", ".join(wrong))
    bad = 0
    with get_context("spawn").Pool(os.cpu_count()) as pool:
        for id, error in pool.imap_unordered(safe, [(n, zoom, max(1, os.cpu_count() // len(names or PIECES))) for n in names or PIECES]):
            bad += error is not None
            print(id, error or "", flush=True)
    sys.exit(bad > 0)
