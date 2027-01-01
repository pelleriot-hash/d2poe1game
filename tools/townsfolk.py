"""The people of the camp, after the owner's artwork: Nicklas the blacksmith, Lucy and the Lorekeeper.

They are built like the Northborn (northborn.py): a real human body (human.py), photographed skin,
leather and cloth, and clothes cut from the body's own surface. They only stand, so there is one
pose each. make_npcs.py renders them.
"""
import math
import numpy as np
from scipy.spatial import cKDTree
import class_models as cm
import human
import town_moves
from character_parts import Builder, PICTURES, linear, ragged, ramp
from class_models import over
from character_rig import INDEX, SIDES, apply, solve, unit
from northborn import M, normals, part, pictures, shell, tinted, waist

V = np.array


def cloth(colour, rough=.95, size=.12):
    return dict(colour="Fabric030.jpg", height="Fabric030_h.jpg", size=size, tint=tinted("Fabric030.jpg", colour), rough=rough)


def hide(colour, rough=.6):
    return dict(colour="Leather026.jpg", height="Leather026_h.jpg", size=.14, tint=tinted("Leather026.jpg", colour), rough=rough)


def materials():
    pictures()
    skin = dict(normal="skin_north_nrm.jpg", rough=.55, round=True, dirt=(.85, 1.05))
    PICTURES.update(
        skin_ginger=dict(skin, colour="skin_ginger.jpg", tint=(.86, .72, .68)),
        skin_woman=dict(colour="skin_woman.jpg", tint=(.82, .76, .74), rough=.5, round=True, dirt=(.94, 1.03)),
        skin_old=dict(skin, colour="skin_old.jpg", tint=(.66, .63, .62)),
        boot=dict(colour="Leather030.jpg", height="Leather030_h.jpg", size=.14, tint=tinted("Leather030.jpg", "#33241a"), rough=.6),
        hammer=dict(colour="Metal046B.jpg", size=.15, tint=tinted("Metal046B.jpg", "#74787b"), rough=.55, metal=.5, dirt=(.7, 1.15)),
        linen=cloth("#86745a"), trousers=cloth("#4a4234"), apron=hide("#3c2a1e"), smith=hide("#54392a", .55), black=cloth("#1c1b1d"),
        blue=cloth("#37375e"), cream=cloth("#a8987a"), navy=cloth("#22243a"),
        wine=cloth("#47181a"), dusk=cloth("#261a1c"))


def person(shapes, height, skin, seed, paint=None, shaft=None, change=None, **hands):
    """A naked body with eyes. Returns the builder and what the clothes are cut from. change(body) can still bend its points."""
    materials()
    b = Builder(seed=seed)
    d = human.body(shapes, height=height, shaft=shaft, **hands)
    if change:
        change(d)
    b.j = d["j"]
    p, f, w, uv, used = human.tidy(d)
    eye = d["marks"]["eyeL"]
    ex, ez = abs(eye[0]), eye[2]
    mz = ez - .046
    face_y = float(p[(np.abs(p[:, 2] - mz) < .006) & (np.abs(p[:, 0]) < .01)][:, 1].min())
    c = dict(p=p, f=f, w=w, ex=ex, ez=ez, mz=mz, face_y=face_y, crown=p[part(w, "head") > .7][:, 2].max(),
             ear_y=float(d["marks"]["head"][1]) + .012, body=(p, f, w))
    b.add(p, f, skin, w=w, uv=uv, paint=paint(p, w, c) if paint else None)
    mid, fn = p[f].mean(1), normals(p, f)[f].mean(1)
    trunk = (part(w[f].mean(1), "pelvis", "spine", "chest", "neck") > .6) & (mid[:, 2] < b.j["neck"][2])
    b.torso_tree = (cKDTree(mid[trunk]), mid[trunk], fn[trunk])
    b.body_points, b.body_used, b.body_weights = p, used, w
    q, ff, uu, ww = human.proxy(human.os.path.join(human.DATA, "eyes", "low-poly.mhclo"), d)
    b.add(q, ff, "north_eye", w=ww, uv=uu)
    return b, c


def front(b, x, z):
    """The point on the front of the trunk at this place."""
    mid = b.torso_tree[1]
    near = mid[(np.abs(mid[:, 0] - x) < .02) & (np.abs(mid[:, 2] - z) < .02)]
    return float(near[:, 1].min())


def brows(b, c, colour, thick=1.0):
    p, w, ex, ez, face_y = c["p"], c["w"], c["ex"], c["ez"], c["face_y"]
    head = p[part(w, "head") > .7]
    head = head[(head[:, 1] < face_y + .06) & (np.abs(head[:, 2] - ez - .015) < .025)]
    for k in SIDES.values():
        n = 90
        t = b.r.uniform(0, 1, n)
        x = k * (ex * .35 + ex * 1.35 * t)
        z = ez + .0150 + .006 * np.sin(t * math.pi * .85) - .003 * t + b.r.uniform(-.0025, .0025, n)
        y = np.array([head[np.argsort((head[:, 0] - a) ** 2 + (head[:, 2] - h) ** 2)[:3], 1].min() for a, h in zip(x, z)])
        ways = np.stack([np.full(n, k * 1.0), np.full(n, .15), .45 - .8 * t], 1)
        b.strands(b.grow(np.stack([x, y - .0012, z], 1), ways, .0105, (k, .3, -.2), .2, 4), .00036 * thick, "hair", ["head"], paint=colour)


def beard(b, c, colours, long, comb=(0, -.14, -1), top=0.0):
    """colours: (how many, colour, how long, how thick) for each layer. long stretches them all."""
    p, f, w, ex, mz, face_y, ear_y = c["p"], c["f"], c["w"], c["ex"], c["mz"], c["face_y"], c["ear_y"]
    x, y, z = p[f].mean(1).T
    head = part(w[f].mean(1), "head") > .7
    chin = head & ((z < mz - .006) | (z < mz + .010 + top) & (np.abs(x) > ex * 1.6)) & (y < ear_y - .006) & (z > mz - .045)
    for count, colour, length, radius in colours:
        q, n = b.sample(p, f[chin][:, [0, 1, 2]], count)
        under = np.clip((mz - q[:, 2]) / .04, 0, 1) * np.clip(1 - np.abs(q[:, 0]) / (ex * 2.2), 0, 1)
        paths = b.grow(q, n * .55 + [0, -.1, -.6], length * long * (.35 + 1.0 * under) * b.r.uniform(.6, 1.1, len(q)), comb, .30, 11, .4)
        b.strands(paths, radius, "hair", ["head"] if long < 1.5 else ["head", "neck", "chest"], paint=colour)
    lip = head & (np.abs(z - mz - .007) < .004) & (np.abs(x) < ex * .9) & (y < face_y + .022)
    if lip.any():
        q, n = b.sample(p, f[lip][:, [0, 1, 2]], 420)
        side = np.sign(q[:, 0])
        ways = np.stack([side * .9, np.full(len(q), -.25), np.full(len(q), -.45)], 1)
        b.strands(b.grow(q, ways, .032 * b.r.uniform(.6, 1.2, len(q)), (0, -.05, -1), .28, 6), .0011, "hair", ["head"], paint=colours[0][1])


def boots(b, c, mat="north_hide"):
    b.slot = None
    shell(b, c["body"], lambda m, mw: (m[:, 2] < .235) & (part(mw, "shinL", "shinR", "footL", "footR") > .5), .012, mat, smooth=5)
    for s in "LR":
        kn, an = b.j["knee" + s], b.j["ankle" + s]
        for t in (.18, .46):
            cm.ring(b, an + (kn - an) * t + [0, .004, 0], .042, .046, .012, .006, "north_leather", ["shin" + s])


def trousers(b, c, mat, loose=.006):
    hi = b.j["pelvis"][2] + .05
    shell(b, c["body"], lambda m, mw: (m[:, 2] < hi) & (m[:, 2] > .16) & (part(mw, "pelvis", "spine", "thighL", "thighR", "shinL", "shinR") > .6), loose, mat, smooth=3)


def shirt(b, c, mat, to=1.0, loose=.008, hem=.03, torn=None, **more):
    """Trunk and arms in one piece, so the shoulders are closed. to says how far down the arm it goes: 1 is to the elbow, 2 to the wrist.
    torn(points) picks where the cloth is gone."""
    j = b.j
    low, neck = j["pelvis"][2] + hem, j["neck"][2]

    def covered(m, mw):
        on = (m[:, 2] > low + max(0, .05 - hem) * (m[:, 1] < .02) * (hem < 0)) & (m[:, 2] < neck + .024 - .048 * (m[:, 1] < 0) * (np.abs(m[:, 0]) < .035))
        on &= part(mw, "pelvis", "spine", "chest", "neck", "uarmL", "uarmR", "farmL", "farmR", *[n for n in INDEX if n.startswith(("shoulder", "clav"))]) > .5
        for s in "LR":
            sh, el, wr = j["shoulder" + s], j["elbow" + s], j["wrist" + s]
            upper = (m - sh) @ (el - sh) / ((el - sh) @ (el - sh))
            fore = (m - el) @ (wr - el) / ((wr - el) @ (wr - el))
            on &= ~((part(mw, "uarm" + s) > .5) & (upper > to))
            on &= ~((part(mw, "farm" + s) > .5) & (fore > to - 1))
            on |= (part(mw, "uarm" + s) > .5) & (upper <= to) & (to < 1)
        return on & ~torn(m) if torn else on
    shell(b, c["body"], covered, loose, mat, smooth=2, **more)


def hammers(b, at, size, bones, head="north_steel"):
    """Two crossed hammers, lying flat against something that faces the front."""
    x, y, z = at
    for k in (1, -1):
        low, high = V([x - k * size * .5, y - .002 * (k > 0), z - size * .55]), V([x + k * size * .35, y - .002 * (k > 0), z + size * .38])
        b.band_round([low, (low + high) / 2, high], size * .075, "north_leather" if head != "north_leather" else "north_steel", bones, paint="#8a7050")
        across = unit(V([high[2] - z, 0, -(high[0] - x)])) * size * .27
        mid = high + unit(high - low) * size * .06
        b.band_round([mid - across, mid, mid + across], size * .14, head, bones, paint="#b09a78" if head != "north_steel" else None)


def hood(b, c, mat, trim=None, room=.012, seed=0, past=0.0, look=None, joined=True):
    """A hood worn up. It lies on the head itself, following it, and falls to the collar. past is how far it is drawn
    beyond the face, and joined closes the gap down to the collar, for who has no mantle over it."""
    p, w, ez, face_y, ear_y = c["p"], c["w"], c["ez"], c["face_y"], c["ear_y"]
    head = p[part(w, "head") > .6]
    head = head[head[:, 2] > ez - .03]
    cz, neck = ez - .004, c["mz"] - .066
    front, deep = face_y + .016 - past, float(head[:, 1].max())
    back = deep + room + .012

    # How far the head reaches from the middle, for each distance back and each angle from straight up.
    ys, angles = np.linspace(front, back, 24), np.linspace(-1.85, 1.85, 75)
    reach = np.zeros((len(ys), len(angles)))
    for i, y in enumerate(ys):
        near = head[np.abs(head[:, 1] - np.clip(y, face_y + .020 if past else front, deep - .014)) < .016]
        out = np.stack([near[:, 0], near[:, 2] - cz], 1) @ np.stack([np.sin(angles), np.cos(angles)])
        reach[i] = out.max(0)
    for _ in range(4):                                   # cloth bridges the hollows
        for axis in (0, 1):
            soft = (np.roll(reach, 1, axis) + reach * 2 + np.roll(reach, -1, axis)) / 4
            for edge in (0, -1):
                np.moveaxis(soft, axis, 0)[edge] = np.moveaxis(reach, axis, 0)[edge]
            reach = np.maximum(reach, soft)

    full = back - .068                                   # from here on it rounds off behind, all the way down to the collar

    def at(u, v):
        s = u * 2 - 1
        top, fall = np.clip(s / .68, -1, 1), np.clip((np.abs(s) - .68) / .32, 0, 1)
        a = top * 1.85
        turn = np.clip((v - .5) / .5, 0, 1) * math.pi / 2
        close = np.cos(turn)
        y = np.where(v < .5, front + (full - front) * v / .5, full + (back - full) * np.sin(turn))
        i = np.clip((np.minimum(y, full) - front) / (back - front) * (len(ys) - 1), 0, len(ys) - 1.001)
        k = np.clip((a + 1.85) / 3.7 * (len(angles) - 1), 0, len(angles) - 1.001)
        i0, k0 = i.astype(int), k.astype(int)
        r = sum(reach[i0 + di, k0 + dk] * (1 - abs(i - i0 - di)) * (1 - abs(k - k0 - dk)) for di in (0, 1) for dk in (0, 1)) + room
        fold = .0035 * np.sin(u * 41 + seed + 5 * v) * np.sin(np.clip(v * 1.2, 0, 1) * math.pi)
        x = np.sin(a) * (r + fold) * close
        z = cz + np.cos(a) * (r + fold) * close
        # Below the ears it leaves the head and runs down to the collar.
        low = fall * fall * (3 - 2 * fall)
        x = x * (1 - low) + np.sign(s) * (.076 + .002 * np.sin(v * 26 + seed)) * close * low
        z = z * (1 - low) + neck * low
        y = y * (1 - low) + (front + .030 + (y - front) / (back - front) * (back - front - .020)) * low
        return x, y, z

    def plain(u, v, left=None):
        paint = np.zeros((len(u), 4))
        if trim:
            paint = over(paint, trim, ((v < .07) | (np.abs(v - .14) < .012)) * .95)
        return paint, np.ones(len(u))
    b.surface(at, 64, 40, mat, ["head"], look=look or plain)

    def cowl(u, v):
        """The cloth that joins it to the collar, at the back and the sides, so that the hood never floats."""
        a = math.pi / 2 + (u - .5) * math.radians(244)
        v = v * v * (3 - 2 * v)
        middle = ear_y + (0 - ear_y) * v
        rx, ry = (.060 + room * .6) * (1 - v) + .094 * v, (deep + room * .8 - ear_y) * (1 - v) + .090 * v
        fold = 1 + .035 * np.sin(u * 52 + seed) * v
        return np.cos(a) * rx * fold, middle + np.sin(a) * ry * fold, (ez - .005) * (1 - v) + (b.j["shoulderL"][2] + .040) * v
    if joined:
        b.surface(cowl, 60, 16, mat, ["head", "neck", "chest"])


def solid_bar(b, points, half, mat, bones, **more):
    """A forged bar with flat sides and sharp edges, such as a hammer's head: half is (one way, the other) at each point."""
    line = V(points, float)
    way = unit(line[-1] - line[0])
    a = unit(np.cross(way, [0, 1.0, 0] if abs(way[1]) < .8 else [0, 0, 1.0]))
    c = np.cross(way, a)
    corners = V([(1, .62), (.62, 1), (-.62, 1), (-1, .62), (-1, -.62), (-.62, -1), (.62, -1), (1, -.62)])
    p = np.concatenate([at + corners[:, :1] * h[0] * a + corners[:, 1:] * h[1] * c for at, h in zip(line, half)] + [line[:1], line[-1:]])
    n, rows = len(corners), len(line)
    f = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(rows - 1) for k in range(n)]
    f += [(n * rows, (k + 1) % n, k, k) for k in range(n)] + [(n * rows + 1, (rows - 1) * n + k, (rows - 1) * n + (k + 1) % n, (rows - 1) * n + (k + 1) % n) for k in range(n)]
    # Each face has its own corners, so the edges stay sharp.
    f = V(f)
    return b.add(p[f].reshape(-1, 3), np.arange(len(f) * 4).reshape(-1, 4), mat, bones, smooth=False, **more)


def work_boots(b, c, mat="boot", cuff="north_leather"):
    """Heavy boots with a thick sole, laced, and no sign of the toes."""
    from scipy.spatial import ConvexHull
    j = b.j
    q, g = shell(b, c["body"], lambda m, mw: (m[:, 2] < .345) & (part(mw, "shinL", "shinR", "footL", "footR") > .5), .012, mat, smooth=14,
                 thick=lambda q: .013 + .008 * ramp(.075 - q[:, 2], 0, .05) + .004 * ramp(q[:, 2], .15, .215))
    for s, k in SIDES.items():
        an, toe = j["ankle" + s], j["toe" + s]
        foot = q[(np.sign(q[:, 0]) == k) & (q[:, 2] < .055)][:, :2]
        ring_ = foot[ConvexHull(foot).vertices]
        ring_ = ring_ + (ring_ - ring_.mean(0)) * .06
        n = len(ring_)
        wall = np.concatenate([np.c_[ring_, np.full(n, z)] for z in (.0, .022, .022)])
        wall[2 * n:, :2] = ring_ + (ring_.mean(0) - ring_) * .12
        f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i) for i in range(n)]
        b.add(wall, V(f), "black", ["foot" + s], smooth=False, tone=.7)
        for t in (.30, .55, .80):                                         # the laces, across the front of the shin
            z = .075 + t * .12
            mine = q[np.sign(q[:, 0]) == k]
            near = mine[np.argsort(np.abs(mine[:, 2] - z))[:24]]
            y, x = near[:, 1].min(), near[np.argmin(near[:, 1]), 0]
            b.band_round([(x - .022, y + .010, z - .006), (x, y - .003, z), (x + .022, y + .010, z + .006)], .0032, cuff, ["shin" + s, "foot" + s])


# ---------------------------------------------------------------- Nicklas

NICKLAS = {M + "caucasian-male-young": 1.0, M + "universal-male-young-maxmuscle-maxweight": .6, M + "universal-male-young-averagemuscle-maxweight": .4,
           "neck/neck-scale-horiz-incr": .8, "neck/neck-scale-depth-incr": .5, "neck/measure-neck-height-decr": .5, "head/head-round": .5,
           "torso/torso-scale-horiz-incr": .4, "torso/torso-muscle-pectoral-incr": .4, "stomach/stomach-pregnant-incr": .12,
           "nose/nose-scale-horiz-incr": .25, "chin/chin-width-incr": .4, "eyebrows/eyebrows-trans-down": .4, "mouth/mouth-angles-down": .25}
for _s in "lr":
    for _n, _a in (("arms/%s-upperarm-muscle-incr", .7), ("arms/%s-lowerarm-muscle-incr", .7), ("cheek/%s-cheek-volume-incr", .4), ("eyes/%s-eye-height2-decr", .3)):
        NICKLAS[_n % _s] = _a


def nicklas(coarse=1.0):
    b, c = person(NICKLAS, 1.15, "skin_ginger", 21, arms=1.04, hands=1.10, shaft={"R": .0135}, fingers=human.LOOSE)
    j, p, f, w = b.j, c["p"], c["f"], c["w"]
    ex, ez, mz, face_y, ear_y, crown = c["ex"], c["ez"], c["mz"], c["face_y"], c["ear_y"], c["crown"]
    hi = j["pelvis"][2] + .11
    shell(b, c["body"], lambda m, mw: (m[:, 2] < hi) & (m[:, 2] > .10) & (part(mw, "pelvis", "spine", "thighL", "thighR", "shinL", "shinR") > .6), .012, "trousers", smooth=6,
          thick=lambda q: .013 + .017 * np.exp(-((q[:, 2] - .235) / .045) ** 2) + .0035 * np.sin(q[:, 2] * 95 + 3 * np.sin(q[:, 0] * 60)) * ramp(.52 - q[:, 2], 0, .2))
    shell(b, c["body"], lambda m, mw: (m[:, 2] < .42) & (m[:, 2] > .09) & (part(mw, "shinL", "shinR") > .5), .005, "boot")      # no skin between boots and trousers
    work_boots(b, c)
    shirt(b, c, "linen", to=.84, loose=.016, hem=-.03)
    for s in "LR":
        sh, el, wr = j["shoulder" + s], j["elbow" + s], j["wrist" + s]
        near = p[part(w, "uarm" + s) > .7]
        for t, extra in ((.78, .013), (.87, .011)):                     # the rolled sleeves
            at = sh + (el - sh) * t
            slab = near[np.abs((near - at) @ unit(el - sh)) < .012]
            r = float(np.median(np.linalg.norm(np.cross(slab - at, unit(el - sh)), axis=1))) + extra - .006
            cm.ring(b, at, r, r, .018, .009, "linen", ["uarm" + s], axis=sh - el, count=40)
    for k in (1, -1):                                                     # the open collar of the shirt
        b.band([(0, .078, .962), (k * .052, .045, .958), (k * .066, -.010, .940), (k * .050, -.060, .915), (k * .030, -.095, .885)], .030, .007, "linen", ["chest", "neck"], snap=.016, count=40, tone=1.1)
    el, wr = j["elbowR"], j["wristR"]                                     # the knotwork on his right forearm
    skin = p[part(w, "farmR") > .5]
    tree, out_ = cKDTree(skin), normals(p, f)[part(w, "farmR") > .5]
    ahead = unit(wr - el)
    one = unit(np.cross(ahead, [0, 1.0, 0]))
    two = np.cross(ahead, one)
    for i in range(6):
        line = []
        for t in np.linspace(.16, .78, 60):
            a = i * math.pi / 3 + .62 * math.sin(t * 24 + i * math.pi)
            at = el + (wr - el) * t + (one * math.cos(a) + two * math.sin(a)) * .034
            near = tree.query(at, k=5)
            share = 1 / (near[0] + .002) ** 2
            line.append(at + unit(out_[near[1]].mean(0)) * float(((skin[near[1]] - at) @ unit(out_[near[1]].mean(0)) * share).sum() / share.sum()))
        b.band_round(line, .0019, "cloth", ["farmR"], paint="#26323c")
    # A leather bracer on the left forearm.
    el, wr = j["elbowL"], j["wristL"]
    shell(b, c["body"], lambda m, mw: (part(mw, "farmL") > .6) & ((m - el) @ (wr - el) / ((wr - el) @ (wr - el)) > .40), .008, "apron")
    near = p[part(w, "farmL") > .7]
    for t in (.46, .70, .93):
        at = el + (wr - el) * t
        slab = near[np.abs((near - at) @ unit(wr - el)) < .012]
        r = float(np.median(np.linalg.norm(np.cross(slab - at, unit(wr - el)), axis=1))) + .010
        cm.ring(b, at, r, r, .014, .005, "north_leather", ["farmL"], axis=el - wr, count=40)
    # -- the apron: a bib on the chest, a skirt of leather below, straps over the shoulders
    top, low = .910, .70
    shell(b, c["body"], lambda m, mw: (m[:, 1] < -.01) & (np.abs(m[:, 0]) < .104 + .45 * np.maximum(.83 - m[:, 2], 0)) & (m[:, 2] < top + .012) & (m[:, 2] > low - .03)
          & (part(mw, "pelvis", "spine", "chest") > .5), .027, "smith", smooth=6)
    rx, ry = waist(p, w, .675)

    def around(u, v):                                     # one piece of leather, from hip to hip
        a = -math.pi / 2 + (u - .5) * np.radians(208 - 26 * v)
        out = .052 * v ** .8
        return np.cos(a) * (rx + .024 + out), np.sin(a) * (ry + .026 + out), .712 + (.300 - .712) * v

    def worn(u, v, left=None):
        edge = np.minimum(u, 1 - u) < .022
        low = (v > .955)
        scuffs = .5 + .5 * np.sin(u * 47 + 3 * np.sin(v * 21)) * np.sin(v * 33 + 2 * np.sin(u * 29))
        paint = over(np.zeros((len(u), 4)), "#1a120d", .45 * ramp(v, .55, 1) + .25 * (scuffs > .86))
        return over(paint, "#6a4a30", .55 * (edge | low)), 1.05 - .35 * ramp(v, .6, 1)
    b.cloth(around, 20, 11, (150, 90), "smith", ["pelvis"], lambda v: .20 * v ** 1.2, cm.legs_in_the_way(b, .036), look=worn, hem=ragged(61, .03, 9), stiff=2.0)
    sx = abs(j["shoulderL"][0])
    for k in (1, -1):
        b.band([(k * .070, front(b, k * .07, .90) - .02, .906), (k * sx * .52, -.035, .945), (k * sx * .45, .045, .925), (k * .02, .10, .82), (-k * .06, .09, .72)],
               .030, .008, "north_leather", cm.TORSO, snap=.022, count=28)
        b.disc((k * .070, front(b, k * .07, .89) - .030, .890), (0, -1, .1), .012, .005, "north_steel", ["chest"], spokes=0)
    hammers(b, (0, front(b, 0, .858) - .034, .858), .066, ["chest"], head="north_leather")
    cm.ring(b, (0, .002, .700), rx + .030, ry + .032, .038, .009, "north_leather", ["pelvis", "spine"], count=70, snap=.033)
    b.disc((0, front(b, 0, .70) - .046, .700), (0, -1, .1), .024, .007, "north_steel", ["pelvis", "spine"], spokes=4)
    cm.pouch(b, -52, .645, rx + .036, ry + .040, (.028, .018, .036), mat="north_hide")
    cm.strip(b, 66, .69, .44, .060, "cream", seed=9, flare=.055, waist=(rx + .056, ry + .058), grow=.052)      # outside the apron
    cm.pouch(b, 56, .650, rx + .034, ry + .036, mat="north_leather")
    y = -ry - .050                                                        # tongs and a punch in the pocket of the apron
    b.ball((-.062, y + .012, .625), (.044, .016, .040), "north_hide", ["pelvis"], (0, 0, -18), 12)
    for x, top_, lean in ((-.078, .735, -.010), (-.066, .742, .008), (-.044, .715, .004)):
        b.band_round([(x, y + .008, .620), (x + lean * .5, y - .002, .680), (x + lean, y - .004, top_)], .0058, "north_steel", ["pelvis"])
    # -- the hammer in his hand
    at, held = j["palmR"], "held:RightHand"
    b.slot = held
    b.band_round([at + [0, y_, 0] for y_ in (.072, .060, -.05, -.16, -.262)], V([.0135, .0150, .0125, .0125, .0140]), "north_leather", ["handR"], paint="#7a5c3c", sides=10)
    block = at + [0, -.240, 0]
    solid_bar(b, [block + [x, 0, 0] for x in (.066, .060, .030, .024, -.024, -.034, -.062)], [(.027, .027), (.031, .031), (.031, .031), (.026, .026), (.026, .026), (.027, .020), (.030, .007)],
              "hammer", ["handR"])
    b.slot = None
    # -- the cap with its hammers, and the ear guards
    brow = ez + .033
    cap, _ = shell(b, c["body"], lambda m, mw: (part(mw, "head") > .7) & (m[:, 2] > brow + .006 + .55 * np.clip(ear_y - m[:, 1], -1, 0) + .25 * np.clip(m[:, 1] - ear_y, -.06, 0)),
          .011, "black", smooth=3)
    mid_y = face_y + .075
    front_y = float(p[(part(w, "head") > .7) & (np.abs(p[:, 2] - brow - .014) < .008) & (np.abs(p[:, 0]) < .02)][:, 1].min())
    b.surface(lambda u, v: ((u - .5) * .118 * (1 - .25 * v), front_y - .004 - .050 * v * np.sin(np.pi * (.12 + .76 * u)) ** .6, brow + .013 - .012 * v - .010 * (2 * u - 1) ** 2),
              30, 10, "black", ["head"])
    fore = cap[cap[:, 1] < ear_y - .03]

    def on_cap(x, z):
        near = fore[np.argsort((fore[:, 0] - x) ** 2 + (fore[:, 2] - z) ** 2)[:4]]
        return V([x, near[:, 1].mean() - .0035, z])
    for k in (1, -1):                                                     # two crossed hammers, sewn on the front
        low, high = V([-k * .019, brow + .019]), V([k * .017, brow + .046])
        b.band_round([on_cap(*(low + (high - low) * t)) for t in np.linspace(0, 1, 6)], .0030, "cloth", ["head"], paint="#c9b48a")
        way = V([(high - low)[1], -(high - low)[0]]) * k
        b.band_round([on_cap(*(high + way * t)) for t in np.linspace(-.27, .27, 6)], .0058, "cloth", ["head"], paint="#d8cbb0")
    head = p[(part(w, "head") > .7) & (np.abs(p[:, 2] - ez) < .02)]
    half = float(np.abs(head[:, 0]).max())
    for k in (1, -1):
        b.ball((k * (half + .006), ear_y - .004, ez - .006), (.017, .027, .033), "black", ["head"], n=16)
        b.ball((k * (half + .016), ear_y - .004, ez - .006), (.010, .020, .025), "north_steel", ["head"], n=14, tone=.45)
    b.band_round([(half + .008, ear_y - .004, ez + .026), (half * .72, ear_y + .002, crown + .002), (0, ear_y + .004, crown + .020), (-half * .72, ear_y + .002, crown + .002),
                  (-half - .008, ear_y - .004, ez + .026)], .0060, "black", ["head"])
    # -- red hair at the back of the neck, the beard and its braid
    red, deep = "#a04e1e", "#7a3714"
    x, y, z = p[f].mean(1).T
    stubble = (part(w[f].mean(1), "head") > .6) & (y > ear_y - .028) & (z > mz - .012) & (z < brow + .02)
    q, n = b.sample(p, f[stubble][:, [0, 1, 2]], 2600)
    b.strands(b.grow(q, n * .35 + [0, .1, -1], .016 * b.r.uniform(.6, 1.2, len(q)), (0, 0, -1), .25, 4), .0008, "hair", ["head"], paint=deep)
    brows(b, c, "#7a3c1c")
    beard(b, c, ((1700, deep, .050, .0013), (1100, red, .064, .0011), (600, "#c87838", .050, .0008)), 1.1, top=.010)
    b.braid([(0, face_y + .010, mz - .040), (0, face_y - .012, mz - .080), (0, front(b, 0, .87) - .050, mz - .125)], .0095, "hair", ["head"], paint=red)
    cm.ring(b, (0, face_y - .024, mz - .108), .0085, .0085, .012, .004, "north_steel", ["head"], count=16)
    return b.finish()


# ---------------------------------------------------------------- Lucy

LUCY = {M + "caucasian-female-young": 1.0, M + "universal-female-young-averagemuscle-averageweight": 1.0,
        "head/head-oval": .7, "nose/nose-scale-horiz-decr": .5, "mouth/mouth-lowerlip-volume-incr": .4, "mouth/mouth-upperlip-volume-incr": .3,
        "chin/chin-width-decr": .5, "neck/measure-neck-height-incr": .2}
for _s in "lr":
    for _n, _a in (("cheek/%s-cheek-bones-incr", .4), ("cheek/%s-cheek-volume-decr", .25), ("eyes/%s-eye-height2-decr", .35)):
        LUCY[_n % _s] = _a
GOLD = "#9a7a3a"


def star(b, at, size, bones, facing=(0, -1, .15)):
    """Her eight-pointed star."""
    at = V(at, float)
    b.disc(at, facing, size * .42, size * .25, "gold", bones, spokes=0)
    for i in range(8):
        a = i * math.pi / 4
        long = size * (1.0 if i % 2 == 0 else .62)
        b.band_round([at + [0, -size * .1, 0], at + [math.sin(a) * long, -size * .08, math.cos(a) * long]], size * .085, "gold", bones)


def edged(width, up=None):
    """A gold line along the hem of a cloth, with leaves above it."""
    def look(u, v, left=None):
        near = -left if left is not None else 1 - v
        gold = (np.abs(near - width) < width * .35) | ((near > width * 2) & (near < width * 5) & (np.sin(u * 140 + 3 * np.sin(near * 90)) * np.sin(near * 120) > .62))
        return over(np.zeros((len(u), 4)), GOLD, gold * .95), np.ones(len(u))
    return look


def moon_and_star(under):
    """Her sign on the back of the long cloak."""
    def look(u, v, left=None):
        paint, shade = under(u, v, left)
        a, h = (u - .5) * .80, (v - .36) * .80
        moon = (np.hypot(a, h) < .098) & (np.hypot(a - .030, h + .022) > .083)
        t = np.arctan2(a - .012, h - .004)
        star_ = np.hypot(a - .012, h - .004) < .018 + .045 * np.abs(np.cos(t * 2)) ** 8 + .022 * np.abs(np.sin(t * 2)) ** 8
        return over(paint, GOLD, (moon | star_) * .95), shade
    return look


def lucy(coarse=1.0):
    def freckles(p, w, c):
        out = np.zeros((len(p), 4))
        r = np.random.default_rng(3).uniform(0, 1, len(p))
        face = (part(w, "head") > .7) & (p[:, 1] < c["face_y"] + .045)
        lips = face & ((p[:, 0] / (c["ex"] * .72)) ** 2 + ((p[:, 2] - c["mz"]) / .0095) ** 2 < 1)
        out[:, :3], out[:, 3] = linear("#7a4a36"), face * (r > .80) * (np.abs(p[:, 2] - c["ez"] + .020) < .016) * .16
        out[lips, :3], out[lips, 3] = linear("#8a3a3c"), .55
        scalp = (part(w, "head") > .7) & (p[:, 2] > c["ez"] + .054 - .55 * np.clip(p[:, 1] - c["face_y"] - .03, 0, 1))
        out[scalp, :3], out[scalp, 3] = linear("#241612"), .93
        return out
    b, c = person(LUCY, 1.09, "skin_woman", 22, paint=freckles, fingers={"L": human.UNDER, "R": human.LOOSE})
    j, p, f, w = b.j, c["p"], c["f"], c["w"]
    ex, ez, mz, face_y, ear_y, crown = c["ex"], c["ez"], c["mz"], c["face_y"], c["ear_y"], c["crown"]
    trousers(b, c, "navy")
    boots(b, c, "apron")
    shirt(b, c, "cream", to=1.82, loose=.012)
    for s in "LR":
        el, wr = j["elbow" + s], j["wrist" + s]
        for t, mat in ((.80, "gold"), (.86, "north_leather"), (.93, "gold")):
            cm.ring(b, el + (wr - el) * t, .026, .026, .012, .005, mat, ["farm" + s], axis=el - wr, count=30)
    # The bodice.
    shell(b, c["body"], lambda m_, mw: (m_[:, 2] > .66) & (m_[:, 2] < .865 + .06 * np.abs(m_[:, 0])) & (part(mw, "pelvis", "spine", "chest") > .5), .019, "navy", smooth=5)
    rx, ry = waist(p, w, .675)
    look = edged(.035)
    cm.skirt(b, .70, .055, .105, "cream", None, hem=ragged(71, .05, 26), folds=.012, waves=12, waist=(rx + .002, ry + .008), grow=.013)
    cm.skirt(b, .71, .15, .135, "blue", look, open_=68, hem=ragged(72, .16, 14), folds=.012, waves=9, waist=(rx - .012, ry - .008), grow=.038)
    cm.belt(b, .705, rx + .034, ry + .034, .032, .009, "north_leather", (0, 0), "gold", .022, spokes=8)
    cm.belt(b, .668, rx + .048, ry + .046, .018, .008, "north_hide", (.022, -.006), None)
    cm.pouch(b, -58, .628, rx + .046, ry + .044, (.028, .018, .032), mat="north_leather")
    cm.pouch(b, 62, .640, rx + .044, ry + .042, mat="north_hide")
    for x, lean in ((.028, .012), (.056, .018)):                          # scrolls at her hip
        b.band_round([(x + lean, -ry - .075, .54), (x, -ry - .068, .66)], .012, "cloth", ["pelvis"], paint="#c2ac80")
    at = V([-.075, -ry - .075, .575])                                     # and a small lantern
    b.band_round([at + [0, .008, .085], at + [0, 0, .030]], .0022, "gold", ["pelvis"])
    b.ball(at, (.016, .016, .022), "cloth", ["pelvis"], n=12, paint="#ffc870")
    for dz, r in ((.026, .019), (-.024, .017)):
        cm.ring(b, at + [0, 0, dz], r, r, .010, .006, "gold", ["pelvis"], count=18)
    for k in range(4):
        a = k * math.pi / 2 + .4
        side = V([math.cos(a) * .017, math.sin(a) * .017, 0])
        b.band_round([at + side + [0, 0, .024], at + side - [0, 0, .022]], .0022, "gold", ["pelvis"])
    # The open book on her left hand. At rest the palm faces her side and the fingers point down, so -x is up from the book.
    at, tall, wide = j["palmL"] + [-.009, 0, .004], .066, .086
    b.j["fold"] = at - [.010, 0, 0]
    u = np.linspace(0, 1, 11)
    cover = .002 + .012 * u
    pages = cover + .002 + .008 * np.minimum(1, u / .12) + .010 * np.sin(np.pi * u ** .55)
    lay = lambda k, up, wide_, z: at + np.stack([-up, k * u * wide_, np.full(len(u), z)], 1)
    strip = V([(i, i + 1, i + 12, i + 11) for i in range(10)])
    paper = np.concatenate([np.stack([np.interp(u, (0, .05, .2, .9, 1), [linear(h)[i] for h in ("#2c2016", "#4c3c28", "#b3a27c", "#b3a27c", "#8c7c5a")]) for i in range(3)], 1), np.ones((11, 1))], 1)
    b.slot = "held:LeftHand"
    for k in (1, -1):
        for lines, mat, paint in (((lay(k, cover, wide * 1.12, -tall * 1.12), lay(k, cover, wide * 1.12, tall * 1.12)), "north_leather", None),
                                  ((lay(k, pages, wide, -tall), lay(k, pages, wide, tall)), "cloth", np.tile(paper, (2, 1))),
                                  ((lay(k, cover, wide, -tall), lay(k, pages, wide, -tall)), "cloth", "#a8976c"),
                                  ((lay(k, cover, wide, tall), lay(k, pages, wide, tall)), "cloth", "#a8976c")):
            b.add(np.concatenate(lines), strip, mat, ["handL"], paint=paint)
        edge = [at + [-h, k * wide, z] for h in (cover[-1], pages[-1]) for z in (-tall, tall)]
        b.add(V(edge), V([(0, 1, 3, 2)]), "cloth", ["handL"], paint="#a8976c")
        for i, z in enumerate(np.linspace(-.050, .050, 7)):               # lines of writing, thick enough to be seen in the game
            b.band_round(lay(k, pages - .0012, wide, z)[2:10 - (i % 3 == 1) * 3], .0024, "cloth", ["handL"], paint="#54422e")
    b.slot = "page"                                                       # hidden among the others until she turns it
    b.add(V([at + [-(.010 + .010 * far), far * wide * .98, z] for far in (0, 1) for z in (-tall * .98, tall * .98)]), V([(0, 1, 3, 2)]), "cloth", ["handL"], paint="#b8a780")
    b.slot = None
    # Her hood and the short cape with the star, and the long one behind.
    sx, top = abs(j["shoulderL"][0]), j["shoulderL"][2]
    cm.collar(b, top + .064, top - .085, "blue", lambda u, v: (over(np.zeros((len(u), 4)), GOLD, ((np.abs(v - .90) < .03) | (np.abs(v - .76) < .012)) * .95), np.ones(len(u))),
              wide=1.0, neck=(.058, .064), out=(sx + .092, .148), folds=.008, waves=7, drop=1.9, hem=lambda u: .72 + .28 * ramp(.5 - np.abs(((u + .5) % 1) - .5), 0, .25))
    cm.cape(b, top + .02, .12, 196, "blue", moon_and_star(edged(.045)), flare=.095, folds=.016, waves=7, hem=ragged(73, .10, 15), grow=.022, neck=(.082, .080), shoulders=(sx + .062, .112), wide=1.0)
    hood(b, c, "blue", GOLD, room=.023)
    b.slot = "held:Spine1"                                                # on top of the short cape, like her braid
    star(b, (0, -.156, .876), .030, ["chest"])
    for k in (1, -1):
        b.band_round([(k * .054, -.050, .950), (k * .044, -.094, .936), (k * .020, -.140, .908), (0, -.154, .890)], .0024, "gold", ["chest"])
    b.slot = None
    for s in (1, -1):
        b.disc((s * .064, face_y + .070, ez - .050), (s * .5, -1, 0), .0085, .004, "gold", ["head"], spokes=8)
    # Dark hair: framing the face, and a thick braid over one shoulder.
    dark, warm = "#241612", "#3c2419"
    x, y, z = p[f].mean(1).T
    head = part(w[f].mean(1), "head") > .7
    hair = head & ((z > ez + .052 - .6 * np.clip(y - face_y - .03, 0, 1)) | ((y > ear_y + .012) & (z > mz))) & (y < ear_y - .006)
    for count, colour in ((1500, dark), (600, warm)):
        q, n = b.sample(p, f[hair][:, [0, 1, 2]], count)
        side = np.where(q[:, 0] > 0, 1.0, -1.0)
        # Parted in the middle and swept back behind the face.
        ways = n * .02 + np.stack([side * 1.0, np.full(len(q), .55), np.full(len(q), -.30)], 1)
        paths = b.grow(q, ways, .052 * b.r.uniform(.7, 1.15, len(q)), (0, .12, -1), .34, 12, .05,
                       [(V([0, face_y + .066, ez - .006]), V([0, face_y + .082, ez - .006]), .067), (V([0, face_y + .012, ez - .012]), V([0, face_y + .012, mz]), .046), (V([0, face_y + .016, ez + .014]), V([0, face_y + .016, ez + .030]), .042)])
        b.strands(paths, .0012, "hair", ["head", "neck", "chest"], paint=colour, soft=.05)
    b.slot = "between:Head,Spine1"
    b.braid([(.048, face_y + .070, ez - .035), (.064, face_y + .034, mz - .040), (.064, -.140, .916), (.060, -.168, .880), (.056, -.172, .850), (.054, -.166, .824)],
            .0145, "hair", ["head", "neck", "chest"], paint=warm)
    for h in (.858, .838):
        cm.ring(b, (.056, -.171, h), .015, .015, .010, .004, "silver", ["chest"], count=20)
    b.slot = None
    brows(b, c, "#2c1c14", .8)
    return b.finish()


# ---------------------------------------------------------------- the Lorekeeper

KEEPER = {M + "caucasian-male-old": 1.0, M + "universal-male-old-averagemuscle-averageweight": 1.0,
          "nose/nose-hump-incr": .5, "nose/nose-scale-vert-incr": .3, "eyebrows/eyebrows-trans-down": .5, "mouth/mouth-angles-down": .5, "head/head-rectangular": .3}
for _s in "lr":
    for _n, _a in (("cheek/%s-cheek-bones-incr", .7), ("cheek/%s-cheek-volume-decr", .6), ("eyes/%s-eye-bag-incr", .8)):
        KEEPER[_n % _s] = _a


def runes(seed, rows=((.90, .035),)):
    """Bands of gold signs on his robes, near the hem."""
    def look(u, v, left=None):
        near = -left if left is not None else 1 - v
        band = (np.abs(near - .012) < .006) | (np.abs(near - .085) < .006)
        signs = (near > .025) & (near < .072) & (np.sin(u * 230 + seed) * np.sin(u * 91) + np.sin(near * 260 + u * 60) > .85)
        return over(np.zeros((len(u), 4)), GOLD, (band | signs) * .75), np.ones(len(u))
    return look


def panel(under, wide=.030, long_=.70):
    """A strip in the colour of his overrobe down the front of the dark one. It is part of the cloth, so they never cross."""
    def look(u, v, left=None):
        paint, shade = under(u, v, left)
        aside = np.minimum(u, 1 - u) * 2 * np.pi * (.135 + .115 * v ** .85)      # from the middle of the front
        on, near = (aside < wide) & (v < long_), long_ - v
        signs = (near > .025) & (near < .072) & (np.sin(u * 230 + 7) * np.sin(u * 91) + np.sin(near * 260 + u * 60) > .6)
        line = (np.abs(near - .014) < .006) | (np.abs(near - .085) < .006) | (np.abs(aside - wide * .84) < .0016)
        shade = shade * np.where((np.abs(aside - wide - .004) < .005) & (v < long_ + .01) | (np.abs(near + .008) < .008) & (aside < wide), .5, 1)
        return over(over(paint, "#47181a", on * .96), GOLD, on & (line | signs) & (v > .02)), shade
    return look


def dagger_ring(under):
    """The sign on the back of his cloak: a circle pierced by a dagger."""
    def look(u, v, left=None):
        paint, shade = under(u, v, left)
        a, h = (u - .5) * .80, (v - .34) * .86
        d = np.hypot(a, h)
        ring = (np.abs(d - .095) < .011) | (np.abs(d - .066) < .004)
        blade = (np.abs(a) < .016 * np.clip((.19 - h) / .10, 0, 1)) & (h > -.06) & (h < .19)
        guard = (np.abs(h + .072) < .011) & (np.abs(a) < .048)
        grip = (np.abs(a) < .008) & (h > -.155) & (h < -.07)
        return over(paint, GOLD, (ring | blade | guard | grip) * .95), shade
    return look


def lorekeeper(coarse=1.0):
    def marks(p, w, c):
        """The dark signs painted on his face."""
        out = np.zeros((len(p), 4))
        x, y, z = p.T
        ax = np.abs(x)
        face = (part(w, "head") > .6) & (y < c["face_y"] + .055)
        ez, ex = c["ez"], c["ex"]
        line = (np.abs(ax - ex * 1.05 - .12 * (ez - z)) < .0035) & (z < ez - .006) & (z > c["mz"] - .002)
        line |= (np.abs(ax - ex * 1.6 + .5 * (ez - .02 - z)) < .0028) & (np.abs(z - ez + .024) < .016)
        line |= (ax < .0035) & (z > ez + .022) & (z < ez + .060)
        line |= (np.abs(z - ez - .045 - .35 * ax) < .0028) & (ax < ex * 1.3) & (ax > .012)
        out[:, :3], out[:, 3] = linear("#171a20"), face * line * .8
        return out
    b, c = person(KEEPER, 1.15, "skin_old", 23, paint=marks, shaft={"R": .008}, fingers=human.LOOSE)
    j, p, f, w = b.j, c["p"], c["f"], c["w"]
    ex, ez, mz, face_y, ear_y, crown = c["ex"], c["ez"], c["mz"], c["face_y"], c["ear_y"], c["crown"]
    trousers(b, c, "dusk")
    boots(b, c, "apron")
    shirt(b, c, "dusk", to=1.9, loose=.014, hem=0.0)
    rx, ry = waist(p, w, .675)
    cm.skirt(b, .70, .035, .115, "dusk", panel(runes(2)), hem=ragged(81, .08, 26), folds=.012, waves=11, waist=(rx + .010, ry + .010), grow=.006)
    cm.skirt(b, .72, .09, .150, "wine", runes(5), open_=60, hem=ragged(82, .14, 18), folds=.013, waves=9, waist=(rx + .002, ry + .002), grow=.034)
    for s in "LR":
        el, wr = j["elbow" + s], j["wrist" + s]
        cm.sleeve(b, s, -.08, 1.82, .064, .070, "wine", runes(9), loose=.12, folds=.006, droop=.055, grow=.020)
        cm.ring(b, el + (wr - el) * .84, .030, .030, .020, .007, "north_leather", ["farm" + s], axis=el - wr, count=30)
    cm.belt(b, .715, rx + .040, ry + .042, .036, .010, "north_leather", (0, 0), "gold", .026, spokes=8)
    cm.belt(b, .680, rx + .054, ry + .054, .022, .008, "north_hide", (-.020, -.004), None)
    for a, size in ((-55, (.028, .018, .040)), (48, (.024, .016, .032))):
        cm.pouch(b, a, .645, rx + .052, ry + .052, size, mat="north_leather")
    for k in (1, -1):                                                     # the facings of the robe
        b.band([(k * .052, front(b, k * .05, .92) - .024, .925), (k * .040, front(b, k * .04, .82) - .028, .82), (k * .034, front(b, k * .034, .73) - .040, .725)],
               .030, .008, "wine", cm.TORSO, snap=.022, paint=None, count=50)
        b.band_round([(k * .064, front(b, k * .06, .92) - .036, .920), (k * .052, front(b, k * .05, .82) - .040, .82), (k * .046, front(b, k * .046, .735) - .052, .73)], .0030, "gold", cm.TORSO)
    # -- the hood, the fur on his shoulders and the long cloak
    sx, top = abs(j["shoulderL"][0]), j["shoulderL"][2]
    mantle = cm.collar(b, top + .066, top - .050, "north_hide", None, wide=1.0, neck=(.064, .068), out=(sx + .080, .125), folds=.006, waves=5, drop=2.3, tone=.6)
    mp, mf = mantle[0], mantle[1]
    if (np.cross(mp[mf[:, 1]] - mp[mf[:, 0]], mp[mf[:, 2]] - mp[mf[:, 0]]) @ V([0, 0, 1.0])).sum() < 0:
        mf = mf[:, ::-1]
    b.fur((mp, mf), 9000, .042, cm.SHOULDERS, (0, 0, -1), .55, .0020, lambda q: 1.0 - .85 * (np.abs(q[:, 0]) < .055) * (q[:, 1] < 0), paint="#584c42")
    cm.cape(b, top + .02, .07, 190, "wine", dagger_ring(runes(4)), flare=.100, folds=.018, waves=7, hem=ragged(83, .20, 19), grow=.048, neck=(.086, .084), shoulders=(sx + .064, .118), wide=1.0)
    hood(b, c, "wine", GOLD, room=.022, seed=2)
    y = front(b, 0, .88) - .060
    b.disc((0, y, .880), (0, -1, .15), .030, .010, "gold", ["chest"], spokes=8)
    cm.ring(b, (0, y - .008, .880), .036, .036, .008, .005, "gold", ["chest"], axis=V([0, -1.0, .15]), count=28)
    # -- his long grey beard with two braids, and grey hair at the temples
    grey, pale, iron = "#8e8a84", "#b9b4aa", "#5a5652"
    brows(b, c, "#9a958c", 1.5)
    beard(b, c, ((1500, iron, .070, .0012), (1300, grey, .085, .0010), (700, pale, .100, .0008)), 1.9, comb=(0, -.06, -1), top=.006)
    for k in (1, -1):
        b.braid([(k * .016, face_y - .002, mz - .040), (k * .024, front(b, k * .02, .88) - .070, .875), (k * .026, front(b, k * .026, .80) - .060, .800), (k * .024, front(b, k * .024, .745) - .055, .742)],
                .0100, "hair", ["head", "chest"], paint=grey)
        cm.ring(b, (k * .025, front(b, k * .026, .775) - .060, .772), .0105, .0105, .012, .004, "gold", ["chest"], count=16)
    x, y_, z = p[f].mean(1).T
    temple = (part(w[f].mean(1), "head") > .7) & (np.abs(x) > ex * 1.7) & (z > mz) & (z < ez + .04) & (y_ > ear_y - .03) & (y_ < ear_y + .01)
    q, n = b.sample(p, f[temple][:, [0, 1, 2]], 700)
    side = np.sign(q[:, 0])
    paths = b.grow(q, n * .5 + np.stack([side * .1, np.full(len(q), -.5), np.full(len(q), -.3)], 1), .15 * b.r.uniform(.6, 1.1, len(q)), (0, -.1, -1), .3, 12, .1)
    b.strands(paths, .0010, "hair", ["head", "neck", "chest"], paint=grey, soft=.05)
    # -- the pendant that hangs from his raised hand
    b.slot = "hung:R"
    held = j["palmR"]
    for i in range(12):
        cm.ring(b, held + [0, 0, -.004 - .0095 * i], .0056, .0056, .0028, .0024, "gold", ["handR"], axis=V([1.0, .05, 0] if i % 2 else [.05, 1.0, 0]), count=12)
    heart = held + [0, 0, -.150]
    cm.ring(b, heart, .033, .033, .009, .006, "gold", ["handR"], axis=V([0, -1.0, 0]), count=28)
    b.ball(heart, .015, "cloth", ["handR"], n=12, paint="#ffe09a")
    for i in range(4):
        a = i * math.pi / 4
        way = V([math.sin(a), 0, math.cos(a)]) * .044
        b.band_round([heart - way, heart + way], .0030, "gold", ["handR"])
    b.slot = None
    return b.finish()


# ---------------------------------------------------------------- how they stand

POSES = {
    # Arms crossed over the chest.
    "nicklas": dict(upperR=(-.10, -.66, -.74), foreR=(.86, -.47, .18), upperL=(.10, -.54, -.84), foreL=(-.87, -.49, .04),
                    hips=(0, 0, -.004), chest=(-3, 0, 0), head=(-3, 0, 0), footR=(-.035, .005, 0), footL=(.035, -.010, 0), yawR=-16, yawL=16),
    # Both hands before her, holding a book.
    "lucy": dict(upperR=(-.16, .02, -.99), foreR=(.72, -.66, .20), upperL=(.16, -.05, -.99), foreL=(-.66, -.62, .42),
                 hips=(.010, 0, -.006), hips_turn=(0, 2, 3), chest=(-2, 0, -3), head=(-6, 0, 2), footL=(-.006, -.025, 0), yawR=-10, yawL=10),
    # He holds up his pendant.
    "lorekeeper": dict(upperR=(-.42, -.30, -.86), foreR=(-.05, -.62, .78), upperL=(.14, .02, -.99), foreL=(.06, -.22, -.97),
                       chest=(3, 0, 0), head=(2, 0, -4), footR=(-.020, .010, 0), footL=(.020, -.020, 0), yawR=-12, yawL=12),
}
NPCS = {"nicklas": nicklas, "lucy": lucy, "lorekeeper": lorekeeper}
# How much wider and taller than usual they stand.
STATURE = {"nicklas": (1.06, 1.06)}
# Those who move: their shape, height and movement. The others still stand in one pose.
MOVING = {"nicklas": (NICKLAS, 1.15, town_moves.nicklas), "lucy": (LUCY, 1.09, town_moves.lucy), "lorekeeper": (KEEPER, 1.15, town_moves.lorekeeper)}
# How many pictures their movement has. They and the seconds it takes must match data/npcs.json.
PICTURES_OF = {"nicklas": 48, "lucy": 48, "lorekeeper": 48}


def npc_pose(who):
    return dict(POSES[who])


def register():
    """Makes them known to characters.py, which poses and draws them like the classes."""
    import characters
    for who, build in NPCS.items():
        characters.CLASSES[who] = build
        characters.STAND[who] = POSES.get(who, {})
        if who in MOVING:
            shapes, height, plan = MOVING[who]
            characters.RECORDED[who] = 1.0
            characters.ACTORS[who] = lambda coarse, a=(shapes, height, build, plan): town_moves.Townsman(*a, coarse)
        if who in STATURE:
            characters.STATURE[who] = STATURE[who]
