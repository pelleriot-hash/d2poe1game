"""The Outcast, the Nobleman, the Acolyte and the Mystic, rebuilt like the Northborn (northborn.py):
a real human body (human.py), photographed skin, leather and cloth, and fitted clothes cut from the body's own surface.

What they wear and its colours are those of class_models.py, after the owner's concept art (docs/classes.md).
How they move is in class_moves.py.
"""
import math
import numpy as np
from scipy.spatial import cKDTree
import class_models as cm
import human
import townsfolk as folk
from character_parts import Builder, PICTURES, linear, ragged, ramp
from class_models import over
from character_rig import SIDES, unit
from northborn import M, SHAFT, normals, part, scowl, shell, waist

V = np.array


def materials():
    folk.materials()
    PICTURES.update(
        out_skin=dict(PICTURES["north_skin"], tint=(.66, .62, .60)),
        out_jerkin=folk.hide("#33271f"), out_plate=folk.hide("#3d2f26", .5), out_strap=folk.hide("#5a3f2b", .55), out_boot=folk.hide("#241c18"),
        out_shirt=folk.cloth("#3a3534"), out_wool=folk.cloth("#2f2b2a"), out_coat=folk.cloth("#2c292c"), out_cloak=folk.cloth("#29272b"), out_wine=folk.cloth("#5a161c"))


def sided(shapes, **both):
    """Adds MakeHuman's shapes that come in a left and a right one."""
    for name, much in both.items():
        folder, _, rest = name.partition("_")
        for s in "lr":
            shapes["%s/%s-%s" % (folder, s, rest.replace("_", "-"))] = much
    return shapes


def person(shapes, height, skin, seed, coarse, paint=None, arms=1.0, hands=1.0, grim=False):
    """A naked body with eyes, and what the clothes are cut from. Like townsfolk.person, for a body that moves."""
    materials()
    b = Builder(seed=seed, coarse=coarse)
    d = human.body(shapes, height=height, arms=arms, hands=hands, shaft=SHAFT)
    b.j = d["j"]
    p, f, w, uv, used = human.tidy(d)
    b.body_points, b.body_used = p, used
    eye = d["marks"]["eyeL"]
    ex, ez = abs(eye[0]), eye[2]
    mz = ez - .046 * height / 1.15
    if grim:
        scowl(p, part(w, "head") > .7, ex, ez)
    face_y = float(p[(np.abs(p[:, 2] - mz) < .006) & (np.abs(p[:, 0]) < .01)][:, 1].min())
    c = dict(p=p, f=f, w=w, ex=ex, ez=ez, mz=mz, face_y=face_y, crown=p[part(w, "head") > .7][:, 2].max(),
             ear_y=float(d["marks"]["head"][1]) + .012, body=(p, f, w))
    b.add(p, f, skin, w=w, uv=uv, paint=paint(p, w, c) if paint else None)
    mid, fn = p[f].mean(1), normals(p, f)[f].mean(1)
    trunk = (part(w[f].mean(1), "pelvis", "spine", "chest", "neck") > .6) & (mid[:, 2] < b.j["neck"][2])
    b.torso_tree = (cKDTree(mid[trunk]), mid[trunk], fn[trunk])
    q, ff, uu, ww = human.proxy(human.os.path.join(human.DATA, "eyes", "low-poly.mhclo"), d)
    b.add(q, ff, "north_eye", w=ww, uv=uu)
    return b, c


def knitted_brows(b, c, colour, count=170, thick=.00046):
    """Eyebrows low at the nose and rising outwards, for a face that means it."""
    near = c["p"][part(c["w"], "head") > .7]
    near = near[(near[:, 1] < c["face_y"] + .06) & (np.abs(near[:, 2] - c["ez"] - .015) < .025)]
    for k in SIDES.values():
        n = int(count / b.coarse)
        t = b.r.uniform(0, 1, n)
        x = k * (c["ex"] * .28 + c["ex"] * 1.36 * t)
        z = c["ez"] + .0085 + .0115 * t - .008 * np.clip(t - .65, 0, 1) + b.r.uniform(-.0024, .0024, n) * (1.15 - .7 * t)
        y = np.array([near[np.argsort((near[:, 0] - a) ** 2 + (near[:, 2] - h) ** 2)[:3], 1].min() for a, h in zip(x, z)])
        ways = np.stack([np.full(n, k * 1.0), np.full(n, .10), .5 - .5 * t], 1)
        b.strands(b.grow(np.stack([x, y - .0012, z], 1), ways, .0100, (k, .3, .1), .2, 4), thick * b.coarse ** .55, "hair", ["head"], paint=colour)


def worn(dirt=.4, seed=2):
    """Cloth that gets darker towards a dirty hem."""
    return lambda u, v, left=None: (None, 1 - dirt * ramp(v, .45, 1.05) + .10 * cm.ripple(u, seed, 6, 4, 25))


def fitted(b, c, bone, at, axis, lift, width, thick, mat, tilt=(0, 0)):
    """A strap around a limb, as wide and as deep as the limb is there."""
    near = c["p"][part(c["w"], bone) > .3]
    far = np.abs((near - at) @ unit(axis))
    slab = near[far < max(.012, np.sort(far)[24])]
    low, high = np.percentile(slab, 2, axis=0), np.percentile(slab, 98, axis=0)
    mid = (low + high) / 2
    cm.ring(b, (mid[0], mid[1], at[2]), (high[0] - low[0]) / 2 + lift, (high[1] - low[1]) / 2 + lift, width, thick, mat, [bone], tilt)


def shoe(b, c, s, mat, fat=.006):
    """The foot of a boot, with a sole and no toes, around the foot of the body."""
    q = c["p"][part(c["w"], "foot" + s) > .6]
    an = b.j["ankle" + s]
    skin = b.parts[0]                                    # without the bare foot, whose toes would come through as he runs
    mid = skin["p"][skin["f"]].mean(1)
    bare = (mid[:, 2] < .07) & (mid[:, 0] * SIDES[s] > 0)
    skin["f"], skin["uv"] = skin["f"][~bare], skin["uv"][~bare]
    low = q[q[:, 2] < .045]
    heel, tip = low[:, 1].max(), low[:, 1].min()
    at = lambda y: float(np.median(low[np.abs(low[:, 1] - y) < .014][:, 0]))
    half = lambda y: float(np.ptp(low[np.abs(low[:, 1] - y) < .014][:, 0])) / 2 + fat
    back, ball, toe = heel - .028, tip + .055, tip + .024
    def build(k):
        k.limb(an + [0, .002, .045], (an[0], an[1] + .004, .040), .032 + fat, .032 + fat, .015)
        k.limb((at(back), back, .030), (at(ball), ball, .026), half(back), half(ball) * .92, .02)
        k.limb((at(ball), ball, .024), (at(toe), toe, .020), half(ball) * .92, .026 + fat, .015)
        k.limb((an[0], an[1] - .010, .070), (at(ball), ball + .010, .034), .027 + fat, .026 + fat, .02)
        k.limb((an[0] - .15, 0, -.1), (an[0] + .15, 0, -.1), .1, .1, .004, cut=True)        # a flat sole
    lo, hi = q.min(0) - .05, q.max(0) + .05
    b.solid(build, (lo[0], lo[1], 0), (hi[0], hi[1], an[2] + .10), .0042, mat, ["foot" + s, "shin" + s], tone=lambda p: .55 + .5 * ramp(p[:, 2], .0, .03))


def forearm(b, c, s, start, end, lift, mat, rings, ring_mat, studs=None):
    """A bracer cut from the forearm, with straps around it."""
    el, wr = b.j["elbow" + s], b.j["wrist" + s]
    along = lambda m: (m - el) @ (wr - el) / ((wr - el) @ (wr - el))
    shell(b, c["body"], lambda m, mw: (part(mw, "farm" + s) > .6) & (along(m) > start) & (along(m) < end), lift, mat)
    near = c["p"][part(c["w"], "farm" + s) > .7]
    for t in rings:
        at = el + (wr - el) * t
        slab = near[np.abs((near - at) @ unit(wr - el)) < .012]
        r = float(np.median(np.linalg.norm(np.cross(slab - at, unit(wr - el)), axis=1))) + lift + .002
        cm.ring(b, at, r, r, .011, .004, ring_mat, ["farm" + s], axis=el - wr, count=40)


def hood(b, c, mat, trim=None, room=.012, seed=0):
    """A hood worn up, lying on the head and falling to the collar. The Outcast's own copy of the one the
    townspeople had when the owner approved the look, so that their hoods can change without changing the Outcast's."""
    p, w, ez, face_y = c["p"], c["w"], c["ez"], c["face_y"]
    head = p[part(w, "head") > .6]
    head = head[head[:, 2] > ez - .03]
    cz, neck = ez - .004, c["mz"] - .066
    front, deep = face_y + .016, float(head[:, 1].max())
    back = deep + room + .012

    # How far the head reaches from the middle, for each distance back and each angle from straight up.
    ys, angles = np.linspace(front, back, 24), np.linspace(-1.85, 1.85, 75)
    reach = np.zeros((len(ys), len(angles)))
    for i, y in enumerate(ys):
        near = head[np.abs(head[:, 1] - min(y, deep - .014)) < .016]
        out = np.stack([near[:, 0], near[:, 2] - cz], 1) @ np.stack([np.sin(angles), np.cos(angles)])
        reach[i] = out.max(0)
    for _ in range(4):                                   # cloth bridges the hollows
        for axis in (0, 1):
            soft = (np.roll(reach, 1, axis) + reach * 2 + np.roll(reach, -1, axis)) / 4
            for edge in (0, -1):
                np.moveaxis(soft, axis, 0)[edge] = np.moveaxis(reach, axis, 0)[edge]
            reach = np.maximum(reach, soft)

    def at(u, v):
        s = u * 2 - 1
        top, fall = np.clip(s / .68, -1, 1), np.clip((np.abs(s) - .68) / .32, 0, 1)
        a = top * 1.85
        y = front + (back - front) * v
        i = np.clip(v * (len(ys) - 1), 0, len(ys) - 1.001)
        k = np.clip((a + 1.85) / 3.7 * (len(angles) - 1), 0, len(angles) - 1.001)
        i0, k0 = i.astype(int), k.astype(int)
        r = sum(reach[i0 + di, k0 + dk] * (1 - abs(i - i0 - di)) * (1 - abs(k - k0 - dk)) for di in (0, 1) for dk in (0, 1)) + room
        close = np.sqrt(np.clip(1 - (np.clip(v - .78, 0, 1) / .22) ** 2, 0, 1))      # shut behind
        fold = .0035 * np.sin(u * 41 + seed + 5 * v) * np.sin(np.clip(v * 1.2, 0, 1) * math.pi)
        x = np.sin(a) * (r + fold) * close
        z = cz + np.cos(a) * (r + fold) * (.25 + .75 * close)
        # Below the ears it leaves the head and runs down to the collar.
        low = fall * fall * (3 - 2 * fall)
        x = x * (1 - low) + np.sign(s) * (.076 - .040 * v) * low
        z = z * (1 - low) + neck * low
        y = y * (1 - low) + (front + .030 + (back - front - .020) * v) * low
        return x, y, z

    def look(u, v, left=None):
        out = np.zeros((len(u), 4))
        if trim:
            out = over(out, trim, ((v < .07) | (np.abs(v - .14) < .012)) * .95)
        return out, np.ones(len(u))
    b.surface(at, 64, 30, mat, ["head"], look=look)


# ---------------------------------------------------------------- the Outcast

OUTCAST = sided({M + "caucasian-male-young": .75, M + "caucasian-male-old": .25, M + "universal-male-young-maxmuscle-averageweight": .45, M + "universal-male-old-averagemuscle-averageweight": .35,
                 "torso/torso-vshape-incr": .3, "stomach/stomach-tone-incr": .5, "head/head-oval": .3, "chin/chin-width-decr": .2, "chin/chin-bones-incr": .4, "nose/nose-hump-incr": .3,
                 "nose/nose-scale-vert-incr": .2, "eyebrows/eyebrows-angle-down": .5, "eyebrows/eyebrows-trans-down": .5, "eyebrows/eyebrows-trans-forward": .3, "mouth/mouth-angles-down": .4,
                 "mouth/mouth-upperlip-volume-decr": .3},
                cheek_cheek_bones_incr=.8, cheek_cheek_volume_decr=.8, cheek_cheek_inner_decr=.5, eyes_eye_bag_incr=.5, arms_lowerarm_muscle_incr=.3)


def outcast(coarse=1.0):
    def stubble(p, w, c):
        """Stubble, hollow eyes and an old scar across the cheek."""
        x, y, z = p.T
        out = np.zeros((len(p), 4))
        face = (part(w, "head") > .6) & (y < c["face_y"] + .07)
        jaw = ramp(c["mz"] + .010 - z, -.012, .016) * (z > c["mz"] - .06)
        lips = np.exp(-((z - c["mz"]) / .005) ** 4) * (np.abs(x) < c["ex"] * .8)
        out = over(out, "#1b1513", np.clip(jaw - lips, 0, 1) * face * .55)
        out = over(out, "#15100e", .95 * (part(w, "head") > .6) * ramp(z - .5 * (c["ear_y"] - .03 - y).clip(-1, 0) * -1, c["ez"] + .036, c["ez"] + .046))      # his hair under the hood
        out = over(out, "#1a1210", face * .45 * np.exp(-((np.abs(x) - c["ex"]) / .016) ** 2 - ((z - c["ez"] + .002) / .010) ** 2))
        return over(out, "#5a2a26", face * .8 * np.exp(-((x + c["ex"] * 1.15 - .35 * (z - c["ez"])) / .0016) ** 2) * (z < c["ez"] + .03) * (z > c["mz"] - .004))
    b, c = person(OUTCAST, 1.15, "out_skin", 15, coarse, stubble, arms=1.0, hands=1.06, grim=True)
    j, p, f, w, body = b.j, c["p"], c["f"], c["w"], c["body"]
    ex, ez, mz, face_y, ear_y = c["ex"], c["ez"], c["mz"], c["face_y"], c["ear_y"]
    sx, top = abs(j["shoulderL"][0]), j["shoulderL"][2]
    # -- trousers, high boots with straps, a strap round each thigh
    b.slot = "chest"
    folk.shirt(b, c, "out_shirt", to=1.45, loose=.007)
    shell(b, body, lambda m, mw: (m[:, 2] < j["pelvis"][2] + .05) & (m[:, 2] > .22) & (part(mw, "pelvis", "spine", "thighL", "thighR", "shinL", "shinR") > .6), .006, "out_wool", smooth=2)
    b.slot = "boots"
    shell(b, body, lambda m, mw: (m[:, 2] < .315) & (part(mw, "shinL", "shinR", "footL", "footR", "thighL", "thighR") > .5), .014, "out_boot", smooth=6)
    for s in "LR":
        kn, an = j["knee" + s], j["ankle" + s]
        for i, t in enumerate((.20, .40, .60, .80)):
            fitted(b, c, "shin" + s, an + (kn - an) * t, kn - an, .012, .013, .006, "out_strap", (.006 * (-1) ** i, .004))
        shoe(b, c, s, "out_boot")
        b.ball(kn + V([0, -.034, .004]), (.034, .020, .040), "out_plate", ["shin" + s, "thigh" + s], n=12)
    b.slot = "gloves"
    for s in "LR":
        forearm(b, c, s, .12, .98, .0075, "out_jerkin", (.20, .42, .64, .86), "out_strap")
    # -- the jerkin, straps and belts
    b.slot = "chest"
    shell(b, body, lambda m, mw: (m[:, 2] > j["pelvis"][2] + .02) & (m[:, 2] < top - .020 + .10 * np.abs(m[:, 0])) & (part(mw, "pelvis", "spine", "chest") > .55), .015, "out_jerkin", smooth=3,
          tone=None)
    rx, ry = waist(p, w, .675)
    cm.skirt(b, .665, .36, .062, "out_wine", worn(.5), hem=ragged(62, .30, 18), folds=.009, waves=9, open_=56, waist=(rx + .008, ry + .008))
    cm.skirt(b, .675, .27, .085, "out_coat", worn(.35), hem=ragged(63, .26, 24), folds=.010, waves=8, open_=74, waist=(rx + .018, ry + .018), grow=.008, fine=(300, 120))
    for k, mat, wide in ((1, "out_strap", .026), (-1, "out_strap", .022)):
        for back in (-1, 1):
            b.band([(k * sx * .9, .0, top - .01), (k * .075, back * .09, .875), (0, back * .11, .81), (-k * .08, back * .09, .74), (-k * .12, .0, .70)], wide, .008, mat, cm.TORSO, snap=.021 + .003 * (k < 0), count=80)
    b.disc((.034, folk.front(b, .034, .84) - .032, .842), (.25, -1, .1), .015, .006, "north_steel", ["chest"], spokes=0)
    b.slot = "belt"
    cm.belt(b, .695, rx + .020, ry + .021, .036, .010, "out_strap", (.004, 0), "north_steel", .024, spokes=0)
    cm.belt(b, .660, rx + .032, ry + .032, .024, .008, "out_boot", (-.024, -.004), None)
    cm.belt(b, .648, rx + .034, ry + .034, .018, .008, "out_strap", (.022, -.004), None)
    for a, z, size in ((48, .630, (.026, .016, .030)), (82, .635, (.022, .015, .028)), (140, .638, (.030, .018, .034))):
        cm.pouch(b, a, z, rx + .030, ry + .030, size, mat="out_plate")
    for i in range(3):
        cm.knife(b, -34 - 17 * i, .668 - .006 * i)
    # -- plates of leather on the shoulders
    b.slot = "shoulders"
    for s in "LR":
        for i in range(3):
            cm.plate(b, j["shoulder" + s] + [0, 0, .004], j["elbow" + s], s, i)
            q = b.parts[-1]["p"]                         # closer to his own shoulders, which are lean
            q += (j["shoulder" + s] - q) * .10
    # -- the torn cloak, its mantle, the scarf with its two ends, and the hood
    cm.cape(b, top + .024, .22, 176, "out_cloak", worn(.35), flare=.085, folds=.014, waves=7, hem=ragged(64, .30, 15), grow=.018, neck=(.074, .076), shoulders=(sx + .046, .106), wide=1.0)
    cm.collar(b, top + .060, top - .095, "out_cloak", lambda u, v: (None, 1.1 - .2 * v), wide=1.0, neck=(.058, .062), out=(sx + .070, .122), folds=.007, waves=8, drop=2.1,
              hem=lambda u: ragged(65, .20, 20)(u) * (1 - .45 * ramp(cm.FRONT(u), .0, .25) * 0 - .35 * (1 - ramp(cm.FRONT(u), .05, .22))), fine=(280, 70))
    a = np.linspace(0, 2 * np.pi, 90, endpoint=False)
    ny = float(j["neck"][1])
    for i, (r, z, t) in enumerate(((.062, top + .052, .017), (.076, top + .032, .019), (.070, top + .012, .017))):
        b.band_round(np.stack([np.cos(a) * r * 1.08, np.sin(a) * r + ny - .006 - .012 * (np.sin(a) < 0) * i, z + .016 * np.sin(a) + .006 * np.sin(3 * a + 2 * i)], 1), t * (1 + .16 * np.sin(6 * a + 2 * i) + .07 * np.sin(13 * a)),
                     "out_wine", ["chest", "neck"], closed=True, sides=12)
    chest_y = folk.front(b, .03, .87)
    for k, (x, long, seed) in enumerate(((.034, .25, 66), (.006, .17, 67))):
        b.cloth(lambda u, v, x=x, long=long, k=k: (x + (u - .5) * (.046 + .02 * v), chest_y - .040 - .006 * k - .022 * np.sin(v * 1.8) - .008 * np.cos(u * 9), top - .005 - long * v),
                4, 9, (30, 80), "out_wine", ["chest", "spine"], lambda v: .16 * v, cm.trunk_in_the_way(b, .020, False) + cm.legs_in_the_way(b, .03, False), look=worn(.4), hem=ragged(seed, .22, 5), folds=lambda u, v: .003 * np.sin(u * 16))
    b.slot = "helmet"
    hood(b, c, "out_cloak", None, room=.030, seed=3)
    q = b.parts[-1]["p"]                                 # drawn forward over the brow, with a slack point behind
    up = ramp(q[:, 2], ez, c["crown"] + .02)
    brim = up * ramp(-q[:, 1], -face_y - .10, -face_y)
    q[:, 1] -= .032 * brim
    q[:, 2] -= .020 * brim
    low = ramp(q[:, 2], ez - .03, ez + .02) * (1 - ramp(q[:, 2], ez + .035, c["crown"] + .02))
    q[:, 1] += .030 * low * ramp(q[:, 1], .0, .09)
    b.slot = None
    # -- dark locks beside the face, and the brows
    dark = "#1d1512"
    knitted_brows(b, c, dark)
    x, y, z = p[f].mean(1).T
    temple = (part(w[f].mean(1), "head") > .7) & (np.abs(x) > ex * 1.2) & (z > ez + .022) & (z < ez + .055) & (y < ear_y - .02)
    if temple.any():
        q, n = b.sample(p, f[temple][:, [0, 1, 2]], int(300 / coarse ** 1.4))
        side = np.sign(q[:, 0])
        paths = b.grow(q, n * .5 + np.stack([side * .4, np.full(len(q), -.3), np.full(len(q), -.2)], 1), .075 * b.r.uniform(.6, 1.1, len(q)), (0, -.05, -1), .32, 10, .3)
        b.strands(paths, .0014 * coarse ** .6, "hair", ["head"], paint=dark)
    return b.finish()


# ---------------------------------------------------------------- shared by the three below

def over_the_torso(b, c, mat, low, high, lift, smooth=3, **more):
    """A vest or doublet around the trunk, between two heights."""
    return shell(b, c["body"], lambda m, mw: (m[:, 2] > low) & (m[:, 2] < high) & (part(mw, "pelvis", "spine", "chest") > .55), lift, mat, smooth=smooth, **more)


def cuffs(b, c, s, start, end, r0, r1, mat, look=None, frill=0.0):
    """A stiff cuff that opens towards the hand."""
    el, wr = b.j["elbow" + s], b.j["wrist" + s]
    b.surface(lambda u, v: cm.tube_at(el + (wr - el) * start, el + (wr - el) * end, r0, r1 + frill * np.sin(u * 2 * np.pi * 11), u, v), 120 if frill else 70, 14, mat, ["farm" + s, "hand" + s], wrap=True, look=look)


def gloves(b, c, mat, lift=.0022):
    shell(b, c["body"], lambda m, mw: part(mw, "handL", "handR") > .45, lift, mat)


def hair(b, c, where, layers, comb, turn=.34, curl=.2, points=11, clear=True, bones=("head", "neck", "chest"), out=.15, way=(0, .6, .1), parted=0.0, within=None):
    """Hair from the scalp: where(x, y, z) of the head's faces, and layers of (how many, colour, how long, how thick)."""
    p, f, w, ez, face_y, k = c["p"], c["f"], c["w"], c["ez"], c["face_y"], b.coarse
    x, y, z = p[f].mean(1).T
    on = (part(w[f].mean(1), "head") > .7) & where(x, y, z)
    skull = [(V([0, face_y + .064, ez + .009]), V([0, face_y + .084, ez + .009]), .0655)] if clear else []
    for count, colour, long, radius in layers:
        q, n = b.sample(p, f[on][:, [0, 1, 2]], int(count / k ** 1.6))
        side = np.sign(q[:, 0] + .004)
        ways = n * out + V(way) + np.stack([side * parted, 0 * side, 0 * side], 1)
        paths = b.grow(q, ways, long * b.r.uniform(.6, 1.12, len(q)), comb, turn, points, curl, skull)
        if within:                                       # without the locks that would come through a hood this wide
            paths = paths[~((np.abs(paths[..., 0]) > within) & (paths[..., 2] > c["mz"] - .035)).any(1)]
        b.strands(paths, radius * k ** .6, "hair", list(bones), paint=colour, soft=.05)


# ---------------------------------------------------------------- the Nobleman

NOBLEMAN = sided({M + "caucasian-male-young": .8, M + "caucasian-male-old": .2, M + "universal-male-young-maxmuscle-averageweight": .5, M + "universal-male-old-averagemuscle-averageweight": .25,
                  "torso/torso-vshape-incr": .45, "neck/measure-neck-height-incr": .25, "head/head-rectangular": .35, "chin/chin-prominent-incr": .4, "chin/chin-width-incr": .15, "nose/nose-hump-incr": .25,
                  "nose/nose-scale-vert-incr": .25, "nose/nose-scale-horiz-decr": .3, "eyebrows/eyebrows-angle-down": .25, "eyebrows/eyebrows-trans-down": .3},
                 cheek_cheek_bones_incr=.6, cheek_cheek_volume_decr=.3)
GOLD = "#a07a38"


def brocade(seed, edge=False, width=.034, length=.5, second=None):
    """Gold embroidery along the hem, and along the open edges."""
    def look(u, v, left=None):
        d = -left * length if left is not None else (1 - v) * length
        line = np.maximum(np.exp(-((d - width) / (width * .12)) ** 2), np.exp(-((d - width * .2) / (width * .12)) ** 2))
        leaf = (d > width * .3) & (d < width * .9) & (np.sin(u * 150 + seed + 2.4 * np.sin(d * 300)) > .1)
        mark = np.maximum(line, .7 * leaf)
        if edge:
            e = np.minimum(u, 1 - u)
            mark = np.maximum(mark, np.maximum(np.exp(-((e - .006) / .005) ** 2), np.exp(-((e - .036) / .004) ** 2)))
            mark = np.maximum(mark, .7 * ((e > .010) & (e < .032) & (np.sin(v * 130 + 2 * np.sin(e * 260)) > .2)))
        paint = np.zeros((len(u), 4))
        if second:
            paint = second(paint, u, v, left)
        return over(paint, GOLD, np.clip(mark, 0, 1) * .9), 1 - .30 * ramp(v, .5, 1.05)
    return look


def lion(paint, u, v, left):
    """The golden lion on the back of his cape."""
    x, y, mark = (u - .5) * .62, (.47 - v) * .76, np.zeros(len(u))
    for x0, y0, x1, y1, r in cm.LION:
        ax, ay, bx, by = x - x0 * .115, y - y0 * .115, (x1 - x0) * .115, (y1 - y0) * .115
        t = np.clip((ax * bx + ay * by) / (bx * bx + by * by), 0, 1)
        mark = np.maximum(mark, np.hypot(ax - t * bx, ay - t * by) < r * .115)
    return over(paint, GOLD, mark * .9)


def nobleman(coarse=1.0):
    finery()
    def groomed(p, w, c):
        x, y, z = p.T
        face = (part(w, "head") > .6) & (y < c["face_y"] + .07)
        jaw = ramp(c["mz"] - .004 - z, -.004, .010) * (z > c["mz"] - .055)
        out = over(np.zeros((len(p), 4)), "#20160f", jaw * face * .5)
        return over(out, "#20160f", .9 * (part(w, "head") > .6) * ramp(z - .55 * np.clip(y - c["face_y"] - .03, 0, 1) * -1, c["ez"] + .060, c["ez"] + .070))
    b, c = person(NOBLEMAN, 1.16, "noble_skin", 12, coarse, groomed, hands=1.04)
    j, p, f, w, body = b.j, c["p"], c["f"], c["w"], c["body"]
    ex, ez, mz, face_y, ear_y = c["ex"], c["ez"], c["mz"], c["face_y"], c["ear_y"]
    sx, top = abs(j["shoulderL"][0]), j["shoulderL"][2]
    rx, ry = waist(p, w, .675)
    b.slot = "chest"
    folk.shirt(b, c, "noble_coat", to=1.86, loose=.011)
    shell(b, body, lambda m, mw: (m[:, 2] < j["pelvis"][2] + .05) & (m[:, 2] > .28) & (part(mw, "pelvis", "spine", "thighL", "thighR", "shinL", "shinR") > .6), .006, "noble_wool", smooth=2)
    def lace(q):
        x, z = np.abs(q[:, 0]), q[:, 2]
        front = q[:, 1] < 0
        wide = .040 + .16 * ramp(z, .70, .90)
        mark = np.exp(-((x - .014) / .0035) ** 2) + np.exp(-((x - wide) / .0035) ** 2) + .8 * (np.sin(z * 190 + 3 * np.sin(x * 170)) > .35) * (x > .018) * (x < wide - .004)
        return over(np.zeros((len(q), 4)), GOLD, np.clip(mark, 0, 1) * front * .9)
    over_the_torso(b, c, "noble_coat", j["pelvis"][2] + .02, top + .012, .015)
    last = b.parts[-1]
    last["paint"] = lace(last["p"])
    for i in range(7):
        z = .68 + i * .030
        b.ball((0, folk.front(b, 0, z) - .019, z), .0055, "gold", cm.TORSO, n=7)
    cm.skirt(b, .685, .36, .080, "noble_coat", brocade(1, True, length=.32), open_=30, folds=.008, waves=7, fine=(300, 110), waist=(rx + .016, ry + .016), grow=.006)
    b.slot = "belt"
    cm.belt(b, .694, rx + .022, ry + .023, .040, .009, "north_leather", (0, 0), None)
    cm.belt(b, .672, rx + .030, ry + .030, .022, .008, "north_hide", (-.014, -.004), "gold", .020)
    b.slot = "boots"
    shell(b, body, lambda m, mw: (m[:, 2] < .345) & (part(mw, "shinL", "shinR", "footL", "footR", "thighL", "thighR") > .5), .013, "noble_boot", smooth=6)
    for s in "LR":
        shoe(b, c, s, "noble_boot", .004)
        kn, an = j["knee" + s], j["ankle" + s]
        fitted(b, c, "shin" + s, an + (kn - an) * .98, kn - an, .016, .034, .007, "noble_boot")
        fitted(b, c, "shin" + s, an + (kn - an) * .16, kn - an, .016, .012, .005, "north_leather")
    b.slot = "gloves"
    gloves(b, c, "noble_boot")
    for s in "LR":
        cuffs(b, c, s, .93, 1.10, .030, .038, "noble_lace", frill=.006)
        cuffs(b, c, s, .70, .97, .037, .047, "noble_coat", lambda u, v: (over(np.zeros((len(u), 4)), GOLD, np.clip(np.exp(-((v - .08) / .06) ** 2) + np.exp(-((v - .95) / .06) ** 2) + .6 * (np.sin(u * 60 + 3 * np.sin(v * 7)) > .6), 0, 1) * .9), None))
    b.slot = "chest"
    # -- the collar and the cravat
    ny = float(j["neck"][1])
    b.surface(lambda u, v: (lambda q: (q[0], q[1] + ny, q[2]))(cm.collar_at(u, v, top + .030, .054, .056, .050, 56)), 90, 16, "noble_coat", ["neck", "chest"],
              look=lambda u, v: (over(np.zeros((len(u), 4)), GOLD, np.clip(np.exp(-((v - .07) / .05) ** 2) + np.exp(-((np.minimum(u, 1 - u) - .012) / .012) ** 2), 0, 1) * .9), None))
    cm.ring(b, (0, ny - .004, top + .050), .050, .054, .034, .006, "noble_lace", ["neck"])
    for i, (dz, wide) in enumerate(((.030, .024), (.004, .032), (-.024, .028))):
        y = folk.front(b, 0, min(top + dz - .02, .92)) - .022
        b.surface(lambda u, v, y=y, dz=dz, wide=wide: ((u - .5) * 2 * wide * (.35 + .65 * v), y - .010 * v + .005 * np.sin(u * 2 * np.pi * 4) * v, top + dz - .036 * v), 46, 14, "noble_lace", ["chest", "neck"])
    b.disc((0, folk.front(b, 0, .90) - .040, top + .012), (0, -1, .2), .011, .006, "gold", ["chest", "neck"], spokes=0)
    b.slot = "shoulders"
    # -- the cape with the lion, thrown back over the shoulders, and its fur
    cm.cape(b, top + .024, .16, 190, "noble_wine", brocade(4, True, .045, .78, lion), flare=.095, folds=.014, waves=7, grow=.016, neck=(.078, .078), shoulders=(sx + .050, .112), wide=1.0)
    m = cm.collar(b, top + .060, top - .045, "north_hide", None, wide=1.0, neck=(.066, .068), out=(sx + .066, .120), folds=.005, waves=5, drop=2.3, tone=.6, hem=lambda u: .15 + .85 * ramp(cm.FRONT(u), .16, .40))
    mp, mf = m[0], m[1] if cm.up_facing(*m) else m[1][:, ::-1]
    keep = lambda q: ramp(q[:, 1] + .9 * np.abs(q[:, 0]) - .03, .0, .05)
    b.fur((mp, mf), 8000, .036, cm.SHOULDERS, (0, 0, -1), .55, .0020, keep, paint="#2e2927")
    b.fur((mp, mf), 3600, .030, cm.SHOULDERS, (0, 0, -1), .75, .0014, keep, paint="#6a625b")
    ends = []
    for k in (1, -1):
        y = folk.front(b, k * .08, top - .035) - .040
        b.disc((k * .084, y, top - .030), (k * .4, -1, .35), .020, .008, "gold", ["chest"], spokes=5)
        ends.append(y - .006)
    y = folk.front(b, 0, .86) - .030
    cm.chain(b, [(.084, ends[0], top - .036), (.045, y + .002, .872), (0, y, .858), (-.045, y + .002, .872), (-.084, ends[1], top - .036)], .0065, "gold", ["chest"], 15)
    b.slot = None
    # -- dark wavy hair to the collar, a short beard
    dark, warm = "#21170f", "#3a291b"
    folk.brows(b, c, dark, 1.1 * coarse ** .5)
    k = coarse ** 1.4
    folk.beard(b, c, ((int(1100 / k), dark, .017, .0011 * coarse ** .5), (int(500 / k), warm, .019, .0009 * coarse ** .5)), 1.0)
    b.slot = "helmet"
    hair(b, c, lambda x, y, z: (z > ez + .052 - .9 * (y - face_y - .035).clip(0, 1)) | ((y > ear_y + .004) & (z > mz + .004)), ((3600, dark, .092, .0018), (1300, warm, .088, .0012)), (0, .10, -1), .32, .22, 12, out=.2, way=(0, .62, .30), parted=.42)
    return b.finish()


# ---------------------------------------------------------------- the Acolyte

ACOLYTE = sided({M + "caucasian-male-old": 1.0, M + "universal-male-old-averagemuscle-averageweight": .7, M + "universal-male-old-maxmuscle-averageweight": .3, "torso/torso-scale-horiz-incr": .25,
                 "head/head-square": .2, "nose/nose-hump-incr": .4, "nose/nose-scale-horiz-incr": .2, "eyebrows/eyebrows-trans-down": .45, "eyebrows/eyebrows-trans-forward": .4, "mouth/mouth-angles-down": .35,
                 "neck/neck-scale-horiz-incr": .25, "mouth/mouth-laugh-lines-in": .6},
                cheek_cheek_bones_incr=.7, cheek_cheek_volume_decr=.7, cheek_cheek_inner_decr=.4, eyes_eye_bag_incr=.6, arms_lowerarm_muscle_incr=.4)


def red_cross(paint, u, v, left):
    """The dark red cross on his scapular, worn with age, and the lines along its edges."""
    x, e = np.abs(u - .5), np.minimum(u, 1 - u)
    mark = (x < .085) & (v > .18) & (v < .74) | (np.abs(v - .32) < .030) & (x < .30) | (e > .03) & (e < .07)
    return over(paint, "#571713", mark * (.74 + .26 * np.sin(u * 40 + 9 * v) * np.sin(v * 70)) * .9)


def acolyte(coarse=1.0):
    finery()
    def scars(p, w, c):
        x, y, z = p.T
        head = part(w, "head") > .6
        out = over(np.zeros((len(p), 4)), "#3b322d", head * .40 * ramp(z - .5 * np.clip(y - c["face_y"] - .03, 0, 1) * -1, c["ez"] + .052, c["ez"] + .064))
        for x0, lean, lo, hi in ((.022, .5, .045, .085), (-.030, -.3, -.018, .024), (-.010, .8, .060, .095)):
            out = over(out, "#4d2620", head * .8 * np.exp(-((x - x0 - lean * (z - c["ez"] - lo)) / .0016) ** 2) * (z > c["ez"] + lo) * (z < c["ez"] + hi) * (y < c["face_y"] + .08))
        return out
    b, c = person(ACOLYTE, 1.14, "aco_skin", 13, coarse, scars, hands=1.08)
    j, p, f, w, body = b.j, c["p"], c["f"], c["w"], c["body"]
    ex, ez, mz, face_y = c["ex"], c["ez"], c["mz"], c["face_y"]
    sx, top, ny = abs(j["shoulderL"][0]), j["shoulderL"][2], float(j["neck"][1])
    rx, ry = waist(p, w, .675)
    b.slot = "chest"
    folk.trousers(b, c, "aco_wool")
    folk.shirt(b, c, "aco_habit", to=.95, loose=.013)
    b.slot = "boots"
    shell(b, body, lambda m, mw: (m[:, 2] < .20) & (part(mw, "shinL", "shinR", "footL", "footR") > .5), .012, "out_boot", smooth=6)
    for s in "LR":
        shoe(b, c, s, "out_boot")
        el, wr = j["elbow" + s], j["wrist" + s]
        b.slot = "gloves"                                # linen wound around the forearms
        near = p[part(w, "farm" + s) > .7]
        for i in range(9):
            at = el + (wr - el) * (.26 + i * .085)
            slab = near[np.abs((near - at) @ unit(wr - el)) < .012]
            r = float(np.median(np.linalg.norm(np.cross(slab - at, unit(wr - el)), axis=1))) + .004
            cm.ring(b, at, r, r, .021, .004, "aco_wrap", ["farm" + s], (.006 * (-1) ** i, .004), axis=el - wr, count=30)
        b.slot = "chest"
        cm.sleeve(b, s, -.06, 1.62, .052, .066, "aco_habit", worn(.3), hem=ragged(31, .12, 9), loose=.11, droop=.060, folds=.006)
        b.slot = "boots"
    b.slot = "chest"
    cm.skirt(b, .70, .075, .100, "aco_habit", worn(.55), hem=ragged(32, .10, 30), folds=.012, waves=11, fine=(300, 170), down=16, grow=.010, loose=.34, waist=(rx + .016, ry + .016))
    for angle in (0, 180):
        cm.strip(b, angle, .70, .13, .125, "aco_linen", seed=3 + angle, flare=.145, waist=(rx + .038, ry + .042), look=lambda u, v, left=None: (red_cross(np.zeros((len(u), 4)), u, v, left), 1 - .5 * ramp(v, .5, 1.05)),
                 hem=ragged(35 + angle, .10, 9), fine=(70, 170), grow=.062)
    shell(b, body, lambda m, mw: (np.abs(m[:, 0]) < .070) & (m[:, 2] > .69) & (m[:, 2] < top + .03) & (part(mw, "pelvis", "spine", "chest") > .5), .024, "aco_linen", smooth=8)
    b.slot = "belt"
    cm.belt(b, .706, rx + .034, ry + .037, .034, .009, "north_leather", (0, 0), "silver", .026, spokes=2)
    a = np.linspace(0, 2 * np.pi, 90, endpoint=False)
    for off in (0, .008):
        b.band_round(np.stack([np.cos(a) * (rx + .042), np.sin(a) * (ry + .045), .680 - off + .004 * np.cos(a)], 1), .0052, "aco_rope", ["pelvis", "spine"], closed=True)
    from clay import resample
    for x, z in ((-.045, .46), (-.060, .50)):
        y = -ry - .050
        b.band_round(resample([(x, y, .675), (x - .004, y - .024, .62), (x - .006, y - .036, .56), (x - .008, y - .046, z)], 24), .0045, "aco_rope", ["pelvis", "thighR"])
        b.ball((x - .008, y - .046, z - .004), (.008, .008, .014), "aco_rope", ["pelvis", "thighR"], n=8)
    b.slot = "shoulders"
    # -- the cowl on his shoulders, its hood hanging down behind
    cm.collar(b, top + .062, top - .105, "aco_cowl", lambda u, v: (None, 1.1 - .25 * v), wide=1.0, neck=(.058, .062), out=(sx + .072, .130), folds=.008, waves=9, drop=1.9, hem=ragged(36, .24, 22), fine=(300, 90))
    for i, (r, z, t) in enumerate(((.064, top + .056, .018), (.078, top + .038, .020), (.060, top + .074, .012))):
        b.band_round(np.stack([np.cos(a) * r * 1.10, np.sin(a) * r + ny, z + .012 * np.sin(a) + .003 * np.sin(5 * a + i)], 1), t * (1 + .15 * np.sin(7 * a + 2 * i)), "aco_cowl", ["chest", "neck"], closed=True, sides=12)
    back = max(float(b.torso_tree[1][np.abs(b.torso_tree[1][:, 2] - .86) < .03][:, 1].max()), .08)
    b.surface(lambda u, v: ((u - .5) * 2 * .088 * np.sin(np.clip(1.15 - v, 0, 1) * np.pi / 2) ** .7, back + .010 + .050 * np.sin(v * np.pi) * (1 - (2 * u - 1) ** 2), top + .050 - .21 * v), 60, 50, "aco_cowl", ["chest"])
    b.slot = "chest"
    # -- prayer beads with a cross
    a = np.linspace(-1.75, 1.75, 21)
    for x, z in zip(np.sin(a) * .098, top + .040 - .150 * np.cos(a / 2) ** 2):
        b.ball((x, folk.front(b, x, min(z, .92)) - .050 - .010 * (np.abs(x) > .06), z), .0095, "wood", ["chest"], n=9)
    cm.cross(b, (0, folk.front(b, 0, .78) - .046, .785), .024, .0044, "silver", ["chest"])
    b.slot = None
    # -- his short grey beard
    grey, pale = "#4c453e", "#857c70"
    folk.brows(b, c, "#4a423b", 1.3 * coarse ** .5)
    k = coarse ** 1.4
    folk.beard(b, c, ((int(1300 / k), grey, .036, .0012 * coarse ** .5), (int(800 / k), pale, .042, .0009 * coarse ** .5)), 1.0)
    return b.finish()


# ---------------------------------------------------------------- the Mystic

MYSTIC = {M + "caucasian-female-young": 1.0, M + "universal-female-young-averagemuscle-averageweight": 1.0, "head/head-oval": .6, "nose/nose-scale-horiz-decr": .4, "nose/nose-hump-incr": .1,
          "chin/chin-width-decr": .4, "neck/measure-neck-height-incr": .4, "mouth/mouth-lowerlip-volume-incr": .3, "mouth/mouth-angles-down": .25, "eyebrows/eyebrows-angle-down": .35}
sided(MYSTIC, cheek_cheek_bones_incr=.6, cheek_cheek_volume_decr=.5)


def sun_sign(paint, u, v, left):
    """The golden sun on the back of her cape."""
    x, y = (u - .5) * .62, (v - .38) * .80
    r, a = np.hypot(x, y), np.arctan2(y, x)
    mark = (np.abs(r - .048) < .006) | (np.abs(r - .025) < .005) | (r > .055) & (r < .088 + .034 * (np.cos(a * 4) > .9)) & (np.cos(a * 12) > .7) | (np.abs(x) < .004) & (y > .09) & (y < .30)
    return over(paint, GOLD, mark * .9)


def mystic(coarse=1.0):
    finery()
    def kohl(p, w, c):
        """Dark eyes, with paint running down under them, and dark lips."""
        x, y, z = p.T
        ax, h, ex = np.abs(x), z - c["ez"], c["ex"]
        face = (part(w, "head") > .6) & (y < c["face_y"] + .05)
        out = over(np.zeros((len(p), 4)), "#100b0e", face * .85 * np.exp(-((ax - ex) / .015) ** 2 - ((h - .002) / .0075) ** 2))
        for off, low in ((-.006, -.030), (.001, -.040), (.008, -.022)):
            out = over(out, "#130e17", face * .8 * np.exp(-((ax - ex - off) / .0016) ** 2) * (h < 0) * (h > low))
        out = over(out, "#4f1f28", face * .8 * (np.abs(z - c["mz"]) < .008) * (ax < ex * .75))
        return over(out, "#150f11", .95 * (part(w, "head") > .6) * ramp(h - .55 * np.clip(y - c["face_y"] - .03, 0, 1) * -1, .050, .058))
    b, c = person(MYSTIC, 1.09, "mys_skin", 14, coarse, kohl)
    j, p, f, w, body = b.j, c["p"], c["f"], c["w"], c["body"]
    ex, ez, mz, face_y, ear_y = c["ex"], c["ez"], c["mz"], c["face_y"], c["ear_y"]
    sx, top, hip = abs(j["shoulderL"][0]), j["shoulderL"][2], j["pelvis"][2] + .075
    rx, ry = waist(p, w, hip)
    b.slot = "boots"
    shell(b, body, lambda m, mw: (m[:, 2] < .22) & (part(mw, "shinL", "shinR", "footL", "footR") > .5), .009, "noble_boot", smooth=6)
    for s in "LR":
        shoe(b, c, s, "noble_boot", .002)
    b.slot = "chest"
    folk.trousers(b, c, "mys_gown")
    # -- the gown, low at the neck, with a corset laced in gold over it
    over_the_torso(b, c, "mys_gown", hip - .04, top - .050, .007)
    over_the_torso(b, c, "mys_corset", hip - .03, top - .115, .013)
    q = b.parts[-1]
    low, high = q["p"][:, 2].min(), q["p"][:, 2].max()
    q["paint"] = over(np.zeros((len(q["p"]), 4)), GOLD, .9 * np.clip(np.exp(-((q["p"][:, 2] - high + .008) / .005) ** 2) + np.exp(-((q["p"][:, 2] - low - .006) / .005) ** 2), 0, 1))
    for i in range(6):
        z = top - .135 - i * .021
        y = folk.front(b, 0, z) - .017
        for k in (1, -1):
            b.band_round(V([(k * .015, y + .002, z), (0, y - .003, z - .009), (-k * .015, y + .002, z - .018)]), .0022, "gold", cm.TORSO, tone=.8)
    for s in "LR":
        el, wr = j["elbow" + s], j["wrist" + s]
        b.slot = "gloves"
        for t in (.84, .92):
            cm.ring(b, el + (wr - el) * t, .024, .024, .009, .004, "gold", ["farm" + s], axis=el - wr, count=26)
        b.slot = "chest"
        cm.sleeve(b, s, -.10, 1.70, .046, .074, "mys_violet", brocade(6, False, .030, .30), loose=.20, droop=.125, folds=.006, fine=(150, 130), across=18, hem=lambda u: .86 + .14 * (.5 + .5 * np.sin(u * 2 * np.pi)))
    cm.skirt(b, hip - .005, .045, .125, "mys_gown", brocade(2, False, .022, .58), folds=.012, waves=12, fine=(320, 180), down=16, waist=(rx + .010, ry + .010), loose=.36, hem=ragged(51, .05, 30))
    cm.skirt(b, hip + .002, .075, .148, "mys_violet", brocade(3, True, .040, .56), open_=74, folds=.013, waves=9, fine=(320, 180), down=16, waist=(rx + .018, ry + .018), grow=.010, loose=.38, hem=ragged(52, .14, 22))
    cm.strip(b, 0, hip, .20, .058, "mys_violet", seed=8, flare=.130, waist=(rx + .024, ry + .026), grow=.02, fine=(40, 120), hem=lambda u: 1 - .16 * np.abs(2 * u - 1),
             look=lambda u, v, left=None: (over(np.zeros((len(u), 4)), GOLD, np.clip(((np.minimum(u, 1 - u) < .11) & (np.minimum(u, 1 - u) > .05)) + (np.abs(np.abs(u - .5) - .16 * np.abs(np.sin(v * 24))) < .035), 0, 1) * .85), 1 - .3 * v))
    b.slot = "belt"
    cm.belt(b, hip + .010, rx + .022, ry + .023, .030, .008, "north_leather", (0, 0), "gold", .021, spokes=4)
    cm.belt(b, hip - .024, rx + .036, ry + .036, .018, .007, "north_hide", (.018, -.004), None)
    cm.pouch(b, 58, hip - .045, rx + .034, ry + .034, (.022, .014, .026), mat="north_leather")
    for a, drop in ((-52, .050), (-30, .036), (34, .040)):
        x, y = math.sin(math.radians(a)) * (rx + .042), -math.cos(math.radians(a)) * (ry + .044)
        cm.chain(b, [(x, y, hip - .030), (x * 1.06, y * 1.06, hip - .030 - drop)], .0045, "gold", ["pelvis"], 7)
        b.disc((x * 1.07, y * 1.07, hip - .042 - drop), (x, y, .1), .012, .004, "gold", ["pelvis"], spokes=4)
    b.slot = "shoulders"
    # -- the mantle with its sun brooch, and the long cape
    cm.cape(b, top + .022, .10, 196, "mys_violet", brocade(5, True, .045, .80, sun_sign), flare=.100, folds=.015, waves=7, hem=ragged(53, .12, 20), grow=.020, neck=(.074, .076), shoulders=(sx + .050, .108), wide=1.0)
    cm.collar(b, top + .078, top - .100, "mys_violet", lambda u, v: brocade(7, False, .030, .17)(u, v, v - 1), wide=1.0, neck=(.056, .060), out=(sx + .072, .124), folds=.006, waves=9, drop=1.9, fine=(300, 80),
              hem=lambda u: .55 + .45 * ramp(cm.FRONT(u), .03, .28))
    cm.sun(b, (0, folk.front(b, 0, top - .055) - .040, top - .045), .026, ["chest"])
    # -- long black hair out of the hood, two thin braids with gold
    raven, cool = "#171012", "#2a1e24"
    b.slot = "helmet"
    hair(b, c, lambda x, y, z: (z > ez + .040 - .6 * np.clip(y - face_y - .03, 0, 1)) & (y < ear_y - .004), ((3800, raven, .26, .0017), (1400, cool, .25, .0012)), (0, -.16, -1), .34, .12, 15, out=.02, way=(0, -.10, -.35), parted=.80, within=.070)
    folk.hood(b, c, "mys_violet", GOLD, room=.030, seed=4)
    for k in (1, -1):
        b.braid([(k * .050, face_y + .040, ez - .020), (k * .060, face_y + .020, mz - .045), (k * .062, folk.front(b, k * .06, .84) - .045, .84), (k * .066, folk.front(b, k * .06, .76) - .050, .74)], .0080, "hair", ["head", "chest"], paint=cool)
        cm.ring(b, (k * .065, folk.front(b, k * .06, .76) - .050, .762), .0090, .0090, .010, .004, "gold", ["chest"], count=16)
    b.slot = None
    folk.brows(b, c, raven, .8 * coarse ** .5)
    return b.finish()


def finery():
    """The cloth and skin of the three above."""
    materials()
    PICTURES.update(
        noble_skin=dict(PICTURES["north_skin"], tint=(.84, .78, .75)), aco_skin=dict(PICTURES["skin_old"], tint=(.74, .68, .65)), mys_skin=dict(PICTURES["skin_woman"], tint=(.86, .82, .83)),
        noble_coat=folk.cloth("#201e25"), noble_wool=folk.cloth("#242126"), noble_wine=folk.cloth("#4f121c"), noble_lace=folk.cloth("#a39a88"), noble_boot=folk.hide("#1b1614", .5),
        aco_habit=folk.cloth("#4f4638"), aco_cowl=folk.cloth("#594f40"), aco_wool=folk.cloth("#2b2723"), aco_linen=folk.cloth("#948b78"), aco_wrap=folk.cloth("#7b705d"), aco_rope=folk.cloth("#75654a"),
        mys_gown=folk.cloth("#1e141e"), mys_violet=folk.cloth("#3b1c46"), mys_corset=folk.hide("#1d1517", .5))
