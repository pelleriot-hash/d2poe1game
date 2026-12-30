"""Armour for the shoulders: mantles, capes, pads and pauldrons."""
import math
import numpy as np
from armour.common import *
from armour.head import shade


def cloak(b, colour, hem_colour, out=(.190, .120), bottom=.860, folds=.008, wide=1.0, thread=None, top=.975, mat="cloth", hem=None, patches=0, lift=0.0):
    """A short cape around the neck and over both shoulders, open at the front."""
    look = stitched_hem(colour, thread or hem_colour, .22, .016, 4, .25, patches)
    collar(b, top, bottom, mat, look, wide=wide, neck=(.068, .066), out=out, folds=folds, waves=9, fine=(460, 130), hem=hem)


def clasp(b, mat, size=.022, z=.935, paint=None, gem=None):
    c = V((0, -.102, z))
    b.disc(c, (0, -1, .35), size, .009, mat, ["chest"], spokes=6, paint=paint)
    if gem:
        b.ball(c + V([0, -.012, .004]), (size * .4, size * .3, size * .45), "gem", ["chest"], paint=gem)


def yoke(b, mat="leather", paint=None, z=.925):
    """A strap that joins two pads across the chest and back, so that they read as one thing."""
    for k in (1, -1):
        b.band([V((.128, -.066 * k, z)), V((0, -.118 * k + (.012 if k < 0 else 0), z - .025 * (k > 0))), V((-.128, -.066 * k, z))], .014, .005, mat, ["chest"], count=60, paint=paint)


def caps(b, mat, size, paint=None, plates=1, reach=.30, rim=.003, **more):
    for s in "LR":
        pauldron(b, s, mat, plates, size, reach, first=-.052, rim=rim, paint=paint, nu=130, nv=44, **more)


def edge_studs(b, s, t, r, mat="iron", size=.0055, n=9, paint=None):
    k = SIDES[s]
    sh = b.j["shoulder" + s]
    way = unit(b.j["elbow" + s] - sh)
    a = np.radians(np.linspace(-90, 90, n))
    q = sh + way * t + np.stack([k * np.cos(a) * r + k * .004, -np.sin(a) * r * 1.04, 0 * a + .006], 1)
    rivets(b, q, q - sh, size, mat, ["uarm" + s, "chest"])


# ================================================================ light

@piece
def leather_mantle(b):
    collar(b, .975, .862, "leather", stitched_hem("#46321f", "#2c2016", .22, .014, 3, .35), wide=1.02, neck=(.068, .066), out=(.200, .126), folds=.005, waves=7, fine=(460, 130), hem=lambda u: 1 - .12 * ripple(u, 5, 6, 5, 17))
    rope(b, [(-.040, -.100, .945), (0, -.118, .915), (.040, -.100, .945)], .004, ["chest"], "#6b5a40")
    tassel(b, (0, -.122, .912), .040, .006, ["chest"], "#5a4a34")


@piece
def hunters_mantle(b):
    for top, bottom, out, paint in ((.962, .830, (.205, .128), "#2f2216"), (.985, .885, (.170, .114), "#4b3724")):
        collar(b, top, bottom, "leather", stitched_hem(paint, "#8a7752", .2, .012, 3, .2), wide=1.0, neck=(.068, .066), out=out, folds=.004, waves=7, fine=(460, 110))
    clasp(b, "iron", .018, .945)
    for k in (1, -1):
        strap(b, [V((k * .020, -.100, .940)), V((k * .070, -.112, .885)), V((k * .100, -.098, .855))], .012, .5, "darkleather", bones=["chest"], size=.009)


@piece
def wolfskin_mantle(b):
    fur_collar(b, ("#55514c", "#97948d"), .990, .845, (.200, .130), 8500, .048)
    for k in (1, -1):
        scatter(b, CLAW, [(k * .040, -.135, .885)], [-k * .9, -.3, .2], [0, 0, 1], (.010, .010, .060), "bone", ["chest"])
    rope(b, [(-.036, -.136, .886), (0, -.142, .878), (.036, -.136, .886)], .0035, ["chest"], "#8a7a5c")
    b.ball((0, -.140, .882), (.014, .010, .012), "bone", ["chest"])


@piece
def raven_mantle(b):
    black, sheen = "#121116", "#20232e"
    collar(b, .975, .850, "leather", lambda u, v: (cover(len(u), black), 1 - .3 * v), neck=(.068, .066), out=(.190, .122), folds=.003, fine=(300, 90))
    mantle_rows(b, FEATHER, 7, 58, (.034, .034, .072), "hair", paint=black, start=.14, end=1.05, stand=.22, gap=20, tone=LEAF_TONE(FEATHER) * 1.4)
    mantle_rows(b, FEATHER, 3, 40, (.024, .024, .054), "hair", paint=sheen, start=.20, end=.62, stand=.45, gap=24, lift=.020, tone=LEAF_TONE(FEATHER) * 1.7)
    skull(b, (0, -.120, .925), .048, ["chest"], "bird", (25, 0, 0), paint="#8a7c60")
    chain(b, [(-.070, -.088, .945), (0, -.128, .905), (.070, -.088, .945)], .005, "iron", ["chest"], 17)


@piece
def nightstalker_mantle(b):
    black = "#141317"
    collar(b, .985, .870, "leather", lambda u, v: (cover(len(u), "#1c1b20"), 1 - .25 * v), neck=(.068, .066), out=(.184, .118), folds=.003, fine=(300, 90))
    form = leaf(1.0, .22, 11, 7, .30)
    mantle_rows(b, form, 4, 26, (.046, .046, .080), "leather", paint=black, start=.22, end=.98, stand=.30, gap=36, tone=LEAF_TONE(form) * 1.3)
    for r in (.99, .72):
        a = np.linspace(32, 328, 22)
        p, n, down = over_shoulders(a, np.full(22, r), .040 if r > .9 else .028)
        rivets(b, p, n, .0050, "steel", ["chest", "uarmL", "uarmR"])
    clasp(b, "steel", .019, .935)


# ================================================================ magical light

@piece
def linen_shawl(b):
    collar(b, .975, .858, "cloth", stitched_hem("#6e654f", "#3b3120", .2, .016, 6, .3, 2), wide=1.0, neck=(.070, .068), out=(.196, .128), folds=.014, waves=8, fine=(460, 140), hem=lambda u: 1 - .22 * np.abs(((u + .25) % 1) - .5) * 2)
    for k in (1, -1):
        line = [(k * .012, -.118, .905), (k * .034, -.140, .840), (k * .030, -.142, .775)]
        b.band(line, .030, .006, "cloth", ["chest"], count=40, paint="#5f5744")
        tassel(b, line[-1], .030, .010, ["chest"], "#8a8068", 70)
    b.ball((0, -.122, .905), (.018, .014, .016), "cloth", ["chest"], paint="#6e654f")


@piece
def acolytes_mantle(b):
    dk, thread = "#1c1819", "#8a7a5c"
    collar(b, .985, .838, "cloth", stitched_hem(dk, thread, .24, .030, 6, .35), wide=1.02, neck=(.070, .068), out=(.204, .134), folds=.009, waves=8, fine=(520, 150))
    collar(b, .995, .925, "cloth", stitched_hem("#3b1115", thread, .13, .012, 8, .2), wide=.82, neck=(.074, .072), out=(.150, .108), folds=.006, waves=9, fine=(400, 80), rise=.02)
    b.disc((0, -.112, .935), (0, -1, .4), .020, .007, "iron", ["chest"], spokes=4)
    cross_ = V((0, -.135, .882))
    b.band_round(V([cross_ + [0, .02, .048], cross_ + [0, 0, .020]]), .0028, "cloth", ["chest"], paint="#8a7a5c")
    from class_models import cross
    cross(b, cross_, .024, .0038, "iron", ["chest"])


@piece
def seers_mantle(b):
    blue = "#39434f"
    collar(b, .985, .838, "cloth", gold_trim(blue, .028, .2, edges=False, dirt=.1, colour_="#8d9196", repeat=44), wide=1.02, neck=(.070, .068), out=(.204, .134), folds=.008, waves=9, fine=(560, 150), hem=lambda u: 1 - .16 * np.abs(((u * 8) % 1) - .5) * 2)
    shell(b, lambda u, v: trunk(b, 30 + 300 * u, 1.040 - .085 * v, .022 - .028 * v), 220, 40, "cloth", ["neck", "chest"], axis, .005, edge="#8d9196", paint="#1d232c", rim=.002)
    chain(b, [(-.075, -.100, .925), (0, -.132, .895), (.075, -.100, .925)], .0056, "silver", ["chest"], 19)
    clasp(b, "silver", .028, .882, gem="#4c6a86")


@piece
def bone_mantle(b):
    black = "#161416"
    collar(b, .980, .845, "cloth", lambda u, v: (cover(len(u), black), 1 - .3 * v + .1 * ripple(u, 3, 6, 5, 20)), wide=1.02, neck=(.070, .068), out=(.200, .130), folds=.009, waves=9, fine=(460, 130), hem=ragged(8, .3, 18))
    for a, size in ((0, .062), (-52, .050), (52, .050), (-104, .046), (104, .046), (180, .05)):
        p, n, down = over_shoulders(np.array([a]), np.array([.66]), .030)
        skull(b, p[0], size, ["chest", "uarmL", "uarmR"], "man", (-18, 0, a), paint="#8d7f62")
    for a in np.arange(-160, 180, 26):
        p, n, down = over_shoulders(np.array([a]), np.array([.95]), .012)
        bone_between(b, p[0], p[0] + V([0, 0, -.038]) + n[0] * .006, .0052, ["chest", "uarmL", "uarmR"], paint="#8a7c60")
    rope(b, [(-.060, -.100, .942), (0, -.126, .920), (.060, -.100, .942)], .003, ["chest"], "#6d6048")


@piece
def archons_mantle(b):
    red = "#3a0e13"
    def wing(u, v, left=None):
        c = (1 - v) / .24 * 2 - 1
        k = np.where(np.abs(c) < 1.05, np.where(np.abs(c) > .78, 1, scroll(u * 34, np.clip(c, -.85, .85)) * .9), 0)
        rays = ((np.abs(((u * 26) % 1) - .5) < .10) & (v > .30) & (v < .70)).astype(float)
        return over(cover(len(u), red), GOLD, np.clip(k + rays, 0, 1)), 1 + .25 * k
    collar(b, .975, .838, "cloth", wing, wide=1.20, neck=(.068, .064), out=(.205, .132), folds=.004, waves=9, fine=(620, 170), hem=lambda u: 1 - .18 * np.abs(((u * 10) % 1) - .5) * 2)
    shell(b, lambda u, v: trunk(b, 34 + 292 * u, 1.085 - .135 * v + .030 * np.cos(np.radians(34 + 292 * u)) * -(1 - v), .046 - .052 * v), 260, 60, "cloth", ["neck", "chest"], axis, .006, edge=GOLD, paint=red,
          relief=lambda u, v: .0022 * scroll(u * 20, np.clip((v - .45) / .35, -1, 1)), rim=.003)
    chain(b, [(.085, -.105, .915), (.042, -.135, .875), (0, -.140, .860), (-.042, -.135, .875), (-.085, -.105, .915)], .0062, "gold", ["chest"], 21)
    b.disc((0, -.146, .848), (0, -1, 0), .026, .008, "gold", ["chest"], spokes=8)
    b.ball((0, -.154, .848), (.010, .006, .010), "gem", ["chest"], paint="#7a0d12")


# ================================================================ medium

@piece
def studded_pads(b):
    hide = "#3b291b"
    caps(b, "leather", .064, hide, 2, .34, thick=.009)
    for s in "LR":
        for t, r in ((-.004, .069), (.026, .072), (.060, .072)):
            edge_studs(b, s, t, r, "iron", .0062)
    yoke(b, "darkleather", "#21170f")
    for x in (-.128, .128):
        b.disc((x * .72, -.104, .915), (0, -1, .2), .015, .006, "iron", ["chest"], spokes=4)


@piece
def chain_mantle(b):
    def fn(u, v):
        a = u * 360 - 180
        w = np.radians(a)
        e = np.sin(np.minimum(v * 1.3, 1) * np.pi / 2)
        return np.sin(w) * (.068 + .136 * e), -np.cos(w) * (.066 + .064 * e) + .008, .980 - .145 * v ** 1.6 - .012 * np.cos(w) ** 2
    mail(b, fn, lambda p: p * [0, 0, 1], .0062, ["neck", "chest", "uarmL", "uarmR"], hem=lambda u: 1 - .10 * np.abs(((u * 14) % 1) - .5) * 2)
    arc(b, "leather", .992, .970, -180, 180, -.012, .004, bones=["neck", "chest"], nu=140, nv=14, rim=.002, thick=.007, paint="#33241a")
    strap(b, [V((-.052, -.078, .965)), V((0, -.092, .955)), V((.052, -.078, .965))], .016, .5, "leather", bones=["chest"], size=.011)


@piece
def raiders_pads(b):
    fur_collar(b, ("#4d4238", "#857663"), .980, .862, (.190, .122), 4800, .034)
    for s in "LR":
        k = SIDES[s]
        c = b.j["shoulder" + s] + V([k * .048, -.012, .020])
        way = V((k * .8, -.55, .45))
        b.disc(c, way, .074, .020, "iron", ["uarm" + s, "chest"], spokes=8)
        b.disc(c + unit(way) * .014, way, .028, .016, "steel", ["uarm" + s, "chest"], spokes=0)
        n = unit(way)
        x = unit(np.cross(n, [0, 0, 1])); y = np.cross(x, n)
        a = np.arange(12) / 12 * 2 * np.pi
        p = c + n * .019 + (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y) * .058
        rivets(b, p, np.tile(n, (12, 1)), .0055, "steel", ["uarm" + s, "chest"])
    yoke(b, "leather", "#33241a", .900)


@piece
def bone_pads(b):
    fur_collar(b, ("#40332a", "#6e5c49"), .975, .880, (.168, .108), 3200, .030)
    caps(b, "leather", .062, "#3a2c20", 1, .30)
    for s in "LR":
        k = SIDES[s]
        sh = b.j["shoulder" + s]
        for i, (y, long) in enumerate(((-.040, .085), (-.004, .110), (.032, .085))):
            scatter(b, CLAW, [sh + V([k * .048, y, .044])], [k * .9, 0, .55], [0, 0, 1], (.014, .014, long), "bone", ["uarm" + s, "chest"], paint="#8a7c60")
            b.ball(sh + V([k * .048, y, .044]), .016, "leather", ["uarm" + s, "chest"], paint="#241b14", n=10)
        for t in (.010, .044):
            ring(b, sh + unit(b.j["elbow" + s] - sh) * t, .068, .070, .010, .005, "darkleather", ["uarm" + s], axis=b.j["elbow" + s] - sh, count=50)
    yoke(b, "darkleather", "#241b14")
    skull(b, (0, -.130, .900), .062, ["chest"], "beast", (60, 0, 0), paint="#8a7c60")


@piece
def wardens_pauldrons(b):
    collar(b, .975, .885, "leather", lambda u, v: (cover(len(u), "#2a1f16"), 1 - .2 * v), neck=(.068, .066), out=(.166, .108), folds=.003, fine=(300, 70))
    form = leaf(.9, .26, 11, 7, .34)
    for s in "LR":
        k = SIDES[s]
        pauldron(b, s, "leather", 1, .056, .26, first=-.050, paint="#2a1f16", nu=100, nv=36)
        sh = b.j["shoulder" + s]
        for i in reversed(range(3)):
            a = np.radians(np.linspace(-95, 95, 7 - (i == 0)))
            p = sh + V([k * .004, 0, .030 - .030 * i]) + np.stack([k * np.cos(a) * (.040 + .014 * i), -np.sin(a) * (.048 + .012 * i), 0 * a], 1)
            out = np.stack([k * np.cos(a), -np.sin(a), 0 * a + .7 - .2 * i], 1)
            way = np.stack([k * np.cos(a) * .7, -np.sin(a) * .7, 0 * a - .75 + .1 * i], 1)
            scatter(b, form, p, way, out, (.040, .040, .072), "steel", ["uarm" + s, "chest"], tone=LEAF_TONE(form))
        b.disc(sh + V([k * .030, -.066, .028]), (k * .4, -1, .4), .022, .009, "gold", ["uarm" + s, "chest"], spokes=6)
    yoke(b, "darkleather", "#21170f")


# ================================================================ heavy

@piece
def iron_pauldrons(b):
    caps(b, "iron", .068, IRON, 1, .32, thick=.010, rim=.005, relief=lambda u, v, i: .004 * near(u, .5, .03))
    for s in "LR":
        edge_studs(b, s, .050, .0725, "steel", .0058, 7)
    yoke(b, "leather", "#33241a")
    for x in (-.09, .09):
        b.disc((x, -.108, .918), (0, -1, .2), .014, .006, "iron", ["chest"], spokes=0)


@piece
def soldiers_pauldrons(b):
    caps(b, "steel", .068, None, 3, .44, rim=.0035, thick=.008, tone=.8, relief=lambda u, v, i: .003 * near(v, .80, .05))
    for s in "LR":
        edge_studs(b, s, .006, .0715, "gold", .0048, 5)
    yoke(b, "leather", "#33241a")
    b.disc((0, -.128, .900), (0, -1, .2), .024, .007, "steel", ["chest"], spokes=6)


@piece
def knights_pauldrons(b):
    def pr(u, v, i):
        e, on = border(u * 224, 1 - v, .97, .42, .10)
        return .0030 * e - .0018 * on + .006 * near(u, .5, .03) * (~on)
    caps(b, "steel", .076, None, 3, .46, rim=.0035, relief=pr)
    for s in "LR":
        k = SIDES[s]
        def guard(u, v, k=k):
            a = np.radians(-70 + 140 * u)
            c = V((k * .108, .005, .930))
            h = (1 - v) * (.085 - .05 * np.abs(u - .5) * 2)
            return c[0] - k * .006 * (1 - v), c[1] - np.sin(a) * .072, c[2] + h
        shell(b, guard, 80, 40, "steel", ["uarm" + s, "chest"], V((k * .2, 0, .93)), .007, rim=.004)
        edge_studs(b, s, .012, .082, "gold", .0048, 5)
    yoke(b, "leather", "#33241a")
    b.disc((0, -.128, .900), (0, -1, .2), .026, .008, "gold", ["chest"], spokes=8)


@piece
def gothic_pauldrons(b):
    caps(b, "steel", .068, None, 4, .46, rim=.0025, point=.040, relief=lambda u, v, i: .0050 * np.abs(np.cos((u - .5) * 34)) ** 5 * ramp(v, .12, .3) * (1 - ramp(v, .85, .95)))
    for s in "LR":
        k = SIDES[s]
        sh = b.j["shoulder" + s]
        for a, long in ((0, .100), (-35, .070), (35, .070)):
            a = math.radians(a)
            q = sh + V([k * math.cos(a) * .050, -math.sin(a) * .050, .040])
            scatter(b, SPIKE, [q], [k * .65, -math.sin(a) * .3, 1], [0, 1, 0], (.011, .004, long), "steel", ["uarm" + s, "chest"])
    yoke(b, "darkleather", "#21170f")
    b.disc((0, -.128, .900), (0, -1, .2), .024, .008, "steel", ["chest"], spokes=12)


@piece
def dreadplate_pauldrons(b):
    caps(b, "iron", .088, BLACK, 4, .52, rim=.0055, point=.016, thick=.012)
    for s in "LR":
        k = SIDES[s]
        sh = b.j["shoulder" + s]
        way = unit(b.j["elbow" + s] - sh)
        for t, r, long in ((-.030, .048, .095), (.006, .084, .075), (.048, .088, .055)):
            for a in np.radians([-48, 0, 48] if t > -.02 else [-34, 34]):
                q = sh + way * t + V([k * math.cos(a) * r, -math.sin(a) * r * 1.04, .014])
                scatter(b, SPIKE, [q], unit(q - sh) + [0, 0, .8], [0, 1, 0], (.012, .012, long), "iron", ["uarm" + s, "chest"])
        skull(b, sh + V([k * .044, -.092, -.004]), .058, ["uarm" + s, "chest"], tone=.9)
    chain(b, [(-.110, -.085, .915), (-.055, -.122, .868), (0, -.130, .858), (.055, -.122, .868), (.110, -.085, .915)], .0090, "iron", ["chest"], 21)
    b.disc((0, -.138, .855), (0, -1, 0), .022, .009, "iron", ["chest"], spokes=6)
