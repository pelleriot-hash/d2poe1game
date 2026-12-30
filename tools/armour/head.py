"""Helmets, hoods and crowns."""
import math
import numpy as np
from armour.common import *


# ---------------------------------------------------------------- helmets

def slit(a, z, z0=.02, wide=40, thin=.035):
    return ((np.abs(a) < wide) & (np.abs(z - z0) < thin)).astype(float)


def dark(mask, paint=None, tone=None):
    """A hole in a helmet: deep shadow."""
    n = len(mask)
    base = np.zeros((n, 4)) if paint is None else cover(n, paint)
    return over(base, "#050505", mask), (1 if tone is None else tone) * (1 - .9 * mask)


@piece
def iron_helm(b):
    bowl(b, "iron", opening(48, .20, -.34, -.12), relief=lambda a, z: .035 * near(z, .20, .035) + .03 * (near(a, 0, 5) + near(np.abs(a), 180, 5) + near(np.abs(a), 90, 5)) * (z > .22), paint=IRON, rim=.002)
    a = np.radians(np.arange(0, 360, 30) + 15)
    rivets(b, np.stack([np.sin(a) * .485, -np.cos(a) * .575 + .04, 0 * a + .20], 1) * HEAD + FACE, np.stack([np.sin(a), -np.cos(a), 0 * a], 1), .0040, bones=["head"])
    band(b, .21, "iron", .026, .008, .50, .60)
    p, n = round_head(np.arange(0, 360, 18) + 9, .21, 1.10)
    rivets(b, p, n, .0052, "steel", ["head"])
    for k in (1, -1):                                     # hinged cheek plates
        def cheek(u, v, k=k):
            a = np.radians(k * (44 + 56 * u))
            return np.sin(a) * .52 * HEAD, (-np.cos(a) * .60 + .04) * HEAD + FACE[1], (.10 - .66 * v * (1 - .5 * u ** 2)) * HEAD + FACE[2]
        shell(b, cheek, 34, 40, "iron", ["head"], head_at(0, .04, 0), .008, rim=.005, paint=IRON)
        rivets(b, [head_at(k * .50, -.30, z) for z in (-.05, -.30)], [[k, -.5, 0]] * 2, .0050, "steel", ["head"])


@piece
def soldiers_bascinet(b):
    holes = lambda a, z: np.clip(slit(a, z, .03, 44, .030) * (np.abs(a) > 5) + (np.hypot((a - 18 * np.sign(a)) / 90, z + .32) % .075 < .034) * (np.abs(np.abs(a) - 18) < 11) * (np.abs(z + .32) < .11), 0, 1)
    bowl(b, "steel", lambda a: -.56 - .10 * near(np.abs(a), 180, 60), (.45, .56, .47), tall=.30, sharp=1.6, relief=lambda a, z: .02 * near(np.abs(a), 0, 3) * (z > .2), tone=.8, back=.15)
    def visor(u, v):                                      # a pointed face over it
        a = np.radians(-72 + 144 * u)
        z = .22 - .74 * v
        out = 1 + .42 * near(u, .5, .20) * near(v, .55, .42)
        return np.sin(a) * .475 * HEAD, (-np.cos(a) * .575 * out + .04) * HEAD + FACE[1], z * HEAD + FACE[2]
    shell(b, visor, 110, 60, "steel", ["head"], head_at(0, .05, 0), look=lambda u, v: dark(holes(-72 + 144 * u, .22 - .74 * v)), rim=.002)
    rivets(b, [head_at(k * .47, -.10, .12) for k in (1, -1)], [[1, 0, 0], [-1, 0, 0]], .0085, bones=["head"])
    band(b, .28, "steel", .020, .006, .47, .58)
    p, n = round_head(np.arange(0, 360, 24) + 12, .28, 1.04)
    rivets(b, p, n, .0045, "gold", ["head"])
    def aventail(u, v):
        a = np.radians(60 + 240 * u)
        r = 1 + .30 * v
        return np.sin(a) * .47 * r * HEAD, (-np.cos(a) * .57 * r + .08) * HEAD + FACE[1], (-.46 - .52 * v) * HEAD + FACE[2]
    mail(b, aventail, head_at(0, .06, -.6), .0054, ["head", "neck"], wrap=False, hem=lambda u: 1 - .14 * np.abs(((u * 9) % 1) - .5) * 2)


@piece
def knights_great_helm(b):
    def look(a, z):
        m = slit(a, z, .06, 46, .032) * (np.abs(a) > 3)
        breath = (np.abs((a - 24) % 9 - 4.5) < 2.0) * (np.abs((z + .30) % .10 - .05) < .022) * (np.abs(a - 24) < 16) * (np.abs(z + .30) < .15)
        return dark(np.clip(m + breath, 0, 1))
    bowl(b, "steel", lambda a: -.60 - .14 * near(a, 0, 40), (.47, .57, .50), .42, flare=.10, relief=lambda a, z: .035 * (near(a, 0, 3.5) * (z > -.5) * (z < .46) + near(z, .06, .10) * near(np.abs(a), 0, 54) * (1 - slit(a, z, .06, 46, .045))) + .02 * near(z, .47, .03), look=look, rim=.002)
    for z, w in ((.47, .022), (-.52, .020)):
        band(b, z, "gold", w, .006, .50, .60)
    cross_ = [head_at(0, -.66, z) for z in (.44, .20, -.20, -.50)]
    b.band(cross_, .014, .006, "gold", ["head"], count=40)
    p, n = round_head(np.linspace(-42, 42, 14), .06, 1.11)
    b.band(p, .014, .005, "gold", ["head"], count=40)
    a = np.radians(np.arange(0, 360, 24))
    rivets(b, np.stack([np.sin(a) * .505, -np.cos(a) * .61 + .04, 0 * a + .50], 1) * HEAD + FACE, np.stack([np.sin(a), -np.cos(a), 0 * a], 1), .0038, bones=["head"])


@piece
def gothic_sallet(b):
    ridges = lambda a, z: .10 * near(a, 0, 3.5) * (z > .1) + .10 * near(np.abs(a), 180, 4) * (z > -.1) + .025 * np.abs(np.cos(np.radians(a) * 7)) ** 3 * (z > .24) * (np.abs(a) > 24)
    bowl(b, "steel", lambda a: -.12 - .16 * ramp(np.abs(a), 60, 180), (.47, .58, .48), relief=ridges, look=lambda a, z: dark(slit(a, z, .03, 50, .032)), flare=.55, back=1.9, tall=.05, rim=.002)
    def chin(u, v):
        a = np.radians(-80 + 160 * u)
        flare = 1 + .10 * near(u, .5, .12) * (1 - v) + .28 * v
        return np.sin(a) * .42 * flare * HEAD, (-np.cos(a) * .55 * flare + .05) * HEAD + FACE[1], (-.13 - .10 * near(u, .5, .18) * 0 - (.56 + .16 * near(u, .5, .25)) * v) * HEAD + FACE[2]
    shell(b, chin, 80, 30, "steel", ["head", "neck"], head_at(0, .05, -.4), relief=lambda u, v: .006 * near(u, .5, .03) + .0016 * scroll(u * 8, np.clip((v - .82) / .14, -1, 1)) * (v > .66), rim=.003)
    for k in (1, -1):
        p = np.array([head_at(k * .50 * math.sin(t), -.62 * math.cos(t) + .06, .24) for t in np.linspace(.15, 1.4, 14)])
        b.band(p, .015, .005, "gold", ["head"], count=40)
        b.disc(head_at(k * .50, -.14, .02), (k, -.3, 0), .022, .008, "gold", ["head"], spokes=8)


@piece
def dreadplate_helm(b):
    """A face like a skull, with two horns."""
    def look(a, z):
        x = np.abs(a)
        eyes = ((x - 20) / 13) ** 2 + ((z - .02 - .004 * (x - 20)) / .085) ** 2 < 1
        nose = (x < 5 - 30 * np.maximum(z + .16, 0)) & (z > -.26) & (z < -.05)
        teeth = (np.abs(z + .42) < .10) & (x < 25) & (np.abs((a + 2.5) % 5 - 2.5) < .9)
        return dark((eyes | nose | teeth).astype(float), BLACK)
    bones = lambda a, z: .06 * near(np.abs(a), 20, 16) * near(z, .15, .05) + .05 * near(np.abs(a), 34, 10) * near(z, -.14, .06) + .05 * near(a, 0, 5) * (z > .16) - .04 * near(np.abs(a), 40, 12) * near(z, -.34, .10)
    bowl(b, "iron", lambda a: -.60 + .10 * ramp(np.abs(a), 40, 80) - .06 * ramp(np.abs(a), 120, 180), (.46, .57, .49), relief=bones, look=look, flare=.10, thick=.008, rim=.003)
    for k in (1, -1):
        t = np.linspace(0, 1, 26)
        line = np.stack([k * (.43 + .42 * np.sin(t * 1.9)), .02 + .10 * t, .34 + .95 * t ** 1.7 - .10 * np.sin(t * 3.1)], 1) * HEAD + FACE
        b.band_round(line, .098 * HEAD * (1 - t ** 1.5) * (1 + .09 * np.sin(t * 60)) + .001, "bone", ["head"], paint="#2b2622", tone=np.repeat(.7 + .9 * t, 8), sides=8)
        ring(b, line[1], .020, .020, .012, .005, "iron", ["head"], axis=line[2] - line[0])


# ---------------------------------------------------------------- shared

def shade(colour, seed=3, dirt=.3, rim=None, rimwide=.04):
    """Cloth or leather for a hood, darker towards the back and dirty; rim colours the edge of the opening."""
    def look(u, v):
        paint = cover(len(u), colour)
        if rim:
            paint = over(paint, rim, (v < rimwide).astype(float))
        return paint, (1 - dirt * ramp(v, .5, 1.05) + .14 * ripple(u + v, seed, 6, 4, 25)) * (1 - .5 * near(v, rimwide * 1.6, .006))
    return look


def mouth(b, mat, colour, size=1.0, peak=.10, seed=9, opening_=(.300, .50), deep=0.0, rim=None, lip=None):
    """A drawn-up hood with a short collar."""
    hood(b, mat, shade(colour, seed, .35, rim), size=size, peak=peak, seed=seed, opening=opening_, deep=deep)
    collar(b, .985, .915, mat, lambda u, v: (cover(len(u), colour), 1 - .3 * v), wide=.82, neck=(.070, .068), out=(.150, .108), folds=.008, waves=8, fine=(220, 70))


def inner_dark(b, size=1.0, z=-.05):
    """The shadow inside a hood."""
    b.ball(head_at(0, .06, z), (.27 * HEAD * size, .26 * HEAD * size, .42 * HEAD * size), "darkleather", ["head"], paint="#040404", tone=.2, n=20)


def horns_of_hair(b, mat, roots, ways, long, paint, count=60, bones=("head",), comb=(0, 0, -1)):
    b.strands(b.grow(roots, ways, long, comb, .3, 4), .0022, mat, list(bones), paint=paint)


def band(b, z, mat, width, thick, wide=.49, deep=.58, y=.04, **more):
    """A strap or band around the head at a height in head units."""
    a = np.linspace(0, 2 * np.pi, 90, endpoint=False)
    p = np.stack([np.sin(a) * wide, -np.cos(a) * deep + y, 0 * a + z], 1) * HEAD + FACE
    b.band(p, width, thick, mat, ["head"], closed=True, out=head_at(0, y, z), count=120, **more)


def round_head(a, z, r=1.0):
    a = np.radians(a)
    return np.stack([np.sin(a) * .49 * r, -np.cos(a) * .58 * r + .04, z + 0 * a], -1) * HEAD + FACE, np.stack([np.sin(a), -np.cos(a), 0 * a], -1)


# ================================================================ light

@piece
def leather_cap(b):
    hide, dk = "#46321f", "#2c2016"
    bowl(b, "leather", opening(56, .22, -.06, -.14), (.47, .56, .46), paint=hide, rim=.0035, thick=.008,
         relief=lambda a, z: .016 * (near(a, 0, 3) + near(np.abs(a), 90, 3) + near(np.abs(a), 180, 3)) * (z > .2) + .02 * near(z, .24, .02))
    band(b, .24, "darkleather", .013, .006, paint=dk)
    for k in (1, -1):                                     # ear flaps and chin strap
        def flap(u, v, k=k):
            a = np.radians(k * (66 + 48 * u))
            z = -.02 - .55 * v * (1 - .75 * (u - .5) ** 2 * 4 * .45)
            return np.sin(a) * (.49 + .02 * v) * HEAD, (-np.cos(a) * .57 + .04) * HEAD + FACE[1], z * HEAD + FACE[2]
        shell(b, flap, 40, 40, "leather", ["head"], head_at(0, .04, -.3), .006, rim=.003, paint=hide)
        t = np.linspace(0, 1, 16)
        line = [head_at(k * (.49 - .40 * s), -.30 - .10 * np.sin(s * 3), -.45 - .38 * np.sin(s * 1.5)) for s in t]
        b.band(line, .015, .004, "darkleather", ["head"], count=40, paint=dk)
    b.ball(head_at(0, .04, .66), (.014, .014, .012), "leather", ["head"], paint=dk)


@piece
def hunters_hood(b):
    mouth(b, "leather", "#4b3724", peak=.34, seed=5, rim="#33241a")
    inner_dark(b)
    lace = [V([x, -.103, .925 - .002 * i]) for i, x in enumerate((-.012, .012, -.012, .012))]
    b.band_round(V(lace), .0024, "cloth", ["chest"], paint="#8a7449")


@piece
def wolfskin_hood(b):
    grey = "#5a574f"
    mouth(b, "leather", "#4d4438", size=1.08, peak=.06, seed=11)
    inner_dark(b, 1.08)
    for r, z in ((1.12, .48), (1.12, .26), (1.10, .0)):
        p, n = round_head(np.linspace(30, 330, 36), z, r)
        horns_of_hair(b, "fur", np.repeat(p, 3, 0), np.repeat(n + [0, 0, .2], 3, 0), .030, "#8d8a84", comb=(0, .2, -1))
    fur_ring(b, (0, .002, .940), (0, 0, 1), .125, .100, .012, 3200, .030, ["neck", "chest"], ("#4b4a49", "#918f8a"))
    for k in (1, -1):                                     # ears and a snout
        def ear(u, v, k=k):
            base = head_at(k * (.26 + .10 * (u - .5)), -.02 + .1 * np.abs(u - .5), .56)
            tip = head_at(k * .42, -.06, .98)
            w = np.stack([k * .5 * (u - .5) * .09, 0 * u + 0.0, 0 * u], -1)
            p = base + (tip - base) * v[..., None] + w * (1 - v[..., None]) * .7 + np.stack([0 * u, -.012 * np.sin(np.pi * u) * (1 - v), 0 * u], -1)
            return p[..., 0], p[..., 1], p[..., 2]
        shell(b, ear, 20, 24, "leather", ["head"], head_at(0, .3, .6), .006, rim=.002, paint=grey)
        horns_of_hair(b, "fur", [head_at(k * (.34 + .01 * i), -.04, .72 + .028 * i) for i in range(9)], [[k * .5, -.2, 1]] * 9, .022, "#a5a19a", comb=(k * .2, 0, 1))
    skull(b, head_at(0, -.60, .50), .060, ["head"], "beast", (28, 0, 0), paint="#8d7f62")


@piece
def raven_mask(b):
    black = "#17161b"
    mouth(b, "leather", black, size=1.04, peak=.12, seed=13)
    inner_dark(b, 1.04)
    def beak(u, v):
        a = np.radians(-95 + 190 * u)
        r = .34 * (1 - v ** 1.5) + .012
        z = -.04 - .62 * v ** 2.2 - .03 * v
        return np.sin(a) * r * HEAD, (-.44 - np.cos(a) * r * .55 - .75 * np.sin(v * 1.45) * .9) * HEAD + FACE[1], (z + np.cos(a) * .16 * (1 - v)) * HEAD + FACE[2]
    shell(b, beak, 90, 60, "leather", ["head"], head_at(0, -.3, -.3), .006, rim=.002, paint="#201e1c", relief=lambda u, v: .004 * near(u, .5, .03))
    for k in (1, -1):
        c = head_at(k * .20, -.50, .12)
        ring(b, c, .020, .020, .007, .005, "iron", ["head"], axis=V([k * .25, -1, .1]))
        b.ball(c + V([0, .003, 0]), (.017, .006, .017), "gem", ["head"], paint="#1a2a20")
        p, n = round_head(np.linspace(k * 36, k * 130, 14), .34, 1.08)
        scatter(b, FEATHER, p, n * .4 + [0, .7, -.6], n, (.020, .020, .048), "hair", ["head"], paint="#14141a", tone=LEAF_TONE(FEATHER) * 1.3)
    p = np.array([head_at(0, -.47, z) for z in np.linspace(.42, .10, 8)])
    rivets(b, p, np.tile([0, -1, .2], (8, 1)), .0045, "iron", ["head"])


@piece
def nightstalker_hood(b):
    mouth(b, "cloth", "#141317", size=1.10, peak=.18, seed=7, opening_=(.29, .50), deep=.10, rim="#2b2830")
    inner_dark(b, 1.1)
    def mask(u, v):
        a = np.radians(-76 + 152 * u)
        z = -.06 - .50 * v
        r = 1.0 - .18 * v ** 2
        return np.sin(a) * .41 * r * HEAD, (-np.cos(a) * .53 * r - .08) * HEAD + FACE[1], z * HEAD + FACE[2]
    shell(b, mask, 80, 40, "leather", ["head"], head_at(0, .1, -.3), .006, rim=.0025, paint="#1c1b1f", relief=lambda u, v: .005 * near(u, .5, .02) + .003 * near(v, .1, .03))
    for z in (-.14, -.30, -.46):
        a = np.radians(np.linspace(-62, 62, 9))
        p = np.stack([np.sin(a) * .415, -np.cos(a) * .54 - .08, 0 * a + z], 1) * HEAD + FACE
        rivets(b, p, np.stack([np.sin(a), -np.cos(a), 0 * a], 1), .0040, "steel", ["head"])


# ================================================================ magical light

@piece
def linen_cowl(b):
    linen = "#6e654f"
    hood(b, "cloth", shade(linen, 4, .3), size=1.12, peak=-.06, seed=21, opening=(.33, .46), deep=-.05)
    collar(b, .990, .880, "cloth", stitched_hem(linen, "#3b3120", .2, .016, 3, .25), wide=1.0, neck=(.075, .072), out=(.176, .120), folds=.012, waves=7, fine=(420, 110), rise=.016)
    inner_dark(b)


@piece
def acolytes_hood(b):
    dk, thread = "#1c1819", "#8a7a5c"
    mouth(b, "cloth", dk, size=1.06, peak=.16, seed=19, rim="#3b1115")
    inner_dark(b, 1.06)
    p, n = round_head(np.linspace(-128, 128, 40), 0, 1.0)
    collar(b, .978, .908, "cloth", stitched_hem("#3b1115", thread, .2, .016, 8, .2), wide=.88, neck=(.076, .074), out=(.166, .116), folds=.009, waves=9, fine=(420, 90))
    for s in (1, -1):
        rope(b, [head_at(s * .24, -.55, -.62), head_at(s * .20, -.62, -.90), head_at(s * .22, -.63, -1.25)], .0038, ["neck", "chest"], "#8a7a5c")
        tassel(b, head_at(s * .22, -.63, -1.25), .030, .006, ["chest"], "#8a7a5c")


@piece
def seers_circlet(b):
    band(b, .30, "iron", .022, .008, .50, .58)
    band(b, .36, "iron", .007, .004, .51, .59)
    c = head_at(0, -.58, .30)
    b.disc(c + V([0, -.006, 0]), (0, -1, 0), .027, .011, "iron", ["head"], spokes=6)
    b.ball(c + V([0, -.020, 0]), (.014, .008, .017), "gem", ["head"], paint="#49657a")
    for k in (1, -1):
        for i, a in enumerate((28, 54, 82, 112, 144)):
            p, n = round_head(np.array([k * a]), .30, 1.05)
            scatter(b, SPIKE, p, n * .35 + [0, 0, 1], n, (.0085, .0085, .064 - .009 * i), "iron", ["head"])
        a, n = round_head(np.array([k * 92]), .24, 1.05)
        chain(b, [a[0], a[0] + [0, 0, -.035], a[0] + [0, 0, -.070]], .0058, "silver", ["head"], 9)
        b.ball(a[0] + [0, 0, -.084], (.008, .006, .012), "gem", ["head"], paint="#49657a")


@piece
def bone_crown(b):
    bowl(b, "cloth", opening(56, .28, .08, .05), (.47, .56, .45), paint="#151214", rim=.003, relief=lambda a, z: .012 * ripple(a / 360 % 1, 3, 6, 3, 14))
    band(b, .28, "darkleather", .030, .007, .50, .59, paint="#1d1613")
    for i, a in enumerate(range(0, 360, 24)):
        p, n = round_head(np.array([a]), .32, 1.08)
        long = .052 + .034 * near((a + 180) % 360 - 180, 0, 50)
        bone_between(b, p[0], p[0] + (n[0] * .25 + [0, 0, 1]) * long, .0068, ["head"], paint="#8a7c60")
    skull(b, head_at(0, -.64, .34), .062, ["head"], "man", (10, 0, 0), paint="#8d7f62")
    p, n = round_head(np.linspace(20, 340, 30), .28, 1.10)
    scatter(b, TOGGLE, p, [0, 0, 1], n, (.0042, .0042, .016), "bone", ["head"], paint="#8a7c60")


@piece
def archons_mitre(b):
    red = "#2c0d10"
    def tall(sign, lift=0.0):
        def fn(u, v):
            a = np.radians(-90 + 180 * u) + (0 if sign > 0 else np.pi)
            x = np.sin(a) * .50
            w = np.abs(2 * u - 1)
            z = .24 + (1.12 - .48 * w ** 1.6) * v
            y = -np.cos(a) * .58 * (1 - .62 * v ** 2) + .04
            return x * (1 - .30 * v ** 1.5) * HEAD, y * HEAD + FACE[1], z * HEAD + FACE[2]
        return fn
    look = lambda sign: (lambda u, v: (over(cover(len(u), red), GOLD, np.clip(near(v, .04, .035) + near(v, .94, .03) + near(np.minimum(u, 1 - u), .02, .02) + near(u, .5, .045) * (v > .08) + (np.hypot((u - .5) * 3.2, v - .55) < .13) + (np.abs(v - .55) < .022) * (np.abs(u - .5) < .24), 0, 1)), 1.0))
    for s in (1, -1):
        shell(b, tall(s), 90, 70, "cloth", ["head"], head_at(0, .04, .5), .007, look=look(s), rim=.003)
    b.ball(head_at(0, -.53, .80), (.013, .008, .017), "gem", ["head"], paint="#7a0d12")
    b.disc(head_at(0, -.52, .80), (0, -1, .25), .022, .006, "gold", ["head"], spokes=8)
    band(b, .26, "gold", .024, .007, .505, .59)
    for k in (1, -1):
        stole_ = [head_at(k * .46, .12, .18), head_at(k * .50, .10, -.45), head_at(k * .48, .06, -1.05)]
        b.band(stole_, .030, .004, "cloth", ["head", "neck"], count=40, paint=red)
        rivets(b, [stole_[-1] + [0, -.004, 0]], [0, -1, 0], .009, "gold", ["neck"])


# ================================================================ medium

@piece
def studded_cap(b):
    hide = "#3a291b"
    bowl(b, "leather", opening(50, .18, -.22, -.34), (.47, .57, .49), paint=hide, thick=.009, rim=.004)
    band(b, .22, "darkleather", .034, .007, .50, .59, paint="#21170f")
    for z, n_ in ((.22, 22), (.44, 16), (.60, 9)):
        p, n = round_head(np.arange(n_) / n_ * 360 + 7, z, 1.06 * math.sqrt(max(.04, 1 - max(z - .20, 0) ** 2 / .24)))
        rivets(b, p, n + [0, 0, max(z - .2, 0) * 2], .0072, "iron", ["head"])
    a = np.linspace(-1, 1, 14)
    for d in (0,):
        line = [head_at(0, -.58 * math.cos(t * 1.4) + .04, .10 + .58 * math.cos(t * 1.0) - .0) for t in np.linspace(0, 1.4, 12)]
        b.band(line, .020, .006, "darkleather", ["head"], count=36, paint="#21170f")
    b.ball(head_at(0, .04, .72), (.016, .016, .020), "iron", ["head"])


@piece
def chain_coif(b):
    def fn(u, v):
        a = u * 360 - 180
        x = np.abs(a)
        lo = np.where(x < 45, .34 + 0 * x, -.10)
        hole = ramp(x, 38, 56)
        w = np.radians(a)
        t = v
        z = .62 - 1.02 * t
        r = np.sqrt(np.clip(1 - np.maximum(z - .0, 0) ** 2 / .40, 0, 1))
        y = -np.cos(w) * .57 * r + .04
        xx = np.sin(w) * .48 * r
        front = (x < 50) & (z < .26) & (z > -.46)
        y = np.where(front, y * .72 + .04, y)
        return xx * HEAD, y * HEAD + FACE[1], z * HEAD + FACE[2]
    mail(b, fn, head_at(0, .04, 0), .0055, ["head"])
    inner_dark(b, 1.0, -.08)
    def neck_(u, v):
        a = u * 360 - 180
        z = .995 - .110 * v
        flare = .060 + .12 * v
        w = np.radians(a)
        return np.sin(w) * (flare + .010), -np.cos(w) * flare * .84 + .006, z - .030 * np.cos(w) ** 2 * v
    mail(b, neck_, lambda p: p * [0, 0, 1], .0055, ["neck", "chest"], hem=lambda u: 1 - .12 * np.abs(((u * 10) % 1) - .5) * 2)
    p, n = round_head(np.linspace(-44, 44, 14), .31, 1.02)
    b.band(p, .014, .006, "leather", ["head"], count=40, paint="#33241a")
    a = np.radians(np.linspace(-54, -54, 1))
    for k in (1, -1):
        b.band([head_at(k * .37, -.46, .31), head_at(k * .40, -.42, -.10), head_at(k * .30, -.45, -.50), head_at(k * .06, -.50, -.62)], .014, .005, "leather", ["head"], count=30, paint="#33241a")


@piece
def raiders_helm(b):
    mail_neck = lambda u, v: (np.sin(np.radians(-110 + 220 * u + 180)) * .50 * HEAD, (-np.cos(np.radians(-110 + 220 * u + 180)) * .57 + .04) * HEAD + FACE[1], (-.02 - .72 * v) * HEAD + FACE[2])
    mail(b, mail_neck, head_at(0, .04, -.3), .0055, ["head", "neck"], wrap=False)
    bowl(b, "iron", opening(48, .14, .02, -.02), (.49, .59, .49), paint=IRON, rim=.004, thick=.008, tall=.08, sharp=1.6,
         relief=lambda a, z: .03 * (near(a, 0, 4) + near(np.abs(a), 90, 4) + near(np.abs(a), 180, 4)) * (z > .12) + .012 * ripple(a / 360 % 1, 4, 6, 4, 22))
    band(b, .16, "steel", .030, .006, .51, .61)
    a = np.arange(0, 360, 20) + 10
    p, n = round_head(a, .16, 1.09)
    rivets(b, p, n, .0058, "iron", ["head"])
    nose = [head_at(0, -.63, .22), head_at(0, -.66, -.08), head_at(0, -.62, -.38)]
    b.band(nose, .026, .010, "steel", ["head"], count=30)
    rivets(b, [head_at(0, -.68, z) for z in (.14, -.06)], np.tile([0, -1, 0], (2, 1)), .0050, "iron", ["head"])
    for k in (1, -1):
        def cheek(u, v, k=k):
            a = np.radians(k * (48 + 52 * u))
            return np.sin(a) * .51 * HEAD, (-np.cos(a) * .59 + .04) * HEAD + FACE[1], (.08 - .52 * v * (1 - .5 * u)) * HEAD + FACE[2]
        shell(b, cheek, 30, 34, "leather", ["head"], head_at(0, .04, 0), .007, rim=.004, paint="#2e2015")


@piece
def bone_helm(b):
    mouth(b, "leather", "#35281c", size=1.06, peak=.04, seed=31, opening_=(.31, .48), rim="#1d150e")
    inner_dark(b, 1.06)
    skull(b, head_at(0, -.34, .52), .165, ["head"], "beast", (22, 0, 0), paint="#8a7c60")
    for k in (1, -1):
        t = np.linspace(0, 1, 24)
        line = np.stack([k * (.36 + .55 * np.sin(t * 2.2)), .0 + .45 * t ** 1.5, .60 + .55 * np.sin(t * 2.4) - .10 * t], 1) * HEAD + FACE
        b.band_round(line, .092 * HEAD * (1 - t ** 1.4) * (1 + .10 * np.sin(t * 55)) + .0012, "bone", ["head"], paint="#5a4c3a", tone=np.repeat(.7 + .8 * t, 10), sides=10)
        for z in (.30, -.05):
            p = [head_at(k * .46, -.40, z), head_at(k * .53, -.34, z - .16), head_at(k * .50, -.44, z - .34)]
            b.band(p, .012, .004, "darkleather", ["head"], count=20, paint="#231912")


@piece
def wardens_helm(b):
    mail_neck = lambda u, v: (np.sin(np.radians(-135 + 270 * u + 180)) * .50 * HEAD, (-np.cos(np.radians(-135 + 270 * u + 180)) * .58 + .04) * HEAD + FACE[1], (-.02 - .78 * v) * HEAD + FACE[2])
    mail(b, mail_neck, head_at(0, .04, -.3), .0054, ["head", "neck"], wrap=False, hem=lambda u: 1 - .12 * np.abs(((u * 10) % 1) - .5) * 2)
    def rel(a, z):
        e, on = border(a, z, .30, .055, .10)
        return .028 * e * on * HEAD / HEAD * .5 + .05 * near(a, 0, 4) * (z > .26) + .03 * near(np.abs(a), 180, 5) * (z > -.1)
    bowl(b, "steel", opening(46, .16, -.14, -.10), (.48, .58, .49), relief=rel, tall=.16, sharp=1.5, rim=.004, thick=.008, flare=.10)
    band(b, .14, "steel", .024, .007, .50, .60)
    b.disc(head_at(0, -.63, .42), (0, -1, .25), .024, .008, "gold", ["head"], spokes=8)
    for k in (1, -1):                                     # wings
        root = head_at(k * .50, -.02, .20)
        n_ = 9
        t = np.arange(n_) / (n_ - 1)
        p = root + np.stack([k * (.004 + .004 * t), .012 * t, .006 + .072 * t], 1)
        way = np.stack([k * (.55 - .2 * t), .65 - .4 * t, .30 + 1.0 * t], 1)
        scatter(b, FEATHER, p, way, np.tile([k, -.1, 0], (n_, 1)), np.stack([.026 + 0 * t, .026 + 0 * t, .060 + .075 * t], 1), "steel", ["head"], tone=LEAF_TONE(FEATHER))
        b.disc(root + V([k * .010, -.004, 0]), (k, -.2, 0), .020, .008, "gold", ["head"], spokes=6)
