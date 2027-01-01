"""What the characters wear and hold, drawn as loose layers that fit together in any combination.

Every piece is drawn on its own, in every frame and direction, together with how near it is to the camera in each
pixel. Whoever puts a character together keeps the nearest layer in each pixel, so no order has to be written down
and every helmet goes with every mantle. See docs/worn_items.md.

The pieces in tools/armour are modelled around the joints of a standard body. Fit takes them to another body by its
joints and its skin, so a new body needs nothing but a Builder with `j` and a skin.
"""
import json, math, os, sys, tempfile, time
from multiprocessing import get_context
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
import characters
import make_characters as sheets
from character_parts import Builder, to_blender
from character_rig import BONES, ENDS, INDEX, SIDES, Cloth, apply, held_axis, joints, skin, unit, weights

V = np.array
SLOTS = ("boots", "chest", "belt", "gloves", "shoulders", "helmet")
# How much nearer a slot counts than it is, in tiles: what is worn over something else wins where they touch.
OVER = {"body": 0.0, "boots": .030, "chest": .030, "belt": .045, "gloves": .040, "shoulders": .045, "helmet": .040, "weapon": .0}
# How thick the limbs of the standard body are, which the pieces were modelled on.
THICK = {"uarm": .036, "farm": .027, "hand": .026, "thigh": .056, "shin": .040, "foot": .034}


# Pieces that also take the place of the class's own clothes in other slots, because they bring their own.
COVERS = {"blacksmiths_pride": ("shoulders", "belt")}


def covered(pieces):
    """The slots whose own clothes don't show under these pieces, a dictionary from id to slot."""
    return set(pieces.values()).union(*(COVERS.get(id, ()) for id in pieces))


def ease(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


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
        self.wide, self.deep, self.middle = np.clip(soft(wide), .9, 1.5), np.clip(soft(deep), .9, 1.6), soft(middle)
        # The head: the standard skull sits in an egg around this point.
        top = p[(part("head") > .7)]
        high = top[:, 2].max()
        skull = top[top[:, 2] > high - .085]
        self.head0 = V([0, .0026, 1.089])
        size = V([np.abs(skull[:, 0]).max() / .0700, np.ptp(skull[:, 1]) / 2 / .0830])
        self.head = float(size.max())
        self.head1 = V([0, (skull[:, 1].min() + skull[:, 1].max()) / 2, high - .0745 * self.head])
        self.limbs = {}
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

    def bone(self, name, p):
        if name in ("pelvis", "spine", "chest", "neck"):
            z = p[:, 2]
            s = lambda x: np.interp(z, self.at, x)
            return np.stack([p[:, 0] * s(self.wide), p[:, 1] * s(self.deep) + s(self.middle), np.interp(z, self.z0, self.z1)], 1)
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
        w = q["w"]
        # What hangs over the hips gives way to the legs.
        low = ease(.615 - q["p"][:, 2], 0, .11) * .75 * w[:, INDEX["pelvis"]]
        if low.max() > 0:
            left = ease(q["p"][:, 0], -.035, .035)
            w = w.copy()
            w[:, INDEX["pelvis"]] -= low
            w[:, INDEX["thighL"]] += low * left
            w[:, INDEX["thighR"]] += low * (1 - left)
        q["p"] = self.fit.clear(self.fit(q["p"], q["w"]))
        q["w"] = w
        return made

    def cloth(self, fn, *args, **more):
        super().cloth(fn, *args, **more)
        c = self.cloths[-1]
        s = c["sim"]
        grid = self.fit(s.rest.reshape(-1, 3), s.w).reshape(s.rest.shape)
        stops = []
        for bone, a, b_, r in s.capsules:
            one = np.zeros((2, len(BONES)))
            one[:, INDEX[bone]] = 1
            a, b_ = self.fit(V([a, b_]), one)
            stops.append((bone, a, b_, r * 1.1))
        c["sim"] = Cloth(grid, s.w, s.loose, stops, s.wrap, s.gravity, s.drag, s.stiff)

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
        try:
            kind = name.replace("_two_handed", "")
            count = {"stand": 24, "idle": 24, "hold": 24, "selected": 40, "run": 24, "walk": 32, "attack": 30}[kind]
            b.j_old, b.j = b.j, held.j
            frames = actor.cloth_frames(name, count)
        finally:
            actor.b, actor.cloth = held, kept
            b.j = b.j_old
        loop = kind != "attack" and kind != "selected"
        x = (t % 1.0 if loop else min(max(t, 0), 1)) * (len(frames) if loop else len(frames) - 1)
        i = min(int(x), len(frames) - 1)
        j = (i + 1) % len(frames) if loop else min(i + 1, len(frames) - 1)
        for c, g, h in zip(b.cloths, frames[i], frames[j]):
            out.append((b.drape(c, g + (h - g) * (x - i)), c["rest"], c["f"], c["mat"], c["paint"], c["tone"], True))
    return out, ours


def bare(actor, name, t, covered):
    """The body itself with the class's own clothes in the slots that nothing covers. Trousers always stay on."""
    b = actor.b
    m, ours = actor.bones(name, t)
    out = []
    for q, w in zip(b.joined, actor.weights):
        trousers = q["slot"] == "chest" and q["mat"] == "north_wool"
        if q["show"] not in (None, "closedR", "closedL") or q["slot"] in covered and not trousers:
            continue
        h = np.concatenate([q["p"], np.ones((len(q["p"]), 1))], 1)
        out.append((np.einsum("nb,bij,nj->ni", w, m[:, :3], h), q["p"], q["f"], q["mat"], q["paint"], q["tone"], q["smooth"]) + (() if q["uv"] is None else (q["uv"],)))
    return out, ours


_dressed = {}


def studio(class_id, style, sheet):
    """The scene with eight places side by side, one for each direction, and what it takes to fill and picture it."""
    import bpy
    from mathutils import Matrix, Vector
    from make_camp_art import scene
    s = scene()
    s.render.threads_mode, s.render.threads = "FIXED", 1
    s.cycles.samples = sheets.SAMPLES
    w, h = sheets.size(class_id, style, int(sheet == "attack"))
    c = math.cos(math.radians(30)) / math.sqrt(2)
    back, side = Vector((c, -c, .5)), Vector((1, 1, 0)).normalized()
    up = back.cross(side)
    places = []
    for row in range(8):
        turn = Matrix.Rotation(math.radians(45 - 45 * row), 4, "Z")
        spot = side * ((row - 3.5) * w / sheets.UNIT) + up * ((sheets.FEET - h / 2) / sheets.UNIT) + back * (row * 7 - 25)
        places.append(Matrix.Translation(spot) @ turn)
    cam = s.camera
    cam.matrix_world = Matrix((side, up, back)).transposed().to_4x4()
    cam.location = back * 100
    cam.data.ortho_scale, cam.data.clip_end = w * 8 / sheets.UNIT, 500
    s.render.resolution_x, s.render.resolution_y = w * 8 * sheets.LARGER, h * sheets.LARGER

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

    def shoot():
        path = os.path.join(tempfile.gettempdir(), "worn_%d.png" % os.getpid())
        s.render.filepath = path
        bpy.ops.render.render(write_still=True)
        a = np.asarray(Image.open(path).convert("RGBA"), float) / 255
        a[..., :3] *= a[..., 3:]
        a = a.reshape(h, sheets.LARGER, w * 8, sheets.LARGER, 4).mean((1, 3))
        a[..., :3] /= np.maximum(a[..., 3:], 1e-4)
        return (a * 255).astype(np.uint8)
    return s, w, h, back, eight, shoot


def worn_objects(actor, id, slot, name, t, grow, coarse):
    """One worn piece in a moment of a movement, ready for the scene."""
    from make_armour_art import surface
    if id not in _dressed:
        _dressed[id] = dress(actor, id, slot, coarse)
    made = to_blender([(p * grow, *rest) for p, *rest in posed(actor, _dressed[id], name, t)[0]], id)
    for o in made:
        o.data.materials[0] = surface(o.name.split(id + "_")[1].split(".")[0])
    return made


def whole(job):
    """One pose from eight sides with everything on, in a single picture. Much quicker than one picture per layer."""
    class_id, style, sheet, col, name, t, pieces, folder = job
    actor = characters.actor(class_id, sheets.COARSE)
    s, w, h, back, eight, shoot = studio(class_id, style, sheet)
    grow = sheets.WORLD.get(class_id, 1.0) * characters.stature(class_id)
    eight(to_blender([(p * grow, *rest) for p, *rest in bare(actor, name, t, covered(pieces))[0]]))
    for id, slot in pieces.items():
        eight(worn_objects(actor, id, slot, name, t, grow, sheets.COARSE), OVER[slot])
    np.save(os.path.join(folder, "%s_%s_%02d.npy" % (style, sheet, col)), shoot())
    return job[1:4]


def column(job):
    """One pose from eight sides: the colours and the nearness of every layer."""
    class_id, style, sheet, col, name, t, pieces, arms, folder = job
    import bpy
    from mathutils import Matrix, Vector
    import make_weapon_art as armoury
    coarse = sheets.COARSE
    actor = characters.actor(class_id, coarse)
    s, w, h, back, eight, shoot = studio(class_id, style, sheet)
    grow = sheets.WORLD.get(class_id, 1.0) * characters.stature(class_id)

    def save(layer):
        np.savez_compressed(os.path.join(folder, "%s_%s_%02d_%s.npz" % (style, sheet, col, layer)), rgba=shoot(), near=sheets.depth(s, w, h, back))
    meshes, ours = bare(actor, name, t, covered(pieces))
    body = eight(to_blender([(p * grow, *rest) for p, *rest in meshes]))
    save("body")
    for o in body:                                       # from here on it only throws its shadow on what is worn
        o.visible_camera = False
    for id, slot in pieces.items():
        made = worn_objects(actor, id, slot, name, t, grow, coarse)
        worn = eight(made)
        save(id)
        for o in worn:
            bpy.data.objects.remove(o)
    z = Vector(held_axis(ours)).normalized()
    n = Vector(actor.flat(name, t))
    n = (n - n.dot(z) * z).normalized()
    palm = Vector(characters.grip(class_id, ours, coarse) * sheets.WORLD.get(class_id, 1.0))
    held = Matrix.Translation(palm + z * characters.FIST_ROOM) @ Matrix((n.cross(z), n, z)).transposed().to_4x4()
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


def save_look(class_id, look, folder):
    """Puts the pictures of `whole` together to the sheets the game shows: assets/characters/<class>/<look>/<as the body's>.png."""
    made = []
    for style in sheets.SIZES:
        for action, count in sheets.columns(class_id).items():
            files = [os.path.join(folder, "%s_%s_%02d.npy" % (style, action, col)) for col in range(count)]
            if not all(map(os.path.exists, files)):
                continue
            w, h = sheets.size(class_id, style, int(action == "attack"))
            sheet = np.zeros((h * 8, w * count, 4), np.uint8)
            for col, file in enumerate(files):
                a = np.load(file) / 255.0
                a = sheets.finish(a, w, h, True, sheets.WORLD.get(class_id, 1.0))
                for row in range(8):
                    sheet[row * h:(row + 1) * h, col * w:(col + 1) * w] = a[:, row * w:(row + 1) * w]
            path = os.path.join(sheets.OUT, class_id, look, ("two_handed_" if style == "two_handed" else "") + action + ".png")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            Image.fromarray(sheet).save(path, optimize=True)
            made.append(path)
    return made


def main(class_id, look, *pieces):
    """python3 tools/worn.py northborn blacksmiths_pride blacksmiths_pride:chest"""
    from multiprocessing import get_context
    worn = dict(p.split(":") for p in pieces)
    with tempfile.TemporaryDirectory() as folder:
        jobs = [(class_id, style, *f, worn, folder) for style in sheets.SIZES for f in sheets.frames(class_id, style)]
        jobs.sort(key=lambda j: (j[4], j[3]))            # cloth is simulated once per process and movement
        with get_context("spawn").Pool(os.cpu_count()) as pool:
            for done in pool.imap_unordered(whole, jobs, chunksize=4):
                print(*done, flush=True)
        print(*save_look(class_id, look, folder), sep="\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
