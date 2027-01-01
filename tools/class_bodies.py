"""The Outcast, and later the Nobleman, the Acolyte and the Mystic, rebuilt like the Northborn (northborn.py):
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
from northborn import M, SHAFT, normals, part, shell, waist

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


def person(shapes, height, skin, seed, coarse, paint=None, arms=1.0, hands=1.0):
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
    b, c = person(OUTCAST, 1.15, "out_skin", 15, coarse, stubble, arms=1.0, hands=1.06)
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
    folk.hood(b, c, "out_cloak", None, room=.030, seed=3)
    q = b.parts[-1]["p"]                                 # drawn forward over the brow, with a slack point behind
    up = ramp(q[:, 2], ez, c["crown"] + .02)
    q[:, 1] -= .030 * up * ramp(-q[:, 1], -face_y - .09, -face_y - .01)
    q[:, 2] -= .010 * up * ramp(-q[:, 1], -face_y - .05, -face_y + .01)
    back = up * ramp(q[:, 1], .01, .09)
    q[:, 1] += .034 * back
    q[:, 2] += .010 * back
    b.slot = None
    # -- dark locks beside the face, and the brows
    dark = "#1d1512"
    folk.brows(b, c, dark, 1.3 * coarse ** .5)
    x, y, z = p[f].mean(1).T
    temple = (part(w[f].mean(1), "head") > .7) & (np.abs(x) > ex * 1.2) & (z > ez + .022) & (z < ez + .055) & (y < ear_y - .02)
    if temple.any():
        q, n = b.sample(p, f[temple][:, [0, 1, 2]], int(300 / coarse ** 1.4))
        side = np.sign(q[:, 0])
        paths = b.grow(q, n * .5 + np.stack([side * .4, np.full(len(q), -.3), np.full(len(q), -.2)], 1), .075 * b.r.uniform(.6, 1.1, len(q)), (0, -.05, -1), .32, 10, .3)
        b.strands(paths, .0014 * coarse ** .6, "hair", ["head"], paint=dark)
    return b.finish()
