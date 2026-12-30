"""Models and renders the cathedral above ground and the cellar under it, in assets/camp.

Needs the same as make_camp_art.py. Run: python make_cellar_art.py [names ...]
"""
import math, sys
import numpy as np
from make_camp_art import Model, render
from make_wild_art import ruin

PIECES = {}


def piece(fn):
    PIECES[fn.__name__] = fn
    return fn


def floor(name, seed):
    """Two by two tiles of worn flagstones, lying flat."""
    m = Model(seed)
    r = m.r
    m.box((1, 1, .02), (2.0, 2.0, .02), "block", jitter=0, tone=.3, bevel=0)
    y = 0.0
    for row in range(3):
        x = 0.0
        while x < 1.99:
            w = min(r.uniform(.5, .85), 2 - x)
            if 2 - x - w < .28:
                w = 2 - x
            m.box((x + w / 2, y + 1 / 3, .045), (w - .03, 2 / 3 - .03, .04), "block", jitter=.004, tone=r.uniform(.7, 1.0), bevel=.012)
            x += w
        y += 2 / 3
    for _ in range(9):
        s = r.uniform(.015, .04)
        m.stone((r.uniform(.1, 1.9), r.uniform(.1, 1.9), .065), (s, s, s * .5), "block", tone=.7)
    render(name, m, shadow=False)


def wall(seed, high):
    """Two tiles of cellar wall along x."""
    m = Model(seed)
    r = m.r
    z = 0.0
    while z < high - .05:
        h = min(r.uniform(.18, .24), high - z)
        x = 0.0
        while x < 1.99:
            w = min(r.uniform(.3, .55), 2 - x)
            if 2 - x - w < .15:
                w = 2 - x
            m.box((x + w / 2, 0, z + h / 2), (w - .012, .30, h - .012), "block", jitter=.009, tone=r.uniform(.5, .9), bevel=.02)
            x += w
        z += h
    for x in (.5, 1.5):                                  # the capping stones
        m.box((x, 0, high + .03), (.99, .38, .08), "block", jitter=.008, tone=r.uniform(.7, .95), bevel=.02)
    for _ in range(5):
        s = r.uniform(.04, .09)
        m.stone((r.uniform(.1, 1.9), r.choice([-1, 1]) * r.uniform(.2, .3), s * .4), (s * 1.2, s, s * .7), "block")
    return m


for n, seed in (("1", 41), ("2", 42)):
    PIECES["cellar_floor" + n] = lambda name, seed=seed: floor(name, seed)
    PIECES["cellar_wall_x" + n] = lambda name, seed=seed: render(name, wall(seed + 10, 1.45))
    PIECES["cellar_wall_y" + n] = lambda name, seed=seed: render(name, wall(seed + 20, 1.45).swapped())
PIECES["cellar_low_x"] = lambda name: render(name, wall(71, .32))
PIECES["cellar_low_y"] = lambda name: render(name, wall(72, .32).swapped())


@piece
def cellar_stairs(n):
    """A flight of steps up to the daylight, rising towards -y."""
    m = Model(81)
    for i in range(7):
        h = .17 * (i + 1)
        m.box((0, .75 - i * .25, h / 2), (1.3, .25, h), "block", jitter=.006, tone=.55 + .06 * i, bevel=.02)
    for x in (-.78, .78):
        for i in range(4):
            h = .35 + .34 * i
            m.box((x, .66 - i * .44, h / 2), (.24, .44, h), "block", jitter=.008, tone=m.r.uniform(.55, .85), bevel=.02)
    render(n, m)


@piece
def cellar_door(n):
    """In the ground above: an opening with a stone rim, and steps leading down into the dark."""
    m = Model(82)
    m.box((0, 0, .005), (1.5, 1.9, .02), "dark", jitter=0, tone=1.0, bevel=0)
    for i in range(4):
        m.box((0, .72 - i * .27, .09 - i * .022), (1.3, .25, .03), "block", jitter=.006, tone=.75 - .2 * i, bevel=.01)
    for x in (-.86, .86):
        for i in range(3):
            m.box((x, -.66 + i * .66, .17), (.24, .64, .34), "block", jitter=.01, tone=m.r.uniform(.6, .95), bevel=.03)
    for i in range(3):
        m.box((-.5 + i * .5, -1.07, .27), (.49, .24, .54), "block", jitter=.012, tone=m.r.uniform(.6, .95), bevel=.03)
    render(n, m)


@piece
def sarcophagus(n):
    m = Model(83)
    m.box((0, 0, .08), (.95, 1.75, .16), "block", tone=.6, bevel=.03)
    m.box((0, 0, .36), (.74, 1.52, .42), "block", tone=.75, bevel=.03)
    m.box((.05, -.06, .62), (.86, 1.64, .12), "block", turn=(0, 0, 5), tone=.95, bevel=.04)
    m.box((.05, -.06, .70), (.14, .9, .05), "block", turn=(0, 0, 5), tone=.6)
    m.box((.05, -.30, .70), (.46, .13, .05), "block", turn=(0, 0, 5), tone=.6)
    render(n, m)


@piece
def cathedral_tower(n):
    """The broken corner tower of the cathedral, with tall windows and buttresses."""
    m = Model(84)
    r = m.r
    high = lambda a: 4.4 + .7 * math.sin(a * 2 + 1) + .3 * math.sin(a * 7)
    side = 1.9
    for face in range(4):
        z = 0.0
        while z < 5.6:
            h = r.uniform(.2, .26)
            t = -side / 2
            while t < side / 2 - .01:
                w = min(r.uniform(.3, .5), side / 2 - t)
                c = t + w / 2
                t += w
                if z + h > high(face + c):
                    continue
                window = any(low < z + h / 2 < low + .95 and abs(c) < .30 * min(1, (low + .95 - z - h / 2) / .35) + .04 for low in (1.0, 2.7))
                p = [(c, side / 2), (side / 2, -c), (-c, -side / 2), (-side / 2, c)][face]
                if window:
                    continue
                size = (w - .012, .28, h - .012) if face % 2 == 0 else (.28, w - .012, h - .012)
                m.box((p[0], p[1], z + h / 2), size, "block", jitter=.01, tone=r.uniform(.5, 1.0), bevel=.02)
            z += h
    m.box((0, 0, 1.7), (1.5, 1.5, 3.4), "dark", jitter=0, bevel=0)
    for x, y in ((1, 1), (1, -1), (-1, 1)):
        for i, (w, hh) in enumerate(((.55, 1.3), (.42, 2.4), (.3, 3.2))):
            m.box((x * (side / 2 + .04), y * (side / 2 + .04), hh / 2), (w, w, hh), "block", jitter=.012, tone=.7 + .1 * i, bevel=.04)
    for _ in range(26):
        s = r.uniform(.07, .2)
        a = r.uniform(0, 6.3)
        m.stone((math.cos(a) * r.uniform(1.25, 1.7), math.sin(a) * r.uniform(1.25, 1.7), s * .4), (s * 1.2, s, s * .7), "block")
    render(n, m)


# ---------------------------------------------------------------- the crypt of the mini boss

def pointed(x, half, spring, rise, n=9):
    """The line of a pointed arch over x, from the left foot to the right one: (x, z) points."""
    t = np.linspace(0, 1, n)
    left = [(x - half * math.cos(a * math.pi / 2), spring + rise * math.sin(a * math.pi / 2) ** .8) for a in t]
    return left + [(2 * x - px, pz) for px, pz in left[-2::-1]]


def arch(m, x, y, half, spring, rise, thick, foot=0.0, mat="crypt", tone=1.0):
    line = [(x - half, foot)] + pointed(x, half, spring, rise) + [(x + half, foot)]
    for (ax, az), (bx, bz) in zip(line, line[1:]):
        if math.hypot(bx - ax, bz - az) > .001:
            m.log((ax, y, az), (bx, y, bz), thick, mat=mat, sides=6, wobble=.02, ends=None, tone=tone)


def ashlar(m, high, depth=.30, hole=None):
    """Courses of large dressed stones along x, from 0 to 2."""
    r = m.r
    z = 0.0
    row = 0
    while z < high - .05:
        h = min(.29, high - z)
        x = 0.0
        w = .28 if row % 2 else .52
        while x < 1.99:
            w = min(w, 2 - x)
            if not (hole and hole(x + w / 2, z + h / 2)):
                m.box((x + w / 2, 0, z + h / 2), (w - .008, depth, h - .008), "crypt", jitter=.004, tone=r.uniform(.6, .95), bevel=.018)
            x += w
            w = r.uniform(.42, .62)
        z += h
        row += 1


def crypt_wall(seed, gate=False):
    """Two tiles of tall wall with a blind pointed arch, or a barred gateway, facing +y."""
    m = Model(seed)
    open_arch = lambda x, z: abs(x - 1) < .66 and z < 1.25 + .65 * max(0, 1 - (abs(x - 1) / .66) ** 2)
    ashlar(m, 2.32, hole=open_arch if gate else None)
    arch(m, 1.0, .17, .70, 1.2, .72, .065)
    arch(m, 1.0, .17, .58, 1.2, .62, .035, tone=.7)
    for x in (0.0, 2.0):                                  # a half column where two pieces meet
        m.lathe((x, .15, 0), [(0, 0), (.17, 0), (.17, .16), (.11, .2), (.105, 2.0), (.17, 2.14), (.18, 2.26), (0, 2.27)], "crypt", 12, 0, 1.0)
    m.box((1, .02, 2.38), (2.04, .42, .12), "crypt", jitter=.004, tone=1.05, bevel=.03)
    if gate:
        m.box((1, -.16, .95), (1.4, .04, 1.9), "dark", jitter=0, bevel=0)
        for i in range(8):
            x = .42 + i * .166
            top = 1.25 + .65 * max(0, 1 - (abs(x - 1) / .66) ** 2)
            m.log((x, .02, 0), (x, .02, top), .022, mat="iron", sides=6, wobble=0, tone=1.1)
        for z in (.35, .95, 1.5):
            m.log((.36, .02, z), (1.64, .02, z), .024, mat="iron", sides=6, wobble=0)
    return m


PIECES["crypt_wall_x1"] = lambda n: render(n, crypt_wall(201))
PIECES["crypt_wall_x2"] = lambda n: render(n, crypt_wall(202))
PIECES["crypt_wall_y1"] = lambda n: render(n, crypt_wall(203).swapped())
PIECES["crypt_wall_y2"] = lambda n: render(n, crypt_wall(204).swapped())
PIECES["crypt_gate_y"] = lambda n: render(n, crypt_wall(205, gate=True).swapped())


def crypt_floor(name, seed):
    """Two by two tiles of large, cracked, damp flagstones."""
    m = Model(seed)
    r = m.r
    m.box((1, 1, .02), (2.0, 2.0, .02), "crypt_floor", jitter=0, tone=.35, bevel=0)
    split = r.uniform(.85, 1.15)
    for y0, y1 in ((0, split), (split, 2)):
        x0 = r.uniform(.8, 1.2)
        for a, b in ((0, x0), (x0, 2)):
            m.box(((a + b) / 2, (y0 + y1) / 2, .045), (b - a - .022, y1 - y0 - .022, .04), "crypt_floor", jitter=.002, tone=r.uniform(.75, 1.0), bevel=.01)
    for _ in range(3):                                    # cracks
        p = r.uniform(.3, 1.7, 2)
        way = r.uniform(0, 6.3)
        for _ in range(5):
            way += r.uniform(-.8, .8)
            q = np.clip(p + np.array([math.cos(way), math.sin(way)]) * .13, .03, 1.97)
            m.log((p[0], p[1], .064), (q[0], q[1], .064), .006, mat="dark", sides=4, wobble=0, ends=None)
            p = q
    render(name, m, shadow=False)


PIECES["crypt_floor1"] = lambda n: crypt_floor(n, 211)
PIECES["crypt_floor2"] = lambda n: crypt_floor(n, 212)


def stain(m, x, y, size, z=.068):
    a = np.linspace(0, 2 * np.pi, 22)[:-1]
    rad = size * m.r.uniform(.55, 1.25, len(a))
    p = [(x + math.cos(t) * q, y + math.sin(t) * q, z) for t, q in zip(a, rad)] + [(x, y, z)]
    m.add(p, [[i, (i + 1) % len(a), len(a)] for i in range(len(a))], "blood", None, 1.0, False)
    for _ in range(14):
        t, q = m.r.uniform(0, 6.3), size * m.r.uniform(1.2, 2.2)
        s = m.r.uniform(.012, .035)
        cx, cy = x + math.cos(t) * q, y + math.sin(t) * q
        m.add([(cx - s, cy, z), (cx, cy - s, z), (cx + s, cy, z), (cx, cy + s, z)], [[0, 1, 2, 3]], "blood", None, 1.0, False)


@piece
def crypt_circle(n):
    """The circle painted in blood on the floor."""
    m = Model(221)
    for rad, thick in ((1.75, .030), (1.45, .018)):
        m.ring((0, 0, .066), (0, 0, 1), rad, thick, "blood", n=64, tone=1.2)
    pts = [(1.45 * math.cos(math.radians(72 * i * 2 + 45)), 1.45 * math.sin(math.radians(72 * i * 2 + 45)), .07) for i in range(6)]
    for a, b in zip(pts, pts[1:]):
        m.log(a, b, .018, mat="blood", sides=4, wobble=.15, ends=None, tone=1.2)
    for i in range(10):
        t = math.radians(i * 36 + 9)
        for off in (-.04, .06):
            m.log((1.53 * math.cos(t + off), 1.53 * math.sin(t + off), .068), (1.68 * math.cos(t), 1.68 * math.sin(t), .068), .012, mat="blood", sides=4, ends=None, tone=1.2)
    stain(m, .3, -.2, .28)
    stain(m, -1.1, .9, .16)
    render(n, m, shadow=False)


@piece
def crypt_pillar(n):
    m = Model(231)
    m.box((0, 0, .09), (.78, .78, .18), "crypt", jitter=.004, tone=.85, bevel=.03)
    m.box((0, 0, .24), (.62, .62, .12), "crypt", jitter=.003, tone=1.0, bevel=.04)
    m.lathe((0, 0, .28), [(0, 0), (.27, 0), (.28, .08), (.21, .14), (.21, 1.78), (.24, 1.82), (.22, 1.88), (.25, 1.96), (.36, 2.16), (0, 2.17)], "crypt", 16, 0, .95)
    for x, y in ((.2, .2), (.2, -.2), (-.2, .2)):
        m.log((x, y, .3), (x, y, 2.12), .062, mat="crypt", sides=8, wobble=.01, tone=1.05)
    for i in range(12):                                   # leaves on the capital
        t = i / 12 * 6.283
        m.stone((math.cos(t) * .29, math.sin(t) * .29, 2.34), (.055, .055, .08), "crypt", tone=1.15)
    m.box((0, 0, 2.52), (.80, .80, .14), "crypt", jitter=.004, tone=1.05, bevel=.03)
    render(n, m)


def candle(m, x, y, z, high, thick=.028):
    m.log((x, y, z), (x, y, z + high), thick, mat="wax", sides=8, wobble=.04, ends="wax", tone=m.r.uniform(.8, 1.1))
    m.lathe((x, y, z + high), [(0, 0), (thick * .55, .03), (thick * .35, .065), (0, .115)], "flame", 8, 0, 1.0)


@piece
def crypt_candles(n):
    """A standing iron candlestick."""
    m = Model(241)
    for i in range(3):
        a = i * 2.09 + .5
        m.path([(math.cos(a) * .24, math.sin(a) * .24, .02), (math.cos(a) * .08, math.sin(a) * .08, .12), (0, 0, .2)], [.022] * 3, "iron", 6)
    m.log((0, 0, .12), (0, 0, 1.12), .025, mat="iron", sides=8, wobble=0)
    for dx, dz in ((-.2, 1.08), (0, 1.2), (.2, 1.08)):
        m.path([(0, 0, .98), (dx * .7, -dx * .7, 1.0), (dx, -dx, dz)], [.016] * 3, "iron", 6)
        m.lathe((dx, -dx, dz), [(0, 0), (.06, 0), (.065, .03), (0, .031)], "iron", 10)
        candle(m, dx, -dx, dz + .03, .16)
    render(n, m)


@piece
def crypt_wax(n):
    """A cluster of candles burnt down on the floor."""
    m = Model(242)
    for _ in range(9):
        x, y = m.r.uniform(-.22, .22, 2)
        candle(m, x, y, .06, m.r.uniform(.05, .24), m.r.uniform(.022, .04))
    m.lathe((0, 0, .06), [(0, 0), (.3, 0), (.24, .015), (0, .02)], "wax", 14, .2, .6)
    render(n, m, shadow=False)


@piece
def crypt_lantern(n):
    """An iron lantern hanging on a long chain."""
    m = Model(243)
    for i in range(20):
        m.ring((0, 0, 2.25 + i * .085), (1, 0, 0) if i % 2 else (0, 1, 0), .038, .009, "iron", n=10)
    m.lathe((0, 0, 1.62), [(0, 0), (.04, .02), (.17, .09), (.17, .12), (0, .13)], "iron", 6)
    m.lathe((0, 0, 2.08), [(0, 0), (.2, 0), (.2, .03), (.05, .16), (0, .2)], "iron", 6)
    for i in range(6):
        a = i / 6 * 6.283
        m.log((math.cos(a) * .155, math.sin(a) * .155, 1.72), (math.cos(a) * .165, math.sin(a) * .165, 2.1), .013, mat="iron", sides=5, wobble=0)
    candle(m, 0, 0, 1.75, .14, .05)
    render(n, m, shadow=False)


@piece
def crypt_shrine(n):
    """A niche in the back wall with a robed figure carved in stone, its head bowed."""
    m = Model(251)
    m.box((0, -.06, 1.3), (1.5, .14, 2.6), "crypt", jitter=.004, tone=.45, bevel=.02)
    for x in (-.72, .72):
        m.box((x, .08, .12), (.3, .34, .24), "crypt", tone=.9, bevel=.03)
        m.lathe((x, .08, .24), [(0, 0), (.11, 0), (.095, 1.7), (.15, 1.84), (.15, 1.9), (0, 1.91)], "crypt", 12)
        m.lathe((x, .08, 2.15), [(0, 0), (.1, 0), (.06, .2), (.085, .27), (0, .42)], "crypt", 8)
    arch(m, 0, .09, .66, 1.9, .9, .075, foot=1.9, tone=1.1)
    arch(m, 0, .06, .52, 1.9, .74, .04, foot=1.9, tone=.8)
    m.box((0, .10, .55), (.8, .42, .14), "crypt", tone=1.0, bevel=.03)
    m.lathe((0, .10, .62), [(0, 0), (.30, 0), (.24, .35), (.19, .80), (.24, 1.0), (.13, 1.13), (0, 1.14)], "crypt", 14, .05, 1.9)
    m.stone((0, .15, 1.86), (.13, .13, .16), "crypt", rough=.04, tone=2.0)
    m.lathe((0, .11, 1.76), [(.19, 0), (.17, .14), (.14, .27), (0, .36)], "crypt", 12, 0, 1.6)
    for s in (1, -1):
        m.path([(s * .22, .12, 1.62), (s * .2, .28, 1.33), (s * .03, .36, 1.45)], [.075, .065, .045], "crypt", 8, 1.8)
    for x in (-.45, -.33, .34, .47):
        candle(m, x, .26, .0, m.r.uniform(.16, .4))
    render(n, m)


@piece
def crypt_altar(n):
    """A stone tomb with a figure lying on it, and a red cloth thrown across."""
    m = Model(252)
    m.box((0, 0, .07), (1.9, .92, .14), "crypt", tone=.75, bevel=.03)
    m.box((0, 0, .42), (1.66, .72, .56), "crypt", tone=.9, bevel=.025)
    for x in (-.55, 0, .55):
        arch(m, x, .37, .17, .42, .16, .022, foot=.2, tone=1.2)
    m.box((0, 0, .76), (1.84, .86, .12), "crypt", tone=1.1, bevel=.035)
    m.box((-.66, 0, .86), (.24, .36, .09), "crypt", tone=1.0, bevel=.04)
    m.stone((-.64, 0, .96), (.12, .11, .10), "crypt", rough=.03, tone=1.3)
    m.log((-.50, 0, .92), (.20, 0, .91), .17, .12, "crypt", sides=10, wobble=.05, tone=1.2)
    for y in (-.07, .07):
        m.log((.18, y, .89), (.66, y, .87), .085, .06, "crypt", sides=8, tone=1.15)
        m.stone((.70, y, .91), (.05, .05, .08), "crypt", rough=.03, tone=1.2)
    for x, w in ((.16, .34),):
        m.box((x, 0, 1.03), (w, .56, .04), "drape", jitter=.008, tone=1.0)
        for y in (-.45, .45):
            m.box((x, y * .74, .99), (w, .28, .035), "drape", turn=(-22 if y > 0 else 22, 0, 0), jitter=.008, tone=.95)
            m.box((x, y, .66), (w * .95, .035, .62), "drape", jitter=.014, tone=.85)
    stain(m, .2, .75, .16, z=.012)
    for x in (-.8, .82):
        candle(m, x, .28, .82, .2)
    render(n, m)


@piece
def crypt_skulls(n):
    m = Model(261)
    r = m.r
    def skull(x, y, z, turn):
        m.stone((x, y, z), (.085, .08, .075), "bone", rough=.05, tone=r.uniform(.75, 1.1))
        fx, fy = math.cos(turn), math.sin(turn)
        m.stone((x + fx * .055, y + fy * .055, z - .045), (.045, .045, .035), "bone", rough=.05, tone=.8)
        for s in (-1, 1):
            m.stone((x + fx * .072 - fy * s * .028, y + fy * .072 + fx * s * .028, z + .004), (.020, .020, .020), "dark", rough=0, tone=1)
    for x, y, z in ((0, 0, .08), (.17, .03, .08), (-.16, .06, .08), (.05, .17, .08), (.02, -.16, .08), (.08, .07, .2), (-.07, .02, .2), (.01, .02, .31), (.36, -.14, .07), (-.3, -.2, .07)):
        skull(x, y, z, r.uniform(-.2, 1.8))
    for _ in range(7):
        a = r.uniform(0, 6.3)
        x, y = math.cos(a) * r.uniform(.2, .42), math.sin(a) * r.uniform(.2, .42)
        b = r.uniform(0, 6.3)
        m.log((x, y, .03), (x + math.cos(b) * .24, y + math.sin(b) * .24, .03), .022, mat="bone", sides=6, wobble=.1)
    render(n, m)


def crypt_low(seed):
    """The low wall at the near sides of the crypt, so that nothing is hidden."""
    m = Model(seed)
    ashlar(m, .30)
    m.box((1, 0, .34), (2.0, .38, .09), "crypt", jitter=.005, tone=1.0, bevel=.025)
    return m


PIECES["crypt_low_x"] = lambda n: render(n, crypt_low(271))
PIECES["crypt_low_y"] = lambda n: render(n, crypt_low(272).swapped())


# ---------------------------------------------------------------- stairs in the crypt's stone

@piece
def crypt_stairs(n):
    """A flight of steps up, rising towards -y."""
    m = Model(281)
    for i in range(7):
        h = .17 * (i + 1)
        m.box((0, .75 - i * .25, h / 2), (1.3, .25, h), "crypt", jitter=.004, tone=.7 + .06 * i, bevel=.02)
    for x in (-.78, .78):
        for i in range(4):
            h = .35 + .34 * i
            m.box((x, .66 - i * .44, h / 2), (.24, .44, h), "crypt", jitter=.005, tone=m.r.uniform(.65, .95), bevel=.02)
    render(n, m)


@piece
def crypt_down(n):
    """An opening in the floor with a stone rim, and steps down into the dark."""
    m = Model(282)
    m.box((0, 0, .075), (1.5, 1.9, .01), "dark", jitter=0, tone=1.0, bevel=0)
    for i in range(4):
        m.box((0, .72 - i * .27, .13 - i * .012), (1.3, .25, .02), "crypt", jitter=.004, tone=.85 - .2 * i, bevel=.008)
    for x in (-.86, .86):
        for i in range(3):
            m.box((x, -.66 + i * .66, .19), (.24, .64, .34), "crypt", jitter=.006, tone=m.r.uniform(.75, 1.05), bevel=.03)
    for i in range(3):
        m.box((-.5 + i * .5, -1.07, .29), (.49, .24, .54), "crypt", jitter=.008, tone=m.r.uniform(.75, 1.05), bevel=.03)
    render(n, m)


# ---------------------------------------------------------------- the nave

def lancet(m, x, y, foot, spring, half, rise):
    """A tall window of coloured glass in a wall that faces +y, with its stone frame."""
    r = m.r
    z = foot
    top = spring + rise
    while z < top - .03:
        h = .14
        reach = half if z < spring else half * max(0, 1 - ((z + h / 2 - spring) / rise) ** 1.7)
        k = max(1, int(round(reach * 2 / .12)))
        for i in range(k):
            w = reach * 2 / k
            mat = ("glass_blue", "glass_red", "glass_blue", "glass_amber")[r.integers(0, 4)]
            m.box((x - reach + w * (i + .5), y, z + h / 2), (max(w - .018, .02), .02, h - .018), mat, jitter=0, tone=r.uniform(.7, 1.1), bevel=0)
        z += h
    arch(m, x, y + .02, half + .03, spring, rise, .045, foot=foot, tone=1.15)
    m.log((x, y + .03, foot), (x, y + .03, top - .12), .022, mat="crypt", sides=6, wobble=0, tone=.9)
    m.box((x, y + .04, foot - .04), (half * 2 + .2, .16, .08), "crypt", jitter=.003, tone=1.0, bevel=.02)


def nave_wall(seed, kind):
    """Two tiles of the nave's high wall, facing +y. kind is window, banner or plain."""
    m = Model(seed)
    ashlar(m, 3.2)
    for x in (0.0, 2.0):
        m.lathe((x, .15, 0), [(0, 0), (.18, 0), (.18, .18), (.11, .22), (.105, 2.85), (.17, 3.0), (.19, 3.14), (0, 3.15)], "crypt", 12, 0, 1.0)
    m.box((1, .02, 3.27), (2.04, .42, .13), "crypt", jitter=.004, tone=1.05, bevel=.03)
    if kind == "window":
        lancet(m, 1.0, .17, .95, 2.25, .36, .62)
    elif kind == "banner":
        banner(m, 1.0, .24, 2.75, 1.9)
        arch(m, 1.0, .17, .7, 2.3, .65, .05, foot=2.3)
    else:
        arch(m, 1.0, .17, .66, 1.5, .8, .06)
    return m


def banner(m, x, y, top, drop, wide=.62):
    """A torn red banner with a pale cross, hanging from an iron rod and facing +y."""
    n = 7
    for i in range(n):
        w = wide / n
        end = top - drop + m.r.uniform(-.02, .28)
        m.box((x - wide / 2 + w * (i + .5), y + .012 * math.sin(i * 1.9), (top + end) / 2), (w + .002, .025, top - end), "drape", jitter=.004, tone=1.15 + .2 * math.sin(i * 1.9), bevel=0)
    m.box((x, y + .035, top - drop * .40), (.07, .015, drop * .44), "linen", jitter=.002, tone=.9, bevel=0)
    m.box((x, y + .036, top - drop * .30), (wide * .55, .015, .07), "linen", jitter=.002, tone=.9, bevel=0)
    m.log((x - wide / 2 - .08, y, top), (x + wide / 2 + .08, y, top), .025, mat="iron", sides=6, wobble=0)


for _kind, _seeds in (("window", (291, 292)), ("banner", (293, 294)), ("plain", (295, 296))):
    PIECES["nave_%s_x" % _kind] = lambda n, k=_kind, s=_seeds[0]: render(n, nave_wall(s, k))
    PIECES["nave_%s_y" % _kind] = lambda n, k=_kind, s=_seeds[1]: render(n, nave_wall(s, k).swapped())


@piece
def nave_pew(n):
    """A long wooden bench with its back towards +y."""
    m = Model(301)
    m.box((0, 0, .34), (2.3, .38, .07), "brownwood", jitter=.004, tone=.85)
    m.box((0, .21, .55), (2.3, .06, .52), "brownwood", jitter=.004, tone=.95)
    m.box((0, .21, .83), (2.36, .11, .06), "brownwood", tone=1.0)
    for x in (-1.17, 0, 1.17):
        m.box((x, .02, .26), (.08, .50, .52), "brownwood", jitter=.004, tone=.9)
        m.box((x, .2, .64), (.09, .13, .40), "brownwood", tone=.9)
    render(n, m)


@piece
def nave_carpet(n):
    """A length of worn red runner, 2 tiles along y."""
    m = Model(302)
    m.box((0, 1, .07), (1.7, 2.0, .008), "drape", jitter=0, tone=.95, bevel=0)
    for x in (-.72, .72):
        m.box((x, 1, .077), (.06, 2.0, .004), "linen", jitter=0, tone=.55, bevel=0)
    render(n, m, shadow=False)


@piece
def nave_altar(n):
    """The high altar on its step, with its candles and a great cross behind."""
    m = Model(303)
    m.box((0, .15, .09), (3.4, 1.7, .18), "crypt", jitter=.004, tone=.9, bevel=.03)
    m.box((0, -.05, .25), (2.9, 1.2, .14), "crypt", jitter=.004, tone=1.0, bevel=.03)
    m.box((0, -.15, .65), (2.1, .66, .66), "crypt", tone=.95, bevel=.025)
    for x in (-.7, 0, .7):
        arch(m, x, .19, .22, .66, .2, .025, foot=.42, tone=1.2)
    m.box((0, -.15, 1.01), (2.3, .80, .08), "linen", jitter=.004, tone=.9)
    m.box((0, .27, .76), (.55, .02, .52), "drape", jitter=.006, tone=1.1)
    for i, x in enumerate((-1.0, -.82, -.62, -.42, .42, .62, .82, 1.0)):
        candle(m, x, -.02, 1.05, .16 + .09 * (i % 3), .035)
    m.log((0, -.42, 1.0), (0, -.42, 2.75), .055, mat="gold", sides=8, wobble=0)
    m.log((-.45, -.42, 2.3), (.45, -.42, 2.3), .05, mat="gold", sides=8, wobble=0)
    for x in (-1.55, 1.55):
        m.log((x, .1, .18), (x, .1, 1.25), .03, mat="iron", sides=8, wobble=0)
        m.lathe((x, .1, 1.25), [(0, 0), (.13, 0), (.14, .03), (0, .031)], "iron", 10)
        for dx, dy in ((-.07, 0), (.07, 0), (0, .08)):
            candle(m, x + dx, .1 + dy, 1.28, .2)
    render(n, m)


@piece
def nave_chandelier(n):
    """A wheel of candles on chains."""
    m = Model(304)
    m.ring((0, 0, 2.5), (0, 0, 1), .62, .035, "iron", n=28)
    m.ring((0, 0, 2.5), (0, 0, 1), .26, .02, "iron", n=16)
    for i in range(4):
        a = i * 1.5708 + .4
        m.log((math.cos(a) * .62, math.sin(a) * .62, 2.5), (-math.cos(a) * .62, -math.sin(a) * .62, 2.5), .014, mat="iron", sides=5, wobble=0)
        for j in range(12):
            t = j / 12
            m.ring((math.cos(a) * .62 * (1 - t), math.sin(a) * .62 * (1 - t), 2.5 + t * 1.3), (1, 0, 0) if j % 2 else (0, 1, 0), .035, .008, "iron", n=8)
    for i in range(10):
        a = i * .6283
        candle(m, math.cos(a) * .62, math.sin(a) * .62, 2.53, .13)
    render(n, m, shadow=False)


@piece
def crypt_shrine_y(n):
    """The carved figure in its niche, on a wall that faces +x."""
    import make_cellar_art as me
    keep, caught = me.render, []
    me.render = lambda name, m, **kw: caught.append(m)
    try:
        me.crypt_shrine(n)
    finally:
        me.render = keep
    render(n, caught[0].swapped())


# ---------------------------------------------------------------- the cathedral from outside
# Its door is at (0, 0). The front faces +y and the right side +x, which are the two that are seen.

S, T = "cathstone", "cathtrim"


def courses(m, x0, x1, y, z0, high, hole=None, along="x", tone=1.0, top=None, mat=S):
    """A face of dressed stones from z0 up. It runs along x at depth y, or along y at x = y."""
    r = m.r
    z = z0
    while z < high - .02:
        h = min(r.uniform(.25, .31), high - z)
        x = x0
        while x < x1 - .02:
            w = min(r.uniform(.40, .72), x1 - x)
            if x1 - x - w < .16:
                w = x1 - x
            c = x + w / 2
            if (not top or z + h <= top(c) + .1) and not (hole and hole(c, z + h / 2)):
                centre, size = ((c, y, z + h / 2), (w - .012, .3, h - .012)) if along == "x" else ((y, c, z + h / 2), (.3, w - .012, h - .012))
                m.box(centre, size, mat, jitter=.006, tone=r.uniform(.7, 1.05) * tone, bevel=.022)
            x += w
        z += h


def pointed_hole(c, half, foot, spring, rise):
    return lambda x, z: abs(x - c) < half and foot < z < spring + rise * max(0, 1 - (abs(x - c) / half) ** 1.6)


def any_of(*holes):
    return lambda x, z: any(h(x, z) for h in holes)


def cross(m, x, y, z, s=1.0, mat=T):
    m.box((x, y, z + .36 * s), (.11 * s, .11 * s, .72 * s), mat, jitter=.002, tone=1.15)
    m.box((x, y, z + .50 * s), (.44 * s, .10 * s, .11 * s), mat, jitter=.002, tone=1.15)


def spire(m, x, y, z, radius, high, sides=8, mat="slate"):
    m.lathe((x, y, z), [(0, 0), (radius, 0), (radius * 1.04, .10), (.04, high)], mat, sides, 0, .95)
    for i in range(sides):                                # the stone ribs
        a = i / sides * 6.283
        m.log((x + math.cos(a) * radius, y + math.sin(a) * radius, z + .08), (x, y, z + high), .035, .02, mat=T, sides=5, wobble=0)
    m.lathe((x, y, z + high - .05), [(0, 0), (.09, .06), (0, .16)], T, 8)
    cross(m, x, y, z + high + .05, .9)


def pinnacle(m, x, y, z, s=1.0):
    m.box((x, y, z + .25 * s), (.36 * s, .36 * s, .5 * s), T, jitter=.003, tone=.95, bevel=.02)
    for dx, dy in ((0, .19), (.19, 0)):
        m.box((x + dx * s, y + dy * s, z + .24 * s), (.16 * s if dy else .02, .02 if dy else .16 * s, .28 * s), "dark", jitter=0, bevel=0)
    m.box((x, y, z + .54 * s), (.46 * s, .46 * s, .08 * s), T, jitter=.002, tone=1.05, bevel=.015)
    m.lathe((x, y, z + .58 * s), [(0, 0), (.2 * s, 0), (.02 * s, .95 * s)], S, 8, 0, 1.1)
    for k in range(3):                                    # crockets
        rr = .2 * s * (1 - (k + 1) / 4)
        for a in (0, 1.571, 3.142, 4.712):
            m.stone((x + math.cos(a) * rr, y + math.sin(a) * rr, z + (.58 + .95 * (k + 1) / 4) * s), (.032 * s,) * 3, T, rough=.02, tone=1.1)
    m.stone((x, y, z + 1.56 * s), (.055 * s,) * 3, T, rough=.02, tone=1.15)


def statue(m, x, y, z, s=1.0):
    """A hooded figure on a bracket."""
    m.box((x, y, z), (.34 * s, .26 * s, .09 * s), T, tone=1.0, bevel=.02)
    m.lathe((x, y, z + .04 * s), [(0, 0), (.14 * s, 0), (.11 * s, .25 * s), (.085 * s, .50 * s), (.11 * s, .62 * s), (.05 * s, .70 * s), (0, .71 * s)], T, 10, .04, 1.2)
    m.stone((x, y + .015 * s, z + .80 * s), (.075 * s, .075 * s, .095 * s), T, rough=.03, tone=1.3)


def buttress(m, x, y, high, out=(0, 1), wide=.55, figure=False):
    steps = ((.95, high * .34), (.68, high * .66), (.42, high))
    for i, (d, h) in enumerate(steps):
        size = (wide - .05 * i, d, h) if out[1] else (d, wide - .05 * i, h)
        m.box((x + out[0] * d / 2, y + out[1] * d / 2, h / 2), size, S, jitter=.008, tone=.8 + .09 * i, bevel=.035)
        cap = (wide + .02 - .05 * i, d + .08, .09) if out[1] else (d + .08, wide + .02 - .05 * i, .09)
        m.box((x + out[0] * d / 2, y + out[1] * d / 2, h + .03), cap, T, jitter=.004, tone=1.05, bevel=.025)
    if figure:
        statue(m, x + out[0] * .80, y + out[1] * .80, steps[0][1] + .12, .95)
    pinnacle(m, x + out[0] * .2, y + out[1] * .2, high + .05, 1.0)


def window(m, x, y, foot, spring, half, rise, lights=2):
    """A tall window of warm glass with stone tracery, in a wall that faces +y."""
    r = m.r
    top = spring + rise
    z = foot
    while z < top - .04:
        h = .15
        reach = half if z < spring else half * max(0, 1 - ((z + h / 2 - spring) / rise) ** 1.6)
        k = max(1, int(round(reach * 2 / .13)))
        for i in range(k):
            w = reach * 2 / k
            mat = ("glass_amber", "glass_amber", "glass_red", "glass_amber", "glass_blue")[r.integers(0, 5)]
            m.box((x - reach + w * (i + .5), y - .09, z + h / 2), (max(w - .02, .02), .02, h - .02), mat, jitter=0, tone=r.uniform(.65, 1.05), bevel=0)
        z += h
    for k, (grow, depth, thick) in enumerate(((.05, .12, .05), (.15, .19, .065), (.25, .23, .045))):
        arch(m, x, y + depth, half + grow, spring, rise + grow * 1.3, thick, foot=foot, mat=T, tone=1.15 - .1 * k)
    for i in range(1, lights):
        bar = x - half + 2 * half * i / lights
        m.log((bar, y + .02, foot), (bar, y + .02, spring + rise * .45), .03, mat=T, sides=6, wobble=0, tone=1.1)
    for i in range(lights):
        c = x - half + 2 * half * (i + .5) / lights
        arch(m, c, y + .02, half / lights, spring - .1, rise * .42, .026, foot=spring - .1, mat=T, tone=1.1)
    m.ring((x, y + .02, spring + rise * .52), (0, 1, 0), half * .26, .028, T, n=14, tone=1.1)
    m.box((x, y + .14, foot - .06), (half * 2 + .6, .28, .11), T, jitter=.003, tone=1.05, bevel=.025)


def gable_coping(m, x, y, half, foot, peak, thick=.15, crockets=9):
    for side in (-1, 1):
        m.log((x + side * half, y, foot), (x, y, peak), thick, mat=T, sides=6, wobble=.01, tone=1.05)
        for i in range(1, crockets):
            t = i / crockets
            m.stone((x + side * half * (1 - t), y, foot + (peak - foot) * t + thick + .05), (.075, .075, .10), T, rough=.05, tone=1.15)


def gargoyle(m, x, y, z, out=(0, 1)):
    ex, ey = x + out[0] * .55, y + out[1] * .55
    m.log((x, y, z), (ex, ey, z + .02), .11, .07, T, sides=7, wobble=.08, tone=.9)
    m.stone((ex + out[0] * .07, ey + out[1] * .07, z + .05), (.10, .10, .085), T, rough=.12, tone=1.0)
    for s in (-1, 1):
        m.path([(x + out[0] * .2 + out[1] * s * .08, y + out[1] * .2 + out[0] * s * .08, z + .08),
                (x + out[0] * .1 + out[1] * s * .26, y + out[1] * .1 + out[0] * s * .26, z + .38),
                (x + out[1] * s * .18, y + out[0] * s * .18, z + .14)], [.05, .025, .02], T, 6)


def roof(m, cx, half, eave, ridge, y0, y1, sides=(-1, 1)):
    r = m.r
    slope = math.degrees(math.atan2(ridge - eave, half))
    rows = int(math.hypot(half, ridge - eave) / .36)
    for side in sides:
        for i in range(rows):
            t = (i + .5) / rows
            x, z = cx + side * half * (1 - t) * 1.03, eave - .05 + (ridge - eave) * t
            y = y0
            while y < y1:
                w = min(r.uniform(.34, .52), y1 - y + .1)
                m.box((x, y + w / 2, z), (math.hypot(half, ridge - eave) / rows + .09, w - .02, .05), "slate", turn=(0, side * slope, 0), jitter=.005, tone=r.uniform(.65, 1.15))
                y += w


def brazier(m, x, y):
    for i in range(3):
        a = i * 2.09
        m.log((x + math.cos(a) * .3, y + math.sin(a) * .3, 0), (x, y, .75), .03, mat="iron", sides=6, wobble=0)
    m.lathe((x, y, .7), [(0, 0), (.16, .02), (.30, .22), (.27, .24), (0, .12)], "iron", 10)
    for _ in range(14):
        dx, dy = m.r.uniform(-.17, .17, 2)
        m.lathe((x + dx, y + dy, .86), [(0, 0), (.055, .06), (.02, .17), (0, m.r.uniform(.24, .46))], "flame", 7, .1, 1.0)


NAVE, EAVE, RIDGE, AISLE, LOW, DEEP = 4.3, 6.2, 10.6, 6.9, 3.5, 11.0


@piece
def cathedral_front(n):
    """The nave and its two aisles, seen from before the door."""
    m = Model(311)
    r = m.r
    gable = lambda x: EAVE + (RIDGE - EAVE) * max(0, 1 - abs(x) / NAVE)
    door = pointed_hole(0, 1.75, -1, 2.5, 1.8)
    rose = lambda x, z: math.hypot(x, z - 6.55) < 1.62
    lancets = any_of(pointed_hole(-3.05, .50, 1.3, 3.9, .9), pointed_hole(3.05, .50, 1.3, 3.9, .9))
    crown = pointed_hole(0, .34, 8.7, 9.2, .42)
    # dark inside, so that the sky never shows through
    m.box((0, -DEEP / 2 - .35, EAVE / 2), (NAVE * 2 - .5, DEEP - 1.2, EAVE), "dark", jitter=0, bevel=0)
    for side in (-1, 1):
        m.box((side * (NAVE + AISLE) / 2, -DEEP / 2 - .6, LOW / 2), (AISLE - NAVE - .9, DEEP - 2.0, LOW), "dark", jitter=0, bevel=0)

    # the front of the nave
    courses(m, -NAVE, NAVE, -.15, 0, RIDGE, any_of(door, rose, lancets, crown), top=gable)
    gable_coping(m, 0, .02, NAVE + .1, EAVE, RIDGE + .1, .17, 11)
    cross(m, 0, 0, RIDGE + .2, 1.9)
    for z, thick in ((.45, .2), (5.0, .13), (8.35, .10)):
        for x0, x1 in ((-NAVE, -1.9), (1.9, NAVE)) if z < 1 else ((-NAVE, NAVE),):
            wide = (x1 - x0) if z < 8 else 2 * NAVE * (RIDGE - z) / (RIDGE - EAVE) - .3
            m.box(((x0 + x1) / 2, .06, z), (wide, .16 + thick * .4, thick), T, jitter=.003, tone=1.05, bevel=.025)

    # the portal: five arches one behind the other, with their columns, under a steep little gable
    for i in range(22):
        x = -1.45 + i * .138
        top = 2.5 + 1.45 * max(0, 1 - (abs(x) / 1.52) ** 1.7)
        m.box((x, -.55, top / 2), (.128, .07, top), "brownwood", jitter=.003, tone=r.uniform(.8, 1.1), bevel=.008)
    m.box((0, -.49, 1.7), (.05, .04, 3.4), "dark", jitter=0)
    for z in (.5, 1.45, 2.4):
        for s in (-1, 1):
            m.box((s * .76, -.49, z), (1.15, .035, .09), "iron", jitter=.002)
            m.ring((s * .2, -.45, 1.55), (0, 1, 0), .09, .018, "iron", n=12)
    for k in range(5):
        w, y = 1.52 + .13 * k, -.34 + .17 * k
        arch(m, 0, y, w, 2.5, 1.5 + .2 * k, .085 if k % 2 == 0 else .065, mat=T if k % 2 == 0 else S, tone=1.15 - .04 * k)
        for s in (-1, 1):
            m.box((s * w, y, 2.5), (.22, .2, .13), T, tone=1.2, bevel=.03)
            m.box((s * w, y, .14), (.22, .2, .28), T, tone=.9, bevel=.03)
    m.box((0, -.30, 3.0), (2.9, .08, .14), T, tone=1.1)
    for i, x in enumerate((-.9, -.45, 0, .45, .9)):
        statue(m, x, -.26, 3.10, .72 if i != 2 else .95)
    gable_coping(m, 0, .46, 2.45, 3.4, 5.75, .10, 8)
    cross(m, 0, .46, 5.82, .8)
    for s in (-1, 1):
        pinnacle(m, s * 2.45, .42, 3.2, 1.05)
        m.box((s * 2.45, .42, 1.6), (.36, .36, 3.2), S, jitter=.006, tone=.95, bevel=.04)
        statue(m, s * 2.45, .68, 1.45, 1.1)

    # the great rose window
    for rad, count, mats, size in ((1.33, 34, ("glass_red", "glass_amber", "glass_blue"), .25), (1.02, 26, ("glass_amber", "glass_red"), .25),
                                   (.70, 18, ("glass_blue", "glass_amber"), .25), (.38, 10, ("glass_amber", "glass_red"), .24), (.08, 4, ("glass_amber",), .2)):
        for i in range(count):
            a = i / count * 6.283
            m.box((math.cos(a) * rad, -.17, 6.55 + math.sin(a) * rad), (size, .03, size), mats[i % len(mats)], turn=(0, -math.degrees(a), 0), jitter=0, tone=r.uniform(.75, 1.05), bevel=0)
    for rad, thick, y in ((1.82, .09, .14), (1.62, .12, .06), (.90, .05, -.04), (.30, .05, -.02)):
        m.ring((0, y, 6.55), (0, 1, 0), rad, thick, T, n=44, tone=1.15)
    for i in range(12):
        a = i * .5236
        m.log((math.cos(a) * .3, -.04, 6.55 + math.sin(a) * .3), (math.cos(a) * 1.58, -.04, 6.55 + math.sin(a) * 1.58), .036, mat=T, sides=6, wobble=0, tone=1.15)
        b = a + .2618
        m.ring((math.cos(b) * 1.27, -.04, 6.55 + math.sin(b) * 1.27), (0, 1, 0), .25, .034, T, n=14, tone=1.15)

    window(m, -3.05, -.02, 1.35, 3.9, .46, .9)
    window(m, 3.05, -.02, 1.35, 3.9, .46, .9)
    window(m, 0, -.02, 8.75, 9.2, .28, .42, 1)
    for x in (-1.65, 1.65):
        banner(m, x * 1.02 + (.02 if x > 0 else -.02), .78, 5.0, 2.3, .66) if False else None
    for x in (-3.05, 3.05):
        banner(m, x, .34, 5.95, 1.55, .7)

    # the corner buttresses of the nave, running up into turrets
    for s in (-1, 1):
        x = s * (NAVE + .05)
        buttress(m, x, -.05, 5.4, wide=.66, figure=True)
        m.lathe((x, -.15, 0), [(0, 0), (.42, 0), (.40, EAVE + .9), (.50, EAVE + 1.0), (.50, EAVE + 1.15), (0, EAVE + 1.16)], S, 8, 0, 1.0)
        for z in (EAVE - .1,):
            m.ring((x, -.15, z), (0, 0, 1), .43, .06, T, n=12)
        spire(m, x, -.15, EAVE + 1.15, .48, 1.9)

    courses(m, -1.4, -.3, NAVE - .15, 0, 4.7, along="y", tone=.85)

    # the two aisles, set back, each with a window, a lean-to roof and flying buttresses over it
    for side in (-1, 1):
        x0, x1 = sorted((side * NAVE, side * AISLE))
        courses(m, x0, x1, -1.25, 0, LOW + .5, pointed_hole(side * 5.6, .55, 1.0, 2.5, .8), tone=.95)
        window(m, side * 5.6, -1.12, 1.05, 2.5, .50, .8)
        m.box(((x0 + x1) / 2, -1.02, LOW + .55), (AISLE - NAVE + .1, .34, .16), T, tone=1.05, bevel=.03)
        x = x0 + .25
        while x < x1:                                     # a pierced parapet
            m.box((x, -1.02, LOW + .80), (.14, .18, .36), T, jitter=.003, tone=1.0, bevel=.02)
            x += .34
        m.box(((x0 + x1) / 2, -1.02, LOW + 1.02), (AISLE - NAVE, .22, .09), T, tone=1.1, bevel=.02)
        roof(m, side * NAVE, AISLE - NAVE, LOW + .35, 5.3, -DEEP + .3, -1.3, sides=(side,))
        buttress(m, side * AISLE, -1.3, 4.3, figure=False)
    courses(m, -DEEP, -1.2, AISLE - .15, 0, LOW + .5, any_of(*[pointed_hole(y, .48, 1.0, 2.4, .75) for y in (-9.0, -6.3, -3.6)]), along="y", tone=.9)
    m.box((AISLE - .02, -(DEEP + 1.2) / 2, LOW + .55), (.34, DEEP - 1.2, .16), T, tone=1.05, bevel=.03)
    for y in (-9.0, -6.3, -3.6):
        sub = Model(int(400 - y * 10))
        window(sub, y, .0, 1.05, 2.4, .44, .75)
        m.join(sub.swapped(), at=(AISLE - .13, 0, 0))
    for y in (-10.6, -7.65, -4.95, -2.3):
        buttress(m, AISLE - .1, y, 4.1, out=(1, 0))
        arc = [(AISLE + .1, y, 4.3), (AISLE - .6, y, 5.3), (NAVE + .9, y, 5.9), (NAVE, y, 6.1)]
        m.path(arc, [.14, .13, .12, .12], T, 6)
        m.path([(AISLE - .1, y, 4.0), (NAVE + 1.2, y, 4.9), (NAVE, y, 5.2)], [.09, .09, .09], S, 6)
        gargoyle(m, AISLE + .05, y + .5, LOW + .5, out=(1, 0))

    # the high walls of the nave above the aisle roofs, and its own roof
    courses(m, -DEEP, -.3, NAVE - .15, 4.6, EAVE, any_of(*[pointed_hole(y, .32, 5.0, 5.5, .4) for y in (-9.0, -6.3, -3.6)]), along="y", tone=.95)
    for y in (-9.0, -6.3, -3.6):
        m.box((NAVE - .2, y, 5.4), (.02, .55, .85), "glass_amber", jitter=0, tone=.9, bevel=0)
    y = -DEEP + .2
    while y < -.4:                                        # corbels under the eaves
        m.box((NAVE + .06, y, EAVE - .1), (.16, .16, .2), T, jitter=.003, tone=1.05, bevel=.02)
        y += .42
    roof(m, 0, NAVE + .1, EAVE, RIDGE, -DEEP, -.35)
    y = -DEEP + .3
    while y < -.5:                                        # iron cresting on the ridge
        m.log((0, y, RIDGE), (0, y, RIDGE + .34), .022, .006, "iron", sides=5, wobble=0)
        y += .3
    for x in (-NAVE - .1, NAVE + .1):
        gargoyle(m, x, .05, EAVE - .15)

    # the wide steps, their end posts, the fire bowls, and what has fallen off the walls
    for i in range(5):
        m.box((0, 1.05 - i * .2, .035 + i * .045), (6.6 - i * .35, 1.0 - i * .02, .07), S, jitter=.005, tone=.75 + .08 * i, bevel=.018)
    for _ in range(60):
        s = r.uniform(.05, .18)
        x = r.uniform(-AISLE - .5, AISLE + .5)
        if abs(x) < 3.8:
            continue
        m.stone((x, r.uniform(-.9, .6), s * .4), (s * 1.2, s, s * .7), S)
    render(n, m)


def tower(n, seed, w, stages, spire_high):
    """A square tower with a spire. stages are (top, window): the heights of its floors, and "lancet", "blind" or "bell"."""
    m = Model(seed)
    high = stages[-1][0]
    m.box((0, 0, high / 2), (w * 2 - .5, w * 2 - .5, high), "dark", jitter=0, bevel=0)
    foot = 0.0
    for top, kind in stages:
        tall = top - foot
        spots = (-w * .42, w * .42)
        half = w * .24
        sill, spring, rise = foot + tall * .22, foot + tall * .62, half * 1.7
        holes = any_of(*[pointed_hole(c, half, sill, spring, rise) for c in spots]) if kind != "blind" else None
        courses(m, -w, w, w - .15, foot, top, holes)
        courses(m, -w, w - .2, w - .15, foot, top, holes, along="y", tone=.9)
        sub = Model(seed + int(top * 10))
        for c in spots:
            if kind == "lancet":
                window(sub, c, 0, sill, spring, half - .08, rise)
            else:
                for k, (grow, depth) in enumerate(((.02, .17), (.14, .22))):
                    arch(sub, c, depth, half + grow, spring, rise + grow, .06, foot=sill, mat=T, tone=1.15 - .1 * k)
                if kind == "bell":
                    z = sill + .1
                    while z < spring + rise * .5:
                        sub.box((c, -.03, z), (half * 1.9, .14, .06), "slate", turn=(32, 0, 0))
                        z += .24
                    sub.box((c, .12, sill - .05), (half * 2 + .3, .25, .1), T, tone=1.05)
        m.join(sub, at=(0, w - .15, 0))
        m.join(sub.swapped(), at=(w - .15, 0, 0))
        m.box((0, 0, top), (w * 2 + .3, w * 2 + .3, .2), T, jitter=.004, tone=1.05, bevel=.04)
        foot = top
    for x, y in ((w, w), (w, -w), (-w, w)):               # stepped corner buttresses
        for i, (d, h) in enumerate(((.66, high * .34), (.50, high * .66), (.34, high))):
            m.box((x, y, h / 2), (d, d, h), S, jitter=.008, tone=.8 + .1 * i, bevel=.04)
            m.box((x, y, h + .03), (d + .1, d + .1, .1), T, tone=1.05, bevel=.03)
    t = -w + .3
    while t < w - .1:                                     # battlements
        for x, y in ((t, w - .05), (w - .05, t)):
            m.box((x, y, high + .34), (.3, .3, .5), S, jitter=.006, tone=1.0, bevel=.03)
            m.box((x, y, high + .62), (.38, .38, .08), T, tone=1.1, bevel=.02)
        t += .58
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        pinnacle(m, sx * w, sy * w, high + .1, 1.35)
    spire(m, 0, 0, high + .1, w * .86, spire_high)
    for x, y, out in ((w, w, (0, 1)), (w, w, (1, 0))):
        gargoyle(m, x, y, high - .15, out)
    render(n, m)


@piece
def cathedral_brazier(n):
    m = Model(315)
    brazier(m, 0, 0)
    render(n, m)


@piece
def cathedral_statue(n):
    m = Model(316)
    m.box((0, 0, .08), (.72, .72, .16), S, jitter=.006, tone=.8, bevel=.04)
    m.box((0, 0, .55), (.5, .5, .9), S, jitter=.008, tone=.9, bevel=.04)
    m.box((0, 0, 1.05), (.64, .64, .12), T, tone=1.05, bevel=.03)
    statue(m, 0, 0, 1.15, 1.45)
    render(n, m)


PIECES["cathedral_bell"] = lambda n: tower(n, 313, 2.0, [(3.6, "blind"), (7.2, "lancet"), (10.4, "lancet"), (13.6, "bell")], 4.6)
PIECES["cathedral_turret"] = lambda n: tower(n, 314, 1.15, [(3.4, "blind"), (6.0, "lancet"), (8.4, "bell")], 3.0)


if __name__ == "__main__":
    for name in sys.argv[1:] or PIECES:
        PIECES[name](name)
