"""The demon and the angel that hold the globes, for make_bottom_bar.py.

Both are made at the left of a globe of radius 1 around the origin, turned towards it.
The angel is flipped afterwards. Heads are made facing the viewer, then turned.
"""
import math
import numpy as np
from clay import Clay, V, aim, curve, on_globe, rotation

LOW, HIGH = (-2.72, -1.6, -1.3), (1.35, 1.35, 2.62)
WEAR = {"skin": 0.45, "wing": 0.5, "horn": 0.25, "gold": 0.12, "marble": 0.12, "robe": 0.2, "feather": 0.15, "hair": 0.1}
SCALES = {"skin": 0.024}


class Parts:
    """One lump of clay for every material."""

    def __init__(self, step, low=LOW, high=HIGH):
        self.make = lambda: Clay(step, low, high)
        self.clays = {}

    def __getattr__(self, look):
        return self.clays.setdefault(look, self.make())

    def meshes(self, mirror=False, turn=None, at=(0, 0, 0), size=1.0):
        out = []
        for look, clay in self.clays.items():
            v, f = clay.mesh(mirror, WEAR[look], SCALES.get(look, 0) * (0.6 if mirror else 1), 0.055 if mirror else 0.09)
            if len(v):
                out.append((look, ((v * size) @ (rotation(turn).T if turn else np.eye(3)) + V(at), f)))
        return out


def ring(clay, middle, way, radius, thick, bumps=0, bump=0.0, squash=1.0, steps=26):
    """A band around a limb that points along `way`, with beads or spikes on it."""
    way = V(way, float) / np.linalg.norm(way)
    one = np.cross(way, [0.2, 1, 0.1]); one /= np.linalg.norm(one)
    two = np.cross(way, one) * squash
    points = [V(middle) + (one * math.cos(t) + two * math.sin(t)) * radius for t in np.linspace(0, 2 * math.pi, steps + 1)]
    for a, b in zip(points, points[1:]):
        clay.limb(a, b, thick, thick, 0.01)
    for t in np.arange(bumps) * 2 * math.pi / max(bumps, 1):
        out = one * math.cos(t) + two * math.sin(t)
        clay.limb(V(middle) + out * radius, V(middle) + out * (radius + bump), thick * 1.1, 0.006 if bump > 0.05 else thick, 0.01)


def muscle(clay, a, b, width, k=0.05):
    a, b = V(a, float), V(b, float)
    clay.blob((a + b) / 2, (width, width, np.linalg.norm(b - a) / 2), aim(b - a), k=k)


def demon(step):
    p = Parts(step)
    skin, horn, gold, wing = p.skin, p.horn, p.gold, p.wing
    # Crouching body: haunch, arched back, deep chest and neck.
    skin.tube([(-1.62, 0.35, -0.7), (-2.0, 0.38, -0.1), (-1.95, 0.35, 0.55), (-1.55, 0.2, 1.0), (-1.2, -0.05, 1.32)], [0.42, 0.37, 0.42, 0.36, 0.24], 0.1)
    skin.blob((-1.5, 0.05, 0.62), (0.42, 0.44, 0.44), k=0.12)
    muscle(skin, (-1.72, -0.22, 0.85), (-1.22, -0.32, 0.55), 0.17)
    for i in range(5):          # ribs
        z = 0.42 - i * 0.13
        skin.tube([(-2.12 + 0.02 * i, 0.02, z + 0.12), (-1.8, -0.17 + 0.03 * i, z), (-1.42, -0.2 + 0.05 * i, z - 0.08)], [0.03, 0.045, 0.03], 0.035, 5)
    for i in range(3):          # belly
        skin.blob((-1.32, -0.02, 0.1 - i * 0.17), (0.14, 0.2, 0.08), k=0.05)
    spine = curve([(-1.95, 0.35, -0.72), (-2.36, 0.36, -0.1), (-2.33, 0.33, 0.55), (-1.98, 0.22, 1.12), (-1.5, 0.05, 1.5)], 5)
    for i, s in enumerate(spine[1:-1]):
        out = s - V([-1.35, 0.3, 0.25]); out /= np.linalg.norm(out)
        long = 0.17 + 0.09 * math.sin(i / 18 * math.pi)
        horn.tube([s - out * 0.06, s + out * long * 0.6, s + out * long + V([0, 0, 0.07])], [0.06, 0.035, 0.005], 0.02, 4)
    # The near leg, folded, with a clawed foot.
    skin.tube([(-1.75, 0.0, -0.62), (-1.45, -0.55, -0.36), (-1.2, -0.85, -0.42)], [0.36, 0.29, 0.17], 0.1)
    muscle(skin, (-1.8, -0.25, -0.5), (-1.25, -0.8, -0.36), 0.2)
    skin.tube([(-1.2, -0.85, -0.42), (-1.5, -0.8, -0.72), (-1.72, -0.72, -0.98)], [0.17, 0.15, 0.09], 0.06)
    skin.limb((-1.72, -0.72, -1.0), (-1.38, -0.92, -1.06), 0.1, 0.11, 0.05)
    horn.limb((-1.14, -0.92, -0.38), (-0.98, -1.08, -0.18), 0.075, 0.006, 0.03)
    for x, y in ((-1.02, -0.86), (-0.98, -1.03), (-1.08, -1.2), (-1.3, -1.28)):
        skin.tube([(-1.4, -0.92, -1.05), ((x - 1.4) / 2, (y - 0.92) / 2, -0.95), (x, y, -1.07)], [0.085, 0.075, 0.058], 0.03, 5)
        horn.tube([(x - 0.02, y, -1.05), (x + 0.09, y - 0.03, -1.03), (x + 0.2, y - 0.05, -1.15)], [0.052, 0.04, 0.005], 0.01, 5)
    # The near arm comes round the front of the globe.
    skin.blob((-1.62, -0.28, 0.88), (0.3, 0.28, 0.3), k=0.1)
    skin.tube([(-1.65, -0.3, 0.8), (-1.84, -0.66, 0.42), (-1.78, -0.9, 0.05)], [0.21, 0.2, 0.14], 0.08)
    muscle(skin, (-1.62, -0.45, 0.72), (-1.74, -0.92, 0.2), 0.14)
    skin.tube([(-1.78, -0.9, 0.05), (-1.45, -1.02, -0.02), (-1.08, -0.86, 0.0)], [0.15, 0.17, 0.1], 0.06)
    muscle(skin, (-1.72, -1.0, 0.12), (-1.25, -1.02, 0.05), 0.09)
    horn.tube([(-1.84, -0.92, 0.0), (-2.02, -1.0, -0.06), (-2.16, -1.0, 0.04)], [0.08, 0.05, 0.005], 0.03, 5)
    skin.blob(on_globe(-55, 0, 1.13), (0.12, 0.19, 0.2), (0, 0, -35), k=0.07)
    for up0, up1, up2, end in ((14, 27, 28, -20), (6, 12, 10, -11), (-3, -3, -8, -10), (-11, -17, -25, -17)):
        finger(skin, horn, [on_globe(-52, up0, 1.14), on_globe(-39, up1, 1.21), on_globe(end - 12, up2 + 1, 1.09)], on_globe(end, up2 - 3, 1.0), 0.082)
    finger(skin, horn, [on_globe(-58, 12, 1.12), on_globe(-55, 32, 1.17), on_globe(-45, 43, 1.08)], on_globe(-33, 46, 1.0), 0.082)
    # The far arm reaches over the top, with the claws hanging down in front.
    skin.tube([(-1.3, 0.45, 0.95), (-0.92, 0.62, 1.42), (-0.62, 0.5, 1.5)], [0.23, 0.19, 0.15], 0.08)
    skin.tube([(-0.62, 0.5, 1.5), (-0.25, 0.25, 1.36), (0.02, 0.0, 1.2)], [0.15, 0.15, 0.1], 0.06)
    horn.tube([(-0.68, 0.52, 1.56), (-0.66, 0.55, 1.75), (-0.55, 0.55, 1.88)], [0.075, 0.045, 0.005], 0.03, 5)
    skin.blob((0.07, -0.1, 1.13), (0.2, 0.18, 0.1), (20, 10, 0), k=0.06)
    for across, up in ((-24, 44), (-3, 36), (20, 36), (44, 44)):
        finger(skin, horn, [on_globe(across * 0.6, 74, 1.13), on_globe(across, 61, 1.2), on_globe(across * 1.1, up + 11, 1.1)], on_globe(across * 1.12, up - 5, 1.0), 0.08)
    # Gold: a spiked shoulder guard, cuffs, and a belt with a skull.
    for i, (r, z) in enumerate(((0.35, 0.0), (0.33, 0.12), (0.25, 0.23))):
        ring(gold, V([-1.64, -0.3, 0.86]) + V([-0.03, -0.08, 1.0]) * z, (-0.05, -0.15, 1), r, 0.042, 9 if i == 0 else 0, 0.0, steps=30)
    gold.blob((-1.65, -0.33, 1.08), (0.27, 0.26, 0.13), k=0.03)
    for x, y, z, tx, ty, tz in ((-1.82, -0.42, 1.12, -2.06, -0.56, 1.4), (-1.63, -0.42, 1.18, -1.68, -0.56, 1.52)):
        horn.tube([(x, y, z), ((x + tx) / 2 - 0.03, (y + ty) / 2, (z + tz) / 2), (tx, ty, tz)], [0.075, 0.05, 0.006], 0.01, 6)
        ring(gold, (x, y, z + 0.03), (tx - x, ty - y, tz - z), 0.075, 0.02)
    for t, extra in ((0.0, 0.0), (0.09, 0.022), (0.18, 0.0)):
        ring(gold, V([-1.4, -1.0, -0.01]) + V([1, 0.3, 0.05]) * t, (1, 0.35, 0.05), 0.165 - t * 0.15 + extra, 0.024, 8 if extra else 0, 0.03)
        ring(gold, V([-0.36, 0.34, 1.42]) + V([1, -0.75, -0.42]) * t, (1, -0.75, -0.42), 0.155 - t * 0.1 + extra, 0.024, 8 if extra else 0, 0.03)
    ring(gold, (-1.6, -0.72, -0.84), (-0.7, 0.25, -0.9), 0.14, 0.03, 7, 0.03)
    # Wings.
    demon_wing(p, [(-1.75, 0.55, 0.85), (-1.98, 0.75, 1.45), (-2.2, 0.72, 2.02)],
               [(-2.6, 0.62, 1.7), (-2.66, 0.66, 1.05), (-2.62, 0.7, 0.35), (-2.45, 0.7, -0.35)], (-2.0, 0.6, 0.2), V([-0.13, 0, 0.12]))
    demon_wing(p, [(-1.35, 0.75, 1.0), (-0.95, 0.95, 1.66), (-0.4, 0.95, 2.1)],
               [(0.36, 0.9, 2.16), (0.78, 0.95, 1.8), (0.98, 1.0, 1.28), (0.9, 1.0, 0.7)], (-0.6, 0.9, 0.7), V([0.08, 0, 0.13]))
    head = Parts(step * 0.62, (-0.08, -0.85, -0.75), (1.05, 0.5, 1.15))
    demon_head(head)
    turn, at, size = (6, 0, 40), V([-1.02, -0.42, 1.4]), 0.98
    glows = [((rotation(turn) @ V([x, -0.262, 0.06])) * size + at, 0.036, (1.0, 0.22, 0.03), 9) for x in (-0.155, 0.155)]
    return p.meshes() + head.meshes(True, turn, at, size), glows


def finger(skin, horn, points, claw, width):
    skin.tube(points, [width, width * 0.92, width * 0.68], 0.025, 6)
    skin.blob(points[1], (width * 1.18,) * 3, k=0.02)
    end, way = V(points[-1]), V(points[-1]) - V(points[-2])
    middle = (end + V(claw)) / 2 + V([0, -0.05, 0.02])
    horn.tube([end - way * 0.1, middle, claw], [width * 0.66, width * 0.5, 0.006], 0.008, 7)


def demon_wing(p, arm, tips, root, bend):
    p.skin.tube(arm, [0.13, 0.095, 0.075], 0.05)
    wrist = V(arm[-1])
    p.horn.tube([wrist, wrist + V([0.02, -0.06, 0.14]), wrist + V([0.1, -0.08, 0.26])], [0.055, 0.035, 0.005], 0.02, 5)
    bones = [[wrist, (wrist + V(t)) / 2 + bend * (1 - 0.2 * i), t] for i, t in enumerate(tips)]
    for bone in bones:
        p.skin.tube(bone, [0.055, 0.04, 0.016], 0.02, 10)
        p.horn.limb(bone[-1], V(bone[-1]) + (V(bone[-1]) - V(bone[1])) * 0.22, 0.022, 0.004, 0.01)
    bones.append([wrist, (V(arm[1]) + V(root)) / 2, root])
    for one, two in zip(bones, bones[1:]):
        p.wing.sheet(one, two, 0.017, 0.02, 90, (0, 0.06, 0.02))
        for t in (0.3, 0.55, 0.78):         # veins
            a, b = curve(one, 10), curve(two, 10)
            i = int(t * (len(a) - 1))
            p.wing.tube([a[i], (a[i] + b[min(i + 2, len(b) - 1)]) / 2 + V([0, 0.03, 0.02]), b[min(i + 3, len(b) - 1)]], [0.026, 0.02, 0.012], 0.02, 5)


def demon_head(p):
    skin, horn, gold = p.skin, p.horn, p.gold
    skin.blob((0, 0.08, 0.1), (0.31, 0.36, 0.32), k=0.1)
    skin.limb((0, 0.2, 0.0), (0, 0.4, -0.2), 0.25, 0.28, 0.1)
    skin.blob((0, -0.24, -0.1), (0.165, 0.25, 0.145), (14, 0, 0), k=0.09)      # muzzle
    skin.blob((0.21, -0.13, -0.05), (0.12, 0.15, 0.075), (0, -28, -22), k=0.05)  # cheekbone
    skin.blob((0.16, -0.29, 0.065), (0.1, 0.11, 0.055), (0, -24, 0), k=0.025, cut=True)
    skin.limb((0.025, -0.36, 0.065), (0.31, -0.17, 0.24), 0.052, 0.055, 0.035)   # brow
    skin.limb((0.05, -0.34, 0.135), (0.27, -0.14, 0.3), 0.028, 0.03, 0.025)
    skin.limb((0, -0.3, 0.12), (0, -0.47, -0.05), 0.04, 0.055, 0.04)
    skin.blob((0.06, -0.47, -0.06), (0.05, 0.05, 0.035), k=0.03)
    skin.blob((0.05, -0.52, -0.065), (0.02, 0.035, 0.024), k=0.012, cut=True)
    for i in range(3):          # snarling folds on the muzzle
        skin.tube([(0.03, -0.43 + 0.05 * i, 0.03 + 0.012 * i), (0.1, -0.37 + 0.05 * i, 0.0), (0.16, -0.31 + 0.05 * i, -0.06)], [0.012, 0.018, 0.01], 0.015, 4)
    skin.blob((0, -0.32, -0.27), (0.155, 0.27, 0.09), (8, 0, 0), k=0.025, cut=True)      # mouth
    skin.tube([(0.24, 0.0, -0.14), (0.205, -0.2, -0.36), (0.09, -0.4, -0.42), (0, -0.43, -0.42)], [0.09, 0.075, 0.062, 0.06], 0.04)
    skin.limb((0.18, -0.12, -0.3), (0.21, -0.04, -0.12), 0.05, 0.05, 0.04)
    skin.tube([(0, -0.1, -0.33), (0, -0.33, -0.34), (0, -0.5, -0.36)], [0.07, 0.06, 0.03], 0.02, 5)       # tongue
    for x, y, long in ((0.028, -0.47, 0.085), (0.075, -0.45, 0.075), (0.115, -0.41, 0.19), (0.14, -0.34, 0.08), (0.15, -0.28, 0.07)):
        horn.limb((x, y, -0.17), (x, y - 0.015, -0.18 - long), 0.022 + long * 0.08, 0.004, 0.004)
        horn.limb((x, y + 0.02, -0.39), (x, y, -0.375 + long * 0.75), 0.02 + long * 0.06, 0.004, 0.004)
    for x, y, z, long in ((0, -0.47, -0.45, 0.2), (0.075, -0.44, -0.44, 0.16), (0.14, -0.35, -0.41, 0.14), (0.19, -0.23, -0.35, 0.12)):
        horn.tube([(x, y, z), (x * 1.1, y - 0.03, z - long * 0.6), (x * 1.15, y - 0.01, z - long)], [0.042, 0.028, 0.004], 0.01, 5)
    for y, z, long in ((-0.12, 0.05, 0.17), (0.0, -0.08, 0.15)):       # spikes on the cheek
        horn.tube([(0.29, y, z - 0.06), (0.36, y + 0.06, z - 0.06), (0.36 + long * 0.6, y + 0.15, z)], [0.045, 0.03, 0.004], 0.01, 5)
    skin.tube([(0.28, 0.08, 0.08), (0.42, 0.13, 0.14), (0.56, 0.2, 0.27)], [0.065, 0.055, 0.008], 0.04)         # ear
    curl = [(0.18, 0.0, 0.3), (0.46, 0.08, 0.48), (0.68, 0.1, 0.78), (0.56, 0.0, 1.06)]
    horn.tube(curl, [0.135, 0.115, 0.07, 0.006], 0.03, 12)
    line = curve(curl, 12)
    for i in range(1, 30, 2):       # rings that grow on the horn
        w = np.interp(i / 36, [0, 0.33, 0.66, 1], [0.135, 0.115, 0.07, 0.006])
        ring(horn, line[i], line[i + 1] - line[i], w * 0.98, w * 0.17, steps=18)
    for i in (7, 9, 20):            # and gold bands
        w = np.interp(i / 36, [0, 0.33, 0.66, 1], [0.135, 0.115, 0.07, 0.006])
        ring(gold, line[i], line[i + 1] - line[i], w * 1.08, 0.022, steps=22)
    small = [(0.07, -0.14, 0.36), (0.12, -0.12, 0.52), (0.1, -0.16, 0.66)]
    horn.tube(small, [0.05, 0.032, 0.004], 0.02, 6)
    gold.blob((0, -0.27, 0.27), (0.045, 0.03, 0.06), k=0.01)
    gold.tube([(0, -0.27, 0.27), (0.13, -0.23, 0.315), (0.25, -0.1, 0.33)], [0.02, 0.018, 0.018], 0.01, 6)


def angel(step):
    p = Parts(step)
    marble, robe, gold = p.marble, p.robe, p.gold
    # Kneeling body: hips, narrow waist, chest, shoulders and neck.
    robe.tube([(-1.72, 0.3, -0.55), (-1.72, 0.28, -0.1), (-1.68, 0.22, 0.2)], [0.42, 0.29, 0.215], 0.08)
    robe.tube([(-1.68, 0.22, 0.2), (-1.62, 0.16, 0.5), (-1.55, 0.12, 0.74)], [0.215, 0.25, 0.24], 0.08)
    robe.blob((-1.52, 0.0, 0.6), (0.18, 0.17, 0.19), k=0.14)
    marble.limb((-1.72, 0.0, 0.86), (-1.32, 0.3, 0.86), 0.14, 0.13, 0.1)
    marble.tube([(-1.54, 0.12, 0.8), (-1.46, 0.08, 1.0), (-1.38, 0.02, 1.2)], [0.18, 0.105, 0.1], 0.08)
    # The skirt, in deep folds that spread over the rock and under the globe.
    robe.limb((-1.72, 0.25, -0.5), (-1.65, 0.15, -1.15), 0.42, 0.72, 0.1)
    rng = np.random.default_rng(8)
    for i, a in enumerate(np.linspace(-200, 60, 25)):
        r = math.radians(a)
        way = V([math.cos(r), math.sin(r), 0])
        hip = V([-1.72, 0.26, -0.3 - 0.05 * rng.random()]) + way * V([0.36, 0.36, 0])
        knee = V([-1.62, 0.12, -0.72]) + way * V([0.72, 0.68, 0])
        foot = V([-1.55, 0.0, -1.16]) + way * V([0.98 + 0.08 * rng.random(), 0.95, 0])
        robe.tube([hip, knee + V([0, 0, 0.06 * rng.random()]), foot], [0.035, 0.06 + 0.045 * (i % 2), 0.09 + 0.04 * (i % 2)], 0.025, 7)
        gold.limb(foot + way * 0.1 + V([0, 0, 0.0]), foot + way * 0.1 + V([-way[1], way[0], 0]) * 0.13, 0.03, 0.03, 0.01)
    robe.tube([(-1.72, -0.12, -0.42), (-1.3, -0.62, -0.5), (-1.05, -0.82, -0.62)], [0.26, 0.24, 0.18], 0.1)       # the knee
    for i in range(5):          # cloth hanging from the knee
        robe.tube([(-1.5 + 0.1 * i, -0.62 - 0.07 * i, -0.44 - 0.03 * i), (-1.42 + 0.1 * i, -0.86 - 0.05 * i, -0.75), (-1.45 + 0.14 * i, -1.0 - 0.03 * i, -1.14)], [0.04, 0.07, 0.085], 0.05, 6)
    for i in range(8):          # and under the globe
        y = -0.72 - 0.05 * i
        robe.tube([(-1.1, y, -0.85 - 0.035 * i), (-0.4, y - 0.05, -1.06 - 0.01 * i), (0.4, y + 0.05, -1.1), (1.05, y + 0.2, -1.14)], [0.07, 0.06, 0.055, 0.03], 0.04, 7)
    for i in range(9):          # pleats from the chest to the belt
        a = math.radians(-150 + i * 17)
        way = V([math.cos(a), math.sin(a), 0])
        robe.tube([V([-1.55, 0.12, 0.66]) + way * 0.21, V([-1.63, 0.18, 0.4]) + way * 0.235, V([-1.69, 0.24, 0.18]) + way * 0.215], [0.012, 0.026, 0.018], 0.02, 6)
    # The near arm cradles the globe from below.
    marble.blob((-1.72, -0.12, 0.82), (0.16, 0.16, 0.17), k=0.08)
    marble.tube([(-1.73, -0.14, 0.78), (-1.86, -0.45, 0.42), (-1.76, -0.72, 0.06)], [0.135, 0.12, 0.095], 0.06)
    marble.tube([(-1.76, -0.72, 0.06), (-1.42, -0.96, -0.2), (-1.04, -0.92, -0.42), (-0.8, -0.8, -0.52)], [0.1, 0.105, 0.07, 0.062], 0.05)
    marble.blob(on_globe(-42, -28, 1.1), (0.17, 0.07, 0.115), (0, 8, -40), k=0.06)
    for up0, up1, end in ((-23, -16, -17), (-27, -22, -12), (-31, -28, -13), (-35, -34, -19)):
        slender(marble, [on_globe(-39, up0, 1.1), on_globe(-28, up1 - 2, 1.12), on_globe(end, up1 + 1, 1.045)])
    slender(marble, [on_globe(-47, -24, 1.1), on_globe(-42, -14, 1.12), on_globe(-33, -8, 1.045)])
    # The far hand rests on top.
    marble.tube([(-1.32, 0.32, 0.82), (-1.0, 0.5, 1.0), (-0.72, 0.42, 1.16)], [0.13, 0.11, 0.092], 0.06)
    marble.tube([(-0.72, 0.42, 1.16), (-0.42, 0.2, 1.22), (-0.14, -0.05, 1.12)], [0.095, 0.092, 0.062], 0.05)
    marble.blob((-0.05, -0.16, 1.07), (0.13, 0.13, 0.065), (18, 8, 0), k=0.05)
    for across, up in ((-26, 54), (-8, 49), (10, 49), (28, 54)):
        slender(marble, [on_globe(across * 0.5, 74, 1.09), on_globe(across, 63, 1.12), on_globe(across * 1.05, up, 1.045)])
    # Gold: shoulder guard, bracers, belt, collar and breastplate lines.
    for i in range(4):          # overlapping plates, each with a beaded edge
        middle, size = V([-1.735, -0.13, 0.95]) + V([-0.035, -0.07, -0.085]) * i, 0.175 + 0.012 * i
        gold.blob(middle, (size, size, 0.1), (28, -14, 0), k=0.004)
        ring(gold, middle + V([-0.01, -0.02, -0.03]), (-0.25, -0.5, 0.9), size * 0.99, 0.017, 16, 0.012, steps=26)
    gold.tube([(-1.7, -0.1, 1.04), (-1.74, -0.12, 1.14), (-1.82, -0.13, 1.2)], [0.05, 0.03, 0.005], 0.02, 5)
    for i in range(3):          # breastplate
        gold.tube([(-1.72 + 0.03 * i, -0.13, 0.78 - 0.09 * i), (-1.55, -0.2 + 0.012 * i, 0.7 - 0.1 * i), (-1.35 - 0.02 * i, -0.08, 0.76 - 0.09 * i)], [0.013, 0.018, 0.013], 0.008, 6)
    for t in np.linspace(0, 0.24, 5):
        ring(gold, V([-1.42, -0.95, -0.2]) + V([1, 0.06, -0.52]) * t, (1, 0.06, -0.52), 0.104 - t * 0.1 + (0.012 if t in (0, 0.24) else 0), 0.02, steps=20)
        ring(gold, V([-0.55, 0.3, 1.2]) + V([1, -0.85, -0.2]) * t, (1, -0.85, -0.2), 0.097 - t * 0.08, 0.02, steps=20)
    for i, z in enumerate((0.1, 0.17)):
        ring(gold, (-1.69, 0.24, z), (0.1, -0.1, 1), 0.235, 0.024, 12 * i, 0.02, steps=30)
    gold.blob((-1.55, 0.02, 0.13), (0.07, 0.05, 0.07), k=0.01)
    gold.tube([(-1.56, 0.0, 0.1), (-1.5, -0.2, -0.3), (-1.42, -0.52, -0.55)], [0.035, 0.035, 0.03], 0.01, 8)
    ring(gold, (-1.5, 0.1, 0.92), (0.25, -0.15, 1), 0.155, 0.022, 11, 0.03, steps=26)
    # Wings: one folds down behind the back, the other arches over the globe.
    angel_wing(p, [(-1.72, 0.5, 0.75), (-1.95, 0.72, 1.45), (-2.1, 0.72, 2.02), (-2.38, 0.62, 2.06), (-2.5, 0.58, 1.68)],
               lambda t: V([np.interp(t, [0, 0.5, 1], [0.16, 0.03, -0.05]), 0, -1.0]), lambda t: np.interp(t, [0, 0.35, 0.7, 1], [0.9, 1.7, 2.3, 2.1]), 9)
    angel_wing(p, [(-1.4, 0.75, 0.85), (-1.05, 0.98, 1.55), (-0.55, 1.0, 2.06), (0.0, 0.95, 2.2), (0.42, 0.95, 2.0)],
               lambda t: V([np.interp(t, [0, 0.4, 1], [0.25, 0.42, 0.5]), 0, np.interp(t, [0, 0.4, 1], [-1.0, -0.9, -0.85])]), lambda t: np.interp(t, [0, 0.35, 0.75, 1], [0.7, 1.3, 1.42, 1.2]), 15)
    # Head with crown and halo.
    turn, at, size = (16, 0, 48), V([-1.3, -0.1, 1.42]), 1.0
    head = Parts(step * 0.55, (-0.08, -0.6, -0.6), (0.6, 0.6, 0.65))
    angel_head(head)
    for i in range(16):         # hair that falls down the back and over the shoulder
        t = i / 15
        p.hair.tube([(-1.42 - 0.1 * t, 0.08 - 0.16 * t, 1.5 - 0.1 * t), (-1.68 - 0.08 * t, 0.05 - 0.2 * t, 1.18), (-1.76 - 0.03 * t, 0.12 - 0.36 * t, 0.86), (-1.94 + 0.05 * t, 0.12 - 0.36 * t, 0.5), (-1.92 - 0.06 * t + 0.05 * (i % 2), 0.1 - 0.3 * t, 0.2 + 0.1 * (i % 3))],
                    [0.04, 0.046, 0.042, 0.034, 0.005], 0.004, 9)
    halo = V([-1.42, 0.14, 1.62])
    ring(gold, halo, (0.28, -1, 0.12), 0.43, 0.026, 24, 0.085, steps=48)
    ring(gold, halo, (0.28, -1, 0.12), 0.37, 0.013, steps=48)
    return p.meshes() + head.meshes(True, turn, at, size), []


def slender(clay, points):
    clay.tube(points, [0.05, 0.043, 0.024], 0.02, 6)


def angel_wing(p, bone, way, length, count):
    """An arched bone with four rows of feathers, each lying over the next."""
    f = p.feather
    f.tube(bone, [0.1, 0.12, 0.11, 0.09, 0.05], 0.04, 12)
    line = curve(bone, 14)
    coverts(f, line, way)
    rows = ((count, 1.0, 0.085, 0.0), (count, 0.68, 0.085, -0.05), (count + 1, 0.42, 0.075, -0.1), (count + 2, 0.22, 0.062, -0.14))
    for number, size, wide, y in rows:
        for i in range(number):
            t = (i + 0.5 * (size < 0.5)) / number
            root = line[int(t * (len(line) - 1))] + V([0, y, 0])
            go = way(t); go = go / np.linalg.norm(go)
            long = length(t) * size
            side = V([go[2], 0, -go[0]])
            bow = side * long * 0.035
            turn = (0, math.degrees(math.atan2(go[0], go[2])), 0)
            f.blob(root + go * long * 0.5 + bow, (wide, 0.022, long * 0.52), turn, k=0.006)
            f.blob(root + go * long * 0.88 + bow * 0.5, (wide * 0.75, 0.024, long * 0.13), turn, k=0.01)
            f.tube([root, root + go * long * 0.5 + bow + V([0, -0.02, 0]), root + go * long + V([0, -0.01, 0])], [0.016, 0.013, 0.005], 0.006, 5)
            for j in range(3, int(long / 0.075)):       # notches between the barbs
                at = root + go * j * 0.075 + bow * (1 - abs(j * 0.075 / long - 0.5) * 2)
                f.limb(at + V([0, -0.025, 0]), at + (side * wide * 0.95 if j % 2 else -side * wide * 0.95) + go * 0.055 + V([0, -0.02, 0]), 0.006, 0.006, 0.006, cut=True)


def coverts(f, line, way):
    """Small feathers that lie over the bone itself."""
    for row in range(2):
        for i in range(1, len(line) - 1, 2):
            go = way(i / len(line)); go = go / np.linalg.norm(go)
            along = line[i + 1] - line[i - 1]; along /= np.linalg.norm(along)
            go = go * 0.75 + along * 0.6; go /= np.linalg.norm(go)
            at = line[i] + V([0, -0.115 + 0.02 * row, 0.05 - 0.09 * row])
            f.blob(at + go * 0.06, (0.048, 0.02, 0.1), (0, math.degrees(math.atan2(go[0], go[2])), 0), k=0.004)


def angel_head(p):
    """A calm face with lowered eyes, long hair and a crown."""
    face, hair, gold = p.marble, p.hair, p.gold
    face.blob((0, 0.03, 0.06), (0.2, 0.235, 0.235), k=0.06)
    face.blob((0, -0.07, -0.09), (0.148, 0.155, 0.165), k=0.07)
    face.blob((0, -0.165, -0.21), (0.062, 0.06, 0.05), k=0.05)                       # chin
    face.blob((0.105, -0.13, -0.07), (0.06, 0.06, 0.055), k=0.05)                    # cheek
    face.limb((0, 0.05, -0.2), (0, 0.12, -0.42), 0.095, 0.1, 0.06)                   # neck
    face.blob((0.083, -0.245, 0.02), (0.06, 0.05, 0.036), (0, 6, 14), k=0.03, cut=True)
    face.blob((0.083, -0.185, 0.014), (0.046, 0.034, 0.03), k=0.008)                 # eyelid
    face.tube([(0.042, -0.222, 0.002), (0.085, -0.224, -0.012), (0.128, -0.19, 0.0)], [0.006, 0.009, 0.006], 0.004, 5)
    face.tube([(0.028, -0.222, 0.062), (0.08, -0.226, 0.084), (0.145, -0.175, 0.066)], [0.012, 0.014, 0.008], 0.016, 5)
    face.limb((0, -0.215, 0.05), (0, -0.265, -0.068), 0.016, 0.022, 0.022)           # nose
    face.blob((0.02, -0.243, -0.075), (0.015, 0.02, 0.013), k=0.012)
    face.tube([(0, -0.237, -0.125), (0.022, -0.236, -0.121), (0.052, -0.212, -0.132)], [0.013, 0.013, 0.005], 0.007, 5)
    face.tube([(0, -0.232, -0.152), (0.02, -0.23, -0.151), (0.045, -0.212, -0.14)], [0.016, 0.014, 0.005], 0.007, 5)
    # Hair parted in the middle, in waves.
    hair.blob((0, 0.08, 0.1), (0.235, 0.245, 0.24), k=0.03)
    for i in range(13):
        t = i / 12
        hair.tube([(0.012, -0.14 + 0.3 * t, 0.285 - 0.02 * t), (0.165 + 0.03 * t, -0.14 + 0.28 * t, 0.215), (0.238, -0.06 + 0.24 * t, 0.03),
                   (0.2 + 0.03 * (i % 2), -0.03 + 0.22 * t, -0.16), (0.235, 0.0 + 0.2 * t, -0.33), (0.19, 0.03 + 0.2 * t, -0.52)], [0.022, 0.029, 0.029, 0.027, 0.024, 0.004], 0.003, 7)
    # Crown with points.
    for i in range(9):
        a = math.radians(-90 + i * 14)
        b = math.radians(-90 + (i + 1) * 14)
        at = lambda r, z, s=1.0: V([math.cos(r) * 0.272 * s, math.sin(r) * 0.283 * s + 0.045, z - 0.03 * math.sin(r)])
        gold.limb(at(a, 0.17), at(b, 0.17), 0.018, 0.018, 0.006)
        gold.limb(at(a, 0.205), at(b, 0.205), 0.01, 0.01, 0.004)
        if i % 2 == 0:
            gold.limb(at(a, 0.2), at(a, 0.35 if i == 0 else 0.29, 1.08), 0.02, 0.004, 0.006)
            gold.blob(at(a, 0.187, 1.05), (0.02, 0.02, 0.024), k=0.004)
