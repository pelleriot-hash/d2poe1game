"""The detailed monsters: the Corrupted Priest and the skeleton warrior, with their movements.

The priest is a real human body (human.py) in photographed cloth and metal, like the people of the camp.
The skeleton is sculpted bone in what is left of a soldier's gear. make_monsters.py renders them.
Units and poses are those of character_rig.py.
"""
import math
import numpy as np
import class_models as cm
from character_parts import PICTURES, Builder, linear, ragged, ramp, ripple
from character_rig import SIDES, keyed, unit
from class_models import over
from northborn import M, part, pictures, tinted, waist
from townsfolk import boots, cloth, person, shirt

V = np.array
GOLD = "#7e6435"


def metal(colour, rough, shine, dirt):
    return dict(colour="Metal046B.jpg", size=.13, tint=tinted("Metal046B.jpg", colour), rough=rough, metal=shine, dirt=dirt)


def materials():
    pictures()
    PICTURES.update(
        crimson=cloth("#43161a"), alb=cloth("#6e6759"), cassock=cloth("#201e20"), rags=cloth("#3b342c"), cloak=cloth("#2b2a2e"),
        old_gold=metal("#7d6231", .46, .65, (.3, 1.2)), rust=metal("#54402f", .66, .45, (.3, 1.3)), iron_old=metal("#565350", .55, .6, (.28, 1.25)),
        mail=dict(colour="Fabric030.jpg", height="Fabric030_h.jpg", size=.070, tint=tinted("Fabric030.jpg", "#57514a"), rough=.5, metal=.5, dirt=(.25, 1.25)),
        bones=dict(colour="Leather026.jpg", height="Leather026_h.jpg", size=.085, tint=tinted("Leather026.jpg", "#998c70"), rough=.68, dirt=(.36, 1.12)),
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
        from monster_models import walking
        p = dict(base, **walking(t, .80, .070, .004))      # the robe hides how short his steps are
        swing = math.cos(a)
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


# Tiles covered by one cycle of the walk, and seconds each movement takes in the game.
STRIDE = {"priest": 1.20, "skeleton": 1.45}
SECONDS = {"priest": {"stand": 3.4, "walk": .64, "attack": 1.67, "die": .9}, "skeleton": {"stand": 2.8, "walk": .77, "attack": 1.67, "die": .9}}
MONSTERS = {"priest": (priest, priest_pose), "skeleton": (soldier, soldier_pose)}
