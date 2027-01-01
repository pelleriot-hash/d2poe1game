"""What the characters are built from: sculpted solids, cloth, straps, hair and fur, and their materials.

See character_rig.py for the units and the skeleton, and class_models.py for the characters.
"""
import math
import os
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from clay import Clay, curve, resample, rotation
from character_rig import BONES, INDEX, Cloth, apply, bake, joints, skin, solve, unit, weights

V = np.array

# dark, middle and light colour, grain per tile, bump, roughness, metal
MATERIALS = {
    "skin": ("#7c5746", "#97705b", "#a9836d", 60, 0.10, 0.55, 0),
    "leather": ("#130c08", "#38251a", "#5e4531", 55, 0.5, 0.6, 0),
    "darkleather": ("#0a0807", "#211a17", "#3f342d", 55, 0.5, 0.5, 0),
    "cloth": ("#2e2c2a", "#4d4a46", "#68645e", 90, 0.5, 0.95, 0),       # painted in the colour it needs
    "wool": ("#100f10", "#262326", "#3d393b", 90, 0.6, 0.95, 0),
    "fur": ("#14110f", "#3c352f", "#77695b", 25, 0.2, 0.9, 0),
    "hair": ("#1a120c", "#4a3524", "#806040", 25, 0.1, 0.6, 0),
    "steel": ("#24272b", "#666c72", "#a9afb3", 40, 0.25, 0.36, 0.75),
    "iron": ("#0e0f11", "#34363a", "#6c7075", 40, 0.35, 0.45, 0.7),
    "blacksteel": ("#15161a", "#46484e", "#9a6c38", 40, 0.25, 0.38, 0.75),     # where it is worn, bronze shows
    "silver": ("#2c2c2c", "#7c7b77", "#c0beb6", 50, 0.3, 0.35, 0.75),
    "gold": ("#3a2509", "#8a6426", "#c89c4c", 50, 0.3, 0.38, 0.75),
    "wood": ("#1a100a", "#4a2f1d", "#6f4c31", 60, 0.4, 0.6, 0),
    "bone": ("#4a4232", "#8b8067", "#b5aa8c", 50, 0.3, 0.7, 0),
    "eye": ("#8a8279", "#978f85", "#a39b90", 10, 0.0, 0.15, 0),
    "gem": ("#1a0f38", "#4b3292", "#8a6fe0", 30, 0.0, 0.1, 0),
}


def linear(hexa):
    c = V([int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return np.where(c < 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def ramp(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ripple(x, seed, waves=5, low=1, high=9):
    """A smooth random line over 0..1 that joins up at the ends, about -1 to 1."""
    r = np.random.default_rng(seed)
    x = np.asarray(x, float)
    out = np.zeros_like(x)
    for _ in range(waves):
        out = out + r.uniform(.5, 1) * np.sin(2 * np.pi * (r.integers(low, high + 1) * x + r.uniform()))
    return out / math.sqrt(waves) / .75


def ragged(seed, depth, notches=26, base=.0):
    """The torn lower edge of a cloth, as the share of its length that is left at each place."""
    def hem(u):
        r = np.random.default_rng(seed)
        x = np.asarray(u) * notches
        i = np.floor(x).astype(int) % notches
        size, mid = r.uniform(.15, 1, notches), r.uniform(.25, .75, notches)
        f = x % 1
        tooth = np.where(f < mid[i], f / mid[i], (1 - f) / (1 - mid[i]))
        return 1 - base * 0 - depth * (.55 * size[i] * (1 - tooth ** .8) + .45 * (.5 + .5 * ripple(u, seed + 1, 4, 2, 7)))
    return hem


class Builder:
    """Collects the parts of one character. coarse is 1 for the menu and larger for the small game sprites."""

    def __init__(self, wide=1.0, tall=1.0, hips=1.0, coarse=1.0, seed=1):
        self.j = joints(wide, tall, hips)
        self.coarse, self.r = coarse, np.random.default_rng(seed)
        self.parts, self.cloths = [], []
        self.torso_tree = None
        self.slot = None                                 # the armour that hides what is added from here on, such as "helmet"

    # -- plain parts

    def add(self, p, f, mat, bones=None, w=None, paint=None, tone=None, smooth=True, soft=.016, show=None, uv=None):
        p = np.asarray(p, float)
        f = np.asarray(f, int)
        if len(p) == 0 or len(f) == 0:
            return
        if f.shape[1] == 3:
            f = f[:, [0, 1, 2, 2]]
        if w is None:
            w = weights(p, self.j, bones, soft)
        self.parts.append(dict(p=p, f=f, mat=mat, w=w, smooth=smooth, show=show, slot=self.slot, uv=uv, paint=self._paint(paint, len(p)),
                               tone=np.broadcast_to(np.asarray(1.0 if tone is None else tone, float), (len(p),))))
        return p, f

    @staticmethod
    def _paint(paint, n):
        """Colour and how strongly it covers the material, per point."""
        if paint is None:
            return np.zeros((n, 4))
        if isinstance(paint, str):
            return np.tile(np.r_[linear(paint), 1.0], (n, 1))
        return np.asarray(paint, float).reshape(n, 4)

    def solid(self, build, lo, hi, step, mat, bones=None, mirror=False, **more):
        """Sculpts with a Clay and adds the result. build gets the clay."""
        step = step * (1 + (self.coarse - 1) * .75)
        if mirror:
            lo = (-4 * step, lo[1], lo[2])
        c = Clay(step, lo, hi)
        build(c)
        p, f = c.mesh(mirror=mirror, wear=0)
        for key in ("paint", "tone", "w"):
            if callable(more.get(key)):
                more[key] = more[key](p)
        return self.add(p, f, mat, bones, **more)

    def limbs(self, sticks, mat, bones, step=.004, k=.012, **more):
        """Rounded sticks melted together: a list of (from, to, radius, radius)."""
        ends = np.concatenate([[V(a, float) - max(r, s), V(a, float) + max(r, s), V(b, float) - max(r, s), V(b, float) + max(r, s)] for a, b, r, s in sticks])
        def build(c):
            for a, b, r, s in sticks:
                c.limb(a, b, r, s, k)
        return self.solid(build, ends.min(0) - k - .012, ends.max(0) + k + .012, step, mat, bones, **more)

    def surface(self, fn, nu, nv, mat, bones=None, wrap=False, look=None, **more):
        """A sheet from a function of (u, v), both 0..1. u goes across (around, if wrap) and v goes down."""
        nu, nv = max(6, int(nu / self.coarse)), max(3, int(nv / self.coarse))
        u = np.arange(nu) / nu if wrap else np.linspace(0, 1, nu)
        u, v = np.meshgrid(u, np.linspace(0, 1, nv))
        p = np.stack(np.broadcast_arrays(*fn(u, v)), -1).reshape(-1, 3)
        if look:
            more["paint"], more["tone"] = look(u.ravel(), v.ravel())
        return self.add(p, grid_faces(nv, nu, wrap), mat, bones, **more)

    def ball(self, at, size, mat, bones, turn=(0, 0, 0), n=14, **more):
        n = max(6, int(n / self.coarse))
        a, b = np.meshgrid(np.arange(2 * n) / (2 * n) * 2 * np.pi, np.linspace(0, np.pi, n))
        p = np.stack([np.cos(a) * np.sin(b), np.sin(a) * np.sin(b), np.cos(b)], -1).reshape(-1, 3)
        q = p * V(np.broadcast_to(size, 3), float) @ rotation(turn).T + V(at, float)
        for key in ("paint", "tone"):
            if callable(more.get(key)):
                more[key] = more[key](p)
        return self.add(q, grid_faces(n, 2 * n, True), mat, bones, **more)

    def disc(self, at, facing, radius, thick, mat, bones, ridges=0, spokes=0, **more):
        """A round brooch, buckle or medal with a raised rim and a relief."""
        n, m = max(16, int(48 / self.coarse)), max(6, int(16 / self.coarse))
        a, r = np.meshgrid(np.arange(n) / n * 2 * np.pi, np.linspace(1, 0, m))
        h = .35 + .65 * np.exp(-((r - .86) / .10) ** 2) + .8 * np.exp(-(r / .24) ** 2)
        if spokes:
            h = h + .5 * (np.cos(a * spokes) > .55) * (r > .25) * (r < .78)
        h = np.where(r > .97, 0, h)
        z = unit(facing)
        x = unit(np.cross([0, 0, 1.0] if abs(z[2]) < .9 else [1.0, 0, 0], z))
        y = np.cross(z, x)
        p = V(at, float) + (np.cos(a) * r * radius)[..., None] * x + (np.sin(a) * r * radius)[..., None] * y + (h * thick)[..., None] * z
        return self.add(p.reshape(-1, 3), grid_faces(m, n, True), mat, bones, tone=(.55 + .45 * np.clip(h, 0, 1.3)).ravel(), **more)

    def band(self, points, width, thick, mat, bones, closed=False, out=None, snap=0.0, tone=None, sides=None, paint=None, count=None, edge=None, **more):
        """A strap along a curve. out is its outer side: a point it faces away from, or None for the body's axis.
        snap lays it that far above the torso's skin."""
        count = max(8, int((count or 60) / self.coarse))
        pts = V(points, float)
        if closed:
            t = np.linspace(0, 1, len(pts) + 1)
            line = CubicSpline(t, np.vstack([pts, pts[:1]]), bc_type="periodic")(np.arange(count) / count)
        else:
            line = resample(pts, count)
        if out is None:
            n = line * [1, 1, 0] - V([0, .01, 0])
        else:
            n = line - V(out, float)
        if snap and self.torso_tree:
            tree, p, normal = self.torso_tree
            for _ in range(2):
                near = tree.query(line, k=6)[1]
                line = p[near].mean(1) + normal[near].mean(1) * snap
            n = normal[near].mean(1)
            if len(line) > 8:
                pad = "wrap" if closed else "edge"
                box = np.ones(5) / 5
                line = np.stack([np.convolve(np.pad(line[:, i], 2, mode=pad), box, "valid") for i in range(3)], -1)
        along = np.roll(line, -1, 0) - np.roll(line, 1, 0) if closed else np.gradient(line, axis=0)
        along /= np.linalg.norm(along, axis=1, keepdims=True)
        n = n - (n * along).sum(1, keepdims=True) * along
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        side = np.cross(along, n)
        shape = V([(-.5, 0), (-.5, .7), (-.42, 1), (-.3, .86), (.3, .86), (.42, 1), (.5, .7), (.5, 0)])
        p = line[:, None] + side[:, None] * (shape[:, 0] * width)[None, :, None] + n[:, None] * (shape[:, 1] * thick)[None, :, None]
        m = len(shape)
        f = grid_faces(count, m, False, closed)
        shade = np.tile([.5, .8, 1.15, .9, .9, 1.15, .8, .5], count)
        colour = None
        if edge or paint:
            colour = np.zeros((count, m, 4))
            if paint:
                colour[:] = np.r_[linear(paint), 1]
            if edge:
                colour[:, [1, 2, 5, 6]] = np.r_[linear(edge), 1]
        return self.add(p.reshape(-1, 3), f, mat, bones, tone=shade * (1 if tone is None else tone), paint=colour, **more)

    # -- hair and fur

    def strands(self, paths, radius, mat, bones, tone=None, flat=.45, paint=None, soft=.03):
        """Tapered locks. paths is (locks, points, 3) and radius the thickness at the root of each."""
        paths = np.asarray(paths, float)
        k, s = paths.shape[:2]
        if k == 0:
            return
        along = np.gradient(paths, axis=1)
        along /= np.maximum(np.linalg.norm(along, axis=2, keepdims=True), 1e-9)
        r = self.r.normal(size=(k, 1, 3))
        a = np.cross(along, r)
        a /= np.maximum(np.linalg.norm(a, axis=2, keepdims=True), 1e-9)
        b = np.cross(along, a)
        t = np.linspace(0, 1, s)
        size = np.broadcast_to(np.asarray(radius, float), (k,))[:, None] * (np.minimum(1, .22 + 4.5 * t) * (1 - t ** 2.2) + .04)
        corners = [(1, 0), (0, flat), (-1, 0), (0, -flat)]
        p = np.stack([paths + (a * x + b * y) * size[..., None] for x, y in corners], 2)
        i = (np.arange(k)[:, None, None] * s + np.arange(s - 1)[None, :, None]) * 4
        c = np.arange(4)
        f = np.stack([i + c, i + (c + 1) % 4, i + 4 + (c + 1) % 4, i + 4 + c], -1).reshape(-1, 4)
        shade = self.r.uniform(.55, 1.35, k) if tone is None else np.broadcast_to(tone, (k,)) * self.r.uniform(.7, 1.25, k)
        shade = (shade[:, None, None] * (.55 + .6 * t)[None, :, None] * np.ones(4)).ravel()
        colour = None
        if paint is not None:
            colour = np.tile(np.r_[linear(paint), .8], (k * s * 4, 1))
        self.add(p.reshape(-1, 3), f, mat, bones, tone=shade, paint=colour, soft=soft)

    def sample(self, p, f, count, where=None):
        """Random places on a mesh, with the way out of it."""
        a, b, c = p[f[:, 0]], p[f[:, 1]], p[f[:, 2]]
        n = np.cross(b - a, c - a)
        area = np.linalg.norm(n, axis=1)
        if where is not None:
            area = area * where((a + b + c) / 3)
        pick = self.r.choice(len(f), count, p=area / area.sum())
        x, y = self.r.uniform(size=(2, count))
        over = x + y > 1
        x[over], y[over] = 1 - x[over], 1 - y[over]
        q = a[pick] + (b[pick] - a[pick]) * x[:, None] + (c[pick] - a[pick]) * y[:, None]
        n = n[pick] / np.maximum(np.linalg.norm(n[pick], axis=1, keepdims=True), 1e-12)
        return q, n

    def grow(self, roots, ways, length, comb, turn=.35, points=7, curl=.0, clear=()):
        """Lets locks grow from the roots: first along ways, then more and more along comb (a vector or one per lock).
        clear is a list of balls and sticks (from, to, radius) they stay outside of."""
        k = len(roots)
        points = max(4, int(round(points / self.coarse ** .5)))
        length = np.broadcast_to(np.asarray(length, float), (k,))[:, None] / (points - 1)
        way = np.asarray(ways, float) + self.r.normal(0, .12, (k, 3))
        comb = np.broadcast_to(np.asarray(comb, float), (k, 3)) + self.r.normal(0, .10, (k, 3))
        out, p = [np.asarray(roots, float)], np.asarray(roots, float)
        phase = self.r.uniform(0, 6.3, (k, 1))
        for i in range(1, points):
            way = way * (1 - turn) + comb * turn
            way /= np.linalg.norm(way, axis=1, keepdims=True)
            wave = np.cross(way, [0, 1.0, .2]) * np.sin(phase + i / points * 11.0) * curl
            p = p + (way + wave) * length
            for a, b, r in clear:
                a, b = V(a, float), V(b, float)
                ab = b - a
                t = np.clip((p - a) @ ab / max(ab @ ab, 1e-9), 0, 1)
                d = p - a - t[:, None] * ab
                far = np.linalg.norm(d, axis=1)
                p = p + d * np.maximum(r / np.maximum(far, 1e-6) - 1, 0)[:, None]
            out.append(p)
        return np.stack(out, 1)

    def fur(self, mesh, count, length, bones, comb=(0, 0, -1), lift=.6, radius=.006, where=None, mat="fur", tone=None, paint=None):
        """Covers a mesh, as returned by the other functions, with tufts."""
        count = int(count / self.coarse ** 1.5)
        q, n = self.sample(*mesh, count, where)
        ways = n * lift + unit(comb) * (1 - lift)
        paths = self.grow(q, ways, length * self.r.uniform(.6, 1.25, count), comb, .3, 4)
        self.strands(paths, radius * self.coarse ** .6 * self.r.uniform(.7, 1.3, count), mat, bones, paint=paint, tone=tone)

    def braid(self, points, radius, mat, bones, tone=1.0, paint=None):
        """Three locks wound around each other along a curve."""
        line = curve(points, 14)
        t = np.linspace(0, 1, len(line))
        along = np.gradient(line, axis=0)
        along /= np.linalg.norm(along, axis=1, keepdims=True)
        a = np.cross(along, [0, 1.0, .1])
        a /= np.linalg.norm(a, axis=1, keepdims=True)
        b = np.cross(along, a)
        size = np.linalg.norm(np.diff(line, axis=0), axis=1).sum()
        turns = size / radius / 4.2 * 2 * np.pi
        thin = 1 - .45 * t
        for i in range(3):
            w = t * turns + i * 2 * np.pi / 3
            path = line + (a * np.sin(w)[:, None] * .62 + b * (np.sin(2 * w) * .35)[:, None]) * (radius * thin)[:, None]
            self.band_round(path, radius * .62 * thin, mat, bones, tone=tone * self.r.uniform(.8, 1.15), paint=paint)

    def band_round(self, line, radius, mat, bones, tone=1.0, paint=None, sides=8, closed=False):
        """A round cord along points."""
        line = np.asarray(line, float)
        sides = max(5, int(sides / self.coarse ** .5))
        radius = np.broadcast_to(radius, (len(line),))
        along = np.roll(line, -1, 0) - np.roll(line, 1, 0) if closed else np.gradient(line, axis=0)
        along /= np.maximum(np.linalg.norm(along, axis=1, keepdims=True), 1e-9)
        a = np.cross(along, [.13, 1.0, .21])
        a /= np.linalg.norm(a, axis=1, keepdims=True)
        b = np.cross(along, a)
        c = np.arange(sides) / sides * 2 * np.pi
        p = line[:, None] + (a[:, None] * np.cos(c)[None, :, None] + b[:, None] * np.sin(c)[None, :, None]) * radius[:, None, None]
        return self.add(p.reshape(-1, 3), grid_faces(len(line), sides, True, closed), mat, bones, tone=tone, paint=paint)

    # -- cloth

    def cloth(self, fn, across, down, fine, mat, bones, loose, capsules, wrap=False, look=None, folds=None, hem=None, soft=.03, **more):
        """Simulated cloth. fn gives its shape at rest, on a coarse grid of across x down. fine is the size of
        the grid that is drawn. folds(u, v) lifts the drawn surface, hem(u) is how much of the length is left."""
        u = np.arange(across) / across if wrap else np.linspace(0, 1, across)
        v = np.linspace(0, 1, down)
        uu, vv = np.meshgrid(u, v)
        grid = np.stack(np.broadcast_arrays(*fn(uu, vv)), -1)
        w = weights(grid.reshape(-1, 3), self.j, bones, soft)
        c = Cloth(grid, w, loose(vv) if callable(loose) else loose, capsules, wrap, **more)
        m, n = int(fine[0] / self.coarse), int(fine[1] / self.coarse)
        uf = np.arange(m) / m if wrap else np.linspace(0, 1, m)
        if wrap:
            eye = np.eye(across)
            a = CubicSpline(np.arange(across + 1) / across, np.vstack([eye, eye[:1]]), bc_type="periodic")(uf)
        else:
            a = CubicSpline(u, np.eye(across))(uf)
        vf = np.linspace(0, 1, n)
        b = CubicSpline(v, np.eye(down))(vf)
        keep = hem(uf) if hem else np.ones(m)
        vv = vf[:, None] * keep[None]
        uu = np.broadcast_to(uf, vv.shape)
        x = np.clip(vv * (n - 1), 0, n - 1 - 1e-6)
        row = x.astype(int)
        paint, tone = look(uu.ravel(), vv.ravel(), (vf[:, None] - 1 + 0 * uu).ravel()) if look else (None, None)
        rest = np.einsum("ni,ijk,mj->nmk", b, grid, a)
        self.cloths.append(dict(sim=c, a=a, b=b, row=row, part=x - row, f=grid_faces(n, m, wrap), mat=mat,
                                folds=folds(uu, vv) if folds else np.zeros(vv.shape), rest=self._pick(rest, row, x - row).reshape(-1, 3),
                                paint=self._paint(paint, n * m), wrap=wrap, slot=self.slot,
                                tone=np.broadcast_to(np.asarray(1.0 if tone is None else tone, float), (n * m,))))

    @staticmethod
    def _pick(p, row, part):
        col = np.arange(p.shape[1])
        return p[row, col] * (1 - part[..., None]) + p[row + 1, col] * part[..., None]

    def drape(self, c, grid):
        """The drawn surface of a cloth from its coarse grid."""
        p = np.einsum("ni,ijk,mj->nmk", c["b"], grid, c["a"])
        p = self._pick(p, c["row"], c["part"])
        du = np.roll(p, -1, 1) - np.roll(p, 1, 1) if c["wrap"] else np.gradient(p, axis=1)
        n = np.cross(np.gradient(p, axis=0), du)
        n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
        return (p + n * c["folds"][..., None]).reshape(-1, 3)

    # -- all of it

    def finish(self):
        """Joins the plain parts that share a material."""
        groups = {}
        for q in self.parts:
            groups.setdefault((q["mat"], q["smooth"], q["show"], q["slot"]), []).append(q)
        self.joined = []
        for (mat, smooth, show, slot), parts in groups.items():
            start = np.cumsum([0] + [len(q["p"]) for q in parts])
            self.joined.append(dict(mat=mat, smooth=smooth, show=show, slot=slot, f=np.concatenate([q["f"] + s for q, s in zip(parts, start)]),
                                    **{k: np.concatenate([q[k] for q in parts]) for k in ("p", "w", "paint", "tone")},
                                    uv=None if parts[0]["uv"] is None else np.concatenate([q["uv"] for q in parts])))
        self.parts = []
        return self

    def posed(self, bones, grids, hands=("closedR", "closedL"), covered=()):
        """Every mesh in a pose, with these hands and without the clothes in the covered slots: a list of (points, points at rest, faces, material, paint, tone, smooth)."""
        out = [(skin(q["p"], q["w"], bones), q["p"], q["f"], q["mat"], q["paint"], q["tone"], q["smooth"]) + (() if q["uv"] is None else (q["uv"],)) for q in self.joined
               if (q["show"] is None or q["show"] in hands) and q["slot"] not in covered]
        for c, g in zip(self.cloths, grids):
            if c["slot"] not in covered:
                out.append((self.drape(c, g), c["rest"], c["f"], c["mat"], c["paint"], c["tone"], True))
        return out


def grid_faces(rows, columns, wrap=False, wrap_rows=False):
    i, j = np.meshgrid(np.arange(rows if wrap_rows else rows - 1), np.arange(columns if wrap else columns - 1), indexing="ij")
    i2, j2 = (i + 1) % rows, (j + 1) % columns
    return np.stack([i * columns + j, i2 * columns + j, i2 * columns + j2, i * columns + j2], -1).reshape(-1, 4)


# ---------------------------------------------------------------- Blender

def material(name):
    """A colour that varies with noise and stays on the body when it moves."""
    import bpy
    key = "figure_" + name
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    if name in PICTURES:
        return picture(name, key)
    dark, mid, light, grain, bump, rough, metal = MATERIALS[name]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    shader = n["Principled BSDF"]
    shader.inputs["Roughness"].default_value, shader.inputs["Metallic"].default_value = rough, metal
    shader.inputs["Specular IOR Level"].default_value = .3
    rest, paint, tone = (n.new("ShaderNodeAttribute") for _ in range(3))
    rest.attribute_name, paint.attribute_name, tone.attribute_name = "rest", "paint", "tone"
    tex = n.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = grain, 5
    tex.inputs["Roughness"].default_value = .65
    link(rest.outputs["Vector"], tex.inputs["Vector"])
    big = n.new("ShaderNodeTexNoise")                    # dirt and wear in larger spots
    big.inputs["Scale"].default_value, big.inputs["Detail"].default_value = 11, 4
    link(rest.outputs["Vector"], big.inputs["Vector"])

    def colours(a, b, c):
        r = n.new("ShaderNodeValToRGB")
        e = r.color_ramp.elements
        e[0].position, e[0].color = .32, (*a, 1)
        e[1].position, e[1].color = .70, (*c, 1)
        e.new(.5).color = (*b, 1)
        link(tex.outputs[0], r.inputs[0])
        return r.outputs[0]
    base = colours(linear(dark), linear(mid), linear(light))
    grey = colours((.55,) * 3, (1.0,) * 3, (1.4,) * 3)   # painted places keep the grain
    painted = n.new("ShaderNodeVectorMath")
    painted.operation = "MULTIPLY"
    link(paint.outputs["Color"], painted.inputs[0])
    link(grey, painted.inputs[1])
    mixed = n.new("ShaderNodeMix")
    mixed.data_type = "RGBA"
    link(paint.outputs["Alpha"], mixed.inputs[0])
    link(base, mixed.inputs[6])
    link(painted.outputs[0], mixed.inputs[7])
    wear = n.new("ShaderNodeMapRange")
    wear.inputs[1].default_value, wear.inputs[2].default_value = .3, .7
    wear.inputs[3].default_value, wear.inputs[4].default_value = (.94, 1.05) if name in ("skin", "eye") else (.55, 1.2)
    link(big.outputs[0], wear.inputs[0])
    both = n.new("ShaderNodeMath")
    both.operation = "MULTIPLY"
    link(tone.outputs["Fac"], both.inputs[0])
    link(wear.outputs[0], both.inputs[1])
    shade = n.new("ShaderNodeVectorMath")
    shade.operation = "SCALE"
    link(mixed.outputs[2], shade.inputs[0])
    link(both.outputs[0], shade.inputs["Scale"])
    link(shade.outputs[0], shader.inputs["Base Color"])
    if bump:
        b = n.new("ShaderNodeBump")
        b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = bump, .004
        link(tex.outputs[0], b.inputs["Height"])
        link(b.outputs[0], shader.inputs["Normal"])
    return m


# Materials from photographs, all public domain: skin and eyes from MakeHuman lie on the body's own texture
# points (uv), leather, cloth and metal from ambientCG are pressed on from three sides.
ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "art_sources", "textures")
PICTURES = {}


def picture(name, key):
    import bpy
    q = PICTURES[name]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    shader = n["Principled BSDF"]
    shader.inputs["Roughness"].default_value, shader.inputs["Metallic"].default_value = q.get("rough", .6), q.get("metal", 0)
    shader.inputs["Specular IOR Level"].default_value = .35
    rest, paint, tone = (n.new("ShaderNodeAttribute") for _ in range(3))
    rest.attribute_name, paint.attribute_name, tone.attribute_name = "rest", "paint", "tone"
    place = None
    if "size" in q:
        place = n.new("ShaderNodeVectorMath")
        place.operation = "SCALE"
        link(rest.outputs["Vector"], place.inputs[0])
        place.inputs["Scale"].default_value = 1 / q["size"]

    def image(file, colour=True):
        t = n.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(ART, file), check_existing=True)
        if not colour:
            t.image.colorspace_settings.name = "Non-Color"
        if place:
            t.projection, t.projection_blend = "BOX", .25
            link(place.outputs[0], t.inputs["Vector"])
        return t.outputs["Color"]

    def node(kind, operation, a, b):
        t = n.new(kind)
        t.operation = operation
        for i, x in enumerate((a, b)):
            if isinstance(x, bpy.types.NodeSocket):
                link(x, t.inputs[i])
            else:
                t.inputs[i].default_value = x
        return t.outputs[0]
    base = node("ShaderNodeVectorMath", "MULTIPLY", image(q["colour"]), q.get("tint", (1, 1, 1)))
    mixed = n.new("ShaderNodeMix")
    mixed.data_type = "RGBA"
    link(paint.outputs["Alpha"], mixed.inputs[0])
    link(base, mixed.inputs[6])
    link(paint.outputs["Color"], mixed.inputs[7])
    big = n.new("ShaderNodeTexNoise")                    # dirt
    big.inputs["Scale"].default_value, big.inputs["Detail"].default_value = 13, 5
    link(rest.outputs["Vector"], big.inputs["Vector"])
    wear = n.new("ShaderNodeMapRange")
    wear.inputs[1].default_value, wear.inputs[2].default_value = .35, .65
    wear.inputs[3].default_value, wear.inputs[4].default_value = q.get("dirt", (.6, 1.15))
    link(big.outputs[0], wear.inputs[0])
    shade = n.new("ShaderNodeVectorMath")
    shade.operation = "SCALE"
    link(mixed.outputs[2], shade.inputs[0])
    link(node("ShaderNodeMath", "MULTIPLY", tone.outputs["Fac"], wear.outputs[0]), shade.inputs["Scale"])
    link(shade.outputs[0], shader.inputs["Base Color"])
    if "normal" in q:
        bent = n.new("ShaderNodeNormalMap")
        bent.inputs["Strength"].default_value = q.get("bend", 1.0)
        link(image(q["normal"], False), bent.inputs["Color"])
        link(bent.outputs[0], shader.inputs["Normal"])
    if "height" in q:
        b = n.new("ShaderNodeBump")
        b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = .8, .004
        link(image(q["height"], False), b.inputs["Height"])
        link(b.outputs[0], shader.inputs["Normal"])
    return m


def to_blender(meshes, name="figure"):
    """Adds the meshes from Builder.posed to the open scene and returns the objects."""
    import bpy
    made = []
    for p, rest, faces, mat, paint, tone, smooth, *uv in meshes:
        mesh = bpy.data.meshes.new(name)
        three = faces[:, 2] == faces[:, 3]
        counts = np.where(three, 3, 4)
        loops = faces.reshape(-1)[(np.arange(4) < counts[:, None]).reshape(-1)]
        mesh.vertices.add(len(p))
        mesh.vertices.foreach_set("co", p.astype(np.float32).ravel())
        mesh.loops.add(len(loops))
        mesh.loops.foreach_set("vertex_index", loops.astype(np.int32))
        mesh.polygons.add(len(counts))
        mesh.polygons.foreach_set("loop_start", (np.cumsum(counts) - counts).astype(np.int32))
        mesh.polygons.foreach_set("use_smooth", np.full(len(counts), smooth))
        for key, kind, field, data in (("rest", "FLOAT_VECTOR", "vector", rest), ("paint", "FLOAT_COLOR", "color", paint), ("tone", "FLOAT", "value", tone)):
            mesh.attributes.new(key, kind, "POINT").data.foreach_set(field, np.asarray(data, np.float32).ravel())
        mesh.update(calc_edges=True)
        if uv:
            mesh.uv_layers.new(name="skin").data.foreach_set("uv", uv[0].reshape(-1, 2)[(np.arange(4) < counts[:, None]).reshape(-1)].astype(np.float32).ravel())
        mesh.materials.append(material(mat))
        o = bpy.data.objects.new(name + "_" + mat, mesh)
        bpy.context.scene.collection.objects.link(o)
        if mat in PICTURES and PICTURES[mat].get("round"):   # one step of smoothing for faces seen close up
            o.modifiers.new("round", "SUBSURF").render_levels = 1
            old, o.data = o.data, bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get())
            o.modifiers.clear()
            bpy.data.meshes.remove(old)
        made.append(o)
    return made
