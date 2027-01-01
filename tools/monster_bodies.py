"""The monsters: the Corrupted Priest, the skeleton, the shambling corpse and the ghost, with their movements.

The priest is a real human body (human.py) in photographed cloth and metal, like the people of the camp.
The skeleton is sculpted bone in what is left of a soldier's gear. make_monsters.py renders them.
Units and poses are those of character_rig.py.
"""
import math
import numpy as np
import class_models as cm
import human
from character_parts import PICTURES, Builder, linear, ragged, ramp, ripple
from character_rig import SIDES, keyed, unit
from class_models import over
from northborn import M, part, pictures, shell, tinted, waist
from townsfolk import boots, cloth, hood, person, shirt

V = np.array
GOLD = "#7e6435"
CLAW = {1: (6, 20, 24), 2: (4, 38, 30), 3: (10, 40, 32), 4: (14, 42, 34), 5: (18, 40, 34)}     # how far dead fingers are bent


def metal(colour, rough, shine, dirt):
    return dict(colour="Metal046B.jpg", size=.13, tint=tinted("Metal046B.jpg", colour), rough=rough, metal=shine, dirt=dirt)


def materials():
    pictures()
    PICTURES.update(
        crimson=cloth("#43161a"), alb=cloth("#6e6759"), cassock=cloth("#201e20"), rags=cloth("#3b342c"), cloak=cloth("#2b2a2e"),
        old_gold=metal("#7d6231", .46, .65, (.3, 1.2)), rust=metal("#54402f", .66, .45, (.3, 1.3)), iron_old=metal("#565350", .55, .6, (.28, 1.25)),
        mail=dict(colour="Fabric030.jpg", height="Fabric030_h.jpg", size=.070, tint=tinted("Fabric030.jpg", "#57514a"), rough=.5, metal=.5, dirt=(.25, 1.25)),
        bones=dict(colour="Leather026.jpg", height="Leather026_h.jpg", size=.085, tint=tinted("Leather026.jpg", "#998c70"), rough=.68, dirt=(.36, 1.12)),
        shroud=cloth("#4b4234", size=.07), linen_old=cloth("#7a705a", size=.06), breeches=cloth("#24211f", size=.07), rope=cloth("#5a4a32", size=.06),
        gauze=cloth("#7d8686", size=.07), gauze_dark=cloth("#39424a", size=.07),
        skin_ghost=dict(colour="skin_old.jpg", normal="skin_north_nrm.jpg", tint=(.62, .84, .88), rough=.5, round=True, dirt=(.8, 1.05)),
        skin_rot=dict(colour="skin_old.jpg", normal="skin_north_nrm.jpg", tint=(.47, .66, .58), rough=.50, round=True, dirt=(.62, 1.10)),
        skin_dead=dict(colour="skin_old.jpg", normal="skin_north_nrm.jpg", tint=(.36, .44, .43), rough=.5, round=True, dirt=(.62, 1.08)))


# ---------------------------------------------------------------- the Corrupted Priest

PRIEST = {M + "caucasian-male-old": 1.0, M + "universal-male-old-averagemuscle-averageweight": 1.0, "head/head-rectangular": .5, "nose/nose-hump-incr": .8,
          "nose/nose-scale-vert-incr": .4, "eyebrows/eyebrows-trans-down": .6, "eyebrows/eyebrows-trans-forward": .6, "mouth/mouth-angles-down": .9, "mouth/mouth-laugh-lines-in": .8,
          "chin/chin-prominent-incr": .4, "neck/measure-neck-height-incr": .2}
for _s in "lr":
    for _n, _a in (("cheek/%s-cheek-bones-incr", 1.0), ("cheek/%s-cheek-volume-decr", 1.0), ("cheek/%s-cheek-inner-decr", 1.0), ("eyes/%s-eye-bag-incr", 1.0)):
        PRIEST[_n % _s] = _a


def curse(p, w, c):
    """Sunken black eyes that weep, dark veins and dead fingers."""
    x, y, z = p.T
    ax, ez, ex, mz = np.abs(x), c["ez"], c["ex"], c["mz"]
    head = part(w, "head") > .5
    face = head * (y < c["face_y"] + .06)
    socket = face * np.exp(-(((ax - ex) / .025) ** 2 + ((z - ez - .001) / .0175) ** 2) ** 1.5)
    tears = face * (z < ez) * (z > mz - .07) * np.exp(-((ax - ex * .95 - .003 * np.sin(z * 240 + x * 40)) / .0066) ** 2)
    veins = head * (np.abs(np.sin(x * 150 + 3 * np.sin(z * 95)) * np.sin(z * 120 + 2 * np.sin(x * 110 + y * 60))) < .06) * .5
    out = over(np.zeros((len(p), 4)), "#0b0707", np.clip(.95 * socket + .88 * tears + veins, 0, .95))
    out = over(out, "#1d0607", .92 * face * np.exp(-((ax / .021) ** 2 + ((z - mz) / .0065) ** 2) ** 2))
    return over(out, "#15100f", .85 * ramp(part(w, "handL", "handR"), .2, 1))


def half(b, side, top, bottom, reach, mat, look, grow, flare, hem, shoulders, neck, seed, folds=.010, waves=5, loose=.62, fine=(300, 320)):
    """Half of a vestment that is open at the sides: over the shoulders and down the front (side -1) or the back (1)."""
    def fn(u, v):
        a = np.radians(side * 90 + (u - .5) * reach)
        t = np.minimum(v / .16, 1)
        e, on = np.sin(t * math.pi / 2), np.maximum(v - .16, 0)
        rx, ry = neck[0] + (shoulders[0] - neck[0]) * e + flare * on, neck[1] + (shoulders[1] - neck[1]) * e + flare * 1.15 * on
        return np.cos(a) * rx, np.sin(a) * ry + .008, top - .035 * (1 - np.cos(t * math.pi / 2)) - .035 * t - (top - .07 - bottom) * on / .84

    def ridges(u, v):
        return folds * ramp(v, .15, .7) * (.8 * np.sin(2 * np.pi * waves * u + 1.2 * ripple(u, seed, 3, 1, 3)) + .5 * ripple(u, seed + 5, 5, 6, 15))
    b.cloth(fn, 20, 17, fine, mat, ["chest"], lambda v: loose * ramp(v, .10, .9) + .012 * ramp(v, 0, .1),
            cm.trunk_in_the_way(b, grow + .012) + cm.legs_in_the_way(b, grow + .034), look=look, folds=ridges, hem=hem)


def orphrey(seed, wide, long, big=1.0):
    """The gold of a vestment: a tall cross with broad ends and a border, worn through in places, and old blood."""
    def look(u, v, left=None):
        x, y = (u - .5) * wide, v * long
        up = (np.abs(x) < (.014 + .014 * ramp(np.abs(y - .33), .17, .25)) * big) & (y > .10) & (y < .58)
        arms = (np.abs(y - .235) < (.014 + .014 * ramp(np.abs(x), .05, .115)) * big) & (np.abs(x) < .118)
        edge, low = np.minimum(u, 1 - u) * wide, -left * long
        trim = ((edge > .008) & (edge < .023)) | ((low > .012) & (low < .032)) | ((low > .040) & (low < .045))
        worn = 1 - .55 * ramp(np.sin(u * 31 + 2 * np.sin(v * 17 + seed)) * np.sin(v * 29 + 2 * np.sin(u * 13)), .3, .9)
        blood = ramp(np.sin(u * 9 + seed) * np.sin(v * 7 + 1) + .5 * ripple(u, seed + 3, 5, 3, 20) + 1.2 * (v - .6), .5, 1.3)
        paint = over(np.zeros((len(u), 4)), "#1b0809", .75 * blood)
        return over(paint, GOLD, .94 * (up | arms | trim) * worn * (1 - .5 * blood)), 1.05 - .55 * ramp(v, .5, 1.05) + .12 * ripple(u, seed, 6, 4, 25)
    return look


def filthy(seed, dark="#120f0e", start=.45):
    """Cloth that has dragged through mud and worse."""
    def look(u, v, left=None):
        m = ramp(v + .16 * ripple(u, seed, 6, 2, 17), start, 1.08)
        return over(np.zeros((len(u), 4)), dark, .88 * m), 1 + .12 * ripple(u, seed + 1, 6, 4, 25)
    return look


def mitre(b, c):
    """A bishop's tall hat, two pointed leaves that meet at the sides. The tip of the front one is torn."""
    p, w = c["p"], c["w"]
    z0 = c["ez"] + .026
    head = p[(part(w, "head") > .7) & (np.abs(p[:, 2] - z0 - .012) < .012)]
    rx, y0, ry = np.abs(head[:, 0]).max() + .007, (head[:, 1].max() + head[:, 1].min()) / 2, (head[:, 1].max() - head[:, 1].min()) / 2 + .008
    tall = .255

    def tear(u):
        return 1 - .20 * np.exp(-((u - .775) / .030) ** 2) * (1 + .4 * np.sin(u * 400)) - .05 * np.exp(-((u - .21) / .02) ** 2)

    def high(u):
        return tall * (.40 + .60 * np.abs(np.sin(u * 2 * np.pi)) ** 1.25) * tear(u)

    def fn(u, v):
        a = u * 2 * np.pi
        swell = 1 + .13 * np.sin(np.minimum(v * 1.2, 1) * math.pi * .75)
        return np.cos(a) * rx * swell, y0 + np.sin(a) * ry * swell * (1 - .72 * v ** 1.7) + .030 * v, z0 + high(u) * v

    def look(u, v):
        x, h, top = np.cos(u * 2 * np.pi) * rx, high(u) * v, high(u) * (1 - v)
        band = ((h > .004) & (h < .010)) | ((h > .014) & (h < .034)) | ((h > .038) & (h < .043)) | (np.abs(x) < .0095) | ((top > .004) & (top < .012))
        bar = (np.abs(h - .118) < .0085) & (np.abs(x) < .040)
        filth = ramp(np.sin(u * 21) * np.sin(v * 7 + 2) + .6 * ripple(u, 5, 6, 3, 22) * v, .25, 1.2)
        paint = over(np.zeros((len(u), 4)), "#1a1311", .72 * filth)
        return over(paint, GOLD, .95 * (band | bar) * (1 - .4 * filth)), np.ones(len(u))
    b.surface(fn, 150, 60, "alb", ["head"], wrap=True, look=look)
    for u in (.60, .68, .82, .90, .10, .40):                 # dull stones in the band
        x, y, z = (float(q) for q in fn(np.float64(u), np.float64(.10)))
        b.ball((x * 1.02, y0 + (y - y0) * 1.02, z0 + .024), (.0062, .0062, .0075), "gem", ["head"], n=8, paint="#4a0f12")
    for k in (1, -1):                                        # the two bands down the back
        b.band([(k * .022, y0 + ry + .004, z0 + .012), (k * .026, y0 + ry + .016, z0 - .05), (k * .030, y0 + ry + .018, z0 - .115)], .024, .003, "crimson", ["head"], out=(0, y0, z0 - .05), edge=GOLD)


def crook(b):
    """His weapon: an iron-shod staff with a ringed cross, a censer with a last ember on a chain."""
    pa = b.j["palmR"]
    at = lambda t, x=0.0: pa + V([x, -t, 0])
    b.band_round([at(-.78), at(-.40), at(-.02), at(.30), at(.60)], [.0095, .0088, .0086, .0090, .0098], "north_hide", ["handR"], sides=12)
    b.limbs([(at(-.80), at(-.70), .004, .0125), (at(.56), at(.62), .0125, .0165)], "iron_old", ["handR"], .0035, .004)
    for t in (-.52, -.20, .16, .44):
        cm.ring(b, at(t), .0118, .0118, .016, .004, "old_gold", ["handR"], axis=V([0, -1.0, 0]), count=24)
    middle = .775
    bars = [(at(.60), at(.96), .0125, .0105), (at(middle, -.120), at(middle, .120), .0105, .0105)]
    for x, t in ((0, .965), (-.126, middle), (.126, middle)):   # clover ends
        way = V([0, -1.0, 0]) if x == 0 else V([np.sign(x), 0, 0])
        side = V([1.0, 0, 0]) if x == 0 else V([0, -1.0, 0])
        bars += [(at(t, x), at(t, x) + way * .016, .0150, .0060), (at(t, x) - side * .015, at(t, x) + side * .015, .0095, .0095)]
    around = [at(middle + .074 * math.cos(a), .074 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 25)]
    bars += [(p, q, .0075, .0075) for p, q in zip(around, around[1:])]
    b.limbs(bars, "old_gold", ["handR"], .0034, .004)
    b.ball(at(middle) + [0, 0, -.010], (.016, .016, .010), "gem", ["handR"], n=10, paint="#5a0d10")
    b.ball(at(middle) + [0, 0, .010], (.016, .016, .010), "gem", ["handR"], n=10, paint="#5a0d10")
    for k, drop in ((-1, .115), (1, .060)):                  # towards the hand is down when the staff stands
        cm.chain(b, [at(middle - .012, k * .112), at(middle - drop, k * .114)], .0062, "iron_old", ["handR"], int(drop / .0095))
    low = at(middle - .145, -.114)
    b.ball(low, (.0215, .0250, .0215), "old_gold", ["handR"], n=16)
    b.ball(low + [0, -.0035, 0], (.0222, .0062, .0222), "eye", ["handR"], n=14, paint="#ff7a2e")
    b.limbs([(low + [0, -.022, 0], low + [0, -.036, 0], .012, .004), (low + [0, .024, 0], low + [0, .034, 0], .007, .003)], "old_gold", ["handR"], .003, .003)


def priest(coarse=1.0):
    b, c = person(PRIEST, 1.17, "skin_dead", 31, paint=curse, shaft=.0095, hands=1.12)
    materials()
    b.coarse = coarse
    j, p, f, w = b.j, c["p"], c["f"], c["w"]
    ex, ez, mz, face_y, ear_y = c["ex"], c["ez"], c["mz"], c["face_y"], c["ear_y"]
    for k in (1, -1):                                        # a dull red spark far back in the sockets
        b.ball((k * ex, face_y + .0165, ez + .0005), .0042, "eye", ["head"], n=8, paint="#ff5a26")
    boots(b, c, "cassock")
    shirt(b, c, "cassock", to=1.0, loose=.010)
    rx, ry = waist(p, w, .675)
    cm.skirt(b, .70, .015, .120, "cassock", None, hem=ragged(91, .10, 26), folds=.012, waves=11, waist=(rx + .012, ry + .012), fine=(230, 110))
    cm.skirt(b, .72, .050, .150, "alb", filthy(4, start=.22), hem=ragged(92, .42, 19), folds=.014, waves=9, waist=(rx + .026, ry + .026), grow=.020, fine=(250, 120))
    for s in "LR":
        cm.sleeve(b, s, -.05, 1.74, .050, .070, "alb", filthy(6 + (s == "L"), start=.6), hem=ragged(93 + (s == "L"), .34, 9), loose=.11, folds=.005, droop=.085, grow=.016)
    sx, top = abs(j["shoulderL"][0]), j["shoulderL"][2]
    half(b, 1, top + .050, .13, 158, "crimson", orphrey(3, .50, .86), .050, .095, ragged(95, .17, 9), (sx + .052, .112), (.064, .066), 8)
    half(b, -1, top + .050, .17, 150, "crimson", orphrey(7, .48, .82), .048, .085, ragged(96, .15, 8), (sx + .052, .116), (.060, .064), 9)

    def border(u, v):
        gold = ((v > .80) & (v < .93)) | ((v > .70) & (v < .73)) | ((v > .965))
        gem = (np.abs(v - .865) < .028) & (np.sin(u * 2 * np.pi * 16) > .80)
        return over(over(np.zeros((len(u), 4)), GOLD, .93 * gold), "#3a0d10", .95 * gem), 1 + .10 * ripple(u, 4, 5, 5, 20)
    cm.collar(b, top + .078, top - .030, "crimson", border, wide=1.0, neck=(.056, .060), out=(sx + .066, .124), folds=.004, waves=7, rise=.030, drop=2.0, fine=(260, 70))
    b.disc((0, face_y + .018, top - .012), (0, -1, .25), .024, .009, "old_gold", ["chest"], spokes=6)
    mitre(b, c)
    x, y, z = p[f].mean(1).T                                 # long thin hair from under the hat
    temple = (part(w[f].mean(1), "head") > .7) & (z > mz + .012) & (z < ez + .034) & (y > ear_y - .022) & ((np.abs(x) > ex * 1.5) | (y > ear_y + .03))
    q, n = b.sample(p, f[temple][:, [0, 1, 2]], 800)
    b.strands(b.grow(q, n * .5 + [0, -.1, -.5], .19 * b.r.uniform(.5, 1.1, len(q)), (0, -.02, -1), .3, 12, .12), .0012, "hair", ["head", "neck", "chest"], paint="#8d8a84", soft=.05)
    crook(b)
    return b.finish()


def priest_pose(name, t):
    a = 2 * math.pi * t
    base = dict(hips=(0, .005, -.022), hips_turn=(3, 0, -6), spine=(4, 0, 0), chest=(8, 0, 4), neck=(6, 0, 0), head=(-20, 0, 4),
                handR=(-.255, -.215, .800), gripR=(.03, -.05, 1), poleR=(-.9, .7, -.5), handL=(.165, -.185, .700), gripL=(-.55, -.75, .2), poleL=(.9, .7, -.4),
                footR=(-.01, .05, 0), footL=(.01, -.06, 0), yawR=-22, yawL=8)
    if name == "stand":                                      # leaning on the staff, a laboured breath, the head wandering
        air, over_ = (1 - math.cos(a)) / 2, math.sin(a)
        return dict(base, hips=(.016 * over_, .005, -.026 + .012 * air), spine=(5 - 2 * air, 0, 0), chest=(11 - 7 * air, 1.5 * over_, 4 + 2 * over_), neck=(6 + 2 * air, 0, 0),
                    head=(-22 + 5 * air, 3 * over_, 4 + 15 * math.sin(a + .5)), handL=(.165 + .012 * air, -.185 - .018 * air, .700 + .040 * air))
    if name == "walk":                                       # he strides, the staff held out before him and the robe behind
        from monster_models import step
        p, swing, reach = dict(base), math.cos(a), STRIDE["priest"] * .40 / 2
        for s, off in (("R", 0), ("L", .5)):                 # short steps under the robe, and for a moment neither foot is down
            ahead, up = step(t + off, STRIDE["priest"], .070, .40)
            p["foot" + s], p["pitch" + s] = (SIDES[s] * .004, -ahead, up), 30 * max(0, -ahead / reach) + 200 * up
        p.update(hips=(.012 * swing, -.01, -.034 + .014 * math.cos(2 * a + .5)), hips_turn=(9, 1.5 * swing, 8 * swing), spine=(6, 0, 0), chest=(11, -1.5 * swing, -11 * swing), neck=(5, 0, 2 * swing), head=(-27, 0, 4 * swing),
                 handR=(-.235, -.255 + .050 * swing, .800 + .014 * math.cos(2 * a + 1.2)), gripR=(.10, -.30 - .05 * swing, 1), handL=(.170, -.200 - .040 * swing, .705 + .012 * math.cos(2 * a)), gripL=(-.55, -.75, .2), yawR=-6, yawL=6)
        return p
    if name == "attack":                                     # the staff goes up in both hands and comes down like a hammer
        on = lambda hand, way, gap=.175: dict(handR=tuple(hand), gripR=tuple(unit(way)), handL=tuple(V(hand) - unit(way) * gap), gripL=tuple(unit(way)))
        grab = dict(base, chest=(6, 0, -10), head=(-8, 0, 8), poleL=(.9, .2, -.5), **on((-.20, -.20, .870), (.06, -.05, 1)))
        up = dict(base, hips=(0, .045, -.012), hips_turn=(-6, 0, -8), spine=(-5, 0, 0), chest=(-12, 0, -10), neck=(2, 0, 0), head=(2, 0, 8), poleR=(-1, .1, .1), poleL=(1, -.1, -.1),
                  footL=(.01, -.10, 0), **on((-.130, -.060, 1.160), (.10, .62, .80)))
        hit = dict(base, hips=(0, -.095, -.085), hips_turn=(17, 0, 6), spine=(9, 0, 0), chest=(20, 0, 8), neck=(0, 0, 0), head=(-26, 0, -4), poleR=(-1, .4, .1), poleL=(1, .4, .1),
                   footL=(.01, -.20, 0), footR=(-.01, .08, .015), pitchR=18, **on((-.040, -.390, .800), (.02, -1, -.40)))
        low = dict(hit, hips=(0, -.100, -.100), chest=(24, 0, 9), **on((-.040, -.380, .745), (.02, -1, -.52)))
        return keyed([(0, base), (.10, grab), (.29, up), (.40, hit), (.56, low), (.78, grab), (1, base)], t)
    reel = dict(base, hips=(0, .06, -.04), hips_turn=(-10, 0, 8), spine=(-8, 0, 0), chest=(-18, 0, 10), neck=(-4, 0, 0), head=(-20, 10, 0), handR=(-.36, -.06, .98), gripR=(-.45, .1, 1), handL=(.34, -.08, 1.02), gripL=(.3, -.4, .8), footL=(.01, -.04, 0))
    knees = dict(base, hips=(0, .02, -.345), hips_turn=(8, 4, 4), spine=(10, 0, 0), chest=(18, 0, 0), head=(18, 10, 0), handR=(-.30, -.16, .36), gripR=(-.75, -.35, .55), handL=(.12, -.20, .46), gripL=(-.5, -.8, 0),
                 footR=(-.03, .24, .02), footL=(.03, .20, .02), pitchR=70, pitchL=70)
    flat = dict(base, hips=(.01, .02, -.525), hips_turn=(84, 8, 0), spine=(2, 0, 0), chest=(3, 0, 6), neck=(0, 0, 0), head=(-8, 0, 50), handR=(-.30, -.50, .035), gripR=(-.50, -1, .02), handL=(.27, -.16, .04), gripL=(.4, 1, 0),
                poleR=(-1, .3, .2), poleL=(1, -.2, .2), footR=(-.05, .50, -.02), footL=(.06, .47, -.01), pitchR=80, pitchL=80, yawR=-25, yawL=30)
    return keyed([(0, base), (.20, reel), (.54, knees), (.86, flat), (1, flat)], t)


# ---------------------------------------------------------------- the skeleton

def weathered(b):
    """Gives the bones a photographed surface. What was painted on them stays as stains."""
    for q in b.parts:
        if q["mat"] == "bone":
            q["mat"] = "bones"
            dark = q["paint"][:, :3].mean(1)
            q["paint"] = q["paint"].copy()
            q["paint"][:, 3] *= np.where(dark < .012, .96, .25 + .55 * ramp(-dark, -.16, -.03))
        elif q["mat"] in ("leather", "darkleather"):
            q["mat"] = "north_leather" if q["mat"] == "leather" else "north_hide"
        elif q["mat"] == "iron":
            q["mat"] = "rust"


def helmet(b):
    """A dented iron cap with a nose guard, a rim with rivets, and a piece broken out of it."""
    F, H = cm.FACE, cm.HEAD
    at = lambda x, y, z: V([x, y, z]) * H + F
    gone = lambda u: .22 * np.exp(-((u - .41) / .035) ** 2)

    def fn(u, v):
        a = u * 2 * np.pi
        tip = np.sin(np.clip(v, 0, 1) * math.pi / 2)
        low = .17 + gone(u)
        dent = 1 - .10 * np.exp(-(((u - .62) / .05) ** 2 + ((v - .55) / .16) ** 2))
        r = np.sqrt(np.clip(1 - (v * .985) ** 2.3, 0, 1)) * dent
        return np.cos(a) * r * .405 * H + F[0], (.045 + np.sin(a) * r * .480) * H + F[1], (low + (.60 - low) * tip) * H + F[2]
    b.surface(fn, 72, 34, "iron_old", ["head"], wrap=True)
    rim = [at(math.cos(a) * .418, .045 + math.sin(a) * .495, .185 + gone(a / 2 / math.pi)) for a in np.linspace(0, 2 * math.pi, 49)[:-1]]
    b.band(rim, .016, .006, "rust", ["head"], closed=True, out=at(0, .045, .185), count=96)
    b.band([at(0, -.46, .20), at(0, -.475, .02), at(0, -.465, -.12)], .016, .006, "rust", ["head"], out=at(0, .1, 0))
    b.band([at(0, -.445, .17), at(0, -.34, .47), at(0, .045, .625), at(0, .43, .47), at(0, .53, .17)], .018, .005, "rust", ["head"], out=at(0, .045, .1))
    for a in np.linspace(0, 2 * math.pi, 15)[:-1]:
        b.ball(at(math.cos(a) * .436, .045 + math.sin(a) * .513, .185 + gone(a / 2 / math.pi)), .0032, "iron_old", ["head"], n=6)


def war_sword(b):
    """An old straight sword, nicked and eaten by rust, along the grip of the right hand."""
    pa = b.j["palmR"]

    def blade(u, v):
        a = u * 2 * np.pi
        w = .0285 * (1 - .30 * v) * np.where(v > .90, np.maximum((1 - v) / .10, 0) ** .8, 1) + .0008
        r = np.random.default_rng(4)
        for spot, deep, side in zip(r.uniform(.12, .92, 9), r.uniform(.12, .42, 9), r.choice([0, .5], 9)):
            w = w * (1 - deep * np.exp(-((v - spot) / .008) ** 2) * (np.cos(a - side * 2 * np.pi) > .3))
        flat = .0062 * (np.abs(np.sin(a)) ** 1.0) * (1 - .55 * np.exp(-(np.cos(a) / .30) ** 2) * (v < .7)) * np.where(v > .9, (1 - v) / .1, 1)
        return pa[0] + np.sign(np.sin(a)) * flat, pa[1] - .050 - .63 * v, pa[2] + np.cos(a) * w

    def rust(u, v):
        spots = ramp(ripple(v * .5 + u * .1, 4, 6, 2, 19) + .4 * ripple(u, 8, 4) + .6 * (.35 - v), -.1, 1.0)
        return over(np.zeros((len(u), 4)), "#43210f", .80 * spots), .85 + .55 * (np.abs(np.cos(u * 2 * np.pi)) > .86)
    b.surface(blade, 32, 130, "iron_old", ["handR"], wrap=True, look=rust)
    b.band_round([pa + V([0, .060, 0]), pa + V([0, .010, 0]), pa + V([0, -.042, 0])], .0092, "north_leather", ["handR"], sides=12)
    for t in np.linspace(-.036, .054, 9):
        cm.ring(b, pa + V([0, t, 0]), .0095, .0095, .005, .0018, "north_hide", ["handR"], axis=V([.15, 1.0, 0]), count=16)
    b.limbs([(pa + V([0, -.048, -.066]), pa + V([0, -.056, 0]), .0068, .0092), (pa + V([0, -.056, 0]), pa + V([0, -.048, .066]), .0092, .0068)], "rust", ["handR"], .0032, .003)
    b.ball(pa + V([0, .072, 0]), (.0105, .0155, .0155), "rust", ["handR"], n=12)


def soldier(coarse=1.0):
    from monster_models import bone_hand, bone_leg, bone_stick, hip_bone, ribcage, skull, stained
    materials()
    b = Builder(wide=1.0, coarse=coarse, seed=21)
    skull(b, jaw=1.15)
    ribcage(b)
    hip_bone(b)
    for s, k in SIDES.items():
        bone_stick(b, b.j["shoulder" + s], b.j["elbow" + s], .0150, ["uarm" + s], seed=2)
        el, wr = b.j["elbow" + s], b.j["wrist" + s]
        off = V([0, .012, 0])
        b.limbs([(el - off, wr - off * .7, .0098, .0090), (el + off, wr + off * .7, .0098, .0090)], "bone", ["farm" + s], .0042, .005, paint=stained(6))
        bone_hand(b, s)
        bone_leg(b, s)
        # The wing of the hip, a blade of bone behind the shoulder, and the gristle that is left between.
        b.ball((k * .070, .020, .640), (.046, .012, .040), "bone", ["pelvis"], (0, 24 * k, -30 * k), n=16, paint=stained(7))
        b.ball((k * .088, .072, .842), (.036, .009, .056), "bone", ["chest"], (-8, 12 * k, 16 * k), n=16, paint=stained(11))
    weathered(b)
    helmet(b)
    war_sword(b)
    # What is left of his gear: mail over one shoulder and the hips, a plate on the other, straps, a belt and a torn cloak.
    hole = lambda seed, much: (lambda u: np.clip(ragged(seed, much, 13)(u), .12, 1))
    mail_look = lambda seed: (lambda u, v, left=None: (over(np.zeros((len(u), 4)), "#3a2013", .60 * ramp(ripple(u, seed, 6, 2, 17) + ripple(v * .5, seed + 2, 5, 2, 9), .1, 1.4)), 1.05 - .35 * v))
    cm.collar(b, .962, .755, "mail", mail_look(3), wide=.95, neck=(.070, .066), out=(.178, .122), folds=.005, waves=7, fine=(260, 80),
              hem=lambda u: np.clip(ragged(17, .55, 15)(u) * (1 - .55 * np.exp(-((u - .30) / .13) ** 2)), .2, 1))
    cm.skirt(b, .668, .430, .030, "mail", mail_look(5), hem=hole(31, .62), folds=.006, waves=7, waist=(.104, .086), loose=.20, fine=(230, 80))
    cm.skirt(b, .655, .285, .040, "rags", filthy(8, "#14110e", .5), hem=ragged(12, .72, 13), folds=.010, waves=7, fine=(220, 110), waist=(.098, .080), loose=.28)
    cm.cape(b, .965, .300, 150, "cloak", filthy(9, "#100e0e", .5), flare=.050, folds=.014, waves=5, hem=ragged(64, .62, 12), grow=.010, neck=(.074, .070), shoulders=(.168, .118), fine=(200, 140))
    cm.belt(b, .655, .112, .092, .034, .010, "north_leather", (.006, .004), "rust", .024, bones=("pelvis",))
    b.band([(.115, -.030, .915), (.055, -.100, .865), (-.030, -.106, .775), (-.108, -.030, .690), (-.080, .085, .690), (.030, .122, .800), (.108, .070, .915)], .026, .008, "north_hide", ["chest", "spine"], closed=True)
    for t, (x, y, z) in enumerate(((.050, -.104, .862), (-.030, -.112, .776))):
        b.disc((x, y, z), (x * 2, -1, .1), .012, .005, "rust", ["chest"])
    sh, el = b.j["shoulderR"], b.j["elbowR"]
    for i, (t, size) in enumerate(((-.16, .060), (.10, .054), (.34, .047))):    # the plates on his sword arm
        at = sh + (el - sh) * t
        b.surface(lambda u, v, at=at, size=size: (at[0] - np.sin((.12 + .76 * u) * math.pi) * size * (.45 + .62 * v), at[1] - np.cos((.12 + .76 * u) * math.pi) * size * (.62 + .48 * v), at[2] + .034 - .062 * v ** 1.3),
                  40, 14, "iron_old" if i != 1 else "rust", ["uarmR"] if i else ["chest", "uarmR"])
    el, wr = b.j["elbowL"], b.j["wristL"]
    for t in (.30, .50, .70):
        cm.ring(b, el + (wr - el) * t, .026 - .006 * t, .026 - .006 * t, .026, .005, "north_hide", ["farmL"], axis=el - wr, count=28)
    kn, an = b.j["kneeR"], b.j["ankleR"]
    b.surface(lambda u, v: (kn[0] + (an[0] - kn[0]) * v + np.sin((u - .5) * 3.6) * .030, kn[1] + (an[1] - kn[1]) * v - .006 - np.cos((u - .5) * 3.6) * .030, kn[2] - .020 + (an[2] - kn[2] + .045) * v),
              30, 30, "rust", ["shinR"])
    for t in (.22, .74):
        cm.ring(b, kn + (an - kn) * t, .027, .029, .010, .004, "north_hide", ["shinR"], axis=kn - an, count=24)
    return b.finish()


def soldier_pose(name, t):
    a = 2 * math.pi * t
    base = dict(hips=(0, 0, -.060), hips_turn=(8, 0, -14), spine=(8, 0, 2), chest=(9, 0, 6), neck=(4, 0, 0), head=(-30, 0, 8), handR=(-.255, -.185, .640), gripR=(.18, -1, .50), poleR=(-.8, .9, -.3),
                handL=(.215, -.190, .655), gripL=(-.2, -1, .2), poleL=(.9, .7, -.4), footR=(-.035, .085, 0), footL=(.035, -.090, 0), yawR=-34, yawL=8)
    if name == "stand":                                      # never quite still: he sways, and the head tips as if it listened
        sway, nod = math.sin(a), math.sin(2 * a + .6)
        return dict(base, hips=(.014 * sway, 0, -.060 - .010 * (1 - math.cos(a)) / 2), spine=(8, 2 * sway, 2), chest=(9 + 1.5 * nod, 3 * sway, 6 + 3 * sway), head=(-30 + 2 * nod, 9 * math.sin(a - .7), 8 + 12 * math.sin(a - .4)),
                    handR=(-.255, -.185 - .010 * sway, .640 + .014 * sway), gripR=(.18, -1, .50 + .10 * sway), handL=(.215 + .008 * nod, -.190, .655 + .016 * math.sin(a - .8)))
    if name == "walk":                                       # a loose, lurching run behind the sword
        from monster_models import step
        p, stride = dict(base), STRIDE["skeleton"]
        for s, off in (("R", 0), ("L", .5)):
            ahead, up = step(t + off, stride, .125, .50)
            u = (t + off) % 1
            p["foot" + s] = (SIDES[s] * -.010, -ahead - .02, up)
            # The heel lands first, the foot rolls over the toes and hangs while it swings.
            p["pitch" + s] = -16 * ramp(u, .90, 1.0) - 16 * (1 - ramp(u, 0, .07)) * (u < .5) + 46 * ramp(u, .34, .52) * (1 - ramp(u, .56, .86))
        swing, late = math.cos(a), math.cos(a - .55)
        p.update(hips=(.014 * math.sin(a), -.02, -.070 + .026 * math.cos(2 * a - 1.0)), hips_turn=(13, 3 * math.sin(a), 13 * swing), spine=(8, 0, -5 * swing), chest=(11, -3 * math.sin(a), -17 * late), neck=(2, 0, 3 * late),
                 head=(-34 + 3 * math.cos(2 * a - 1.6), 5 * math.sin(a - .8), 10 * late), handR=(-.250, -.150 + .125 * late, .665 + .045 * late), gripR=(.15, -1, .30 + .30 * late), handL=(.215, -.150 - .170 * late, .690 - .060 * late), gripL=(-.2, -1, .3 - .3 * late), yawR=-4, yawL=4)
        return p
    if name == "attack":
        back = dict(base, hips=(0, .030, -.070), hips_turn=(2, 0, -26), spine=(2, 0, -6), chest=(-2, -4, -20), head=(-4, 0, 34), handR=(-.250, .080, 1.040), gripR=(-.10, .70, .75), poleR=(-1, .2, .1), handL=(.175, -.285, .800), gripL=(-.1, -1, .4), footL=(.035, -.13, .0))
        top = dict(back, hips=(0, .005, -.055), chest=(-4, -2, -14), handR=(-.190, .010, 1.140), gripR=(.05, .62, .80))
        hit = dict(base, hips=(0, -.100, -.110), hips_turn=(16, 0, 16), spine=(8, 0, 6), chest=(16, 3, 20), head=(-22, 0, -22), handR=(-.050, -.410, .770), gripR=(.12, -1, -.06), poleR=(-1, .5, .0), handL=(.290, .020, .660), gripL=(.3, -.6, -.3), footL=(.035, -.235, 0), footR=(-.035, .100, .020), pitchR=26)
        low = dict(hit, hips=(0, -.105, -.125), chest=(20, 4, 32), handR=(.080, -.320, .540), gripR=(.62, -1, -.55))
        return keyed([(0, base), (.20, back), (.29, top), (.40, hit), (.52, low), (.66, low), (1, base)], t)
    return base


# ---------------------------------------------------------------- the shambling corpse

CORPSE = {M + "caucasian-male-old": .6, M + "caucasian-male-young": .4, M + "universal-male-old-averagemuscle-averageweight": 1.0, "head/head-oval": .6,
          "forehead/forehead-temple-decr": 1.0, "nose/nose-scale-horiz-decr": .6, "mouth/mouth-lowerlip-volume-decr": 1.0, "mouth/mouth-upperlip-volume-decr": 1.0, "neck/measure-neck-height-incr": .3}
for _s in "lr":
    for _n in ("cheek/%s-cheek-bones-incr", "cheek/%s-cheek-volume-decr", "cheek/%s-cheek-inner-decr", "eyes/%s-eye-bag-incr"):
        CORPSE[_n % _s] = 1.0
WOUND, WIDE = V([.050, -.075, .785]), .062                   # where his side is torn open, and how wide


def thinner(d, bones, much):
    """Draws the flesh of limbs in towards the bone. bones: (part, joint, joint)."""
    p, j = d["p"], d["j"]
    for name, a, c in bones:
        start, way = j[a], unit(j[c] - j[a])
        off = p - start
        p = p - much * part(d["w"], name)[:, None] * (off - np.outer(off @ way, way))
    d["p"] = p


def starved(d):
    """Weeks in the grave: hollow under the ribs, which show, thin limbs, a side torn open and a jaw that hangs."""
    from northborn import normals
    human.open_mouth(d, 19, 3)
    thinner(d, [(a + s, b + s, c + s) for s in "LR" for a, b, c in (("thigh", "hip", "knee"), ("shin", "knee", "ankle"))], .20)
    p, w = d["p"], d["w"]
    y0 = d["j"]["spine"][1] - .010
    trunk = part(w, "pelvis", "spine", "chest")
    x, y, z = p.T
    hollow = trunk * np.exp(-((z - .715) / .050) ** 2)
    p[:, 1] += hollow * .40 * np.maximum(y0 - y, 0)
    p[:, 0] *= 1 - .15 * hollow
    n = normals(p, d["f"])
    ribs = trunk * ramp(z, .735, .765) * (1 - ramp(z, .875, .905)) * ramp(np.abs(x), .010, .035)
    p -= n * (ribs * .0042 * (1 - np.cos(2 * np.pi * (z + .55 * y) / .0265)))[:, None]
    p -= n * (trunk * .030 * np.clip(1.25 * np.exp(-(np.linalg.norm(p - WOUND, axis=1) / WIDE) ** 4) - .1, 0, 1))[:, None]
    d["p"] = p


def rotten(p, w, c):
    """Dead skin: blotched, veined, black where the blood has sunk, with a hole in the side and hollow eyes."""
    x, y, z = p.T
    ex, ez, mz = c["ex"], c["ez"], c["mz"]
    head = part(w, "head") > .5
    face = head * (y < c["face_y"] + .060)
    spots = np.sin(x * 43 + 1) * np.sin(y * 51 + 2) + np.sin(z * 37 + 2 * np.sin(x * 23)) + .7 * np.sin(x * 97 + z * 83) * np.sin(y * 89)
    out = over(np.zeros((len(p), 4)), "#6f7561", np.full(len(p), .50))
    out = over(out, "#2c3226", .72 * ramp(spots, .2, 1.9))
    out = over(out, "#291716", .60 * ramp(-spots, .7, 1.9))
    veins = np.abs(np.sin(x * 130 + 3 * np.sin(z * 85)) * np.sin(z * 100 + 2 * np.sin(x * 90 + y * 70))) < .055
    out = over(out, "#14140f", .55 * veins)
    out = over(out, "#0f0e0b", .85 * ramp(part(w, "handL", "handR"), .1, 1) + .55 * ramp(-z, -.20, -.02))
    d = np.linalg.norm(p - WOUND, axis=1) / WIDE
    out = over(out, "#3a0d0a", .92 * np.exp(-((d - .95) / .28) ** 2))
    out = over(out, "#080303", .97 * (d < .86))
    out = over(out, "#1a0706", .70 * (np.abs(x - WOUND[0]) < .030) * ramp(-(z - WOUND[2]), .02, .05) * (1 - ramp(-(z - WOUND[2]), .09, .15)) * (y < .01))
    socket = face * np.exp(-(((np.abs(x) - ex) / .0165) ** 2 + ((z - ez + .001) / .0125) ** 2) ** 1.5)
    out = over(out, "#060504", .95 * socket)
    mouth = head * (np.abs(x) < .021) * (z < mz + .004) * (z > mz - .030) * (y > c["face_y"] + .0035) * (y < c["face_y"] + .055)
    out = over(out, "#080303", .97 * mouth)
    return over(out, "#250907", .75 * face * np.exp(-((x - .003) / .015) ** 2) * ramp(mz - z, .022, .030) * (1 - ramp(mz - z, .055, .085)))


def wrapped(b, c, bone, start, end, spots, mat, seed, thick=.0042):
    """Strips of linen wound around a limb, askew and not quite touching each other."""
    p, w, r = c["p"], c["w"], np.random.default_rng(seed)
    a, e = b.j[start], b.j[end]
    way = unit(e - a)
    near = p[part(w, bone) > .55]
    for t in spots:
        at = a + (e - a) * t
        slab = near[np.abs((near - at) @ way) < .010]
        radius = float(np.percentile(np.linalg.norm(np.cross(slab - at, way), axis=1), 80)) + .0035
        at = at + (slab.mean(0) - at) - way * ((slab.mean(0) - at) @ way)
        cm.ring(b, at, radius, radius, r.uniform(.017, .024), thick, mat, [bone], axis=way + r.normal(0, .16, 3), count=40, tone=r.uniform(.75, 1.1))


def ribbon(b, root, way, long, wide, mat, bone, seed, across=(1, 0, 0), loose=2.2, wave=.004):
    """A torn strip of cloth that is fast at one end and trails from a limb."""
    root, way, across = V(root, float), unit(way), unit(across)

    def fn(u, v):
        return tuple(root[i] + across[i] * (u - .5) * wide * (1 - .25 * v) + way[i] * long * v for i in range(3))
    look = lambda u, v, left=None: (over(np.zeros((len(u), 4)), "#15110d", .75 * ramp(v + .2 * ripple(u, seed, 4), .3, 1.1)), .9 + .2 * ripple(v, seed + 1, 5, 2, 9))
    b.cloth(fn, 4, 10, (16, 60), mat, [bone], lambda v: loose * long * v ** 1.05, [], look=look, hem=ragged(seed + 2, .25, 4), folds=lambda u, v: wave * np.sin(v * 15 + seed) * v)


def around(b, angle, z):
    """The point on the trunk's skin in this direction, in degrees from the front towards the left."""
    mid = b.torso_tree[1]
    near = mid[np.abs(mid[:, 2] - z) < .014]
    centre = V([0, (near[:, 1].min() + near[:, 1].max()) / 2])
    way = V([math.sin(math.radians(angle)), -math.cos(math.radians(angle))])
    off = near[:, :2] - centre
    close = np.argsort(-(off @ way) / np.maximum(np.linalg.norm(off, axis=1), 1e-9))[:5]
    return V([*(centre + way * (off[close] @ way).mean()), z])


def tails(b, top, bottom, flare, mat, look, hem, open_=0.0, seed=3, folds=.011, waves=8, fine=(230, 120), loose=.34):
    """The lower part of a shirt. It starts on the body's own outline, and stands open at the front by this many degrees."""
    angles = np.linspace(0, 360, 37)
    edge = np.stack([around(b, a, top) for a in angles])
    edge = (edge + np.roll(edge[:-1], 1, 0)[[*range(36), 0]] + np.roll(edge[:-1], -1, 0)[[*range(36), 0]]) / 3

    def fn(u, v):
        a = open_ / 2 + u * (360 - open_)
        x, y = (np.interp(a, angles, edge[:, i]) for i in (0, 1))
        far = .012 + flare * v ** .85
        return x + np.sin(np.radians(a)) * far, y - np.cos(np.radians(a)) * far, top + (bottom - top) * v

    def ridges(u, v):
        return folds * ramp(v, 0, .5) * (.75 * np.sin(2 * np.pi * waves * u + 1.3 * ripple(u, seed, 3, 1, 3)) + .5 * ripple(u, seed + 5, 5, 8, 20))
    b.cloth(fn, 30, 12, fine, mat, ["pelvis"], lambda v: loose * v ** 1.1, cm.legs_in_the_way(b, .006), look=look, folds=ridges, hem=hem)


def corpse(coarse=1.0):
    b, c = person(CORPSE, 1.14, "skin_rot", 41, paint=rotten, change=starved, fingers=CLAW, arms=.80, hands=1.12)
    materials()
    b.coarse = coarse
    j, p, f, w = b.j, c["p"], c["f"], c["w"]
    ex, ez, mz, face_y, ear_y = c["ex"], c["ez"], c["mz"], c["face_y"], c["ear_y"]
    for k in (1, -1):                                        # clouded eyes, one of them sunk
        b.ball((k * ex, face_y + .0165 + .002 * (k > 0), ez - .0005), .0056, "eye", ["head"], n=10, paint="#a5a27c" if k < 0 else "#4b4a38")
    for z, count, down in ((mz - .0015, 7, 1), (mz - .0195, 6, -1)):     # teeth, with gaps
        for i in range(count):
            x = (i - (count - 1) / 2) * .0044 + (.0012 if down < 0 else 0)
            if (i, down) not in ((2, 1), (4, -1)):
                b.ball((x, face_y + .0062 + 9 * x * x + (.005 if down < 0 else 0), z), (.0019, .0019, .0036), "bones", ["head"], n=6, paint="#8d8058")
    # His ribs lie bare in the wound.
    for i in range(4):
        line = [around(b, a, WOUND[2] + .040 - .0245 * i - .010 * math.cos(math.radians(a * 1.6)) + .0004 * (70 - a)) for a in np.linspace(-14, 80, 14)]
        line = [q + (q - V([0, .01, q[2]])) * (.10 if np.linalg.norm(q - WOUND) < WIDE * .95 else -.06) for q in line]
        b.band_round(line, .0058, "bones", ["chest", "spine"], sides=8, paint="#a8976c")
    # Breeches: one leg goes into a boot, the other is torn off below the knee, over a bare foot.
    hi = j["pelvis"][2] + .060

    def breeches(m, mw):
        torn = .245 + .050 * np.sin(np.arctan2(m[:, 1] - j["kneeR"][1], m[:, 0] - j["kneeR"][0]) * 3 + 1) + .022 * np.sin(m[:, 0] * 310 + m[:, 1] * 170)
        legs = part(mw, "pelvis", "spine", "thighL", "thighR", "shinL", "shinR") > .6
        return legs & (m[:, 2] < hi) & np.where(m[:, 0] > 0, m[:, 2] > .16, m[:, 2] > torn)
    shell(b, c["body"], breeches, .009, "breeches", smooth=3, tone=.95)
    shell(b, c["body"], lambda m, mw: (m[:, 2] < .215) & (part(mw, "shinL", "footL") > .5), .012, "north_hide", smooth=5, tone=.8)
    kn, an = j["kneeL"], j["ankleL"]
    for t in (.20, .42):
        cm.ring(b, an + (kn - an) * t + [0, .004, 0], .036, .040, .012, .006, "north_leather", ["shinL"])
    # The shirt he was buried in, torn open over the wound and stained by it.
    gone = lambda m: (np.linalg.norm((m - WOUND) * [1, .8, .72], axis=1) < WIDE * 1.30 + .012 * np.sin(m[:, 2] * 190) + .010 * np.sin(m[:, 0] * 260)) \
        | ((m[:, 1] < .01) & (np.abs(m[:, 0] - .035) < .050 + .010 * np.sin(m[:, 2] * 230)) & (m[:, 2] < WOUND[2])) \
        | (np.linalg.norm((m - [-.10, .05, .86]) * [1, .7, 1], axis=1) < .030 + .008 * np.sin(m[:, 2] * 210)) \
        | ((np.abs(m[:, 0] + .012) < .016 * ramp(m[:, 2], .80, .93) + .004 * np.sin(m[:, 2] * 240)) & (m[:, 1] < 0) & (m[:, 2] > .80))

    def stains(q):
        d = np.linalg.norm(q - WOUND, axis=1)
        out = over(np.zeros((len(q), 4)), "#1a130d", .75 * ramp(np.sin(q[:, 0] * 29) * np.sin(q[:, 2] * 23 + 1) + np.sin(q[:, 1] * 31 + q[:, 2] * 17), .1, 1.7))
        return over(out, "#230a07", .90 * np.exp(-((d - .060) / .040) ** 2) + .70 * (q[:, 1] < .02) * np.exp(-((q[:, 0] - .07) / .030) ** 2) * ramp(.79 - q[:, 2], 0, .05))
    shirt(b, c, "shroud", to=.70, loose=.011, torn=gone, paint=stains)

    def stained(u, v, left=None):
        paint, tone = filthy(14, "#15110d", .35)(u, v)
        return over(paint, "#230a07", .85 * np.exp(-((u - .13) / .05) ** 2) * ramp(v, -.2, .2) * (1 - ramp(v, .5, .9))), tone
    tails(b, .700, .385, .050, "shroud", stained, ragged(114, .58, 15), open_=34)
    line = [around(b, a, .690 - .010 * math.cos(math.radians(a + 35))) for a in range(8, 369, 15)]
    line = [q + unit((q - [0, .012, q[2]]) * [1, 1, 0]) * .018 for q in line]
    b.braid(line, .0062, "rope", ["pelvis", "spine"])
    b.braid([line[0] + [.003 * math.sin(i), -.004, -.012 * i] for i in range(10)], .0052, "rope", ["pelvis"])
    for s in "LR":
        cm.sleeve(b, s, .10, .98 if s == "R" else 1.26, .046, .056, "shroud", filthy(16 + (s == "L"), "#15110d", .35), hem=ragged(103 + (s == "L"), .55, 8), loose=.09, folds=.0018, droop=.03, grow=.004)
    # Grave linen is still wound around him in places, and trails.
    wrapped(b, c, "farmL", "elbowL", "wristL", (.44, .56, .69, .82, .95), "linen_old", 1)
    wrapped(b, c, "farmR", "elbowR", "wristR", (.70, .84, .97), "linen_old", 2)
    wrapped(b, c, "shinR", "kneeR", "ankleR", (.52, .64, .77, .90), "linen_old", 3)
    ribbon(b, j["wristL"] + [.020, .008, .010], (.15, .25, -1), .250, .022, "linen_old", "farmL", 51, across=(.2, 1, 0), wave=.012)
    # What hair is left.
    x, y, z = p[f].mean(1).T
    patch = (part(w[f].mean(1), "head") > .7) & (z > ez + .004) & (y > ear_y - .034) & (np.sin(x * 88 + y * 60) + .7 * np.sin(y * 103 + 2) > -.25)
    q, n = b.sample(p, f[patch][:, [0, 1, 2]], 620)
    b.strands(b.grow(q, n * .6 + [0, .1, -.5], .105 * b.r.uniform(.4, 1.25, len(q)), (0, -.05, -1), .32, 9, .15), .0011, "hair", ["head", "neck"], paint="#14130f", soft=.04)
    return b.finish()


def corpse_pose(name, t):
    a = 2 * math.pi * t
    base = dict(hips=(.014, 0, -.034), hips_turn=(5, 4, 6), spine=(5, 2, -4), chest=(9, 6, -6), neck=(7, 4, 0), head=(-36, 14, 8), handR=(-.205, -.235, .600), handL=(.235, -.125, .470), poleR=(-.9, .7, -.5), poleL=(.9, .8, -.3),
                gripR=(.3, -1, -.5), gripL=(-.1, -.6, -1), footR=(-.018, .050, 0), footL=(.016, -.060, 0), yawR=-34, yawL=10)
    if name == "stand":                                      # he sways on his good leg, and the head rolls after
        sway, late = math.sin(a), math.sin(a - .9)
        jerk = math.exp(-((t - .62) / .045) ** 2)
        return dict(base, hips=(.014 + .020 * sway, .004 * math.cos(a), -.034 - .007 * math.cos(2 * a)), hips_turn=(5, 4 + 3 * sway, 6), spine=(5 + 1.5 * math.cos(a), 2 - 2 * sway, -4), chest=(9 + 2 * math.cos(a), 6 - 4 * late, -6 + 4 * late),
                    neck=(7 + 3 * late, 4, 0), head=(-36 + 4 * math.cos(a - .9) - 9 * jerk, 14 + 7 * late - 13 * jerk, 8 + 6 * sway + 9 * jerk), handR=(-.205 - .010 * late, -.235 - .016 * late, .600 + .018 * late + .020 * jerk), handL=(.235 + .012 * late, -.125 - .022 * late, .470 + .004 * late))
    if name == "walk":                                       # the left leg carries him, the right one is dragged after
        from monster_models import step
        p, stride = dict(base), STRIDE["shambler"]
        for s, off, lift, planted in (("L", 0, .075, .66), ("R", .45, .014, .52)):
            ahead, up = step(t + off, stride, lift, planted)
            reach = stride * planted / 2
            p["foot" + s] = (SIDES[s] * .012, -ahead + (.030 if s == "R" else -.030), up)
            p["pitch" + s] = (34 if s == "L" else 46) * max(0, -ahead / reach) ** 1.5 + (150 * up if s == "L" else 0) - (14 * max(0, ahead / reach) ** 3 if s == "L" else 0)
        fall, late = math.cos(a + .25), math.cos(a - .65)    # he falls onto the left foot and hauls himself over it
        p.update(hips=(.026 * math.sin(a + .5), -.012 * math.cos(2 * a), -.058 - .020 * fall), hips_turn=(8 + 3 * fall, 6 * math.sin(a + .4), 12 * fall), spine=(7, -2 * math.sin(a), -5 * fall), chest=(12 + 4 * late, 7 - 7 * math.sin(a), -12 * late),
                 neck=(5 + 4 * late, 4, 0), head=(-40 + 7 * math.cos(a - 1.3), 13 + 9 * math.sin(a - .9), 6 + 5 * late), handR=(-.165, -.330 + .030 * late, .800 + .034 * math.sin(a - .5)), handL=(.205, -.185 - .110 * late, .575 - .020 * late),
                 gripR=(.2, -1, -.25 + .25 * math.sin(a - .9)), gripL=(-.1, -1, -.9 + .3 * late), yawR=-38, yawL=6)
        return p
    if name == "attack":                                     # both arms go up and he throws his whole weight behind them
        gather = dict(base, hips=(.010, .030, -.060), hips_turn=(2, 2, 2), spine=(4, 0, 0), chest=(2, 2, 0), head=(-10, 10, 2), handR=(-.225, -.105, .800), handL=(.235, -.085, .760), gripR=(.1, -.6, .8), gripL=(-.1, -.6, .8))
        up = dict(base, hips=(0, .050, -.022), hips_turn=(-7, 0, 0), spine=(-5, 0, 0), chest=(-15, 0, 0), neck=(2, 0, 0), head=(-4, 6, 0), handR=(-.185, -.075, 1.175), handL=(.190, -.055, 1.140), poleR=(-1, .1, .1), poleL=(1, .1, .1), gripR=(.1, -.3, 1), gripL=(-.1, -.3, 1), footL=(.016, -.080, 0))
        hit = dict(base, hips=(0, -.125, -.105), hips_turn=(22, 0, 0), spine=(9, 0, 0), chest=(22, 2, 0), neck=(-2, 0, 0), head=(-32, 4, 0), handR=(-.095, -.520, .770), handL=(.105, -.515, .735), poleR=(-1, .5, -.1), poleL=(1, .5, -.1), gripR=(.1, -1, -.55), gripL=(-.1, -1, -.55),
                   footL=(.016, -.215, 0), footR=(-.018, .090, .012), pitchR=24)
        low = dict(hit, hips=(0, -.130, -.125), chest=(28, 2, 2), head=(-28, 8, 0), handR=(-.110, -.430, .470), handL=(.125, -.420, .440), gripR=(.1, -.8, -1), gripL=(-.1, -.8, -1))
        return keyed([(0, base), (.14, gather), (.30, up), (.40, hit), (.55, low), (.68, low), (1, base)], t)
    # The blow throws him back. The legs give way and he falls on his back, arms wide.
    reel = dict(base, hips=(0, .075, -.040), hips_turn=(-16, 2, 8), spine=(-10, 0, 0), chest=(-20, 0, 8), neck=(-6, 0, 0), head=(-24, 10, 0), handR=(-.300, -.260, .900), handL=(.315, -.235, .860), gripR=(-.2, -1, .3), gripL=(.2, -1, .3), footR=(-.018, .070, 0), footL=(.016, -.050, .020))
    sink = dict(base, hips=(.010, .200, -.330), hips_turn=(-38, 2, 10), spine=(-4, 0, 0), chest=(-8, 0, 6), neck=(8, 0, 0), head=(6, 6, 0), handR=(-.400, -.040, .640), handL=(.400, .020, .600), gripR=(-.6, -.6, .5), gripL=(.6, -.6, .5), footR=(-.040, .010, .010), footL=(.040, -.100, .010), pitchR=-10, pitchL=-14)
    flat = dict(base, hips=(.010, .300, -.530), hips_turn=(-86, 0, 12), spine=(0, 0, 0), chest=(0, 0, 4), neck=(4, 0, 0), head=(4, 0, 38), handR=(-.400, .420, .045), handL=(.370, .640, .050), poleR=(-1, .2, .25), poleL=(1, -.2, .25), gripR=(-1, -.1, 0), gripL=(.8, .8, 0),
                footR=(-.060, -.030, .005), footL=(.060, -.190, .010), pitchR=-62, pitchL=-66, yawR=-34, yawL=30)
    bounce = dict(flat, hips=(.010, .296, -.515), chest=(6, 0, 4), head=(14, 0, 36), handR=(-.400, .410, .075), handL=(.370, .630, .085))
    return keyed([(0, base), (.16, reel), (.46, sink), (.72, flat), (.82, bounce), (.92, flat), (1, flat)], t)


# ---------------------------------------------------------------- the ghost

GHOST = {M + "caucasian-male-old": 1.0, M + "universal-male-old-averagemuscle-averageweight": 1.0, "head/head-oval": 1.0, "forehead/forehead-temple-decr": 1.0, "nose/nose-scale-horiz-decr": 1.0,
         "mouth/mouth-lowerlip-volume-decr": 1.0, "mouth/mouth-upperlip-volume-decr": 1.0, "mouth/mouth-angles-down": .6, "chin/chin-width-decr": .6, "neck/measure-neck-height-incr": .6}
for _s in "lr":
    for _n in ("cheek/%s-cheek-bones-incr", "cheek/%s-cheek-volume-decr", "cheek/%s-cheek-inner-decr", "eyes/%s-eye-bag-incr"):
        GHOST[_n % _s] = 1.0


def wailing(d):
    """A jaw that hangs much further than it should, and fingers that have grown long."""
    human.open_mouth(d, 31)
    p, w, j = d["p"], d["w"], d["j"]
    jaw = human.jaw_bones()
    p[:, 2] -= .016 * jaw
    for s in "LR":                                           # the further from the knuckles, the more a finger is drawn out
        wrist, palm = j["wrist" + s], j["palm" + s]
        way = unit(palm - wrist)
        far = (p - wrist) @ way
        p += np.outer(.55 * part(w, "hand" + s) * np.maximum(far - .055, 0), way)


def drained(p, w, c):
    """A face with nothing in it: black sockets and a black, open mouth."""
    x, y, z = p.T
    ex, ez, mz = c["ex"], c["ez"], c["mz"]
    head = part(w, "head") > .5
    face = head * (y < c["face_y"] + .060)
    out = over(np.zeros((len(p), 4)), "#8f9a9c", np.full(len(p), .55))
    out = over(out, "#1c2326", .85 * face * np.exp(-(((np.abs(x) - ex) / .0235) ** 2 + ((z - ez + .003) / .0200) ** 2) ** 1.4))
    out = over(out, "#020303", .98 * face * np.exp(-(((np.abs(x) - ex) / .0165) ** 2 + ((z - ez + .002) / .0140) ** 2) ** 2))
    mouth = head * (np.abs(x) < .024) * (z < mz + .005) * (z > mz - .060) * (y > c["face_y"] + .0030) * (y < c["face_y"] + .058)
    out = over(out, "#020303", .98 * mouth)
    lines = face * np.exp(-((np.abs(x) - ex * .95 - .0025 * np.sin(z * 200)) / .0042) ** 2) * (z < ez - .010) * (z > mz - .02)
    return over(out, "#12181a", .55 * lines + .45 * ramp(part(w, "handL", "handR"), .4, 1))


def ghost(coarse=1.0):
    b, c = person(GHOST, 1.17, "skin_ghost", 61, paint=drained, change=wailing, fingers=CLAW, arms=.64, hands=1.16)
    materials()
    b.coarse = coarse
    j, p, f, w = b.j, c["p"], c["f"], c["w"]
    ex, ez, mz, face_y, ear_y = c["ex"], c["ez"], c["mz"], c["face_y"], c["ear_y"]
    body = b.parts[0]                                        # there is nothing under the gown
    seen = (p[f].mean(1)[:, 2] > .78) | (part(w[f].mean(1), "farmL", "farmR", "handL", "handR") > .4)
    body["f"], body["uv"] = body["f"][seen], body["uv"][seen]
    for k in (1, -1):                                        # two cold lights deep in the sockets
        b.ball((k * ex, face_y + .0185, ez - .001), .0046, "eye", ["head"], n=8, paint="#e9fbff")
    shirt(b, c, "gauze", to=.9, loose=.009)
    gown = lambda top, low, wide, mat, seed, much, loose: b.cloth(
        lambda u, v: (np.sin(u * 2 * np.pi) * (.120 - .008 * ramp(v, 0, .2) + wide * np.sin(np.minimum(v * 1.15, 1) * np.pi) - .030 * v ** 2), -np.cos(u * 2 * np.pi) * (.094 - .002 * ramp(v, 0, .2) + wide * np.sin(np.minimum(v * 1.15, 1) * np.pi) - .024 * v ** 2) + .012, top + (low - top) * v),
        30, 20, (270, 190), mat, ["chest", "spine", "pelvis"], lambda v: loose * v ** 1.15 + .004, [("pelvis", V([-.03, 0, .62]), V([.03, 0, .62]), .082), ("chest", V([-.05, .01, .84]), V([.05, .01, .84]), .088), ("spine", V([-.03, .005, .72]), V([.03, .005, .72]), .080)], wrap=True,
        look=filthy(seed, "#2a3438", .30), hem=ragged(seed + 1, much, 13),
        folds=lambda u, v: .014 * ramp(v, .05, .5) * (.75 * np.sin(2 * np.pi * 9 * u + 1.6 * ripple(u, seed + 2, 3, 1, 3)) + .5 * ripple(u, seed + 3, 5, 8, 20)))
    gown(.900, -.20, .052, "gauze", 141, .60, .52)
    gown(.800, -.06, .026, "gauze_dark", 151, .50, .40)
    for s in "LR":
        cm.sleeve(b, s, -.08, 1.72, .046, .070, "gauze", filthy(161 + (s == "L"), "#2a3438", .45), hem=ragged(171 + (s == "L"), .60, 9), loose=.26, folds=.005, droop=.125, grow=.004, fine=(120, 130))
    sx, top = abs(j["shoulderL"][0]), j["shoulderL"][2]
    cm.collar(b, top + .070, top - .175, "gauze", lambda u, v: filthy(181, "#2a3438", .3)(u, v), wide=1.0, neck=(.060, .062), out=(sx + .060, .122), folds=.008, waves=8, drop=1.5, hem=lambda u: np.clip(ragged(182, .46, 15)(u), .74, 1), fine=(250, 90))
    hood(b, c, "gauze", room=.019, seed=3, past=.040, joined=False, look=lambda u, v, left=None: (over(np.zeros((len(u), 4)), "#2a3438", .6 * ramp(ripple(u, 7, 5, 2, 9) + ripple(v, 8, 4, 2, 6), .2, 1.6)), 1.0 - .3 * ramp(-v, -.10, 0)))
    for k, back, long, seed in ((1, .060, .52, 191), (-1, .075, .60, 193), (.35, .105, .68, 195), (-.45, .100, .44, 197)):   # rags that trail from the shoulders and the back
        ribbon(b, (k * (sx - .020 if abs(k) == 1 else .12), back, top - .035), (k * .1, .25, -1), long, .052, "gauze", "chest", seed, across=(.5, k, 0) if abs(k) == 1 else (1, 0, 0), loose=1.6, wave=.024)
    for s in "LR":
        ribbon(b, j["wrist" + s] + [0, .014, .020], (0, .3, -1), .25, .022, "gauze", "farm" + s, 201 + (s == "L"), across=(.3, 1, 0), wave=.012)
    # Thin hair hangs out of the hood on both sides of the face.
    x, y, z = p[f].mean(1).T
    temple = (part(w[f].mean(1), "head") > .7) & (z > ez - .012) & (z < ez + .034) & (np.abs(x) > ex * 1.35) & (y > face_y + .020) & (y < ear_y)
    q, n = b.sample(p, f[temple][:, [0, 1, 2]], 420)
    b.strands(b.grow(q, n * .4 + [0, -.25, -.6], .24 * b.r.uniform(.5, 1.1, len(q)), (0, -.06, -1), .3, 14, .2), .0012, "hair", ["head", "neck", "chest"], paint="#9aa6a8", soft=.05)
    return b.finish()


def ghost_pose(name, t):
    a = 2 * math.pi * t
    high = .115
    base = dict(hips=(0, 0, high), hips_turn=(7, 0, 0), spine=(4, 0, 0), chest=(5, 0, 0), neck=(5, 0, 0), head=(-20, 0, 0), handR=(-.250, -.215, .800 + high), handL=(.250, -.175, .700 + high), poleR=(-1, .5, -.5), poleL=(1, .5, -.5),
                gripR=(.3, -.8, .5), gripL=(-.3, -.9, .1), footR=(0, .14, .14), footL=(0, .14, .14))
    if name == "stand":                                      # it hangs in the air, rising and sinking, and looks for something
        s, late = math.sin(a), math.sin(a - .9)
        return dict(base, hips=(.018 * math.cos(a), .010 * s, high + .026 * s), hips_turn=(7 + 2 * late, 3 * math.cos(a), 0), chest=(5 + 2 * late, 2 * math.cos(a - .6), 5 * math.cos(a - .8)), head=(-20 + 5 * late, 7 * math.sin(a + 1.9), 17 * math.cos(a - 1.3)),
                    handR=(-.250 - .020 * late, -.215 - .020 * s, .800 + high + .040 * late), handL=(.250 + .016 * s, -.175 - .024 * late, .700 + high + .034 * s), gripR=(.3, -.8, .5 + .35 * s), gripL=(-.3, -.9, .1 - .35 * late))
    if name == "walk":                                       # it leans into its flight with both hands out, the rags streaming behind
        s, late = math.sin(a), math.sin(a - .9)
        return dict(base, hips=(.016 * math.cos(a), 0, high + .020 * s), hips_turn=(21 + 2 * late, 4 * math.cos(a), 2 * s), spine=(5, 0, 0), chest=(4, 3 * math.cos(a - .7), 7 * math.cos(a - .7)), neck=(0, 0, 0), head=(-33 + 3 * late, 4 * math.sin(a + 1), -4 * math.cos(a - .7)),
                    handR=(-.160 - .016 * late, -.440 - .030 * s, .860 + .030 * late), handL=(.175 + .016 * s, -.400 + .034 * s, .775 - .034 * late), gripR=(.15, -1, .20 + .3 * late), gripL=(-.15, -1, -.05 - .3 * s), footR=(0, .30, .22), footL=(0, .30, .22))
    if name == "attack":                                     # it rears up, arms wide, and falls upon its prey
        rear = dict(base, hips=(0, .085, high + .085), hips_turn=(-9, 0, 0), spine=(-6, 0, 0), chest=(-13, 0, 0), neck=(-2, 0, 0), head=(-10, 0, 0), handR=(-.350, -.070, 1.300), handL=(.350, -.070, 1.280), poleR=(-1, .1, -.1), poleL=(1, .1, -.1), gripR=(-.25, -.45, 1), gripL=(.25, -.45, 1))
        hang = dict(rear, hips=(0, .095, high + .098), handR=(-.335, -.040, 1.330), handL=(.335, -.040, 1.310))
        fall = dict(base, hips=(0, -.215, high - .035), hips_turn=(36, 0, 0), spine=(8, 0, 0), chest=(11, 0, 0), neck=(-4, 0, 0), head=(-44, 0, 0), handR=(-.075, -.680, .800), handL=(.080, -.675, .765), gripR=(.15, -1, -.45), gripL=(-.15, -1, -.45), footR=(0, .32, .26), footL=(0, .32, .26))
        rake = dict(fall, hips=(0, -.200, high - .050), handR=(.030, -.560, .560), handL=(-.020, -.550, .530), gripR=(.4, -.8, -1), gripL=(-.4, -.8, -1), chest=(17, 0, 0))
        return keyed([(0, base), (.22, rear), (.30, hang), (.40, fall), (.54, rake), (.66, rake), (1, base)], t)
    # It is torn upwards, the face to the sky, and comes apart (spectral).
    bent = dict(base, hips=(0, .060, high + .010), hips_turn=(-10, 0, 6), spine=(-6, 0, 0), chest=(-14, 0, 8), head=(-18, 8, 0), handR=(-.330, -.160, .980), handL=(.330, -.120, .940), gripR=(-.4, -.8, .6), gripL=(.4, -.8, .6))
    torn = dict(base, hips=(0, .090, high + .110), hips_turn=(-20, 0, 10), spine=(-9, 0, 0), chest=(-22, 0, 10), neck=(-8, 0, 0), head=(-34, 6, 0), handR=(-.420, .050, 1.230), handL=(.420, .070, 1.190), gripR=(-.8, .2, .7), gripL=(.8, .2, .7))
    return keyed([(0, base), (.18, bent), (.55, torn), (1, dict(torn, hips=(0, .100, high + .230), handR=(-.400, .080, 1.420), handL=(.400, .100, 1.380)))], t)


def spectral(colour, top, x, high, sheet, t):
    """Turns a finished picture of the ghost into something cold that light falls through: it is densest where it is
    bright, glows a little, and is gone towards the ground. Dying, it comes apart from below and blows away upwards.
    x and high are in the game's pixels, seen from the feet."""
    from scipy.ndimage import gaussian_filter, map_coordinates
    from make_camp_art import noise2
    h, w = top.shape
    fine = h / (high.max() - high.min())
    smoke = noise2(512, 90, 5)
    grain = lambda scale, up=0.0: map_coordinates(smoke, [((high - up) * scale) % 511, (x * scale + 200) % 511], order=1, mode="wrap")
    if sheet == "die" and t > 0:                             # what is loose is carried up, in streaks
        loose = np.clip(grain(.30) * .5 + .5, 0, 1) * 62 * t ** 1.5 * fine
        at = np.mgrid[0:h, 0:w].astype(float)
        move = [at[0] + loose, at[1] + np.sin(high / 14 + 2 * grain(.2)) * 7 * t ** 1.5 * fine]
        soft = (3.2 * t * fine, 1.4 * t * fine)
        top = gaussian_filter(map_coordinates(top, move, order=1), soft)
        colour = np.stack([gaussian_filter(map_coordinates(colour[..., i], move, order=1), soft) for i in range(3)], -1)
    light = np.clip(colour.mean(-1) / 255, 0, 1)
    bright = np.clip(light * 1.55 - .06, 0, 1) ** 1.15
    tone = (V([10, 20, 28]) + (V([178, 214, 222]) - [10, 20, 28]) * bright[..., None])
    ends = np.clip((high - 2) / 62, 0, 1) ** .9
    solid = top * (.40 + .52 * bright) * ends
    if sheet == "die":
        solid = solid * np.clip((grain(.45) * .42 + grain(1.3) * .16 + 1.30 - 2.05 * t + .25 * (high / 150)) * 1.7, 0, 1)
    glow = gaussian_filter(solid * (.30 + .70 * bright), 5.0 * fine) * .42
    alpha = solid + glow * (1 - solid)
    tone = (tone * solid[..., None] + V([104, 158, 178]) * (glow * (1 - solid))[..., None]) / np.maximum(alpha, 1e-4)[..., None]
    return tone, alpha, .20 * (1 - (t if sheet == "die" else 0))


# Tiles covered by one cycle of the walk, and seconds each movement takes in the game.
STRIDE = {"priest": 1.20, "skeleton": 1.45, "shambler": .95, "ghost": 2.4}
SECONDS = {"priest": {"stand": 3.4, "walk": .64, "attack": 1.67, "die": .9}, "skeleton": {"stand": 2.8, "walk": .77, "attack": 1.67, "die": .9},
           "shambler": {"stand": 3.6, "walk": .97, "attack": 2.38, "die": .9}, "ghost": {"stand": 4.2, "walk": 1.5, "attack": 2.0, "die": .9}}


def wind(who, name, t):
    """What blows against the cloth. In a walk it is the air that is walked through, and the ghost is never in still air."""
    if who == "ghost":
        a = 2 * math.pi * t
        calm = V([.40 * math.sin(a), .12 + .30 * math.cos(a), .08 * math.sin(2 * a)])
        return {"stand": calm, "walk": V([.22 * math.sin(a), 2.1, .15 + .25 * math.cos(a)]), "die": V([.3 * math.sin(a), .5, 2.6 * t])}.get(name, calm * .5)
    return V([0, .55, 0]) if name == "walk" else V([0, 0, 0])


MONSTERS = {"priest": (priest, priest_pose), "skeleton": (soldier, soldier_pose), "shambler": (corpse, corpse_pose), "ghost": (ghost, ghost_pose)}
