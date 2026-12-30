"""Models and renders the graves and ruins of the wild areas, in assets/camp beside the other scenery.

Needs Python with bpy (Blender), numpy and Pillow. See make_camp_art.py for the units and the tools.
Run: python make_wild_art.py [names ...]
"""
import math, os, subprocess, sys
import numpy as np
from make_camp_art import Model, render

V = np.array
PIECES = {}


def piece(fn):
    PIECES[fn.__name__] = fn
    return fn


def mound(m, x0, x1, y0, y1, high=.09, mat="soil"):
    """A low heap of earth."""
    def fn(u, v):
        a = u * 2 * np.pi
        c, d = np.cos(a), np.sin(a)
        r = v * (1 + .06 * np.sin(a * 5 + x1 * 9) + .05 * np.sin(a * 11 + 2))
        h = (1 - v ** 2) * (high + .016 * np.sin(u * 40 + v * 9) * np.sin(v * 17)) - .012 * v
        return np.stack([(x0 + x1) / 2 + np.sign(c) * np.abs(c) ** .7 * r * (x1 - x0) / 2,
                         (y0 + y1) / 2 + np.sign(d) * np.abs(d) ** .7 * r * (y1 - y0) / 2, h], -1)
    m.sheet(fn, 49, 12, mat, lambda u, v: .72 + .30 * np.sin(u * 40) * np.sin(v * 13))
    a = m.r.uniform(0, 6.3, 16)
    m.tufts(np.stack([(x0 + x1) / 2 + np.cos(a) * (x1 - x0) * .5, (y0 + y1) / 2 + np.sin(a) * (y1 - y0) * .5, 0 * a], 1), .10, 9)


def slab(m, width, height, thick, at=(0, 0, 0), lean=(0, 0), top="round", mat="stone", cut=0.0, tone=1.0):
    """An upright stone that faces +x. lean is in degrees, to the front and to the side. cut breaks off the top."""
    n = 26
    a = np.linspace(0, np.pi, n)
    if top == "round":
        edge = [(-width / 2, 0)] + [(-np.cos(t) * width / 2, height - width / 2 + np.sin(t) * width / 2) for t in a] + [(width / 2, 0)]
    elif top == "point":
        edge = [(-width / 2, 0), (-width / 2, height * .74), (-width * .36, height * .80), (0, height), (width * .36, height * .80), (width / 2, height * .74), (width / 2, 0)]
    else:
        edge = [(-width / 2, 0), (-width / 2, height), (width / 2, height), (width / 2, 0)]
    edge = V(edge, float)
    if cut:
        line = height * (1 - cut) + (edge[:, 0] / width) * height * .35 + m.r.normal(0, .02, len(edge))
        edge[:, 1] = np.minimum(edge[:, 1], np.maximum(line, 0))
    edge += m.r.normal(0, .006, edge.shape) * (edge[:, 1:] > 0)
    k = len(edge)
    c = edge.mean(0)
    rows = []
    for x, shrink in ((-thick / 2, .95), (-thick / 2 + .015, 1), (thick / 2 - .015, 1), (thick / 2, .95)):
        q = c + (edge - c) * shrink
        rows.append(np.stack([np.full(k, x), q[:, 0], np.maximum(q[:, 1], -.05)], 1))
    p = np.concatenate(rows + [[(-thick / 2, *c)], [(thick / 2, *c)]])
    f, g = math.radians(lean[0]), math.radians(lean[1])
    turn = V([[math.cos(f), 0, math.sin(f)], [0, 1, 0], [-math.sin(f), 0, math.cos(f)]]) @ V([[1, 0, 0], [0, math.cos(g), -math.sin(g)], [0, math.sin(g), math.cos(g)]])
    p = p @ turn.T + V(at)
    faces = [[r * k + i, r * k + (i + 1) % k, (r + 1) * k + (i + 1) % k, (r + 1) * k + i] for r in range(3) for i in range(k)]
    faces += [[4 * k, (i + 1) % k, i, i] for i in range(k)] + [[4 * k + 1, 3 * k + i, 3 * k + (i + 1) % k, 3 * k + (i + 1) % k] for i in range(k)]
    m.add(p, faces, mat, None, tone, False)
    # Worn lines of writing.
    for i in range(3):
        z = height * (.62 - .12 * i)
        if z < height * (1 - cut) - .06:
            w = width * m.r.uniform(.45, .7)
            q = V([[thick / 2 + .002, -w / 2, z], [thick / 2 + .002, w / 2, z], [thick / 2 + .002, w / 2, z + .018], [thick / 2 + .002, -w / 2, z + .018]])
            m.add(q @ turn.T + V(at), [[0, 1, 2, 3]], "dark", None, 1.0, False)


def around(m, r, n, size=.15, flat=1.0):
    m.tufts([(math.cos(a) * r * m.r.uniform(.7, 1.2), math.sin(a) * r * flat * m.r.uniform(.7, 1.2), 0) for a in m.r.uniform(0, 6.3, n)], size, 11)


@piece
def grave_round(n):
    m = Model(101)
    mound(m, .05, 1.15, -.34, .34)
    slab(m, .46, .62, .13, lean=(-7, 3), tone=.85)
    around(m, .35, 9)
    render(n, m)


@piece
def grave_cross(n):
    m = Model(102)
    mound(m, .05, 1.10, -.32, .32, .07)
    m.box((0, 0, .06), (.34, .40, .13), "stone", jitter=.012, bevel=.02, tone=.8)
    m.box((0, 0, .50), (.12, .14, .84), "stone", (2, 5, 0), .008, .95, .02)
    m.box((.03, 0, .68), (.115, .50, .13), "stone", (2, 5, 0), .008, 1.0, .02)
    ring = V([[math.cos(a) * .17, math.sin(a) * .17] for a in np.linspace(0, 2 * math.pi, 21)])
    for p, q in zip(ring, ring[1:]):
        m.log((.03, p[0], .68 + p[1]), (.03, q[0], .68 + q[1]), .026, mat="stone", sides=6, wobble=.05, ends=None, tone=.8)
    around(m, .36, 10)
    render(n, m)


@piece
def grave_broken(n):
    m = Model(103)
    mound(m, .05, 1.0, -.30, .30, .06)
    slab(m, .48, .60, .14, lean=(6, -5), top="flat", cut=.42, tone=.8)
    m.box((.42, .10, .10), (.42, .34, .11), "stone", (24, 8, -5), .012, .9, .02)
    for _ in range(6):
        s = m.r.uniform(.03, .07)
        m.stone((m.r.uniform(.1, .5), m.r.uniform(-.35, .35), .03), (s, s, s * .7))
    around(m, .38, 10)
    render(n, m)


@piece
def grave_wood(n):
    m = Model(104)
    mound(m, .02, 1.05, -.30, .30, .10)
    m.log((0, 0, -.05), (-.07, .06, .78), .036, .030, "greywood")
    m.log((-.06, -.20, .50), (-.03, .24, .60), .028, .024, "greywood")
    m.ring((-.045, .04, .55), (-.1, .1, 1), .04, .011)
    around(m, .30, 7)
    render(n, m)


@piece
def open_grave(n):
    """Dug out from below. It is flat for the game: a black hole with earth thrown up around it."""
    m = Model(105)
    q = [(-.52, -.24, .012), (.50, -.27, .012), (.54, .22, .012), (-.49, .26, .012)]
    m.add(q, [[0, 1, 2, 3]], "dark", None, 1.0, False)
    r = m.r
    for _ in range(330):
        a = r.uniform(0, 2 * math.pi)
        edge = max(abs(math.cos(a)) / .56, abs(math.sin(a)) / .29)
        far = 1 / edge * r.uniform(.96, 1.50)
        s = r.uniform(.020, .062)
        m.stone((math.cos(a) * far, math.sin(a) * far, .012), (s, s, s * .55), "dirt" if r.random() < .5 else "soil", tone=r.uniform(.45, .9))
    m.box((.20, .37, .06), (.62, .18, .03), "plank", (14, 7, 4), tone=.7)
    m.box((-.50, -.36, .05), (.44, .15, .03), "plank", (-22, 5, 0), tone=.6)
    render(n, m, shadow=False)


@piece
def bones(n):
    m = Model(106)
    r = m.r
    for _ in range(9):
        a, x, y = r.uniform(0, 3.14), *r.normal(0, .22, 2)
        d = V([math.cos(a), math.sin(a), 0]) * r.uniform(.08, .16)
        p, q = V([x, y, .03]) - d, V([x, y, .035]) + d
        m.log(p, q, .013, .012, "bone", sides=6, ends=None)
        for e in (p, q):
            m.stone(e, (.024, .024, .02), "bone", .05)
    for i in range(6):
        a = np.linspace(.1, 2.6, 8)
        m.path([(.12 + i * .045, .10 + math.cos(t) * .09, .012 + math.sin(t) * .10) for t in a], [.009] * 8, "bone", 5)
    m.stone((-.20, .16, .075), (.082, .072, .075), "bone", .04, 1.15)
    m.stone((-.145, .195, .045), (.045, .045, .035), "bone", .04, 1.0)
    for k in (-1, 1):
        m.stone((-.140 + .022 * k, .222 - .020 * k, .085), (.020, .020, .020), "dark", 0)
    around(m, .30, 5, .10)
    render(n, m)


@piece
def crypt(n):
    """A small burial house with its door standing open."""
    m = Model(107)
    r = m.r
    L, W, H = 1.05, .85, 1.25
    m.box((0, 0, .07), (2 * L + .30, 2 * W + .30, .16), "block", jitter=.012, tone=.75, bevel=.03)
    m.box((L + .28, 0, .05), (.34, .80, .10), "block", jitter=.01, tone=.8, bevel=.02)
    z = .14
    while z < H:
        h = .185
        for fixed, along, half, across in (("y", 0, L, W), ("x", 1, W, L)):
            for sign in (1, -1):
                c = -half + r.uniform(-.12, 0)
                while c < half - .02:
                    w = min(r.uniform(.26, .46), half - c)
                    mid = c + w / 2
                    c += w
                    door = fixed == "x" and sign == 1 and abs(mid) < .36 and z < .98
                    if door or w < .05:
                        continue
                    at = (mid, sign * (across - .08), z + h / 2) if fixed == "y" else (sign * (across - .08), mid, z + h / 2)
                    size = (w - .012, .20, h - .012) if fixed == "y" else (.20, w - .012, h - .012)
                    m.box(at, size, "block", jitter=.008, tone=r.uniform(.6, 1.1), bevel=.018)
        z += h
    m.box((0, 0, .62), (2 * L - .4, 2 * W - .4, .9), "dark", tone=1)
    m.add([(L - .12, -.36, .14), (L - .12, .36, .14), (L - .12, .36, 1.02), (L - .12, -.36, 1.02)], [[0, 1, 2, 3]], "dark", None, 1.0, False)
    m.box((L + .02, 0, 1.10), (.30, 1.02, .17), "block", jitter=.01, tone=1.05, bevel=.025)
    for s in (1, -1):
        m.box((L + .02, s * .44, .60), (.20, .15, .92), "block", jitter=.01, tone=.95, bevel=.02)
    m.planks((L + .02, .37, .15), (0, 0, .84), (.44, .40, 0), 4, .05, "greywood")
    for i in range(7):                                   # stone slabs on the roof, up to the ridge
        for s in (1, -1):
            y0, y1 = s * (W + .16), 0
            x = -L - .16 + i * (2 * L + .32) / 7
            w = (2 * L + .32) / 7 - .012
            for k in range(3):
                a, b = k / 3, (k + 1) / 3 + .06
                p, q = V([y0 * (1 - a), H + .02 + .62 * a + .03]), V([y0 * (1 - b), H + .02 + .62 * b])
                pts = V([[x, p[0], p[1]], [x + w, p[0], p[1]], [x + w, q[0], q[1]], [x, q[0], q[1]]])
                low = pts - [0, 0, .06]
                tone = r.uniform(.55, 1.05)
                if r.random() < .06:
                    continue
                m.add(np.concatenate([low, pts]), [[4, 5, 6, 7], [7, 6, 5, 4], [0, 1, 5, 4], [4, 5, 1, 0], [0, 4, 7, 3], [1, 2, 6, 5], [5, 6, 2, 1]], "stone", None, tone, False)
    for x in (L + .02, -L - .02):
        m.add([(x, -W, H), (x, W, H), (x, 0, H + .60)], [[0, 1, 2, 2], [2, 1, 0, 0]], "block", None, .8, False)
    m.box((L + .05, 0, H + .86), (.09, .10, .46), "stone", tone=.95, bevel=.015)
    m.box((L + .05, 0, H + .94), (.085, .32, .09), "stone", tone=.95, bevel=.015)
    k = 900
    x = r.normal(-.5, .35, k)
    m.leaves(np.stack([x, np.full(k, W + .04), np.abs(r.normal(0, .5, k))], 1), .05, up=.1)
    m.tufts([(r.uniform(-L, L), W + .22, 0) for _ in range(12)] + [(-L + .1, r.uniform(-W, W), 0) for _ in range(4)] + [(L + .3, s * r.uniform(.55, .9), 0) for s in (1, -1) for _ in range(3)])
    render(n, m)


def ruin(seed, window=False, low=False):
    """Two tiles of an abbey wall along x, broken off at the top."""
    m = Model(seed)
    r = m.r
    high = lambda x: ((.55 + .25 * math.sin(x * 3 + seed)) if low else 1.9 + .45 * math.sin(x * 2.1 + seed * 1.7) + .22 * math.sin(x * 5.3 + seed))
    if window:
        high = lambda x: 2.45 - .5 * max(0, abs(x - 1.0) - .62) * 3 + .10 * math.sin(x * 9)
    z = 0.0
    while z < 2.9:
        h = r.uniform(.17, .22)
        x = r.uniform(-.14, 0)
        while x < 2.0:
            w = r.uniform(.24, .44)
            c = x + w / 2
            x += w
            if z + h > high(c) or c > 2.05:
                continue
            if window and z + h / 2 > .72:               # a tall pointed opening
                half = .34 if z < 1.55 else .34 * max(0, 1 - ((z + h / 2 - 1.55) / .62) ** 1.6)
                if abs(c - 1.0) < half + .10:
                    continue
            m.box((c, 0, z + h / 2), (w - .012, .36, h - .012), "block", jitter=.010, tone=r.uniform(.55, 1.05), bevel=.02)
        z += h
    if window:
        for s in (1, -1):                                # the carved frame
            pts = [(1.0 + s * .37, 0, .74), (1.0 + s * .37, 0, 1.55), (1.0 + s * .29, 0, 1.86), (1.0 + s * .14, 0, 2.08), (1.0, 0, 2.20)]
            for a, b in zip(pts, pts[1:]):
                m.log(a, b, .085, mat="block", sides=6, wobble=.04, ends=None, tone=1.0)
        m.log((1.0, 0, .74), (1.0, 0, 1.52), .035, mat="block", sides=6, wobble=.05, tone=.9)
        for s in (1, -1):
            m.path([(1.0, 0, 1.50), (1.0 + s * .16, 0, 1.72), (1.0 + s * .30, 0, 1.80)], [.033] * 3, "block", 6)
        m.box((1.0, 0, .72), (.95, .48, .10), "block", tone=1.05, bevel=.02)
    for _ in range(12 if not low else 18):
        s = r.uniform(.05, .13)
        m.stone((r.uniform(0, 2), r.choice([-1, 1]) * r.uniform(.25, .48), s * .4), (s * 1.2, s, s * .7), "block")
    k = 500
    c0 = r.uniform(.3, 1.7)
    m.leaves(np.stack([r.normal(c0, .22, k), np.full(k, .20), np.abs(r.normal(0, .55, k)).clip(0, high(c0))], 1), .05, up=.1)
    m.tufts([(r.uniform(0, 2), r.choice([-1, 1]) * r.uniform(.25, .4), 0) for _ in range(13)])
    return m


PIECES["ruin_x1"] = lambda n: render(n, ruin(111))
PIECES["ruin_x2"] = lambda n: render(n, ruin(112))
PIECES["ruin_x3"] = lambda n: render(n, ruin(113, low=True))
PIECES["ruin_window_x"] = lambda n: render(n, ruin(114, window=True))
PIECES["ruin_y1"] = lambda n: render(n, ruin(121).swapped())
PIECES["ruin_y2"] = lambda n: render(n, ruin(122).swapped())
PIECES["ruin_y3"] = lambda n: render(n, ruin(123, low=True).swapped())
PIECES["ruin_window_y"] = lambda n: render(n, ruin(124, window=True).swapped())


@piece
def ruin_pillar(n):
    m = Model(131)
    r = m.r
    m.box((0, 0, .10), (.62, .62, .20), "block", tone=.8, bevel=.03)
    z = .20
    while z < 1.75:
        h = r.uniform(.22, .30)
        m.lathe((r.uniform(-.012, .012), r.uniform(-.012, .012), z), [(.0, 0), (.225, .0), (.235, .02), (.235, h - .025), (.222, h - .005), (0, h - .004)], "block", 14, .03, r.uniform(.65, 1.05))
        z += h
    m.stone((.03, 0, z), (.20, .19, .10), "block", tone=.9)
    for _ in range(7):
        s = r.uniform(.05, .12)
        a = r.uniform(0, 6.3)
        m.stone((math.cos(a) * .45, math.sin(a) * .45, s * .4), (s, s, s * .7), "block")
    around(m, .42, 9)
    render(n, m)


@piece
def gallows(n):
    m = Model(132)
    m.log((0, 0, -.05), (.02, 0, 2.35), .075, .065, "greywood")
    m.log((-.12, .02, 2.20), (1.10, 0, 2.28), .058, .050, "greywood")
    m.log((.02, 0, 1.72), (.52, 0, 2.22), .036, .034, "greywood")
    for s in (1, -1):
        m.log((0, s * .45, 0), (.01, 0, .62), .040, .036, "greywood")
    m.log((-.45, 0, 0), (.01, 0, .62), .040, .036, "greywood")
    m.path([(.92, 0, 2.25), (.925, .01, 1.90), (.92, 0, 1.62)], [.012] * 3, "rope", 6)
    m.ring((.92, 0, 1.52), (1, 1, 0), .085, .012)
    for x in (.88, .93, .97):
        m.ring((x, 0, 2.26), (1, 0, .05), .062, .012)
    around(m, .40, 12)
    render(n, m)


def iron_fence(seed):
    """Two tiles of rusty railings along x."""
    m = Model(seed)
    r = m.r
    for z in (.18, .72):
        m.log((0, 0, z), (2.0, 0, z + r.uniform(-.02, .02)), .016, mat="iron", sides=6, wobble=.04, tone=.6)
    for i in range(13):
        if r.random() < .13:
            continue
        x = .08 + i * .153
        lean = r.normal(0, .03)
        m.log((x, 0, 0), (x + lean, r.normal(0, .02), .94), .013, .012, "iron", .10, 6, .04, tone=r.uniform(.45, .8))
    m.box((0, 0, .30), (.16, .16, .62), "block", tone=.8, bevel=.02)
    m.box((0, 0, .64), (.21, .21, .07), "block", tone=.9, bevel=.02)
    m.tufts([(r.uniform(.1, 1.95), r.uniform(-.12, .12), 0) for _ in range(12)])
    return m


PIECES["iron_fence_x1"] = lambda n: render(n, iron_fence(141))
PIECES["iron_fence_x2"] = lambda n: render(n, iron_fence(142))
PIECES["iron_fence_y1"] = lambda n: render(n, iron_fence(151).swapped())
PIECES["iron_fence_y2"] = lambda n: render(n, iron_fence(152).swapped())


if __name__ == "__main__":
    names = sys.argv[1:]
    if len(names) == 1:
        PIECES[names[0]](names[0])
    else:                                                # one process for each piece, a few at a time
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max(1, os.cpu_count() // 2)) as pool:
            for done in pool.map(lambda n: subprocess.run([sys.executable, os.path.abspath(__file__), n]), names or list(PIECES)):
                done.check_returncode()
