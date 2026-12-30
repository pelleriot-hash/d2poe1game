"""Belts, sashes and girdles."""
import math
import numpy as np
from armour.common import *

Z, RX, RY = .672, .130, .108
ARM = ["pelvis", "spine"]


def around(a, z=Z, grow=.012):
    """A place on the belt and the way out of it, from angles in degrees."""
    a = np.radians(np.asarray(a, float))
    p = np.stack(np.broadcast_arrays(np.sin(a) * (RX + grow), -np.cos(a) * (RY + grow) + .006, z + 0 * a), -1)
    return p, np.stack([np.sin(a), -np.cos(a), 0 * a], -1)


def strip_(b, mat, paint, width=.040, thick=.010, z=Z, grow=0.0, tilt=0.0, **more):
    ring(b, (0, .006, z), RX + grow, RY + grow, width, thick, mat, ARM, (0, tilt), 120, paint=paint, **more)


def hang(b, a, z0, z1, width, mat, paint, sway=.010, grow=.014):
    q = [around(a, z, grow + d)[0] for z, d in ((z0, 0), ((z0 + z1) / 2, sway), (z1, sway * 1.6))]
    b.band(q, width, .006, mat, ARM, count=40, paint=paint)
    return q[-1]


def buckle_frame(b, mat, size, at=(0, -(RY + .016) + .006, Z), paint=None):
    t = np.arange(40) / 40 * 2 * np.pi
    sq = lambda x: np.sign(np.cos(x)) * np.abs(np.cos(x)) ** .4
    c = V(at, float)
    b.band_round(c + np.stack([sq(t) * size, 0 * t, sq(t - np.pi / 2) * size * .85], 1), size * .16, mat, ARM, closed=True, paint=paint)
    b.band_round(V([c + [-size, 0, 0], c + [size * .7, -.006, 0]]), size * .10, mat, ARM, paint=paint)


def plates(b, angles, size_w, size_h, mat, paint=None, z=Z, grow=.020, rivet="gold", boss=True):
    for a in angles:
        def fn(u, v, a=a):
            w = a + (u - .5) * size_w
            p, _ = around(w, z + size_h / 2 - size_h * v, grow)
            return p[..., 0], p[..., 1], p[..., 2]
        shell(b, fn, 30, 30, mat, ARM, V((0, .006, z)), .007, rim=.004, paint=paint)
        p, n = around(a + V([-.32, .32, -.32, .32]) * size_w, z + V([1, 1, -1, -1]) * size_h * .30, grow + .008)
        rivets(b, p, n, .0050, rivet, ARM)
        if boss:
            p, n = around(a, z, grow + .007)
            b.disc(p, n, size_h * .24, .006, mat, ARM, spokes=6, paint=paint)


# ---------------------------------------------------------------- light

@piece
def rope_belt(b):
    for z in (.684, .660):
        rope(b, around(np.linspace(0, 360, 100, endpoint=False), z, .012)[0], .0115, ARM, "#8a7652", closed=True)
    b.ball(around(8, Z, .026)[0], (.030, .022, .030), "cloth", ARM, paint="#7d6a48")
    for a, long in ((2, .14), (16, .11)):
        q = [around(8, .665, .030)[0], around(a, .665 - long * .5, .046)[0], around(a, .665 - long, .056)[0]]
        rope(b, q, .0095, ARM, "#8a7652")
        tassel(b, q[-1], .042, .012, ARM, "#8a7652", 90)


@piece
def hunters_belt(b):
    strip_(b, "leather", "#43321f", .042)
    p, n = around(np.arange(14, 350, 11), Z + .013, .026)
    stitches(b, p, n, .0038, bones=ARM)
    buckle_frame(b, "gold", .026)
    for a, size in ((46, 1.25), (-52, 1.0)):
        pouch(b, a, .642, RX + .006, RY + .006, (.030 * size, .019 * size, .036 * size))


@piece
def wolfskin_belt(b):
    strip_(b, "leather", "#35291d", .040)
    for z in (.700, .642):
        fur_ring(b, (0, .006, z), (0, 0, 1), RX + .006, RY + .006, .008, 1800, .020, ARM, ("#4b4a49", "#918f8a"))
    c = around(0, Z, .028)[0]
    bone_between(b, c + [-.052, .006, 0], c + [.052, .006, 0], .012, ARM, paint="#8a7c60")
    ring(b, c + [0, .004, 0], .022, .022, .010, .006, "bone", ARM, axis=(0, 1, 0), paint="#8a7c60")
    for a in (-34, 38):
        e = hang(b, a, Z, .600, .016, "leather", "#35291d")
        scatter(b, CLAW, [e], [0, -.1, -1], [0, -1, 0], (.009, .009, .045), "bone", ARM, paint="#8a7c60")


@piece
def raven_sash(b):
    black = "#141318"
    b.surface(lambda u, v: (np.cos(u * 2 * np.pi) * (RX + .010 + .004 * np.sin(v * 9)), np.sin(u * 2 * np.pi) * (RY + .010) + .006, .708 - .072 * v + .007 * np.sin(v * 14 + 2 * np.sin(u * 17)) + .008 * np.sin(u * 2 * np.pi)), 220, 60, "cloth", ARM, wrap=True, paint=black, soft=.03)
    for a, long in ((-18, .14), (-4, .11)):
        e = hang(b, a, .665, .665 - long, .034, "cloth", black, .016)
        scatter(b, FEATHER, [e, e + [.012, 0, .004], e + [-.012, 0, .004]], [0, -.2, -1], [0, -1, 0], (.018, .018, .060), "hair", ARM, paint="#1d2030", tone=LEAF_TONE(FEATHER) * 1.5)
    c = around(14, Z, .028)[0]
    b.disc(c, (.15, -1, 0), .026, .007, "iron", ARM, spokes=8)
    skull(b, c + V([0, -.014, 0]), .056, ARM, "bird", (20, 0, 20), paint="#8a7c60")
    p = np.stack([c + [d, 0, -.02] for d in (-.02, .02)])
    scatter(b, FEATHER, p, [[-.4, -.2, -1], [.4, -.2, -1]], [0, -1, 0], (.020, .020, .068), "hair", ARM, paint="#14141a", tone=LEAF_TONE(FEATHER) * 1.3)


@piece
def nightstalker_belt(b):
    for tilt, g in ((.022, 0), (-.022, .004)):
        strip_(b, "darkleather", "#1d1c21", .030, .009, grow=g, tilt=tilt)
    for a in np.r_[-78, -60, -42, -24, 24, 42, 60, 78]:
        p = around(a, .665, .022)[0]
        n = unit(p * [1, 1, 0])
        b.ball(p + [0, 0, -.022], (.008, .006, .032), "darkleather", ARM, (0, 0, a), paint="#141317")
        b.band_round(np.stack([p + [0, 0, .006 + .010 * i] for i in range(4)]) + n * .004, .0046, "iron", ARM)
        b.ball(p + [0, 0, .040] + n * .004, .0065, "steel", ARM, n=8)
    buckle_frame(b, "steel", .024, around(0, Z, .026)[0])


# ---------------------------------------------------------------- magical light

@piece
def cord_belt(b):
    for i, z in enumerate((.688, .672, .656)):
        a = np.linspace(0, 360, 100, endpoint=False)
        rope(b, around(a, z + .005 * np.sin(np.radians(a) * 3 + i * 2), .012)[0], .0065, ARM, "#a39774", closed=True)
    b.ball(around(-6, Z, .024)[0], (.022, .016, .026), "cloth", ARM, paint="#9a8e6c")
    for a, long in ((-12, .15), (2, .12)):
        q = [around(-6, .66, .030)[0], around(a, .66 - long * .5, .046)[0], around(a, .66 - long, .056)[0]]
        rope(b, q, .0062, ARM, "#a39774")
        b.ball(q[-1], .012, "cloth", ARM, paint="#7a6f52")
        tassel(b, q[-1], .052, .012, ARM, "#a39774", 110)


def sash(b, colour, hem, wide=.070, ends=((24, .16),), thread=None):
    b.surface(lambda u, v: (np.cos(u * 2 * np.pi) * (RX + .010), np.sin(u * 2 * np.pi) * (RY + .010) + .006, Z + wide / 2 - wide * v + .004 * np.sin(v * 18 + 2 * np.sin(u * 13))), 240, 60, "cloth", ARM, wrap=True, paint=colour, soft=.03)
    for z in (Z + wide / 2 - .004, Z - wide / 2 + .004):
        ring(b, (0, .006, z), RX + .012, RY + .012, .006, .003, "cloth", ARM, count=130, paint=hem)
    out = []
    for a, long in ends:
        e = hang(b, a, Z, Z - long, .040, "cloth", colour, .016)
        for d in (-.018, .018):
            b.band([around(a, Z, .018)[0] + [d, 0, 0], around(a, Z - long / 2, .034)[0] + [d, -.004, 0], e + [d, -.006, 0]], .004, .003, "cloth", ARM, count=30, paint=hem)
        tassel(b, e, .034, .020, ARM, hem, 110)
        out.append(e)
    return out


@piece
def acolytes_sash(b):
    sash(b, "#1c1819", "#8a7a5c", ends=((22, .17),))
    b.ball(around(22, Z, .024)[0], (.024, .018, .028), "cloth", ARM, paint="#221d1f")
    b.disc(around(-14, Z, .026)[0], around(-14)[1], .018, .006, "iron", ARM, spokes=4)


@piece
def seers_sash(b):
    sash(b, "#39434f", "#8d9196", ends=((-30, .14), (-12, .17)))
    p, n = around(0, Z, .028)
    b.disc(p, n, .040, .010, "silver", ARM, spokes=10)
    b.ball(p + n * .014, (.018, .010, .022), "gem", ARM, paint="#4c6a86")
    p, n = around([-46, 46], Z, .020)
    for q, m in zip(p, n):
        b.disc(q, m, .015, .005, "silver", ARM, spokes=4)


@piece
def bone_girdle(b):
    strip_(b, "darkleather", "#1a1719", .056, .010)
    a = np.r_[np.arange(22, 340, 11)]
    p, n = around(a, .652, .028)
    scatter(b, BONE, p, [0, 0, 1], n, (.0060, .0060, .042), "bone", ARM, paint="#8a7c60")
    for z in (.697, .647):
        strip_(b, "bone", "#6d6048", .008, .004, z=z, grow=.012)
    skull(b, around(0, .672, .032)[0], .086, ARM, paint="#8d7f62")
    for a, long in ((-30, .07), (30, .08), (-44, .05), (44, .055)):
        c, d = around(a, .645, .028)[0], around(a, .645 - long, .044)[0]
        b.band_round(V([c, (c + d) / 2, d]), .0018, "cloth", ARM, paint="#6d6048")
        bone_between(b, d, d + V([0, -.004, -.040]), .0048, ARM, paint="#8a7c60")


@piece
def archons_girdle(b):
    red = "#3a0e13"
    b.surface(lambda u, v: (np.cos(u * 2 * np.pi) * (RX + .010), np.sin(u * 2 * np.pi) * (RY + .010) + .006, .716 - .086 * v + .002 * np.sin(v * 22)), 240, 40, "cloth", ARM, wrap=True, paint=red)
    for z in (.718, .628):
        ring(b, (0, .006, z), RX + .013, RY + .013, .010, .006, "gold", ARM, count=140)
    plates(b, (-76, -40, 40, 76), 26, .062, "gold", grow=.016, rivet="gold")
    p, n = around(0, Z, .026)
    b.disc(p, n, .048, .012, "gold", ARM, spokes=12)
    b.ball(p + n * .018, (.017, .009, .020), "gem", ARM, paint="#7a0d12")
    e = hang(b, 0, .628, .520, .056, "cloth", red, .020)
    for d in (-.024, .024):
        b.band([around(0, .628, .020)[0] + [d, 0, 0], around(0, .574, .040)[0] + [d, -.004, 0], e + [d, -.005, 0]], .006, .003, "gold", ARM, count=30)
    b.disc(e + [0, -.006, .022], (0, -1, 0), .015, .005, "gold", ARM, spokes=8)


# ---------------------------------------------------------------- medium

@piece
def studded_belt(b):
    strip_(b, "leather", "#3b291b", .052, .011)
    for z in (.688, .656):
        p, n = around(np.arange(20, 341, 10), z, .024)
        rivets(b, p, n, .0062, "iron", ARM)
    buckle_frame(b, "iron", .032)
    e = hang(b, 18, Z, .590, .030, "leather", "#3b291b")
    rivets(b, [e + [0, -.008, d] for d in (.01, .035)], np.tile([0, -1, 0], (2, 1)), .0055, "iron", ARM)


@piece
def chain_belt(b):
    n = 34
    for i in range(n):
        a = i / n * 360
        p, m = around(a, Z, .014)
        t = V([math.cos(math.radians(a)) * RX, math.sin(math.radians(a)) * RY, 0])
        way = unit(t)
        ax = m if i % 2 == 0 else V([0, 0, 1.0]) + m * .25
        ring(b, p, .022 if i % 2 == 0 else .024, .019, .009, .006, "iron", ARM, axis=ax, count=24)
    p, m = around(0, Z, .024)
    ring(b, p, .030, .030, .012, .008, "steel", ARM, axis=m, count=40)
    q = [around(0, z, g)[0] for z, g in ((.645, .030), (.600, .048), (.555, .056))]
    chain(b, q, .013, "iron", ARM, 8)
    b.ball(q[-1] + [0, 0, -.014], (.014, .012, .018), "iron", ARM)


@piece
def raiders_belt(b):
    strip_(b, "leather", "#33241a", .066, .012)
    p, n = around(np.arange(30, 331, 16), Z + .022, .028)
    rivets(b, p, n, .0055, "steel", ARM)
    p, n = around(np.arange(38, 323, 16), Z - .022, .028)
    rivets(b, p, n, .0055, "steel", ARM)
    p, n = around(0, Z, .030)
    b.disc(p, n, .062, .016, "iron", ARM, spokes=8)
    b.disc(p + n * .012, n, .030, .012, "steel", ARM, spokes=0)
    a = np.arange(12) / 12 * 2 * np.pi
    rivets(b, p + np.stack([np.cos(a) * .049, 0 * a - .014, np.sin(a) * .049], 1), np.tile(n, (12, 1)), .0050, "steel", ARM)
    for a in (-40, 42):
        hang(b, a, Z, .575, .026, "leather", "#2e2015")


@piece
def bone_belt(b):
    strip_(b, "leather", "#3a2c20", .048, .012)
    for z in (.694, .650):
        rope(b, around(np.linspace(0, 360, 90, endpoint=False), z, .022)[0], .0055, ARM, "#6b5a40", closed=True)
    a = np.r_[np.arange(10, 351, 11)]
    p, n = around(a, .648, .026)
    scatter(b, CLAW, p, n * .16 + [0, 0, -1], n, np.stack([np.full(len(a), .0085), np.full(len(a), .0085), b.r.uniform(.038, .062, len(a))], 1), "bone", ARM, paint="#8a7c60")
    skull(b, around(0, .676, .030)[0], .068, ARM, "beast", (48, 0, 0), paint="#8a7c60")


@piece
def wardens_belt(b):
    strip_(b, "darkleather", "#21170f", .044, .010)
    plates(b, (0, -34, 34, -68, 68, -102, 102), 27, .060, "steel", grow=.018, rivet="gold", boss=False)
    for a in (-34, 34, -68, 68):
        p, n = around(a, Z, .028)
        scatter(b, leaf(.9, .1, 9, 7, .3), [p - [0, 0, .022]], [0, 0, 1], n, (.022, .022, .044), "steel", ARM)
    p, n = around(0, Z, .030)
    b.disc(p, n, .030, .010, "gold", ARM, spokes=8)


# ---------------------------------------------------------------- heavy

@piece
def iron_girdle(b):
    strip_(b, "leather", "#2e2015", .062, .014)
    plates(b, (0,), 40, .076, "iron", IRON, grow=.022, rivet="steel")
    p, n = around(np.arange(34, 331, 17), Z, .030)
    rivets(b, p, n, .0058, "iron", ARM)


@piece
def soldiers_girdle(b):
    strip_(b, "darkleather", "#1d1712", .040, .010)
    plates(b, np.arange(0, 360, 26)[[i for i in range(14)]] - 0, 22, .058, "steel", grow=.016, rivet="gold", boss=False)


@piece
def knights_girdle(b):
    n = 22
    for i in range(n):
        a = i / n * 360 + 360 / n / 2
        p, m = around(a, Z, .016)
        ring(b, p, .027, .027, .013, .009, "steel", ARM, axis=m + [0, 0, .5 * (i % 2)], count=30)
    p, n_ = around(0, Z, .032)
    b.disc(p, n_, .052, .012, "steel", ARM, spokes=0)
    for w, h in ((.011, .040), (.040, .011)):
        t = np.arange(40) / 40 * 2 * np.pi
        sq = lambda x: np.sign(np.cos(x)) * np.abs(np.cos(x)) ** .3
        b.band_round(p + n_ * .014 + np.stack([sq(t) * w, 0 * t, sq(t - np.pi / 2) * h], 1), .0062, "gold", ARM, closed=True)
    for a in (-30, 30):
        chain(b, [around(a, .660, .024)[0], around(a * .6, .590, .050)[0], around(a * .2, .625, .044)[0]], .010, "iron", ARM, 12)


@piece
def gothic_girdle(b):
    def fn(u, v):
        a = u * 360 - 180
        d = near((a + 180) % 360 - 180, 0, 24)
        top = .702 + .022 * d
        bottom = .642 - .085 * near(a, 0, 17)
        p, _ = around(a, top + (bottom - top) * v, .014)
        return p[..., 0], p[..., 1], p[..., 2]
    shell(b, fn, 480, 70, "steel", ARM, V((0, .006, Z)), .007, wrap=True, rim=.004, relief=lambda u, v: .0045 * np.abs(np.cos(u * 100)) ** 5 * ramp(v, .14, .3) * (1 - ramp(v, .78, .9)))
    p, n = around(0, .690, .028)
    b.disc(p, n, .020, .008, "gold", ARM, spokes=8)
    for a in (-52, 52):
        hang(b, a, .645, .575, .022, "darkleather", "#1d1712")


@piece
def dreadplate_girdle(b):
    strip_(b, "darkleather", "#121011", .072, .012)
    plates(b, np.r_[-108, -76, -44, 44, 76, 108], 28, .082, "iron", BLACK, grow=.022, rivet="iron", boss=False)
    for a in (-108, -76, -44, 44, 76, 108):
        p, n = around(a, Z, .032)
        scatter(b, SPIKE, [p], n, [0, 0, 1], (.012, .012, .042), "iron", ARM)
    p, n = around(0, Z, .032)
    b.disc(p, n, .056, .012, "iron", ARM, spokes=8, paint=BLACK)
    skull(b, p + n * .012, .092, ARM, tone=.9)
    for k in (1, -1):
        scatter(b, CLAW, [around(k * 17, .700, .038)[0]], [k * .7, -.3, .7], [0, 0, 1], (.010, .010, .060), "iron", ARM, paint="#2b292b")
    chain(b, [around(a, z, .040)[0] for a, z in ((-55, .650), (-25, .590), (0, .600), (25, .590), (55, .650))], .0095, "iron", ARM, 25)
