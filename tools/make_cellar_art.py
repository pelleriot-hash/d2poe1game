"""Models and renders the cathedral above ground and the cellar under it, in assets/camp.

Needs the same as make_camp_art.py. Run: python make_cellar_art.py [names ...]
"""
import math, sys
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


if __name__ == "__main__":
    for name in sys.argv[1:] or PIECES:
        PIECES[name](name)
