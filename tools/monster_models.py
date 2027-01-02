"""What the monsters in monster_bodies.py are made with: bones, steps, a skeleton that falls apart and cloth that moves.

meshes() gives a monster at a moment of a movement. See character_rig.py for the units and character_parts.py for the
tools. make_monsters.py renders them.
"""
import math
import numpy as np
from character_parts import ramp
from character_rig import BONES, SIDES, solve, unit
from class_models import FACE, HEAD, TORSO, over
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


# ---------------------------------------------------------------- movement

def step(t, stride, lift, planted=.58):
    """How far ahead of the hips a foot is, and how high. On the ground it moves back as fast as the body goes on."""
    t %= 1
    a = stride * planted / 2
    if t < planted:
        return a - stride * t, 0.0
    f = (t - planted) / (1 - planted)
    return -a + 2 * a * (f * f * (3 - 2 * f)), lift * math.sin(math.pi * f)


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


# The bodies themselves. They use the tools above, so they come last.
from monster_bodies import MONSTERS, SECONDS, wind  # noqa: E402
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
    seconds = SECONDS[who].get(name, 1.0)
    loops = name in ("stand", "walk")
    first = bones_at(who, name, 0)
    for c in sims:
        c.start(first)
        for _ in range(70):
            c.step(first, 1 / 60, wind(who, name, 0))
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
                t = (i + (k + 1) / sub) / frames % (1.0 if loops else 2.0)
                bones = bones_at(who, name, t)
                for c in sims:
                    c.step(bones, seconds / frames / sub, wind(who, name, t))
    if not loops:
        out.append([c.shape().copy() for c in sims])
    return out
