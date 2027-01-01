"""The first monsters, the undead: a shambling corpse, a skeleton and a ghost, with their movements.

Each model function returns a finished Builder, and each pose function gives the pose at a time from 0 to 1.
See character_rig.py for the units and character_parts.py for the tools. make_monsters.py renders them.
"""
import math
import numpy as np
from character_parts import Builder, ragged, ramp, ripple
from character_rig import BONES, INDEX, SIDES, bake, keyed, solve, unit
from class_models import (FACE, HEAD, TORSO, arm, belt, collar, face, hand, hood, leg, over, plain, ring, scalp,
                          skirt, sleeve, torso)
from clay import Clay, resample, rotation

V = np.array
BONE, OLD_BONE = "#8c8268", "#574e3c"


# ---------------------------------------------------------------- bones

def stained(seed, dark="#2c241a", much=.55, base=BONE):
    """Old bone, with earth in the hollows and in spots."""
    def paint(p):
        spots = np.sin(p[:, 0] * 71 + seed) * np.sin(p[:, 1] * 63 + 2) + np.sin(p[:, 2] * 47 + seed * 2)
        return over(over(np.zeros((len(p), 4)), base, np.ones(len(p))), dark, much * ramp(spots, -.2, 1.5))
    return paint


def bone_stick(b, a, c, thick, bones, knob=1.7, seed=1):
    """A long bone with a thick end on both sides."""
    a, c = V(a, float), V(c, float)
    side = unit(np.cross(c - a, [0, 1.0, .1])) * thick * .55
    b.limbs([(a, c, thick, thick * .92), (a - side, a + side, thick * knob * .8, thick * knob * .8),
             (c - side, c + side, thick * knob * .7, thick * knob * .7)], "bone", bones, .0042, .012, paint=stained(seed))


def skull(b, eyes=None, jaw=1.0):
    step = .018 * (1 + (b.coarse - 1) * .5)
    c = Clay(step, (-4 * step, -.62, -.66), (.48, .60, .60))
    c.blob((0, .07, .17), (.345, .42, .33), k=.04)
    c.blob((0, -.20, .00), (.23, .20, .22), k=.10)
    c.limb((.03, -.385, .125), (.225, -.30, .125), .042, .036, .03)
    c.blob((.205, -.265, -.085), (.085, .10, .045), (0, -15, 0), k=.03)
    c.blob((0, -.31, -.20), (.125, .095, .075), k=.05)
    c.blob((.135, -.42, .015), (.090, .15, .085), k=.02, cut=True)
    c.blob((0, -.44, -.105), (.045, .10, .065), k=.015, cut=True)
    c.blob((.37, -.16, .02), (.05, .14, .11), k=.04, cut=True)
    low = -.345 - .07 * jaw
    c.limb((.225, .02, -.16), (.205, -.03, low + .06), .034, .036, .02)
    c.limb((.205, -.03, low + .06), (.075, -.31, low), .036, .042, .02)
    c.limb((0, -.335, low), (.075, -.31, low), .044, .042, .02)
    p, f = c.mesh(mirror=True, wear=0)
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    col = stained(3, much=.4)(p * HEAD)
    deep = lambda cx, cy, cz, r: np.exp(-(((x - cx) / r) ** 2 + ((y - cy) / .16) ** 2 + ((z - cz) / r) ** 2) ** 2)
    col = over(col, "#080605", .97 * deep(.135, -.30, .015, .105))
    col = over(col, "#080605", .95 * deep(0, -.36, -.105, .062))
    b.add(p * HEAD + FACE, f, "bone", ["neck", "head"], paint=col, soft=.01)
    for row, z0 in ((-1, low + .055), (1, -.262)):
        for i in range(-3, 4):
            b.ball(V([i * .034, -.372 + .010 * i * i * .5, z0]) * HEAD + FACE, (.017 * HEAD, .018 * HEAD, .034 * HEAD), "bone", ["head"], n=6, paint="#9a8c69")
    if eyes:
        for k in (1, -1):
            b.ball(V([k * .132, -.315, .012]) * HEAD + FACE, .030 * HEAD, "eye", ["head"], n=8, paint=eyes)


def ribcage(b, seed=2):
    spine = [(0, .030, .60), (0, .034, .68), (0, .050, .77), (0, .056, .86), (0, .030, .94), (0, .010, 1.01)]
    b.band_round(resample(spine, 40), .015, "bone", TORSO, sides=8, paint=OLD_BONE)
    for q in resample(spine, 15):
        b.ball(q + V([0, .004, 0]), (.024, .024, .0095), "bone", TORSO, n=8, paint=BONE)
        b.ball(q + V([0, .026, -.004]), (.007, .018, .007), "bone", TORSO, n=6, paint=OLD_BONE)
    paint = stained(seed)
    for i in range(8):
        z = .925 - .031 * i
        wide = .072 + .046 * math.sin(math.pi * min((i + 1.2) / 8.4, 1) * .72)
        deep = .066 + .022 * math.sin(math.pi * (i + 1) / 9)
        end = 158 if i < 6 else 118 - 25 * (i - 6)
        for k in (1, -1):
            if (i, k) in ((4, -1),):                    # one is broken off
                end = 70
            a = np.radians(np.linspace(4, end, 22))
            q = np.stack([k * np.sin(a) * wide, .042 + (np.cos(a) - .55) * deep, z - .052 * (1 - np.cos(a)) / 2 + .016 * ramp(np.degrees(a), 120, 160)], 1)
            b.band_round(q, .0082 * (1 - .2 * np.linspace(0, 1, 22)), "bone", ["chest", "spine"], sides=6, paint=paint(np.repeat(q, max(5, int(6 / b.coarse ** .5)), 0)))
    b.limbs([((0, -.050, .895), (0, -.066, .775), .013, .009)], "bone", ["chest"], .004, .006, paint=paint)
    for s, k in SIDES.items():
        sh = b.j["shoulder" + s]
        b.limbs([((k * .012, -.045, .905), sh + V([-k * .010, -.004, .018]), .010, .011)], "bone", ["chest"], .004, .006, paint=paint)
        b.limbs([(sh + V([-k * .012, .030, .008]), (k * .060, .078, .80), .020, .010), (sh + V([-k * .012, .030, .008]), (k * .045, .070, .895), .018, .011)], "bone", ["chest"], .004, .03, paint=paint)


def hip_bone(b):
    def build(c):
        c.blob((.058, .014, .612), (.040, .016, .046), (0, 28, -30), k=.02)
        c.limb((0, .038, .610), (0, .030, .555), .024, .012, .02)
        c.limb((.050, -.010, .575), (0, -.042, .553), .014, .012, .02)
        c.blob((.060, 0, .575), (.022, .022, .022), k=.015)
    b.solid(build, (-.14, -.09, .50), (.14, .09, .69), .0045, "bone", ["pelvis"], mirror=True, paint=stained(7))


def bone_hand(b, s, claws=0.0):
    k, wr, pa = SIDES[s], b.j["wrist" + s], b.j["palm" + s]
    q = lambda x, y, z: pa + V([k * x, y, z])
    sticks = [(wr, q(.006, y * .8, .010), .010, .008) for y in (-.018, .002, .020)]
    for i, y in enumerate((-.026, -.009, .008, .024)):
        if claws:
            long = claws * (.9, 1.1, 1.05, .85)[i]
            sticks += [(q(.006, y * .8, .010), q(.014, y * 1.3, -.030 * long), .0075, .0065), (q(.014, y * 1.3, -.030 * long), q(-.008, y * 1.6, -.085 * long), .0065, .0030)]
        else:
            sticks += [(q(.006, y * .8, .010), q(.010, y, -.024), .0075, .0072), (q(.010, y, -.024), q(-.016, y, -.014), .0070, .0060)]
    sticks.append((q(.002, -.022, .018), q(-.016, -.034, -.010), .0075, .0055))
    b.limbs(sticks, "bone", ["hand" + s], .0036, .004, paint=stained(9))


def bone_leg(b, s):
    hip, knee, ankle, toe = (b.j[n + s] for n in ("hip", "knee", "ankle", "toe"))
    k = SIDES[s]
    bone_stick(b, hip, knee + V([0, 0, .016]), .0175, ["thigh" + s], seed=4)
    b.ball(knee + V([0, -.022, .006]), (.015, .010, .017), "bone", ["shin" + s], n=8, paint=BONE)
    bone_stick(b, knee + V([0, 0, -.014]), ankle, .0150, ["shin" + s], seed=5)
    b.limbs([(knee + V([k * .022, .008, -.035]), ankle + V([k * .018, .004, .006]), .0065, .0065)], "bone", ["shin" + s], .004, .003, paint=OLD_BONE)
    sticks = [(ankle, ankle + V([0, .034, -.046]), .016, .018)]
    for i in range(4):
        end = toe + V([k * (-.020 + .015 * i), .012 * i, -.004])
        sticks.append((ankle + V([0, -.012, -.030]), end, .013, .0085))
    b.limbs(sticks, "bone", ["foot" + s], .0042, .006, paint=stained(8))


def rusty_sword(b):
    """Goes along the grip of the right hand, which points forward at rest."""
    pa = b.j["palmR"]
    def blade(u, v):
        w = .031 * (1 - .35 * v) * np.where(v > .9, (1 - v) / .1, 1) + .001
        w = w * (1 - .35 * (np.sin(v * 61) > .93) * (u > .5))              # notches
        a = u * 2 * np.pi
        return pa[0] + np.sin(a) * .011, pa[1] - .045 - .60 * v, pa[2] + np.cos(a) * w
    def rust(u, v):
        n = len(u)
        spots = ramp(ripple(v * .5 + u * .1, 4, 6, 2, 19) + .4 * ripple(u, 8, 4), -.3, .9)
        return over(over(np.zeros((n, 4)), "#4c4a47", np.full(n, .7)), "#4a2413", .85 * spots), .75 + .4 * (np.abs(np.cos(u * 2 * np.pi)) < .4)
    b.surface(blade, 20, 80, "iron", ["handR"], wrap=True, look=rust)
    b.limbs([(pa + V([0, .055, 0]), pa + V([0, -.040, 0]), .0095, .0095)], "darkleather", ["handR"], .004, .003)
    b.limbs([(pa + V([0, -.046, -.052]), pa + V([0, -.046, .052]), .0085, .0085), (pa + V([0, .062, 0]), pa + V([0, .064, 0]), .017, .017)], "iron", ["handR"], .004, .003, paint="#3d2a1f")


def skeleton(coarse=1.0):
    b = Builder(wide=1.0, coarse=coarse, seed=21)
    skull(b, jaw=1.25)
    ribcage(b)
    hip_bone(b)
    for s in "LR":
        bone_stick(b, b.j["shoulder" + s], b.j["elbow" + s], .0150, ["uarm" + s], seed=2)
        el, wr = b.j["elbow" + s], b.j["wrist" + s]
        off = V([0, .012, 0])
        b.limbs([(el - off, wr - off * .7, .0098, .0090), (el + off, wr + off * .7, .0098, .0090)], "bone", ["farm" + s], .0042, .005, paint=stained(6))
        bone_hand(b, s)
        bone_leg(b, s)
    rusty_sword(b)
    # What is left of his clothes: a belt with rags, and a strap over the ribs.
    belt(b, .640, .098, .080, .032, .009, "darkleather", (.006, .004), "iron", .020, bones=("pelvis",))
    skirt(b, .635, .335, .030, "cloth", plain("#3d352b", dirt=.8), hem=ragged(12, .75, 13), folds=.008, waves=7, fine=(200, 90), waist=(.094, .076), loose=.24)
    b.band([(.105, -.030, .905), (.050, -.088, .860), (-.030, -.092, .770), (-.100, -.030, .690), (-.075, .075, .690), (.030, .110, .800), (.100, .070, .905)], .026, .007, "leather", ["chest", "spine"], closed=True)
    return b.finish()


# ---------------------------------------------------------------- the corpse

FLESH, ROT, BLOOD = "#686a58", "#2e3226", "#2a0c09"


def rotten(seed, wounds=()):
    """Dead skin: grey-green, blotched, with open wounds at (place, radius)."""
    def paint(p):
        n = len(p)
        blotch = np.sin(p[:, 0] * 33 + seed) * np.sin(p[:, 1] * 41 + 1) + np.sin(p[:, 2] * 29 + seed) + .6 * np.sin(p[:, 0] * 77 + p[:, 2] * 91)
        col = over(over(np.zeros((n, 4)), FLESH, np.full(n, .92)), ROT, .80 * ramp(blotch, .1, 1.7))
        for at, r in wounds:
            d = np.linalg.norm(p - V(at), axis=1) / r
            col = over(col, "#120504", .95 * np.exp(-d ** 4))
            col = over(col, BLOOD, .8 * np.exp(-((d - 1.05) / .3) ** 2))
        return col
    return paint


def shambler(coarse=1.0):
    b = Builder(wide=1.08, coarse=coarse, seed=22)
    torso(b, "skin", .99, paint=rotten(1, [((.060, -.085, .740), .055), ((-.060, .080, .850), .040)]))
    for i in range(3):                                   # ribs show in the wound
        a = np.radians(np.linspace(20, 62, 10))
        b.band_round(np.stack([np.sin(a) * .112, -np.cos(a) * .096 + .002, .770 - .026 * i - .010 * np.cos(a)], 1), .0070, "bone", ["spine", "chest"], sides=6, paint="#8d8266")
    for s in "LR":
        arm(b, s, "skin", .86, 0, paint=rotten(5, [((SIDES[s] * .190, -.02, .70), .030)]))
        hand(b, s, "skin", 1.05, paint="#4c4c3f")
        leg(b, s, "cloth" if s == "L" else "wool", "skin" if s == "R" else "leather", .20, .92, paint="#312b24")
        if s == "R":                                     # this foot lost its boot
            foot = [q for q in b.parts if q["mat"] == "skin"][-1]
            foot["paint"] = rotten(7)(foot["p"])
    sleeve(b, "R", -.10, .80, .058, .060, "cloth", plain("#443e33", dirt=.7), hem=ragged(5, .7, 9), loose=.07)
    # A burial shirt, torn open and stained.
    def stains(paint, u, v, left):
        return over(paint, BLOOD, .75 * np.exp(-(((u - .28) / .10) ** 2 + ((v - .25) / .35) ** 2)) + .5 * np.exp(-(((u - .7) / .07) ** 2 + ((v - .6) / .3) ** 2)))
    collar(b, .965, .735, "cloth", plain_collar("#4b4538"), wide=.98, neck=(.080, .072), out=(.176, .122), folds=.006, waves=9, hem=ragged(17, .62, 15))
    skirt(b, .690, .330, .045, "cloth", plain("#4b4538", dirt=.8, second=stains), hem=ragged(14, .60, 17), open_=38, folds=.010, waves=8, waist=(.112, .092), fine=(230, 110), loose=.26)
    belt(b, .655, .118, .098, .024, .008, "darkleather", (-.010, .006), "iron", .014)
    def dead(p, c):
        x, y, z = p.T
        c = over(over(np.zeros((len(p), 4)), FLESH, np.full(len(p), .93)), ROT, .75 * ramp(np.sin(x * 9 + 1) * np.sin(z * 11) + np.sin(y * 8), 0, 1.4))
        for k in (1, -1):
            c = over(c, "#0c0807", .93 * np.exp(-(((x - k * .145) / .085) ** 2 + ((z - .012) / .060) ** 2) ** 1.5) * (y < -.2))
        c = over(c, "#0e0504", .95 * (y < -.25) * np.exp(-((x / .105) ** 2 + ((z + .285) / .055) ** 2) ** 2))
        return over(c, BLOOD, .8 * (y < -.2) * np.exp(-((x + .02) / .09) ** 2) * ramp(-z, .30, .38))
    face(b, brow=1.15, jaw=.95, iris="#a8a68c", paint=dead, gaunt=1.5, age=1.6)
    roots, ways = scalp(b, 150, lambda x, y, z: (z > .02) & (y > -.12) & (np.sin(x * 9 + y * 5) > -.1))
    b.strands(b.grow(roots, ways, .085 * b.r.uniform(.5, 1.2, len(roots)), (0, .25, -1), .45, 6), .0030, "hair", ["head"], paint="#1f1b16")
    return b.finish()


def plain_collar(colour):
    look = plain(colour, dirt=.7)
    return lambda u, v: look(u, v, v - 1)


# ---------------------------------------------------------------- the ghost

def ghost(coarse=1.0):
    b = Builder(wide=.96, coarse=coarse, seed=23)
    pale = "#8f9a9e"
    skull(b, eyes="#dff2ff", jaw=1.7)
    torso(b, "cloth", .9, paint="#3a4144")
    for s in "LR":
        bone_stick(b, b.j["elbow" + s], b.j["wrist" + s], .0140, ["farm" + s], seed=3)
        bone_hand(b, s, 1.5)
        sleeve(b, s, -.12, 1.60, .060, .078, "cloth", plain(pale, dirt=.35), hem=ragged(41, .55, 9), loose=.20, droop=.11, folds=.006)
    skirt(b, .800, -.16, .040, "cloth", plain(pale, dirt=.45), hem=ragged(42, .62, 15), folds=.013, waves=8, fine=(260, 170), waist=(.118, .098), down=18, loose=.42, capsules=[("pelvis", V([-.03, 0, .62]), V([.03, 0, .62]), .085)])
    collar(b, 1.000, .760, "cloth", plain_collar("#828d92"), wide=.96, neck=(.070, .068), out=(.192, .128), folds=.008, waves=8, hem=ragged(43, .5, 17))
    hood(b, "cloth", plain_collar("#828d92"), size=1.03, peak=.16, opening=(.29, .46))
    return b.finish()


# ---------------------------------------------------------------- movement

def step(t, stride, lift, planted=.58):
    """How far ahead of the hips a foot is, and how high. On the ground it moves back as fast as the body goes on."""
    t %= 1
    a = stride * planted / 2
    if t < planted:
        return a - stride * t, 0.0
    f = (t - planted) / (1 - planted)
    return -a + 2 * a * (f * f * (3 - 2 * f)), lift * math.sin(math.pi * f)


def walking(t, stride, lift, spread=0.0, tiptoe=30, drag=()):
    p = {}
    for s, off in (("R", 0), ("L", .5)):
        ahead, up = step(t + off, stride, lift * (.25 if s in drag else 1))
        p["foot" + s] = (SIDES[s] * spread, -ahead, up)
        p["pitch" + s] = tiptoe * max(0, -ahead / (stride * .29)) + 200 * up
    return p


def shambler_pose(name, t):
    base = dict(hips=(.015, 0, -.055), hips_turn=(9, 3, 6), spine=(10, 0, -4), chest=(13, 5, -8), neck=(4, 0, 0), head=(-14, 15, 10),
                handR=(-.19, -.265, .585), handL=(.215, -.17, .505), poleR=(-.8, .7, -.6), poleL=(.8, .8, -.4), gripR=(.3, -1, -.5), gripL=(-.2, -1, -.6), footR=(-.02, .05, 0), footL=(.02, -.05, 0), yawR=-30, yawL=12)
    if name == "stand":
        return base
    if name == "walk":
        a = 2 * math.pi * t
        p = dict(base, **walking(t, STRIDE["shambler"], .055, .012, drag="R"))
        p.update(hips=(.030 * math.cos(a), 0, -.060 + .012 * math.cos(2 * a)), hips_turn=(11, 5 * math.cos(a), 9 * math.cos(a)), chest=(15, 6 - 6 * math.cos(a), -10 * math.cos(a)),
                 head=(-16, 14 + 7 * math.sin(a), 8), handR=(-.17, -.345 + .02 * math.sin(a), .775 + .03 * math.cos(a)), handL=(.18, -.300 - .02 * math.sin(a), .690 - .03 * math.cos(a)))
        return p
    if name == "attack":
        up = dict(base, hips=(0, .03, -.03), chest=(-6, 0, 0), spine=(-2, 0, 0), head=(-6, 4, 0), handR=(-.17, -.10, 1.12), handL=(.17, -.10, 1.08), poleR=(-1, .2, 0), poleL=(1, .2, 0))
        hit = dict(base, hips=(0, -.10, -.10), hips_turn=(18, 0, 0), chest=(24, 0, 0), head=(-26, 0, 0), handR=(-.08, -.50, .74), handL=(.09, -.50, .72), poleR=(-1, .5, -.3), poleL=(1, .5, -.3), footL=(.02, -.14, 0))
        low = dict(hit, handR=(-.10, -.42, .50), handL=(.11, -.42, .48), chest=(30, 0, 0))
        return keyed([(0, base), (.28, up), (.42, hit), (.58, low), (1, base)], t)
    # He folds at the knees and falls on his face.
    reel = dict(base, hips=(0, .05, -.08), hips_turn=(-8, 0, 10), chest=(-14, 0, 10), head=(-18, 8, 0), handR=(-.30, -.05, .75), handL=(.30, -.02, .72))
    knees = dict(base, hips=(0, .02, -.34), hips_turn=(12, 6, 0), chest=(18, 0, 0), head=(20, 10, 0), handR=(-.22, -.10, .28), handL=(.22, -.10, .26), footR=(-.03, .24, .02), footL=(.03, .20, .02), pitchR=70, pitchL=70)
    flat = dict(base, hips=(.01, .02, -.515), hips_turn=(86, 6, 0), spine=(1, 0, 0), chest=(2, 0, 6), neck=(0, 0, 0), head=(-6, 0, 55), handR=(-.27, -.50, .045), handL=(.24, -.12, .04), poleR=(-1, .3, .2), poleL=(1, -.2, .2),
                gripR=(-.2, -1, 0), gripL=(.4, 1, 0), footR=(-.05, .50, -.02), footL=(.06, .47, -.01), pitchR=80, pitchL=80, yawR=-25, yawL=30)
    return keyed([(0, base), (.22, reel), (.55, knees), (.88, flat), (1, flat)], t)


def skeleton_pose(name, t):
    base = dict(hips=(0, 0, -.045), hips_turn=(6, 0, -10), spine=(6, 0, 0), chest=(7, 0, 4), head=(-6, 0, 6), handR=(-.255, -.165, .600), gripR=(.15, -1, .45), poleR=(-.8, .9, -.3),
                handL=(.225, -.150, .610), gripL=(-.2, -1, 0), poleL=(.8, .8, -.4), footR=(-.03, .06, 0), footL=(.03, -.07, 0), yawR=-26, yawL=8)
    if name == "stand":
        return base
    if name == "walk":
        a = 2 * math.pi * t
        p = dict(base, **walking(t, STRIDE["skeleton"], .10))
        swing = math.cos(a)
        p.update(hips=(.012 * swing, -.01, -.055 + .020 * math.cos(2 * a)), hips_turn=(9, 0, 9 * swing), chest=(9, 0, -14 * swing), head=(-10, 0, 8 * swing),
                 handR=(-.245, -.130 + .09 * swing, .640), handL=(.225, -.110 - .13 * swing, .625), yawR=-5, yawL=5)
        return p
    if name == "attack":
        up = dict(base, hips=(0, .03, -.04), chest=(-6, 0, -22), head=(-2, 0, 18), handR=(-.215, .060, 1.090), gripR=(.15, .55, .85), handL=(.21, -.26, .74))
        hit = dict(base, hips=(0, -.07, -.085), hips_turn=(12, 0, 8), chest=(16, 0, 18), head=(-14, 0, -14), handR=(-.080, -.390, .770), gripR=(.10, -1, -.05), handL=(.26, -.02, .62), footL=(.03, -.15, 0))
        low = dict(hit, handR=(.030, -.330, .520), gripR=(.45, -1, -.55), chest=(18, 0, 28))
        return keyed([(0, base), (.27, up), (.41, hit), (.55, low), (1, base)], t)
    return base


def collapse(bones, b, t):
    """The skeleton comes apart: every bone falls by itself, the lowest first, and ends up lying on the ground."""
    r = np.random.default_rng(5)
    out = bones.copy()
    from character_rig import ENDS, apply
    for i, name in enumerate(BONES):
        away, spin, axis = r.normal(0, .15, 2), r.uniform(60, 200) * r.choice([-1, 1]), unit(r.normal(size=3) * [1, 1, .6])
        a, c = (b.j[n] for n in ENDS[name])
        m = bones[i]
        middle = apply(m, (a + c) / 2)
        rest = {"chest": .085, "head": .070, "pelvis": .045}.get(name, .022)
        begin = .10 + .22 * (1 - min(middle[2], 1.1)) * .3 + r.uniform(0, .10)
        seconds = max(0, t - begin) * 1.0
        fall = math.sqrt(2 * max(middle[2] - rest, .001) / 5.5)
        f = min(seconds / fall, 1)
        after = max(0, seconds - fall)
        z = middle[2] - (middle[2] - rest) * f * f + .045 * abs(math.sin(min(after / .16, 1) * math.pi)) * (f >= 1)
        go = V([*(away * min(seconds / .55, 1)), z - middle[2]])
        turn = rotation(tuple(axis * spin * min(seconds / .5, 1)))
        new = turn @ m[:3, :3]
        # Long bones end up lying down.
        way = new @ unit(c - a)
        flat = unit(way * [1, 1, 0] + [1e-3, 0, 0])
        if name not in ("head",):
            goal = way + (flat - way) * ramp(f, .3, 1.0)
            v, w = unit(way), unit(goal)
            k = np.cross(v, w)
            s, d = np.linalg.norm(k), v @ w
            if s > 1e-6:
                K = V([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
                new = (np.eye(3) + K + K @ K * ((1 - d) / s ** 2)) @ new
        out[i, :3, :3] = new
        out[i, :3, 3] = middle + go - new @ ((a + c) / 2)
    return out


def ghost_pose(name, t):
    a = 2 * math.pi * t
    air = .10 + .025 * math.sin(a) if name in ("stand", "walk") else .10
    base = dict(hips=(0, 0, air), hips_turn=(8, 0, 0), spine=(4, 0, 0), chest=(6, 0, 0), head=(4, 0, 0), handR=(-.215, -.205, .755 + air), handL=(.215, -.175, .705 + air), poleR=(-1, .5, -.5), poleL=(1, .5, -.5),
                gripR=(.3, -.5, .8), gripL=(-.3, -.5, .8), footR=(0, .1, .1), footL=(0, .1, .1))
    if name == "walk":
        return dict(base, hips=(.012 * math.sin(a), 0, air), hips_turn=(12, 3 * math.sin(a), 0), head=(-4, 4 * math.sin(a), 0), handR=(-.17, -.34, .80 + .02 * math.cos(a)), handL=(.17, -.31, .74 - .02 * math.cos(a)))
    if name == "attack":
        up = dict(base, hips=(0, .06, .16), hips_turn=(-6, 0, 0), chest=(-10, 0, 0), head=(-8, 0, 0), handR=(-.30, -.10, 1.24), handL=(.30, -.10, 1.24))
        hit = dict(base, hips=(0, -.16, .06), hips_turn=(26, 0, 0), chest=(16, 0, 0), head=(-24, 0, 0), handR=(-.07, -.56, .84), handL=(.07, -.56, .80))
        return keyed([(0, base), (.28, up), (.42, hit), (.60, hit), (1, base)], t)
    if name == "die":
        end = dict(base, hips=(0, .05, .20), hips_turn=(-14, 0, 0), chest=(-20, 0, 0), head=(-32, 6, 0), handR=(-.36, -.02, 1.16), handL=(.36, -.02, 1.12))
        return keyed([(0, base), (.5, end), (1, dict(end, hips=(0, .05, .30)))], t)
    return base


# Tiles covered by one cycle of the walk. data/monsters.json has the same numbers.
STRIDE = {"shambler": .80, "skeleton": 1.15, "ghost": 1.6}
SECONDS = {"shambler": {"walk": .75, "attack": 1.2, "die": 1.1}, "skeleton": {"walk": .55, "attack": .8, "die": 1.0}, "ghost": {"walk": .9, "attack": 1.0, "die": 1.0}}
MONSTERS = {"shambler": (shambler, shambler_pose), "skeleton": (skeleton, skeleton_pose), "ghost": (ghost, ghost_pose)}
_models, _baked = {}, {}


def bones_at(who, name, t):
    b = _models[who]
    bones = solve(b.j, MONSTERS[who][1]("stand" if who == "skeleton" and name == "die" else name, t))
    return collapse(bones, b, t) if who == "skeleton" and name == "die" else bones


def meshes(who, name, t, coarse=2.0):
    """The posed meshes of a monster."""
    if who not in _models:
        _models[who] = MONSTERS[who][0](coarse)
    b = _models[who]
    if (who, name) not in _baked:
        _baked[who, name] = settle(who, name, b)
    frames = _baked[who, name]
    loops = name in ("stand", "walk")
    x = t % 1 * len(frames) if loops else t * (len(frames) - 1)
    i = min(int(x), len(frames) - 1)
    j = (i + 1) % len(frames) if loops else min(i + 1, len(frames) - 1)
    return b.posed(bones_at(who, name, t), [g + (h - g) * (x - i) for g, h in zip(frames[i], frames[j])])


def settle(who, name, b):
    """Lets the cloth move along. The first part is slow, so that nothing starts inside the body."""
    sims = [c["sim"] for c in b.cloths]
    wind = (0, .55, 0) if name == "walk" else (0, 0, 0)
    seconds = SECONDS[who].get(name, 1.0)
    loops = name in ("stand", "walk")
    first = bones_at(who, name, 0)
    for c in sims:
        c.start(first)
        for _ in range(70):
            c.step(first, 1 / 60, wind)
    if name == "stand" and name not in SECONDS[who]:     # it doesn't move while it stands
        return [[c.shape().copy() for c in sims]]
    frames, sub = 20, max(3, round(seconds * (60 if name == "stand" else 90) / 20))
    out = []
    laps = (2 if name == "stand" else 3) if loops else 1
    for lap in range(laps):
        for i in range(frames):
            if lap == laps - 1:
                out.append([c.shape().copy() for c in sims])
            for k in range(sub):
                bones = bones_at(who, name, (i + (k + 1) / sub) / frames % (1.0 if loops else 2.0))
                for c in sims:
                    c.step(bones, seconds / frames / sub, wind)
    if not loops:
        out.append([c.shape().copy() for c in sims])
    return out
