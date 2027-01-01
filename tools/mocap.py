"""Real human movement on a real human skeleton.

The movements are recordings from the Carnegie Mellon University motion capture database (art_sources/mocap,
converted to BVH by B. Hahne), free for research and commercial use. The skeleton and how the skin follows it
are MakeHuman's "cmu_mb" rig (public domain), which has the same bones under the same names.

Axes and units as in character_rig.py: x is the character's left, -y forward, z up, a man is about 1.15 tall.
"""
import json, math, os
import numpy as np
import human
from character_rig import BONES, INDEX, bend, unit, held_axis

V = np.array
HERE = os.path.dirname(os.path.abspath(__file__))
CLIPS = os.path.join(HERE, "..", "art_sources", "mocap")
TURN = V([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])         # from the recordings' axes (y up, z forward) to ours
STEP = .72                     # how far forward he comes on the selection screen, in tiles
# The paces he takes there: when each foot leaves the ground and lands, and from how far to how far.
PACES = {"Right": ((.07, .33, 0, .42), (.62, .82, .42, STEP)), "Left": ((.35, .61, 0, STEP),)}
# Our seventeen bones, which the clothes and the weapon go by, as bones of the recorded skeleton.
OURS = {"pelvis": "Hips", "spine": "Spine", "chest": "Spine1", "neck": "Neck1", "head": "Head"}
for _s, _side in (("L", "Left"), ("R", "Right")):
    OURS.update({"uarm" + _s: _side + "Arm", "farm" + _s: _side + "ForeArm", "hand" + _s: _side + "Hand",
                 "thigh" + _s: _side + "UpLeg", "shin" + _s: _side + "Leg", "foot" + _s: _side + "Foot"})
# Bones that are turned to lie as the recording's do: the limbs. The trunk, shoulders, head and feet keep the
# body's own posture and only take over how the recording moves them.
ALIGNED = {a + b: c + d for a, c in (("Left", "Left"), ("Right", "Right")) for b, d in
           (("Arm", "ForeArm"), ("ForeArm", "Hand"), ("UpLeg", "Leg"), ("Leg", "Foot"))}
_bvh, _rigs = {}, {}


def load(name):
    """A recording: the bones (name, parent, offset), and per picture each bone's turn and the hips' place."""
    if name in _bvh:
        return _bvh[name]
    words = open(os.path.join(CLIPS, name + ".bvh")).read().split()
    bones, stack, channels, i = [], [], [], 0
    while words[i] != "MOTION":
        w = words[i]
        if w in ("ROOT", "JOINT"):
            bones.append([words[i + 1], stack[-1] if stack else -1, None])
            last = len(bones) - 1
            i += 2
        elif w == "End":
            bones.append([bones[stack[-1]][0] + "_end", stack[-1], None])
            last = len(bones) - 1
            i += 2
        elif w == "{":
            stack.append(last)
            i += 1
        elif w == "}":
            stack.pop()
            i += 1
        elif w == "OFFSET":
            bones[stack[-1]][2] = TURN @ V([float(a) for a in words[i + 1:i + 4]])
            i += 4
        elif w == "CHANNELS":
            n = int(words[i + 1])
            channels += [(stack[-1], c) for c in words[i + 2:i + 2 + n]]
            i += 2 + n
        else:
            i += 1
    count, step = int(words[i + 2]), float(words[i + 5])
    data = V(words[i + 6:i + 6 + count * len(channels)], float).reshape(count, len(channels))
    turns = np.tile(np.eye(3), (count, len(bones), 1, 1))
    hips = np.zeros((count, 3))
    for k, (b, c) in enumerate(channels):
        axis = "XYZ".index(c[0])
        if c.endswith("position"):
            hips[:, axis] = data[:, k]
            continue
        a = np.radians(data[:, k])
        m = np.tile(np.eye(3), (count, 1, 1))
        u, v = (axis + 1) % 3, (axis + 2) % 3
        m[:, u, u], m[:, v, v] = np.cos(a), np.cos(a)
        m[:, v, u], m[:, u, v] = np.sin(a), -np.sin(a)
        turns[:, b] = turns[:, b] @ m
    world = turns.copy()
    for b, (_, parent, _) in enumerate(bones):
        if parent >= 0:
            world[:, b] = world[:, parent] @ turns[:, b]
    world = TURN @ world @ TURN.T
    _bvh[name] = dict(names=[b[0] for b in bones], parent=[b[1] for b in bones], offset=V([b[2] for b in bones]),
                      turn=world, hips=hips @ TURN.T, step=step, count=count)
    return _bvh[name]


class Rig:
    """The recorded skeleton fitted into one body, and how that body's skin follows it."""

    def __init__(self, shapes, height, j):
        v, _, f, _, g = human.base()
        p = v + sum(a * human.target(n) for n, a in shapes.items())
        p = np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1)
        skin = np.unique(f[g == "body"])
        low, high = p[skin, 2].min(), p[skin, 2].max()
        p = (p - [0, 0, low]) * (height / (high - low))
        cube = lambda n: p[np.unique(f[g == n])].mean(0)
        p[:, 1] -= cube("joint-pelvis")[1]
        folder = os.path.join(human.DATA, "rigs", "standard")
        rig = json.load(open(os.path.join(folder, "rig.cmu_mb.json")))
        rig = rig.get("bones", rig)
        names, todo = [], list(rig)
        while todo:
            n = todo.pop(0)
            if rig[n]["parent"] and rig[n]["parent"] not in names:
                todo.append(n)
            else:
                names.append(n)
        self.names, self.parent = names, [names.index(rig[n]["parent"]) if rig[n]["parent"] else -1 for n in names]

        def at(where):
            if where["strategy"] == "CUBE":
                return cube(where["cube_name"])
            return p[where["vertex_indices"]].mean(0) if "vertex_indices" in where else V(where["default_position"])
        self.head = V([at(rig[n]["head"]) for n in names])
        for s, side in (("L", "Left"), ("R", "Right")):        # the arms hang as human.body left them
            for bone, joint in (("Arm", "shoulder"), ("ForeArm", "elbow"), ("Hand", "wrist")):
                self.head[names.index(side + bone)] = j[joint + s]
            for extra in ("FingerBase", "HandFinger1"):
                if side + extra in names:
                    self.head[names.index(side + extra)] = j["palm" + s]
            self.head[names.index(("L" if s == "L" else "R") + "Thumb")] = j["palm" + s]
        w = json.load(open(os.path.join(folder, "weights.cmu_mb.json")))["weights"]
        self.w = np.zeros((len(v), len(names)))
        for bone, pairs in w.items():
            for i, x in pairs:
                self.w[int(i), names.index(bone)] += x
        self.w /= np.maximum(self.w.sum(1, keepdims=True), 1e-9)
        self.joint = {n: self.head[i] for i, n in enumerate(names)}

    def pose(self, turns, root):
        """One 4 x 4 matrix per bone, from how far each has turned from rest and where the hips are."""
        m = np.tile(np.eye(4), (len(self.names), 1, 1))
        placed = np.zeros((len(self.names), 3))
        for i, parent in enumerate(self.parent):
            placed[i] = root if parent < 0 else placed[parent] + turns[parent] @ (self.head[i] - self.head[parent])
            m[i, :3, :3], m[i, :3, 3] = turns[i], placed[i] - turns[i] @ self.head[i]
        return m

    def ours(self, m):
        return np.stack([m[self.names.index(OURS[b])] for b in BONES])


def align(a, b):
    """The smallest turn that takes direction a to direction b."""
    a, b = unit(a), unit(b)
    v, c = np.cross(a, b), a @ b
    k = V([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / max(1 + c, 1e-6)


def retarget(rig, name):
    """The turns of the rig's bones in every picture of a recording, and where its hips are, in our units."""
    r = load(name)
    src = r["names"]
    fit = {}
    for n in rig.names:
        if n in ALIGNED and ALIGNED[n] in rig.names:
            fit[n] = align(rig.joint[ALIGNED[n]] - rig.joint[n], r["offset"][src.index(ALIGNED[n])])
    for side in ("Left", "Right"):
        for extra in ("Hand", "FingerBase", "HandFinger1"):
            fit[side + extra] = fit[side + "ForeArm"]
        fit[side[0] + "Thumb"] = fit[side + "ForeArm"]
    fingers = {"LeftHandFinger1": "LeftHandIndex1", "RightHandFinger1": "RightHandIndex1"}
    turns = np.stack([r["turn"][:, src.index(n if n in src else fingers.get(n, n))] @ fit.get(n, np.eye(3)) for n in rig.names], 1)
    # The wrists and fingers of these recordings are guesswork: the hand stays in line with the forearm, half turned.
    for side in ("Left", "Right"):
        fore = turns[:, rig.names.index(side + "ForeArm")]
        for n in (side + "Hand", side + "FingerBase", side + "HandFinger1", side[0] + "Thumb"):
            turns[:, rig.names.index(n)] = fore
    leg = sum(np.linalg.norm(r["offset"][src.index("Left" + n)]) for n in ("Leg", "Foot"))
    mine = np.linalg.norm(rig.joint["LeftLeg"] - rig.joint["LeftUpLeg"]) + np.linalg.norm(rig.joint["LeftFoot"] - rig.joint["LeftLeg"])
    return turns, r["hips"] * (mine / leg), r["step"]


# ---------------------------------------------------------------- the movements the game needs

# The guard and the sword cut: which way the upper arm, the forearm and the blade point, as forward, right, up.
SWORD_GUARD = ((.08, .30, -.95), (.72, .12, -.66), (.85, .10, .15))
FREE_GUARD = ((.12, -.34, -.93), (.70, -.10, -.70))
SWORD_ARM = [(0, *SWORD_GUARD),
             (.22, (-.05, .80, -.30), (.10, .10, .99), (-.55, .10, .83)),
             (.42, (.75, .20, -.62), (.82, -.30, -.48), (.80, -.35, -.35)),
             (.64, (.40, .00, -.92), (.50, -.62, -.60), (.40, -.75, -.52)),
             (1.0, *SWORD_GUARD)]
FREE_ARM = [(0, *FREE_GUARD), (.22, (.45, -.35, -.82), (.92, .00, -.38)),
            (.48, (.00, -.48, -.88), (.55, -.30, -.78)), (1.0, *FREE_GUARD)]
# With both hands: the right upper arm and forearm, and where the head of the weapon points, through a cut.
LONG_ARM = [(0, (.15, .30, -.94), (.62, -.60, -.10), (.42, .68, .60)),
            (.22, (.30, .55, .30), (.05, -.50, .86), (-.60, .10, .79)),
            (.42, (.80, .12, -.58), (.72, -.55, -.42), (.85, -.20, -.45)),
            (.64, (.45, .08, -.89), (.45, -.70, -.55), (.55, -.62, -.56)),
            (1.0, (.15, .30, -.94), (.62, -.60, -.10), (.42, .68, .60))]
BETWEEN = .17                                             # how far apart the two hands are on the shaft
STAND_BLADE = (-.10, -.85, .15)                            # where the blade wants to point on guard
# Over the cut: how far the shoulders turn (below 0 the right one goes back), how far the trunk bows, how far the
# hips go forward and sink, and how far the rear heel lifts.
TWIST = [(0, 0), (.22, -18), (.42, 16), (.62, 18), (1, 0)]
LEAN = [(0, 0), (.22, -2), (.42, 8), (.62, 8), (1, 0)]
SHIFT = [(0, 0), (.22, -.025), (.42, .06), (.62, .055), (1, 0)]
SINK = [(0, 0), (.22, .0), (.42, .022), (.62, .02), (1, 0)]
HEEL = [(0, 0), (.22, 0), (.42, .8), (.62, .8), (1, 0)]

# Which part of which recording each movement is: clip, first and last picture (120 a second), whether it
# goes round and round, and how many seconds it takes in the game.
MOVES = {
    "stand": ("77_02", 120, 600, True, 4.0),
    "walk": ("07_01", 121, 250, True, 1.07),
    "run": ("09_01", 3, 91, True, .70),
    "attack": (None, 0, 0, False, .85)
}


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def nearest_turns(m):
    u, _, vt = np.linalg.svd(m)
    return u @ vt


class Movement:
    """One stretch of a recording, turned to face forward, staying on the spot with its feet on the ground."""

    def __init__(self, rig, move):
        clip, first, last, self.loop, self.seconds = MOVES[move]
        turns, hips, _ = retarget(rig, clip)
        names = rig.names
        travel = hips[last] - hips[first]
        if np.linalg.norm(travel[:2]) > .2:              # walking or running: the way it goes is forward
            way = travel[:2]
        else:
            t = turns[first, names.index("Hips")]
            way = (t @ V([0, -1.0, 0]))[:2]
        way = unit(np.r_[way, 0])
        round_ = V([[-way[1], way[0], 0], [-way[0], -way[1], 0], [0, 0, 1.0]])      # takes `way` to -y
        turns = round_ @ turns
        hips = hips @ round_.T
        count = len(turns)
        k = (np.arange(count) - first) / (last - first)
        if self.loop:                                    # take out the travelling, keep the bob and sway
            drift = (hips[last] - hips[first]) * [1, 1, 0]
            hips = hips - k[:, None] * drift
        hips = hips.copy()
        hips[:, :2] += rig.joint["Hips"][:2] - hips[first:last + 1, :2].mean(0)
        low = np.inf
        for f in range(first, last + 1, 3):
            m = rig.pose(turns[f], hips[f])
            for n in ("LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase"):
                i = names.index(n)
                low = min(low, (m[i, :3, :3] @ rig.joint[n] + m[i, :3, 3])[2] - rig.joint[n][2])
        hips[:, 2] -= low
        self.turns, self.hips, self.first, self.last = turns, hips, first, last

    def at(self, t):
        """Turns and place of the hips at t, 0 to 1 through the movement."""
        length = self.last - self.first
        t = t % 1.0 if self.loop else min(max(t, 0.0), 1.0)

        def frame(x):
            x = min(max(x, 0.0), len(self.turns) - 1.001)
            i, f = int(x), x - int(x)
            return self.turns[i] * (1 - f) + self.turns[i + 1] * f, self.hips[i] * (1 - f) + self.hips[i + 1] * f
        turns, hips = frame(self.first + t * length)
        blend = .18
        if self.loop and t > 1 - blend and self.first >= blend * length:      # join the end to the beginning
            w = smooth((t - (1 - blend)) / blend)
            other, place = frame(self.first + (t - 1) * length)
            turns, hips = turns * (1 - w) + other * w, hips * (1 - w) + place * w
        return nearest_turns(turns), hips


def spin(a):
    """A turn to the left by a."""
    return V([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])


def tipped(degrees):
    """A foot with its heel raised."""
    a = math.radians(degrees)
    return V([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


class Actor:
    """A dressed body that plays the recordings. build(coarse) gives its Builder and the body's shapes."""

    def __init__(self, shapes, height, build, coarse=1.0):
        from scipy.spatial import cKDTree
        self.b = build(coarse)
        self.rig = Rig(shapes, height, self.b.j)
        d_p, used = self.b.body_points, self.b.body_used
        tree, w = cKDTree(d_p), self.rig.w[used]
        self.weights = []
        for q in self.b.joined:                          # everything follows the skin nearest to it
            far, near = tree.query(q["p"], k=6)
            share = 1 / (far + 1e-4) ** 3
            share /= share.sum(1, keepdims=True)
            own = np.einsum("nk,nkb->nb", share, w[near])
            self.weights.append(own)
        self.moves, self.cloth, self._plane = {}, {}, {}
        self.veer = 0.0                                              # how far the selection screen turns him during his step
        self._stood = {}
        self.look = None

    def move(self, name):
        if name not in self.moves:
            self.moves[name] = Movement(self.rig, name)
        return self.moves[name]

    def set_arm(self, turns, side, source):
        """Takes an arm, as it is relative to the chest, from another picture's turns."""
        chest = self.rig.names.index("Spine1")
        over = turns[chest] @ source[chest].T
        long_ = "Right" if side == "R" else "Left"
        for n in (long_ + "Shoulder", long_ + "Arm", long_ + "ForeArm", long_ + "Hand", long_ + "FingerBase", long_ + "HandFinger1", side + "Thumb"):
            turns[self.rig.names.index(n)] = over @ source[self.rig.names.index(n)]

    def calm(self, t):
        """Standing still and breathing. A recorded person shifts about far too much to stand in a game."""
        out, hips = self.move("stand").at(.35)
        out = self.chin(out, 34)                        # the one who was recorded looked at the floor
        air = (1 - math.cos(2 * math.pi * t)) / 2
        for bone, degrees in (("Spine", -.4), ("Spine1", -.9), ("Neck1", .6), ("Head", .5)):
            self.lean(out, bone, degrees * air)
        return out, hips + [0, 0, .0015 * air]

    def lean(self, out, bone, degrees):
        a = math.radians(degrees)
        r = V([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
        i = self.rig.names.index(bone)
        out[i] = r @ out[i]

    def turns(self, name, t):
        """The bones' turns and the hips' place in a movement of the game or of the selection screen."""
        kind = name.replace("_two_handed", "")
        if kind == "stand":
            out, hips = self.ready(t)
            air = (1 - math.cos(2 * math.pi * t)) / 2
            out = self.wrist(out, unit(V(STAND_BLADE) + [0, 0, .35 * air]))
        elif kind in ("run", "walk"):
            out, hips = self.move(kind).at(t)
            out = self.wrist(out, {"run": (-.20, -.82, .53), "walk": (-.12, -.92, -.35)}[kind])
        elif kind == "attack":
            out, hips = self.strike(t)
        else:
            out, hips = self.campfire(name, t)
        if name.endswith("_two_handed"):
            out = self.two_hands(kind, t, out, hips)
        return out, hips

    def wrist(self, out, want, limit=20.0, roll=60.0, side="Right"):
        """Points what a hand holds towards `want` as far as an arm naturally can: the forearm rolls,
        and the wrist gives no more than `limit` degrees. The rest of the way it simply doesn't go."""
        names = self.rig.names
        fore = names.index(side + "ForeArm")
        out = out.copy()
        axis = unit(out[fore] @ (self.rig.joint[side + "Hand"] - self.rig.joint[side + "ForeArm"]))
        flat = lambda v: v - axis * float(v @ axis)
        blade, goal = flat(out[fore] @ V([0, -1.0, 0])), flat(unit(want))
        angle = math.atan2(float(np.cross(blade, goal) @ axis), float(blade @ goal))
        angle = max(-math.radians(roll), min(math.radians(roll), angle)) * min(1.0, 2 * np.linalg.norm(goal))
        k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
        out[fore] = (np.eye(3) + math.sin(angle) * k + (1 - math.cos(angle)) * k @ k) @ out[fore]
        now = out[fore] @ V([0, -1.0, 0])
        off = math.degrees(math.acos(max(-1.0, min(1.0, float(now @ unit(want))))))
        share = min(1.0, limit / max(off, 1e-6))
        hand = align(now, unit(now * (1 - share) + unit(want) * share)) @ out[fore]
        for n in (side + "Hand", side + "FingerBase", side + "HandFinger1", side[0] + "Thumb"):
            out[names.index(n)] = hand
        return out

    def two_hands(self, kind, t, out, hips):
        """Both hands on a long shaft: the right one carries it in front of him, its head up past the right
        shoulder, and the left one takes hold further down, wherever that is."""
        busy = min(smooth(t / .18), smooth((1 - t) / .32)) if kind == "attack" else 0.0
        times = [k[0] for k in LONG_ARM]
        keys = [[float(np.interp(t if busy else 0.0, times, [k[1 + j][c] for k in LONG_ARM])) for c in range(3)] for j in range(3)]
        guard = LONG_ARM[0][1:]
        upper, lower, want = (V(g) * (1 - busy) + V(k) * busy for g, k in zip(guard, keys))
        if kind == "stand":                                  # the weapon rises with the breath
            lower = lower + [0, 0, .22 * (1 - math.cos(2 * math.pi * t)) / 2]
        out = self.arm(out, "Right", unit(upper), unit(lower), .8 if kind in ("run", "walk") else 1.0)
        out = self.wrist(out, unit((-want[1], -want[0], want[2])), 35.0, 90.0)
        names = self.rig.names
        i_arm, i_fore = names.index("LeftArm"), names.index("LeftForeArm")
        joint = self.rig.joint
        one = np.linalg.norm(joint["LeftForeArm"] - joint["LeftArm"])
        two = np.linalg.norm(joint["LeftHand"] - joint["LeftForeArm"])

        def palm(bones, hand):
            return bones[INDEX["hand" + hand]][:3, :3] @ self.b.j["palm" + hand] + bones[INDEX["hand" + hand]][:3, 3]
        bones = self.rig.ours(self.rig.pose(out, hips))
        along = unit(held_axis(bones))
        target = palm(bones, "R") - along * BETWEEN
        offset = V([0.0, 0, 0])
        for _ in range(4):
            m = self.rig.pose(out, hips)
            place = lambda n: m[names.index(n), :3, :3] @ joint[n] + m[names.index(n), :3, 3]
            root = place("LeftArm")
            mid, end = bend(root, target - offset, one, two, V([.8, .2, -.6]))
            for i, child, parent, a, b in ((i_arm, "LeftForeArm", "LeftArm", root, mid), (i_fore, "LeftHand", "LeftForeArm", mid, end)):
                out[i] = align(out[i] @ (joint[child] - joint[parent]), b - a) @ out[i]
            out = self.wrist(out, along, 45.0, 180.0, "Left")
            bones = self.rig.ours(self.rig.pose(out, hips))
            m = self.rig.pose(out, hips)
            offset = palm(bones, "L") - (m[names.index("LeftHand"), :3, :3] @ joint["LeftHand"] + m[names.index("LeftHand"), :3, 3])
        return out

    def arm(self, out, long_, upper, lower, how_much=1.0):
        """Points an upper arm and forearm, each given as forward, right, up. The wrist stays straight."""
        names = self.rig.names
        out = out.copy()
        for bone, child, way in ((long_ + "Arm", long_ + "ForeArm", upper), (long_ + "ForeArm", long_ + "Hand", lower)):
            i = names.index(bone)
            now = unit(out[i] @ (self.rig.joint[child] - self.rig.joint[bone]))
            goal = unit((-way[1], -way[0], way[2]))
            out[i] = align(now, unit(now * (1 - how_much) + goal * how_much)) @ out[i]
        fore = out[names.index(long_ + "ForeArm")]
        for n in (long_ + "Hand", long_ + "FingerBase", long_ + "HandFinger1", long_[0] + "Thumb"):
            i = names.index(n)
            out[i] = nearest_turns((out[i] * (1 - how_much) + fore * how_much)[None])[0]
        return out

    def stance(self, out, hips, forward=0.0, drop=0.0, heel=0.0):
        """Sets a fighter's feet: the left one ahead, the right one behind and turned out, knees bent. The feet
        stay put while the hips move `forward` and down over them. `heel` lifts the rear heel."""
        calm, place = self.calm(0)
        stand = self.rig.pose(calm, place)
        names = self.rig.names
        at = lambda m, n: m[names.index(n), :3, :3] @ self.rig.joint[n] + m[names.index(n), :3, 3]
        out, hips = out.copy(), hips + [0, -forward, -(.035 + drop)]
        for side, move, turn, lift in (("Left", (.02, -.085, 0), 8, 0.0), ("Right", (-.025, .065, 0), -35, heel)):
            goal = at(stand, side + "Foot") + move + V([0, 0, .025 * lift])
            a = math.radians(turn)
            spin = V([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])
            m = self.rig.pose(out, hips)
            root = at(m, side + "UpLeg")
            one = np.linalg.norm(self.rig.joint[side + "Leg"] - self.rig.joint[side + "UpLeg"])
            two = np.linalg.norm(self.rig.joint[side + "Foot"] - self.rig.joint[side + "Leg"])
            mid, end = bend(root, goal, one, two, spin @ V([0, -1.0, 0]))
            for bone, child, a_, b in ((side + "UpLeg", side + "Leg", root, mid), (side + "Leg", side + "Foot", mid, end)):
                i = names.index(bone)
                now = spin @ calm[i] @ (self.rig.joint[child] - self.rig.joint[bone])
                out[i] = align(now, b - a_) @ spin @ calm[i]
            tip = math.radians(28 * lift)
            r = V([[1, 0, 0], [0, math.cos(tip), -math.sin(tip)], [0, math.sin(tip), math.cos(tip)]])
            for bone in (side + "Foot", side + "ToeBase"):
                out[names.index(bone)] = spin @ r @ calm[names.index(bone)]
        return out, hips

    def alive(self, out, t):
        """What makes standing still look alive, over one slow loop that starts and ends at nothing: a deep
        breath, the weight going over to one leg and then the other, and the head looking after it. Returns
        the turns, how far the hips go to the side, and how full the chest is."""
        air = (1 - math.cos(2 * math.pi * t)) / 2
        over = math.sin(2 * math.pi * t)
        out = out.copy()
        names = self.rig.names

        def turn(bone, axis, degrees):
            a = math.radians(degrees)
            c, n = math.cos(a), math.sin(a)
            r = V([[c, 0, n], [0, 1, 0], [-n, 0, c]]) if axis == "y" else V([[c, -n, 0], [n, c, 0], [0, 0, 1.0]])
            i = names.index(bone)
            out[i] = r @ out[i]
        self.lean(out, "Spine", -1.2 * air)
        self.lean(out, "Spine1", -4.0 * air)
        self.lean(out, "Neck1", 1.5 * air)
        self.lean(out, "Head", 2.5 * air)
        for bone in ("Spine", "Spine1", "LeftShoulder", "RightShoulder"):
            turn(bone, "y", -2.5 * over)                    # the shoulders stay level as the hips go over
        turn("Neck1", "z", 7.0 * over)
        turn("Head", "z", 15.0 * over)
        return out, .030 * over, air

    def ready(self, t, forward=0.0, drop=0.0, heel=0.0):
        """On guard and breathing: how a fighter stands in the game."""
        out, hips = self.calm(0)
        out, side, air = self.alive(out, t)
        swell = lambda way, by: unit(V(way) + V(by) * air)
        out = self.arm(out, "Right", swell(SWORD_GUARD[0], (0, .12, 0)), swell(SWORD_GUARD[1], (0, 0, .24)))
        out = self.arm(out, "Left", swell(FREE_GUARD[0], (0, -.13, 0)), swell(FREE_GUARD[1], (.05, 0, .17)))
        return self.stance(out, hips + [side, 0, 0], forward, drop + .030 * air, heel)

    def strike(self, t):
        """A short cut from the guard: up beside the shoulder, down and across, and back. The feet stay where
        they are; the knees, hips and shoulders give it its weight. It hits at 0.4, and it is small enough to
        read as a cut and not a dance when it comes three times a second."""
        along = lambda keys: float(np.interp(t, *zip(*keys)))
        out, hips = self.ready(0, along(SHIFT), along(SINK), along(HEEL))
        names = self.rig.names
        turn, lean = along(TWIST), along(LEAN)
        for n, share, nod in (("Spine", .4, .5), ("Spine1", 1.0, 1.0), ("Neck1", .4, .4), ("Head", .1, .2), ("LeftShoulder", 1.0, 1.0), ("RightShoulder", 1.0, 1.0)):
            i = names.index(n)
            c, d = math.radians(turn * share), math.radians(lean * nod)
            part = V([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1.0]])
            tip = V([[1, 0, 0], [0, math.cos(d), -math.sin(d)], [0, math.sin(d), math.cos(d)]])
            out[i] = part @ tip @ out[i]
        busy = min(smooth(t / .18), smooth((1 - t) / .32))        # how much the arms belong to the cut
        for long_, keys in (("Right", SWORD_ARM), ("Left", FREE_ARM)):
            times = [k[0] for k in keys]
            way = lambda j: [float(np.interp(t, times, [k[1 + j][c] for k in keys])) for c in range(3)]
            out = self.arm(out, long_, way(0), way(1), busy)
        times = [k[0] for k in SWORD_ARM]
        blade = [float(np.interp(t, times, [k[3][c] for k in SWORD_ARM])) for c in range(3)]
        blade = unit((-blade[1], -blade[0], blade[2]))
        rest = unit(STAND_BLADE)
        return self.wrist(out, unit(rest * (1 - busy) + blade * busy), 20 + 10 * busy), hips

    def flat(self, name, t):
        """Which way the flat of a blade in the right hand faces. Sideways, so that an edge is down and one up;
        through a cut it turns in the fist so that the edge leads, which moves no part of the arm."""
        along = unit(held_axis(self.bones(name, t)[1]))
        side = V([1.0, 0, 0])
        if name.replace("_two_handed", "") == "attack":
            times, normals = self.cut_path(name)
            w = smooth((t - .08) / .10) * smooth((.88 - t) / .22)
            own = V([np.interp(t, times, normals[:, i]) for i in range(3)])
            side = side * (1 - w) + own * w
        return unit(side - along * float(side @ along))

    def cut_path(self, name="attack"):
        """Through the strike, the way the flat must face for the edge to go first: at right angles both to
        the blade and to where its end is going. Where the end hardly moves, and
        after the blow, it keeps what it had."""
        if name not in self._plane:
            times = np.linspace(0, 1, 101)
            tips, ways = [], []
            for t in times:
                bones = self.bones(name, float(t))[1]
                palm = bones[INDEX["handR"]][:3, :3] @ self.b.j["palmR"] + bones[INDEX["handR"]][:3, 3]
                ways.append(unit(held_axis(bones)))
                tips.append(palm + ways[-1] * (.6 if name.endswith("_two_handed") else .45))
            moving = np.gradient(V(tips), axis=0) / (times[1] - times[0])
            normals, last = [], V([1.0, 0, 0])
            for t, along, v in zip(times, ways, moving):
                n = np.cross(along, v)
                speed = np.linalg.norm(n)
                if speed > 1e-6:
                    n = n / speed * (1 if n @ last >= 0 else -1)
                    w = smooth((speed - .6) / 2.0) if t <= .42 else 0.0   # no turning after the blow
                    last = unit(last * (1 - w) + n * w)
                normals.append(last)
            normals = V(normals)
            soft = np.exp(-.5 * (np.arange(-5, 6) / 2.0) ** 2)
            padded = np.pad(normals, ((5, 5), (0, 0)), mode="edge")
            normals = V([np.convolve(padded[:, i], soft / soft.sum(), "valid") for i in range(3)]).T
            self._plane[name] = times, normals
        return self._plane[name]

    def chin(self, out, degrees):
        a = math.radians(-degrees)
        r = V([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
        out = out.copy()
        for n, share in (("Neck1", .5), ("Head", 1.0)):
            i = self.rig.names.index(n)
            out[i] = align(V([0, 0, 1.0]), V([0, 0, 1.0]) * (1 - share) + r @ V([0, 0, 1.0]) * share) @ out[i]
        return out

    def holding(self, out, lift=0.0):
        """Raises the right forearm and stands what it holds upright. lift takes it a little off the ground."""
        names = self.rig.names
        arm, fore = names.index("RightArm"), names.index("RightForeArm")
        upper = unit(out[arm] @ (self.rig.joint["RightForeArm"] - self.rig.joint["RightArm"]))
        low = unit(out[fore] @ (self.rig.joint["RightHand"] - self.rig.joint["RightForeArm"]))
        up, ahead = self.grasp
        first = align(upper, up)
        out[arm] = first @ out[arm]
        out[fore] = align(first @ low, unit(V(ahead) + [0, 0, .35 * lift])) @ first @ out[fore]
        hand = out[fore]
        hand = align(hand @ V([0, -1.0, 0]), (-.06, -.06, 1.0)) @ hand
        for n in ("RightHand", "RightFingerBase", "RightHandFinger1", "RThumb"):
            out[names.index(n)] = hand
        return out

    grasp = ((-.34, -.10, -.93), (-.22, -.90, .12))          # the upper arm and forearm that hold it at rest

    def campfire(self, name, t):
        if name in ("idle", "hold"):
            out, hips = self.calm(0)
            out, side, air = self.alive(out, t)
            if name == "hold":
                out = self.proud(out)
            swell = lambda i: align((0, 0, -1.0), unit((.10 * air, 0, -1.0))) @ out[i]
            for n in ("LeftArm", "LeftForeArm", "LeftHand", "LeftFingerBase", "LeftHandFinger1", "LThumb"):
                out[self.rig.names.index(n)] = swell(self.rig.names.index(n))
            hips = hips + [side * .8, 0, -.004 - .018 * air]
            out = self.gaze(self.holding(out), 5 * math.sin(2 * math.pi * t) if name == "idle" else 0.0)
            out = self.planted(out, hips, 0.0, 0.0)
            return self.keep_grip(out, hips, self.stood(name == "hold")[0], self.stood()[1]), hips
        return self.stride(t)

    def stood(self, proud=False):
        """Where his right wrist is, and how that hand is turned, while what he holds stands on the ground. Always
        equally high, so the hand keeps its place on the shaft."""
        if proud not in self._stood:
            out, hips = self.calm(0)
            out = self.holding(self.proud(out) if proud else out)
            names = self.rig.names
            m = self.rig.pose(out, hips - [0, 0, .004])
            i = names.index("RightHand")
            wrist = m[i, :3, :3] @ self.rig.joint["RightHand"] + m[i, :3, 3]
            if proud:
                wrist[2] = self.stood()[0][2]
            self._stood[proud] = wrist, out[i]
        return self._stood[proud]

    def keep_grip(self, out, hips, wrist, hand):
        """Bends the right arm so that the hand is exactly there: the body moves, and the hand stays on the shaft."""
        names, joint, out = self.rig.names, self.rig.joint, out.copy()
        m = self.rig.pose(out, hips)
        at = lambda n: m[names.index(n), :3, :3] @ joint[n] + m[names.index(n), :3, 3]
        root, elbow = at("RightArm"), at("RightForeArm")
        one, two = np.linalg.norm(joint["RightForeArm"] - joint["RightArm"]), np.linalg.norm(joint["RightHand"] - joint["RightForeArm"])
        mid, end = bend(root, wrist, one, two, unit(elbow - (root + at("RightHand")) / 2))
        for bone, child, a, b in (("RightArm", "RightForeArm", root, mid), ("RightForeArm", "RightHand", mid, end)):
            i = names.index(bone)
            out[i] = align(unit(out[i] @ (joint[child] - joint[bone])), unit(b - a)) @ out[i]
        for n in ("RightHand", "RightFingerBase", "RightHandFinger1", "RThumb"):
            out[names.index(n)] = hand
        return out

    def stride(self, t):
        """Chosen by the fire, he comes forward as a warrior does: three long, heavy paces, his weight landing
        with each, the shoulders rolling against the legs, and then he draws himself up."""
        start, place = self.calm(0)
        walking = min(smooth(t / .10), smooth((.98 - t) / .16))
        rest = smooth((t - .68) / .32)
        right, left = self.foot(PACES["Right"], t)[0], self.foot(PACES["Left"], t)[0]
        gone = (right + left) / 2                                    # the body goes where the feet take it
        out = start.copy()
        names = self.rig.names
        lead = (right - left) / .42                                  # above 0 the right foot is ahead
        for bone, share in (("Spine", .4), ("Spine1", 1.0), ("LeftShoulder", 1.0), ("RightShoulder", 1.0)):
            a = math.radians(-9 * lead * share * walking)
            i = names.index(bone)
            out[i] = V([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]]) @ out[i]
        for bone, degrees in (("Spine", 3.0), ("Spine1", 4.0)):
            self.lean(out, bone, degrees * walking)
        swing = .45 * max(-1.0, min(1.0, lead)) * walking            # the free arm goes forward with the left leg... against it
        out = self.arm(out, "Left", unit((.05 + .6 * swing, -.28, -.95)), unit((.45 + swing, -.10, -.80)), walking)
        held = self.holding(out.copy(), lift=.5 * walking)
        grand = self.holding(self.proud(start.copy()))
        out = nearest_turns(held * (1 - rest) + grand * rest)
        # The selection screen carries him part of the way by itself.
        carried = STEP * self.way(t)
        thud = sum(math.exp(-((t - land) / .035) ** 2) for _, land, _, _ in PACES["Right"] + PACES["Left"])
        hips = place + spin(-self.veer * self.way(t)) @ [0, -(gone - carried), 0] - [0, 0, .004 + .040 * walking + .022 * thud * walking]
        out = self.planted(self.gaze(out), hips, t, carried)
        # He lifts the axe, brings it along and sets it down when he stands. The hand never moves on the shaft.
        up = min(smooth(t / .07), smooth((.97 - t) / .15))
        (here, hand), (there, _) = self.stood(), self.stood(True)
        put = smooth((t - .55) / .27)
        ahead = V([0, -(gone - carried), 0])
        wrist = here * (1 - put) + there * put + spin(-self.veer * self.way(t)) @ ahead * .8
        wrist = wrist + [0, -.03 * up, up * (.030 - .010 * thud)]
        return self.keep_grip(out, hips, wrist, tipped(-4 * up) @ hand), hips

    @staticmethod
    def way(t):
        """How much of the path the selection screen has carried him along at t."""
        u = min(max(t / .62, 0.0), 1.0)
        return u * u * (3 - 2 * u)

    def foot(self, paces, t):
        """How far a foot has come at t, how high it is lifted, from 0 to 1, and how much of his turn it has made."""
        far, up, turned = 0.0, 0.0, 0.0
        for lift, land, start, end in paces:
            u = min(max((t - lift) / (land - lift), 0.0), 1.0)
            if u > 0:
                far = start + (end - start) * u * u * (3 - 2 * u)
                turned += (self.way(land) - turned) * u * u * (3 - 2 * u)
                up = math.sin(math.pi * u ** .8) if u < 1 else 0.0
        return far, up, turned

    def gaze(self, out, wander=0.0):
        """Turns his head to whoever is looking at him, level and a little lowered, so he looks from under
        his brows. `look` is the way to them, which the selection screen knows."""
        if self.look is None:
            return out
        a = math.radians(wander)
        ahead = unit(V([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]]) @ V(self.look))
        side = unit(np.cross(ahead, [0, 0, 1.0]))
        up = np.cross(side, ahead)
        head = np.stack([-side, -ahead, up], 1)                      # takes (x, -y, z) to left, ahead and up
        out = out.copy()
        names = self.rig.names
        chest = out[names.index("Spine1")]
        out[names.index("Head")] = head
        out[names.index("Neck1")] = nearest_turns(((chest + head) / 2)[None])[0]
        return out

    def planted(self, out, hips, t, carried):
        """Sets the legs so that each foot stays exactly where it stands, until it is lifted and put down
        again, as PACES says. A foot behind him peels off from the heel when the leg can't reach further."""
        calm, place = self.calm(0)
        body = self.veer * carried / STEP
        stand = self.rig.pose(calm, place)
        names = self.rig.names
        at = lambda m, n: m[names.index(n), :3, :3] @ self.rig.joint[n] + m[names.index(n), :3, 3]
        out = out.copy()
        for side in ("Right", "Left"):
            far, up, turned = self.foot(PACES[side], t)
            on_ground = lambda q: spin(-body) @ (spin(self.veer * turned) @ q - [0, far - carried, 0]) + [0, 0, .085 * up]
            ankle, ball = on_ground(at(stand, side + "Foot")), on_ground(at(stand, side + "ToeBase"))
            m = self.rig.pose(out, hips)
            root = at(m, side + "UpLeg")
            one = np.linalg.norm(self.rig.joint[side + "Leg"] - self.rig.joint[side + "UpLeg"])
            two = np.linalg.norm(self.rig.joint[side + "Foot"] - self.rig.joint[side + "Leg"])
            peel, across = 0.0, spin(self.veer * turned - body)
            while np.linalg.norm(root - (goal := ball + across @ tipped(peel) @ across.T @ (ankle - ball))) > .995 * (one + two) and peel < 45:
                peel += 1.0
            mid, end = bend(root, goal, one, two, V([0, -1.0, 0]))
            for bone, child, a, b in ((side + "UpLeg", side + "Leg", root, mid), (side + "Leg", side + "Foot", mid, end)):
                i = names.index(bone)
                now = out[i] @ (self.rig.joint[child] - self.rig.joint[bone])
                out[i] = align(now, b - a) @ out[i]
            for bone, tip in ((side + "Foot", 26 * up + peel), (side + "ToeBase", 26 * up)):     # the toes hang while it is in the air
                out[names.index(bone)] = across @ tipped(tip) @ calm[names.index(bone)]
        return out

    def travel(self):
        return STEP

    def proud(self, out):
        """Chest out, chin up, the free arm a little out from the side."""
        names = self.rig.names

        def lean(bone, degrees):
            a = math.radians(degrees)
            r = V([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
            out[names.index(bone)] = r @ out[names.index(bone)]
        for bone, degrees in (("Spine", -4), ("Spine1", -9), ("Neck1", -4), ("Head", -6)):
            lean(bone, degrees)
        arm, fore = names.index("LeftArm"), names.index("LeftForeArm")
        out_ = align((0, 0, -1.0), (.46, -.02, -.89))
        out[arm], out[fore] = out_ @ out[arm], out_ @ out[fore]
        for n in ("LeftHand", "LeftFingerBase", "LeftHandFinger1", "LThumb"):
            out[names.index(n)] = out[fore]
        return out

    def bones(self, name, t):
        turns, hips = self.turns(name, t)
        m = self.rig.pose(turns, hips)
        return m, self.rig.ours(m)

    def cloth_frames(self, name, frames):
        """The cloak and skirts through a movement, simulated."""
        key = (name, frames)
        if key in self.cloth:
            return self.cloth[key]
        sims = [c["sim"] for c in self.b.cloths]
        kind = name.replace("_two_handed", "")
        seconds = MOVES.get(kind, (0, 0, 0, 0, {"idle": 4.0, "hold": 4.0, "selected": 2.2}.get(name, 1)))[4]
        loop = name in ("idle", "hold") or (kind in MOVES and MOVES[kind][3])
        wind = V([0, {"run": .85, "walk": .25, "selected": .3}.get(kind, 0.0), 0])
        def air(t):                                       # a soft gust stirs the cloak while standing
            if kind not in ("stand", "idle", "hold"):
                return wind
            t %= 1.0
            return V([.16 * math.sin(2 * math.pi * t), .34 * (1 - math.cos(2 * math.pi * t)) / 2, 0])
        per = max(1, int(round(seconds * 90 / frames)))
        dt = seconds / (frames * per)
        for c in sims:
            c.start(self.bones(name, 0)[1])
            for _ in range(90):
                c.step(self.bones(name, 0)[1], 1 / 60, wind if kind != "selected" else (0, 0, 0))
        out = []
        for lap in range(3 if loop else 1):
            for i in range(frames):
                if lap == (2 if loop else 0):
                    out.append([c.shape().copy() for c in sims])
                for k in range(per):
                    bones = self.bones(name, (i + (k + 1) / per) / frames)[1]
                    for c in sims:
                        c.step(bones, dt, air((i + (k + 1) / per) / frames))
        if loop:                                         # hide what is left of the seam
            last = [c.shape().copy() for c in sims]
            out = [[g + (a - z) * (i / frames) for g, a, z in zip(out[i], out[0], last)] if i else out[0] for i in range(frames)]
        else:
            out.append([c.shape().copy() for c in sims])
            for i in range(len(out)):                    # the cloak settles again as the fighter straightens up
                w = smooth((i / (len(out) - 1) - .45) / .55) if kind == "attack" else 0.0
                out[i] = [g * (1 - w) + h * w for g, h in zip(out[i], out[0])]
        self.cloth[key] = out
        return out

    def meshes(self, name, t):
        """The posed meshes, and our seventeen bones, as characters.meshes gives them."""
        kind = name.replace("_two_handed", "")
        loop = name in ("idle", "hold") or (kind in MOVES and MOVES[kind][3])
        count = {"stand": 24, "idle": 24, "hold": 24, "selected": 40, "run": 24, "walk": 32, "attack": 30}[kind]
        frames = self.cloth_frames(name, count)
        x = (t % 1.0 if loop else min(max(t, 0), 1)) * (len(frames) if loop else len(frames) - 1)
        i = min(int(x), len(frames) - 1)
        j = (i + 1) % len(frames) if loop else min(i + 1, len(frames) - 1)
        grids = [g + (h - g) * (x - i) for g, h in zip(frames[i], frames[j])]
        m, ours = self.bones(name, t)
        out = []
        for q, w in zip([q for q in self.b.joined], self.weights):
            if q["show"] not in (None, "closedR", "closedL"):
                continue
            h = np.concatenate([q["p"], np.ones((len(q["p"]), 1))], 1)
            p = np.einsum("nb,bij,nj->ni", w, m[:, :3], h)
            out.append((p, q["p"], q["f"], q["mat"], q["paint"], q["tone"], q["smooth"]) + (() if q["uv"] is None else (q["uv"],)))
        for c, g in zip(self.b.cloths, grids):
            out.append((self.b.drape(c, g), c["rest"], c["f"], c["mat"], c["paint"], c["tone"], True))
        return out, ours
