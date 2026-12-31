"""Real human movement on a real human skeleton.

The movements are recordings from the Carnegie Mellon University motion capture database (art_sources/mocap,
converted to BVH by B. Hahne), free for research and commercial use. The skeleton and how the skin follows it
are MakeHuman's "cmu_mb" rig (public domain), which has the same bones under the same names.

Axes and units as in character_rig.py: x is the character's left, -y forward, z up, a man is about 1.15 tall.
"""
import json, math, os
import numpy as np
import human
from character_rig import BONES, INDEX, bend, unit

V = np.array
HERE = os.path.dirname(os.path.abspath(__file__))
CLIPS = os.path.join(HERE, "..", "art_sources", "mocap")
TURN = V([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])         # from the recordings' axes (y up, z forward) to ours
PACE = (.02, 1.02)             # where in the walk cycle the paces of the selection screen start, and how many cycles
STEP = .50                     # how far forward he comes there, in tiles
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

# The sword cut: when, and which way the upper arm, the forearm and the blade point, as forward, right, up.
_GUARD = ((.22, .26, -.94), (.80, .06, -.60), (.80, .05, .30))
SWORD_ARM = [(0, *_GUARD),
             (.20, (-.20, .80, .45), (-.45, .10, .89), (-.80, .10, -.20)),
             (.30, (.00, .65, .76), (-.45, -.20, .87), (-.95, -.05, -.10)),
             (.40, (.85, .30, .42), (.96, -.05, .25), (.60, -.10, .79)),
             (.48, (.80, -.15, -.58), (.66, -.66, -.36), (.45, -.89, -.08)),
             (.66, (.45, -.20, -.87), (.30, -.82, -.49), (-.20, -.93, -.30)),
             (1.0, *_GUARD)]
_OPEN = ((.15, -.30, -.94), (.62, -.05, -.78))
FREE_ARM = [(0, *_OPEN), (.22, (.72, -.40, -.57), (.92, .25, .30)), (.34, (.60, -.55, -.58), (.90, .10, .25)),
            (.46, (-.30, -.66, -.69), (.45, -.45, -.77)), (.66, (-.35, -.62, -.70), (.40, -.40, -.82)), (1.0, *_OPEN)]
# How far the shoulders turn, in degrees: below 0 the right one goes back. And how far the trunk bows.
TWIST = [(0, 0), (.20, -34), (.30, -30), (.42, 18), (.52, 34), (.68, 28), (1, 0)]
LEAN = [(0, 0), (.25, -5), (.42, 8), (.60, 12), (1, 0)]

# Which part of which recording each movement is: clip, first and last picture (120 a second), whether it
# goes round and round, and how many seconds it takes in the game.
MOVES = {
    "stand": ("77_02", 120, 600, True, 4.0),
    "walk": ("07_01", 121, 250, True, 1.07),
    "run": ("09_01", 3, 91, True, .70),
    "attack": ("135_05", 496, 604, False, .85),          # a karate step with a sweep down (gedan barai)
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
        ways = {"stand": (-.12, -.68, -.72), "run": (0, -.82, .57), "walk": (0, -.92, -.40)}
        if kind == "stand":
            out, hips = self.calm(t)
            out = self.carry(out, ways["stand"])
        elif kind in ("run", "walk"):
            out, hips = self.move(kind).at(t)
            out = self.carry(out, ways[kind])
        elif kind == "attack":
            out, hips = self.strike(t)
        else:
            out, hips = self.campfire(name, t)
        return out, hips

    def strike(self, t):
        """The feet and hips of a recorded fighter's step, with a sword cut laid over it: the arm goes back over
        the shoulder, comes down and across, and the shoulders turn with it. It hits at 0.4."""
        out, hips = self.move("attack").at(t)
        out = out.copy()
        names = self.rig.names
        calm, place = self.calm(0)
        calm = self.carry(calm, (-.12, -.68, -.72))
        w = 1 - min(smooth(t / .14), smooth((1 - t) / .30))
        out, hips = nearest_turns(out * (1 - w) + calm * w), hips * (1 - w) + place * w

        turn = float(np.interp(t, *zip(*TWIST)))                  # the shoulders
        lean = float(np.interp(t, *zip(*LEAN)))
        a, b = math.radians(turn), math.radians(lean)
        spin = V([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])
        bow = V([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
        for n, share, nod in (("Spine", .4, .5), ("Spine1", 1.0, 1.0), ("Neck1", .4, .4), ("Head", .1, .2), ("LeftShoulder", 1.0, 1.0), ("RightShoulder", 1.0, 1.0)):
            i = names.index(n)
            c = math.radians(turn * share)
            part = V([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1.0]])
            d = math.radians(lean * nod)
            tip = V([[1, 0, 0], [0, math.cos(d), -math.sin(d)], [0, math.sin(d), math.cos(d)]])
            out[i] = part @ tip @ out[i]

        busy = min(smooth(t / .14), smooth((1 - t) / .22))        # how much the arms belong to the cut
        for side, long_, keys in (("R", "Right", SWORD_ARM), ("L", "Left", FREE_ARM)):
            times = [k[0] for k in keys]

            def way(j):
                v = [float(np.interp(t, times, [k[1 + j][c] for k in keys])) for c in range(3)]
                return unit((-v[1], -v[0], v[2]))                 # from forward, right, up
            arm, fore = names.index(long_ + "Arm"), names.index(long_ + "ForeArm")
            for i, child, parent, j in ((arm, "ForeArm", "Arm", 0), (fore, "Hand", "ForeArm", 1)):
                now = unit(out[i] @ (self.rig.joint[long_ + child] - self.rig.joint[long_ + parent]))
                out[i] = align(now, unit(now * (1 - busy) + way(j) * busy)) @ out[i]
            for n in (long_ + "Hand", long_ + "FingerBase", long_ + "HandFinger1", side + "Thumb"):
                i = names.index(n)                        # the wrist follows the forearm only while he cuts
                out[i] = nearest_turns((out[i] * (1 - busy) + out[fore] * busy)[None])[0]
            if side == "R":
                out = self.carry(out, way(2), busy)
        return out, hips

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
        if name == "idle":
            out, hips = self.calm(t)
            return self.holding(out), hips
        if name == "hold":
            out, hips = self.calm(t)
            return self.holding(self.proud(out)), hips
        start, place = self.calm(0)
        step, _ = self.move("walk").at(PACE[0] + min(t / .74, 1.0) * PACE[1])
        w = min(smooth(t / .14), smooth((.74 - t) / .18))  # how much he walks
        rest = smooth((t - .56) / .44)
        out = nearest_turns(start * (1 - w) + step * w)
        held = self.holding(out.copy(), lift=w)          # carried while he walks, set down when he stops
        grand = self.holding(self.proud(start.copy()))
        out = nearest_turns(held * (1 - rest) + grand * rest)
        # The body moves forward evenly. The selection screen carries him part of the way by itself.
        ease = lambda x: x * x * (3 - 2 * x)
        gone = STEP * smooth((t - .10) / .60)
        carried = STEP * ease(min(max(t / .62, 0.0), 1.0))
        hips = place + [0, -(gone - carried), -.040 * w]
        return self.planted(out, hips, t, carried), hips

    def planted(self, out, hips, t, carried):
        """Sets the legs so that each foot stays exactly where it stands, until it is lifted and put down
        again: the right one first, then the left."""
        calm, place = self.calm(0)
        stand = self.rig.pose(calm, place)
        names = self.rig.names
        at = lambda m, n: m[names.index(n), :3, :3] @ self.rig.joint[n] + m[names.index(n), :3, 3]
        out = out.copy()
        for side, (lift, land) in (("Right", (.10, .40)), ("Left", (.34, .70))):
            u = min(max((t - lift) / (land - lift), 0.0), 1.0)
            up = math.sin(math.pi * u)
            goal = at(stand, side + "Foot") + [0, -(STEP * u * u * (3 - 2 * u) - carried), .07 * up]
            m = self.rig.pose(out, hips)
            root = at(m, side + "UpLeg")
            one = np.linalg.norm(self.rig.joint[side + "Leg"] - self.rig.joint[side + "UpLeg"])
            two = np.linalg.norm(self.rig.joint[side + "Foot"] - self.rig.joint[side + "Leg"])
            mid, end = bend(root, goal, one, two, V([0, -1.0, 0]))
            for bone, child, a, b in ((side + "UpLeg", side + "Leg", root, mid), (side + "Leg", side + "Foot", mid, end)):
                i = names.index(bone)
                now = out[i] @ (self.rig.joint[child] - self.rig.joint[bone])
                out[i] = align(now, b - a) @ out[i]
            tip = math.radians(22 * up)                   # the toes hang while the foot is in the air
            r = V([[1, 0, 0], [0, math.cos(tip), -math.sin(tip)], [0, math.sin(tip), math.cos(tip)]])
            for bone in (side + "Foot", side + "ToeBase"):
                out[names.index(bone)] = r @ calm[names.index(bone)]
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
