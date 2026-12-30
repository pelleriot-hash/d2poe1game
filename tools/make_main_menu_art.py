"""Models, renders and paints the background of the main menu: assets/main_menu/background.jpg.

A ruined abbey on a crag above a graveyard, under a veiled moon. The middle is kept calm for the menu.

Needs Python with bpy (Blender), numpy, scipy and Pillow.
Run: python make_main_menu_art.py [scale]     scale 0.25 gives a quick small preview in /tmp

The picture is wider than most screens: a 16:9 screen shows the middle three quarters of it.
Units are metres: x to the right, y away from the viewer, z up.
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter, map_coordinates

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_camp_art as camp
from make_camp_art import Model, noise2

V = np.array
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "main_menu", "background.jpg")
SCALE = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
W, H = int(3440 * SCALE), int(1440 * SCALE)
SAMPLES = 48 if SCALE == 1 else 32
EYE = V([0.0, 0.0, 2.3])
PITCH = math.radians(6.2)
HALF = 0.76                       # half the width of the picture, one metre from the eye
MOON = V([-0.335, 1.0, 0.300])    # the way to the moon
ABBEY, TURN = V([27.0, 88.0, 7.6]), 24.0

BIG, FINE = noise2(512, 5, 1, 2.0), noise2(512, 60, 2, 1.6)


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def sample(tex, u, v):
    """The value of a repeating picture; 1 is its whole width."""
    u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
    spots = np.stack([v.ravel(), u.ravel()]) * len(tex)
    return map_coordinates(tex, spots, order=1, mode="grid-wrap").reshape(u.shape)


# ---------------------------------------------------------------- the land

def path_x(y):
    y = np.asarray(y, float)
    return 1.2 * np.sin(y / 9.0) + 13.0 * smooth(25, 85, y)


def height(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    away = np.abs(x - path_x(y))
    z = 0.5 * sample(BIG, x / 60, y / 60) * smooth(1, 9, away) + 0.10 * sample(FINE, x / 14, y / 14) * smooth(0.8, 2.5, away)
    z = z + 1.3 * smooth(3, 22, away) - 0.12 * smooth(1.6, 0.6, away)
    d = np.hypot((x - ABBEY[0] + 4) / 1.45, y - ABBEY[1] - 9)
    d = d + 1.8 * sample(BIG, x / 38, y / 38 + 0.3)
    crag = smooth(33, 19, d) * 0.45 + smooth(24, 19.5, d) * 0.55
    rock = 1.3 * np.abs(sample(FINE, x / 45, y / 45)) * smooth(0.02, 0.4, crag) * smooth(1.0, 0.8, crag)
    return z * (1 - crag) + ABBEY[2] * crag + rock


def land(m):
    """Finer near the viewer: rows get further apart with distance."""
    def ground(u, v):
        y = 1.5 * (130 / 1.5) ** v
        x = (u - 0.5) * 2 * (y * 0.95 + 3)
        return np.stack([x, y, height(x, y)], -1)

    def tone(u, v):
        p = ground(u, v)
        return 0.75 + 0.18 * sample(BIG, p[..., 0] / 25, p[..., 1] / 25)
    m.sheet(ground, 700, 620, "soil", tone)

    def path(u, v):
        y = 1.5 * (70 / 1.5) ** v
        x = path_x(y) + (u - 0.5) * 2.7 * (1 + 0.18 * sample(BIG, y / 30, y / 71))
        z = height(x, y) + 0.05 - 0.24 * np.abs(u - 0.5) ** 2 * 4 + 0.012 * sample(FINE, x / 9, y / 9)
        z = z - 0.05 * np.exp(-((np.abs(u - 0.5) - 0.24) / 0.06) ** 2)          # wheel ruts
        return np.stack([x, y, z], -1)
    m.sheet(path, 60, 500, "soil", 0.62)


def grass(m):
    r = m.r
    y = 2.0 * (45 / 2.0) ** r.uniform(0, 1, 26000)
    x = r.uniform(-1, 1, len(y)) * (y * 0.85 + 2)
    keep = (np.abs(x - path_x(y)) > r.uniform(1.1, 2.0, len(y))) & (sample(BIG, x / 22, y / 22) > r.uniform(-1.4, 0.8, len(y)))
    x, y = x[keep], y[keep]
    spots = np.repeat(np.stack([x, y], 1), 6, 0) + r.normal(0, 0.07, (len(x) * 6, 2))
    roots = np.concatenate([spots, height(spots[:, :1], spots[:, 1:]) - 0.02], 1)
    m.blades(roots, 0.30, 0.022, "straw", 0.8, r.uniform(0.25, 0.7, len(roots)))


# ---------------------------------------------------------------- masonry

BOX = V([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])
CORNERS = V([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)])


def wall(m, a, b, z0, top, holes=(), thick=0.8, stone=(0.85, 0.36)):
    """A wall of single stones from a to b (x, y). top(s) is its height at s metres along; holes(s, z) are left out."""
    a, b = V(a, float), V(b, float)
    length = np.linalg.norm(b - a)
    along = (b - a) / length
    s, z, w = [], [], []
    for k in range(int(40 / stone[1])):
        cut = np.cumsum(m.r.uniform(0.6, 1.4, int(length / stone[0] * 2) + 4) * stone[0]) - m.r.uniform(0, stone[0])
        cut = np.concatenate([[0], cut[(cut > 0.2) & (cut < length - 0.2)], [length]])
        s.append((cut[1:] + cut[:-1]) / 2)
        w.append(cut[1:] - cut[:-1])
        z.append(np.full(len(cut) - 1, (k + 0.5) * stone[1]))
    s, z, w = np.concatenate(s), np.concatenate(z), np.concatenate(w)
    keep = z < top(s) + m.r.uniform(-0.3, 0.3, len(s))
    for hole in holes:
        keep &= ~hole(s, z)
    s, z, w = s[keep], z[keep], w[keep]
    n = len(s)
    size = np.stack([w - 0.035, thick * m.r.uniform(0.92, 1.1, n), np.full(n, stone[1] - 0.03)], 1)
    c = CORNERS[None] * size[:, None] + m.r.normal(0, 0.014, (n, 8, 3))
    p = np.concatenate([(a + along * s[:, None])[:, None] + c[..., :1] * along + c[..., 1:2] * V([-along[1], along[0]]),
                        (z0 + z)[:, None, None] + c[..., 2:]], -1)
    m.add(p.reshape(-1, 3), (np.arange(n)[:, None, None] * 8 + BOX[None]).reshape(-1, 4), "stone", None,
          np.repeat(m.r.uniform(0.6, 1.15, n), 8), False)


def arch(cx, width, z0, spring):
    """A pointed window or door."""
    def inside(s, z):
        d = np.abs(s - cx)
        return np.where(z < spring, (d < width / 2) & (z > z0), np.hypot(d + width / 2, z - spring) < width)
    return inside


def broken(cx, cz, rx, rz, seed):
    """A ragged hole."""
    return lambda s, z: np.hypot((s - cx) / rx, (z - cz) / rz) + 0.22 * np.sin(s * 3 + seed) * np.cos(z * 2.3 + seed) < 1


def arch_line(cx, width, z0, spring, n=9):
    t = np.linspace(0, math.pi / 3, n)
    right = [(cx - width / 2 + width * math.cos(q), spring + width * math.sin(q)) for q in t]
    return [(cx - width / 2, z0)] + [(2 * cx - s, z) for s, z in right] + right[::-1][1:] + [(cx + width / 2, z0)]


def trim(m, a, b, z0, line, r=0.13, out=0.45):
    """A moulding that follows line, a list of (metres along, height), on the outside of the wall from a to b."""
    a, b = V(a, float), V(b, float)
    along = (b - a) / np.linalg.norm(b - a)
    side = V([along[1], -along[0]]) * out
    pts = [V([*(a + along * s + side), z0 + z]) for s, z in line]
    m.path(pts, [r] * len(pts), "stone", 6, 1.0)


def pinnacle(m, x, y, z, w=0.45, h=2.4):
    m.box((x, y, z + 0.4), (w * 1.5, w * 1.5, 0.8), "stone")
    m.lathe((x, y, z + 0.8), [(w, 0), (w * 0.72, 0.08), (w * 0.4, h * 0.5), (w * 0.12, h * 0.92), (w * 0.3, h * 0.95),
                              (0.02, h * 1.08)], "stone", 6)


def tower(m, x0, y0, w, tall, ragged, seed):
    """A square tower. ragged is how far its top has fallen in."""
    c = [(x0, y0), (x0 + w, y0), (x0 + w, y0 + w), (x0, y0 + w)]
    for i in range(4):
        a, b = c[i], c[(i + 1) % 4]
        top = (lambda s, i=i: tall - ragged * np.clip(0.5 + 0.35 * np.sin(s * 1.1 + i * 1.7 + seed) + 0.3 * np.sin(s * 3.1 + i + seed), 0, 1))
        holes = []
        for z, high in ((3.5, 2.0), (8.0, 2.4), (13.2, 3.2)):
            if z + high + 1.6 < tall - ragged:
                for cx in ((w / 2,) if z < 12 else (w * 0.32, w * 0.68)):
                    holes.append(arch(cx, 0.85, z, z + high))
                    trim(m, a, b, 0, arch_line(cx, 1.05, z, z + high), 0.10)
        wall(m, a, b, 0, top, holes, 0.9)
        for z in (7.0, 12.2, 18.0):
            if z < tall - ragged:
                trim(m, a, b, 0, [(-0.3, z), (w + 0.3, z)], 0.2)
        for z, r in ((0, 1.5), (7.0, 1.2)):              # stepped buttresses on the corners
            h = min(7.0, tall - ragged - z)
            m.box((*a, z + h / 2), (r, r, h), "stone", jitter=0.03)


def cross(m, at, size=1.0, mat="iron"):
    x, y, z = at
    m.log((x, y, z), (x, y, z + 1.5 * size), 0.06 * size, None, mat, ends=None)
    m.log((x - 0.45 * size, y, z + size), (x + 0.45 * size, y, z + size), 0.05 * size, None, mat, ends=None)


def abbey():
    """The front faces -y, the nave runs back. Everything stands on z = 0."""
    m = Model(11)
    half, long, eaves, ridge = 4.4, 30.0, 11.0, 17.5
    # the front: a door, a great round window and a broken gable
    a, b = (-half, 0), (half, 0)
    rose = lambda s, z: np.hypot(s - half, z - 10.6) < 2.25
    gable = lambda s: eaves + (ridge - eaves) * (1 - np.abs(s - half) / half) - 3.2 * smooth(4.4, 6.8, s) * (1 + 0.3 * np.sin(s * 5))
    wall(m, a, b, 0, gable, [rose, arch(half, 2.7, 0, 3.2), arch(half - 3, 0.9, 1.5, 4), arch(half + 3, 0.9, 1.5, 4)])
    for grow, out in ((2.8, 0.45), (3.3, 0.6), (3.8, 0.75)):
        trim(m, a, b, 0, arch_line(half, grow, 0, 3.2), 0.16, out)
    m.ring((0, -0.45, 10.6), (0, 1, 0), 2.35, 0.2, "stone", 40, 1.0)
    m.ring((0, -0.1, 10.6), (0, 1, 0), 0.6, 0.11, "stone", 20, 1.0)
    for i in range(12):
        if i in (1, 2, 7):                               # some spokes are gone
            continue
        q = i / 12 * 2 * math.pi
        d = V([math.cos(q), 0, math.sin(q)])
        m.log(V([0, -0.1, 10.6]) + d * 0.6, V([0, -0.1, 10.6]) + d * 2.3, 0.08, None, "stone", ends=None)
    trim(m, a, b, 0, [(0, 7.4), (2 * half, 7.4)], 0.18)
    cross(m, (0, 0, ridge - 0.3), 1.2)
    # the towers: one still has its spire, the other has fallen in
    tower(m, -half - 5.0, -0.6, 5.0, 20.0, 0.6, 1)
    x, y = -half - 2.5, 1.9
    m.lathe((x, y, 19.8), [(3.3, 0), (3.2, 0.25), (2.5, 1.0), (1.5, 4.0), (0.62, 7.3), (0.05, 9.4)], "stone", 8, 0.0, 0.62)
    for i in range(4):
        pinnacle(m, x + (-1, 1, 1, -1)[i] * 2.4, y + (-1, -1, 1, 1)[i] * 2.4, 19.6, 0.42, 3.0)
    cross(m, (x, y, 28.9), 1.5)
    tower(m, half, -0.6, 5.0, 14.6, 5.0, 4)
    # the nave, with buttresses that carry flying arches
    for side in (-1, 1):
        a, b = ((-half, long), (-half, 0)) if side < 0 else ((half, 0), (half, long))
        bays = [(k + 0.5) * long / 6 for k in range(6)]
        fallen = (lambda s: eaves - 6.0 * np.exp(-((s - 9) / 3.0) ** 2) + 0.25 * np.sin(s * 4)) if side < 0 else (lambda s: eaves + 0 * s)
        holes = [arch(c, 1.7, 2.6, 7.2) for c in bays] + [broken(9, 6.6, 3.0, 2.6, 2)] * (side < 0)
        wall(m, a, b, 0, fallen, holes)
        for i, c in enumerate(bays):
            if side < 0 and abs(c - 9) < 3:
                continue
            trim(m, a, b, 0, arch_line(c, 1.9, 2.6, 7.2), 0.12)
            trim(m, a, b, 0, [(c, 2.6), (c, 8.6)], 0.07, 0.0)
        for k in range(1, 7):
            y = k * long / 6
            x = side * (half + 3.4)
            m.box((x, y, 3.8), (1.1, 1.0, 7.6), "stone", jitter=0.04)
            pinnacle(m, x, y, 7.6, 0.4, 2.0)
            t = np.linspace(0, 1, 7)
            m.path([V([x - side * 3.2 * q, y, 7.0 + 2.9 * math.sin(q * 1.4)]) for q in t], [0.3] * 7, "stone", 6, 0.9)
    wall(m, (half, long), (-half, long), 0, lambda s: gable(s) + 0.0, [arch(half, 3.2, 3, 7.5)])
    # what is left of the roof
    for k in range(25):
        y = 0.8 + k * 1.2
        for side in (-1, 1):
            if m.r.random() < (0.5 if 14 < y < 26 else 0.12):
                continue
            end = m.r.uniform(0.35, 0.8) if 14 < y < 26 else 1.0
            foot, tip = V([side * (half + 0.3), y, eaves]), V([0, y, ridge - 0.4])
            m.log(foot, foot + (tip - foot) * end, 0.13, None, "char", ends=None)
    m.log((0, 0.3, ridge - 0.4), (0, 13, ridge - 0.4), 0.16, None, "char", ends=None)
    for y0, y1 in ((6.5, 12.5), (26, long)):
        for side in (-1, 1):
            m.planks((side * (half + 0.4), y0, eaves + 0.05), (-side * (half + 0.4), 0, ridge - eaves), (0, y1 - y0, 0), 12, 0.12, "char", 0.03)
    for _ in range(170):                                 # fallen stones
        x, y = m.r.uniform(-13, 13), m.r.uniform(-7, long)
        if -half - 5 < x < half + 5 and y > -1.5:
            x = (-half - m.r.uniform(1, 7)) if m.r.random() < 0.7 else x
        m.stone((x, y, 0.1), m.r.uniform(0.15, 0.6), "stone", flat=True)
    return m


# ---------------------------------------------------------------- the graveyard

def headstone(m, at, kind, size=1.0):
    g = Model(int(m.r.integers(1e6)))
    r = g.r
    tone = r.uniform(0.45, 0.8)
    if kind == 0:                                        # a slab with a pointed or round top
        w, h, d = r.uniform(0.34, 0.45), r.uniform(0.75, 1.15), 0.09
        q = np.linspace(0, math.pi, 13)
        up = r.choice([0.45, 0.8, 1.15])
        edge = [(-w, -0.3), *[(-w * math.cos(t), h + w * up * math.sin(t) ** (0.8 if up > 1 else 1)) for t in q], (w, -0.3)]
        n = len(edge)
        p = V([(x, y, z) for y in (-d, d) for x, z in edge]) + r.normal(0, 0.008, (2 * n, 3))
        p = np.concatenate([p, [[0, -d, h * 0.6], [0, d, h * 0.6]]])
        f = [[i, (i + 1) % n, 2 * n] for i in range(n)] + [[n + (i + 1) % n, n + i, 2 * n + 1] for i in range(n)]
        g.add(p, f, "stone", None, tone, False)
        g.add(p, [[i, i + 1, n + i + 1, n + i] for i in range(n - 1)], "stone", None, tone * 1.1, False)
        inner = [V([x * 0.8, -d - 0.005, 0.12 + (z - 0.12) * 0.9]) for x, z in edge[1:-1]]
        g.path(inner, [0.018] * len(inner), "stone", 5, tone * 0.8)
        g.box((0, 0, 0.02), (w * 2.7, 0.42, 0.22), "stone", tone=tone, jitter=0.02)
    elif kind == 1:                                      # a stone cross
        g.box((0, 0, 0.75), (0.20, 0.17, 1.9), "stone", tone=tone, jitter=0.012, bevel=0.03)
        g.box((0, 0, 1.22), (0.86, 0.16, 0.20), "stone", tone=tone, jitter=0.012, bevel=0.03)
        g.ring((0, 0, 1.22), (0, 1, 0), 0.30, 0.05, "stone", 24, tone)
        g.box((0, 0, 0.12), (0.75, 0.6, 0.35), "stone", tone=tone, jitter=0.02)
    else:                                                # two old boards
        g.log((0, 0, -0.2), (0.03, 0, 1.25), 0.05, 0.045, "greywood", tone=tone)
        g.log((-0.34, -0.05, 0.88), (0.36, -0.05, 0.95), 0.042, 0.04, "greywood", tone=tone)
    lean = camp.turn3(r.uniform(-0.5, 0.5), r.normal(0, 0.11), r.normal(0, 0.10))
    for p, f, uv, t, mat, s in g.parts:
        m.parts.append((p @ lean.T * size + V(at), f, uv, t, mat, s))


def crow(m, at, turn=0.0, size=1.0, wings=None):
    g = Model(3)
    p, f = camp.icosphere(2)
    g.add(p * [0.17, 0.075, 0.075] @ camp.turn3(0, 0.0 if wings is not None else 0.6).T + [0, 0, 0.16], f, "char", None, 0.25)
    g.add(p * [0.06, 0.05, 0.05] + [0.16, 0, 0.20 if wings is not None else 0.29], f, "char", None, 0.25)
    g.log((0.2, 0, 0.20 if wings is not None else 0.29), (0.31, 0, 0.18 if wings is not None else 0.25), 0.022, 0.004, "char", ends=None, tone=0.3)
    g.box((-0.23, 0, 0.14 if wings is not None else 0.05), (0.2, 0.08, 0.015), "char", (0, 0 if wings is not None else 35, 0), tone=0.25)
    if wings is None:
        for s in (-1, 1):
            g.log((0, s * 0.03, 0.1), (0.03, s * 0.03, 0), 0.008, None, "char", ends=None, tone=0.3)
    else:
        for s in (-1, 1):
            fan = [(0.10, 0, 0), (0.14, 0.28, wings * 0.6), (0.05, 0.62, wings), (-0.08, 0.58, wings * 0.95), (-0.07, 0.44, wings * 0.8),
                   (-0.16, 0.38, wings * 0.7), (-0.10, 0.27, wings * 0.5), (-0.15, 0.16, wings * 0.3), (-0.08, 0, 0)]
            g.add(V([(x, s * y, z + 0.17) for x, y, z in fan]), [[0, i, i + 1] for i in range(1, 8)], "char", None, 0.25, False)
    m.join(g, at, turn, size)


def gallows(m, x, y):
    z = height(x, y)
    m.log((x, y, z - 0.3), (x + 0.1, y, z + 5.0), 0.17, 0.14, "greywood", tone=0.55)
    m.log((x - 0.5, y, z + 4.7), (x + 2.3, y, z + 4.85), 0.12, 0.11, "greywood", tone=0.55)
    m.log((x + 0.1, y, z + 3.5), (x + 1.2, y, z + 4.75), 0.09, None, "greywood", tone=0.5)
    m.log((x + 1.9, y, z + 4.75), (x + 1.93, y, z + 3.4), 0.025, None, "rope", ends=None, tone=0.5)
    m.ring((x + 1.93, y, z + 3.15), (0.3, 1, 0), 0.22, 0.028, "rope", 20, 0.5, 0.8)
    crow(m, (x + 0.9, y, z + 4.86), 200, 1.5)


def fence(m, points):
    """Bent iron railings."""
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        n = int(math.hypot(x1 - x0, y1 - y0) / 0.19)
        tops = []
        for i in range(n + 1):
            x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
            z = float(height(x, y))
            lean = m.r.normal(0, 0.025, 2) + 0.10 * math.sin(i * 0.23)
            tops.append(V([x, y, z]) + V([lean[0], lean[1], 1.0]))
            if m.r.random() > 0.1:
                m.log((x, y, z - 0.1), (x + lean[0] * 1.3, y + lean[1] * 1.3, z + 1.35 * m.r.uniform(0.93, 1.05)), 0.018, 0.016, "iron", 0.13, 6, ends=None, tone=0.35)
        for k in (0.25, 1.0):
            m.path([V([*(t[:2]), t[2] - 1 + k]) for t in tops[::4]], [0.018] * len(tops[::4]), "iron", 5, 0.35)


def candle(m, x, y, z, h):
    m.log((x, y, z), (x, y, z + h), 0.045, 0.04, "bone", wobble=0.05, tone=0.8)
    p, f = camp.icosphere(1)
    m.add(p * [0.02, 0.02, 0.055] + [x, y, z + h + 0.055], f, "flame", None, 1.0)
    return (x, y, z + h + 0.06)


def graveyard():
    m = Model(5)
    r = m.r
    lights = []
    placed = []
    for x, y, kind, size in ((-5.0, 7.6, 0, 1.25), (-3.35, 9.6, 1, 1.1), (4.7, 7.4, 1, 1.2), (6.6, 9.2, 0, 1.25), (-7.6, 10.5, 0, 1.1), (-5.6, 13.6, 0, 1.6), (3.7, 11.2, 0, 1.0)):
        headstone(m, (x, y, height(x, y)), kind, size)
        placed.append((x, y))
    while len(placed) < 110:
        y = 9 * (58 / 9) ** r.uniform(0, 1)
        x = r.uniform(-1, 1) * y * 0.85
        if abs(x - path_x(y)) < 1.8 + y * 0.03 or min(math.hypot(x - a, y - b) for a, b in placed) < 1.5:
            continue
        placed.append((x, y))
        headstone(m, (x, y, height(x, y)), int(r.choice(3, p=[0.55, 0.25, 0.2])), r.uniform(0.85, 1.2))
    for x, y, h in ((-5.0, 12.85, 0.26), (-5.25, 12.7, 0.15), (-5.65, 12.8, 0.34), (-6.0, 12.75, 0.12), (-6.2, 12.9, 0.22)):
        lights.append(candle(m, x, y, float(height(x, y)) - 0.02, h))
    gallows(m, -13.5, 21.0)
    fence(m, [(-17, 13.5), (-9.5, 15.5), (-3.2, 17)])
    fence(m, [(3.6, 17), (9.5, 15), (17, 13.5)])
    for _ in range(150):
        y = 3.5 * (50 / 3.5) ** r.uniform(0, 1)
        x = r.uniform(-1, 1) * (y * 0.8 + 1)
        s = r.uniform(0.05, 0.22) * (1 + y / 40)
        if abs(x - path_x(y)) > 1.3:
            m.stone((x, y, height(x, y)), (s * 1.3, s, s * 0.8), "stone", tone=0.6)
    crow(m, (4.7, 7.4, height(4.7, 7.4) + 2.02), 172, 0.9)
    crow(m, (-7.6, 10.5, height(-7.6, 10.5) + 1.45), -30, 0.9)
    for x, y, z, t, s, w in ((-7, 30, 15.5, 20, 2.2, 0.22), (-4.6, 34, 14.2, 40, 2.2, -0.1), (-9.5, 36, 14, 10, 2.2, 0.3), (9, 46, 20.5, 160, 2.6, 0.25),
                             (13.0, 50, 17.0, 185, 2.6, -0.12), (15, 52, 21.0, 150, 2.6, 0.32), (3.5, 48, 21.0, 170, 2.6, 0.1), (-15, 40, 20, 0, 2.4, 0.15)):
        crow(m, (x, y, z), t, s, w)
    return m, lights


def woods():
    m = Model(9)
    r = m.r
    for x, y, seed, size, turn in ((-9.9, 11.0, 21, 2.5, 0), (10.2, 11.0, 34, 2.8, 200), (-17, 17, 5, 3.4, 90), (18.5, 19, 8, 3.4, 40),
                                   (-24, 30, 13, 3.6, 10), (30, 34, 14, 3.4, 120), (-9.5, 36, 15, 2.6, 70), (-30, 44, 16, 3.8, 210),
                                   (39, 50, 17, 3.6, 0), (-19, 52, 18, 3.2, 330), (4, 60, 19, 2.2, 50), (46, 66, 20, 3.4, 90), (-40, 62, 22, 4, 45)):
        m.join(camp.tree(seed), (x, y, float(height(x, y)) - 0.1), turn, size)
    return m


# ---------------------------------------------------------------- rendering

def emit(model, name):
    for i, (p, f, uv, tone, mat, s) in enumerate(model.parts):  # make_camp_art's y points the other way
        model.parts[i] = (p * [1, -1, 1], f[:, ::-1], uv, tone, mat, s)
    return camp.to_blender(model, name)


def aim(o, way):
    from mathutils import Vector
    o.rotation_euler = Vector(tuple(float(c) for c in way)).to_track_quat("-Z", "Y").to_euler()


def lamp(kind, at, colour, power, size=0.0, way=None):
    import bpy
    d = bpy.data.lights.new("lamp", kind)
    d.energy, d.color = power, colour
    if kind == "SUN":
        d.angle = size
    else:
        d.shadow_soft_size = size
    o = bpy.data.objects.new("lamp", d)
    o.location = tuple(float(c) for c in at)
    if way is not None:
        aim(o, way)
    bpy.context.scene.collection.objects.link(o)


def picture(path, kind):
    import bpy
    s = bpy.context.scene
    s.render.filepath = path
    s.render.image_settings.file_format = kind
    s.render.image_settings.color_mode = "RGBA"
    s.render.image_settings.color_depth = "32"
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = "Non-Color"
    a = np.empty(W * H * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(H, W, 4)[::-1].astype(float)


def model_and_render():
    """Returns the lit scene (linear light, with alpha) and the distance of every pixel."""
    import bpy
    s = camp.scene()
    for o in list(s.collection.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o)
    camp.MATERIALS["flame"] = ("#c9702a", "#e8a050", "#f0b868", (3, 3), 0, 1, 0, 9.0)
    ground = Model(2)
    land(ground)
    grass(ground)
    emit(ground, "land")
    ruin = Model(1).join(abbey(), ABBEY, TURN)
    emit(ruin, "abbey")
    yard, candles = graveyard()
    emit(yard, "graveyard")
    emit(woods(), "woods")

    back = s.world.node_tree.nodes["Background"]
    back.inputs[0].default_value = (0.42, 0.55, 0.72, 1)
    back.inputs[1].default_value = 0.22
    lamp("SUN", (0, 0, 50), (0.72, 0.84, 1.0), 4.2, math.radians(4), -MOON * [1.5, 0.55, 1.6])   # a little more from the side
    lamp("SUN", (0, 0, 50), (0.55, 0.68, 0.9), 0.35, math.radians(60), (0.5, 1, -0.6))
    turn = camp.turn3(math.radians(TURN))
    for x, y, z, power in ((0, 2.6, 3.0, 1500), (0, 8, 5, 1900), (0, 17, 4, 1700), (0, 26, 5, 1300), (-6.9, 1.9, 9.5, 260), (-6.9, 1.9, 14.5, 260), (0, -2.0, 1.2, 160)):
        lamp("POINT", turn @ V([x, y, z]) + ABBEY, (1.0, 0.10, 0.03), power * 1.6, 0.6)
    for at in candles:
        lamp("POINT", V(at) + [0, -0.03, 0.03], (1.0, 0.46, 0.16), 3.5, 0.05)

    cam = s.camera
    cam.data.type = "PERSP"
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.angle = 2 * math.atan(HALF)
    cam.data.clip_end = 1000
    cam.location = tuple(EYE)
    cam.rotation_euler = (math.pi / 2 + PITCH, 0, 0)
    s.render.resolution_x, s.render.resolution_y = W, H
    s.cycles.samples = SAMPLES
    s.cycles.max_bounces = 3
    s.cycles.use_denoising = True
    lit = picture("/tmp/main_menu_lit.exr", "OPEN_EXR")

    far = bpy.data.materials.new("far")
    far.use_nodes = True
    n, link = far.node_tree.nodes, far.node_tree.links.new
    n.clear()
    glow, eye, out = n.new("ShaderNodeEmission"), n.new("ShaderNodeCameraData"), n.new("ShaderNodeOutputMaterial")
    link(eye.outputs["View Distance"], glow.inputs["Strength"])
    link(glow.outputs[0], out.inputs[0])
    for o in s.collection.objects:
        if o.type == "MESH":
            o.data.materials[0] = far
    s.cycles.samples = 16
    s.cycles.max_bounces = 0
    s.cycles.use_denoising = False
    d = picture("/tmp/main_menu_far.exr", "OPEN_EXR")
    return lit, d[..., 0] / np.maximum(d[..., 3], 1e-3)


# ---------------------------------------------------------------- sky, mist and tone

def blur(a, r):
    r = r * W / 3440
    return gaussian_filter(a, (r, r) + (0,) * (a.ndim - 2), mode="nearest")


def paint(lit, far):
    alpha = np.clip(lit[..., 3:], 0, 1)
    px = ((np.arange(W) + 0.5) / W * 2 - 1) * HALF
    py = -((np.arange(H) + 0.5) / H * 2 - 1) * HALF * H / W
    px, py = np.meshgrid(px, py)
    c, s = math.cos(PITCH), math.sin(PITCH)
    way = np.stack([px, c - py * s, s + py * c], -1)
    rise = way[..., 2] / way[..., 1]                     # 0 at the horizon
    side = way[..., 0] / way[..., 1]

    # the sky: two layers of cloud, brightest around the moon
    cloud = [noise2(1024, 400, k, 2.4) for k in (3, 4)]
    up = np.maximum(rise, 0) + 0.16
    u, v = side / up, 1 / up
    low = sample(cloud[0], u * 0.085 + 0.018 * sample(cloud[1], u * 0.2, v * 0.2), v * 0.12)
    high = sample(cloud[1], u * 0.05 + 0.4, v * 0.075)
    veil = smooth(-1.1, 1.5, low * 0.8 + high * 0.6)
    m = np.hypot(side - MOON[0], rise - MOON[2])
    near = np.exp(-m / 0.16) * 0.8 + np.exp(-(m / 0.45) ** 2) * 0.32
    night = V([0.022, 0.030, 0.042])
    sky = night * (0.55 + 0.5 * veil[..., None]) + V([0.30, 0.355, 0.40]) * (near * (0.35 + 0.85 * veil))[..., None]
    sky *= (1 - 0.45 * smooth(0.6, 1.0, veil) * smooth(0.05, 0.3, m))[..., None]
    disc = smooth(0.0505, 0.0485, m)
    seas = sample(cloud[1], side * 1.1 + 0.2, rise * 1.1) * 0.20 + sample(cloud[0], side * 4, rise * 4) * 0.09
    moon = V([1.25, 1.32, 1.36]) * (0.72 + seas)[..., None]
    cover = 0.25 + 0.62 * smooth(-0.3, 1.5, low + 0.25 * sample(cloud[1], side * 1.3, rise * 3.4))
    sky += (moon - sky) * (disc * (1 - cover * 0.75))[..., None]

    # far mountains
    mist = V([0.105, 0.125, 0.145])
    for k, (base, tall, wide, fog) in enumerate(((0.115, 0.075, 0.33, 0.80), (0.060, 0.060, 0.6, 0.62))):
        line = np.zeros(W)
        q = side[H // 2]
        for o in range(7):
            w = np.interp((q * wide * 2 ** o * 3 + 7.3 * k + o * 3.1) % 64, np.arange(65), np.resize(np.random.default_rng(40 + k * 9 + o).uniform(0, 1, 64), 65))
            line += (1 - np.abs(2 * w - 1)) * 0.52 ** o
        line = base + tall * (line - 1.1) + 0.05 * np.abs(q) ** 1.5
        on = smooth(-0.0012, 0.0012, line[None] - rise)[..., None]
        shade = 0.85 + 0.12 * sample(cloud[k], side * 2.4 + rise * 3, rise * 6)
        hill = night * 0.7 * shade[..., None] * (1 - fog) + (mist * 0.72 + sky * 0.25) * fog
        hill += mist * (0.6 * smooth(line[None] - 0.02, line[None] - 0.11, rise))[..., None]
        sky = sky * (1 - on) + hill * on

    # mist: thicker with distance, near the ground and in drifting banks
    colour = lit[..., :3] / np.maximum(alpha, 1e-3)
    z = EYE[2] + rise * far * way[..., 1] / np.linalg.norm(way, axis=-1)
    drift = sample(cloud[0], side * 0.55 + far * 0.004, rise * 2.2 + far * 0.013)
    thick = far / 210 + np.maximum(far - 14, 0) / 48 * np.exp(-np.maximum(z, 0) / 3.6) * np.clip(1 + 0.6 * drift, 0.15, 2.4)
    fog = (1 - np.exp(-thick))[..., None]
    glow = np.exp(-(np.hypot(side - MOON[0] * 0.6, (rise - 0.05) * 1.6) / 0.42) ** 2)[..., None]
    haze = mist * (0.36 + 0.95 * glow)
    solid = colour * (1 - fog) + haze * fog
    bank = np.exp(-((rise - 0.012 - 0.012 * sample(cloud[1], side * 0.5, 0.3)) / 0.035) ** 2) * np.clip(0.55 + 0.35 * drift, 0, 1)
    bank = bank[..., None] * 0.75
    sky = sky + (haze * 1.15 - sky) * bank
    solid = solid + (haze * 1.15 - solid) * bank * smooth(25, 60, far)[..., None]
    out = sky * (1 - alpha) + solid * alpha

    # light bleeds a little: the moon, and the red in the abbey
    out += (blur(out * smooth(0.25, 0.6, out.max(-1))[..., None], 45)) * 0.20
    red = np.maximum(colour[..., 0] - colour[..., 2] * 2.0, 0) * alpha[..., 0] * np.exp(-far / 150)
    red = np.minimum(red, 0.8)
    out += (blur(red, 10) * 0.35 + blur(red, 55) * 0.45)[..., None] * V([1.0, 0.13, 0.05])
    return np.maximum(out, 0)


def finish(light):
    """To screen colours, in the tone of the whole game."""
    c = light * 1.9
    c = c * (1 + c * 0.25) / (1 + c)                     # bright parts level off
    c = np.where(c < 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)
    x, y = np.meshgrid(np.linspace(-1, 1, W), np.linspace(-1, 1, H))
    c = c * (1 - 0.42 * smooth(0.55, 1.35, np.hypot(x * 1.05, y * 0.85)))[..., None]
    grey = c.mean(-1, keepdims=True)
    red = smooth(0.06, 0.25, c[..., :1] - c[..., 2:])
    c = camp.grim(np.clip(c, 0, 1)) * (1 - red) + np.clip(grey + (c - grey) * 1.0, 0, 1) * red
    c = c * V([0.94, 1.05, 1.20]) * (1 - red) + c * red     # night is colder than the camp
    c = c + 0.55 * c * (1 - c) * (2 * c - 0.62)          # deeper shadows, clearer lights
    im = Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(1.2, 60, 0))
    grain = np.random.default_rng(0).uniform(-0.5, 0.5, (H, W, 1))
    return Image.fromarray(np.clip(np.round(np.asarray(im, float) / 4 + grain * 0.9) * 4, 0, 255).astype(np.uint8))


if __name__ == "__main__":
    kept = "/tmp/main_menu_render_%d.npz" % W            # REPAINT=1 changes only the sky, mist and tone
    if os.environ.get("REPAINT"):
        lit, far = (np.load(kept)[k] for k in ("lit", "far"))
    else:
        lit, far = model_and_render()
        np.savez(kept, lit=lit.astype(np.float32), far=far.astype(np.float32))
    image = finish(paint(lit, far))
    if SCALE == 1:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        image.save(OUT, quality=93, subsampling=0)
    else:
        image.save("/tmp/main_menu_preview.png")
