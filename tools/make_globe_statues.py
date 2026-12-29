"""Sculpts and renders the demon and the angel that hold the globes, in assets/ui.

The shapes are built from smoothly blended solids, turned into a mesh and rendered with
Blender. Needs Python with bpy (Blender), numpy, scipy, scikit-image and Pillow.
Run: python make_globe_statues.py demon | angel  [output folder] [preview]

Units: the globe is a ball of radius 1 around the origin. x is right, y is away, z is up.
Everything is made for x > 0 and mirrored.
"""
import math, os, sys
import numpy as np
from scipy.ndimage import gaussian_filter, zoom

WIDTH, HEIGHT = 226, 226        # pixels of the finished image
SCALE = 62.0                    # pixels per unit, so also the radius of the globe
CENTER = (113, 154)             # where the globe's middle is in the image
LARGER = 3                      # rendered this much larger, then shrunk
V = np.array


class Clay:
    """A distance field on a grid. Negative is inside."""

    def __init__(self, step):
        self.step = step
        self.lo, hi = V([-0.12, -1.6, -1.25]), V([1.95, 1.3, 2.5])
        self.n = np.ceil((hi - self.lo) / step).astype(int)
        self.d = np.full(self.n, 9.0, np.float32)

    def _part(self, lo, hi):
        a = np.clip(np.floor((V(lo) - self.lo) / self.step).astype(int), 0, self.n)
        b = np.clip(np.ceil((V(hi) - self.lo) / self.step).astype(int) + 1, 0, self.n)
        if (b <= a).any():
            return None, None
        s = tuple(slice(i, j) for i, j in zip(a, b))
        axes = [(self.lo[k] + np.arange(a[k], b[k]) * self.step).astype(np.float32) for k in range(3)]
        return s, np.meshgrid(*axes, indexing="ij", sparse=True)

    def _blend(self, s, new, k, cut):
        old = self.d[s]
        if cut:
            h = np.maximum(k - np.abs(-new - old), 0) / k
            self.d[s] = np.maximum(old, -new) + h * h * k / 4
        else:
            h = np.maximum(k - np.abs(new - old), 0) / k
            self.d[s] = np.minimum(old, new) - h * h * k / 4

    def limb(self, a, b, ra, rb, k=0.05, cut=False):
        """A rounded stick from a to b, with its own thickness at each end."""
        a, b = V(a, float), V(b, float)
        m = max(ra, rb) + k + 0.05
        s, g = self._part(np.minimum(a, b) - m, np.maximum(a, b) + m)
        if s is None:
            return
        ab = b - a
        p = [g[i] - a[i] for i in range(3)]
        t = np.clip(sum(p[i] * ab[i] for i in range(3)) / max(ab @ ab, 1e-9), 0, 1)
        d = np.sqrt(sum((p[i] - t * ab[i]) ** 2 for i in range(3))) - (ra + (rb - ra) * t)
        self._blend(s, d, k, cut)

    def tube(self, points, radii, k=0.04, steps=8, cut=False):
        """A smooth curve through the points."""
        c = curve(points, steps)
        r = np.interp(np.linspace(0, 1, len(c)), np.linspace(0, 1, len(radii)), radii)
        for i in range(len(c) - 1):
            self.limb(c[i], c[i + 1], r[i], r[i + 1], k if i == 0 else min(k, 0.02) + 0.005, cut)

    def blob(self, c, size, turn=(0, 0, 0), k=0.06, cut=False):
        """An egg shape, turned by degrees around x, y and z."""
        c, size = V(c, float), V(size, float)
        m = size.max() + k + 0.05
        s, g = self._part(c - m, c + m)
        if s is None:
            return
        r = rotation(turn)
        p = [g[i] - c[i] for i in range(3)]
        q = [sum(r[j, i] * p[j] for j in range(3)) for i in range(3)]
        k0 = np.sqrt(sum((q[i] / size[i]) ** 2 for i in range(3)))
        k1 = np.sqrt(sum((q[i] / size[i] ** 2) ** 2 for i in range(3)))
        self._blend(s, k0 * (k0 - 1) / np.maximum(k1, 1e-4), k, cut)

    def sheet(self, one, two, thick, k=0.02, count=40, sag=(0, 0, 0)):
        """Skin or cloth stretched between two curves."""
        one, two = resample(one, count), resample(two, count)
        for p, q in zip(one, two):
            mid = (p + q) / 2 + V(sag)
            self.limb(p, mid, thick, thick, k)
            self.limb(mid, q, thick, thick, k)

    def mesh(self):
        from skimage.measure import marching_cubes
        skip = int(round(-self.lo[0] / self.step))
        half = self.d[skip:]
        full = np.concatenate([half[:0:-1], half])
        # Pits and wear, so it looks like old carved stone.
        rng = np.random.default_rng(4)
        for cells, amount in ((16, 0.013), (45, 0.007)):
            shape = [max(2, int(cells * m / max(full.shape))) for m in full.shape]
            small = rng.normal(size=shape).astype(np.float32)
            full += zoom(small, [m / s for m, s in zip(full.shape, shape)], order=1)[:full.shape[0], :full.shape[1], :full.shape[2]] * amount
        v, f, _, _ = marching_cubes(full, 0.0)
        return v * self.step + V([-(half.shape[0] - 1) * self.step, self.lo[1], self.lo[2]]), f


def rotation(turn):
    x, y, z = np.radians(turn)
    rx = V([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
    ry = V([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    rz = V([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
    return rz @ ry @ rx


def aim(way):
    """The turn that points an egg's long side along a direction."""
    x, y, z = V(way, float) / np.linalg.norm(way)
    return (-math.degrees(math.asin(y)), math.degrees(math.atan2(x, z)), 0)


def curve(points, steps=8):
    p = V(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        for t in np.arange(steps) / steps:
            out.append(0.5 * (2 * p[i] + (p[i + 1] - p[i - 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t ** 2
                              + (3 * p[i] - p[i - 1] - 3 * p[i + 1] + p[i + 2]) * t ** 3))
    return V(out + [p[-2]])


def resample(points, count):
    c = curve(points, 10)
    along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    return np.stack([np.interp(np.linspace(0, along[-1], count), along, c[:, i]) for i in range(3)], -1)


def on_globe(across, up, out=1.0):
    """A point on the globe, from degrees to the side of and above the front."""
    a, u = math.radians(across), math.radians(up)
    return V([math.sin(a) * math.cos(u), -math.cos(a) * math.cos(u), math.sin(u)]) * out


def pedestal(c):
    """Broken rock under the globe."""
    rng = np.random.default_rng(3)
    c.blob((0, 0.1, -1.22), (1.45, 0.95, 0.24), k=0.1)
    for i in range(16):
        a = rng.uniform(-1.4, 1.5)
        c.blob((math.cos(a) * rng.uniform(0.7, 1.4), math.sin(a) * 0.85, -1.17 + rng.uniform(-0.05, 0.08)),
               rng.uniform(0.1, 0.24, 3), rng.uniform(0, 90, 3), k=0.03)


def demon(c):
    pedestal(c)
    # Trunk behind the globe, shoulders and neck.
    c.blob((0, 0.75, 0.35), (0.8, 0.5, 0.95), k=0.1)
    c.blob((0.42, 0.42, 1.02), (0.46, 0.34, 0.3), (0, 20, 0), k=0.15)
    c.blob((0.9, 0.3, 0.92), (0.33, 0.32, 0.32), k=0.12)
    c.limb((0, 0.35, 1.1), (0, -0.05, 1.32), 0.36, 0.3, 0.15)
    for z in (1.12, 0.98, 0.84):
        c.limb((0.72, 0.16, z + 0.06), (1.2, 0.12, z - 0.04), 0.03, 0.02, 0.04)
    # Spikes on the shoulders.
    for x, z, h in ((0.62, 1.2, 0.28), (0.88, 1.18, 0.34), (1.12, 1.02, 0.24)):
        c.limb((x, 0.3, z), (x + h * 0.55, 0.25, z + h), 0.075, 0.008, 0.05)
    # Arms, and hands that grip the globe.
    c.tube([(0.98, 0.25, 0.85), (1.32, 0.1, 0.5), (1.42, -0.12, 0.2)], [0.24, 0.24, 0.15], 0.1)
    c.tube([(1.42, -0.12, 0.2), (1.34, -0.45, 0.08), (1.05, -0.62, 0.12)], [0.16, 0.19, 0.12], 0.08)
    for p, q, w in (((1.0, 0.0, 0.88), (1.27, -0.06, 0.52), 0.1), ((1.18, 0.02, 0.86), (1.42, -0.02, 0.45), 0.09),
                    ((1.5, -0.2, 0.22), (1.3, -0.62, 0.12), 0.07), ((1.42, -0.3, 0.04), (1.18, -0.68, 0.03), 0.07)):
        c.blob((V(p) + V(q)) / 2, (w, w, 0.27), aim(V(q) - V(p)), k=0.05)      # muscles
    for i in range(7):          # ridged hide on the outside of the arm
        a = curve([(1.1, 0.1, 1.05), (1.5, 0.0, 0.62), (1.6, -0.12, 0.2)], 4)[i + 1]
        c.limb(a, a + V([0.1, 0.0, 0.07]), 0.05, 0.01, 0.04)
    c.limb((1.42, 0.0, 0.2), (1.66, 0.12, 0.1), 0.1, 0.01, 0.06)
    c.blob(on_globe(62, 8, 1.1), (0.13, 0.2, 0.2), (0, 0, 30), k=0.09)
    for up0, up1, up2, reach in ((24, 34, 30, 22), (13, 18, 12, 14), (2, 2, -5, 14), (-9, -14, -20, 21)):
        c.tube([on_globe(60, up0 * 0.7, 1.12), on_globe(46, up1, 1.2), on_globe(reach + 14, up2 + 2, 1.09)], [0.085, 0.08, 0.06], 0.03, 5)
        c.blob(on_globe(46, up1, 1.19), (0.09, 0.09, 0.09), k=0.03)
        c.tube([on_globe(reach + 15, up2 + 2, 1.1), on_globe(reach + 5, up2, 1.1), on_globe(reach - 3, up2 - 3, 1.0)], [0.055, 0.04, 0.006], 0.02, 5)
    # Crouched legs with clawed feet.
    c.tube([(0.6, 0.6, -0.5), (1.15, 0.2, -0.35), (1.38, -0.15, -0.42)], [0.36, 0.3, 0.2], 0.1)
    c.tube([(1.38, -0.15, -0.42), (1.3, 0.0, -0.75), (1.12, -0.2, -1.0)], [0.19, 0.16, 0.1], 0.06)
    c.limb((1.38, -0.2, -0.4), (1.52, -0.42, -0.24), 0.09, 0.008, 0.06)
    for x, y in ((0.55, -0.78), (0.78, -0.88), (1.02, -0.85), (1.28, -0.7)):
        c.tube([(1.1, -0.25, -1.0), ((1.1 + x) / 2, (y - 0.25) / 2 - 0.08, -0.93), (x, y, -1.04)], [0.12, 0.085, 0.06], 0.04, 5)
        c.tube([(x, y, -1.02), (x - 0.02, y - 0.1, -1.0), (x - 0.03, y - 0.19, -1.12)], [0.055, 0.045, 0.008], 0.02, 4)
    # Wings: long finger bones with torn skin between them.
    wrist = V([1.3, 0.55, 1.72])
    c.tube([(0.5, 0.6, 1.0), (0.95, 0.7, 1.25), wrist], [0.13, 0.09, 0.075], 0.06)
    c.limb(wrist, wrist + V([0.05, -0.1, 0.3]), 0.06, 0.006, 0.03)
    tips = [(1.78, 0.5, 0.95), (1.74, 0.62, 0.3), (1.6, 0.72, -0.3), (1.2, 0.8, -0.75)]
    bones = [[wrist, (wrist + V(t)) / 2 + V([0.14 - 0.05 * i, 0.05, 0.12]), t] for i, t in enumerate(tips)]
    for b in bones:
        c.tube(b, [0.055, 0.04, 0.015], 0.02)
    for one, two in zip(bones, bones[1:] + [[wrist, (0.9, 0.75, 0.8), (0.7, 0.8, -0.4)]]):
        c.sheet(one, two, 0.026, 0.02, 60, (0, 0.05, 0.03))
    # Head, pushed forward over the globe.
    demon_head(c, V([0, -0.42, 1.36]))


def demon_head(c, o):
    at = lambda x, y, z: o + V([x, y, z])
    c.blob(at(0, 0.08, 0.1), (0.34, 0.36, 0.33), k=0.1)
    c.blob(at(0.0, -0.22, -0.1), (0.19, 0.24, 0.16), (15, 0, 0), k=0.1)         # muzzle
    c.blob(at(0.2, -0.12, -0.06), (0.13, 0.15, 0.09), (0, -25, -20), k=0.06)    # cheekbone
    c.blob(at(0.165, -0.25, 0.075), (0.095, 0.1, 0.06), (0, -22, 0), k=0.03, cut=True)     # eye socket
    c.limb(at(0.02, -0.33, 0.07), at(0.3, -0.16, 0.24), 0.06, 0.06, 0.05)       # angry brow
    c.limb(at(0, -0.3, 0.1), at(0, -0.44, -0.06), 0.045, 0.06, 0.05)            # nose
    c.blob(at(0.05, -0.49, -0.08), (0.022, 0.04, 0.028), k=0.015, cut=True)
    c.limb(at(0.05, -0.36, 0.13), at(0.09, -0.24, 0.27), 0.022, 0.015, 0.03)
    # Open mouth, lower jaw and teeth.
    c.blob(at(0, -0.3, -0.27), (0.17, 0.24, 0.085), (8, 0, 0), k=0.03, cut=True)
    c.tube([at(0.24, -0.02, -0.16), at(0.2, -0.2, -0.36), at(0, -0.36, -0.42)], [0.085, 0.08, 0.075], 0.05)
    c.limb(at(0, -0.36, -0.44), at(0, -0.42, -0.6), 0.06, 0.012, 0.05)
    c.limb(at(0.13, -0.27, -0.44), at(0.16, -0.3, -0.56), 0.045, 0.01, 0.04)
    c.limb(at(0.115, -0.385, -0.17), at(0.105, -0.42, -0.36), 0.036, 0.006, 0.01)
    c.limb(at(0.15, -0.3, -0.35), at(0.165, -0.34, -0.17), 0.036, 0.006, 0.01)
    for x in (0.03, 0.075):
        c.limb(at(x, -0.41, -0.19), at(x, -0.43, -0.265), 0.02, 0.006, 0.008)
        c.limb(at(x, -0.38, -0.36), at(x, -0.4, -0.3), 0.02, 0.006, 0.008)
    # Ears and horns with rings.
    c.tube([at(0.3, 0.05, 0.05), at(0.45, 0.08, 0.1), at(0.6, 0.12, 0.22)], [0.07, 0.055, 0.008], 0.04)
    horn = [at(0.2, 0.0, 0.3), at(0.5, 0.05, 0.44), at(0.76, 0.0, 0.68), at(0.74, -0.12, 0.98)]
    c.tube(horn, [0.13, 0.115, 0.075, 0.008], 0.05, 9)
    h = curve(horn, 9)
    for i in range(2, 22, 2):
        w = np.interp(i / 27, [0, 0.33, 0.66, 1], [0.13, 0.115, 0.075, 0.008])
        side = np.cross(h[i + 1] - h[i], [0, 1, 0]); side /= np.linalg.norm(side)
        c.limb(h[i] - side * w * 0.45 - V([0, w * 0.5, 0]), h[i] + side * w * 0.45 - V([0, w * 0.5, 0]), w * 0.6, w * 0.6, 0.012)
    for x, y, z, l in ((0.0, -0.08, 0.4, 0.14), (0.0, 0.12, 0.42, 0.16)):
        c.limb(at(x, y, z), at(x, y + 0.05, z + l), 0.05, 0.006, 0.05)


def angel(c):
    pedestal(c)
    # Robe behind and under the globe, falling in folds over the rock.
    c.blob((0, 0.6, 0.2), (0.62, 0.42, 1.1), k=0.1)
    c.limb((0, 0.55, 0.2), (0, 0.45, -1.1), 0.62, 1.0, 0.15)
    rng = np.random.default_rng(8)
    for i, a in enumerate(np.linspace(4, 128, 17)):
        r = math.radians(a)
        foot = V([math.sin(r) * 1.42, -math.cos(r) * 0.98 + 0.1, -1.13])
        top = V([math.sin(r) * 1.0, -math.cos(r) * 0.72 + 0.15, -0.72 + 0.22 * math.sin(r)])
        c.tube([top, (top + foot) / 2 + V([math.sin(r) * 0.05, -0.02, -0.04]), foot], [0.075, 0.1, 0.12 + 0.05 * rng.random()], 0.05, 5)
    # Chest, shoulders and neck.
    c.blob((0, 0.38, 0.92), (0.46, 0.27, 0.36), k=0.12)
    c.blob((0.46, 0.34, 1.06), (0.19, 0.18, 0.17), k=0.12)
    c.limb((0, 0.3, 1.15), (0, 0.12, 1.42), 0.15, 0.125, 0.08)
    # Sleeved arms that hold the globe from the sides and below.
    c.tube([(0.5, 0.32, 1.02), (0.98, 0.12, 0.62), (1.24, -0.05, 0.12)], [0.17, 0.18, 0.18], 0.08)
    c.tube([(1.24, -0.05, 0.12), (1.22, -0.35, -0.16), (0.99, -0.62, -0.32)], [0.19, 0.19, 0.17], 0.08)
    for i in range(9):          # folds across the sleeve
        a, w = curve([(0.62, 0.2, 0.98), (1.02, 0.0, 0.6), (1.27, -0.2, 0.1), (1.1, -0.55, -0.24)], 4)[i + 1], 0.2
        c.tube([a + V([-0.13, -0.09, -0.05]), a + V([0.02, -0.15, 0.03]), a + V([0.15, -0.03, 0.12])], [0.02, 0.045, 0.02], 0.05, 4)
    for i in range(6):          # hanging sleeve
        t = i / 5
        p = V([1.3 - 0.22 * t, -0.05 - 0.45 * t, 0.02 - 0.25 * t])
        c.tube([p, p + V([0.1, 0.03, -0.35]), p + V([0.12 - 0.1 * t, 0.08, -0.72 + 0.15 * t])], [0.08, 0.075, 0.05], 0.05, 5)
    c.limb((0.99, -0.62, -0.32), on_globe(46, -24, 1.08), 0.09, 0.085, 0.03)
    c.blob(on_globe(42, -25, 1.08), (0.13, 0.09, 0.13), (0, 0, 40), k=0.05)
    for up, reach, long in ((-13, 17, 1.0), (-19, 11, 1.0), (-25.5, 10, 1.0), (-32, 14, 1.0)):
        c.tube([on_globe(41, (up - 25) / 2, 1.09), on_globe(26, up, 1.12), on_globe(reach - 3, up + 2, 1.03)], [0.07, 0.062, 0.04], 0.018, 5)
    c.tube([on_globe(46, -17, 1.09), on_globe(40, -8, 1.12), on_globe(32, -3, 1.04)], [0.075, 0.065, 0.045], 0.02, 5)
    angel_head(c, V([0, -0.06, 1.55]))
    # Wings: an arched bone with three rows of feathers.
    bone = curve([(0.28, 0.62, 0.95), (0.72, 0.72, 1.55), (1.2, 0.68, 1.98), (1.52, 0.58, 1.78), (1.66, 0.52, 1.35)], 12)
    c.tube([(0.28, 0.62, 0.95), (0.72, 0.72, 1.55), (1.2, 0.68, 1.98), (1.52, 0.58, 1.78), (1.66, 0.52, 1.35)], [0.12, 0.12, 0.11, 0.08, 0.04], 0.05, 12)
    for count, size, wide, y in ((13, 1.0, 0.1, 0.0), (13, 0.62, 0.095, -0.07), (13, 0.33, 0.085, -0.13)):
        for i in range(count):
            t = i / (count - 1)
            root = V([np.interp(t, np.linspace(0, 1, len(bone)), bone[:, j]) for j in range(3)])
            length = size * np.interp(t, [0, 0.3, 0.62, 0.85, 1], [0.75, 1.3, 1.95, 1.95, 1.55])
            lean = np.interp(t, [0, 0.5, 0.8, 1], [0.32, 0.17, 0.05, -0.04])
            way = V([lean, 0.03, -1.0]); way /= np.linalg.norm(way)
            start = root + V([0, y, 0])
            mid = start + way * length * 0.5
            c.blob(mid, (wide, 0.03, length * 0.52), (0, -math.degrees(math.atan2(lean, 1.0)), 14), k=0.008)
            c.limb(start, start + way * length * 0.97 + V([0, -0.035, 0]), 0.018, 0.008, 0.01)


def angel_head(c, o):
    """A bowed, mourning face inside a deep hood."""
    turn = rotation((24, 0, 0))
    at = lambda x, y, z: o + turn @ V([x, y, z])
    tilt = (24, 0, 0)
    # Hood, hollowed out, then the face inside.
    c.blob(at(0, 0.1, 0.05), (0.37, 0.37, 0.42), tilt, k=0.08)
    c.limb(at(0, 0.02, 0.38), at(0, 0.2, 0.44), 0.1, 0.06, 0.14)
    c.tube([at(0.29, -0.02, -0.1), (0.36, 0.1, 1.2), (0.34, 0.0, 0.98)], [0.12, 0.13, 0.07], 0.08)
    c.blob(at(0, -0.26, -0.05), (0.27, 0.22, 0.36), tilt, k=0.03, cut=True)
    c.tube([at(0, -0.24, 0.35), at(0.2, -0.24, 0.24), at(0.29, -0.2, -0.02), at(0.24, -0.12, -0.34)], [0.05, 0.05, 0.05, 0.045], 0.03)
    c.blob(at(0, -0.12, 0.02), (0.215, 0.22, 0.25), tilt, k=0.02)
    c.blob(at(0, -0.17, -0.17), (0.135, 0.15, 0.13), tilt, k=0.07)
    c.blob(at(0.095, -0.36, 0.0), (0.075, 0.075, 0.05), tilt, k=0.03, cut=True)       # eye socket
    c.blob(at(0.095, -0.275, -0.005), (0.055, 0.04, 0.033), tilt, k=0.01)             # closed eye
    c.limb(at(0.03, -0.335, 0.055), at(0.17, -0.255, 0.06), 0.026, 0.02, 0.03)
    c.limb(at(0, -0.325, 0.04), at(0, -0.385, -0.1), 0.026, 0.042, 0.03)              # nose
    c.limb(at(0, -0.315, -0.155), at(0.05, -0.295, -0.166), 0.021, 0.012, 0.012)      # lips
    c.limb(at(0, -0.31, -0.2), at(0.042, -0.292, -0.192), 0.024, 0.012, 0.012)


LOOKS = {
    # colour in the hollows, colour on the surfaces, colour on worn edges, metal, roughness
    "demon": ((0.012, 0.006, 0.005), (0.085, 0.036, 0.027), (0.42, 0.24, 0.15), 0.3, 0.55),
    "angel": ((0.02, 0.022, 0.026), (0.135, 0.135, 0.13), (0.5, 0.48, 0.42), 0.0, 0.7),
}


def render(name, vertices, faces, path, samples):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices.tolist(), [], faces[:, ::-1].tolist())
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    statue = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(statue)

    deep, base, worn, metal, rough = LOOKS[name]
    stone = bpy.data.materials.new(name)
    stone.use_nodes = True
    nodes, link = stone.node_tree.nodes, stone.node_tree.links.new
    shader = nodes["Principled BSDF"]
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Roughness"].default_value = rough
    # Dirt gathers in the hollows and edges are worn bright.
    hollow = nodes.new("ShaderNodeAmbientOcclusion"); hollow.inputs["Distance"].default_value = 0.3
    edges = nodes.new("ShaderNodeNewGeometry")
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.5, 0.6
    link(edges.outputs["Pointiness"], ramp.inputs["Fac"])
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 9; noise.inputs["Detail"].default_value = 8
    mixes = []
    for a, b in ((deep, base), (None, worn)):
        m = nodes.new("ShaderNodeMix"); m.data_type = "RGBA"
        if a: m.inputs[6].default_value = (*a, 1)
        m.inputs[7].default_value = (*b, 1)
        mixes.append(m)
    power = nodes.new("ShaderNodeMath"); power.operation = "POWER"; power.inputs[1].default_value = 2.2
    link(hollow.outputs["AO"], power.inputs[0]); link(power.outputs[0], mixes[0].inputs[0])
    link(mixes[0].outputs[2], mixes[1].inputs[6])
    times = nodes.new("ShaderNodeMath"); times.operation = "MULTIPLY"
    link(ramp.outputs["Color"], times.inputs[0]); link(noise.outputs["Fac"], times.inputs[1])
    link(times.outputs[0], mixes[1].inputs[0])
    link(mixes[1].outputs[2], shader.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6; bump.inputs["Distance"].default_value = 0.05
    grain = nodes.new("ShaderNodeTexNoise"); grain.inputs["Scale"].default_value = 22; grain.inputs["Detail"].default_value = 6
    link(grain.outputs["Fac"], bump.inputs["Height"]); link(bump.outputs["Normal"], shader.inputs["Normal"])
    mesh.materials.append(stone)

    def ball(place, size, material):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=size, location=place)
        bpy.ops.object.shade_smooth()
        bpy.context.object.data.materials.append(material)
        return bpy.context.object

    def glow(colour, strength):
        m = bpy.data.materials.new("glow"); m.use_nodes = True
        p = m.node_tree.nodes["Principled BSDF"]
        p.inputs["Emission Color"].default_value = (*colour, 1)
        p.inputs["Emission Strength"].default_value = strength
        return m

    if name == "demon":
        eye = glow((1.0, 0.16, 0.02), 7)
        for x in (-0.16, 0.16):
            ball((x, -0.42 - 0.235, 1.36 + 0.07), 0.042, eye)
    # The globe leaves a hole in the picture and throws its colour on the hands.
    globe = ball((0, 0, 0), 1.0, glow((1.0, 0.05, 0.03) if name == "demon" else (0.08, 0.25, 1.0), 0.9))
    globe.is_holdout = True

    def lamp(place, power, size, colour):
        data = bpy.data.lights.new("lamp", "AREA")
        data.energy, data.size, data.color = power, size, colour
        o = bpy.data.objects.new("lamp", data); o.location = place
        import mathutils
        o.rotation_euler = (mathutils.Vector((0, 0, 0.6)) - o.location).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(o)
    lamp((-3.5, -4, 5), 520, 1.5, (1.0, 0.9, 0.78))
    lamp((4, 1.5, 3.5), 330, 1.0, (1.0, 0.45, 0.25) if name == "demon" else (0.5, 0.68, 1.0))
    lamp((0, -6, 0.5), 60, 3, (0.8, 0.85, 1.0))

    down = math.radians(8)
    camera = bpy.data.cameras.new("camera"); camera.type = "ORTHO"
    camera.ortho_scale = max(WIDTH, HEIGHT) / SCALE
    camera.shift_x = (WIDTH / 2 - CENTER[0]) / max(WIDTH, HEIGHT)
    camera.shift_y = (CENTER[1] - HEIGHT / 2) / max(WIDTH, HEIGHT)
    view = bpy.data.objects.new("camera", camera)
    view.location = (0, -10 * math.cos(down), 10 * math.sin(down))
    view.rotation_euler = (math.pi / 2 - down, 0, 0)
    scene.collection.objects.link(view)
    scene.camera = view
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.resolution_x, scene.render.resolution_y = WIDTH * LARGER, HEIGHT * LARGER
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def finish(big, out):
    """Shrinks the render and adds the shadow the hands throw on the globe."""
    from PIL import Image, ImageFilter
    im = Image.open(big).convert("RGBA")
    a = np.array(im).astype(float) / 255
    a[..., :3] *= a[..., 3:]
    n = LARGER
    a = a.reshape(HEIGHT, n, WIDTH, n, 4).mean((1, 3))
    y, x = np.mgrid[:HEIGHT, :WIDTH] + 0.5
    ball = np.clip(SCALE - np.hypot(x - CENTER[0], y - CENTER[1]) + 0.5, 0, 1)
    shadow = np.clip(gaussian_filter(np.roll(a[..., 3], (4, 2), (0, 1)), 3.5), 0, 1) * 0.75 * ball
    alpha = a[..., 3] + shadow * (1 - a[..., 3])
    rgb = a[..., :3] / np.maximum(alpha, 1e-4)[..., None]
    done = Image.fromarray((np.clip(np.dstack([rgb, alpha]), 0, 1) * 255).astype("uint8"))
    done.filter(ImageFilter.UnsharpMask(1, 60, 0)).save(out)


if __name__ == "__main__":
    which = sys.argv[1]
    folder = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "ui")
    preview = "preview" in sys.argv
    if preview:
        LARGER = 2
    clay = Clay(0.022 if preview else 0.013)
    {"demon": demon, "angel": angel}[which](clay)
    big = os.path.join("/tmp", which + "_large.png")
    render(which, *clay.mesh(), big, 10 if preview else 48)
    finish(big, os.path.join(folder, which + ".png"))
