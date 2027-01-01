"""The Northborn, built on a real human body (human.py) with photographed skin and leather.

Fitted clothes are cut from the body's own surface, so they follow it exactly.
"""
import math
import os
import numpy as np
from scipy.spatial import cKDTree
import class_models as cm
import human
from character_parts import Builder, PICTURES, ART, linear, ragged, ramp
from character_rig import BONES, INDEX, SIDES, unit

V = np.array
M = "macrodetails/"
SHAFT = .0155                     # how thick the handles are that the fingers close around, at the campfire
SHAPES = {M + "caucasian-male-young": .45, M + "caucasian-male-old": .55, M + "universal-male-young-maxmuscle-averageweight": .75, M + "universal-male-old-maxmuscle-averageweight": .45,
          M + "proportions/male-young-maxmuscle-averageweight-idealproportions": .7,
          "torso/torso-muscle-pectoral-incr": .8, "torso/torso-muscle-dorsi-incr": .7, "torso/torso-vshape-incr": .5, "torso/torso-scale-horiz-incr": .5, "torso/torso-scale-depth-incr": .25, "stomach/stomach-tone-incr": 1.,
          "neck/neck-scale-horiz-incr": .6, "neck/neck-scale-depth-incr": .5, "neck/measure-neck-height-decr": .4,
          "head/head-square": .35, "head/head-scale-depth-incr": .2, "chin/chin-width-incr": .45, "chin/chin-prominent-incr": .4, "chin/chin-bones-incr": .5,
          "nose/nose-hump-incr": .45, "nose/nose-scale-vert-incr": .15, "nose/nose-scale-horiz-incr": .35, "nose/nose-base-down": .2,
          "eyebrows/eyebrows-angle-down": .9, "eyebrows/eyebrows-trans-down": .7, "eyebrows/eyebrows-trans-forward": .6, "forehead/forehead-temple-decr": .3,
          "mouth/mouth-angles-down": .4, "mouth/mouth-lowerlip-volume-decr": .3, "mouth/mouth-upperlip-volume-decr": .4, "mouth/mouth-laugh-lines-in": .6}
for _s in "lr":
    for _n, _a in (("arms/%s-upperarm-muscle-incr", .9), ("arms/%s-upperarm-shoulder-muscle-incr", .9), ("arms/%s-lowerarm-muscle-incr", .8), ("legs/%s-upperleg-muscle-incr", .5),
                   ("legs/%s-lowerleg-muscle-incr", .6), ("hands/%s-hand-scale-incr", .4), ("cheek/%s-cheek-bones-incr", .6), ("cheek/%s-cheek-volume-decr", .5),
                   ("cheek/%s-cheek-inner-decr", .3), ("eyes/%s-eye-bag-incr", .3), ("eyes/%s-eye-height2-decr", .2)):
        SHAPES[_n % _s] = _a


def tinted(file, colour):
    """The tint that turns a photograph's average colour into this one."""
    from PIL import Image
    a = np.asarray(Image.open(os.path.join(ART, file)).convert("RGB"), float) / 255
    a = np.where(a < .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
    return tuple(linear(colour) / a.reshape(-1, 3).mean(0))


def pictures():
    PICTURES.update(
        north_skin=dict(colour="skin_north.jpg", normal="skin_north_nrm.jpg", tint=(.80, .76, .74), rough=.52, round=True, dirt=(.82, 1.06)),
        north_eye=dict(colour="eye_blue.png", rough=.1, dirt=(1, 1), round=True),
        north_leather=dict(colour="Leather030.jpg", height="Leather030_h.jpg", size=.16, tint=tinted("Leather030.jpg", "#4a3122"), rough=.55),
        north_hide=dict(colour="Leather026.jpg", height="Leather026_h.jpg", size=.14, tint=tinted("Leather026.jpg", "#2a1e17"), rough=.62),
        north_wool=dict(colour="Fabric030.jpg", height="Fabric030_h.jpg", size=.12, tint=tinted("Fabric030.jpg", "#2c2a2a"), rough=.95),
        north_steel=dict(colour="Metal046B.jpg", size=.15, tint=tinted("Metal046B.jpg", "#7a7c7e"), rough=.42, metal=.85, dirt=(.5, 1.2)))


def normals(p, f):
    n = np.zeros_like(p)
    face = np.cross(p[f[:, 2]] - p[f[:, 0]], p[f[:, 3]] - p[f[:, 1]])
    for i in range(4):
        np.add.at(n, f[:, i], face)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def scowl(p, head, ex, ez):
    """Knits the brows in place: down and forward towards the nose, up at the temples, and the lids half closed."""
    x, up = np.abs(p[:, 0]) / ex, p[:, 2] - ez
    on = head * (p[:, 1] < p[head, 1].min() + .07)
    ridge = on * np.exp(-((up - .014) / .0085) ** 2)
    inner, outer = np.exp(-((x - .45) / .5) ** 2), np.exp(-((x - 1.75) / .45) ** 2)
    p[:, 2] += ridge * (.0035 * outer - .0060 * inner)
    p[:, 1] -= ridge * .0035 * inner


def shell(b, body, where, off, mat, smooth=0, thick=None, tone=None, paint=None):
    """A garment cut from the body: the faces where(middle, weights) picks, lifted off the skin."""
    p, f, w = body
    mid, mw = p[f].mean(1), w[f].mean(1)
    on = where(mid, mw)
    used, back = np.unique(f[on], return_inverse=True)
    q, g, qw = p[used], back.reshape(-1, 4), w[used]
    n = normals(p, f)[used]
    if smooth:                                           # such as boots, which must not show toes
        ends = np.concatenate([g[:, [0, 1]], g[:, [1, 2]], g[:, [2, 3]], g[:, [3, 0]]])
        ends = np.concatenate([ends, ends[:, ::-1]])
        count = np.bincount(ends[:, 0], minlength=len(q))[:, None]
        for _ in range(smooth):
            total = np.zeros_like(q)
            np.add.at(total, ends[:, 0], q[ends[:, 1]])
            q = total / np.maximum(count, 1)
        n = normals(q, g)
    q = q + n * (off if thick is None else thick(q))[..., None] if thick is not None else q + n * off
    q[:, 2] = np.maximum(q[:, 2], .002)
    b.add(q, g, mat, w=qw, tone=tone, paint=paint(q) if callable(paint) else paint)
    return q, g


def part(w, *names):
    return sum(w[..., INDEX[n]] for n in names)


def waist(p, w, z):
    """Half the width and depth of the trunk at a height."""
    trunk = part(w, "pelvis", "spine", "chest", "thighL", "thighR") > .8
    q = p[trunk & (np.abs(p[:, 2] - z) < .012)]
    return float(np.abs(q[:, 0]).max()), float((q[:, 1].max() - q[:, 1].min()) / 2)


def northborn(coarse=1.0, arms=1.24, hands=1.34):
    pictures()
    b = Builder(coarse=coarse, seed=11)
    d = human.body(SHAPES, arms=arms, hands=hands, shaft=SHAFT)
    b.j = d["j"]
    j, marks = b.j, d["marks"]
    p, f, w, uv, used = human.tidy(d)
    b.body_points, b.body_used = p, used
    eye, mouth = marks["eyeL"], marks["mouth"]
    ex = abs(eye[0])
    ez = eye[2]
    mz = ez - .046                                       # the line between the lips
    front = p[:, 1].copy()
    scowl(p, part(w, "head") > .5, ex, ez)
    face_y = float(p[(np.abs(p[:, 2] - mz) < .006) & (np.abs(p[:, 0]) < .01)][:, 1].min())
    woad = linear("#1d2f42")

    def blue(q, a):
        out = np.zeros((len(q), 4))
        out[:, :3], out[:, 3] = woad, np.clip(a, 0, .82)
        return out
    # War paint across the eyes, bands around the arms, knotwork lines on the chest and shoulders.
    x, y, z = p.T
    ax = np.abs(x)
    head = part(w, "head") > .5
    paint = head * (y < face_y + .05) * (np.exp(-((ax - ex * 1.05 - .10 * (z - ez)) / .0085) ** 4) * (z > mz - .004) * (z < ez + .045) * .9 * (x > 0)
                                         + np.exp(-((z - ez - .004) / .009) ** 4) * (x < -.004) * (ax < ex * 2.2) * .55)
    for s, k in SIDES.items():
        sh, el = j["shoulder" + s], j["elbow" + s]
        t = (p - sh) @ (el - sh) / ((el - sh) @ (el - sh))
        on = part(w, "uarm" + s) > .5
        ang = np.arctan2(y - sh[1], (x - sh[0]) * k)
        paint += on * (np.exp(-((t - .50) / .045) ** 4) + np.exp(-((t - .64) / .022) ** 4) + np.exp(-((t - .28 - .08 * np.abs(np.sin(ang * 2.5))) / .022) ** 2)) * .72
    chest = (part(w, "chest", "spine", "clavL" if "clavL" in BONES else "chest") > .4) & (y < 0)
    paint += chest * (x < 0) * .6 * (np.exp(-((ax - .045 - .45 * np.abs(z - .85)) / .006) ** 2) + np.exp(-((ax - .070 - .40 * np.abs(z - .85)) / .0045) ** 2)) * (z > .76) * (z < .93)
    b.add(p, f, "north_skin", w=w, uv=uv, paint=blue(p, paint))
    b.torso_tree = None
    mid = p[f].mean(1)
    fn = normals(p, f)[f].mean(1)
    trunk = (part(w[f].mean(1), "pelvis", "spine", "chest", "neck") > .6) & (mid[:, 2] < j["neck"][2])
    b.torso_tree = (cKDTree(mid[trunk]), mid[trunk], fn[trunk])
    for side in "lr":
        q, ff, uu, ww = human.proxy(os.path.join(human.DATA, "eyes", "low-poly.mhclo"), d)
        break
    b.add(q, ff, "north_eye", w=ww, uv=uu)
    body = (p, f, w)

    # -- trousers, boots, bracers
    b.slot = "chest"
    hi = j["pelvis"][2] + .045
    shell(b, body, lambda m, mw: (m[:, 2] < hi) & (m[:, 2] > .17) & (part(mw, "pelvis", "spine", "thighL", "thighR", "shinL", "shinR") > .6), .005, "north_wool")
    b.slot = "boots"
    shell(b, body, lambda m, mw: (m[:, 2] < .235) & (part(mw, "shinL", "shinR", "footL", "footR") > .5), .011, "north_hide", smooth=5)
    for s in "LR":
        kn, an = j["knee" + s], j["ankle" + s]
        for i, t in enumerate((.16, .34, .52)):
            c = an + (kn - an) * t
            r = .039 + .022 * t
            cm.ring(b, c + [0, .004, 0], r, r * 1.08, .013, .006, "north_leather", ["shin" + s], (.012 * (-1) ** i, .006))
        cuff = b.limbs([(an + (kn - an) * .60, an + (kn - an) * .74, .056, .060)], "fur", ["shin" + s], .006)
        b.fur(cuff, 1100, .050, ["shin" + s], (0, 0, -1), .45, .0032, paint="#4a3d30")
    b.slot = "gloves"
    for s in "LR":
        el, wr = j["elbow" + s], j["wrist" + s]
        along = lambda m, el=el, wr=wr: (m - el) @ (wr - el) / ((wr - el) @ (wr - el))
        shell(b, body, lambda m, mw, s=s, along=along: (part(mw, "farm" + s) > .6) & (along(m) > .22) & (along(m) < .97), .0065, "north_leather")
        near = p[part(w, "farm" + s) > .7]
        for t in (.25, .52, .78, .95):
            c = el + (wr - el) * t
            slab = near[np.abs((near - c) @ unit(wr - el)) < .012]
            r = float(np.median(np.linalg.norm(np.cross(slab - c, unit(wr - el)), axis=1))) + .0085
            cm.ring(b, c, r, r, .011, .004, "north_hide", ["farm" + s], axis=el - wr, count=40)
            for k in range(3):
                a = -1.2 + k * 1.2
                side = unit(np.cross(wr - el, [0, 1.0, 0])) * SIDES[s]
                out = side * math.cos(a) + np.array([0, math.sin(a) - .0, 0])
                b.ball(c + unit(out) * (r + .004), .0035, "north_steel", ["farm" + s], n=8)

    # -- the skirts, belts and straps
    rx, ry = waist(p, w, .675)
    b.slot = "chest"
    cm.skirt(b, .66, .34, .070, "north_wool", None, hem=ragged(21, .26, 20), folds=.009, waves=10, waist=(rx + .004, ry + .004))
    for i, a in enumerate((-24, 24, 76, -76, 128, -128, 180)):
        cm.strip(b, a, .655, .35 if i < 2 else .39, .058, "north_leather" if i % 2 else "north_hide", seed=i, flare=.078, waist=(rx + .016, ry + .016))
    cm.strip(b, 0, .655, .31, .072, "north_hide", seed=9, flare=.082, waist=(rx + .018, ry + .018))
    b.slot = "belt"
    band = b.surface(lambda u, v: (np.cos(u * 2 * np.pi) * (rx + .012 + .012 * v), np.sin(u * 2 * np.pi) * (ry + .012 + .012 * v) + .004, .690 - .062 * v), 60, 8, "fur", ["pelvis", "spine"], wrap=True)
    b.fur((band[0], band[1][:, ::-1]), 1500, .046, ["pelvis", "spine"], (0, 0, -1), .55, .0032, paint="#3b3028")
    cm.belt(b, .692, rx + .018, ry + .018, .040, .010, "north_leather", (.004, 0), "north_steel", .034, spokes=8)
    cm.belt(b, .655, rx + .030, ry + .028, .024, .009, "north_hide", (-.022, -.006), None)
    cm.pouch(b, -62, .628, rx + .022, ry + .022, mat="north_leather")
    cm.pouch(b, 52, .622, rx + .022, ry + .022, (.020, .014, .026), mat="north_hide")
    b.slot = "chest"
    sx = abs(j["shoulderL"][0])
    for side, mat, wide in ((1, "north_leather", .030), (-1, "north_hide", .024)):
        k = side
        for back in (-1, 1):
            b.band([(k * sx * .9, .0, .93), (k * .085, back * .09, .875), (0, back * .11, .81), (-k * .08, back * .09, .74), (-k * .13, .0, .70)], wide, .008, mat, cm.TORSO, snap=.008 + .002 * (k < 0), count=80)
    for k, z in ((1, .874), (-1, .72)):
        near = b.torso_tree[1][np.argmin(np.linalg.norm(b.torso_tree[1] - [k * .08, -.2, z], axis=1))]
        b.disc(near + [0, -.014, 0], (k * .25, -1, .2), .012, .005, "north_steel", ["chest"], spokes=4)

    # -- the mantle of fur, the cloak behind, the brooch
    b.slot = "shoulders"
    top = j["shoulderL"][2]
    m = cm.collar(b, top + .062, top - .050, "north_hide", None, wide=1.0, neck=(.062, .066), out=(sx + .082, .122), folds=.006, waves=5, drop=2.4, tone=.6,
                  hem=lambda u: 1 - .55 * ramp(.30 - np.abs(((u + .5) % 1) - .5) * 2, 0, .20))
    mp, mf = m[0], m[1]
    if (np.cross(mp[mf[:, 1]] - mp[mf[:, 0]], mp[mf[:, 2]] - mp[mf[:, 0]]) @ V([0, 0, 1.0])).sum() < 0:
        mf = mf[:, ::-1]
    keep = lambda q: 1.0 - .85 * (np.abs(q[:, 0]) < .055) * (q[:, 1] < 0)
    b.fur((mp, mf), 11000, .050, cm.SHOULDERS, (0, 0, -1), .55, .0022, keep, paint="#2b241e")
    b.fur((mp, mf), 5200, .036, cm.SHOULDERS, (0, 0, -1), .80, .0015, keep, paint="#6e6152")
    cm.cape(b, top + .02, .14, 176, "north_wool", lambda u, v, left: (None, .85 - .35 * ramp(v, .6, 1)), flare=.085, folds=.014, waves=7, hem=ragged(64, .24, 17), grow=.016, neck=(.080, .078), shoulders=(sx + .06, .115), wide=1.0)
    near = b.torso_tree[1][np.argmin(np.linalg.norm(b.torso_tree[1] - [sx * .72, -.2, top - .035], axis=1))]
    at = near + [0, -.030, 0]
    b.disc(at, (.30, -1, .28), .033, .009, "north_steel", ["chest"], spokes=6)
    b.slot = None

    # -- hair, beard, brows
    scalp_mid = p[f].mean(1)
    on_head = (part(w[f].mean(1), "head") > .7)
    hx, hy, hz = scalp_mid.T
    brow = ez + .040
    crown = p[part(w, "head") > .7][:, 2].max()
    ear_y = float(marks["head"][1]) + .012
    hair = on_head & ((hz > brow + .006 + .6 * (ear_y - hy).clip(-1, 0) - .9 * (hy - face_y - .04).clip(0, 1)) | ((hy > ear_y + .012) & (hz > mz - .004)))
    blond, dark = "#7a5d3c", "#4d3623"
    ball = [(V([0, y, ez + .009]), V([0, y + .001, ez + .009]), .0655) for y in (face_y + .062, face_y + .085)]     # the skull

    def roots(mask, count, lift=.0):
        q, n = b.sample(p, f[mask][:, [0, 1, 2]], count)
        return q + n * lift, n
    b.slot = "helmet"
    for count, colour, radius, long in ((4200, dark, .0019, .13), (1500, blond, .0012, .14)):
        q, n = roots(hair, int(count / coarse ** 1.6))
        paths = b.grow(q, n * .25 + [0, .7, .5], long * b.r.uniform(.6, 1.15, len(q)), (0, .25, -1), .32, 12, .14, ball)
        b.strands(paths, radius * coarse ** .6, "hair", ["head", "neck", "chest"], paint=colour, soft=.05)
        stubble, sn = roots(hair, int(1600 / coarse ** 1.6))           # short hair that hides the scalp
        b.strands(b.grow(stubble, sn * .1 + [0, .9, -.1], .022, (0, .6, -.8), .25, 4), .0016 * coarse ** .6, "hair", ["head"], paint=dark)
    for k in (1, -1):
        b.braid([(k * .058, ear_y - .030, ez + .030), (k * .062, ear_y + .020, ez + .020), (k * .058, ear_y + .050, mz - .02), (k * .075, -.060, j["shoulderL"][2] + .03), (k * .088, -.112, .875)], .0050, "hair", ["head", "neck", "chest"], paint=dark)
    b.braid([(0, ear_y + .045, crown - .030), (0, ear_y + .075, ez), (0, .085, mz - .06), (0, .095, .93)], .010, "hair", ["head", "neck", "chest"], paint=blond)
    b.slot = None
    fz = hz
    jaw = on_head & (fz < mz - .006) | on_head & (fz < mz + .010) & (np.abs(hx) > ex * 1.6)
    beard = jaw & (hy < ear_y - .006) & (fz > mz - .045)
    for count, colour, long, radius in ((1500, dark, .050, .0013), (800, blond, .062, .0010), (500, "#9a8a76", .040, .0008)):
        q, n = roots(beard, int(count / coarse ** 1.4))
        chin = np.clip((mz - q[:, 2]) / .04, 0, 1) * np.clip(1 - np.abs(q[:, 0]) / (ex * 2.2), 0, 1)
        paths = b.grow(q, n * .55 + [0, -.1, -.6], long * (.35 + 1.0 * chin) * b.r.uniform(.6, 1.1, len(q)), (0, -.14, -1), .30, 9, .55)
        b.strands(paths, radius * coarse ** .55, "hair", ["head"], paint=colour)
    lip = on_head & (np.abs(fz - mz - .007) < .004) & (np.abs(hx) < ex * .9) & (hy < face_y + .022)
    if lip.any():
        q, n = roots(lip, int(420 / coarse ** 1.4))
        side = np.sign(q[:, 0])
        ways = np.stack([side * .9, np.full(len(q), -.25), np.full(len(q), -.45)], 1)
        b.strands(b.grow(q, ways, .030 * b.r.uniform(.6, 1.2, len(q)), (0, -.05, -1), .28, 6), .0011 * coarse ** .55, "hair", ["head"], paint=dark)
    b.braid([(0, face_y + .012, mz - .040), (0, face_y - .006, mz - .075), (0, face_y - .014, mz - .110)], .0085, "hair", ["head", "chest"], paint=blond)
    cm.ring(b, (0, face_y - .010, mz - .098), .0078, .0078, .012, .004, "north_steel", ["chest"], count=16)
    # Eyebrows: short hairs on the ridge above each eye, low at the nose and rising outwards.
    for s, k in SIDES.items():
        n_brow = int(190 / coarse)
        t = b.r.uniform(0, 1, n_brow)
        x = k * (ex * .26 + ex * 1.40 * t)
        z = ez + .0085 + .0125 * t - .007 * np.clip(t - .7, 0, 1) + b.r.uniform(-.0030, .0030, n_brow) * (1.15 - .6 * t)
        near = p[part(w, "head") > .7]
        near = near[(near[:, 1] < face_y + .06) & (np.abs(near[:, 2] - ez - .015) < .025)]
        y = np.array([near[np.argsort((near[:, 0] - a) ** 2 + (near[:, 2] - c) ** 2)[:3], 1].min() for a, c in zip(x, z)])
        start = np.stack([x, y - .0012, z], 1)
        ways = np.stack([np.full(n_brow, k * 1.0), np.full(n_brow, .10), .55 - .5 * t], 1)
        b.strands(b.grow(start, ways, .0105, (k, .3, .1), .2, 4), .00048 * coarse ** .55, "hair", ["head"], paint=dark)
    return b.finish()


