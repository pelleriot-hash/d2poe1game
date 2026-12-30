"""How the characters stand, run and swing in the game.

The timing, and where a weapon is held, come from make_placeholders.py, so that every figure in
the game moves alike. Names: "stand", "run", "attack", and the same with "_two_handed".
"""
import math
import numpy as np
import make_placeholders as mannequin
from character_rig import bake, mix, solve
from make_placeholders import FRAMES, LEFT_HAND, REST, SWING_FRAMES, foot_at, swing_pose

V = np.array
SPEED = 3.5                     # tiles a second, "walk_speed" in data/game.json
# How far the shoulders turn during a swing, in degrees. Below 0 the right one goes back.
TWIST = [(0, 0), (.24, -30), (.32, -18), (.42, 22), (.54, 36), (.70, 26), (1, 0)]
FREE_HAND = [(0, (.04, -.24, .54)), (.24, (.22, -.24, .82)), (.42, (-.06, -.32, .66)), (.70, (-.02, -.29, .60)), (1, (.04, -.24, .54))]
# A one-handed cut: back over the shoulder, then forward and down across the body. When, and which way the
# upper arm, the forearm and the blade point, each as forward, right, up. The palm lands on nothing here:
# the arm is set bone by bone, so that elbow and wrist move as a person's do. The hit is at 0.4.
GUARD = ((.20, .12, -.97), (.31, .07, -.95), (.93, .02, -.38))      # as when standing
CUT = [(0, *GUARD),
       (.22, (.15, .65, .75), (-.65, -.20, .73), (-.85, .05, -.45)),
       (.32, (.35, .50, .79), (-.30, -.25, .92), (-.93, .00, .35)),
       (.42, (.88, .20, .30), (.95, -.15, .18), (.55, -.12, .82)),
       (.54, (.65, -.05, -.76), (.78, -.40, -.48), (.20, -.96, -.20)),      # palm down, blade across to the left
       (.70, (.40, -.10, -.91), (.70, -.35, -.62), (.45, -.89, -.05)),
       (1, *GUARD)]
STANCE = dict(footR=(-.020, .030, 0), footL=(.022, -.035, 0), yawR=-22, yawL=12)


def turned(p):
    """From forward, right, up to the axes of the rig."""
    return V([-p[1], -p[0], p[2]], float)


def curve(keys, t):
    times = [k[0] for k in keys]
    if np.ndim(keys[0][1]) == 0:
        return float(np.interp(t, times, [k[1] for k in keys]))
    return V([np.interp(t, times, [k[1][i] for k in keys]) for i in range(3)])


def held(name, t):
    """Where the right hand is, where the weapon points and which way its flat side faces."""
    style = "two_handed" if name.endswith("two_handed") else "one_handed"
    grip, along, flat = REST[style]
    lean = 0
    if name.startswith("attack"):
        grip, along, flat, lean = swing_pose(style, t)
    elif name.startswith("run"):
        bob = .03 * abs(math.sin(t * 2 * math.pi)) - .05
        if style == "two_handed":
            sway = math.sin(t * 2 * math.pi)
            grip = (grip[0] + .07 + .03 * sway, grip[1] + .03 * sway, grip[2] + bob - .02)
        else:
            reach = foot_at(t)[0]
            grip = (.17 - .80 * reach, .235, .66 + bob)
    return turned(grip), turned(along) / np.linalg.norm(along), turned(flat), lean


def pose(class_id, name, t):
    two = name.endswith("two_handed")
    grip, along, flat, lean = held(name, t)
    p = dict(handR=grip, gripR=along, poleR=(-.55, 1.0, -.35))
    if two:
        p.update(handL=grip - along * LEFT_HAND, gripL=along, poleL=(.6, .8, -.6))
    if name.startswith("stand"):
        p.update(STANCE, hips=(0, 0, -.012), chest=(2, 0, -6 if two else 0), head=(2, 0, 4 if two else 0))
        if not two:
            p.update(handL=turned((.03, -.245, .53)), gripL=(.1, -1, -.15))
    elif name.startswith("run"):
        a = 2 * math.pi * t
        stride = foot_at(t)[0] / .24                    # 1 when the right foot is in front
        p.update(hips=(0, -.01, -.040 + .028 * abs(math.sin(a))), hips_turn=(7, 0, 9 * stride), spine=(7, 0, -7 * stride), chest=(6, 0, -(6 if two else 13) * stride), head=(-12, 0, 10 * stride))
        for s, off in (("R", 0), ("L", .5)):
            f = (t + off) % 1
            ahead, lift = foot_at(f)
            p["foot" + s] = (.022 if s == "R" else -.022, -ahead, lift)
            p["yaw" + s] = -4 if s == "R" else 4
            swing = (f - mannequin.PLANTED) / (1 - mannequin.PLANTED)
            # The heel comes up behind, and the toes just before the foot lands.
            p["pitch" + s] = (28 * max(0, f / mannequin.PLANTED - .55) / .45 if swing < 0 else 62 * math.sin(math.pi * min(swing * 1.15 + .15, 1)) - 20 * max(0, swing - .7) / .3)
        if not two:
            ahead = foot_at(t + .5)[0]
            p.update(handL=turned((.17 - .80 * ahead, -.225, .67)), gripL=(.15, -1, .25))
    else:
        turn = curve(TWIST, t) * (.8 if two else 1)
        step = max(0, lean)
        down = .035 + .25 * step
        p.update(hips=(0, -step * .75, -down), hips_turn=(lean * 40, 0, turn * .30), spine=(lean * 50, 0, turn * .25), chest=(lean * 55, 0, turn * .45), head=(-lean * 60, 0, -turn * .8))
        grow = min(t / .10, 1) * min((1 - t) / .12, 1)
        p["footR"] = V(STANCE["footR"]) + V([-.03, .04 + .25 * step, 0]) * grow
        p["footL"] = V(STANCE["footL"]) + V([.03, -.05 - 1.1 * step, .045 * max(0, math.sin(math.pi * np.clip((t - .26) / .15, 0, 1)))]) * grow
        p["pitchR"] = 140 * step * grow
        p["yawR"], p["yawL"] = -30, 6
        if not two:
            p.update(handL=turned(curve(FREE_HAND, t)), gripL=(.2, -1, .1))
            keys = [(k[0], np.array(k[1:], float)) for k in CUT]
            times = [k[0] for k in keys]
            arm = [[np.interp(t, times, [k[1][i][j] for k in keys]) for j in range(3)] for i in range(3)]
            p.update(upperR=turned(arm[0]), foreR=turned(arm[1]), gripR=turned(arm[2]))
    return p


def bake_cloth(name, b, sims, at):
    if name.startswith("stand"):
        bones = solve(b.j, at(0))
        for c in sims:
            c.start(bones)
            for _ in range(90):
                c.step(bones, 1 / 60)
        return [[c.shape().copy() for c in sims]]
    if name.startswith("run"):
        # From standing slowly into the first step, so that the legs don't start outside the cloth.
        calm = pose("", "stand", 0)
        for i in range(-30, 41):
            bones = solve(b.j, mix(calm, at(0), max(0, i / 40)))
            for c in sims:
                if i == -30:
                    c.start(bones)
                c.step(bones, 1 / 60)
        return bake(sims, b.j, at, mannequin.STRIDE / SPEED, FRAMES, True, (0, 1.5, 0), [c.shape().copy() for c in sims])
    return bake(sims, b.j, at, .85, SWING_FRAMES * 2, False)
