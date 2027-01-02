"""Two-handed swords, and what blades are made with. Sizes are in thousandths of a tile."""
import math
import numpy as np
from weapon_parts import *
from . import weapon

great = lambda cells=(2, 7), grip=230: weapon("two_handed_sword", cells, grip, "two_handed", front=-1)


def path(points):
    return "M " + " L ".join("%.1f %.1f" % p for p in points) + " Z"


def hilt(m, grip, wrap_="leather", pommel="disc", metal="iron", radius=13):
    """Pommel and wrapped grip, from the bottom up to where the guard goes (returned)."""
    if pommel == "disc":
        disc(m[metal], (0, 0, 26), 27, 11)
    elif pommel == "ball":
        ball(m[metal], (0, 0, 24), 23, (1, .8, 1))
    elif pommel == "gem":
        disc(m[metal], (0, 0, 26), 25, 9)
        for y in (-10, 10):
            ball(m["red_gem"], (0, y, 26), 9)
    elif pommel == "point":
        lathe([(0, 1), (10, 14), (26, 20), (40, 13), (50, 9)], m[metal], sides=8)
    elif pommel == "lobes":
        for x, z, r in ((-20, 26, 15), (0, 32, 21), (20, 26, 15)):
            ball(m[metal], (x, 0, z), r, (1, .6, 1))
        block(m[metal], (0, 0, 44), (64, 22, 9), 2)
    top = 46 + grip
    wound([(0, 0, 46), (0, 0, top)], radius, m[wrap_], 13, 3, cross=True)
    band(m[metal], 48, 8, radius + 5); band(m[metal], top - 2, 8, radius + 5)
    return top + 8


def blade(m, z, length, wide, metal="steel", thick=10, tip=None, groove=True, profile=None, **more):
    """A straight double-edged blade. profile: (part of length, part of width) pairs from the hilt to the point."""
    profile = profile or [(0, 1), (.80, .72), (.93, .44), (1, 0)]
    right = [(w * wide, t * length) for t, w in profile]
    edge = "M " + " L ".join("%.1f %.1f" % p for p in right)
    out = path([(0, 0)] + right + [(0, length)])
    more.setdefault("grooves", [("M 0 14 L 0 %d" % (length * .68), max(3, wide * .2), thick * .45)] if groove else [])
    plate(m[metal], out, edge, (0, z), thick, .75, length, max(8, wide * .5), 0, mirror="x", step=.9, **more)


def curved(m, z, length, wide, bend, metal="steel", thick=10, flare=1.0, **more):
    """A single-edged blade that bends to the edge side. flare widens it near the point."""
    t = np.linspace(0, 1, 30)
    mid = -bend * t ** 2 + bend * .35 * t
    half = wide * (1 + (flare - 1) * np.sin(np.pi * np.clip((t - .35) / .65, 0, 1))) * (1 - t ** 5)
    front = list(zip(mid + half, t * length))
    back = list(zip(mid - half * .75, t * length))
    edge = "M " + " L ".join("%.1f %.1f" % p for p in front)
    plate(m[metal], path(front + back[::-1]), edge, (0, z), thick, .8, length, max(9, wide * .8), 3, step=.9,
          grooves=[("M " + " L ".join("%.1f %.1f" % (x - w * .25, y) for x, w, y in zip(mid[1:22], half[1:22], t[1:22] * length)), 3, thick * .4)], **more)


def wave(length, wide, turns=9, depth=7):
    return [(t, w) for t, w in ((t, (1 if t < .82 else (1 - t) / .18) * (1 + depth / wide * math.sin(t * turns * 2 * math.pi) * (t < .9))) for t in np.linspace(0, 1, 90))]


def rings(mat, z, size=26):
    for s in (-1, 1):
        ring(mat, (s * size, 0, z), size * .7, 5)


def wings(mat, z, span, drop=40, teeth=3):
    pts = [(0, 26), (span * .45, 38), (span, 12)]
    for i in range(teeth):
        x = span * (1 - (i + .5) / (teeth + .5))
        pts += [(x + 4, -drop * (1 - i * .18)), (x - 10, -8)]
    pts += [(0, -18)]
    plate(mat, path(pts), None, (0, z), 11, .7, span, 1, 4, mirror="x",
          grooves=[("M 8 8 L %d %d" % (span * .9 - i * span * .2, 8 - i * 4), 1.8, 3) for i in range(3)])


# --- two-handed swords ----------------------------------------------------------------------------

@great()
def two_handed_sword(m):
    z = hilt(m, 300, "leather", "disc", "iron", 16)
    cross(m["iron"], z, 160, 22, 30, 0, 16)
    blade(m, z, 850, 44, thick=13)


@great((1, 6), 180)
def bastard_sword(m):
    z = hilt(m, 230, "tan_leather", "ball", "iron", 14)
    band(m["iron"], 150, 10, 19)
    cross(m["iron"], z, 120, 18, 26, -14, 11)
    blade(m, z, 720, 36, thick=12)


@great()
def claymore(m):
    z = hilt(m, 290, "black_leather", "ball", "iron", 15)
    for s in (-1, 1):
        bow_guard(m["iron"], [(0, 0, z), (s * 90, 0, z + 28), (s * 160, 0, z + 74)], 11)
        for dx, dz in ((0, 17), (-16, -4), (14, -6)):
            ring(m["iron"], (s * 166 + dx * s, 0, z + 82 + dz), 12, 5)
    blade(m, z, 840, 40, thick=12)
    plate(m["iron"], "M -30 0 L 30 0 L 0 110 Z", None, (0, z), 17, .9, 100, 1, 4)


@great((1, 7))
def longsword_of_war(m):
    z = hilt(m, 280, "red_rags", "point", "steel", 14)
    cross(m["steel"], z, 130, 16, 24, 20, 10)
    blade(m, z, 830, 29, thick=12, profile=[(0, 1), (.6, .7), (1, 0)])


@great()
def greatsword(m):
    z = hilt(m, 300, "leather", "ball", "dark_steel", 17)
    cross(m["dark_steel"], z, 140, 30, 34, -20)
    blade(m, z, 840, 66, "worn_steel", 15, profile=[(0, 1), (.85, .94), (1, 0)], nicks=6, nick=8, rough=.15)


@great()
def flamberge(m):
    z = hilt(m, 300, "black_leather", "disc", "iron", 15)
    cross(m["iron"], z, 150, 17, 26, 0, 14); rings(m["iron"], z + 18, 30)
    blade(m, z, 850, 40, thick=12, profile=wave(850, 40, 10, 14))
    for s in (-1, 1):
        cone(m["iron"], (s * 20, 0, z + 190), (s * 95, 0, z + 232), 11, 4)


@great((1, 7))
def moonblade(m):
    z = hilt(m, 280, "blue_rags", "point", "silver", 14)
    ring(m["silver"], (0, 0, z), 34, 9)
    curved(m, z + 26, 840, 30, 140, "cold_steel", 11)


@great()
def zweihander(m):
    z = hilt(m, 330, "leather", "disc", "steel", 16)
    cross(m["iron"], z, 170, 20, 28, 0, 18)
    for s in (-1, 1):
        ring(m["iron"], (s * 90, 0, z + 34), 28, 7)
    wound([(0, 0, z + 14), (0, 0, z + 190)], 22, m["leather"], 17, 6)
    blade(m, z + 196, 720, 40, thick=12)
    for s in (-1, 1):
        cone(m["steel"], (s * 22, 0, z + 200), (s * 110, 0, z + 250), 16, 4, (0, 0, -20))
    block(m["steel"], (0, 0, z + 100), (26, 18, 200), 3)


@great((1, 7))
def mercenarys_blade(m):
    z = hilt(m, 260, "rags", "disc", "rust", 14)
    cross(m["rust"], z, 110, 16, 24, 0)
    blade(m, z, 780, 33, "worn_steel", 12, nicks=12, nick=9, rough=.3, seed=7)
    wound([(0, 0, z + 30), (0, 0, z + 110)], 36, m["rags"], 18, 9, flat=.4)


@great()
def slab_sword(m):
    z = hilt(m, 320, "rags", "point", "rust", 19)
    block(m["rust"], (0, 0, z + 10), (210, 60, 36), 8)
    plate(m["iron"], "M -82 0 L 82 0 L 92 760 L -40 850 L -90 780 Z", "M 82 0 L 92 760 L -40 850", (0, z + 28), 20, .9, 900, 20, 0, step=1.1, nicks=14, nick=12, rough=.5, seed=3)
    studs(m["steel"], [(x, 22, z + h) for x in (-40, 40) for h in (80, 150)], 13)


@great((1, 7))
def wraithblade(m):
    z = hilt(m, 270, "black_leather", "point", "silver", 12)
    for s in (-1, 1):
        bow_guard(m["silver"], [(0, 0, z), (s * 60, 0, z + 6), (s * 96, 0, z + 56), (s * 72, 0, z + 90)], 6)
    ball(m["ghost"], (0, -12, z + 4), 13)
    blade(m, z + 8, 850, 25, "cold_steel", 9, profile=wave(850, 25, 3, 5), groove=False)
    tube([(0, -10, z + 40), (0, -10, z + 620)], [3, 1], m["ghost"], 6)


@great((2, 8))
def cathedral_sword(m):
    z = hilt(m, 320, "black_leather", "point", "dark_steel", 16)
    for s in (-1, 1):
        for x, h in ((70, 110), (125, 80), (170, 130)):
            cone(m["dark_steel"], (s * x, 0, z), (s * x, 0, z + h), 14, 4)
            tube([(s * x, 0, z), (s * x, 0, z - 50)], [8, 2], m["dark_steel"], 8)
    block(m["dark_steel"], (0, 0, z), (370, 30, 24), 4)
    windows = " ".join("M -14 %d L -14 %d Q -14 %d 0 %d Q 14 %d 14 %d L 14 %d Z" % (h, h + 70, h + 100, h + 116, h + 100, h + 70, h) for h in (90, 250, 410, 570))
    blade(m, z + 10, 930, 50, "steel", 14, holes=windows, groove=False)


@great((2, 8))
def dragonspine(m):
    z = hilt(m, 320, "leather", "point", "bronze", 16)
    beast(m["bronze"], (0, -6, z + 6), 56, (0, 1), eyes=m["red_gem"])
    wings(m["bronze"], z, 150, 50, 2)
    plate(m["worn_steel"], "M -24 0 L 34 0 L 40 700 L 6 900 L -24 780 Z", "M 34 0 L 40 700 L 6 900 L -24 780", (0, z + 50), 14, .85, 900, 30, 3, grooves=[("M 4 30 L 6 640", 4, 6)])
    for i in range(8):
        h = z + 110 + i * 92
        cone(m["bone"], (-22, 0, h), (-92 + i * 5, 0, h + 62), 20 - i, 8, (-6, 0, 20))
        ball(m["bone"], (-20, 0, h), 19 - i)


@great()
def ravens_wing(m):
    z = hilt(m, 300, "black_leather", "point", "black_steel", 15)
    wings(m["black_steel"], z, 130, 70, 4)
    edge = [(34, 0), (46, 200), (40, 420), (24, 640), (-30, 860)]
    back = [(-60, 780), (-30, 720), (-70, 660), (-38, 590), (-72, 520), (-40, 440), (-68, 370), (-36, 290), (-60, 220), (-32, 140), (-30, 0)]
    plate(m["black_steel"], path(edge + back), "M " + " L ".join("%d %d" % p for p in edge), (0, z + 20), 12, .8, 850, 30, 3, step=.9,
          grooves=[("M 6 %d Q -20 %d %d %d" % (h, h + 40, -50, h + 130), 2.6, 5) for h in range(40, 640, 110)])


@great((2, 8))
def godslayer(m):
    z = hilt(m, 340, "black_leather", "gem", "black_steel", 19)
    wings(m["black_steel"], z, 190, 90, 3)
    for y in (-24, 24):
        ball(m["ember"], (0, y, z + 4), 17)
    cracks = "M 0 60 L 22 150 L -10 240 L 26 340 L -6 450 L 18 560 L 0 650 M -10 240 L -44 290 M 26 340 L 54 400 M -6 450 L -40 520 M 18 560 L 40 620"
    blade(m, z + 30, 940, 72, "black_steel", 17, profile=[(0, 1), (.12, .72), (.75, .9), (1, 0)], groove=False, grooves=[(cracks, 6, 14)], nicks=4, nick=10)
    for l in line(cracks, 6):
        for y in (-13, 13):
            tube([(p[0], y, z + 30 + p[1]) for p in l[::3]], 3.2, m["ember"], 6, n=30)
