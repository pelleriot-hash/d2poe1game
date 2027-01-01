"""How the rebuilt classes move. They play the same recordings as the Northborn (mocap.py), each in its own way.

The Outcast keeps low, with a blade in each hand, and cuts flat and fast across. The Nobleman stands side-on like a
fencer, a hand behind his back, and thrusts. The Acolyte stands square and brings his mace down from above.
The Mystic hardly bends her knees: she stands tall with a hand raised, and strikes as if she pushed the air away.
"""
import math
import numpy as np
from character_rig import bend, unit
from mocap import STEP, Actor, align, smooth, spin, tipped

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


def eased(keys, t):
    """The same, but slowing down into each key and away from it."""
    times = [k[0] for k in keys]
    for a, b in zip(times, times[1:]):
        if a <= t < b:
            return between(keys, a + (b - a) * smooth((t - a) / (b - a)))
    return between(keys, t)


def facing(way):
    """From forward, right, up to the axes of the rig."""
    return unit((-way[1], -way[0], way[2]))


class Own(Actor):
    """A fighter with a guard, a strike and a bearing of its own. The numbers below are the Outcast's."""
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
    REAR, LIFTED = "Right", .25                            # the foot whose heel lifts in a strike, and how far on guard
    BENT = (5, 10, 6, -2)                                  # how far the waist, chest, neck and head lean forward
    LOOK = 14                                              # how far he looks about, in degrees
    SWAY = .026                                            # how far his weight goes from foot to foot
    GIVE = 32                                              # how far the wrists give in a strike, in degrees
    # Walking and running: how much lower, how far forward he leans, how much the arms are held still, which way the blades point.
    GO = {"walk": (.030, 9, .55, (.20, -.92, -.20)), "run": (.022, 7, 0, (.16, -.86, .42))}
    ARMS = ((.02, .30, -.95), (.50, .16, -.85))            # where the arms are held then
    # By the fire. Each foot as (to the left, forward, turned to the left): while he waits, and where his paces put it,
    # with the times at which it is lifted and put down.
    WAITS = {"Right": (-.016, -.050, -32), "Left": (.018, .030, 6)}
    PACES = {"Right": ((.06, .31, (-.022, .42, -14)), (.60, .83, (-.050, STEP - .090, -46))), "Left": ((.33, .60, (.034, STEP + .100, 8)),)}
    # The arms from waiting to on guard: upper arm, forearm and blade.
    RIGHT_DRAWN = [(0, (-.06, .28, -.95), (.30, .16, -.93), (.78, .46, -.42)),
                   (.50, (-.10, .34, -.93), (.52, .22, -.82), (.66, .62, -.40)),
                   (.93, (.30, .58, -.75), (.84, -.36, .20), (-.10, -.88, .44))]
    LEFT_DRAWN = [(0, (.04, -.28, -.95), (.34, -.14, -.92), (.72, -.54, -.42)),
                  (.50, (.16, -.34, -.92), (.62, -.20, -.75), (.62, -.64, -.42)),
                  (.93, (-.16, -.46, -.87), (.88, -.44, -.10), (.16, -.76, -.62))]
    SLOUCH, READY = (3, 7, 10, 0), (8, 13, 2, -16)         # waist, chest and neck forward and the chest's turn, waiting and on guard
    STALK, CROUCH = .065, .070                             # how far he sinks as he comes, and on guard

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
        kind = name.replace("_two_handed", "")
        if kind not in ("stand", "attack", "run", "walk"):
            return super().turns(name, t)
        out, hips = self.ready(t) if kind == "stand" else self.strike(t) if kind == "attack" else self.go(kind, t)
        return (self.two_hands(kind, t, out, hips), hips) if name != kind else (out, hips)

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
        down, lean, still, wants = self.GO[kind]
        hips = hips + [0, -.012, -down]
        out = self.trunk(out, Spine=(lean * .6, 0, 0), Spine1=(lean, 0, 0), LeftShoulder=(lean, 0, 0), RightShoulder=(lean, 0, 0), Neck1=(lean * .4, 0, 0), Head=(-lean * .2, 0, 0),
                         LeftArm=(lean * .3, 0, 0), RightArm=(lean * .3, 0, 0))
        out = self.legs(out, hips, goals, knees)
        if still:
            for side, k in (("Right", 1), ("Left", -1)):
                out = self.arm(out, side, *(V(way) * [1, k, 1] for way in self.ARMS), still)
        out = self.wrist(out, (-wants[0], wants[1], wants[2]))
        return self.wrist(out, wants, side="Left"), hips

    def footing(self, out, hips, forward, drop, heel, sway=0.0):
        calm, place = self.calm(0)
        stand = self.rig.pose(calm, place)
        names = self.rig.names
        hips = hips + [sway, -forward, -(self.LOW + drop)]
        goals, knees = {}, {}
        for side, (move, turn) in self.FEET.items():
            lift = heel if side == self.REAR else 0.0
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
        (waist, chest, neck, head), turn = self.BENT, self.TWIST[0][1]
        out = self.trunk(out, Spine=(waist, 0, turn * .4), Spine1=(chest - 4 * air, -2 * sway, turn + 3 * sway), LeftShoulder=(chest * .8 - 4 * air, 0, turn + 3 * sway),
                         RightShoulder=(chest * .8 - 4 * air, 0, turn + 3 * sway), Neck1=(neck, 0, turn * .4 + 5 * sway), Head=(head + 2 * air, 0, self.LOOK * (math.sin(a + .6) - math.sin(.6))))
        swell = lambda way, by: unit(V(way) + V(by) * air)
        out = self.arm(out, "Right", swell(self.RIGHT[0], (0, .11, 0)), swell(self.RIGHT[1], (0, 0, .22)))
        out = self.arm(out, "Left", swell(self.LEFT[0], (.05, -.10, 0)), swell(self.LEFT[1], (0, 0, .20)))
        out, hips = self.footing(out, hips, 0, .026 * air, self.LIFTED, self.SWAY * sway)
        out = self.wrist(out, facing(self.RIGHT[2]), 25)
        return self.wrist(out, facing(self.LEFT[2]), 25, side="Left"), hips

    def strike(self, t):
        """From the guard through the keys above, the hips going in behind the blow. It hits at 0.4, like everyone's. With the left hand the game shows it mirrored."""
        out, hips = self.calm(0)
        out = out.copy()
        twist, bow = between(self.TWIST, t), between(self.BOW, t)
        waist, chest, neck, head = self.BENT
        out = self.trunk(out, Spine=(waist + bow * .5, 0, twist * .4), Spine1=(chest + bow, 0, twist), LeftShoulder=(chest * .8 + bow, 0, twist), RightShoulder=(chest * .8 + bow, 0, twist),
                         Neck1=(neck + bow * .4, 0, twist * .4), Head=(head, 0, 0))
        blades = {}
        for side, keys in (("Right", self.RIGHT_CUT), ("Left", self.LEFT_CUT)):
            upper, lower, blade = between(keys, t)
            out = self.arm(out, side, upper, lower)
            blades[side] = blade
        out, hips = self.footing(out, hips, between(self.SHIFT, t), between(self.SINK, t), between(self.HEEL, t))
        for side, blade in blades.items():
            out = self.wrist(out, facing(blade), self.GIVE, side=side)
        return out, hips


    # ---------------------------------------------------------------- by the fire

    def tread(self, side, t):
        """Where a foot is at t: (to the left, forward, turned), how high from 0 to 1, and its share of the screen's turn."""
        here, up, turned = V(self.WAITS[side], float), 0.0, 0.0
        for lift, land, there in self.PACES[side]:
            u = min(max((t - lift) / (land - lift), 0.0), 1.0)
            if u > 0:
                here = here + (V(there, float) - here) * smooth(u)
                turned += (self.way(land) - turned) * smooth(u)
                up = math.sin(math.pi * u ** .8) if u < 1 else 0.0
        return here, up, turned

    def campfire(self, name, t):
        """Waiting by the fire, blades low. Chosen, he comes in three long, low paces that make no noise, his eyes
        never leaving whoever chose him, and ends on guard with both blades raised."""
        on = {"idle": 0.0, "selected": t, "hold": 1.0}[name]
        a = 0.0 if name == "selected" else 2 * math.pi * t
        air, sway = (1 - math.cos(a)) / 2, math.sin(a)
        walking = min(smooth(on / .12), smooth((.96 - on) / .20))
        guard = smooth((on - .58) / .34)
        out, place = self.calm(0)
        out = out.copy()
        steps = {s: self.tread(s, on)[0][1] for s in ("Right", "Left")}
        gone, lead = (steps["Right"] + steps["Left"]) / 2, (steps["Right"] - steps["Left"]) / .45
        waist, chest, neck, turn = (x * (1 - guard) + y * guard for x, y in zip(self.SLOUCH, self.READY))
        waist, chest, turn = waist + 8 * walking * (1 - guard), chest + 12 * walking * (1 - guard), turn - 9 * lead * walking
        out = self.trunk(out, Spine=(waist, 0, turn * .4), Spine1=(chest - 4 * air, -2 * sway, turn + 3 * sway), LeftShoulder=(chest * .8 - 4 * air, 0, turn + 3 * sway),
                         RightShoulder=(chest * .8 - 4 * air, 0, turn + 3 * sway), Neck1=(neck, 0, turn * .4))
        for side, keys, k in (("Right", self.RIGHT_DRAWN, 1), ("Left", self.LEFT_DRAWN, -1)):
            upper, lower, blade = eased(keys, on)
            swing = -.30 * k * max(-1.0, min(1.0, lead)) * walking       # each arm goes against the leg on its side
            out = self.arm(out, side, unit(upper + [swing, .08 * k * air, 0]), unit(lower + [swing, 0, .10 * air]))
            out = self.wrist(out, facing(blade), 26, side=side)
        out = self.gaze(out, 6 * sway if name == "idle" else 0.0)
        carried = STEP * self.way(on)
        low = .008 * (1 - guard) + self.CROUCH * guard + self.STALK * walking * (1 - guard)
        hips = place + spin(-self.veer * self.way(on)) @ [0, -(gone - carried), 0] + [self.SWAY * sway, 0, -low - .020 * air]
        return self.walked(out, hips, on, carried), hips

    def walked(self, out, hips, t, carried):
        """Sets the legs so that each foot stays exactly where tread() puts it while the selection screen carries
        and turns him. A foot behind him peels off from the heel when the leg can't reach further."""
        calm, place = self.calm(0)
        stand = self.rig.pose(calm, place)
        names, joint = self.rig.names, self.rig.joint
        body = self.veer * carried / STEP
        goals, knees = {}, {}
        for side in ("Right", "Left"):
            (left, far, degrees), up, turned = self.tread(side, t)
            heel, tip = self.place(stand, side + "Foot"), self.place(stand, side + "ToeBase")
            own = spun(degrees, "z")
            ground = joint[side + "ToeBase"][2] - tip[2]           # the one who was recorded had a foot a little off the ground
            at = lambda q: spin(-body) @ (spin(self.veer * turned) @ (heel + own @ (q - heel) + [left, 0, 0]) - [0, far - carried, 0]) + [0, 0, .075 * up + ground]
            ankle, ball, across = at(heel), at(tip), spin(self.veer * turned - body) @ own
            root = self.place(self.rig.pose(out, hips), side + "UpLeg")
            reach = .995 * (np.linalg.norm(joint[side + "Leg"] - joint[side + "UpLeg"]) + np.linalg.norm(joint[side + "Foot"] - joint[side + "Leg"]))
            peel = 0.0
            while np.linalg.norm(root - (goal := ball + across @ tipped(peel) @ across.T @ (ankle - ball))) > reach and peel < 50:
                peel += 1.0
            goals[side], knees[side] = goal, across @ V([0, -1.0, 0])
            for bone in ("UpLeg", "Leg"):
                out[names.index(side + bone)] = across @ calm[names.index(side + bone)]
            for bone, tilt in (("Foot", 26 * up + peel), ("ToeBase", 26 * up)):
                out[names.index(side + bone)] = across @ tipped(tilt) @ calm[names.index(side + bone)]
        return self.legs(out, hips, goals, knees)


class Outcast(Own):
    """Low and quick: what Own describes."""


class Nobleman(Own):
    RIGHT = ((.30, .20, -.93), (.80, .02, -.58), (.96, .00, .18))
    LEFT = ((-.52, -.42, -.74), (-.30, .74, -.45), (-.20, .90, .20))           # behind his back
    RIGHT_CUT = [(0, *RIGHT),
                 (.20, (-.32, .36, -.88), (.76, .06, -.62), (.95, .00, .22)),
                 (.40, (.90, .06, -.38), (.90, .00, -.42), (1.0, -.02, .06)),
                 (.56, (.90, .06, -.38), (.90, .00, -.42), (1.0, -.02, .04)),
                 (1.0, *RIGHT)]
    LEFT_CUT = [(0, *LEFT), (.20, *LEFT), (.42, (-.62, -.50, -.58), (-.72, -.10, -.60), (-.3, .5, -.6)), (.58, (-.62, -.50, -.58), (-.72, -.10, -.60), (-.3, .5, -.6)), (1.0, *LEFT)]
    TWIST = [(0, 30), (.20, 16), (.40, 46), (.58, 46), (1, 30)]
    BOW = [(0, 0), (.20, -2), (.40, 7), (.58, 7), (1, 0)]
    SHIFT = [(0, 0), (.20, -.035), (.40, .115), (.58, .110), (1, 0)]
    SINK = [(0, 0), (.20, .005), (.40, .045), (.58, .042), (1, 0)]
    HEEL = [(0, .1), (.20, 0), (.40, .9), (.58, .9), (1, .1)]
    LOW, REAR, LIFTED = .030, "Left", .1
    FEET = {"Right": ((.030, -.120, 0), -4), "Left": ((-.020, .095, 0), 62)}
    BENT, LOOK, SWAY = (0, -3, -2, -3), 9, .018
    GIVE = 38
    GO = {"walk": (.0, -2, .25, (-.10, -.95, -.25)), "run": (.0, 1, 0, (.12, -.88, .40))}
    ARMS = ((.02, .20, -.97), (.34, .06, -.93))


class Acolyte(Own):
    RIGHT = ((.04, .32, -.95), (.74, .00, -.62), (.52, .10, .85))
    LEFT = ((.16, -.30, -.94), (.72, .30, -.45), (.60, .60, .40))
    RIGHT_CUT = [(0, *RIGHT),
                 (.22, (.28, .52, .78), (-.28, -.12, .95), (-.90, .00, .40)),
                 (.42, (.86, .16, -.42), (.86, -.10, -.50), (.80, -.10, .10)),
                 (.58, (.62, .08, -.78), (.74, -.18, -.64), (.76, -.20, -.30)),
                 (1.0, *RIGHT)]
    LEFT_CUT = [(0, *LEFT), (.22, (.60, -.40, -.68), (.85, .10, .30), (.50, .60, .60)), (.46, (-.10, -.45, -.88), (.60, -.10, -.78), (.70, .20, .30)), (.60, (-.10, -.45, -.88), (.60, -.10, -.78), (.70, .20, .30)), (1.0, *LEFT)]
    TWIST = [(0, 0), (.22, -14), (.42, 14), (.60, 16), (1, 0)]
    BOW = [(0, 0), (.22, -7), (.42, 15), (.60, 17), (1, 0)]
    SHIFT = [(0, 0), (.22, -.030), (.42, .060), (.60, .060), (1, 0)]
    SINK = [(0, 0), (.22, -.010), (.42, .050), (.60, .050), (1, 0)]
    HEEL = [(0, 0), (.22, 0), (.42, .8), (.60, .8), (1, 0)]
    LOW, LIFTED = .026, 0
    FEET = {"Left": ((.010, -.070, 0), 10), "Right": ((-.015, .055, 0), -30)}
    BENT, LOOK, SWAY = (2, 3, 5, 3), 10, .022
    GO = {"walk": (.0, 3, .35, (-.10, -.95, .10)), "run": (.008, 4, 0, (.16, -.80, .55))}
    ARMS = ((.06, .20, -.97), (.52, .02, -.85))


class Mystic(Own):
    RIGHT = ((.00, .26, -.96), (.66, .14, -.66), (.42, .10, .90))
    LEFT = ((.20, -.36, -.91), (.78, -.16, .18), (.30, .50, .80))               # a hand raised, as if she held a flame in it
    RIGHT_CUT = [(0, *RIGHT),
                 (.20, (-.10, .62, -.10), (.20, .25, .94), (-.60, .20, .76)),
                 (.42, (.88, .16, -.28), (.94, -.06, -.12), (.40, -.10, .90)),
                 (.58, (.84, .10, -.40), (.92, -.10, -.20), (.50, -.15, .84)),
                 (1.0, *RIGHT)]
    LEFT_CUT = [(0, *LEFT), (.20, (-.15, -.45, -.86), (.66, .10, .30), (.20, .50, .80)), (.42, (.62, -.34, -.60), (.90, -.10, .24), (.20, .40, .90)), (.58, (.60, -.34, -.62), (.90, -.10, .20), (.20, .40, .90)), (1.0, *LEFT)]
    TWIST = [(0, -4), (.20, -18), (.42, 12), (.58, 14), (1, -4)]
    BOW = [(0, 0), (.20, -5), (.42, 5), (.58, 5), (1, 0)]
    SHIFT = [(0, 0), (.20, -.025), (.42, .050), (.58, .045), (1, 0)]
    SINK = [(0, 0), (.20, 0), (.42, .012), (.58, .010), (1, 0)]
    HEEL = [(0, 0), (.20, 0), (.42, .7), (.58, .6), (1, 0)]
    LOW, LIFTED = .008, 0
    FEET = {"Left": ((-.010, -.055, 0), 8), "Right": ((.008, .040, 0), -16)}
    BENT, LOOK, SWAY = (0, -2, 0, -1), 12, .020
    GO = {"walk": (.0, -1, .45, (-.10, -.60, .75)), "run": (.0, 3, .25, (.05, -.60, .78))}
    ARMS = ((.05, .16, -.98), (.55, .06, -.80))
