"""Models and renders the Cathedral Main Hall, after a picture Pelle sent: a ruin with broken pews, candles and moonlight.

The whole hall is one scene, lit by its own candles, braziers and windows, so that their light lies on everything around
them. The floor, the two walls and each thing in the hall become separate pictures of it, in assets/camp/sharp, two pixels
for each of the game's. The hall is 14 x 30 tiles, from (2, 2) to (16, 32) of the area, and all positions here are the area's.

Needs the same as make_camp_art.py.
python make_hall_art.py preview [left top right bottom]   one quick picture of the whole scene, in /tmp/hall.png
python make_hall_art.py render [names ...]                floor, wall_y, wall_x, rays and the things. Without names, all
python make_hall_art.py data                              writes the things into data/objects.json and data/areas.json
"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageFilter
import make_sharp_art as S
import make_camp_art as C
from make_camp_art import Model, V, turn3
from make_cellar_art import candle

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
SAMPLES = int(os.environ.get("SAMPLES", 16))
X0, X1, Y0, Y1 = 2.0, 16.0, 2.0, 32.0
DETAIL = S.DETAIL

#        dark, middle and light colour, as in make_sharp_art.py
NEW = {
    "hallstone": ("#14110f", "#4b443c", "#857b6d", "stone"),
    "halltrim": ("#1c1815", "#5c5449", "#9a8e7d", "stone"),
    "hallfloor": ("#0f0e0d", "#3b3733", "#6a645c", "stone"),
    "grout": ("#060505", "#14110f", "#2a2521", "earth"),
    "hallwood": ("#120a06", "#4a2d1a", "#85583a", "wood"),
    "splinter": ("#2a1a0f", "#6b4a2f", "#a37b55", "wood"),
    "hallbanner": ("#170303", "#5a0d0e", "#8a1d1a", "cloth"),
    "hallcarpet": ("#120304", "#4a0c0f", "#741a1b", "cloth"),
    "carpetdark": ("#0a0203", "#2a0608", "#430d0f", "cloth"),
    "thread": ("#2a1a0c", "#7a5a30", "#b08a50", "cloth"),
    "paper": ("#4a4234", "#9a8c72", "#c9bb9c", "cloth"),
    "ivy": ("#080b05", "#232a14", "#434b28", None),
    "bone": ("#2c261c", "#7d715b", "#b3a68a", None),
    "wax": ("#6a5a3c", "#b59a6a", "#e0c795", None),
}
GROUP = {"stone": S.STONE, "wood": S.WOOD, "cloth": S.CLOTH, "earth": S.EARTH}
for _n, (_a, _b, _c, _g) in NEW.items():
    C.MATERIALS[_n] = (_a, _b, _c, (9, 9), 0.4, {"stone": 0.82, "hallfloor": 0.5}.get(_g, 0.85), 0, 0)
    if _g:
        for _k in GROUP:
            if _k == _g:
                setattr(S, {"stone": "STONE", "wood": "WOOD", "cloth": "CLOTH", "earth": "EARTH"}[_k], getattr(S, {"stone": "STONE", "wood": "WOOD", "cloth": "CLOTH", "earth": "EARTH"}[_k]) + (_n,))
C.MATERIALS["hallfloor"] = NEW["hallfloor"][:3] + ((9, 9), 0.4, 0.46, 0, 0)
C.MATERIALS["blood"] = ("#0c0102", "#380506", "#5c0a0a", (8, 8), 0.1, 0.62, 0, 0)
C.MATERIALS["pool"] = ("#05080c", "#131c27", "#6f8ba3", (4, 4), 0.1, 0.22, 0, 0)
C.MATERIALS["pane_blue"] = ("#122640", "#3a6088", "#84aac8", (7, 7), 0.0, 0.3, 0, 1.5)
C.MATERIALS["pane_pale"] = ("#3c5a78", "#86acc8", "#d4e6f0", (7, 7), 0.0, 0.3, 0, 1.5)
C.MATERIALS["pane_red"] = ("#3e0e0a", "#8a2c1a", "#bc5230", (7, 7), 0.0, 0.3, 0, 1.3)
C.MATERIALS["pane_gold"] = ("#4e2c0c", "#a06a2a", "#d0a45c", (7, 7), 0.0, 0.3, 0, 1.3)
C.MATERIALS["night_sky"] = ("#04070c", "#0a121c", "#16243a", (2, 2), 0.0, 1.0, 0, 0.9)

LAMPS = []                            # (x, y, z, strength, kind)


# ---------------------------------------------------------------- shapes

def put(m, other, at, turn=(0, 0, 0), drop=False, low=0.0):
    """Adds another model turned by (z, y, x) degrees. With drop, it lies with its lowest point on the floor."""
    rot = turn3(*np.radians(V(turn, float)))
    p = np.concatenate([q[0] for q in other.parts]) @ rot.T
    at = V(at, float)
    if drop:
        at = at - [0, 0, p[:, 2].min() + low]
    for q, f, uv, tone, mat, smooth in other.parts:
        m.parts.append((q @ rot.T + at, f, uv, tone, mat, smooth))
    return m


def prism(m, outline, v0, v1, mat, tone=None, axis=1, jitter=0.004):
    """An outline of (u, z) points pulled from v0 to v1 along y (or x with axis 0)."""
    n = len(outline)
    o = V(outline, float) + m.r.normal(0, jitter, (n, 2))
    def side(v):
        q = np.zeros((n, 3))
        q[:, 1 - axis], q[:, axis], q[:, 2] = o[:, 0], v, o[:, 1]
        return q
    a, b = side(v0), side(v1)
    tone = m.r.uniform(0.65, 1.05) if tone is None else tone
    mid = V([a.mean(0), b.mean(0)])
    p = np.concatenate([a, b, mid])
    f = []
    for i in range(n):
        j = (i + 1) % n
        f += [[i, j, n + j, n + i], [j, i, 2 * n, 2 * n], [n + i, n + j, 2 * n + 1, 2 * n + 1]]
    # every face has its own points, so that its edges stay hard
    f = V(f)
    q = p[f].reshape(-1, 3)
    uv = np.stack([q[:, axis] + q[:, 2] * 0.3, q[:, 1 - axis]], 1)
    m.add(q, np.arange(len(q)).reshape(-1, 4), mat, uv + m.r.uniform(0, 9), tone, False)


def arch_line(c, half, spring, rise, n=10):
    """A pointed arch over c, from the left foot to the right one."""
    t = np.linspace(0, 1, n)
    left = [(c - half * math.cos(a * math.pi / 2) ** 0.9, spring + rise * math.sin(a * math.pi / 2) ** 0.85) for a in t]
    return left + [(2 * c - x, z) for x, z in left[-2::-1]]


def in_arch(c, half, foot, spring, rise):
    line = V(arch_line(c, half, spring, rise, 16))[:16]
    def inside(u, z):
        d = abs(u - c)
        if z < foot or z > spring + rise:
            return False
        if z < spring:
            return d < half
        return d < c - np.interp(z, line[:, 1], line[:, 0])
    return inside


def voussoirs(m, c, half, spring, rise, wide, v0, v1, mat="halltrim", stones=7, tone=1.0):
    """The ring of wedge stones over an opening."""
    a, b = V(arch_line(c, half, spring, rise, stones + 1)), V(arch_line(c, half + wide, spring, rise + wide * 1.35, stones + 1))
    for i in range(len(a) - 1):
        mid = (a[i] + a[i + 1] + b[i] + b[i + 1]) / 4
        quad = V([a[i], a[i + 1], b[i + 1], b[i]])
        prism(m, mid + (quad - mid) * 0.95, v0, v1 + m.r.uniform(-0.012, 0.015), mat, tone * m.r.uniform(0.7, 1.1))


def jambs(m, c, half, foot, spring, wide, v0, v1, mat="halltrim", tone=1.0):
    for s in (-1, 1):
        z, k = foot, 0
        while z < spring - 0.02:
            h = min(m.r.uniform(0.2, 0.28), spring - z)
            w = wide + (0.07 if k % 2 else 0)
            m.box((c + s * (half + w / 2), (v0 + v1) / 2, z + h / 2), (w, v1 - v0, h - 0.014), mat, jitter=0.006, tone=tone * m.r.uniform(0.65, 1.05), bevel=0.02)
            z, k = z + h, k + 1


# ---------------------------------------------------------------- walls. They run along x from 0 and face +y; the face is y = 0.

def masonry(m, length, top, hole, depth=0.5, start=-0.5):
    """Courses of rough blocks with worn corners. top(u) is how high the wall still stands."""
    r = m.r
    z = 0.0
    while z < 6:
        h = r.uniform(0.21, 0.32)
        u = start
        while u < length - 0.02:
            w = min(r.uniform(0.3, 0.68), length - u)
            if length - u - w < 0.16:
                w = length - u
            c = u + w / 2
            if z + h * 0.6 < top(c) + r.uniform(-0.1, 0.1) and not hole(c, z + h / 2):
                out = r.uniform(-0.018, 0.022)
                m.box((c, -depth / 2 + out, z + h / 2), (w - 0.016, depth, h - 0.016), "hallstone", (0, r.uniform(-0.7, 0.7), 0), jitter=0.009,
                      tone=r.uniform(0.5, 1.02) * (0.85 + 0.15 * min(1, z / 1.2)), bevel=0.024)
            u += w
        z += h


def panes(m, c, half, foot, spring, rise, v, broken=0.16, big=False):
    """Leaded glass in irregular pieces, some of them gone."""
    r = m.r
    inside = in_arch(c, half, foot, spring, rise)
    top = spring + rise
    step = 0.15 if not big else 0.17
    nu, nz = int(round(2 * half / step)), int(round((top - foot) / (step * 1.25)))
    gu, gz = np.meshgrid(np.linspace(c - half, c + half, nu + 1), np.linspace(foot, top, nz + 1), indexing="ij")
    gu, gz = gu + r.normal(0, step * 0.26, gu.shape), gz + r.normal(0, step * 0.26, gz.shape)
    hurt = [(r.uniform(c - half, c + half), r.uniform(foot, top), r.uniform(0.1, 0.3) * (1.5 if big else 1)) for _ in range(5 if big else 2)]
    sky = [(c - half - 0.03, foot - 0.03)] + arch_line(c, half + 0.03, spring, rise + 0.03) + [(c + half + 0.03, foot - 0.03)]
    m.add([(u, v - 0.10, z) for u, z in sky] + [(c, v - 0.10, spring)], [[i, (i + 1) % len(sky), len(sky)] for i in range(len(sky))], "night_sky", None, 1.0, False)
    for i in range(nu):
        for j in range(nz):
            q = V([(gu[a, b], gz[a, b]) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))])
            mid = q.mean(0)
            if not inside(*mid):
                continue
            gone = r.random() < broken * 0.5 or any(math.hypot(mid[0] - a, mid[1] - b) < d for a, b, d in hurt)
            for a, b in zip(q, np.roll(q, -1, 0)):       # the lead
                if r.random() < (0.55 if gone else 1):
                    m.log((a[0], v + 0.006, a[1]), (b[0], v + 0.006, b[1]), 0.0085, mat="iron", sides=4, wobble=0, ends=None, tone=0.5)
            if gone:
                continue
            edge = abs(mid[0] - c) > half * 0.62 or mid[1] > spring + rise * 0.5
            odds = (0.50, 0.14, 0.24, 0.12) if not edge else (0.34, 0.08, 0.36, 0.22)
            mat = ("pane_blue", "pane_pale", "pane_red", "pane_gold")[r.choice(4, p=odds)]
            tri = r.random() < 0.3
            k = mid + (q - mid) * 0.94
            for piece in ([k] if not tri else [k[[0, 1, 2, 2]], k[[0, 2, 3, 3]]]):
                m.add([(a, v, b) for a, b in piece], [[0, 1, 2, 3]], mat, None, r.uniform(0.45, 1.15), False)


WIN = dict(half=0.60, foot=0.85, spring=2.30, rise=0.95)


def window(m, c, half=WIN["half"], foot=WIN["foot"], spring=WIN["spring"], rise=WIN["rise"], big=False, broken=0.2):
    top = spring + rise
    panes(m, c, half, foot, spring, rise, -0.24, broken, big)
    for s in ((0,) if not big else (-0.5, 0.5)):
        u = c + s * half * 0.66 * 2 / 2
        m.log((u, -0.19, foot), (u, -0.19, top - (0.12 if not big else rise * 0.42)), 0.032 if not big else 0.05, mat="halltrim", sides=6, wobble=0.03, ends=None, tone=0.8)
    lines = [arch_line(c - half * 0.5, half * 0.5, spring - 0.1, rise * 0.55, 6), arch_line(c + half * 0.5, half * 0.5, spring - 0.1, rise * 0.55, 6)] if not big else \
        [arch_line(c + s * half * 0.66, half * 0.33, spring - 0.15, rise * 0.34, 6) for s in (-1, 0, 1)]
    for line in lines:
        for a, b in zip(line, line[1:]):
            m.log((a[0], -0.19, a[1]), (b[0], -0.19, b[1]), 0.026 if not big else 0.045, mat="halltrim", sides=6, wobble=0.03, ends=None, tone=0.85)
    jambs(m, c, half, foot, spring, 0.15, -0.30, 0.05)
    voussoirs(m, c, half, spring, rise, 0.17 if not big else 0.24, -0.30, 0.07, stones=5 if not big else 9)
    k = 3 if not big else 7
    for i in range(k):                                   # the sill
        w = (2 * half + 0.44) / k
        m.box((c - half - 0.22 + w * (i + 0.5), -0.06, foot - 0.07), (w - 0.014, 0.44, 0.15), "halltrim", (m.r.uniform(-1, 1), 0, 0), jitter=0.008, tone=m.r.uniform(0.75, 1.1), bevel=0.025)


def blind_arch(m, c, half=0.62, spring=2.1, rise=0.85, deep=0.24, foot=0.0):
    """A pointed recess with its own, darker wall at the back."""
    back = Model(int(m.r.integers(1, 9999)))
    masonry(back, 2 * half + 1.1, lambda u: spring + rise + 0.2, lambda u, z: False, 0.1)
    for q, f, uv, tone, mat, smooth in back.parts:
        m.parts.append((q + [c - half - 0.3, -deep, 0], f, uv, tone * 0.72, mat, smooth))
    jambs(m, c, half, foot, spring, 0.17, -deep - 0.05, 0.05)
    voussoirs(m, c, half, spring, rise, 0.19, -deep - 0.05, 0.07)


def banner(m, c, top=3.25, drop=2.6, wide=0.98):
    """Torn red cloth with a pale cross, hanging from an iron rod."""
    r = m.r
    rag = np.cumsum(r.normal(0, 0.05, 61))
    rag = rag - np.linspace(rag[0], rag[-1], 61)
    teeth = np.repeat(r.uniform(0, 0.22, 16), 4)[:61] * np.tile([1, 0.6, 0.15, 0.7], 16)[:61]
    s1, s2 = r.uniform(0, 6, 2)
    def cloth(u, v, lift=0.0):
        end = drop - 0.10 - np.abs(np.interp(u, np.linspace(0, 1, 61), rag)) * 0.8 - np.interp(u, np.linspace(0, 1, 61), teeth) + 0.16 * (1 - np.abs(2 * u - 1))
        z = top - v * end - 0.035 * np.sin(u * math.pi) * (1 - v)
        fold = (0.030 * np.sin(u * 15 + s1 + v * 1.5) + 0.016 * np.sin(u * 27 + s2 - v * 3)) * (0.35 + 0.65 * v)
        narrow = 1 - 0.07 * np.sin(v * 2.4)
        return np.stack([c + (u - 0.5) * wide * narrow, 0.15 + fold + lift, z], -1)
    m.sheet(cloth, 70, 60, "hallbanner", lambda u, v: C.dirty(int(s1 * 100), 0.5)(u, v) * (1.0 - 0.45 * v ** 3) * (0.85 + 0.25 * np.sin(u * 15 + s1 + v * 1.5 + 1.2)), (wide, drop))
    def patch(u0, u1, v0, v1):
        m.sheet(lambda u, v: cloth(u0 + (u1(v) if callable(u1) else u1 - u0) * u if not callable(u1) else 0.5 + (u - 0.5) * u1(v), v0 + (v1 - v0) * v, 0.007), 10, 24, "thread", lambda u, v: 0.85 + 0.2 * np.sin(u * 9 + v * 14), (0.2, 1))
    flare = lambda v: 0.10 + 0.12 * np.abs(2 * v - 1) ** 5
    patch(0, flare, 0.17, 0.74)                           # the upright, wider at its ends
    m.sheet(lambda u, v: cloth(0.17 + 0.66 * u, 0.335 + (v - 0.5) * (0.040 + 0.045 * np.abs(2 * u - 1) ** 5), 0.008), 26, 6, "thread", 0.95, (0.6, 0.1))
    for u0 in (0.035, 0.945):                             # a narrow border
        m.sheet(lambda u, v: cloth(u0 + 0.022 * u, 0.03 + 0.85 * v, 0.006), 3, 50, "thread", 0.6, (0.05, 1))
    m.log((c - wide / 2 - 0.1, 0.15, top + 0.02), (c + wide / 2 + 0.1, 0.15, top + 0.02), 0.022, mat="iron", sides=6, wobble=0.02)
    for s in (-1, 1):
        m.log((c + s * (wide / 2 + 0.02), 0.15, top + 0.02), (c + s * (wide / 2 + 0.02), -0.05, top + 0.12), 0.014, mat="iron", sides=5, wobble=0)
        m.stone((c + s * (wide / 2 + 0.12), 0.15, top + 0.02), 0.036, "iron", rough=0.02)


def pier(m, u, high, wide=0.46, out=0.26):
    """A stone pier against the wall, between two bays."""
    z, k = 0.0, 0
    while z < high:
        h = m.r.uniform(0.24, 0.34)
        foot = 0.10 if z < 0.42 else 0
        m.box((u, out / 2 + foot / 2, z + h / 2), (wide + foot * 1.5, out + foot, h - 0.014), "halltrim" if foot else "hallstone", (0, m.r.uniform(-0.6, 0.6), m.r.uniform(-1, 1)), jitter=0.009,
              tone=m.r.uniform(0.62, 1.05), bevel=0.028)
        z, k = z + h, k + 1
    m.box((u, out / 2 + 0.02, z + 0.06), (wide + 0.16, out + 0.16, 0.13), "halltrim", (0, m.r.uniform(-2, 2), 0), jitter=0.012, tone=1.0, bevel=0.03)


def ivy(m, u, top, long, spread=0.5, n=9):
    """Dead and living ivy hanging over the top of a wall."""
    r = m.r
    spots = []
    for _ in range(n):
        p = V([u + r.normal(0, spread), r.uniform(-0.35, 0.0), top + 0.06])
        for z in np.arange(0, long * r.uniform(0.35, 1.1), 0.045):
            q = p + [r.normal(0, 0.035), 0, 0]
            q[1] = min(q[1] + 0.05, 0.07) if z > 0.02 else q[1]
            q[2] = top + 0.06 - max(0, z - 0.15)
            m.log(p, q, 0.008, mat="bark", sides=4, wobble=0, ends=None, tone=0.5)
            spots += [q + r.normal(0, 0.05, 3) + [0, 0.035, 0] for _ in range(5)]
            p = q
    m.leaves(spots, 0.046, "ivy", 0.3)


def heap(m, at, n, wide, size=(0.05, 0.17), mat="hallstone", z=0.0):
    """Fallen stones, the larger ones in the middle and some on top of the others."""
    r = m.r
    for _ in range(n):
        d = np.clip(r.normal(0, 0.42, 2), -1, 1)
        far = min(1, math.hypot(*d))
        s = r.uniform(*size) * (1.15 - 0.6 * far)
        up = (1 - far) ** 2 * r.uniform(0, 1) * min(0.45, n * 0.012)
        if r.random() < 0.55:
            m.box((at[0] + d[0] * wide, at[1] + d[1] * wide, z + s * 0.5 + up), (s * 2.1, s * 1.5, s * 1.2), mat, r.uniform(-1, 1, 3) * [22, 22, 180], jitter=s * 0.1, tone=r.uniform(0.55, 1.05), bevel=s * 0.25)
        else:
            m.stone((at[0] + d[0] * wide, at[1] + d[1] * wide, z + s * 0.4 + up), (s, s * 0.85, s * 0.7), mat, tone=r.uniform(0.55, 1.05))


def ragged(seed, base, amount, scale=1.6):
    r = np.random.default_rng(seed)
    at = np.arange(-2, 40, scale * 0.3)
    low = np.repeat(r.uniform(-1, 1, len(at) // 3 + 1), 3)[:len(at)] * 0.6 + r.uniform(-1, 1, len(at)) * 0.4
    return lambda u: base + amount * float(np.interp(u, at, low))


def long_wall():
    """The wall at x = 2, seen from the hall. Here u runs along the area's y, from its corner at y = 2."""
    m = Model(811)
    L = Y1 - Y0
    top = ragged(5, 3.72, 0.30)
    bays = ["plain", "window", "banner", "window", "door", "banner", "window", "statue", "arch", "window", "banner", "window", "arch", "window", "niche"]
    holes = []
    for i, kind in enumerate(bays):
        c = i * 2 + 1.0
        if kind == "window":
            window(m, c)
            holes.append(in_arch(c, WIN["half"] + 0.02, WIN["foot"], WIN["spring"], WIN["rise"] + 0.02))
        elif kind in ("arch", "niche", "statue"):
            blind_arch(m, c)
            holes.append(in_arch(c, 0.64, 0.0, 2.1, 0.87))
        elif kind == "door":                              # walled shut long ago
            blind_arch(m, c, 0.74, 2.0, 1.0, 0.30)
            holes.append(in_arch(c, 0.76, 0.0, 2.0, 1.02))
        elif kind == "banner":
            banner(m, c)
        elif kind == "plain":
            pass
    masonry(m, L, top, lambda u, z: any(h(u, z) for h in holes))
    for i in range(1, 15):
        broken = m.r.random() < 0.25
        pier(m, i * 2.0, m.r.uniform(1.6, 2.6) if broken else top(i * 2) - m.r.uniform(0.25, 0.5))
    pier(m, L - 0.16, 3.1, 0.62, 0.34)                    # the thick end
    for i in range(44):                                   # loose stones on top
        u = m.r.uniform(0, L)
        s = m.r.uniform(0.05, 0.11)
        m.stone((u, m.r.uniform(-0.42, -0.06), top(u) + 0.02), (s * 1.3, s, s * 0.8), "hallstone")
    for u, long in ((4.2, 1.5), (9.0, 0.9), (13.4, 1.7), (16.9, 1.1), (21.6, 0.8), (23.4, 1.8), (28.0, 0.9)):
        ivy(m, u, top(u), long, 0.42, 10)
    for u in m.r.uniform(0.4, L - 0.4, 26):
        heap(m, (u, 0.30), 7, 0.3, (0.03, 0.09))
    return m


BIG = dict(c=7.0, half=1.5, foot=1.35, spring=3.0, rise=1.75)


def altar_wall():
    """The wall at y = 2. u runs along the area's x, from the corner at x = 2. Its right end has fallen down."""
    m = Model(823)
    L = X1 - X0
    rough = ragged(9, 0, 0.26)
    def top(u):
        gable = 5.35 - abs(u - 7.0) * 0.95
        side = 3.8 if u < 11.6 else 3.8 - (u - 11.6) * 0.95
        notch = 1.5 * max(0, 1 - abs(u - 4.55) / 0.55)
        return max(side if abs(u - 7) > 2.35 else gable, 1.2) - notch + rough(u)
    window(m, BIG["c"], BIG["half"], BIG["foot"], BIG["spring"], BIG["rise"], big=True, broken=0.3)
    window(m, 2.9)
    window(m, 11.1)
    banner(m, 1.35)
    banner(m, 12.75, 2.75, 2.0)
    holes = [in_arch(BIG["c"], BIG["half"] + 0.02, BIG["foot"], BIG["spring"], BIG["rise"] + 0.02), *(in_arch(u, WIN["half"] + 0.02, WIN["foot"], WIN["spring"], WIN["rise"] + 0.02) for u in (2.9, 11.1))]
    masonry(m, L, top, lambda u, z: any(h(u, z) for h in holes), start=0.0)
    for u, high, w in ((0.26, 3.5, 0.5), (4.0, 3.2, 0.5), (4.98, 3.9, 0.55), (9.02, 3.9, 0.55), (10.1, 3.1, 0.46), (12.1, 2.9, 0.46), (13.75, 1.7, 0.5)):
        pier(m, u, high, w, 0.3)
    for i in range(20):
        u = m.r.uniform(0, L)
        s = m.r.uniform(0.05, 0.11)
        m.stone((u, m.r.uniform(-0.42, -0.06), top(u) + 0.02), (s * 1.3, s, s * 0.8), "hallstone")
    for u, long in ((1.9, 1.3), (5.3, 0.8), (9.6, 1.5), (12.4, 0.9)):
        ivy(m, u, top(u), long, 0.35, 9)
    for u in m.r.uniform(0.4, L - 0.4, 14):
        heap(m, (u, 0.32), 7, 0.3, (0.03, 0.09))
    return m


# ---------------------------------------------------------------- the floor

CARPET = (9.0, 1.12, 6.3, 31.4)                           # middle, half its width, from, to


def splash(m, x, y, size, z, mat="blood", drops=18, stretch=1.0, turn=0.0):
    r = m.r
    a = np.linspace(0, 2 * np.pi, 40)[:-1]
    wob = 1 + 0.28 * np.sin(a * 2 + r.uniform(0, 6)) + 0.18 * np.sin(a * 5 + r.uniform(0, 6)) + r.normal(0, 0.05, len(a))
    c, s = math.cos(turn), math.sin(turn)
    def spot(px, py):
        return (x + c * px * stretch - s * py, y + s * px * stretch + c * py, z)
    p = [spot(math.cos(t) * q * size, math.sin(t) * q * size) for t, q in zip(a, wob)] + [(x, y, z)]
    m.add(p, [[i, (i + 1) % len(a), len(a)] for i in range(len(a))], mat, None, 1.0, False)
    for _ in range(drops):
        t, q = r.uniform(0, 6.3), size * r.uniform(1.1, 2.6)
        w = r.uniform(0.012, 0.045)
        m.add([spot(math.cos(t) * q + w * dx * 1.6, math.sin(t) * q + w * dy) for dx, dy in ((-1, 0), (-0.5, -0.8), (0.6, -0.7), (1, 0.1), (0.3, 0.9), (-0.6, 0.7))],
              [[0, 1, 2, 3], [0, 3, 4, 5]], mat, None, 1.0, False)


def floor():
    m = Model(831)
    r = m.r
    W, L = X1 - X0, Y1 - Y0
    bump = C.noise2(256, 9, 5)
    at = lambda x, y: bump[int(x * 8) % 256, int(y * 8) % 256]
    m.add([(X0 - 0.45, Y0 - 0.45, -0.05), (X1, Y0 - 0.45, -0.05), (X1, Y1, -0.05), (X0 - 0.45, Y1, -0.05)], [[0, 1, 2, 3]], "grout", None, 1.0, False)
    y = Y0 - 0.4                                         # on into the niches of the walls
    while y < Y1 - 0.01:                                 # flagstones in uneven rows
        h = min(r.uniform(0.42, 0.66), Y1 - y)
        if Y1 - y - h < 0.25:
            h = Y1 - y
        x = X0 - r.uniform(0.42, 0.6)
        while x < X1 - 0.01:
            w = min(r.uniform(0.42, 0.95), X1 - x)
            if X1 - x - w < 0.25:
                w = X1 - x
            cx, cy = x + w / 2, y + h / 2
            parts = [(cx, cy, w, h)]
            if r.random() < 0.13:                        # cracked in two
                k = r.uniform(0.35, 0.65)
                parts = [(x + w * k / 2, cy, w * k, h), (x + w * (1 + k) / 2, cy, w * (1 - k), h)]
            for px, py, pw, ph in parts:
                if r.random() < 0.022 and X0 + 1 < px < X1 - 0.6:
                    heap(m, (px, py), 6, 0.2, (0.03, 0.08), "hallfloor", -0.05)
                    continue
                sunk = -0.012 * r.random() - 0.010 * max(0, at(px, py))
                m.box((px, py, -0.045 + sunk), (pw - 0.020, ph - 0.020, 0.09), "hallfloor", (r.normal(0, 0.55), r.normal(0, 0.55), 0), jitter=0.006,
                      tone=r.uniform(0.62, 1.08) * (1 + 0.10 * at(px, py)), bevel=0.016)
            x += w
        y += h
    # its two open edges, where the ground has fallen away
    for side in (0, 1):
        for row in range(3):
            u = 0.0
            far = L if side == 0 else W
            while u < far - 0.01:
                w = min(r.uniform(0.4, 0.8), far - u)
                if far - u - w < 0.2:
                    w = far - u
                out = r.uniform(-0.03, 0.05) + 0.03 * (row == 0)
                if row < 2 or r.random() < 0.6:
                    c, s = (X1 - 0.16 + out, Y0 + u + w / 2, -0.14 - row * 0.21), (0.34, w - 0.016, 0.2)
                    if side:
                        c, s = (X0 + u + w / 2, Y1 - 0.16 + out, c[2]), (w - 0.016, 0.34, 0.2)
                    if not (side and 7.4 < c[0] < 10.6):
                        m.box(c, s, "hallstone", (r.uniform(-1, 1), r.uniform(-1, 1), 0), jitter=0.012, tone=r.uniform(0.5, 0.95) * (1 - 0.18 * row), bevel=0.03)
                u += w
    # the steps down to the Grave Fields
    for i in range(5):
        u = 7.4
        while u < 10.59:
            w = min(r.uniform(0.5, 0.9), 10.6 - u)
            if 10.6 - u - w < 0.3:
                w = 10.6 - u
            m.box((u + w / 2, Y1 + 0.17 + i * 0.34, -0.20 - i * 0.16), (w - 0.014, 0.36, 0.2), "hallfloor", (r.normal(0, 0.6), r.normal(0, 0.6), 0), jitter=0.010, tone=r.uniform(0.75, 1.1) * (1 - 0.11 * i), bevel=0.025)
            u += w
    for x in (7.2, 10.8):
        for i in range(3):
            m.box((x, Y1 + 0.30 + i * 0.56, -0.16 - i * 0.24), (0.36, 0.55, 0.42), "hallstone", (0, 0, r.uniform(-2, 2)), jitter=0.014, tone=r.uniform(0.7, 1.0), bevel=0.035)
    carpet(m)
    for x, y, size, stretch, turn, n in ((13.0, 10.2, 0.55, 1.5, 0.3, 36), (5.3, 26.1, 0.40, 1.5, 0.9, 20), (12.3, 27.6, 0.42, 1.4, 2.0, 22),
                                         (10.6, 7.6, 0.30, 1.6, 0.2, 20), (5.6, 12.2, 0.25, 1.3, 1.0, 12), (12.7, 18.4, 0.25, 2.0, 0.6, 14)):
        splash(m, x, y, size, 0.012, "blood", n, stretch, turn)
    splash(m, 14.2, 12.6, 0.62, 0.010, "pool", 8, 1.5, 0.5)     # rain that came in
    splash(m, 14.7, 19.6, 0.36, 0.010, "pool", 5, 1.4, 1.9)
    # what lies about: chips of stone, splinters, straw and leaves, most of it along the walls and the pews
    def spots(n, pull=0.5):
        p = np.stack([r.uniform(X0 + 0.15, X1 - 0.1, n), r.uniform(Y0 + 0.15, Y1 - 0.1, n)], 1)
        near = r.random(n) < pull
        p[near, 0] = X0 + 0.2 + np.abs(r.normal(0, 1.0, near.sum()))
        clear = (np.abs(p[:, 0] - 9) < 1.0) & (r.random(n) < 0.75)
        return p[~clear]
    for x, y in spots(1500, 0.3):
        s = 0.012 + 0.07 * r.random() ** 4
        m.stone((x, y, s * 0.3), (s, s * 0.8, s * 0.6), "hallstone" if r.random() < 0.7 else "hallfloor", tone=r.uniform(0.5, 1.1))
    for x, y in spots(420, 0.25):
        a, l = r.uniform(0, 6.3), r.uniform(0.06, 0.30)
        m.log((x, y, 0.015), (x + math.cos(a) * l, y + math.sin(a) * l, r.uniform(0.01, 0.05)), r.uniform(0.006, 0.018), 0.004, r.choice(["splinter", "hallwood"]), sides=4, ends=None)
    p = spots(2600, 0.35)
    m.blades(np.concatenate([p, np.full((len(p), 1), 0.008)], 1), 0.030, 0.010, "straw", 3.4, r.uniform(0.35, 0.9, len(p)))
    p = spots(900, 0.45)
    m.leaves(np.concatenate([p, np.full((len(p), 1), 0.02)], 1), 0.040, "splinter", 1.6)
    for x, y in ((3.3, 15.4), (5.2, 19.4), (14.9, 25.2), (12.6, 15.0), (3.4, 23.2), (14.8, 6.4), (11.4, 30.6), (6.2, 9.7), (4.0, 30.4), (14.6, 30.7)):
        heap(m, (x, y), 16, 0.5, (0.03, 0.10))
    for _ in range(26):                                   # pages out of the hymn books
        x, y = (r.uniform(3, 15.4), r.uniform(6.5, 31))
        page(m, x, y, 0.05 if abs(x - 9) < 1.1 else 0.022)
    for x, y in ((5.9, 24.3), (11.2, 12.3), (12.9, 23.1), (6.7, 14.2), (10.9, 29.0)):
        for _ in range(4):
            page(m, x + r.normal(0, 0.28), y + r.normal(0, 0.28), 0.03)
    strewn(m)
    for _ in range(34):                                   # old bones
        x, y = r.uniform(2.6, 15.6), r.uniform(6.5, 31.4)
        a, l = r.uniform(0, 6.3), r.uniform(0.07, 0.2)
        if abs(x - 9) > 1.2:
            m.log((x, y, 0.025), (x + math.cos(a) * l, y + math.sin(a) * l, 0.025), 0.013, 0.011, "bone", sides=6, ends=None, tone=r.uniform(0.6, 1.0))
    return m


def page(m, x, y, z):
    a, w, h, k = m.r.uniform(0, 6.3), 0.11, 0.15, m.r.uniform(0.01, 0.05)
    c, s = math.cos(a), math.sin(a)
    def fn(u, v):
        px, py = (u - 0.5) * w * 2, (v - 0.5) * h * 2
        return np.stack([x + c * px - s * py, y + s * px + c * py, z + k * (2 * u - 1) ** 2 * (1 + v)], -1)
    lines = lambda u, v: 1.0 - 0.38 * ((np.sin(v * 50) > 0.1) & (u > 0.14) & (u < 0.86) & (v > 0.1) & (v < 0.9))
    m.sheet(fn, 12, 34, "paper", lambda u, v: lines(u, v) * 0.9, (0.2, 0.3))


def carpet(m):
    """The long runner: dark red, with two woven borders, a ring in the middle, worn through and torn at its ends."""
    r = m.r
    mid, half, y0, y1 = CARPET
    wrinkle = C.noise2(256, 7, 21)
    edge = C.noise2(256, 30, 22)
    def surface(x, y, lift):
        """x is across, from -1 to 1."""
        i, j = ((x + 1) * 24).astype(int) % 256, (y * 9).astype(int) % 256
        rag = edge[3, (y * 14).astype(int) % 256] * 0.022 * np.sign(x) * (np.abs(x) > 0.9)
        return np.stack([mid + x * half + rag, y, 0.022 + 0.010 * np.clip(wrinkle[i, j], -1, 2) + lift], -1)
    dirt = C.noise2(512, 14, 23)
    def wear(x, y):
        i, j = ((x + 1) * 20).astype(int) % 512, (y * 16).astype(int) % 512
        old = np.clip(0.92 + 0.22 * dirt[i, j] - 0.20 * np.exp(-(x / 0.3) ** 2), 0.32, 1.3)
        for bx, by, wide, long in ((0.25, 21.5, 0.45, 1.1), (-0.3, 12.4, 0.40, 0.8), (0.1, 27.6, 0.35, 0.9), (0.5, 8.3, 0.4, 0.5)):      # dried blood
            far = np.hypot((x - bx) / wide, (y - by) / long) + 0.22 * dirt[j, i]
            old = old * (1 - 0.72 * np.clip((1.05 - far) / 0.22, 0, 1))
        return old
    ends = r.uniform(0, 0.32, 200)
    def strip(a, b, lift, mat, tone=1.0, c0=y0, c1=y1, n=8, long=1100, scale=(1.0, 25)):
        def fn(u, v):
            x = a + (b - a) * u
            y = c0 + (c1 - c0) * v
            tear = np.interp(u, np.linspace(0, 1, 40), ends[:40])
            if c0 == y0:
                y = y + tear * (1 - v) ** 30
            if c1 == y1:
                y = y - np.interp(u, np.linspace(0, 1, 40), ends[40:80]) * v ** 30
            return surface(x, y, lift)
        m.sheet(fn, n, long, mat, lambda u, v: wear(a + (b - a) * u, c0 + (c1 - c0) * v) * tone, scale)
    strip(-1, 1, 0, "hallcarpet", 1.0, n=60, scale=(2.2, 25))
    for s in (-1, 1):
        for a, b, mat, tone in ((0.955, 0.985, "thread", 0.55), (0.74, 0.93, "carpetdark", 1.1), (0.70, 0.725, "thread", 0.72), (0.935, 0.95, "thread", 0.7)):
            strip(min(s * a, s * b), max(s * a, s * b), 0.004, mat, tone, n=3, long=700, scale=(0.2, 25))
        y = y0 + 0.5                                      # a row of small lozenges in the border
        while y < y1 - 0.5:
            if r.random() < 0.85:
                x = s * 0.835
                for dx, dy, q in ((0.062, 0.10, 0.7), (0.03, 0.05, 0.25)):
                    p = surface(V([x - dx, x, x + dx, x]), V([y, y - dy, y, y + dy]), 0.008 if q > 0.5 else 0.010)
                    m.add(p, [[0, 1, 2, 3]], "thread" if q > 0.5 else "carpetdark", None, 0.7 * float(wear(V(x), V(y))), False)
            y += 0.30
    cy = 17.0                                             # the ring woven into the middle
    def disc(r0, r1, lift, mat, tone):
        def fn(u, v):
            a, q = u * 2 * np.pi, r0 + (r1 - r0) * v
            return surface(np.cos(a) * q / half, cy + np.sin(a) * q, lift)
        m.sheet(fn, 90, 4, mat, lambda u, v: tone * wear(np.cos(u * 6.283) * r1 / half, cy + np.sin(u * 6.283) * r1), (4, 0.2))
    disc(0.0, 1.06, 0.006, "carpetdark", 1.0)
    for a, b in ((1.03, 1.06), (0.80, 0.83), (0.34, 0.37)):
        disc(a, b, 0.010, "thread", 0.8)
    for i in range(16):
        a = i / 16 * 2 * np.pi
        for q0, q1, w in ((0.86, 1.0, 0.045), (0.40, 0.77, 0.05 if i % 2 == 0 else 0.02)):
            pts = [(q0, 0), ((q0 + q1) / 2, w), (q1, 0), ((q0 + q1) / 2, -w)]
            x = V([math.cos(a) * q - math.sin(a) * o for q, o in pts]) / half
            y = V([math.sin(a) * q + math.cos(a) * o for q, o in pts]) + cy
            m.add(surface(x, y, 0.011), [[0, 1, 2, 3]], "thread", None, 0.62, False)


# ---------------------------------------------------------------- things in the hall

def pew_end(m, x, tone):
    """The carved end of a bench: a tall back, an arm with a curl, a foot."""
    outline = [(-0.27, 0), (0.25, 0), (0.25, 0.07), (0.20, 0.10), (0.22, 0.42), (0.25, 0.92), (0.22, 1.0), (0.14, 1.0), (0.11, 0.90), (0.07, 0.66), (-0.05, 0.58), (-0.20, 0.60),
               (-0.27, 0.56), (-0.28, 0.49), (-0.21, 0.46), (-0.20, 0.10), (-0.27, 0.07)]
    prism(m, outline, x - 0.045, x + 0.045, "hallwood", tone, axis=0, jitter=0.003)
    prism(m, [(-0.13, 0.14), (0.14, 0.14), (0.14, 0.40), (-0.13, 0.40)], x - 0.058, x + 0.058, "hallwood", tone * 0.7, axis=0, jitter=0.002)


def pew(seed, long=2.3, left=True, right=True, snapped=False):
    """A bench, its back towards +y and its middle at the origin. Snapped, its right side ends in splinters."""
    m = Model(seed)
    r = m.r
    t = r.uniform(0.8, 1.05)
    a, b = -long / 2, long / 2
    def plank(y, z, w, thick, flat=False, tone=1.0):
        end = b - (r.uniform(0, 0.35) if snapped else 0)
        if flat:
            m.box(((a + end) / 2, y, z), (end - a, w, thick), "hallwood", jitter=0.005, tone=t * tone, bevel=0.012)
        else:
            m.box(((a + end) / 2, y, z), (end - a, thick, w), "hallwood", (-7, 0, 0), jitter=0.005, tone=t * tone, bevel=0.01)
        if snapped:
            for _ in range(5):
                o = r.uniform(-0.45, 0.45) * w
                p = V([end - 0.05, y + (o if flat else 0), z + (0 if flat else o)])
                m.log(p, p + [r.uniform(0.1, 0.25), r.uniform(-0.02, 0.02), r.uniform(-0.03, 0.03)], 0.022, 0.004, "splinter", sides=4, ends=None, tone=0.8)
    plank(-0.12, 0.40, 0.16, 0.045, True)
    plank(0.05, 0.40, 0.17, 0.045, True, 0.9)
    plank(0.185, 0.62, 0.40, 0.030, False, 0.72)
    plank(0.165, 0.50, 0.09, 0.050)
    plank(0.205, 0.80, 0.10, 0.055, False, 1.05)
    plank(0.215, 0.95, 0.07, 0.10, False, 1.1)
    plank(0.10, 0.20, 0.10, 0.030, False, 0.7)
    for x in np.arange(a + 0.38, b - (0.45 if snapped else 0.25), 0.385):
        m.box((x, 0.180, 0.65), (0.06, 0.045, 0.26), "hallwood", (-7, 0, 0), jitter=0.003, tone=t * 1.0, bevel=0.008)
    if left:
        pew_end(m, a, t)
    if right and not snapped:
        pew_end(m, b, t)
    return m


def loose_boards(m, at, n, wide, seed=0):
    r = np.random.default_rng(seed)
    for i in range(n):
        x, y = at[0] + r.normal(0, wide), at[1] + r.normal(0, wide)
        a, l = r.uniform(0, 6.3), r.uniform(0.35, 1.1)
        z = 0.03 + 0.035 * i * r.random()
        d = V([math.cos(a), math.sin(a), r.uniform(-0.02, 0.12)]) * l / 2
        k = Model(int(r.integers(1, 9999)))
        k.box((0, 0, 0), (l, r.uniform(0.07, 0.15), 0.03), "hallwood", jitter=0.006, tone=r.uniform(0.6, 1.05), bevel=0.008)
        for e in (-1, 1):
            if r.random() < 0.7:
                for _ in range(3):
                    o = r.uniform(-0.04, 0.04)
                    k.log((e * (l / 2 - 0.03), o, 0), (e * (l / 2 + r.uniform(0.04, 0.14)), o, r.uniform(-0.01, 0.01)), 0.014, 0.003, "splinter", sides=4, ends=None)
        put(m, k, (x, y, z), (math.degrees(a), -r.uniform(0, 8), r.uniform(-10, 10)))


def wax(m, spots, seed=1, big=1.0):
    """Burning candles of all lengths in pools of their own wax."""
    r = np.random.default_rng(seed)
    for x, y, z in spots:
        h, w = r.uniform(0.10, 0.34) * big, r.uniform(0.030, 0.045)
        m.lathe((x, y, z), [(0, 0.012), (w * 2.6, 0), (w * 1.7, 0.018), (w * 1.05, 0.03), (0, 0.031)], "wax", 12, 0.25, 0.55)
        candle(m, x, y, z, h, w)
        for _ in range(3):                                # drips
            a = r.uniform(0, 6.3)
            m.log((x + math.cos(a) * w, y + math.sin(a) * w, z + h), (x + math.cos(a) * w * 1.1, y + math.sin(a) * w * 1.1, z + h * r.uniform(0.3, 0.8)), 0.010, 0.013, "wax", sides=5, ends=None, tone=0.9)


def cluster(seed, n, wide):
    r = np.random.default_rng(seed)
    spots = []
    while len(spots) < n:
        p = r.normal(0, wide, 2)
        if all(math.hypot(*(p - q[:2])) > 0.10 for q in spots):
            spots.append(V([p[0], p[1], 0.0]))
    return spots


def round_pillar(seed, high, whole=True):
    """A round column of drums on a square foot. A broken one ends in a slanting break."""
    m = Model(seed)
    r = m.r
    m.box((0, 0, 0.13), (0.92, 0.92, 0.26), "halltrim", jitter=0.012, tone=0.85, bevel=0.035)
    m.box((0, 0, 0.33), (0.76, 0.76, 0.16), "halltrim", (0, 0, 1), jitter=0.010, tone=0.95, bevel=0.045)
    m.lathe((0, 0, 0.40), [(0.36, 0), (0.375, 0.05), (0.35, 0.10), (0.30, 0.12), (0.315, 0.16), (0.27, 0.21)], "halltrim", 24, 0, 1.0)
    z = 0.58
    k = 0
    while z < high - 0.05:
        h = min(r.uniform(0.42, 0.6), high - z)
        q = 0.255 - 0.008 * k
        last = not whole and z + h >= high - 0.05
        ang = np.arange(28) / 28 * 2 * np.pi
        rings = [(q * 0.97, 0), (q, 0.018), (q, h - 0.018), (q * 0.97, h)]
        p = []
        for i, (w, zz) in enumerate(rings):
            lift = zz + (0.16 * np.cos(ang - 2.2) + r.normal(0, 0.035, 28) if last and i >= 2 else 0)
            p.append(np.stack([np.cos(ang) * w * (1 + r.normal(0, 0.006, 28)), np.sin(ang) * w * (1 + r.normal(0, 0.006, 28)), z + np.broadcast_to(lift, 28)], -1))
        p.append(np.repeat(V([[0, 0, z + h - (0.05 if last else 0)]]), 28, 0))
        p = np.stack(p)
        i, j = np.meshgrid(np.arange(4), np.arange(28), indexing="ij")
        n = (j + 1) % 28
        m.add(p.reshape(-1, 3), np.stack([i * 28 + j, i * 28 + n, (i + 1) * 28 + n, (i + 1) * 28 + j], -1).reshape(-1, 4), "hallstone", None, r.uniform(0.85, 1.2), False)
        z, k = z + h, k + 1
    if whole:
        m.lathe((0, 0, z), [(0.25, 0), (0.29, 0.02), (0.29, 0.06), (0.255, 0.08), (0.27, 0.16), (0.40, 0.30), (0, 0.31)], "halltrim", 24, 0, 1.0)
        for i in range(12):
            a = i / 12 * 6.283
            m.stone((math.cos(a) * 0.33, math.sin(a) * 0.33, z + 0.19), (0.06, 0.06, 0.10), "halltrim", rough=0.05, tone=1.05)
        m.box((0, 0, z + 0.36), (0.84, 0.84, 0.12), "halltrim", jitter=0.014, tone=1.0, bevel=0.03)
        m.box((0.02, 0, z + 0.46), (0.70, 0.72, 0.10), "halltrim", (0, 0, 3), jitter=0.02, tone=0.9, bevel=0.03)
        for _ in range(8):
            s = r.uniform(0.04, 0.10)
            m.stone((r.uniform(-0.3, 0.3), r.uniform(-0.3, 0.3), z + 0.53), (s, s, s * 0.7), "hallstone")
    for _ in range(14):
        a, d, s = r.uniform(0, 6.3), r.uniform(0.5, 0.68), r.uniform(0.03, 0.08)
        m.stone((math.cos(a) * d, math.sin(a) * d, s * 0.4), (s * 1.2, s, s * 0.7), "hallstone")
    return m


def saint():
    """A hooded figure of stone with its hands together, on a high foot. It faces +y."""
    m = Model(871)
    m.box((0, 0, 0.08), (0.98, 0.84, 0.16), "halltrim", jitter=0.012, tone=0.8, bevel=0.03)
    m.box((0, 0, 0.44), (0.78, 0.66, 0.58), "halltrim", jitter=0.008, tone=0.9, bevel=0.03)
    m.box((0, 0.335, 0.44), (0.5, 0.03, 0.36), "hallstone", jitter=0.004, tone=0.65, bevel=0.01)
    m.box((0, 0, 0.78), (0.92, 0.80, 0.12), "halltrim", jitter=0.010, tone=1.05, bevel=0.035)
    z0 = 0.84
    def robe(u, v):
        a = u * 2 * np.pi
        r0 = np.interp(v, [0, 0.1, 0.45, 0.68, 0.84, 0.95, 1], [0.33, 0.30, 0.225, 0.225, 0.235, 0.15, 0.07])
        folds = 0.055 * (1 - v) ** 0.7 * np.sin(a * 9 + 1.3 * np.sin(a * 2)) + 0.018 * (1 - v) * np.sin(a * 17 + 2)
        q = r0 * (1 + folds * 2.0)
        return np.stack([np.cos(a) * q * 1.06, np.sin(a) * q * 0.82, z0 + 1.42 * v], -1)
    m.sheet(robe, 150, 60, "halltrim", 1.15, (2, 1.4))
    for s in (-1, 1):                                    # wide sleeves down to folded hands
        def sleeve(u, v, s=s):
            a = u * 2 * np.pi
            path = V([[s * 0.20, 0.02, 1.24], [s * 0.285, 0.10, 0.98], [s * 0.17, 0.25, 0.90], [s * 0.03, 0.32, 1.02]])
            t = np.linspace(0, 1, 4)
            c = np.stack([np.interp(v, t, path[:, k]) for k in range(3)], -1)
            q = np.interp(v, [0, 0.4, 0.8, 1], [0.085, 0.10, 0.105, 0.05]) * (1 + 0.08 * np.sin(a * 5 + v * 9))
            return c + np.stack([np.cos(a) * q * 0.75, np.sin(a) * q * 0.5, np.sin(a) * q * 1.0 - 0.05 * np.sin(v * 3.1)], -1) + [0, 0, z0]
        m.sheet(sleeve, 30, 40, "halltrim", 1.15, (0.5, 0.6))
    m.stone((0, 0.335, z0 + 1.07), (0.045, 0.035, 0.085), "halltrim", rough=0.02, tone=1.2)
    m.stone((0, 0.075, z0 + 1.52), (0.085, 0.085, 0.115), "halltrim", rough=0.02, tone=1.15)
    m.stone((0, 0.158, z0 + 1.50), (0.018, 0.022, 0.030), "halltrim", rough=0.0, tone=1.2)
    def hood(u, v):
        a = (u - 0.5) * 2 * np.pi * 0.74 - np.pi / 2
        q = np.interp(v, [0, 0.25, 0.6, 0.85, 1], [0.235, 0.165, 0.150, 0.105, 0.0]) * (1 + 0.03 * np.sin(a * 6))
        front = np.exp(-((np.abs(u - 0.5) * 2 - 1) / 0.2) ** 2)
        return np.stack([np.cos(a) * q, np.sin(a) * q * 1.05 + 0.03 + front * 0.07 * np.sin(v * 3.1), z0 + 1.27 + 0.46 * v], -1)
    m.sheet(hood, 60, 30, "halltrim", 1.15, (0.8, 0.5))
    return m


def altar():
    """Three broad steps with the altar, its red cloth and the great cross leaning on it. The middle of its back is (0, 0); it faces +y."""
    m = Model(881)
    r = m.r
    for i, (w, d) in enumerate(((6.3, 3.7), (5.5, 3.15), (4.7, 2.6))):
        z = 0.17 * i
        for side in range(3):
            long = w if side == 0 else d
            u = 0.0
            while u < long - 0.01:
                k = min(r.uniform(0.5, 0.95), long - u)
                if long - u - k < 0.25:
                    k = long - u
                c = {0: (-w / 2 + u + k / 2, d - 0.34), 1: (w / 2 - 0.34, u + k / 2), 2: (-w / 2 + 0.34, u + k / 2)}[side]
                size = (k - 0.016, 0.66) if side == 0 else (0.66, k - 0.016)
                m.box((c[0], c[1], z + 0.085), size + (0.17,), "halltrim", (r.normal(0, 0.6), r.normal(0, 0.6), 0), jitter=0.010, tone=r.uniform(0.62, 1.0), bevel=0.028)
                u += k
    y = 0.0
    while y < 2.2:                                       # flagstones on top
        x = -2.15
        h = min(0.55, 2.2 - y)
        while x < 2.15:
            w = min(r.uniform(0.5, 0.9), 2.16 - x)
            m.box((x + w / 2, y + h / 2, 0.455), (w - 0.016, h - 0.016, 0.1), "hallfloor", (r.normal(0, 0.5), r.normal(0, 0.5), 0), jitter=0.006, tone=r.uniform(0.7, 1.15), bevel=0.016)
            x += w
        y += h
    z = 0.50
    m.box((0, 1.05, z + 0.07), (2.5, 1.06, 0.14), "halltrim", jitter=0.008, tone=0.85, bevel=0.03)
    for x in (-0.82, 0, 0.82):
        m.box((x, 1.05, z + 0.44), (0.80, 0.84, 0.62), "halltrim", jitter=0.010, tone=r.uniform(0.75, 0.95), bevel=0.025)
    for x in np.linspace(-1.0, 1.0, 6):                   # little arches along the front and the side
        voussoirs(m, x, 0.11, z + 0.44, 0.15, 0.04, 1.46, 1.50, stones=3, tone=1.1)
        for s in (-1, 1):
            m.box((x + s * 0.13, 1.48, z + 0.30), (0.04, 0.045, 0.28), "halltrim", jitter=0.003, tone=1.1)
    m.box((-0.02, 1.05, z + 0.82), (2.72, 1.14, 0.14), "halltrim", (0, 0, 0.6), jitter=0.014, tone=1.1, bevel=0.035)
    top = z + 0.90
    # the cloth, over the top and down the front
    rag = np.abs(np.cumsum(r.normal(0, 0.03, 50)))
    def cloth(u, v, lift=0.0):
        across = -0.46 + 0.92 * u + 0.05 * np.sin(v * 5)
        s = v * 1.95
        front = 1.05 + 0.60
        y = np.where(s < 1.1, 0.55 + s, front + 0.02 * np.sin(u * 17 + s * 2) * (s - 1.0))
        down = np.maximum(s - 1.1, 0) * (1 - np.interp(u, np.linspace(0, 1, 50), rag) * 0.5)
        return np.stack([across - 0.1, y + lift, top + 0.014 - down + 0.006 * np.sin(u * 20) + (lift if np.ndim(lift) == 0 else 0)], -1)
    m.sheet(cloth, 60, 90, "hallbanner", lambda u, v: C.dirty(77, 0.4)(u, v) * 1.05, (0.92, 1.95))
    m.sheet(lambda u, v: cloth(0.44 + 0.12 * u, 0.62 + 0.32 * v, 0.010), 6, 20, "thread", 0.9, (0.1, 0.6))
    m.sheet(lambda u, v: cloth(0.24 + 0.52 * u, 0.70 + 0.06 * v, 0.011), 20, 5, "thread", 0.9, (0.5, 0.1))
    for u0 in (0.03, 0.93):
        m.sheet(lambda u, v: cloth(u0 + 0.04 * u, v * 0.97, 0.008), 3, 60, "thread", 0.65, (0.05, 2))
    # the great cross, fallen against the altar
    k = Model(883)
    k.box((0, 0, 1.15), (0.21, 0.16, 2.3), "splinter", jitter=0.008, tone=1.25, bevel=0.02)
    k.box((0, 0, 1.72), (1.16, 0.15, 0.21), "splinter", jitter=0.008, tone=1.05, bevel=0.02)
    for x, zz in ((-0.53, 1.72), (0.53, 1.72), (0, 2.3)):
        k.box((x, 0, zz), (0.24, 0.15, 0.24) if x else (0.27, 0.15, 0.17), "splinter", jitter=0.008, tone=0.95, bevel=0.03)
    k.stone((0, 0.07, 1.72), (0.10, 0.03, 0.10), "iron", rough=0.03)
    for zz in (0.5, 1.15):
        k.box((0, 0, zz), (0.20, 0.155, 0.05), "iron", jitter=0.003)
    put(m, k, (0.62, 0.80, top), (0, 15, 9))
    wax(m, [(-1.18, 1.35, top), (-1.02, 1.12, top), (-1.2, 0.95, top), (-0.84, 1.42, top), (1.16, 1.4, top), (1.02, 1.2, top), (1.2, 1.05, top), (-0.72, 0.72, top)], 5)
    wax(m, [(1.72, 1.95, 0.5), (1.86, 1.72, 0.5), (1.55, 1.78, 0.5), (2.05, 1.95, 0.5), (-1.75, 1.9, 0.5), (-1.95, 1.7, 0.5)], 6, 1.2)
    book = Model(885)
    for s in (-1, 1):
        book.box((s * 0.10, 0, 0.03), (0.19, 0.26, 0.045), "paper", (0, s * 7, 0), jitter=0.003, tone=0.9)
    put(m, book, (0.55, 1.35, top), (14, 0, 0))
    splash(m, 0.9, 2.05, 0.3, 0.512, "blood", 20, 1.6, 0.4)
    for w, d, zz in ((0.5, 2.95, 0.348), (1.0, 3.45, 0.178)):
        splash(m, w, d, 0.15, zz, "blood", 8, 1.5, 0.3)
    heap(m, (-2.0, 0.6), 30, 0.55, (0.05, 0.14), z=0.5)
    heap(m, (2.1, 0.4), 26, 0.5, (0.05, 0.14), z=0.5)
    heap(m, (2.75, 3.2), 9, 0.4, (0.03, 0.08), z=0.17)
    return m


def cellar_hole():
    """Broken out of the floor: a stone rim, and steps down into the dark. In the same place and size as before."""
    m = Model(891)
    r = m.r
    m.box((0, 0, 0.016), (1.5, 1.9, 0.01), "dark", jitter=0, tone=1.0, bevel=0)
    for i in range(5):
        m.box((0, 0.76 - i * 0.24, 0.06 - i * 0.010), (1.34, 0.23, 0.02), "halltrim", (0, 0, r.normal(0, 0.5)), jitter=0.006, tone=0.9 - 0.18 * i, bevel=0.008)
    for s in (-1, 1):
        for i in range(4):
            m.box((s * 0.86, -0.78 + i * 0.5, 0.15), (0.26, 0.48, 0.30 + r.uniform(-0.03, 0.03)), "halltrim", (0, 0, r.uniform(-1.5, 1.5)), jitter=0.012, tone=r.uniform(0.7, 1.05), bevel=0.035)
    for i in range(4):
        m.box((-0.72 + i * 0.48, -1.07, 0.24), (0.47, 0.26, 0.48 + r.uniform(-0.05, 0.05)), "halltrim", (0, 0, r.uniform(-2, 2)), jitter=0.014, tone=r.uniform(0.7, 1.05), bevel=0.035)
    return m


def fire_stand():
    """A square stone post with a fire burning in its bowl."""
    m = Model(895)
    r = m.r
    m.box((0, 0, 0.10), (0.74, 0.74, 0.20), "halltrim", jitter=0.012, tone=0.8, bevel=0.035)
    m.box((0, 0, 0.50), (0.52, 0.52, 0.62), "halltrim", jitter=0.010, tone=0.95, bevel=0.03)
    m.box((0, 0, 0.86), (0.66, 0.66, 0.12), "halltrim", jitter=0.010, tone=1.05, bevel=0.03)
    m.box((0, 0, 0.96), (0.76, 0.76, 0.10), "halltrim", jitter=0.014, tone=1.0, bevel=0.035)
    for _ in range(40):
        a, d = r.uniform(0, 6.3), r.uniform(0, 0.25)
        m.stone((math.cos(a) * d, math.sin(a) * d, 1.02 + 0.09 * (1 - d * 3.4)), r.uniform(0.03, 0.055), "ember" if r.random() < 0.6 else "char")
    for i in range(4):
        a = i * 1.57 + 0.5
        m.log((math.cos(a) * 0.24, math.sin(a) * 0.24, 1.03), (-math.cos(a) * 0.05, -math.sin(a) * 0.05, 1.17), 0.03, 0.025, "char")
    return m


def skull(m, at, turn, s=1.0):
    k = Model(3)
    k.stone((0, 0, 0.085), (0.085, 0.10, 0.085), "bone", rough=0.03, tone=1.0)
    k.stone((0, 0.075, 0.035), (0.05, 0.045, 0.045), "bone", rough=0.03, tone=0.9)
    for x in (-0.034, 0.034):
        k.stone((x, 0.090, 0.085), (0.022, 0.022, 0.024), "dark", rough=0)
    k.stone((0, 0.117, 0.055), (0.009, 0.01, 0.014), "dark", rough=0)
    for x in np.linspace(-0.03, 0.03, 5):
        k.box((x, 0.115, 0.018), (0.010, 0.012, 0.022), "bone", tone=1.1)
    for q in k.parts:
        q[0][:] *= s
    put(m, k, at, turn)


def skeleton(seed):
    """Someone who never got out: lying on the back along +y, one arm stretched out. The head is at +y."""
    m = Model(seed)
    r = m.r
    b = lambda p, q, w=0.018, t=None: (m.log(p, q, w, w * 0.9, "bone", sides=6, ends=None, tone=t or r.uniform(0.75, 1.05)), m.stone(p, w * 1.5, "bone", tone=0.9), m.stone(q, w * 1.5, "bone", tone=0.9))
    for y in np.linspace(0, 0.62, 12):
        m.stone((0.01 * math.sin(y * 9), y, 0.06), (0.026, 0.022, 0.026), "bone", tone=0.9)
    for i in range(7):                                   # ribs
        y, w = 0.27 + i * 0.05, 0.14 - 0.006 * abs(i - 3) ** 1.6
        for s in (-1, 1):
            if r.random() < 0.9:
                m.path([(0, y, 0.06), (s * w * 0.8, y - 0.01, 0.07), (s * w, y + 0.015, 0.14), (s * w * 0.6, y + 0.035, 0.205), (s * 0.02, y + 0.04, 0.20)], [0.011] * 5, "bone", 5, r.uniform(0.7, 1.0))
    for s in (-1, 1):
        m.stone((s * 0.075, 0, 0.07), (0.075, 0.055, 0.06), "bone", tone=0.85)
        b((s * 0.02, 0.60, 0.13), (s * 0.18, 0.60, 0.10), 0.013)
    b((0.09, -0.02, 0.06), (0.17, -0.44, 0.13), 0.022), b((0.17, -0.44, 0.13), (0.10, -0.85, 0.03), 0.018)
    b((-0.09, -0.02, 0.06), (-0.22, -0.42, 0.04), 0.022), b((-0.22, -0.42, 0.04), (-0.42, -0.74, 0.03), 0.018)
    b((0.18, 0.60, 0.10), (0.42, 0.72, 0.04)), b((0.42, 0.72, 0.04), (0.60, 0.95, 0.03), 0.014)
    b((-0.18, 0.60, 0.10), (-0.30, 0.34, 0.04)), b((-0.30, 0.34, 0.04), (-0.10, 0.17, 0.20), 0.014)
    for s, x, y in ((1, 0.10, -0.88), (-1, -0.45, -0.77), (1, 0.63, 0.98)):
        for i in range(4):
            m.log((x + i * 0.018 - 0.03, y, 0.02), (x + (i * 0.018 - 0.03) * 2, y + 0.10 * (1 if y > 0 else -1), 0.015), 0.007, mat="bone", sides=4, ends=None)
    skull(m, (0.02, 0.76, -0.01), (16, 0, 62))
    def rag(u, v):                                       # what is left of the robe
        x = -0.20 + 0.42 * u + 0.03 * np.sin(v * 11)
        return np.stack([x, -0.32 + 0.52 * v + 0.05 * np.sin(u * 13), 0.02 + 0.10 * np.exp(-((x - 0.02) / 0.10) ** 2) + 0.016 * np.sin(u * 15 + v * 7)], -1)
    m.sheet(rag, 30, 30, "carpetdark", 1.3, (0.4, 0.5))
    return m


def wheel():
    """The candle wheel that came down from the roof, leaning on its own hub, still burning on one side."""
    m = Model(901)
    for a, b in ((0.60, 0.055), (0.24, 0.045)):
        n = 30
        for i in range(n):
            t0, t1 = i / n * 2 * np.pi, (i + 1) / n * 2 * np.pi
            m.log((math.cos(t0) * a, math.sin(t0) * a, 0), (math.cos(t1) * a, math.sin(t1) * a, 0), b, mat="hallwood", sides=8, wobble=0.03, ends=None, tone=0.9)
        m.ring((0, 0, 0.05), (0, 0, 1), a, 0.018, "iron", n=30)
    for i in range(6):
        a = i * np.pi / 3
        m.log((0, 0, 0), (math.cos(a) * 0.6, math.sin(a) * 0.6, 0), 0.032, mat="hallwood", sides=6, wobble=0.05, ends=None, tone=0.85)
    m.lathe((0, 0, -0.12), [(0, 0), (0.09, 0), (0.11, 0.06), (0.11, 0.18), (0.07, 0.24), (0, 0.25)], "iron", 12)
    for i in range(9):
        a = i / 9 * 2 * np.pi
        m.lathe((math.cos(a) * 0.6, math.sin(a) * 0.6, 0.05), [(0, 0), (0.055, 0), (0.06, 0.03), (0, 0.031)], "iron", 9)
    return m


def chain(m, points):
    p = V(points, float)
    for i, q in enumerate(p[:-1]):
        d = p[i + 1] - q
        m.ring((q + p[i + 1]) / 2, np.cross(d, [0, 0, 1]) if i % 2 else (0, 0, 1), 0.030, 0.008, "iron", n=8)


# ---------------------------------------------------------------- what stands where

def layout():
    """Every thing in the hall: its model in the area's tiles, the spot it is placed on, and how it behaves in the game."""
    things = []

    def add(name, model, at, turn=(0, 0, 0), drop=False, low=0.0, lamp=None, **about):
        m = Model(1)
        put(m, model, (at[0], at[1], 0), turn, drop, low)
        things.append(dict(name=name, model=m, at=(float(at[0]), float(at[1])), **about))
        if lamp:
            LAMPS.append((at[0], at[1], lamp[0], lamp[1], "candle"))
            things[-1]["light"] = lamp
        return things[-1]["model"]

    add("hall_altar", altar(), (9.0, 2.05), solid=[[-3.15, 0, 3.15, 3.7]], space=[-3.15, 0, 3.15, 3.7])
    LAMPS.extend([(8.0, 3.3, 1.9, 0.9, "candle"), (10.15, 3.3, 1.9, 0.8, "candle"), (10.8, 4.0, 1.1, 0.8, "candle"), (7.1, 4.0, 1.1, 0.6, "candle")])
    add("hall_down", cellar_hole(), (4.4, 5.4), solid=[[-0.99, -1.2, -0.73, 1.0], [0.73, -1.2, 0.99, 1.0], [-0.99, -1.2, 0.99, -0.94]], space=[-0.99, -1.2, 0.99, 1.0], low=True)
    for i, x in enumerate((6.75, 11.25)):
        add("hall_brazier%d" % (i + 1), fire_stand(), (x, 31.35), solid=[[-0.34, -0.34, 0.34, 0.34]], space=[-0.34, -0.34, 0.34, 0.34], flame=True)
        LAMPS.append((x, 31.35, 1.5, 3.4, "fire"))
    saint_ = add("hall_saint", saint(), (2.62, 17.0), (-90, 0, 0), solid=[[-0.5, -0.5, 0.42, 0.5]], space=[-0.5, -0.5, 0.42, 0.5], lamp=(1.15, 0.9))
    wax(saint_, [(2.95, 16.72, 0.84), (2.98, 17.3, 0.84), (2.9, 17.42, 0.84), (3.0, 16.6, 0.84), (3.18, 17.35, 0.0), (3.22, 16.55, 0.0), (3.3, 16.75, 0.0)], 9)
    for i, (x, y, high, whole, seed) in enumerate(((4.5, 26.4, 2.75, True, 911), (4.5, 12.6, 2.75, True, 913), (13.9, 8.6, 2.75, True, 915), (13.9, 23.4, 1.25, False, 917), (13.9, 16.0, 1.9, False, 919), (4.5, 20.6, 0.95, False, 921), (14.9, 3.4, 2.5, True, 923))):
        add("hall_pillar%d" % (i + 1), round_pillar(seed, high, whole), (x, y), (0, 0, 0), solid=[[-0.45, -0.45, 0.45, 0.45]], space=[-0.45, -0.45, 0.45, 0.45])
    drum = Model(931)                                     # two drums of the broken column
    for x, y, t in ((0, 0, 24), (0.95, 0.5, -38)):
        d = Model(932 + int(x))
        d.lathe((0, 0, -0.26), [(0, 0), (0.235, 0), (0.25, 0.02), (0.25, 0.50), (0.235, 0.52), (0, 0.52)], "hallstone", 26, 0.01, 1.05)
        put(drum, d, (x, y, 0), (t, 90, 0), drop=True, low=0.02)
    heap(drum, (0.5, 0.2), 30, 0.7, (0.04, 0.12))
    add("hall_drums", drum, (12.3, 16.7), low_=True)
    # the pews: (x, y, turn, tip sideways, tip over, what is left of it)
    for i, (x, y, z, ty, tx, kind) in enumerate((
            (5.9, 29.2, -6, 0, 0, {}), (12.6, 29.3, 14, 0, -82, {}),
            (6.1, 23.6, 22, 0, 0, {}), (12.1, 25.9, -4, 0, 0, {"right": False}),
            (6.2, 18.5, -24, 0, 78, {}), (11.9, 20.2, 34, 0, 0, {"snapped": True}),
            (5.9, 15.0, 8, 0, 0, {"snapped": True}), (12.0, 13.6, -12, 0, 0, {}),
            (6.3, 10.2, 38, -24, 0, {"snapped": True}), (12.1, 10.9, 9, 0, -80, {"right": False}),
            (13.6, 6.5, -32, 0, 0, {"snapped": True}), (14.6, 27.0, 82, 0, 0, {}), (3.35, 9.2, 84, 0, 0, {"long": 1.9}), (6.9, 26.2, -38, 0, -80, {"snapped": True}), (11.6, 17.9, 62, 0, 0, {"snapped": True, "long": 1.6}), (5.3, 7.8, 12, 0, 80, {"long": 1.9}), (14.9, 12.1, 96, 0, 84, {"long": 2.0}))):
        m = pew(940 + i, **kind)
        t = add("hall_pew%d" % (i + 1), m, (x, y), (z, ty, tx), drop=True, low=0.01, low_=True)
        loose_boards(t, (x + 0.1, y + 0.1), 3 if not kind.get("snapped") else 6, 0.55, 950 + i)
    # a bench leaning on the wall, and timber fallen from the roof
    beams = Model(961)
    for a, b, w in (((0, 0, 0.06), (1.9, 0.5, 0.10), 0.075), ((0.4, -0.4, 0.16), (1.2, 0.9, 0.22), 0.065), ((-0.3, 0.4, 0.05), (0.9, -0.1, 0.05), 0.05)):
        beams.box((V(a) + V(b)) / 2, (np.linalg.norm(V(b) - V(a)), w * 2, w * 2), "hallwood", (math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), 0, 0)[::-1], jitter=0.012, tone=0.9, bevel=0.02)
    heap(beams, (0.7, 0.2), 26, 0.6, (0.04, 0.12))
    add("hall_beams1", beams, (2.9, 23.6), low_=True)
    add("hall_beams2", beams, (11.4, 7.4), (70, 0, 0), low_=True)
    lean = Model(965)
    for k in range(5):
        y = -0.5 + k * 0.24
        lean.box((0.42, y, 0.62), (0.05, 0.15, 1.5), "hallwood", (0, -32 + k * 3, lean.r.uniform(-9, 9)), jitter=0.008, tone=lean.r.uniform(0.65, 1.0))
    add("hall_planks", lean, (2.3, 30.5), low_=True)
    for i, (x, y, n) in enumerate(((3.0, 13.6, 60), (15.0, 9.9, 50), (3.1, 25.3, 46), (14.9, 21.2, 44))):
        h = Model(970 + i)
        heap(h, (0, 0), n, 0.72, (0.06, 0.2))
        add("hall_rubble%d" % (i + 1), h, (x, y), low_=True)
    for i, (x, y, t) in enumerate(((5.0, 27.9, 60), (11.9, 27.5, 205), (13.2, 18.6, 130))):
        add("hall_bones%d" % (i + 1), skeleton(980 + i), (x, y), (t, 0, 0), lying=True)
    w = add("hall_wheel", wheel(), (11.6, 23.2), (20, 38, 12), drop=True, low=0.02, low_=True, lamp=(0.55, 1.0))
    wax(w, [(10.85, 23.7, 0), (10.98, 23.95, 0), (11.2, 24.05, 0), (10.72, 23.45, 0), (11.35, 24.2, 0), (10.8, 24.15, 0)], 12, 1.1)
    chain(w, [(12.2 + 0.055 * k, 23.6 + 0.12 * math.sin(k * 0.4), 0.03) for k in range(18)])
    for i, (x, y, n, wide, glow) in enumerate(((2.75, 31.0, 5, 0.16, 0.9), (2.85, 21.0, 5, 0.17, 1.0), (7.3, 20.9, 6, 0.20, 1.0), (2.95, 11.3, 5, 0.17, 1.0), (7.1, 13.1, 5, 0.17, 0.9), (2.8, 3.2, 6, 0.18, 1.1), (5.6, 2.85, 5, 0.16, 1.0),
                                               (13.1, 2.95, 5, 0.18, 1.0), (15.2, 5.2, 6, 0.20, 1.0), (15.1, 14.9, 5, 0.18, 0.9), (15.2, 30.6, 5, 0.18, 0.9), (4.7, 25.1, 4, 0.14, 0.8), (14.2, 24.5, 5, 0.18, 0.9), (2.95, 7.2, 4, 0.14, 0.8))):
        c = Model(990 + i)
        wax(c, cluster(990 + i, n, wide), 990 + i, 1.15)
        add("hall_candles%d" % (i + 1), c, (x, y), lying=True, lamp=(0.45, glow))
    for i, (x, y) in enumerate(((10.9, 18.0), (7.0, 27.4))):   # tall iron candlesticks
        c = Model(1010 + i)
        for k in range(3):
            a = k * 2.09 + 0.5
            c.path([(math.cos(a) * 0.24, math.sin(a) * 0.24, 0.02), (math.cos(a) * 0.08, math.sin(a) * 0.08, 0.12), (0, 0, 0.2)], [0.022] * 3, "iron", 6)
        c.log((0, 0, 0.12), (0, 0, 0.98), 0.024, mat="iron", sides=8, wobble=0)
        for z in (0.35, 0.7):
            c.stone((0, 0, z), (0.045, 0.045, 0.035), "iron", rough=0.02)
        tips = []
        for dx, dy, dz in ((-0.2, 0.2, 0.95), (0, 0, 1.08), (0.2, -0.2, 0.95), (0.16, 0.16, 0.9), (-0.16, -0.16, 0.9)):
            c.path([(0, 0, 0.82), (dx * 0.7, dy * 0.7, 0.82), (dx, dy, dz)], [0.015] * 3, "iron", 6)
            c.lathe((dx, dy, dz), [(0, 0), (0.06, 0), (0.07, 0.03), (0, 0.031)], "iron", 10)
            tips.append((dx, dy, dz + 0.03))
        wax(c, tips, 1010 + i, 0.8)
        add("hall_candlestick%d" % (i + 1), c, (x, y), solid=[[-0.16, -0.16, 0.16, 0.16]], space=[-0.22, -0.22, 0.22, 0.22], lamp=(1.25, 1.2), low=0)
    return things


def walls():
    a, b = long_wall(), altar_wall()
    one, two = Model(1), Model(1)
    sw = a.swapped()
    put(one, sw, (X0, Y0, 0))
    put(two, b, (X0, Y0, 0))
    return one, two


# ---------------------------------------------------------------- light and rendering

def scene():
    import bpy
    from mathutils import Vector
    s = S.plain_scene()
    s.cycles.samples = SAMPLES
    s.cycles.use_denoising = True
    s.cycles.denoiser = "OPENIMAGEDENOISE"
    s.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    s.cycles.filter_width = 1.2
    s.cycles.max_bounces = 3
    s.render.use_persistent_data = True
    back = s.world.node_tree.nodes["Background"]
    back.inputs[0].default_value = (0.60, 0.72, 0.92, 1)
    back.inputs[1].default_value = float(os.environ.get("SKY", 0.50))
    bpy.data.objects.remove(bpy.data.objects["fill"])
    sun = bpy.data.lights["sun"]                         # weak light from the upper right, so that every shape shows
    sun.energy, sun.color, sun.angle = float(os.environ.get("SUN", 1.7)), (0.86, 0.90, 1.0), math.radians(14)

    def lamp(name, kind, at, energy, colour, size, towards=None, spot=None):
        l = bpy.data.lights.new(name, kind)
        l.energy, l.color = energy, colour
        l.shadow_soft_size = size
        l.specular_factor = 0.15 if kind == "POINT" else 0.5
        o = bpy.data.objects.new(name, l)
        o.location = (at[0], -at[1], at[2])
        if towards:
            o.rotation_euler = Vector((towards[0] - at[0], at[1] - towards[1], towards[2] - at[2])).to_track_quat("-Z", "Y").to_euler()
        if spot:
            l.spot_size, l.spot_blend = math.radians(spot), 0.3
        s.collection.objects.link(o)
        return l
    for i, (x, y, z, strength, kind) in enumerate(LAMPS):
        lamp("lamp%d" % i, "POINT", (x, y, z + 0.12), 15.0 * strength * float(os.environ.get("FIRE", 4.2)), (1.0, 0.50, 0.17) if kind == "candle" else (1.0, 0.43, 0.13), 0.13 if kind == "candle" else 0.2)
    # the moon through the great window, and a faint blue from the others
    lamp("moon", "SPOT", (12.5, -7.5, 11.0), 9000 * float(os.environ.get("MOON", 6)), (0.55, 0.74, 1.0), 0.25, (8.9, 6.6, 0.4), 36)
    for y in (5, 9, 15, 21, 25, 29):
        lamp("win%d" % y, "AREA", (X0 + 0.15, y, 2.3), 14, (0.40, 0.62, 1.0), 0.5, (X0 + 3, y, 0.3)).size = 0.9
    for x in (4.9, 13.1):
        lamp("winx%d" % x, "AREA", (x, Y0 + 0.15, 2.3), 14, (0.40, 0.62, 1.0), 0.5, (x, Y0 + 3, 0.3)).size = 0.9
    return s


def quicker():
    """Fewer rays for dirt and worn edges: with a whole room in the picture they cost more than all else."""
    import bpy
    for m in bpy.data.materials:
        for n in m.node_tree.nodes if m.node_tree else []:
            if n.type in ("BEVEL", "AMBIENT_OCCLUSION"):
                n.samples = 2


def build():
    """The whole scene. Returns {name: (objects, model)}."""
    import bpy
    things = layout()
    scene()
    made = {}
    wy, wx = walls()
    for name, m in [("floor", floor()), ("wall_y", wy), ("wall_x", wx)] + [(t["name"], t["model"]) for t in things]:
        made[name] = (C.to_blender(m, name), m)
    for o in bpy.data.objects:
        if o.type == "MESH" and any(k.name.startswith(("pane_", "night_sky")) for k in o.data.materials):
            o.visible_shadow = False                      # so that the moon gets in
    quicker()
    return made, things


def tone(c):
    """Dark, with deep shadows and a little less colour, except where something burns."""
    grey = (c @ V([0.35, 0.45, 0.20]))[..., None]
    return np.clip(grey + (c - grey) * 0.95, 0, 1) ** 1.08


def finish(a, seed=0):
    c = tone(a[..., :3]) * 255
    im = Image.fromarray(c.astype(np.uint8))
    c = np.asarray(im.filter(ImageFilter.UnsharpMask(1.0, 85, 0)), float)
    c += np.random.default_rng(seed).normal(0, 1.5, c.shape[:2])[..., None]
    alpha = np.clip((a[..., 3:] - 0.06) / 0.9, 0, 1) * 255
    return np.concatenate([np.clip(c, 0, 255), alpha], -1).astype(np.uint8)


def bounds(points, pad=6):
    s = C.on_screen(points)
    return [int(math.floor(v)) for v in s.min(0) - pad] + [int(math.ceil(v)) for v in s.max(0) + pad]


def origins(new):
    import fcntl
    with open(os.path.join(C.OUT, "origins.json"), "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        data = json.loads(f.read() or "{}")
        data.update(new)
        f.seek(0)
        f.truncate()
        f.write("{\n" + ",\n".join("\t%s: %s" % (json.dumps(k), json.dumps(data[k])) for k in sorted(data)) + "\n}\n")


def save(name, image, left, top, spot):
    """left and top are the picture's corner on the area's screen, spot the place it is measured from."""
    image = image.copy()
    image[image[..., 3] == 0] = 0
    Image.fromarray(image).save(os.path.join(C.OUT, name + ".webp"), quality=93, alpha_quality=100, method=6)
    sx, sy = C.on_screen((spot[0], spot[1], 0))
    origins({name: [int(round(sx)) - int(left), int(round(sy)) - int(top)]})


def pieces(name, image, box, spot, wide, high):
    """Cuts a large picture into parts, so that only those on the screen are drawn."""
    k = DETAIL
    n = 0
    for old in os.listdir(C.OUT):
        if old.startswith(name + "_") and old.split(".")[0][len(name) + 1:].isdigit():
            os.remove(os.path.join(C.OUT, old))
    for y in range(0, box[3] - box[1], high):
        for x in range(0, box[2] - box[0], wide):
            part = image[y * k:(y + high) * k, x * k:(x + wide) * k]
            ys, xs = np.nonzero(part[..., 3] > 2)
            if len(ys) == 0:
                continue
            a, b = ys.min() // k, ys.max() // k + 1       # whole width, so that neighbours meet
            c, d = xs.min() // k, xs.max() // k + 1
            n += 1
            save("%s_%d" % (name, n), part[a * k:b * k, c * k:d * k], box[0] + x + c, box[1] + y + a, spot)
    return n


def in_steps(name, model, spot, wide=1344, high=896, cut=448):
    """Draws a very large flat thing one rectangle at a time, each a little larger than needed so that they meet well."""
    k, edge = DETAIL, 12
    box = bounds(model.points())
    for old in os.listdir(C.OUT):
        if old.startswith(name + "_") and old.split(".")[0][len(name) + 1:].isdigit():
            os.remove(os.path.join(C.OUT, old))
    corners = C.on_screen(np.concatenate([p[f].mean(1) for p, f, *_ in model.parts]))
    n = 0
    for top in range(box[1], box[3], high):
        for left in range(box[0], box[2], wide):
            if not np.any((corners[:, 0] > left - 40) & (corners[:, 0] < left + wide + 40) & (corners[:, 1] > top - 40) & (corners[:, 1] < top + high + 40)):
                continue
            image = finish(S.shoot((left - edge, top - edge, left + wide + edge, top + high + edge)), top)[edge * k:-edge * k, edge * k:-edge * k]
            for y in range(0, high, cut):
                for x in range(0, wide, cut):
                    part = image[y * k:(y + cut) * k, x * k:(x + cut) * k]
                    ys, xs = np.nonzero(part[..., 3] > 2)
                    if len(ys):
                        a, b, c, d = ys.min() // k, ys.max() // k + 1, xs.min() // k, xs.max() // k + 1
                        n += 1
                        save("%s_%d" % (name, n), part[a * k:b * k, c * k:d * k], left + x + c, top + y + a, spot)
            print(name, n, flush=True)


def rays():
    """The moonlight that falls through the great window, drawn over everything. Mostly air, so it is small and soft."""
    k = 2                                                 # drawn at half size
    c = X0 + BIG["c"]
    top_, foot = BIG["spring"] + BIG["rise"] * 0.8, BIG["foot"] + 0.2
    moon = V([12.5, -7.5, 11.0])
    def land(p, t):
        d = (V(p) - moon) / np.linalg.norm(V(p) - moon)
        return V(p) + d * t
    shapes = []
    r = np.random.default_rng(4)
    for i in range(9):
        u = c - 1.35 + 2.7 * (i + 0.5) / 9
        w = r.uniform(0.07, 0.22)
        shapes.append(([(u - w, Y0, foot), (u - w * 0.8, Y0, top_), (u + w, Y0, top_ - 0.2), (u + w, Y0, foot)], r.uniform(0.35, 1.0)))
    pts = np.concatenate([[land(p, 0), land(p, 5.6)] for s, _ in shapes for p in s])
    box = bounds(pts, 40)
    w, h = (box[2] - box[0]) // k, (box[3] - box[1]) // k
    total = np.zeros((h, w))
    from PIL import ImageDraw
    steps = 46
    for quad, strength in shapes:
        beam = np.zeros((h, w))
        for i in range(steps):
            t = i / steps
            im = Image.new("L", (w, h), 0)
            s = [(C.on_screen(land(p, 5.6 * t)) - box[:2]) / k for p in quad]
            ImageDraw.Draw(im).polygon([tuple(q) for q in s], fill=255)
            beam = beam + np.asarray(im, float) / 255 * (1 - t) ** 1.3 * min(1, t * 8 + 0.3)
        total += beam / steps * strength
    total = np.asarray(Image.fromarray((np.clip(total * 0.9, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)), float) / 255
    light = np.zeros((h, w, 4), np.uint8)
    light[..., :3] = [150, 190, 235]
    light[..., 3] = np.clip(total * 255 * 0.75 + np.random.default_rng(1).uniform(-0.5, 0.5, total.shape), 0, 255)
    Image.fromarray(light).save(os.path.join(C.OUT, "hall_rays.webp"), lossless=True, exact=True)
    sx, sy = C.on_screen((9.0, 2.05, 0))
    origins({"hall_rays": [int(round(sx)) - box[0], int(round(sy)) - box[1]]})


# ---------------------------------------------------------------- what the game needs to know

FOLDER = "res://assets/camp/sharp/"


def footprint(model, low=0.13, high=1.5, cell=0.2):
    """The ground a thing really takes up, as boxes: where it is higher than can be stepped over."""
    cells = set()
    for p, f, _, _, _, _ in model.parts:
        q = p[f]
        q = q[(q[..., 2].max(1) > low) & (q[..., 2].min(1) < high)]
        if not len(q):
            continue
        for u in np.linspace(0, 1, 7):
            for v in np.linspace(0, 1, 7):
                s = (q[:, 0] * (1 - u) + q[:, 1] * u) * (1 - v) + (q[:, 3] * (1 - u) + q[:, 2] * u) * v
                s = s[s[:, 2] > low]
                cells |= set(map(tuple, np.floor(s[:, :2] / cell).astype(int)))
    alone = {c for c in cells if not any((c[0] + a, c[1] + b) in cells for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b)}
    cells -= alone                                        # a single splinter stops nobody
    boxes, left = [], set(cells)
    while left:
        x, y = min(left, key=lambda c: (c[1], c[0]))
        w = 1
        while (x + w, y) in left:
            w += 1
        h = 1
        while all((x + i, y + h) in left for i in range(w)):
            h += 1
        left -= {(x + i, y + j) for i in range(w) for j in range(h)}
        boxes.append([x * cell, y * cell, (x + w) * cell, (y + h) * cell])
    return boxes, np.array(sorted(cells), float) * cell + cell / 2


def write_data(area, prefix, entries, placed):
    """Puts the entries in objects.json in place of all that begin with the prefix, and sets what stands in the area."""
    path = os.path.join(DATA, "objects.json")
    lines = [l for l in open(path).read().rstrip().split("\n")[1:-1] if not l.strip().startswith('"' + prefix)]
    lines[-1] = lines[-1].rstrip(",") + ","
    lines += ["\t%s: %s%s" % (json.dumps(k), json.dumps(v), "," if i < len(entries) - 1 else "") for i, (k, v) in enumerate(entries.items())]
    open(path, "w").write("{\n" + "\n".join(lines) + "\n}\n")
    path = os.path.join(DATA, "areas.json")
    text = open(path).read()
    start = text.index('"%s": {' % area)
    a = text.index('"objects": [', start)
    b = text.index("\n\t\t]", a)
    rows = ",\n".join('\t\t\t{"id": %s, "at": %s}' % (json.dumps(i), json.dumps([round(v, 3) for v in at])) for i, at in placed)
    open(path, "w").write(text[:a] + '"objects": [\n' + rows + text[b:])
    json.load(open(path)), json.load(open(os.path.join(DATA, "objects.json")))


def parts_named(name):
    found = [f for f in os.listdir(C.OUT) if f.endswith(".webp") and f.startswith(name + "_") and f[len(name) + 1:-5].isdigit()]
    return [{"image": FOLDER + f} for f in sorted(found, key=lambda f: int(f[len(name) + 1:-5]))]


def describe(t):
    """What objects.json says about one of the things."""
    near = lambda box: [round(float(v), 2) for v in box]
    e = {"image": FOLDER + t["name"] + ".webp"}
    x, y = t["at"]
    if t.get("lying"):                                    # can be walked over
        p = t["model"].points() - [x, y, 0]
        r = min(0.4, float(np.abs(p[:, :2]).max()))
        e["space"] = near([-r, -r, r, r])
    elif "solid" in t:
        e["space"], e["solid"] = near(t["space"]), [near(b) for b in t["solid"]]
        if t.get("low"):
            e["low"] = True
    else:
        boxes, cells = footprint(t["model"])
        cells = cells - [x, y]
        e["low"] = True
        e["space"] = near([*cells.min(0) - 0.1, *cells.max(0) + 0.1])
        e["solid"] = [near(V(b) - [x, y, x, y]) for b in boxes]
        mid = cells.mean(0)
        size, axes = np.linalg.eigh(np.cov((cells - mid).T))
        along = (cells - mid) @ axes[:, 1]
        if size[1] > 3 * size[0]:
            e["foot"] = near([*(mid + axes[:, 1] * along.min()), *(mid + axes[:, 1] * along.max())])
    if t.get("flame"):
        e["fire"] = {"image": "res://assets/camp/flame_torch.png", "scale": 1.7, "height": 1.02, "light": 5.0, "color": "#ff9448", "strength": 0.75}
    elif "light" in t:
        e["fire"] = {"height": float(t["light"][0]), "light": 3.2, "color": "#ff9a50", "strength": round(0.42 * t["light"][1], 2)}
    return e


def hall_data():
    W, L = X1 - X0, Y1 - Y0
    entries = {"hall_floor": {"flat": True, "space": [0, 0, W, L], "parts": parts_named("hall_floor")},
               "hall_wall_y": {"space": [-0.5, -0.5, 0, L], "solid": [[-0.5, -0.5, 0.28, L]], "parts": parts_named("hall_wall_y")},
               "hall_wall_x": {"space": [0, -0.5, W, 0], "solid": [[-0.5, -0.5, W, 0.30]], "parts": parts_named("hall_wall_x")}}
    placed = [(k, (X0, Y0)) for k in entries]
    for t in layout():
        entries[t["name"]] = describe(t)
        placed.append((t["name"], t["at"]))
    entries["hall_altar"]["fire"] = {"height": 1.6, "light": 5.5, "color": "#ffae70", "strength": 0.4}
    entries["hall_rays"] = {"image": FOLDER + "hall_rays.webp", "shine": True, "space": [-1, 0, 1, 1]}
    placed.append(("hall_rays", (9.0, 2.05)))
    write_data("cathedral_nave", "hall_", entries, placed)


def strewn(m):
    """Broken boards of the pews all over the floor, low enough to walk over."""
    r = np.random.default_rng(77)
    for i in range(46):
        x, y = r.uniform(2.9, 15.4), r.uniform(6.6, 31)
        if abs(x - 9) < 1.3 and r.random() < 0.7:
            continue
        loose_boards(m, (x, y), 1, 0.05, 1200 + i)


def show_only(made, name, solid):
    """The rest still gives light and shadow. The solid things, the walls, also hide what is behind or inside them."""
    for other, (them, _) in made.items():
        for o in them:
            o.is_holdout = other != name and name != "floor" and solid(other)
            o.visible_camera = other == name or o.is_holdout


def main():
    what, names = sys.argv[1], sys.argv[2:]
    if what == "data":
        return hall_data()
    if names == ["rays"]:
        return rays()
    made, things = build()
    import bpy
    spots = {t["name"]: t["at"] for t in things}
    if what == "preview":
        box = [int(v) for v in names[:4]] or [-1950, -420, 960, 1560]
        k = float(os.environ.get("SCALE", 0.6))
        if k < 1:
            bpy.context.scene.render.resolution_percentage = 100
            s = bpy.context.scene
            plain = s.render.resolution_percentage
            orig = bpy.ops.render.render
            C_shoot_small(box, k)
        else:
            a = S.shoot(box, int(k))
            Image.fromarray(finish(a)).save("/tmp/hall.png")
        return
    for name, (objects, model) in made.items():
        if names and name not in names:
            continue
        show_only(made, name, lambda other: other.startswith("wall"))
        if name == "floor":
            in_steps("hall_floor", model, (2, 2))
            continue
        box = bounds(model.points())
        a = S.shoot(box)
        image = finish(a, len(name))
        if name.startswith("wall"):
            print(name, pieces("hall_" + name, image, box, (2, 2), 256, 4000))
        else:
            image, left, top = S.crop(image, box)
            save(name, image, left, top, spots[name])
        print("made", name, flush=True)
    if not names:
        rays()


def C_shoot_small(box, k):
    import bpy
    s = bpy.context.scene
    S.shoot.__globals__["bpy"] = bpy
    plain = bpy.types.RenderSettings
    left, top, right, bottom = box
    w, h = right - left, bottom - top
    s.render.resolution_x, s.render.resolution_y = int(w * k), int(h * k)
    s.camera.data.ortho_scale = max(w, h) / 90.5097
    s.camera.data.clip_end = 500
    x, y = (left + right) / 2 / 64, (top + bottom) / 2 / 32
    gx, gy, d = (x + y) / 2, (y - x) / 2, 100
    s.camera.location = (gx + d * math.sin(math.radians(60)) / math.sqrt(2), -gy - d * math.sin(math.radians(60)) / math.sqrt(2), d * math.cos(math.radians(60)))
    s.render.filepath = "/tmp/hall_raw.png"
    bpy.ops.render.render(write_still=True)
    a = np.asarray(Image.open("/tmp/hall_raw.png").convert("RGBA"), float) / 255
    im = Image.fromarray(finish(a))
    back = Image.new("RGBA", im.size, (8, 8, 10, 255))
    back.alpha_composite(im)
    back.convert("RGB").save("/tmp/hall.png")


if __name__ == "__main__":
    main()
