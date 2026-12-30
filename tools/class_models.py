"""The five base classes, modelled after WB's concept art. The art shows only subclasses, so these are
plainer versions built from what the subclasses of a class share. See docs/classes.md.
b.slot says which piece of armour takes the place of what is added next. What has none always shows.

Each function returns a finished Builder. See character_parts.py for the tools and character_rig.py for the units.
"""
import math
import numpy as np
from scipy.spatial import cKDTree
from character_parts import Builder, linear, ragged, ramp, ripple
from character_rig import SIDES, unit

V = np.array
TORSO = ["pelvis", "spine", "chest", "neck"]
SHOULDERS = ["chest", "uarmL", "uarmR"]
FACE = V([0, -.004, 1.066])       # the middle of the head
HEAD = .166                       # its height
at = lambda x, y, z: FACE + V([x, y, z]) * HEAD


def colour(hexa, strength):
    return np.concatenate([np.tile(linear(hexa), (len(strength), 1)), np.asarray(strength, float)[:, None]], 1)


def over(base, hexa, strength):
    """Paints a colour over paint that is already there."""
    s = np.asarray(strength, float)[:, None]
    out = base * (1 - s) + np.r_[linear(hexa), 1.0] * s
    return out


# ---------------------------------------------------------------- the body

def torso(b, mat, wide=1.0, female=False, paint=None, tone=None, puff=0.0):
    w = wide
    def build(c):
        c.blob((0, .004, .60), (.100 + .010 * female + puff, .074 + puff, .078), k=.03)
        c.blob((0, .002, .70), ((.086 if female else .096) + puff, .066 + puff, .10), k=.05)
        c.blob((0, .008, .815), (.122 * w + puff, .084 + puff, .12), k=.05)
        c.limb((0, .012, .895), (.105 * w, .008, .893), .047 + puff, .042 + puff, .03)
        c.limb((0, .020, .955), (.095 * w, .012, .918), .030, .024 + puff, .03)
        c.limb((0, .012, .90), (0, .002, 1.0), .036 if female else .044, .034 if female else .041, .02)
        if female:
            c.blob((.048, -.068, .835), (.045 + puff, .040 + puff, .044), k=.02)
        else:
            c.blob((.055 * w, -.056, .848), (.060 * w, .034 + puff, .042), (0, 12, 0), k=.018)
            c.blob((.030, -.066, .755), (.026, .014, .020), k=.012)
            c.blob((.030, -.066, .712), (.026, .013, .020), k=.012)
            c.blob((.030, -.062, .670), (.026, .013, .020), k=.012)
            c.limb((.018, .080, .70), (.026, .088, .86), .016, .024, .02)
    p, f = b.solid(build, (-.2, -.15, .48), (.24, .15, 1.03), .0042, mat, TORSO, mirror=True, paint=paint, tone=tone, soft=.03)
    a, d, e = p[f[:, 0]], p[f[:, 1]], p[f[:, 2]]
    n = np.cross(d - a, e - a)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    mid = (a + d + e) / 3
    low = mid[:, 2] < .945
    b.torso_tree = (cKDTree(mid[low]), mid[low], n[low])
    return p, f


def arm(b, s, mat, thick=1.0, muscle=0.0, part=("upper", "fore"), paint=None, tone=None):
    j, k, t = b.j, SIDES[s], thick
    sh, el, wr = j["shoulder" + s], j["elbow" + s], j["wrist" + s]
    m = muscle
    def build(c):
        if "upper" in part:
            c.blob(sh + V([k * .012, 0, -.012]), (.042 * t + .012 * m, .046 * t + .010 * m, .054), k=.02)
            c.limb(sh, el, .036 * t, .027 * t, .02)
            if m:
                mid = sh + (el - sh) * .55
                c.blob(mid + V([0, -.016, 0]), (.024, .026, .052), k=.014)
                c.blob(mid + V([k * .004, .018, .012]), (.024, .024, .056), k=.014)
        if "fore" in part:
            c.limb(el, wr, .029 * t + .002 * m, .0195 * t, .02)
            c.blob(el + (wr - el) * .28, (.031 * t + .003 * m, .029 * t + .003 * m, .045), k=.015)
    lo, hi = np.minimum(np.minimum(sh, el), wr) - .08, np.maximum(np.maximum(sh, el), wr) + .08
    return b.solid(build, lo, hi, .004, mat, ["uarm" + s, "farm" + s], paint=paint, tone=tone, soft=.012)


def hand(b, s, mat="skin", thick=1.0, paint=None):
    """Two hands: one closed around a grip that runs forward through the palm, and an open one. A pose shows one of them."""
    one_hand(b, s, mat, False, thick, paint, "closed" + s)
    if b.coarse == 1:
        one_hand(b, s, mat, True, thick, paint, "open" + s)


def one_hand(b, s, mat, open_, thick, paint, show):
    j, k, t = b.j, SIDES[s], thick
    wr, pa = j["wrist" + s], j["palm" + s]
    q = lambda x, y, z: pa + V([k * x, y, z])
    def build(c):
        c.limb(wr + (wr - pa) * .1, q(.010, 0, .022), .0185 * t, .019 * t, .01)
        c.limb(q(.012, -.016, .010), q(.012, .018, .010), .0145 * t, .0135 * t, .012)
        c.limb(q(.013, -.018, -.006), q(.013, .020, -.004), .011 * t, .010 * t, .008)
        for i, y in enumerate((-.024, -.0085, .0075, .0215)):
            r = (.0078, .0082, .0080, .0070)[i] * t
            if open_:
                long = (.052, .058, .054, .042)[i]
                a, d = q(.012, y, -.006), q(.010, y * 1.25, -.006 - long * .5)
                c.limb(a, d, r, r * .92, .003)
                c.limb(d, q(.001, y * 1.4, -.006 - long), r * .92, r * .72, .002)
            else:
                a, d, e, g = q(.014, y, -.010), q(.006, y, -.026), q(-.012, y, -.0235), q(-.017, y, -.006)
                c.limb(a, d, r, r, .003)
                c.limb(d, e, r, r * .95, .002)
                c.limb(e, g, r * .95, r * .8, .002)
        if open_:
            c.limb(q(.004, -.020, .022), q(-.006, -.040, .002), .0095 * t, .0085 * t, .006)
            c.limb(q(-.006, -.040, .002), q(-.010, -.047, -.018), .0085 * t, .0065 * t, .002)
        else:
            c.limb(q(.002, -.020, .022), q(-.014, -.032, .010), .0095 * t, .0085 * t, .006)
            c.limb(q(-.014, -.032, .010), q(-.021, -.022, -.008), .0085 * t, .007 * t, .002)
    return b.solid(build, pa - [.05, .07, .08], pa + [.05, .05, .09], .0026, mat, ["hand" + s], paint=paint, show=show)


def leg(b, s, trousers="wool", boots="leather", top=.27, thick=1.0, paint=None):
    j, k, t = b.j, SIDES[s], thick
    hip, knee, ankle, toe = (j[n + s] for n in ("hip", "knee", "ankle", "toe"))
    bones = ["pelvis", "thigh" + s, "shin" + s]
    b.limbs([(hip, knee, .064 * t, .042 * t), (knee, ankle, .042 * t, .030 * t)], trousers, bones, .0055, .02, paint=paint)
    b.slot = "boots"
    def build(c):
        up = ankle + (knee - ankle) * ((top - ankle[2]) / (knee[2] - ankle[2]))
        calf = ankle + (up - ankle) * .7
        c.limb(calf + V([0, .008, 0]), up, .042 * t, .048 * t, .012)
        c.limb(ankle, calf + V([0, .008, 0]), .031 * t, .042 * t, .015)
        heel, ball = ankle + V([0, .020, -.036]), toe + V([0, .040, .010])
        c.limb(ankle, heel, .030, .027, .015)
        c.limb(heel, ball, .027, .031, .02)
        c.limb(ball, toe + V([0, .004, .005]), .030, .022, .012)
        c.blob(ankle + V([0, -.025, -.012]), (.027, .045, .028), (28, 0, 0), k=.02)
        c.limb((ankle[0] - .1, 0, -.1), (ankle[0] + .1, 0, -.1), .1, .1, .004, cut=True)   # a flat sole
    out = b.solid(build, (min(ankle[0], toe[0]) - .075, -.16, 0), (max(ankle[0], toe[0]) + .075, .10, top + .06), .0042, boots,
                  ["shin" + s, "foot" + s], tone=lambda p: .55 + .5 * ramp(p[:, 2], .0, .05))
    for z in (.095, .135):
        ring(b, ankle + (knee - ankle) * ((z - ankle[2]) / (knee[2] - ankle[2])) + V([0, .004, 0]), .040 * t, .042 * t, .014, .005, "darkleather", ["shin" + s])
    b.slot = None
    return out


def ring(b, centre, rx, ry, width, thick, mat, bones, tilt=(0, 0), count=40, axis=None, **more):
    """A strap around a limb or the body. tilt lifts it to the left and to the front."""
    a = np.arange(16) / 16 * 2 * np.pi
    p = np.stack([np.cos(a) * rx, np.sin(a) * ry, np.cos(a) * tilt[0] - np.sin(a) * tilt[1]], 1)
    if axis is not None:
        z = unit(axis)
        x = unit(V([1.0, 0, 0]) - z[0] * z)
        p = p[:, :1] * x + p[:, 1:2] * np.cross(z, x) + p[:, 2:] * z
    p = p + V(centre, float)
    return b.band(p, width, thick, mat, bones, closed=True, out=V(centre, float), count=count, **more)


def face(b, female=False, brow=1.0, jaw=1.0, iris="#5a6a70", paint=None, stubble=0.0, stubble_colour="#2a211b", gaunt=0.0, lips="#7c4a40", age=0.5):
    """The head without hair. paint(p) gets points in head units and returns paint."""
    fem = 1.0 if female else 0.0
    def build(c):
        c.blob((0, .07, .16), (.355 - .01 * fem, .43, .335), k=.05)
        c.blob((0, -.10, -.06), (.275, .30, .37), k=.10)
        c.limb((.235 * jaw - .02 * fem, .06, -.19), (.085 * jaw - .02 * fem, -.27, -.405), .085 - .015 * fem, .070 - .015 * fem, .08)
        c.blob((0, -.315, -.415), (.085 * jaw, .070, .068), k=.05)
        c.blob((.195, -.255, -.075), (.085, .095, .055), (0, -20, 0), k=.05)
        if gaunt:
            c.blob((.235, -.26, -.215), (.07, .10, .07), k=.08 * gaunt + .02, cut=True)
        c.limb((.02, -.392, .105), (.215, -.315, .115), .040 * brow, .038 * brow, .05)
        c.blob((.145, -.425, .015), (.088, .080, .050), k=.045, cut=True)
        c.limb((0, -.385, .075), (0, -.492, -.085), .026, .036 - .006 * fem, .035)
        c.blob((0, -.488, -.105), (.036, .036, .032), k=.02)
        c.blob((.043, -.435, -.120), (.028, .042, .026), k=.018)
        c.blob((0, -.325, -.250), (.150, .070, .100), k=.08)
        c.limb((.018, -.396, -.228), (.092, -.362, -.252), .017 + .004 * fem, .007, .010)
        c.limb((0, -.394, -.287), (.080, -.366, -.270), .021 + .006 * fem, .009, .010)
        c.limb((0, -.428, -.257), (.108, -.376, -.259), .011, .008, .005, cut=True)
        c.limb((.030, -.445, -.145), (.034, -.452, -.150), .009, .009, .005, cut=True)
        for a, d, r in (((.075, -.385, .030), (.145, -.398, .050), .016), ((.145, -.398, .050), (.222, -.330, .022), .015),
                        ((.080, -.380, .000), (.145, -.388, -.018), .012), ((.145, -.388, -.018), (.215, -.335, .004), .012)):
            c.limb(a, d, r, r, .010)
        if not female and age:
            c.limb((.085, -.415, -.120), (.140, -.355, -.250), .007 * age, .006, .02, cut=True)
        c.blob((.345, .07, -.02), (.030, .075, .115), (0, 8, -18), k=.02)
        c.blob((.372, .05, -.01), (.014, .042, .070), (0, 8, -18), k=.02, cut=True)
        c.limb((0, .06, -.25), (0, .08, -.62), .24 - .03 * fem, .235 - .03 * fem, .06)
    step = .0165 * (1 + (b.coarse - 1) * .8)
    from clay import Clay
    c = Clay(step, (-4 * step, -.62, -.66), (.48, .60, .60))
    build(c)
    p, f = c.mesh(mirror=True, wear=0)
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    front = y < -.1
    col = np.zeros((len(p), 4))
    near = lambda cx, cy, cz, r: np.exp(-(((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2) / r ** 2))
    col = over(col, "#3c2219", .65 * near(.145, -.38, .015, .085))                       # deep-set eyes
    arch = np.sqrt(np.clip(1 - (x / .108) ** 2, 0, 1))
    mouth = ramp(z, -.262 - .058 * arch, -.254 - .054 * arch) * (1 - ramp(z, -.250 + .036 * arch, -.242 + .040 * arch)) * (x < .108)
    col = over(col, lips, .85 * front * mouth)
    col = over(col, "#1c0d0c", .9 * front * np.exp(-((z + .258) / .007) ** 2) * (x < .112))
    if stubble:
        grow = front * ramp(-z, .10, .24) * (1 - np.exp(-((z + .258) / .035) ** 2) * (x < .09)) + ramp(-z, .18, .28) * (y > -.1) * (y < .1) * ramp(-z, -1, .3)
        col = over(col, stubble_colour, np.clip(grow, 0, 1) * stubble)
    col = over(col, "#251a14", .75 * front * np.exp(-((z - .115 - .02 * np.sin(x * 14)) / .020) ** 2) * (x > .035) * (x < .24) * (y < -.28))
    if paint:
        col = paint(p, col)
    q = p * HEAD + FACE
    b.add(q, f, "skin", ["neck", "head"], paint=col, soft=.012)
    look_at = lambda n: over(over(over(np.zeros((len(n), 4)), iris, ramp(-n[:, 1], .80, .86)), "#050505", ramp(-n[:, 1], .95, .97)), "#6a3a30", .5 * ramp(np.abs(n[:, 0]), .55, .95))
    for k in (1, -1):
        b.ball(at(k * .145, -.322, .016), .061 * HEAD, "eye", ["head"], n=18, paint=look_at)
        # The upper lid throws a shadow over the eye.
        lid = V([[k * .070, -.392, .020], [k * .105, -.408, .044], [k * .145, -.412, .050], [k * .188, -.385, .040], [k * .228, -.340, .012]]) * HEAD + FACE
        b.band_round(lid, .010 * HEAD * (1.5 if female else 1), "hair", ["head"], tone=.25)
    return p, f


def brows(b, mat="hair", paint=None, thick=1.0, count=46):
    roots, ways = [], []
    for k in (1, -1):
        t = b.r.uniform(size=count)
        roots.append(np.stack([k * (.045 + .195 * t), -.425 + .11 * t ** 2, .098 + .045 * np.sin(t * 2.2) + b.r.normal(0, .010 * thick, count)], 1))
        ways.append(np.stack([k * np.full(count, .9), np.full(count, .1), .35 - .7 * t], 1))
    roots = np.concatenate(roots) * HEAD + FACE
    b.strands(b.grow(roots, np.concatenate(ways), .013, (0, 0, -.1), .1, 4), .0011 * thick * b.coarse ** .7, mat, ["head"], paint=paint)


SKULL = [((0, .05 * HEAD - .004, 1.066 + .10 * HEAD), (0, .09 * HEAD - .004, 1.066 + .17 * HEAD), .385 * HEAD)]
CLEAR_FACE = [((0, -.40 * HEAD - .004, 1.066 - .36 * HEAD), (0, -.40 * HEAD - .004, 1.066 + .22 * HEAD), .235 * HEAD)]
TRUNK = [((-.09, .01, .885), (.09, .01, .885), .066), ((-.05, .0, .80), (.05, 0, .80), .092)]


def scalp(b, count, where):
    """Places on the skull where hair grows, with the way out. where gets head units."""
    n = b.r.normal(size=(int(count * 4), 3))
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    p = n * [.355, .43, .335] + [0, .07, .16]
    keep = where(p[:, 0], p[:, 1], p[:, 2])
    p, n = p[keep][:count], n[keep][:count]
    return p * 1.035 * HEAD + FACE, n


def under_hood(paths, wide=.40):
    """Leaves out the locks that would come through the hood."""
    q = (paths - FACE) / HEAD
    out = (np.abs(q[..., 0]) > wide) & (q[..., 2] > -.45) | (q[..., 1] > -.12) & (q[..., 2] < -.2)
    return paths[~out.any(1)]


def beard(b, count, length, down=(0, -.25, -1), mat="hair", moustache=True, wide=.27, paint=None, radius=.0024, top=-.20):
    count = int(count / b.coarse ** 1.4)
    t = b.r.uniform(-1, 1, count)
    h = b.r.uniform(0, 1, count) ** .8
    side = np.abs(t)
    x = t * wide
    y = -.41 + .40 * side ** 2.2 + .04 * h
    z = top - .10 * (1 - side) - h * (.27 - .12 * side) + .13 * side ** 2
    roots = np.stack([x, y, z], 1) * HEAD + FACE
    ways = np.stack([t * .6, -1 + side * .8, np.full(count, -.5)], 1)
    long = length * (1 - .55 * side ** 1.5) * b.r.uniform(.6, 1.15, count) * (.55 + .45 * h)
    r = radius * b.coarse ** .55
    b.strands(b.grow(roots, ways, long, down, .4, 6, .15, TRUNK), r * b.r.uniform(.7, 1.2, count), mat, ["head", "neck", "chest"] if length > .09 else ["head"], paint=paint, soft=.05)
    if moustache:
        n = int(130 / b.coarse ** 1.4)
        k = b.r.choice([-1, 1], n)
        t = b.r.uniform(0, 1, n)
        roots = np.stack([k * (.012 + .075 * t), -.462 + .03 * t, -.178 - .02 * t], 1) * HEAD + FACE
        ways = np.stack([k * .8, np.full(n, -.35), np.full(n, -.55)], 1)
        b.strands(b.grow(roots, ways, min(.028, .012 + length * .2) * b.r.uniform(.7, 1.2, n), (0, -.05, -1), .35, 5), .0017 * b.coarse ** .55, mat, ["head"], paint=paint)


# ---------------------------------------------------------------- clothes

def legs_in_the_way(b, grow=0.0, shins=True):
    j, out = b.j, []
    out.append(("pelvis", V([-.05, 0, .60]), V([.05, 0, .60]), .078 + grow))
    for s in "LR":
        out.append(("thigh" + s, j["hip" + s], j["knee" + s], .066 + grow))
        if shins:
            out.append(("shin" + s, j["knee" + s], j["ankle" + s] + V([0, 0, .02]), .050 + grow))
    return out


def trunk_in_the_way(b, grow=0.0, arms=True):
    out = [("chest", V([-.07, .01, .85]), V([.07, .01, .85]), .088 + grow), ("spine", V([-.03, .005, .72]), V([.03, .005, .72]), .082 + grow)]
    if arms:
        for s in "LR":
            out += [("uarm" + s, b.j["shoulder" + s], b.j["elbow" + s], .046 + grow), ("farm" + s, b.j["elbow" + s], b.j["wrist" + s], .040 + grow)]
    return out


def skirt(b, top, bottom, flare, mat, look, seed=3, open_=0.0, folds=.008, waves=9, hem=None, fine=(260, 90), grow=0.0, waist=(.108, .088), capsules=None, across=30, down=12, loose=.30, **more):
    """Hangs from the waist. open_ is how wide it stands open at the front, in degrees."""
    wrap = open_ == 0
    def fn(u, v):
        a = (u * 360 if wrap else open_ / 2 + u * (360 - open_)) * math.pi / 180 - math.pi / 2
        rx, ry = waist[0] + grow + flare * v ** .85, waist[1] + grow + flare * v ** .85
        return np.cos(a) * rx, np.sin(a) * ry, top + (bottom - top) * v
    def ridges(u, v):
        return folds * ramp(v, 0, .5) * (.75 * np.sin(2 * np.pi * waves * u + 1.3 * ripple(u, seed, 3, 1, 3)) + .5 * ripple(u, seed + 5, 5, 8, 20))
    b.cloth(fn, across, down, fine, mat, ["pelvis"], lambda v: loose * v ** 1.1, capsules or legs_in_the_way(b, grow + .004), wrap=wrap, look=look, folds=ridges, hem=hem, **more)


def cape(b, top, bottom, reach, mat, look, seed=4, flare=.06, folds=.010, waves=6, hem=None, fine=(230, 150), grow=.0, wide=1.0, loose=.42, across=26, down=17, capsules=None, neck=(.078, .070), shoulders=(.172, .105), **more):
    """Lies over the shoulders and hangs down the back. reach is how far it comes around, in degrees."""
    def fn(u, v):
        a = (90 + (u - .5) * reach) * math.pi / 180
        t = np.minimum(v / .16, 1)
        e = np.sin(t * math.pi / 2)
        rx = (neck[0] + (shoulders[0] * wide - neck[0]) * e) + flare * np.maximum(v - .16, 0)
        ry = (neck[1] + (shoulders[1] - neck[1]) * e) + flare * 1.2 * np.maximum(v - .16, 0)
        fall = top - .035 * (1 - np.cos(t * math.pi / 2)) - .035 * t - (top - .07 - bottom) * np.maximum(v - .16, 0) / .84
        return np.cos(a) * rx, np.sin(a) * ry + .012, fall
    def ridges(u, v):
        return folds * ramp(v, .10, .6) * (.8 * np.sin(2 * np.pi * waves * u + 1.2 * ripple(u, seed, 3, 1, 3)) + .5 * ripple(u, seed + 5, 5, 6, 15))
    b.cloth(fn, across, down, fine, mat, ["chest"], lambda v: loose * ramp(v, .10, .9) + .012 * ramp(v, .0, .1), capsules or trunk_in_the_way(b, grow + .012) + legs_in_the_way(b, grow + .025),
            look=look, folds=ridges, hem=hem, **more)


def collar(b, top, bottom, mat, look=None, seed=6, wide=1.0, folds=.005, waves=11, hem=None, neck=(.066, .062), out=(.190, .118), fine=(240, 60), rise=0.0, drop=1.6, **more):
    """A mantle that lies around the neck and over the shoulders. It is stiff and follows the arms."""
    def fn(u, v):
        if hem:
            v = v * hem(u)
        a = u * 2 * np.pi - np.pi / 2
        e = np.sin(np.minimum(v * 1.25, 1) * np.pi / 2)
        f = folds * v * (np.sin(2 * np.pi * waves * u + ripple(u, seed, 3, 1, 3)) + .7 * ripple(u, seed + 2, 5, 7, 19))
        rx = neck[0] + (out[0] * wide - neck[0]) * e + f
        ry = neck[1] + (out[1] - neck[1]) * e + f
        z = top + rise * np.exp(-(v / .1) ** 2) + (bottom - top) * v ** drop
        return np.cos(a) * rx, np.sin(a) * ry + .010, z - .018 * np.sin(a) ** 2 * (1 - v)
    return b.surface(fn, *fine, mat, SHOULDERS, wrap=True, look=look, soft=.03, **more)


def sleeve(b, s, start, end, r0, r1, mat, look=None, hem=None, loose=.10, fine=(110, 110), folds=.004, droop=0.0, grow=.004, across=14, down=12, **more):
    """A sleeve along the arm, from start to end (0 shoulder, 1 elbow, 2 wrist). droop makes it hang wide at the wrist."""
    j, k = b.j, SIDES[s]
    sh, el, wr = j["shoulder" + s], j["elbow" + s], j["wrist" + s]
    line = lambda t: np.where((t < 1)[..., None], sh + (el - sh) * t[..., None], el + (wr - el) * (t[..., None] - 1))
    def fn(u, v):
        t = start + (end - start) * v
        r = r0 + (r1 - r0) * v ** 1.6
        a = u * 2 * np.pi
        p = line(t)
        low = np.maximum(np.sin(a), 0) * droop * v ** 2
        # At rest the arm hangs down, so a wide sleeve is wide towards the back.
        return p[..., 0] + np.cos(a) * r, p[..., 1] + np.sin(a) * r + low, p[..., 2]
    ridges = lambda u, v: folds * (np.sin(v * 34 + 2 * ripple(u, 3, 3, 1, 3)) * .8 * (1 - .5 * v) + .6 * ripple(u, 8, 4, 3, 9) * v)
    caps = [("uarm" + s, sh, el, .034 + grow), ("farm" + s, el, wr, .029 + grow), ("spine", V([0, 0, .70]), V([0, 0, .84]), .095)]
    b.cloth(fn, across, down, fine, mat, ["uarm" + s, "farm" + s], lambda v: .006 + loose * v ** 1.8, caps, wrap=True, look=look, folds=ridges, hem=hem, soft=.014, **more)


def hood(b, mat, look, size=1.0, peak=.10, seed=9, opening=(.300, .50), fine=(120, 90), lip=None, deep=0.0):
    """Drawn up over the head. The face looks out of it."""
    def fn(u, v):
        # u runs around the opening from under the chin at the left over the top, v goes from the edge to the back.
        a = -np.pi / 2 + (u - .5) * 2 * np.pi * .999 + np.pi
        ex, ez = opening
        edge = np.stack([np.sin(a - np.pi / 2 + np.pi / 2) * 0 + np.cos(a) * ex, -.40 - deep - .06 * np.sin(a) + .10 * np.cos(a) ** 2, .03 + np.sin(a) * ez], -1)
        t = v * np.pi / 2 * 1.02
        full = 1 + .42 * np.sin(np.minimum(v * 2.4, 1) * np.pi / 2)
        shrink = np.cos(np.maximum(v - .30, 0) / .70 * np.pi / 2) ** .62
        tall = .38 + .62 * shrink                        # it ends in a seam down the back
        x = edge[..., 0] * full * shrink
        z = .03 + (np.sin(a) * ez) * (1 + .22 * np.sin(np.minimum(v * 2.2, 1) * np.pi / 2)) * tall + peak * np.sin(v * np.pi) * np.maximum(np.sin(a), 0) + .06 * v
        y = edge[..., 1] + (1.02 + deep) * np.sin(t) ** .9
        z = np.where(np.sin(a) < 0, z - (.55 * np.sin(np.minimum(v * 1.6, 1) * np.pi / 2) + .10 * v) * -np.sin(a), z)
        f = .016 * v * ripple(u, seed, 5, 2, 9) + .010 * ripple(u + v * .3, seed + 1, 4, 5, 14)
        x, y, z = x * (1 + f), y, z * (1 + f)
        roll = np.exp(-(v / .035) ** 2)
        x, z = x * (1 + .06 * roll), z + .02 * roll * np.sin(a)
        return x * HEAD * size, y * HEAD * size + FACE[1], z * HEAD * size + FACE[2]
    return b.surface(fn, *fine, mat, ["head", "neck", "chest"], look=look, soft=.03)


def belt(b, z, rx, ry, width=.030, thick=.008, mat="leather", tilt=(0, 0), buckle="silver", size=.022, bones=("pelvis", "spine"), spokes=4, **more):
    ring(b, (0, .002, z), rx, ry, width, thick, mat, list(bones), tilt, 80, **more)
    if buckle:
        b.disc((0, -ry - thick * .8 + .002, z + tilt[1]), (0, -1, .1), size, .007, buckle, list(bones), spokes=spokes)


def pouch(b, angle, z, rx, ry, size=(.026, .016, .030), mat="leather", bones=("pelvis",)):
    a = math.radians(angle)
    c = V([math.sin(a) * (rx + size[1] * .8), -math.cos(a) * (ry + size[1] * .8), z])
    turn = (0, 0, angle)
    b.ball(c, size, mat, list(bones), turn, 9, tone=.9)
    b.ball(c + V([0, 0, size[2] * .35]), (size[0] * 1.08, size[1] * 1.12, size[2] * .62), "darkleather", list(bones), turn, 9)
    b.ball(c + V([math.sin(a), -math.cos(a), 0]) * size[1] * 1.1, .005, "silver", list(bones), n=6)


def bracer(b, s, mat="leather", start=.30, end=1.02, thick=1.0, straps=3, strap="darkleather", rim=None):
    j = b.j
    el, wr = j["elbow" + s], j["wrist" + s]
    p, q = el + (wr - el) * start, el + (wr - el) * end
    b.limbs([(p, q, .0355 * thick, .0265 * thick)], mat, ["farm" + s], .004, .01)
    for i in range(straps):
        t = (i + .6) / straps
        r = (.036 + (.0265 - .036) * t) * thick
        ring(b, p + (q - p) * t, r + .002, r + .002, .010, .004, strap, ["farm" + s], axis=el - wr, count=30)
    if rim:
        for t, r in ((0, .0375), (1, .0290)):
            ring(b, p + (q - p) * t, r * thick, r * thick, .012, .006, rim, ["farm" + s], axis=el - wr, count=30)


def plain(mat_colour, seed=2, dirt=.5, trim=None, trim_width=.05, length=.5, edge=False, second=None):
    """How painted cloth looks: darker towards a dirty hem, with an optional trim (colour) along the hem and open edges."""
    def look(u, v, left=None):
        n = len(u)
        paint = np.tile(np.r_[linear(mat_colour), 1.0], (n, 1))
        if second:
            paint = second(paint, u, v, left)
        if trim is not None and left is not None:
            d = -left * length
            on = (d < trim_width) & (d > trim_width * .12)
            thread = .55 + .45 * (np.sin(u * 260) * np.sin(d / trim_width * 9) > -.1)
            line = np.maximum(np.exp(-((d - trim_width * .9) / (trim_width * .10)) ** 2), np.exp(-((d - trim_width * .22) / (trim_width * .10)) ** 2))
            k = np.clip(on * (.25 + .5 * (thread > .9) * (np.sin(u * 130 + np.sin(d / trim_width * 6) * 2) > .1)) + line, 0, 1)
            if edge:
                e = np.minimum(u, 1 - u)
                k = np.maximum(k, np.clip(np.exp(-((e - .004) / .005) ** 2) + np.exp(-((e - .032) / .004) ** 2) + .5 * (e < .03) * (np.sin(v * 150 + np.sin(e * 200)) > .2), 0, 1))
            paint = over(paint, trim, k * .9)
        tone = 1 - dirt * ramp(v, .45, 1.05) + .10 * ripple(u, seed, 6, 4, 25)
        return paint, tone
    return look


# ---------------------------------------------------------------- the five classes

FRONT = lambda u: np.abs(((u + .5) % 1) - .5) * 2        # 0 in front, 1 at the back


def northborn(coarse=1.0):
    b = Builder(wide=1.13, hips=1.08, coarse=coarse, seed=11)
    skin_tone = "#8a5c46"
    woad = "#26323f"
    def body_paint(p):
        c = np.zeros((len(p), 4))
        x, z = np.abs(p[:, 0]), p[:, 2]
        lines = np.maximum(np.exp(-((x - .055 - .35 * np.abs(z - .84)) / .008) ** 2), np.exp(-((x - .085 - .3 * np.abs(z - .84)) / .006) ** 2))
        c = over(c, "#4a2e22", .5 * np.exp(-(p[:, 0] / .006) ** 2) * (p[:, 1] < 0))
        return over(c, woad, .7 * lines * (z > .74) * (p[:, 1] < 0))
    torso(b, "skin", 1.10, paint=body_paint)
    b.slot = "chest"
    # A leather jerkin, open over the chest.
    def jerkin(u, v):
        a = u * 2 * np.pi - np.pi / 2
        t = np.abs(((u + .5) % 1) - .5) * 2
        top = .800 + .10 * ramp(t, .10, .55)
        z = top + (.60 - top) * v
        w = np.interp(z, [.60, .70, .80, .90], [.118, .117, .146, .150])
        d = np.interp(z, [.60, .70, .80, .90], [.096, .095, .112, .100])
        return np.cos(a) * w, np.sin(a) * d + .004, z
    b.surface(jerkin, 200, 60, "leather", TORSO, wrap=True, look=lambda u, v: (None, (.75 + .25 * (np.abs(((v * 7) % 1) - .5) > .08)) * (1 + .35 * np.exp(-(v / .05) ** 2))), soft=.03)
    for s in "LR":
        b.slot = None
        k = SIDES[s]
        el, sh = b.j["elbow" + s], b.j["shoulder" + s]
        def tattoos(p, el=el, sh=sh):
            c = np.zeros((len(p), 4))
            t = (p - sh) @ (el - sh) / ((el - sh) @ (el - sh))
            a = np.arctan2(p[:, 1] - sh[1], (p[:, 0] - sh[0]) * k)
            m = np.exp(-((t - .52) / .035) ** 2) + np.exp(-((t - .66) / .018) ** 2) + np.exp(-((t - .32 - .08 * np.abs(np.sin(a * 2.5))) / .025) ** 2)
            return over(c, woad, np.clip(m, 0, 1) * .75)
        arm(b, s, "skin", 1.14, 1.0, paint=tattoos)
        hand(b, s, thick=1.1)
        b.slot = "gloves"
        bracer(b, s, "leather", .22, 1.0, 1.16, 3)
        el, wr = b.j["elbow" + s], b.j["wrist" + s]
        cuff = b.limbs([(el + (wr - el) * .20, el + (wr - el) * .30, .040, .040)], "fur", ["farm" + s], .006)
        b.fur(cuff, 420, .034, ["farm" + s], (0, 0, -1), .55, .0035)
        b.slot = None
        leg(b, s, "wool", "leather", .245, 1.06)
        b.slot = "boots"
        kn, an = b.j["knee" + s], b.j["ankle" + s]
        cuff = b.limbs([(an + (kn - an) * .66, an + (kn - an) * .80, .052, .056)], "fur", ["shin" + s], .006)
        b.fur(cuff, 800, .055, ["shin" + s], (0, 0, -1), .45, .0045)
    b.slot = "chest"
    # Dark wool to the knees, with leather strips over it.
    skirt(b, .655, .33, .068, "cloth", plain("#28262a", dirt=.55), hem=ragged(21, .26, 20), folds=.009, waves=10)
    for i, a in enumerate((-24, 24, 78, -78, 130, -130, 180)):
        strip(b, a, .64, .34 if i < 2 else .38, .060, "leather", seed=i, flare=.076)
    strip(b, 0, .64, .30, .070, "darkleather", seed=9, flare=.08)
    b.slot = "belt"
    # Fur around the waist, two belts over it.
    waist = b.surface(lambda u, v: (np.cos(u * 2 * np.pi) * (.112 + .012 * v), np.sin(u * 2 * np.pi) * (.088 + .012 * v), .690 - .065 * v), 60, 8, "fur", ["pelvis", "spine"], wrap=True)
    b.fur((waist[0], waist[1][:, ::-1]), 1100, .050, ["pelvis", "spine"], (0, 0, -1), .55, .0045)
    belt(b, .690, .122, .099, .030, .009, "leather", (.004, 0), "silver", .026)
    belt(b, .655, .134, .112, .022, .008, "darkleather", (-.022, -.006), None)
    pouch(b, -62, .632, .125, .105)
    b.slot = "chest"
    # Straps over the chest, meeting under a brooch.
    b.band([(.135, .0, .905), (.085, -.10, .86), (0, -.12, .80), (-.085, -.09, .72), (-.12, .0, .69)], .026, .008, "leather", TORSO, snap=.010, count=70)
    b.band([(.135, .0, .905), (.09, .10, .84), (0, .12, .78), (-.09, .09, .72), (-.12, .0, .69)], .026, .008, "leather", TORSO, snap=.010, count=70)
    b.band([(-.135, .0, .905), (-.085, -.10, .87), (0, -.12, .815), (.085, -.09, .74), (.12, .0, .71)], .020, .007, "darkleather", TORSO, snap=.009, count=70)
    b.slot = "shoulders"
    # The mantle of dark fur.
    m = collar(b, .972, .868, "fur", None, wide=1.13, neck=(.070, .066), out=(.205, .118), folds=.006, waves=5, drop=2.6, tone=.5)
    p, f = m[0], m[1]
    outward = lambda q: 1.0 - .80 * (np.abs(q[:, 0]) < .05) * (q[:, 1] < 0)
    way = (0, 0, -1)
    n = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    if (n @ V([0, 0, 1.0])).sum() < 0:
        f = f[:, ::-1]
    b.fur((p, f), 3400, .068, SHOULDERS, way, .55, .0062, outward)
    b.fur((p, f), 1500, .046, SHOULDERS, way, .75, .0042, outward, paint="#8b7d6c")
    b.disc((.078, -.112, .868), (.35, -1, .30), .030, .010, "silver", ["chest"], spokes=6)
    b.slot = None
    # The head: hair swept back into braids, a long beard, war paint.
    def war_paint(p, c):
        x, y, z = p.T
        front = y < -.12
        c = over(c, woad, .85 * front * np.exp(-((x - .150 - .05 * z) / .030) ** 2) * (z > -.24) * (z < .34))
        c = over(c, woad, .75 * front * np.exp(-((x + .175 + .05 * z) / .016) ** 2) * (z > -.16) * (z < .30))
        return over(c, woad, .7 * front * np.exp(-((np.abs(x) - .03) / .012) ** 2) * (z > .16) * (z < .36))
    face(b, brow=1.25, jaw=1.12, iris="#7d97a4", paint=war_paint, age=1.0)
    blond = "#6d5236"
    brows(b, paint=blond, thick=1.4)
    beard(b, 620, .105, (0, -.10, -1), wide=.29, paint=blond, radius=.0030)
    b.braid([at(0, -.40, -.50), at(0, -.50, -.75), (0, -.108, .915), (0, -.125, .855), (0, -.128, .800)], .0125, "hair", ["head", "chest"], paint=blond)
    ring(b, (0, -.127, .822), .010, .010, .014, .004, "silver", ["chest"], count=16)
    b.slot = "helmet"
    roots, ways = scalp(b, int(1700 / coarse ** 1.6), lambda x, y, z: (z > .13 - .35 * (y + .1)) & (y > -.30 + .25 * (np.abs(x) > .2)) & (z > -.16))
    b.strands(b.grow(roots, ways * .12 + [0, .9, .05], .16 * b.r.uniform(.7, 1.1, len(roots)), (0, .18, -1), .34, 11, .12, SKULL + TRUNK), .0030 * coarse ** .6, "hair", ["head", "neck", "chest"], paint=blond, soft=.05)
    for k in (1, -1):
        b.braid([at(k * .34, -.08, .16), at(k * .41, -.05, -.20), (k * .078, -.045, .960), (k * .088, -.098, .895), (k * .080, -.120, .820)], .0088, "hair", ["head", "chest"], paint=blond)
    return b.finish()


def strip(b, angle, top, bottom, width, mat, seed=1, flare=.07, look=None, hem=None, waist=(.120, .098), fine=(22, 60), grow=.016):
    """A strip of leather or cloth that hangs from the belt."""
    a0 = math.radians(angle) - math.pi / 2
    def fn(u, v):
        rx, ry = waist[0] + flare * v ** .85, waist[1] + flare * v ** .85
        a = a0 + (u - .5) * width / .11 * (1 - .12 * v)
        return np.cos(a) * rx, np.sin(a) * ry, top + (bottom - top) * v
    look = look or (lambda u, v, left: (None, (.8 + .45 * (np.minimum(u, 1 - u) < .10)) * (1 - .45 * ramp(v, .5, 1))))
    b.cloth(fn, 4, 9, fine, mat, ["pelvis"], lambda v: .30 * v ** 1.1, legs_in_the_way(b, grow), look=look, hem=hem or ragged(seed + 40, .10, 4), stiff=2.0)


# from x, y to x, y, thickness: body, head, mane, legs, tail
LION = [(-.10, -.25, .12, .45, .20), (.12, .45, .22, .78, .20), (.22, .85, .42, .86, .11), (.42, .82, .50, .76, .06), (.02, .95, .20, .98, .09), (-.05, .70, .10, .75, .12),
        (.15, .45, .50, .55, .07), (.50, .55, .66, .72, .06), (.10, .25, .48, .18, .07), (.48, .18, .66, .30, .06), (-.10, -.25, .28, -.38, .11), (.28, -.38, .22, -.72, .07), (.22, -.72, .44, -.74, .06),
        (-.12, -.30, -.28, -.62, .10), (-.28, -.62, -.16, -.95, .07), (-.16, -.95, .08, -.98, .06), (-.22, -.35, -.55, -.20, .045), (-.55, -.20, -.40, .15, .045), (-.40, .15, -.58, .48, .045), (-.58, .48, -.46, .74, .08)]


def nobleman(coarse=1.0):
    b = Builder(wide=1.0, coarse=coarse, seed=12)
    black, gold, wine = "#1c1a20", "#a07a38", "#471019"
    def coat_paint(p):
        c = np.tile(np.r_[linear(black), 1.0], (len(p), 1))
        x, z = np.abs(p[:, 0]), p[:, 2]
        front = p[:, 1] < 0
        lace = np.exp(-((x - .016) / .0035) ** 2) + np.exp(-((x - .040 - .16 * ramp(z, .70, .90)) / .0035) ** 2)
        scroll = .55 * (np.sin(z * 170 + 3 * np.sin(x * 160)) > .55) * (x > .018) * (x < .038 + .16 * ramp(z, .70, .90))
        return over(c, gold, np.clip(lace + scroll, 0, 1) * front * .9)
    torso(b, "cloth", 1.0, paint=coat_paint, puff=.006)
    for i in range(7):
        b.ball((0, -.0755 - .015 * math.sin(max(0, (i - 1) / 5) * math.pi) - (.012 if i > 2 else 0), .66 + i * .030), .0055, "gold", TORSO, n=7)
    for s in "LR":
        b.slot = None
        k = SIDES[s]
        arm(b, s, "cloth", 1.08, 0, paint=black)
        b.slot = "chest"
        sleeve(b, s, -.10, 1.86, .052, .040, "cloth", plain(black, dirt=.1), loose=.006, folds=.0028)
        el, wr = b.j["elbow" + s], b.j["wrist" + s]
        b.slot = "gloves"
        # A turned-back cuff, and lace under it.
        d = unit(el - wr)
        b.surface(lambda u, v, el=el, wr=wr: tube_at(el + (wr - el) * .70, wr + (el - wr) * .04, .036, .046, u, v), 70, 14, "cloth", ["farm" + s], wrap=True,
                  look=lambda u, v: (over(np.tile(np.r_[linear(black), 1.0], (len(u), 1)), gold, np.clip(np.exp(-((v - .08) / .06) ** 2) + np.exp(-((v - .95) / .06) ** 2) + .5 * (np.sin(u * 60 + 3 * np.sin(v * 7)) > .6), 0, 1)), None))
        b.surface(lambda u, v, el=el, wr=wr: tube_at(wr + (el - wr) * .10, wr - (el - wr) * .13, .030, .044 + .007 * np.sin(u * 2 * np.pi * 11), u, v), 160, 12, "cloth", ["farm" + s, "hand" + s], wrap=True, paint="#8f887a")
        b.slot = None
        hand(b, s, "darkleather", thick=1.06)
        leg(b, s, "wool", "darkleather", .345, 1.0)
        b.slot = "boots"
        ring(b, b.j["knee" + s] + V([0, .002, .012]), .053, .054, .030, .007, "darkleather", ["shin" + s, "thigh" + s])
    b.slot = "chest"
    # The skirts of the coat, open in front.
    def facing(paint, u, v, left):
        return paint
    skirt(b, .665, .345, .085, "cloth", plain(black, trim=gold, trim_width=.034, length=.32, edge=True, dirt=.25), open_=26, folds=.008, waves=7, fine=(300, 110), grow=.006)
    b.slot = "belt"
    belt(b, .672, .116, .092, .040, .008, "leather", (0, 0), None)
    belt(b, .655, .121, .097, .022, .008, "darkleather", (-.012, -.004), "gold", .020)
    b.surface(lambda u, v: (np.cos(u * 2 * np.pi) * .1135, np.sin(u * 2 * np.pi) * .0895 + .002, .705 - .045 * v + .003 * np.sin(v * 25)), 90, 14, "cloth", ["pelvis", "spine"], wrap=True, paint="#3d1017")
    b.slot = "chest"
    # A high collar and a cravat.
    b.surface(lambda u, v: collar_at(u, v, .945, .055, .052, .050, 40), 90, 16, "cloth", ["neck", "chest"],
              look=lambda u, v: (over(np.tile(np.r_[linear(black), 1.0], (len(u), 1)), gold, np.exp(-((v - .07) / .05) ** 2) + np.exp(-((np.minimum(u, 1 - u) - .012) / .012) ** 2)), None))
    linen = "#99917f"
    ring(b, (0, -.002, .968), .049, .048, .034, .006, "cloth", ["neck"], paint=linen)
    for i, (z, w) in enumerate(((.940, .026), (.915, .034), (.888, .030))):
        b.surface(lambda u, v, z=z, w=w, i=i: ((u - .5) * 2 * w * (.35 + .65 * v), -.070 - .014 * i - .012 * v + .006 * np.sin(u * 2 * np.pi * 4) * v - .012 * (z < .93), z - .036 * v + .004 * np.cos(u * 25) * v),
                  46, 14, "cloth", ["chest", "neck"], paint=linen)
    b.disc((0, -.092, .938), (0, -1, .2), .011, .006, "gold", ["chest", "neck"], spokes=0)
    b.slot = "shoulders"
    # The cape, wine red, thrown back, with a chain across the chest.
    def lion(paint, u, v, left):
        # A rampant lion from sticks: x to the side, y up.
        x, y = (u - .5) * .66, (.50 - v) * .76
        mark = np.zeros(len(u))
        for x0, y0, x1, y1, r in LION:
            ax, ay = x - x0 * .105, y - y0 * .105
            bx, by = (x1 - x0) * .105, (y1 - y0) * .105
            t = np.clip((ax * bx + ay * by) / (bx * bx + by * by), 0, 1)
            mark = np.maximum(mark, np.hypot(ax - t * bx, ay - t * by) < r * .105)
        damask = .22 * (np.sin(u * 95) * np.sin(v * 62) > .35)
        return over(over(paint, "#2a0a10", damask), gold, np.clip(mark, 0, 1) * .85)
    cape(b, .945, .20, 236, "cloth", plain(wine, trim=gold, trim_width=.045, length=.76, edge=True, dirt=.3, second=lion), wide=1.05, flare=.10, folds=.012, waves=7, grow=.010)
    fur = collar(b, .968, .878, "fur", None, wide=1.0, neck=(.076, .072), out=(.194, .134), folds=.003, waves=5, hem=lambda u: .12 + .88 * ramp(np.abs(((u + .5) % 1) - .5) * 2, .20, .42), tone=.45)
    back = lambda q: ramp(q[:, 1] + .9 * np.abs(q[:, 0]) - .02, .0, .05)
    flip = fur[1] if up_facing(*fur) else fur[1][:, ::-1]
    b.fur((fur[0], flip), 2600, .038, SHOULDERS, (0, 0, -1), .62, .0042, back, paint="#4b4643")
    for k in (1, -1):
        b.disc((k * .088, -.095, .893), (k * .4, -1, .35), .021, .008, "gold", ["chest"], spokes=5)
    chain(b, [(.088, -.103, .885), (.045, -.118, .858), (0, -.122, .848), (-.045, -.118, .858), (-.088, -.103, .885)], .0065, "gold", ["chest"], 15)
    b.slot = None
    # Dark hair to the collar and a trimmed beard.
    face(b, brow=1.0, jaw=1.0, iris="#6b5a3a", stubble=.35, age=.5)
    dark = "#2a1e18"
    brows(b, paint=dark, thick=1.1)
    beard(b, 420, .016, (0, -.2, -1), wide=.26, paint=dark, radius=.0019, top=-.21)
    b.slot = "helmet"
    roots, ways = scalp(b, int(1900 / coarse ** 1.6), lambda x, y, z: (z > .24 - .52 * (y + .08)) & (y > -.27) & (z > -.18))
    sideways = np.stack([np.sign(roots[:, 0] - .006) * .42, np.full(len(roots), .75), np.full(len(roots), .05)], 1)
    b.strands(b.grow(roots, ways * .18 + sideways, .108 * b.r.uniform(.65, 1.1, len(roots)), (0, .10, -1), .36, 11, .45, SKULL + TRUNK), .0030 * coarse ** .6, "hair", ["head", "neck"], paint=dark, soft=.05)
    return b.finish()


def tube_at(a, c, r0, r1, u, v):
    """A round tube from a to c."""
    a, c = V(a, float), V(c, float)
    z = unit(c - a)
    x = unit(np.cross([0, 1.0, 0], z))
    y = np.cross(z, x)
    r = r0 + (r1 - r0) * v
    p = a + (c - a) * np.asarray(v)[..., None] + (np.cos(u * 2 * np.pi) * r)[..., None] * x + (np.sin(u * 2 * np.pi) * r)[..., None] * y
    return p[..., 0], p[..., 1], p[..., 2]


def collar_at(u, v, z, rx, ry, height, open_):
    a = np.radians(-90 + open_ / 2 + u * (360 - open_))
    out = 1 + .20 * (1 - v)
    return np.cos(a) * rx * out, np.sin(a) * ry * out + .004, z + height * (1 - v) * (.75 + .25 * np.sin(a) + .10)


def up_facing(p, f):
    n = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    return (n[:, 2]).sum() > 0


def chain(b, points, size, mat, bones, count):
    from clay import resample
    p = resample(points, count)
    for i in range(count - 1):
        mid, way = (p[i] + p[i + 1]) / 2, unit(p[i + 1] - p[i])
        side = unit(np.cross(way, [0, 1.0, 0])) if i % 2 else V([0, 1.0, 0])
        a = np.arange(12) / 12 * 2 * np.pi
        line = mid + np.cos(a)[:, None] * way * size + np.sin(a)[:, None] * side * size * .62
        b.band_round(line, size * .24, mat, bones, closed=True, sides=6)


def cross(b, centre, size, thick, mat, bones, facing=(0, -1, 0)):
    c = V(centre, float)
    for a, d in (((0, 0, size), (0, 0, -size * 1.35)), ((-size * .72, 0, size * .25), (size * .72, 0, size * .25))):
        b.limbs([(c + V(a), c + V(d), thick, thick * 1.25), (c + V(d), c + V(a), thick, thick * 1.25)], mat, bones, .0024, .002)


def acolyte(coarse=1.0):
    b = Builder(wide=1.0, coarse=coarse, seed=13)
    habit, linen, blood = "#4c4438", "#8b8371", "#571713"
    torso(b, "cloth", 1.0, paint=habit, puff=.010)
    for s in "LR":
        b.slot = None
        arm(b, s, "skin", .98, 0, ("fore",))
        arm(b, s, "cloth", 1.0, 0, ("upper",), paint=habit)
        hand(b, s)
        el, wr = b.j["elbow" + s], b.j["wrist" + s]
        b.slot = "gloves"
        # Linen wrapped around the forearms.
        for i in range(8):
            t = .34 + i * .085
            r = .033 - .010 * t
            ring(b, el + (wr - el) * t, r + .0035, r + .0035, .020, .004, "cloth", ["farm" + s], (.006 * (-1) ** i, .004), axis=el - wr, count=26, paint="#6d6353")
        b.slot = "chest"
        sleeve(b, s, -.10, 1.72, .056, .060, "cloth", plain(habit, dirt=.4), hem=ragged(31, .12, 9), loose=.10, droop=.055, folds=.005)
        b.slot = None
        leg(b, s, "wool", "leather", .16, .94)
    b.slot = "chest"
    # The habit to the ankles, and over it a pale scapular with a dark red cross, front and back.
    skirt(b, .665, .075, .100, "cloth", plain(habit, dirt=.65), hem=ragged(32, .10, 30), folds=.011, waves=11, fine=(300, 170), down=16, grow=.008, loose=.34)
    def red_cross(paint, u, v, left):
        x, y = (u - .5), v
        mark = (np.abs(x) < .085) * (y > .20) * (y < .74) + (np.abs(y - .33) < .030) * (np.abs(x) < .30)
        rim = (np.minimum(u, 1 - u) < .07) * (np.minimum(u, 1 - u) > .03) + (left > -.045) * (left < -.02)
        worn = .72 + .28 * np.sin(u * 40 + 9 * v) * np.sin(v * 70)
        return over(paint, blood, np.clip(mark * worn + rim * .7, 0, 1) * .92)
    for angle in (0, 180):
        strip(b, angle, .66, .13, .125, "cloth", seed=3 + angle, flare=.122, waist=(.140, .118), look=plain(linen, dirt=.6, second=red_cross), hem=ragged(35 + angle, .10, 9), fine=(70, 170), grow=.046)
        a = math.radians(angle)
        def chest_part(u, v, d=math.cos(a)):
            z = .925 - .27 * v
            w = .066 + .012 * v
            y = np.interp(z, [.65, .72, .80, .86, .925], [.094, .092, .103, .103, .074])
            x = (u - .5) * 2 * w
            return x * d, -d * (y + .010 - 6.0 * x ** 2 * .35), z
        b.surface(chest_part, 60, 60, "cloth", TORSO, look=lambda u, v: plain(linen, dirt=0, second=lambda p, u, v, left: over(p, blood, np.clip((np.minimum(u, 1 - u) < .07) * (np.minimum(u, 1 - u) > .03), 0, 1) * .64))(u, v), soft=.03)
    b.slot = "belt"
    # A rope belt with a hanging end, and a leather one with a round cross buckle.
    belt(b, .672, .130, .110, .034, .009, "leather", (0, 0), "silver", .026, spokes=2)
    for off in (0, .007):
        a = np.linspace(0, 2 * np.pi, 90, endpoint=False)
        b.band_round(np.stack([np.cos(a) * .137, np.sin(a) * .117, .648 - off + .004 * np.cos(a)], 1), .0052, "cloth", ["pelvis", "spine"], closed=True, paint="#6b5c40", tone=.8 + .2 * 1)
    from clay import resample
    for k, z in ((-.045, .44), (-.060, .49)):
        b.band_round(resample([(k, -.118, .645), (k - .004, -.150, .60), (k - .006, -.165, .54), (k - .008, -.180, z)], 24), .0045, "cloth", ["pelvis", "thighR"], paint="#6b5c40")
        b.ball((k - .008, -.180, z - .004), (.008, .008, .014), "cloth", ["pelvis", "thighR"], paint="#6b5c40", n=8)
    b.slot = "shoulders"
    # The cowl lies on the shoulders, the hood hangs down the back.
    collar(b, .985, .800, "cloth", lambda u, v: plain("#574e40", dirt=.35)(u, v, v - 1), wide=1.0, neck=(.064, .062), out=(.198, .128), folds=.007, waves=9, hem=ragged(36, .24, 22), rise=.004, fine=(300, 90))
    for i, (r, z, t) in enumerate(((.070, .972, .021), (.084, .955, .022), (.066, .992, .014))):
        a = np.linspace(0, 2 * np.pi, 80, endpoint=False)
        b.band_round(np.stack([np.cos(a) * r * 1.12, np.sin(a) * r + .010, z + .010 * np.sin(a) + .003 * np.sin(5 * a + i)], 1), t * (1 + .15 * np.sin(7 * a + 2 * i)), "cloth", ["chest", "neck"], closed=True, sides=12, paint="#574e40")
    b.surface(lambda u, v: ((u - .5) * 2 * .085 * np.sin(np.clip(1.15 - v, 0, 1) * np.pi / 2) ** .7 , .092 + .050 * np.sin(v * np.pi) * (1 - (2 * u - 1) ** 2) + .012 * (1 - v), .975 - .21 * v), 60, 50, "cloth", ["chest"],
              look=lambda u, v: plain("#574e40", dirt=.3)(u, v))
    b.slot = "chest"
    # Prayer beads with a cross.
    a = np.linspace(-1.75, 1.75, 21)
    x = np.sin(a) * .100
    y = -np.cos(a) * .138 + .004
    z = .968 - .150 * (np.cos(a / 2) ** 2) + .012
    for i in range(21):
        b.ball((x[i], y[i] - .008 * (np.cos(a[i]) > 0), z[i]), .0098, "wood", ["chest"], n=9)
    cross(b, (0, -.146, .800), .024, .0044, "silver", ["chest"])
    b.slot = None
    # Shaven head, grey beard, thin lines of old scars.
    def scars(p, c):
        x, y, z = p.T
        c = over(c, "#3b3230", .28 * ramp(z, .12, .30) * (y > -.33))
        for k, (x0, slope, lo, hi) in enumerate(((.12, .5, .18, .42), (-.17, -.3, -.12, .10), (-.05, .8, .28, .46))):
            c = over(c, "#4d2620", .75 * np.exp(-((x - x0 - slope * (z - lo)) / .007) ** 2) * (z > lo) * (z < hi) * (y < 0))
        return c
    face(b, brow=1.05, jaw=.98, iris="#8a8f88", paint=scars, stubble=.45, stubble_colour="#4a433d", gaunt=.8, age=1.3)
    brows(b, paint="#3f3833", thick=1.2)
    beard(b, 520, .036, (0, -.25, -1), wide=.27, paint="#5d554c", radius=.0021)
    return b.finish()


def mystic(coarse=1.0):
    b = Builder(wide=.84, tall=.955, hips=.95, coarse=coarse, seed=14)
    global FACE
    keep, FACE = FACE, FACE * [1, 1, .955]
    try:
        return _mystic(b, coarse)
    finally:
        FACE = keep


def _mystic(b, coarse):
    z = lambda h: h * .955
    violet, dark, gold = "#33183a", "#1a1119", "#94713a"
    def dress(p):
        c = np.tile(np.r_[linear(dark), 1.0], (len(p), 1))
        x, h = np.abs(p[:, 0]), p[:, 2] / .955
        bare = (p[:, 1] < -.01) * (h > .845 + 1.35 * x * (x < .06) + .08 * (x >= .06)) + (h > .925)
        c[bare > 0] = 0
        lace = (np.exp(-((h - .845 - 1.35 * x) / .006) ** 2) * (x < .066) * (p[:, 1] < 0)) + np.exp(-((x - .030) / .003) ** 2) * (h < .83) * (p[:, 1] < 0)
        return over(c, gold, np.clip(lace, 0, 1) * .9)
    def build(c):
        c.blob((0, .004, z(.60)), (.104, .076, .080), k=.03)
        c.blob((0, .002, z(.705)), (.074, .058, .09), k=.05)
        c.blob((0, .008, z(.815)), (.094, .072, .11), k=.05)
        c.limb((0, .012, z(.895)), (.084, .008, z(.893)), .040, .034, .03)
        c.limb((0, .018, z(.95)), (.075, .012, z(.915)), .024, .019, .03)
        c.limb((0, .012, z(.90)), (0, .002, z(1.0)), .032, .030, .02)
        c.blob((.041, -.060, z(.832)), (.042, .040, .042), k=.018)
    def bare_or_not(p):
        return dress(p)
    p, f = b.solid(build, (-.2, -.14, .45), (.18, .14, .98), .0040, "skin", TORSO, mirror=True, paint=bare_or_not, soft=.03)
    mid = (p[f[:, 0]] + p[f[:, 1]] + p[f[:, 2]]) / 3
    n = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    b.torso_tree = (cKDTree(mid), mid, n)
    b.slot = "chest"
    # The corset, laced in front.
    def corset(u, v):
        a = u * 2 * np.pi - np.pi / 2
        h = z(.815 - .175 * v + .022 * np.cos(a + np.pi / 2) * (1 - v) * -1)
        w = np.interp(h / .955, [.62, .70, .80, .84], [.104, .082, .100, .104])
        d = np.interp(h / .955, [.62, .70, .80, .84], [.080, .066, .094, .098])
        return np.cos(a) * w, np.sin(a) * d + .003, h
    b.surface(corset, 160, 46, "darkleather", TORSO, wrap=True, soft=.03, look=lambda u, v: (over(np.zeros((len(u), 4)), gold, np.clip(np.exp(-((v - .04) / .03) ** 2) + np.exp(-((v - .96) / .03) ** 2), 0, 1)), .75 + .4 * (np.abs(((u * 22) % 1) - .5) < .38)))
    for i in range(6):
        h = z(.795 - i * .024)
        y = -np.interp(h / .955, [.62, .70, .80, .84], [.080, .066, .094, .098]) - .004
        for k in (1, -1):
            b.band_round(V([(k * .015, y, h), (0, y - .003, h - .010), (-k * .015, y, h - .020)]), .0022, "gold", TORSO, tone=.7)
    for s in "LR":
        b.slot = None
        upper = b.j["elbow" + s][2] + .02
        arm(b, s, "skin", .80, 0, paint=lambda p, upper=upper: colour(violet, ramp(p[:, 2], upper, upper + .01)))
        hand(b, s, thick=.80)
        wr, el = b.j["wrist" + s], b.j["elbow" + s]
        b.slot = "gloves"
        for t in (.90, .97):
            ring(b, wr + (el - wr) * (1 - t), .021, .021, .009, .004, "gold", ["farm" + s], axis=el - wr, count=26)
        b.slot = "chest"
        sleeve(b, s, -.12, 1.74, .046, .074, "cloth", plain(violet, trim=gold, trim_width=.030, length=.30, dirt=.3), loose=.22, droop=.135, folds=.005, fine=(150, 130), across=18, hem=lambda u: .86 + .14 * (.5 + .5 * np.sin(u * 2 * np.pi)))
        b.slot = None
        leg(b, s, "wool", "darkleather", .20, .80)
    b.slot = "chest"
    # A long dark gown, and over it open violet skirts with a gold trim.
    skirt(b, z(.655), z(.045), .125, "cloth", plain(dark, dirt=.5, trim=gold, trim_width=.022, length=.58), folds=.012, waves=12, fine=(320, 180), down=16, waist=(.098, .078), loose=.36, hem=ragged(51, .05, 30))
    skirt(b, z(.660), z(.075), .150, "cloth", plain(violet, trim=gold, trim_width=.040, length=.56, edge=True, dirt=.45), open_=74, folds=.012, waves=9, fine=(320, 180), down=16, waist=(.102, .082), grow=.010, loose=.38, hem=ragged(52, .14, 22))
    strip(b, 0, z(.65), z(.20), .058, "cloth", seed=8, flare=.128, waist=(.106, .088), grow=.02, fine=(40, 120), hem=lambda u: 1 - .16 * np.abs(2 * u - 1),
          look=plain("#2a1430", dirt=.4, second=lambda p, u, v, left: over(p, gold, np.clip((np.minimum(u, 1 - u) < .11) * (np.minimum(u, 1 - u) > .05) + (left > -.05) * (left < -.02) + (np.abs(np.abs(u - .5) - .16 * np.abs(np.sin(v * 24))) < .035), 0, 1) * .85)))
    b.slot = "belt"
    belt(b, z(.672), .100, .080, .030, .008, "leather", (0, 0), "gold", .021, spokes=4)
    belt(b, z(.640), .115, .094, .018, .007, "darkleather", (.018, -.004), None)
    pouch(b, 58, z(.625), .110, .090, (.022, .014, .026))
    for a, drop in ((-52, .050), (-30, .036), (34, .040)):
        x, y = math.sin(math.radians(a)) * .118, -math.cos(math.radians(a)) * .098
        chain(b, [(x, y, z(.635)), (x * 1.06, y * 1.06, z(.635) - drop)], .0045, "gold", ["pelvis"], 7)
        b.disc((x * 1.07, y * 1.07, z(.635) - drop - .012), (x, y, .1), .012, .004, "gold", ["pelvis"], spokes=4)
    b.ball((-.090, -.086, z(.60)), (.010, .010, .015), "gem", ["pelvis"], n=10)
    b.slot = "shoulders"
    # The mantle with its sun brooch.
    collar(b, z(.965), z(.80), "cloth", lambda u, v: plain(violet, trim=gold, trim_width=.032, length=.17, dirt=.2)(u, v, v - 1), wide=.84, neck=(.060, .058), out=(.205, .128), folds=.005, waves=9, hem=lambda u: .60 + .40 * ramp(FRONT(u), .03, .28) - .62 * ramp(FRONT(u), .80, .92), fine=(300, 80), rise=0)
    sun(b, (0, -.099, z(.880)), .026, ["chest"])
    cape(b, z(.955), z(.10), 200, "cloth", plain(violet, trim=gold, trim_width=.045, length=.80, edge=True, dirt=.45, second=sun_on_the_back(gold)), wide=.86, flare=.10, folds=.012, waves=7, hem=ragged(53, .13, 20), grow=.02)
    b.slot = "helmet"
    hood(b, "cloth", lambda u, v: (over(np.tile(np.r_[linear(violet), 1.0], (len(u), 1)), gold, np.clip(np.exp(-((v - .02) / .012) ** 2) + np.exp(-((v - .15) / .010) ** 2) + .55 * (v < .14) * (v > .03) * (np.sin(u * 170 + 2 * np.sin(v * 60)) > .35), 0, 1) * .9), 1 - .25 * v), peak=.16, opening=(.40, .57), deep=.0, size=1.03)
    b.slot = None
    # Her face: dark eyes with paint running down under them.
    def kohl(p, c):
        x, y, zz = p.T
        ax, front = np.abs(x), y < -.12
        c = over(c, "#120d10", .85 * front * np.exp(-(((ax - .145) / .095) ** 2 + ((zz - .020) / .040) ** 2)))
        for off, low in ((.110, -.18), (.150, -.24), (.185, -.13)):
            c = over(c, "#15101a", .8 * front * np.exp(-((ax - off) / .008) ** 2) * (zz < .0) * (zz > low))
        return over(c, "#c9a893", .10 * np.ones(len(p)))
    face(b, female=True, brow=.62, jaw=.84, iris="#8a6fc0", paint=kohl, lips="#4f1f28", age=0)
    raven = "#1c1416"
    brows(b, paint=raven, thick=.8)
    b.slot = "helmet"
    roots, ways = scalp(b, int(1500 / coarse ** 1.6), lambda x, y, zz: (zz > .10 - .5 * (y + .10)) & (y > -.36) & (y < .05) & (zz > -.2) & (np.abs(x) > .004))
    side = np.sign(roots[:, 0])[:, None]
    clear = [(V(p_) - [0, 0, .048], V(q_) - [0, 0, .048], r) for p_, q_, r in SKULL + CLEAR_FACE] + [((-.05, .0, z(.885)), (.05, .0, z(.885)), .084), ((-.03, -.03, z(.83)), (.03, -.03, z(.83)), .098)]
    comb = np.concatenate([side * .02, np.full((len(roots), 1), -.22), np.full((len(roots), 1), -1.0)], 1)
    b.strands(under_hood(b.grow(roots, ways * .10 + np.concatenate([side * .8, np.full((len(roots), 1), -.25), np.full((len(roots), 1), -.3)], 1), .29 * b.r.uniform(.6, 1.1, len(roots)), comb, .34, 15, .22, clear), .42), .0029 * coarse ** .6, "hair", ["head", "neck", "chest"], paint=raven, soft=.05)
    for k in (1, -1):
        b.disc(at(k * .39, -.03, -.24), (k, -.4, 0), .010, .004, "gold", ["head"], spokes=4)
        b.braid([at(k * .30, -.30, -.1), at(k * .36, -.40, -.50), (k * .062, -.112, z(.90)), (k * .070, -.126, z(.80)), (k * .072, -.118, z(.70))], .0080, "hair", ["head", "chest"], paint="#241a1c")
    return b.finish()


def sun(b, centre, size, bones):
    c = V(centre, float)
    b.disc(c, (0, -1, .15), size * .62, .008, "gold", bones, spokes=8)
    for i in range(16):
        a = i / 16 * 2 * np.pi
        d = V([math.cos(a), 0, math.sin(a)])
        r = size * (1.25 if i % 2 == 0 else .92)
        b.strands((c + d * np.linspace(size * .5, r, 4)[:, None] - V([0, .003, 0]))[None], .0040, "gold", bones, tone=1.1, flat=.6)


def sun_on_the_back(gold):
    def second(paint, u, v, left):
        x, y = (u - .5) * .62, (v - .40) * .80
        r, a = np.hypot(x, y), np.arctan2(y, x)
        mark = (np.abs(r - .045) < .006) + (np.abs(r - .024) < .005) + (r > .05) * (r < .085 + .03 * (np.cos(a * 4) > .9)) * (np.cos(a * 12) > .75) + (np.abs(x) < .004) * (y > .08) * (y < .30)
        return over(paint, gold, np.clip(mark, 0, 1) * .85)
    return second


def outcast(coarse=1.0):
    b = Builder(wide=.98, coarse=coarse, seed=15)
    coal, wine, dust = "#1d1b1e", "#451319", "#2b2828"
    torso(b, "darkleather", .98, puff=.006, tone=lambda p: .8 + .35 * (np.abs(((p[:, 2] * 30) % 1) - .5) < .42))
    for s in "LR":
        b.slot = None
        k = SIDES[s]
        arm(b, s, "cloth", 1.02, 0, paint=dust)
        b.slot = "chest"
        sleeve(b, s, -.10, 1.45, .050, .044, "cloth", plain(dust, dirt=.2), loose=.010, folds=.0045, hem=ragged(61, .10, 9))
        b.slot = None
        hand(b, s, "skin", thick=1.0)
        b.slot = "gloves"
        bracer(b, s, "darkleather", .18, 1.02, 1.18, 4, "leather")
        b.slot = "shoulders"
        # Three plates of leather over each shoulder.
        sh, el = b.j["shoulder" + s], b.j["elbow" + s]
        for i in range(3):
            plate(b, sh, el, s, i)
        b.slot = None
        leg(b, s, "wool", "darkleather", .325, 1.0)
        b.slot = "boots"
        kn = b.j["knee" + s]
        b.ball(kn + V([0, -.030, .008]), (.038, .024, .044), "leather", ["shin" + s, "thigh" + s], n=12)
        for z in (.20, .26):
            ring(b, b.j["ankle" + s] + (kn - b.j["ankle" + s]) * ((z - .07) / .255) + V([0, .006, 0]), .049, .051, .014, .005, "leather", ["shin" + s])
        b.slot = "chest"
        th = b.j["hip" + s] + (kn - b.j["hip" + s]) * .55
        ring(b, th, .060, .062, .018, .006, "leather", ["thigh" + s])
    b.slot = "chest"
    # A torn coat, open in front, with wine red cloth under it.
    skirt(b, .655, .345, .060, "cloth", plain(wine, dirt=.6), hem=ragged(62, .30, 18), folds=.009, waves=9, open_=60, grow=-.002)
    skirt(b, .665, .285, .080, "cloth", plain(coal, dirt=.4), open_=78, hem=ragged(63, .26, 24), folds=.009, waves=8, grow=.010, fine=(300, 120))
    b.slot = "belt"
    # Belts, buckles, pouches and knives.
    belt(b, .690, .118, .094, .034, .009, "leather", (.004, 0), "iron", .021, spokes=0)
    belt(b, .655, .128, .104, .026, .008, "darkleather", (-.024, -.004), None)
    belt(b, .640, .130, .106, .020, .008, "leather", (.022, -.004), None)
    pouch(b, 48, .625, .128, .104)
    pouch(b, 80, .632, .130, .104, (.022, .015, .028))
    pouch(b, 140, .635, .128, .104, (.030, .018, .034))
    for i in range(3):
        knife(b, -34 - 17 * i, .668 - .006 * i)
    b.slot = "chest"
    b.band([(.120, .0, .905), (.075, -.10, .86), (0, -.12, .79), (-.085, -.09, .71), (-.115, .0, .68)], .026, .008, "leather", TORSO, snap=.010, count=70)
    b.band([(.120, .0, .905), (.080, .10, .84), (0, .12, .78), (-.09, .09, .71), (-.115, .0, .68)], .026, .008, "leather", TORSO, snap=.010, count=70)
    b.band([(-.120, .0, .905), (-.075, -.10, .86), (0, -.12, .80), (.085, -.09, .72), (.115, .0, .69)], .022, .008, "leather", TORSO, snap=.012, count=70)
    b.disc((.052, -.116, .838), (.3, -1, .1), .016, .006, "iron", ["chest"])
    b.slot = "shoulders"
    # A short torn cloak, the wine red scarf and the hood.
    cape(b, .955, .36, 168, "cloth", plain(coal, dirt=.4), wide=.99, flare=.07, folds=.012, waves=6, hem=ragged(64, .34, 15), grow=.012)
    collar(b, .985, .835, "cloth", lambda u, v: plain(coal, dirt=.2)(u, v, v - 1), wide=.98, neck=(.066, .064), out=(.182, .118), folds=.006, waves=8, hem=lambda u: ragged(65, .30, 20)(u) * (1 - .6 * ramp(FRONT(u), .62, .78)), fine=(280, 70))
    a = np.linspace(0, 2 * np.pi, 90, endpoint=False)
    for i, (r, z, t) in enumerate(((.074, .975, .019), (.090, .952, .021), (.082, .930, .018))):
        b.band_round(np.stack([np.cos(a) * r * 1.10, np.sin(a) * r - .002 - .012 * (np.sin(a) < 0) * i, z + .014 * np.sin(a) + .006 * np.sin(3 * a + 2 * i)], 1), t * (1 + .16 * np.sin(6 * a + 2 * i) + .07 * np.sin(13 * a)), "cloth", ["chest", "neck"], closed=True, sides=12, paint=wine)
    def tail(u, v):
        return .030 + (u - .5) * (.050 + .02 * v), -.118 - .022 * np.sin(v * 1.8) - .010 * np.cos(u * 9), .930 - .23 * v
    b.cloth(tail, 4, 9, (30, 80), "cloth", ["chest", "spine"], lambda v: .13 * v, trunk_in_the_way(b, .016, False) + legs_in_the_way(b, .02, False), look=plain(wine, dirt=.4), hem=ragged(66, .22, 5), folds=lambda u, v: .003 * np.sin(u * 16))
    b.slot = "helmet"
    hood(b, "cloth", lambda u, v: (np.tile(np.r_[linear("#211f22"), 1.0], (len(u), 1)), 1.15 - .3 * v - .3 * (np.abs(v - .10) < .012)), peak=.20, opening=(.37, .56), size=1.05, deep=.05)
    b.slot = None
    def shadow(p, c):
        x, y, z = p.T
        c = over(c, "#17110f", .55 * (y < -.12) * np.exp(-(((np.abs(x) - .145) / .10) ** 2 + ((z - .01) / .055) ** 2)))
        return over(c, "#4d2620", .8 * np.exp(-((x + .17 - .25 * z) / .008) ** 2) * (z < .14) * (z > -.22) * (y < -.1))
    face(b, brow=1.1, jaw=.98, iris="#6a7468", paint=shadow, stubble=.7, stubble_colour="#1f1815", gaunt=.45, age=.6)
    dark = "#1b1412"
    brows(b, paint=dark, thick=1.2)
    beard(b, 420, .010, (0, -.2, -1), wide=.26, paint=dark, radius=.0015, top=-.21)
    b.slot = "helmet"
    roots, ways = scalp(b, int(600 / coarse ** 1.6), lambda x, y, z: (z > .10 - .5 * (y + .10)) & (y > -.33) & (y < .1) & (z > -.1))
    side = np.sign(roots[:, 0])[:, None]
    b.strands(under_hood(b.grow(roots, ways * .3 + np.concatenate([side * .8, np.full((len(roots), 1), -.15), np.zeros((len(roots), 1))], 1), .075 * b.r.uniform(.6, 1.1, len(roots)), (0, -.12, -1), .32, 10, .35, SKULL + CLEAR_FACE), .37), .0026 * coarse ** .6, "hair", ["head"], paint=dark)
    return b.finish()


def plate(b, sh, el, s, i):
    k = SIDES[s]
    way = unit(el - sh)
    def fn(u, v):
        a = np.radians(-112 + 224 * u)
        r = .060 - .003 * i + .008 * v
        t = -.034 + .036 * i + .052 * v
        c = sh + way * t[..., None]
        close = np.sqrt(np.clip(1 - (np.maximum(.030 - t, 0) / .072) ** 2, 0.05, 1))
        x = c[..., 0] + k * np.cos(a) * r * close
        y = c[..., 1] + np.sin(a) * r * close
        return x, y, c[..., 2] + .010 * (1 - v) + .006 * np.cos(a)
    e = lambda u, v: np.clip(np.exp(-((v - .93) / .05) ** 2) + np.exp(-((np.minimum(u, 1 - u) - .03) / .02) ** 2), 0, 1)
    b.surface(fn, 60, 18, "darkleather", ["uarm" + s, "chest"], look=lambda u, v: (over(np.zeros((len(u), 4)), "#5a4634", e(u, v) * .8), .8 + .5 * v), soft=.010)


def knife(b, angle, z):
    a = math.radians(angle)
    p = V([math.sin(a) * .140, -math.cos(a) * .116, z])
    out = V([math.sin(a), -math.cos(a), 0])
    down = unit(V([.12, 0, -1.0]) + out * .10)
    b.limbs([(p, p + down * .060, .0095, .006)], "leather", ["pelvis"], .003, .003)
    b.limbs([(p - down * .034, p - down * .004, .0050, .0058)], "wood", ["pelvis"], .003, .003)
    b.ball(p - down * .038, .0078, "iron", ["pelvis"], n=8)
    side = unit(np.cross(down, out))
    b.limbs([(p - side * .014 - down * .002, p + side * .014 - down * .002, .0042, .0042)], "iron", ["pelvis"], .003, .003)


CLASSES = {"northborn": northborn, "nobleman": nobleman, "acolyte": acolyte, "mystic": mystic, "outcast": outcast}
