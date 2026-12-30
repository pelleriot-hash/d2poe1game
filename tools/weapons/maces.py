"""Maces, two-handed maces and sceptres. Sizes are in thousandths of a tile."""
import math
import numpy as np
from weapon_parts import *
from . import weapon

mace_ = lambda cells=(2, 4), grip=120: weapon("one_handed_mace", cells, grip, front=-1)
maul_ = lambda cells=(2, 7), grip=200: weapon("two_handed_mace", cells, grip, "two_handed", front=-1)
sceptre_ = lambda grip=110: weapon("sceptre", (1, 4), grip, front=-1)


def handle(m, top, wood="wood", wrap_="leather", radius=15, foot="iron", grip=200, seed=2):
    shaft(m[wood], top, radius, foot, m=m)
    wound([(0, 0, 38), (0, 0, grip)], radius + 1.5, m[wrap_], 16, seed, cross=True)
    band(m[foot], grip + 6, 9, radius + 5)


def club_wood(m, mat, profile, knots_=8, seed=3, oval=.9):
    """A turned length of wood with knots standing out of it."""
    lathe(profile, m[mat], oval=oval)
    rng = np.random.default_rng(seed)
    top, start = profile[-2][0], profile[-2][0] * .52
    heights, radii = zip(*profile)
    for i in range(knots_):
        z = start + (top - start) * (i + .5) / knots_
        r = np.interp(z, heights, radii)
        side = 1 if i % 2 else -1
        x = side * r * rng.uniform(.75, .95)
        ball(m[mat], (x, -r * rng.uniform(.0, .5), z), r * rng.uniform(.28, .46), (1, .8, 1.3))


def spikes(mat, center, radius, length, count=8, thick=9, phase=0.0, front=True):
    cx, cz = center
    for i in range(count):
        a = phase + i * 2 * math.pi / count
        c, s = math.cos(a), math.sin(a)
        cone(mat, (cx + c * radius * .8, 0, cz + s * radius * .8), (cx + c * (radius + length), 0, cz + s * (radius + length)), thick, 4)
    if front:
        for k in range(max(3, count // 2)):
            a = phase + .4 + k * 2 * math.pi / max(3, count // 2)
            c, s = math.cos(a), math.sin(a)
            cone(mat, (cx + c * radius * .4, -radius * .7, cz + s * radius * .4), (cx + c * (radius * .7 + length * .5), -radius - length * .7, cz + s * (radius * .7 + length * .5)), thick, 4)


def fins(m, metal, z, tall, out, core=26, shape="sharp"):
    """Flanges around a head: two seen side on, two nearly edge on."""
    h = tall / 2
    if shape == "sharp":
        pts = "M %d %d L %d %d L %d 0 L %d %d L %d %d Z" % (core * .6, -h, out * .55, -h * .6, out, out * .55, h * .6, core * .6, h)
    elif shape == "hook":
        pts = "M %d %d L %d %d L %d %d Q %d %d %d %d L %d %d Z" % (core * .6, -h, out * .7, -h * .7, out, h * .45, out * .7, h * .2, out * .5, h * .7, core * .6, h)
    else:
        pts = "M %d %d Q %d %d %d 0 Q %d %d %d %d Z" % (core * .6, -h, out * 1.1, -h * .8, out, out * 1.1, h * .8, core * .6, h)
    plate(m[metal], pts, None, (0, z), 9, .8, out, 1, 4, mirror="x", step=.9)
    for turn_x in (-.45, .45):
        tube([(0, -core, z - h), (out * turn_x, -out * .8, z), (0, -core, z + h)], [4, 9, 4], m[metal], 4, .5, 24)
    lathe([(z - h - 14, core * .7), (z - h - 8, core), (z + h + 8, core), (z + h + 14, core * .7)], m[metal], sides=16)


def block_head(m, metal, z, width, tall, deep=70, bands=True, band_="iron"):
    block(m[metal], (0, 0, z), (width, deep, tall), 9)
    if bands:
        for x in (-width * .36, width * .36):
            block(m[band_], (x, 0, z), (width * .1, deep + 8, tall + 8), 3)
            studs(m["steel"], [(x, deep / 2 + 6, z + h) for h in (-tall * .28, tall * .28)], 6)


def cracks_on(mat, paths, z, y, thick=3.0):
    for l in line(paths, 6):
        tube([(p[0], y, z + p[1]) for p in l[::3]], thick, mat, 6, n=30)


# --- one-handed maces -----------------------------------------------------------------------------

@mace_((1, 4))
def club(m):
    club_wood(m, "wood", [(0, 6), (10, 19), (150, 16), (350, 26), (500, 46), (610, 54), (640, 34), (650, 2)], 9)
    wound([(0, 0, 24), (0, 0, 170)], 19, m["rags"], 16, 4)


@mace_((1, 3), 100)
def cudgel(m):
    lathe([(0, 8), (10, 24), (30, 17), (200, 17), (300, 34), (440, 38), (464, 30), (470, 2)], m["dark_wood"])
    for z, r in ((310, 40), (360, 41), (420, 42)):
        lathe([(z - 12, 30), (z - 9, r), (z + 9, r), (z + 12, 30)], m["iron"])
    wound([(0, 0, 36), (0, 0, 180)], 19, m["leather"], 16, 5, cross=True)


@mace_((1, 4))
def mace(m):
    handle(m, 560)
    collar(m["iron"], 530, 40, 24)
    ball(m["dark_steel"], (0, 0, 600), 66, (1, 1, 1), 24)
    lathe([(584, 66), (590, 71), (610, 71), (616, 66)], m["dark_steel"])
    spike(m["iron"], 660, 36, 14)


@mace_((1, 4))
def spiked_club(m):
    club_wood(m, "grey_wood", [(0, 6), (10, 19), (160, 16), (380, 30), (540, 46), (640, 44), (660, 2)], 3)
    wound([(0, 0, 24), (0, 0, 180)], 19, m["black_leather"], 16, 6)
    rng = np.random.default_rng(8)
    for i in range(18):
        z = 400 + i * 13 + rng.uniform(-8, 8)
        side = 1 if i % 2 else -1
        x = side * rng.uniform(28, 40)
        end = (x + side * rng.uniform(38, 62), rng.uniform(-40, 0), z + rng.uniform(-22, 26))
        cone(m["rust"], (x, rng.uniform(-30, 0), z), end, 6.5, 4)
    band(m["iron"], 640, 14, 50)


@mace_()
def flanged_mace(m):
    handle(m, 560, "dark_wood", "black_leather")
    collar(m["iron"], 480, 40, 24)
    fins(m, "steel", 590, 180, 108, 24, "sharp")
    spike(m["iron"], 690, 50, 12)


@mace_()
def war_hammer(m):
    handle(m, 640, "wood", "leather", 14)
    langets(m, "iron", 420, 580, 14)
    block(m["steel"], (58, 0, 600), (84, 56, 76), 6)
    block(m["dark_steel"], (108, 0, 600), (22, 66, 88), 4)
    for x, z in ((124, 576), (124, 624), (124, 600)):
        cone(m["steel"], (x - 8, 0, z), (x + 12, 0, z), 11, 4)
    cone(m["steel"], (-18, 0, 600), (-150, 0, 562), 22, 4, (0, 0, 12))
    eye(m["iron"], 600, 96, 24)
    spike(m["iron"], 646, 64, 12)


@mace_()
def morning_star(m):
    handle(m, 560, "red_wood", "black_leather")
    collar(m["dark_steel"], 520, 40, 24)
    ball(m["dark_steel"], (0, 0, 590), 58, (1, 1, 1), 20)
    spikes(m["steel"], (0, 590), 58, 72, 10, 12, math.pi / 2)


@mace_()
def bell_mace(m):
    handle(m, 500, "dark_wood", "leather")
    collar(m["bronze"], 490, 36, 26)
    lathe([(500, 30), (510, 92), (522, 96), (536, 80), (570, 66), (640, 56), (680, 44), (696, 24), (700, 2)], m["bronze"], sides=36)
    lathe([(546, 68), (550, 79), (560, 79), (566, 64)], m["bronze"])
    ring(m["iron"], (0, 0, 716), 20, 7)
    cracks_on(m["black_steel"], "M 30 -190 L 14 -140 L 34 -100 L 6 -60 M 14 -140 L -10 -122", 700, -72, 3.4)


@mace_()
def knobbed_mace(m):
    handle(m, 540, "grey_wood", "tan_leather")
    lathe([(470, 20), (500, 34), (540, 70), (590, 80), (650, 68), (690, 34), (700, 2)], m["dark_steel"], sides=20)
    for z, r, n in ((530, 62, 3), (580, 80, 4), (635, 72, 3), (680, 40, 2)):
        for k in range(n):
            x = -r + 2 * r * k / max(1, n - 1)
            ball(m["steel"], (x, -math.sqrt(max(0, r * r - x * x)) * .9 - 6, z), 20, (1, .9, 1))


@mace_()
def bone_mace(m):
    tube([(0, 0, 10), (6, 0, 200), (-6, 0, 420), (0, 0, 560)], [20, 16, 18, 30], m["bone"], 20, .85)
    for x, z, r in ((-30, 596, 44), (34, 604, 38), (0, 570, 36), (-6, 12, 27), (14, 16, 22)):
        ball(m["bone"], (x, 0, z), r, (1, .85, 1), 20)
    for z in (550, 620):
        lathe([(z - 9, 30), (z - 6, 74 if z > 600 else 52), (z + 6, 74 if z > 600 else 52), (z + 9, 30)], m["iron"], oval=.6)
    wound([(0, 0, 40), (0, 0, 190)], 21, m["rags"], 15, 9, cross=True)
    chain(m["rust"], [(20, -22, 560), (70, -10, 470), (40, -20, 390)], 13, 3)


@mace_()
def jagged_star(m):
    handle(m, 540, "dark_wood", "red_rags")
    ball(m["black_steel"], (0, 0, 580), 54, (1, 1, 1), 10)
    rng = np.random.default_rng(11)
    for i in range(14):
        a = i * 2 * math.pi / 14 + rng.uniform(-.2, .2)
        n = rng.uniform(32, 120)
        start = (math.cos(a) * 34, rng.uniform(-40, 4), 580 + math.sin(a) * 34)
        cone(m["dark_steel"], start, (math.cos(a) * (50 + n), start[1] * 1.6, 580 + math.sin(a) * (50 + n)), rng.uniform(11, 17), 3, (rng.uniform(-14, 14), 0, rng.uniform(-14, 14)))
    collar(m["rust"], 505, 34, 25)


@mace_()
def black_hammer(m):
    handle(m, 640, "dark_wood", "black_leather", 16)
    langets(m, "black_steel", 420, 540, 16)
    block(m["black_steel"], (0, 0, 600), (184, 80, 112), 8)
    for x in (-100, 100):
        block(m["iron"], (x, 0, 600), (20, 92, 126), 5)
    eye(m["black_steel"], 600, 132, 28)
    lathe([(656, 20), (664, 24), (684, 20), (690, 2)], m["black_steel"])


@mace_()
def skull_mace(m):
    handle(m, 550, "dark_wood", "leather")
    collar(m["iron"], 520, 36, 26)
    skull(m["iron"], (0, 0, 620), 86, eyes=m["ember"])
    for x, h in ((-52, 52), (-22, 26), (20, 62), (54, 34)):
        cone(m["rust"], (x, 0, 676), (x * 1.45, 0, 690 + h), 13, 4)
    band(m["iron"], 672, 14, 58)


@mace_()
def penitents_mace(m):
    handle(m, 500, "grey_wood", "rags")
    collar(m["iron"], 490, 34, 30)
    block(m["dark_steel"], (0, 0, 580), (110, 90, 140), 8)
    for z in (512, 650):
        block(m["bronze"], (0, 0, z), (134, 102, 16), 4)
    disc(m["bronze"], (0, -48, 580), 30, 6)
    block(m["black_steel"], (0, -56, 580), (8, 6, 80), 1); block(m["black_steel"], (0, -56, 590), (40, 6, 8), 1)
    lathe([(656, 62), (690, 26), (726, 6), (730, 1)], m["bronze"], sides=4)
    chain(m["iron"], [(-62, -52, 640), (20, -62, 570), (66, -48, 520), (86, -20, 420), (70, -10, 340)], 15, 3.6)


@mace_()
def ruinbringer(m):
    handle(m, 560, "dark_wood", "black_leather", 17, "black_steel")
    for z in (470, 500):
        collar(m["black_steel"], z, 24, 28)
    fins(m, "black_steel", 600, 210, 130, 30, "hook")
    cracks = "M 0 -90 L 12 -40 L -8 0 L 10 50 L -4 96 M -8 0 L -44 22 M 12 -40 L 46 -52"
    cracks_on(m["ember"], cracks, 600, -36, 4.5)
    spike(m["black_steel"], 710, 74, 18)


# --- two-handed maces -----------------------------------------------------------------------------

def pole(m, top, wood="wood", radius=21, wrap_="leather", foot="iron", grip=330):
    handle(m, top, wood, wrap_, radius, foot, grip, 7)


@maul_()
def great_club(m):
    club_wood(m, "grey_wood", [(0, 8), (14, 28), (80, 20), (420, 30), (700, 66), (900, 92), (990, 80), (1015, 40), (1020, 2)], 14, 5)
    wound([(0, 0, 40), (0, 0, 330)], 26, m["rags"], 22, 4)
    cone(m["grey_wood"], (60, 0, 640), (140, -10, 745), 26, 8)
    cone(m["grey_wood"], (-74, 0, 800), (-138, -20, 850), 22, 8)


@maul_()
def maul(m):
    pole(m, 900, "pale_wood", 20)
    lathe([(820, 2), (822, 40), (826, 46), (978, 46), (982, 40), (984, 2)], m["iron"])
    block(m["wood"], (0, 0, 900), (270, 118, 140), 30)
    for x in (-112, 112):
        block(m["iron"], (x, 0, 900), (26, 128, 150), 6)
        studs(m["steel"], [(x, 66, 850), (x, 66, 950)], 8)


@maul_()
def iron_maul(m):
    pole(m, 950, "wood", 21, "black_leather")
    langets(m, "iron", 700, 850, 21)
    block(m["dark_steel"], (0, 0, 915), (250, 104, 128), 16)
    for x in (-134, 134):
        block(m["iron"], (x, 0, 915), (28, 116, 142), 8)
    eye(m["iron"], 915, 150, 30)


@maul_()
def great_mace(m):
    pole(m, 860, "dark_wood", 22, "leather", "iron")
    collar(m["iron"], 740, 50, 34)
    fins(m, "iron", 890, 250, 165, 40, "hook")
    spike(m["iron"], 1030, 90, 24)


@maul_()
def sledgehammer(m):
    pole(m, 960, "pale_wood", 19, "rags")
    block(m["rust"], (0, 0, 918), (190, 86, 92), 24)
    for x in (-84, 84):
        block(m["iron"], (x, 0, 918), (40, 96, 102), 12)
    block(m["rust"], (0, 0, 964), (30, 20, 16), 2)


@maul_()
def spiked_maul(m):
    pole(m, 880, "dark_wood", 21)
    lathe([(750, 30), (762, 82), (790, 92), (990, 92), (1014, 80), (1020, 2)], m["wood"], sides=14)
    for z in (790, 985):
        lathe([(z - 16, 80), (z - 12, 100), (z + 12, 100), (z + 16, 80)], m["iron"])
    for i, z in enumerate((830, 890, 950)):
        for s in (-1, 1):
            cone(m["iron"], (s * 84, 0, z + 14 * s), (s * 172, 0, z + 24 * s), 17, 4)
        for x in (-40, 40):
            cone(m["iron"], (x + 20 * (i % 2), -84, z), (x * 1.5 + 20 * (i % 2), -158, z + 16), 15, 4)


@maul_()
def war_maul(m):
    pole(m, 930, "wood", 20, "black_leather")
    langets(m, "iron", 660, 840, 20)
    block(m["steel"], (82, 0, 900), (120, 82, 112), 8)
    block(m["dark_steel"], (156, 0, 900), (30, 96, 132), 5)
    plate(m["steel"], "M -20 46 L -90 40 Q -190 20 -240 -80 Q -170 -40 -90 -38 L -20 -46 Z", "M -240 -80 Q -170 -40 -90 -38", (0, 900), 28, .5, 260, 36, 5)
    eye(m["iron"], 900, 136, 30)
    spike(m["iron"], 966, 110, 20)


@maul_((2, 8))
def tombstone_maul(m):
    pole(m, 1150, "grey_wood", 23, "rags")
    plate(m["stone"], "M -132 -150 L 132 -150 L 140 80 Q 136 190 0 196 Q -136 190 -140 80 Z", None, (0, 1000), 46, .92, 300, 1, 14, step=.9, rough=.12, nicks=0, seed=5,
          grooves=[("M 0 130 L 0 -60", 9, 14), ("M -52 72 L 52 72", 9, 14), ("M -70 -100 L 70 -100", 5, 8), ("M 60 190 L 44 140 L 66 110", 4, 9)])
    chain(m["rust"], [(-150, -40, 920), (0, -66, 880), (150, -40, 940)], 22, 5.5)
    chain(m["rust"], [(-150, -40, 1110), (0, -66, 960), (150, -40, 1090)], 22, 5.5)


@maul_((2, 8))
def great_star(m):
    pole(m, 1000, "red_wood", 22, "black_leather", "dark_steel")
    collar(m["dark_steel"], 880, 60, 36)
    ball(m["dark_steel"], (0, 0, 1010), 108, (1, 1, 1), 28)
    spikes(m["steel"], (0, 1010), 108, 100, 12, 24, math.pi / 2)


@maul_()
def anvil_hammer(m):
    pole(m, 960, "dark_wood", 23)
    plate(m["dark_steel"], "M -190 60 L 130 60 L 130 26 L 70 10 Q 44 -20 54 -52 L 96 -66 L 96 -96 L -84 -96 L -84 -66 L -40 -52 Q -26 -16 -66 14 Q -130 22 -190 60 Z",
          None, (20, 930), 62, .95, 300, 1, 10, step=1.1, rough=.25, seed=2)
    block(m["steel"], (-8, 0, 992), (316, 126, 14), 4)
    eye(m["iron"], 852, 60, 34)


@maul_()
def bonecrusher(m):
    tube([(0, 0, 20), (10, 0, 380), (-10, 0, 700), (0, 0, 860)], [26, 21, 24, 40], m["bone"], 20, .85)
    wound([(0, 0, 40), (0, 0, 330)], 29, m["black_leather"], 20, 5, cross=True)
    for x, z, r in ((-70, 900, 74), (72, 914, 68), (0, 960, 80), (-30, 850, 56), (44, 856, 52), (0, 34, 40)):
        ball(m["bone"], (x, -r * .2, z), r, (1, .85, 1), 22)
    for x, z in ((-140, 930), (138, 960), (-50, 1042), (48, 1038)):
        cone(m["bone"], (x * .6, 0, z - 14), (x * 1.18, 0, z + 34), 26, 8)
    lathe([(786, 30), (792, 52), (822, 52), (828, 30)], m["iron"])


@maul_((2, 8))
def cathedral_maul(m):
    pole(m, 920, "dark_wood", 23, "blue_rags", "bronze")
    collar(m["bronze"], 860, 56, 40)
    block(m["stone"], (0, 0, 990), (188, 130, 200), 6)
    block(m["bronze"], (0, 0, 892), (220, 146, 20), 4); block(m["bronze"], (0, 0, 1092), (220, 146, 20), 4)
    for x in (-104, 104):
        block(m["stone"], (x, -40, 990), (26, 60, 180), 3)
        lathe([(1100, 18), (1104, 22), (1190, .8)], m["bronze"], sides=4, at=(x * K, 0))
        ball(m["bronze"], (x, 0, 1192), 9)
    lathe([(1100, 58), (1110, 62), (1240, .8)], m["bronze"], sides=4)
    for x, w in ((0, 30), (-58, 18), (58, 18)):
        plate(m["black_steel"], "M %d -56 L %d 26 Q %d 60 0 72 Q %d 60 %d 26 L %d -56 Z" % (-w, -w, -w, w, w, w), None, (x, 988), 8, .9, 100, 1, 3, y=-66)


@maul_((2, 8))
def ogres_hammer(m):
    club_wood(m, "dark_wood", [(0, 10), (16, 40), (90, 28), (500, 32), (900, 40), (1000, 2)], 6, 9)
    wound([(0, 0, 40), (0, 0, 340)], 36, m["tan_leather"], 28, 4)
    plate(m["stone"], "M -186 -96 L -40 -132 L 176 -104 L 204 52 L 150 128 L -70 118 L -200 84 Z", None, (0, 960), 80, .9, 300, 1, 24, step=1.0, rough=.18, seed=13)
    for x, turn in ((-84, -12), (88, 9)):
        block(m["tan_leather"], (x, 0, 958), (38, 172, 262), 8, turn)
    strip(m["rags"], [(-30, -92, 850), (-52, -96, 760), (-40, -90, 660)], 60, 4)
    tuft(m["fur"], 820, 46, 60, 150, 5)


@maul_((2, 8))
def thunder_maul(m):
    pole(m, 960, "dark_wood", 22, "blue_rags", "steel")
    langets(m, "steel", 700, 860, 22)
    for s in (-1, 1):
        x = s * 104
        block(m["dark_steel"], (x, 0, 950), (150, 110, 180), 12)
        block(m["steel"], (s * 188, 0, 950), (24, 124, 196), 6)
    eye(m["iron"], 950, 150, 40)
    bolt = "M -190 40 L -130 -10 L -110 26 L -50 -36 M 50 46 L 100 -14 L 126 22 L 188 -38"
    cracks_on(m["ghost"], bolt, 950, -62, 5)
    spike(m["steel"], 1040, 80, 20)


@maul_((2, 8))
def earthshaker(m):
    pole(m, 920, "dark_wood", 25, "black_leather", "black_steel")
    collar(m["black_steel"], 800, 70, 46)
    plate(m["stone"], "M -150 -150 L 20 -186 L 160 -132 L 212 20 L 156 164 L 10 204 L -140 160 L -206 16 Z", None, (0, 1000), 100, .8, 280, 1, 30, step=1.0, rough=.16, seed=21)
    for x, z, r in ((-130, 1100, 60), (140, 920, 56), (120, 1110, 46), (-120, 880, 44)):
        ball(m["black_steel"], (x, -40, z), r, (1, .8, 1), 7)
    for turn in (38, -38):
        block(m["black_steel"], (0, 0, 1000), (44, 196, 400), 6, turn)
    cracks = "M 0 -170 L 30 -90 L -14 -20 L 34 60 L -8 170 M -14 -20 L -90 10 L -130 -40 M 34 60 L 110 80 L 150 30"
    cracks_on(m["ember"], cracks, 1000, -104, 7)
    spike(m["black_steel"], 1170, 100, 30)


# --- sceptres -------------------------------------------------------------------------------------

def rod(m, top, metal="bronze", radius=13, wrap_="black_leather", foot=None, knops=(), grip=180):
    foot = foot or metal
    ball(m[foot], (0, 0, 22), 24, (1, .85, 1))
    haft(m[metal], 30, top, radius)
    wound([(0, 0, 52), (0, 0, grip)], radius + 2, m[wrap_], 13, 3, cross=True)
    for z in (48, grip + 6) + tuple(knops):
        band(m[foot], z, 11, radius + 7)


@sceptre_()
def sceptre(m):
    rod(m, 540, "bronze", knops=(360, 520))
    ball(m["bronze"], (0, 0, 592), 62, (1, 1, 1), 24)
    ring(m["gold"], (0, 0, 592), 63, 5, axis=(0, 0, 1))
    spike(m["gold"], 650, 40, 10)


@sceptre_()
def acolytes_rod(m):
    rod(m, 600, "iron", 11, "rags", knops=(560,))
    block(m["iron"], (0, 0, 660), (20, 16, 130), 4)
    block(m["iron"], (0, 0, 678), (96, 16, 20), 4)


@sceptre_()
def chapel_sceptre(m):
    rod(m, 500, "dark_steel", knops=(490,))
    block(m["silver"], (0, 0, 558), (88, 66, 96), 4)
    block(m["silver"], (0, 0, 506), (110, 80, 14), 3); block(m["silver"], (0, 0, 612), (110, 80, 14), 3)
    block(m["black_steel"], (0, -34, 550), (26, 6, 60), 2)
    plate(m["dark_steel"], "M -60 0 L 0 120 L 60 0 Z", None, (0, 620), 30, .7, 130, 1, 4)
    block(m["silver"], (0, 0, 768), (8, 8, 56), 1); block(m["silver"], (0, 0, 776), (32, 8, 8), 1)
    for x in (-52, 52):
        lathe([(618, 9), (622, 11), (676, .6)], m["silver"], sides=4, at=(x * K, 0))


@sceptre_()
def bone_sceptre(m):
    rod(m, 530, "bone", 13, "black_leather", "iron", knops=(500,))
    ball(m["stone"], (0, 0, 600), 44, (1, .9, 1), 24)
    for s in (-1, 1):
        for x, z, tip in ((56, 590, 674), (80, 560, 642), (34, 640, 694)):
            tube([(s * 8, -10, 525), (s * x, -24, z), (s * x * .38, -30, tip)], [10, 7, 2], m["bone"], 10)
            ball(m["bone"], (s * x, -24, z), 10)
    band(m["iron"], 530, 20, 30)


@sceptre_()
def censer_sceptre(m):
    rod(m, 490, "iron", 12, "red_rags", knops=(470,))
    lathe([(490, 14), (506, 46), (520, 52), (528, 48), (532, 2)], m["bronze"])
    ball(m["ember"], (0, 0, 566), 30, (1, 1, 1), 14)
    for x in (-62, -24, 24, 62):
        tube([(x * .6, -abs(34 - abs(x) * .3), 528), (x, -44 + abs(x) * .5, 590), (x * .35, -10, 660)], 4.5, m["iron"], 8)
    ring(m["iron"], (0, 0, 590), 62, 5, axis=(0, 0, 1))
    lathe([(652, 34), (664, 30), (694, 10), (704, 2)], m["bronze"])
    ring(m["iron"], (0, 0, 722), 16, 4)
    chain(m["iron"], [(38, -20, 650), (82, -16, 580), (70, -12, 500)], 11, 2.4)


@sceptre_()
def bishops_sceptre(m):
    rod(m, 560, "silver", 11, "blue_rags", knops=(380, 540))
    tube([(0, 0, 552), (-6, 0, 660), (20, 0, 730), (70, 0, 736), (96, 0, 692), (74, 0, 646), (36, 0, 660), (46, 0, 694)], [14, 13, 13, 12, 11, 9, 7, 5], m["silver"], 16, n=80)
    for x, z in ((-22, 652), (-6, 722), (38, 752), (92, 734)):
        cone(m["silver"], (x + 8, 0, z - 8), (x - 14, 0, z + 14), 8, 6)
    ball(m["pale_gem"], (48, -6, 690), 13)


@sceptre_()
def star_sceptre(m):
    rod(m, 540, "bronze", 12, "black_leather", knops=(520,))
    pts = [((118 if i % 4 == 0 else 84 if i % 4 == 2 else 40) * math.cos(i * math.pi / 8 + math.pi / 2), (118 if i % 4 == 0 else 84 if i % 4 == 2 else 40) * math.sin(i * math.pi / 8 + math.pi / 2)) for i in range(16)]
    plate(m["bronze"], "M " + " L ".join("%.1f %.1f" % p for p in pts) + " Z", None, (0, 640), 20, .5, 120, 1, 6)
    disc(m["gold"], (0, -14, 640), 30, 10)
    ball(m["blue_gem"], (0, -26, 640), 15)


@sceptre_()
def war_sceptre(m):
    rod(m, 540, "steel", 13, "red_rags", "bronze", knops=(440, 470))
    fins(m, "steel", 590, 130, 78, 22, "sharp")
    block(m["gold"], (0, -14, 712), (12, 12, 80), 2); block(m["gold"], (0, -14, 722), (48, 12, 12), 2)
    ball(m["red_gem"], (0, -30, 590), 14)


@sceptre_()
def relic_sceptre(m):
    rod(m, 520, "gold", 11, "red_rags", knops=(500,))
    for z in (535, 665):
        lathe([(z - 14, 18), (z - 10, 54), (z + 10, 54), (z + 14, 18)], m["gold"], sides=12)
    lathe([(549, 34), (560, 40), (640, 40), (651, 34)], m["pale_gem"], sides=12)
    cone(m["bone"], (0, -44, 565), (10, -46, 638), 13, 8, (-8, 0, 0))
    for x in (-48, 48):
        tube([(x, -10, 535), (x, -10, 665)], 6, m["gold"], 8)
    lathe([(679, 30), (710, 12), (726, 4), (730, 1)], m["gold"], sides=12)
    ball(m["gold"], (0, 0, 736), 12)


@sceptre_()
def raven_sceptre(m):
    rod(m, 560, "black_steel", 12, "black_leather", "iron", knops=(540,))
    ball(m["violet_gem"], (0, -16, 596), 34, (1, 1, 1), 24)
    for s in (-1, 1):
        for k, x in enumerate((46, 26)):
            tube([(s * 8, 0, 560), (s * x, -20 - k * 16, 580), (s * x * .5, -36 - k * 8, 622)], [8, 6, 2], m["iron"], 8)
    ball(m["black_steel"], (-6, 0, 668), 42, (1.1, .8, .9), 20)
    ball(m["black_steel"], (30, -6, 716), 25, (1, .9, .95), 18)
    cone(m["iron"], (48, -6, 718), (102, -6, 700), 12, 6)
    ball(m["ember"], (36, -30, 724), 5)
    for k, (x, z) in enumerate(((-118, 650), (-112, 690), (-92, 724))):
        feather(m["black_steel"], (-20, 672), 116 - k * 8, 30, -90 - k * 20, k * 4 - 4)


@sceptre_()
def sun_sceptre(m):
    rod(m, 540, "iron", 12, "tan_leather", "bronze", knops=(520,))
    for i in range(16):
        a = i * math.pi / 8
        c, s = math.cos(a), math.sin(a)
        n = 120 if i % 2 == 0 else 96
        bend = a + (.22 if i % 2 == 0 else -.18)
        tube([(c * 56, 0, 640 + s * 56), (c * 84, 0, 640 + s * 84), (math.cos(bend) * n, 0, 640 + math.sin(bend) * n)], [9, 6, 1.5], m["dark_steel"], 6, .6)
    disc(m["bronze"], (0, -4, 640), 62, 14, m["black_steel"])
    ball(m["black_steel"], (0, -18, 640), 26, (1, .5, 1))


@sceptre_()
def martyrs_rod(m):
    rod(m, 660, "dark_wood", 12, "rags", "iron", knops=())
    block(m["dark_wood"], (0, 0, 630), (118, 20, 22), 4)
    t = np.linspace(0, 1, 90)
    for phase in (0, math.pi):
        pts = [(math.cos(k * 26 + phase) * 24, math.sin(k * 26 + phase) * 24, 300 + k * 370) for k in t]
        tube(pts, 4.5, m["dark_wood"], 7, n=160)
        for i in range(4, 90, 6):
            x, y, z = pts[i]
            cone(m["horn"], (x, y, z), (x * 2.2, y * 1.6, z + (14 if i % 12 < 6 else -14)), 4.5, 5)
    for x, z, r in ((-22, 660, 23), (26, 640, 18), (4, 690, 16), (-40, 636, 13)):
        ball(m["red_rags"], (x, -18, z), r, (1, .7, .85), 9)
    strip(m["red_rags"], [(52, -12, 624), (68, -14, 560), (56, -12, 500)], 26, 6)


@sceptre_()
def inquisitors_sceptre(m):
    rod(m, 520, "black_steel", 14, "red_rags", "iron", knops=(400, 500))
    lathe([(510, 26), (520, 40), (566, 36), (570, 20)], m["iron"])
    block(m["dark_steel"], (0, 0, 600), (86, 56, 72), 18)
    ball(m["red_gem"], (4, -20, 660), 38, (1, 1, 1), 16)
    for x, h in ((-36, 0), (-12, 6), (14, 4), (38, -6)):
        tube([(x, -16, 618), (x * 1.2, -46, 660 + h), (x * .8, -40, 696 + h)], [13, 11, 9], m["dark_steel"], 10)
    tube([(-44, -10, 580), (-20, -56, 608), (22, -52, 630)], [15, 12, 9], m["dark_steel"], 10)


@sceptre_()
def crown_sceptre(m):
    rod(m, 600, "iron", 13, "blue_rags", "bronze", knops=(420, 560))
    ring(m["gold"], (0, 0, 620), 74, 12, axis=(0, .25, 1))
    for i in range(9):
        a = i * 2 * math.pi / 9 + .2
        c, s = math.cos(a), math.sin(a)
        h = 90 if i % 2 == 0 else 52
        cone(m["gold"], (c * 72, s * 72, 620 - s * 18), (c * 92, s * 92, 620 + h - s * 18), 12, 4)
        ball(m["red_gem" if i % 2 else "green_gem"], (c * 84, s * 84, 620 - s * 20), 9)
    for x in (-70, 70):
        tube([(x, 0, 620), (0, 0, 576)], 6, m["iron"], 8)


@sceptre_()
def voice_of_heaven(m):
    rod(m, 530, "silver", 12, "rags", "gold", knops=(380, 510))
    for s in (-1, 1):
        for k in range(4):
            feather(m["silver"], (s * 30, 580 + k * 22), 130 - k * 14, 36, s * (58 + k * 22), 8 - k, s * 10)
    lathe([(528, 16), (545, 26), (556, 30)], m["gold"])
    ball(m["bone"], (0, 0, 620), 66, (.9, .86, 1.12), 28)
    for x in (-18, 18):
        ball(m["ghost"], (x * 1.3, -56, 630), 10, (1.3, .6, .8))
    ball(m["bone"], (0, -58, 602), 11, (.8, .8, 1.5))
    cracks_on(m["ghost"], "M -6 60 L 8 36 L -4 18 M 8 36 L 30 24", 620, -61, 3.5)
    ring(m["gold"], (0, 10, 730), 62, 6, axis=(0, .5, 1))
