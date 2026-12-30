"""How every item picture in the bag looks, for weapons and armour alike: the light it stands in and what is done to the picture.

The feel of Diablo 2's items, as WB picked it from samples: the item seen at a slight angle, hard light from the
upper left, deep shadows, bright worn edges, drained colours with warm browns, and a visible grain.
lights() goes before the render and finish() after it.
"""
import numpy as np
from PIL import Image, ImageFilter


def lights(scene, focus, size, lamp=1.0):
    """Lights something around the point focus that is about size large, seen from -y."""
    import bpy
    from mathutils import Vector
    for o in [o for o in scene.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o)

    def add(way, energy, wide, colour):
        d = bpy.data.lights.new("lamp", "SUN")
        d.energy, d.angle, d.color = energy * lamp, wide, colour
        o = bpy.data.objects.new("lamp", d)
        scene.collection.objects.link(o)
        o.location = focus
        o.rotation_euler = Vector(way).to_track_quat("Z", "Y").to_euler()
    add((-.75, -.35, .95), 5.2, .06, (1, .96, .88))       # the hard light
    add((.95, -.20, -.10), .9, .2, (.65, .72, 1))        # a weak, cool light from the dark side
    if not scene.world:
        scene.world = bpy.data.worlds.new("world")
    scene.world.use_nodes = True
    n, link = scene.world.node_tree.nodes, scene.world.node_tree.links.new
    where, noise, ramp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeValToRGB")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 2.6, 3
    link(where.outputs["Generated"], noise.inputs["Vector"])
    link(noise.outputs[0], ramp.inputs[0])
    e = ramp.color_ramp.elements                          # dim clouds for the metal to mirror
    e[0].position, e[0].color = .40, (.05, .055, .065, 1)
    e[1].position, e[1].color = .64, (1.0, 1.02, 1.08, 1)
    link(ramp.outputs[0], n["Background"].inputs[0])
    n["Background"].inputs[1].default_value = .5


def finish(im, w, h, light=1.0, shades=56, grain=8.5, seed=1):
    """Shrinks a render to w x h and gives it the tone of the game. shades is how many colours are left."""
    im = im.convert("RGBa").resize((w, h), Image.BOX).convert("RGBA").filter(ImageFilter.UnsharpMask(.8, 110, 0))
    a = np.array(im, float)
    c = np.clip(a[..., :3] / 255 * 1.45 * light, 0, 1)
    grey = (c @ [.3, .6, .1])[..., None]
    c = np.clip(grey + (c - grey) * 1.28, 0, 1) ** 1.04
    c = np.clip(c + (c - .35) * .25 * (c > .02), 0, 1)
    speckle = np.random.default_rng(seed).normal(0, grain, (h, w))[..., None]
    rgb = np.clip(c * 255 * [1.045, .995, .925] + speckle, 0, 255)
    alpha = np.where(a[..., 3] > 120, 255, 0).astype("uint8")
    out = Image.fromarray(rgb.astype("uint8")).quantize(shades, dither=Image.FLOYDSTEINBERG).convert("RGBA")
    out.putalpha(Image.fromarray(alpha))
    out = np.array(out)
    out[alpha == 0] = 0
    return Image.fromarray(out)
