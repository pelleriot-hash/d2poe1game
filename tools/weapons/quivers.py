"""Quivers of arrows and cases of bolts. Sizes are in thousandths of a tile."""
import math
import numpy as np
from weapon_parts import *
from . import weapon

quiver_ = lambda: weapon("quiver", (2, 3), 300, front=-1)


def ring_(mat, z, r, tall=26, oval=.6):
    lathe([(z - tall / 2, r - 6), (z - tall / 2 + 4, r + 7), (z + tall / 2 - 4, r + 7), (z + tall / 2, r - 6)], mat, oval=oval)


def body(m, mat, bands, low=62, high=92, tall=520):
    """The tube, narrower at the bottom, with a rim, a cap and two bands."""
    lathe([(0, 10), (8, low), (tall * .5, (low + high) / 2 - 4), (tall, high), (tall + 10, high - 14)], m[mat], oval=.6)
    ring_(m[bands], 26, low + 2, 44)
    ring_(m[bands], tall - 8, high - 4, 36)
    ring_(m[bands], tall * .52, (low + high) / 2 - 4, 24)


def sling(m, mat="leather", tall=520):
    tube([(56, -30, tall * .9), (150, -20, tall * .72), (160, -10, tall * .42), (62, -34, tall * .16)], 11, m[mat], 8, .5, 50)


def arrows(m, shaft_="pale_wood", flight="grey_wood", tall=520, count=7, seed=2, nock="horn"):
    rng = np.random.default_rng(seed)
    for i in range(count):
        t = i / (count - 1) * 2 - 1
        x, y = t * 56, float(rng.uniform(-24, 24))
        top = tall + 190 + float(rng.uniform(-30, 40)) - abs(t) * 26
        end = (x * 1.65, y, top)
        tube([(x, y, tall - 40), end], 7, m[shaft_], 6, n=4)
        for side in (-1, 1):
            feather(m[flight], (end[0] + side * 4, top - 4), 120, 34, side * 11 + t * 8, y - 4)
        ball(m[nock], (end[0], y, top + 4), 10)


def bolts(m, flight="rust", shaft_="dark_wood", tall=360, count=5, seed=3):
    rng = np.random.default_rng(seed)
    for i in range(count):
        t = i / (count - 1) * 2 - 1
        x, y = t * 74, float(rng.uniform(-20, 20))
        top = tall + 120 + float(rng.uniform(-18, 30))
        tube([(x, y, tall - 30), (x * 1.3, y, top)], 13, m[shaft_], 8, n=4)
        for side in (-1, 1):
            plate(m[flight], "M 0 -40 L %d -52 L %d 24 L 0 46 Z" % (side * 30, side * 30), None, (x * 1.3, top - 40), 5, .9, 60, 1, 2, y=y)
        ball(m["horn"], (x * 1.3, y, top + 6), 14)


def case(m, mat, trim, width=240, tall=380):
    """A squat box for bolts, wider at the top."""
    w = width / 2
    plate(m[mat], "M %d 0 L %d 0 L %d %d L %d %d Z" % (-w * .72, w * .72, w, tall, -w, tall), None, (0, 0), 52, .97, 900, 1, 12)
    for z, part in ((18, .74), (tall - 20, .99), (tall * .5, .86)):
        block(m[trim], (0, 0, z), (width * part + 12, 118, 34), 6)
        studs(m["steel"], [(x, -64, z) for x in (-width * part * .36, width * part * .36)], 10)


# --- arrows ---------------------------------------------------------------------------------------

@quiver_()
def quiver_of_arrows(m):
    body(m, "tan_leather", "leather")
    sling(m)
    arrows(m)


@quiver_()
def hunters_quiver(m):
    body(m, "leather", "black_leather")
    sling(m, "tan_leather")
    wound([(0, 0, 90), (0, 0, 170)], 72, m["string"], 13, 4, flat=.62, cross=True)
    arrows(m, "wood", "grey_wood", seed=5, count=8)
    strip(m["fur"], [(-70, -52, 470), (-92, -54, 370), (-78, -52, 280)], 60, 4)


@quiver_()
def bone_quiver(m):
    body(m, "rags", "bone")
    sling(m, "black_leather")
    for i in range(4):
        z = 130 + i * 92
        for s in (-1, 1):
            tube([(0, -52 - i * 3, z + 26), (s * (44 + i * 6), -46, z), (s * (72 + i * 7), -14, z - 30)], [13, 11, 4], m["bone"], 8, n=30)
    tube([(0, -56, 90), (0, -66, 500)], [14, 20], m["bone"], 8)
    skull(m["bone"], (0, -60, 505), 44)
    arrows(m, "pale_wood", "bone", seed=7, nock="bone")


@quiver_()
def raven_quiver(m):
    body(m, "black_leather", "black_steel")
    sling(m, "black_leather")
    for k, (x, z, turn) in enumerate(((-50, 470, -16), (-8, 480, -4), (36, 470, 8), (-28, 380, -10), (18, 375, 6))):
        feather(m["black_steel"], (x, z), 250 - k * 12, 62, turn, -66 - k)
    ball(m["ember"], (-4, -76, 476), 15)
    arrows(m, "dark_wood", "black_steel", seed=9, nock="black_steel")


@quiver_()
def reliquary_quiver(m):
    body(m, "red_rags", "silver")
    sling(m, "red_rags")
    block(m["silver"], (0, -62, 270), (26, 18, 250), 4); block(m["silver"], (0, -62, 330), (110, 18, 26), 4)
    ball(m["pale_gem"], (0, -74, 330), 20)
    for z in (120, 420):
        ball(m["red_gem"], (0, -70, z), 17)
    arrows(m, "pale_wood", "silver", seed=11, count=8, nock="gold")


# --- bolts ----------------------------------------------------------------------------------------

@quiver_()
def bolt_case(m):
    case(m, "tan_leather", "leather")
    sling(m, "leather", 380)
    bolts(m)


@quiver_()
def soldiers_bolt_case(m):
    case(m, "leather", "iron")
    sling(m, "black_leather", 380)
    bolts(m, "blue_rags", "wood", seed=5, count=6)


@quiver_()
def iron_bolt_case(m):
    case(m, "iron", "dark_steel", 250, 400)
    sling(m, "leather", 400)
    for x in (-108, 108):
        block(m["dark_steel"], (x * .9, 0, 200), (26, 124, 400), 6, -x * .045)
    bolts(m, "worn_steel", "dark_wood", 400, 6, 7)


@quiver_()
def gargoyle_bolt_case(m):
    case(m, "black_leather", "stone")
    sling(m, "black_leather", 380)
    skull(m["stone"], (0, -70, 250), 82, horns=m["stone"], eyes=m["ember"])
    bolts(m, "black_steel", "dark_wood", seed=9, count=5)


@quiver_()
def inquisitors_bolt_case(m):
    case(m, "black_steel", "silver", 240, 400)
    sling(m, "red_rags", 400)
    block(m["silver"], (0, -64, 210), (28, 14, 230), 3); block(m["silver"], (0, -64, 260), (120, 14, 28), 3)
    ball(m["red_gem"], (0, -76, 260), 18)
    bolts(m, "red_rags", "black_steel", 400, 6, 11)
