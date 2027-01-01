"""How the rebuilt classes move. They play the same recordings as the Northborn (mocap.py), each in its own way.

The Outcast keeps low: knees bent, leaning forward, a blade in each hand. He shifts from foot to foot while he
waits, and cuts flat and fast across with a small step of the hips, where the Northborn chops down.
"""
import math
import numpy as np
from character_rig import bend, unit
from mocap import Actor, align, smooth

V = np.array


def spun(degrees, axis):
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    return V([[1, 0, 0], [0, c, -s], [0, s, c]]) if axis == "x" else V([[c, 0, s], [0, 1, 0], [-s, 0, c]]) if axis == "y" else V([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def between(keys, t):
    times = [k[0] for k in keys]
    if np.ndim(keys[0][1]) == 0:
        return float(np.interp(t, times, [k[1] for k in keys]))
    return [V([np.interp(t, times, [k[1 + j][i] for k in keys]) for i in range(3)]) for j in range(len(keys[0]) - 1)]


def facing(way):
    """From forward, right, up to the axes of the rig."""
    return unit((-way[1], -way[0], way[2]))


class Outcast(Actor):
    # The guard of each arm: upper arm, forearm and blade, as forward, right, up.
    RIGHT = ((-.08, .36, -.93), (.80, .10, -.42), (.84, -.12, .52))
    LEFT = ((.08, -.44, -.89), (.74, .12, -.60), (.80, .28, .52))
    RIGHT_CUT = [(0, *RIGHT),
                 (.20, (-.30, .84, -.42), (.30, .80, .44), (-.10, .86, .50)),
                 (.42, (.82, .30, -.50), (.94, -.20, -.14), (.90, -.40, .06)),
                 (.58, (.62, -.22, -.74), (.52, -.84, -.12), (.05, -.98, .05)),
                 (1.0, *RIGHT)]
    LEFT_CUT = [(0, *LEFT),
                (.20, (.40, -.30, -.86), (.84, .24, -.26), (.76, .36, .54)),
                (.44, (-.40, -.40, -.82), (.74, -.06, -.52), (.80, .10, .55)),
                (.60, (-.36, -.40, -.84), (.76, -.04, -.48), (.80, .12, .55)),
                (1.0, *LEFT)]
    TWIST = [(0, 10), (.20, -20), (.42, 24), (.58, 30), (1, 10)]
    BOW = [(0, 0), (.20, 1), (.42, 7), (.60, 7), (1, 0)]
    SHIFT = [(0, 0), (.20, -.02), (.42, .085), (.60, .08), (1, 0)]
    SINK = [(0, 0), (.20, .010), (.42, .030), (.60, .026), (1, 0)]
    HEEL = [(0, .25), (.20, .1), (.42, 1.0), (.60, .9), (1, .25)]
    LOW = .050                                             # how far the knees let him down on guard
    FEET = {"Left": ((.030, -.105, 0), 10), "Right": ((-.040, .085, 0), -48)}

    def place(self, m, n):
        i = self.rig.names.index(n)
        return m[i, :3, :3] @ self.rig.joint[n] + m[i, :3, 3]

    def legs(self, out, hips, goals, knees):
        """Bends the legs so that the feet are at the goals. knees: which way each points."""
        names, joint = self.rig.names, self.rig.joint
        for side in ("Left", "Right"):
            m = self.rig.pose(out, hips)
            root = self.place(m, side + "UpLeg")
            one = np.linalg.norm(joint[side + "Leg"] - joint[side + "UpLeg"])
            two = np.linalg.norm(joint[side + "Foot"] - joint[side + "Leg"])
            mid, end = bend(root, goals[side], one, two, knees[side])
            for bone, child, a, b in ((side + "UpLeg", side + "Leg", root, mid), (side + "Leg", side + "Foot", mid, end)):
                i = names.index(bone)
                out[i] = align(out[i] @ (joint[child] - joint[bone]), b - a) @ out[i]
        return out

    def trunk(self, out, **bones):
        """Turns bones of the trunk. Each gets (lean forward, tilt sideways, turn) in degrees."""
        for n, (lean, tilt, turn) in bones.items():
            i = self.rig.names.index(n)
            out[i] = spun(turn, "z") @ spun(tilt, "y") @ spun(lean, "x") @ out[i]
        return out

    def turns(self, name, t):
        if name in ("stand", "attack"):
            return self.ready(t) if name == "stand" else self.strike(t)
        if name in ("run", "walk"):
            return self.go(name, t)
        return super().turns(name, t)

    def go(self, kind, t):
        """Walking and running: what was recorded, but lower and bent forward, the blades held clear of the legs."""
        out, hips = self.move(kind).at(t)
        out = out.copy()
        m = self.rig.pose(out, hips)
        goals = {s: self.place(m, s + "Foot") for s in ("Left", "Right")}
        knees = {}
        for s in goals:
            root, knee = self.place(m, s + "UpLeg"), self.place(m, s + "Leg")
            way = unit(goals[s] - root)
            off = (knee - root) - way * float((knee - root) @ way)
            knees[s] = unit(off + V([0, -.02, 0]))
        down, lean = (.030, 9) if kind == "walk" else (.022, 7)
        hips = hips + [0, -.012, -down]
        out = self.trunk(out, Spine=(lean * .6, 0, 0), Spine1=(lean, 0, 0), LeftShoulder=(lean, 0, 0), RightShoulder=(lean, 0, 0), Neck1=(lean * .4, 0, 0), Head=(-lean * .2, 0, 0),
                         LeftArm=(lean * .3, 0, 0), RightArm=(lean * .3, 0, 0))
        out = self.legs(out, hips, goals, knees)
        if kind == "walk":                                # he prowls: the arms hang a little out and hardly swing
            out = self.arm(out, "Right", (.02, .30, -.95), (.50, .16, -.85), .55)
            out = self.arm(out, "Left", (.02, -.30, -.95), (.50, -.16, -.85), .55)
        wants = {"run": (.16, -.86, .42), "walk": (.20, -.92, -.20)}[kind]
        out = self.wrist(out, (-wants[0], wants[1], wants[2]))
        return self.wrist(out, wants, side="Left"), hips

    def footing(self, out, hips, forward, drop, heel, sway=0.0):
        calm, place = self.calm(0)
        stand = self.rig.pose(calm, place)
        names = self.rig.names
        hips = hips + [sway, -forward, -(self.LOW + drop)]
        goals, knees = {}, {}
        for side, (move, turn) in self.FEET.items():
            lift = heel if side == "Right" else 0.0
            goals[side] = self.place(stand, side + "Foot") + move + V([0, 0, .025 * lift])
            spin = spun(turn, "z")
            knees[side] = spin @ V([0, -1.0, 0])
            for bone in ("UpLeg", "Leg"):
                out[names.index(side + bone)] = spin @ calm[names.index(side + bone)]
            for bone in ("Foot", "ToeBase"):
                out[names.index(side + bone)] = spin @ spun(28 * lift, "x") @ calm[names.index(side + bone)]
        return self.legs(out, hips, goals, knees), hips

    def ready(self, t):
        """On guard: low, breathing, his weight going from foot to foot while he looks about."""
        out, hips = self.calm(t)
        out = out.copy()
        a = 2 * math.pi * t
        air, sway = (1 - math.cos(a)) / 2, math.sin(a)
        out = self.trunk(out, Spine=(5, 0, 4), Spine1=(10 - 4 * air, -2 * sway, 10 + 3 * sway), LeftShoulder=(8 - 4 * air, 0, 10 + 3 * sway), RightShoulder=(8 - 4 * air, 0, 10 + 3 * sway),
                         Neck1=(6, 0, 5 + 5 * sway), Head=(-2 + 2 * air, 0, 14 * math.sin(a + .6) - 14 * math.sin(.6)))
        swell = lambda way, by: unit(V(way) + V(by) * air)
        out = self.arm(out, "Right", swell(self.RIGHT[0], (0, .11, 0)), swell(self.RIGHT[1], (0, 0, .22)))
        out = self.arm(out, "Left", swell(self.LEFT[0], (.05, -.10, 0)), swell(self.LEFT[1], (0, 0, .20)))
        out, hips = self.footing(out, hips, 0, .026 * air, .25, .026 * sway)
        out = self.wrist(out, facing(self.RIGHT[2]), 25)
        return self.wrist(out, facing(self.LEFT[2]), 25, side="Left"), hips

    def strike(self, t):
        """A flat cut across from the right, the hips going in behind it, while the left blade comes back to guard his side.
        It hits at 0.4, like everyone's. With the left hand the game shows it mirrored."""
        out, hips = self.calm(0)
        out = out.copy()
        twist, bow = between(self.TWIST, t), between(self.BOW, t)
        out = self.trunk(out, Spine=(5 + bow * .5, 0, twist * .4), Spine1=(10 + bow, 0, twist), LeftShoulder=(8 + bow, 0, twist), RightShoulder=(8 + bow, 0, twist), Neck1=(6 + bow * .4, 0, twist * .4), Head=(-2, 0, twist * .05))
        blades = {}
        for side, keys in (("Right", self.RIGHT_CUT), ("Left", self.LEFT_CUT)):
            upper, lower, blade = between(keys, t)
            out = self.arm(out, side, upper, lower)
            blades[side] = blade
        out, hips = self.footing(out, hips, between(self.SHIFT, t), between(self.SINK, t), between(self.HEEL, t))
        for side, blade in blades.items():
            out = self.wrist(out, facing(blade), 32, side=side)
        return out, hips
