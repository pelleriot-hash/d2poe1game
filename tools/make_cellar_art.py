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


if __name__ == "__main__":
    for name in sys.argv[1:] or PIECES:
        PIECES[name](name)
