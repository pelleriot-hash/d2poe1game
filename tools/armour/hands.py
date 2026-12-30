"""Gloves and gauntlets."""
import math
import numpy as np
from armour.common import *


def glove(b, s, mat, paint, thick=1.22):
    one_hand(b, s, mat, True, thick, paint, "open" + s)


def cuff(b, s, mat, paint, start=1.66, radius=(.040, .030), end=2.12, rim=None, **more):
    wrapped(b, s, "arm", mat, start, end, radius, paint=paint, rim=.0025, nu=90, nv=44, deep=1.05, **more)
    if rim:
        arm_ring(b, s, start + .03, radius[0] + .003, rim[0], rim[1])


def arm_ring(b, s, t, r, mat, paint=None, width=.012, thick=.005):
    el, wr = b.j["elbow" + s], b.j["wrist" + s]
    ring(b, along(b, s, "arm", t), r, r, width, thick, mat, ["farm" + s], axis=el - wr, count=44, paint=paint)


def back(b, s, y, z, out=.0205):
    """A place on the back of the hand. z runs from the wrist (.02) to the fingertips (-.06)."""
    return b.j["palm" + s] + V([SIDES[s] * out, y, z])


FINGERS = (-.024, -.0085, .0075, .0215)


def knuckle_studs(b, s, mat="iron", size=.0042, z=-.006, out=.0235):
    rivets(b, [back(b, s, y * 1.15, z, out) for y in FINGERS], [[SIDES[s], 0, 0]] * 4, size, mat, ["hand" + s])


def finger_plates(b, s, mat="steel", paint=None, rows=3, size=.0085):
    for i, y in enumerate(FINGERS):
        for r in range(rows):
            z = -.012 - .014 * r
            scatter(b, SCALE, [back(b, s, y * (1.15 + .06 * r), z + .009, .0195 - .0015 * r)], [SIDES[s] * .15, 0, -1], [SIDES[s], 0, 0], (size * 1.25, size, .018), mat, ["hand" + s], paint=paint)


def claws(b, s, mat="iron", long=.026, paint=None, z=-.056, r=.0038):
    scatter(b, CLAW, [back(b, s, y * 1.4, z, .004) for y in FINGERS], [SIDES[s] * -.15, 0, -1], [SIDES[s], 0, 0], (r, r, long), mat, ["hand" + s], paint=paint)


def laces(b, s, t0, t1, r, paint="#8a7449"):
    el, wr = b.j["elbow" + s], b.j["wrist" + s]
    k = SIDES[s]
    ts = np.linspace(t0, t1, 7)
    for i in range(6):
        for d in (1, -1):
            p = along(b, s, "arm", ts[i]) + V([k * r, -.010 * d, 0])
            q = along(b, s, "arm", ts[i + 1]) + V([k * r, .010 * d, 0])
            b.band_round(V([p, (p + q) / 2 + V([k * .002, 0, 0]), q]), .0016, "cloth", ["farm" + s], paint=paint)


def wraps(b, s, mat, paint, turns=9, start=1.60, r=(.036, .026), shade_=.0):
    el, wr = b.j["elbow" + s], b.j["wrist" + s]
    for i in range(turns):
        t = start + (2.06 - start) * i / (turns - 1)
        rr = r[0] + (r[1] - r[0]) * i / (turns - 1)
        ax = unit(el - wr) + V([.28 * (-1) ** i, .22 * (-1) ** (i // 2), 0])
        ring(b, along(b, s, "arm", t), rr, rr, .017, .004, mat, ["farm" + s], axis=ax, count=44, paint=paint, tone=b.r.uniform(.75, 1.15))
    for z, w in ((.012, .022), (-.006, .024)):            # over the hand
        ring(b, b.j["palm" + s] + V([0, 0, z]), .020, .030, .012, .003, mat, ["hand" + s], tilt=(.01 if z > 0 else -.008, 0), count=40, paint=paint)


# ---------------------------------------------------------------- light

@both
def leather_gloves(b, s, k):
    glove(b, s, "leather", "#4a3624")
    cuff(b, s, "leather", "#3d2c1c", 1.80, (.034, .028))
    arm_ring(b, s, 1.98, .031, "darkleather", None, .010)


@both
def hunters_gloves(b, s, k):
    glove(b, s, "leather", "#43321f")
    cuff(b, s, "leather", "#4a3826", 1.48, (.040, .029), rim=("leather", "#2c2016"))
    laces(b, s, 1.56, 1.98, .040)
    arm_ring(b, s, 2.02, .031, "darkleather")


@both
def wolfskin_gloves(b, s, k):
    one_hand(b, s, "leather", True, 1.15, "#2b2118", "open" + s)
    cuff(b, s, "leather", "#35291d", 1.66, (.037, .029))
    el, wr = b.j["elbow" + s], b.j["wrist" + s]
    fur_ring(b, along(b, s, "arm", 1.70), el - wr, .040, .041, .010, 1100, .024, ["farm" + s], ("#4b4a49", "#918f8a"), comb=(0, 0, 1))
    fur_ring(b, along(b, s, "arm", 2.06), el - wr, .030, .032, .006, 500, .016, ["farm" + s], ("#4b4a49", "#918f8a"))
    for y in FINGERS:
        ring(b, back(b, s, y, -.022, .010), .010, .010, .008, .003, "darkleather", ["hand" + s], axis=V([0, 0, 1]), count=20)


@both
def raven_gloves(b, s, k):
    glove(b, s, "leather", "#17161b", 1.18)
    cuff(b, s, "leather", "#1a191f", 1.58, (.039, .029))
    claws(b, s, "iron", .040)
    el, wr = b.j["elbow" + s], b.j["wrist" + s]
    for i, t in enumerate((1.60, 1.70, 1.80)):
        a = np.radians(np.linspace(-80, 80, 7))
        p = along(b, s, "arm", t) + np.stack([k * np.cos(a) * .040, -np.sin(a) * .040, 0 * a], 1)
        scatter(b, FEATHER, p, unit(el - wr) * 1 + np.stack([k * np.cos(a), -np.sin(a), 0 * a], 1) * .35, np.stack([k * np.cos(a), -np.sin(a), 0 * a], 1), (.015, .015, .048), "hair", ["farm" + s], paint="#14141a", tone=LEAF_TONE(FEATHER) * 1.3)


@both
def nightstalker_grips(b, s, k):
    one_hand(b, s, "leather", True, 1.08, "#171619", "open" + s)
    wraps(b, s, "darkleather", "#1d1c21", 11, 1.45, (.040, .027))
    knuckle_studs(b, s, "steel", .0052)
    knuckle_studs(b, s, "steel", .0036, -.022, .021)


# ---------------------------------------------------------------- magical light

@both
def linen_wraps(b, s, k):
    one_hand(b, s, "cloth", True, 1.05, "#4a4334", "open" + s)
    wraps(b, s, "cloth", "#6e654f", 12, 1.52, (.037, .025))
    b.band([along(b, s, "arm", 1.55) + V([k * .034, 0, 0]), along(b, s, "arm", 1.6) + V([k * .052, -.01, -.02]), along(b, s, "arm", 1.95) + V([k * .048, -.02, -.02])], .012, .003, "cloth", ["farm" + s], count=20, paint="#655c48")


@both
def acolytes_gloves(b, s, k):
    glove(b, s, "cloth", "#221d1f", 1.2)
    cuff(b, s, "cloth", "#1c1819", 1.45, (.058, .032), rim=("cloth", "#8a7a5c"))
    arm_ring(b, s, 2.02, .034, "cloth", "#3b1115", .016)


@both
def seers_gloves(b, s, k):
    glove(b, s, "cloth", "#39434f", 1.2)
    cuff(b, s, "cloth", "#2c3541", 1.55, (.044, .031), rim=("silver", None))
    arm_ring(b, s, 2.04, .033, "silver", None, .008)
    c = back(b, s, -.001, -.001, .0235)
    b.disc(c, (k, 0, 0), .020, .006, "silver", ["hand" + s], spokes=8)
    b.ball(c + V([k * .008, 0, 0]), (.006, .010, .012), "gem", ["hand" + s], paint="#4c6a86")
    for y in FINGERS:
        b.band_round(V([c, back(b, s, y * 1.2, -.028, .020)]), .0016, "silver", ["hand" + s])


@both
def bone_gloves(b, s, k):
    glove(b, s, "leather", "#161416", 1.16)
    cuff(b, s, "leather", "#1a1719", 1.56, (.040, .030))
    for y in FINGERS:
        bone_between(b, back(b, s, y * .5, .020, .022), back(b, s, y * 1.15, -.006, .023), .0038, ["hand" + s], paint="#8a7c60")
        bone_between(b, back(b, s, y * 1.15, -.008, .022), back(b, s, y * 1.35, -.038, .017), .0032, ["hand" + s], paint="#8a7c60")
        bone_between(b, back(b, s, y * 1.35, -.040, .016), back(b, s, y * 1.42, -.060, .008), .0028, ["hand" + s], paint="#8a7c60")
    for dy in (-.014, .014):
        bone_between(b, along(b, s, "arm", 1.62) + V([k * .042, dy, 0]), along(b, s, "arm", 1.98) + V([k * .033, dy * .7, 0]), .0055, ["farm" + s], paint="#8a7c60")
    arm_ring(b, s, 2.0, .033, "darkleather")


@both
def archons_gloves(b, s, k):
    red = "#3a0e13"
    glove(b, s, "cloth", red, 1.2)
    cuff(b, s, "cloth", red, 1.30, (.058, .031), relief=lambda u, v: .0022 * scroll(u * 12, np.clip((v - .2) / .16, -1, 1)) * (v < .38), rim=("gold", None))
    arm_ring(b, s, 1.55, .0505, "gold", None, .007)
    arm_ring(b, s, 2.04, .033, "gold", None, .014)
    b.disc(back(b, s, 0, -.002, .023), (k, 0, 0), .017, .005, "gold", ["hand" + s], spokes=6)
    b.ball(back(b, s, 0, -.002, .030), (.004, .007, .007), "gem", ["hand" + s], paint="#7a0d12")


# ---------------------------------------------------------------- medium

@both
def studded_gloves(b, s, k):
    glove(b, s, "leather", "#3b291b", 1.28)
    cuff(b, s, "leather", "#33241a", 1.58, (.043, .031), rim=("darkleather", None))
    for t in (1.68, 1.80, 1.92):
        a = np.radians(np.linspace(-75, 75, 5))
        r = .043 - (t - 1.58) * .022
        p = along(b, s, "arm", t) + np.stack([k * np.cos(a) * (r + .001), -np.sin(a) * (r + .001) * 1.05, 0 * a], 1)
        rivets(b, p, p - along(b, s, "arm", t), .0048, "iron", ["farm" + s])
    knuckle_studs(b, s, "iron", .0050)
    knuckle_studs(b, s, "iron", .0040, .012, .022)


@both
def chain_gloves(b, s, k):
    glove(b, s, "leather", "#3a2a1c", 1.2)
    el, wr = b.j["elbow" + s], b.j["wrist" + s]
    def fn(u, v, s=s, k=k):
        w = np.radians(u * 360)
        c = along(b, s, "arm", 1.50 + .55 * v)
        r = .044 - .015 * v
        return c[..., 0] + k * np.cos(w) * r, c[..., 1] - np.sin(w) * r * 1.05, c[..., 2]
    c0 = along(b, s, "arm", 1.7)
    mail(b, fn, lambda p, c0=c0: c0 * [1, 1, 0] + p * [0, 0, 1], .0046, ["farm" + s])
    def mitt(u, v, s=s, k=k):
        a = np.radians(-95 + 190 * u)
        z = .022 - .068 * v
        pa = b.j["palm" + s]
        return pa[0] + k * (.008 + .016 * np.cos(a)), pa[1] - np.sin(a) * .034 * (1 - .25 * v ** 3), pa[2] + z
    mail(b, mitt, b.j["palm" + s], .0042, ["hand" + s], wrap=False)
    arm_ring(b, s, 2.04, .031, "leather", "#33241a", .016)


@both
def raiders_gloves(b, s, k):
    glove(b, s, "leather", "#35271a", 1.28)
    cuff(b, s, "leather", "#2e2015", 1.45, (.044, .031))
    for a in np.radians((-52, -18, 18, 52)):
        line = [along(b, s, "arm", t) + V([k * math.cos(a) * (r + .003), -math.sin(a) * (r + .003), 0]) for t, r in ((1.50, .043), (1.74, .037), (2.00, .031))]
        b.band(line, .012, .006, "iron", ["farm" + s], count=24)
    for t, r in ((1.52, .046), (1.98, .034)):
        arm_ring(b, s, t, r, "darkleather", None, .012)
    b.disc(back(b, s, 0, -.001, .024), (k, 0, 0), .019, .006, "iron", ["hand" + s], spokes=6)
    knuckle_studs(b, s, "iron", .0046, -.020, .022)


@both
def bone_grips(b, s, k):
    glove(b, s, "leather", "#3a2c20", 1.28)
    cuff(b, s, "leather", "#33291f", 1.55, (.042, .031))
    el, wr = b.j["elbow" + s], b.j["wrist" + s]
    fur_ring(b, along(b, s, "arm", 1.58), el - wr, .043, .044, .007, 700, .020, ["farm" + s], ("#40332a", "#6e5c49"), comb=(0, 0, 1))
    scatter(b, CLAW, [back(b, s, y * 1.15, -.006, .018) for y in FINGERS], [k, 0, -.4], [0, 0, 1], (.0068, .0068, .034), "bone", ["hand" + s], paint="#8a7c60")
    for t in (1.72, 1.86):
        scatter(b, CLAW, [along(b, s, "arm", t) + V([k * .036, y, 0]) for y in (-.012, .012)], [k, 0, .55], [0, 0, 1], (.0065, .0065, .030), "bone", ["farm" + s], paint="#8a7c60")
    arm_ring(b, s, 2.02, .033, "darkleather", None, .016)


@both
def wardens_gloves(b, s, k):
    glove(b, s, "leather", "#2a1f16", 1.25)
    cuff(b, s, "leather", "#2a1f16", 1.48, (.044, .030))
    for i, t in enumerate(np.linspace(1.92, 1.52, 5)):
        r = .044 - (t - 1.48) * .022
        a = np.radians(np.linspace(-95, 95, 6) + 16 * (i % 2))
        out = np.stack([k * np.cos(a), -np.sin(a), 0 * a], 1)
        p = along(b, s, "arm", t + .06) + out * (r + .002 + .0006 * i)
        scatter(b, SCALE, p, out * .12 + [0, 0, -1], out, (.024, .024, .034), "steel", ["farm" + s], tone=LEAF_TONE(SCALE))
    finger_plates(b, s, "steel", rows=2)
    arm_ring(b, s, 1.50, .047, "gold", None, .007)


# ---------------------------------------------------------------- heavy

def gauntlet(b, s, mat, paint=None, top=1.52, radius=(.046, .030), relief=None, rows=3, size=.0095, thick=1.3, rim_mat=None, **more):
    k = SIDES[s]
    one_hand(b, s, "darkleather", True, thick, None, "open" + s)
    cuff(b, s, mat, paint, top, radius, relief=relief, **more)
    def hand_plate(u, v, s=s, k=k):
        a = np.radians(-80 + 160 * u)
        pa = b.j["palm" + s]
        z = .036 - .040 * v
        return pa[0] + k * (.006 + .019 * np.cos(a)), pa[1] - np.sin(a) * .033, pa[2] + z
    shell(b, hand_plate, 50, 30, mat, ["hand" + s], b.j["palm" + s], .005, paint=paint, rim=.002)
    finger_plates(b, s, mat, paint, rows, size)
    arm_ring(b, s, 2.02, radius[1] + .006, rim_mat or mat, paint, .012)


@both
def iron_gauntlets(b, s, k):
    gauntlet(b, s, "iron", IRON, 1.62, (.042, .030), rows=2)
    arm_ring(b, s, 1.66, .0435, "iron", None, .010)
    rivets(b, [along(b, s, "arm", 1.72) + V([k * .042, y, 0]) for y in (-.016, .016)], [[k, 0, 0]] * 2, .0042, "steel", ["farm" + s])


@both
def soldiers_gauntlets(b, s, k):
    gauntlet(b, s, "steel", None, 1.58, (.050, .030), rows=3, relief=lambda u, v: .003 * near(v, .22, .03), tone=.85)
    for t in (1.80, 1.90):
        arm_ring(b, s, t, .040 - (t - 1.8) * .03, "steel", None, .011)
    knuckle_studs(b, s, "gold", .0042, .004, .026)


@both
def knights_gauntlets(b, s, k):
    def pr(u, v):
        e, on = border(u * 224, 1 - v, .97, .42, .10)
        return .0028 * e - .0018 * on
    gauntlet(b, s, "steel", None, 1.28, (.062, .030), pr, 3)
    arm_ring(b, s, 1.30, .063, "gold", None, .008)
    for t in (1.72, 1.88):
        arm_ring(b, s, t, .045 - (t - 1.7) * .04, "steel", None, .010)
    knuckle_studs(b, s, "gold", .0045, .002, .026)


@both
def gothic_gauntlets(b, s, k):
    gauntlet(b, s, "steel", None, 1.38, (.056, .030), lambda u, v: .0042 * np.abs(np.cos(u * 44)) ** 5 * ramp(v, .08, .2) * (1 - ramp(v, .85, .95)), 3, .0088, high=lambda u: -.16 * near(u, .5, .08) - .06 * near(u, .5, .25))
    scatter(b, SPIKE, [back(b, s, y * 1.15, -.004, .022) for y in FINGERS], [k, 0, -.2], [0, 0, 1], (.0048, .0048, .020), "steel", ["hand" + s])


@both
def dreadplate_gauntlets(b, s, k):
    gauntlet(b, s, "iron", BLACK, 1.34, (.058, .032), lambda u, v: .003 * near(v, .25, .03) + .003 * near(v, .55, .03), 3, .0105, thick=1.45, low=lambda u: 0 * u)
    claws(b, s, "iron", .045, "#2b292b", -.050, .0060)
    scatter(b, SPIKE, [back(b, s, y * 1.2, -.004, .022) for y in FINGERS], [k, 0, .15], [0, 0, 1], (.0058, .0058, .026), "iron", ["hand" + s], paint=BLACK)
    for t, long in ((1.42, .055), (1.62, .046), (1.82, .034)):
        r = .058 - (t - 1.34) * .033
        for y in (-.020, .020):
            scatter(b, SPIKE, [along(b, s, "arm", t) + V([k * r, y, 0])], [k, y * 8, .6], [0, 0, 1], (.0085, .0085, long), "iron", ["farm" + s])
