"""Polearms, spears and staves. Sizes are in thousandths of a tile."""
import math
import numpy as np
from weapon_parts import *
from . import weapon
from .swords import blade, curved, wave

polearm_ = lambda cells=(2, 8), grip=560: weapon("polearm", cells, grip, "two_handed", front=-1)
spear_ = lambda cells=(1, 8), grip=600: weapon("spear", cells, grip, "two_handed", front=-1)
staff_ = lambda cells=(1, 7), grip=620: weapon("staff", cells, grip, "two_handed", front=-1)


def pole(m, top, wood="wood", radius=17, foot="iron", grip=(400, 640), wrap_="leather", seed=3, spike_=0):
    """A long shaft with a shoe at the bottom and a wrapped place for the hands."""
    if spike_:
        lathe([(-spike_, .5), (0, radius * 1.1)], m[foot], sides=8)
    lathe([(0, radius * 1.2), (6, radius * 1.45), (50, radius * 1.3), (58, radius * .9)], m[foot])
    haft(m[wood], 40, top, radius)
    if wrap_ and grip:
        wound([(0, 0, grip[0]), (0, 0, grip[1])], radius + 2, m[wrap_], 17, seed, cross=True)
        band(m[foot], grip[0] - 5, 10, radius + 6); band(m[foot], grip[1] + 5, 10, radius + 6)


def socket(m, z, long_=130, radius=21, metal="iron", strap=0):
    """The sleeve that holds a head on the pole. z is its top."""
    lathe([(z - long_, radius * .85), (z - long_ + 6, radius * 1.15), (z - long_ + 18, radius), (z - 8, radius * 1.05), (z, radius * .7)], m[metal])
    if strap:
        langets(m, metal, z - long_ - strap, z - long_ + 20, radius - 4)


def head(m, path_, edge, z, metal="steel", thick=13, reach=260, grind=34, **more):
    plate(m[metal], path_, edge, (0, z), thick, .7, reach, grind, 4, step=.9, **more)


def leaf(m, z, length, wide, metal="steel", thick=13):
    blade(m, z, length, wide, metal, thick, profile=[(0, .35), (.12, .75), (.34, 1), (.7, .62), (1, 0)], groove=False, ridges=[("M 0 0 L 0 %d" % (length * .85), 4, 4)])


def mirrored_head(m, path_, edge, z, metal="steel", thick=12, reach=200, grind=24, **more):
    plate(m[metal], path_, edge, (0, z), thick, .75, reach, grind, 4, mirror="x", step=.9, **more)


# --- polearms -------------------------------------------------------------------------------------

@polearm_()
def bill(m):
    pole(m, 1240, "grey_wood")
    socket(m, 1260, strap=90)
    head(m, "M -20 0 L 34 0 L 44 180 Q 80 240 150 230 Q 176 200 168 150 Q 220 190 200 270 Q 150 350 46 320 L 10 400 L -6 300 L -22 190 L -100 170 L -24 130 Z",
         "M 44 0 L 44 180 Q 80 240 150 230 Q 176 200 168 150 Q 220 190 200 270 Q 150 350 46 320 L 10 400", 1250, "worn_steel", nicks=4, nick=6, rough=.2)


@polearm_()
def glaive(m):
    pole(m, 1180, "dark_wood", wrap_="black_leather")
    socket(m, 1200, strap=80)
    head(m, "M -22 0 L 30 0 Q 110 160 96 330 Q 80 430 -26 500 Q 10 380 -22 260 Z", "M 30 0 Q 110 160 96 330 Q 80 430 -26 500", 1190, reach=360,
         grooves=[("M 0 30 Q 40 180 34 320", 3.5, 6)])
    cone(m["iron"], (-20, 0, 1270), (-86, 0, 1300), 10, 6, (0, 0, 12))


@polearm_()
def voulge(m):
    pole(m, 1330, "wood")
    head(m, "M 6 0 L 130 -20 Q 170 120 150 300 L 96 440 L 60 340 L 6 330 Z", "M 130 -20 Q 170 120 150 300 L 96 440", 1020, "iron", 17, 300, 52, nicks=5, nick=7, rough=.18)
    for z in (1060, 1280):
        collar(m["dark_steel"], z, 52, 27)
        studs(m["steel"], [(24, 20, z)], 8)


@polearm_()
def war_scythe(m):
    pole(m, 1200, "pale_wood", wrap_="tan_leather")
    socket(m, 1220, 150, strap=110)
    head(m, "M -24 0 L 22 0 Q 70 260 30 460 Q -10 560 -90 620 Q -40 500 -36 380 Q -30 180 -24 0 Z", "M -24 0 Q -30 180 -36 380 Q -40 500 -90 620", 1210, "worn_steel", 12, 420, 40,
         nicks=5, nick=5, rough=.25, grooves=[("M 4 10 Q 34 250 6 420", 4, 7)])


@polearm_()
def halberd(m):
    pole(m, 1300, "wood")
    socket(m, 1330, 260, 22, strap=120)
    head(m, "M 6 -90 L 60 -60 Q 110 -80 180 -150 Q 140 -10 186 130 Q 100 60 60 60 L 6 90 Z", "M 180 -150 Q 140 -10 186 130", 1190, nicks=3, nick=5, grooves=[("M 40 0 L 110 0", 3, 7)])
    cone(m["steel"], (-18, 0, 1195), (-160, 0, 1140), 24, 4, (0, 0, 16))
    spike(m["steel"], 1320, 300, 26)


@polearm_()
def bardiche(m):
    pole(m, 1400, "dark_wood", 19, wrap_="red_rags")
    head(m, "M 18 -250 L 40 -250 Q 150 -190 170 0 Q 180 210 40 420 Q 90 200 66 80 L 14 40 Z", "M 40 -250 Q 150 -190 170 0 Q 180 210 40 420", 1180, "steel", 14, 340, 46,
         grooves=[("M 60 -170 Q 116 0 80 180", 3, 6)], nicks=3, nick=5)
    for z in (935, 1210):
        collar(m["iron"], z, 56, 29)
        block(m["iron"], (40, 0, z), (54, 26, 34), 4)
    lathe([(1396, 19), (1402, 24), (1416, 22), (1426, 2)], m["iron"])


@polearm_()
def poleaxe(m):
    pole(m, 1280, "wood", 19, grip=(380, 700), wrap_="black_leather", spike_=110)
    langets(m, "steel", 920, 1200, 19)
    for z in (560, 520):
        lathe([(z - 6, 20), (z - 3, 46), (z + 3, 46), (z + 6, 20)], m["steel"])
    head(m, "M 6 -40 L 60 -44 Q 100 -70 136 -100 Q 160 0 136 100 Q 100 70 60 44 L 6 40 Z", "M 136 -100 Q 160 0 136 100", 1230, thick=15, reach=160)
    block(m["steel"], (-66, 0, 1230), (84, 52, 66), 5)
    for dz in (-22, 22):
        for x in (-116,):
            cone(m["steel"], (x + 10, 0, 1230 + dz), (x - 16, 0, 1230 + dz * 1.3), 16, 4)
    eye(m["steel"], 1230, 120, 26)
    spike(m["steel"], 1290, 190, 17)


@polearm_()
def fauchard(m):
    pole(m, 1180, "grey_wood", wrap_="rags")
    socket(m, 1200, strap=90)
    curved(m, 1190, 500, 46, 170, "steel", 13, flare=1.5)
    bow_guard(m["iron"], [(20, 0, 1300), (100, 0, 1310), (130, 0, 1380), (90, 0, 1410)], 11)
    cone(m["iron"], (10, 0, 1220), (90, 0, 1180), 12, 6)


@polearm_()
def guisarme(m):
    pole(m, 1200, "wood")
    socket(m, 1220, strap=100)
    head(m, "M -18 0 L 20 0 L 22 200 L 0 450 L -16 210 Z", "M 20 0 L 22 200 L 0 450 L -16 210", 1210, thick=14, grind=16)
    tube([(0, 0, 1260), (60, 0, 1320), (100, 0, 1420), (150, 0, 1470), (190, 0, 1430), (184, 0, 1360), (146, 0, 1340)], [20, 19, 17, 15, 12, 8, 2], m["iron"], 8, .55, 90)
    cone(m["iron"], (-14, 0, 1250), (-120, 0, 1330), 14, 6, (-16, 0, -10))


@polearm_()
def lochaber_axe(m):
    pole(m, 1420, "dark_wood", 19)
    head(m, "M 20 -200 L 70 -210 Q 140 -60 126 120 Q 116 260 50 330 L 60 210 L 20 170 Z", "M 70 -210 Q 140 -60 126 120 Q 116 260 50 330", 1120, "worn_steel", 15, 300, 40, nicks=4, nick=6, rough=.15)
    for z in (950, 1250):
        collar(m["iron"], z, 60, 29)
    tube([(0, 0, 1380), (0, 0, 1470), (-50, 0, 1520), (-106, 0, 1490), (-100, 0, 1420)], [18, 18, 14, 9, 2], m["iron"], 8, .7, 60)


@polearm_()
def crow_bill(m):
    pole(m, 1300, "black_steel" if False else "dark_wood", 19, wrap_="black_leather")
    socket(m, 1330, 200, 24, "dark_steel", strap=130)
    tube([(0, 0, 1280), (90, 0, 1310), (180, 0, 1270), (232, 0, 1150)], [44, 34, 20, 2], m["dark_steel"], 8, .55, 60)
    tube([(56, 0, 1320), (110, 0, 1326), (170, 0, 1290)], [7, 6, 2], m["steel"], 6)
    block(m["dark_steel"], (-58, 0, 1280), (80, 56, 70), 6)
    disc(m["iron"], (-106, 0, 1280), 40, 10)
    ball(m["ember"], (10, -34, 1288), 9)
    spike(m["dark_steel"], 1322, 150, 17)


@polearm_()
def moon_glaive(m):
    pole(m, 1120, "grey_wood", wrap_="blue_rags", foot="silver")
    socket(m, 1150, 150, 23, "silver")
    head(m, "M -10 0 Q 150 20 190 170 Q 220 330 60 460 Q 130 300 80 200 Q 40 130 -22 150 Z", "M -10 0 Q 150 20 190 170 Q 220 330 60 460", 1140, "cold_steel", 13, 320, 50,
         grooves=[("M 20 40 Q 140 80 156 200 Q 168 300 110 380", 3, 6)])
    ball(m["pale_gem"], (0, -18, 1130), 19)
    tube([(-6, 0, 1140), (-30, 0, 1240), (-20, 0, 1330)], [16, 10, 2], m["silver"], 10)


@polearm_()
def grim_scythe(m):
    pole(m, 1300, "dark_wood", 18, grip=(420, 620), wrap_="rags")
    haft(m["dark_wood"], 0, 1, 1)
    tube([(0, 0, 860), (-70, 0, 880), (-96, 0, 920)], 11, m["dark_wood"], 8)
    collar(m["rust"], 1270, 90, 27)
    saw = "M 30 26 Q 190 30 310 -90 Q 370 -160 380 -260 L 340 -210 L 340 -150 L 286 -150 L 292 -96 L 232 -100 L 232 -46 L 170 -66 L 164 -24 L 96 -46 L 30 -40 Z"
    plate(m["worn_steel"], saw, "M 30 -40 L 96 -46 L 164 -24 L 170 -66 L 232 -46 L 232 -100 L 292 -96 L 286 -150 L 340 -150 L 340 -210 L 380 -260", (-30, 1290), 14, .7, 340, 24, 4,
          step=.9, nicks=4, nick=5, rough=.28, grooves=[("M 40 0 Q 200 4 320 -130", 4, 7)])
    cone(m["rust"], (-20, 0, 1290), (-120, 0, 1320), 20, 6, (0, 0, 16))


@polearm_()
def gatekeepers_halberd(m):
    pole(m, 1260, "dark_wood", 20, "bronze", wrap_="red_rags")
    socket(m, 1290, 240, 28, "bronze", strap=130)
    head(m, "M 10 -110 L 80 -60 Q 140 -90 210 -170 L 180 -70 L 222 -40 L 180 0 L 222 50 L 186 80 L 220 170 Q 130 80 80 70 L 10 100 Z", "M 210 -170 L 180 -70 L 222 -40 L 180 0 L 222 50 L 186 80 L 220 170", 1180, "dark_steel", 15,
         holes="M 70 0 Q 108 -40 146 0 Q 108 40 70 0 Z", grind=22)
    head(m, "M -10 -60 L -90 -40 Q -130 -90 -190 -90 Q -160 -30 -180 0 Q -140 40 -196 120 Q -110 90 -84 40 L -10 70 Z", "M -190 -90 Q -160 -30 -180 0 Q -140 40 -196 120", 1180, "dark_steel", 14, grind=20)
    leaf(m, 1290, 320, 52, "dark_steel", 15)
    disc(m["bronze"], (0, -20, 1180), 40, 10); ball(m["red_gem"], (0, -34, 1180), 17)


@polearm_()
def harvester(m):
    pole(m, 1300, "dark_wood", 14, "black_steel", grip=(430, 600), wrap_="black_leather")
    for i in range(17):
        z = 660 + i * 39
        lathe([(z - 14, 15), (z - 7, 31), (z + 5, 28), (z + 14, 15)], m["bone"], oval=.8, sides=12)
        cone(m["bone"], (-20, 0, z), (-60, 0, z - 22), 9, 5)
    skull(m["bone"], (-6, -4, 1362), 50)
    head(m, "M 0 40 Q 190 60 320 -60 Q 410 -170 390 -340 Q 340 -170 240 -104 Q 140 -44 0 -48 Z", "M 390 -340 Q 340 -170 240 -104 Q 140 -44 0 -48", 1330, "black_steel", 17, 360, 56,
         grooves=[("M 20 12 Q 200 20 320 -130", 5, 9)])
    cone(m["black_steel"], (-30, 0, 1330), (-150, 0, 1420), 22, 6, (-30, 0, -6))


# --- spears ---------------------------------------------------------------------------------------

@spear_((1, 7))
def spear(m):
    pole(m, 1110, "pale_wood", 15, grip=(480, 700))
    socket(m, 1180, 110, 19)
    leaf(m, 1170, 260, 58)


@spear_((1, 7))
def boar_spear(m):
    pole(m, 1080, "wood", 18, grip=(460, 700), wrap_="tan_leather")
    socket(m, 1160, 130, 23, strap=70)
    block(m["iron"], (0, 0, 1070), (190, 24, 22), 5)
    for x in (-95, 95):
        ball(m["iron"], (x, 0, 1070), 17)
    leaf(m, 1150, 280, 82, "worn_steel", 17)


@spear_()
def pike(m):
    pole(m, 1540, "pale_wood", 13, grip=(520, 720), wrap_="rags")
    socket(m, 1580, 90, 16)
    langets(m, "iron", 1360, 1500, 12)
    leaf(m, 1570, 130, 26, thick=11)


@spear_((2, 8))
def trident(m):
    pole(m, 1120, "grey_wood", 17, grip=(480, 700), wrap_="blue_rags", foot="bronze")
    socket(m, 1180, 110, 23, "bronze")
    block(m["bronze"], (0, 0, 1190), (250, 30, 36), 8)
    for x, h in ((-115, 250), (0, 320), (115, 250)):
        tube([(x, 0, 1190), (x, 0, 1190 + h)], [15, 10], m["bronze"], 10)
        plate(m["steel"], "M 0 90 L 34 0 L 12 12 L 8 -20 L -8 -20 L -12 12 L -12 20 Z", None, (x, 1190 + h), 10, .8, 90, 1, 3)


@spear_()
def winged_spear(m):
    pole(m, 1180, "wood", 16, grip=(480, 700), wrap_="black_leather")
    socket(m, 1260, 160, 21, "steel")
    mirrored_head(m, "M 0 0 L 40 0 Q 90 -10 130 -60 Q 130 20 80 50 L 0 60 Z", "M 130 -60 Q 130 20 80 50", 1150, thick=10)
    leaf(m, 1250, 290, 50)


@spear_()
def barbed_spear(m):
    pole(m, 1120, "dark_wood", 16, grip=(470, 690), wrap_="red_rags")
    socket(m, 1170, 100, 20, "dark_steel")
    tube([(0, 0, 1160), (0, 0, 1420)], [14, 11], m["dark_steel"], 8)
    for z, w in ((1180, 90), (1260, 78), (1340, 66)):
        mirrored_head(m, "M 0 50 L %d -40 L %d 0 L 0 0 Z" % (w, w * .35), None, z, "dark_steel", 9)
    leaf(m, 1400, 170, 44, "dark_steel", 12)


@spear_((2, 8))
def partisan(m):
    pole(m, 1100, "wood", 17, grip=(470, 700), wrap_="blue_rags")
    socket(m, 1170, 130, 23, strap=60)
    mirrored_head(m, "M 0 0 L 44 0 Q 70 -20 110 -30 Q 150 30 190 130 Q 120 90 82 110 Q 60 220 0 420 Z", "M 190 130 Q 120 90 82 110 Q 60 220 0 420", 1180, thick=13, reach=300,
                  grooves=[("M 0 20 L 0 290", 4, 6)])
    tuft(m["red_rags"], 1040, 24, 90, 130, 3)


@spear_()
def awl_pike(m):
    pole(m, 1100, "wood", 17, grip=(470, 690))
    socket(m, 1150, 120, 22, strap=80)
    lathe([(1140, 32), (1148, 32), (1152, 16), (1190, 18), (1560, .6)], m["steel"], sides=4)
    disc(m["iron"], (0, 0, 1144), 52, 7)


@spear_((2, 8))
def fuscina(m):
    pole(m, 1180, "red_wood", 14, grip=(500, 720), wrap_="tan_leather", foot="bronze")
    socket(m, 1220, 80, 18, "bronze")
    for s in (-1, 0, 1):
        path_ = [(0, 0, 1210), (s * 90, 0, 1240), (s * 100, 0, 1340), (s * 98, 0, 1500)] if s else [(0, 0, 1210), (0, 0, 1530)]
        tube(path_, [10, 9, 7, 2], m["steel"], 10, n=60)
    ball(m["bronze"], (0, 0, 1215), 26)


@spear_()
def bone_spear(m):
    pole(m, 1000, "grey_wood", 16, grip=(470, 690), wrap_="rags")
    tube([(0, 0, 940), (10, 0, 1150), (-8, 0, 1350), (0, 0, 1540)], [22, 24, 17, 1], m["bone"], 12)
    for i in range(9):
        z = 1020 + i * 48
        for s in (-1, 1):
            cone(m["bone"], (s * 10, 0, z), (s * (78 - i * 6), 0, z + 40), 13 - i * .7, 6, (0, 0, -14))
    wound([(0, 0, 940), (0, 0, 1030)], 26, m["string"], 9, 5, cross=True)
    strip(m["rags"], [(18, -16, 960), (50, -18, 890), (38, -16, 810)], 22, 3)


@spear_((2, 8))
def war_fork(m):
    pole(m, 1100, "dark_wood", 17, grip=(470, 690))
    socket(m, 1150, 130, 23, "iron", strap=80)
    for s in (-1, 1):
        tube([(0, 0, 1130), (s * 76, 0, 1180), (s * 82, 0, 1260), (s * 74, 0, 1600)], [17, 15, 12, 1], m["iron"], 4, .9, 60)
    block(m["iron"], (0, 0, 1190), (130, 24, 22), 4)


@spear_((2, 8))
def banner_spear(m):
    pole(m, 1200, "wood", 16, grip=(440, 660), wrap_="red_rags", foot="bronze")
    socket(m, 1280, 110, 21, "bronze")
    block(m["dark_wood"], (0, 0, 1150), (240, 20, 20), 4)
    for x in (-124, 124):
        ball(m["bronze"], (x, 0, 1150), 16)
    for k, (x, drop) in enumerate(((-86, 330), (-30, 420), (30, 260), (86, 360))):
        strip(m["red_rags"], [(x, -20, 1145), (x + (14 if k % 2 else -10), -24, 1145 - drop * .5), (x + 6, -22, 1145 - drop)], 58, k + 2)
    leaf(m, 1270, 270, 48)


@spear_()
def serpent_spear(m):
    pole(m, 1130, "dark_wood", 16, grip=(440, 640), wrap_="black_leather")
    blade(m, 1170, 380, 46, "steel", 13, profile=wave(380, 46, 3, 17), groove=False)
    socket(m, 1180, 80, 20, "iron")
    t = np.linspace(0, 1, 100)
    pts = [(math.cos(k * 22) * 28, math.sin(k * 22) * 28, 760 + k * 390) for k in t]
    tube(pts, [3, 13, 15], m["dark_steel"], 10, n=200)
    ball(m["dark_steel"], (34, -22, 1165), 30, (1.4, .8, .9))
    ball(m["ember"], (48, -48, 1172), 7)


@spear_()
def impaler(m):
    pole(m, 1000, "dark_wood", 20, grip=(470, 690), wrap_="red_rags")
    socket(m, 1060, 130, 28, "black_steel", strap=110)
    lathe([(1040, 30), (1080, 40), (1150, 30), (1520, .6)], m["black_steel"], sides=6)
    for i, z in enumerate((1100, 1180, 1260, 1330)):
        for s in (-1, 1):
            cone(m["rust"], (s * 20, 0, z + 46 * (s > 0)), (s * (90 - i * 12), 0, z - 40 + 46 * (s > 0)), 14, 4)


@spear_()
def saints_lance(m):
    pole(m, 1100, "pale_wood", 15, grip=(470, 690), wrap_="rags", foot="gold")
    socket(m, 1150, 90, 22, "gold")
    cross(m["gold"], 1160, 72, 16, 22, 26, 12)
    blade(m, 1170, 400, 40, "silver", 14, profile=[(0, .5), (.18, 1), (.55, .5), (1, 0)], groove=False,
          holes="M 0 60 Q 17 100 0 170 Q -17 100 0 60 Z")
    ball(m["ghost"], (0, -8, 1280), 11)
    ring(m["gold"], (0, 0, 1160), 58, 5)


# --- staves ---------------------------------------------------------------------------------------

def limb(m, pts, radii, wood="wood", sides=14, n=90):
    tube(pts, radii, m[wood], sides, n=n)


def stem(m, top, wood="wood", radius=19, foot="iron", grip=(540, 700), wrap_="leather", bend=0, seed=2):
    """A staff's body: straight, or a little crooked."""
    z = np.linspace(20, top, 7)
    rng = np.random.default_rng(seed)
    pts = [(float(rng.uniform(-bend, bend)) if 0 < i < 6 and not (grip and grip[0] - 90 < h < grip[1] + 90) else 0.0, 0, float(h)) for i, h in enumerate(z)]
    tube(pts, [radius * .85, radius, radius * 1.08, radius], m[wood], 14, n=120)
    if foot:
        lathe([(0, radius), (6, radius * 1.3), (70, radius * 1.2), (80, radius * .8)], m[foot])
    if wrap_ and grip:
        wound([(0, 0, grip[0]), (0, 0, grip[1])], radius + 2, m[wrap_], 16, seed, cross=True)


def charm(m, at, kind="bone", length=110):
    x, y, z = at
    tube([(x, y, z), (x * 1.15, y - 4, z - length)], 2.4, m["string"], 6)
    if kind == "bone":
        cone(m["bone"], (x * 1.15, y - 4, z - length), (x * 1.25, y - 4, z - length - 60), 11, 8)
    elif kind == "feather":
        feather(m["grey_wood"], (x * 1.15, z - length), 100, 30, 8 if x > 0 else -8, y - 6)
    else:
        ball(m[kind], (x * 1.15, y - 4, z - length - 14), 16)


@staff_()
def gnarled_staff(m):
    stem(m, 1120, "wood", 22, None, bend=20, seed=5)
    limb(m, [(0, 0, 1100), (-46, 0, 1180), (-40, 0, 1270), (30, 0, 1300), (78, 0, 1250), (62, 0, 1190), (24, 0, 1196)], [25, 34, 30, 24, 18, 12, 6])
    for x, z, r in ((-52, 1200, 30), (10, 900, 25), (-16, 330, 24), (40, 1292, 22)):
        ball(m["wood"], (x, -6, z), r, (1, .8, 1.3))
    limb(m, [(-46, 0, 1250), (-90, 0, 1320), (-84, 0, 1370)], [16, 10, 3])


@staff_()
def walking_staff(m):
    stem(m, 1340, "pale_wood", 18, "iron", grip=(820, 960), wrap_="tan_leather")
    ball(m["pale_wood"], (0, 0, 1350), 30, (1, 1, 1.2), 18)
    band(m["iron"], 1310, 18, 24)


@staff_()
def quarterstaff(m):
    stem(m, 1360, "dark_wood", 23, None, grip=(560, 800), wrap_="leather")
    for low in (0, 1180):
        lathe([(low, 20), (low + 8, 31), (low + 180, 31), (low + 188, 22)], m["iron"])
        for z in (low + 30, low + 94, low + 158):
            band(m["dark_steel"], z, 16, 35)
            studs(m["steel"], [(0, 36, z)], 6)


@staff_()
def hermits_staff(m):
    stem(m, 1280, "grey_wood", 18, None, grip=(560, 720), wrap_="rags", bend=14, seed=8)
    limb(m, [(0, 0, 1260), (10, 0, 1340), (60, 0, 1370), (96, 0, 1330)], [22, 18, 13, 8], "grey_wood")
    block(m["grey_wood"], (0, 0, 1170), (170, 24, 22), 6)
    charm(m, (-70, -16, 1165), "bone", 110)
    charm(m, (64, -18, 1165), "feather", 90)
    charm(m, (80, -10, 1330), "horn", 150)
    skull(m["bone"], (0, -20, 1230), 36)
    strip(m["rags"], [(-12, -22, 1130), (-36, -24, 1030), (-20, -22, 940)], 34, 2)


@staff_()
def forked_staff(m):
    stem(m, 1100, "red_wood", 20, "iron")
    for s in (-1, 1):
        limb(m, [(0, 0, 1080), (s * 62, 0, 1160), (s * 74, 0, 1270), (s * 48, 0, 1380)], [22, 18, 13, 3], "red_wood")
    lathe([(1150, 1), (1215, 36), (1300, 32), (1380, 1)], m["pale_gem"], sides=6)
    wound([(0, 0, 1050), (0, 0, 1110)], 25, m["string"], 9, 4, cross=True)
    for s in (-1, 1):
        tube([(s * 62, -8, 1190), (0, -34, 1250), (-s * 62, -8, 1310)], 2.6, m["string"], 6)


@staff_((2, 7))
def lantern_staff(m):
    stem(m, 1180, "dark_wood", 18, "iron")
    limb(m, [(0, 0, 1170), (0, 0, 1330), (40, 0, 1400), (100, 0, 1390), (108, 0, 1340)], [18, 14, 11, 9, 7], "black_steel", 10)
    chain(m["iron"], [(108, 0, 1340), (108, 0, 1290)], 14, 3)
    cx = 108
    lathe([(1274, 26), (1290, 8), (1296, 2)], m["iron"], at=(cx * K, 0), sides=6)
    lathe([(1262, 56), (1274, 30)], m["iron"], at=(cx * K, 0), sides=6)
    ball(m["ember"], (cx, 0, 1200), 34, (.9, .9, 1.2))
    for k in range(6):
        a = k * math.pi / 3 + .3
        tube([(cx + math.cos(a) * 50, math.sin(a) * 50, 1262), (cx + math.cos(a) * 50, math.sin(a) * 50, 1140)], 5, m["iron"], 6)
    lathe([(1112, 8), (1124, 46), (1142, 56)], m["iron"], at=(cx * K, 0), sides=6)


@staff_()
def bone_staff(m):
    tube([(0, 0, 0), (0, 0, 1240)], [8, 13, 16], m["bone"], 12)
    for i in range(26):
        z = 90 + i * 46
        if 520 < z < 740:
            continue
        lathe([(z - 15, 14), (z - 8, 27), (z + 6, 25), (z + 15, 13)], m["bone"], oval=.8, sides=12)
        cone(m["bone"], (-18, 0, z), (-44, 0, z - 20), 8, 5)
    wound([(0, 0, 540), (0, 0, 720)], 19, m["black_leather"], 15, 3, cross=True)
    ball(m["bone"], (0, 0, 1300), 56, (1, .85, .95), 22)
    cone(m["horn"], (30, -10, 1296), (180, -10, 1206), 30, 10, (20, 0, 28))
    ball(m["black_steel"], (18, -44, 1316), 15)
    ball(m["ember"], (22, -54, 1318), 6)
    for x in (-58, -34):
        charm(m, (x, -14, 1250), "feather", 60)


@staff_()
def rune_staff(m):
    stem(m, 1300, "dark_wood", 26, "bronze", grip=(540, 700), wrap_="black_leather")
    for i in range(9):
        z = 780 + i * 56
        for p in line(RUNES[i % len(RUNES)], 2):
            tube([((x - 2.5) * 4.4, -27.5, z + (10 - y - 5) * 4.4) for x, y in p], 3.6, m["pale_gem"], 6, n=8)
    lathe([(1290, 28), (1300, 44), (1330, 40), (1344, 30)], m["bronze"])
    lathe([(1340, 34), (1372, 42), (1450, .8)], m["dark_wood"], sides=4)
    for z in (750, 1286):
        band(m["bronze"], z, 16, 33)


@staff_((2, 7))
def crescent_staff(m):
    stem(m, 1160, "dark_wood", 18, "iron")
    socket(m, 1200, 120, 24)
    plate(m["iron"], "M 0 -10 Q 116 0 122 130 Q 120 200 74 250 Q 92 160 60 110 Q 40 70 0 66 Z", "M 122 130 Q 120 200 74 250 Q 92 160 60 110", (0, 1195), 16, .7, 260, 22, 4, mirror="x", step=.9)
    ball(m["stone"], (0, 0, 1330), 48, (1, 1, 1), 22)
    ring(m["silver"], (0, -40, 1330), 30, 3.4)


@staff_()
def serpent_staff(m):
    stem(m, 1270, "dark_wood", 19, "bronze", grip=(500, 660), wrap_="black_leather")
    t = np.linspace(0, 1, 110)
    for phase, s in ((0, 1), (math.pi, -1)):
        pts = [(math.cos(k * 17 + phase) * 36, math.sin(k * 17 + phase) * 36, 740 + k * 500) for k in t]
        pts[-1] = (s * 40, -10, 1250)
        tube(pts + [(s * 90, -12, 1300), (s * 84, -20, 1370), (s * 50, -24, 1380)], [2, 12, 15, 14], m["bronze"], 10, n=260)
        ball(m["bronze"], (s * 46, -24, 1380), 24, (1.35, .9, .85))
        ball(m["red_gem"], (s * 36, -44, 1386), 6)
    ball(m["green_gem"], (0, -8, 1330), 40, (1, 1, 1), 20)
    haft(m["bronze"], 1260, 1296, 14)


@staff_((2, 7))
def oracles_staff(m):
    stem(m, 1170, "pale_wood", 18, "bronze", wrap_="blue_rags")
    socket(m, 1200, 100, 24, "bronze")
    ring(m["bronze"], (0, 0, 1310), 104, 15)
    ring(m["bronze"], (0, 0, 1310), 76, 5)
    ball(m["stone"], (0, 0, 1310), 58, (1, .9, 1), 26)
    disc(m["pale_gem"], (0, -54, 1310), 22, 4)
    for x in (-78, 78):
        charm(m, (x * .9, -12, 1250), "bronze", 80)
    spike(m["bronze"], 1420, 60, 15)


@staff_((2, 8))
def abbots_crook(m):
    stem(m, 1200, "dark_wood", 19, "iron", wrap_="black_leather")
    socket(m, 1240, 110, 24, "black_steel")
    tube([(0, 0, 1220), (-14, 0, 1380), (30, 0, 1480), (130, 0, 1500), (196, 0, 1420), (176, 0, 1330), (110, 0, 1320), (96, 0, 1370), (122, 0, 1390)], [24, 23, 22, 21, 19, 16, 13, 10, 8], m["black_steel"], 14, n=140)
    chain(m["iron"], [(150, -6, 1315), (150, -8, 1230)], 14, 3)
    lathe([(1140, 58), (1148, 60), (1162, 46), (1204, 34), (1218, 18), (1228, 6)], m["silver"], at=(150 * K, 0))
    ball(m["iron"], (150, -6, 1132), 13)


@staff_((2, 8))
def plague_staff(m):
    stem(m, 1120, "grey_wood", 21, None, wrap_="rags", bend=22, seed=13)
    for x, z, r in ((14, 260, 24), (-12, 420, 20), (16, 900, 28), (-18, 1040, 24)):
        ball(m["grey_wood"], (x, -8, z), r, (1, .8, 1.4), 9)
    for k, (dx, h) in enumerate(((-96, 1330), (100, 1300), (-30, 1400), (44, 1390))):
        limb(m, [(0, 0, 1100), (dx, 0, 1180), (dx * .9, -10 if k > 1 else 8, 1260), (dx * .2, -20 if k > 1 else 12, h)], [20, 15, 9, 3], "grey_wood", 8)
    ball(m["ember"], (0, 0, 1240), 46, (1, 1, 1.15), 12)
    for z, r in ((1210, 74), (1274, 70)):
        ring(m["rust"], (0, 0, z), r, 7, axis=(0, .2, 1))
    for x, drop in ((-60, 260), (54, 200)):
        strip(m["rags"], [(x, -20, 1190), (x * 1.3, -22, 1190 - drop * .5), (x * 1.1, -20, 1190 - drop)], 30, int(drop))


@staff_((2, 8))
def witch_queens_staff(m):
    stem(m, 1180, "dark_wood", 19, "black_steel", wrap_="red_rags", bend=10, seed=4)
    for s in (-1, 1):
        main = [(s * 10, 0, 1160), (s * 90, 0, 1230), (s * 170, 0, 1330), (s * 160, 0, 1450), (s * 96, 0, 1540)]
        limb(m, main, [24, 20, 16, 11, 2], "bone", 10)
        limb(m, [(s * 130, 0, 1280), (s * 210, 0, 1300), (s * 236, 0, 1390)], [13, 9, 2], "bone", 8)
        limb(m, [(s * 166, 0, 1390), (s * 110, 0, 1420), (s * 90, 0, 1480)], [11, 7, 2], "bone", 8)
    skull(m["bone"], (0, -6, 1186), 46)
    lathe([(1240, 1), (1296, 46), (1352, 34), (1404, 1)], m["red_gem"], sides=8)
    ring(m["black_steel"], (0, 0, 1300), 58, 6, stretch=1.3)


@staff_((2, 8))
def worldroot(m):
    t = np.linspace(0, 1, 90)
    for phase, r0 in ((0, 1.0), (2.1, .8), (4.2, .7)):
        pts = [(math.cos(k * 11 + phase) * (13 + 12 * k), math.sin(k * 11 + phase) * (13 + 12 * k), 20 + k * 1140) for k in t]
        limb(m, pts, [5 * r0, 16 * r0, 20 * r0], "wood", 10, 180)
    wound([(0, 0, 540), (0, 0, 700)], 36, m["tan_leather"], 17, 6, cross=True)
    for dx, z, dy in ((-130, 1420, 0), (140, 1390, -8), (-60, 1500, 20), (70, 1490, -24), (-150, 1270, -14), (160, 1250, 14)):
        limb(m, [(dx * .1, dy * .3, 1140), (dx, dy, 1210 + (z - 1250) * .2), (dx * .95, dy, z - 60), (dx * .45, dy, z)], [24, 17, 10, 2], "wood", 9)
    star = [((100 if i % 2 == 0 else 34) * math.cos(i * math.pi / 8 + math.pi / 2), (100 if i % 2 == 0 else 34) * math.sin(i * math.pi / 8 + math.pi / 2)) for i in range(16)]
    plate(m["ghost"], "M " + " L ".join("%.1f %.1f" % p for p in star) + " Z", None, (0, 1320), 26, .2, 100, 1, 8)
    ball(m["pale_gem"], (0, -14, 1320), 36)
