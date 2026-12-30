"""What armour is built from: plates, helmets, scales, spikes, bones and skulls, all laid around the joints of a
Builder, so that a piece fits every class. See character_parts.py for the units and materials.

Angles around the body are degrees: 0 is in front, 90 at the character's left, 180 behind.
"""
import functools, math
import numpy as np
from scipy.interpolate import PchipInterpolator
from clay import Clay, rotation
from character_parts import grid_faces, linear, ramp, ripple
from character_rig import SIDES, unit
from class_models import FACE, HEAD, over

V = np.array
BODY = ["pelvis", "spine", "chest"]


def cover(n, colour, strength=1.0):
    """Paint of one colour for n points."""
    return np.tile(np.r_[linear(colour), strength], (n, 1))


def near(x, at, width):
    """1 at a place, falling to 0 around it."""
    return np.exp(-((np.asarray(x, float) - at) / width) ** 2)


# ---------------------------------------------------------------- plates

def shell(b, fn, nu, nv, mat, bones, out, thick=.006, wrap=False, relief=None, look=None, rim=0.0, edge=None, paint=None, tone=1.0, soft=.02, **more):
    """A plate with a thickness, a worn edge and an inside. fn(u, v) is its inner surface, u goes across and v down.
    out is a point, or fn(points), it curves away from. relief(u, v) raises it, in tiles. rim makes the edges thicker.
    look(u, v) returns paint and tone. edge is a colour for the rim."""
    nu, nv = max(8, int(nu / b.coarse)), max(5, int(nv / b.coarse))
    us = np.arange(nu) / nu if wrap else np.linspace(0, 1, nu)
    u, v = np.meshgrid(us, np.linspace(0, 1, nv))
    p = np.stack(np.broadcast_arrays(*fn(u, v)), -1).astype(float)
    du = np.roll(p, -1, 1) - np.roll(p, 1, 1) if wrap else np.gradient(p, axis=1)
    n = np.cross(np.gradient(p, axis=0), du)
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
    away = p - (out(p) if callable(out) else V(out, float))
    if np.sum(n * away) < 0:
        n = -n
    side = v * 0 + 9 if wrap else np.minimum(u, 1 - u) * nu
    border = np.minimum(np.minimum(v, 1 - v) * nv, side)          # in steps of the grid
    height = thick * (.25 + .75 * ramp(border, 0, 1.5))
    lift = relief(u, v) if relief else np.zeros(u.shape)
    size = max(nu, nv) / 14
    lip = ramp(border, 0, 1) * (1 - ramp(border, size * .7, size)) if rim else 0 * u
    outer = p + n * (height + lift * ramp(border, 0, 2) + rim * lip)[..., None]
    shade = np.broadcast_to(tone, u.shape) * (.86 + .5 * (1 - ramp(border, .5, 3)))
    if relief is not None and np.ptp(lift) > 0:
        soft_lift = (lift - lift.min()) / np.ptp(lift)
        shade = shade * (.62 + .55 * soft_lift)
    colour = np.zeros((u.size, 4)) if paint is None else cover(u.size, paint)
    if look:
        extra, more_tone = look(u.ravel(), v.ravel())
        if extra is not None:
            colour = extra
        if more_tone is not None:
            shade = shade * (np.reshape(more_tone, u.shape) if np.size(more_tone) > 1 else more_tone)
    if edge:
        colour = over(colour, edge, np.ravel(np.maximum(lip, 1 - ramp(border, .5, 2)) if rim else 1 - ramp(border, 1, 3)))
    b.add(np.concatenate([outer.reshape(-1, 3), p[::-1].reshape(-1, 3)]), grid_faces(2 * nv, nu, wrap, True), mat, bones,
          paint=np.concatenate([colour, colour.reshape(nv, nu, 4)[::-1].reshape(-1, 4) * [.4, .4, .4, 1]]),
          tone=np.concatenate([shade.ravel(), np.full(u.size, .22)]), soft=soft, **more)


def width(b):
    """How broad the class is compared to the usual body."""
    return abs(b.j["shoulderL"][0]) / .132


TRUNK_Z = [.42, .50, .56, .60, .65, .70, .76, .815, .86, .90, .925, .945, .965]
TRUNK_X = [.140, .126, .114, .110, .104, .101, .111, .125, .129, .122, .112, .098, .080]
TRUNK_Y = [.120, .108, .094, .088, .082, .080, .087, .095, .092, .078, .060, .040, .018]

WIDE, DEEP = PchipInterpolator(TRUNK_Z, TRUNK_X), PchipInterpolator(TRUNK_Z, TRUNK_Y)


def trunk(b, a, z, grow=0.0, waist=0.0):
    """A place on the body, from the angle and the height. waist narrows it there."""
    a = np.radians(a)
    slim = waist * near(z, .70, .06)
    level = np.clip(z, TRUNK_Z[0], TRUNK_Z[-1])
    x = (WIDE(level) + grow - slim) * width(b)
    y = DEEP(level) + grow - slim * .7
    return np.sin(a) * x, -np.cos(a) * y + .006, z


def axis(p):
    """What the trunk curves away from: its middle at the same height."""
    return p * [0, 0, 1]


def neckline(a, front=.900, strap=.952, arm=.800, back=.925):
    """How high armour for the chest reaches at an angle: straps over the shoulders and holes for the arms."""
    a = np.abs((np.asarray(a, float) + 180) % 360 - 180)
    return np.interp(a, [0, 14, 30, 52, 64, 76, 104, 116, 128, 150, 166, 180], [front, front + .004, strap, strap, .905, arm, arm, .905, strap, strap, back, back])


def cuirass(b, mat, low=.655, grow=.012, waist=0.0, relief=None, look=None, paint=None, nu=180, nv=90, top=None, thick=.007, rim=.003, **more):
    """A breastplate and a back in one. low is where it ends, a number or f(angle). relief and look get (angle, z)."""
    def place(u, v):
        a = u * 360 - 180
        hi = neckline(a, **(top or {}))
        lo = low(a) if callable(low) else low
        return a, hi + (lo - hi) * v
    shell(b, lambda u, v: trunk(b, *place(u, v), grow, waist), nu, nv, mat, BODY + ["neck"], axis, thick, True,
          (lambda u, v: relief(*place(u, v))) if relief else None, (lambda u, v: look(*place(u, v))) if look else None, rim, paint=paint, **more)


def arc(b, mat, z0, z1, a0, a1, grow=.02, flare=0.0, relief=None, look=None, nu=70, nv=22, bones=("pelvis", "spine"), low=None, **more):
    """A plate that lies around part of the body between two heights. flare lets it stand off at the bottom, low(u) changes its lower edge."""
    def fn(u, v):
        end = z1 if low is None else z1 + low(u)
        z = z0 + (end - z0) * v
        return trunk(b, a0 + (a1 - a0) * u, z, grow + flare * v)
    shell(b, fn, nu, nv, mat, list(bones), axis, relief=relief, look=look, wrap=abs(a1 - a0) >= 360, **more)


# ---------------------------------------------------------------- arms and legs

def along(b, s, limb, t):
    """The middle of a limb. Arm: 0 shoulder, 1 elbow, 2 wrist, 3 palm. Leg: 0 hip, 1 knee, 2 ankle."""
    names = ("shoulder", "elbow", "wrist", "palm") if limb == "arm" else ("hip", "knee", "ankle")
    line = V([b.j[n + s] for n in names])
    t = np.asarray(t, float)
    return np.stack([np.interp(t, range(len(names)), line[:, i]) for i in range(3)], -1)


def limb_bones(s, limb, t0, t1):
    names = ("uarm", "farm", "hand") if limb == "arm" else ("thigh", "shin")
    return [n + s for i, n in enumerate(names) if t1 > i + .02 and t0 < i + .98]


def wrapped(b, s, limb, mat, t0, t1, radius, a0=-180, a1=180, deep=1.06, relief=None, look=None, nu=70, nv=30, low=None, high=None, bones=None, **more):
    """A plate around a limb. radius is a number, a pair or f(v). Angle 0 is outwards and 90 in front."""
    k = SIDES[s]
    r = radius if callable(radius) else (lambda v: np.interp(v, np.linspace(0, 1, np.size(radius)), np.ravel(radius)))
    def fn(u, v):
        a = np.radians(a0 + (a1 - a0) * u)
        t = t0 + (high(u) if high else 0) + (t1 + (low(u) if low else 0) - t0 - (high(u) if high else 0)) * v
        c = along(b, s, limb, t)
        return c[..., 0] + k * np.cos(a) * r(v), c[..., 1] - np.sin(a) * r(v) * deep, c[..., 2]
    line = along(b, s, limb, np.linspace(0, 2, 60))
    def middle(p):
        q = p.reshape(-1, 3)
        return line[np.abs(q[:, None, 2] - line[None, :, 2]).argmin(1)].reshape(p.shape)
    shell(b, fn, nu, nv, mat, bones or limb_bones(s, limb, min(t0, t1), max(t0, t1)), middle, relief=relief, look=look, wrap=a1 - a0 >= 360, soft=.012, **more)


def pauldron(b, s, mat, plates=3, size=.062, reach=.30, spread=112, first=-.045, relief=None, look=None, point=0.0, flare=.006, grow=0.0, paint=None, nu=64, nv=24, **more):
    """Overlapping plates over a shoulder. size is how far they stand out, reach how far down the arm they go, point draws their lower edge out."""
    k = SIDES[s]
    sh, el = b.j["shoulder" + s], b.j["elbow" + s]
    way = unit(el - sh)
    length = reach * np.linalg.norm(el - sh)
    for i in reversed(range(plates)):
        t0 = first + (length - first) * i / plates * .92
        t1 = first + (length - first) * (i + 1) / plates + .010
        def fn(u, v, t0=t0, t1=t1, i=i):
            a = np.radians(-spread + 2 * spread * u)
            t = t0 + (t1 - t0 + point * near(u, .5, .16)) * v
            r = size + grow * i - .0025 * i + flare * v
            close = np.sqrt(np.clip(1 - (np.maximum(.028 - t, 0) / (.030 - first)) ** 2, .02, 1))
            c = sh + way * t[..., None] + V([k * .004, 0, 0])
            return c[..., 0] + k * np.cos(a) * r * close, c[..., 1] - np.sin(a) * r * 1.04 * close, c[..., 2] + .012 * (1 - v) + .006 * np.cos(a)
        shell(b, fn, nu, nv, mat, ["uarm" + s, "chest"], sh - V([k * .02, 0, .03]), relief=(lambda u, v, i=i: relief(u, v, i)) if relief else None,
              look=(lambda u, v, i=i: look(u, v, i)) if look else None, paint=paint, soft=.014, **more)


# ---------------------------------------------------------------- heads

def bowl(b, mat, edge, size=(.45, .54, .47), round_=1.0, tall=0.0, sharp=2.0, flare=0.0, back=0.0, relief=None, look=None, nu=220, nv=90, thick=.006, middle=(.04, .14), **more):
    """A helmet, in units of the head around the face. edge is its lower edge, a number or f(angle). round_ below 1 makes it boxy,
    tall and sharp draw out a point on top, flare widens it below and back draws the neck out."""
    rx, ry, rz = size
    cy, cz = middle
    def place(u, v):
        a = u * 360 - 180
        lo = edge(a) if callable(edge) else np.full(np.shape(a), float(edge))
        turn = np.where(lo < cz, 1.0, np.arccos(np.clip((lo - cz) / rz, 0, 1)) / (np.pi / 2))
        down = np.maximum(cz - lo, 0) / rz
        q = v * (turn + down)
        c = np.clip(q, 0, 1) * np.pi / 2
        r = np.sin(c) ** round_
        z = cz + rz * np.cos(c) ** round_ + tall * (1 - r) ** sharp
        fall = np.maximum(q - 1, 0) * rz
        return a, r * (1 + flare * fall), z - fall, fall
    def fn(u, v):
        a, r, z, fall = place(u, v)
        w = np.radians(a)
        y = -np.cos(w) * ry * r + cy + back * fall * np.maximum(-np.cos(w), 0)
        return np.sin(w) * rx * r * HEAD + FACE[0], y * HEAD + FACE[1], z * HEAD + FACE[2]
    shell(b, fn, nu, nv, mat, ["head"], lambda p: V([0, cy * HEAD + FACE[1], 0]) + p * [0, 0, 0] + [0, 0, FACE[2]], thick, True,
          (lambda u, v: relief(*place(u, v)[::2]) * HEAD) if relief else None, (lambda u, v: look(*place(u, v)[::2])) if look else None, **more)


def head_at(x, y, z):
    return FACE + np.stack(np.broadcast_arrays(x, y, z), -1).astype(float) * HEAD


def opening(wide=52, brow=.17, low=-.50, back=None):
    """The lower edge of a helmet that leaves the face free."""
    back = low if back is None else back
    def edge(a):
        a = np.abs((np.asarray(a, float) + 180) % 360 - 180)
        side = low + (back - low) * ramp(a, 90, 170)
        return brow + (side - brow) * ramp(a, wide - 7, wide + 7)
    return edge


# ---------------------------------------------------------------- many small things

def scatter(b, form, places, ways, ups, size, mat, bones, paint=None, tone=None, soft=.02, vary=.12):
    """Copies of a small form, (points, faces). Its z points along ways and its y towards ups."""
    p, f = form
    places, m = np.asarray(places, float).reshape(-1, 3), len(p)
    if not len(places):
        return
    z = np.broadcast_to(np.asarray(ways, float), places.shape)
    z = z / np.linalg.norm(z, axis=1, keepdims=True)
    y = np.broadcast_to(np.asarray(ups, float), places.shape)
    y = y - (y * z).sum(1, keepdims=True) * z
    y = y / np.maximum(np.linalg.norm(y, axis=1, keepdims=True), 1e-9)
    x = np.cross(y, z)
    size = np.broadcast_to(np.asarray(size, float).reshape(-1, 1) if np.ndim(size) == 1 and len(np.ravel(size)) == len(places) and len(places) != 3 else size, (len(places), 3))
    q = p[None] * size[:, None]
    q = places[:, None] + q[..., :1] * x[:, None] + q[..., 1:2] * y[:, None] + q[..., 2:] * z[:, None]
    faces = (f[None] + np.arange(len(places))[:, None, None] * m).reshape(-1, 4)
    shade = b.r.uniform(1 - vary, 1 + vary, len(places))[:, None] * np.broadcast_to(1.0 if tone is None else tone, (m,))
    b.add(q.reshape(-1, 3), faces, mat, bones, paint=paint, tone=shade.ravel(), soft=soft)


def lathe(points, sides=10):
    """A round form along z from (z, radius)."""
    a = np.arange(sides) / sides * 2 * np.pi
    p = np.stack([V([np.cos(a) * r, np.sin(a) * r, 0 * a + z]).T for z, r in points]).reshape(-1, 3)
    f = grid_faces(len(points), sides, True)
    return p, f[:, ::-1]


STUD = lathe([(-.3, 1), (.0, 1), (.45, .85), (.8, .5), (1, .02)])
SPIKE = lathe([(-.05, 1.25), (.06, 1.25), (.10, .9), (.5, .55), (1, .02)])
BONE = lathe([(-.03, .02), (0, .8), (.05, 1.25), (.11, 1.1), (.18, .7), (.5, .55), (.82, .7), (.89, 1.1), (.95, 1.25), (1, .8), (1.03, .02)])
GEM = lathe([(-.4, .9), (0, 1), (.35, .8), (.55, .45), (.6, .02)], 8)
TOGGLE = lathe([(-1, .02), (-.95, .7), (-.3, 1), (.3, 1), (.95, .7), (1, .02)])


def hooked(bend=.45, sides=8, rows=9):
    """A claw or tusk along z that curves towards y."""
    t = np.linspace(0, 1, rows)
    a = np.arange(sides) / sides * 2 * np.pi
    r = (1 - t ** 1.6) * .97 + .03
    p = np.stack([np.stack([np.cos(a) * q, np.sin(a) * q + bend * 4 * h * h, 0 * a + h], 1) for q, h in zip(r, t)]).reshape(-1, 3)
    return p, grid_faces(rows, sides, True)[:, ::-1]


CLAW = hooked()


def leaf(point=1.0, curl=.25, rows=9, columns=5, ridge=.18):
    """A leaf, feather or scale along z, one long and one wide, that faces y. point 0 is round and 1 sharp."""
    t, x = np.meshgrid(np.linspace(0, 1, rows), np.linspace(-1, 1, columns), indexing="ij")
    w = np.minimum(1, .55 + 1.6 * t) * np.sqrt(1 - np.clip((t - .55) / .45, 0, 1) ** (2 - .9 * point)) + .015
    p = np.stack([x * w * .5, ridge * (1 - np.abs(x)) + curl * t * t - .05 * np.abs(x), t], -1).reshape(-1, 3)
    return p, grid_faces(rows, columns)


FEATHER, SCALE, PLATE = leaf(.75, .10, 10), leaf(.1, .22, 7), leaf(1.0, .30, 9, 7, .30)
LEAF_TONE = lambda form: .55 + .75 * form[0][:, 2] * (1 - .35 * np.abs(form[0][:, 0]) * 2)


def over_shoulders(a, r, lift=0.0):
    """A place on the slope from the neck (r = 0) over the shoulders (r = 1), and the ways out and down."""
    a = np.radians(np.asarray(a, float))
    def at(r):
        e = np.sin(np.minimum(r * 1.15, 1.15) * np.pi / 2 / 1.15)
        return np.stack([np.sin(a) * (.066 + .126 * e), -np.cos(a) * (.062 + .056 * e) + .010, .962 - .125 * r ** 1.7 - .012 * np.cos(a) ** 2 * (1 - r)], -1)
    p = at(np.asarray(r, float))
    down = at(np.asarray(r, float) + .05) - p
    side = np.stack([np.cos(a), np.sin(a), 0 * a], -1)
    n = np.cross(side, down)
    n *= np.sign(n[..., 2:] + 1e-9)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return p + n * lift, n, down


def mantle_rows(b, form, rows, count, size, mat, paint=None, start=.25, end=.95, lift=.006, stand=.25, gap=0, tone=None, bones=("chest", "uarmL", "uarmR")):
    """Rows of leaves, feathers or scales over the shoulders, the lowest first. gap leaves the front free, in degrees."""
    for i in reversed(range(rows)):
        r = start + (end - start) * i / max(rows - 1, 1)
        n = max(6, int(count * (.55 + .45 * r) / b.coarse ** .5))
        a = gap / 2 + (np.arange(n) + .5 * (i % 2) + .25) / n * (360 - gap) + b.r.uniform(-1.5, 1.5, n)
        p, out, down = over_shoulders(a, np.full(n, r), lift + .002 * (rows - i))
        way = down / np.linalg.norm(down, axis=1, keepdims=True) + out * stand
        scatter(b, form, p, way, out, V(size) * [1, 1, 1], mat, list(bones), paint=paint, tone=LEAF_TONE(form) if tone is None else tone, soft=.03)


def ring_form(wire=.23, around=10, sides=5):
    a, c = np.meshgrid(np.arange(around) / around * 2 * np.pi, np.arange(sides) / sides * 2 * np.pi, indexing="ij")
    p = np.stack([np.cos(a) * (1 + wire * np.cos(c)), np.sin(a) * (1 + wire * np.cos(c)), wire * np.sin(c)], -1).reshape(-1, 3)
    return p, grid_faces(around, sides, True, True)


def mail(b, fn, out, size, bones, mat="iron", wrap=True, hem=None, paint=None, grow=.004, tone=1.0):
    """Chain mail over a surface fn(u, v): a dark coat under it, and rows of real rings, one row leaning left and the next right.
    size is the radius of a ring. hem(u) is how much of the length is left."""
    size = size * b.coarse ** .8
    keep = hem or (lambda u: np.ones(np.shape(u)))
    shell(b, lambda u, v: fn(u, v * keep(u)), 120, 50, "darkleather", bones, out, .002, wrap, tone=.35)
    probe = np.stack(np.broadcast_arrays(*fn(np.linspace(0, 1, 200), np.full(200, .5))), -1)
    round_ = np.linalg.norm(np.diff(probe, axis=0), axis=1).sum()
    drop = np.stack(np.broadcast_arrays(*fn(np.full(50, .1), np.linspace(0, 1, 50))), -1)
    down = np.linalg.norm(np.diff(drop, axis=0), axis=1).sum()
    n, rows = int(round_ / size / 1.62), int(down / size / 1.12)
    i, j = np.meshgrid(np.arange(n), np.arange(rows))
    u, v = ((i + .5 * (j % 2) + .25) / n).ravel(), ((j + .5) / rows).ravel()
    row = j.ravel()
    on = v <= keep(u)
    u, v, row = u[on], v[on], row[on]
    at = lambda u, v: np.stack(np.broadcast_arrays(*fn(u, v)), -1)
    p, e = at(u, v), .004
    du, dv = at(u + e, v) - at(u - e, v), at(u, np.minimum(v + e, 1)) - at(u, np.maximum(v - e, 0))
    normal = np.cross(dv, du)
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-9)
    away = p - (out(p) if callable(out) else V(out, float))
    normal = normal * np.sign(np.sum(normal * away))
    du /= np.maximum(np.linalg.norm(du, axis=1, keepdims=True), 1e-9)
    way = normal + du * np.where(row % 2, .55, -.55)[:, None]
    form = ring_form(around=10 if b.coarse == 1 else 6, sides=5 if b.coarse == 1 else 3)
    scatter(b, form, p + normal * (grow + size * .25), way, dv, size, mat, bones, paint=paint, tone=tone, vary=.22)


def stitches(b, line, normals, size=.0045, mat="cloth", bones=BODY, paint="#8a7752", every=2.4):
    """A row of thread along points."""
    line, normals = V(line, float), V(normals, float)
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    t = np.arange(size, far[-1], size * every)
    p = np.stack([np.interp(t, far, line[:, i]) for i in range(3)], 1)
    n = np.stack([np.interp(t, far, normals[:, i]) for i in range(3)], 1)
    way = np.stack([np.interp(t + size, far, line[:, i]) - np.interp(t - size, far, line[:, i]) for i in range(3)], 1)
    scatter(b, TOGGLE, p, way, n, (size * .30, size * .30, size), mat, bones, paint=paint)


def scroll(s, c):
    """An engraved vine: s runs along it, one curl per unit, and c goes from -1 to 1 across it. 1 is raised, 0 is cut away."""
    s, c = np.asarray(s, float), np.asarray(c, float)
    i = np.floor(s)
    side = np.where(i % 2 == 0, 1.0, -1.0)
    x, y = (s - i - .5) * 2, c - side * .12
    r, a = np.hypot(x, y), np.arctan2(y * side, x)
    curl = np.abs((r * 2.6 - a / (2 * np.pi)) % 1 - .5) < .23
    stem = np.abs(c + side * .62 * np.cos(x * np.pi / 2)) < .15
    leaf_ = (np.abs(x) > .72) & (np.abs(c - .62 * np.sin((s + .25) * 2 * np.pi)) < .16)
    return np.where(np.abs(c) > .86, 1.0, np.clip((curl & (r < .80)) | stem | leaf_, 0, 1).astype(float))


# ---------------------------------------------------------------- skulls

@functools.lru_cache(None)
def _skull(kind, step):
    """A skull, about 1 tall, looking along -y."""
    c = Clay(step, (-.7, -1.4, -.8), (.7, .8, .9))
    if kind == "man":
        c.blob((0, .08, .20), (.40, .48, .40), k=.05)
        c.blob((0, -.20, -.12), (.29, .26, .26), k=.12)
        for k in (1, -1):
            c.blob((k * .26, -.26, -.05), (.10, .13, .07), k=.06)
            c.blob((k * .165, -.42, .06), (.115, .16, .105), (0, k * 14, 0), k=.03, cut=True)
        c.blob((0, -.46, -.12), (.055, .12, .085), k=.02, cut=True)
        c.blob((0, -.24, -.40), (.20, .20, .13), k=.06)
        for x in np.linspace(-.15, .15, 6):
            c.limb((x, -.50, -.27), (x, -.44, -.44), .016, .016, .01, cut=True)
        c.limb((-.2, -.47, -.345), (.2, -.47, -.345), .014, .014, .01, cut=True)
    elif kind == "beast":
        c.blob((0, .10, .14), (.36, .46, .30), k=.05)
        c.limb((0, -.15, .05), (0, -.95, -.14), .25, .13, .10)
        for k in (1, -1):
            c.blob((k * .30, -.12, .03), (.10, .24, .07), k=.06)
            c.blob((k * .22, -.34, .14), (.10, .15, .10), k=.03, cut=True)
            c.limb((k * .10, -.92, -.18), (k * .10, -.96, -.42), .045, .012, .02)
            c.blob((k * .05, -1.04, -.08), (.035, .08, .05), k=.02, cut=True)
        for y in np.linspace(-.35, -.8, 5):
            for k in (1, -1):
                c.limb((k * .13, y, -.14), (k * .13, y, -.27), .035, .012, .01)
    else:                                                # a bird
        c.blob((0, .10, .08), (.30, .38, .28), k=.05)
        c.limb((0, -.15, .06), (0, -.70, -.02), .17, .075, .10)
        c.limb((0, -.70, -.02), (0, -1.12, -.22), .075, .012, .04)
        for k in (1, -1):
            c.blob((k * .22, -.10, .10), (.10, .13, .12), k=.03, cut=True)
    return c.mesh(wear=0)


def skull(b, at, size, bones, kind="man", turn=(0, 0, 0), mat="bone", paint=None, tone=1.0):
    p, f = _skull(kind, .028 if b.coarse == 1 else .055)
    deep = np.linalg.norm(p * [1, 1, 1] - [0, .05, .05], axis=1)
    dark = .35 + .75 * ramp(deep, .30, .50) if kind == "man" else .45 + .6 * ramp(p[:, 2], -.2, .25)
    if kind == "man":
        eyes = np.maximum(near(np.abs(p[:, 0]), .165, .085) * near(p[:, 2], .06, .085), near(p[:, 0], 0, .05) * near(p[:, 2], -.12, .08)) * (p[:, 1] < -.05) * (p[:, 1] > -.44)
        dark = dark * (1 - .85 * np.clip(eyes * 1.3, 0, 1))
    b.add(p * size @ rotation(turn).T + V(at, float), f, mat, bones, tone=dark * tone, paint=paint, soft=.03)
