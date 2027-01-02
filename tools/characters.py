"""The characters, posed and dressed, ready to render in any Blender scene.

figure(class_id, pose, t) adds a character to the open scene and returns its objects. The campfire menu
uses "idle" (a loop), "selected" (steps forward into a proud pose, starts where idle starts) and "hold" (a loop
that goes on where selected ends). make_characters.py uses the poses for the game.
The feet stand around the origin, z is up, one unit is one tile, and the character looks along Blender's -y.

Needs Python with bpy (Blender), numpy, scipy and scikit-image.
"""
import math
import numpy as np
from character_parts import to_blender
from character_rig import INDEX, SIDES, apply, bake, held_axis, mix, solve
import northborn
from class_models import CLASSES

CLASSES["northborn"] = northborn.northborn      # rebuilt on a real human body; the others follow

V = np.array
# How much wider and taller than the others a class stands.
STATURE = {"northborn": (1.08, 1.08)}
STEP_DISTANCE = 0.62                       # tiles that the steps of "selected" cover; the feet stay at the origin
SECONDS = {"idle": 4.0, "selected": 1.7, "hold": 4.0}
FRAMES = {"idle": 24, "selected": 34, "hold": 24}

# ---------------------------------------------------------------- standing by the fire

def side(right, left):
    return {**{k + "R": v for k, v in right.items()}, **{k + "L": v for k, v in left.items()}}


STAND = {
    "northborn": dict(hips=(.012, 0, -.012), hips_turn=(0, 2, 4), chest=(2, 0, -3), head=(3, 0, -2), handR=(-.275, -.215, .755), handL=(.285, -.030, .525),
                      gripR=(0, 0, 1), gripL=(.1, -1, -.2), footR=(-.045, .010, 0), footL=(.040, -.035, 0), yawR=-24, yawL=16),
    "nobleman": dict(hips=(-.016, 0, -.008), hips_turn=(0, -2, -4), chest=(-3, 0, 4), head=(-2, 0, 6), handR=(-.255, -.060, .525), handL=(.180, -.085, .640), poleL=(1, .5, 0),
                     gripR=(0, -1, -.3), gripL=(-.7, -.5, .15), footR=(-.010, 0, 0), footL=(.035, -.055, 0), yawR=-14, yawL=26),
    "acolyte": dict(hips=(0, 0, -.006), chest=(5, 0, 0), head=(12, 0, 0), handR=(-.028, -.175, .700), handL=(.034, -.172, .690), poleR=(-1, .5, -.6), poleL=(1, .5, -.6),
                    gripR=(.5, -.25, .8), gripL=(-.5, -.25, .8)),
    "mystic": dict(hips=(.016, 0, -.006), hips_turn=(0, 3, 5), chest=(0, -2, -4), head=(4, 2, 3), handR=(-.205, -.090, .520), handL=(.215, -.060, .520),
                   footL=(-.010, -.030, 0), footR=(-.004, .010, 0)),
    "outcast": dict(hips=(-.012, .004, -.020), hips_turn=(3, -2, -6), spine=(4, 0, 0), chest=(6, 0, 5), head=(2, 0, 2), handR=(-.250, -.080, .540), handL=(.215, -.110, .585),
                    gripR=(-.1, -1, -.25), gripL=(-.3, -1, -.1), footR=(-.030, .035, 0), footL=(.030, -.045, 0), yawR=-26, yawL=10),
}
# The proud poses they step into.
PROUD = {
    "northborn": dict(hips=(0, 0, -.030), hips_turn=(-2, 0, 10), chest=(-8, 0, -4), head=(-5, 0, -6), handR=(-.225, -.190, .800), poleR=(-1, .7, -.6), gripR=(-.42, .30, .86),
                      handL=(.330, -.085, .580), poleL=(1, .7, 0), gripL=(.25, -1, .1), footR=(-.085, .055, 0), footL=(.080, -.070, 0), yawR=-34, yawL=14),
    "nobleman": dict(hips=(-.012, 0, -.010), hips_turn=(0, -2, 14), chest=(-7, 0, 2), head=(-7, 0, -14), handL=(.158, -.030, .655), poleL=(1, .25, .1), gripL=(-.5, -.8, -.1),
                     handR=(-.105, -.170, .800), poleR=(-1, .3, -.5), gripR=(.45, -.30, .80), footR=(-.020, .050, 0), footL=(.030, -.085, 0), yawR=-30, yawL=10),
    "acolyte": dict(hips=(0, 0, -.010), chest=(-10, 0, 0), neck=(-6, 0, 0), head=(-14, 0, 0), handR=(-.330, -.200, .770), handL=(.330, -.200, .770), poleR=(-.4, .5, -1), poleL=(.4, .5, -1),
                    gripR=(-.90, -.10, .45), gripL=(.90, -.10, .45), footL=(.020, -.050, 0), footR=(-.020, .020, 0)),
    "mystic": dict(hips=(.018, 0, -.010), hips_turn=(0, 4, 12), chest=(-6, -4, -6), head=(-6, 3, -8), handL=(.300, -.235, .905), poleL=(.6, .5, -1), gripL=(.75, -.10, .65),
                   handR=(-.300, -.080, .600), poleR=(-1, .5, 0), gripR=(-.6, -.8, .2), footL=(.010, -.060, 0), footR=(-.010, .020, 0)),
    "outcast": dict(hips=(0, -.010, -.050), hips_turn=(8, 0, 16), spine=(5, 0, 0), chest=(4, 0, -4), neck=(-4, 0, 0), head=(-8, 0, -12), handR=(-.215, -.225, .735), poleR=(-1, .4, -.2), gripR=(.55, -.65, .35),
                    handL=(.270, -.050, .620), poleL=(.8, .9, .1), gripL=(.10, -.8, -.55), footR=(-.070, .100, 0), footL=(.060, -.085, 0), yawR=-42, yawL=6),
}

OPEN = {"acolyte": ("openR", "openL"), "mystic": ("closedR", "openL")}      # the hands of the proud poses
CLOSED = ("closedR", "closedL")


def breathing(pose, t, deep=1.0):
    """A pose that breathes and shifts its weight a little. The same at t = 0 and 1."""
    a = 2 * math.pi * t
    air, sway = (1 - math.cos(a)) / 2 * deep, math.sin(a) * deep
    return shifted(pose, (.004 * sway, 0, -.003 * air), chest=(-1.8 * air, 0, .7 * sway), head=(1.2 * air, 0, 1.6 * sway), hands=(.003 * sway, 0, .006 * air))


def shifted(pose, hips=(0, 0, 0), hands=(0, 0, 0), **turns):
    out = dict(pose)
    out["hips"] = V(pose.get("hips", (0, 0, 0)), float) + hips
    for k, v in turns.items():
        out[k] = V(pose.get(k, (0, 0, 0)), float) + v
    for h in ("handR", "handL"):
        if h in out:
            out[h] = V(out[h], float) + hands
    return out


def stepping(class_id, t):
    """Two steps forward, seen by someone who moves along: the feet slide back under the body."""
    a, b = STAND[class_id], PROUD[class_id]
    walk = min(t / .62, 1.0)
    ease = lambda x: x * x * (3 - 2 * x)
    body = mix(a, b, ease(min(max((t - .22) / .60, 0), 1)))
    # First the right foot swings, then the left. While one swings the other stays on the ground.
    here = STEP_DISTANCE * ease(walk)                   # how far the body has come
    for s, lift0, lift1 in (("R", .02, .50), ("L", .44, .98)):
        f = ease(min(max((walk - lift0) / (lift1 - lift0), 0), 1))
        p0, p1 = V(a.get("foot" + s, (0, 0, 0)), float), V(b.get("foot" + s, (0, 0, 0)), float)
        p = p0 + (p1 - p0) * f + V([0, -(STEP_DISTANCE * f - here), .075 * math.sin(math.pi * f)])
        body["foot" + s] = p
        body["pitch" + s] = 24 * math.sin(math.pi * min(f * 1.4, 1)) * (0 < f < 1)
        y0, y1 = (d.get("yaw" + s, 8.0 * SIDES[s]) for d in (a, b))
        body["yaw" + s] = y0 + (y1 - y0) * f
    dip = math.sin(math.pi * walk)
    body = shifted(body, (0, -.02 * dip, -.022 * abs(math.sin(2 * math.pi * walk))), chest=(3 * dip, 0, 0))
    return body


def pose_at(class_id, name, t):
    if name == "idle":
        return breathing(STAND[class_id], t)
    if name == "hold":
        return breathing(PROUD[class_id], t)
    if name == "selected":
        return stepping(class_id, t)
    import game_poses
    return game_poses.pose(class_id, name, t)


_models, _baked = {}, {}


def model(class_id, coarse=1.0):
    key = (class_id, coarse)
    if key not in _models:
        _models[key] = CLASSES[class_id](coarse)
    return _models[key]


def cloth_frames(class_id, name, coarse):
    key = (class_id, name, coarse)
    if key in _baked:
        return _baked[key]
    b = model(class_id, coarse)
    sims = [c["sim"] for c in b.cloths]
    at = lambda t: pose_at(class_id, name, t)
    if name in ("idle", "selected", "hold"):
        begin = None if name == "idle" else cloth_frames(class_id, "idle" if name == "selected" else "selected", coarse)[0 if name == "selected" else -1]
        wind = (0, 0, 0)
        if name == "selected":
            wind = (0, .55, 0)
        out = bake(sims, b.j, at, SECONDS[name], FRAMES[name], name != "selected", wind, begin)
        if name == "selected":                       # come to rest exactly where hold begins
            _baked[key] = out
            first = cloth_frames(class_id, "hold", coarse)[0]
            n = len(out)
            for i in range(n):
                f = max(0, (i / (n - 1) - .6) / .4)
                f = f * f * (3 - 2 * f)
                out[i] = [g * (1 - f) + h * f for g, h in zip(out[i], first)]
    else:
        import game_poses
        out = game_poses.bake_cloth(name, b, sims, at)
    _baked[key] = out
    return out


# Classes that move as recorded people do (mocap.py), on a body with a person's own proportions.
RECORDED = {"northborn": 1.08, "outcast": 1.0}             # and how much bigger than the others they are drawn, every way alike
_actors = {}


def _northborn(coarse):
    import mocap
    return mocap.Actor(northborn.SHAPES, 1.15, lambda c: northborn.northborn(c, arms=1.04, hands=1.10), coarse)


def _rebuilt(kind, shapes, height, build):
    """The makers of the classes rebuilt after the Northborn: their movements, shapes and clothes by name."""
    def make(coarse):
        import class_bodies, class_moves
        return getattr(class_moves, kind)(getattr(class_bodies, shapes), height, getattr(class_bodies, build), coarse)
    return make


ACTORS = {"northborn": _northborn,         # who makes the actor of each of them
          "outcast": _rebuilt("Outcast", "OUTCAST", 1.15, "outcast"),
          # Not in RECORDED yet: first versions, on hold until the owner takes them up again.
          "nobleman": _rebuilt("Nobleman", "NOBLEMAN", 1.16, "nobleman"),
          "acolyte": _rebuilt("Acolyte", "ACOLYTE", 1.14, "acolyte"),
          "mystic": _rebuilt("Mystic", "MYSTIC", 1.09, "mystic")}


def actor(class_id, coarse=1.0):
    if (class_id, coarse) not in _actors:
        _actors[class_id, coarse] = ACTORS[class_id](coarse)
    return _actors[class_id, coarse]


def meshes(class_id, name, t, coarse=1.0):
    """The posed meshes, and the bones they follow."""
    if class_id in RECORDED:
        parts, bones = actor(class_id, coarse).meshes(name, t)
        return [(p * stature(class_id), *rest) for p, *rest in parts], bones
    b = model(class_id, coarse)
    frames = cloth_frames(class_id, name, coarse)
    loops = name in ("idle", "hold", "run", "run_two_handed", "stand", "stand_two_handed")
    x = (t % 1.0 if loops else min(max(t, 0), 1)) * (len(frames) if loops else len(frames) - 1)
    i = min(int(x), len(frames) - 1)
    j = (i + 1) % len(frames) if loops else min(i + 1, len(frames) - 1)
    grids = [g + (h - g) * (x - i) for g, h in zip(frames[i], frames[j])]
    bones = solve(b.j, pose_at(class_id, name, t))
    proud = name == "hold" or name == "selected" and t > .35
    parts = b.posed(bones, grids, OPEN.get(class_id, CLOSED) if proud and coarse == 1 else CLOSED)
    return [(p * stature(class_id), *rest) for p, *rest in parts], bones


def travel(class_id):
    """How far the class comes forward on the selection screen, if its own movement says so."""
    if class_id in RECORDED:
        return actor(class_id).travel() * float(stature(class_id)[1])
    return STEP_DISTANCE


def stature(class_id):
    wide, tall = STATURE.get(class_id, (1.0, 1.0))
    return V((wide, wide, tall))


HOLDS = {"northborn": ("great_axe", None), "outcast": ("short_sword", "short_sword")}     # what they have in the right and the left hand by the fire
HELD_SIZE = {"outcast": .75}               # how large it is there, so that it is about as large beside them as in the game
FIST_ROOM = .018                           # how far a weapon sits forward in the fist, so its guard clears the fingers


def figure(class_id, pose="idle", t=0.0, coarse=1.0, weapon=True):
    """Adds the character to the open Blender scene and returns its objects. coarse is above 1 for small pictures.
    weapon=False leaves out what they hold by the fire."""
    parts, bones = meshes(class_id, pose, t, coarse)
    made = to_blender(parts, class_id)
    for hand, item in zip("RL", HOLDS.get(class_id, ()) if weapon else ()):
        if item is None:
            continue
        import make_weapon_art
        from mathutils import Matrix, Vector
        o, about = make_weapon_art.model(item)
        z = Vector(held_axis(bones, hand)).normalized()
        n = Vector((0, -1, 0))                          # its flat side faces the viewer
        n = (n - n.dot(z) * z).normalized()
        palm = Vector(grip(class_id, bones, coarse, hand))
        if about["style"] != "two_handed":
            slide = 0.0
        elif class_id in RECORDED:
            # The hand keeps its place on the shaft: where it is when the end rests on the ground. The arm does the moving.
            low = meshes(class_id, "idle", 0.0, coarse)[1]
            slide = grip(class_id, low, coarse)[2] / max(held_axis(low)[2], .5) - about["grip"] / 1000
        else:
            # Standing at rest its end is on the ground, so the hand is wherever it reaches up the shaft.
            rest = 1.0 if pose == "idle" else max(0.0, 1.0 - t / .5) if pose == "selected" else 0.0
            slide = (palm.z / max(z.z, .5) - about["grip"] / 1000) * rest
        o.data.transform(Matrix.Translation(palm + z * (FIST_ROOM - slide)) @ Matrix((n.cross(z), n, z)).transposed().to_4x4() @ Matrix.Scale(HELD_SIZE.get(class_id, 1.0), 4))
        made.append(o)
    return made


def grip(class_id, bones, coarse=1.0, hand="R"):
    """Where the palm is, for something held in it."""
    b = actor(class_id, coarse).b if class_id in RECORDED else model(class_id, coarse)
    return apply(bones[INDEX["hand" + hand]], b.j["palm" + hand]) * stature(class_id)
