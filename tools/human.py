"""Real human bodies for the characters: anatomy, faces and skin from MakeHuman, which is public domain (CC0).

body(...) mixes MakeHuman's shapes into one person, lets the arms hang, closes the hands, and returns the
mesh with its joints and with how it follows the bones of character_rig.py. Units as there.
"""
import gzip, json, math, os
import numpy as np
from character_rig import BONES, INDEX, SIDES, frame, unit
from clay import rotation

V = np.array
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "art_sources", "human")
_cache = {}


def base():
    """MakeHuman's base mesh: points, faces with their texture points, and its groups."""
    if "base" not in _cache:
        v, vt, f, ft, g, name = [], [], [], [], [], None
        for line in open(os.path.join(DATA, "3dobjs", "base.obj")):
            q = line.split()
            if not q:
                continue
            if q[0] == "v":
                v.append([float(a) for a in q[1:4]])
            elif q[0] == "vt":
                vt.append([float(a) for a in q[1:3]])
            elif q[0] == "g":
                name = q[1]
            elif q[0] == "f":
                c = [a.split("/") for a in q[1:5]]
                f.append([int(a[0]) - 1 for a in c])
                ft.append([int(a[1]) - 1 for a in c])
                g.append(name)
        _cache["base"] = V(v), V(vt), V(f), V(ft), V(g)
    return _cache["base"]


def target(name):
    """How far each point moves for one of MakeHuman's shapes."""
    if name not in _cache:
        d = np.zeros_like(base()[0])
        with gzip.open(os.path.join(DATA, "targets", name + ".target.gz"), "rt") as f:
            for line in f:
                q = line.split()
                if len(q) == 4 and q[0] != "#":
                    d[int(q[0])] = [float(a) for a in q[1:]]
        _cache[name] = d
    return _cache[name]


def segment(bone):
    """Which part of our skeleton a MakeHuman bone belongs to, with fingers and collar bones on their own."""
    name, _, side = bone.partition(".")
    for start, part in (("clavicle", "clav"), ("shoulder", "clav"), ("upperarm", "uarm"), ("lowerarm", "farm"), ("wrist", "hand"), ("metacarpal", "hand"),
                        ("upperleg", "thigh"), ("lowerleg", "shin"), ("foot", "foot"), ("toe", "foot")):
        if name.startswith(start):
            return part + side
    if name.startswith("finger"):
        return name + side
    if name.startswith(("root", "pelvis", "spine05", "spine04")):
        return "pelvis"
    if name.startswith("spine03"):
        return "spine"
    if name.startswith(("spine", "breast")):
        return "chest"
    return "neck" if name.startswith("neck") else "head"


def follow():
    """The segments, and how much every point follows each."""
    if "follow" not in _cache:
        w = json.load(open(os.path.join(DATA, "rigs", "standard", "weights.default.json")))["weights"]
        names = sorted({segment(b) for b in w})
        out = np.zeros((len(base()[0]), len(names)))
        for bone, pairs in w.items():
            for i, x in pairs:
                out[int(i), names.index(segment(bone))] += x
        _cache["follow"] = names, out / np.maximum(out.sum(1, keepdims=True), 1e-9)
    return _cache["follow"]


ARM = {"uarm": unit((.058, .017, -.163)), "farm": unit((.037, -.026, -.150)), "hand": unit((.012, -.010, -.060))}     # how an arm hangs
FIST = {1: (28, 30, 34), 2: (72, 88, 48), 3: (76, 90, 50), 4: (80, 90, 50), 5: (84, 88, 50)}
LOOSE = {1: (4, 8, 8), 2: (12, 18, 10), 3: (18, 24, 14), 4: (22, 28, 16), 5: (26, 30, 18)}
UNDER = {1: (0, 4, 4), 2: (2, 6, 6), 3: (2, 8, 6), 4: (3, 8, 7), 5: (4, 10, 8)}                  # nearly flat, with something lying on it


def body(shapes, height=1.15, fingers=FIST, arms=1.0, hands=1.0, shaft=None):
    """shapes: how much of each of MakeHuman's shapes. Returns p, uv, faces and texture faces of all of the mesh,
    its groups, the joints, and the weights for BONES. arms thickens them and hands enlarges them. With shaft, the radius of a handle
    in the fist, the fingers curl until they touch it and no further. shaft can also be a dictionary by side, "L" and "R",
    for someone who holds something in one hand only: the other one then takes the shape of fingers, which can be a
    dictionary by side too."""
    v, uv, f, ft, g = base()
    p = v + sum(a * target(n) for n, a in shapes.items())
    p = np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1)
    skin = np.unique(f[g == "body"])
    low, high = p[skin, 2].min(), p[skin, 2].max()
    size = height / (high - low)
    p = (p - [0, 0, low]) * size
    cube = lambda n: p[np.unique(f[g == "joint-" + n])].mean(0)
    names, w = follow()
    p[:, 1] -= cube("pelvis")[1]
    out, turns = p, {}
    j = {"pelvis": cube("pelvis"), "spine": cube("spine-3"), "chest": cube("spine-2"), "neck": cube("neck"), "head": cube("head"), "crown": V([0, cube("head")[1], height])}
    m = np.tile(np.eye(4), (len(names), 1, 1))

    def put(name, r, start, end):
        if name in names:
            t = np.eye(4)
            t[:3, :3], t[:3, 3] = r, end - r @ start
            m[names.index(name)] = t
    shafts = shaft if isinstance(shaft, dict) else dict.fromkeys(SIDES, shaft)
    for s, k in SIDES.items():
        shaft, curl = shafts.get(s), fingers.get(s, fingers)
        q = lambda n: cube(s.lower() + "-" + n)
        a = [q("shoulder"), q("elbow"), q("hand"), q("finger-3-1")]
        new, r = [a[0]], None
        for i, part in enumerate(("uarm", "farm", "hand")):
            old, way = unit(a[i + 1] - a[i]), ARM[part] * [k, 1, 1]
            r = frame(way, V([0, 1.0, 0])) @ frame(old, V([0, 1.0, 0])).T      # turned around the axis that runs forward
            put(part + s, r, a[i], new[-1])
            new.append(new[-1] + r @ (a[i + 1] - a[i]))
        # The collar bone gives way halfway, so that the shoulder keeps its shape.
        hand_r, hand_from, hand_to = r, a[2], new[2]
        fist = []                                        # the joints of the two middle fingers, curled
        if shaft:                                        # where the handle lies: across the palm, against it
            radius = shaft / hands                       # the hand grows afterwards, the handle doesn't
            into = V([-k, 0, 0.0])                       # out of the palm, towards the body
            base_of = lambda d: hand_to + hand_r @ (q("finger-%d-1" % d) - hand_from)
            centre = (base_of(3) + base_of(4)) / 2 + V([0, 0, radius * .35])
            palm_skin = hand_to + (p[(w[:, names.index("hand" + s)] > .4)] - hand_from) @ hand_r.T
            near = (np.abs(palm_skin[:, 2] - centre[2]) < .015) & (np.abs(palm_skin[:, 1] - centre[1]) < .022)
            flesh = np.percentile((palm_skin[near] - centre) @ into, 85)
            centre = centre + into * (flesh + radius)
        for d in range(1, 6):
            turn, start, at = hand_r, None, None
            knuckles = [q("finger-%d-%d" % (d, i)) for i in range(1, 5)]
            at = hand_to + hand_r @ (knuckles[0] - hand_from)
            if shaft and d > 1:                          # the fingers lie side by side, as they do round a handle
                middle = hand_r @ (q("finger-3-4") - q("finger-3-1"))
                own = hand_r @ (knuckles[3] - knuckles[0])
                spread = math.atan2(own[1], -own[2]) - math.atan2(middle[1], -middle[2])
                c, sn = math.cos(-spread * .92), math.sin(-spread * .92)
                turn = V([[1, 0, 0], [0, c, -sn], [0, sn, c]]) @ hand_r
            def about(k_):
                if d == 1:
                    return unit((k_ * .25, .55, .80)) * k_
                return unit((0, 1.0, .0)) * k_

            def rotate(angle, around=None):
                x, y, z = about(k) if around is None else around
                kx = V([[0, -z, y], [z, 0, -x], [-y, x, 0]])
                return np.eye(3) + math.sin(angle) * kx + (1 - math.cos(angle)) * kx @ kx
            for i in range(3):
                if shaft:                                # bend this joint until something beyond it touches the handle
                    beyond = [names.index("finger%d-%d%s" % (d, n + 1, s)) for n in range(i, 3)]
                    skin_ = p[w[:, beyond].sum(1) > .5]
                    straight = at + (skin_ - knuckles[i]) @ turn.T
                    best, around = 0.0, None
                    if d == 1:                           # the thumb closes towards the handle from wherever it starts
                        bone = turn @ (knuckles[i + 1] - knuckles[i])
                        to = (centre - at) * [1, 0, 1]
                        around = unit(np.cross(bone, to))
                    nearest = lambda q_: np.hypot(q_[:, 0] - centre[0], q_[:, 2] - centre[2]).min()
                    # The ball of the thumb starts against the handle already. It may stay, but not sink in.
                    limit = min(radius, nearest(straight))
                    for degrees in range(0, ((40, 55, 70) if d == 1 else (88, 100, 75))[i] + 1, 2):
                        moved = at + (straight - at) @ rotate(math.radians(degrees), around).T
                        if nearest(moved) < limit - (.001 if d == 1 else 0):
                            break
                        best = degrees
                    turn = rotate(math.radians(best), around) @ turn
                else:
                    turn = rotate(math.radians(curl[d][i])) @ turn
                put("finger%d-%d%s" % (d, i + 1, s), turn, knuckles[i], at)
                if d in (3, 4):
                    fist.append(at)
                at = at + turn @ (knuckles[i + 1] - knuckles[i])
                if d in (3, 4) and i == 2:
                    fist.append(at)
        j["shoulder" + s], j["elbow" + s], j["wrist" + s] = new[:3]
        j["palm" + s] = centre if shaft else np.mean(fist, 0)   # what is held goes inside the curled fingers
        for n, c in (("hip", "upper-leg"), ("knee", "knee"), ("ankle", "ankle"), ("toe", "foot-2")):
            j[n + s] = q(c)
    h = np.concatenate([p, np.ones((len(p), 1))], 1)
    out = np.einsum("ni,ijk,nk->nj", w, m[:, :3], h)
    ours = np.zeros((len(p), len(BONES)))
    for i, n in enumerate(names):
        b = "hand" + n[-1] if n.startswith("finger") else "chest" if n.startswith("clav") else n
        ours[:, INDEX[b]] += w[:, i]
    for s in SIDES:
        for part, a, b in (("uarm", "shoulder", "elbow"), ("farm", "elbow", "wrist")):
            start, way = j[a + s], unit(j[b + s] - j[a + s])
            off = out - start
            out = out + ((arms - 1) * ours[:, INDEX[part + s]])[:, None] * (off - np.outer(off @ way, way))
        wrist = j["wrist" + s]
        out = out + ((hands - 1) * ours[:, INDEX["hand" + s]])[:, None] * (out - wrist)
        j["palm" + s] = wrist + (j["palm" + s] - wrist) * hands
    where = lambda n: out[np.unique(f[g == "joint-" + n])].mean(0)
    marks = {k: where(n) for k, n in (("eyeL", "l-eye"), ("eyeR", "r-eye"), ("mouth", "mouth"), ("jaw", "jaw"), ("head", "head"))}
    return dict(p=out, uv=uv, f=f, ft=ft, g=g, j=j, w=ours, size=size, marks=marks)


def jaw_bones():
    """How much every point of MakeHuman's mesh follows the lower jaw: the chin, the lower lip and the tongue."""
    if "jaw" not in _cache:
        w = json.load(open(os.path.join(DATA, "rigs", "standard", "weights.default.json")))["weights"]
        out = np.zeros(len(base()[0]))
        for bone, pairs in w.items():
            if bone.startswith(("jaw", "special04", "oris03", "oris05", "tongue")):
                for i, x in pairs:
                    out[int(i)] += x
        _cache["jaw"] = np.clip(out, 0, 1)
    return _cache["jaw"]


def open_mouth(d, degrees, aside=0.0):
    """Lets the jaw hang. aside is how far its tip goes to the left."""
    p, w = d["p"], jaw_bones()[:, None]
    hinge = d["marks"]["head"] * [0, 1, 0] + [0, 0, d["marks"]["eyeL"][2] - .030]
    moved = (p - hinge) @ rotation((degrees, 0, aside)).T + hinge
    d["p"] = p + (moved - p) * w


def tidy(d, keep=("body",)):
    """Only the faces of the groups in keep."""
    on = np.isin(d["g"], keep)
    used, back = np.unique(d["f"][on], return_inverse=True)
    return d["p"][used], back.reshape(-1, 4), d["w"][used], d["uv"][d["ft"][on]], used


def proxy(path, d):
    """Something from MakeHuman's library that sits on the body, such as eyes: p, faces, texture point per corner, w."""
    refs, sizes, obj, on = [], {}, None, False
    for line in open(path):
        q = line.split()
        if not q or q[0] == "#":
            continue
        if q[0] == "obj_file":
            obj = q[1]
        elif q[0].endswith("_scale"):
            sizes["xyz".index(q[0][0])] = (int(q[1]), int(q[2]), float(q[3]))
        elif q[0] == "verts":
            on = True
        elif on and q[0].lstrip("-").isdigit():
            refs.append([float(a) for a in q] if len(q) == 9 else [float(q[0])] * 3 + [1, 0, 0, 0, 0, 0])
        elif on and q[0] in ("weights", "delete_verts", "material"):
            on = False
    r = V(refs)
    i, w, off = r[:, :3].astype(int), r[:, 3:6], r[:, 6:]
    p, ax = d["p"], {0: 0, 1: 2, 2: 1}                    # their x, y, z are our x, z, -y
    s = [abs(p[a][ax[k]] - p[b][ax[k]]) / c for k, (a, b, c) in sorted(sizes.items())]
    q = (p[i] * w[..., None]).sum(1) + np.stack([off[:, 0] * s[0], -off[:, 2] * s[2], off[:, 1] * s[1]], 1)
    uv, f, ft = [], [], []
    for line in open(os.path.join(os.path.dirname(path), obj)):
        a = line.split()
        if a and a[0] == "vt":
            uv.append([float(x) for x in a[1:3]])
        elif a and a[0] == "f":
            c = [x.split("/") for x in a[1:5]]
            c = c + c[-1:] if len(c) == 3 else c
            f.append([int(x[0]) - 1 for x in c])
            ft.append([int(x[1]) - 1 for x in c])
    return q, V(f), V(uv)[V(ft)], (d["w"][i] * w[..., None]).sum(1)
