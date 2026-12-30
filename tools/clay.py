"""Sculpting tools: solids that blend smoothly into each other on a grid, turned into a mesh.

Units are those of make_bottom_bar.py: x is right, y is away from the viewer, z is up.
"""
import math
import numpy as np
from scipy.ndimage import gaussian_filter, zoom
from scipy.spatial import cKDTree

V = np.array


class Clay:
    """A distance field on a grid. Negative is inside."""

    def __init__(self, step, lo=(-0.12, -1.6, -1.25), hi=(1.95, 1.3, 2.5)):
        self.step = step
        self.lo, hi = V(lo), V(hi)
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
        """An egg shape, turned by degrees around x, y and z, or by a rotation matrix."""
        c, size = V(c, float), V(size, float)
        m = size.max() + k + 0.05
        s, g = self._part(c - m, c + m)
        if s is None:
            return
        r = turn if isinstance(turn, np.ndarray) else rotation(turn)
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

    def mesh(self, mirror=False, wear=0.5, scales=0.0, cell=0.06):
        """The surface as vertices and faces. wear: how pitted it is. scales: how far scales stand out."""
        from skimage.measure import marching_cubes
        full, corner = self.d.copy(), self.lo
        if mirror:
            half = self.d[int(round(-self.lo[0] / self.step)):]
            full = np.concatenate([half[:0:-1], half])
            corner = V([-(half.shape[0] - 1) * self.step, self.lo[1], self.lo[2]])
        if not (full < 0).any():
            return np.zeros((0, 3)), np.zeros((0, 3), int)
        rng = np.random.default_rng(4)
        for size, amount in ((0.24, 0.013), (0.08, 0.007)):
            shape = [max(2, int(m * self.step / size)) for m in full.shape]
            small = rng.normal(size=shape).astype(np.float32)
            full += zoom(small, [m / s for m, s in zip(full.shape, shape)], order=1)[:full.shape[0], :full.shape[1], :full.shape[2]] * amount * wear
        full = gaussian_filter(np.clip(full, -2 * self.step, 2 * self.step), 0.65) - 0.12 * self.step       # no steps from the grid
        v, f, normals, _ = marching_cubes(full, 0.0)
        v = v * self.step + corner
        if scales:
            points = v[rng.choice(len(v), max(8, int(len(v) * (self.step / cell) ** 2)), False)]
            d, _ = cKDTree(points).query(v, k=2)
            edge = np.clip((d[:, 1] - d[:, 0]) / cell * 2.2, 0, 1)
            v = v + normals * ((np.sqrt(edge) - 0.7) * scales)[:, None]
        return v, f[:, ::-1]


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


