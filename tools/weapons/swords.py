"""Thrusting, long and two-handed swords. Sizes are in thousandths of a tile."""
import math
import numpy as np
from weapon_parts import *
from . import weapon

thrusting = lambda cells=(1, 4): weapon("thrusting_sword", cells, 90, front=-1)
longs = lambda cells=(1, 4): weapon("long_sword", cells, 100, front=-1)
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


def swept(mat, z, reach=60):
    """Curling bars around the hand."""
    cross(mat, z, reach + 12, 10, 16, 10, 8)
    bow_guard(mat, [(reach, 0, z + 6), (reach * .75, -18, z - 60), (10, -8, z - 104), (0, 0, z - 110)], 4.5)
    bow_guard(mat, [(-reach * .8, 0, z), (-reach * .3, -22, z - 30), (reach * .5, -20, z - 44), (reach * .7, 0, z - 4)], 4)
    ring(mat, (0, -12, z + 14), 24, 4)


def cup(mat, z, r=56, deep=56):
    sculpt(lambda x, y, zz: np.maximum(np.abs(np.sqrt((x / r) ** 2 + (y / r) ** 2 + ((zz - z) / deep) ** 2) - 1) * min(r, deep) - 3, zz - z),
           ((-r - 6, r + 6), (-r - 6, r + 6), (z - deep - 6, z + 6)), 2.4, mat)
    ring(mat, (0, 0, z), r, 4, axis=(0, 0, 1))


def star(mat, z, r, spikes=8, thick=6):
    pts = [((r if i % 2 == 0 else r * .5) * math.cos(i * math.pi / spikes), (r if i % 2 == 0 else r * .5) * math.sin(i * math.pi / spikes)) for i in range(spikes * 2)]
    plate(mat, path(pts), None, (0, z), thick, .8, r, 1, 3)


def wings(mat, z, span, drop=40, teeth=3):
    pts = [(0, 26), (span * .45, 38), (span, 12)]
    for i in range(teeth):
        x = span * (1 - (i + .5) / (teeth + .5))
        pts += [(x + 4, -drop * (1 - i * .18)), (x - 10, -8)]
    pts += [(0, -18)]
    plate(mat, path(pts), None, (0, z), 11, .7, span, 1, 4, mirror="x",
          grooves=[("M 8 8 L %d %d" % (span * .9 - i * span * .2, 8 - i * 4), 1.8, 3) for i in range(3)])


# --- thrusting swords -----------------------------------------------------------------------------

@thrusting()
def rapier(m):
    z = hilt(m, 100, "black_leather", "ball")
    cross(m["iron"], z, 76, 9, 14, 0, 9); ring(m["iron"], (0, -10, z + 12), 30, 4.5)
    bow_guard(m["iron"], [(70, 0, z), (50, -14, z - 80), (0, 0, z - 106)])
    blade(m, z, 620, 11, thick=8)


@thrusting()
def smallsword(m):
    z = hilt(m, 92, "string", "ball", "silver")
    for s in (-1, 1):
        disc(m["silver"], (s * 26, -4, z), 27, 6)
    cross(m["silver"], z, 56, 8, 14, 0, 8)
    bow_guard(m["silver"], [(52, 0, z), (44, -8, z - 70), (0, 0, z - 96)], 4)
    blade(m, z, 540, 10, thick=8)


@thrusting()
def estoc(m):
    z = hilt(m, 150, "leather", "point")
    cross(m["iron"], z, 70, 12, 18, 0, 10)
    blade(m, z, 640, 14, "dark_steel", 13, groove=False, profile=[(0, 1), (.9, .5), (1, 0)], ridges=[("M 0 0 L 0 620", 4, 3)])


@thrusting()
def duelling_rapier(m):
    z = hilt(m, 96, "red_rags", "disc")
    swept(m["steel"], z, 72)
    blade(m, z, 620, 12, thick=8)


@thrusting()
def needle(m):
    z = hilt(m, 100, "black_leather", "ball", "silver", 9)
    ring(m["silver"], (0, -6, z), 17, 4.5); cross(m["silver"], z, 30, 7, 12, 0, 6)
    blade(m, z, 640, 6, "cold_steel", 6, groove=False)


@thrusting()
def cup_hilt_rapier(m):
    z = hilt(m, 100, "black_leather", "ball")
    cup(m["steel"], z + 4, 58, 62); cross(m["iron"], z + 6, 96, 8, 12, 0, 9)
    blade(m, z + 6, 600, 11, thick=8)


@thrusting()
def flamberge_rapier(m):
    z = hilt(m, 100, "leather", "disc")
    cross(m["iron"], z, 68, 10, 16, 16, 9); ring(m["iron"], (0, -10, z + 14), 24, 4)
    blade(m, z, 620, 13, thick=8, profile=wave(620, 13, 11, 6))


@thrusting((1, 5))
def tuck(m):
    z = hilt(m, 190, "black_leather", "point")
    cross(m["dark_steel"], z, 56, 13, 18, -14)
    blade(m, z, 780, 13, "steel", 13, groove=False, profile=[(0, 1), (1, 0)], ridges=[("M 0 0 L 0 740", 3.5, 3)])


@thrusting()
def colichemarde(m):
    z = hilt(m, 92, "tan_leather", "ball", "bronze")
    for s in (-1, 1):
        disc(m["bronze"], (s * 24, -4, z), 24, 6)
    cross(m["bronze"], z, 50, 8, 14, 0, 8)
    blade(m, z, 570, 26, profile=[(0, 1), (.30, .92), (.36, .34), (.85, .26), (1, 0)])


@thrusting()
def noblemans_rapier(m):
    z = hilt(m, 100, "black_leather", "gem", "gold")
    swept(m["gold"], z, 68)
    blade(m, z, 600, 12, thick=8, grooves=runes("M 0 30 L 0 250", 11, 1.3, 4, 1.2, 3))


@thrusting()
def wasp(m):
    z = hilt(m, 96, "tan_leather", "point", "bronze")
    cross(m["bronze"], z, 56, 9, 14, -20, 9)
    blade(m, z, 600, 22, thick=9, profile=[(0, 1), (.18, .3), (.7, .28), (.84, .62), (.87, .26), (1, 0)])


@thrusting()
def thornblade(m):
    z = hilt(m, 100, "leather", "point")
    cross(m["iron"], z, 50, 9, 14, 0)
    for s in (-1, 1):
        for p in ([(0, z), (s * 45, z + 20), (s * 58, z + 62)], [(0, z), (s * 52, z - 16), (s * 40, z - 66), (s * 8, z - 96)]):
            bow_guard(m["iron"], [(a, 0, b) for a, b in p], 5)
            for a, b in p[1:]:
                cone(m["iron"], (a, 0, b), (a + s * 24, -8, b + 14), 4.5, 6)
    blade(m, z, 620, 11, thick=8)


@thrusting()
def heartseeker(m):
    z = hilt(m, 100, "red_rags", "gem", "silver")
    cross(m["silver"], z, 66, 10, 16, 18, 8)
    disc(m["silver"], (0, -8, z), 21, 10)
    for y in (-20, 6):
        ball(m["red_gem"], (0, y, z), 11)
    blade(m, z + 14, 610, 14, "cold_steel", 9, profile=[(0, 1), (.9, .5), (1, 0)])


@thrusting((1, 5))
def spiders_leg(m):
    z = hilt(m, 100, "black_leather", "ball", "black_steel")
    for s in (-1, 1):
        for k, drop in enumerate((60, 34, 8)):
            bow_guard(m["black_steel"], [(0, 0, z), (s * (36 + k * 14), 0, z + drop), (s * (52 + k * 14), 0, z - 20 + k * 14)], 4.5)
    joints = [(0, z), (-18, z + 260), (20, z + 500), (-4, z + 720)]
    for (a, b), (c, d), r in zip(joints, joints[1:], (13, 11, 9)):
        tube([(a, 0, b), ((a + c) / 2, 0, (b + d) / 2), (c, 0, d)], [r, r * .8, r * .5 if d > z + 700 else r * .75], m["black_steel"], 14)
        ball(m["black_steel"], (a, 0, b), r * 1.25)
        for i in range(1, 8):
            x, y = a + (c - a) * i / 8, b + (d - b) * i / 8
            cone(m["black_steel"], (x, 0, y), (x + (18 if i % 2 else -18), 0, y + 16), 2.6, 5)


@thrusting((1, 5))
def requiem(m):
    z = hilt(m, 120, "black_leather", "point", "silver")
    ring(m["silver"], (0, -4, z + 6), 50, 7); ring(m["silver"], (0, -4, z + 6), 18, 5)
    for k in range(8):
        a = k * math.pi / 4
        tube([(18 * math.cos(a), -4, z + 6 + 18 * math.sin(a)), (48 * math.cos(a), -4, z + 6 + 48 * math.sin(a))], 3.6, m["silver"], 8)
        ball(m["violet_gem"], (33 * math.cos(a + .39), -4, z + 6 + 33 * math.sin(a + .39)), 7)
    cross(m["silver"], z + 6, 84, 8, 12, -30, 9)
    blade(m, z + 56, 700, 13, "dark_steel", 10)


# --- long swords ----------------------------------------------------------------------------------

@longs()
def long_sword(m):
    z = hilt(m, 130, "leather", "disc")
    cross(m["iron"], z, 92, 17, 24)
    blade(m, z, 620, 31)


@longs()
def arming_sword(m):
    z = hilt(m, 105, "tan_leather", "disc")
    cross(m["steel"], z, 100, 15, 22, 0, 11); disc(m["bronze"], (0, -9, 26), 12, 4)
    blade(m, z, 600, 33, profile=[(0, 1), (.75, .8), (1, 0)])


@longs()
def broadsword(m):
    z = hilt(m, 100, "black_leather", "ball")
    cup(m["iron"], z + 2, 50, 70)
    for x in (-36, -12, 12, 36):
        bow_guard(m["steel"], [(x, -40, z), (x * .9, -46, z - 50), (x * .3, -16, z - 100)], 5)
    cross(m["iron"], z + 4, 60, 12, 30, -10)
    blade(m, z + 4, 580, 45, profile=[(0, 1), (.86, .86), (.96, .5), (1, 0)])


@longs()
def northern_sword(m):
    z = hilt(m, 110, "tan_leather", "lobes", "bronze")
    block(m["bronze"], (0, 0, z + 4), (130, 40, 26), 6); studs(m["iron"], [(x, 21, z + 4) for x in (-40, 0, 40)], 5)
    blade(m, z + 16, 610, 33, pattern=knots(26), margin=15, cut=4, groove=False, profile=[(0, 1), (.8, .8), (.94, .52), (1, 0)])


@longs()
def sabre(m):
    z = hilt(m, 105, "black_leather", "ball")
    cross(m["iron"], z, 56, 13, 20, -14)
    bow_guard(m["iron"], [(52, 0, z - 8), (50, 0, z - 80), (0, 0, z - 112)], 7)
    curved(m, z, 640, 25, 120)


@longs()
def knights_sword(m):
    z = hilt(m, 120, "blue_rags", "disc", "steel")
    disc(m["bronze"], (0, -10, 26), 15, 4)
    cross(m["steel"], z, 110, 15, 20, 22, 12)
    blade(m, z, 620, 34, profile=[(0, 1), (.6, .7), (1, 0)])


@longs()
def backsword(m):
    z = hilt(m, 105, "leather", "ball")
    cross(m["iron"], z, 58, 13, 20, 0, 9)
    bow_guard(m["iron"], [(52, 0, z), (44, -12, z - 70), (0, 0, z - 106)], 6); ring(m["iron"], (0, -10, z + 14), 26, 5)
    blade_ = "M -24 0 L 28 0 L 30 540 L -6 628 L -24 540 Z"
    plate(m["worn_steel"], blade_, "M 28 0 L 30 540 L -6 628", (0, z), 14, .85, 600, 26, 3, step=.9, nicks=3, nick=4, grooves=[("M -12 16 L -12 500", 3.5, 5)])


@longs()
def scimitar(m):
    z = hilt(m, 100, "red_rags", "point", "bronze")
    cross(m["bronze"], z, 66, 16, 26, -26, 12)
    curved(m, z, 610, 28, 150, flare=1.7)


@longs()
def crusader_sword(m):
    z = hilt(m, 120, "red_rags", "disc", "gold")
    for y in (-13, 13):
        block(m["iron"], (0, y, 26), (30, 5, 8), 1); block(m["iron"], (0, y, 26), (8, 5, 30), 1)
    cross(m["gold"], z, 108, 18, 24)
    blade(m, z, 620, 32, grooves=[("M 0 14 L 0 420", 5, 5), ("M -12 50 L 12 50", 3, 5)])


@longs()
def rune_sword(m):
    z = hilt(m, 120, "black_leather", "disc", "dark_steel")
    cross(m["dark_steel"], z, 84, 18, 26, 26)
    blade(m, z, 630, 33, "dark_steel", groove=False, grooves=runes("M 0 26 L 0 500", 30, 1.2, 9, 2.6, 7), profile=[(0, 1), (.82, .8), (1, 0)])


@longs()
def gothic_sword(m):
    z = hilt(m, 125, "black_leather", "point")
    for s in (-1, 1):
        bow_guard(m["iron"], [(0, 0, z + 24), (s * 50, 0, z + 14), (s * 80, 0, z - 34)], 9)
        bow_guard(m["iron"], [(0, 0, z - 6), (s * 40, 0, z - 8), (s * 52, 0, z - 40)], 5)
        cone(m["iron"], (s * 78, 0, z - 30), (s * 90, 0, z - 72), 8, 6)
    blade(m, z + 22, 620, 30, ridges=[("M 0 0 L 0 590", 5, 4)], groove=False)


@longs()
def executioners_sword(m):
    z = hilt(m, 140, "leather", "ball", "bronze", 14)
    cross(m["bronze"], z, 72, 18, 24, 0, 13)
    plate(m["steel"], "M 0 0 L 42 0 L 44 560 L 30 590 L 0 592 Z", "M 42 0 L 44 560 L 30 590", (0, z), 11, .85, 600, 22, 0, mirror="x", step=.9,
          holes="M 0 520 Q 12 520 12 532 Q 12 544 0 544 Q -12 544 -12 532 Q -12 520 0 520 Z", grooves=[("M 14 20 L 14 440", 3, 5)])


@longs()
def bat_wing_sword(m):
    z = hilt(m, 110, "black_leather", "point", "black_steel")
    wings(m["black_steel"], z, 112, 52, 3)
    ball(m["ember"], (0, -16, z + 2), 8)
    blade(m, z + 22, 600, 27, "dark_steel")


@longs((1, 5))
def dread_sword(m):
    z = hilt(m, 120, "black_leather", "point", "black_steel")
    skull(m["bone"], (0, -6, z + 14), 27, jaw=False)
    cross(m["black_steel"], z, 88, 15, 20, 36, 8)
    saw = [(30, 0), (50, 90), (28, 100), (30, 200), (52, 290), (26, 300), (30, 420), (48, 500), (22, 520), (22, 650), (0, 760)]
    plate(m["black_steel"], path([(0, 0)] + saw), "M " + " L ".join("%d %d" % p for p in saw), (0, z + 40), 11, .8, 700, 18, 4, mirror="x", step=.9, grooves=[("M 0 20 L 0 520", 6, 7)])


@longs((1, 5))
def oathbreaker(m):
    z = hilt(m, 130, "rags", "disc", "bronze")
    cross(m["bronze"], z, 100, 17, 24, 18, 12)
    ring(m["bronze"], (0, -14, z + 4), 22, 5); ball(m["pale_gem"], (0, -16, z + 4), 13)
    cracks = "M 0 40 L 10 110 L -6 160 L 14 240 L 2 300 M -6 160 L -24 200 M 2 300 L -12 380 L 4 440 M 14 240 L 28 270"
    blade(m, z, 700, 33, "black_steel", groove=False, grooves=[(cracks, 3.4, 8)], nicks=6, nick=8, seed=4)
    tube([(p[0], -9, z + p[1]) for p in ((0, 60), (9, 108), (-5, 160), (12, 236), (3, 296))], 2.2, m["ember"], 6)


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
