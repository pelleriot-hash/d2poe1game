"""The body mechanics of the characters: skeleton, poses, skinning and cloth.

Units are tiles. x is the character's left, -y is the way it faces, z is up, and the
feet stand on z = 0 around the origin. A man is about 1.15 tall.
Poses are plain dictionaries, see `solve`. Nothing in this file needs Blender.
"""
import math
import numpy as np
from clay import rotation

V = np.array
SIDES = {"L": 1.0, "R": -1.0}


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-9)


# ---------------------------------------------------------------- skeleton

def joints(wide=1.0, tall=1.0, hips=1.0):
    """Where the joints are at rest: standing, arms hanging a little away from the body."""
    j = {"pelvis": (0, 0, .60), "spine": (0, 0, .67), "chest": (0, 0, .79), "neck": (0, .008, .94), "head": (0, 0, .99), "crown": (0, 0, 1.15)}
    for s, k in SIDES.items():
        j["shoulder" + s] = (k * .132 * wide, .005, .905)
        j["elbow" + s] = (k * (.132 * wide + .058), .022, .742)
        j["wrist" + s] = (k * (.132 * wide + .095), -.004, .592)
        j["palm" + s] = (k * (.132 * wide + .105), -.012, .535)
        j["hip" + s] = (k * .060 * hips, 0, .575)
        j["knee" + s] = (k * .072 * hips, -.010, .325)
        j["ankle" + s] = (k * .080 * hips, .012, .070)
        j["toe" + s] = (k * .095 * hips, -.110, .020)
    return {n: V(p, float) * [1, 1, tall] for n, p in j.items()}


BONES = ["pelvis", "spine", "chest", "neck", "head"]
ENDS = {"pelvis": ("pelvis", "spine"), "spine": ("spine", "chest"), "chest": ("chest", "neck"), "neck": ("neck", "head"), "head": ("head", "crown")}
for _s in "LR":
    for _b, _e in (("uarm", ("shoulder", "elbow")), ("farm", ("elbow", "wrist")), ("hand", ("wrist", "palm")),
                   ("thigh", ("hip", "knee")), ("shin", ("knee", "ankle")), ("foot", ("ankle", "toe"))):
        BONES.append(_b + _s)
        ENDS[_b + _s] = (_e[0] + _s, _e[1] + _s)
INDEX = {b: i for i, b in enumerate(BONES)}


def frame(way, across):
    a = unit(way)
    b = unit(np.cross(across, a))
    return np.stack([a, b, np.cross(a, b)], 1)


def move(turn, start, end):
    """The transform that turns around start and then puts it at end."""
    m = np.eye(4)
    m[:3, :3] = turn
    m[:3, 3] = end - turn @ start
    return m


def apply(m, p):
    return np.asarray(p) @ m[:3, :3].T + m[:3, 3]


def bend(root, goal, one, two, pole):
    """Two-bone limb: returns the middle and end joints. pole is the way the middle joint points."""
    way = goal - root
    far = np.linalg.norm(way)
    way = way / max(far, 1e-9)
    far = min(max(far, abs(one - two) + 1e-3), (one + two) * .998)
    along = (one * one - two * two + far * far) / (2 * far)
    out = unit(pole - (pole @ way) * way)
    return root + way * along + out * math.sqrt(max(one * one - along * along, 0)), root + way * far


HOLD_AXIS = V([0, -1.0, 0])       # which way a held thing points through a hand at rest
# How far a thing in the fist can point from the line of the forearm, in degrees. A wrist bends no further.
GRIP_RANGE = (50.0, 135.0)


def held_axis(bones, hand="R"):
    """Which way what is in this hand points."""
    return bones[INDEX["hand" + hand]][:3, :3] @ HOLD_AXIS


def within_wrist(way, fore):
    """way, turned as far towards a right angle with the forearm as the wrist needs."""
    way, fore = unit(way), unit(fore)
    was = math.degrees(math.acos(np.clip(way @ fore, -1, 1)))
    now = min(max(was, GRIP_RANGE[0]), GRIP_RANGE[1])
    if now == was:
        return way
    side = way - (way @ fore) * fore
    # Nearly in line with the forearm there is hardly a side to turn to, so lean to the front.
    lean = .6 * min(max((GRIP_RANGE[0] - was) / 30, 0), 1)
    side = unit(side + lean * (HOLD_AXIS - (HOLD_AXIS @ fore) * fore))
    a = math.radians(now)
    return math.cos(a) * fore + math.sin(a) * side


def solve(rest, pose):
    """Turns a pose into one 4 x 4 matrix per bone.

    pose: hips (offset), hips_turn, spine, chest, neck, head (degrees around x, y, z; x positive leans forward),
    handR / handL (where the palm is), poleR / poleL (where the elbow points), gripR / gripL (the way a held
    weapon points), footR / footL (offset of the ankle from rest), pitchR / pitchL (toes down is positive),
    yawR / yawL.
    """
    m = {}
    turn = lambda name: rotation(V(pose.get(name, (0, 0, 0)), float))
    r = turn("hips_turn")
    m["pelvis"] = move(r, rest["pelvis"], rest["pelvis"] + V(pose.get("hips", (0, 0, 0)), float))
    last = "pelvis"
    for bone in ("spine", "chest", "neck", "head"):
        r = r @ turn(bone)
        m[bone] = move(r, rest[bone], apply(m[last], rest[bone]))
        last = bone
    both = "gripR" in pose and "gripL" in pose and np.allclose(pose["gripR"], pose["gripL"])
    for s, k in sorted(SIDES.items(), key=lambda side: side[0] != "R"):      # the right hand first: the left may hold the same shaft
        # The leg.
        hip, knee, ankle = (rest[n + s] for n in ("hip", "knee", "ankle"))
        goal = ankle + V(pose.get("foot" + s, (0, 0, 0)), float)
        yaw = pose.get("yaw" + s, k * 8.0)
        front = rotation((0, 0, yaw)) @ V([0, -1.0, 0])
        root = apply(m["pelvis"], hip)
        mid, end = bend(root, goal, np.linalg.norm(knee - hip), np.linalg.norm(ankle - knee), front)
        old = np.cross(ankle - hip, V([0, -1.0, 0]))
        new = np.cross(goal - root, front)
        m["thigh" + s] = move(frame(mid - root, new) @ frame(knee - hip, old).T, hip, root)
        m["shin" + s] = move(frame(end - mid, new) @ frame(ankle - knee, old).T, knee, mid)
        m["foot" + s] = move(rotation((0, 0, yaw)) @ rotation((pose.get("pitch" + s, 0), 0, 0)), ankle, end)
        # The arm. A raised hand lifts the shoulder.
        shoulder, elbow, wrist, palm = (rest[n + s] for n in ("shoulder", "elbow", "wrist", "palm"))
        root = apply(m["chest"], shoulder)
        body = m["chest"][:3, :3]
        goal = V(pose["hand" + s], float) if "hand" + s in pose else apply(m["chest"], palm)
        pole = V(pose.get("pole" + s, (k * .35, 1.0, -.25)), float)
        up = np.clip((goal[2] - root[2]) / .3, 0, 1)
        root = root + body @ V([-k * .012 * up, 0, .035 * up])
        one, two, three = np.linalg.norm(elbow - shoulder), np.linalg.norm(wrist - elbow), np.linalg.norm(palm - wrist)
        grip = pose.get("grip" + s)
        if both and s == "L":
            # Both on one shaft: the left hand goes where the right one has taken it.
            grip = m["handR"][:3, :3] @ HOLD_AXIS
            goal = apply(m["handR"], rest["palmR"]) - grip * np.linalg.norm(V(pose["handR"], float) - V(pose["handL"], float))
        end = goal
        given = "upper" + s in pose                       # the arm is set bone by bone instead of by where the palm is
        for _ in range(0 if given else 4):                # the wrist depends on the forearm, so approach it
            mid, reached = bend(root, end, one, two, pole)
            fore = unit(reached - mid)
            if grip is not None:
                g = unit(grip)
                fore = unit(unit(fore - (fore @ g) * g) + fore * .25)
            end = goal - fore * three
        if given:
            mid = root + unit(pose["upper" + s]) * one
            reached = end = mid + unit(pose["fore" + s]) * two
            way = unit(reached - root)
            pole = (mid - root) - ((mid - root) @ way) * way
        else:
            mid, reached = bend(root, end, one, two, pole)
        old = np.cross(wrist - shoulder, V([k * .35, 1.0, -.25]))
        new = np.cross(end - root, pole)
        m["uarm" + s] = move(frame(mid - root, new) @ frame(elbow - shoulder, old).T, shoulder, root)
        fore = frame(reached - mid, new) @ frame(wrist - elbow, old).T
        m["farm" + s] = move(fore, elbow, mid)
        hand = fore
        if grip is not None:
            g = unit(grip) if both and s == "L" else within_wrist(grip, reached - mid)
            hand = frame(g, np.cross(g, reached - mid)) @ frame(HOLD_AXIS, np.cross(HOLD_AXIS, wrist - elbow)).T
            # The forearm does most of the turning, so the wrist isn't wrung.
            m["farm" + s] = move(part_way(fore, hand, reached - mid, .8), elbow, mid)
        if "wrist" + s in pose:
            hand = hand @ rotation(pose["wrist" + s])
        m["hand" + s] = move(hand, wrist, reached)
    return np.stack([m[b] for b in BONES])


def part_way(a, b, axis, share):
    """a, turned around the axis this share of the way towards b."""
    axis = unit(axis)
    side = unit(np.cross(axis, [0, 0, 1.0] if abs(axis[2]) < .9 else [1.0, 0, 0]))
    was = b @ a.T @ side
    ang = math.atan2(np.cross(side, was) @ axis, side @ was) * share
    k = V([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return (np.eye(3) + math.sin(ang) * k + (1 - math.cos(ang)) * k @ k) @ a


def mix(a, b, t):
    """Between two poses. Both should name the same hands; what one lacks counts as rest."""
    out = {}
    for k in set(a) | set(b):
        if k not in a or k not in b:
            if k[:4] in ("hand", "pole", "grip"):
                out[k] = a.get(k, b.get(k))
                continue
        zero = (0, 0, 0) if not k.startswith(("pitch",)) else 0
        if k.startswith("yaw"):
            zero = 8.0 if k.endswith("L") else -8.0
        p, q = V(a.get(k, zero), float), V(b.get(k, zero), float)
        out[k] = p + (q - p) * t if p.ndim else float(p + (q - p) * t)
    return out


def keyed(keys, t, smooth=True):
    """A pose from a list of (time, pose)."""
    if t <= keys[0][0]:
        return dict(keys[0][1])
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            f = (t - t0) / (t1 - t0)
            return mix(a, b, f * f * (3 - 2 * f) if smooth else f)
    return dict(keys[-1][1])


# ---------------------------------------------------------------- skin

def distance(p, a, b):
    ab = b - a
    t = np.clip((p - a) @ ab / max(ab @ ab, 1e-9), 0, 1)
    return np.linalg.norm(p - a - t[:, None] * ab, axis=1)


def weights(p, rest, bones, soft=.016):
    """How much each point follows each of the bones: the nearest ones, blended around the joints."""
    p = np.asarray(p, float)
    w = np.zeros((len(p), len(BONES)))
    d = np.stack([distance(p, rest[ENDS[b][0]], rest[ENDS[b][1]]) for b in bones], 1)
    e = np.exp(-(d - d.min(1, keepdims=True)) / soft)
    w[:, [INDEX[b] for b in bones]] = e / e.sum(1, keepdims=True)
    return w


def skin(p, w, bones):
    q = np.concatenate([p, np.ones((len(p), 1))], 1)
    out = np.zeros((len(p), 3))
    for i in np.nonzero(w.max(0) > 1e-4)[0]:
        out += w[:, i:i + 1] * (q @ bones[i][:3].T)
    return out


# ---------------------------------------------------------------- cloth

class Cloth:
    """A sheet of cloth that hangs from the body: rows run down from the pinned edge, columns run across.

    loose is how far each row may get from where the skin would put it, 0 is pinned.
    capsules is a list of (bone, from, to, radius) in rest space that the cloth can't enter.
    """

    def __init__(self, grid, w, loose, capsules, wrap=False, gravity=5.0, drag=5.0, stiff=.5):
        self.rest = np.asarray(grid, float)
        self.w = w
        self.loose = np.broadcast_to(np.asarray(loose, float).reshape(-1, 1) if np.ndim(loose) == 1 else np.asarray(loose, float), self.rest.shape[:2])
        self.capsules, self.wrap = capsules, wrap
        self.gravity, self.drag, self.stiff = gravity, drag, stiff
        n, m = self.rest.shape[:2]
        at = np.arange(n * m).reshape(n, m)
        groups = []

        def link(a, b, k):
            a, b = a.ravel(), b.ravel()
            if len(a):
                size = np.linalg.norm(self.rest.reshape(-1, 3)[a] - self.rest.reshape(-1, 3)[b], axis=1)
                groups.append((a, b, size, k))
        for s in (0, 1):
            link(at[s:-1:2], at[s + 1::2], 1.0)
        right = np.roll(at, -1, 1) if wrap else None
        if wrap:
            for s in (0, 1):
                link(at[:, s::2], right[:, s::2], .8)
            link(at[:-1], right[1:], .15)
            link(at[1:], right[:-1], .15)
        else:
            for s in (0, 1):
                link(at[:, s:-1:2], at[:, s + 1::2], .8)
            link(at[:-1, :-1], at[1:, 1:], .15)
            link(at[1:, :-1], at[:-1, 1:], .15)
        link(at[:-2], at[2:], .12 * stiff)
        self.groups = groups

    def goal(self, bones):
        return skin(self.rest.reshape(-1, 3), self.w, bones)

    def start(self, bones):
        self.p = self.goal(bones)
        self.v = np.zeros_like(self.p)

    def step(self, bones, dt, wind=(0, 0, 0), rounds=6):
        goal = self.goal(bones)
        loose = self.loose.reshape(-1)
        self.v += dt * V([0, 0, -self.gravity])
        self.v += (V(wind, float) - self.v) * min(1, self.drag * dt)
        old = self.p
        p = old + self.v * dt
        n = len(p)
        for _ in range(rounds):
            for a, b, size, k in self.groups:
                d = p[b] - p[a]
                far = np.linalg.norm(d, axis=1)
                fix = (d * ((far - size) / np.maximum(far, 1e-9) * .5 * k)[:, None])
                if k < .5:                               # points appear twice in these groups
                    for c in range(3):
                        p[:, c] += np.bincount(a, fix[:, c], n) - np.bincount(b, fix[:, c], n)
                else:
                    p[a] += fix
                    p[b] -= fix
            self.push(p, bones)
            off = p - goal
            far = np.linalg.norm(off, axis=1)
            p = goal + off * np.minimum(1, loose / np.maximum(far, 1e-9))[:, None]
        p[:, 2] = np.maximum(p[:, 2], .012)
        self.v = (p - old) / dt
        fast = np.linalg.norm(self.v, axis=1)
        self.v *= np.minimum(1, 5.0 / np.maximum(fast, 1e-9))[:, None]
        self.p = p

    def push(self, p, bones):
        for bone, a, b, r in self.capsules:
            m = bones[INDEX[bone]]
            a_, b_ = apply(m, a), apply(m, b)
            ab = b_ - a_
            t = np.clip((p - a_) @ ab / max(ab @ ab, 1e-9), 0, 1)
            d = p - a_ - t[:, None] * ab
            far = np.linalg.norm(d, axis=1)
            inside = far < r
            if inside.any():
                p[inside] += d[inside] * ((r - far[inside]) / np.maximum(far[inside], 1e-9))[:, None]

    def shape(self):
        return self.p.reshape(self.rest.shape)


def bake(cloths, rest, pose_at, seconds, frames, loop, wind=(0, 0, 0), begin=None, fps=90):
    """Runs the cloth through an animation. Returns, for each frame, the grids. A loop runs until it settles."""
    steps = max(frames * 3, int(round(seconds * fps / frames)) * frames)
    dt = seconds / steps
    first = solve(rest, pose_at(0.0))
    if begin is None:
        for c in cloths:
            c.start(first)
            for _ in range(70):
                c.step(first, 1 / 60, wind)
    else:
        for c, g in zip(cloths, begin):
            c.p = g.reshape(-1, 3).copy()
            c.v = np.zeros_like(c.p)
    out = []
    laps = max(3, math.ceil(1.6 / seconds)) if loop else 1
    for lap in range(laps):
        for i in range(steps):
            if lap == laps - 1 and i % (steps // frames) == 0:
                out.append([c.shape().copy() for c in cloths])
            bones = solve(rest, pose_at((i + 1) / steps % 1.0 if loop else (i + 1) / steps))
            for c in cloths:
                c.step(bones, dt, wind)
    if loop:                                             # hide what is left of the seam
        last = [c.shape().copy() for c in cloths]
        for i in range(frames):
            f = i / frames
            out[i] = [g + (a - z) * f for g, a, z in zip(out[i], out[0], last)] if i else out[i]
    else:
        out.append([c.shape().copy() for c in cloths])
    return out
