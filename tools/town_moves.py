"""How the people of the camp move while they wait for someone to talk to.

They have the same skeleton and way of standing as the Northborn (mocap.py). Each has one slow loop that goes with
what they do, drawn so that it can be seen from the game's distance. What they hold follows the hand that holds it:
build it with the slot "held:" and the name of a bone of the recorded skeleton, such as "held:RightHand".
"""
import math
import numpy as np
from scipy.spatial import cKDTree
import mocap
from character_rig import INDEX, bend, unit
from mocap import align, smooth

V = np.array


class Townsman(mocap.Actor):
    """A dressed body with one movement of its own: plan(actor, t) gives the bones' turns and the hips' place."""

    def __init__(self, shapes, height, build, plan, coarse=1.0):
        super().__init__(shapes, height, build, coarse)
        self.plan = plan
        # At rest the hands hang beside the belt and the apron. Those follow the trunk all the same, not the hands.
        arms = [INDEX[n + s] for n in ("uarm", "farm", "hand") for s in "LR"]
        skin = self.b.body_points
        inner = self.b.body_weights[:, arms].sum(1)
        for i, q in enumerate(self.b.joined):
            share = q["w"][:, arms].sum(1)
            for mine, theirs in ((share < .02, inner < .05), (share > .98, inner > .5)):
                if mine.any():
                    far, near = cKDTree(skin[theirs]).query(q["p"][mine], k=6)
                    k = 1 / (far + 1e-4) ** 3
                    self.weights[i][mine] = np.einsum("nk,nkb->nb", k / k.sum(1, keepdims=True), self.rig.w[self.b.body_used][theirs][near])
            if q["uv"] is None:                          # a beard, a cap: all of it turns with the head
                self.weights[i][q["w"][:, INDEX["head"]] > .98] = np.eye(len(self.rig.names))[self.rig.names.index("Head")]
            if (q["slot"] or "").startswith("held:"):
                self.weights[i] = np.zeros_like(self.weights[i])
                self.weights[i][:, self.rig.names.index(q["slot"][5:])] = 1.0

    def turns(self, name, t):
        return self.plan(self, t % 1.0)

    def place(self, m, bone):
        i = self.rig.names.index(bone)
        return m[i, :3, :3] @ self.rig.joint[bone] + m[i, :3, 3]

    def palm(self, out, hips, side):
        m = self.rig.ours(self.rig.pose(out, hips))[INDEX["hand" + side]]
        return m[:3, :3] @ self.b.j["palm" + side] + m[:3, 3]

    def reach(self, out, hips, side, goal, pole, point, give=25.0, roll=170.0):
        """Puts a palm at goal, with the elbow towards pole, and points what the hand holds along point."""
        names, joint, long_ = self.rig.names, self.rig.joint, "Right" if side == "R" else "Left"
        arm, fore, hand = long_ + "Arm", long_ + "ForeArm", long_ + "Hand"
        one, two = np.linalg.norm(joint[fore] - joint[arm]), np.linalg.norm(joint[hand] - joint[fore])
        out, offset = out.copy(), V([0.0, 0, 0])
        for _ in range(5):
            root = self.place(self.rig.pose(out, hips), arm)
            mid, end = bend(root, goal - offset, one, two, V(pole, float))
            for bone, child, a, b in ((arm, fore, root, mid), (fore, hand, mid, end)):
                i = names.index(bone)
                out[i] = align(out[i] @ (joint[child] - joint[bone]), b - a) @ out[i]
            out = self.wrist(out, unit(point), give, roll, long_)
            offset = self.palm(out, hips, side) - self.place(self.rig.pose(out, hips), hand)
        return out

    def feet(self, out, hips, places):
        """Stands both feet on the ground and keeps them there while the hips move over them. places gives for
        each side how far the foot is moved and how many degrees it turns."""
        calm, at = self.calm(0)
        stand, names, joint = self.rig.pose(calm, at), self.rig.names, self.rig.joint
        out = out.copy()
        for side, (move, turn) in places.items():
            goal, a = self.place(stand, side + "Foot") + V(move, float), math.radians(turn)
            spin = V([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])
            up, low, foot = side + "UpLeg", side + "Leg", side + "Foot"
            root = self.place(self.rig.pose(out, hips), up)
            mid, end = bend(root, goal, np.linalg.norm(joint[low] - joint[up]), np.linalg.norm(joint[foot] - joint[low]), spin @ V([0, -1.0, 0]))
            for bone, child, a_, b in ((up, low, root, mid), (low, foot, mid, end)):
                i = names.index(bone)
                out[i] = align(spin @ calm[i] @ (joint[child] - joint[bone]), b - a_) @ spin @ calm[i]
            for bone in (foot, side + "ToeBase"):
                out[names.index(bone)] = spin @ calm[names.index(bone)]
        return out


def along(keys, t):
    """A value from (time, value) pairs that starts and stops softly at each."""
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            return a + (b - a) * smooth((t - t0) / (t1 - t0))
    return keys[-1][1]


# Nicklas weighs his hammer: it lifts and falls into his open left hand twice, then rests there while he looks up.
HAMMER = [(0, 0), (.06, 0), (.20, 1), (.25, 1), (.315, 0), (.345, .10), (.375, 0), (.50, .8), (.545, .8), (.61, 0), (.64, .08), (.67, 0), (1, 0)]
LANDS = (.315, .61)


def nicklas(a, t):
    out, hips = a.calm(0)
    out, side, air = a.alive(out, t)
    lift = along(HAMMER, t)
    dip = sum(math.exp(-((t - land - .02) / .03) ** 2) for land in LANDS)
    down = along([(0, 0), (.08, 1), (.66, 1), (.78, 0), (1, 0)], t)          # he watches the hammer, then looks up
    a.lean(out, "Spine1", -3.0 * lift)
    a.lean(out, "Neck1", 3.0 * down - 2.0 * (1 - down))
    a.lean(out, "Head", 7.0 * down - 3.0 * (1 - down))
    hips = hips + [side * .9, 0, -.012 - .014 * air - .006 * dip]
    out = a.feet(out, hips, {"Left": ((.040, -.030, 0), 20), "Right": ((-.040, .020, 0), -20)})
    left = V([.050 + side * .7, -.285, .700 + .012 * air - .026 * dip])
    head = left + [0, 0, .050]
    right = left + [-.205, .045, .030] + V([-.030, .010, .030]) * lift
    point = unit(unit(head - right) * (1 - lift) + unit(V([.42, -.55, .72])) * lift)
    out = a.reach(out, hips, "L", left, (.55, .8, -.8), (.95, -.25, .15), 30)
    out = a.reach(out, hips, "R", right, (-.55, .8, -.75), point, 45)
    return out, hips
