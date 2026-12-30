from weapon_parts import *
from . import weapon

sword = lambda grip=100, cells=(1, 3): weapon("short_sword", cells, grip)


@sword()
def short_sword(m):
    """A plain, broad blade with a groove down the middle, an iron guard and a round pommel."""
    length, guard, wide = .60, .155, .033

    def half_width(z):
        return wide * np.clip((length - z) / .075, 0, 1) ** .75 * (1 - .12 * (z - guard) / length)

    def thickness(x, z):
        across = np.abs(x) / np.maximum(half_width(z), 1e-6)
        groove = .0035 * np.exp(-(x / .006) ** 2) * (z < length - .13)
        return .0095 * np.clip((1 - across) / .55, 0, 1) - groove + .0006

    worn = lambda x, z: np.where((np.abs(x) < .007) & (z < length - .13), .3, np.where(np.abs(x) > half_width(z) * .6, 1.0, .75))
    relief(lambda x, z: np.abs(x) < half_width(z), thickness, worn, (-.04, .04, guard, length), .0008, m["steel"])
    block(m["iron"], (0, 0, guard * 1000), (150, 34, 26), 3)
    wrap(.052, guard - .02, .0135, m["leather"], .015, 5)
    turned([(0, .001), (.003, .012), (.012, .021), (.024, .025), (.036, .021), (.046, .012), (.05, .001)], m["iron"])




def pitted(count, box, seed, size=5):
    """Small holes eaten by rust, as a path."""
    rng = random.Random(seed)
    out = []
    for _ in range(count):
        x, z, r = rng.uniform(box[0], box[1]), rng.uniform(box[2], box[3]), rng.uniform(.4, 1) * size
        p = [(x + r * math.cos(a) * rng.uniform(.6, 1.3), z + r * 1.5 * math.sin(a) * rng.uniform(.6, 1.3)) for a in np.linspace(0, 6, 8)]
        out.append("M " + " L ".join("%.1f %.1f" % q for q in p) + " Z")
    return " ".join(out)


@sword()
def gladius(m):
    """Straight, broad and waisted, with a wooden ball at the end of the grip."""
    ball(m["dark_wood"], (0, 0, 26), 27); lathe([(-6, 3), (-3, 7), (2, 7)], m["bronze"])
    for z in (62, 80, 98, 116):
        lathe([(z - 10, 13), (z - 6, 16), (z + 6, 16), (z + 10, 13)], m["bone"])
    lathe([(48, 12), (130, 12)], m["bone"])
    ball(m["dark_wood"], (0, 0, 142), 40, (1, .7, .62)); block(m["bronze"], (0, 0, 164), (78, 46, 7), 2)
    half = "M 0 0 L 37 0 Q 28 180 38 300 L 0 408 Z"
    plate(m["steel"], half, "M 37 0 Q 28 180 38 300 L 0 408", (0, 166), 11, .8, 500, 34, 0, mirror="x", step=.9)


@sword()
def seax(m):
    """One edge, a thick spine, and a tip clipped off at a slant."""
    lathe([(0, 15), (4, 18), (40, 15), (90, 16), (140, 19), (146, 17)], m["horn"], oval=.75)
    band(m["bronze"], 146, 9, 20); band(m["bronze"], 5, 8, 19)
    plate(m["steel"], "M -20 0 L 24 0 L 30 300 Q 22 390 -14 450 L -28 330 Z", "M 24 0 L 30 300 Q 22 390 -14 450", (0, 150), 10, .9, 600, 26, 3, step=.9, grooves=[("M -13 20 L -17 310", 2.4, 5), *runes("M -2 40 L 2 250", 17, 1.4, 8, 1.4, 4)])


@sword()
def falchion(m):
    """The blade grows wider and heavier towards the end."""
    disc(m["iron"], (0, 0, 24), 25, 12); wound([(0, 0, 48), (0, 0, 138)], 13, m["leather"], 14, 3)
    cross(m["iron"], 152, 62, 15, 22, 16)
    plate(m["steel"], "M -20 0 L 22 0 Q 30 160 58 300 Q 66 380 -8 442 Q -28 300 -20 0 Z", "M 22 0 Q 30 160 58 300 Q 66 380 -8 442", (-6, 160), 10, .8, 500, 30, 3, step=.9, nicks=4, nick=4, grooves=[("M -10 20 Q -10 220 4 340", 3, 5)])


@sword()
def cinquedea(m):
    """As wide as five fingers at the hilt."""
    lathe([(0, 10), (4, 20), (24, 22), (40, 13), (80, 16), (120, 13)], m["bone"], oval=.7)
    tube([(-24, 0, 26), (0, 0, 6), (24, 0, 26)], [5, 8, 5], m["bronze"], 10)
    cross(m["bronze"], 138, 72, 17, 26, -18)
    plate(m["steel"], "M 0 0 L 62 0 Q 40 220 0 440 Z", "M 62 0 Q 40 220 0 440", (0, 146), 11, .7, 440, 14, 0, mirror="x", step=.9,
          grooves=[("M 13 12 L 9 250", 4.5, 6), ("M 29 12 L 24 170", 4.5, 6), ("M 44 12 L 38 100", 4, 6), ("M 0 180 L 0 330", 3, 5)])


@sword()
def cutlass(m):
    """A sailor's blade, with an iron bowl over the hand."""
    wound([(0, 0, 14), (0, 0, 130)], 13, m["black_leather"], 13, 3); ball(m["iron"], (0, 0, 6), 18, (1, 1, .7))
    sculpt(lambda x, y, z: np.maximum(np.abs(np.sqrt(((x - 6) / 62) ** 2 + (y / 44) ** 2 + ((z - 150) / 92) ** 2) - 1) * 44 - 3.2, np.maximum(z - 150, 62 - z - (x + 60) * .25)), ((-62, 74), (-50, 50), (30, 156)), 2.2, m["iron"])
    bow_guard(m["iron"], [(58, 0, 110), (56, 0, 50), (30, 0, 10), (0, 0, 4)], 6)
    block(m["iron"], (0, 0, 150), (150, 40, 9), 3)
    plate(m["steel"], "M -18 0 L 22 0 Q 32 200 -16 450 Q -30 420 -34 400 Q -12 200 -18 0 Z", "M 22 0 Q 32 200 -16 450", (0, 154), 9, .8, 500, 24, 3, step=.9, nicks=3, nick=4, grooves=[("M -10 16 Q -2 200 -22 370", 2.8, 5)])


@sword()
def leafblade(m):
    """An old bronze sword that swells like a leaf."""
    disc(m["bronze"], (0, 0, 18), 26, 9); wound([(0, 0, 38), (0, 0, 126)], 12, m["tan_leather"], 12, 3)
    plate(m["bronze"], "M 0 -26 L 14 -24 Q 24 4 46 8 L 42 24 L 20 26 L 0 26 Z", None, (0, 142), 16, .9, 100, 1, 6, mirror="x", step=1)
    plate(m["bronze"], "M 0 0 L 17 0 Q 14 90 38 220 Q 44 320 0 444 Z", "M 17 0 Q 14 90 38 220 Q 44 320 0 444", (0, 156), 11, .8, 500, 17, 0, mirror="x", step=.9, ridges=[("M 0 0 L 0 420", 4.5, 4)], grooves=[("M 10 20 Q 10 110 24 220 Q 28 300 6 390", 1.8, 3)])


@sword()
def baselard(m):
    """The hilt is shaped like a capital I."""
    for z, w in ((10, 60), (146, 74)):
        tube([(-w, 0, z + (8 if z < 50 else -8)), (0, 0, z), (w, 0, z + (8 if z < 50 else -8))], [12, 14, 12], m["dark_wood"], 12, .9)
    lathe([(10, 13), (150, 13)], m["dark_wood"], oval=.9)
    for z in (50, 78, 106):
        studs(m["iron"], [(0, 12, z)], 5)
    block(m["iron"], (0, 0, 162), (130, 20, 6), 2); block(m["iron"], (0, 0, -6), (104, 18, 6), 2)
    plate(m["steel"], "M 0 0 L 30 0 Q 24 260 0 436 Z", "M 30 0 Q 24 260 0 436", (0, 164), 11, .8, 500, 30, 0, mirror="x", step=.9)


@sword()
def hooked_sword(m):
    """The tip bends back into a hook, to pull shields aside."""
    disc(m["iron"], (0, 0, 20), 22, 11, m["bronze"]); wound([(0, 0, 40), (0, 0, 130)], 12.5, m["red_rags"], 12, 3)
    cross(m["iron"], 146, 50, 15, 22, -12)
    plate(m["dark_steel"], "M -16 0 L 18 0 L 20 170 Q 58 230 60 300 Q 56 390 -10 412 Q -62 414 -78 360 Q -40 384 -8 368 Q 24 346 20 296 Q 12 240 -16 190 Z",
          "M 18 0 L 20 170 Q 58 230 60 300 Q 56 390 -10 412 Q -62 414 -78 360", (8, 154), 11, .75, 500, 18, 4, step=.9, grooves=[("M 0 16 L 0 170 Q 36 230 40 300", 2.6, 5)])


@sword()
def wolf_fang(m):
    """Curved like a fang, with a wolf's head at the end of the grip."""
    beast(m["silver"], (0, 0, 24), 30, (-1, -.25), eyes=m["red_gem"])
    wound([(0, 0, 56), (0, 0, 138)], 13, m["black_leather"], 13, 3); band(m["silver"], 52, 9, 17)
    tube([(-52, 0, 166), (-24, 0, 146), (24, 0, 148), (54, 0, 132)], [4, 9, 9, 4], m["silver"], 12, 1.3)
    tuft(m["fur"], 144, 14, 26, 90, 4)
    plate(m["steel"], "M -20 0 L 24 0 Q 50 190 -30 440 Q -10 220 -20 0 Z", "M 24 0 Q 50 190 -30 440", (0, 156), 10, .8, 500, 24, 4, step=.9, grooves=[("M -6 16 Q 10 200 -12 330", 2.8, 5)])


@sword()
def grave_blade(m):
    """Years in a tomb have eaten holes into the steel."""
    disc(m["rust"], (0, 0, 24), 25, 11); lathe([(44, 11), (140, 11)], m["grey_wood"])
    wound([(0, 0, 86), (0, 0, 134)], 12.5, m["rags"], 13, 6)
    strip(m["rags"], [(8, -12, 90), (24, -14, 60), (20, -12, 24)], 16, 3)
    cross(m["rust"], 152, 66, 14, 20)
    plate(m["rust"], "M -31 0 L 31 0 L 28 130 L 22 146 L 27 180 L 24 330 L 10 372 L 14 392 L -4 436 L -20 380 L -27 330 L -24 260 L -30 230 Z", "M 31 0 L 28 130 L 22 146 L 27 180 L 24 330 L 10 372 L 14 392 L -4 436 L -20 380 L -27 330 L -24 260 L -30 230 L -31 0",
          (0, 160), 9, .8, 500, 22, 0, step=.9, rough=.5, nicks=16, nick=6, seed=9, holes=pitted(9, (-16, 16, 60, 360), 4), grooves=[("M 0 10 L 0 280", 4, 5)])


@sword()
def twinfang(m):
    """Its end is split into two points."""
    lathe([(0, 1), (4, 14), (18, 20), (30, 14), (36, 10)], m["dark_steel"], sides=8); wound([(0, 0, 40), (0, 0, 132)], 12.5, m["black_leather"], 12, 3, cross=True)
    plate(m["dark_steel"], "M 0 -12 L 26 -14 L 74 26 L 60 -6 Q 48 -26 20 -30 L 0 -28 Z", None, (0, 158), 15, .7, 100, 1, 5, mirror="x")
    plate(m["steel"], "M 0 0 L 27 0 L 27 220 Q 42 330 30 444 Q 10 380 9 290 L 0 262 Z", "M 27 0 L 27 220 Q 42 330 30 444 Q 10 380 9 290 L 0 262", (0, 156), 10, .8, 500, 14, 0, mirror="x", step=.9, grooves=[("M 0 14 L 0 236", 5, 6)])


@sword()
def sacrificial_blade(m):
    """A wavy edge, and a groove for the blood."""
    skull(m["bronze"], (0, 0, 22), 24, 1, jaw=False); wound([(0, 0, 48), (0, 0, 134)], 12, m["red_rags"], 11, 3)
    plate(m["bronze"], "M 0 -14 L 20 -16 Q 54 -14 62 14 Q 66 34 48 38 Q 54 20 38 12 L 0 14 Z", None, (0, 150), 14, .7, 100, 1, 5, mirror="x")
    t = np.linspace(0, 1, 60)
    side = lambda s: [(s * 27 * (1 - t_ ** 4) + 11 * math.sin(t_ * 17) * (1 - t_ * .5), t_ * 440) for t_ in t]
    path = lambda p: "M " + " L ".join("%.1f %.1f" % q for q in p)
    edge = path(side(1) + side(-1)[::-1][1:])
    plate(m["dark_steel"], edge + " Z", edge, (0, 158), 10, .8, 500, 17, 0, step=.9, blood=.30, grooves=[(path([(11 * math.sin(t_ * 17) * (1 - t_ * .5), t_ * 440) for t_ in t[2:44]]), 4, 7)])


@sword()
def hellforged_blade(m):
    """Black steel that still smoulders inside."""
    cone(m["black_steel"], (0, 0, 34), (0, 0, -6), 18, 6); wound([(0, 0, 38), (0, 0, 134)], 12.5, m["black_leather"], 13, 3)
    plate(m["black_steel"], "M 0 -14 L 30 -12 L 78 -36 L 56 0 L 84 30 L 34 18 L 20 34 L 0 22 Z", None, (0, 152), 16, .6, 100, 1, 5, mirror="x")
    saw = "M 30 0 L 32 90 L 42 110 L 30 128 L 30 210 L 40 232 L 28 250 L 26 330 L 0 440"
    plate(m["black_steel"], saw + " L 0 0 Z", saw, (0, 158), 11, .8, 500, 20, 0, mirror="x", step=.9, rough=.2, grooves=[("M 0 16 L 0 330", 5.5, 14), ("M 0 120 L 14 140 M 0 220 L 15 246", 2.6, 9)])
    tube([(0, 0, 180), (0, 0, 480)], [3.5, 3], m["ember"], 8, 2.3)


@sword()
def kingslayer(m):
    """A royal sword, broken once and riveted together again with iron."""
    plate(m["gold"], "M 0 -14 L 18 -14 L 26 26 L 13 12 L 0 30 Z", None, (0, 22), 12, .9, 100, 1, 5, mirror="x")
    ball(m["red_gem"], (0, -12, 20), 7); ball(m["red_gem"], (0, 12, 20), 7)
    wound([(0, 0, 44), (0, 0, 132)], 12.5, m["blue_rags"], 10, 3, cross=True)
    cross(m["gold"], 150, 66, 15, 24, 14, 11)
    half = "M 0 0 L 31 0 L 26 330 L 0 440 Z"
    crack = "M -36 196 L -14 214 L -6 200 L 10 226 L 18 214 L 36 236"
    plate(m["silver"], half, "M 31 0 L 26 330 L 0 440", (0, 158), 10.5, .8, 500, 20, 0, mirror="x", step=.9, nicks=3, nick=5, seed=3, grooves=[("M 0 10 L 0 170", 6, 6), ("M 0 260 L 0 330", 5, 5)])
    plate(m["black_steel"], "M -34 196 L -14 216 L -6 202 L 10 228 L 18 216 L 34 238 L 34 228 L 18 206 L 10 216 L -6 190 L -14 204 L -34 184 Z", None, (0, 158), 10, 1, 500, 1, 1, step=.8)
    for z, t in ((192, -8), (222, 8)):
        block(m["iron"], (0, 0, 158 + z), (72, 27, 13), 2, t); studs(m["steel"], [(-24, 13, 158 + z + t * .4), (24, 13, 158 + z - t * .4)], 5)
