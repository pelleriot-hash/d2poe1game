"""What the characters wear and hold, drawn as loose layers that fit together in any combination.

Every piece is drawn on its own, in every frame and direction, together with how near it is to the camera in each
pixel. Whoever puts a character together keeps the nearest layer in each pixel, so no order has to be written down
and every helmet goes with every mantle. See docs/worn_items.md.

The pieces in tools/armour are modelled around the joints of a standard body. Fit takes them to another body by its
joints and its skin, so a new body needs nothing but a Builder with `j` and a skin.
"""
import math, os, pickle, sys, tempfile
from multiprocessing import get_context
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
import characters
import make_characters as sheets
from character_parts import Builder, to_blender
from character_rig import BONES, ENDS, INDEX, SIDES, Cloth, apply, held_axis, joints, skin, unit, weights

V = np.array
SAMPLES = 8                      # as many as it takes for the grain not to show at the size of the game
TRUNK = ("pelvis", "spine", "chest", "neck")
SLOTS = ("boots", "chest", "belt", "gloves", "shoulders", "helmet")
# How much nearer a slot counts than it is, in tiles: what is worn over something else wins where they touch.
OVER = {"body": 0.0, "boots": .030, "chest": .030, "belt": .045, "gloves": .040, "shoulders": .045, "helmet": .040, "weapon": .0}
UNDER = .026                     # and how much less the loose cloth of a piece counts, so that it stays under the plates of the piece
# How thick the limbs of the standard body are, which the pieces were modelled on.
THICK = {"uarm": .036, "farm": .027, "hand": .026, "thigh": .056, "shin": .040, "foot": .034}


# Pieces that also take the place of the class's own clothes in other slots, because they bring their own.
COVERS = {"blacksmiths_pride": ("shoulders", "belt"), "chain_shirt": ("belt",)}


def covered(pieces):
    """The slots whose own clothes don't show under these pieces, a dictionary from id to slot."""
    return set(pieces.values()).union(*(COVERS.get(id, ()) for id in pieces))


def ease(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# How much of the room between skin and armour is left at a height: 0 is the knee, 1 the hips and 2 the shoulders. The pieces are
# modelled with the same room all the way down, which hides the waist and makes a barrel of a body that tapers.
SNUG = ((.40, .55), (.70, .42), (1.0, .36), (1.35, .38), (1.60, .66), (1.80, 1.0))
# How much narrower the waist gets, body and armour together: plates add to a waist more than they add to a chest.
TUCK = ((.85, 0), (1.18, .11), (1.42, .11), (1.72, 0))


class Fit:
    """Takes points from around the standard joints to around the joints and the skin of another body."""

    def __init__(self, b):
        from armour_parts import DEEP, WIDE
        o, n = joints(), b.j
        body = next(q for q in b.joined if q["slot"] is None and q["uv"] is not None)
        p, w = body["p"], body["w"]
        part = lambda *names: sum(w[:, INDEX[x]] for x in names)
        self.tree, self.skin = cKDTree(p), p
        f = body["f"]
        face = np.cross(p[f[:, 2]] - p[f[:, 0]], p[f[:, 3]] - p[f[:, 1]])
        out = np.zeros_like(p)
        for i in range(4):
            np.add.at(out, f[:, i], face)
        self.out = out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)
        # The trunk: heights between landmarks, and how wide and deep it is at each.
        self.z0 = V([0, .070, .325, .575, .905, .940, 1.3])
        self.z1 = V([0, n["ankleL"][2], n["kneeL"][2], n["hipL"][2], n["shoulderL"][2], n["shoulderL"][2] + .045, n["shoulderL"][2] + .405])
        trunk = p[part("pelvis", "spine", "chest", "neck", "thighL", "thighR") > .6]
        self.at = np.linspace(.45, .925, 20)
        wide, deep, middle = [], [], []
        for z in self.at:
            q = trunk[np.abs(trunk[:, 2] - np.interp(z, self.z0, self.z1)) < .014]
            wide.append(np.percentile(np.abs(q[:, 0]), 98) / WIDE(z))
            front, back = -np.percentile(q[:, 1], 1), np.percentile(q[:, 1], 99)
            deep.append((front + back) / 2 / DEEP(z))
            middle.append((back - front) / 2)
        soft = lambda x: np.convolve(np.pad(x, 2, mode="edge"), np.ones(5) / 5, "valid")
        # The same for the skin itself, which the armour keeps close to, see snug().
        self.levels = np.linspace(n["kneeL"][2] + .03, n["shoulderL"][2], 30)
        ring = []
        for z in self.levels:
            q = trunk[np.abs(trunk[:, 2] - z) < .012]
            front, back = np.percentile(q[:, 1], 1), np.percentile(q[:, 1], 99)
            ring.append((np.percentile(np.abs(q[:, 0]), 98), (back - front) / 2, (front + back) / 2))
        self.ring = np.stack([soft(x) for x in np.array(ring).T], 1)
        self.marks = V([n["kneeL"][2], n["hipL"][2], n["shoulderL"][2]])
        self.wide, self.deep, self.middle = np.clip(soft(wide), .9, 1.5), np.clip(soft(deep), .9, 1.6), soft(middle)
        # The head: the standard skull sits in an egg around this point.
        top = p[(part("head") > .7)]
        high = top[:, 2].max()
        skull = top[top[:, 2] > high - .085]
        self.head0 = V([0, .0026, 1.089])
        size = V([np.abs(skull[:, 0]).max() / .0700, np.ptp(skull[:, 1]) / 2 / .0830])
        self.head = float(size.max())
        self.head1 = V([0, (skull[:, 1].min() + skull[:, 1].max()) / 2, high - .0745 * self.head])
        self.limbs, self.core = {}, {}
        for name in BONES[5:]:
            kind, (a, c) = name[:-1], ENDS[name]
            o0, o1, n0, n1 = o[a], o[c], n[a], n[c]
            way = unit(n1 - n0)
            near = p[w[:, INDEX[name]] > .65]
            t = (near - n0) @ way / np.linalg.norm(n1 - n0)
            near = near[(t > .15) & (t < .9)]
            girth = np.median(np.linalg.norm(near - n0 - np.outer((near - n0) @ way, way), axis=1)) if len(near) else THICK[kind]
            thick = float(np.clip(girth / THICK[kind], .95, 1.5))
            self.limbs[name] = o0, unit(o1 - o0), np.linalg.norm(n1 - n0) / np.linalg.norm(o1 - o0), n0, way, thick
            if kind == "thigh":                          # the flesh lies in front of the bone: where its middle is, and how far it reaches from there
                side = p[w[:, INDEX[name]] > .4] - n0
                t = side @ way
                side = (side - np.outer(t, way))[(t > .05 * np.linalg.norm(n1 - n0)) & (t < .65 * np.linalg.norm(n1 - n0))]
                middle = (np.percentile(side, 4, axis=0) + np.percentile(side, 96, axis=0)) / 2
                self.core[name] = middle, np.percentile(np.linalg.norm(side - middle, axis=1), 90)

    def bone(self, name, p):
        if name in TRUNK:
            z = p[:, 2]
            s = lambda x: np.interp(z, self.at, x)
            return self.snug(np.stack([p[:, 0] * s(self.wide), p[:, 1] * s(self.deep) + s(self.middle), np.interp(z, self.z0, self.z1)], 1))
        if name == "head":
            return (p - self.head0) * self.head + self.head1
        o0, was, long, n0, way, thick = self.limbs[name]
        d = p - o0
        if name.startswith("foot"):                      # the soles stay on the ground
            return np.stack([n0[0] + d[:, 0] * thick, n0[1] + d[:, 1] * 1.10, p[:, 2] * 1.0], 1)
        t = d @ was
        from mocap import align
        side = (d - np.outer(t, was)) @ align(was, way).T
        return n0 + np.outer(t * long, way) + side * thick

    def share(self, z):
        """How much of the room between skin and armour is left at a height, see SNUG."""
        return np.ones(len(z)) if SNUG is None else np.interp(np.interp(z, self.marks, [0, 1, 2]), *zip(*SNUG))

    def tuck(self, p, w):
        """Draws in the waist, see TUCK. For the body as well as for what lies over it, so that all of it still fits."""
        k = 1 - np.interp(np.interp(p[:, 2], self.marks, [0, 1, 2]), *zip(*TUCK)) * sum(w[:, INDEX[x]] for x in TRUNK)
        middle = np.interp(p[:, 2], self.levels, self.ring[:, 2])
        return np.stack([p[:, 0] * k, middle + (p[:, 1] - middle) * k, p[:, 2]], 1)

    def snug(self, p):
        """Pulls what lies around the trunk in towards the skin, most at the waist. What lies over what stays the same."""
        if SNUG is None:
            return p
        wide, deep, middle = (np.interp(p[:, 2], self.levels, x) for x in self.ring.T)
        x, y = p[:, 0], p[:, 1] - middle
        far = np.maximum(np.hypot(x / wide, y / deep), 1e-6)
        near = np.where(far > 1, 1 + (far - 1) * self.share(p[:, 2]), far) / far
        return np.stack([x * near, middle + y * near, p[:, 2]], 1)

    def __call__(self, p, w):
        p = np.asarray(p, float)
        out = np.zeros_like(p)
        for i in np.nonzero(w.max(0) > 1e-4)[0]:
            on = w[:, i] > 1e-5
            out[on] += w[on, i:i + 1] * self.bone(BONES[i], p[on])
        return out / np.maximum(w.sum(1, keepdims=True), 1e-9)

    def clear(self, p, least=.004, deep=.05, far=.022):
        """Lifts what would lie in the skin to just above it, without changing what lies over what."""
        d, i = self.tree.query(p)
        off = ((p - self.skin[i]) * self.out[i]).sum(1)
        on = (off < far) & (d < .09)
        new = least + (np.clip(off, -deep, far) + deep) * (far - least) / (far + deep)
        return p + self.out[i] * np.where(on, np.maximum(new - off, 0), 0)[:, None]


def give_way(p, w):
    """The weights for what hangs over the hips, plates and cloth alike: it gives way to the legs."""
    low = ease(.615 - p[:, 2], 0, .11) * .75 * w[:, INDEX["pelvis"]]
    if low.max() > 0:
        left = ease(p[:, 0], -.035, .035)
        w = w.copy()
        w[:, INDEX["pelvis"]] -= low
        w[:, INDEX["thighL"]] += low * left
        w[:, INDEX["thighR"]] += low * (1 - left)
    return w


class Worn(Builder):
    """Takes what a piece in tools/armour builds and fits it to a body at once."""

    def __init__(self, fit, body, coarse, seed):
        super().__init__(coarse=coarse, seed=seed)
        self.fit, self.body = fit, body

    def add(self, p, f, mat, bones=None, w=None, show=None, **more):
        made = super().add(p, f, mat, bones, w=w, **more)
        if made is None:
            return
        if show is not None:                             # an open hand: the fist has its own, see fist()
            self.parts.pop()
            return made
        q = self.parts[-1]
        w = give_way(q["p"], q["w"])
        fitted = self.fit(q["p"], q["w"])
        trunk = sum(q["w"][:, INDEX[x]] for x in TRUNK)
        q["p"] = self.fit.tuck(self.fit.clear(fitted, far=.022 * (1 - trunk * (1 - self.fit.share(fitted[:, 2])))), q["w"])
        q["w"] = w
        return made

    def cloth(self, fn, *args, **more):
        super().cloth(fn, *args, **more)
        c = self.cloths[-1]
        s = c["sim"]
        grid = self.fit.tuck(self.fit(s.rest.reshape(-1, 3), s.w), s.w).reshape(s.rest.shape)
        stops = []
        for bone, a, b_, r in s.capsules:
            one = np.zeros((2, len(BONES)))
            one[:, INDEX[bone]] = 1
            a, b_ = self.fit(V([a, b_]), one)
            r *= 1.1
            if bone in self.fit.core:
                middle, reach = self.fit.core[bone]
                a, b_, r = a + middle, b_ + middle * .4, max(r, reach + .016)
            stops.append((bone, a, b_, r))
        c["sim"] = Cloth(grid, give_way(s.rest.reshape(-1, 3), s.w), s.loose, stops, s.wrap, s.gravity, s.drag, s.stiff)

    def fist(self, s, mat, paint=None, lift=.0035):
        """A glove cut from the skin of the closed hand."""
        q = self.body
        on = q["w"][q["f"]].mean(1)[:, INDEX["hand" + s]] > .35
        used, back = np.unique(q["f"][on], return_inverse=True)
        Builder.add(self, q["p"][used] + self.fit.out[used] * lift, back.reshape(-1, 4), mat, w=q["w"][used], paint=paint)


def dress(actor, id, slot, coarse):
    """One piece of armour on a body, as a finished Builder."""
    import armour
    from armour import hands
    b = Worn(fitting(actor), next(q for q in actor.b.joined if q["slot"] is None and q["uv"] is not None), coarse, sum(map(ord, id)))
    plain = hands.one_hand, hands.finger_plates
    hands.one_hand = lambda b_, s, mat, *rest, **more: b_.fist(s, mat, rest[2] if len(rest) > 2 else None)
    hands.finger_plates = lambda *a, **k: None
    try:
        armour.PIECES[id](b)
    finally:
        hands.one_hand, hands.finger_plates = plain
    b.finish()
    b.id, b.slot_ = id, slot
    if slot in ("gloves", "boots"):                      # these bend as the skin under them does
        tree, w = cKDTree(actor.b.body_points), actor.rig.w[actor.b.body_used]
        b.own = []
        for q in b.joined:
            far, near = tree.query(q["p"], k=6)
            share = 1 / (far + 1e-4) ** 3
            b.own.append(np.einsum("nk,nkb->nb", share / share.sum(1, keepdims=True), w[near]))
    return b


_fits = {}


def fitting(actor):
    if id(actor) not in _fits:
        _fits[id(actor)] = Fit(actor.b)
    return _fits[id(actor)]


def posed(actor, b, name, t):
    """The meshes of a dressed Builder in a moment of a movement."""
    m, ours = actor.bones(name, t)
    out = []
    for i, q in enumerate(b.joined):
        if hasattr(b, "own"):
            h = np.concatenate([q["p"], np.ones((len(q["p"]), 1))], 1)
            p = np.einsum("nb,bij,nj->ni", b.own[i], m[:, :3], h)
        else:
            p = skin(q["p"], q["w"], ours)
        out.append((p, q["p"], q["f"], q["mat"], q["paint"], q["tone"], q["smooth"]))
    if b.cloths:
        held, actor.b = actor.b, b                       # the actor simulates whatever cloths its Builder has
        kept, actor.cloth = actor.cloth, b.__dict__.setdefault("moving", {})
        b.j_old, b.j = b.j, held.j
        try:
            out += hanging(actor, b, name, t)
        finally:
            actor.b, actor.cloth = held, kept
            b.j = b.j_old
    return out, ours


def hanging(actor, b, name, t, covered=()):
    """The simulated cloth of a Builder, apart from that in the covered slots."""
    kind = name.replace("_two_handed", "")
    frames = actor.cloth_frames(name, {"stand": 24, "idle": 24, "hold": 24, "selected": 40, "run": 24, "walk": 32, "attack": 30}[kind])
    loop = kind != "attack" and kind != "selected"
    x = (t % 1.0 if loop else min(max(t, 0), 1)) * (len(frames) if loop else len(frames) - 1)
    i = min(int(x), len(frames) - 1)
    j = (i + 1) % len(frames) if loop else min(i + 1, len(frames) - 1)
    return [(b.drape(c, g + (h - g) * (x - i)), c["rest"], c["f"], c["mat"], c["paint"], c["tone"], True)
            for c, g, h in zip(b.cloths, frames[i], frames[j]) if c["slot"] not in covered]


def bare(actor, name, t, covered):
    """The body itself with the class's own clothes in the slots that nothing covers. Trousers always stay on.
    Returns the meshes, the slot of each ("body" for skin and trousers) and the bones."""
    b = actor.b
    m, ours = actor.bones(name, t)
    out, slots = [], []
    for q, w in zip(b.joined, actor.weights):
        trousers = q["slot"] == "chest" and q["mat"] == "north_wool"
        if q["show"] not in (None, "closedR", "closedL") or q["slot"] in covered and not trousers:
            continue
        p = fitting(actor).tuck(q["p"], q["w"]) if "chest" in covered else q["p"]
        h = np.concatenate([p, np.ones((len(p), 1))], 1)
        out.append((np.einsum("nb,bij,nj->ni", w, m[:, :3], h), q["p"], q["f"], q["mat"], q["paint"], q["tone"], q["smooth"]) + (() if q["uv"] is None else (q["uv"],)))
        slots.append("body" if trousers or q["slot"] is None else q["slot"])
    loose = [c["slot"] for c in b.cloths if c["slot"] not in covered]
    if loose:
        out += hanging(actor, b, name, t, covered)
        slots += loose
    return out, slots, ours


_dressed = {}
_recalled = set()


def studio(class_id, style, sheet, *reach):
    """The scene with eight places side by side, one for each direction, and what it takes to fill and picture it.
    Reach are all the points that will be in it, so that no empty air is drawn: most of a frame is that."""
    import bpy
    from mathutils import Matrix, Vector
    from make_camp_art import scene
    s = scene()
    s.render.threads_mode, s.render.threads = "FIXED", 1
    s.cycles.samples = SAMPLES
    w, h = sheets.size(class_id, style, int(sheet == "attack"))
    c = math.cos(math.radians(30)) / math.sqrt(2)
    back, side = Vector((c, -c, .5)), Vector((1, 1, 0)).normalized()
    up = back.cross(side)
    turns = [Matrix.Rotation(math.radians(45 - 45 * row), 4, "Z") for row in range(8)]
    # In pixels from the middle of a frame: how wide what is drawn is at most, its highest and its lowest line.
    flat = np.concatenate([np.concatenate(reach) @ np.array(t.to_3x3()).T @ V([side, up]).T for t in turns]) * sheets.UNIT
    half = min(int(np.abs(flat[:, 0]).max()) + 3, w // 2)
    top = max(h - sheets.FEET - int(flat[:, 1].max()) - 3, 0)
    low = min(h - sheets.FEET - int(flat[:, 1].min()) + 3, h)
    cw, ch = half * 2, low - top
    places = []
    for row in range(8):
        spot = side * ((row - 3.5) * cw / sheets.UNIT) + up * (((top + low) / 2 - h + sheets.FEET) / sheets.UNIT) + back * (row * 7 - 25)
        places.append(Matrix.Translation(spot) @ turns[row])
    cam = s.camera
    cam.matrix_world = Matrix((side, up, back)).transposed().to_4x4()
    cam.location = back * 100
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.ortho_scale, cam.data.clip_end = cw * 8 / sheets.UNIT, 500
    s.render.resolution_x, s.render.resolution_y = cw * 8 * sheets.LARGER, ch * sheets.LARGER

    def eight(objects, nearer=0.0):
        """Puts objects in all eight places. Nearer moves them towards the camera, which only changes what hides what."""
        out = []
        for o in objects:
            for m in places:
                copy = bpy.data.objects.new("layer", o.data)
                s.collection.objects.link(copy)
                copy.matrix_world = Matrix.Translation(back * nearer) @ m
                out.append(copy)
            bpy.data.objects.remove(o)
        return out

    def framed(a):
        """The eight in frames of the size that the game has."""
        out = np.zeros((h, w * 8) + a.shape[2:], np.uint8)
        for row in range(8):
            out[top:low, row * w + w // 2 - half:row * w + w // 2 + half] = a[:, row * cw:(row + 1) * cw]
        return out

    def shoot():
        path = os.path.join(tempfile.gettempdir(), "worn_%d.png" % os.getpid())
        s.render.filepath = path
        bpy.ops.render.render(write_still=True)
        a = np.asarray(Image.open(path).convert("RGBA"), float) / 255
        a[..., :3] *= a[..., 3:]
        a = a.reshape(ch, sheets.LARGER, cw * 8, sheets.LARGER, 4).mean((1, 3))
        a[..., :3] /= np.maximum(a[..., 3:], 1e-4)
        return framed((a * 255).astype(np.uint8))

    def near():
        return framed(sheets.depth(s, cw, ch, back))
    return s, eight, shoot, near


def scaled(meshes, grow):
    return [(p * grow, *rest) for p, *rest in meshes]


def dressed(actor, id, slot):
    if id not in _dressed:
        _dressed[id] = dress(actor, id, slot, sheets.COARSE)
    return _dressed[id]


def metal(objects, id):
    """Gives the meshes of a worn piece the surfaces that the pictures in the inventory have."""
    from make_armour_art import surface
    for o in objects:
        o.data.materials[0] = surface(o.name.split(id + "_")[1].split(".")[0])
    return objects


def nearer(o, slot):
    """How much nearer to the camera an object counts than it is."""
    return OVER[slot] - UNDER * (o.name.split(".")[0].endswith("_cloth"))


def simulate(job):
    """The loose cloth of the body and of what it wears through one whole movement, kept in the folder for `whole`."""
    class_id, name, pieces, folder = job
    actor = characters.actor(class_id, sheets.COARSE)
    bare(actor, name, 0, covered(pieces))
    for id, slot in pieces.items():
        posed(actor, dressed(actor, id, slot), name, 0)
    found = actor.cloth, {id: _dressed[id].__dict__.get("moving", {}) for id in pieces}
    with open(os.path.join(folder, name + ".cloth"), "wb") as f:
        pickle.dump([{k: v for k, v in one.items() if k[0] == name} for one in (found[0], *found[1].values())], f)
    return name


def recall(actor, name, pieces, folder):
    """Takes the cloth that `simulate` made, so that not every process has to work it out."""
    path = os.path.join(folder, name + ".cloth")
    if (name, folder) in _recalled or not os.path.exists(path):
        return
    _recalled.add((name, folder))
    with open(path, "rb") as f:
        own, *worn = pickle.load(f)
    actor.cloth.update(own)
    for (id, slot), moving in zip(pieces.items(), worn):
        dressed(actor, id, slot).__dict__.setdefault("moving", {}).update(moving)


def whole(job):
    """One pose from eight sides with everything on, in a single picture, and how near all of it is. Much quicker
    than one picture per layer. With only_depth the colours are left out."""
    class_id, style, sheet, col, name, t, pieces, folder, only_depth = job
    actor = characters.actor(class_id, sheets.COARSE)
    recall(actor, name, pieces, folder)
    grow = sheets.WORLD.get(class_id, 1.0) * characters.stature(class_id)
    body, slots, _ = bare(actor, name, t, covered(pieces))
    body = scaled(body, grow)
    worn = {id: scaled(posed(actor, dressed(actor, id, slot), name, t)[0], grow) for id, slot in pieces.items()}
    s, eight, shoot, near = studio(class_id, style, sheet, *(q[0] for q in sum(worn.values(), body)))
    for o, slot in zip(to_blender(body), slots):
        eight([o], OVER[slot])
    for id, slot in pieces.items():
        for o in metal(to_blender(worn[id], id), id):
            eight([o], nearer(o, slot))
    file = os.path.join(folder, "%s_%s_%02d" % (style, sheet, col))
    if not only_depth:
        np.save(file + ".npy", shoot())
    np.save(file + "_depth.npy", near())
    return job[1:4]


def column(job):
    """One pose from eight sides: the colours and the nearness of every layer."""
    class_id, style, sheet, col, name, t, pieces, arms, folder = job
    import bpy
    from mathutils import Matrix, Vector
    import make_weapon_art as armoury
    actor = characters.actor(class_id, sheets.COARSE)
    grow = sheets.WORLD.get(class_id, 1.0) * characters.stature(class_id)
    meshes, _, ours = bare(actor, name, t, covered(pieces))
    body = scaled(meshes, grow)
    worn = {id: scaled(posed(actor, dressed(actor, id, slot), name, t)[0], grow) for id, slot in pieces.items()}
    z = Vector(held_axis(ours)).normalized()
    n = Vector(actor.flat(name, t))
    n = (n - n.dot(z) * z).normalized()
    palm = Vector(characters.grip(class_id, ours, sheets.COARSE) * sheets.WORLD.get(class_id, 1.0))
    held = Matrix.Translation(palm + z * characters.FIST_ROOM) @ Matrix((n.cross(z), n, z)).transposed().to_4x4()
    tips = [V([held @ (Vector((0, 0, 1)) * d) for d in (-.9, 1.9)])] if arms else []
    s, eight, shoot, near = studio(class_id, style, sheet, *(q[0] for q in sum(worn.values(), body)), *tips)

    def save(layer):
        np.savez_compressed(os.path.join(folder, "%s_%s_%02d_%s.npz" % (style, sheet, col, layer)), rgba=shoot(), near=near())
    made = eight(to_blender(body))
    save("body")
    for o in made:                                       # from here on it only throws its shadow on what is worn
        o.visible_camera = False
    for id in pieces:
        made = eight(metal(to_blender(worn[id], id), id))
        save(id)
        for o in made:
            bpy.data.objects.remove(o)
    for id in arms:
        weapon, _ = armoury.model(id)
        weapon.data.transform(held)
        made = eight([weapon])
        save(id)
        for o in made:
            bpy.data.objects.remove(o)
    return job[:6]


def finish(rgba, kind):
    """The tone of the game for one layer."""
    a = rgba.astype(float) / 255
    if kind == "weapon":
        return sheets.finish(a, 0, 0, False)
    a[..., :3] = np.clip(a[..., :3] * sheets.BRIGHT, 0, 1)
    from make_camp_art import old_school
    a = old_school(a).astype(float)
    a[..., 3] = np.clip((a[..., 3] - 60) / 130, 0, 1) * 255
    return a.astype(np.uint8)


def together(layers, w, h, grow):
    """Puts layers on top of each other by how near they are: a list of (kind, rgba after finish, near)."""
    near = np.stack([np.where(d > 0, (d.astype(float) - 128) / 127 + OVER[k], -99) for k, _, d in layers])
    order = np.argsort(-near, 0)
    rgb = np.stack([a[..., :3] for _, a, _ in layers]).astype(float)
    alpha = np.stack([a[..., 3] * (d > 0) for _, a, d in layers]).astype(float) / 255
    out, left = np.zeros(rgb.shape[1:]), np.ones(alpha.shape[1:])
    for i in range(len(layers)):
        c = np.take_along_axis(rgb, order[i][None, ..., None], 0)[0]
        a = np.take_along_axis(alpha, order[i][None], 0)[0]
        out += c * (a * left)[..., None]
        left = left * (1 - a)
    top = 1 - left
    under = np.tile(sheets.shadow(w, h, grow), (1, 8))
    all_ = top + under * left
    return np.clip(np.concatenate([out / np.maximum(all_, 1e-4)[..., None], all_[..., None] * 255], -1), 0, 255).astype(np.uint8)


def save_look(class_id, look, folder, only_depth):
    """Puts the pictures of `whole` together to the sheets the game shows, named as the body's: assets/characters/<class>/<look>/."""
    made = []
    for style in sheets.SIZES:
        for action, count in sheets.columns(class_id).items():
            w, h = sheets.size(class_id, style, int(action == "attack"))
            for kind in ("_depth",) if only_depth else ("", "_depth"):
                sheet = np.zeros((h * 8, w * count) + (() if kind else (4,)), np.uint8)
                for col in range(count):
                    a = np.load(os.path.join(folder, "%s_%s_%02d%s.npy" % (style, action, col, kind)))
                    if not kind:
                        a = sheets.finish(a / 255, w, h, True, sheets.WORLD.get(class_id, 1.0))
                    for row in range(8):
                        sheet[row * h:(row + 1) * h, col * w:(col + 1) * w] = a[:, row * w:(row + 1) * w]
                path = os.path.join(sheets.OUT, class_id, look, ("two_handed_" if style == "two_handed" else "") + action + kind + ".png")
                os.makedirs(os.path.dirname(path), exist_ok=True)
                Image.fromarray(sheet).save(path, optimize=True)
                made.append(path)
    return made


def main(class_id, look, *pieces):
    """python3 tools/worn.py northborn blacksmiths_pride blacksmiths_pride:chest [depth]"""
    only_depth = "depth" in pieces
    worn = dict(p.split(":") for p in pieces if p != "depth")
    with tempfile.TemporaryDirectory() as folder:
        jobs = [(class_id, style, *f, worn, folder, only_depth) for style in sheets.SIZES for f in sheets.frames(class_id, style)]
        with get_context("spawn").Pool(os.cpu_count()) as pool:
            for name in pool.imap_unordered(simulate, [(class_id, n, worn, folder) for n in {j[4]: 0 for j in jobs}]):
                print("cloth of", name, flush=True)
            for done in pool.imap_unordered(whole, jobs):
                print(*done, flush=True)
        print(*save_look(class_id, look, folder, only_depth), sep="\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
