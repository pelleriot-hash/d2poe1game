"""How the people of the camp move while they wait for someone to talk to.

They have the same skeleton and way of standing as the Northborn (mocap.py). Each has one slow loop that goes with
what they do, drawn so that it can be seen from the game's distance. What they hold follows the hand that holds it:
build it with the slot "held:" and the name of a bone of the recorded skeleton, such as "held:RightHand". Something that
hangs from a hand, such as a pendant on its chain, has the slot "hung:R" or "hung:L": it stays upright and swings a little.
A braid has the slot "between:" and two bones: its upper end follows the first one and its lower end the second. A page
that turns in a book on the left hand has the slot "page": it turns around joint "fold" by the actor's `page` degrees.
"""
import math
import numpy as np
from scipy.spatial import cKDTree
import mocap
from character_rig import INDEX, bend, unit
from mocap import align, smooth, spin

V = np.array


class Townsman(mocap.Actor):
    """A dressed body with one movement of its own: plan(actor, t) gives the bones' turns and the hips' place."""

    swing, swings = 11.0, 4                              # degrees to each side for what is hung, and how often in one loop

    def __init__(self, shapes, height, build, plan, coarse=1.0):
        super().__init__(shapes, height, build, coarse)
        self.plan, self.page = plan, 0.0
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
            if (q["slot"] or "").startswith("between:"):
                upper, lower = (self.rig.names.index(n) for n in q["slot"][8:].split(","))
                z = np.concatenate([o["p"][:, 2] for o in self.b.joined if o["slot"] == q["slot"]])
                share = V([smooth(x) for x in (q["p"][:, 2] - z.min()) / np.ptp(z)])
                self.weights[i] = np.zeros_like(self.weights[i])
                self.weights[i][:, upper], self.weights[i][:, lower] = share, 1 - share

        # Three bones more: one hanging from each palm, and the page.
        self.weights = [np.pad(w, ((0, 0), (0, 3))) for w in self.weights]
        for i, q in enumerate(self.b.joined):
            extra = {"hung:R": -3, "hung:L": -2, "page": -1}.get(q["slot"])
            if extra:
                self.weights[i][:] = 0
                self.weights[i][:, extra] = 1.0

    def turns(self, name, t):
        return self.plan(self, t % 1.0)

    def bones(self, name, t):
        m, ours = super().bones(name, t)
        hung = []
        for side in "RL":
            a, b = (math.radians(self.swing * math.sin(2 * math.pi * self.swings * t + late)) for late in (0, 1.1))
            r = V([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
            r = r @ V([[1, 0, 0], [0, math.cos(b * .5), -math.sin(b * .5)], [0, math.sin(b * .5), math.cos(b * .5)]])
            rest, hand = self.b.j["palm" + side], ours[INDEX["hand" + side]]
            one = np.eye(4)
            one[:3, :3], one[:3, 3] = r, hand[:3, :3] @ rest + hand[:3, 3] - r @ rest
            hung.append(one)
        page, fold = np.eye(4), self.b.j.get("fold", V([0.0, 0, 0]))
        page[:3, :3] = spin(math.radians(self.page))
        page[:3, 3] = fold - page[:3, :3] @ fold
        return np.concatenate([m, V(hung), [m[self.rig.names.index("LeftHand")] @ page]]), ours

    def place(self, m, bone):
        i = self.rig.names.index(bone)
        return m[i, :3, :3] @ self.rig.joint[bone] + m[i, :3, 3]

    def palm(self, out, hips, side):
        m = self.rig.ours(self.rig.pose(out, hips))[INDEX["hand" + side]]
        return m[:3, :3] @ self.b.j["palm" + side] + m[:3, 3]

    def reach(self, out, hips, side, goal, pole, point, give=25.0, roll=170.0, tip=0.0):
        """Puts a palm at goal, with the elbow towards pole, and points what the hand holds along point. The hand
        then tips around it by tip degrees: under something flat, its fingers sink."""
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
            if tip:
                x, y, z = -out[names.index(hand)][:, 1]                  # along what it holds
                k, angle = V([[0, -z, y], [z, 0, -x], [-y, x, 0]]), math.radians(tip)
                for bone in (hand, long_ + "FingerBase", long_ + "HandFinger1", side + "Thumb"):
                    out[names.index(bone)] = (np.eye(3) + math.sin(angle) * k + (1 - math.cos(angle)) * k @ k) @ out[names.index(bone)]
            offset = self.palm(out, hips, side) - self.place(self.rig.pose(out, hips), hand)
        return out

    def feet(self, out, hips, places):
        """Stands both feet on the ground and keeps them there while the hips move over them. places gives for
        each side how far the foot is moved and how many degrees it turns."""
        calm, at = self.calm(0)
        stand, names, joint = self.rig.pose(calm, at), self.rig.names, self.rig.joint
        out = out.copy()
        for side, (move, turn) in places.items():
            goal, out_ = self.place(stand, side + "Foot") + V(move, float), spin(math.radians(turn))
            up, low, foot = side + "UpLeg", side + "Leg", side + "Foot"
            root = self.place(self.rig.pose(out, hips), up)
            mid, end = bend(root, goal, np.linalg.norm(joint[low] - joint[up]), np.linalg.norm(joint[foot] - joint[low]), out_ @ V([0, -1.0, 0]))
            for bone, child, a_, b in ((up, low, root, mid), (low, foot, mid, end)):
                i = names.index(bone)
                out[i] = align(out_ @ calm[i] @ (joint[child] - joint[bone]), b - a_) @ out_ @ calm[i]
            for bone in (foot, side + "ToeBase"):
                out[names.index(bone)] = out_ @ calm[names.index(bone)]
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


# Lucy reads: her right hand runs down the open book on her left, turns the page, and she looks up.
PAGE = [(0, 0), (.10, 0), (.36, 1), (.40, 1), (.60, 0), (1, 0)]
TURN = [(0, 0), (.41, 0), (.54, 1), (.57, 1), (.72, 0), (1, 0)]


def lucy(a, t):
    out, hips = a.calm(0)
    out, side, air = a.alive(out, t)
    down, turn = along(PAGE, t), along(TURN, t)
    over = along([(0, 0), (.41, 0), (.54, 1), (1, 1)], t)                      # the page: once over, it lies there until the loop starts again
    a.page = 165.0 * over
    reads = along([(0, 0), (.08, 1), (.60, 1), (.74, 0), (1, 0)], t)
    a.lean(out, "Neck1", 5.0 * reads)
    a.lean(out, "Head", 12.0 * reads - 3.0 * (1 - reads))
    hips = hips + [side * .9, 0, -.006 - .010 * air]
    out = a.feet(out, hips, {"Left": ((.004, -.030, 0), 12), "Right": ((-.008, .010, 0), -14)})
    left = V([.062 + side * .7, -.198, .730 + .012 * air])
    right = left + V([-.085, -.050, .050]) + V([.030, .050, -.006]) * down + V([.090, -.010, .010]) * turn + V([0, 0, .060]) * math.sin(math.pi * turn)
    rests = 1 - along([(0, 0), (.08, 1), (.62, 1), (.76, 0), (1, 0)], t)
    right = right + V([-.030, .010, -.055]) * rests
    out = a.reach(out, hips, "L", left, (.6, .6, -.9), (.92, -.34, .12), 30, tip=26)
    out = a.reach(out, hips, "R", right, (-.7, .7, -.7), (-.30, -.20, .95), 30)
    return out, hips


# The Lorekeeper lifts his pendant before his eyes, lets it swing and lowers it again.
LIFT = [(0, 0), (.06, 0), (.30, 1), (.58, 1), (.86, 0), (1, 0)]


def lorekeeper(a, t):
    out, hips = a.calm(0)
    out, side, air = a.alive(out, t)
    lift = along(LIFT, t)
    a.lean(out, "Spine1", 3.0)
    a.lean(out, "Head", 5.0 - 5.0 * lift)
    hips = hips + [side * .8, 0, -.006 - .010 * air]
    out = a.feet(out, hips, {"Left": ((.014, -.030, 0), 14), "Right": ((-.018, .012, 0), -16)})
    right = V([-.150 + side * .7, -.250, .860]) + V([.020, -.035, .140]) * lift
    out = a.reach(out, hips, "R", right, (-.6, .5, -.9), (.55, -.35, .75), 30)
    left = V([.215 + side * .7, -.060 - .020 * lift, .560 + .018 * air])
    out = a.reach(out, hips, "L", left, (.8, .8, -.2), (.15, -.95, -.15), 20)
    return out, hips
