"""What several pieces of armour share: linings, mail, straps, stitches and cloth with a trim. See ../armour_parts.py for the plates."""
import math
import numpy as np
from armour_parts import *
from character_parts import ragged, ramp, ripple
from character_rig import SIDES, unit
from class_models import FACE, HEAD, belt, cape, chain, collar, hood, one_hand, plain, pouch, ring, skirt, sleeve, strip, tube_at

V = np.array
PIECES = {}


def piece(f):
    PIECES[f.__name__] = f
    return f


def both(f):
    """For pieces that come in pairs: f(b, side, 1 or -1)."""
    def pair(b):
        for s, k in SIDES.items():
            f(b, s, k)
    pair.__name__ = f.__name__
    PIECES[f.__name__] = pair
    return pair


# ================================================================ heavy: iron

RUST, IRON, STEEL = "#4a3d33", "#55524e", "#7b8084"


def padding(b, colour="#3d3226", low=.56, sleeves=True, grow=.004, quilt=26):
    """A quilted coat under armour."""
    lines = lambda a, z: .004 * np.abs(np.sin(np.radians(a) * quilt / 2)) ** .6
    cuirass(b, "cloth", low, grow, relief=lines, paint=colour, rim=0, thick=.004)
    if sleeves:
        for s in "LR":
            wrapped(b, s, "arm", "cloth", -.05, .80, (.050, .045, .042), relief=lambda u, v: .004 * np.abs(np.sin(v * 16)) ** .6, paint=colour)


def rivets(b, places, ways, size=.0038, mat="iron", bones=BODY, **more):
    places = np.asarray(places, float).reshape(-1, 3)
    scatter(b, STUD, places, ways, [0, 0, 1.0], size, mat, bones, **more)


def on_trunk(b, a, z, grow):
    a, z = np.broadcast_arrays(np.asarray(a, float), np.asarray(z, float))
    p = np.stack(np.broadcast_arrays(*trunk(b, a, z, grow)), -1)
    r = np.radians(a)
    return p, np.stack([np.sin(r), -np.cos(r), 0 * r], -1)


def tabard(b, colour, sign=None, top=.70, bottom=.33, width_=.150, seed=3, back=True):
    def look(u, v, left):
        paint, tone = plain(colour, seed, .75)(u, v, left)
        if sign:
            paint = sign(paint, u, v)
        seam = near(np.minimum(u, 1 - u), .035, .008)
        return over(paint, "#0c0908", .5 * ramp(ripple(u * .5 + v, seed, 6, 2, 11), .5, 1)), tone * (1 - .4 * seam)
    for a in ((0, 180) if back else (0,)):
        rx, ry = .130, .110
        def fn(u, v, a=a):
            w = np.radians(a + (u - .5) * width_ / .125 * 57)
            return np.sin(w) * (rx + .02 * v), -np.cos(w) * (ry + .02 * v), top + (bottom - top) * v
        b.cloth(fn, 7, 12, (90, 150), "cloth", ["pelvis"], lambda v: .10 * v, [("pelvis", V([-.05, 0, .60]), V([.05, 0, .60]), .10)], look=look, hem=ragged(seed + 9, .20, 9),
                folds=lambda u, v: .007 * ramp(v, 0, .4) * np.sin(u * 17 + 2.2 * np.sin(v * 3)) + .003 * ripple(u, seed, 4, 3, 9))


def border(a, z, line, wide=.017, turns=.30):
    """Engraving in a band under a line: returns how far to raise it."""
    c = (line - z) / wide * 2 - 1
    on = np.abs(c) < 1.12
    return np.where(on, np.where(np.abs(c) > 1, 1.0, scroll(a * turns, np.clip(c, -1, 1))), 0), on


def strap(b, points, wide=.016, buckle=.5, mat="leather", bones=BODY, size=.011):
    """A leather strap with stitched edges and an iron buckle."""
    from clay import resample
    p = resample(points, 40)
    b.band(p, wide, .0045, mat, bones, count=60)
    i = int(39 * buckle)
    at, way = p[i], unit(p[min(i + 1, 39)] - p[max(i - 1, 0)])
    n = unit(at * [1, 1, 0])
    side = unit(np.cross(way, n))
    t = np.arange(28) / 28 * 2 * np.pi
    square = lambda x: np.sign(np.cos(x)) * np.abs(np.cos(x)) ** .45
    b.band_round(at + n * .0065 + square(t)[:, None] * way * size + square(t - np.pi / 2)[:, None] * side * wide * .72, .0019, "steel", bones, closed=True)
    b.band_round(V([at + n * .008 - way * size, at + n * .0095, at + n * .007 + way * size * 1.15]), .0014, "steel", bones)


def spread_mail(b, low=.52, sleeves=.8, size=.0062, hem=None, grow=.006, paint=None):
    """A mail shirt with short sleeves."""
    def body(u, v):
        a = u * 360 - 180
        hi = neckline(a, .885, .950)
        return trunk(b, a, hi + (low - hi) * v, grow)
    mail(b, body, axis, size, BODY + ["neck"], hem=hem, paint=paint)
    for s in "LR":
        if sleeves:
            k = SIDES[s]
            def arm(u, v, s=s, k=k):
                w = np.radians(u * 360)
                c = along(b, s, "arm", -.10 + (sleeves + .10) * v)
                r = .047 - .003 * v + .004 * np.sin(np.pi * v)
                return c[..., 0] + k * np.cos(w) * r, c[..., 1] - np.sin(w) * r * 1.05, c[..., 2]
            c0 = along(b, s, "arm", .4)
            mail(b, arm, lambda p, c0=c0: c0 * [1, 1, 0] + p * [0, 0, 1], size, ["uarm" + s, "farm" + s], paint=paint)


def flutes(a, z, count=11, low=.68, fan=.8):
    """Fine ridges that fan out from the waist."""
    return .0045 * np.abs(np.cos(np.radians(a) * count / (1 + fan * ramp(z, low, .9)))) ** 3


BLACK = "#1d1b1d"


# ================================================================ samples of the other kinds

def lacing(b, z0, z1, grow, wide=7, steps=7, paint="#8a7449"):
    """A cord laced across the front, through iron eyes."""
    z = np.linspace(z0, z1, steps)
    eyes = []
    for k in (1, -1):
        p, n = on_trunk(b, np.full(steps, k * wide), z, grow)
        scatter(b, ring_form(.35, 12, 6), p + n * .001, n, [0, 0, 1], .0042, "iron", BODY)
        eyes.append(p)
    for i in range(steps - 1):
        for k in (0, 1):
            a, c = eyes[k][i], eyes[1 - k][i + 1]
            mid = (a + c) / 2 + V([0, -.004 - .002 * k, 0])
            b.band_round(V([a, mid, c]), .0021, "cloth", BODY, paint=paint)
    for k in (0, 1):
        a = eyes[k][-1]
        t = np.linspace(0, 1, 10)[:, None]
        b.band_round(a + t * [(-.012, .012)[1 - k], -.014, -.075] + np.sin(t * 5) * [.004, 0, 0], .0021, "cloth", BODY, paint=paint)


RED, GOLD = "#451016", "#83642f"


def gold_trim(colour, wide=.05, length=.5, seed=2, edges=True, dirt=.35, extra=None, colour_=None, repeat=None):
    """Cloth with an embroidered golden border along the hem and the open sides."""
    def look(u, v, left=None):
        left = v - 1 if left is None else left
        paint = cover(len(u), colour)
        if extra is not None:
            paint = extra(paint, u, v)
        d = -left * length
        c = (d / wide) * 2 - 1
        k = np.where(np.abs(c) < 1.1, np.where(np.abs(c) > .84, 1, scroll(u * (repeat or length / wide * 5), np.clip(c, -.85, .85)) * .85), 0)
        if edges:
            e = np.minimum(u, 1 - u)
            c = e / .036 * 2 - 1
            k = np.maximum(k, np.where(np.abs(c) < 1.05, np.where(np.abs(c) > .80, 1, scroll(v * length / .036 * .55, np.clip(c, -.85, .85)) * .85), 0))
        tone = (1 - dirt * ramp(v, .55, 1.05)) * (1 + .12 * ripple(u, seed, 6, 4, 25))
        return over(paint, colour_ or GOLD, np.clip(k, 0, 1)), tone * (1 + .25 * k)
    return look


def fan(b, angles, z0, z1, mat, paint, wide=46, grow=.018, flare=.040, relief=None, low=None, stitched="#8a7752", **more):
    """The skirts of a coat: overlapping panels, stitched along their sides. The last one lies on top."""
    legs = ["pelvis", "thighL", "thighR"]
    for i, a in enumerate(angles):
        out = grow + .0025 * (i % 3)
        fold = relief or (lambda u, v: .0022 * (near(u, .07, .02) + near(u, .93, .02) + near(v, .94, .015)) + .003 * ripple(u * .5 + v * .2, 6, 4))
        arc(b, mat, z0, z1, a - wide / 2 - 4, a + wide / 2 + 4, out, flare, nu=70, nv=70, bones=legs, paint=paint, thick=.005, relief=fold,
            low=low or (lambda u: -.010 * near(u, .5, .3)), **more)
        for e in (-1, 1) if stitched else ():
            v = np.linspace(.08, .92, 24)
            p = np.stack(trunk(b, a + e * (wide / 2 - 1), z0 + (z1 - z0) * v, out + .009 + flare * v), 1)
            stitches(b, p, p * [1, 1, 0], .0042, bones=legs, paint=stitched)


def shirt_sleeves(b, colour, end=.92, r=(.050, .043, .040), quilted=False, mat="cloth"):
    fold = (lambda u, v: .005 * np.abs(np.sin(v * 13) * np.sin(u * 22)) ** .5) if quilted else (lambda u, v: .004 * np.sin(v * 21 + 3 * np.sin(u * 9)) + .002 * ripple(u, 4))
    for s in "LR":
        wrapped(b, s, "arm", mat, -.08, end, r, relief=fold, paint=colour, nu=110, nv=80)


def fur_collar(b, colours=("#4d4238", "#857663"), top=.970, bottom=.855, out=(.196, .128), count=5200, long=.034, wide=1.0):
    """Fur over the shoulders, with leather under it."""
    p, f = collar(b, top, bottom, "leather", None, wide=wide, neck=(.068, .066), out=out, folds=.003)
    normal = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    f = f if normal[:, 2].sum() > 0 else f[:, ::-1]
    b.fur((p, f), count, long, ["chest", "uarmL", "uarmR"], (0, 0, -1), .62, .0021, paint=colours[0])
    b.fur((p, f), int(count * .42), long * .77, ["chest", "uarmL", "uarmR"], (0, 0, -1), .75, .0017, paint=colours[1])


def fur_ring(b, at, axis_, rx, ry, thick, count, long, bones, colours=("#4d4238", "#857663"), comb=(0, 0, -1)):
    """A thick band of fur around the body or a limb."""
    z = unit(axis_)
    x = unit(np.cross([0, 1.0, 0], z)) if abs(z[1]) < .9 else V([1.0, 0, 0])
    y = np.cross(z, x)
    a, c = np.meshgrid(np.arange(48) / 48 * 2 * np.pi, np.arange(8) / 8 * 2 * np.pi, indexing="ij")
    p = V(at, float) + (np.cos(a) * (rx + thick * .6 * np.cos(c)))[..., None] * x + (np.sin(a) * (ry + thick * .6 * np.cos(c)))[..., None] * y + (thick * np.sin(c))[..., None] * z
    p, f = p.reshape(-1, 3), grid_faces(48, 8, True, True)
    n = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    middle = p[f].mean(1) - V(at, float)
    f = f if (n * (middle - (middle @ z)[:, None] * z)).sum() > 0 else f[:, ::-1]
    b.add(p, f, "leather", bones, paint=colours[0], tone=.5)
    b.fur((p, f), count, long, bones, comb, .55, .0020, paint=colours[0])
    b.fur((p, f), int(count * .4), long * .75, bones, comb, .7, .0016, paint=colours[1])


def rope(b, points, radius, bones, paint="#9a8a68", strands_=3, closed=False, mat="cloth", tight=6.5):
    """A twisted rope along points."""
    from clay import curve
    line = V(points, float) if closed else curve(points, 16)
    along = np.roll(line, -1, 0) - np.roll(line, 1, 0) if closed else np.gradient(line, axis=0)
    along /= np.maximum(np.linalg.norm(along, axis=1, keepdims=True), 1e-9)
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    n = max(30, int(far[-1] / radius * 2.2))
    t = np.linspace(0, far[-1], n)
    line, along = (np.stack([np.interp(t, far, q[:, i]) for i in range(3)], 1) for q in (line, along))
    x = np.cross(along, [.1, .95, .3])
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    y = np.cross(along, x)
    for i in range(strands_):
        a = t / radius / tight * 2 * np.pi + i * 2 * np.pi / strands_
        b.band_round(line + (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y) * radius * .52, radius * .60, mat, bones, paint=paint, tone=b.r.uniform(.85, 1.15))


def tassel(b, at, long, radius, bones, paint="#9a8a68", count=70):
    """Threads that hang from a knot."""
    at = V(at, float)
    b.ball(at, radius * 1.25, "cloth", bones, paint=paint, tone=.8)
    a, r = b.r.uniform(0, 2 * np.pi, count), np.sqrt(b.r.uniform(0, 1, count)) * radius
    roots = at + np.stack([np.cos(a) * r, np.sin(a) * r, 0 * a - radius * .5], 1)
    ways = np.stack([np.cos(a) * .25, np.sin(a) * .25, 0 * a - 1], 1)
    b.strands(b.grow(roots, ways, long * b.r.uniform(.8, 1.1, count), (0, 0, -1), .3, 5), .0016, "cloth", bones, paint=paint)


def bone_between(b, a, c, radius, bones, tone=1.0, paint=None):
    """A long bone with knuckles, from a to c."""
    a, c = V(a, float), V(c, float)
    scatter(b, BONE_FINE, [a], [c - a], [.1, -1, .2], (radius, radius, np.linalg.norm(c - a)), "bone", bones, tone=np.tile(tone * (.75 + .3 * np.abs(BONE_FINE[0][:, 2] - .5)), 1), paint=paint)


BONE_FINE = lathe([(-.03, .02), (-.01, .6), (.02, 1.15), (.06, 1.35), (.10, 1.2), (.16, .85), (.28, .62), (.5, .55), (.72, .62), (.84, .85), (.90, 1.2), (.94, 1.35), (.98, 1.15), (1.01, .6), (1.03, .02)], 14)


def signs(kinds, count, ground, colour, wide=1.0, frame_=True, end=.985):
    """Embroidered signs under each other on a stole. kinds are "sun", "cross", "eye", "moon", "star"."""
    def look(u, v, left=None):
        x, y = (u - .5) * 2 * wide, (v * count) % 1 * 2 - 1
        r, a = np.hypot(x * 1.25, y * .95), np.arctan2(y, x)
        shapes = {
            "sun": (np.abs(r - .45) < .09) | (r < .16) | ((r > .55) & (r < .85) & (np.cos(a * 8) > .45)),
            "cross": ((np.abs(x) < .11) & (np.abs(y) < .78)) | ((np.abs(y + .18) < .10) & (np.abs(x) < .46)) | (np.abs(np.hypot(x * 1.2, y + .18) - .33) < .07),
            "eye": (np.abs(np.abs(y) - .42 * (1 - (x / .72) ** 2)) < .075) & (np.abs(x) < .74) | (np.hypot(x, y) < .17) | ((np.abs(y + .72) < .14) & (np.abs(np.abs(x) - .22) < .045)) | ((np.abs(y + .74) < .20) & (np.abs(x) < .045)),
            "moon": (r < .62) & (np.hypot(x * 1.25 - .24, y * .95) > .50) | (np.hypot(x - .30, y) < .10),
            "": r > 9,
            "star": r < .20 + .52 * np.maximum(np.cos(a * 4), 0) ** 3}
        k = np.select([np.floor(v * count) % len(kinds) == i for i in range(len(kinds))], [shapes[n] for n in kinds]).astype(float) * (np.abs(x) < .76 * wide)
        if frame_:
            k = np.maximum(k, np.abs(np.minimum(u, 1 - u) - .055) < .026)
        k = np.clip(k, 0, 1) * (v < end)
        return over(cover(len(u), ground), colour, k), (.95 + .35 * k) * (1 - .3 * ramp(v, .7, 1.05))
    return look


def stole(b, look, wide=.074, top=.690, long=.560, out=.128, stand=.055, fine=(130, 420)):
    """A long strip of cloth down the front."""
    def hang(u, v):
        return (u - .5) * (wide + .022 * v), -out - stand * v ** .8 + .10 * (u - .5) ** 2, top - long * v
    b.cloth(hang, 5, 13, fine, "cloth", ["pelvis"], lambda v: .05 * v, [("pelvis", V([-.04, 0, .60]), V([.04, 0, .60]), .115)], look=look, folds=lambda u, v: .003 * np.sin(u * 8 + v * 5))


def stitched_hem(colour, thread, length, wide=.022, seed=2, dirt=.5, patches=0):
    """Cloth with a turned hem, sewn with large stitches, and a few patches."""
    def look(u, v, left=None):
        d = (1 - v if left is None else -left) * length
        paint, tone = cover(len(u), colour), 1 - dirt * ramp(v, .45, 1.05) + .12 * ripple(u, seed, 6, 4, 25)
        r = np.random.default_rng(seed)
        for _ in range(patches):
            x, y, w = r.uniform(.1, .9), r.uniform(.25, .8), r.uniform(.018, .03)
            a, c = np.abs(u - x) / w, np.abs(v - y) * length / (w * .9)
            inside, edge = np.maximum(a, c) < 1, np.abs(np.maximum(a, c) - .90) < .07
            tone = np.where(inside, tone * .72, tone)
            paint = over(paint, thread, .8 * edge * (np.sin(np.where(a > c, v * length * 700, u * 500)) > 0))
        sewn = near(d, wide, .0016) * (np.sin(u * 420) > -.1)
        cross_ = (np.abs(d - wide * .5 - wide * .28 * np.sign(np.sin(u * 210)) * np.sin(u * 420)) < .0018)
        return over(paint, thread, np.clip(sewn + .9 * cross_, 0, 1)), tone * (1 - .35 * near(d, wide * 1.25, .004))
    return look
