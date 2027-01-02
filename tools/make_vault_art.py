"""Models and renders the Cathedral Cellar, after a picture Pelle sent: four cold rooms under the Main Hall.

Built and lit in the same way as the hall, with the parts of make_hall_art.py. The rooms are those of the area's map in
data/areas.json: walls rise on their far sides, and the near sides have only a low edge, so that nothing is hidden.

python make_vault_art.py preview [left top right bottom] | render [names ...] | data      as in make_hall_art.py
"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageFilter
import make_hall_art as H
import make_sharp_art as S
import make_camp_art as C
from make_camp_art import Model, V
from make_cellar_art import candle

AREA = json.load(open(os.path.join(H.DATA, "areas.json")))["cathedral_cellar"]
MAP = AREA["map"]
TALL = 2.55
# Colder and greyer than the hall.
for _n, _c in {"hallstone": ("#100f0e", "#3f3b36", "#77706a"), "halltrim": ("#161413", "#4d4842", "#887f74"), "hallfloor": ("#0a0b0c", "#2d2d2e", "#585859"),
               "hallbanner": ("#100303", "#3a0a0c", "#611517"), "thread": ("#2b2622", "#77695c", "#a59585")}.items():
    C.MATERIALS[_n] = _c + C.MATERIALS[_n][3:]
C.MATERIALS["hallfloor"] = C.MATERIALS["hallfloor"][:5] + (0.40,) + C.MATERIALS["hallfloor"][6:]
C.MATERIALS["chalk"] = ("#5a5048", "#a3968a", "#cfc3b6", (14, 14), 0.3, 0.9, 0, 0)

ROOMS = {"start": (28, 24, 40, 32), "west": (10, 22, 22, 34), "north": (6, 4, 22, 16), "altar": (28, 4, 40, 18)}


def open_at(x, y):
    return 0 <= y < len(MAP) and 0 <= x < len(MAP[0]) and MAP[y][x] == "."


def runs(dx, dy):
    """The straight edges of the floor towards (dx, dy), as (fixed, from, to)."""
    found = []
    wide, high = len(MAP[0]), len(MAP)
    for fixed in range(wide if dx else high):
        start = None
        for k in range((high if dx else wide) + 1):
            x, y = (fixed, k) if dx else (k, fixed)
            edge = open_at(x, y) and not open_at(x + dx, y + dy)
            if edge and start is None:
                start = k
            if not edge and start is not None:
                found.append((fixed + (1 if dx + dy > 0 else 0), start, k))
                start = None
    return found


# ---------------------------------------------------------------- walls

def wall(seed, length, arches=(), niches=(), thick_end=False, start=0.0):
    """A straight piece of wall with piers, in the hall's stone but whole: nobody has shot holes in the cellar."""
    m = Model(seed)
    rough = H.ragged(seed, 0, 0.05)
    holes = []
    for c in arches:
        H.blind_arch(m, c, 0.58, 1.25, 0.65, 0.2)
        holes.append(H.in_arch(c, 0.60, 0.0, 1.25, 0.67))
    for c in niches:
        H.blind_arch(m, c, 0.60, 1.55, 0.60, 0.3)
        holes.append(H.in_arch(c, 0.62, 0.0, 1.55, 0.62))
    H.masonry(m, length, lambda u: TALL + rough(u) * 0.3, lambda u, z: any(h(u, z) for h in holes), start=start)
    u = start                                            # the cap stones
    while u < length - 0.01:
        w = min(m.r.uniform(0.5, 0.85), length - u)
        if length - u - w < 0.25:
            w = length - u
        m.box((u + w / 2, -0.23, TALL + 0.07), (w - 0.016, 0.62, 0.17), "halltrim", (m.r.normal(0, 0.6), m.r.normal(0, 0.6), 0), jitter=0.012, tone=m.r.uniform(0.7, 1.05), bevel=0.03)
        u += w
    for c in np.arange(0, length + 0.1, 2.0):            # piers, where there is no arch in the way
        if all(abs(c - a) > 0.95 for a in list(arches) + list(niches)) and 0.2 < c < length - 0.2:
            H.pier(m, c, TALL - 0.25, 0.36, 0.16)
    if thick_end:
        c, z = length - 0.22, 0.0
        while z < TALL + 0.1:
            h = min(m.r.uniform(0.26, 0.36), TALL + 0.12 - z)
            m.box((c, -0.18, z + h / 2), (0.62, 0.78, max(h, 0.05) - 0.014), "hallstone", (0, 0, m.r.normal(0, 0.5)), jitter=0.010, tone=m.r.uniform(0.7, 1.0), bevel=0.035)
            z += h
        m.box((c, -0.18, TALL + 0.2), (0.76, 0.90, 0.18), "halltrim", jitter=0.014, tone=1.0, bevel=0.04)
    for k in m.r.uniform(0.3, max(0.4, length - 0.3), int(length * 0.8)):
        H.heap(m, (k, 0.24), 5, 0.22, (0.02, 0.07))
    return m


def all_walls():
    """{name: (model, spot, space)}"""
    found = {}
    n = 0
    for axis, (dx, dy) in (("y", (-1, 0)), ("x", (0, -1))):
        for fixed, a, b in runs(dx, dy):
            n += 1
            # two walls that meet must not share the stones of the corner
            first, length = 0.0, b - a
            if axis == "y" and any(y == a and x0 == fixed for y, x0, _ in runs(0, -1)):
                first = -0.5
            if axis == "x" and any(x == b and y1 == fixed for x, _, y1 in runs(-1, 0)):
                length -= 0.5
            r = np.random.default_rng(1300 + n)
            arches, niches = [], []
            for c in np.arange(1.0, length - 0.5, 2.0):
                if axis == "x" and fixed == 4 and a == 28:    # behind the altar: banner in the middle, the saints beside it
                    if c in (3.0, 9.0):
                        niches.append(c)
                elif length > 5 and int(c) % 4 == 1 and not (axis == "x" and fixed == 24):
                    arches.append(c)
            # does the wall end free, or against another one
            far_end = not (open_at(fixed - 1, b) if axis == "y" else open_at(b, fixed - 1)) and not (open_at(fixed, b) if axis == "y" else open_at(b, fixed))
            m = wall(1300 + n, length, arches, niches, far_end, first)
            if axis == "x" and fixed == 4 and a == 28:
                cloth(m, 6.0)
            one = Model(1)
            H.put(one, m.swapped() if axis == "y" else m, (fixed, a, 0) if axis == "y" else (a, fixed, 0))
            space = [-0.5, first, 0, length] if axis == "y" else [0, -0.5, length, 0]
            found["vault_wall_%s%d" % (axis, n)] = (one, (fixed, a) if axis == "y" else (a, fixed), space)
    return found


def cloth(m, c):
    """The dark banner of whoever prays here, with their sign."""
    top, drop, wide = 2.45, 2.25, 1.55
    r = np.random.default_rng(8)
    rag = np.abs(np.cumsum(r.normal(0, 0.05, 60)))
    def at(u, v, lift=0.0):
        fold = 0.035 * np.sin(u * 19 + v) * (0.4 + 0.6 * v)
        return np.stack([c + (u - 0.5) * wide, 0.15 + fold + lift, top - v * (drop - 0.12 - 0.5 * np.minimum(np.interp(u, np.linspace(0, 1, 60), rag), 0.6))], -1)
    m.sheet(at, 90, 60, "hallbanner", lambda u, v: C.dirty(91, 0.5)(u, v) * (0.85 + 0.25 * np.sin(u * 19 + v + 1.2)), (wide, drop))
    line = lambda fn, n=24: m.path([at(*fn(t), 0.02) for t in np.linspace(0, 1, n)], [0.020] * n, "thread", 5, 0.95)
    ratio = wide / drop
    line(lambda t: (V(0.5), V(0.10 + 0.72 * t)))
    for s in (-1, 1):
        line(lambda t: (V(0.5 + s * 0.14 * t), V(0.82 - 0.09 * t)), 6)
        line(lambda t: (V(0.5 + s * 0.10 * t), V(0.10 + 0.07 * t)), 6)
    line(lambda t: (V(0.24 + 0.52 * t), V(0.36)))
    for q in (0.19, 0.12):
        line(lambda t: (V(0.5 + q * math.cos(t * 6.2832)), V(0.36 + q * ratio * math.sin(t * 6.2832))), 36)
    for a in (0.7, 2.44, 3.84, 5.58):
        line(lambda t: (V(0.5 + (0.19 + 0.09 * t) * math.cos(a)), V(0.36 + (0.19 + 0.09 * t) * ratio * math.sin(a))), 6)
    m.log((c - wide / 2 - 0.1, 0.15, top + 0.02), (c + wide / 2 + 0.1, 0.15, top + 0.02), 0.026, mat="iron", sides=6, wobble=0.02)


# ---------------------------------------------------------------- the floor

PUDDLES = ((18.2, 29.4, 0.75, 1.6, 0.4), (13.2, 32.2, 0.5, 1.5, 1.2), (20.2, 24.3, 0.35, 1.3, 0.2), (17.4, 12.0, 0.8, 1.5, 0.6), (11.0, 14.3, 0.45, 1.6, 1.0), (8.0, 9.6, 0.4, 1.3, 2.0), (25.3, 10.9, 0.4, 1.8, 0.1),
           (15.6, 20.2, 0.35, 1.8, 1.5), (30.4, 29.6, 0.45, 1.5, 0.3), (36.6, 15.6, 0.6, 1.6, 0.5), (25.0, 29.5, 0.35, 1.8, 0.0))


# darker and greyer than the hall. Water and blood lie low between the stones, so the highest ones stick up
C.MATERIALS["blood"] = ("#080101", "#220304", "#4a0808", (8, 8), 0.1, 0.85, 0, 0)
C.MATERIALS["pool"] = ("#05070a", "#0c1116", "#141b22", (4, 4), 0.1, 0.35, 0, 0)
C.MATERIALS["hallfloor"] = ("#15171a", "#3b3e42", "#6a6d70", *C.MATERIALS["hallfloor"][3:])


def floor():
    m = Model(1401)
    r = m.r
    bump = C.noise2(256, 9, 31)
    at = lambda x, y: bump[int(x * 8) % 256, int(y * 8) % 256]
    for y, row in enumerate(MAP):
        for x, ch in enumerate(row):
            if ch == ".":
                m.add([(x - 0.4, y - 0.4, -0.05), (x + 1, y - 0.4, -0.05), (x + 1, y + 1, -0.05), (x - 0.4, y + 1, -0.05)], [[0, 1, 2, 3]], "grout", None, 1.0, False)
    # uneven rows of flagstones, cut off where the floor ends. Every edge lies on a whole tile.
    for y in range(len(MAP)):
        x = 0
        while x < len(MAP[0]):
            if not open_at(x, y):
                x += 1
                continue
            end = x
            while open_at(end, y):
                end += 1
            split = r.uniform(0.42, 0.58)
            for y0, y1 in ((y, y + split), (y + split, y + 1)):
                u = x - 0.4                               # on into the niches of the walls
                while u < end - 0.01:
                    w = min(r.uniform(0.42, 0.95), end - u)
                    if end - u - w < 0.25:
                        w = end - u
                    cx, cy, h = u + w / 2, (y0 + y1) / 2, y1 - y0
                    if r.random() < 0.012:
                        H.heap(m, (cx, cy), 6, 0.2, (0.03, 0.07), "hallfloor", -0.05)
                    else:
                        m.box((cx, cy, -0.045 - 0.010 * r.random() - 0.008 * max(0, at(cx, cy))), (w - 0.018, h - 0.018, 0.09), "hallfloor", (r.normal(0, 0.45), r.normal(0, 0.45), 0), jitter=0.006,
                              tone=r.uniform(0.66, 1.06) * (1 + 0.1 * at(cx, cy)), bevel=0.016)
                    u += w
            x = end
    for fixed, a, b in runs(0, -1):
        for u in np.arange(a, b, 0.7):
            w = min(0.7, b - u)
            m.box((u + w / 2, fixed - 0.21, -0.05), (w - 0.018, 0.40, 0.09), "hallfloor", jitter=0.006, tone=r.uniform(0.66, 1.0), bevel=0.016)
    # the low edge on the near sides
    for axis, (dx, dy) in (("y", (1, 0)), ("x", (0, 1))):
        for fixed, a, b in runs(dx, dy):
            for row in range(4):
                u = float(a) - (0 if row else 0.0)
                far = b + 0.3
                while u < far - 0.01:
                    w = min(r.uniform(0.45, 0.85), far - u)
                    if far - u - w < 0.25:
                        w = far - u
                    out = r.uniform(-0.012, 0.018)
                    z, high, deep = (0.045, 0.17, 0.32) if row == 0 else (-0.14 - (row - 1) * 0.2, 0.19, 0.28)
                    c, s = (fixed + 0.15 + out, u + w / 2, z), (deep, w - 0.016, high)
                    if axis == "x":
                        c, s = (c[1], c[0], z), (s[1], s[0], high)
                    m.box(c, s, "halltrim" if row == 0 else "hallstone", (r.normal(0, 0.5), r.normal(0, 0.5), 0), jitter=0.010, tone=r.uniform(0.7, 1.0) * (1 if row == 0 else 0.85 - 0.16 * row), bevel=0.028)
                    u += w
    for x, y, size, stretch, turn in PUDDLES:
        H.splash(m, x, y, size, -0.011, "pool", 9, stretch, turn)
    circle(m, 34.0, 10.6, 2.75)
    for x, y, size, stretch, turn, n in ((34.2, 8.3, 0.46, 1.9, 1.4, 34), (33.6, 10.3, 0.48, 2.5, 1.9, 38), (32.4, 12.9, 0.44, 2.7, 2.1, 38), (31.0, 15.2, 0.42, 2.2, 2.2, 40), (35.2, 11.4, 0.20, 1.5, 0.5, 20),
                                         (26.2, 30.2, 0.3, 2.0, 0.1, 24), (16.2, 26.9, 0.25, 1.6, 0.9, 20), (24.3, 9.3, 0.25, 1.9, 0.2, 18)):
        H.splash(m, x, y, size, -0.001, "blood", n, stretch, turn)
    grate(m, 13.0, 10.0)
    spots = [(x + r.random(), y + r.random()) for y in range(len(MAP)) for x in range(len(MAP[0])) if open_at(x, y) for _ in range(4)]
    for x, y in spots:
        if r.random() < 0.7:
            s = 0.010 + 0.05 * r.random() ** 4
            m.stone((x, y, s * 0.3), (s, s * 0.8, s * 0.6), "hallstone", tone=r.uniform(0.5, 1.0))
        elif r.random() < 0.3:
            a, l = r.uniform(0, 6.3), r.uniform(0.05, 0.18)
            m.log((x, y, 0.02), (x + math.cos(a) * l, y + math.sin(a) * l, 0.02), 0.011, 0.009, "bone" if r.random() < 0.5 else "hallwood", sides=5, ends=None, tone=0.8)
    for x, y in ((11.0, 23.1), (21.0, 33.1), (7.0, 14.8), (20.9, 4.9), (29.1, 17.0), (39.2, 4.9), (39.1, 31.1), (28.9, 24.9), (14.7, 17.4), (23.0, 8.5)):
        H.heap(m, (x, y), 16, 0.5, (0.03, 0.10))
    return m


def circle(m, x, y, size):
    """Rings and a star, scratched and painted on the floor. Worn away here and there."""
    r = np.random.default_rng(17)
    def stroke(points, w=0.022):
        for a, b in zip(points, points[1:]):
            if r.random() < 0.91:
                d = V(b) - V(a)
                s = V([-d[1], d[0]]) / max(np.hypot(*d), 1e-6) * w * 1.7 * r.uniform(0.7, 1.25)
                m.add([(*(V(a) - s), 0.011), (*(V(b) - s), 0.011), (*(V(b) + s), 0.011), (*(V(a) + s), 0.011)], [[0, 1, 2, 3]], "chalk", None, r.uniform(0.6, 1.0), False)
    ring = lambda cx, cy, q, n: [(cx + math.cos(t) * q, cy + math.sin(t) * q) for t in np.linspace(0, 2 * np.pi, n)]
    for q, w in ((1.0, 0.030), (0.94, 0.014), (0.76, 0.020)):
        stroke(ring(x, y, size * q, 130), w)
    for points, skip in ((7, 3), (7, 2)):
        for i in range(points):
            a, b = (i * 2 * math.pi / points - 0.78 for i in (i, i + skip))
            p, q = V([x + math.cos(a) * size * 0.76, y + math.sin(a) * size * 0.76]), V([x + math.cos(b) * size * 0.76, y + math.sin(b) * size * 0.76])
            stroke([p + (q - p) * t for t in np.linspace(0, 1, 34)], 0.018 if skip == 3 else 0.010)
    for i in range(7):
        a = (i + 0.5) * 2 * math.pi / 7 - 0.78
        stroke(ring(x + math.cos(a) * size * 0.60, y + math.sin(a) * size * 0.60, size * 0.10, 26), 0.012)
    for i in range(28):                                   # signs between the rings
        a = i * 2 * math.pi / 28
        p = V([x + math.cos(a) * size * 0.85, y + math.sin(a) * size * 0.85])
        for _ in range(3):
            d, e = r.normal(0, 0.055, 2), r.normal(0, 0.055, 2)
            stroke([p + d, p + e], 0.011)


def grate(m, x, y):
    """An iron drain in the floor."""
    m.box((x, y, 0.004), (1.5, 1.5, 0.02), "dark", jitter=0, tone=1.0, bevel=0)
    for s in (-1, 1):
        m.box((x + s * 0.76, y, 0.02), (0.16, 1.68, 0.07), "halltrim", jitter=0.006, tone=0.9, bevel=0.02)
        m.box((x, y + s * 0.76, 0.02), (1.36, 0.16, 0.07), "halltrim", jitter=0.006, tone=0.9, bevel=0.02)
    for i in range(9):
        o = -0.6 + i * 0.15
        m.box((x + o, y, 0.030), (0.045, 1.38, 0.03), "iron", jitter=0.002, tone=0.9, bevel=0.006)
        if i % 2 == 0:
            m.box((x, y + o, 0.036), (1.38, 0.045, 0.03), "iron", jitter=0.002, tone=1.0, bevel=0.006)


# ---------------------------------------------------------------- things

def pillar(seed):
    """A square pillar with a chamfered shaft."""
    m = Model(seed)
    r = m.r
    m.box((0, 0, 0.12), (0.86, 0.86, 0.24), "halltrim", jitter=0.012, tone=0.85, bevel=0.035)
    m.box((0, 0, 0.30), (0.70, 0.70, 0.14), "halltrim", jitter=0.010, tone=1.0, bevel=0.045)
    z = 0.37
    while z < 2.25:
        h = min(r.uniform(0.34, 0.5), 2.27 - z)
        m.box((0, 0, z + h / 2), (0.50, 0.50, h - 0.012), "hallstone", (0, 0, r.normal(0, 0.5)), jitter=0.008, tone=r.uniform(0.75, 1.1), bevel=0.05)
        z += h
    m.box((0, 0, 2.32), (0.62, 0.62, 0.10), "halltrim", jitter=0.008, tone=0.9, bevel=0.035)
    m.box((0, 0, 2.44), (0.80, 0.80, 0.16), "halltrim", jitter=0.012, tone=1.05, bevel=0.035)
    for _ in range(9):
        a, d, s = r.uniform(0, 6.3), r.uniform(0.48, 0.62), r.uniform(0.02, 0.06)
        m.stone((math.cos(a) * d, math.sin(a) * d, s * 0.4), (s * 1.2, s, s * 0.7), "hallstone")
    return m


def stairs():
    """Worn steps up to the hall, against the wall, rising towards -y."""
    m = Model(1501)
    r = m.r
    for i in range(9):
        h = 0.2 * (i + 1)
        for a, b in ((-0.72, r.uniform(-0.2, 0.1)), (None, 0.72)):
            a = last if a is None else a
            last = b
            m.box(((a + b) / 2, 0.80 - i * 0.205, h / 2), (b - a - 0.012, 0.26, h), "halltrim", (0, 0, r.normal(0, 0.4)), jitter=0.010, tone=r.uniform(0.7, 1.0), bevel=0.028)
    for s in (-1, 1):
        for i in range(5):
            h = 0.34 + 0.40 * i
            m.box((s * 0.86, 0.72 - i * 0.37, h / 2), (0.26, 0.36, h), "hallstone", (0, 0, r.normal(0, 0.5)), jitter=0.012, tone=r.uniform(0.7, 1.0), bevel=0.03)
            m.box((s * 0.86, 0.72 - i * 0.37, h + 0.04), (0.32, 0.38, 0.09), "halltrim", jitter=0.010, tone=1.0, bevel=0.028)
    return m


def sconce():
    """A torch in an iron ring, on a wall that faces +y."""
    m = Model(1511)
    m.box((0, 0.02, 1.40), (0.13, 0.05, 0.34), "iron", jitter=0.003, tone=1.0)
    m.path([(0, 0.03, 1.30), (0, 0.15, 1.32), (0, 0.21, 1.42)], [0.018] * 3, "iron", 6)
    m.ring((0, 0.21, 1.45), (0, 0.12, 1), 0.055, 0.014, "iron", n=14)
    m.log((0, 0.15, 1.16), (0, 0.235, 1.62), 0.026, 0.036, "hallwood", sides=8)
    for _ in range(14):
        m.stone((m.r.normal(0, 0.022), 0.24 + m.r.normal(0, 0.022), 1.63 + m.r.uniform(0, 0.07)), 0.026, "ember" if m.r.random() < 0.6 else "char")
    return m


def stand():
    """A tall iron stand with one thick candle."""
    m = Model(1521)
    for i in range(4):
        a = i * 1.571 + 0.78
        m.path([(math.cos(a) * 0.24, math.sin(a) * 0.24, 0.02), (math.cos(a) * 0.12, math.sin(a) * 0.12, 0.10), (0, 0, 0.22)], [0.026] * 3, "iron", 6)
    m.log((0, 0, 0.14), (0, 0, 1.30), 0.030, mat="iron", sides=8, wobble=0)
    for z in (0.30, 0.72, 1.12):
        m.stone((0, 0, z), (0.055, 0.055, 0.045), "iron", rough=0.02)
    m.lathe((0, 0, 1.28), [(0, 0), (0.05, 0.02), (0.13, 0.08), (0.135, 0.12), (0, 0.10)], "iron", 14)
    H.wax(m, [(0, 0, 1.37)], 7, 1.0)
    return m


def barrel(m, x, y, z=0.0, h=0.78, q=0.27, turn=0.0):
    r = m.r
    n = 14
    for i in range(n):
        a = i / n * 2 * np.pi + turn
        zs = np.linspace(0, h, 7)
        rad = q * (0.84 + 0.16 * np.sin(np.pi * zs / h))
        w = np.pi / n * 0.95
        p = V([[(x + math.cos(a + s * w) * k, y + math.sin(a + s * w) * k, z + zz) for s in (-1, 1)] for zz, k in zip(zs, rad)]).reshape(-1, 3)
        m.add(p, [[2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2] for j in range(6)], "hallwood", np.stack([np.tile([0, 0.1], 7) + r.uniform(0, 9), np.repeat(zs, 2)], 1), r.uniform(0.6, 1.0), False)
    m.lathe((x, y, z + h - 0.05), [(0, 0), (q * 0.84, 0)], "hallwood", 16, 0, 0.7)
    for zz in (0.10, 0.26, h - 0.26, h - 0.10):
        m.ring((x, y, z + zz), (0, 0, 1), q * (0.845 + 0.16 * math.sin(math.pi * zz / h)), 0.014, "iron", n=24, tone=0.9)


def cage():
    """An iron cage hung from a chain, with what is left of its guest."""
    m = Model(1531)
    z0, q = 0.16, 0.34
    for z in (z0, z0 + 0.42, z0 + 0.84):
        m.ring((0, 0, z), (0, 0, 1), q, 0.022, "iron", n=28)
    m.lathe((0, 0, z0), [(0, -0.01), (q, -0.01), (q, 0.01), (0, 0.01)], "iron", 20, 0, 0.7)
    for i in range(12):
        a = i / 12 * 2 * np.pi
        c, s = math.cos(a), math.sin(a)
        m.path([(c * q, s * q, z0), (c * q, s * q, z0 + 0.86), (c * q * 0.72, s * q * 0.72, z0 + 1.08), (c * 0.05, s * 0.05, z0 + 1.20)], [0.014] * 4, "iron", 6)
    m.ring((0, 0, z0 + 1.27), (1, 0, 0), 0.06, 0.016, "iron", n=14)
    for i in range(22):                                   # up into the dark
        m.ring((0, 0, z0 + 1.35 + i * 0.075), (1, 0, 0) if i % 2 else (0, 1, 0), 0.036, 0.010, "iron", n=10, tone=1.0 - 0.02 * i)
    H.skull(m, (0.05, 0.08, z0), (-30, 0, 0))
    for i in range(7):
        a = m.r.uniform(0, 6.3)
        m.log((math.cos(a) * 0.2, math.sin(a) * 0.2, z0 + 0.03 + i * 0.01), (-math.cos(a + 0.4) * 0.2, -math.sin(a + 0.4) * 0.2, z0 + 0.04), 0.016, mat="bone", sides=6, ends=None)
    return m


def blood_altar():
    """A slab on two steps, used for something it was not made for. It faces +y."""
    m = Model(1541)
    r = m.r
    for i, (w, d) in enumerate(((3.5, 2.3), (2.95, 1.75))):
        z = 0.15 * i
        x = -w / 2
        while x < w / 2 - 0.01:
            k = min(r.uniform(0.55, 0.95), w / 2 - x)
            if w / 2 - x - k < 0.25:
                k = w / 2 - x
            for y in (-d / 4, d / 4):
                m.box((x + k / 2, y, z + 0.075), (k - 0.016, d / 2 - 0.016, 0.15), "halltrim", (r.normal(0, 0.4), r.normal(0, 0.4), 0), jitter=0.010, tone=r.uniform(0.7, 1.0), bevel=0.028)
            x += k
    for x in (-0.66, 0, 0.66):
        m.box((x, 0, 0.30 + 0.32), (0.65, 0.82, 0.64), "halltrim", jitter=0.010, tone=r.uniform(0.8, 1.0), bevel=0.025)
        m.box((x, 0.41, 0.62), (0.42, 0.04, 0.38), "hallstone", jitter=0.004, tone=0.8, bevel=0.01)
    m.box((0, 0, 1.00), (2.26, 1.06, 0.13), "halltrim", (0, 0, 0.5), jitter=0.014, tone=1.15, bevel=0.035)
    top = 1.067
    H.splash(m, 0.1, 0.1, 0.30, top + 0.004, "blood", 24, 1.9, 0.1)
    for x, l, w in ((0.35, 0.50, 0.05), (0.22, 0.72, 0.07), (0.05, 0.34, 0.05), (-0.16, 0.62, 0.045), (0.50, 0.26, 0.04), (-0.32, 0.22, 0.04)):      # running down the front
        m.sheet(lambda u, v: np.stack([x + (u - 0.5) * w * 2 * (1 - 0.5 * v), 0.539 - 0.10 * np.clip((v * l - 0.13) * 20, 0, 1), top + 0.002 - v * l], -1), 4, 30, "blood", 1.1)
    H.splash(m, 0.25, 0.80, 0.22, 0.306, "blood", 22, 1.8, 0.2)
    H.splash(m, 0.15, 1.02, 0.14, 0.158, "blood", 14, 2.0, 0.1)
    H.wax(m, [(-0.72, -0.05, top), (-0.58, 0.14, top), (-0.86, 0.12, top), (-0.92, -0.22, top)], 21)
    m.lathe((0.74, -0.08, top), [(0, 0), (0.10, 0), (0.085, 0.02), (0.022, 0.05), (0.020, 0.16), (0.05, 0.19), (0.10, 0.24), (0.115, 0.36), (0.10, 0.36), (0.08, 0.26), (0, 0.24)], "gold", 20, 0, 0.9)
    m.lathe((0.74, -0.08, top + 0.315), [(0, 0), (0.10, 0)], "blood", 16, 0, 1.0)
    H.skull(m, (0.34, -0.30, top), (20, 0, 0))
    return m


def layout():
    things = []

    def add(name, model, at, turn=(0, 0, 0), lamp=None, **about):
        m = Model(1)
        H.put(m, model, (at[0], at[1], 0), turn)
        things.append(dict(name=name, model=m, at=(float(at[0]), float(at[1])), **about))
        if lamp:
            things[-1]["light"] = lamp
        return things[-1]["model"]
    box = lambda q: dict(solid=[[-q, -q, q, q]], space=[-q, -q, q, q])
    for i, (x, y) in enumerate(((13, 25), (19, 25), (13, 31), (19, 31), (9, 7), (13, 7), (17, 7), (9, 13), (13, 13), (17, 13), (30, 15.6), (38.4, 15.6))):
        add("vault_pillar%d" % (i + 1), pillar(1600 + i), (x, y), **box(0.42))
    add("vault_stairs", stairs(), (35, 25.0), solid=[[-0.99, -0.95, 0.99, 0.93]], space=[-0.99, -0.95, 0.99, 0.93])
    add("vault_altar", blood_altar(), (34, 6.4), solid=[[-1.75, -1.15, 1.75, 1.15]], space=[-1.75, -1.15, 1.75, 1.15], lamp=(1.3, 1.0))
    H.LAMPS.append((33.2, 6.5, 1.55, 1.2, "candle"))
    add("vault_cage", cage(), (16.2, 29.6), **box(0.34))
    for i, x in enumerate((31.0, 37.0)):
        add("vault_saint%d" % (i + 1), H.saint(), (x, 4.05), solid=[[-0.5, -0.4, 0.5, 0.44]], space=[-0.5, -0.4, 0.5, 0.44])
    for i, (x, y) in enumerate(((31.4, 7.6), (36.7, 7.6), (30.2, 11.6), (37.9, 12.4))):
        add("vault_stand%d" % (i + 1), stand(), (x, y), lamp=(1.55, 1.5), low=True, **box(0.2))
        H.LAMPS.append((x, y, 1.6, 1.7, "candle"))
    # torches on walls: (x, y, whether the wall faces +x)
    for i, (x, y, side) in enumerate(((32.4, 24, False), (38.0, 24, False), (30, 31.0, True), (10, 28.0, True), (13.0, 22, False), (20.0, 22, False), (10, 32.8, True), (6, 8.0, True), (6, 14.0, True), (10.0, 4, False), (17.0, 4, False),
                                      (14, 19.0, True), (25.0, 8, False), (25.0, 26, False), (28, 6.0, True), (28, 16.0, True), (39.2, 4, False))):
        if not open_at(int(x), int(y)):
            raise SystemExit("torch %d is not in a room" % i)
        add("vault_torch%d" % (i + 1), sconce(), (x, y), (-90, 0, 0) if side else (0, 0, 0), wall=True, side=side)
        H.LAMPS.append((x + 0.34, y, 1.72, 1.9, "fire") if side else (x, y + 0.34, 1.72, 1.9, "fire"))
    for i, (x, y, three) in enumerate(((11.0, 33.0, True), (7.0, 15.1, True), (21.0, 5.0, False), (39.0, 25.0, True))):
        m = Model(1700 + i)
        barrel(m, 0, 0, turn=0.1)
        barrel(m, 0.60 if x < 30 else -0.60, 0.12, h=0.72, turn=0.4)
        if three:
            barrel(m, 0.22 if x < 30 else -0.22, -0.56 if y > 20 and x < 30 else 0.58, h=0.80, turn=0.7)
        add("vault_barrels%d" % (i + 1), m, (x, y), low_=True)
    for i, (x, y, t) in enumerate(((24.2, 28.2, 70), (11.8, 26.6, 200), (15.4, 18.6, 15), (19.6, 9.6, 120), (36.9, 13.9, 220), (29.6, 9.2, 340))):
        add("vault_bones%d" % (i + 1), H.skeleton(1710 + i), (x, y), (t, 0, 0), lying=True)
    for i, (x, y) in enumerate(((20.6, 26.4), (8.0, 9.0), (38.9, 9.2), (32.0, 30.9), (28.8, 13.4))):
        m = Model(1720 + i)
        for a, d, z in ((0, 0, 0), (1, 0.19, 0), (2.3, 0.2, 0), (3.6, 0.19, 0), (4.9, 0.2, 0), (0.6, 0.09, 0.15), (3.4, 0.08, 0.15)):
            H.skull(m, (math.cos(a) * d, math.sin(a) * d, z), (m.r.uniform(-60, 60), 0, m.r.uniform(-10, 10)))
        for _ in range(9):
            a, b = m.r.uniform(0, 6.3, 2)
            p = V([math.cos(a) * 0.34, math.sin(a) * 0.34, 0.025])
            m.log(p, p + [math.cos(b) * 0.24, math.sin(b) * 0.24, 0], 0.018, mat="bone", sides=6, ends=None)
        add("vault_skulls%d" % (i + 1), m, (x, y), lying=True)
    for i, (x, y) in enumerate(((28.9, 4.9), (32.1, 4.7), (35.9, 4.8), (39.3, 16.6), (21.1, 23.1), (12.9, 16.0))):
        m = Model(1730 + i)
        H.wax(m, H.cluster(1730 + i, 5, 0.17), 1730 + i, 1.1)
        add("vault_candles%d" % (i + 1), m, (x, y), lying=True, lamp=(0.45, 0.9))
        H.LAMPS.append((x, y, 0.45, 0.9, "candle"))
    return things


def scene():
    """The hall's light without its moon: colder, darker, and a shaft of daylight on the altar."""
    import bpy
    from mathutils import Vector
    os.environ.setdefault("SKY", "0.36")
    os.environ.setdefault("SUN", "1.15")
    os.environ.setdefault("FIRE", "3.0")
    s = H.scene()
    for o in list(bpy.data.objects):
        if o.name.startswith(("moon", "win")):
            bpy.data.objects.remove(o)
    def spot(name, at, to, energy, size):
        l = bpy.data.lights.new(name, "SPOT")
        l.energy, l.color, l.spot_size, l.spot_blend, l.shadow_soft_size = energy, (0.66, 0.80, 1.0), math.radians(size), 0.9, 0.3
        o = bpy.data.objects.new(name, l)
        o.location = (at[0], -at[1], at[2])
        o.rotation_euler = Vector((to[0] - at[0], at[1] - to[1], to[2] - at[2])).to_track_quat("-Z", "Y").to_euler()
        s.collection.objects.link(o)
    spot("shaft", (33.0, 3.0, 9.0), (34.0, 7.6, 0.6), 9000, 30)
    spot("wet1", (20.0, 25.0, 9.0), (17.4, 29.2, 0), 6500, 34)
    spot("wet2", (19.5, 7.5, 9.0), (16.9, 11.6, 0), 6500, 34)
    return s


def rays():
    """Daylight from a crack far above the altar, in the picture's half size."""
    a, b = V([32.6, 4.2, 4.6]), V([34.1, 7.4, 0.5])
    box = H.bounds(V([a, b]), 150)
    w, h = (box[2] - box[0]) // 2, (box[3] - box[1]) // 2
    yy, xx = np.mgrid[0:h, 0:w] * 2.0 + 1
    p, q = C.on_screen(a) - box[:2], C.on_screen(b) - box[:2]
    d = q - p
    long = np.hypot(*d)
    d = d / long
    t = ((xx - p[0]) * d[0] + (yy - p[1]) * d[1]) / long
    side = (xx - p[0]) * -d[1] + (yy - p[1]) * d[0]
    wide = 12 + 88 * np.clip(t, 0, 1.3)
    k = side / wide
    r = np.random.default_rng(3)
    streaks = 0.75 + 0.25 * np.interp(k, np.linspace(-1.5, 1.5, 24), r.uniform(-1, 1, 24))
    fade = np.clip(t / 0.08, 0, 1) * np.clip((1.12 - t) / 0.75, 0, 1)
    light = np.exp(-(k / 0.62) ** 4) * streaks * fade * 0.34
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = [160, 185, 215]
    out[..., 3] = np.clip(light * 255 + r.uniform(-0.5, 0.5, light.shape), 0, 255)
    Image.fromarray(out).filter(ImageFilter.GaussianBlur(2)).save(os.path.join(C.OUT, "vault_rays.webp"), lossless=True, exact=True)
    sx, sy = C.on_screen((34.0, 4.0, 0))
    H.origins({"vault_rays": [int(round(sx)) - box[0], int(round(sy)) - box[1]]})


def build():
    things = layout()
    scene()
    made = {n: (C.to_blender(m, n), m) for n, (m, _, _) in all_walls().items()}
    f = floor()
    made["floor"] = (C.to_blender(f, "floor"), f)
    for t in things:
        made[t["name"]] = (C.to_blender(t["model"], t["name"]), t["model"])
    H.quicker()
    return made, things


def data():
    wide, high = len(MAP[0]), len(MAP)
    entries = {"vault_floor": {"flat": True, "space": [0, 0, wide, high], "parts": H.parts_named("vault_floor")}}
    placed = [("vault_floor", (0, 0))]
    for name, (_, spot, space) in all_walls().items():
        solid = [space[0], space[1], space[2] + (0.2 if name[11] == "y" else 0), space[3] + (0.2 if name[11] == "x" else 0)]
        entries[name] = {"space": space, "solid": [solid], "parts": H.parts_named(name)}
        placed.append((name, spot))
    for t in layout():
        if t.get("wall"):                                # a torch hangs in front of its wall, and stops nobody
            e = {"image": H.FOLDER + t["name"] + ".webp", "space": [0, -0.2, 0.3, 0.2] if t["side"] else [-0.2, 0, 0.2, 0.3],
                 "fire": {"image": "res://assets/camp/flame_torch.png", "scale": 0.75, "sparks": False, "height": 1.60, "light": 3.6, "color": "#ff9a54", "strength": 0.55}}
            if t["side"]:
                e["fire"]["offset"] = [0.24, 0]
            else:
                e["fire"]["offset"] = [0, 0.24]
        else:
            e = H.describe(t)
        entries[t["name"]] = e
        placed.append((t["name"], t["at"]))
    entries["vault_rays"] = {"image": H.FOLDER + "vault_rays.webp", "shine": True, "space": [-1, 0, 1, 1]}
    placed.append(("vault_rays", (34.0, 4.0)))
    H.write_data("cathedral_cellar", "vault_", entries, placed)


def main():
    what, names = sys.argv[1], sys.argv[2:]
    if what == "data":
        return data()
    if names == ["rays"]:
        return rays()
    made, things = build()
    if what == "preview":
        return H.C_shoot_small([int(v) for v in names[:4]] or [-1600, 250, 2200, 2400], float(os.environ.get("SCALE", 0.42)))
    spots = {t["name"]: t["at"] for t in things}
    edges = all_walls()
    for name, (objects, model) in made.items():
        if names and not any(name.startswith(n) for n in names):
            continue
        H.show_only(made, name, lambda other: other in edges)
        if name == "floor":
            H.in_steps("vault_floor", model, (0, 0))
            continue
        box = H.bounds(model.points())
        image = H.finish(S.shoot(box), len(name))
        if name in edges:
            H.pieces(name, image, box, edges[name][1], 320, 4000)
        else:
            image, left, top = S.crop(image, box)
            H.save(name, image, left, top, spots[name])
        print("made", name, flush=True)
    if not names:
        rays()


if __name__ == "__main__":
    main()
