"""The demon and the angel that hold the globes, for make_bottom_bar.py.

Both are made at the left of a globe of radius 1 around the origin, turned towards it, and
the angel is flipped afterwards. Heads are made facing the viewer, then turned.
They are meant to look like old statues: gaunt, draped, and all of one material.
"""
import math
import numpy as np
from clay import Clay, V, aim, curve, on_globe, resample, rotation

LOW, HIGH = (-2.72, -1.5, -1.3), (0.75, 1.3, 2.62)


def joined(meshes):
    """Several meshes as one."""
    count = np.cumsum([0] + [len(v) for v, _ in meshes])
    return np.concatenate([v for v, _ in meshes]), np.concatenate([f + n for (_, f), n in zip(meshes, count)])


def turned(mesh, turn, at, size):
    v, f = mesh
    return (v * size) @ rotation(turn).T + V(at), f


def strands(clay, points, width, count, thick, k=0.012, seed=0):
    """A bundle of fibres along a curve: muscle, sinew or hair. `width` is given along the curve."""
    rng = np.random.default_rng(seed)
    line = curve(points, 6)
    way = np.gradient(line, axis=0); way /= np.linalg.norm(way, axis=1)[:, None]
    one = np.cross(way, [0.1, 1, 0.15]); one /= np.linalg.norm(one, axis=1)[:, None]
    two = np.cross(way, one)
    wide = np.interp(np.linspace(0, 1, len(line)), np.linspace(0, 1, len(width)), width)[:, None]
    for i in range(count):
        a = 2 * math.pi * i / count + rng.uniform(-0.2, 0.2) + np.linspace(0, rng.uniform(-0.5, 0.9), len(line))[:, None]
        path = line + (one * np.cos(a) + two * np.sin(a)) * wide * 0.72
        for j in range(len(path) - 1):
            clay.limb(path[j], path[j + 1], thick * wide[j, 0], thick * wide[j + 1, 0], k)


def fold(phase):
    """The shape of folds in heavy cloth: round ridges with sharp valleys between them."""
    return np.abs(np.sin(phase)) ** 0.75


def drape(c, top, bottom, folds, depth, sag=(0, 0, 0), seed=0, ragged=0.0, thick=0.021, fine=0.0135):
    """Heavy cloth that hangs between two curves, in uneven folds that deepen downwards."""
    rng = np.random.default_rng(seed)
    long = np.linalg.norm(np.diff(curve(bottom, 10), axis=0), axis=1).sum()
    across, down = max(20, int(long / fine)), 14
    a, b = resample(top, across)[:, None], resample(bottom, across)[:, None]
    u, v = np.linspace(0, 1, across)[:, None], np.linspace(0, 1, down)[None, :]
    wave = lambda n: sum(np.sin(2 * math.pi * (u * n * f + rng.random())) / f for f in (1, 2.3)) / 1.4
    end = v * (1 - ragged * (0.5 + 0.5 * wave(folds * 0.8)))
    p = a + (b - a) * end[..., None] + V(sag) * (4 * end * (1 - end))[..., None]
    out = np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1))
    out /= np.maximum(np.linalg.norm(out, axis=-1), 1e-9)[..., None]
    if out[..., 1].mean() > 0:
        out = -out
    phase = folds * math.pi * (u + 0.35 / folds * wave(2.1)) + 0.9 * v * wave(1.3)
    high = depth * (0.55 + 0.45 * wave(folds * 0.31)) * (0.25 + 0.75 * v ** 0.7)
    small = 0.25 * depth * fold(phase * 2.7 + 2 * v) * (0.5 + 0.5 * wave(1.7))
    p = p + out * (fold(phase) * high + small)[..., None]
    for i in range(across):
        for j in range(down - 1):
            c.limb(p[i, j], p[i, j + 1], thick, thick, 0.012)


def sleeve(c, points, width, folds=5, depth=0.22, twist=3.0, seed=0, count=44):
    """Cloth around an arm, with folds that wind around it."""
    line = curve(points, 7)
    way = np.gradient(line, axis=0); way /= np.linalg.norm(way, axis=1)[:, None]
    one = np.cross(way, [0.1, 1, 0.15]); one /= np.linalg.norm(one, axis=1)[:, None]
    two = np.cross(way, one)
    t = np.linspace(0, 1, len(line))
    wide = np.interp(t, np.linspace(0, 1, len(width)), width)
    for i in range(count):
        a = 2 * math.pi * i / count
        r = wide * (0.8 + depth * fold(a * folds / 2 + twist * t + seed + 0.6 * np.sin(5 * t + a)))
        path = line + one * (np.cos(a) * r)[:, None] + two * (np.sin(a) * r)[:, None]
        for j in range(len(path) - 1):
            c.limb(path[j], path[j + 1], 0.03, 0.03, 0.012)


def bony_finger(clay, points, claw=None, width=0.05):
    line = [V(p) for p in points]
    clay.tube(line, [width, width * 0.72, width * 0.62], 0.012, 6)
    for p, s in zip(line[1:], (1.05, 0.8)):
        clay.blob(p, (width * s,) * 3, k=0.015)
    if claw is not None:
        way = line[-1] - line[-2]
        clay.tube([line[-1] - way * 0.12, (line[-1] + V(claw)) / 2 + V([0, -0.045, 0.02]), claw], [width * 0.62, width * 0.46, 0.004], 0.006, 7)


def demon(step):
    c = Clay(step, LOW, HIGH)
    # A starved trunk, with every rib showing.
    c.tube([(-1.8, 0.35, -0.8), (-1.98, 0.36, -0.1), (-1.9, 0.3, 0.55), (-1.52, 0.16, 1.02)], [0.3, 0.25, 0.33, 0.25], 0.08)
    for i in range(8):
        z = 0.74 - i * 0.125
        c.tube([(-2.2 + 0.01 * i, 0.12, z + 0.1), (-1.98, -0.12, z + 0.03), (-1.66, -0.16 + 0.012 * i, z - 0.06), (-1.45 - 0.02 * i, -0.02, z - 0.1)], [0.022, 0.034, 0.032, 0.02], 0.012, 6)
    c.tube([(-1.46, -0.06, 0.82), (-1.47, -0.08, 0.4), (-1.56, -0.02, 0.05)], [0.05, 0.04, 0.02], 0.02)
    strands(c, [(-1.5, 0.1, 0.86), (-1.62, -0.12, 0.84), (-1.72, -0.3, 0.82)], [0.08, 0.13, 0.08], 9, 0.4, seed=2)
    c.limb((-1.42, 0.0, 1.02), (-1.72, -0.24, 1.03), 0.04, 0.045, 0.02)
    strands(c, [(-1.75, 0.2, 0.98), (-1.55, 0.05, 1.22), (-1.32, -0.12, 1.36)], [0.2, 0.15, 0.13], 13, 0.32, seed=3)
    for i, p in enumerate(curve([(-2.16, 0.3, 0.35), (-2.1, 0.28, 0.85), (-1.78, 0.12, 1.28), (-1.5, 0.0, 1.5)], 4)):
        c.tube([p, p + V([-0.09, 0.0, 0.09]), p + V([-0.12, 0, 0.23])], [0.055, 0.032, 0.004], 0.02, 4)
    # The near arm, all sinew, ends low on the globe.
    c.blob((-1.72, -0.28, 0.9), (0.16, 0.16, 0.17), k=0.05)
    strands(c, [(-1.7, -0.28, 0.98), (-1.86, -0.46, 0.66), (-1.98, -0.7, 0.26)], [0.15, 0.155, 0.075], 11, 0.34, seed=4)
    c.tube([(-1.7, -0.28, 0.9), (-1.98, -0.7, 0.24)], [0.12, 0.075], 0.03)
    c.blob((-1.99, -0.72, 0.21), (0.085, 0.085, 0.095), k=0.03)
    strands(c, [(-1.98, -0.72, 0.22), (-1.66, -0.93, 0.02), (-1.24, -0.92, -0.22)], [0.09, 0.125, 0.075], 10, 0.36, seed=5)
    c.tube([(-1.98, -0.72, 0.22), (-1.24, -0.92, -0.22)], [0.07, 0.05], 0.03)
    c.tube([(-2.0, -0.74, 0.2), (-2.12, -0.8, 0.13), (-2.26, -0.8, 0.17)], [0.06, 0.035, 0.004], 0.02, 5)
    c.blob(on_globe(-50, -17, 1.09), (0.11, 0.055, 0.12), (0, 0, -42), k=0.04)
    c.limb((-1.24, -0.92, -0.22), on_globe(-52, -16, 1.12), 0.075, 0.065, 0.03)
    for up0, up1, up2, end in ((-9, 0, 1, -21), (-14, -11, -12, -14), (-20, -22, -25, -15), (-26, -33, -37, -22)):
        bony_finger(c, [on_globe(-47, up0, 1.11), on_globe(-36, up1, 1.17), on_globe(end - 7, up2, 1.08)], on_globe(end + 5, up2 - 5, 1.0))
    bony_finger(c, [on_globe(-52, -8, 1.11), on_globe(-50, 6, 1.16), on_globe(-43, 14, 1.08)], on_globe(-34, 18, 1.0))
    # The far arm hooks over the top.
    strands(c, [(-1.4, 0.42, 1.0), (-1.05, 0.58, 1.32), (-0.8, 0.5, 1.45)], [0.14, 0.12, 0.08], 9, 0.36, seed=6)
    c.tube([(-1.4, 0.42, 1.0), (-0.8, 0.5, 1.45)], [0.1, 0.07], 0.03)
    strands(c, [(-0.8, 0.5, 1.45), (-0.58, 0.3, 1.36), (-0.38, 0.06, 1.16)], [0.085, 0.085, 0.05], 9, 0.36, seed=7)
    c.tube([(-0.8, 0.5, 1.45), (-0.38, 0.06, 1.16)], [0.06, 0.045], 0.03)
    c.blob((-0.34, -0.03, 1.08), (0.11, 0.11, 0.055), (22, 16, 0), k=0.04)
    for across, up in ((-62, 50), (-40, 43), (-16, 42), (12, 49)):
        bony_finger(c, [on_globe(-40 + (across + 40) * 0.5, 69, 1.09), on_globe(across, 60, 1.15), on_globe(across * 1.02, up + 6, 1.08)], on_globe(across, up - 8, 1.0))
    # One wing is wrapped around the body like a torn cloak.
    peak = V([-2.38, 0.5, 2.0])
    c.tube([(-1.8, 0.45, 1.0), (-2.12, 0.55, 1.5), peak], [0.1, 0.075, 0.06], 0.03)
    c.tube([peak, peak + V([-0.02, -0.03, 0.14]), peak + V([0.07, -0.06, 0.32])], [0.055, 0.035, 0.004], 0.02, 6)
    edge = [peak, (-2.42, 0.1, 1.35), (-2.3, -0.32, 0.7), (-2.06, -0.62, 0.05), (-1.72, -0.72, -0.22)]
    floor = [(-2.7, 0.35, -1.2), (-2.6, -0.2, -1.2), (-2.25, -0.72, -1.2), (-1.65, -0.98, -1.2), (-0.95, -0.9, -1.2)]
    drape(c, edge, floor, 9, 0.18, (0.02, -0.02, 0), 8)
    for t in (0.06, 0.36, 0.68):
        a, b = resample(edge, 100)[int(t * 99)], resample(floor, 100)[int(t * 99)]
        c.tube([a, (a + b) / 2 + V([-0.04, -0.12, 0.04]), b + V([0, -0.08, 0])], [0.055, 0.05, 0.03], 0.012, 10)
        c.tube([a, a + V([0.0, -0.09, 0.05]), a + V([0.02, -0.17, 0.02])], [0.04, 0.025, 0.004], 0.01, 4)
    # The other one stands up behind the head.
    top = V([-0.74, 0.9, 2.02])
    c.tube([(-1.55, 0.7, 1.05), (-1.18, 0.88, 1.66), top], [0.09, 0.075, 0.055], 0.03)
    c.tube([top, top + V([0.03, 0, 0.13]), top + V([0.13, 0, 0.25])], [0.05, 0.03, 0.004], 0.02, 5)
    ribs = [[top, (-0.3, 0.88, 1.98), (0.12, 0.9, 1.62)], [top, (-0.36, 0.9, 1.72), (0.0, 0.92, 1.2)], [top, (-0.55, 0.92, 1.5), (-0.35, 0.95, 0.95)], [top, (-0.95, 0.95, 1.4), (-0.9, 0.95, 0.8)]]
    for one, two in zip(ribs, ribs[1:]):
        c.sheet(one, two, 0.018, 0.012, 70, (0, 0.05, 0))
    for r in ribs:
        c.tube(r, [0.045, 0.034, 0.012], 0.01, 9)
    head = Clay(step * 0.6, (-0.08, -0.75, -0.75), (0.6, 1.0, 1.5))
    demon_head(head)
    return [("figure", joined([c.mesh(wear=0.55), turned(head.mesh(True, wear=0.4), (14, 0, 52), (-1.2, -0.3, 1.42), 0.9)]))]


def demon_head(c):
    """Half skull, half goat: long and dry, with sunken eyes and swept-back horns."""
    c.blob((0, 0.1, 0.1), (0.19, 0.27, 0.2), k=0.06)
    c.limb((0, 0.2, -0.02), (0, 0.42, -0.28), 0.15, 0.16, 0.06)
    c.limb((0, -0.08, 0.05), (0, -0.44, -0.17), 0.14, 0.082, 0.05)              # long muzzle
    c.limb((0, -0.12, 0.17), (0, -0.46, -0.09), 0.042, 0.032, 0.03)             # its ridge
    c.blob((0.135, -0.1, 0.055), (0.075, 0.095, 0.06), (0, -20, -14), k=0.02, cut=True)
    c.blob((0.105, -0.075, 0.05), (0.03, 0.03, 0.026), k=0.004)
    c.tube([(0.03, -0.22, 0.145), (0.12, -0.17, 0.155), (0.2, -0.03, 0.115)], [0.032, 0.04, 0.03], 0.016, 6)         # brow
    c.tube([(0.03, -0.28, 0.0), (0.13, -0.19, -0.03), (0.2, 0.0, 0.0), (0.2, 0.14, 0.02)], [0.018, 0.034, 0.036, 0.02], 0.014, 7)    # cheekbone
    c.blob((0.13, -0.05, -0.13), (0.07, 0.15, 0.075), (18, 0, 0), k=0.02, cut=True)      # hollow cheek
    c.blob((0, -0.04, -0.17), (0.105, 0.27, 0.13), (14, 0, 0), k=0.03)      # flesh between the jaws
    c.blob((0.045, -0.5, -0.12), (0.022, 0.05, 0.026), (30, 0, 0), k=0.01, cut=True)
    c.tube([(0.165, 0.09, -0.08), (0.135, 0.0, -0.27), (0.075, -0.24, -0.33), (0, -0.42, -0.345)], [0.05, 0.046, 0.036, 0.034], 0.02, 7)     # jaw
    for i in range(8):          # teeth
        y, x = -0.47 + 0.042 * i, 0.028 + 0.0095 * i
        long = 0.085 if i == 1 else 0.05
        c.limb((x, y, -0.225 + 0.012 * i), (x, y - 0.008, -0.235 + 0.012 * i - long), 0.0135, 0.003, 0.003)
        c.limb((x, y + 0.02, -0.315 + 0.008 * i), (x, y + 0.015, -0.27 + 0.01 * i + (long - 0.05)), 0.012, 0.003, 0.003)
    for i in range(11):         # a thin beard
        y = -0.42 + 0.045 * i
        x = 0.012 + 0.012 * i
        c.tube([(x, y, -0.35 + 0.01 * i), (x * 1.2, y + 0.02, -0.46), (x * 1.2 + 0.01 * (i % 2), y + 0.07, -0.58 - 0.05 * (i % 3) + 0.02 * i)], [0.018, 0.015, 0.003], 0.004, 5)
    c.tube([(0.19, 0.14, 0.05), (0.31, 0.22, 0.05), (0.4, 0.33, -0.02)], [0.03, 0.04, 0.004], 0.015, 6)         # ear
    horn = [(0.09, 0.0, 0.23), (0.2, 0.14, 0.4), (0.31, 0.36, 0.58), (0.32, 0.52, 0.82), (0.2, 0.52, 1.04)]
    wide = [0.085, 0.082, 0.066, 0.043, 0.004]
    c.tube(horn, wide, 0.015, 12)
    line = curve(horn, 12)
    for i in range(1, 38, 2):
        w = np.interp(i / 48, np.linspace(0, 1, 5), wide)
        way = line[i + 1] - line[i]; way /= np.linalg.norm(way)
        one = np.cross(way, [1, 0, 0]); one /= np.linalg.norm(one); two = np.cross(way, one)
        points = [line[i] + (one * math.cos(t) + two * math.sin(t)) * w * 0.97 for t in np.linspace(0, 2 * math.pi, 15)]
        for a, b in zip(points, points[1:]):
            c.limb(a, b, w * 0.15, w * 0.15, 0.006)
    c.tube([(0.05, -0.08, 0.27), (0.07, -0.02, 0.38), (0.075, 0.08, 0.47)], [0.03, 0.02, 0.003], 0.01, 5)


def angel(step):
    c = Clay(step, LOW, HIGH)
    c.tube([(-1.85, 0.3, -0.8), (-1.82, 0.28, 0.0), (-1.72, 0.22, 0.55), (-1.56, 0.14, 0.95)], [0.4, 0.27, 0.27, 0.2], 0.08)
    c.limb((-1.5, 0.1, 0.95), (-1.32, -0.02, 1.25), 0.13, 0.1, 0.06)
    # The robe falls from the shoulders and spreads over the plinth.
    shoulders = [(-2.08, 0.4, 0.92), (-2.0, 0.02, 0.98), (-1.78, -0.2, 0.97), (-1.5, -0.2, 0.86), (-1.36, -0.05, 0.72)]
    waist = [(-2.14, 0.3, 0.05), (-2.05, -0.1, 0.02), (-1.84, -0.26, 0.0), (-1.6, -0.2, 0.02), (-1.46, 0.0, 0.06)]
    floor = [(-2.7, 0.3, -1.2), (-2.62, -0.35, -1.2), (-2.15, -0.85, -1.2), (-1.5, -1.02, -1.2), (-0.75, -0.85, -1.2)]
    drape(c, shoulders, waist, 10, 0.07, (0, -0.03, 0), 3)
    drape(c, waist, floor, 11, 0.2, (-0.02, -0.1, 0.05), 4)
    for i in range(3):          # a cord around the waist
        c.tube([V(p) + V([0, -0.05, 0.05 - 0.045 * i]) for p in waist], [0.026] * 3, 0.006, 8)
    c.tube([(-1.62, -0.29, 0.02), (-1.6, -0.42, -0.3), (-1.66, -0.55, -0.62)], [0.03, 0.026, 0.026], 0.008, 8)
    c.blob((-1.66, -0.56, -0.66), (0.045, 0.045, 0.06), k=0.01)
    # The near arm, in a wide sleeve, cradles the globe from below.
    sleeve(c, [(-1.76, -0.14, 0.95), (-2.0, -0.5, 0.42), (-1.84, -0.8, 0.0)], [0.19, 0.22, 0.2], 8, 0.26, 1.4, 5)
    sleeve(c, [(-1.92, -0.66, 0.14), (-1.65, -0.93, -0.1), (-1.28, -0.99, -0.3)], [0.19, 0.19, 0.15], 8, 0.26, 1.4, 6)
    drape(c, [(-2.0, -0.7, 0.2), (-1.75, -0.98, -0.12), (-1.5, -1.08, -0.3), (-1.2, -1.04, -0.38)],
          [(-2.1, -0.85, -0.7), (-1.95, -1.02, -0.92), (-1.66, -1.12, -0.95), (-1.3, -1.08, -0.72)], 8, 0.13, (0, -0.02, 0), 7)
    c.tube([(-1.4, -0.97, -0.27), (-1.05, -0.92, -0.42), (-0.86, -0.82, -0.5)], [0.07, 0.055, 0.05], 0.02)
    c.blob(on_globe(-44, -30, 1.08), (0.125, 0.045, 0.09), (0, 10, -42), k=0.04)
    for up0, up1, end in ((-26, -21, -20), (-29, -26, -15), (-33, -32, -16), (-37, -38, -21)):
        bony_finger(c, [on_globe(-40, up0, 1.09), on_globe(-31, up1 - 1, 1.11), on_globe(end, up1 + 1, 1.035)], None, 0.052)
    bony_finger(c, [on_globe(-47, -24, 1.09), on_globe(-42, -14, 1.11), on_globe(-35, -9, 1.035)], None, 0.054)
    # The far hand lies on top.
    sleeve(c, [(-1.45, 0.3, 0.92), (-1.08, 0.5, 1.12), (-0.74, 0.36, 1.25)], [0.18, 0.18, 0.13], 8, 0.26, 1.4, 8)
    drape(c, [(-1.25, 0.32, 1.05), (-0.95, 0.32, 1.14), (-0.66, 0.22, 1.22)], [(-1.25, 0.25, 0.4), (-1.0, 0.2, 0.36), (-0.82, 0.14, 0.62)], 4, 0.07, (0, -0.02, 0), 9)
    c.tube([(-0.82, 0.38, 1.23), (-0.58, 0.22, 1.2), (-0.38, 0.03, 1.1)], [0.065, 0.055, 0.045], 0.02)
    c.blob((-0.33, -0.05, 1.045), (0.105, 0.1, 0.045), (22, 16, 0), k=0.035)
    for across, up in ((-58, 56), (-40, 50), (-20, 49), (4, 54)):
        bony_finger(c, [on_globe(-38 + (across + 38) * 0.5, 69, 1.08), on_globe(across, 62, 1.1), on_globe(across, up, 1.035)], None, 0.052)
    # Wings: one hangs behind the shoulder at the edge of the screen, the other is raised behind the hood.
    feathers(c, [(-1.85, 0.5, 0.8), (-2.02, 0.62, 1.4), (-2.2, 0.62, 1.95), (-2.42, 0.55, 2.1), (-2.6, 0.5, 1.9)],
             (272, 262, 250, 240), (0.8, 1.6, 2.2, 1.9), 12)
    feathers(c, [(-1.6, 0.75, 0.95), (-1.55, 0.92, 1.5), (-1.3, 0.95, 1.86), (-1.05, 0.95, 1.98)],
             (282, 308, 336, 372), (0.55, 0.85, 1.25, 1.2), 14)
    head = Clay(step * 0.6, (-0.08, -0.55, -0.75), (0.55, 0.65, 0.6))
    angel_head(head)
    return [("figure", joined([c.mesh(wear=0.35), turned(head.mesh(True, wear=0.1), (20, 0, 30), (-1.3, -0.2, 1.42), 1.08)]))]


def feathers(c, bone, way, length, count):
    """A wing with three rows of feathers. way: their angles along the bone, where 0 is right and 90 up."""
    c.tube(bone, [0.09, 0.09, 0.08, 0.05], 0.02, 12)
    line = curve(bone, 14)
    for row, (number, size, wide, y) in enumerate(((count, 1.0, 0.078, 0.0), (count + 1, 0.64, 0.074, -0.055), (count + 2, 0.4, 0.062, -0.1), (count + 4, 0.22, 0.05, -0.135))):
        for i in range(number):
            t = min((i + 0.5 * (row % 2)) / (number - 1), 1.0)
            at = lambda values: np.interp(t, np.linspace(0, 1, len(values)), values)
            root = line[int(t ** 0.8 * (len(line) - 1))] + V([0, y - 0.007 * (i % 2), 0.0])
            angle = math.radians(at(way))
            go, side = V([math.cos(angle), 0, math.sin(angle)]), V([-math.sin(angle), 0, math.cos(angle)])
            long = at(length) * size * (1 + 0.06 * math.sin(i * 2.4 + row))
            bend = side * long * 0.09
            path = curve([root, root + go * long * 0.45 + bend, root + go * long * 0.8 + bend * 0.7, root + go * long], 5)
            for m in np.linspace(-1, 1, 9):         # the vane: barbs that end in a point, lower at the sides
                shape = np.interp(np.linspace(0, 1, len(path)), [0, 0.25, 0.7, 0.9, 1], [0.35, 0.9, 1.0, 0.6, 0.0]) * wide
                edge = path + side * (m * shape)[:, None] + V([0, 1, 0]) * (0.028 * m * m + 0.012 * m)
                for a, b in zip(edge, edge[1:]):
                    c.limb(a, b, 0.019, 0.019, 0.006)
            for a, b in zip(path, path[1:]):
                c.limb(a + V([0, -0.012, 0]), b + V([0, -0.012, 0]), 0.014, 0.011, 0.004)
    for i in range(2, len(line) - 1, 3):        # down on the bone
        go = line[i + 1] - line[i - 1]; go = go / np.linalg.norm(go)
        c.blob(line[i] + V([0, -0.085, 0.0]), (0.035, 0.018, 0.085), aim(go), k=0.004)


def angel_head(c):
    """A bowed, mourning face deep in a heavy hood."""
    c.blob((0, 0.0, 0.04), (0.165, 0.2, 0.215), k=0.04)
    c.blob((0, -0.075, -0.085), (0.118, 0.125, 0.15), k=0.06)
    c.blob((0, -0.16, -0.2), (0.045, 0.042, 0.036), k=0.04)
    c.limb((0, 0.05, -0.18), (0, 0.14, -0.5), 0.09, 0.1, 0.05)
    c.blob((0.1, -0.115, -0.05), (0.038, 0.045, 0.035), k=0.04)
    c.blob((0.074, -0.215, 0.022), (0.05, 0.046, 0.034), (0, 6, 16), k=0.018, cut=True)
    c.blob((0.074, -0.158, 0.016), (0.037, 0.028, 0.025), k=0.005)
    c.tube([(0.038, -0.188, 0.003), (0.075, -0.19, -0.01), (0.112, -0.158, 0.003)], [0.005, 0.007, 0.004], 0.003, 5)
    c.tube([(0.02, -0.198, 0.062), (0.068, -0.198, 0.08), (0.128, -0.148, 0.056)], [0.013, 0.014, 0.008], 0.012, 5)
    c.tube([(0, -0.19, 0.07), (0, -0.222, 0.0), (0, -0.253, -0.062)], [0.015, 0.014, 0.019], 0.014, 5)
    c.blob((0.018, -0.226, -0.068), (0.013, 0.018, 0.011), k=0.01)
    c.tube([(0, -0.216, -0.113), (0.02, -0.213, -0.109), (0.044, -0.19, -0.121)], [0.011, 0.01, 0.004], 0.005, 5)
    c.tube([(0, -0.21, -0.138), (0.018, -0.207, -0.137), (0.038, -0.19, -0.127)], [0.014, 0.011, 0.004], 0.005, 5)
    for i in range(5):          # hair along the face
        t = i / 4
        c.tube([(0.02, -0.12 + 0.05 * t, 0.235), (0.13 + 0.03 * t, -0.11 + 0.06 * t, 0.14), (0.168 + 0.03 * t, -0.05 + 0.07 * t, -0.04),
                (0.16 + 0.03 * t, -0.06 + 0.07 * t, -0.22), (0.18 + 0.02 * (i % 2), -0.08 + 0.06 * t, -0.42)],
               [0.018, 0.026, 0.026, 0.022, 0.006], 0.006, 7)
    # The hood: one heavy cloth from the brow to the shoulders, with a turned edge.
    front = [V(p) for p in ((0.0, -0.2, 0.35), (0.15, -0.21, 0.29), (0.25, -0.17, 0.08), (0.255, -0.11, -0.2), (0.3, -0.16, -0.52))]
    back = [V(p) for p in ((0.0, 0.3, 0.33), (0.18, 0.31, 0.26), (0.28, 0.3, 0.03), (0.33, 0.28, -0.24), (0.42, 0.24, -0.56))]
    rows = 44
    for i in range(rows):
        t = i / (rows - 1)
        path = curve([a + (b - a) * t + V([0.05, 0, 0.09]) * math.sin(math.pi * t) for a, b in zip(front, back)], 6)
        s = np.linspace(0, 1, len(path))
        deep = 0.05 * fold(math.pi * 4 * t + 1.3 * s + 0.4) * (0.25 + s) * (0.4 + 0.6 * math.sin(math.pi * min(1, t * 1.5 + 0.1)))
        path = path + np.stack([deep, 0 * s, deep * 0.4], -1)
        for a, b in zip(path, path[1:]):
            c.limb(a, b, 0.024, 0.026, 0.012)
    c.tube(front, [0.036, 0.034, 0.034, 0.034, 0.04], 0.012, 9)
