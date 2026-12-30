"""Renders the pictures of shields, cloaks, rings, amulets and charms for the inventory.

WB picked the level of detail from samples of the Iron Kite Shield and the Ruby Ring (December 2026).
Each item is built in Blender and gets the same light and tone as the weapons (item_look.py).
Shields and cloaks go to assets/armour, the others to assets/jewellery.

Needs Python with bpy (Blender), numpy, scipy and Pillow.
Run: python make_jewellery_art.py [id ...]    Without ids it makes everything.
`python make_jewellery_art.py sheet file.png` puts all made pictures in one.
"""
import math, os, random, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets")

ITEMS = {}              # id: (kind, cells, (lean, tilt, yaw), build arguments)


def add(name, kind, cells, view, **spec):
    ITEMS[name] = (kind, cells, view, spec)


# --- shields -------------------------------------------------------------------------------------
# shape: (height, half width) from the lowest point to the top. field/second: the face, split as `split` says.
S = (8, 8, -28)
def shield_item(name, cells, shape, **spec):
    add(name, "shield", cells, S, shape=shape, **spec)


ROUND = lambda r: [(r - r * math.cos(a), r * math.sin(a)) for a in [math.pi * i / 12 for i in range(13)]]
# Light: small and round or pointed
shield_item("hide_buckler", (2, 2), ROUND(230), field="tan_leather", rim="leather", boss="bronze", emblem="stitches")
shield_item("hunters_targe", (2, 2), ROUND(230), field="leather", rim="dark_wood", boss="bronze", emblem="studrings")
shield_item("wolfhide_targe", (2, 2), ROUND(225), field="fur", rim="grey_wood", boss="iron", emblem="fur")
shield_item("raven_targe", (2, 2), [(0, 4), (60, 120), (170, 220), (300, 235), (420, 190), (470, 90), (455, 0)], field="black_leather", rim="black_steel", boss="black_steel", emblem="beak")
shield_item("nightstalker_buckler", (2, 2), ROUND(220), field="black_steel", rim="black_steel", boss="dark_steel", emblem="spikedrim")
# Magical: wards
shield_item("carved_ward", (2, 3), [(0, 4), (90, 150), (250, 215), (420, 215), (560, 150), (640, 4)], field="wood", rim="dark_wood", boss="stone", emblem="runes")
shield_item("acolytes_ward", (2, 3), [(0, 130), (60, 180), (420, 180), (540, 140), (620, 4)], field="red_wood", rim="bronze", boss="bronze", emblem="cords")
shield_item("seers_mirror", (2, 3), ROUND(250), field="silver", rim="black_steel", boss="blue_gem", emblem="mirror")
shield_item("ribcage_ward", (2, 3), [(0, 4), (120, 130), (300, 210), (500, 200), (610, 100), (630, 0)], field="black_leather", rim="bone", boss="pale_gem", emblem="ribs")
shield_item("archons_aegis", (2, 3), [(0, 4), (170, 130), (380, 225), (560, 225), (600, 150), (690, 4)], field="gold", rim="silver", boss="ember", emblem="eye")
# Medium
shield_item("studded_round_shield", (2, 3), ROUND(290), field="wood", rim="iron", boss="iron", emblem="studrings")
shield_item("chainbound_shield", (2, 3), ROUND(285), field="grey_wood", rim="dark_steel", boss="iron", emblem="chains")
shield_item("raiders_shield", (2, 3), ROUND(295), field="red_wood", second="pale_wood", split="quarters", rim="iron", boss="steel", emblem="planks")
shield_item("skullface_shield", (2, 3), [(0, 4), (110, 140), (300, 240), (520, 250), (640, 190), (660, 0)], field="black_leather", rim="iron", boss="bone", emblem="skull")
shield_item("wardens_heater", (2, 3), [(0, 4), (110, 120), (260, 210), (440, 245), (660, 248), (668, 0)], field="blue_rags", second="worn_steel", split="halves", rim="steel", boss="steel", emblem="chevrons")
# Heavy
shield_item("iron_kite_shield", (2, 4), [(0, 4), (130, 80), (260, 135), (400, 180), (520, 215), (640, 205), (760, 165), (850, 120)], field="worn_steel", second="red_wood", split="quarters", rim="dark_steel", boss="steel", emblem="cross")
shield_item("soldiers_kite_shield", (2, 4), [(0, 4), (200, 100), (480, 195), (680, 220), (780, 190), (840, 110), (860, 0)], field="steel", second="blue_rags", split="halves", rim="iron", boss="bronze", emblem="ridge")
shield_item("knights_greatshield", (2, 4), [(0, 4), (160, 150), (380, 225), (620, 240), (800, 250), (815, 0)], field="red_rags", rim="steel", boss="gold", emblem="crest")
shield_item("gothic_pavise", (2, 4), [(0, 150), (40, 185), (300, 180), (650, 200), (730, 220), (790, 130), (900, 4)], field="dark_steel", rim="steel", boss="steel", emblem="flutes")
shield_item("dreadplate_bulwark", (2, 4), [(0, 4), (90, 190), (200, 160), (450, 225), (700, 205), (780, 245), (830, 120), (800, 0)], field="black_steel", rim="black_steel", boss="red_gem", emblem="spikes")


# --- cloaks ---------------------------------------------------------------------------------------
def cloak_item(name, cloth, length=640, width=250, hem="even", trim=None, clasp="bronze", extra=()):
    add(name, "cloak", (2, 3), (6, 8, -22), cloth=cloth, length=length, width=width, hem=hem, trim=trim, clasp=clasp, extra=extra)


cloak_item("travel_cloak", "leather", 640, 230, "wavy", extra=("strap",))
cloak_item("hunters_cloak", "green_cloth", 540, 225, "even", "leather", extra=("hood",))
cloak_item("wolfskin_cloak", "fur", 600, 250, "ragged", clasp="iron", extra=("furmantle", "fangs"))
cloak_item("raven_cloak", "black_leather", 660, 250, "ragged", clasp="black_steel", extra=("feathers",))
cloak_item("nightstalker_cloak", "black_leather", 700, 230, "torn", clasp="dark_steel", extra=("hood", "strap"))
cloak_item("linen_cape", "rags", 580, 220, "even", "tan_leather", extra=("signs",))
cloak_item("acolytes_cape", "red_rags", 600, 230, "even", "string", extra=("cord",))
cloak_item("seers_cape", "blue_rags", 640, 240, "scallop", "silver", "silver", extra=("stars",))
cloak_item("bone_shroud", "grey_cloth", 680, 250, "torn", clasp="bone", extra=("bones", "hood"))
cloak_item("archons_shroud", "white_cloth", 700, 260, "scallop", "gold", "gold", extra=("hood", "sun"))
cloak_item("studded_cape", "leather", 560, 230, "even", "black_leather", "iron", extra=("studs",))
cloak_item("chainhemmed_cloak", "grey_cloth", 620, 240, "wavy", clasp="iron", extra=("chainhem",))
cloak_item("raiders_cloak", "red_rags", 620, 260, "ragged", clasp="bronze", extra=("furmantle",))
cloak_item("scaled_cloak", "green_cloth", 640, 240, "scallop", clasp="bronze", extra=("scales",))
cloak_item("wardens_cloak", "blue_rags", 660, 250, "even", "leather", "steel", extra=("collar",))
cloak_item("ironlined_cape", "black_leather", 560, 260, "even", "iron", "iron", extra=("lames", "studs"))
cloak_item("soldiers_greatcloak", "red_rags", 720, 270, "even", "leather", "steel", extra=("pauldrons",))
cloak_item("knights_greatcloak", "white_cloth", 740, 270, "even", "steel", "steel", extra=("collar", "cross"))
cloak_item("gothic_greatcloak", "blue_rags", 750, 280, "scallop", "dark_steel", "steel", extra=("collar", "pauldrons"))
cloak_item("dreadplate_greatcloak", "black_leather", 760, 290, "torn", "black_steel", "ember", extra=("pauldrons", "spikes", "chainhem"))

# --- rings, amulets, charms -----------------------------------------------------------------------
R, A = (10, 26, -26), (0, 10, -12)
add("iron_ring", "ring", (1, 1), R, metal="iron", style="riveted")
add("bone_ring", "ring", (1, 1), R, metal="bone", style="knuckles")
add("moonstone_ring", "ring", (1, 1), R, metal="silver", gem="pale_gem", style="cabochon")
add("ruby_ring", "ring", (1, 1), R, metal="gold", gem="red_gem", style="claws")
add("sapphire_ring", "ring", (1, 1), R, metal="silver", gem="blue_gem", style="split")
add("topaz_ring", "ring", (1, 1), R, metal="bronze", gem="yellow_gem", style="square")
add("amethyst_ring", "ring", (1, 1), R, metal="dark_steel", gem="violet_gem", style="thorns")
add("gold_ring", "ring", (1, 1), R, metal="gold", style="signet")
add("amber_amulet", "amulet", (1, 1), A, metal="bronze", gem="amber", style="drop")
add("jade_amulet", "amulet", (1, 1), A, metal="bronze", gem="jade", style="disc")
add("garnet_amulet", "amulet", (1, 1), A, metal="gold", gem="red_gem", style="cluster")
add("moon_amulet", "amulet", (1, 1), A, metal="silver", gem="pale_gem", style="crescent")
add("lapis_amulet", "amulet", (1, 1), A, metal="gold", gem="blue_gem", style="tablet")
add("silver_amulet", "amulet", (1, 1), A, metal="silver", gem="pale_gem", style="sun")
add("elder_amulet", "amulet", (1, 1), A, metal="bone", gem="violet_gem", style="rune")
# Unique ones.
add("second_toll", "amulet", (1, 1), (4, 6, -10), metal="bronze", gem="ember", style="bell")
add("knucklebone_charm", "charm", (1, 1), (25, 10, -20), style="knucklebone")
add("antler_charm", "charm", (1, 2), (8, 8, -15), style="antler")
add("effigy_charm", "charm", (1, 3), (5, 8, -18), style="effigy")


# --- building -------------------------------------------------------------------------------------
def setup_parts():
    """Imports Blender and the parts, and adds the few materials the weapons don't have."""
    global bpy, np, Matrix, V, Image, item_look, wp, mesh, tube, ball, K
    import bpy, numpy as np
    from mathutils import Matrix, Vector as V
    from PIL import Image
    sys.path.insert(0, HERE)
    import item_look, weapon_parts as wp
    from weapon_parts import mesh, tube, ball, K
    wp.GEMS.update(yellow_gem=((.22, .15, .004), (.62, .48, .02)), amber=((.10, .030, .002), (.32, .13, .008)),
                   jade=((.020, .060, .032), (.085, .19, .11)))
    wp.HIDES.update(green_cloth=((.010, .019, .009), (.045, .075, .034), .95, 1), grey_cloth=((.020, .020, .021), (.088, .087, .088), .95, 1),
                    white_cloth=((.13, .12, .10), (.40, .37, .31), .92, 1))


# Shields -------------------------------------------------------------------------------------------
def shield(m, shape, field, rim, boss, emblem, second=None, split=None):
    zs_, ws_ = [p[0] for p in shape], [p[1] for p in shape]
    round_ = shape[0][1] < 1 and shape[-1][1] < 1 and len(shape) == 13
    # A top that goes back down, or ends wide, is closed by a straight or notched edge.
    tip = None
    if len(shape) > 2 and shape[-1][1] == 0:
        tip = shape[-1][0]
        if not round_:
            zs_, ws_ = zs_[:-1], ws_[:-1]
    bottom, top = zs_[0], zs_[-1]
    zz = np.linspace(bottom, top, 160)
    if round_:
        r = top / 2
        ws = np.sqrt(np.maximum(r * r - (zz - r) ** 2, 4))
    else:
        ws = np.interp(zz, zs_, ws_)
        ws = np.convolve(np.pad(ws, 3, "edge"), np.ones(7) / 7, "valid")
    outline = lambda z: float(np.interp(z, zz, ws))
    wide, mid = float(ws.max()), top * (.5 if round_ else .6)
    if field in ("black_leather",) and boss == "black_steel":
        mid = top * .55
    topline = lambda x: top + ((tip - top) * (1 - abs(x) / max(outline(top), 1)) if tip is not None and not round_ else 0)
    bulge = 75 if not round_ else 95

    def front(x, z):
        y = bulge * (1 - (x / (wide + 12)) ** 2)
        if round_:
            y -= 45 * ((z - mid) / wide) ** 2
        if emblem == "flutes":
            y += 9 * math.cos(x / 17)
        if emblem in ("ridge", "cross"):
            y += 12 * math.exp(-(x / 26) ** 2)
        return y

    dent = lambda x, z: 0 if emblem == "mirror" else 3.2 * math.sin(x / 23 + 2 * math.sin(z / 61)) * math.sin(z / 37 + x / 90) + 1.6 * math.sin(x / 9 + z / 13)
    on = lambda x, z, lift=0.0: (x, front(x, z) + lift, z)

    def line(pts, r, mat, lift=4, **more):
        p = []
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
            p += [on(x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, lift) for t in np.linspace(0, 1, 9)[:-1]]
        p.append(on(*pts[-1], lift))
        tube(p, r, mat, n=max(80, len(p) * 2), **more)

    def rivet(mat, x, z, r=11, lift=6):
        ball(mat, on(x, z, lift), r * 1.5, (1, .35, 1), 14); ball(mat, on(x, z, lift + 4), r, (1, .8, 1), 14)

    def circle(radius, r, mat, lift=8, cz=None, **more):
        cz = mid if cz is None else cz
        tube([on(radius * math.cos(t), cz + radius * math.sin(t), lift) for t in np.linspace(0, 2 * math.pi, 48)], r, mat, n=160, **more)

    # The face and the wooden back.
    n = 110
    for side, lift in ((1, 0), (-1, -18)):
        v, f, part = [], [], []
        for z in zz:
            w = outline(z)
            for x in np.linspace(-w, w, n):
                zc = z if z < top - 1 else topline(x)
                v.append((x, front(x, zc) + lift + (dent(x, zc) if side > 0 else 0), zc))
        for i in range(len(zz) - 1):
            for j in range(n - 1):
                q = (i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j)
                f.append(q if side < 0 else q[::-1])
                part.append(split == "halves" and j >= n // 2 or split == "quarters" and (j >= n // 2) != (zz[i] >= mid))
        v = np.array(v) * K
        if side > 0:
            mesh(v, [q for q, k in zip(f, part) if not k], m[field], .8)
            if second:
                mesh(v, [q for q, k in zip(f, part) if k], m[second], .8)
        else:
            mesh(v, f, m["dark_wood"], .6)

    # The rim, a bead inside it and rivets.
    bead = {"bronze": "steel", "bone": "black_steel", "gold": "silver"}.get(rim, "bronze")
    edge = np.linspace(bottom, top, 40)
    for s in (-1, 1):
        tube([(s * outline(z), front(outline(z), z) - 6, z) for z in edge], 19, m[rim], n=160, sides=10, crisp=35)
        inner = [(s * max(0, outline(z) - 27), z) for z in np.linspace(bottom + (top - bottom) * .04, top - 26, 30)]
        line(inner, 5.5, m[bead], 5)
        for z in np.linspace(bottom + (top - bottom) * .1, top - (top - bottom) * .07, 9):
            rivet(m["steel"], s * max(0, outline(z) - 12), z, 8, 10)
    for z_of, lift in ((topline, -6), (lambda x: bottom, -6)):
        w = outline(top if z_of is topline else bottom)
        if w > 15:
            tube([(x, front(x, z_of(x)) + lift, z_of(x)) for x in np.linspace(-w, w, 21)], 19, m[rim], n=90, sides=10, crisp=35)

    def dome(size=1.0, spike=True):
        c = mid
        y = front(0, c)
        tube([on(92 * size * math.cos(t), c + 92 * size * math.sin(t), 9) for t in np.linspace(0, 2 * math.pi, 48)], 13 * size, m["dark_steel"], n=140, sides=10, crisp=35)
        ball(m[boss], (0, y + 5, c), 66 * size, (1, .7, 1), 40)
        if spike:
            ball(m["iron"], (0, y + 50 * size, c), 26 * size, (1, .8, 1), 24)
            tube([(0, y + 60 * size, c), (0, y + 130 * size, c)], [17 * size, 1], m["steel"], n=20)
        for k in range(8):
            t = k * math.pi / 4 + math.pi / 8
            rivet(m[bead], 93 * size * math.cos(t), c + 93 * size * math.sin(t), 9 * size, 18)

    w = wide
    if emblem == "cross":
        for dx, dz, long in ((0, 1, top - mid - 55), (0, -1, (mid - bottom) * .72), (1, 0, w * .7), (-1, 0, w * .7)):
            ex, ez = dx * long, mid + dz * long
            line([(dx * 70, mid + dz * 70), (ex, ez)], (27, 16, 21), m["dark_steel"], 10, flat=.55)
            for s in (-1, 1):
                line([(ex - dx * 40, ez - dz * 40), (ex, ez), (ex + dx * 34 + s * dz * 34, ez + dz * 34 + s * dx * 34)], (15, 11, 4), m["dark_steel"], 12)
            line([(dx * 90, mid + dz * 90), (ex - dx * 20, ez - dz * 20)], 6, m["bronze"], 27)
            rivet(m["bronze"], ex, ez, 14, 24)
        dome()
    elif emblem == "stitches":
        circle(w * .62, 6, m["string"])
        for t in np.linspace(0, 2 * math.pi, 22, False):
            line([(w * .55 * math.cos(t), mid + w * .55 * math.sin(t)), (w * .7 * math.cos(t + .12), mid + w * .7 * math.sin(t + .12))], 6, m["string"], 10)
        dome(.8, False)
    elif emblem == "studrings":
        for radius, count in ((w * .76, 18), (w * .5, 10)):
            circle(radius, 7, m[bead])
            for t in np.linspace(0, 2 * math.pi, count, False):
                rivet(m["steel"], radius * math.cos(t), mid + radius * math.sin(t), 11, 14)
        dome(.95)
    elif emblem == "fur":
        rng = random.Random(3)
        for _ in range(900):
            a, d = rng.uniform(0, 2 * math.pi), math.sqrt(rng.random()) * w * .93
            x, z = d * math.cos(a), mid + d * math.sin(a)
            tube([on(x, z, 2), on(x + rng.uniform(-9, 9), z - rng.uniform(18, 40), 22)], [7, 1], m["fur"], sides=5, n=6)
        dome(.7)
    elif emblem == "beak":
        dome(.8, False)
        tube([(0, front(0, mid) + 55, mid + 30), (0, front(0, mid) + 115, mid - 40), (0, front(0, mid) + 100, mid - 140)], [38, 24, 2], m["black_steel"], n=30)
        for s in (-1, 1):
            rivet(m["ember"], s * 46, mid + 48, 15, 62)
            for k in range(5):
                line([(s * 80, mid + 40 - k * 42), (s * w * (.62 + .05 * k), mid + 120 - k * 68)], (15, 1), m["dark_steel"], 9)
    elif emblem == "spikedrim":
        circle(w * .66, 9, m["dark_steel"])
        for t in np.linspace(0, 2 * math.pi, 9, False):
            x, z = w * .9 * math.cos(t), mid + w * .9 * math.sin(t)
            tube([on(x, z, 0), (x * 1.34, front(x, z) + 40, mid + (z - mid) * 1.34)], [22, 1], m["steel"], n=16)
        dome(1.05)
    elif emblem == "runes":
        circle(w * .7, 8, m["dark_wood"]); circle(w * .82, 6, m["bone"])
        marks = ([(0, -30), (0, 30), (18, 12)], [(-14, 30), (12, 0), (-14, -30)], [(0, -30), (0, 30), (-18, 8), (18, -12)], [(-16, -28), (0, 30), (16, -28)])
        for k, t in enumerate(np.linspace(math.pi / 2, 2.5 * math.pi, 8, False)):
            x, z = w * .5 * math.cos(t), mid + w * .66 * math.sin(t)
            line([(x + a, z + b) for a, b in marks[k % 4]], 8, m["bone"], 10)
        dome(.75, False)
    elif emblem == "cords":
        for s in (-1, 1):
            line([(0, top - 60), (s * w * .7, mid + 40), (0, bottom + 60)], 11, m["string"], 10)
            for k in range(3):
                x, z = s * w * (.45 + .14 * k), bottom + 190 - k * 12
                tube([on(x, z + 60, 14), on(x + s * 6, z - 60, 26)], [6, 6], m["string"], n=10)
                ball(m["bone"], on(x + s * 6, z - 74, 26), 20, (.8, .8, 1.4))
        circle(w * .42, 10, m["bronze"])
        dome(.8, False)
    elif emblem == "mirror":
        circle(w * .82, 24, m["black_steel"], 4, sides=10, crisp=35); circle(w * .7, 8, m["silver"], 6)
        for t in np.linspace(0, 2 * math.pi, 12, False):
            rivet(m["blue_gem"] if int(round(t / (math.pi / 6))) % 3 == 0 else m["bronze"], w * .82 * math.cos(t), mid + w * .82 * math.sin(t), 16, 26)
        ball(m["blue_gem"], on(0, top - 45, 16), 30, (1, .7, 1), 10)
    elif emblem == "ribs":
        tube([on(0, top - 40, 16), on(0, bottom + 70, 16)], [22, 8], m["bone"], n=60)
        for k in range(6):
            z = top - 90 - k * (top - bottom) * .12
            for s in (-1, 1):
                a, b = s * outline(z - 20) * .88, z - 70
                line([(s * 12, z), (a * .65, z + 22), (a, b)], (20, 15, 4), m["bone"], 17)
        ball(m["pale_gem"], on(0, mid, 40), 58, (1, .8, 1.2), 12)
        circle(66, 10, m["black_steel"], 34)
    elif emblem == "eye":
        for t in np.linspace(0, 2 * math.pi, 16, False):
            long = w * (.92 if int(round(t / (math.pi / 8))) % 2 == 0 else .68)
            line([(105 * math.cos(t), mid + 105 * math.sin(t)), (long * math.cos(t), mid + long * math.sin(t))], (13, 2), m["silver"], 14)
        for s in (-1, 1):
            line([(-120, mid), (-60, mid + s * 48), (0, mid + s * 62), (60, mid + s * 48), (120, mid)], 14, m["silver"], 28)
        ball(m["ember"], on(0, mid, 26), 46, (1, .7, 1), 14)
        ball(m["black_steel"], on(0, mid, 56), 17, (.6, .5, 1.6))
    elif emblem == "chains":
        for a, b in (((-1, 1), (1, -1)), ((1, 1), (-1, -1))):
            for k, t in enumerate(np.linspace(0, 1, 17)):
                x, z = w * .72 * (a[0] + (b[0] - a[0]) * t), mid + w * .72 * (a[1] + (b[1] - a[1]) * t)
                q = np.linspace(0, 2 * math.pi, 16)
                d = np.array((b[0] - a[0], b[1] - a[1])) / math.hypot(b[0] - a[0], b[1] - a[1])
                c = np.array((x, z))
                tube([on(*(c + d * 30 * math.cos(u) + np.array((-d[1], d[0])) * 17 * math.sin(u)), 14 + (k % 2) * 8) for u in q], 8, m["steel"], n=32, sides=8)
        circle(w * .74, 7, m["iron"])
        dome(1.0)
    elif emblem == "planks":
        for x in np.linspace(-w * .66, w * .66, 5):
            h = math.sqrt(max(w * w - x * x, 0)) * .94
            line([(x, mid - h), (x, mid + h)], 3.5, m["dark_wood"], 2)
        circle(w * .5, 8, m["iron"])
        for t in np.linspace(0, 2 * math.pi, 8, False):
            rivet(m["steel"], w * .5 * math.cos(t), mid + w * .5 * math.sin(t), 11, 14)
        dome(1.15, False)
    elif emblem == "skull":
        y = front(0, mid)
        ball(m["bone"], (0, y + 20, mid + 35), 105, (1, .6, .95), 32)
        ball(m["bone"], (0, y + 36, mid - 62), 62, (1, .6, .8), 24)
        for s in (-1, 1):
            ball(m["black_leather"], (s * 42, y + 78, mid + 22), 30, (1, .5, .85))
            tube([(s * 82, y + 40, mid + 90), (s * 190, y + 46, mid + 135), (s * 180, y + 20, mid + 262)], [32, 22, 2], m["horn"], n=40)
        ball(m["black_leather"], (0, y + 84, mid - 22), 15, (.8, .5, 1.4))
        for x in (-30, -10, 10, 30):
            tube([(x, y + 72, mid - 68), (x, y + 70, mid - 108)], [8, 4], m["bone"], n=8, sides=8)
        line([(-w * .7, mid - 130), (0, bottom + 120), (w * .7, mid - 130)], 10, m["iron"])
    elif emblem == "chevrons":
        for k in range(2):
            z = mid + 40 - k * 190
            line([(-w * .86, z + 110), (0, z - 20), (w * .86, z + 110)], 26, m["bronze"], 9, flat=.45)
        for x in (-w * .5, 0, w * .5):
            rivet(m["steel"], x, top - 75, 20, 14)
    elif emblem == "ridge":
        line([(0, top - 30), (0, bottom + 60)], (20, 26, 6), m["iron"], 8)
        for z in (top - 150, mid - 190):
            line([(-outline(z) * .9, z), (outline(z) * .9, z)], 17, m["iron"], 9, flat=.5)
            for x in np.linspace(-outline(z) * .7, outline(z) * .7, 5):
                rivet(m["bronze"], x, z, 10, 20)
        dome(1.05)
    elif emblem == "crest":
        line([(-w * .66, top - 110), (w * .66, top - 110), (w * .52, mid - 60), (0, bottom + 190), (-w * .52, mid - 60), (-w * .66, top - 110)], 12, m["gold"], 10)
        line([(0, mid - 150), (0, mid + 165)], 20, m["gold"], 14, flat=.6)
        for s in (-1, 1):
            for k in range(4):
                line([(0, mid + 30 - k * 36), (s * (w * .48 - k * 14), mid + 150 - k * 50)], (17, 3), m["gold"], 13)
        ball(m["gold"], on(0, mid + 185, 22), 34)
        ball(m["red_gem"], on(0, mid + 30, 34), 26, (1, .7, 1), 8)
    elif emblem == "flutes":
        for x in np.linspace(-w * .6, w * .6, 5):
            line([(x * .8, bottom + 80), (x, top - 190 + (1 - abs(x) / w) * 120)], (4, 10, 2), m["steel"], 7)
        line([(-w * .8, mid + 130), (0, mid + 215), (w * .8, mid + 130)], 15, m["steel"], 12)
        for s in (-1, 0, 1):
            ball(m["steel"], on(s * 70, top - 110 - abs(s) * 50, 14), 22)
        dome(.85)
    elif emblem == "spikes":
        for s in (-1, 1):
            for z in (mid + 190, mid, mid - 220):
                x = s * outline(z) * .8
                tube([on(x, z, 0), (x * 1.45, front(x, z) + 80, z + 40)], [34, 1], m["dark_steel"], n=20)
                rivet(m["black_steel"], x, z, 30, 6)
            line([(s * w * .55, top - 80), (s * 60, mid + 60), (s * 90, mid - 200), (0, bottom + 90)], 13, m["dark_steel"], 10)
        ball(m["black_steel"], on(0, mid, 15), 80, (1, .55, 1), 8)
        for s in (-1, 1):
            tube([on(s * 70, mid + 70, 30), (s * 150, front(0, mid) + 60, mid + 200)], [30, 1], m["black_steel"], n=20)
            ball(m["ember"], on(s * 36, mid + 12, 72), 19, (1.3, .6, .8))


# Cloaks --------------------------------------------------------------------------------------------
def cloak(m, cloth, length, width, hem, trim, clasp, extra):
    rng = random.Random(length * 7 + width)
    n, rows = 100, 90
    neck = 82

    def half(t):                     # t: 0 at the shoulders, 1 at the hem
        return neck + (width - neck) * min(1, t / .16) ** .6 * (.78 + .22 * t)

    def low(u):                      # u: -1 to 1 across
        down = {"even": 0, "wavy": 18 * math.sin(u * 8), "scallop": 34 * abs(math.sin(u * 7.9)),
                "ragged": 30 * abs(math.sin(u * 17)) + 18 * math.sin(u * 41),
                "torn": 85 * abs(math.sin(u * 6.3 + 1)) ** 3 + 30 * abs(math.sin(u * 23))}[hem]
        return -down - 30 * (1 - u * u)

    def at(u, t, lift=0.0):
        z = length * (1 - t) + low(u) * t ** 6
        folds = (16 + 34 * t) * math.sin(u * 9.5 + 1.2 * math.sin(t * 2)) * min(1, t * 3)
        return (u * half(t), 62 * (1 - u * u) + folds + lift, z + (24 * (1 - u * u) - 24) * max(0, 1 - t * 8))

    v = [at(u, t) for t in np.linspace(0, 1, rows) for u in np.linspace(-1, 1, n)]
    f = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(rows - 1) for j in range(n - 1)]
    mesh(np.array(v) * K, f, m[cloth], .7)

    def path(points, r, mat, lift=6, **more):
        p = []
        for (a, b), (c, d) in zip(points, points[1:]):
            p += [at(a + (c - a) * s, b + (d - b) * s, lift) for s in np.linspace(0, 1, 12)[:-1]]
        p.append(at(*points[-1], lift))
        tube(p, r, mat, n=max(80, len(p)), **more)

    edge = m[trim or cloth]
    for u in (-1, 1):
        path([(u, t) for t in np.linspace(0, 1, 8)], 13 if trim else 9, edge, 2)
    path([(u, 1) for u in np.linspace(-1, 1, 60)], 13 if trim else 9, edge, 4)
    if trim:
        path([(u, .9) for u in np.linspace(-.92, .92, 30)], 6, edge, 8)
    path([(u, .0) for u in np.linspace(-1, 1, 12)], 22, m[trim or cloth], 6)

    for s in (-1, 1):                                                   # the clasps and their chain
        x, y, z = at(s * .92, .025, 30)
        ball(m[clasp], (x, y, z), 36, (1, .55, 1), 20); ball(m["black_steel"], (x, y + 20, z), 15, (1, .7, 1))
    for k in range(13):
        s = k / 12 * 2 - 1
        x, y, z = at(s * .8, .03 + .055 * (1 - s * s), 40)
        ball(m[clasp if clasp != "ember" else "dark_steel"], (x, y, z), 12)

    if "hood" in extra:                                                  # an empty hood with a dark opening
        x, y, z = at(0, 0)
        ball(m[cloth], (0, y - 40, z + 5), 125, (1.1, .6, 1.0), 32)
        ball(m["black_leather"], (0, y + 24, z - 8), 80, (.95, .45, 1.05), 32)
        tube([(88 * math.cos(a), y + 62, z - 8 + 96 * math.sin(a)) for a in np.linspace(-.25 * math.pi, 1.25 * math.pi, 30)], 24, edge, n=80)
        tube([(0, y - 20, z + 120), (0, y + 10, z + 165)], [42, 6], m[cloth], n=14)
    if "strap" in extra:
        path([(-.85, .06), (.55, .5)], 17, m["tan_leather"], 16, flat=.5)
        x, y, z = at(.55, .5, 26); ball(m["bronze"], (x, y, z), 30, (1, .5, 1))
    if "furmantle" in extra or cloth == "fur":
        deep = .24 if "furmantle" in extra else 0
        for i in range(2400 if cloth == "fur" else 1200):
            u, t = rng.uniform(-1, 1), rng.random() * (deep if i % 2 or cloth != "fur" else 1)
            x, y, z = at(u, t, 6)
            long = rng.uniform(30, 62)
            tube([(x, y, z), (x + u * 18 + rng.uniform(-10, 10), y + 22, z - long)], [9, 1], m["fur"], sides=5, n=6)
    if "fangs" in extra:
        for k in range(5):
            x, y, z = at((k - 2) * .22, .24 - .02 * abs(k - 2), 34)
            tube([(x, y, z), (x, y + 8, z - 62)], [14, 1], m["bone"], n=10)
    if "feathers" in extra:
        for row in range(7):
            count = 7 + row
            for k in range(count):
                u, t = (k + .5) / count * 1.96 - .98, .08 + row * .128
                x, y, z = at(u, t, 14)
                x2, y2, z2 = at(u * 1.02, min(1.02, t + .17), 24)
                tube([(x, y, z), ((x + x2) / 2, y2 + 6, (z + z2) / 2), (x2, y2, z2)], [6, 22, 1], m["black_steel" if (row + k) % 3 == 0 else "black_leather"], sides=8, flat=.25, n=14)
    if "signs" in extra:
        for u in (-.55, 0, .55):
            path([(u, .66), (u - .1, .74), (u, .82), (u + .1, .74), (u, .66)], 8, m["leather"], 10)
        path([(0, .3), (0, .55)], 9, m["leather"], 10); path([(-.25, .39), (.25, .39)], 9, m["leather"], 10)
    if "cord" in extra:
        for s in (-1, 1):
            path([(s * .7, .04), (s * .22, .3), (s * .3, .6)], 11, m["string"], 22)
            x, y, z = at(s * .3, .64, 22); ball(m["string"], (x, y, z), 24, (.8, .8, 1.5))
        x, y, z = at(0, .24, 24); ball(m["bronze"], (x, y, z), 36, (1, .4, 1))
    if "stars" in extra:
        for i in range(34):
            x, y, z = at(rng.uniform(-.85, .85), rng.uniform(.18, .86), 12)
            r = rng.uniform(10, 19)
            for dx, dz in ((1, 0), (0, 1)):
                tube([(x - dx * r * 1.6, y, z - dz * r * 1.6), (x, y + 4, z), (x + dx * r * 1.6, y, z + dz * r * 1.6)], [1, r * .4, 1], m["silver"], sides=8, n=10)
    if "bones" in extra:
        for k in range(7):
            u = (k - 3) / 3.4
            x, y, z = at(u, .34 + .07 * (k % 2), 20)
            path([(u, .1), (u, .34 + .07 * (k % 2))], 4, m["string"], 14)
            tube([(x - 6, y + 8, z), (x + 6, y + 8, z - 85)], [13, 9], m["bone"], n=10)
            ball(m["bone"], (x - 6, y + 8, z), 19); ball(m["bone"], (x + 6, y + 8, z - 85), 15)
    if "sun" in extra:
        x, y, z = at(0, .42, 18)
        ball(m["gold"], (x, y, z), 52, (1, .35, 1), 24)
        for k, a in enumerate(np.linspace(0, 2 * math.pi, 14, False)):
            long = 135 if k % 2 == 0 else 100
            tube([(x + 55 * math.cos(a), y, z + 55 * math.sin(a)), (x + long * math.cos(a), y - 6, z + long * math.sin(a))], [12, 1], m["gold"], n=8)
    if "studs" in extra:
        for row, t in enumerate((.26, .44, .62, .78)):
            for k in range(8 + row % 2):
                x, y, z = at((k + .5) / (8 + row % 2) * 1.7 - .85, t, 12)
                ball(m["steel"], (x, y, z), 14, (1, .7, 1))
    if "chainhem" in extra:
        for k in range(34):
            x, y, z = at(k / 33 * 1.96 - .98, .975, 16)
            q = np.linspace(0, 2 * math.pi, 16)
            tube([(x + 17 * math.cos(a), y + (k % 2) * 8, z + 24 * math.sin(a)) for a in q], 7, m["steel"], n=24, sides=8)
    if "scales" in extra:
        for row in range(13):
            for k in range(11):
                u, t = (k + .25 + .5 * (row % 2)) / 11 * 1.9 - .95, .1 + row * .068
                x, y, z = at(u, t, 8)
                ball(m["bronze" if (row * 3 + k) % 7 == 0 else "dark_steel"], (x, y, z), half(t) / 9.5, (1, .3, 1.15), 12)
    if "lames" in extra:
        for row, t in enumerate((.2, .42, .64)):
            path([(u, t + .03 * u * u) for u in np.linspace(-.9, .9, 20)], 30, m["iron"], 6, flat=.3)
    if "collar" in extra:
        for row, (t, r) in enumerate(((.02, 34), (.1, 28))):
            path([(u, t + (.1 + row * .06) * (1 - u * u)) for u in np.linspace(-.82, .82, 20)], r, m[clasp], 26 - row * 6, flat=.4)
        for k in range(7):
            u = (k - 3) / 4
            x, y, z = at(u, .06 + .08 * (1 - u * u), 56)
            ball(m["bronze"], (x, y, z), 13)
    if "pauldrons" in extra:
        metal = "black_steel" if "spikes" in extra else "steel" if clasp == "steel" else "worn_steel"
        for s in (-1, 1):
            x, y, z = at(s * .82, .07, 20)
            for k in range(3):
                ball(m[metal], (x + s * k * 16, y - k * 4, z - k * 46), 92 - k * 12, (1.05, .65, .6), 24)
            tube([(x - 60, y + 58, z + 24), (x, y + 68, z + 34), (x + 60, y + 58, z + 24)], 10, m["bronze"], n=30)
            if "spikes" in extra:
                for dx in (-36, 30):
                    tube([(x + s * dx, y + 20, z + 40), (x + s * (dx + 60), y + 40, z + 175)], [22, 1], m["dark_steel"], n=10)
    if "cross" in extra:
        path([(0, .32), (0, .82)], 26, m["red_rags"], 10, flat=.35)
        path([(-.42, .47), (.42, .47)], 26, m["red_rags"], 12, flat=.35)
    if "spikes" in extra:
        x, y, z = at(0, .2, 40)
        ball(m["iron"], (x, y, z), 56, (1, .5, 1), 8)
        for s in (-1, 1):
            ball(m["ember"], (x + s * 20, y + 28, z + 8), 11)


# Jewellery -----------------------------------------------------------------------------------------
def band(m, metal, radius=160, thick=25, cord=True):
    a = np.linspace(0, 2 * math.pi, 240)
    tube([(radius * math.cos(t), 0, radius * math.sin(t)) for t in a], thick, m[metal], sides=24, n=480)
    if cord:
        for side in (-1, 1):
            for phase in (0, math.pi):
                tube([((radius + 9 * math.cos(16 * t + phase)) * math.cos(t), side * (thick + 2) + 9 * math.sin(16 * t + phase),
                       (radius + 9 * math.cos(16 * t + phase)) * math.sin(t)) for t in a], 8, m[metal], sides=10, n=900)


def ring(m, metal, style, gem=None):
    a = np.linspace(0, 2 * math.pi, 240)
    loop = np.linspace(0, 2 * math.pi, 60)
    c = np.array((0, 30, 212))
    around = lambda rx, rz, y, r, mat: tube([c + (rx * math.cos(t), y, rz * math.sin(t)) for t in loop], r, mat, n=120)
    if style == "riveted":
        band(m, metal, thick=42, cord=False)
        for s in (-1, 1):
            tube([(168 * math.cos(t), s * 38, 168 * math.sin(t)) for t in a], 13, m["dark_steel"], n=480)
        for t in np.linspace(0, 2 * math.pi, 14, False):
            ball(m["steel"], (192 * math.cos(t), 24, 192 * math.sin(t)), 19)
    elif style == "knuckles":
        for k, t in enumerate(np.linspace(0, 2 * math.pi, 14, False)):
            tube([(165 * math.cos(t + d), 0, 165 * math.sin(t + d)) for d in np.linspace(-.17, .17, 5)], [40, 25, 24, 25, 40], m["bone"], n=30)
            ball(m["black_leather"], (165 * math.cos(t + .22), 0, 165 * math.sin(t + .22)), 27)
        ball(m["bone"], c - (0, 22, 30), 62, (1, .7, .85))
        for s in (-1, 1):
            ball(m["black_leather"], c + (s * 24, 22, -26), 13)
    elif style == "signet":
        band(m, metal, thick=36)
        ball(m[metal], c - (0, 25, 24), 96, (1.05, .7, .85), 32)
        around(72, 60, 40, 13, m[metal])
        ball(m["bronze"], c + (0, 24, 0), 56, (1, .4, .85), 24)
        for t in np.linspace(0, 2 * math.pi, 8, False):
            tube([c + (0, 50, 0), c + (48 * math.cos(t), 48, 40 * math.sin(t))], [8, 3], m["gold"], n=8)
    else:
        band(m, metal, thick=30 if style in ("split", "thorns") else 25, cord=style == "claws")
        for s in (-1, 1):
            for y in (-24, 24):
                flare = 2.4 if style == "split" else 1.3
                tube([(s * 150, y, 75), (s * 118, y * flare, 145), (s * 60, y * flare, 182), (s * 30, y, 186)], [6, 17, 15, 7], m[metal], n=50)
            if style in ("claws", "square"):
                ball(m[metal], (s * 122, 36, 133), 17); ball(m["silver"], (s * 122, 48, 133), 8)
        ball(m[metal], c + (0, -18, -12), 80, (1, .62, .82), 32)
        sides = {"square": 4, "claws": 10, "cabochon": 32, "split": 8, "thorns": 6}[style]
        if style == "square":
            tube([c + (84 * x, 14, 68 * z) for x, z in ((1, 0), (0, 1), (-1, 0), (0, -1), (1, 0))], 13, m[metal], n=80, crisp=35)
        else:
            around(70, 58, 14, 11, m[metal])
        ball(m[gem], c + (0, 26, 0), 62, (1.0, .72, .82), sides)
        if style in ("claws", "square"):
            for k in range(4):
                t = math.pi / 4 + k * math.pi / 2
                p = lambda r, y: c + (r * math.cos(t), y, r * .82 * math.sin(t))
                tube([p(86, 4), p(70, 48), p(45, 62)], [15, 11, 5], m[metal], n=30)
        if style == "claws":
            for k in range(14):
                t = k * math.pi / 7
                ball(m[metal], c + (84 * math.cos(t), 2, 70 * math.sin(t)), 9)
        if style == "cabochon":
            around(86, 72, 4, 9, m[metal])
            for s in (-1, 1):
                ball(m[gem], (s * 122, 40, 133), 25)
        if style == "split":
            for s in (-1, 1):
                ball(m[metal], c + (s * 92, 8, 0), 22); ball(m[gem], c + (s * 92, 24, 0), 13)
        if style == "thorns":
            for t in np.linspace(.2, 2 * math.pi + .2, 11, False):
                base = np.array((168 * math.cos(t), 14, 168 * math.sin(t)))
                tube([base, base * 1.34 + (0, 8, 0)], [20, 1], m[metal], n=8)
            for t in np.linspace(0, 2 * math.pi, 6, False):
                tube([c + (72 * math.cos(t), 12, 60 * math.sin(t)), c + (125 * math.cos(t), 2, 100 * math.sin(t))], [16, 1], m[metal], n=8)


def amulet(m, metal, gem, style):
    links = "string" if metal == "bone" else "silver" if metal == "silver" else "gold" if metal == "gold" else "bronze"
    for s in (-1, 1):                                                   # the chain
        for k in range(12):
            t = k / 11
            x, z = s * (18 + 150 * math.sin(t * math.pi * .72)), 160 + 250 * t ** .8
            tube([(x + 17 * math.cos(a), (k % 2) * 8 * math.cos(a), z + (22 if k % 2 == 0 else 14) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16)], 7, m[links], n=24, sides=8)
    tube([(30 * math.cos(a), 6, 140 + 34 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 24)], 11, m[metal], n=40)
    loop = np.linspace(0, 2 * math.pi, 64)
    circle = lambda rx, rz, r, y=10, cz=0.0: tube([(rx * math.cos(t), y, cz + rz * math.sin(t)) for t in loop], r, m[metal], n=140)
    beads = lambda rx, rz, count, r, mat, y=24, cz=0.0: [ball(m[mat], (rx * math.cos(t), y, cz + rz * math.sin(t)), r) for t in np.linspace(0, 2 * math.pi, count, False)]
    if style == "drop":
        tube([(0, 10, 118), (78, 10, 0), (68, 10, -66), (0, 10, -108), (-68, 10, -66), (-78, 10, 0), (0, 10, 118)], 17, m[metal], n=160)
        ball(m[gem], (0, 10, -24), 72, (.95, .6, 1.12), 14)
        for k in range(3):
            tube([(0, 16, 132 - k * 4), ((k - 1) * 40, 58, 40)], [13, 4], m[metal], n=10)
    elif style == "disc":
        ball(m[gem], (0, 4, 0), 112, (1, .28, 1), 48)
        circle(112, 112, 16); circle(52, 52, 11, 36); beads(82, 82, 12, 10, metal, 34)
        ball(m[metal], (0, 38, 0), 26)
    elif style == "cluster":
        circle(96, 112, 14); ball(m[metal], (0, -10, 0), 92, (1, .3, 1.15), 32)
        ball(m[gem], (0, 30, 6), 52, (.9, .7, 1.2), 8)
        for x, z in ((0, 92), (68, 46), (68, -46), (0, -92), (-68, -46), (-68, 46)):
            ball(m[gem], (x, 24, z), 26, (1, .8, 1), 8); circle_at = [(x + 30 * math.cos(t), 22, z + 30 * math.sin(t)) for t in loop]
            tube(circle_at, 7, m[metal], n=60)
    elif style == "crescent":
        outer = [(130 * math.cos(t), 10, 130 * math.sin(t)) for t in np.linspace(math.pi * .92, math.pi * 2.08, 40)]
        tube(outer, [3, 28, 40, 28, 3], m[metal], flat=.5, n=100)
        circle(52, 52, 12, 14, -8); ball(m[gem], (0, 14, -8), 48, (1, .7, 1), 32)
        for x in (-70, 70):
            tube([(x, 10, -105), (x, 14, -170)], 5, m[metal], n=8); ball(m[gem], (x, 14, -178), 19)
    elif style == "tablet":
        corners = [(-82, 10, 112), (82, 10, 112), (82, 10, -82), (0, 10, -125), (-82, 10, -82), (-82, 10, 112)]
        tube(corners, 17, m[metal], n=200, crisp=35)
        ball(m[gem], (0, -4, 0), 96, (.95, .34, 1.15), 4)
        ball(m[gem], (0, 6, 0), 78, (1, .35, 1.3), 32)
        for x, z in ((-82, 112), (82, 112), (82, -82), (-82, -82), (0, -125)):
            ball(m[metal], (x, 22, z), 22)
        tube([(0, 40, 60), (0, 40, -60)], 9, m[metal], n=10)
        for s in (-1, 1):
            tube([(0, 40, 0), (s * 44, 36, 40)], 8, m[metal], n=8)
    elif style == "sun":
        for k, t in enumerate(np.linspace(0, 2 * math.pi, 16, False)):
            long = 150 if k % 2 == 0 else 112
            tube([(68 * math.cos(t), 8, 68 * math.sin(t)), (long * math.cos(t), 4, long * math.sin(t))], [24, 1], m[metal], flat=.45, n=12)
        ball(m[metal], (0, 6, 0), 80, (1, .38, 1), 32); circle(58, 58, 10, 36); ball(m[gem], (0, 34, 0), 36, (1, .7, 1), 8)
    elif style == "bell":                                              # a cracked bell
        profile = [(108, 26), (96, 58), (60, 72), (0, 78), (-55, 90), (-88, 112), (-108, 130)]
        tube([(0, 0, z) for z, _ in profile], [r for _, r in profile], m[metal], sides=48, flat=.62, n=160)
        for z, rx, thick in ((-108, 128, 17), (-70, 100, 8), (62, 72, 8)):
            tube([(rx * math.cos(t), rx * .62 * math.sin(t), z) for t in loop], thick, m["dark_steel"], n=140)
        ball(m["dark_steel"], (0, 6, -152), 36)
        crack = [(18, 100), (-6, 62), (22, 30), (-4, -4), (30, -42), (14, -72), (40, -108)]
        tube([(x, .62 * (58 if z > 80 else 76 if z > -30 else 98) + 4, z) for x, z in crack], [3, 9, 8, 11, 9, 11, 13], m[gem], n=90)
    elif style == "rune":
        ball(m[metal], (0, 0, -10), 120, (1, .26, 1.08), 11)
        circle(96, 104, 7, 30, -10)
        for pts in (((0, -82), (0, 62)), ((0, 30), (48, 66)), ((0, 30), (-48, 66)), ((-38, -46), (38, -6))):
            tube([(x, 38, z - 10) for x, z in pts], 11, m["black_leather"], n=10)
        ball(m[gem], (0, 40, -10), 23, (1, .8, 1), 8)
        for s in (-1, 1):
            tube([(s * 95, 6, -78), (s * 128, 8, -175)], [20, 1], m["bone"], n=12)


def charm(m, style):
    wind = lambda z0, z1, r, turns, mat, thick: tube([(r * math.cos(t), r * math.sin(t), z0 + (z1 - z0) * t / (turns * 2 * math.pi)) for t in np.linspace(0, turns * 2 * math.pi, turns * 24)], thick, mat, n=turns * 30)
    if style == "knucklebone":
        tube([(0, 0, -105), (0, 0, -60), (0, 0, 0), (0, 0, 60), (0, 0, 105)], [50, 42, 30, 42, 52], m["bone"], n=60, flat=.8)
        for x, z in ((-38, 112), (38, 112), (-34, -112), (34, -112)):
            ball(m["bone"], (x, 0, z), 46, (1, .85, .9))
        wind(-32, 32, 34, 5, m["red_rags"], 9)
        tube([(0, 30, 8), (60, 45, -40), (78, 45, -135)], [8, 7, 6], m["string"], n=30)
        ball(m["iron"], (80, 45, -150), 24); ball(m["pale_gem"], (0, 34, 92), 16, (1, .7, 1), 8)
    elif style == "antler":
        tube([(30, 0, 0), (0, 0, 180), (-20, 0, 400), (25, 0, 610), (10, 0, 760)], [44, 38, 33, 22, 3], m["horn"], n=90)
        for a, b, c, r in (((-10, 260), (-110, 340), (-130, 470), 26), ((-8, 440), (90, 520), (108, 660), 22), ((14, 120), (105, 170), (128, 270), 24)):
            tube([(a[0], 0, a[1]), (b[0], 14, b[1]), (c[0], 6, c[1])], [r, r * .7, 2], m["bone"], n=40)
        ball(m["bone"], (30, 0, 0), 56, (1, .9, .75))
        tube([(46 * math.cos(t), 46 * math.sin(t), 190 + 90 * t / 30) for t in np.linspace(0, 30, 200)], 10, m["leather"], n=300)
        for x, z, d in ((-55, 205, -1), (62, 190, 1)):
            tube([(x * .5, 36, z + 60), (x, 46, z - 50)], 5, m["string"], n=10)
            tube([(x, 46, z - 50), (x + d * 20, 46, z - 110), (x + d * 28, 40, z - 180)], [4, 24, 1], m["grey_wood"], flat=.25, n=20)
        ball(m["green_gem"], (-6, 44, 330), 34, (1, .7, 1.3), 8)
    else:                                                               # a tied straw and wood figure
        ball(m["pale_wood"], (0, 0, 620), 92, (1, .85, 1.1), 24)
        for s in (-1, 1):
            ball(m["black_leather"], (s * 33, 74, 635), 15)
            tube([(s * 30, 30, 700), (s * 95, 20, 760), (s * 82, 10, 850)], [20, 12, 1], m["horn"], n=30)
        tube([(-28, 80, 580), (28, 80, 580)], 6, m["black_leather"], n=10)
        tube([(0, 0, 540), (0, 0, 280)], [62, 56], m["wood"], n=30)
        tube([(-190, 0, 400), (0, 12, 470), (190, 0, 400)], [22, 40, 22], m["grey_wood"], n=60)
        rng = random.Random(5)
        for _ in range(150):
            a, r = rng.uniform(0, 2 * math.pi), rng.uniform(.3, 1)
            tube([(40 * math.cos(a), 34 * math.sin(a), 300), (120 * r * math.cos(a), 80 * r * math.sin(a), rng.uniform(20, 90))], [9, 5], m["string"], sides=6, n=8)
            if _ < 40:
                tube([(s := (-1) ** _ * 185, 0, 402), (s * 1.08 + rng.uniform(-22, 22), rng.uniform(-20, 20), rng.uniform(300, 350))], [7, 3], m["string"], sides=6, n=8)
        for z, r in ((530, 72), (300, 66)):
            wind(z - 22, z + 22, r, 4, m["red_rags"], 12)
        for t in (-1, 1):
            tube([(t * 62, 56, 520), (0, 68, 430), (-t * 58, 56, 330)], 11, m["leather"], n=30)
        ball(m["iron"], (0, 80, 430), 30, (1, .45, 1), 8); ball(m["ember"], (0, 94, 430), 13)


BUILD = {}


def render(name, folder=None, samples=120):
    setup_parts()
    BUILD.update(shield=shield, cloak=cloak, ring=ring, amulet=amulet, charm=charm)
    kind, cells, (lean, tilt, yaw), spec = ITEMS[name]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"; scene.cycles.device = "CPU"
    scene.render.threads_mode, scene.render.threads = "FIXED", 1
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("world"); scene.world.use_nodes = True
    BUILD[kind](wp.Materials(), **spec)
    parts = list(scene.objects)
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[-1]
    bpy.ops.object.convert(target="MESH"); bpy.ops.object.join()
    obj = bpy.context.object; bpy.ops.object.transform_apply()
    p = np.array([v.co[:] for v in obj.data.vertices])
    turn = Matrix.Rotation(math.radians(-lean), 3, "Y") @ Matrix.Rotation(math.radians(tilt), 3, "X") @ Matrix.Rotation(math.radians(180 + yaw), 3, "Z")
    turn = np.array(turn)
    low, high = p.min(0), p.max(0)
    middle = turn @ ((low + high) / 2)
    q = p @ turn.T - middle
    far = 6 * max(high - low)
    obj.matrix_world = Matrix.Translation(V(-middle)) @ Matrix(turn.tolist()).to_4x4()
    seen = q[:, ::2] / (q[:, 1:2] + far)
    lo, hi = seen.min(0), seen.max(0)
    w, h = cells[0] * 64, cells[1] * 64
    step = max((hi[0] - lo[0]) / (w * .92), (hi[1] - lo[1]) / (h * .94))
    cam = bpy.data.cameras.new("c"); cam.sensor_fit, cam.sensor_width = "HORIZONTAL", 36
    cam.lens = 36 / (step * w); cam.shift_x, cam.shift_y = (lo + hi) / 2 / (step * w)
    eye = bpy.data.objects.new("c", cam); scene.collection.objects.link(eye); scene.camera = eye
    eye.location, eye.rotation_euler = (0, -far, 0), (math.pi / 2, 0, 0)
    item_look.lights(scene, (0, 0, 0), h)
    scene.render.resolution_x, scene.render.resolution_y = w * 3, h * 3
    scene.cycles.samples = samples
    path = os.path.join(tempfile.mkdtemp(), "i.png"); scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    folder = folder or os.path.join(ASSETS, "armour" if kind in ("shield", "cloak") else "jewellery")
    os.makedirs(folder, exist_ok=True)
    item_look.finish(Image.open(path), w, h).save(os.path.join(folder, name + ".png"), optimize=True)


def sheet(path):
    """All pictures that are made, twice their size, one row or more for each kind."""
    from PIL import Image, ImageDraw
    rows, x, y, tall, last = [], 10, 10, 0, None
    for name, (kind, cells, _, _) in ITEMS.items():
        file = os.path.join(ASSETS, "armour" if kind in ("shield", "cloak") else "jewellery", name + ".png")
        if not os.path.exists(file):
            continue
        im = Image.open(file)
        im = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
        box = max(im.width, 150)
        if (last and kind != last) or x + box > 1600:
            x, y, tall = 10, y + tall + 34, 0
        rows.append((im, x + (box - im.width) // 2, y, name, x, box))
        x, tall, last = x + box + 10, max(tall, im.height), kind
    out = Image.new("RGB", (1610, y + tall + 34), (24, 26, 36))
    d = ImageDraw.Draw(out)
    bottoms = {}
    for im, _, y_, *_ in rows:
        bottoms[y_] = max(bottoms.get(y_, 0), im.height)
    for im, x_, y_, name, left, box in rows:
        out.paste(im, (x_, y_), im)
        d.text((left + box / 2, y_ + bottoms[y_] + 6), name.replace("_", " ").title(), fill=(200, 190, 160), anchor="ma", font_size=13)
    out.save(path)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["sheet"]:
        sheet(args[1])
        sys.exit()
    if args[:1] == ["one"]:
        render(args[1])
        sys.exit()
    unknown = set(args) - set(ITEMS)
    if unknown:
        sys.exit("No such item: " + ", ".join(unknown))

    def one(name):
        done = subprocess.run([sys.executable, os.path.abspath(__file__), "one", name], capture_output=True, text=True)
        print(name, "done" if done.returncode == 0 else "FAILED\n" + done.stderr[-1500:], flush=True)

    with ThreadPoolExecutor(os.cpu_count()) as pool:
        list(pool.map(one, args or ITEMS))
