"""Real human movement on a real human skeleton.

The movements are recordings from the Carnegie Mellon University motion capture database (art_sources/mocap,
converted to BVH by B. Hahne), free for research and commercial use. The skeleton and how the skin follows it
are MakeHuman's "cmu_mb" rig (public domain), which has the same bones under the same names.

Axes and units as in character_rig.py: x is the character's left, -y forward, z up, a man is about 1.15 tall.
"""
import json, math, os
import numpy as np
import human
from character_rig import BONES, INDEX, unit

V = np.array
HERE = os.path.dirname(os.path.abspath(__file__))
CLIPS = os.path.join(HERE, "..", "art_sources", "mocap")
TURN = V([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])         # from the recordings' axes (y up, z forward) to ours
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

# Which part of which recording each movement is: clip, first and last picture (120 a second), whether it
# goes round and round, and how many seconds it takes in the game.
MOVES = {
    "stand": ("77_02", 120, 600, True, 4.0),
    "walk": ("07_01", 121, 250, True, 1.07),
    "run": ("09_01", 3, 91, True, .70),
    "attack": ("79_01", 304, 424, False, .85),           # a wood cutter's chop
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
        self.moves, self.cloth = {}, {}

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

    def turns(self, name, t):
        """The bones' turns and the hips' place in a movement of the game or of the selection screen."""
        stand = self.move("stand")
        kind = name.replace("_two_handed", "")
        if kind in ("stand", "run", "walk"):
            out, hips = self.move(kind).at(t)
            if kind == "stand":
                out = self.chin(out, 34)                 # the one who was recorded looked at the floor
            if name in ("stand", "run", "walk"):
                out = self.carry(out, {"stand": (-.12, -.68, -.72), "run": (0, -.82, .57), "walk": (0, -.92, -.40)}[name])
        elif kind == "attack":
            out, hips = self.move("attack").at(t)
            if name == "attack":                         # one hand: the other arm hangs as when standing
                chest = self.rig.names.index("Spine1")
                self.set_arm(out, "L", stand.at(0)[0])
                out = self.cut(out, t)
                out = self.carry(out, (.30, -.80, -.55), smooth((t - .24) / .18))
                w = 1 - min(smooth(t / .12), smooth((1 - t) / .42))
                calm, place = stand.at(0)
                out, hips = nearest_turns(out * (1 - w) + calm * w), hips * (1 - w) + place * w
        else:
            out, hips = self.campfire(name, t)
        return out, hips

    def cut(self, out, t):
        """A wood cutter keeps both hands in front of the face. With one hand and a blade the arm goes back further
        and out to its own side, and the shoulders turn with it."""
        names = self.rig.names
        high = smooth(t / .2) * smooth((.42 - t) / .14)          # the wind-up
        through = smooth((t - .28) / .16) * smooth((.95 - t) / .3)

        def about(axis, degrees):
            x, y, z = unit(axis)
            k = V([[0, -z, y], [z, 0, -x], [-y, x, 0]])
            a = math.radians(degrees)
            return np.eye(3) + math.sin(a) * k + (1 - math.cos(a)) * k @ k
        out = out.copy()
        # Raised backwards and out: around the line across the shoulders, then around the forward line.
        lift = about((1, 0, 0), -38 * high) @ about((0, -1, 0), -30 * high)
        for n in ("RightShoulder", "RightArm", "RightForeArm", "RightHand", "RightFingerBase", "RightHandFinger1", "RThumb"):
            i = names.index(n)
            out[i] = (lift if n != "RightShoulder" else np.eye(3)) @ out[i]
        for n in names:
            if n.startswith(("Spine1", "Neck", "Right", "Left", "L", "R", "Head")) and not n.endswith(("UpLeg", "Leg", "Foot", "ToeBase", "HipJoint")) and n != "LowerBack":
                i = names.index(n)
                out[i] = (about((0, 0, 1), (-26 * high + 22 * through) * (.3 if n in ("Head", "Neck1") else 1.0))) @ out[i]
        return out

    def chin(self, out, degrees):
        a = math.radians(-degrees)
        r = V([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
        out = out.copy()
        for n, share in (("Neck1", .5), ("Head", 1.0)):
            i = self.rig.names.index(n)
            out[i] = align(V([0, 0, 1.0]), V([0, 0, 1.0]) * (1 - share) + r @ V([0, 0, 1.0]) * share) @ out[i]
        return out

    def carry(self, out, way, how_much=.8):
        """Turns the right wrist so that what it holds keeps pointing much the same way."""
        out = out.copy()
        hand = out[self.rig.names.index("RightHand")]
        now = hand @ V([0, -1.0, 0])
        hand = align(now, unit(now * (1 - how_much) + unit(way) * how_much)) @ hand
        for n in ("RightHand", "RightFingerBase", "RightHandFinger1", "RThumb"):
            out[self.rig.names.index(n)] = hand
        return out

    def holding(self, out):
        """Raises the right forearm and stands what it holds upright."""
        names = self.rig.names
        arm, fore = names.index("RightArm"), names.index("RightForeArm")
        upper = unit(out[arm] @ (self.rig.joint["RightForeArm"] - self.rig.joint["RightArm"]))
        low = unit(out[fore] @ (self.rig.joint["RightHand"] - self.rig.joint["RightForeArm"]))
        up, ahead = self.grasp
        first = align(upper, up)
        out[arm] = first @ out[arm]
        out[fore] = align(first @ low, ahead) @ first @ out[fore]
        hand = out[fore]
        hand = align(hand @ V([0, -1.0, 0]), (-.06, -.06, 1.0)) @ hand
        for n in ("RightHand", "RightFingerBase", "RightHandFinger1", "RThumb"):
            out[names.index(n)] = hand
        return out

    grasp = ((-.34, -.10, -.93), (-.22, -.90, .12))          # the upper arm and forearm that hold it at rest

    def campfire(self, name, t):
        stand, walk = self.move("stand"), self.move("walk")
        if name == "idle":
            out, hips = stand.at(t)
            return self.holding(self.chin(out, 30)), hips
        proud = lambda u: self.holding(self.proud(u))
        if name == "hold":
            out, hips = stand.at(t)
            return proud(self.chin(out, 30)), hips
        start, place = stand.at(0)
        step, at = walk.at(.05 + t * 1.55)               # one and a half paces on the spot
        w = min(smooth(t / .16), smooth((.80 - t) / .24))
        rest = smooth((t - .45) / .45)
        out, hips = stand.at(0)
        out = nearest_turns(out * (1 - w) + step * w)
        hips = place * (1 - w) + at * w
        held = self.holding(self.chin(out, 30))
        grand = self.holding(self.proud(self.chin(start, 30)))
        return nearest_turns(held * (1 - rest) + grand * rest), hips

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
        seconds = MOVES.get(kind, (0, 0, 0, 0, {"idle": 4.0, "hold": 4.0, "selected": 1.7}.get(name, 1)))[4]
        loop = name in ("idle", "hold") or (kind in MOVES and MOVES[kind][3])
        wind = V([0, {"run": .85, "walk": .25, "selected": .3}.get(kind, 0.0), 0])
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
                        c.step(bones, dt, wind)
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
