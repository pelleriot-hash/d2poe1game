"""Shoes, boots and greaves."""
import math
import numpy as np
from armour.common import *


def boot(b, s, mat, paint, top=.25, thick=1.0, toe_out=0.0, tone=None):
    """The boot itself, from the sole to top."""
    j, k, t = b.j, SIDES[s], thick
    knee, ankle, toe = (j[n + s] for n in ("knee", "ankle", "toe"))
    toe = toe + V([0, -toe_out, toe_out * .35])
    bones = ["shin" + s, "foot" + s, "thigh" + s]
    def build(c):
        up = ankle + (knee - ankle) * ((top - ankle[2]) / (knee[2] - ankle[2]))
        calf = ankle + (up - ankle) * .7
        if top > .13:
            c.limb(calf + V([0, .008, 0]), up, .042 * t, .046 * t if top < .36 else .056 * t, .012)
            c.limb(ankle, calf + V([0, .008, 0]), .031 * t, .042 * t, .015)
        else:
            c.limb(ankle, up, .033 * t, .036 * t, .012)
        heel, ball = ankle + V([0, .020, -.036]), j["toe" + s] + V([0, .040, .010])
        c.limb(ankle, heel, .030, .027, .015)
        c.limb(heel, ball, .027 * t, .031 * t, .02)
        c.limb(ball, toe + V([0, .004, .005]), .030 * t, .022 * t if not toe_out else .006, .012)
        c.blob(ankle + V([0, -.025, -.012]), (.027, .045, .028), (28, 0, 0), k=.02)
        c.limb((ankle[0] - .1, 0, -.1), (ankle[0] + .1, 0, -.1), .1, .1, .004, cut=True)
        c.limb((up[0] - .1, up[1], up[2] + .09), (up[0] + .1, up[1], up[2] + .09), .09, .09, .004, cut=True)   # open at the top
    b.solid(build, (min(ankle[0], toe[0]) - .085, -.22, 0), (max(ankle[0], toe[0]) + .085, .12, top + .09), .0038, mat, bones, paint=paint,
            tone=lambda p: (tone or 1.0) * (.6 + .45 * ramp(p[:, 2], .0, .05)))
    rim = shin(b, s, top) + V([0, -.004, -.004])
    wide = (.046 if top < .36 else .056) * t if top > .13 else .036 * t
    b.ball(rim, (wide * .86, wide * .86, .0035), "darkleather", ["shin" + s], paint="#030303", tone=.2)
    ring(b, rim + V([0, 0, .002]), wide * .93, wide * .93, .006, .004, "darkleather", ["shin" + s], count=40, paint="#2c2016")
    # The sole.
    pts = [ankle + V([0, .047, -.062]), ankle + V([.030 * k, .020, -.062]), j["toe" + s] + V([.028 * k, .045, -.010]), toe + V([0, -.014, -.010]),
           j["toe" + s] + V([-.028 * k, .045, -.010]), ankle + V([-.030 * k, .020, -.062])]
    b.band_round(V(pts + [pts[0]]) * [1, 1, 0] + [0, 0, .008], .0070, "darkleather", ["foot" + s], paint="#0e0b09")


def shin(b, s, z):
    knee, ankle = b.j["knee" + s], b.j["ankle" + s]
    return ankle + (knee - ankle) * ((z - ankle[2]) / (knee[2] - ankle[2])) + V([0, .006, 0])


def leg_ring(b, s, z, r, mat, paint=None, width=.014, thick=.006, tilt=0.0):
    ring(b, shin(b, s, z), r, r * 1.04, width, thick, mat, ["shin" + s], (tilt * SIDES[s], 0), 50, paint=paint)


def shin_studs(b, s, z, r, mat="iron", size=.0055, n=7):
    a = np.radians(np.linspace(-100, 100, n))
    c = shin(b, s, z)
    p = c + np.stack([np.sin(a) * r, -np.cos(a) * r, 0 * a], 1)
    rivets(b, p, p - c, size, mat, ["shin" + s])


def cords(b, s, z0, z1, r, paint="#8a7449", n=6):
    zs = np.linspace(z0, z1, n)
    for i in range(n - 1):
        for d in (1, -1):
            p = shin(b, s, zs[i]) + V([-.015 * d, -r[0] - (r[1] - r[0]) * i / n, 0])
            q = shin(b, s, zs[i + 1]) + V([.015 * d, -r[0] - (r[1] - r[0]) * (i + 1) / n, 0])
            b.band_round(V([p, (p + q) / 2 + V([0, -.004, 0]), q]), .0024, "cloth", ["shin" + s], paint=paint)


def shin_plate(b, s, mat, z0, z1, r0, r1, paint=None, relief=None, **more):
    def fn(u, v):
        a = np.radians(-86 + 172 * u)
        z = z1 + (z0 - z1) * v
        r = r1 + (r0 - r1) * v
        c = np.stack([shin(b, s, q) for q in np.ravel(z)]).reshape(np.shape(z) + (3,))
        return c[..., 0] + np.sin(a) * r, c[..., 1] - np.cos(a) * r, z
    shell(b, fn, 60, 44, mat, ["shin" + s], lambda p: p * [0, 0, 1] + shin(b, s, (z0 + z1) / 2) * [1, 1, 0], .006, rim=.003, paint=paint, relief=relief, **more)


def foot_plates(b, s, mat, paint=None, n=5, toe_out=0.0, width=.040):
    """Overlapping bands over the top of the foot."""
    j = b.j
    for i in reversed(range(n)):
        t = i / (n - 1)
        def fn(u, v, t=t):
            a = np.radians(-100 + 200 * u)
            y = .002 - .110 * t - .030 * v - toe_out * t * .6
            z = .058 - .030 * t - .008 * v
            r = width - .010 * t
            x = j["ankle" + s][0] + (j["toe" + s][0] - j["ankle" + s][0]) * t
            return x + np.sin(a) * r, y + 0 * a, np.maximum(z * np.cos(a) * .55 + z * .50, .006)
        shell(b, fn, 40, 14, mat, ["foot" + s], V((j["toe" + s][0], -.06, -.02)), .005, rim=.0025, paint=paint)


def knee_guard(b, s, mat, z, r=.042, paint=None, spike=0):
    c = shin(b, s, z) + V([0, -r, 0])
    b.disc(c, (0, -1, .1), .034, .014, mat, ["shin" + s], spokes=8, paint=paint)
    if spike:
        scatter(b, SPIKE, [c + V([0, -.012, 0])], [0, -1, .7], [0, 0, 1], (.012, .012, spike), "iron", ["shin" + s])


# ---------------------------------------------------------------- light

@both
def leather_shoes(b, s, k):
    boot(b, s, "leather", "#4a3624", .105)
    leg_ring(b, s, .092, .037, "darkleather", None, .009)
    b.band_round(V([shin(b, s, .092) + [0, -.040, 0], shin(b, s, .070) + [.015 * k, -.058, 0], shin(b, s, .055) + [.022 * k, -.054, 0]]), .0028, "leather", ["shin" + s], paint="#2c2016")


@both
def hunters_boots(b, s, k):
    boot(b, s, "leather", "#43321f", .30)
    leg_ring(b, s, .292, .050, "leather", "#2c2016", .026, .008)
    cords(b, s, .075, .270, (.044, .049), n=8)
    leg_ring(b, s, .090, .038, "darkleather")


@both
def wolfskin_boots(b, s, k):
    boot(b, s, "leather", "#35291d", .24)
    fur_ring(b, shin(b, s, .235), (0, 0, 1), .050, .052, .012, 1500, .028, ["shin" + s], ("#4b4a49", "#918f8a"))
    fur_ring(b, shin(b, s, .095), (0, 0, 1), .038, .040, .007, 600, .018, ["shin" + s], ("#4b4a49", "#918f8a"))
    for z, tilt in ((.180, .012), (.150, -.012), (.120, .012)):
        leg_ring(b, s, z, .047 - (.18 - z) * .12, "darkleather", None, .012, .005, tilt)


@both
def raven_boots(b, s, k):
    boot(b, s, "leather", "#17161b", .28, toe_out=.022)
    scatter(b, CLAW, [b.j["toe" + s] + V([x, -.020, .004]) for x in (-.022, 0, .022)], [[-.3, -1, -.1], [0, -1, -.1], [.3, -1, -.1]], [0, 0, -1], (.0085, .0085, .040), "iron", ["foot" + s])
    scatter(b, CLAW, [b.j["ankle" + s] + V([0, .045, -.030])], [0, 1, -.25], [0, 0, -1], (.008, .008, .040), "iron", ["foot" + s])
    for z, r in ((.285, .050), (.262, .048)):
        a = np.radians(np.arange(0, 360, 30) + 400 * z)
        out = np.stack([np.sin(a), -np.cos(a), 0 * a], 1)
        scatter(b, FEATHER, shin(b, s, z) + out * r, out * .5 + [0, 0, 1], out, (.018, .018, .055), "hair", ["shin" + s], paint="#14141a", tone=LEAF_TONE(FEATHER) * 1.4)
    leg_ring(b, s, .12, .042, "darkleather")


@both
def nightstalker_boots(b, s, k):
    boot(b, s, "leather", "#161519", .44)
    for z in (.425, .37, .31, .25, .19, .13):
        r = np.interp(z, [.07, .13, .24, .31, .44], [.036, .040, .048, .047, .058])
        leg_ring(b, s, z, r, "darkleather", "#24222a", .013, .006, .006)
        c = shin(b, s, z) + V([k * .012, -r - .006, 0])
        t = np.arange(24) / 24 * 2 * np.pi
        b.band_round(c + np.stack([np.cos(t) * .012, 0 * t, np.sin(t) * .010], 1), .0022, "steel", ["shin" + s], closed=True)


# ---------------------------------------------------------------- magical light

def cloth_boot(b, s, colour, top, hem, toe_out=0.0, thick=1.04):
    boot(b, s, "cloth", colour, top, thick, toe_out)
    leg_ring(b, s, top - .006, .047, "cloth", hem, .018, .006)


@both
def linen_shoes(b, s, k):
    boot(b, s, "cloth", "#655c48", .11)
    for i, (z, tilt) in enumerate(((.108, .008), (.090, -.012), (.072, .010))):
        leg_ring(b, s, z, .038, "cloth", "#80765c", .015, .005, tilt)
    for y in (-.040, -.070):
        ring(b, V((b.j["ankle" + s][0] + k * .006, y, .030)), .034, .030, .014, .004, "cloth", ["foot" + s], axis=V([k * .3, 1, 0]), count=40, paint="#80765c")


@both
def acolytes_sandals(b, s, k):
    boot(b, s, "cloth", "#1f1b1d", .20, .98)
    leg_ring(b, s, .196, .046, "cloth", "#8a7a5c", .012)
    for z, tilt in ((.155, .014), (.130, -.014), (.105, .014), (.084, -.010)):
        leg_ring(b, s, z, .042 - (.155 - z) * .09, "leather", "#4a3624", .011, .005, tilt)
    for y, r in ((-.030, .034), (-.075, .031)):
        ring(b, V((b.j["ankle" + s][0] + k * .007, y, .028)), r, r * .9, .016, .006, "leather", ["foot" + s], axis=V([k * .15, 1, 0]), count=40, paint="#4a3624")


@both
def seers_slippers(b, s, k):
    cloth_boot(b, s, "#39434f", .12, "#8d9196", toe_out=.035)
    tip = b.j["toe" + s] + V([0, -.040, .018])
    b.band_round(V([tip + [0, .012, -.004], tip + [0, -.008, .014], tip + [0, -.004, .034], tip + [0, .010, .036]]), [.0085, .0065, .0048, .0032], "cloth", ["foot" + s], paint="#39434f")
    b.ball(tip + [0, .012, .036], .0085, "silver", ["foot" + s])
    p = V([b.j["toe" + s] + [0, y, z] for y, z in ((-.010, .046), (.020, .062), (.050, .075))])
    b.band(p, .010, .004, "silver", ["foot" + s], count=30)
    b.ball(p[1] + [0, 0, .008], (.009, .011, .007), "gem", ["foot" + s], paint="#4c6a86")


@both
def bone_slippers(b, s, k):
    boot(b, s, "cloth", "#161416", .12)
    leg_ring(b, s, .115, .040, "bone", "#6d6048", .008)
    j = b.j
    for dx in (-.018, 0, .018):
        a = j["ankle" + s] + V([dx * .6, -.030, .012])
        c = j["toe" + s] + V([dx * 1.2, .028, .030])
        bone_between(b, a, c, .0052, ["foot" + s], paint="#8a7c60")
        bone_between(b, c + [0, -.004, -.002], j["toe" + s] + V([dx * 1.35, -.014, .016]), .0042, ["foot" + s], paint="#8a7c60")
    for z in (.085, .105):
        for x in (-.022, .022):
            bone_between(b, shin(b, s, z) + [x - .006 * np.sign(x), -.040, 0], shin(b, s, z) + [x * 1.7, -.016, .004], .0038, ["shin" + s], paint="#8a7c60")


@both
def archons_boots(b, s, k):
    red = "#3a0e13"
    cloth_boot(b, s, red, .24, GOLD, toe_out=.008)
    leg_ring(b, s, .215, .050, "gold", None, .008)
    leg_ring(b, s, .095, .040, "gold", None, .012)
    for z in np.linspace(.115, .195, 4):
        b.disc(shin(b, s, z) + V([0, -.047 - (z - .115) * .05, 0]), (0, -1, .05), .009, .004, "gold", ["shin" + s], spokes=4)
    p = V([b.j["toe" + s] + [0, y, z] for y, z in ((-.012, .030), (.012, .052), (.050, .066))])
    b.band(p, .010, .004, "gold", ["foot" + s], count=30)


# ---------------------------------------------------------------- medium

@both
def studded_boots(b, s, k):
    boot(b, s, "leather", "#3b291b", .17, 1.08)
    leg_ring(b, s, .164, .047, "darkleather", None, .022, .008)
    leg_ring(b, s, .092, .040, "darkleather", None, .016, .007)
    for z, r in ((.164, .055), (.135, .047), (.110, .045)):
        shin_studs(b, s, z, r, "iron", .0058)
    rivets(b, [b.j["toe" + s] + V([x, y, .040 + .16 * y]) for x, y in ((-.016, .02), (.016, .02), (0, .0), (0, .04))], np.tile([0, -.3, 1], (4, 1)), .0055, "iron", ["foot" + s])


@both
def chain_boots(b, s, k):
    boot(b, s, "leather", "#33241a", .15, 1.02)
    def fn(u, v):
        a = np.radians(u * 360)
        z = .34 - .25 * v
        c = np.stack([shin(b, s, q) for q in np.ravel(z)]).reshape(np.shape(z) + (3,))
        r = .058 - .015 * v
        return c[..., 0] + np.sin(a) * r, c[..., 1] - np.cos(a) * r, z
    mail(b, fn, lambda p: p * [0, 0, 1] + shin(b, s, .2) * [1, 1, 0], .0058, ["shin" + s])
    leg_ring(b, s, .336, .060, "leather", "#33241a", .022, .008)
    leg_ring(b, s, .100, .047, "leather", "#2e2015", .014, .006)


@both
def raiders_boots(b, s, k):
    boot(b, s, "leather", "#35271a", .26, 1.06)
    fur_ring(b, shin(b, s, .265), (0, 0, 1), .050, .052, .014, 1800, .030, ["shin" + s], ("#4d4238", "#857663"))
    fur_ring(b, shin(b, s, .085), (0, 0, 1), .040, .042, .008, 700, .020, ["shin" + s], ("#4d4238", "#857663"))
    for a in np.radians((-46, 0, 46)):
        line = [shin(b, s, z) + V([math.sin(a) * (r + .004), -math.cos(a) * (r + .004), 0]) for z, r in ((.240, .052), (.170, .048), (.100, .042))]
        b.band(line, .015, .007, "iron", ["shin" + s], count=30)
    for z, r in ((.215, .060), (.125, .052)):
        leg_ring(b, s, z, r, "darkleather", None, .012)


@both
def bone_boots(b, s, k):
    boot(b, s, "leather", "#3a2c20", .27, 1.08)
    for a in np.radians((-40, 8, 52)):
        p, q = (shin(b, s, z) + V([math.sin(a) * r, -math.cos(a) * r, 0]) for z, r in ((.100, .050), (.262, .062)))
        bone_between(b, p, q, .0090, ["shin" + s], paint="#8a7c60")
    for z, r in ((.235, .060), (.150, .052), (.110, .048)):
        leg_ring(b, s, z, r, "darkleather", "#241b14", .011, .006)
    skull(b, shin(b, s, .285) + V([0, -.058, 0]), .045, ["shin" + s], "beast", (60, 0, 0), paint="#8a7c60")
    fur_ring(b, shin(b, s, .272), (0, 0, 1), .047, .050, .007, 700, .022, ["shin" + s], ("#40332a", "#6e5c49"))


@both
def wardens_boots(b, s, k):
    boot(b, s, "leather", "#1f1812", .31, 1.04)
    for i, z in enumerate(np.linspace(.095, .275, 6)):
        r = np.interp(z, [.07, .13, .24, .31], [.036, .042, .050, .050])
        a = np.radians(np.linspace(-110, 110, 7) + 18 * (i % 2))
        out = np.stack([np.sin(a), -np.cos(a), 0 * a], 1)
        scatter(b, SCALE, shin(b, s, z + .022) + out * (r + .002), out * .12 + [0, 0, -1], out, (.026, .026, .042), "steel", ["shin" + s], tone=LEAF_TONE(SCALE))
    leg_ring(b, s, .306, .051, "gold", None, .012)


# ---------------------------------------------------------------- heavy

@both
def iron_greaves(b, s, k):
    boot(b, s, "leather", "#2e2015", .30, 1.0)
    shin_plate(b, s, "iron", .085, .290, .043, .056, IRON, lambda u, v: .004 * near(u, .5, .04))
    for z, r in ((.255, .056), (.125, .047)):
        leg_ring(b, s, z, r - .004, "darkleather", None, .016)
        shin_studs(b, s, z, r + .006, "steel", .0050, 5)


@both
def soldiers_greaves(b, s, k):
    boot(b, s, "darkleather", "#1d1712", .30)
    shin_plate(b, s, "steel", .082, .292, .045, .058, None, lambda u, v: .004 * near(u, .5, .03) + .003 * near(v, .12, .02) + .003 * near(v, .88, .02), tone=.85)
    foot_plates(b, s, "steel", None, 5)
    for z in (.280, .100):
        shin_studs(b, s, z, .058 if z > .2 else .048, "gold", .0046, 5)
    leg_ring(b, s, .085, .042, "steel", None, .012)


@both
def knights_sabatons(b, s, k):
    boot(b, s, "darkleather", "#161210", .32)
    def pr(u, v):
        e, on = border(u * 224, 1 - v, .97, .42, .10)
        return .0028 * e - .0018 * on + .004 * near(u, .5, .03) * (~on)
    shin_plate(b, s, "steel", .082, .285, .046, .060, None, pr)
    foot_plates(b, s, "steel", None, 6, width=.043)
    knee_guard(b, s, "steel", .305, .052)
    b.disc(shin(b, s, .305) + V([0, -.070, 0]), (0, -1, .1), .014, .008, "gold", ["shin" + s], spokes=0)
    leg_ring(b, s, .086, .043, "gold", None, .009)


@both
def gothic_sabatons(b, s, k):
    boot(b, s, "darkleather", "#141112", .31, toe_out=.055)
    shin_plate(b, s, "steel", .082, .300, .044, .058, None, lambda u, v: .0042 * np.abs(np.cos(u * 34)) ** 5 * ramp(v, .06, .2) * (1 - ramp(v, .85, .95)) + .004 * near(u, .5, .025))
    foot_plates(b, s, "steel", None, 6, toe_out=.030)
    tip = b.j["toe" + s]
    scatter(b, SPIKE, [tip + V([0, -.030, .020])], [0, -1, .15], [0, 0, 1], (.016, .010, .085), "steel", ["foot" + s])
    scatter(b, SPIKE, [shin(b, s, .300) + V([0, -.055, 0])], [0, -.6, 1], [0, 1, 0], (.022, .006, .060), "steel", ["shin" + s])


@both
def dreadplate_sabatons(b, s, k):
    boot(b, s, "darkleather", "#0e0c0d", .32, 1.14)
    shin_plate(b, s, "iron", .082, .300, .050, .068, BLACK, lambda u, v: .005 * near(v, .35, .03) + .005 * near(v, .65, .03) + .004 * near(u, .5, .03))
    foot_plates(b, s, "iron", BLACK, 5, width=.048)
    knee_guard(b, s, "iron", .318, .062, BLACK, .070)
    for z in (.245, .170):
        for x in (-1, 1):
            scatter(b, SPIKE, [shin(b, s, z) + V([x * .060, -.020, 0])], [x, -.4, .5], [0, 0, 1], (.010, .010, .048), "iron", ["shin" + s])
    scatter(b, SPIKE, [b.j["toe" + s] + V([0, -.012, .018])], [0, -1, .3], [0, 0, 1], (.012, .012, .040), "iron", ["foot" + s])
