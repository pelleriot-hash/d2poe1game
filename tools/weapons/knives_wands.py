"""Throwing knives and wands. Sizes are in thousandths of a tile."""
import math
import numpy as np
from weapon_parts import *
from . import weapon
from .swords import blade, curved, wave

knife_ = lambda: weapon("throwing_knife", (1, 2), 60, front=-1)
wand_ = lambda: weapon("wand", (1, 3), 90, front=-1)


def tang(m, metal="iron", wrap_="leather", long_=130, radius=13, end="ring"):
    """A short wrapped grip with a ring or knob at the bottom. Returns where the blade begins."""
    if end == "ring":
        ring(m[metal], (0, 0, 20), 22, 7)
    elif end == "knob":
        ball(m[metal], (0, 0, 22), 20, (1, .7, 1))
    block(m[metal], (0, 0, 40 + long_ / 2), (radius * 1.7, radius, long_), 3)
    wound([(0, 0, 46), (0, 0, 34 + long_)], radius, m[wrap_], 11, 3, flat=.75, cross=True)
    return 40 + long_


def flat_(m, metal, pts, z, thick=10, edge=None, **more):
    plate(m[metal], "M " + " L ".join("%.1f %.1f" % p for p in pts) + " Z",
          "M " + " L ".join("%.1f %.1f" % p for p in (edge or pts)), (0, z), thick, .7, 260, 14, 3, step=.7, **more)


# --- throwing knives ------------------------------------------------------------------------------

@knife_()
def throwing_knife(m):
    z = tang(m, "iron", "leather")
    blade(m, z, 260, 34, "steel", 10, profile=[(0, .8), (.55, 1), (1, 0)], groove=False)


@knife_()
def balanced_knife(m):
    z = tang(m, "steel", "tan_leather", end="knob")
    blade(m, z, 270, 44, "steel", 11, profile=[(0, .3), (.3, .4), (.62, 1), (1, 0)], groove=False)
    disc(m["bronze"], (0, -10, z + 168), 18, 5)


@knife_()
def fishbone_knife(m):
    z = tang(m, "iron", "string")
    blade(m, z, 280, 17, "worn_steel", 9, groove=False)
    for i in range(5):
        for s in (-1, 1):
            cone(m["worn_steel"], (s * 10, 0, z + 60 + i * 38), (s * 48, 0, z + 20 + i * 38), 9, 4)


@knife_()
def throwing_dart(m):
    tube([(0, 0, 90), (0, 0, 300)], 11, m["iron"], 8)
    lathe([(290, 11), (310, 18), (460, .6)], m["steel"], sides=4)
    for k, x in enumerate((-30, 0, 30)):
        feather(m["grey_wood" if k != 1 else "red_rags"], (x * .3, 150), 150, 40, -x * .8, -8 if k == 1 else 0)
    wound([(0, 0, 130), (0, 0, 175)], 14, m["string"], 8, 4)


@knife_()
def leaf_blade(m):
    z = tang(m, "bronze", "black_leather")
    blade(m, z - 6, 290, 66, "bronze", 12, profile=[(0, .2), (.18, .42), (.55, 1), (.82, .66), (1, 0)], groove=False, ridges=[("M 0 0 L 0 240", 4, 4)])


@knife_()
def cutpurse(m):
    z = tang(m, "iron", "rags", 110, 12, "knob")
    curved(m, z, 210, 30, 90, "steel", 9, flare=1.3)


@knife_()
def war_dart(m):
    tube([(0, 0, 60), (0, 0, 260)], 13, m["dark_wood"], 8)
    lathe([(240, 12), (250, 34), (310, 38), (330, 16), (340, 13), (470, .6)], m["dark_steel"], sides=6)
    for s in (-1, 1):
        flat_(m, "rust", [(0, 120), (s * 58, 30), (s * 54, -10), (0, 30)], 60, 3, [(s * 58, 30), (s * 54, -10)])


@knife_()
def crows_beak(m):
    z = tang(m, "black_steel", "black_leather")
    flat_(m, "black_steel", [(-20, 0), (22, 0), (36, 110), (78, 180), (130, 170), (110, 130), (146, 150), (120, 230), (40, 250), (-28, 180), (-30, 70)], z, 13)
    ball(m["ember"], (6, -14, z + 180), 7)


@knife_()
def throwing_star(m):
    pts = []
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 2
        for r, da in ((190, 0), (52, math.pi / 4)):
            pts.append((r * math.cos(a + da), r * math.sin(a + da)))
    flat_(m, "steel", pts, 230, 11, holes="M 0 34 Q 34 34 34 0 Q 34 -34 0 -34 Q -34 -34 -34 0 Q -34 34 0 34 Z")
    ring(m["iron"], (0, 0, 230), 38, 8)


@knife_()
def gutting_knife(m):
    z = tang(m, "iron", "red_rags", 130, 15, "knob")
    flat_(m, "worn_steel", [(-22, 0), (24, 0), (30, 40), (78, 120), (76, 200), (30, 262), (-24, 290), (-16, 240), (-46, 224), (-16, 196), (-46, 176), (-16, 148), (-46, 128), (-16, 100), (-30, 60)],
          z, 12, [(24, 0), (30, 40), (78, 120), (76, 200), (30, 262), (-24, 290)], nicks=3, nick=4, rough=.2)


@knife_()
def bone_shard(m):
    tube([(0, 0, 10), (6, 0, 120), (0, 0, 190)], [20, 22, 24], m["bone"], 8)
    wound([(2, 0, 40), (4, 0, 170)], 26, m["rags"], 12, 5, cross=True)
    flat_(m, "bone", [(-26, 0), (30, 0), (44, 90), (30, 130), (40, 170), (6, 320), (-6, 200), (-30, 150), (-20, 100), (-40, 60)], 180, 14, [(30, 0), (44, 90), (30, 130), (40, 170), (6, 320)])


@knife_()
def assassins_knife(m):
    z = tang(m, "black_steel", "black_leather", 140, 11)
    cross(m["black_steel"], z, 36, 9, 14, 10)
    blade(m, z + 4, 300, 21, "dark_steel", 9, profile=[(0, 1), (.7, .75), (1, 0)], groove=False, grooves=[("M 0 20 L 0 220", 5, 7)])
    tube([(0, -9, z + 30), (0, -9, z + 190)], [3, 2], m["green_gem"], 6)


@knife_()
def winged_dagger(m):
    z = tang(m, "steel", "blue_rags", 110)
    for s in (-1, 1):
        flat_(m, "silver", [(0, 0), (s * 62, 14), (s * 108, 90), (s * 66, 62), (s * 74, 40), (s * 40, 36), (0, 40)], z - 14, 7)
    blade(m, z + 10, 260, 27, "steel", 10, groove=False)
    ball(m["blue_gem"], (0, -14, z + 6), 13)


@knife_()
def vipers_fang(m):
    z = tang(m, "bronze", "green_gem", 120, 14, "knob")
    block(m["bronze"], (0, 0, z + 6), (74, 30, 30), 5)
    for s in (-1, 1):
        tube([(s * 22, 0, z + 10), (s * 60, 0, z + 100), (s * 56, 0, z + 200), (s * 20, 0, z + 280)], [17, 14, 9, 1], m["bone"], 8, .6, 40)
    ball(m["red_gem"], (0, -18, z + 8), 9)


@knife_()
def silent_death(m):
    z = tang(m, "black_steel", "black_leather")
    flat_(m, "black_steel", [(-20, 0), (20, 0), (46, 70), (34, 100), (52, 150), (38, 185), (44, 240), (0, 340), (-30, 250), (-18, 210), (-42, 160), (-22, 130), (-38, 70)], z, 15)
    for y in (-13,):
        tube([(4, y, z + 30), (14, y, z + 120), (-4, y, z + 200), (2, y, z + 290)], 2.4, m["violet_gem"], 6)


# --- wands ----------------------------------------------------------------------------------------

def rod(m, pts, radii, mat="wood", grip=None, sides=12, flat=1.0):
    tube(pts, radii, m[mat], sides, flat, n=70)
    if grip:
        wound([(0, 0, 20), (0, 0, 160)], radii[0] + 3, m[grip], 12, 3, cross=True)


@wand_()
def yew_wand(m):
    rod(m, [(0, 0, 0), (0, 0, 250), (4, 0, 500)], [23, 17, 9], "red_wood")
    lathe([(0, 2), (6, 28), (30, 28), (38, 20)], m["red_wood"])
    for z in (150, 165):
        band(m["pale_wood"], z, 8, 23)


@wand_()
def willow_wand(m):
    rod(m, [(0, 0, 0), (0, 0, 160), (-16, 0, 330), (0, 0, 440), (44, 0, 500), (80, 0, 470), (66, 0, 430), (40, 0, 444)], [20, 18, 13, 11, 10, 8, 6, 3], "pale_wood", "tan_leather")


@wand_()
def bone_wand(m):
    rod(m, [(0, 0, 10), (0, 0, 200), (0, 0, 210)], [18, 14, 17], "bone", "black_leather")
    ball(m["bone"], (0, 0, 10), 26, (1, .8, 1))
    ball(m["bone"], (0, 0, 225), 28, (1, .8, .8))
    tube([(0, 0, 230), (6, 0, 350), (0, 0, 368)], [15, 12, 16], m["bone"], 10)
    ball(m["bone"], (0, 0, 380), 22, (1, .8, .8))
    tube([(0, 0, 385), (-4, 0, 500)], [13, 6], m["bone"], 10)
    for y in (-16,):
        for p in line(RUNES[2], 2):
            tube([((x - 2.5) * 3.2, -18, 270 + (5 - v) * 7) for x, v in p], 2.6, m["black_steel"], 6, n=8)


@wand_()
def hazel_wand(m):
    rod(m, [(0, 0, 0), (10, 0, 150), (-10, 0, 300), (6, 0, 420), (0, 0, 520)], [20, 17, 14, 11, 7], "wood", "leather")
    t = np.linspace(0, 1, 120)
    tube([(10 * math.sin(k * 5) * (1 - k) + math.cos(k * 48) * 19 * (1 - .4 * k), math.sin(k * 48) * 19 * (1 - .4 * k), 180 + k * 260) for k in t], 4.5, m["bronze"], 6, n=300)
    limb_end = (40, 0, 380)
    tube([(-4, 0, 320), limb_end], [10, 5], m["wood"], 8)


@wand_()
def crystal_wand(m):
    rod(m, [(0, 0, 0), (0, 0, 180), (0, 0, 340)], [20, 15, 15], "dark_wood", "black_leather")
    lathe([(320, 16), (340, 30), (356, 24)], m["iron"])
    lathe([(350, 14), (380, 40), (470, 34), (530, 1)], m["pale_gem"], sides=6)
    for s in (-1, 1):
        tube([(s * 20, 0, 344), (s * 46, 0, 390), (s * 30, 0, 444)], [9, 7, 3], m["iron"], 8)


@wand_()
def thorn_wand(m):
    rod(m, [(0, 0, 0), (-10, 0, 180), (12, 0, 340), (0, 0, 520)], [19, 16, 13, 4], "black_steel", "rags")
    for i in range(11):
        z = 190 + i * 30
        s = 1 if i % 2 else -1
        x = np.interp(z, [180, 340, 520], [-10, 12, 0])
        cone(m["horn"], (x, -6, z), (x + s * (58 - i * 2), -16, z + 30), 9, 5)


@wand_()
def grim_wand(m):
    rod(m, [(0, 0, 0), (0, 0, 200), (0, 0, 420)], [20, 14, 13], "dark_wood", "black_leather")
    band(m["iron"], 410, 16, 24)
    skull(m["bone"], (0, -4, 470), 46)


@wand_()
def silver_wand(m):
    rod(m, [(0, 0, 0), (0, 0, 250), (0, 0, 500)], [15, 11, 7], "silver", "blue_rags")
    for z in (8, 170, 200, 400):
        band(m["silver"], z, 12, 20)
    ball(m["silver"], (0, 0, 516), 18)
    ball(m["ghost"], (0, -16, 516), 6)


@wand_()
def raven_wand(m):
    rod(m, [(0, 0, 0), (0, 0, 200), (0, 0, 400)], [19, 14, 14], "black_steel", "black_leather")
    ball(m["violet_gem"], (0, -8, 462), 32, (1, 1, 1), 20)
    lathe([(380, 16), (398, 28), (414, 18)], m["horn"])
    for x, y in ((-44, -8), (44, -8), (0, -44)):
        tube([(0, 0, 400), (x, y, 440), (x * .9, y, 484), (x * .25, y * .5 - 8, 512)], [12, 10, 7, 1], m["horn"], 8, n=40)
    feather(m["black_steel"], (-10, 396), 130, 34, -34, 4)


@wand_()
def burnt_wand(m):
    rod(m, [(0, 0, 0), (8, 0, 170), (-12, 0, 340), (6, 0, 500)], [23, 19, 16, 12], "black_steel", "rags", 7)
    for pts in ([(-4, -16, 250), (8, -17, 300), (-12, -15, 340)], [(-8, -13, 390), (4, -13, 440), (8, -11, 500)]):
        tube(pts, 4, m["ember"], 6)
    ball(m["ember"], (6, 0, 508), 14, (1, 1, 1.4), 8)
    cone(m["black_steel"], (-12, 0, 340), (-64, 0, 400), 11, 5)


@wand_()
def petrified_wand(m):
    rod(m, [(0, 0, 0), (-6, 0, 180), (10, 0, 360), (0, 0, 500)], [26, 21, 23, 17], "stone", "tan_leather", 7)
    for x, z, r in ((18, 250, 17), (-14, 420, 18), (8, 500, 20)):
        ball(m["stone"], (x, -4, z), r, (1, .8, 1.3), 7)


@wand_()
def serpent_wand(m):
    rod(m, [(0, 0, 0), (0, 0, 200), (0, 0, 430)], [18, 13, 12], "dark_wood", "black_leather")
    t = np.linspace(0, 1, 100)
    pts = [(math.cos(k * 19) * 24, math.sin(k * 19) * 24, 170 + k * 260) for k in t]
    tube(pts + [(46, -8, 460), (50, -14, 510), (26, -18, 528)], [2, 8, 12, 13], m["bronze"], 10, n=240)
    ball(m["bronze"], (20, -18, 530), 20, (1.35, .9, .8))
    ball(m["green_gem"], (-10, -14, 500), 24, (1, 1, 1), 18)
    ball(m["red_gem"], (14, -34, 536), 5)


@wand_()
def lich_wand(m):
    rod(m, [(0, 0, 0), (0, 0, 180), (-8, 0, 280)], [19, 16, 19], "horn", "rags")
    tube([(-8, 0, 280), (8, 0, 390)], [15, 13], m["horn"], 10)
    ball(m["horn"], (8, 0, 394), 19, (1, .8, .8))
    tube([(8, 0, 396), (-4, 0, 460), (-34, 0, 512)], [13, 10, 4], m["horn"], 10)
    cone(m["bone"], (-32, 0, 506), (-62, 0, 530), 7, 6)
    for z, x in ((306, -4), (336, 0)):
        ring(m["gold"], (x, 0, z), 20, 7, axis=(.15, 0, 1))
    ball(m["red_gem"], (-4, -22, 336), 9)


@wand_()
def hollow_wand(m):
    lathe([(0, 2), (8, 26), (24, 24), (32, 18), (420, 16), (430, 26), (500, 30), (506, 20), (480, 14)], m["black_steel"], sides=8)
    wound([(0, 0, 40), (0, 0, 170)], 21, m["black_leather"], 12, 3, cross=True)
    for i, z in enumerate((230, 290, 350)):
        ball(m["ghost"], (0, -16, z), 8, (.8, .6, 2.0 - i * .3))
    for z in (190, 400):
        band(m["iron"], z, 12, 22)


@wand_()
def dying_star(m):
    rod(m, [(0, 0, 0), (0, 0, 200), (0, 0, 360)], [20, 13, 12], "black_steel", "black_leather")
    for s, lift in ((-1, 0), (1, 30)):
        tube([(0, 0, 350), (s * 56, 0, 390 + lift), (s * 54, 0, 470 + lift), (s * 10, -6, 520 + lift * .4)], [13, 11, 8, 1], m["black_steel"], 8, n=50)
    star = [((46 if i % 2 == 0 else 14) * math.cos(i * math.pi / 8 + math.pi / 2), (46 if i % 2 == 0 else 14) * math.sin(i * math.pi / 8 + math.pi / 2)) for i in range(16)]
    plate(m["ember"], "M " + " L ".join("%.1f %.1f" % p for p in star) + " Z", None, (0, 444), 14, .2, 50, 1, 5, step=.7)
    ball(m["pale_gem"], (0, -12, 444), 14)
