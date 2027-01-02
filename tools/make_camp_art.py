"""Models and renders the starting camp: ground, scenery and flames, in assets/camp.

Needs Python with bpy (Blender), numpy and Pillow.
Run: python make_camp_art.py [names ...]      renders everything, or only the named pieces
     python make_camp_art.py --list           shows the names

Every piece is a real 3D model, lit the same way and rendered with the game's camera. Each gives
one picture of the piece and one of its shadow. Where they belong is saved in assets/camp/origins.json:
the pixel that stands on the spot where the piece is placed.

Units: 1 is one tile. x and y are the game's tile directions (x to the lower right, y to the
lower left on screen), z is up. A character is about 1.1 tall.
"""
import json, math, os, sys, warnings
import numpy as np
from PIL import Image, ImageFilter

warnings.filterwarnings("ignore", category=DeprecationWarning)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "camp")
V = np.array
SUN = V([0.62, -0.30, 0.72])      # towards the light: from the right of the screen
LARGER = 2                        # rendered this much larger, then shrunk
SAMPLES = 24
PIECES = {}


# ---------------------------------------------------------------- shapes

class Model:
    """Collects shapes. Everything is kept as arrays until it is rendered."""

    def __init__(self, seed=1):
        self.r = np.random.default_rng(seed)
        self.parts = []           # (points, faces, uv per point, tone per point, material, smooth)

    def add(self, points, faces, mat, uv=None, tone=None, smooth=True):
        points = np.asarray(points, float)
        if uv is None:
            uv = points[:, :2]
        if tone is None:
            tone = self.r.uniform(0.75, 1.2)
        tone = np.broadcast_to(np.asarray(tone, float), (len(points),))
        faces = np.asarray(faces, int)
        if faces.shape[1] == 3:
            faces = faces[:, [0, 1, 2, 2]]
        self.parts.append((points, faces, np.asarray(uv, float), tone, mat, smooth))

    def join(self, other, at=(0, 0, 0), turn=0.0, scale=1.0):
        """Adds another model, turned by degrees around z."""
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        rot = V([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        for p, f, uv, tone, mat, smooth in other.parts:
            self.parts.append((p @ rot.T * scale + V(at), f, uv, tone, mat, smooth))
        return self

    def swapped(self):
        """The same model with x and y traded, for walls that run the other way."""
        m = Model()
        m.parts = [(p[:, [1, 0, 2]], f[:, ::-1], uv, t, mat, s) for p, f, uv, t, mat, s in self.parts]
        return m

    def points(self):
        return np.concatenate([p[0] for p in self.parts])

    # -- solids

    def log(self, a, b, r0, r1=None, mat="wood", tip=0.0, sides=10, wobble=0.12, ends="cut", tone=None):
        a, b = V(a, float), V(b, float)
        r1 = r0 if r1 is None else r1
        length = np.linalg.norm(b - a)
        if length < 1e-6:
            return
        d = (b - a) / length
        side = np.cross(d, [0, 0, 1.0] if abs(d[2]) < 0.9 else [1.0, 0, 0])
        side /= np.linalg.norm(side)
        up = np.cross(d, side)
        rings = max(3, int(length / 0.12) + 1)
        t = np.linspace(0, 1, rings)
        rad = r0 + (r1 - r0) * t
        if tip:
            body = 1 - tip / length
            t = np.concatenate([np.linspace(0, body, rings), [body + (1 - body) * 0.5, 1.0]])
            rad = np.concatenate([r0 + (r1 - r0) * np.linspace(0, 1, rings), [r1 * 0.55, r1 * 0.06]])
        rings = len(t)
        ang = np.arange(sides) / sides * 2 * np.pi
        phase = self.r.uniform(0, 7, 4)
        knots = 1 + wobble * (np.sin(3 * ang[None] + phase[0] + t[:, None] * length * 2.0) * 0.5
                              + self.r.normal(0, 0.45, (rings, sides)) * 0.6)
        bend = r0 * wobble * 1.6
        off = np.stack([np.sin(t * length * 1.7 + phase[1]), np.sin(t * length * 1.3 + phase[2])], 1) * bend
        if tip:
            off *= (1 - t)[:, None]
        circle = np.cos(ang)[None, :, None] * side + np.sin(ang)[None, :, None] * up
        p = a + (t * length)[:, None, None] * d + (rad[:, None] * knots)[:, :, None] * circle \
            + off[:, :1, None] * side + off[:, 1:, None] * up
        u = np.broadcast_to(ang * max(r0, 0.03) + phase[3] * 3, (rings, sides))
        v = np.broadcast_to((t * length)[:, None], (rings, sides))
        i = np.arange(rings - 1)[:, None] * sides
        j = np.arange(sides)
        k = (j + 1) % sides
        faces = np.stack([i + j, i + k, i + sides + k, i + sides + j], -1).reshape(-1, 4)
        tone = self.r.uniform(0.7, 1.2) if tone is None else tone
        self.add(p.reshape(-1, 3), faces, mat, np.stack([u, v], -1).reshape(-1, 2), tone)
        if tip:                                         # the freshly cut point is paler
            top = p[rings - 3:].reshape(-1, 3)
            grown = top + (top - np.repeat(p[rings - 3:].mean(1), sides, 0)) * 0.02
            self.add(grown, np.concatenate([faces[:sides], faces[sides:2 * sides]]), "cut", None, tone)
        elif ends:
            for ring, centre in ((p[0], a), (p[-1], b)):
                cap = np.concatenate([ring, [ring.mean(0)]])
                self.add(cap, [[j_, (j_ + 1) % sides, sides] for j_ in range(sides)], ends, None, tone, False)

    def path(self, points, radii, mat="wood", sides=8, tone=None):
        for i in range(len(points) - 1):
            self.log(points[i], points[i + 1], radii[i], radii[i + 1], mat, sides=sides, wobble=0.08,
                     ends=None, tone=tone)

    def ring(self, centre, axis, radius, thick, mat="rope", n=20, tone=None, squash=1.0):
        """squash makes it narrower along x."""
        axis = V(axis, float) / np.linalg.norm(axis)
        a = np.cross(axis, [0, 0, 1.0] if abs(axis[2]) < 0.9 else [1.0, 0, 0])
        a /= np.linalg.norm(a)
        b = np.cross(axis, a)
        t, s = np.arange(n) / n * 2 * np.pi, np.arange(6) / 6 * 2 * np.pi
        out = np.cos(t)[:, None] * a + np.sin(t)[:, None] * b
        p = V(centre) + out[:, None] * (radius + thick * np.cos(s))[None, :, None] + axis * (thick * np.sin(s))[None, :, None]
        p[..., 0] = centre[0] + (p[..., 0] - centre[0]) * squash
        i, j = np.meshgrid(np.arange(n), np.arange(6), indexing="ij")
        f = np.stack([i * 6 + j, i * 6 + (j + 1) % 6, (i + 1) % n * 6 + (j + 1) % 6, (i + 1) % n * 6 + j], -1)
        self.add(p.reshape(-1, 3), f.reshape(-1, 4), mat, np.stack([(i * 0.3), j * 0.1], -1).reshape(-1, 2), tone)

    def stone(self, centre, size, mat="stone", rough=0.16, tone=None, flat=False):
        size = np.broadcast_to(V(size, float), (3,))
        p, f = icosphere(2)
        dirs = self.r.normal(size=(9, 3))
        dirs /= np.linalg.norm(dirs, axis=1)[:, None]
        for d in dirs:                                  # cut facets off, like broken rock
            over = np.maximum(p @ d - self.r.uniform(0.68, 0.95), 0)
            p = p - over[:, None] * d * 0.9
        p = p * (1 + self.r.normal(0, rough * 0.25, (len(p), 1)))
        p = p * size
        p = p @ turn3(self.r.uniform(0, 6.3), self.r.uniform(-0.3, 0.3), self.r.uniform(-0.3, 0.3)).T
        self.add(p + V(centre), f, mat, None, self.r.uniform(0.6, 1.3) if tone is None else tone, not flat)

    def box(self, centre, size, mat="plank", turn=(0, 0, 0), jitter=0.006, tone=None, bevel=0.012):
        size = V(size, float) / 2
        b = min(bevel, size.min() * 0.45)
        pts, faces = [], []
        for axis in range(3):                           # three crossed slabs make a bevelled box
            for sign in (-1, 1):
                o = [i for i in range(3) if i != axis]
                quad = []
                for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    q = np.zeros(3)
                    q[axis] = sign * size[axis]
                    q[o[0]], q[o[1]] = s * (size[o[0]] - b), t * (size[o[1]] - b)
                    quad.append(q)
                faces.append(range(len(pts), len(pts) + 4))
                pts += quad
        hull = V(pts)
        import itertools
        extra = []
        for s in itertools.product((-1, 1), repeat=3):  # corners
            idx = [int(np.argmin(np.linalg.norm(hull - V(s) * (size - b * (V([0, 1, 2]) != a)), axis=1))) for a in range(3)]
            extra.append(idx + [idx[2]])
        for axis in range(3):                           # edges
            o = [i for i in range(3) if i != axis]
            for s, t in itertools.product((-1, 1), repeat=2):
                q = []
                for e, face in ((-1, 0), (1, 0), (1, 1), (-1, 1)):
                    c = np.zeros(3)
                    c[axis] = e * (size[axis] - b)
                    c[o[0]], c[o[1]] = s * (size[o[0]] - b * face), t * (size[o[1]] - b * (1 - face))
                    q.append(int(np.argmin(np.linalg.norm(hull - c, axis=1))))
                extra.append(q)
        pts = hull + self.r.normal(0, jitter, hull.shape)
        long = int(np.argmax(size))
        other = [i for i in range(3) if i != long]
        uv = np.stack([hull[:, other[0]] + hull[:, other[1]] + self.r.uniform(0, 9), hull[:, long]], 1)
        pts = pts @ turn3(*np.radians(V(turn, float))[[2, 1, 0]]).T + V(centre)
        for f in list(faces):
            self.add(pts[list(f)], [[0, 1, 2, 3]], mat, uv[list(f)], tone if tone is not None else 1.0, False)
        t = tone if tone is not None else 1.0
        self.add(pts, [e for e in extra], mat, uv, t, False)

    def planks(self, a, along, across, n, thick=0.035, mat="plank", gap=0.012):
        """A row of n boards filling the area spanned by two vectors from corner a."""
        a, along, across = V(a, float), V(along, float), V(across, float)
        normal = np.cross(along, across)
        normal /= np.linalg.norm(normal)
        for i in range(n):
            j = self.r.uniform(-0.02, 0.02, 2)
            p0 = a + across * ((i + 0.0) / n) + across / np.linalg.norm(across) * gap / 2 - along * abs(j[0])
            p1 = a + across * ((i + 1.0) / n) - across / np.linalg.norm(across) * gap / 2 - along * abs(j[0])
            l = along * (1 + abs(j[0]) + abs(j[1]))
            h = normal * thick * self.r.uniform(0.8, 1.3)
            c = [p0, p1, p1 + l, p0 + l]
            pts = V([q - h / 2 for q in c] + [q + h / 2 for q in c])
            w, ln = np.linalg.norm(across) / n, np.linalg.norm(l)
            o = self.r.uniform(0, 9)
            uv = V([[o, 0], [o + w, 0], [o + w, ln], [o, ln]] * 2)
            tone = self.r.uniform(0.65, 1.2)
            for f in ([0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]):
                self.add(pts[f], [[0, 1, 2, 3]], mat, uv[f], tone, False)

    def sheet(self, fn, nu, nv, mat, tone=1.0, uvscale=1.0):
        """A surface: fn(u, v) gives points for u and v from 0 to 1."""
        u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
        p = fn(u, v)
        i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing="ij")
        f = np.stack([i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1], -1).reshape(-1, 4)
        t = tone(u, v).reshape(-1) if callable(tone) else tone
        self.add(p.reshape(-1, 3), f, mat, np.stack([u, v], -1).reshape(-1, 2) * uvscale, t)

    def lathe(self, centre, profile, mat, sides=20, wobble=0.0, tone=None):
        """A turned shape such as a pot. profile is a list of (radius, height)."""
        prof = V(profile, float)
        ang = np.arange(sides) / sides * 2 * np.pi
        w = 1 + wobble * np.sin(ang * 2 + self.r.uniform(0, 6))
        p = np.stack([prof[:, :1] * np.cos(ang) * w, prof[:, :1] * np.sin(ang) * w,
                      np.repeat(prof[:, 1:], sides, 1)], -1) + V(centre)
        n = len(prof)
        i, j = np.meshgrid(np.arange(n - 1), np.arange(sides), indexing="ij")
        k = (j + 1) % sides
        f = np.stack([i * sides + j, i * sides + k, (i + 1) * sides + k, (i + 1) * sides + j], -1).reshape(-1, 4)
        uv = np.stack(np.broadcast_arrays(ang[None] * 0.2, prof[:, 1:]), -1).reshape(-1, 2)
        self.add(p.reshape(-1, 3), f, mat, uv, tone)

    def blades(self, roots, height, width, mat="grass", lean=0.5, tone=None):
        """Grass, straw and leaves: one bent, pointed blade per root."""
        roots = np.asarray(roots, float)
        n = len(roots)
        ang = self.r.uniform(0, 2 * np.pi, n)
        d = np.stack([np.cos(ang), np.sin(ang), np.zeros(n)], 1)
        s = np.stack([-np.sin(ang), np.cos(ang), np.zeros(n)], 1)
        h = height * self.r.uniform(0.5, 1.3, n)[:, None]
        l = lean * self.r.uniform(0.2, 1.4, n)[:, None] * h
        w = width * self.r.uniform(0.6, 1.4, n)[:, None] / 2
        z = V([0, 0, 1.0])
        p = np.stack([roots - s * w, roots + s * w, roots + d * l * 0.4 + z * h * 0.6 + s * w * 0.8,
                      roots + d * l * 0.4 + z * h * 0.6 - s * w * 0.8, roots + d * l + z * h], 1).reshape(-1, 3)
        i = np.arange(n)[:, None] * 5
        t = np.repeat(self.r.uniform(0.5, 1.35, n) if tone is None else np.broadcast_to(tone, n), 5)
        t = t * np.tile([0.5, 0.5, 0.9, 0.9, 1.2], n)
        self.add(p, i + V([[0, 1, 2, 3]]), mat, None, t, False)
        self.add(p, i + V([[3, 2, 4, 4]]), mat, None, t, False)

    def leaves(self, centres, size, mat="leaf", up=0.5):
        c = np.asarray(centres, float)
        n = len(c)
        a = self.r.normal(size=(n, 3)); a /= np.linalg.norm(a, axis=1)[:, None]
        nrm = self.r.normal(size=(n, 3)) + [0, 0, up * 3]
        b = np.cross(nrm, a); b /= np.linalg.norm(b, axis=1)[:, None]
        s = size * self.r.uniform(0.5, 1.4, n)[:, None]
        p = np.stack([c - a * s, c + b * s * 0.55, c + a * s, c - b * s * 0.55], 1).reshape(-1, 3)
        self.add(p, np.arange(n)[:, None] * 4 + V([[0, 1, 2, 3]]), mat, None,
                 np.repeat(self.r.uniform(0.45, 1.5, n), 4), False)

    def tufts(self, spots, size=0.16, n=14):
        spots = np.asarray(spots, float)
        roots = np.repeat(spots, n, 0) + np.concatenate(
            [self.r.normal(0, size * 0.3, (len(spots) * n, 2)), np.zeros((len(spots) * n, 1))], 1)
        self.blades(roots, size, 0.018, "grass", 0.7)

    def drape(self, base, size, mat="sack", tone=None):
        """A plump sack lying or standing at base."""
        sx, sy, sz = size
        p, f = icosphere(3)
        q = np.sign(p) * np.abs(p) ** 0.75
        q *= 1 + 0.05 * np.sin(p[:, :1] * 7 + self.r.uniform(0, 6)) + 0.04 * np.sin(p[:, 1:2] * 9 + p[:, 2:] * 6)
        q = q * [sx, sy, sz]
        q[:, 2] = np.maximum(q[:, 2], -sz * 0.75) + sz * 0.75
        q = q @ turn3(self.r.uniform(-0.4, 0.4), 0, 0).T
        self.add(q + V(base), f, mat, q[:, :2] + q[:, 2:], tone)


_ico = {}


def icosphere(n):
    if n not in _ico:
        t = (1 + 5 ** 0.5) / 2
        p = [V(q, float) for q in ((-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t),
                                   (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1))]
        p = [q / np.linalg.norm(q) for q in p]
        f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
             (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
             (8, 6, 7), (9, 8, 1)]
        for _ in range(n):
            mid, g = {}, []

            def m(a, b):
                k = (min(a, b), max(a, b))
                if k not in mid:
                    q = p[a] + p[b]
                    p.append(q / np.linalg.norm(q))
                    mid[k] = len(p) - 1
                return mid[k]
            for a, b, c in f:
                ab, bc, ca = m(a, b), m(b, c), m(c, a)
                g += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
            f = g
        _ico[n] = (V(p), V([(a, b, c, c) for a, b, c in f]))
    return _ico[n]


def turn3(z, y=0.0, x=0.0):
    cz, sz, cy, sy, cx, sx = math.cos(z), math.sin(z), math.cos(y), math.sin(y), math.cos(x), math.sin(x)
    return V([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ V([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) \
        @ V([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])


def noise2(n, scale, seed, fall=1.0):
    """Seamlessly repeating noise, n x n. scale is the number of bumps across."""
    r = np.random.default_rng(seed)
    f = np.fft.fft2(r.normal(size=(n, n)))
    k = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None]) * n
    out = np.fft.ifft2(f * np.exp(-((k / scale) ** 2)) * (1 / np.maximum(k, 1)) ** (fall - 1)).real
    return (out - out.mean()) / out.std()


# ---------------------------------------------------------------- materials

#            dark, middle and light colour, grain (across, along), bump, roughness, moss, glow
MATERIALS = {
    "wood": ("#120e0b", "#3a2f25", "#5f5343", (26, 3), 0.7, 0.9, 0.12, 0),
    "greywood": ("#15130f", "#433b32", "#6b6052", (26, 3), 0.7, 0.9, 0.08, 0),
    "cut": ("#221b13", "#4a3e2d", "#665741", (30, 30), 0.3, 0.9, 0, 0),
    "bark": ("#0f0c0a", "#3a3029", "#665a4c", (18, 4), 1.0, 0.95, 0.25, 0),
    "plank": ("#110c08", "#38291c", "#57432e", (30, 2), 0.5, 0.85, 0.05, 0),
    "char": ("#050404", "#17120f", "#3b332d", (16, 8), 1.0, 0.95, 0, 0),
    "rope": ("#1f180f", "#453823", "#605036", (30, 60), 0.6, 0.95, 0, 0),
    "stone": ("#151516", "#3f3f41", "#686763", (7, 7), 0.7, 0.9, 0.35, 0),
    "block": ("#1a1915", "#4a463d", "#6f6a5d", (6, 6), 0.6, 0.9, 0.55, 0),
    "canvas": ("#21180f", "#43321f", "#634d34", (5, 5), 0.35, 0.95, 0, 0),
    "cover": ("#1e150e", "#3d2b1c", "#5a442e", (5, 5), 0.35, 0.95, 0, 0),
    "hide": ("#150c07", "#402a1a", "#61462d", (4, 4), 0.5, 0.8, 0, 0),
    "red": ("#1c0705", "#4a130e", "#651f17", (6, 6), 0.4, 0.95, 0, 0),
    "blue": ("#10161f", "#2c3d52", "#4b6078", (6, 6), 0.4, 0.95, 0, 0),
    "sack": ("#221a10", "#4c3d2a", "#6a5a42", (14, 14), 0.5, 0.95, 0, 0),
    "straw": ("#241a0c", "#544224", "#75613a", (9, 9), 0.2, 0.9, 0, 0),
    "thatch": ("#1a140c", "#4a3c27", "#6d5a3b", (9, 9), 0.2, 0.95, 0.10, 0),
    "iron": ("#0c0d0f", "#33363a", "#7a7e83", (9, 9), 0.35, 0.45, 0, 0),
    "steel": ("#2b2f34", "#7d858c", "#c3c9cc", (12, 12), 0.2, 0.3, 0, 0),
    "gold": ("#1d1406", "#6a4c1c", "#a98440", (20, 20), 0.3, 0.4, 0, 0),
    "clay": ("#21130c", "#553423", "#784f36", (6, 6), 0.3, 0.7, 0, 0),
    "bone": ("#3c3629", "#6f6652", "#958c74", (9, 9), 0.3, 0.7, 0, 0),
    "ash": ("#0c0a09", "#2b2825", "#5d5853", (14, 14), 0.8, 1.0, 0, 0),
    "ember": ("#2a0400", "#a82c06", "#e88a34", (16, 16), 0.5, 1.0, 0, 0.7),
    "dirt": ("#1d150e", "#4e3d2c", "#7d6a51", (9, 9), 0.6, 1.0, 0, 0),
    "soil": ("#12100a", "#2b2a17", "#433f25", (9, 9), 0.6, 1.0, 0, 0),
    "grass": ("#0f1207", "#262c14", "#414420", (3, 3), 0.0, 0.9, 0, 0),
    "leaf": ("#0e1407", "#2b3c17", "#526328", (3, 3), 0.0, 0.7, 0, 0),
    "needle": ("#080d08", "#1b2b1a", "#36492c", (3, 3), 0.0, 0.8, 0, 0),
    "bridge_stone": ("#121111", "#33302e", "#5a5551", (8, 8), 0.7, 0.75, 0.0, 0),
    "flag": ("#0f0e0e", "#2c2927", "#514b45", (5, 5), 0.45, 0.28, 0.0, 0),
    "water": ("#04080a", "#0d1719", "#1b2a2a", (2, 2), 0.25, 0.08, 0, 0),
    "emblem": ("#5c4620", "#9a7c3c", "#c4a55e", (20, 20), 0.2, 0.6, 0, 0),
    "hearth": ("#161514", "#45423d", "#6a665e", (7, 7), 0.7, 0.9, 0.12, 0),
    "fieldstone": ("#1a1511", "#453a2f", "#6b5c4b", (7, 7), 0.7, 0.9, 0.14, 0),
    "shingle": ("#140d08", "#3d2a1a", "#614630", (20, 4), 0.6, 0.85, 0.08, 0),
    "wetmud": ("#0c0806", "#261a10", "#43301f", (9, 9), 0.6, 0.6, 0, 0),
    "glass": ("#5a300c", "#b0701f", "#e0a84a", (5, 5), 0.0, 0.3, 0, 0.9),
    "night": ("#100e1a", "#2a2842", "#454263", (6, 6), 0.4, 0.95, 0, 0),
    "flame": ("#b4641c", "#f0b050", "#ffe2a0", (4, 4), 0.0, 1.0, 0, 1.6),
    "crystal": ("#1c3a66", "#3f73ae", "#86bce8", (9, 9), 0.2, 0.2, 0, 0.55),
    "crypt": ("#15181d", "#424a55", "#6c7683", (6, 6), 0.7, 0.85, 0, 0),
    "crypt_floor": ("#0f1217", "#333a45", "#59636f", (5, 5), 0.8, 0.45, 0, 0),
    "blood": ("#120203", "#2e0608", "#470b0e", (8, 8), 0.1, 0.25, 0, 0),
    "drape": ("#160406", "#3a0a10", "#58121a", (8, 8), 0.4, 0.95, 0, 0),
    "wax": ("#6a6658", "#98937f", "#bdb7a0", (9, 9), 0.1, 0.6, 0, 0),
    "slate": ("#0b0e13", "#222933", "#3a434f", (12, 12), 0.5, 0.7, 0, 0),
    "glass_red": ("#3a0a10", "#7a1c22", "#a8343a", (14, 14), 0.1, 0.3, 0, 0.55),
    "glass_blue": ("#0c1c3c", "#24487a", "#4a78ac", (14, 14), 0.1, 0.3, 0, 0.55),
    "glass_amber": ("#4a2408", "#8a5018", "#c08838", (14, 14), 0.1, 0.3, 0, 0.6),
    "linen": ("#4a4a46", "#76746c", "#9a978c", (9, 9), 0.3, 0.9, 0, 0),
    "brownwood": ("#1c0f08", "#4a2c17", "#70482a", (26, 3), 0.6, 0.75, 0, 0),
    "cathstone": ("#24211e", "#5a544d", "#8a837a", (6, 6), 0.7, 0.88, 0.12, 0),
    "cathtrim": ("#35312c", "#716a61", "#a39b90", (9, 9), 0.5, 0.85, 0, 0),
    "coat": ("#140c08", "#2a1a10", "#3a2618", (9, 9), 0.4, 0.9, 0, 0),
    "red_coat": ("#1d0b05", "#4a2312", "#6b3b20", (14, 14), 0.5, 0.9, 0, 0),
    "white_coat": ("#463c30", "#857764", "#aa9a82", (14, 14), 0.5, 0.9, 0, 0),
    "black_coat": ("#060505", "#151110", "#2b231f", (14, 14), 0.5, 0.85, 0, 0),
    "bay": ("#140703", "#361a0d", "#59301a", (10, 10), 0.3, 0.7, 0, 0),
    "hair": ("#050303", "#120c09", "#261b13", (30, 3), 0.2, 0.7, 0, 0),
    "hair_red": ("#1f0b04", "#552610", "#7e421d", (30, 3), 0.2, 0.9, 0, 0),
    "muzzle": ("#301c17", "#6b4639", "#8a6455", (9, 9), 0.3, 0.7, 0, 0),
    "hoof": ("#0a0807", "#1d1713", "#352a22", (9, 9), 0.3, 0.6, 0, 0),
    "dark": ("#020202", "#050404", "#080706", (4, 4), 0.0, 1.0, 0, 0),
}


def linear(hexa):
    c = V([int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return tuple(np.where(c < 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)) + (1.0,)


def material(name):
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    dark, mid, light, grain, bump, rough, moss, glow = MATERIALS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    n, link = t.nodes, t.links.new
    shader = n["Principled BSDF"]
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Specular IOR Level"].default_value = 0.25
    if name in ("iron", "steel", "gold"):
        shader.inputs["Metallic"].default_value = 0.7
    uv, place = n.new("ShaderNodeUVMap"), n.new("ShaderNodeMapping")
    place.inputs["Scale"].default_value = (grain[0], grain[1], 1)
    source = uv.outputs[0]
    if name in ("cathstone", "cathtrim", "crypt", "crypt_floor", "slate", "blood", "greystone", "fieldstone", "bridge_stone", "flag", "wetmud", "stone", "block", "dirt", "soil", "ash", "ember", "water", "clay", "bone", "iron", "steel", "gold"):
        source = n.new("ShaderNodeNewGeometry").outputs["Position"]
        place.inputs["Scale"].default_value = (grain[0],) * 3
    link(source, place.inputs[0])
    tex = n.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = 1.0
    tex.inputs["Detail"].default_value = 7
    tex.inputs["Roughness"].default_value = 0.68
    link(place.outputs[0], tex.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.30, linear(dark)
    e[1].position, e[1].color = 0.74, linear(light)
    e.new(0.50).color = linear(mid)
    link(tex.outputs[0], ramp.inputs[0])
    colour = ramp.outputs[0]
    if moss:
        geo, sep = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeSeparateXYZ")
        link(geo.outputs["Normal"], sep.inputs[0])
        big = n.new("ShaderNodeTexNoise")
        big.inputs["Scale"].default_value = 3.0
        big.inputs["Detail"].default_value = 6
        link(geo.outputs["Position"], big.inputs["Vector"])
        add = n.new("ShaderNodeMath")
        add.operation = "MULTIPLY_ADD"
        link(sep.outputs[2], add.inputs[0])
        add.inputs[1].default_value = 0.22
        link(big.outputs[0], add.inputs[2])
        edge = n.new("ShaderNodeMapRange")
        edge.inputs[1].default_value = 0.86 - moss * 0.45
        edge.inputs[2].default_value = 1.02 - moss * 0.45
        link(add.outputs[0], edge.inputs[0])
        mix = n.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        link(edge.outputs[0], mix.inputs[0])
        link(colour, mix.inputs[6])
        mix.inputs[7].default_value = linear("#2f3a18")
        colour = mix.outputs[2]
    attr, mul = n.new("ShaderNodeAttribute"), n.new("ShaderNodeVectorMath")
    attr.attribute_name = "tone"
    mul.operation = "SCALE"
    link(colour, mul.inputs[0])
    link(attr.outputs["Fac"], mul.inputs["Scale"])
    link(mul.outputs[0], shader.inputs["Base Color"])
    if glow:
        link(mul.outputs[0], shader.inputs["Emission Color"])
        shader.inputs["Emission Strength"].default_value = glow
    if bump:
        b = n.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = bump
        b.inputs["Distance"].default_value = 0.02
        link(tex.outputs[0], b.inputs["Height"])
        link(b.outputs[0], shader.inputs["Normal"])
    return m


# ---------------------------------------------------------------- rendering

def scene():
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = SAMPLES
    s.cycles.use_adaptive_sampling = False
    s.cycles.use_denoising = False
    s.cycles.max_bounces = 2
    s.cycles.sample_clamp_indirect = 2.0
    s.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
    s.render.film_transparent = True
    s.view_settings.view_transform = "Standard"
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    world = bpy.data.worlds.new("w")
    s.world = world
    world.use_nodes = True
    back = world.node_tree.nodes.get("Background") or world.node_tree.nodes.new("ShaderNodeBackground")
    back.inputs[0].default_value = (0.62, 0.72, 0.85, 1)
    back.inputs[1].default_value = 0.5
    from mathutils import Vector
    light = bpy.data.lights.new("sun", "SUN")
    light.energy, light.angle, light.color = 4.2, math.radians(3), (1.0, 0.93, 0.82)
    o = bpy.data.objects.new("sun", light)
    o.rotation_euler = Vector((-SUN[0], SUN[1], -SUN[2])).to_track_quat("-Z", "Y").to_euler()
    s.collection.objects.link(o)
    fill = bpy.data.lights.new("fill", "SUN")            # a weak, shadowless light on the sides facing lower left
    fill.energy, fill.color, fill.use_shadow = 1.3, (0.80, 0.88, 1.0), False
    o = bpy.data.objects.new("fill", fill)
    o.rotation_euler = Vector((0.15, 0.8, -0.45)).to_track_quat("-Z", "Y").to_euler()
    s.collection.objects.link(o)
    cam = bpy.data.cameras.new("cam")
    cam.type = "ORTHO"
    c = bpy.data.objects.new("cam", cam)
    c.rotation_euler = (math.radians(60), 0, math.radians(45))
    s.collection.objects.link(c)
    s.camera = c
    return s


def to_blender(model, name="m"):
    """One Blender object per material, as x, -y, z. Returns the objects."""
    import bpy
    made = []
    groups = {}
    for part in model.parts:
        groups.setdefault((part[4], part[5]), []).append(part)
    for (mat, smooth), parts in groups.items():
        start = np.cumsum([0] + [len(p[0]) for p in parts])
        pts = np.concatenate([p[0] for p in parts]) * [1, -1, 1]
        faces = np.concatenate([p[1] + s for p, s in zip(parts, start)])[:, ::-1]
        uv = np.concatenate([p[2] for p in parts])
        tone = np.concatenate([p[3] for p in parts])
        mesh = bpy.data.meshes.new(name)
        tri = (faces[:, 0] == faces[:, 1]) | (faces[:, 2] == faces[:, 3])
        first = faces[:, 0] == faces[:, 1]
        faces[first] = faces[first][:, [1, 2, 3, 3]]
        counts = np.where(tri, 3, 4)
        loops = faces.reshape(-1)[(np.arange(4) < counts[:, None]).reshape(-1)]
        mesh.vertices.add(len(pts))
        mesh.vertices.foreach_set("co", pts.astype(np.float32).ravel())
        mesh.loops.add(len(loops))
        mesh.loops.foreach_set("vertex_index", loops.astype(np.int32))
        mesh.polygons.add(len(counts))
        mesh.polygons.foreach_set("loop_start", (np.cumsum(counts) - counts).astype(np.int32))
        mesh.polygons.foreach_set("use_smooth", np.full(len(counts), smooth))
        layer = mesh.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", uv[loops].astype(np.float32).ravel())
        a = mesh.attributes.new("tone", "FLOAT", "POINT")
        a.data.foreach_set("value", tone.astype(np.float32))
        mesh.update(calc_edges=True)
        mesh.materials.append(material(mat))
        o = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(o)
        made.append(o)
    return made


def on_screen(p):
    p = np.asarray(p, float)
    return np.stack([(p[..., 0] - p[..., 1]) * 64, (p[..., 0] + p[..., 1]) * 32 - p[..., 2] * 78.384], -1)


def shoot(box, larger=LARGER):
    """Renders the rectangle (left, top, right, bottom), in game pixels, as an array."""
    import bpy
    s = bpy.context.scene
    left, top, right, bottom = box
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
    path = "/tmp/camp_%d.png" % os.getpid()
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im = Image.open(path).convert("RGBA")
    a = np.asarray(im, float) / 255
    a[..., :3] *= a[..., 3:]                             # shrink without dark or bright fringes
    a = a.reshape(h, larger, w, larger, 4).mean((1, 3))
    a[..., :3] /= np.maximum(a[..., 3:], 1e-4)
    return a


def grim(c):
    """The tone of the whole game: dark, dirty and drained of colour, with deep shadows. Only fire stays bright."""
    grey = (c @ V([0.35, 0.45, 0.20]))[..., None]
    out = grey + (c - grey) * 0.80
    out = np.clip(out, 0, 1) ** 1.12 * V([0.92, 0.86, 0.83])
    fire = np.clip((c[..., :1] - c[..., 2:3] - 0.45) / 0.2, 0, 1) * np.clip((c[..., :1] - 0.6) / 0.2, 0, 1)
    return out * (1 - fire) + c * fire


def old_school(a, seed=0):
    """Crisper, and with few enough shades that it looks hand-dithered, like an old game."""
    im = Image.fromarray((np.clip(grim(a[..., :3]), 0, 1) * 255).astype(np.uint8))
    c = np.asarray(im.filter(ImageFilter.UnsharpMask(0.8, 70, 0)), float)
    r = np.random.default_rng(seed)
    grain = r.uniform(-0.5, 0.5, c.shape[:2])[..., None]
    c = np.round(c / 7 + grain * 0.9) * 7
    alpha = np.clip((a[..., 3:] - 0.18) / 0.6, 0, 1) * 255
    return np.concatenate([np.clip(c, 0, 255), alpha], -1).astype(np.uint8)


def crop(image, box):
    ys, xs = np.nonzero(image[..., 3] > 2)
    if len(ys) == 0:
        return image[:1, :1], box[0], box[1]
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return image[y0:y1, x0:x1], box[0] + x0, box[1] + y0


def save(name, image, left, top):
    """Saves a picture and remembers which of its pixels is the spot (0, 0, 0)."""
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(image).save(os.path.join(OUT, name + ".png"), optimize=True)
    import fcntl
    path = os.path.join(OUT, "origins.json")
    with open(path, "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        text = f.read()
        data = json.loads(text) if text.strip() else {}
        data[name] = [int(-left), int(-top)]
        f.seek(0)
        f.truncate()
        f.write("{\n" + ",\n".join("\t%s: %s" % (json.dumps(k), json.dumps(data[k])) for k in sorted(data)) + "\n}\n")


def render(name, model, rest=None, shadow=True, hole=None, feather=None, post=None):
    """rest is the remainder of a piece that is drawn in several parts: it casts shadows but isn't seen."""
    import bpy
    scene()
    seen = to_blender(model)
    others = to_blender(rest) if rest else []
    if post:
        post(seen)
    p = model.points()
    q = np.concatenate([p, rest.points()]) if rest else p
    flat = q - np.maximum(q[:, 2:], 0) / SUN[2] * SUN
    size = 40
    if hole:                                             # the ground has a gap where the stream runs
        x0, x1 = hole
        slabs = [(-size, x0), (x1, size)]
    else:
        slabs = [(-size, size)]
    ground = []
    for a, b in slabs:
        mesh = bpy.data.meshes.new("ground")
        mesh.from_pydata([(a, -size, 0), (b, -size, 0), (b, size, 0), (a, size, 0)], [], [(0, 1, 2, 3)])
        mesh.materials.append(material("soil"))
        a_ = mesh.attributes.new("tone", "FLOAT", "POINT")
        a_.data.foreach_set("value", [1.0] * 4)
        o = bpy.data.objects.new("ground", mesh)
        bpy.context.scene.collection.objects.link(o)
        ground.append(o)
    for o in ground:
        if hole:
            o.is_holdout = True
        else:
            o.visible_camera = False
    for o in others:
        o.visible_camera = False
    pad = 6

    def bounds(points):
        s = on_screen(points)
        return [int(math.floor(v)) for v in s.min(0) - pad] + [int(math.ceil(v)) for v in s.max(0) + pad]
    box = bounds(p)
    a = shoot(box)
    if feather is not None:
        yy, xx = np.mgrid[box[1]:box[3], box[0]:box[2]] + 0.5
        gx, gy = (yy / 32 + xx / 64) / 2, (yy / 32 - xx / 64) / 2
        a[..., 3] *= feather(gx, gy)
    image, left, top = crop(old_school(a), box)
    save(name, image, left, top)
    if shadow:
        for o in ground:
            o.is_holdout = False
            o.visible_camera = True
            o.is_shadow_catcher = True
        for o in seen + others:
            o.visible_camera = False
        b = bounds(np.concatenate([flat, q * [1, 1, 0]]))
        bpy.context.scene.cycles.samples = 16
        a = shoot(b, 1)
        im = np.zeros(a.shape, np.uint8)
        im[..., 3] = np.clip((a[..., 3] - 0.06) * 0.95, 0, 1) * 235
        image, left, top = crop(im, b)
        save(name + "_shadow", image, left, top)
    print("made", name, flush=True)


def piece(fn):
    PIECES[fn.__name__] = fn
    return fn


# ---------------------------------------------------------------- walls

def palisade(seed, height, rubble=False):
    m = Model(seed)
    r = m.r
    z, i = 0.07, 0
    while z < height:
        rad = r.uniform(0.078, 0.108)
        dy = r.uniform(-0.03, 0.03)
        a, b = -r.uniform(0.02, 0.12), 2 + r.uniform(0.02, 0.12)
        if i % 5 == 3 and r.random() < 0.6:                # a shorter, broken log
            b = r.uniform(1.2, 1.8)
        flip = r.random() < 0.5
        r0, r1 = (rad, rad * 0.86) if flip else (rad * 0.86, rad)
        m.log((a, dy, z + r.uniform(-0.02, 0.02)), (b, dy, z + r.uniform(-0.03, 0.03)), r0, r1, "greywood", wobble=0.14)
        z += rad * 1.86
        i += 1
    for x, h, rad in ((0.0, height + r.uniform(0.32, 0.5), 0.125), (1.02, height + r.uniform(0.1, 0.24), 0.095)):
        lean = r.uniform(-0.04, 0.04, 2)
        for side in ((0.17, -0.17) if x == 0 else (0.16,)):
            hh = h if side > 0 else h - r.uniform(0.15, 0.4)
            m.log((x, side, -0.05), (x + lean[0], side * 0.9 + lean[1] * 0.3, hh), rad, rad * 0.9, "greywood", tip=0.3)
        for zz in (height * 0.28, height * 0.86):
            for k in range(3):
                m.ring((x, 0.0, zz + k * 0.035), (0.05, r.uniform(-0.1, 0.1), 1), 0.30 if x == 0 else 0.22, 0.014, squash=0.47 if x == 0 else 0.5)
    if rubble:
        for _ in range(60):
            t = r.uniform(0, 1) ** 1.5
            x = r.normal(1.0, 0.45)
            s = r.uniform(0.07, 0.15)
            m.stone((np.clip(x, 0.1, 1.9), 0.24 + (1 - t) * r.uniform(0, 0.22), 0.04 + t * 0.55 * max(0, 1 - abs(x - 1))),
                    (s, s * 0.9, s * 0.7))
    spots = [(r.uniform(0, 2), r.choice([-1, 1]) * r.uniform(0.12, 0.3), 0) for _ in range(16)]
    m.tufts(spots, 0.15, 10)
    return m


for _i, _args in enumerate([(11, 1.95), (12, 1.95), (13, 1.95, True)]):
    PIECES["palisade_x%d" % (_i + 1)] = lambda n, a=_args: render(n, palisade(*a))
    PIECES["palisade_y%d" % (_i + 1)] = lambda n, a=_args: render(n, palisade(a[0] + 10, *a[1:]).swapped())
for _i in range(2):
    PIECES["fence_x%d" % (_i + 1)] = lambda n, s=_i: render(n, palisade(41 + s, 0.85))
    PIECES["fence_y%d" % (_i + 1)] = lambda n, s=_i: render(n, palisade(51 + s, 0.85).swapped())


@piece
def palisade_post(n):
    m = Model(5)
    m.log((0, 0, -0.05), (0.03, 0.02, 2.55), 0.15, 0.13, "greywood", tip=0.36, sides=12)
    for z in (0.6, 1.6):
        for k in range(4):
            m.ring((0.01, 0.01, z + k * 0.035), (0, 0.05, 1), 0.162, 0.015)
    m.tufts([(m.r.normal(0.1, 0.2), m.r.normal(0.1, 0.2), 0) for _ in range(9)])
    render(n, m)


@piece
def fence_post(n):
    m = Model(6)
    m.log((0, 0, -0.05), (0.02, 0.02, 1.35), 0.14, 0.12, "greywood", tip=0.32, sides=12)
    for k in range(4):
        m.ring((0.01, 0.01, 0.6 + k * 0.035), (0, 0.05, 1), 0.15, 0.015)
    m.tufts([(m.r.normal(0, 0.16), m.r.normal(0, 0.16), 0) for _ in range(7)])
    render(n, m)


def drystone(seed, length=2.0):
    m = Model(seed)
    r = m.r
    for layer in range(5):
        z = 0.06 + layer * 0.115
        half = 0.24 - layer * 0.035
        x = -0.04
        while x < length + 0.02:
            s = r.uniform(0.09, 0.15)
            drop = layer * 0.115 > 0.5 * (0.85 + 0.25 * math.sin(x * 2.4 + seed))
            if not drop:
                for y in np.arange(-half, half + 0.01, 0.17):
                    m.stone((x + r.uniform(-0.04, 0.04), y + r.uniform(-0.04, 0.04), z + r.uniform(-0.03, 0.03)),
                            (s, s * r.uniform(0.7, 1.0), s * r.uniform(0.55, 0.8)))
            x += s * 1.5
    for _ in range(9):
        s = r.uniform(0.04, 0.09)
        m.stone((r.uniform(0, length), r.choice([-1, 1]) * r.uniform(0.28, 0.42), 0.02), (s, s, s * 0.7))
    m.tufts([(r.uniform(0, length), r.choice([-1, 1]) * r.uniform(0.25, 0.4), 0) for _ in range(14)], 0.15, 10)
    return m


for _i in range(2):
    PIECES["drystone_x%d" % (_i + 1)] = lambda n, s=_i: render(n, drystone(61 + s))
    PIECES["drystone_y%d" % (_i + 1)] = lambda n, s=_i: render(n, drystone(71 + s).swapped())


@piece
def stakes(n):
    m = Model(8)
    for x, y, h in ((-0.42, 0.3, 1.5), (0.0, 0.02, 1.3), (0.4, -0.3, 1.62)):
        m.log((x, y, -0.05), (x + m.r.uniform(-0.05, 0.05), y, h), 0.115, 0.1, "greywood", tip=0.34, sides=12)
        m.tufts([(x + m.r.normal(0, 0.13), y + m.r.normal(0, 0.13), 0) for _ in range(6)])
    render(n, m)


@piece
def barricade(n):
    m = Model(9)
    m.log((-1.3, 0, 0.5), (1.3, 0, 0.52), 0.09, 0.08, "wood")
    for i, x in enumerate(np.linspace(-1.1, 1.1, 8)):
        s = 1 if i % 2 else -1
        x += m.r.uniform(-0.05, 0.05)
        m.log((x, -0.42 * s, 0.0), (x + m.r.uniform(-0.1, 0.1), 0.42 * s, 1.0), 0.05, 0.045, "greywood", tip=0.22)
        m.ring((x, 0, 0.51), (1, 0, 0), 0.1, 0.014)
        m.ring((x + 0.03, 0, 0.51), (1, 0, 0), 0.1, 0.014)
    render(n, m.swapped())


# ---------------------------------------------------------------- tents and shelters

def ripple(u, v, seed, amp):
    r = np.random.default_rng(seed)
    out = 0
    for _ in range(9):
        a, b, c = r.uniform(-9, 9), r.uniform(-5, 5), r.uniform(0, 6)
        out = out + (1 - np.abs(np.sin(a * u + b * v + c))) ** 3 * r.uniform(-0.5, 1)
    return out * amp


def dirty(seed, low=0.45):
    """Cloth is darker near the ground (v = 1) and in patches."""
    nz = noise2(128, 6, seed)

    def tone(u, v):
        blot = nz[(u * 127).astype(int), (v * 127).astype(int)]
        return np.clip(1.05 - (v ** 4) * low + blot * 0.10, 0.25, 1.4)
    return tone


@piece
def big_tent(n):
    m = Model(21)
    L, W, H, eave = 3.6, 1.45, 1.75, 0.55              # ridge along x, door at the +x end

    for s in (1, -1):
        def slope(u, v, s=s):
            x = (u - 0.5) * L
            sag = 0.10 * np.sin(u * np.pi * 2) ** 2
            top = H - sag
            z = top + (eave - top) * v - 0.16 * np.sin(v * np.pi) * (0.7 + 0.3 * np.cos(u * np.pi * 4))
            y = s * (0.02 + (W - 0.1) * v)
            k = ripple(u * 1.6, v, 3 + s, 0.018) * (0.3 + v)
            return np.stack([x, y + s * k, z + k], -1)
        m.sheet(slope, 110, 50, "canvas", dirty(4 + s, 0.2), (3.6, 1.8))

        def wall(u, v, s=s):
            x = (u - 0.5) * L
            y = s * (W - 0.1 + 0.14 * v + 0.035 * np.sin(u * 40 + 3 * v) * v)
            return np.stack([x, y, eave * (1 - v) + 0.0 * u], -1)
        m.sheet(wall, 120, 12, "canvas", dirty(8 + s, 0.6), (3.6, 0.6))

        def valance(u, v, s=s):
            x = (u - 0.5) * (L + 0.05)
            drop = 0.13 + 0.05 * np.abs(np.sin(u * np.pi * 9))
            return np.stack([x, s * (W - 0.05 + 0.03 * v), eave + 0.04 - drop * v], -1)
        m.sheet(valance, 120, 5, "red", 0.9, (4, 0.3))
    for end in (1, -1):                                  # the gables, with a door in the front one
        x = end * L / 2
        for s in (1, -1):
            def gable(u, v, s=s):
                # u from the middle to the side, v from the top down
                half = np.interp(v, [0, 1 - eave / H * 0.98, 1], [0.03, W - 0.1, W + 0.04])
                door = 0.0 if end < 0 else np.interp(v, [0, 0.22, 0.45, 1], [0, 0.02, 0.32, 0.52])
                y = s * (door + (half - door) * u)
                fold = 0.045 * np.sin(u * 22 + v * 2) * v + (0.22 * (1 - u) ** 3 * np.clip(v * 2 - 0.4, 0, 1) if end > 0 else 0)
                return np.stack([x + end * fold, y, H * (1 - v)], -1)
            m.sheet(gable, 40, 50, "canvas", dirty(12 + s + end, 0.5), (1.5, 1.8))
        m.log((x + end * 0.03, 0, 0), (x + end * 0.03, 0, H + 0.42), 0.045, 0.035, "wood", tip=0.12)
    m.add([(L / 2 - 0.25, -0.7, 0), (L / 2 - 0.25, 0.7, 0), (L / 2 - 0.25, 0.4, 1.4), (L / 2 - 0.25, -0.4, 1.4)],
          [[0, 1, 2, 3]], "dark")
    for x in (-1.75, -0.6, 0.6, 1.75):                   # guy ropes and pegs
        for s in (1, -1):
            m.log((x, s * (W - 0.05), eave), (x * 1.08, s * (W + 0.62), 0.05), 0.012, mat="rope", ends=None)
            m.log((x * 1.08, s * (W + 0.62), -0.02), (x * 1.09, s * (W + 0.68), 0.16), 0.022, mat="wood")
    for x0, v0, w, h in ((-0.9, 0.5, 0.42, 0.3), (0.45, 0.25, 0.3, 0.34)):   # patches
        def patch(u, v):
            p = slope_point(x0 + u * w, v0 + v * h * 0.6, L, W, H, eave)
            return p + [0, 0.035, 0.05]
        m.sheet(patch, 8, 8, "sack", 0.8)
    m.tufts([(m.r.uniform(-1.8, 1.8), W + m.r.uniform(0.02, 0.2), 0) for _ in range(20)])
    m.tufts([(L / 2 + m.r.uniform(0.02, 0.15), m.r.choice([-1, 1]) * m.r.uniform(0.7, 1.4), 0) for _ in range(12)])
    render(n, m)


def slope_point(x, v, L, W, H, eave):
    u = x / L + 0.5
    top = H - 0.10 * np.sin(u * np.pi * 2) ** 2
    z = top + (eave - top) * v - 0.16 * np.sin(v * np.pi) * (0.7 + 0.3 * np.cos(u * np.pi * 4))
    return np.stack([x, 0.02 + (W - 0.1) * v, z], -1)


@piece
def hide_tent(n):
    m = Model(22)
    R, H = 1.35, 1.75
    front = math.radians(45)                             # the opening faces the viewer
    poles = 9
    gap = 0.42

    def cover(u, v):
        ang = front + gap * (0.25 + 0.75 * v) + u * (2 * np.pi - 2 * gap * (0.25 + 0.75 * v))
        fold = np.abs(np.sin(ang * poles / 2 + 0.4))
        rad = 0.10 + (R - 0.10) * (0.72 * v + 0.28 * v ** 2.2)
        rad = rad * (1 - 0.16 * (1 - fold) * v) + ripple(u * 3, v, 9, 0.02) * v
        edge = np.minimum(u, 1 - u)
        curl = np.clip(1 - edge / 0.035, 0, 1) ** 2 * 0.22 * np.clip(v * 1.5 - 0.2, 0, 1)
        z = H * (1 - v) + 0.02 + 0.05 * np.sin(ang * 5) * v
        return np.stack([np.cos(ang) * (rad + curl), np.sin(ang) * (rad + curl), z], -1)
    nz = noise2(128, 7, 5)
    m.sheet(cover, 220, 60, "hide", lambda u, v: np.clip(
        0.95 + 0.4 * np.sign(np.sin(u * 23 + 2 * np.sin(v * 5))) * (np.sin(u * 7 + v * 6) > 0.1)
        + nz[(u * 127).astype(int), (v * 127).astype(int)] * 0.12 - 0.35 * v ** 5, 0.3, 1.6), (6, 1.8))
    m.lathe((0, 0, 0), [(R * 0.82, 0.01), (0.12, H * 0.9)], "dark", 24)
    m.lathe((0, 0, 0), [(0, 0.012), (R * 0.8, 0.012)], "hide", 28, 0.03, 0.35)
    m.parts[-1], m.parts[-2] = m.parts[-2], m.parts[-1]
    keep = m.parts[-1]                                   # only the back half of the dark inside
    p, f = keep[0], keep[1]
    mid = p[f].mean(1)
    m.parts[-1] = (p, f[(mid[:, 0] + mid[:, 1]) < 0.25],) + keep[2:]
    for i in range(poles):
        a = front + (i + 0.5) / poles * 2 * np.pi
        m.log((math.cos(a) * (R + 0.02), math.sin(a) * (R + 0.02), 0),
              (-math.cos(a) * 0.16, -math.sin(a) * 0.16, H + m.r.uniform(0.2, 0.5)), 0.035, 0.022, "wood", sides=7)
    for k in range(4):
        m.ring((0, 0, H * 0.985 + k * 0.03), (0, 0, 1), 0.13, 0.016)
    for i in range(16):
        a = front + gap + 0.1 + i / 15 * (2 * np.pi - 2 * gap - 0.2)
        s = m.r.uniform(0.07, 0.12)
        m.stone((math.cos(a) * (R + 0.08), math.sin(a) * (R + 0.08), 0.04), (s, s, s * 0.7))
    # charms of bone and feathers over the opening
    for i, t in enumerate(np.linspace(-0.5, 0.5, 5)):
        x, y = math.cos(front) * 0.62 - math.sin(front) * t * 0.5, math.sin(front) * 0.62 + math.cos(front) * t * 0.5
        z = 1.12 - 0.12 * math.cos(t * 3)
        m.log((x, y, z), (x, y, z - 0.16), 0.008, mat="rope", ends=None)
        m.log((x, y, z - 0.14), (x, y, z - 0.28), 0.022, 0.01, "bone", sides=6)
    m.tufts([(math.cos(a) * 1.5, math.sin(a) * 1.5, 0) for a in m.r.uniform(front + 0.6, front + 5.6, 26)])
    render(n, m)


@piece
def small_tent(n):
    m = Model(23)
    L, W, H = 2.0, 0.85, 1.0
    for s in (1, -1):
        def slope(u, v, s=s):
            x = (u - 0.5) * L
            z = (H - 0.07 * np.sin(u * np.pi)) * (1 - v) - 0.07 * np.sin(v * np.pi)
            k = ripple(u * 1.4, v, 30 + s, 0.016)
            return np.stack([x + 0.05 * (v - 0.5) * np.sign(u - 0.5), s * (0.01 + W * v) + s * k, np.maximum(z + k, 0.01)], -1)
        m.sheet(slope, 80, 40, "cover", dirty(31 + s, 0.5), (2, 1.3))
    for s in (1, -1):
        def flap(u, v, s=s):
            half = 0.02 + W * v
            y = s * (half * (0.45 + 0.55 * u))
            return np.stack([L / 2 + 0.16 * (1 - u) * v + 0.02 * np.sin(u * 14), y, H * (1 - v)], -1)
        m.sheet(flap, 20, 24, "cover", dirty(35 + s, 0.5), (0.6, 1))
    m.add([(L / 2 - 0.5, -0.5, 0), (L / 2 - 0.5, 0.5, 0), (L / 2 - 0.5, 0, 0.9)], [[0, 1, 2, 2]], "dark")
    for x in (L / 2, -L / 2):
        s = 1 if x > 0 else -1
        m.log((x, 0, 0), (x, 0, H + 0.14), 0.03, mat="wood")
        m.log((x, 0, H), (x + s * 0.6, 0, 0.03), 0.011, mat="rope", ends=None)
        m.log((x + s * 0.6, 0, -0.02), (x + s * 0.65, 0, 0.13), 0.02, mat="wood")
    m.box((L / 2 - 0.1, 0.05, 0.03), (0.9, 0.42, 0.05), "blue", tone=0.8)
    m.tufts([(m.r.uniform(-1, 1), W + m.r.uniform(0, 0.12), 0) for _ in range(14)])
    render(n, m)


def smithy():
    """A lean-to against the wall: high at the front (+y), roofed with poles and hides."""
    back, front = Model(24), Model(25)
    W, D = 1.9, 0.95                                     # half width and half depth
    for x in (-W, 0, W):
        back.log((x, -D, -0.05), (x, -D, 1.1), 0.075, 0.065, "wood")
    for z in (0.25, 0.42, 0.6, 0.78, 0.95):
        back.log((-W - 0.1, -D + 0.02, z), (W + 0.1, -D + 0.02, z + 0.02), 0.06, 0.055, "wood", wobble=0.2)
    back.planks((-1.5, -0.75, 0.62), (1.5, 0, 0), (0, 0.45, 0), 4)     # work bench
    for x in (-1.42, -0.1):
        for y in (-0.7, -0.36):
            back.log((x, y, 0), (x, y, 0.62), 0.03, mat="wood")
    back.box((-1.1, -0.5, 0.67), (0.3, 0.07, 0.06), "iron")
    back.log((-0.75, -0.6, 0.66), (-0.4, -0.45, 0.66), 0.02, mat="wood")
    back.box((-0.4, -0.45, 0.68), (0.08, 0.16, 0.09), "iron", (0, 0, 25))
    for i in range(6):                                   # blades and tools on the rear wall
        x = 0.35 + i * 0.24
        back.box((x, -D + 0.13, 0.62), (0.045, 0.015, 0.5), "steel" if i % 2 else "iron", (0, m_deg(i), 0))
        back.box((x, -D + 0.13, 0.9), (0.14, 0.03, 0.03), "iron", (0, m_deg(i), 0))
    for x in (-W, -0.1, W):
        front.log((x, D, -0.05), (x + 0.03, D, 1.75), 0.08, 0.07, "wood")
        front.log((x, D, 1.3), (x, D - 0.4, 1.58), 0.035, mat="wood")
    front.log((-W - 0.2, D, 1.72), (W + 0.2, D, 1.76), 0.065, mat="wood")
    front.log((-W - 0.15, -D, 1.12), (W + 0.15, -D, 1.12), 0.06, mat="wood")
    x = -W - 0.15
    while x < W + 0.2:
        r = front.r.uniform(0.028, 0.055)
        a, b = front.r.uniform(0.05, 0.32), front.r.uniform(0.0, 0.25)
        sk = front.r.normal(0, 0.05)
        front.log((x, D + a, 1.83 + a * 0.33), (x + sk, -D - b, 1.19 - b * 0.33), r, r * 0.8, "greywood", sides=7, wobble=0.25)
        x += r * 1.75
    for _ in range(26):                                  # loose branches across
        x, y = front.r.uniform(-W, W), front.r.uniform(-D, D)
        a = front.r.uniform(-0.5, 0.5)
        l = front.r.uniform(0.4, 0.9)
        z = 1.19 + (y + D) * 0.335 + 0.09
        front.log((x - l, y - a * 0.3, z - a * 0.1), (x + l, y + a * 0.3, z + a * 0.1 + 0.02), 0.022, 0.014, "bark", sides=6)

    def hide(u, v):
        y = -D + 0.15 + v * 1.3
        return np.stack([0.3 + u * 1.2 + 0.05 * np.sin(v * 7), y + 0.05 * np.sin(u * 9),
                         1.29 + (y + D) * 0.335 + ripple(u, v, 5, 0.012)], -1)
    front.sheet(hide, 30, 30, "hide", dirty(50, 0.1), 1.3)
    return back, front


def m_deg(i):
    return [4, -6, 3, 8, -3, 5][i % 6]


PIECES["smithy_back"] = lambda n: render(n, smithy()[0], smithy()[1], shadow=False)
PIECES["smithy_roof"] = lambda n: render(n, smithy()[1], smithy()[0])


def stable():
    """Open on the two sides facing the viewer. The ridge runs along x."""
    back, front = Model(26), Model(27)
    W, D, eave, top = 2.4, 1.7, 1.25, 2.35
    r = back.r
    for layer in range(7):                                # stone walls at the back
        z = 0.08 + layer * 0.17
        x = -W
        while x < W:
            s = r.uniform(0.11, 0.18)
            back.stone((x, -D + r.uniform(-0.03, 0.03), z), (s, 0.16, 0.1), "block")
            x += s * 1.65
        y = -D
        while y < D * (0.95 if layer < 4 else 0.1):
            s = r.uniform(0.11, 0.18)
            back.stone((-W + r.uniform(-0.03, 0.03), y, z), (0.16, s, 0.1), "block")
            y += s * 1.65
    for _ in range(3):
        back.blades(np.stack([r.uniform(-W + 0.3, W, 900), r.uniform(-D + 0.3, D, 900), np.full(900, 0.01)], 1),
                    0.05, 0.02, "straw", 3.0)
    back.log((-W + 0.4, -0.2, 0.55), (0.9, -0.2, 0.55), 0.045, mat="wood")
    for x in (-W + 0.5, 0.8):
        back.log((x, -0.2, 0), (x, -0.2, 0.75), 0.055, mat="wood")
    posts = [(x, D) for x in (-W, -W / 3, W / 3, W)] + [(W, 0.0)]
    for x, y in posts:
        front.log((x, y, -0.05), (x, y, eave + 0.05), 0.075, 0.065, "wood")
        for sx, sy in (((-1, 0), (1, 0)) if y == D else ((0, -1), (0, 1))):
            q = (x + sx * 0.3, y + sy * 0.3)
            if abs(q[0]) <= W and abs(q[1]) <= D:
                front.log((x, y, eave - 0.32), (q[0], q[1], eave), 0.035, mat="wood")
    front.log((-W - 0.2, D - 0.05, eave - 0.07), (W + 0.2, D - 0.05, eave - 0.07), 0.055, mat="wood")
    front.log((W, -D - 0.1, eave + 0.05), (W, D + 0.1, eave + 0.05), 0.07, mat="wood")
    front.log((W, 0, eave), (W, 0, top - 0.05), 0.06, mat="wood")
    for s in (1, -1):
        front.log((W + 0.05, s * D, eave + 0.05), (W + 0.05, 0, top), 0.06, mat="wood")

    # thatch: courses of straw laid over each other from the eaves up
    q = front.r
    drop = (top - eave) / D
    for s in (1, -1):
        def under(u, v, s=s):
            y = (D + 0.3) * v
            return np.stack([(u - 0.5) * (2 * W + 0.6), s * y, top + 0.02 - y * drop - 0.05 * np.sin(u * 9) * v], -1)
        front.sheet(under, 60, 20, "thatch", 0.45, 4)
        rows = 26
        for i in range(rows):
            v = 1 - i / rows
            count = 1100
            x = q.uniform(-W - 0.35, W + 0.35, count)
            y0 = np.maximum((D + 0.16) * v - q.uniform(0, 0.09, count), 0.0)
            l = q.uniform(0.18, 0.36, count)
            z0 = top + 0.1 - y0 * drop + q.uniform(-0.02, 0.035, count) + 0.03 * np.sin(x * 2.2)
            a = np.stack([x, s * y0, z0], 1)
            b = np.stack([x + q.normal(0, 0.035, count), s * (y0 + l), z0 - l * drop - 0.035], 1)
            w = np.stack([q.uniform(0.006, 0.013, count), np.zeros(count), np.zeros(count)], 1)
            pts = np.stack([a - w, a + w, b + w * 0.5, b - w * 0.5], 1).reshape(-1, 3)
            shade = q.uniform(0.55, 1.3, count) * (0.85 + 0.25 * np.sin(x * 1.3 + i * 0.4))
            front.add(pts, np.arange(count)[:, None] * 4 + V([[0, 1, 2, 3]]), "thatch", None,
                      np.repeat(shade, 4) * np.tile([0.75, 0.75, 1.15, 1.15], count), False)
    front.log((-W - 0.3, 0, top + 0.12), (W + 0.33, 0, top + 0.12), 0.05, mat="greywood")
    for x in np.linspace(-W, W, 7):
        for s in (1, -1):
            front.log((x, -s * 0.12, top + 0.22), (x + 0.03, s * 0.75, top + 0.17 - 0.75 * drop), 0.025, mat="greywood", sides=6)
    return back, front


PIECES["stable_back"] = lambda n: render(n, stable()[0], stable()[1], shadow=False)
PIECES["stable_roof"] = lambda n: render(n, stable()[1], stable()[0])


# ---------------------------------------------------------------- wagons

def wheel(m, centre, radius, axis=(0, 1, 0), spokes=10):
    c, ax = V(centre, float), V(axis, float) / np.linalg.norm(axis)
    m.ring(c, ax, radius, 0.042, "plank", 28, 1.0)
    m.ring(c, ax, radius + 0.035, 0.016, "iron", 28, 1.0)
    a = np.cross(ax, [0, 0, 1.0] if abs(ax[2]) < 0.9 else [1.0, 0, 0]); a /= np.linalg.norm(a)
    b = np.cross(ax, a)
    for i in range(spokes):
        t = i / spokes * 2 * np.pi
        m.log(c, c + (a * math.cos(t) + b * math.sin(t)) * radius, 0.022, 0.018, "plank", sides=6, ends=None, tone=1.0)
    m.log(c - ax * 0.09, c + ax * 0.09, 0.07, 0.06, "plank", tone=0.8)


def wagon_bed(m, L, W, z, h):
    m.planks((-L, -W, z), (2 * L, 0, 0), (0, 2 * W, 0), 6)
    for s in (1, -1):
        m.planks((-L, s * W, z), (2 * L, 0, 0), (0, 0, h), 3)
        for x in np.linspace(-L + 0.1, L - 0.1, 5):
            m.box((x, s * (W + 0.035), z + h / 2), (0.06, 0.04, h + 0.08))
        m.planks((s * L, -W, z), (0, 2 * W, 0), (0, 0, h), 3)
    for s in (-0.35, 0.35):
        m.log((-L, s, z - 0.07), (L, s, z - 0.07), 0.05, mat="plank")


@piece
def wagon(n):
    m = Model(28)
    L, W, z, h = 1.35, 0.6, 0.55, 0.36
    wagon_bed(m, L, W, z, h)
    for x, r in ((-0.85, 0.46), (0.85, 0.38)):
        m.log((x, -W - 0.2, r + 0.03), (x, W + 0.2, r + 0.03), 0.04, mat="iron")
        for s in (1, -1):
            wheel(m, (x, s * (W + 0.14), r + 0.03), r)
    top, H = z + h, 0.95

    def cover(u, v):
        ang = v * np.pi
        x = (u - 0.5) * 2 * (L + 0.12)
        sag = 1 - 0.07 * np.abs(np.sin(u * np.pi * 4)) - 0.03
        bulge = 1 + 0.05 * np.sin(ang * 1) ** 0.5
        k = ripple(u * 1.3, v, 77, 0.016)
        y = -np.cos(ang) * (W + 0.04) * bulge
        zz = top - 0.1 + np.sin(ang) ** 0.72 * H * sag + k
        return np.stack([x + 0.0 * v, y * (1 + k), zz], -1)
    nz = noise2(128, 7, 78)
    m.sheet(cover, 120, 70, "cover", lambda u, v: np.clip(
        1 - 0.5 * np.abs(v - 0.5) ** 3 * 8 * 0.4 + nz[(u * 127).astype(int), (v * 127).astype(int)] * 0.11, 0.3, 1.4), (3, 2))
    for e in (1, -1):                                     # drawn-in cloth at both ends, open at the front
        def end(u, v):
            ang = u * np.pi
            k = 1 - v * (0.38 if e > 0 else 0.8)
            y = -np.cos(ang) * (W + 0.04) * k
            zz = top - 0.1 + np.sin(ang) ** 0.72 * H * (0.94 - v * (0.2 if e > 0 else 0.55)) + 0.02 * np.sin(ang * 14) * v
            return np.stack([e * (L + 0.12 - 0.08 * v) + 0 * u, y, zz], -1)
        m.sheet(end, 60, 10, "cover", 0.8, (2, 0.4))
    m.add([(L - 0.3, -W, top - 0.2), (L - 0.3, W, top - 0.2), (L - 0.3, W * 0.55, top + H * 0.62), (L - 0.3, -W * 0.55, top + H * 0.62)],
          [[0, 1, 2, 3]], "dark")
    m.log((L, 0, z - 0.05), (L + 1.1, 0.06, 0.1), 0.045, 0.035, "plank")
    m.log((L + 0.95, -0.35, 0.14), (L + 0.95, 0.42, 0.14), 0.035, mat="plank")
    m.drape((L - 0.12, 0.2, top - 0.12), (0.17, 0.2, 0.15))
    m.box((L - 0.1, -0.25, top - 0.02), (0.3, 0.3, 0.26))
    m.lathe((-0.2, W + 0.13, z + 0.02), [(0.0, 0.0), (0.08, 0), (0.1, 0.12), (0.08, 0.24), (0.0, 0.24)], "clay", 12)
    m.tufts([(m.r.choice([-0.85, 0.85]) + m.r.normal(0, 0.15), W + 0.2 + m.r.uniform(0, 0.1), 0) for _ in range(12)])
    render(n, m)


@piece
def cart(n):
    m = Model(29)
    body = Model(30)
    L, W, z, h = 0.95, 0.5, 0.0, 0.26
    wagon_bed(body, L, W, z, h)
    for i in range(9):
        body.drape((body.r.uniform(-0.7, 0.7), body.r.uniform(-0.28, 0.28), 0.03 + 0.12 * (i // 4)), (0.24, 0.17, 0.12))
    for s in (1, -1):
        body.log((L - 0.2, s * 0.42, 0), (L + 1.15, s * 0.36, 0.0), 0.035, 0.03, "plank")
    tilt = turn3(0, math.radians(9), 0)
    for p, f, uv, t, mat, sm in body.parts:
        m.parts.append((p @ tilt.T + [0, 0, 0.5], f, uv, t, mat, sm))
    m.log((0, -W - 0.2, 0.43), (0, W + 0.2, 0.43), 0.035, mat="iron")
    for s in (1, -1):
        wheel(m, (0, s * (W + 0.14), 0.43), 0.40)
    m.tufts([(m.r.normal(0, 0.2), W + 0.22, 0) for _ in range(7)])
    render(n, m)


@piece
def stall(n):
    m = Model(31)
    W, D = 1.05, 0.42
    m.planks((-W, -D, 0.62), (2 * W, 0, 0), (0, 2 * D, 0), 5, 0.05)
    m.planks((-W, D - 0.05, 0.05), (0, 0, 0.55), (2 * W, 0, 0), 11)
    m.planks((W - 0.04, D - 0.05, 0.05), (0, 0, 0.55), (0, -2 * D + 0.1, 0), 5)
    for x in (-W, W):
        m.log((x, -D, 0), (x, -D, 1.75), 0.04, mat="wood")
        m.log((x, D + 0.1, 0), (x, D + 0.1, 1.42), 0.04, mat="wood")
    stripes = 9
    for i in range(stripes):
        a, b = -W - 0.12 + i * (2 * W + 0.24) / stripes, -W - 0.12 + (i + 1) * (2 * W + 0.24) / stripes

        def awning(u, v):
            x = a + (b - a) * u
            y = -D - 0.08 + v * (2 * D + 0.5)
            fringe = np.clip((v - 0.9) / 0.1, 0, 1)
            zz = 1.76 - 0.36 * np.minimum(v, 0.9) / 0.9 - 0.06 * np.sin(np.minimum(v, 0.9) / 0.9 * np.pi) * (1 + 0.4 * np.cos((x) * 5)) \
                - fringe * (0.17 + 0.02 * np.sin(u * np.pi))
            return np.stack([x, np.where(v > 0.9, -D - 0.08 + 0.9 * (2 * D + 0.5) + fringe * 0.02, y), zz], -1)
        m.sheet(awning, 8, 60, "red" if i % 2 else "cover", dirty(90 + i, 0.15), (0.3, 1.3))
    for x in (-0.8, -0.55, -0.3):
        m.lathe((x, m.r.uniform(-0.1, 0.2), 0.645), [(0, 0), (0.07, 0), (0.1, 0.09), (0.05, 0.18), (0.06, 0.22), (0, 0.2)], "clay", 14)
    m.box((0.1, 0.05, 0.72), (0.34, 0.26, 0.14))
    m.box((0.1, 0.05, 0.795), (0.28, 0.2, 0.02), "red")
    m.drape((0.6, 0.0, 0.64), (0.16, 0.14, 0.12))
    m.box((0.82, 0.12, 0.68), (0.3, 0.05, 0.03), "steel", (0, 0, 30))
    render(n, m)


# ---------------------------------------------------------------- Nicklas's forge and Lucy's tent

def plate(m, centre, points, mat="emblem", tone=1.0):
    """A thin flat emblem facing the viewer's left (+y): points are (across, up), seen as a fan from their middle."""
    c = V(centre, float)
    p = [c] + [c + [x, 0, z] for x, z in points]
    n = len(points)
    m.add(p, [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)], mat, None, tone, False)


def star(m, centre, size, mat="emblem"):
    """An eight-pointed star with longer upright points."""
    pts = []
    for i in range(16):
        a = i / 16 * 2 * np.pi
        r = size * (1.0 if i % 8 == 4 else 0.75 if i % 4 == 0 else 0.45 if i % 2 == 0 else 0.17)
        pts.append((math.cos(a) * r, math.sin(a) * r * (1.25 if i % 8 == 4 else 1)))
    plate(m, centre, pts, mat)


def crescent(m, centre, r, mat="emblem"):
    a = np.linspace(math.radians(195), math.radians(345), 14)
    outer = [(math.cos(t) * r, math.sin(t) * r) for t in a]
    inner = [(x, z + r * 0.34 * math.sin(math.pi * i / 13)) for i, (x, z) in enumerate(outer)]
    c = V(centre, float)
    p = [c + [x, 0, z] for x, z in outer] + [c + [x, 0, z] for x, z in inner]
    m.add(p, [[i, i + 1, 15 + i, 14 + i] for i in range(13)], mat, None, 1.0, False)


def banner(m, x, y, top, width, drop, mat, ragged=0.0, trim="emblem"):
    """A cloth hanging from a rod along x, ending in a point (or torn tails)."""
    def cloth(u, v):
        px = x + (u - 0.5) * width * (1 - 0.05 * v)
        low = drop * (1 - 0.22 * np.abs(u - 0.5) * 2) - ragged * (0.5 + 0.5 * np.sin(u * 23)) * np.abs(np.sin(u * 7))
        return np.stack([px, y + 0.025 * np.sin(u * 9 + v * 4) - 0.01, top - v * low], -1)
    m.sheet(cloth, 24, 24, mat, dirty(int(abs(x * 13 + top * 7)) % 90, 0.25), (width, drop))
    for edge in (0.0, 1.0):
        pts = [cloth(np.array(edge), np.array(v)) + [0, 0.012, 0] for v in np.linspace(0, 1, 9)]
        m.path(pts, [0.014] * 9, trim, 6, 0.8)
    pts = [cloth(np.array(u), np.array(1.0)) + [0, 0.012, 0] for u in np.linspace(0, 1, 13)]
    m.path(pts, [0.012] * 13, trim, 6, 0.8)
    m.log((x - width / 2 - 0.08, y, top + 0.02), (x + width / 2 + 0.08, y, top + 0.02), 0.028, mat="wood")


@piece
def furnace(n):
    """A stone forge with an arched mouth and a chimney. The spot is just under the front of the mouth."""
    m = Model(61)

    def course(x0, x1, y, z, h, depth, tone=None, mat="hearth"):
        x = x0
        while x < x1 - 0.04:
            w = min(m.r.uniform(0.17, 0.3), x1 - x)
            if x1 - x - w < 0.09:
                w = x1 - x
            m.box((x + w / 2, y - depth / 2, z + h / 2), (w - 0.015, depth, h - 0.012), mat,
                  jitter=0.012, tone=m.r.uniform(0.45, 0.85) if tone is None else tone, bevel=0.03)
            x += w

    def side(x, y0, y1, z, h):
        y = y0
        while y < y1 - 0.04:
            d = min(m.r.uniform(0.2, 0.34), y1 - y)
            if y1 - y - d < 0.1:
                d = y1 - y
            m.box((x, y + d / 2, z + h / 2), (0.2, d - 0.015, h - 0.012), "hearth", jitter=0.012,
                  tone=m.r.uniform(0.45, 0.85), bevel=0.03)
            y += d

    for k in range(3):                                   # the base
        course(-0.88, 0.88, 0.14, k * 0.19, 0.19, 0.24)
        side(0.78, -0.95, -0.1, k * 0.19, 0.19)
        side(-0.78, -0.95, -0.1, k * 0.19, 0.19)
    m.box((0, -0.42, 0.56), (1.8, 1.14, 0.08), "stone", tone=0.7, bevel=0.025)    # hearth slab
    for k in range(5):                                   # walls beside the mouth
        z = 0.6 + k * 0.17
        course(-0.82, -0.42, 0.02, z, 0.17, 0.28)
        course(0.42, 0.82, 0.02, z, 0.17, 0.28)
        side(0.72, -0.9, -0.26, z, 0.17)
        side(-0.72, -0.9, -0.26, z, 0.17)
    m.box((0, -0.78, 1.05), (1.3, 0.2, 1.0), "char", tone=0.7)                    # the soot-black back
    for i in range(9):                                   # the arch
        a = math.pi * (i + 0.5) / 9
        x, z = -math.cos(a) * 0.5, 1.12 + math.sin(a) * 0.42
        m.box((x, -0.11, z), (0.17, 0.3, 0.2), "hearth", (0, 90 - math.degrees(a), 0), jitter=0.01,
              tone=m.r.uniform(0.6, 0.95), bevel=0.03)
    for k in range(3):                                   # the hood above the arch, stepping in
        z = 1.45 + k * 0.17
        half = 0.8 - k * 0.1
        inner = (0.42, 0.2, 0.0)[k]
        if inner:
            course(-half, -inner, -0.02, z, 0.17, 0.3)
            course(inner, half, -0.02, z, 0.17, 0.3)
        else:
            course(-half, half, -0.02, z, 0.17, 0.3)
        side(half - 0.08, -0.85, -0.3, z, 0.17)
        side(-half + 0.08, -0.85, -0.3, z, 0.17)
    m.box((0, -0.5, 1.93), (1.3, 0.8, 0.1), "stone", tone=0.75, bevel=0.03)
    for k in range(5):                                   # the chimney
        z = 1.98 + k * 0.18
        half = 0.44 - k * 0.022
        course(-half, half, -0.14, z, 0.18, 0.62 - k * 0.04)
    m.box((0, -0.46, 2.93), (0.86, 0.72, 0.09), "stone", tone=0.7, bevel=0.025)
    m.box((0, -0.14, 2.28), (0.22, 0.04, 0.3), "dark")                            # a small niche
    for i in range(5):
        a = math.pi * (i + 0.5) / 5
        m.box((-math.cos(a) * 0.15, -0.12, 2.43 + math.sin(a) * 0.1), (0.1, 0.06, 0.09), "hearth",
              (0, 90 - math.degrees(a), 0), tone=0.9)
    for _ in range(90):                                  # the bed of coals
        x, y = m.r.uniform(-0.36, 0.36), m.r.uniform(-0.55, 0.06)
        m.stone((x, y, 0.62 + 0.05 * m.r.random()), m.r.uniform(0.03, 0.065),
                "ember" if m.r.random() < 0.55 else "char")
    m.log((0.1, -0.2, 0.68), (0.52, 0.34, 0.62), 0.018, mat="iron")              # tongs left in the fire
    m.log((0.06, -0.2, 0.68), (0.46, 0.36, 0.62), 0.018, mat="iron")
    for _ in range(14):                                  # coal and offcuts at the foot
        m.stone((m.r.uniform(-1.05, -0.8), m.r.uniform(0.0, 0.35), 0.04), m.r.uniform(0.04, 0.08), "char")
    render(n, m)


@piece
def spear_rack(n):
    m = Model(62)
    for x in (-0.55, 0.55):
        m.log((x, -0.2, 0), (x, 0.02, 1.3), 0.04, mat="wood")
        m.log((x, 0.24, 0), (x, -0.02, 1.3), 0.035, mat="wood")
    for z, y in ((0.42, 0.14), (1.08, 0.02)):
        m.log((-0.68, y, z), (0.68, y, z), 0.035, mat="wood")
    for i, x in enumerate((-0.42, -0.14, 0.14, 0.42)):
        a = V([x + m.r.uniform(-0.03, 0.03), 0.28, 0.02])
        b = V([x + m.r.uniform(-0.08, 0.08), -0.05, 1.95 + m.r.uniform(-0.1, 0.18)])
        m.log(a, b, 0.02, mat="wood", ends=None)
        d = (b - a) / np.linalg.norm(b - a)
        m.log(b, b + d * 0.1, 0.028, 0.02, "iron", wobble=0)
        m.log(b + d * 0.08, b + d * 0.22, 0.02, 0.06, "steel", sides=4, wobble=0, tone=0.7)
        m.log(b + d * 0.22, b + d * 0.46, 0.06, 0.004, "steel", sides=4, wobble=0, tone=0.7)
    render(n, m)


@piece
def hammer_banner(n):
    m = Model(65)
    m.log((0, -0.06, -0.05), (0, -0.06, 2.45), 0.045, 0.035, "wood")
    m.log((0, -0.06, 2.45), (0, -0.06, 2.72), 0.05, 0.003, "iron", sides=4, wobble=0)
    for a in (0.3, 2.4, 4.5):
        m.stone((math.cos(a) * 0.14, math.sin(a) * 0.14 - 0.06, 0.05), 0.09)
    banner(m, 0, 0.0, 2.2, 0.78, 1.35, "red", ragged=0.16, trim="iron")
    for turn in (-42, 42):                               # two crossed hammers
        t = math.radians(turn)
        d = V([math.sin(t), 0, math.cos(t)])
        c = V([0, 0.06, 1.62])
        m.log(c - d * 0.27, c + d * 0.2, 0.026, mat="bone", wobble=0)
        m.box(c + d * 0.22, (0.24, 0.05, 0.12), "bone", (0, turn, 0), tone=0.9)
    render(n, m)


def flagstones(m, w, d, seed):
    """A patch of trodden flagstones with a ragged edge."""
    r = np.random.default_rng(seed)
    y = -d
    row = 0
    while y < d:
        h = r.uniform(0.3, 0.46)
        x = -w - (row % 2) * 0.2
        while x < w:
            l = r.uniform(0.3, 0.6)
            cx, cy = x + l / 2, y + h / 2
            edge = (cx / w) ** 4 + (cy / d) ** 4
            if edge < 0.75 or r.random() > (edge - 0.75) * 1.6:
                m.box((cx, cy, 0.012 + r.uniform(0, 0.006)), (l - 0.035, h - 0.035, 0.045), "stone",
                      (0, 0, r.uniform(-4, 4)), jitter=0.014, tone=r.uniform(0.42, 0.72), bevel=0.02)
            x += l
        y += h
        row += 1


@piece
def mystic_floor(n):
    m = Model(67)
    flagstones(m, 2.0, 1.5, 67)
    render(n, m, shadow=False)


def candle(m, x, y, z, h, r=0.028):
    m.log((x, y, z), (x, y, z + h), r, r * 0.9, "bone", sides=8, wobble=0.04, tone=1.15)
    m.lathe((x, y, z + h), [(0, 0.005), (0.02, 0.03), (0.013, 0.065), (0, 0.11)], "flame", 8, tone=1.0)


def herbs(m, x, y, z, length, seed):
    """A bunch of drying herbs hanging head down."""
    r = np.random.default_rng(seed)
    m.log((x, y, z + 0.08), (x, y, z - 0.06), 0.008, mat="rope")
    n = 150
    t = r.random(n)
    spread = 0.03 + 0.09 * t
    p = np.stack([x + r.normal(0, 1, n) * spread * 0.6, y + r.normal(0, 1, n) * spread * 0.5, z - 0.05 - t * length], 1)
    m.leaves(p, 0.035, "needle" if seed % 2 else "straw", up=0.1)


def mystic_tent():
    """Lucy's tent: a star-strewn cloth roof on rough poles, with shelves of books at the back."""
    back, roof = Model(68), Model(69)
    sides = {-1: Model(78), 1: Model(79)}                # each drawn by itself, to be sorted by where it stands
    W, D = 1.75, 1.05
    F = 0.55                                             # the roof ends soon in front, so that Lucy is seen
    for x in (-W, -0.6, 0.6, W):
        back.log((x, -D, -0.05), (x, -D, 2.1), 0.05, 0.045, "wood", wobble=0.2)
    back.log((-W - 0.15, -D, 2.06), (W + 0.15, -D, 2.08), 0.045, mat="wood")

    def wall(u, v):
        x = -W + u * 2 * W
        return np.stack([x, -D - 0.06 + 0.07 * np.sin(u * 31) * v, 2.08 - v * 2.06], -1)
    back.sheet(wall, 70, 14, "night", dirty(73, 0.35), (3.5, 2.1))
    r = back.r
    for x0 in (-1.45, 0.5):                              # two bookcases
        for z in (0.45, 0.82, 1.19):
            back.box((x0 + 0.47, -D + 0.2, z), (1.0, 0.28, 0.04))
            x = x0 + 0.04
            while x < x0 + 0.9:
                w, h = r.uniform(0.04, 0.085), r.uniform(0.17, 0.3)
                back.box((x + w / 2, -D + 0.22, z + 0.02 + h / 2), (w - 0.008, 0.2, h),
                         str(r.choice(["red", "hide", "blue", "hide", "plank"])), (0, r.uniform(-4, 4), 0),
                         tone=r.uniform(0.8, 1.3))
                x += w + (0.06 if r.random() < 0.1 else 0)
        for x in (x0 - 0.02, x0 + 0.96):
            back.box((x, -D + 0.2, 0.72), (0.05, 0.3, 1.44))
    for x in (-0.18, 0.2):                               # scrolls in a basket behind her
        for k in range(4):
            back.log((x + r.uniform(-0.05, 0.05), -D + 0.2, 0.2), (x + r.uniform(-0.12, 0.12), -D + 0.28, 0.62),
                     0.032, mat="bone", sides=8, tone=0.8)
    crate(back, 0.0, -D + 0.25, 0.4, 0, 4)
    for x, y, turn, s in ((-1.6, -0.3, 8, 0.46), (1.76, -0.3, -6, 0.48), (1.78, 0.22, 12, 0.4)):
        crate(back, x, y, s, 0, turn)
        back.box((x, y + s * 0.52, s * 0.6), (0.06, 0.025, 0.07), "gold", (0, 0, turn))
    crate(back, 1.76, -0.28, 0.32, 0.48, 15)

    # front poles and roof
    for side, m in sides.items():
        x = side * (W + 0.05)
        m.log((x, F, -0.05), (x + 0.04 * side, F + 0.02, 2.5), 0.055, 0.045, "wood", wobble=0.25)
        m.log((x, F, 1.9), (x - 0.3 * side, F, 2.4), 0.026, mat="wood")
        m.log((x + 0.04 * side, F, 2.4), (x + 0.45 * side, F + 0.5, 0.02), 0.01, mat="rope", ends=None)
    roof.log((-W - 0.25, F, 2.39), (W + 0.25, F, 2.43), 0.04, mat="wood")

    def top(u, v):
        x = -W - 0.2 + u * (2 * W + 0.4)
        y = -D - 0.1 + v * (D + F + 0.14)
        z = 2.12 + 0.33 * v - 0.09 * np.sin(np.pi * v) - 0.06 * np.sin(np.pi * u * 2) ** 2
        return np.stack([x, y, z + ripple(u, v, 8, 0.014)], -1)
    roof.sheet(top, 60, 40, "night", dirty(74, 0.2), (3.6, 2.2))
    for u, v in ((0.12, 0.3), (0.3, 0.62), (0.47, 0.25), (0.63, 0.55), (0.82, 0.35), (0.9, 0.75), (0.2, 0.82)):
        c = top(np.array(u), np.array(v)) + [0, 0, 0.015]
        for a, b in (((-0.07, 0), (0.07, 0)), ((0, -0.07), (0, 0.07))):
            roof.log(c + [a[0], a[1], 0], c + [b[0], b[1], 0], 0.011, mat="gold", ends=None)

    def swag(u, v):                                      # the scalloped edge in front, with its fringe
        e = top(u, np.ones_like(u))
        low = 0.06 + 0.13 * np.abs(np.cos(np.pi * u * 2)) ** 3
        return e + np.stack([0 * u, 0.03 * np.sin(u * 40) * v + 0.02, -low * v], -1)
    roof.sheet(swag, 80, 8, "night", dirty(75, 0.25), (3.6, 0.4))
    edge = [swag(np.array(u), np.array(1.0)) + [0, 0.01, 0] for u in np.linspace(0, 1, 41)]
    roof.path(edge, [0.016] * 41, "gold", 6, 0.75)
    for u in np.linspace(0.01, 0.99, 120):
        p = swag(np.array(u), np.array(1.0))
        roof.log(p, p - [0, -0.01, roof.r.uniform(0.04, 0.09)], 0.006, 0.002, "straw", sides=4)
    for side in (-1, 1):                                 # curtains gathered at the sides
        def curtain(u, v, side=side):
            y = F - 0.05 - u * 1.2 * (0.25 + 0.75 * np.abs(v - 0.55) ** 0.8)
            x = side * (W + 0.05 + 0.05 * np.sin(u * 22) + 0.08 * u)
            return np.stack([x, y, 2.36 - v * 2.32], -1)
        sides[side].sheet(curtain, 26, 30, "night", dirty(76 + side, 0.4), (1.6, 2))

    banner(roof, -1.05, F + 0.09, 2.35, 0.62, 1.0, "night")
    star(roof, (-1.05, F + 0.135, 1.99), 0.2)
    for k, x in enumerate((-1.6,)):                       # by the left pole, clear of anyone's head
        herbs(roof, x, F + 0.04, 2.28 - 0.05 * (k % 2), 0.3 + 0.06 * (k % 3), k)
    lx, ly, lz = 0.95, F + 0.05, 1.7                    # a hanging lantern
    roof.log((lx, ly, 2.4), (lx, ly, lz + 0.26), 0.008, mat="iron", ends=None)
    roof.lathe((lx, ly, lz), [(0, 0), (0.1, 0.02), (0.1, 0.04), (0, 0.04)], "gold", 8)
    roof.lathe((lx, ly, lz + 0.2), [(0, 0.09), (0.11, 0.0), (0.11, 0.02), (0, 0.02)], "gold", 8)
    for a in range(4):
        dx, dy = math.cos(a * math.pi / 2 + 0.78) * 0.08, math.sin(a * math.pi / 2 + 0.78) * 0.08
        roof.log((lx + dx, ly + dy, lz), (lx + dx, ly + dy, lz + 0.22), 0.009, mat="gold")
    roof.lathe((lx, ly, lz + 0.05), [(0, 0), (0.04, 0.03), (0.035, 0.09), (0, 0.15)], "flame", 8, tone=1.0)
    return {"mystic_back": back, "mystic_roof": roof, "mystic_left": sides[-1], "mystic_right": sides[1]}


def mystic_part(n):
    parts = mystic_tent()
    model = parts.pop(n)
    rest = Model(0)
    for other in parts.values():
        rest.parts += other.parts
    render(n, model, rest, shadow=n == "mystic_roof")


for _n in ("mystic_back", "mystic_roof", "mystic_left", "mystic_right"):
    PIECES[_n] = mystic_part


@piece
def mystic_table(n):
    m = Model(70)
    W, D = 0.9, 0.2
    m.planks((-W, -D, 0.6), (2 * W, 0, 0), (0, 2 * D, 0), 3, 0.055)
    for x in (-W + 0.08, -0.45, 0.45, W - 0.08):
        for y in (-D + 0.06, D - 0.06):
            m.log((x, y, 0), (x, y, 0.6), 0.04, mat="wood")
    m.log((-W, D - 0.06, 0.2), (W, D - 0.06, 0.2), 0.028, mat="wood")

    def over(u, v):                                      # the cloth hanging over the middle
        x = -0.12 + u * 0.82
        a = v * (2 * D + 0.5)
        y = np.where(a < 2 * D, -D + a, D + 0.012 + 0.015 * np.sin(u * 19))
        z = np.where(a < 2 * D, 0.638, 0.638 - (a - 2 * D) - np.where(a >= 2 * D + 0.45, 0.08 * np.abs(u - 0.5), 0))
        return np.stack([x + 0 * a, y, z], -1)
    m.sheet(over, 30, 40, "night", dirty(77, 0.15), (0.8, 0.9))
    for u in (0.0, 1.0):
        m.path([over(np.array(u), np.array(v)) + [0, 0.012, 0.01] for v in np.linspace(0, 1, 11)], [0.013] * 11, "gold", 6, 0.8)
    m.path([over(np.array(u), np.array(1.0)) + [0, 0.012, 0] for u in np.linspace(0, 1, 9)], [0.013] * 9, "gold", 6, 0.8)
    star(m, (0.29, D + 0.045, 0.42), 0.13)
    crescent(m, (0.29, D + 0.046, 0.36), 0.15)
    for x, z in ((0.02, 0.5), (0.56, 0.52), (0.07, 0.24), (0.52, 0.22)):
        star(m, (x, D + 0.045, z), 0.04)
    ax, az = -0.42, 0.63                                 # the armillary sphere
    m.lathe((ax, 0, az), [(0, 0), (0.11, 0), (0.09, 0.03), (0.02, 0.05), (0.018, 0.13), (0, 0.13)], "gold", 16)
    for axis in ((0, 0, 1), (1, 0, 0.25), (0.3, 1, -0.2), (1, 1, 1)):
        m.ring((ax, 0, az + 0.3), axis, 0.17, 0.012, "gold", 30)
    m.stone((ax, 0, az + 0.3), 0.045, "gold", rough=0.02, tone=1.3)
    for dx, dy, h, rr, tx in ((0, 0, 0.3, 0.05, 0), (0.09, 0.04, 0.19, 0.037, 0.06), (-0.09, 0.02, 0.22, 0.04, -0.07),
                              (0.02, -0.07, 0.17, 0.032, 0.02), (0.05, 0.09, 0.11, 0.028, 0.05)):   # crystals
        a, b = V([-0.83 + dx, dy, 0.63]), V([-0.83 + dx + tx, dy, 0.63 + h])
        m.log(a, b, rr, rr * 0.9, "crystal", sides=6, wobble=0, ends=None, tone=1.0)
        m.log(b, b + (b - a) * 0.3, rr * 0.9, 0.003, "crystal", sides=6, wobble=0, ends=None, tone=1.5)
    for x, y, h in ((-0.16, 0.06, 0.2), (0.78, -0.02, 0.24), (0.88, 0.07, 0.14), (0.84, -0.09, 0.18)):
        candle(m, x, y, 0.63, h)
    m.box((0.32, 0.0, 0.665), (0.3, 0.22, 0.05), "hide", (0, 0, -12))            # an open ledger
    m.box((0.32, 0.0, 0.695), (0.27, 0.19, 0.015), "bone", (0, 0, -12))
    for x in (0.58, 0.64):
        m.log((x, -0.1, 0.66), (x + 0.08, 0.12, 0.66), 0.028, mat="bone", sides=8)
    m.planks((-1.55, -0.08, 0.3), (0.34, 0, 0), (0, 0.3, 0), 2)                  # a stool of candles
    for x in (-1.52, -1.25):
        m.log((x, 0.07, 0), (x, 0.07, 0.3), 0.03, mat="wood")
    for x, y, h in ((-1.47, 0.02, 0.16), (-1.36, 0.1, 0.22), (-1.27, 0.0, 0.11)):
        candle(m, x, y, 0.32, h, 0.034)
    render(n, m)


# ---------------------------------------------------------------- Nicklas's smithy house

def stone_course(m, x0, x1, y, z, h, depth, mat="hearth"):
    x = x0
    while x < x1 - 0.04:
        w = min(m.r.uniform(0.2, 0.36), x1 - x)
        if x1 - x - w < 0.1:
            w = x1 - x
        m.box((x + w / 2, y, z + h / 2), (w - 0.015, depth * m.r.uniform(0.92, 1.08), h - 0.012), mat,
              jitter=0.012, tone=m.r.uniform(0.45, 0.85), bevel=0.03)
        x += w


def house_wall(m, L, window=()):
    """A wall from x = -L/2 to L/2, facing +y: stone below, a timber frame above, and a strip of shingles."""
    a = -L / 2
    for k in range(4):
        stone_course(m, a, -a, 0, k * 0.2, 0.2, 0.3)
    n = max(2, round(L / 1.15))
    xs = [a + L * i / n for i in range(n + 1)]
    for i in range(n):
        x0, x1 = xs[i], xs[i + 1]
        if i in window:
            m.box(((x0 + x1) / 2, -0.06, 1.5), (x1 - x0, 0.05, 1.4), "dark")
            for x in np.linspace(x0 + 0.22, x1 - 0.22, 4):
                m.log((x, 0.02, 1.2), (x, 0.02, 1.8), 0.016, mat="iron")
            for z in (1.18, 1.82):
                m.box(((x0 + x1) / 2, 0.02, z), (x1 - x0 - 0.3, 0.14, 0.09), "wood")
            m.planks((x0, -0.02, 0.8), (0, 0, 0.34), (x1 - x0, 0, 0), 5, mat="plank")
            m.planks((x0, -0.02, 1.86), (0, 0, 0.34), (x1 - x0, 0, 0), 5, mat="plank")
        else:
            m.planks((x0, -0.04, 0.8), (0, 0, 1.4), (x1 - x0, 0, 0), 6, mat="plank")
            if i % 3 == 0:
                m.log((x0 + 0.06, 0.04, 0.84), (x1 - 0.06, 0.04, 2.14), 0.045, mat="wood", wobble=0.08)
    for x in xs:
        m.log((x, 0.05, 0.75), (x, 0.05, 2.3), 0.08, 0.075, "wood", wobble=0.1)
    m.log((a - 0.1, 0.06, 0.82), (-a + 0.1, 0.06, 0.82), 0.065, mat="wood", wobble=0.08)
    m.log((a - 0.15, 0.06, 2.22), (-a + 0.15, 0.06, 2.22), 0.085, mat="wood", wobble=0.08)
    for x in xs:                                          # rafter ends carrying the eave
        m.log((x, -0.25, 2.55), (x, 0.55, 2.28), 0.05, mat="wood")
    for row in range(3):                                  # shingles
        y, z = -0.28 + row * 0.27, 2.62 - row * 0.09
        x = a - 0.2
        while x < -a + 0.2:
            w = m.r.uniform(0.17, 0.27)
            m.box((x + w / 2, y + m.r.uniform(-0.03, 0.03), z), (w - 0.015, 0.36, 0.035), "greywood",
                  (-18, m.r.uniform(-3, 3), 0), tone=m.r.uniform(0.45, 0.9))
            x += w


def round_shield(m, centre, r, mat="red"):
    """Facing +y."""
    c = V(centre, float)
    t = np.arange(18) / 18 * 2 * np.pi
    p = [c + [0, 0.05, 0]] + [c + [math.cos(a) * r, 0, math.sin(a) * r] for a in t]
    m.add(p, [[0, 1 + i, 1 + (i + 1) % 18] for i in range(18)], mat, None, 1.0, False)
    m.ring(c, (0, 1, 0), r, 0.022, "iron", 26)
    m.stone(c + [0, 0.06, 0], 0.07, "iron", rough=0.02)


def hung_sword(m, x, y, z, length=0.75):
    m.box((x, y, z - length / 2), (0.06, 0.02, length), "steel", tone=0.65)
    m.box((x, y, z + 0.02), (0.22, 0.04, 0.04), "iron")
    m.log((x, y, z + 0.03), (x, y, z + 0.2), 0.02, mat="hide")
    m.stone((x, y, z + 0.23), 0.03, "iron", rough=0.02)


def hung_tool(m, x, y, z, kind):
    m.stone((x, y - 0.01, z + 0.04), 0.022, "iron", rough=0.02)
    if kind == 0:                                         # hammer
        m.log((x, y, z), (x, y, z - 0.42), 0.018, mat="wood")
        m.box((x, y, z - 0.45), (0.17, 0.07, 0.09), "iron")
    elif kind == 1:                                       # tongs
        for s in (-1, 1):
            m.log((x - 0.05 * s, y, z), (x + 0.03 * s, y, z - 0.38), 0.013, mat="iron")
            m.log((x + 0.03 * s, y, z - 0.38), (x, y, z - 0.55), 0.013, mat="iron")
    else:                                                 # horseshoes
        for dz in (0.1, 0.27):
            t = np.linspace(-0.25, math.pi + 0.25, 12)
            m.path([V([x + math.cos(a) * 0.08, y, z - dz + math.sin(a) * 0.09]) for a in t], [0.016] * 12, "iron", 6)


@piece
def house_back(n):
    m = Model(81)
    house_wall(m, 7.4, window=(4,))
    y = 0.18
    m.box((-0.15, y - 0.02, 1.62), (2.0, 0.05, 0.08), "wood")      # a rail of tools over the bench
    for i, x in enumerate(np.linspace(-1.0, 0.7, 8)):
        hung_tool(m, x, y, 1.56, (0, 1, 1, 0, 2, 1, 0, 2)[i])
    for x in (2.55, 2.85):
        hung_sword(m, x, y, 1.75)
    round_shield(m, (3.3, y, 1.55), 0.27)
    render(n, m)


@piece
def house_side(n):
    """The left wall, which runs along y and faces +x."""
    m = Model(82)
    house_wall(m, 4.9)
    y = 0.18
    round_shield(m, (-0.9, y, 1.55), 0.3, "blue")
    for x in (-1.12, -0.68):
        hung_sword(m, x, y + 0.08, 1.9, 0.8)
    for x, mat in ((0.35, "red"), (1.5, "hide")):
        round_shield(m, (x, y, 1.5), 0.25, mat)
    for x in (-1.9, 0.9):
        m.log((x, y - 0.03, 1.95), (x + 0.04, y - 0.03, 0.9), 0.025, mat="wood")
        m.box((x + 0.1, y, 1.86), (0.22, 0.03, 0.26), "iron", (0, 8, 0))
    render(n, m.swapped())


@piece
def house_post(n):
    m = Model(83)
    stone_course(m, -0.16, 0.16, 0, 0, 0.22, 0.3)
    m.log((0, 0, 0.15), (0, 0, 2.3), 0.085, 0.07, "wood")
    m.log((0, 0, 1.75), (0.38, 0, 2.05), 0.035, mat="wood")
    m.log((-0.02, 0, 2.05), (0.46, 0, 2.05), 0.04, mat="wood")
    lx = 0.4                                              # a lantern
    m.log((lx, 0, 2.04), (lx, 0, 1.82), 0.008, mat="iron", ends=None)
    m.lathe((lx, 0, 1.54), [(0, 0), (0.09, 0.02), (0.09, 0.04), (0, 0.04)], "iron", 6)
    m.lathe((lx, 0, 1.76), [(0, 0.09), (0.12, 0.0), (0.12, 0.02), (0, 0.02)], "iron", 6)
    for a in range(4):
        dx, dy = math.cos(a * math.pi / 2 + 0.78) * 0.075, math.sin(a * math.pi / 2 + 0.78) * 0.075
        m.log((lx + dx, dy, 1.56), (lx + dx, dy, 1.78), 0.009, mat="iron")
    m.lathe((lx, 0, 1.59), [(0, 0), (0.04, 0.03), (0.035, 0.09), (0, 0.15)], "flame", 8, tone=1.0)
    render(n, m)


@piece
def house_sill(n):
    """A low stone wall along x, at the open front of the house."""
    m = Model(84)
    for k in range(2):
        stone_course(m, -0.8, 0.8, 0, k * 0.17, 0.17, 0.3)
    m.log((-0.85, 0, 0.37), (0.85, 0, 0.37), 0.06, mat="wood")
    render(n, m)


@piece
def house_sill_y(n):
    m = Model(85)
    for k in range(2):
        stone_course(m, -1.2, 1.2, 0, k * 0.17, 0.17, 0.3)
    m.log((-1.25, 0, 0.37), (1.25, 0, 0.37), 0.06, mat="wood")
    render(n, m.swapped())


@piece
def workbench(n):
    m = Model(86)
    m.planks((-1.0, -0.28, 0.62), (2.0, 0, 0), (0, 0.56, 0), 3, 0.07)
    for x in (-0.9, 0, 0.9):
        for y in (-0.2, 0.2):
            m.log((x, y, 0), (x, y, 0.62), 0.045, mat="wood")
    m.planks((-0.95, -0.22, 0.2), (1.9, 0, 0), (0, 0.44, 0), 3)
    for i in range(3):                                    # ingots
        for j in range(3 - i):
            m.box((-0.75 + j * 0.17 + i * 0.085, -0.05, 0.69 + i * 0.065), (0.14, 0.26, 0.06), "iron", bevel=0.02,
                  tone=m.r.uniform(0.9, 1.3))
    m.box((-0.05, 0.1, 0.72), (0.16, 0.12, 0.12), "iron")        # a vice
    m.log((-0.05, 0.15, 0.72), (-0.05, 0.36, 0.72), 0.018, mat="iron")
    m.box((0.45, -0.02, 0.675), (0.7, 0.07, 0.025), "steel", (0, 0, 14), tone=0.6)   # a blade being worked
    m.log((0.1, -0.11, 0.68), (-0.06, -0.15, 0.68), 0.022, mat="hide")
    m.log((0.55, 0.12, 0.68), (0.85, 0.16, 0.68), 0.018, mat="wood")
    m.box((0.87, 0.16, 0.69), (0.07, 0.15, 0.07), "iron")
    m.lathe((0.82, -0.14, 0.655), [(0, 0), (0.07, 0), (0.09, 0.1), (0.05, 0.16), (0, 0.16)], "clay", 12)
    for k in range(9):                                    # a sack and offcuts underneath
        m.stone((m.r.uniform(0.2, 0.8), m.r.uniform(-0.15, 0.15), 0.27), m.r.uniform(0.04, 0.07), "iron")
    m.drape((-0.55, 0, 0.23), (0.22, 0.18, 0.15))
    candle(m, -0.92, 0.12, 0.66, 0.16, 0.035)
    render(n, m)


@piece
def bellows(n):
    m = Model(87)
    for x in (-0.3, 0.3):
        m.log((x, 0, 0), (x, 0, 0.5), 0.05, mat="wood")
    m.box((0, 0, 0.5), (0.72, 0.5, 0.06), "plank")
    for k in range(5):                                    # the folds
        w = 0.62 - k * 0.02
        m.box((0.02, 0, 0.57 + k * 0.055), (w, 0.42 - k * 0.015, 0.035), "hide", (0, -k * 2.5, 0),
              tone=1.2 if k % 2 else 0.8)
    m.box((0, 0, 0.87), (0.7, 0.48, 0.06), "plank", (0, -12, 0))
    m.log((-0.3, 0, 0.93), (-0.62, 0, 1.12), 0.028, mat="wood")
    m.log((0.36, 0, 0.55), (0.72, 0, 0.6), 0.055, 0.025, "iron")
    render(n, m)


@piece
def grindstone(n):
    m = Model(88)
    c = V([0, 0, 0.58])
    t = np.arange(28) / 28 * 2 * np.pi
    for y, sign in ((-0.08, -1), (0.08, 1)):               # the wheel, turning around y
        p = [c + [0, y, 0]] + [c + [math.cos(a) * 0.36, y, math.sin(a) * 0.36] for a in t]
        f = [[0, 1 + i, 1 + (i + 1) % 28][::sign] for i in range(28)]
        m.add(p, f, "stone", None, 1.05, False)
    rim = [c + [math.cos(a) * 0.36, y, math.sin(a) * 0.36] for a in t for y in (-0.08, 0.08)]
    m.add(rim, [[2 * i, 2 * i + 1, (2 * i + 3) % 56, (2 * i + 2) % 56] for i in range(28)], "stone", None, 0.75, False)
    m.log((0, -0.24, 0.58), (0, 0.24, 0.58), 0.03, mat="iron")
    m.log((0, 0.24, 0.58), (0.14, 0.26, 0.46), 0.018, mat="iron")
    m.log((0.14, 0.26, 0.46), (0.14, 0.36, 0.46), 0.022, mat="wood")
    for y in (-0.18, 0.18):
        for x in (-0.3, 0.3):
            m.log((x * 1.4, y, 0), (0, y, 0.6), 0.04, mat="wood")
    m.log((-0.45, -0.18, 0.08), (0.45, -0.18, 0.08), 0.03, mat="wood")
    m.planks((-0.3, -0.14, 0.08), (0.6, 0, 0), (0, 0.28, 0), 2)
    render(n, m)


@piece
def quench_trough(n):
    m = Model(89)
    for y, z0 in ((-0.24, 0.06), (0.24, 0.06)):
        m.planks((-0.55, y, z0), (1.1, 0, 0), (0, 0, 0.36), 3, 0.06)
    for x in (-0.55, 0.55):
        m.planks((x, -0.24, 0.06), (0, 0.48, 0), (0, 0, 0.36), 3, 0.06)
    m.box((0, 0, 0.36), (1.06, 0.44, 0.02), "water")
    for x in (-0.38, 0.38):
        m.box((x, 0, 0.25), (0.07, 0.56, 0.38), "iron", bevel=0.006)
        m.box((x, 0, 0.04), (0.12, 0.62, 0.08), "wood")
    for x, lean in ((-0.15, -0.2), (0.02, 0.15), (0.22, 0.05)):   # blades cooling
        m.box((x, 0, 0.55), (0.055, 0.02, 0.45), "iron", (0, math.degrees(lean), 0), tone=1.3)
    render(n, m)


@piece
def coal_bin(n):
    m = Model(90)
    m.planks((-0.42, -0.4, 0.0), (0.84, 0, 0), (0, 0, 0.45), 3, 0.05)
    m.planks((-0.42, -0.4, 0.0), (0, 0.8, 0), (0, 0, 0.45), 3, 0.05)
    m.planks((-0.42, 0.4, 0.0), (0.84, 0, 0), (0, 0, 0.2), 2, 0.05)
    m.planks((0.42, -0.4, 0.0), (0, 0.8, 0), (0, 0, 0.2), 2, 0.05)
    for _ in range(130):
        x, y = m.r.uniform(-0.36, 0.36), m.r.uniform(-0.34, 0.34)
        z = max(0.04, 0.34 - (x + 0.2) ** 2 * 0.5 - (y + 0.2) ** 2 * 0.5)
        m.stone((x, y, z), m.r.uniform(0.04, 0.085), "char", tone=m.r.uniform(0.6, 1.5))
    for _ in range(12):
        m.stone((m.r.uniform(-0.3, 0.6), m.r.uniform(0.42, 0.56), 0.03), m.r.uniform(0.03, 0.055), "char")
    m.log((0.15, 0.1, 0.25), (0.55, 0.3, 0.85), 0.022, mat="wood")           # a shovel
    m.box((0.12, 0.09, 0.22), (0.18, 0.16, 0.03), "iron", (20, -40, 0))
    render(n, m)


@piece
def armour_stand(n):
    m = Model(91)
    for a in (0.5, 2.6, 4.7):
        m.log((math.cos(a) * 0.3, math.sin(a) * 0.3, 0), (0, 0, 0.18), 0.035, mat="wood")
    m.log((0, 0, 0.1), (0, 0, 1.2), 0.035, mat="wood")
    m.log((-0.3, 0, 1.12), (0.3, 0, 1.12), 0.03, mat="wood")
    m.lathe((0, 0, 0.68), [(0, 0), (0.17, 0.02), (0.15, 0.12), (0.22, 0.36), (0.23, 0.46), (0.12, 0.54), (0, 0.55)],
            "iron", 18, tone=1.2)
    m.ring((0, 0, 0.72), (0, 0, 1), 0.17, 0.022, "hide")
    for x in (-0.26, 0.26):
        m.stone((x, 0, 1.13), (0.13, 0.12, 0.09), "iron", rough=0.03)
    m.lathe((0, 0, 1.24), [(0.13, 0), (0.14, 0.04), (0.11, 0.15), (0.05, 0.22), (0, 0.24)], "steel", 16, tone=0.55)
    m.box((0, 0.125, 1.25), (0.03, 0.04, 0.14), "iron")
    render(n, m)


@piece
def smith_stores(n):
    m = Model(92)
    crate(m, -0.3, -0.45, 0.6, 0, 7)
    crate(m, -0.32, -0.45, 0.42, 0.6, -10)
    crate(m, 0.35, -0.5, 0.5, 0, -6)
    for x, y, z, w, turn in ((0.15, 0.2, 0.0, 0.68, 6),):
        m.box((x, y, z + 0.14), (w, 0.38, 0.28), "plank", (0, 0, turn))
        for dx in (-w / 2 + 0.07, w / 2 - 0.07):
            m.box((x + dx, y, z + 0.15), (0.05, 0.4, 0.3), "iron", (0, 0, turn))
        m.log((x - w / 2, y, z + 0.29), (x + w / 2, y, z + 0.29), 0.15, mat="plank", sides=12, wobble=0.02)
    barrel(m, -0.45, 0.35, 0.95)
    m.drape((0.42, -0.02, 0.0), (0.18, 0.16, 0.14))
    render(n, m)


@piece
def sword_barrel(n):
    m = Model(93)
    barrel(m, 0, 0, 1.05)
    for _ in range(7):
        a, d = m.r.uniform(0, 6.3), m.r.uniform(0.03, 0.12)
        x, y = math.cos(a) * d, math.sin(a) * d
        top = V([x * 2.6, y * 2.6, m.r.uniform(0.95, 1.15)])
        low = V([x, y, 0.4])
        m.log(low, top, 0.022, 0.022, "iron", sides=4, wobble=0)
        side = V([0.09, -0.09, 0])
        m.log(top - side, top + side, 0.018, mat="iron")
        m.log(top, top + (top - low) * 0.25, 0.022, mat="hide")
    render(n, m)


@piece
def smith_floor(n):
    m = Model(94)
    flagstones(m, 3.9, 2.55, 94)
    render(n, m, shadow=False)


# ---------------------------------------------------------------- around Lucy's tent

@piece
def candle_stand(n):
    m = Model(95)
    for a in (0.4, 2.5, 4.6):
        m.log((math.cos(a) * 0.22, math.sin(a) * 0.22, 0), (0, 0, 0.3), 0.022, mat="iron")
    m.log((0, 0, 0.25), (0, 0, 1.05), 0.028, mat="wood")
    m.lathe((0, 0, 1.03), [(0, 0), (0.17, 0.03), (0.17, 0.06), (0, 0.05)], "gold", 16)
    for x, y, h in ((0, 0, 0.3), (0.09, 0.05, 0.18), (-0.09, 0.03, 0.22), (0.02, -0.1, 0.14)):
        candle(m, x, y, 1.08, h, 0.035)
    render(n, m)


@piece
def book_pile(n):
    m = Model(96)
    for bx, by, k in ((-0.18, 0.05, 6), (0.16, -0.08, 4), (0.2, 0.2, 2)):
        z = 0.0
        for i in range(k):
            h = m.r.uniform(0.045, 0.075)
            turn = m.r.uniform(-25, 25)
            w, d = m.r.uniform(0.22, 0.3), m.r.uniform(0.17, 0.22)
            m.box((bx, by, z + h / 2), (w, d, h), str(m.r.choice(["red", "hide", "night", "plank"])), (0, 0, turn), tone=1.2)
            m.box((bx, by, z + h / 2), (w * 0.94, d * 1.03, h * 0.6), "bone", (0, 0, turn), tone=0.7)
            z += h
    candle(m, -0.18, 0.05, 0.36, 0.1, 0.03)
    for x, y in ((0.42, 0.02), (0.48, 0.14)):
        m.log((x - 0.14, y - 0.06, 0.04), (x + 0.14, y + 0.06, 0.04), 0.035, mat="bone", sides=8, tone=0.8)
    render(n, m)


@piece
def herb_frame(n):
    """A rack of drying herbs and jars."""
    m = Model(97)
    for x in (-0.6, 0.6):
        m.log((x, 0, 0), (x, 0, 1.75), 0.04, mat="wood", wobble=0.2)
    m.log((-0.72, 0, 1.68), (0.72, 0, 1.7), 0.032, mat="wood")
    for k, x in enumerate((-0.46, -0.23, 0.0, 0.23, 0.46)):
        herbs(m, x, 0.02, 1.6 - 0.04 * (k % 2), 0.32 + 0.07 * (k % 3), k + 3)
    m.planks((-0.6, -0.16, 0.45), (1.2, 0, 0), (0, 0.32, 0), 2)
    for x, mat in ((-0.42, "clay"), (-0.18, "blue"), (0.08, "clay"), (0.32, "red"), (0.48, "clay")):
        s = m.r.uniform(0.8, 1.15)
        m.lathe((x, m.r.uniform(-0.05, 0.05), 0.47), [(0, 0), (0.06 * s, 0), (0.09 * s, 0.09 * s), (0.04 * s, 0.17 * s),
                                                     (0.05 * s, 0.2 * s), (0, 0.19 * s)], mat, 14)
    m.drape((-0.2, 0.05, 0.0), (0.22, 0.2, 0.17))
    m.drape((0.25, -0.02, 0.0), (0.18, 0.18, 0.14))
    render(n, m)


@piece
def stash_floor(n):
    m = Model(98)
    flagstones(m, 0.85, 0.75, 98)
    render(n, m, shadow=False)


# ---------------------------------------------------------------- the village corner: ordinary things in dark browns

@piece
def cottage(n, turned=False):
    """A small stone house with a shingled roof. The spot is the middle of its front wall."""
    m = Model(101)
    W, D, H, R = 1.6, 2.2, 1.55, 2.75                    # half width, depth, height of walls and ridge
    front = Model(102)
    for k in range(7):                                   # the front wall, with room for door and window
        z = k * 0.22
        spans = [(-W, -0.95), (-0.25, 0.35), (1.15, W)] if 0.66 <= z < 1.32 else [(-W, -0.95), (-0.25, W)] if z < 1.32 else [(-W, W)]
        for a, b in spans:
            stone_course(front, a, b, -0.12, z, 0.22, 0.24, "fieldstone")
    m.join(front)
    side = Model(103)
    for k in range(7):
        stone_course(side, -D, -0.12, -0.12, k * 0.22, 0.22, 0.24, "fieldstone")
    m.join(side.swapped(), at=(W, 0, 0))
    m.box((0, -D / 2 - 0.12, H / 2), (2 * W - 0.14, D - 0.2, H), "dark")          # what is behind the windows
    m.box((-W + 0.1, -D / 2, H / 2), (0.2, D, H), "fieldstone")
    m.box((0, -D + 0.1, H / 2), (2 * W, 0.2, H), "fieldstone")
    # door
    m.planks((-0.95, -0.14, 0.04), (0, 0, 1.28), (0.7, 0, 0), 5, 0.05)
    for z in (0.32, 1.0):
        m.box((-0.6, -0.1, z), (0.68, 0.025, 0.07), "iron")
    m.stone((-0.37, -0.08, 0.66), 0.035, "iron", rough=0.02)
    for x in (-0.99, -0.21):
        m.box((x, -0.02, 0.68), (0.11, 0.2, 1.36), "wood")
    m.box((-0.6, -0.02, 1.4), (1.0, 0.22, 0.14), "wood")
    m.box((-0.6, 0.12, 0.04), (0.95, 0.4, 0.09), "fieldstone", bevel=0.03)
    # the lit window
    m.box((0.75, -0.18, 0.99), (0.8, 0.04, 0.66), "glass", tone=1.0)
    for x in (0.35, 0.75, 1.15):
        m.box((x, -0.11, 0.99), (0.045, 0.05, 0.68), "wood")
    for z in (0.66, 0.99, 1.32):
        m.box((0.75, -0.105, z), (0.86, 0.05, 0.045), "wood")
    m.box((0.75, 0.0, 0.61), (1.0, 0.24, 0.09), "fieldstone", bevel=0.03)
    # timber under the roof and the gable at the right end
    m.log((-W - 0.08, -0.03, H + 0.03), (W + 0.08, -0.03, H + 0.03), 0.075, mat="wood")
    m.log((W + 0.02, -D - 0.08, H + 0.03), (W + 0.02, 0.06, H + 0.03), 0.075, mat="wood")
    mid = -D / 2
    for k in range(9):                                   # boards of the gable
        z = H + 0.08 + k * 0.12
        half = (D / 2) * (1 - (z + 0.06 - H) / (R - H))
        if half > 0.06:
            m.box((W - 0.02, mid, z), (0.06, 2 * half, 0.11), "plank", tone=m.r.uniform(0.6, 1.1))
    m.log((W + 0.04, mid, H), (W + 0.04, mid, R - 0.1), 0.05, mat="wood")
    m.box((W + 0.02, mid - 0.34, H + 0.36), (0.05, 0.26, 0.28), "dark")
    # the roof
    for s in (1, -1):
        edge = mid + s * (D / 2 + 0.28)
        for row in range(8):
            t = (row + 0.5) / 8
            y = edge + (mid - edge) * t
            z = H - 0.1 + (R - H + 0.16) * t
            tilt = -s * math.degrees(math.atan2(R - H + 0.16, D / 2 + 0.28))
            x = -W - 0.2 - 0.07 * (row % 2)
            while x < W + 0.2:
                w = m.r.uniform(0.15, 0.25)
                m.box((x + w / 2, y + m.r.uniform(-0.015, 0.015), z + m.r.uniform(-0.008, 0.012)), (w - 0.014, 0.3, 0.035),
                      "shingle", (tilt, 0, m.r.uniform(-3, 3)), tone=m.r.uniform(0.5, 1.15))
                x += w
        m.add([(-W - 0.15, edge, H - 0.19), (W + 0.15, edge, H - 0.19), (W + 0.15, mid, R - 0.02), (-W - 0.15, mid, R - 0.02)],
              [[0, 1, 2, 3]], "char", None, 0.8, False)
        for x in (-W - 0.2, W + 0.2):
            m.log((x, edge, H - 0.12), (x, mid, R + 0.08), 0.055, mat="wood")
    m.log((-W - 0.28, mid, R + 0.1), (W + 0.28, mid, R + 0.1), 0.075, mat="wood")
    for k in range(7):                                   # chimney
        z = 2.0 + k * 0.2
        for dx, dy, sx, sy in ((0, 0.19, 0.52, 0.14), (0, -0.19, 0.52, 0.14), (0.19, 0, 0.14, 0.26), (-0.19, 0, 0.14, 0.26)):
            m.box((-0.85 + dx, mid - 0.3 + dy, z), (sx, sy, 0.19), "fieldstone", jitter=0.014, tone=m.r.uniform(0.55, 1.0), bevel=0.03)
    for x in np.linspace(-1.5, -1.15, 3):                # moss-grown stones and weeds at the foot
        m.stone((x, 0.14, 0.05), 0.11, "fieldstone")
    m.tufts([(x, 0.1, 0) for x in (-1.55, -1.1, 0.1, 0.5, 1.4, 1.65)] + [(W + 0.12, y, 0) for y in (-0.3, -1.2, -1.9)], 0.17)
    render(n, m.swapped() if turned else m)


@piece
def notice_board(n):
    m = Model(104)
    for x in (-0.55, 0.55):
        m.log((x, 0, 0), (x, 0, 1.75), 0.055, 0.05, "wood")
    m.planks((-0.55, -0.02, 0.6), (0, 0, 0.82), (1.1, 0, 0), 7, 0.05)
    for z in (0.58, 1.44):
        m.log((-0.62, 0.02, z), (0.62, 0.02, z), 0.035, mat="wood")
    for x, z, w, h, turn in ((-0.3, 1.14, 0.26, 0.34, 3), (0.06, 1.2, 0.24, 0.3, -5), (0.33, 0.98, 0.22, 0.38, 4),
                             (-0.18, 0.78, 0.2, 0.2, -8), (0.08, 0.82, 0.17, 0.22, 6)):
        m.box((x, 0.045, z), (w, 0.012, h), "bone", (0, turn, 0), jitter=0.004, tone=m.r.uniform(0.8, 1.1), bevel=0.002)
        for k in range(3):
            m.box((x, 0.054, z + h * 0.22 - k * h * 0.2), (w * 0.62, 0.004, 0.014), "char", (0, turn, 0))
        m.stone((x, 0.06, z + h * 0.42), 0.014, "iron", rough=0.02)
    for s in (1, -1):
        for row in range(3):
            y, z = s * (0.04 + row * 0.11), 1.9 - row * 0.065
            x = -0.74
            while x < 0.72:
                w = m.r.uniform(0.14, 0.22)
                m.box((x + w / 2, y, z), (w - 0.012, 0.15, 0.028), "shingle", (-s * 30, 0, m.r.uniform(-3, 3)), tone=m.r.uniform(0.6, 1.1))
                x += w
    m.log((-0.76, 0, 1.92), (0.76, 0, 1.92), 0.038, mat="wood")
    m.tufts([(x, 0.05, 0) for x in (-0.6, -0.45, 0.55, 0.68)], 0.16)
    render(n, m)


@piece
def bench(n):
    m = Model(105)
    m.planks((-0.65, -0.16, 0.34), (1.3, 0, 0), (0, 0.32, 0), 2, 0.07)
    for x in (-0.48, 0.48):
        m.box((x, 0, 0.17), (0.12, 0.28, 0.34), "wood")
    render(n, m)


def cobble_model():
    """Rounded grey stones set in wet black mud, worn and with gaps."""
    m = Model(106)
    r = m.r
    n = 512
    big, small = noise2(n, 10, 4), noise2(n, 60, 5)
    height = big * 0.012 + small * 0.008
    a = np.arange(n + 1) % n
    zz = height[a][:, a]
    tt = np.clip(0.55 + 0.08 * big + 0.05 * small, 0.3, 1.2)[a][:, a]
    m.sheet(lambda u, v: np.stack([u * PATCH, v * PATCH, zz], -1), n + 1, n + 1, "wetmud", lambda u, v: tt)
    step = PATCH / 22
    for i in range(22):
        for j in range(22):
            p = V([(i + 0.5 * (j % 2) + r.uniform(-0.14, 0.14)) * step, (j + r.uniform(-0.14, 0.14)) * step])
            p %= PATCH
            q = (p / PATCH * n).astype(int) % n
            if big[q[0], q[1]] < -1.05 or r.random() < 0.05:
                continue
            s = step * r.uniform(0.36, 0.52)
            m.stone((p[0], p[1], height[q[0], q[1]] - 0.01), (s, s * r.uniform(0.8, 1.0), 0.045), "fieldstone",
                    rough=0.08, tone=r.uniform(0.5, 1.05))
    for _ in range(1400):
        p = r.uniform(0, PATCH, 2)
        q = (p / PATCH * n).astype(int) % n
        s = r.uniform(0.008, 0.026)
        m.stone((p[0], p[1], height[q[0], q[1]]), s, "fieldstone", tone=r.uniform(0.35, 0.8))
    for _ in range(12):                                  # puddles
        p = r.uniform(0.5, PATCH - 0.5, 2)
        q = (p / PATCH * n).astype(int) % n
        t = np.linspace(0, 2 * np.pi, 20)[:-1]
        k = 1 + 0.3 * np.sin(t * 3 + r.uniform(0, 6))
        rad = r.uniform(0.14, 0.34)
        z = height[q[0], q[1]] + 0.022
        pts = [(p[0], p[1], z)] + [(p[0] + math.cos(a_) * rad * kk, p[1] + math.sin(a_) * rad * kk * 0.6, z) for a_, kk in zip(t, k)]
        m.add(pts, [[0, 1 + i_, 1 + (i_ + 1) % 19] for i_ in range(19)], "water", None, 1.8, False)
    return m


@piece
def woodshed(n):
    """A shingled shelter for the firewood, with a chopping block beside it."""
    m = Model(111)
    for x in (-0.9, 0.9):
        m.log((x, -0.4, 0), (x, -0.4, 1.15), 0.055, mat="wood")
        m.log((x, 0.4, 0), (x, 0.4, 1.4), 0.06, mat="wood")
        m.log((x, -0.55, 1.12), (x, 0.55, 1.46), 0.04, mat="wood")
    for k, z in enumerate(np.arange(0.11, 0.9, 0.16)):      # split logs, ends towards the viewer
        for x in np.arange(-0.72 + 0.085 * (k % 2), 0.76, 0.175):
            r = m.r.uniform(0.07, 0.092)
            m.log((x, -0.3, z), (x + m.r.uniform(-0.02, 0.02), m.r.uniform(0.24, 0.36), z), r, r, "bark", sides=9, ends="cut",
                  tone=m.r.uniform(0.7, 1.2))
    for row in range(5):
        t = (row + 0.5) / 5
        y, z = -0.62 + t * 1.24, 1.17 + t * 0.38
        x = -1.08
        while x < 1.05:
            w = m.r.uniform(0.15, 0.24)
            m.box((x + w / 2, y, z + m.r.uniform(-0.008, 0.012)), (w - 0.014, 0.29, 0.03), "shingle",
                  (17, 0, m.r.uniform(-3, 3)), tone=m.r.uniform(0.6, 1.15))
            x += w
    m.log((1.35, 0.15, -0.02), (1.35, 0.15, 0.32), 0.17, 0.15, "bark", sides=14)
    m.log((1.35, 0.15, 0.3), (1.52, 0.34, 0.75), 0.022, mat="wood")
    m.box((1.34, 0.14, 0.36), (0.18, 0.04, 0.11), "iron", (0, 25, 48))
    for _ in range(9):
        a = m.r.uniform(0, 6.3)
        p = V([1.2 + m.r.uniform(-0.25, 0.3), 0.55 + m.r.uniform(-0.12, 0.2), 0.04])
        m.log(p, p + [math.cos(a) * 0.22, math.sin(a) * 0.22, 0.01], 0.038, 0.034, "cut", sides=6)
    render(n, m)


@piece
def clothesline(n):
    m = Model(112)
    for x in (-1.1, 1.1):
        m.log((x, 0, 0), (x, 0, 1.6), 0.045, mat="wood", wobble=0.2)
        m.log((x - 0.14, 0, 1.45), (x + 0.14, 0, 1.45), 0.025, mat="wood")
    line = lambda x: 1.47 - 0.12 * (1 - (x / 1.1) ** 2)
    pts = [(x, 0, line(x)) for x in np.linspace(-1.1, 1.1, 14)]
    m.path(pts, [0.01] * 14, "rope", 6)
    for x0, w, drop, mat in ((-0.95, 0.42, 0.62, "canvas"), (-0.42, 0.3, 0.42, "sack"), (0.02, 0.4, 0.78, "red"),
                             (0.55, 0.38, 0.55, "cover")):
        def cloth(u, v, x0=x0, w=w, drop=drop):
            x = x0 + u * w
            return np.stack([x, 0.035 * np.sin(u * 11 + v * 5) * v, line(x) - v * drop * (1 - 0.06 * np.sin(u * 9))], -1)
        m.sheet(cloth, 14, 18, mat, dirty(int(drop * 100), 0.2), (w, drop))
    m.lathe((0.95, 0.32, 0), [(0, 0), (0.17, 0), (0.22, 0.2), (0.2, 0.21), (0, 0.17)], "straw", 16)
    m.drape((0.95, 0.32, 0.13), (0.15, 0.14, 0.08), "canvas")
    m.tufts([(-1.1, 0.05, 0), (1.1, 0.05, 0)], 0.16)
    render(n, m)


@piece
def garden(n):
    """A patch of cabbages and onions behind a low fence."""
    m = Model(113)
    W, D = 1.35, 0.95
    m.box((0, 0, 0.012), (2 * W - 0.15, 2 * D - 0.15, 0.04), "wetmud", jitter=0.014)
    for y in (-0.55, 0.0, 0.55):
        m.log((-W + 0.18, y, 0.03), (W - 0.18, y, 0.03), 0.09, mat="wetmud", wobble=0.2)
        x = -W + 0.3
        while x < W - 0.25:
            c = V([x + m.r.uniform(-0.05, 0.05), y, 0.11])
            if y:
                for k in range(8):                          # cabbage leaves
                    a = k * 0.8 + m.r.uniform(-0.2, 0.2)
                    d = V([math.cos(a), math.sin(a), 0])
                    m.leaves([c + d * 0.07 + [0, 0, 0.02 * (k % 3)]], 0.075, "leaf", up=1.2)
                m.stone(c + [0, 0, 0.03], 0.065, "leaf", rough=0.05, tone=1.25)
            else:
                m.blades(np.tile(c - [0, 0, 0.05], (9, 1)) + m.r.normal(0, 0.02, (9, 3)) * [1, 1, 0], 0.22, 0.02, "grass", 0.5,
                         m.r.uniform(0.9, 1.5, 9))
            x += 0.36
    posts = [(x, y) for x in np.linspace(-W, W, 6) for y in (-D, D)] + [(x, y) for x in (-W, W) for y in (-D / 3, D / 3)]
    for x, y in posts:
        m.log((x, y, 0), (x, y, m.r.uniform(0.34, 0.46)), 0.033, 0.025, "wood", tip=0.06)
    for z in (0.17, 0.3):
        m.log((-W, -D, z), (W, -D, z), 0.022, mat="greywood", wobble=0.25)
        m.log((-W, -D, z), (-W, D, z), 0.022, mat="greywood", wobble=0.25)
        m.log((W, -D, z), (W, D, z), 0.022, mat="greywood", wobble=0.25)
        m.log((-W, D, z), (-0.3, D, z), 0.022, mat="greywood", wobble=0.25)      # a gap to get in by
        m.log((0.3, D, z), (W, D, z), 0.022, mat="greywood", wobble=0.25)
    render(n, m)


@piece
def wayside_cross(n):
    m = Model(114)
    for k, (w, h) in enumerate(((0.8, 0.14), (0.54, 0.14), (0.32, 0.16))):
        z = sum((0.14, 0.14, 0.16)[:k]) + h / 2
        m.box((0, 0, z), (w, w * 0.85, h - 0.012), "fieldstone", jitter=0.012, tone=m.r.uniform(0.7, 1.0), bevel=0.035)
    m.box((0, 0, 0.98), (0.17, 0.13, 1.08), "fieldstone", tone=1.0, bevel=0.025)
    m.box((0, 0, 1.28), (0.62, 0.12, 0.16), "fieldstone", tone=1.05, bevel=0.025)
    m.ring((0, 0, 1.28), (0, 1, 0), 0.21, 0.04, "fieldstone", 24, tone=0.9)
    for x, y, h in ((-0.29, 0.26, 0.15), (-0.19, 0.3, 0.09), (0.28, 0.25, 0.11)):
        candle(m, x, y, 0.14, h, 0.032)
    for _ in range(9):
        a = m.r.uniform(0, 6.3)
        m.stone((math.cos(a) * 0.55, math.sin(a) * 0.5, 0.04), m.r.uniform(0.06, 0.11), "fieldstone")
    m.tufts([(math.cos(a) * 0.52, math.sin(a) * 0.46, 0) for a in m.r.uniform(0, 6.3, 14)], 0.2)
    render(n, m)


PIECES["cottage_side"] = lambda n: cottage(n, turned=True)


@piece
def smithy_roof_top(n):
    """The whole roof of Nicklas's workshop. It is drawn over everything inside, and fades when the character walks in.
    The spot is (17.9, 7.1) of the camp: the walls run from x -3.75 to 3.75 and from y -2.6 to 2.5 around it."""
    m = Model(121)
    x0, x1, back, front, ridge = -3.95, 3.95, -2.75, 2.72, -0.1
    low_back, low_front, top = 2.5, 2.3, 3.75
    for edge, low in ((back, low_back), (front, low_front)):
        rows = 12
        s = 1 if edge > ridge else -1
        tilt = -s * math.degrees(math.atan2(top - low, abs(edge - ridge)))
        for row in range(rows):
            t = (row + 0.5) / rows
            y, z = edge + (ridge - edge) * t, low + (top - low) * t + 0.03
            x = x0 - 0.08 * (row % 2)
            while x < x1:
                w = m.r.uniform(0.18, 0.3)
                m.box((x + w / 2, y + m.r.uniform(-0.015, 0.015), z + m.r.uniform(-0.01, 0.014)), (w - 0.016, 0.34, 0.038),
                      "shingle", (tilt, 0, m.r.uniform(-3, 3)), tone=m.r.uniform(0.5, 1.15))
                x += w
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
                m.box((x, (a + b) / 2, z), (0.07, b - a, 0.12), "plank", tone=m.r.uniform(0.6, 1.1))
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


# ---------------------------------------------------------------- the animals, after WB's picture

def blob(m, centre, radii, mat="coat", turn=0.0):
    """A rounded lump. turn tips it, in degrees, around y."""
    p, f = icosphere(3)
    p = (p * radii) @ turn3(0, math.radians(turn)).T + V(centre)
    m.add(p, f, mat, None, 1.0)


def limb(m, points, radii, mat="coat"):
    for i in range(len(points) - 1):
        m.log(points[i], points[i + 1], radii[i], radii[i + 1], mat, sides=10, wobble=0.0, ends=None, tone=1.0)
        blob(m, points[i + 1], (radii[i + 1],) * 3, mat)


def fuse(seed, patches, spread):
    """Melts the "coat" shapes into one smooth body and paints it. patches are (material, how much of it)."""
    def apply(objects):
        import bpy
        for o in objects:
            if o.data.materials[0].name != "coat":
                continue
            mod = o.modifiers.new("remesh", "REMESH")
            mod.mode, mod.voxel_size = "VOXEL", 0.022
            graph = bpy.context.evaluated_depsgraph_get()
            mesh = bpy.data.meshes.new_from_object(o.evaluated_get(graph))
            o.modifiers.clear()
            o.data = mesh
            a = mesh.attributes.new("tone", "FLOAT", "POINT")
            r = np.random.default_rng(seed)
            waves = r.normal(0, spread, (7, 3))
            phase = r.uniform(0, 6.3, 7)
            pts = np.array([v.co for v in mesh.vertices])
            a.data.foreach_set("value", (1.0 + r.normal(0, 0.09, len(pts))).astype(np.float32))
            for name, _ in patches:
                mesh.materials.append(material(name))
            mids = np.array([p.center for p in mesh.polygons])
            noise = np.sin(mids @ waves.T + phase).sum(1) / 2.0
            index = np.zeros(len(mids), np.int32)
            low = -9.0
            for i, (name, upto) in enumerate(patches):
                index[(noise > low) & (noise <= upto)] = i + 1                  # slot 0 is the plain coat
                low = upto
            mesh.polygons.foreach_set("material_index", index)
            mesh.polygons.foreach_set("use_smooth", np.ones(len(mids), bool))
    return apply


def cow_shapes(m, shaggy=False, size=1.0, head_down=False, lying=False):
    """Heads towards +x."""
    z = 0.28 if lying else 0.72
    fat = 1.12 if shaggy else 1.0
    blob(m, (-0.28, 0, z), (0.4, 0.3 * fat, 0.31 * fat))
    blob(m, (0.08, 0, z - 0.03), (0.48, 0.3 * fat, 0.3 * fat))
    blob(m, (0.4, 0, z + 0.03), (0.28, 0.27 * fat, 0.33 * fat))
    hz = z - 0.22 if head_down else z + 0.3
    hx = 0.95 if head_down else 0.84
    limb(m, [(0.48, 0, z + 0.08), (hx - 0.08, 0, hz)], [0.21 * fat, 0.13])
    blob(m, (hx + 0.02, 0, hz), (0.16, 0.14, 0.14), turn=25)
    limb(m, [(hx + 0.06, 0, hz - 0.03), (hx + 0.23, 0, hz - 0.14)], [0.105, 0.072])
    blob(m, (hx + 0.26, 0, hz - 0.16), (0.06, 0.08, 0.06), "muzzle")
    for s in (-1, 1):
        m.stone((hx + 0.11, s * 0.125, hz + 0.02), 0.022, "dark", rough=0.02)
        limb(m, [(hx - 0.04, s * 0.11, hz + 0.06), (hx - 0.08, s * 0.25, hz + 0.04)], [0.05, 0.022])
        horn = [(hx - 0.02, s * 0.08, hz + 0.11), (hx - 0.01, s * 0.24, hz + 0.16), (hx + 0.05, s * 0.3, hz + 0.28)] if shaggy else \
               [(hx - 0.02, s * 0.08, hz + 0.11), (hx - 0.02, s * 0.17, hz + 0.17), (hx + 0.02, s * 0.18, hz + 0.24)]
        m.path(horn, [0.033, 0.022, 0.006], "bone", 8, 1.2)
        for x, front in ((0.4, True), (-0.45, False)):
            if lying:
                limb(m, [(x, s * 0.24, 0.16), (x + (0.34 if front else 0.3), s * 0.3, 0.09), (x + (0.14 if front else 0.5), s * 0.32, 0.06)],
                     [0.11, 0.065, 0.045])
                continue
            kx = x + (0.01 if front else -0.07)
            limb(m, [(x, s * 0.17, z - 0.08), (kx, s * 0.18, 0.3), (x, s * 0.18, 0.08)], [0.13 if not front else 0.11, 0.062 * fat, 0.048 * fat])
            m.log((x, s * 0.18, 0.0), (x + 0.015, s * 0.18, 0.09), 0.062, 0.052, "hoof", sides=10, wobble=0, tone=1.0)
    limb(m, [(-0.62, 0, z + 0.2), (-0.72, 0, z - 0.02), (-0.73, 0, max(0.06, z - 0.42))], [0.05, 0.03, 0.022])
    blob(m, (-0.73, 0, max(0.07, z - 0.5)), (0.05, 0.05, 0.1))
    if not shaggy and not lying and size == 1.0:
        blob(m, (-0.26, 0, 0.43), (0.15, 0.14, 0.1), "muzzle")
    if shaggy:                                            # long hair hanging off it
        n = 2600
        a = m.r.uniform(-0.7, np.pi + 0.7, n)
        x = m.r.uniform(-0.6, 0.55, n)
        roots = np.stack([x, np.cos(a) * 0.32 * np.sqrt(1 - (x / 0.75) ** 2), z + np.sin(a) * 0.32 * np.sqrt(1 - (x / 0.75) ** 2)], 1)
        m.blades(roots, -0.17, 0.022, "hair_red", 0.25, m.r.uniform(0.7, 1.5, n))
        top = np.stack([m.r.uniform(hx + 0.02, hx + 0.14, 120), m.r.uniform(-0.11, 0.11, 120), np.full(120, hz + 0.13)], 1)
        m.blades(top, -0.14, 0.018, "hair_red", 0.5, m.r.uniform(0.8, 1.4, 120))
    if size != 1.0:
        m.parts = [(p * size,) + tuple(rest) for p, *rest in m.parts]


def horse_shapes(m):
    blob(m, (-0.36, 0, 0.93), (0.38, 0.29, 0.33))
    blob(m, (0.02, 0, 0.88), (0.46, 0.27, 0.29))
    blob(m, (0.36, 0, 0.93), (0.3, 0.27, 0.35))
    limb(m, [(0.45, 0, 1.0), (0.66, 0, 1.32), (0.8, 0, 1.53)], [0.23, 0.15, 0.105])
    blob(m, (0.85, 0, 1.53), (0.14, 0.11, 0.13), turn=40)
    limb(m, [(0.88, 0, 1.5), (1.03, 0, 1.29), (1.09, 0, 1.2)], [0.105, 0.072, 0.066])
    blob(m, (1.1, 0, 1.19), (0.06, 0.068, 0.06), "hoof")
    for s in (-1, 1):
        m.stone((0.95, s * 0.098, 1.5), 0.02, "dark", rough=0.02)
        m.log((0.79, s * 0.07, 1.62), (0.77, s * 0.11, 1.78), 0.042, 0.004, "coat", sides=8, wobble=0, tone=1.0)
        for x, front in ((0.4, True), (-0.52, False)):
            kx = x + (0.0 if front else -0.1)
            limb(m, [(x, s * 0.16, 0.82), (kx, s * 0.17, 0.42), (x - (0 if front else 0.02), s * 0.17, 0.14)],
                 [0.12 if front else 0.16, 0.068, 0.052])
            m.log((x - (0 if front else 0.02), s * 0.17, 0.2), (x + (0.02 if front else 0), s * 0.17, 0.06), 0.055, 0.092, "hair",
                  sides=12, wobble=0.15, tone=1.0)                      # feathered feet
            m.log((x + 0.01, s * 0.17, 0.0), (x + 0.02, s * 0.17, 0.08), 0.082, 0.066, "hoof", sides=12, wobble=0, tone=1.0)
    n = 700                                               # mane, forelock and tail
    t = m.r.random(n)
    crest = np.stack([0.42 + 0.4 * t, m.r.normal(0.03, 0.025, n), 1.2 + 0.43 * t], 1)
    m.blades(crest, -0.3, 0.02, "hair", 0.4, m.r.uniform(0.7, 1.4, n))
    m.blades(np.tile((0.84, 0.0, 1.66), (60, 1)) + m.r.normal(0, 0.025, (60, 3)), -0.2, 0.016, "hair", 0.6)
    tail = np.tile((-0.72, 0, 1.08), (500, 1)) + m.r.normal(0, 0.045, (500, 3))
    m.blades(tail, -0.72, 0.022, "hair", 0.2, m.r.uniform(0.7, 1.4, 500))


def animal(n):
    m = Model(130 + len(n))
    if n == "horse":
        horse_shapes(m)
        render(n, m, post=fuse(5, [("bay", 9.0)], 3.0))
        return
    kind = n[4:]
    cow_shapes(m, shaggy=kind == "highland", size=0.62 if kind == "calf" else 1.0,
               head_down=kind == "black", lying=kind == "calf")
    patches = {"red": [("red_coat", 0.15), ("white_coat", 9.0)], "black": [("black_coat", 0.2), ("white_coat", 9.0)],
               "highland": [("red_coat", 9.0)], "calf": [("red_coat", 0.1), ("white_coat", 9.0)]}[kind]
    seed, spread = {"red": (3, 3.6), "black": (8, 3.0), "highland": (1, 3.0), "calf": (6, 5.5)}[kind]
    render(n, m.swapped() if kind == "black" else m, post=fuse(seed, patches, spread))


for _n in ("horse", "cow_red", "cow_black", "cow_highland", "cow_calf"):
    PIECES[_n] = animal


# ---------------------------------------------------------------- the paddock and the store

def rails(m, length):
    """A rough rail fence along x."""
    for x in np.linspace(-length / 2, length / 2, int(length / 0.95) + 2):
        m.log((x, 0, 0), (x + m.r.uniform(-0.03, 0.03), 0, m.r.uniform(0.66, 0.76)), 0.05, 0.042, "wood", wobble=0.2)
    for z in (0.28, 0.54):
        m.log((-length / 2, 0.04, z), (length / 2, 0.04, z + m.r.uniform(-0.04, 0.04)), 0.033, mat="greywood", wobble=0.25)


@piece
def rail_x(n):
    m = Model(141)
    rails(m, 2.0)
    render(n, m)


@piece
def rail_y(n):
    m = Model(142)
    rails(m, 2.0)
    render(n, m.swapped())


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
        crate(m, x, y, s, z, turn)
    barrel(m, 0.3, -0.35, 1.15)
    barrel(m, 0.68, 0.1, 1.0)
    for x, y, z in ((-0.55, 0.18, 0), (-0.25, 0.28, 0), (-0.4, 0.2, 0.22), (1.05, 0.22, 0)):
        m.drape((x, y, z), (0.2, 0.17, 0.15))
    for row in range(6):
        t = (row + 0.5) / 6
        y, z = -0.82 + t * 1.64, 1.66 - t * 0.38
        x = -1.45
        while x < 1.42:
            w = m.r.uniform(0.17, 0.27)
            m.box((x + w / 2, y, z + m.r.uniform(-0.008, 0.012)), (w - 0.014, 0.31, 0.03), "shingle",
                  (-13, 0, m.r.uniform(-3, 3)), tone=m.r.uniform(0.6, 1.15))
            x += w
    render(n, m)


def ward_fence(m, length):
    """Lucy's own fence: dark posts, a rail and small blue pennants."""
    posts = int(length / 0.8) + 2
    for x in np.linspace(-length / 2, length / 2, posts):
        m.log((x, 0, 0), (x, 0, 0.78), 0.05, 0.04, "wood", wobble=0.1)
        m.stone((x, 0, 0.82), 0.055, "bone", rough=0.04)
    m.log((-length / 2, 0, 0.62), (length / 2, 0, 0.62), 0.028, mat="wood", wobble=0.1)
    for x in np.linspace(-length / 2, length / 2, int(length / 0.27) + 1)[1:-1]:
        drop = m.r.uniform(0.22, 0.3)
        m.box((x, 0.03, 0.6 - drop * 0.3), (0.17, 0.015, drop * 0.6), "blue", (0, 0, 0), tone=m.r.uniform(0.7, 1.1))
        m.box((x, 0.03, 0.6 - drop * 0.6), (0.11, 0.015, 0.11), "blue", (0, 45, 0), tone=m.r.uniform(0.7, 1.1))


@piece
def ward_x(n):
    m = Model(144)
    ward_fence(m, 2.3)
    render(n, m)


@piece
def ward_y(n):
    m = Model(145)
    ward_fence(m, 2.8)
    render(n, m.swapped())


# ---------------------------------------------------------------- fire

@piece
def campfire(n):
    m = Model(33)
    for i in range(15):
        a = i / 15 * 2 * np.pi
        s = m.r.uniform(0.09, 0.14)
        m.stone((math.cos(a) * 0.5, math.sin(a) * 0.5, 0.05), (s, s, s * 0.8), tone=m.r.uniform(0.45, 0.9))

    def ash(u, v):
        a = u * 2 * np.pi
        return np.stack([np.cos(a) * v * 0.48, np.sin(a) * v * 0.48, 0.05 * (1 - v ** 2) + 0.01 * np.sin(a * 7 + v * 9)], -1)
    m.sheet(ash, 60, 12, "ash", 1.0)
    for _ in range(46):
        a, d = m.r.uniform(0, 6.3), m.r.uniform(0, 0.3)
        s = m.r.uniform(0.02, 0.05)
        m.stone((math.cos(a) * d, math.sin(a) * d, 0.05), s, "ember")
    for i in range(6):
        a = i / 6 * 2 * np.pi + m.r.uniform(-0.2, 0.2)
        m.log((math.cos(a) * 0.4, math.sin(a) * 0.4, 0.05), (-math.cos(a) * 0.04, -math.sin(a) * 0.04, 0.36), 0.05, 0.035, "char", sides=8)
    render(n, m)


@piece
def embers(n):
    m = Model(34)
    for _ in range(26):
        a, d = m.r.uniform(0, 6.3), m.r.uniform(0, 0.42) 
        s = m.r.uniform(0.02, 0.055)
        m.stone((math.cos(a) * d * 1.2, math.sin(a) * d, 0.02), (s, s, s * 0.6), "ember" if d < 0.24 else "char")

    def ash(u, v):
        a = u * 2 * np.pi
        k = 1 + 0.14 * np.sin(a * 3) + 0.1 * np.sin(a * 5 + 1)
        return np.stack([np.cos(a) * v * 0.52 * k, np.sin(a) * v * 0.45 * k, 0.025 * (1 - v ** 2)], -1)
    m.sheet(ash, 60, 12, "ash", 1.0)
    for i in range(4):
        a = m.r.uniform(0, 6.3)
        c = m.r.normal(0, 0.12, 2)
        m.log((c[0] - math.cos(a) * 0.3, c[1] - math.sin(a) * 0.3, 0.05), (c[0] + math.cos(a) * 0.3, c[1] + math.sin(a) * 0.3, 0.07), 0.04, 0.03, "char")
    render(n, m)


@piece
def cauldron(n):
    m = Model(35)
    top = V([0, 0, 1.25])
    for a in (0.3, 2.4, 4.5):
        m.log((math.cos(a) * 0.55, math.sin(a) * 0.55, 0), top - V([math.cos(a), math.sin(a), 0]) * 0.06 + [0, 0, 0.1], 0.03, 0.024, "wood")
    for k in range(3):
        m.ring(top - [0, 0, 0.02 + k * 0.03], (0, 0, 1), 0.055, 0.014)
    m.log(top, (0, 0, 0.72), 0.012, mat="iron", ends=None)
    m.lathe((0, 0, 0.34), [(0.0, 0), (0.12, 0.01), (0.21, 0.08), (0.24, 0.18), (0.2, 0.29), (0.22, 0.32), (0.19, 0.31), (0.18, 0.26)], "iron", 24)
    m.lathe((0, 0, 0.34), [(0.0, 0.265), (0.19, 0.265)], "soil", 24)
    m.ring((0, 0, 0.68), (1, 1, 0), 0.19, 0.01, "iron")
    for _ in range(18):
        a, d = m.r.uniform(0, 6.3), m.r.uniform(0, 0.24)
        m.stone((math.cos(a) * d, math.sin(a) * d, 0.02), m.r.uniform(0.02, 0.05), "ember" if d < 0.16 else "char")
    for i in range(4):
        a = i * 1.6
        m.log((math.cos(a) * 0.36, math.sin(a) * 0.36, 0.04), (0, 0, 0.09), 0.04, 0.03, "char", sides=8)
    render(n, m)


@piece
def torch(n):
    m = Model(36)
    for a in (0.6, 2.7, 4.8):
        m.log((math.cos(a) * 0.24, math.sin(a) * 0.24, 0), (-math.cos(a) * 0.03, -math.sin(a) * 0.03, 0.62), 0.026, 0.02, "wood")
    for k in range(4):
        m.ring((0, 0, 0.5 + k * 0.03), (0, 0, 1), 0.05, 0.014)
    m.log((0, 0, 0.35), (0, 0, 1.28), 0.034, 0.03, "wood")
    m.lathe((0, 0, 1.24), [(0.03, 0), (0.08, 0.05), (0.1, 0.15), (0.085, 0.15), (0.0, 0.1)], "iron", 14)
    m.lathe((0, 0, 1.24), [(0.075, 0.12), (0.04, 0.22), (0, 0.23)], "char", 10)
    m.ring((0, 0, 1.33), (0, 0, 1), 0.1, 0.012, "iron")
    for _ in range(3):
        a = m.r.uniform(0, 6.3)
        s = m.r.uniform(0.05, 0.08)
        m.stone((math.cos(a) * 0.25, math.sin(a) * 0.25, 0.03), (s, s, s * 0.7))
    render(n, m)


# ---------------------------------------------------------------- things lying about

@piece
def forge(n):
    m = Model(37)
    for layer in range(4):
        for i in range(13):
            a = i / 13 * 2 * np.pi + layer * 0.3
            s = m.r.uniform(0.11, 0.15)
            m.stone((math.cos(a) * 0.46, math.sin(a) * 0.40, 0.08 + layer * 0.14), (s, s, 0.085), "stone", tone=m.r.uniform(0.5, 1.0))
    m.lathe((0, 0, 0), [(0.44, 0.0), (0.42, 0.5), (0.0, 0.53)], "ash", 20)
    for _ in range(60):
        a, d = m.r.uniform(0, 6.3), m.r.uniform(0, 0.33)
        m.stone((math.cos(a) * d, math.sin(a) * d * 0.9, 0.53), m.r.uniform(0.025, 0.055), "ember" if m.r.random() < 0.65 else "char")
    m.box((0.12, 0.28, 0.6), (0.03, 0.7, 0.025), "iron", (8, 0, -20))
    # bellows
    m.box((-0.72, 0.05, 0.3), (0.36, 0.3, 0.05), "plank")
    m.lathe((-0.72, 0.05, 0.32), [(0.15, 0), (0.17, 0.03), (0.13, 0.05), (0.16, 0.08), (0.12, 0.1), (0.14, 0.13), (0, 0.13)], "hide", 16)
    m.log((-0.56, 0.05, 0.38), (-0.36, 0.03, 0.42), 0.03, 0.02, "iron")
    m.log((-0.72, 0.05, 0), (-0.72, 0.05, 0.3), 0.07, mat="wood")
    render(n, m)


@piece
def anvil(n):
    m = Model(38)
    m.log((0, 0, -0.02), (0, 0, 0.4), 0.2, 0.18, "bark", sides=16, wobble=0.06)
    m.ring((0, 0, 0.3), (0, 0, 1), 0.195, 0.014, "iron")
    m.box((0, 0, 0.44), (0.26, 0.17, 0.07), "iron")
    m.box((0, 0, 0.51), (0.15, 0.1, 0.09), "iron")
    m.box((0.02, 0, 0.59), (0.4, 0.15, 0.09), "steel", tone=0.6)
    m.log((0.2, 0, 0.595), (0.42, 0, 0.61), 0.05, 0.008, "steel", tone=0.6)
    m.log((-0.02, -0.16, 0.65), (0.1, 0.18, 0.65), 0.016, mat="wood")
    m.box((-0.02, -0.14, 0.67), (0.14, 0.07, 0.07), "iron", (0, 0, 20))
    render(n, m)


@piece
def weapon_rack(n):
    m = Model(39)
    for x in (-0.75, 0.75):
        m.log((x, -0.18, 0), (x, 0, 0.98), 0.035, mat="wood")
        m.log((x, 0.2, 0), (x, 0.0, 0.95), 0.03, mat="wood")
    m.log((-0.85, 0.02, 0.86), (0.85, 0.02, 0.86), 0.032, mat="wood")
    m.log((-0.8, 0.13, 0.28), (0.8, 0.13, 0.28), 0.03, mat="wood")
    for i, x in enumerate((-0.6, -0.36, -0.1, 0.16, 0.42, 0.62)):
        lean = m.r.uniform(-0.05, 0.05)
        a, b = V([x, 0.26, 0.02]), V([x + lean, 0.0, 1.3])
        if i in (0, 3):                                   # spears
            m.log(a, b + [0, -0.03, 0.25], 0.016, mat="wood", ends=None)
            m.log(b + [0, -0.03, 0.25], b + [0, -0.06, 0.5], 0.04, 0.004, "steel", sides=4, wobble=0)
        elif i in (1, 5):                                 # swords
            m.box((a + b) / 2 + [0, 0, -0.15], (0.06, 0.018, 0.72), "steel", (11, 0, 0))
            m.box((x, 0.055, 0.89), (0.22, 0.03, 0.035), "iron")
            m.log((x, 0.05, 0.9), (x, 0.02, 1.06), 0.018, mat="hide")
        else:                                             # axes
            m.log(a, b - [0, 0, 0.15], 0.018, mat="wood")
            m.box((x + 0.08, 0.04, 1.04), (0.17, 0.025, 0.2), "steel", (10, 0, 0), tone=0.8)
    m.lathe((0, 0.36, 0.0), [(0.24, 0), (0.22, 0.04), (0.08, 0.07), (0.07, 0.11), (0.0, 0.12)], "plank", 22)
    shield = m.parts[-1]                                  # a round shield leaning on the rack
    p = (shield[0] - [0, 0.36, 0]) @ turn3(0, 0, -math.radians(68)).T + [0.05, 0.3, 0.25]
    m.parts[-1] = (p,) + shield[1:]
    render(n, m)


def barrel(m, x, y, s=1.0, z=0.0, water=False):
    prof = [(0, 0), (0.165, 0), (0.2, 0.12), (0.215, 0.27), (0.2, 0.42), (0.165, 0.54), (0.15, 0.54), (0.148, 0.5), (0, 0.5)]
    m.lathe((x, y, z), [(a * s, b * s) for a, b in prof], "plank", 24, tone=np.tile(np.tile([0.65, 1.0, 1.05], 8), 9))
    for h, r in ((0.08, 0.192), (0.18, 0.21), (0.36, 0.21), (0.46, 0.192)):
        m.ring((x, y, z + h * s), (0, 0, 1), r * s, 0.011, "iron", 28)
    if water:
        m.lathe((x, y, z), [(0, 0.515 * s), (0.15 * s, 0.515 * s)], "water", 20)


def crate(m, x, y, s=0.42, z=0.0, turn=0.0):
    c = Model(int(x * 100 + y * 1000) % 977 + 3)
    for a in (1, -1):
        c.planks((-s / 2, a * s / 2, 0.02), (s, 0, 0), (0, 0, s), 4, 0.03)
        c.planks((a * s / 2, -s / 2, 0.02), (0, s, 0), (0, 0, s), 4, 0.03)
        for b in (1, -1):
            c.box((a * s / 2, b * s / 2, s / 2 + 0.02), (0.07, 0.07, s + 0.04))
        c.box((0, a * (s / 2 + 0.02), s / 2 + 0.02), (s * 1.25, 0.025, 0.06), turn=(0, 38, 0))
        c.box((a * (s / 2 + 0.02), 0, s / 2 + 0.02), (0.025, s * 1.25, 0.06), turn=(38, 0, 0))
    c.planks((-s / 2, -s / 2, s + 0.02), (s, 0, 0), (0, s, 0), 4, 0.03)
    m.join(c, (x, y, z), turn)


@piece
def barrels(n):
    m = Model(40)
    barrel(m, -0.22, -0.12, 1.1)
    barrel(m, 0.27, -0.2, 1.0, water=True)
    barrel(m, 0.08, 0.28, 0.85)
    m.tufts([(m.r.normal(0, 0.35), 0.45 + m.r.uniform(-0.2, 0.1), 0) for _ in range(7)])
    render(n, m)


@piece
def crates(n):
    m = Model(41)
    crate(m, -0.28, -0.05, 0.5, 0, 6)
    crate(m, 0.32, -0.12, 0.42, 0, -14)
    crate(m, -0.22, -0.08, 0.34, 0.54, 25)
    m.drape((0.25, 0.32, 0), (0.2, 0.17, 0.18))
    render(n, m)


@piece
def sacks(n):
    m = Model(42)
    for x, y, z, s in ((-0.25, 0, 0, 1.1), (0.2, -0.08, 0, 1.2), (0.05, 0.28, 0, 1.0), (0.0, 0.02, 0.24, 1.0)):
        m.drape((x, y, z), (0.24 * s, 0.17 * s, 0.17 * s))
        m.ring((x + 0.19 * s, y + 0.02, z + 0.17), (1, 0.2, 0.3), 0.035, 0.014)
    render(n, m)


@piece
def pots(n):
    m = Model(43)
    fat = [(0, 0), (0.1, 0), (0.17, 0.1), (0.18, 0.2), (0.11, 0.32), (0.09, 0.36), (0.12, 0.4), (0.09, 0.4), (0.07, 0.33), (0, 0.25)]
    for x, y, s, mat in ((-0.3, 0.05, 1.15, "clay"), (0.1, -0.2, 0.95, "bone"), (0.12, 0.25, 0.75, "clay"), (0.42, 0.02, 0.6, "iron")):
        m.lathe((x, y, 0), [(a * s, b * s) for a, b in fat], mat, 22, 0.02)
    m.lathe((-0.1, 0.4, 0), [(0, 0.01), (0.09, 0.0), (0.14, 0.09), (0.125, 0.09), (0, 0.05)], "bone", 18)
    render(n, m)


@piece
def baskets(n):
    m = Model(44)
    for x, y, s in ((-0.2, 0, 1.0), (0.25, 0.1, 0.8)):
        for i in range(8):
            r = (0.14 + 0.06 * math.sin(i / 8 * 2.4)) * s
            m.ring((x, y, (0.02 + i * 0.032) * s), (0, 0, 1), r, 0.02 * s, "straw", 24, 0.6 + 0.4 * (i % 2))
        for _ in range(22):
            a, d = m.r.uniform(0, 6.3), m.r.uniform(0, 0.13) * s
            m.stone((x + math.cos(a) * d, y + math.sin(a) * d, 0.24 * s), 0.045 * s, "red" if x < 0 else "leaf", tone=m.r.uniform(0.8, 1.6))
    render(n, m)


@piece
def log_seat(n):
    m = Model(45)
    m.log((-0.85, 0, 0.2), (0.85, 0.03, 0.2), 0.19, 0.17, "bark", sides=18, wobble=0.06)
    for x in (-0.55, 0.55):
        for s in (1, -1):
            m.stone((x, s * 0.2, 0.05), (0.08, 0.07, 0.06))
    m.tufts([(m.r.uniform(-0.8, 0.8), 0.2, 0) for _ in range(9)])
    render(n, m)
    m2 = m.swapped()
    render(n.replace("seat", "seat_y"), m2)


@piece
def stump(n):
    m = Model(46)
    m.log((0, 0, -0.02), (0, 0, 0.36), 0.25, 0.22, "bark", sides=18, wobble=0.09)
    for a in (0.5, 1.9, 3.2, 4.8):
        m.log((math.cos(a) * 0.15, math.sin(a) * 0.15, 0.1), (math.cos(a) * 0.42, math.sin(a) * 0.42, -0.02), 0.08, 0.04, "bark")
    m.log((0.02, 0.02, 0.42), (0.38, -0.3, 0.8), 0.018, mat="wood")
    m.box((0.02, 0.02, 0.41), (0.16, 0.03, 0.12), "steel", (0, 40, -40), tone=0.7)
    for _ in range(10):
        a, d = m.r.uniform(0, 6.3), m.r.uniform(0.3, 0.6)
        m.box((math.cos(a) * d, math.sin(a) * d, 0.02), (0.12, 0.04, 0.02), "cut", (0, 0, m.r.uniform(0, 180)))
    render(n, m)


@piece
def firewood(n):
    m = Model(47)
    for row in range(5):
        for i in range(7 - row):
            y = (i - (6 - row) / 2) * 0.17
            m.log((-0.45 + m.r.uniform(-0.05, 0.05), y, 0.08 + row * 0.145), (0.45 + m.r.uniform(-0.05, 0.05), y, 0.08 + row * 0.145),
                  m.r.uniform(0.065, 0.085), mat="bark")
    render(n, m)


@piece
def hay(n):
    m = Model(48)
    r = m.r
    p = r.normal(0, 1, (5200, 3))
    p /= np.linalg.norm(p, axis=1)[:, None]
    p[:, 2] = np.abs(p[:, 2])
    base = p * [0.62, 0.52, 0.55]
    m.lathe((0, 0, 0), [(0.6, 0), (0.52, 0.25), (0.3, 0.45), (0, 0.52)], "straw", 20, tone=0.5)
    m.blades(base * [1, 1, 1] - [0, 0, 0.03], 0.12, 0.014, "straw", 2.2)
    s = r.uniform(0, 2 * np.pi, 700)
    d = r.uniform(0.6, 0.95, 700)
    m.blades(np.stack([np.cos(s) * d, np.sin(s) * d * 0.85, np.full(700, 0.01)], 1), 0.04, 0.012, "straw", 3)
    m.log((0.15, 0.1, 0.3), (0.6, -0.3, 1.15), 0.02, mat="wood")
    render(n, m)


@piece
def trough(n):
    m = Model(49)
    m.planks((-0.7, -0.2, 0.14), (1.4, 0, 0), (0, 0.4, 0), 3)
    for s in (1, -1):
        m.planks((-0.7, s * 0.2, 0.12), (1.4, 0, 0), (0, s * 0.06, 0.26), 2)
        m.planks((s * 0.7, -0.22, 0.12), (0, 0.44, 0), (0, 0, 0.28), 2)
        m.box((s * 0.5, 0, 0.07), (0.08, 0.5, 0.14))
    m.add([(-0.7, -0.22, 0.31), (0.7, -0.22, 0.31), (0.7, 0.22, 0.31), (-0.7, 0.22, 0.31)], [[0, 1, 2, 3]], "water")
    render(n, m)


@piece
def drying_rack(n):
    m = Model(50)
    for x in (-0.8, 0.8):
        for s in (1, -1):
            m.log((x, s * 0.3, 0), (x, -s * 0.05, 1.3), 0.032, 0.026, "wood")
        for k in range(3):
            m.ring((x, 0, 1.12 + k * 0.03), (0, 0, 1), 0.065, 0.012)
    m.log((-1.0, 0, 1.17), (1.0, 0, 1.19), 0.03, mat="wood")
    for x, w, mat, h in ((-0.4, 0.5, "hide", 0.8), (0.3, 0.55, "sack", 0.65)):
        for s in (1, -1):
            def skin(u, v):
                edge = 1 - 0.22 * np.sin(v * np.pi * 1.5) ** 2 * np.abs(u - 0.5) * 2
                return np.stack([x + (u - 0.5) * w * edge, s * (0.035 + 0.06 * v + 0.02 * np.sin(u * 12)),
                                 1.21 - v * h * (0.85 + 0.2 * np.cos(u * 9 + s))], -1)
            m.sheet(skin, 24, 24, mat, dirty(60 + s, 0.3), 1.0)
    render(n, m)


@piece
def well(n):
    """After WB's picture: a ring of squared stones, a gabled shingle roof with a cross, a windlass and a lantern."""
    m = Model(51)
    for layer in range(4):                               # squared stones in a ring
        for i in range(14):
            a = (i + layer * 0.5) / 14 * 2 * np.pi
            m.box((math.cos(a) * 0.62, math.sin(a) * 0.62, 0.08 + layer * 0.15), (0.2, 0.27, 0.14), "hearth",
                  (0, 0, math.degrees(a)), jitter=0.012, tone=m.r.uniform(0.6, 1.05), bevel=0.035)
    m.lathe((0, 0, 0), [(0.52, 0.0), (0.52, 0.56)], "dark", 28)
    m.lathe((0, 0, 0), [(0.0, 0.4), (0.51, 0.4)], "water", 28)
    for x in (-0.66, 0.66):                              # squared posts and their braces
        m.box((x, 0, 0.95), (0.13, 0.13, 1.9), "wood", jitter=0.008, bevel=0.02)
        m.box((x, 0, 0.1), (0.2, 0.2, 0.2), "hearth", jitter=0.012, bevel=0.035)
        for y in (-1, 1):
            m.log((x, y * 0.03, 1.55), (x, y * 0.36, 1.86), 0.035, mat="wood")
    m.log((-0.84, 0, 1.28), (0.8, 0, 1.28), 0.075, mat="wood", sides=14, wobble=0.04)     # the windlass
    for k in range(9):
        m.ring((-0.14 + k * 0.035, 0, 1.28), (1, 0, 0), 0.085, 0.017)
    m.log((-0.84, 0, 1.28), (-0.84, 0.2, 1.12), 0.02, mat="iron")
    m.log((-0.84, 0.2, 1.12), (-0.96, 0.2, 1.12), 0.028, mat="wood")
    m.log((0.02, 0.09, 1.26), (0.02, 0.09, 0.93), 0.011, mat="rope", ends=None)
    m.lathe((0.02, 0.09, 0.68), [(0, 0), (0.1, 0), (0.13, 0.22), (0.11, 0.22), (0, 0.18)], "plank", 16)
    for z in (0.71, 0.86):
        m.ring((0.02, 0.09, z), (0, 0, 1), 0.11 + (z - 0.68) * 0.13, 0.009, "iron", 24)
    m.ring((0.02, 0.09, 0.9), (0, 1, 0), 0.12, 0.009, "iron")
    for x in (-0.66, 0.66):                              # the gables
        m.box((x, 0, 1.88), (0.09, 0.95, 0.09), "wood")
        for s in (-1, 1):
            m.log((x, s * 0.56, 1.84), (x, 0, 2.3), 0.045, mat="wood")
        m.add([(x, -0.45, 1.9), (x, 0.45, 1.9), (x, 0, 2.26)], [[0, 1, 2, 2]], "char", None, 1.0, False)
    m.box((-0.72, 0, 2.06), (0.035, 0.045, 0.3), "greywood", tone=1.2)                  # the cross on the gable
    m.box((-0.72, 0, 2.11), (0.035, 0.18, 0.045), "greywood", tone=1.2)
    for s in (1, -1):                                    # shingles
        for row in range(4):
            t = (row + 0.5) / 4
            y, z = s * (0.02 + t * 0.66), 2.36 - t * 0.53
            x = -0.86
            while x < 0.84:
                w = m.r.uniform(0.14, 0.22)
                m.box((x + w / 2, y, z + m.r.uniform(-0.006, 0.01) - row * 0.002), (w - 0.012, 0.23, 0.03), "greywood",
                      (-s * 36, 0, m.r.uniform(-3, 3)), tone=m.r.uniform(0.5, 1.0))
                x += w
    m.log((-0.92, 0, 2.36), (0.92, 0, 2.36), 0.05, mat="wood")
    lx, ly = 0.9, 0.3                                    # the lantern
    m.log((0.66, 0.02, 1.83), (lx, ly, 1.83), 0.022, mat="wood")
    m.log((lx, ly, 1.82), (lx, ly, 1.66), 0.008, mat="iron", ends=None)
    m.lathe((lx, ly, 1.38), [(0, 0), (0.085, 0.02), (0.085, 0.04), (0, 0.04)], "iron", 6)
    m.lathe((lx, ly, 1.6), [(0, 0.09), (0.11, 0.0), (0.11, 0.02), (0, 0.02)], "iron", 6)
    for k in range(4):
        dx, dy = math.cos(k * math.pi / 2 + 0.78) * 0.07, math.sin(k * math.pi / 2 + 0.78) * 0.07
        m.log((lx + dx, ly + dy, 1.4), (lx + dx, ly + dy, 1.62), 0.009, mat="iron")
    m.lathe((lx, ly, 1.43), [(0, 0), (0.035, 0.03), (0.03, 0.08), (0, 0.14)], "flame", 8, tone=1.0)
    barrel(m, -0.98, 0.18, 1.3)                          # what stands around it
    for x, y, s in ((-0.78, 0.68, 0.62), (-0.42, 0.9, 0.55)):
        barrel(m, x, y, s)
    m.ring((-0.78, 0.68, 0.37), (0.2, 0.1, 1), 0.09, 0.016)
    m.drape((0.86, 0.34, 0.0), (0.18, 0.17, 0.2))
    m.lathe((0.86, 0.34, 0.33), [(0.06, 0), (0.03, 0.05), (0.07, 0.1), (0, 0.09)], "sack", 12)
    for x, y, s in ((0.1, 1.0, 0.16), (0.55, 0.85, 0.11), (0.85, 0.72, 0.07), (1.05, -0.05, 0.08), (-1.15, 0.55, 0.1)):
        m.stone((x, y, s * 0.4), (s, s, s * 0.6), "hearth", tone=m.r.uniform(0.6, 0.9))
    m.tufts([(math.cos(a) * 0.82, math.sin(a) * 0.82, 0) for a in m.r.uniform(0, 6.3, 16)], 0.18)
    render(n, m)


@piece
def chest(n):
    m = Model(52)
    m.planks((-0.36, 0.22, 0.04), (0.72, 0, 0), (0, 0, 0.28), 3)
    m.planks((0.36, 0.22, 0.04), (0, -0.44, 0), (0, 0, 0.28), 3)
    m.planks((-0.36, -0.22, 0.04), (0.72, 0, 0), (0, 0, 0.28), 3)
    m.planks((-0.36, 0.22, 0.04), (0, -0.44, 0), (0, 0, 0.28), 3)

    def lid(u, v):
        a = v * np.pi
        return np.stack([(u - 0.5) * 0.76, -np.cos(a) * 0.235, 0.33 + np.sin(a) * 0.15], -1)
    m.sheet(lid, 8, 20, "plank", lambda u, v: 0.7 + 0.35 * (np.floor(v * 7) % 2), (0.3, 0.76))
    for s in (1, -1):
        m.add([(s * 0.375, -0.235, 0.32)] + [(s * 0.375, -math.cos(a) * 0.235, 0.33 + math.sin(a) * 0.15) for a in np.linspace(0, np.pi, 9)],
              [[0, i, i + 1, i + 1] for i in range(1, 9)], "plank", None, 0.9, False)
    for x in (-0.3, 0.0, 0.3):
        pts = [(x, 0.245, 0.03), (x, 0.245, 0.33)] + [(x, math.cos(a) * 0.25, 0.33 + math.sin(a) * 0.165) for a in np.linspace(0.1, np.pi, 9)]
        for a, b in zip(pts, pts[1:]):
            c = (V(a) + V(b)) / 2
            d = V(b) - V(a)
            m.box(c, (0.06, 0.02, np.linalg.norm(d) + 0.02), "iron", (math.degrees(math.atan2(-d[1], d[2])), 0, 0))
    m.box((0, 0.262, 0.31), (0.13, 0.03, 0.14), "steel", tone=0.9)
    render(n, m)


STASH_SCALE = 0.64


def stash_chest(lid_turn):
    """The chest where a character keeps things: large, iron-bound, on two beams. lid_turn is how far it is open, in degrees."""
    L, W, base, H, rise = 1.2, 0.68, 0.09, 0.50, 0.21      # H is where the lid starts
    m = Model(61)
    for x in (-0.42, 0.42):
        m.log((x, -W / 2 - 0.07, 0.05), (x, W / 2 + 0.07, 0.05), 0.055, mat="greywood")
    x, y = L / 2, W / 2
    m.planks((-x, y, base), (L, 0, 0), (0, 0, H - base), 3)
    m.planks((x, -y, base), (-L, 0, 0), (0, 0, H - base), 3)
    m.planks((x, y, base), (0, -W, 0), (0, 0, H - base), 3)
    m.planks((-x, -y, base), (0, W, 0), (0, 0, H - base), 3)
    m.box((0, 0, base), (L, W, 0.03), "plank")

    def nails(points, model):
        for q in points:
            model.stone(q, 0.017, "steel", 0.05, 0.5)
    for sx in (-1, 1):
        for sy in (-1, 1):                                  # iron corners
            m.box((sx * (x - 0.05), sy * (y + 0.026), (base + H) / 2), (0.14, 0.02, H - base + 0.03), "iron")
            m.box((sx * (x + 0.026), sy * (y - 0.05), (base + H) / 2), (0.02, 0.14, H - base + 0.03), "iron")
    for z in (base + 0.035, H - 0.035):                     # and a band around the foot and the rim
        for s in (-1, 1):
            m.box((0, s * (y + 0.028), z), (L + 0.07, 0.022, 0.06), "iron")
            m.box((s * (x + 0.028), 0, z), (0.022, W + 0.07, 0.06), "iron")
    for bx in (-0.27, 0.27):
        m.box((bx, y + 0.028, (base + H) / 2), (0.075, 0.022, H - base), "iron")
        nails([(bx, y + 0.045, z) for z in (0.13, 0.22, 0.31, 0.40, 0.465)], m)
    nails([(s * (x - 0.05), y + 0.042, z) for s in (-1, 1) for z in (0.13, 0.22, 0.31, 0.40, 0.465)], m)
    nails([(x + 0.042, s * (y - 0.05), z) for s in (-1, 1) for z in (0.13, 0.22, 0.31, 0.40, 0.465)], m)
    for s in (-1, 1):                                       # a ring to carry it by on both ends
        m.box((s * (x + 0.035), 0, 0.36), (0.03, 0.13, 0.06), "iron")
        m.ring((s * (x + 0.062), 0, 0.29), (1, 0, 0), 0.075, 0.013, "steel", tone=0.7)
    m.box((0, y + 0.04, 0.385), (0.19, 0.03, 0.2), "iron", tone=1.3)
    m.box((0, y + 0.058, 0.365), (0.035, 0.012, 0.07), "dark")
    nails([(sx * 0.075, y + 0.058, z) for sx in (-1, 1) for z in (0.31, 0.46)], m)

    lid = Model(62)
    arch = lambda a, r=0.0: (-np.cos(a) * (y + 0.012 + r), H + 0.012 + np.sin(a) * (rise + r))
    for k in range(8):                                      # boards along the arch
        a0, a1 = np.pi * (k + 0.04) / 8, np.pi * (k + 0.96) / 8
        (y0, z0), (y1, z1) = arch(a0), arch(a1)
        lid.planks((-x - 0.015, y0, z0), (L + 0.03, 0, 0), (0, y1 - y0, z1 - z0), 1, thick=0.03)
    lid.sheet(lambda u, v: np.stack([(u - 0.5) * L, *arch(v * np.pi, 0.004)], -1), 2, 20, "plank", 0.25)   # no light between them
    ang = np.linspace(0, np.pi, 13)
    for s in (-1, 1):
        for depth in (0.0, 0.03):
            rim = [(s * (x + 0.005 - depth), *arch(a, -0.005)) for a in ang]
            lid.add([(s * (x + 0.005 - depth), 0, H + 0.012)] + rim, [[0, i, i + 1, i + 1] for i in range(1, 13)], "plank",
                    [(q[1] * 3, q[2]) for q in [(0, 0, H)] + rim], 0.85, False)
    for bx in (-x + 0.03, -0.27, 0.27, x - 0.03):           # bands over the lid
        for a0, a1 in zip(ang, ang[1:]):
            (y0, z0), (y1, z1) = arch(a0, 0.022), arch(a1, 0.022)
            lid.box((bx, (y0 + y1) / 2, (z0 + z1) / 2), (0.08, math.hypot(y1 - y0, z1 - z0) + 0.012, 0.02), "iron",
                    (math.degrees(math.atan2(z1 - z0, y1 - y0)), 0, 0))
        nails([(bx, *arch(a, 0.036)) for a in ang[1:-1:2]], lid)
    lid.box((0, y + 0.03, H + 0.035), (L + 0.06, 0.022, 0.05), "iron")
    lid.box((0, y + 0.062, H - 0.015), (0.08, 0.024, 0.15), "steel", tone=0.62)
    turn = turn3(0, 0, math.radians(lid_turn))
    hinge = V([0, -y - 0.02, H + 0.01])
    for p, f, uv, t, mat, smooth in lid.parts:
        m.parts.append(((p - hinge) @ turn.T + hinge, f, uv, t, mat, smooth))
    if lid_turn:                                            # what it holds
        r = m.r
        m.box((0, 0, 0.3), (L - 0.05, W - 0.05, 0.02), "dark")
        m.drape((-0.36, -0.02, 0.29), (0.2, 0.2, 0.1), "sack")
        m.log((0.0, -0.2, 0.36), (0.5, -0.2, 0.36), 0.06, mat="red", ends="red")
        m.log((0.06, -0.08, 0.34), (0.52, -0.1, 0.34), 0.05, mat="hide", ends="hide")
        for _ in range(170):
            d, a = abs(r.normal(0, 0.11)), r.uniform(0, 2 * np.pi)
            at = V([0.2 + d * math.cos(a) * 1.7, 0.13 + d * math.sin(a) * 0.7, 0.33 + 0.09 * math.exp(-(d / 0.11) ** 2)])
            if abs(at[0]) < x - 0.05 and abs(at[1]) < y - 0.05:
                m.box(at, (0.045, 0.045, 0.01), "gold", tuple(r.uniform(-35, 35, 3)), 0.002, r.uniform(0.6, 1.4), 0.004)
    return m


@piece
def stash(n):
    render(n, Model().join(stash_chest(0), scale=STASH_SCALE))


@piece
def stash_open(n):
    render(n, Model().join(stash_chest(104), scale=STASH_SCALE), shadow=False)                # it keeps the shadow of the closed one


@piece
def bedroll(n):
    m = Model(53)

    def mat_(u, v):
        return np.stack([(u - 0.5) * 1.3, (v - 0.5) * 0.55 + 0.02 * np.sin(u * 11), 0.045 + 0.02 * np.sin(v * np.pi) + ripple(u, v, 8, 0.012)], -1)
    m.sheet(mat_, 40, 20, "blue", dirty(80, 0.1), 1.2)
    m.log((-0.58, -0.27, 0.1), (-0.58, 0.27, 0.1), 0.09, mat="hide", ends="hide")
    m.box((0, 0, 0.02), (1.34, 0.6, 0.04), "straw", jitter=0.02)
    render(n, m)


@piece
def spare_wheel(n):
    m = Model(54)
    w = Model(55)
    wheel(w, (0, 0, 0), 0.42, (0, 0, 1))
    tilt = turn3(0, 0, math.radians(-16))
    for p, f, uv, t, mat, sm in w.parts:
        m.parts.append((p @ tilt.T + [0, 0, 0.17], f, uv, t, mat, sm))
    m.stone((0.1, -0.35, 0.12), (0.2, 0.16, 0.14))
    m.tufts([(m.r.normal(0, 0.4), m.r.normal(0.2, 0.3), 0) for _ in range(9)])
    render(n, m)


# ---------------------------------------------------------------- nature

@piece
def boulder(n):
    m = Model(56)
    m.stone((0, 0, 0.22), (0.5, 0.42, 0.38))
    m.stone((0.42, 0.25, 0.1), (0.22, 0.2, 0.16))
    m.stone((-0.35, 0.36, 0.06), (0.14, 0.12, 0.1))
    m.tufts([(math.cos(a) * 0.55, math.sin(a) * 0.5, 0) for a in m.r.uniform(-1, 3, 13)], 0.18)
    render(n, m)


@piece
def rocks(n):
    m = Model(57)
    for _ in range(9):
        s = m.r.uniform(0.05, 0.15)
        x, y = m.r.normal(0, 0.27, 2)
        m.stone((x, y, s * 0.3), (s, s * 0.9, s * 0.7))
    m.tufts([(m.r.normal(0, 0.3), m.r.normal(0, 0.3), 0) for _ in range(6)])
    render(n, m)


def branches(m, start, way, length, rad, depth, tips):
    here, d = V(start, float), V(way, float) / np.linalg.norm(way)
    pts, rs = [here], [rad]
    steps = 4
    for i in range(steps):
        d = d + m.r.normal(0, 0.16, 3) + [0, 0, 0.03]
        d /= np.linalg.norm(d)
        here = here + d * length / steps
        pts.append(here)
        rs.append(rad * (1 - 0.8 * (i + 1) / steps))
    m.path(pts, rs, "bark", 8 if rad > 0.05 else 5, 1.0)
    if depth == 0:
        tips.append(here)
        return
    for _ in range(5 if depth == 4 else 3):
        k = m.r.integers(1, steps)
        side = m.r.normal(0, 1, 3)
        side[2] = abs(side[2]) * 0.45
        branches(m, pts[k], d * 0.75 + side * 0.62, length * m.r.uniform(0.5, 0.75), max(rs[k] * 0.8, 0.006), depth - 1, tips)


def tree(seed, leafy=False):
    m, tips = Model(seed), []
    branches(m, (0, 0, -0.05), (0.08, 0.0, 1), 2.3, 0.19, 4, tips)
    for a in m.r.uniform(0, 6.3, 5):
        m.log((math.cos(a) * 0.08, math.sin(a) * 0.08, 0.22), (math.cos(a) * 0.5, math.sin(a) * 0.5, -0.04), 0.1, 0.03, "bark")
    if leafy:
        t = V(tips)
        c = np.repeat(t, 42, 0) + m.r.normal(0, 0.17, (len(t) * 42, 3))
        m.leaves(c, 0.055)
    m.tufts([(m.r.normal(0, 0.35), m.r.normal(0, 0.35), 0) for _ in range(14)], 0.18)
    return m


for _i, _s in enumerate((101, 104)):
    PIECES["dead_tree%d" % (_i + 1)] = lambda n, s=_s: render(n, tree(s))
    PIECES["tree%d" % (_i + 1)] = lambda n, s=_s: render(n, tree(s + 7, True))


@piece
def pine(n):
    m = Model(58)
    H = 4.2
    m.log((0, 0, -0.05), (0.05, 0, H), 0.16, 0.02, "bark", ends=None)
    for i in range(150):
        t = i / 150
        z = 0.65 + t * (H - 0.7)
        a = i * 2.4
        l = (1 - t) ** 0.85 * 1.25 * m.r.uniform(0.7, 1.1) + 0.08
        tip = V([math.cos(a) * l, math.sin(a) * l, z - 0.28 * l])
        root = V([0, 0, z])
        m.log(root, tip, 0.022 * (1 - t) + 0.006, 0.004, "bark", sides=5, ends=None)
        k = int(150 * l) + 20
        f = m.r.uniform(0.12, 1, k)[:, None]
        c = root + (tip - root) * f + m.r.normal(0, 1, (k, 3)) * [0.10, 0.10, 0.045] * (0.5 + l * 0.6)
        m.leaves(c, 0.075, "needle", 0.9)
    render(n, m)


@piece
def bush(n):
    m = Model(59)
    for _ in range(26):
        a = m.r.uniform(0, 6.3)
        l = m.r.uniform(0.3, 0.62)
        e = V([math.cos(a) * l * 0.8, math.sin(a) * l * 0.8, l * 0.9])
        m.log((0, 0, 0), e, 0.016, 0.006, "bark", sides=5, ends=None)
        m.leaves(e * m.r.uniform(0.35, 1.15, (70, 1)) + m.r.normal(0, 0.09, (70, 3)), 0.05)
    p = [(m.r.normal(0, 0.35), m.r.normal(0, 0.35), 0) for _ in range(10)]
    m.tufts(p, 0.2)
    render(n, m)


@piece
def fern(n):
    m = Model(60)
    for i in range(11):
        a = i / 11 * 2 * np.pi + m.r.uniform(-0.2, 0.2)
        l = m.r.uniform(0.3, 0.45)
        t = np.linspace(0.1, 1, 15)
        x = t * l
        z = 0.32 * np.sin(t * 2.3) * l / 0.4 + 0.02
        for s in (1, -1):
            w = 0.11 * (1 - t) ** 0.7 + 0.015
            c, q = math.cos(a), math.sin(a)
            base = np.stack([c * x, q * x, z], 1)
            tip = base + np.stack([-q * s * w + c * 0.03, c * s * w + q * 0.03, -0.03 * np.ones(15)], 1)
            wd = np.stack([c * np.full(15, 0.012), q * np.full(15, 0.012), np.zeros(15)], 1)
            pts = np.stack([base - wd, base + wd, tip], 1).reshape(-1, 3)
            m.add(pts, np.arange(15)[:, None] * 3 + V([[0, 1, 2, 2]]), "leaf", None, m.r.uniform(0.8, 1.5), False)
    render(n, m)


def tuft_patch(seed, count, spread, size):
    m = Model(seed)
    m.tufts([(m.r.normal(0, spread), m.r.normal(0, spread), 0) for _ in range(count)], size, 16)
    return m


PIECES["tall_grass1"] = lambda n: render(n, tuft_patch(61, 11, 0.22, 0.24))
PIECES["tall_grass2"] = lambda n: render(n, tuft_patch(62, 22, 0.42, 0.2))


# ---------------------------------------------------------------- stream and bridge

STREAM = 8.0                       # the stream repeats after this many tiles


@piece
def stream(n):
    m = Model(63)
    k = 2 * np.pi / STREAM

    def bed(u, v):
        x, y = (u - 0.5) * 4.4, (v - 0.5) * 3 * STREAM
        wob = 0.16 * np.sin(k * y) + 0.10 * np.sin(3 * k * y + 1)
        wide = 1.02 + 0.10 * np.sin(2 * k * y + 2)
        d = np.abs(x - wob) / wide
        z = -0.45 * (1 - np.clip((d - 0.62) / 0.42, 0, 1) ** 1.5)
        rough = grid[(u * 255).astype(int), (v * 3 * 256).astype(int) % 256]
        return np.stack([x, y, z + rough * 0.02 * (d < 1.15) - 0.004], -1)
    grid = noise2(256, 40, 3)
    m.sheet(bed, 160, 900, "dirt", 0.62)
    m.add([(-1.6, -12, -0.27), (1.6, -12, -0.27), (1.6, 12, -0.27), (-1.6, 12, -0.27)], [[0, 1, 2, 3]], "water", None, 1.0, False)
    r = m.r
    things = Model(64)
    for _ in range(170):
        y = r.uniform(-4, 4)
        wob = 0.16 * math.sin(k * y) + 0.10 * math.sin(3 * k * y + 1)
        side = r.choice([-1, 1])
        x = wob + side * r.normal(0.82, 0.2)
        s = r.uniform(0.04, 0.15)
        things.stone((x, y, -0.45 + 0.42 * np.clip((abs(x - wob) - 0.6) / 0.42, 0, 1) + 0.03), (s, s * 0.9, s * 0.7))
    for _ in range(90):
        y = r.uniform(-4, 4)
        wob = 0.16 * math.sin(k * y) + 0.10 * math.sin(3 * k * y + 1)
        x = wob + r.choice([-1, 1]) * r.uniform(1.0, 1.3)
        things.tufts([(x, y, -0.02)], r.uniform(0.14, 0.3), 14)
    for dy in (-STREAM, 0, STREAM):
        m.join(things, (0, dy, 0))
    edge = noise2(256, 26, 9)

    def feather(gx, gy):
        rough = edge[(gx * 32).astype(int) % 256, (np.floor(gy * 32)).astype(int) % 256]
        side = np.clip((1.55 - np.abs(gx) + rough * 0.12) / 0.2, 0, 1)
        return side * (np.abs(gy) <= STREAM / 2 + 0.02)
    # Only the middle stretch is kept, so clip what is rendered to it.
    keep_points = m.points
    m.points = lambda: V([(x, y, z) for x in (-2, 2) for y in (-4.05, 4.05) for z in (-0.45, 0.3)])
    render(n, m, shadow=False, feather=feather)
    m.points = keep_points


def parapet(near):
    """A bridge wall of cut stone along x, with square corner pillars. The near one shows its arch down to the water."""
    m = Model(65 if near else 66)
    r = m.r
    L, thick = 2.0, 0.2
    bottom, spring = (-0.62 if near else 0.0), -0.35
    rows = 6 if near else 3
    h = (0.52 - bottom) / rows

    def stone(c, size, turn=(0, 0, 0), tone=None, bevel=0.022):
        m.box(c, size, "bridge_stone", turn, jitter=0.006, tone=tone or r.uniform(0.7, 1.15), bevel=bevel)

    for row in range(rows):
        z = bottom + row * h
        x = -L - (0.17 if row % 2 else 0)
        while x < L:
            w = r.uniform(0.32, 0.4)
            spans = [(max(x, -L), min(x + w, L))]
            low = max(z, spring)
            if near and low - spring < 0.6:                   # cut the stones to the arch
                half = 1.14 * math.sqrt(1 - ((low - spring) / 0.6) ** 2)
                x0, x1 = spans[0]
                spans = [(x0, min(x1, -half)), (max(x0, half), x1)]
            for x0, x1 in spans:
                if x1 - x0 > 0.06:
                    stone(((x0 + x1) / 2, 0, z + h / 2), (x1 - x0 - 0.012, thick * 2, h - 0.012))
            x += w
    if near:
        for i in range(15):                                   # the ring of the arch
            a = math.pi * (i + 0.5) / 15
            cx, cz = math.cos(a) * 1.05, spring + math.sin(a) * 0.52
            tilt = math.degrees(math.atan2(math.sin(a) / 0.52, math.cos(a) / 1.05))
            stone((cx, 0.03, cz), (0.19, thick * 2 + 0.06, 0.2), (0, 90 - tilt, 0), r.uniform(0.95, 1.3), 0.025)
        for s_ in (1, -1):
            stone((s_ * 1.06, 0.03, (spring + bottom) / 2), (0.2, thick * 2 + 0.06, spring - bottom - 0.01), tone=1.1)
        m.add([(-1.0, -0.05, bottom), (1.0, -0.05, bottom), (0.7, -0.05, 0.02), (-0.7, -0.05, 0.02)], [[0, 1, 2, 3]], "dark")
    x = -L
    while x < L - 0.05:                                       # coping stones
        w = min(r.uniform(0.38, 0.46), L - x)
        stone((x + w / 2, 0, 0.59), (w - 0.014, thick * 2 + 0.1, 0.14), tone=r.uniform(1.05, 1.4), bevel=0.028)
        x += w
    for s_ in (1, -1):                                        # the corner pillars
        cx = s_ * (L + 0.22)
        z = bottom
        k = 0
        while z < 0.97:
            hh = min(0.2, 1.0 - z)
            cut = 0.06 if k % 2 else -0.06
            stone((cx - 0.13 + cut / 2, 0, z + hh / 2), (0.26 + cut - 0.012, 0.54, hh - 0.012))
            stone((cx + 0.13 + cut / 2, 0, z + hh / 2), (0.26 - cut - 0.012, 0.54, hh - 0.012))
            z += hh
            k += 1
        stone((cx, 0, 1.07), (0.66, 0.68, 0.15), tone=1.35, bevel=0.035)
    m.tufts([(r.uniform(-L, L), 0.3, 0) for _ in range(6)] if not near else
            [(s_ * r.uniform(1.4, 2.4), 0.32, 0) for s_ in (1, -1) for _ in range(4)])
    return m


PIECES["bridge_far"] = lambda n: render(n, parapet(False))
PIECES["bridge_near"] = lambda n: render(n, parapet(True), hole=(-1.14, 1.14))


@piece
def bridge_deck(n):
    m = Model(67)
    r = m.r
    m.box((0, 0, -0.07), (5.1, 2.9, 0.08), "dirt", tone=0.5)
    side = 2.9 / 6
    for row in range(6):                                      # big worn paving slabs
        x = -2.6 - (side / 2 if row % 2 else 0)
        while x < 2.6:
            w = r.uniform(0.42, 0.56)
            m.box((x + w / 2, -1.45 + (row + 0.5) * side, -0.018 + r.uniform(-0.006, 0.006)), (w - 0.028, side - 0.028, 0.08),
                  "flag", (r.uniform(-1.2, 1.2), r.uniform(-1.2, 1.2), r.uniform(-1.2, 1.2)), jitter=0.008,
                  tone=r.uniform(0.65, 1.3), bevel=0.025)
            x += w
    edge = noise2(256, 20, 19)
    render(n, m, shadow=False, feather=lambda gx, gy: np.clip(
        (2.6 - np.abs(gx) + edge[(gx * 32).astype(int) % 256, np.floor(gy * 32).astype(int) % 256] * 0.22) / 0.35, 0, 1)
        * (np.abs(gy) < 1.45))


def bank_rocks(n):
    """Big wet boulders where the stream passes under a bridge."""
    m = Model(150 + int(n[-1]))
    r = m.r
    for x, y, s in ((0, 0, 0.42), (0.48, 0.18, 0.28), (-0.4, 0.26, 0.22), (0.12, -0.42, 0.24), (-0.3, -0.3, 0.15), (0.55, -0.25, 0.13)):
        x, y = x + r.uniform(-0.08, 0.08), y + r.uniform(-0.08, 0.08)
        m.stone((x, y, s * 0.3), (s, s * r.uniform(0.8, 1.0), s * r.uniform(0.6, 0.8)), "bridge_stone", rough=0.16,
                tone=r.uniform(0.4, 0.65))
    render(n, m)


PIECES["bank_rocks1"] = PIECES["bank_rocks2"] = bank_rocks


@piece
def brazier(n):
    """An iron fire basket on three legs."""
    m = Model(152)
    for a in (0.5, 2.6, 4.7):
        m.log((math.cos(a) * 0.26, math.sin(a) * 0.26, 0), (0, 0, 0.6), 0.024, 0.022, "iron", wobble=0.02)
    m.log((0, 0, 0.5), (0, 0, 1.02), 0.034, 0.03, "iron", wobble=0.02)
    m.ring((0, 0, 0.6), (0, 0, 1), 0.05, 0.018, "iron")
    m.lathe((0, 0, 1.0), [(0, 0), (0.1, 0.02), (0.12, 0.07), (0, 0.08)], "iron", 14)
    for k in range(9):
        a = k / 9 * 2 * np.pi
        m.log((math.cos(a) * 0.11, math.sin(a) * 0.11, 1.04), (math.cos(a) * 0.17, math.sin(a) * 0.17, 1.36), 0.013, 0.013,
              "iron", wobble=0)
    m.ring((0, 0, 1.18), (0, 0, 1), 0.138, 0.013, "iron")
    m.ring((0, 0, 1.34), (0, 0, 1), 0.167, 0.016, "iron")
    for _ in range(40):
        a, d = m.r.uniform(0, 6.3), m.r.uniform(0, 0.1)
        m.stone((math.cos(a) * d, math.sin(a) * d, 1.1 + m.r.uniform(0, 0.14)), m.r.uniform(0.03, 0.045),
                "ember" if m.r.random() < 0.7 else "char")
    render(n, m)


# ---------------------------------------------------------------- ground

PATCH = 8                          # a ground picture repeats after this many tiles


def ground_model(kind):
    m = Model({"grass": 70, "dirt": 71, "mud": 72}[kind])
    r = m.r
    n = 512
    big, small, tiny = noise2(n, 10, 1), noise2(n, 60, 2), noise2(n, 200, 3)
    height = {"grass": big * 0.02 + small * 0.012, "dirt": big * 0.016 + small * 0.010 + tiny * 0.007,
              "mud": big * 0.022 + small * 0.016 + tiny * 0.003}[kind]
    shade = {"grass": 0.8 + 0.12 * big, "dirt": 0.92 + 0.09 * big + 0.08 * small,
             "mud": 0.95 + 0.14 * big + 0.08 * small}[kind]
    a = np.arange(n + 1) % n
    zz, tt = height[a][:, a], np.clip(shade, 0.35, 1.5)[a][:, a]
    m.sheet(lambda u, v: np.stack([u * PATCH, v * PATCH, zz], -1), n + 1, n + 1, {"grass": "soil", "dirt": "dirt", "mud": "wetmud"}[kind], lambda u, v: tt)

    def where(count):
        p = r.uniform(0, PATCH, (count, 2))
        i = (p / PATCH * n).astype(int) % n
        return np.concatenate([p, height[i[:, 0], i[:, 1]][:, None] - 0.004], 1), big[i[:, 0], i[:, 1]], small[i[:, 0], i[:, 1]]
    if kind == "grass":
        p, b, s = where(150000)
        keep = b * 0.8 + s * 0.5 + r.normal(0, 0.4, len(b)) > -0.9
        p, b = p[keep], b[keep]
        m.blades(p, 0.07, 0.016, "grass", 1.1, r.uniform(0.45, 1.3, len(p)) * (0.92 + 0.14 * b))
        p, b, s = where(9000)
        m.blades(p, 0.1, 0.014, "straw", 1.6, r.uniform(0.2, 0.55, len(p)))
        p, b, s = where(5000)
        m.leaves(p[b > 0.6] + [0, 0, 0.05], 0.045)
    else:
        p, b, s = where(1500 if kind == "dirt" else 900)
        for q in p:
            size = 0.012 + 0.05 * r.random() ** 4
            m.stone(q, (size, size * 0.8, size * 0.6), "stone", tone=r.uniform(0.5, 1.1))
        p, b, s = where(9000 if kind == "dirt" else 2500)
        m.blades(p, 0.03, 0.012, "straw", 3.0, r.uniform(0.2, 0.7, len(p)))
        for q in where(130)[0]:
            a = r.uniform(0, 6.3)
            l = r.uniform(0.05, 0.16)
            m.log(q, q + [math.cos(a) * l, math.sin(a) * l, 0.01], 0.008, 0.004, "bark", sides=5, ends=None)
    if kind == "mud":
        m.add([(0, 0, -0.022), (PATCH, 0, -0.022), (PATCH, PATCH, -0.022), (0, PATCH, -0.022)], [[0, 1, 2, 3]], "water", None, 1.6, False)
    return m


def ground(n):
    import bpy
    s = scene()
    s.cycles.samples = 20
    for o in to_blender(cobble_model() if n[7:] == "cobble" else ground_model(n[7:])):
        for dx in range(-1, 2):                          # repeats around it, sharing the same shapes
            for dy in range(-1, 2):
                if dx or dy:
                    c = bpy.data.objects.new("copy", o.data)
                    c.location = (dx * PATCH, -dy * PATCH, 0)
                    s.collection.objects.link(c)
    w, h = PATCH * 128, PATCH * 64
    # The same patch as a rectangle: half of it comes from the neighbouring repeats.
    a = shoot((-w // 2, 0, w // 2, h))
    a[..., 3] = 1
    Image.fromarray(old_school(a)[..., :3]).save(os.path.join(OUT, n + ".png"), optimize=True)
    print("made", n, flush=True)


for _k in ("grass", "dirt", "mud", "cobble"):
    PIECES["ground_" + _k] = ground


# ---------------------------------------------------------------- flames and light

FRAMES = 32
BLEND = 10                         # frames at the end that fade into the beginning, so that it loops


def burn(cells, height, source, lick, cool, seed):
    """Lets a small fire burn as a real 3D gas: hot gas rises, swirls and cools. Returns its glow, seen from the side."""
    from scipy import fft
    from scipy.ndimage import map_coordinates
    r = np.random.default_rng(seed)
    shape = (cells, cells, height)
    at = np.stack(np.meshgrid(*[np.arange(n) for n in shape], indexing="ij")).astype(np.float32)
    x, y, z = at[0] - (cells - 1) / 2, at[1] - (cells - 1) / 2, at[2]
    k = np.stack(np.meshgrid(fft.fftfreq(cells), fft.fftfreq(cells), fft.rfftfreq(height), indexing="ij")).astype(np.float32)
    k2 = (k ** 2).sum(0)
    k2[0, 0, 0] = 1
    speed = np.zeros((3,) + shape, np.float32)
    heat = np.zeros(shape, np.float32)
    calm = np.clip((height - 4 - z) / 10, 0, 1) * np.clip((cells / 2 - 1 - np.hypot(x, y)) / 5, 0, 1)
    tongues = r.uniform(0, 2 * np.pi, (7, 3))
    pictures = []
    every, warm_up = 3, 90
    for step in range(warm_up + (FRAMES + BLEND) * every):
        t = step * 0.055
        bed = np.zeros((cells, cells), np.float32)       # several tongues that come and go
        for i, (a, b, c) in enumerate(tongues):
            d = 0 if i == 0 else source * 0.8
            cx, cy = d * math.cos(a + 0.5 * math.sin(t + c)), d * math.sin(a + 0.5 * math.sin(t + c))
            size = source * (0.36 + 0.11 * math.sin(2.1 * t + b))
            bed += (0.75 + 0.25 * math.sin(3.3 * t + c)) * np.exp(-((x[..., 0] - cx) ** 2 + (y[..., 0] - cy) ** 2) / size ** 2)
        bed = np.clip(bed, 0, 1)[..., None] * np.exp(-((z - 4 - 1.5 * bed[..., None]) / 2.5) ** 2)
        heat = np.maximum(heat, bed)
        speed[2] += lick * heat
        # Swirls smaller than the cells are lost, so they are put back in.
        gx, gy, gz = [np.stack(np.gradient(c)) for c in speed]
        curl = np.stack([gz[1] - gy[2], gx[2] - gz[0], gy[0] - gx[1]])
        size = np.sqrt((curl ** 2).sum(0))
        way = np.stack(np.gradient(size))
        way /= np.sqrt((way ** 2).sum(0)) + 1e-4
        speed += 0.22 * np.cross(way, curl, axis=0)
        speed[:2] += r.normal(0, 0.05, 2)[:, None, None, None].astype(np.float32) * (z / height)
        speed *= calm
        f = fft.rfftn(speed, axes=(1, 2, 3), workers=4)  # gas can't be squeezed
        f -= k * ((k * f).sum(0) / k2)
        speed = fft.irfftn(f, s=shape, axes=(1, 2, 3), workers=4).astype(np.float32)
        back = at - speed
        speed = np.stack([map_coordinates(c, back, order=1, mode="constant") for c in speed])
        heat = map_coordinates(heat, back, order=1, mode="constant") * calm
        heat = np.maximum(heat - cool * (0.35 + heat ** 2), 0)
        if step >= warm_up and (step - warm_up) % every == 0:
            pictures.append((np.clip(heat - 0.10, 0, 1) ** 1.3).sum(1).T[::-1])
    return np.stack(pictures)


def flame(n):
    """A looping sheet of 32 flame pictures side by side."""
    from scipy.ndimage import gaussian_filter, zoom
    w, h, cells, height, source, lick, cool, thick, seed = {
        "flame_torch": (48, 72, 36, 54, 6.2, 0.22, 0.019, 3.0, 4),
        "flame_campfire": (112, 128, 56, 64, 12.5, 0.21, 0.027, 4.6, 8),
        "flame_menu": (256, 304, 80, 95, 17.0, 0.26, 0.019, 6.5, 8)}[n]
    glow = burn(cells, height, source, lick, cool, seed)
    for i in range(BLEND):                               # the last frames lead back to the first one
        t = (i + 1) / (BLEND + 1)
        glow[i] = glow[i] * t + glow[FRAMES + i] * (1 - t)
    lean = (glow.sum((0, 1)) * np.arange(cells)).sum() / glow.sum() - (cells - 1) / 2
    glow = np.roll(glow, -round(lean), axis=2)           # on average, right above the wood
    sheet = np.zeros((h, w * FRAMES, 4))
    r = np.random.default_rng(1)
    for f in range(FRAMES):
        g = np.clip(zoom(glow[f], (h / height, w / cells), order=3), 0, None) / thick
        g = np.clip(g * 1.35 - gaussian_filter(g, 1.6) * 0.35, 0, None)
        v = 1 - np.exp(-1.5 * g)
        v = np.clip(v + r.uniform(-0.012, 0.012, v.shape) * (v > 0.03), 0, 1)
        c = np.stack([np.interp(v, [0, 0.15, 0.4, 0.7, 1], q) for q in
                      ([0.35, 0.58, 0.82, 0.95, 1.00], [0.05, 0.12, 0.31, 0.56, 0.80], [0.01, 0.02, 0.05, 0.16, 0.44])], -1)
        alpha = np.clip(v * 1.7, 0, 0.94) ** 1.15
        sheet[:, f * w:(f + 1) * w] = np.concatenate([c, alpha[..., None]], -1)
    up = np.arange(h)[::-1, None] / h                    # rounded and see-through at the bottom, where the wood is
    across = np.abs((np.arange(w * FRAMES)[None] % w - w / 2) / (w / 2))
    sheet[..., 3] *= np.clip((up - 0.25 * across ** 2) / 0.08, 0, 1)
    Image.fromarray((np.clip(sheet, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, n + ".png"), optimize=True)
    print("made", n, flush=True)


PIECES["flame_torch"] = PIECES["flame_campfire"] = flame


@piece
def light(n):
    """A soft pool of light, flattened like the ground."""
    y, x = np.mgrid[0:128, 0:256]
    d = np.hypot((x - 127.5) / 128, (y - 63.5) / 64)
    v = np.clip(1 - d, 0, 1) ** 1.6
    im = np.full((128, 256, 4), 255, np.uint8)
    im[..., :3] = (v * 255)[..., None]
    Image.fromarray(im).save(os.path.join(OUT, n + ".png"), optimize=True)
    print("made", n, flush=True)


@piece
def firelight(n):
    """The light of a fire: even around it, and fading out so slowly that no edge shows."""
    y, x = np.mgrid[0:128, 0:256]
    d2 = ((x - 127.5) / 128) ** 2 + ((y - 63.5) / 64) ** 2
    v = np.clip(1 - d2, 0, 1) ** 2.2
    im = np.full((128, 256, 4), 255, np.uint8)
    im[..., :3] = np.round(v * 255)[..., None]
    Image.fromarray(im).save(os.path.join(OUT, n + ".png"), optimize=True)
    print("made", n, flush=True)


if __name__ == "__main__":
    names = sys.argv[1:]
    if names == ["--list"]:
        print("\n".join(PIECES))
    else:
        os.makedirs(OUT, exist_ok=True)
        for name in names or PIECES:
            PIECES[name](name)
