"""How every item picture in the bag looks, for weapons and armour alike: the light it stands in and what is done to the picture.

WB wants dark, realistic and detailed items with the feel of Diablo 2's: one hard light from the upper left, shadows
that fall to black, small bright glints, few and drained colours, and a fine grain.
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
    add((-.80, -.62, 1.05), 5.6, .10, (1, .93, .82))      # the hard light
    add((.95, .10, .30), .75, .25, (.60, .70, 1))         # just enough to find the dark side
    if not scene.world:
        scene.world = bpy.data.worlds.new("world")
    scene.world.use_nodes = True
    n, link = scene.world.node_tree.nodes, scene.world.node_tree.links.new
    where, noise, ramp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeValToRGB")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 2.2, 2
    link(where.outputs["Generated"], noise.inputs["Vector"])
    link(noise.outputs[0], ramp.inputs[0])
    e = ramp.color_ramp.elements                          # mostly dark, with a few pale patches for metal to mirror
    e[0].position, e[0].color = .50, (.022, .022, .026, 1)
    e[1].position, e[1].color = .68, (.62, .64, .68, 1)
    link(ramp.outputs[0], n["Background"].inputs[0])
    n["Background"].inputs[1].default_value = .62


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - .47


def finish(im, w, h, light=1.0, shades=30, grain=.75):
    """Shrinks a render to w x h and gives it the tone of the game. shades is how many steps of brightness are left."""
    im = im.convert("RGBa").resize((w, h), Image.LANCZOS).convert("RGBA").filter(ImageFilter.UnsharpMask(.8, 90, 0))
    a = np.asarray(im, float) / 255
    c, alpha = np.clip(a[..., :3] * light, 0, 1), a[..., 3]
    lum = c @ np.array([.35, .45, .20])
    # Shadows sink to black while the glints stay.
    new = lum ** 1.18
    new = new * (.62 + .60 * np.clip(new * 2.1, 0, 1) ** .8)
    c = c * (new / np.maximum(lum, 1e-4))[..., None]
    grey = new[..., None] * [1.03, 1.0, .95]
    c = grey + (c - grey) * .70
    # A dark line around it, like the old sprites had.
    solid = Image.fromarray((alpha * 255).astype("uint8"))
    inner = np.asarray(solid.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.7)), float) / 255
    c = c * (.30 + .70 * inner)[..., None]
    # Few shades, laid out as a fine pattern.
    dots = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w, None] * grain
    c = np.sqrt(np.clip(c, 0, 1))
    c = np.clip(np.round(c * shades + dots) / shades, 0, 1) ** 2
    out = np.concatenate([c, np.clip((alpha[..., None] - .12) / .70, 0, 1)], -1)
    out[out[..., 3] == 0] = 0
    return Image.fromarray((out * 255 + .5).astype("uint8"))
