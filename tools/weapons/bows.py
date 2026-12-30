"""Bows and crossbows, strung and at rest. Sizes are in thousandths of a tile."""
import math
import numpy as np
from weapon_parts import *
from . import weapon

bow_ = lambda cells=(2, 6), length=1200: weapon("bow", cells, length // 2, "two_handed", front=-1)
cross_ = lambda cells=(2, 5): weapon("crossbow", cells, 220, "two_handed", front=-1)


def limbs(m, length, mat="wood", depth=170, width=22, recurve=0.0, flat=.7, shape=None):
    """Both limbs of a bow as one bent stave. Returns the two tips."""
    t = np.linspace(-1, 1, 25)
    x = depth * (1 - np.abs(t) ** 1.8)
    if recurve:
        x = x + recurve * np.clip((np.abs(t) - .72) / .28, 0, 1) ** 2
    if shape:
        x = x + shape(t)
    pts = [(float(a), 0, float((b + 1) * length / 2)) for a, b in zip(x, t)]
    tube(pts, [width * .4, width * .75, width, width * 1.1, width, width * .75, width * .4], m[mat], 12, flat, n=110)
    return pts[0], pts[-1], pts


def string(m, a, b, mat="string", r=3.6):
    tube([(a[0], 0, a[2]), (b[0], 0, b[2])], r, m[mat], 6, n=8)


def bowgrip(m, length, depth, wrap_="leather", width=22, long_=200, band_=None):
    wound([(depth, 0, length / 2 - long_ / 2), (depth, 0, length / 2 + long_ / 2)], width * 1.15 + 2, m[wrap_], 15, 4, cross=True)
    if band_:
        for z in (length / 2 - long_ / 2 - 6, length / 2 + long_ / 2 + 6):
            band(m[band_], 0, 1, 1) if False else ring(m[band_], (depth, 0, z), width * 1.2, 6, axis=(0, 0, 1))


def nocks(m, a, b, mat="horn", size=30):
    cone(m[mat], (a[0], 0, a[2] + 8), (a[0] + 14, 0, a[2] - size), 13, 8)
    cone(m[mat], (b[0], 0, b[2] - 8), (b[0] + 14, 0, b[2] + size), 13, 8)


def plain(m, length=1200, mat="wood", depth=170, width=22, wrap_="leather", recurve=0.0, nock="horn", **more):
    a, b, pts = limbs(m, length, mat, depth, width, recurve, **more)
    string(m, a, b)
    bowgrip(m, length, depth + (more.get("shape")(np.array([0.0]))[0] if more.get("shape") else 0), wrap_, width)
    if nock:
        nocks(m, a, b, nock)
    return a, b, pts


@bow_()
def hunting_bow(m):
    plain(m, 1200, "pale_wood", 180, 22, "tan_leather")


@bow_((2, 5), 940)
def short_bow(m):
    plain(m, 940, "wood", 170, 23, "leather")


@bow_()
def yew_bow(m):
    a, b, pts = plain(m, 1280, "red_wood", 200, 23, "black_leather")
    tube([(p[0] + 17, 0, p[2]) for p in pts[2:-2]], [3, 10, 3], m["pale_wood"], 8, .9, n=90)


@bow_((2, 5), 960)
def recurve_bow(m):
    plain(m, 960, "dark_wood", 190, 24, "red_rags", recurve=120)


@bow_((2, 5), 900)
def horn_bow(m):
    a, b, pts = plain(m, 900, "horn", 170, 34, "tan_leather", recurve=90, nock="bone")
    for i in (4, 6, 8, 16, 18, 20):
        ring(m["string"], pts[i], 33, 6, axis=(.2, 0, 1))


@bow_((2, 8), 1600)
def longbow(m):
    plain(m, 1600, "grey_wood", 180, 24, "leather")


@bow_()
def raven_bow(m):
    a, b, pts = plain(m, 1180, "black_steel", 190, 23, "black_leather", recurve=60, nock="black_steel")
    for k, dz in enumerate((-90, -40, 60, 110)):
        feather(m["black_steel"], (210, 590 + dz), 170 - k * 14, 46, 62 if dz < 0 else 112, -k * 3 - 6)
    ball(m["ember"], (190, -30, 590), 9)


@bow_()
def bone_bow(m):
    a, b, pts = limbs(m, 1180, "bone", 200, 27)
    string(m, a, b, "string", 4)
    bowgrip(m, 1180, 200, "black_leather", 27)
    for i in range(3, 22, 2):
        if 9 <= i <= 15:
            continue
        x, y, z = pts[i]
        cone(m["bone"], (x + 14, 0, z), (x + 82, 0, z + (34 if z > 590 else -34)), 14, 6)
    ball(m["bone"], (a[0], 0, a[2]), 24); ball(m["bone"], (b[0], 0, b[2]), 24)


@bow_((2, 7), 1400)
def wardens_bow(m):
    a, b, pts = plain(m, 1400, "dark_wood", 180, 29, "blue_rags", nock=None)
    for p, q in ((pts[0], pts[3]), (pts[-1], pts[-4])):
        tube([p, q], [20, 30], m["iron"], 6, .8)
        ball(m["iron"], (p[0], 0, p[2]), 24)
    for i in (7, 17):
        ring(m["iron"], pts[i], 33, 9, axis=(.3, 0, 1))


@bow_()
def thorn_bow(m):
    a, b, pts = plain(m, 1200, "dark_wood", 180, 19, "rags", shape=lambda t: 24 * np.sin(t * 9) * (np.abs(t) > .2))
    t = np.linspace(0, 1, 80)
    tube([(pts[int(k * 24)][0] + math.cos(k * 40) * 24, math.sin(k * 40) * 22, pts[int(k * 24)][2]) for k in t], 5, m["wood"], 6, n=200)
    for i in range(1, 24, 1):
        x, y, z = pts[i]
        if 9 <= i <= 15:
            continue
        cone(m["horn"], (x, 0, z), (x + 62, -20, z + (26 if i % 2 else -26)), 9, 5)


@bow_()
def wraith_bow(m):
    a, b, pts = limbs(m, 1220, "grey_wood", 200, 16, recurve=40)
    string(m, a, b, "ghost", 3.2)
    for low, high in ((2, 9), (15, 22)):
        wound(pts[low:high], 19, m["rags"], 15, low)
    bowgrip(m, 1220, 200, "rags", 20)
    for i, drop in ((5, 170), (19, 210), (15, 130)):
        x, y, z = pts[i]
        strip(m["rags"], [(x + 8, -18, z), (x + 34, -20, z - drop * .5), (x + 20, -18, z - drop)], 30, i)
    ball(m["ghost"], (200, -30, 610), 14)


@bow_((2, 8), 1560)
def siege_longbow(m):
    a, b, pts = plain(m, 1560, "dark_wood", 210, 38, "black_leather", nock=None)
    for i in (2, 5, 8, 16, 19, 22):
        x, y, z = pts[i]
        dx, dz = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][2] - pts[i - 1][2]
        turn = -math.degrees(math.atan2(dx, dz))
        block(m["dark_steel"], (x + 8, 0, z), (60, 74, 116), 8, turn)
        studs(m["steel"], [(x + 8, 40, z)], 9)
    for p in (a, b):
        ball(m["iron"], (p[0], 0, p[2]), 28)


@bow_()
def serpent_bow(m):
    a, b, pts = limbs(m, 1180, "bronze", 180, 25, shape=lambda t: 34 * np.sin(np.abs(t) * 11) * np.abs(t))
    string(m, a, b)
    bowgrip(m, 1180, 180, "black_leather", 27, band_="gold")
    for i in range(2, 23):
        if 10 <= i <= 14:
            continue
        ring(m["dark_steel"], pts[i], 22, 4, axis=(pts[i + 1][0] - pts[i - 1][0], 0, pts[i + 1][2] - pts[i - 1][2]))
    for p, up in ((a, -1), (b, 1)):
        ball(m["bronze"], (p[0] + 16, 0, p[2] + up * 10), 32, (1.3, .8, .9))
        ball(m["green_gem"], (p[0] + 28, -26, p[2] + up * 16), 8)
        cone(m["bronze"], (p[0] + 40, 0, p[2] + up * 10), (p[0] + 90, 0, p[2] + up * 30), 14, 6)


@bow_()
def nightfall(m):
    a, b, pts = plain(m, 1240, "black_steel", 190, 25, "blue_rags", recurve=100, nock="silver")
    plate(m["silver"], "M 0 -130 Q 130 -100 130 0 Q 130 100 0 130 Q 74 70 74 0 Q 74 -70 0 -130 Z", None, (186, 620), 14, .7, 140, 1, 4)
    ball(m["pale_gem"], (196, -26, 620), 20)


@bow_((2, 8), 1520)
def widowmaker(m):
    a, b, pts = limbs(m, 1520, "horn", 230, 40, recurve=110)
    string(m, a, b, "red_rags", 6)
    bowgrip(m, 1520, 230, "red_rags", 40, 260, "iron")
    for i in (3, 6, 18, 21):
        ring(m["iron"], pts[i], 40, 10, axis=(pts[i + 1][0] - pts[i - 1][0], 0, pts[i + 1][2] - pts[i - 1][2]))
    tube([(p[0] + 34, 0, p[2]) for p in pts[4:-4]], [5, 9, 5], m["red_rags"], 8, n=90)
    for i in (2, 22, 8, 16):
        x, y, z = pts[i]
        cone(m["dark_steel"], (x + 20, 0, z), (x + 120, 0, z + (46 if z > 760 else -46)), 22, 4)
    nocks(m, a, b, "iron", 70)


# --- crossbows ------------------------------------------------------------------------------------

def stock(m, length, mat="wood", width=52, butt_=92, groove="iron"):
    out = [(-butt_ / 2, 0), (butt_ / 2, 0), (width * .42, 190), (width / 2, 260), (width / 2, length), (-width / 2, length), (-width / 2, 260), (-width * .42, 190)]
    plate(m[mat], "M " + " L ".join("%d %d" % p for p in out) + " Z", None, (0, 0), 30, .95, 900, 1, 8)
    if groove:
        block(m[groove], (0, -30, length * .72), (12, 8, length * .52), 2)


def prod(m, z, span=250, mat="wood", width=20, sweep=130, string_mat="string", droop=None, nut=None):
    """The bow across the front, and its string drawn back to rest against the nut."""
    pts = [(-span, -14, z - sweep), (-span * .7, -14, z - sweep * .42), (-span * .3, -14, z - 4), (0, -14, z), (span * .3, -14, z - 4), (span * .7, -14, z - sweep * .42), (span, -14, z - sweep)]
    tube(pts, [width * .45, width * .8, width, width * 1.15, width, width * .8, width * .45], m[mat], 12, .8, n=90)
    nut = nut if nut is not None else z - sweep - 40
    tube([(-span, -40, z - sweep), (0, -44, nut), (span, -40, z - sweep)], 4, m[string_mat], 6, n=2)
    return pts


def lock(m, z, metal="iron"):
    disc(m[metal], (0, -36, z), 18, 8)
    tube([(34, 0, z - 30), (58, 0, z - 80), (50, 0, z - 150)], 7, m[metal], 8)


def binding(m, z, mat="string", r=40):
    wound([(0, 0, z - 34), (0, 0, z + 34)], r, m[mat], 13, 3, flat=.9, cross=True)


def stirrup(m, z, metal="iron", r=56):
    ring(m[metal], (0, 0, z + r * .9), r, 9, stretch=1.0)


@cross_((2, 4))
def light_crossbow(m):
    stock(m, 620, "pale_wood", 46, 80, None)
    prod(m, 600, 215, "wood", 17, 110)
    binding(m, 590, "tan_leather", 34)
    lock(m, 340)


@cross_()
def hunters_crossbow(m):
    stock(m, 760, "red_wood", 54, 108)
    prod(m, 730, 250, "wood", 20, 130)
    binding(m, 720)
    lock(m, 420, "steel")
    band(m["steel"], 40, 1, 1)
    block(m["steel"], (0, 0, 10), (116, 66, 20), 4)


@cross_()
def iron_crossbow(m):
    stock(m, 760, "grey_wood", 56, 100)
    prod(m, 730, 260, "iron", 19, 120)
    block(m["iron"], (0, -8, 730), (84, 70, 64), 6)
    stirrup(m, 750)
    lock(m, 420)


@cross_((2, 6))
def heavy_crossbow(m):
    stock(m, 900, "dark_wood", 70, 120)
    prod(m, 860, 300, "wood", 36, 150)
    binding(m, 850, "black_leather", 48)
    for x in (-150, 150):
        ring(m["iron"], (x, -14, 828), 34, 8, axis=(1, 0, .25))
    tube([(-20, 0, 900), (-22, 0, 970), (30, 0, 990), (40, 0, 940)], 14, m["iron"], 10)
    lock(m, 480)


@cross_()
def repeating_crossbow(m):
    stock(m, 780, "wood", 54, 96, None)
    prod(m, 750, 230, "dark_wood", 19, 110)
    block(m["wood"], (0, -56, 540), (96, 60, 280), 8)
    for z in (420, 660):
        block(m["iron"], (0, -56, z), (110, 72, 22), 3)
    for x in (-24, 0, 24):
        tube([(x, -66, 676), (x, -66, 730)], 6, m["pale_wood"], 6)
        cone(m["steel"], (x, -66, 728), (x, -66, 772), 11, 4)
    tube([(48, -40, 420), (130, -30, 360), (120, -20, 260)], 11, m["wood"], 10)
    block(m["iron"], (0, -8, 750), (80, 66, 50), 6)


@cross_((2, 6))
def arbalest(m):
    stock(m, 940, "dark_wood", 58, 104)
    prod(m, 900, 330, "steel", 18, 150)
    block(m["iron"], (0, -8, 900), (90, 72, 70), 6)
    stirrup(m, 920, "steel", 74)
    lock(m, 500, "steel")
    for z in (320, 640):
        block(m["steel"], (0, 0, z), (68, 68, 18), 3)


@cross_((2, 6))
def gatebreaker(m):
    stock(m, 940, "wood", 96, 140)
    prod(m, 890, 320, "dark_wood", 46, 150, nut=620)
    for z in (330, 560, 780, 920):
        block(m["iron"], (0, 0, z), (118, 76, 34), 5)
        studs(m["steel"], [(x, -42, z) for x in (-40, 40)], 9)
    for x in (-230, 230):
        block(m["iron"], (x, -14, 800), (44, 62, 80), 8, x * .1)
    ring(m["iron"], (100, -20, 230), 78, 12)
    for k in range(3):
        a = k * math.pi / 3
        tube([(100 - math.cos(a) * 78, -20, 230 - math.sin(a) * 78), (100 + math.cos(a) * 78, -20, 230 + math.sin(a) * 78)], 8, m["iron"], 6)
    ball(m["wood"], (182, -20, 230), 24, (1, 1, 1.5))


@cross_()
def bone_crossbow(m):
    tube([(0, 0, 0), (0, 0, 180), (8, 0, 460), (0, 0, 760)], [52, 28, 36, 32], m["bone"], 14, .8)
    for i in range(7):
        z = 250 + i * 62
        lathe([(z - 10, 30), (z, 46), (z + 10, 30)], m["bone"], oval=.8, sides=10)
    pts = prod(m, 730, 250, "horn", 24, 150)
    for x in (-250, 250):
        cone(m["bone"], (x, -14, 580), (x * 1.14, -14, 470), 14, 8)
    skull(m["bone"], (0, -30, 750), 44)
    ball(m["bone"], (0, 0, 20), 56, (1.2, .7, .8))
    lock(m, 420, "black_steel")


@cross_()
def inquisitors_crossbow(m):
    stock(m, 780, "black_steel", 66, 118, "steel")
    prod(m, 750, 260, "dark_steel", 21, 130)
    block(m["dark_steel"], (0, -8, 750), (92, 74, 70), 6)
    for y in (-36,):
        block(m["silver"], (0, y, 320), (16, 10, 150), 2); block(m["silver"], (0, y, 345), (60, 10, 16), 2)
    block(m["silver"], (0, -46, 750), (10, 6, 50), 1); block(m["silver"], (0, -46, 756), (34, 6, 10), 1)
    spike(m["dark_steel"], 782, 80, 16)
    lock(m, 450, "silver")


@cross_((2, 7))
def ballista_crossbow(m):
    for x in (-44, 44):
        block(m["dark_wood"], (x, 0, 560), (46, 66, 1060), 8)
    for z in (60, 340, 620, 900, 1080):
        block(m["iron"], (0, 0, z), (158, 80, 40), 5)
        studs(m["steel"], [(x, -44, z) for x in (-54, 54)], 9)
    for y_off, z in ((0, 1020), (0, 900)):
        prod(m, z, 360, "wood", 30, 150, nut=560)
    for x in (-86, 86):
        wound([(x, -14, 860), (x, -14, 1050)], 30, m["string"], 14, 4)
    cone(m["iron"], (0, -60, 960), (0, -60, 1190), 34, 4)
    tube([(0, -56, 560), (0, -56, 980)], 13, m["wood"], 8)
    ring(m["iron"], (0, -10, 200), 112, 13)
    block(m["iron"], (0, -10, 200), (250, 18, 18), 3)


@cross_()
def vulture(m):
    stock(m, 780, "grey_wood", 52, 96)
    for s in (-1, 1):
        tube([(0, -14, 730), (s * 130, -14, 750), (s * 260, -14, 650)], [24, 18, 6], m["horn"], 10, n=40)
        for k in range(5):
            x = s * (50 + k * 48)
            z = 735 - max(0, k - 2) * 34
            feather(m["black_steel"], (x, z), 180 - abs(k - 2) * 22, 44, -s * (8 + k * 9), 6)
    tube([(-260, -40, 650), (0, -44, 540), (260, -40, 650)], 4, m["string"], 6, n=2)
    skull(m["bone"], (0, -34, 764), 34, jaw=False)
    cone(m["bone"], (0, -60, 750), (0, -84, 690), 14, 8)
    lock(m, 430)


@cross_((2, 6))
def black_arbalest(m):
    stock(m, 920, "black_steel", 62, 112, "dark_steel")
    prod(m, 880, 330, "black_steel", 24, 170)
    prod(m, 830, 300, "black_steel", 13, 140, nut=640)
    block(m["black_steel"], (0, -10, 855), (100, 76, 110), 8)
    stirrup(m, 900, "black_steel", 68)
    for x in (-330, 330):
        cone(m["black_steel"], (x, -14, 710), (x * 1.1, -14, 610), 15, 4)
    ball(m["ember"], (0, -54, 855), 12)
    lock(m, 480, "dark_steel")


@cross_((2, 6))
def spinebreaker(m):
    stock(m, 900, "dark_wood", 56, 100, None)
    for i in range(11):
        z = 270 + i * 54
        lathe([(z - 18, 22), (z - 8, 46), (z + 8, 40), (z + 18, 22)], m["iron"], oval=.9, sides=12)
        for s in (-1, 1):
            cone(m["iron"], (s * 30, -10, z), (s * 94, -10, z - 34), 12, 5)
    prod(m, 870, 300, "dark_steel", 24, 150)
    spike(m["iron"], 900, 100, 24)
    lock(m, 180)


@cross_()
def gargoyle_crossbow(m):
    stock(m, 760, "dark_wood", 62, 108)
    prod(m, 700, 260, "iron", 21, 130)
    skull(m["stone"], (0, -30, 770), 88, horns=m["stone"], eyes=m["ember"])
    for s in (-1, 1):
        cone(m["bone"], (s * 24, -92, 712), (s * 30, -96, 660), 10, 6)
        plate(m["stone"], "M 0 0 L 150 60 L 120 0 L 160 -40 L 90 -30 L 70 -90 L 0 -60 Z" if s > 0 else "M 0 0 L -150 60 L -120 0 L -160 -40 L -90 -30 L -70 -90 L 0 -60 Z",
              None, (s * 30, 560), 14, .8, 160, 1, 4)
    lock(m, 400)


@cross_((2, 7))
def last_verdict(m):
    stock(m, 1060, "black_steel", 104, 160, None)
    block(m["dark_steel"], (0, -32, 620), (76, 14, 700), 4)
    for i in range(12):
        for p in line(RUNES[i % len(RUNES)], 2):
            tube([((x - 2.5) * 7, -44, 300 + i * 56 + (5 - y) * 4.4) for x, y in p], 3.4, m["pale_gem"], 6, n=8)
    prod(m, 1010, 370, "dark_steel", 40, 200, nut=700)
    block(m["iron"], (0, -10, 1010), (160, 90, 130), 10)
    for x in (-370, 370):
        cone(m["iron"], (x, -14, 810), (x * 1.08, -14, 680), 24, 4)
    spike(m["iron"], 1070, 130, 34)
    chain(m["iron"], [(-250, -40, 900), (-80, -60, 700), (60, -60, 520), (-40, -50, 340)], 24, 6)
    chain(m["iron"], [(250, -40, 900), (120, -60, 800), (40, -50, 680)], 24, 6)
    lock(m, 200)
