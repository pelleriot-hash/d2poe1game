"""Models and renders what the character travels by: the waypoint and the town portal, in assets/camp.

Needs Python with bpy (Blender), numpy, scipy and Pillow.
Run: python make_travel_art.py [names ...]      makes everything, or only the named pieces

It works like make_camp_art.py, and uses its shapes, materials, light and camera.
"""
import math, os, sys
import numpy as np
from PIL import Image

import make_camp_art as art
from make_camp_art import Model, V

FRAMES = art.FRAMES
PIECES = {}


def piece(fn):
    PIECES[fn.__name__] = fn
    return fn


# ---------------------------------------------------------------- the waypoint

def wedge(m, inner, outer, a0, a1, top, tone, mat="block", steps=5):
    """One slab of a ring of paving, with worn, sunken edges. Angles are in turns."""
    a = np.linspace(a0, a1, steps + 1) * 2 * np.pi
    rows = []
    for radius, z in ((inner, -0.05), (inner, top - 0.015), (inner + 0.02, top), (outer - 0.02, top), (outer, top - 0.015), (outer, -0.05)):
        squeeze = 0.012 / max(radius, 0.1)
        b = np.interp(a, [a[0], a[-1]], [a[0] + squeeze, a[-1] - squeeze])
        rows.append(np.stack([np.cos(b) * radius, np.sin(b) * radius, np.full(len(b), z)], -1))
    p = V(rows)
    tilt = m.r.normal(0, 0.012, 2)
    p[..., 2] += p[..., 0] * tilt[0] + p[..., 1] * tilt[1] + m.r.normal(0, 0.003, p.shape[:2])
    n, k = p.shape[:2]
    faces = [[i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j] for i in range(n - 1) for j in range(k - 1)]
    flat = p.reshape(-1, 3)
    m.add(flat, faces, mat, None, tone, False)
    for j in (0, k - 1):
        side = p[:, j]
        m.add(side, [[0, 1, 4, 5], [1, 2, 3, 4]], mat, None, tone * 0.8, False)


# The signs cut into the ring: strokes in a box of 1 by 1, from the middle of the ring outwards.
SIGNS = [
    [((0.2, 0), (0.2, 1)), ((0.2, 0.9), (0.85, 0.55))],
    [((0.5, 0), (0.5, 1)), ((0.1, 0.6), (0.5, 1)), ((0.9, 0.6), (0.5, 1))],
    [((0.15, 0), (0.15, 1)), ((0.85, 0), (0.85, 1)), ((0.15, 0.7), (0.85, 0.3))],
    [((0.5, 0), (0.5, 1)), ((0.1, 0.25), (0.9, 0.75))],
    [((0.1, 0), (0.9, 1)), ((0.9, 0), (0.1, 1))],
    [((0.2, 0), (0.2, 1)), ((0.2, 1), (0.8, 0.72)), ((0.8, 0.72), (0.2, 0.45)), ((0.2, 0.45), (0.85, 0))],
]


def signs(m, radius, high, count, z, mat):
    """Thin strokes lying in the paving. Dark ones look like grooves."""
    for i in range(count):
        middle = (i + 0.5) / count * 2 * np.pi
        wide = high * 0.62
        for (x0, y0), (x1, y1) in SIGNS[(i * 5 + i // 6) % len(SIGNS)]:
            ends = []
            for x, y in ((x0, y0), (x1, y1)):
                r = radius + (y - 0.5) * high
                a = middle + (x - 0.5) * wide / radius
                ends.append(V([math.cos(a) * r, math.sin(a) * r, z]))
            d = ends[1] - ends[0]
            side = np.cross(d, [0, 0, 1.0])
            side *= 0.013 / np.linalg.norm(side)
            m.add([ends[0] - side, ends[0] + side, ends[1] + side, ends[1] - side], [[0, 1, 2, 3], [3, 2, 1, 0]], mat, None, 1.0, False)


SIGN_RING, SIGN_HIGH, SIGN_COUNT = 0.70, 0.16, 18


def paving():
    m = Model(91)
    r = m.r
    m.stone((0, 0, 0), (0.17, 0.17, 0.085), "stone", tone=0.75)
    for inner, outer, count, top in ((0.17, 0.33, 7, 0.07), (0.35, 0.56, 11, 0.075), (0.58, 0.83, 13, 0.085), (0.86, 1.06, 21, 0.05)):
        shift = r.uniform(0, 1)
        for i in range(count):
            if outer > 1 and r.random() < 0.16:          # lost in the grass
                continue
            wedge(m, inner, outer * r.uniform(0.985, 1.01), shift + i / count, shift + (i + 1) / count, top + r.normal(0, 0.008),
                  r.uniform(0.62, 1.05), "block" if r.random() < 0.75 else "stone")
    for radius in (0.34, 0.57, 0.845):                   # a dull iron band in the joints
        m.ring((0, 0, 0.055), (0, 0, 1), radius, 0.012, "iron", 60, 0.8)
    for _ in range(26):
        a, d = r.uniform(0, 6.3), r.uniform(0.98, 1.22)
        s = r.uniform(0.02, 0.055)
        m.stone((math.cos(a) * d, math.sin(a) * d, 0.01), (s, s, s * 0.6))
    m.tufts([(math.cos(a) * d, math.sin(a) * d, 0) for a, d in zip(r.uniform(0, 6.3, 34), r.uniform(1.0, 1.2, 34))], 0.12, 9)
    m.tufts([(math.cos(a) * 0.845, math.sin(a) * 0.845, 0.04) for a in r.uniform(0, 6.3, 9)], 0.07, 7)
    return m


@piece
def waypoint(n):
    m = paving()
    signs(m, SIGN_RING, SIGN_HIGH, SIGN_COUNT, 0.108, "dark")
    art.render(n, m, shadow=False)


@piece
def waypoint_glow(n):
    """Only the signs of the waypoint, to light up when it works."""
    from scipy.ndimage import gaussian_filter
    m = Model(92)
    signs(m, SIGN_RING, SIGN_HIGH, SIGN_COUNT, 0.108, "dark")
    art.scene()
    art.to_blender(m)
    box = (-88, -46, 88, 38)
    a = art.shoot(box)[..., 3]
    soft = np.clip(gaussian_filter(a, 2.2) * 0.75, 0, 1)
    v = np.clip(a * 0.85 + soft * 0.6, 0, 1)
    c = np.stack([np.interp(v, [0, 0.4, 1], q) for q in ([0.08, 0.20, 0.42], [0.13, 0.29, 0.52], [0.20, 0.38, 0.60])], -1)
    art.save(n, (np.concatenate([c, v[..., None]], -1) * 255).astype(np.uint8), box[0], box[1])
    print("made", n, flush=True)


@piece
def waypoint_bowl(n):
    """A short broken pillar with an iron bowl, where the fire of a working waypoint burns."""
    m = Model(93)
    r = m.r
    m.box((0, 0, 0.05), (0.32, 0.32, 0.14), "block", (0, 0, 4), 0.012, 0.8, 0.03)
    m.lathe((0, 0, 0.10), [(0.125, 0), (0.115, 0.05), (0.095, 0.08), (0.09, 0.32), (0.105, 0.36), (0.13, 0.40), (0.0, 0.41)], "block", 14, 0.03, 0.85)
    for z in (0.2, 0.42):
        m.ring((0, 0, z), (0, 0, 1), 0.097, 0.012, "iron", 20, 0.8)
    m.lathe((0, 0, 0.50), [(0.03, 0), (0.10, 0.02), (0.155, 0.075), (0.17, 0.12), (0.15, 0.12), (0.12, 0.08), (0, 0.06)], "iron", 18, 0.0, 0.85)
    for i in range(4):
        a = i / 4 * 2 * np.pi + 0.4
        m.log((math.cos(a) * 0.155, math.sin(a) * 0.155, 0.6), (math.cos(a) * 0.185, math.sin(a) * 0.185, 0.72), 0.018, 0.006, "iron", sides=6, ends=None)
    for _ in range(7):
        a, d = r.uniform(0, 6.3), r.uniform(0, 0.09)
        m.stone((math.cos(a) * d, math.sin(a) * d, 0.585), (0.035, 0.035, 0.025), "ash")
    m.tufts([(r.normal(0, 0.18), r.normal(0, 0.18), 0) for _ in range(9)], 0.11, 9)
    art.render(n, m)


@piece
def flame_waypoint(n):
    """A small cold flame, as the torches of the camp have, but pale blue-grey."""
    from scipy.ndimage import gaussian_filter, zoom
    w, h, cells, height = 40, 60, 36, 54
    glow = art.burn(cells, height, 6.2, 0.22, 0.019, 4)
    for i in range(art.BLEND):
        t = (i + 1) / (art.BLEND + 1)
        glow[i] = glow[i] * t + glow[FRAMES + i] * (1 - t)
    lean = (glow.sum((0, 1)) * np.arange(cells)).sum() / glow.sum() - (cells - 1) / 2
    glow = np.roll(glow, -round(lean), axis=2)
    sheet = np.zeros((h, w * FRAMES, 4))
    r = np.random.default_rng(2)
    for f in range(FRAMES):
        g = np.clip(zoom(glow[f], (h / height, w / cells), order=3), 0, None) / 3.0
        g = np.clip(g * 1.35 - gaussian_filter(g, 1.6) * 0.35, 0, None)
        v = 1 - np.exp(-1.3 * g)
        v = np.clip(v + r.uniform(-0.012, 0.012, v.shape) * (v > 0.03), 0, 1)
        c = np.stack([np.interp(v, [0, 0.15, 0.4, 0.7, 1], q) for q in
                      ([0.04, 0.08, 0.20, 0.42, 0.68], [0.07, 0.14, 0.31, 0.54, 0.77], [0.13, 0.24, 0.45, 0.66, 0.84])], -1)
        alpha = np.clip(v * 1.5, 0, 0.88) ** 1.15
        sheet[:, f * w:(f + 1) * w] = np.concatenate([c, alpha[..., None]], -1)
    up = np.arange(h)[::-1, None] / h
    across = np.abs((np.arange(w * FRAMES)[None] % w - w / 2) / (w / 2))
    sheet[..., 3] *= np.clip((up - 0.25 * across ** 2) / 0.08, 0, 1)
    Image.fromarray((np.clip(sheet, 0, 1) * 255).astype(np.uint8)).save(os.path.join(art.OUT, n + ".png"), optimize=True)
    print("made", n, flush=True)


# ---------------------------------------------------------------- the town portal

PORTAL = (104, 150)


def repeating(shape, scales, seed, fall):
    """Noise that repeats in every direction. scales is the number of bumps along each side."""
    r = np.random.default_rng(seed)
    f = np.fft.fftn(r.normal(size=shape))
    k = np.sqrt(sum((np.fft.fftfreq(n)[tuple(slice(None) if i == j else None for j in range(3))] * n / s) ** 2
                    for i, (n, s) in enumerate(zip(shape, scales))))
    out = np.fft.ifftn(f * np.where(k > 0, np.maximum(k, 1) ** -fall, 0) * (k > 0)).real
    return (out - out.mean()) / out.std()


@piece
def portal(n):
    """32 pictures of a tear in the air: dark in the middle, with cold smoke drawn into it."""
    from scipy.ndimage import map_coordinates
    w, h = PORTAL
    size = (96, 96, FRAMES)                              # around, inwards, time
    smoke = repeating(size, (4, 3, 2), 5, 1.9)
    fine = repeating(size, (9, 7, 3), 6, 1.6)
    rim = repeating(size, (6, 1, 2), 7, 2.0)
    y, x = np.mgrid[0:h * 2, 0:w * 2] / 2.0 + 0.25
    x, y = (x - w / 2) / (w * 0.37), (y - h / 2) / (h * 0.41)
    d, a = np.hypot(x, y), np.arctan2(y, x) / (2 * np.pi)
    sheet = np.zeros((h, w * FRAMES, 4), np.uint8)
    for f in range(FRAMES):
        t = f / FRAMES

        def at(noise, twist, inwards, speed):
            """Smoke that turns more the closer it gets to the middle."""
            log = np.log(d + 0.12)
            return map_coordinates(noise, [(a - twist * log) * size[0], (inwards * log + speed * t) * size[1], np.full(d.shape, f)],
                                   order=1, mode="grid-wrap")
        s = at(smoke, 0.24, 0.40, 1) * 0.62 + at(fine, 0.33, 0.80, 1) * 0.50
        edge = 1 + 0.045 * at(rim, 0.1, 0.0, 0) + 0.02 * at(fine, 0.2, 0.3, 1)
        q = d / edge                                     # 1 is the ragged edge
        body = np.clip((1.03 - q) / 0.10, 0, 1)
        streaks = np.clip(0.5 + 0.30 * s, 0, 1) ** 1.7
        ring = np.exp(-((q - 0.86) / 0.13) ** 2)
        v = body * (0.05 + streaks * (0.16 + 0.42 * np.clip(q, 0, 1) ** 2)) + ring * (0.06 + 0.40 * streaks)
        wisps = np.exp(-np.clip(q - 0.95, 0, None) / 0.085) * np.clip(0.25 + 0.4 * s, 0, 1) * (q > 0.95)
        v = np.clip(v + wisps * 0.22, 0, 1)
        c = np.stack([np.interp(v, [0, 0.12, 0.35, 0.65, 1], p) for p in
                      ([0.012, 0.040, 0.15, 0.36, 0.62], [0.016, 0.052, 0.19, 0.42, 0.67], [0.026, 0.080, 0.26, 0.50, 0.72])], -1)
        alpha = np.clip(np.maximum(body * 0.93, wisps * 0.8), 0, 1)
        fade = np.clip((np.minimum(np.minimum(x + 1.3, 1.3 - x), np.minimum(y + 1.2, 1.2 - y))) / 0.12, 0, 1)
        im = np.concatenate([c * alpha[..., None], (alpha * fade)[..., None]], -1).reshape(h, 2, w, 2, 4).mean((1, 3))
        im[..., :3] /= np.maximum(im[..., 3:], 1e-3)
        grain = np.random.default_rng(f).uniform(-0.5, 0.5, (h, w, 1))
        im[..., :3] = np.round(im[..., :3] * 255 / 7 + grain * 0.8) * 7 / 255
        sheet[:, f * w:(f + 1) * w] = (np.clip(im, 0, 1) * 255).astype(np.uint8)
    Image.fromarray(sheet).save(os.path.join(art.OUT, n + ".png"), optimize=True)
    print("made", n, flush=True)


if __name__ == "__main__":
    for name in sys.argv[1:] or PIECES:
        PIECES[name](name)
