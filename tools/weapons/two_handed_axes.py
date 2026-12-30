import math
import bpy
import numpy as np
from mathutils import Vector as V
from weapon_parts import *
from . import weapon

axe = lambda grip=560, cells=(2, 8): weapon("two_handed_axe", cells, grip, "two_handed")


def bend(a, b, c, t):
    return (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c


@axe()
def great_axe(m):
    """Two broad crescent blades with engraved feathers, on a long haft wound with red-brown leather."""
    length, middle, wide = 1.24, 1.02, .175        # wide: from the haft to the furthest edge
    # Half of the outline, in parts of `wide`: the neck, then the curve out to the horn.
    t = np.linspace(0, 1, 200)
    neck_x, neck_z = bend(.08, .56, .72, t), bend(.36, .22, 1.18, t)
    horn = V((.72, 1.18))
    # The cutting edge is part of a circle through both horns and (1, 0).
    centre = (1 - horn.x ** 2 - horn.y ** 2) / (2 * (1 - horn.x)); around = 1 - centre

    def parts(x, z):
        return np.abs(x) / wide, np.abs(z - middle) / wide

    def edge_gap(u, v):
        return around - np.hypot(u - centre, v)

    def side_gap(u, v):
        return np.interp(u, neck_x, neck_z, right=2.0) - v

    def inside(x, z):
        u, v = parts(x, z)
        return (edge_gap(u, v) > 0) & (side_gap(u, v) > 0)

    def engraving(u, v, z):
        """0 in a groove, 1 on a feather. Rows of feathers fan out from the haft to the horns."""
        r, a = np.hypot(u * 1.05, v), np.arctan2(z - middle, u * wide)
        row = r * 4.6
        shift = np.floor(row) % 2 * .5
        across = np.abs(((a * 3.4 + shift) % 1) - .5) * 2                    # 0 in the middle of a feather
        tip = (row + across ** 2 * .75) % 1
        barbs = .5 + .5 * np.cos((across * 2.0 + tip * 2.2) * 1.5 * math.pi)
        return np.clip(np.minimum(tip, 1 - tip) * 9, 0, 1) * (.55 + .45 * barbs) * np.clip(across * 9, .35, 1)

    def zones(x, z):
        u, v = parts(x, z)
        out, side = edge_gap(u, v), side_gap(u, v)
        # The engraved field stops at a plain rim, and the cutting edge is ground bright.
        field = (out > .22) & (side > .11) & (u > .16)
        return u, v, out, side, field

    def thickness(x, z):
        u, v, out, side, field = zones(x, z)
        body = .019 + .012 * np.clip(1 - u, 0, 1)
        grind = np.clip(out / .19, 0, 1)
        rim = np.clip(side / .05, 0, 1) ** .5
        cut = np.where(field, .0065 * (1 - engraving(u, v, z)) + .003, 0)
        return (body - cut) * np.minimum(grind, rim) + .0008

    def worn(x, z):
        u, v, out, side, field = zones(x, z)
        line = np.minimum(np.abs(out - .22), np.abs(side - .11)) < .018
        return np.where(field, .10 + .62 * engraving(u, v, z), np.where(line, .15, np.where(out < .19, 1.0, .72)))

    relief(inside, thickness, worn, (-.19, .19, middle - .215, middle + .215), .00125, m["steel"])
    # The haft, from the point at the bottom to the spike at the top.
    turned([(0, .001), (.03, .011), (.075, .021), (.08, .025), (.092, .025), (.094, .019), (.104, .019), (.106, .023), (.114, .023), (.115, .015)], m["iron"])
    turned([(.10, .0165), (1.17, .0165)], m["wood"])
    wrap(.122, .268, .0195, m["leather"], seed=2)
    collar = lambda z: turned([(z - .024, .017), (z - .023, .026), (z - .014, .026), (z - .012, .021), (z + .012, .021), (z + .014, .026), (z + .023, .026), (z + .024, .017)], m["iron"])
    for z in (.295, .585, .70):
        collar(z)
    wrap(.325, .560, .0195, m["leather"], seed=3)
    wrap(.728, .872, .0195, m["leather"], seed=4)
    collar(.90)
    turned([(middle - .085, .018), (middle - .08, .030), (middle - .066, .030), (middle - .06, .025), (middle + .06, .025), (middle + .066, .030), (middle + .08, .030), (middle + .085, .018)], m["iron"])
    turned([(1.13, .017), (1.131, .023), (1.142, .023), (1.144, .018), (length, .001)], m["iron"])


@axe()
def executioners_axe(m):
    """One broad, heavy blade of black iron with a cross cut through it."""
    at = 1040
    low = butt(m["iron"], 0, 26)
    haft(m["dark_wood"], low, 1190, 18)
    wound([(0, 0, 130), (0, 0, 420)], 20, m["black_leather"], 18, 2)
    for z in (440, 700):
        band(m["iron"], z, 14, 25)
    out = "M 10 -62 L 60 -66 Q 96 -74 128 -168 L 208 -150 Q 236 0 208 128 L 128 146 Q 92 70 60 62 L 10 58 Z"
    plate(m["dark_steel"], out, "M 208 -150 Q 236 0 208 128", (0, at), 20, .5, 220, 40, 8, nicks=5, nick=5, seed=3, rough=.12,
          holes="M 112 -34 L 122 -34 L 122 -8 L 146 -8 L 146 2 L 122 2 L 122 40 L 112 40 L 112 2 L 88 2 L 88 -8 L 112 -8 Z",
          grooves=[("M 74 -52 Q 104 -60 138 -146 L 170 -140", 2.6, 6), ("M 74 48 Q 104 58 138 126 L 170 118", 2.6, 6)])
    block(m["iron"], (-34, 0, at), (44, 46, 84), 8)
    eye(m["iron"], at, 170, 29)
    studs(m["iron"], [(44, 17, at - 40), (44, 17, at + 36)], 7)
    lathe([(1180, 24), (1186, 27), (1200, 27), (1212, 14), (1218, .5)], m["iron"])


@axe(500, (2, 7))
def war_cleaver(m):
    """A slab like a giant butcher's cleaver, bolted along the haft."""
    low = butt(m["rust"], 0, 24)
    haft(m["grey_wood"], low, 1070, 19)
    wound([(0, 0, 90), (0, 0, 330)], 21, m["rags"], 20, 5)
    wound([(0, 0, 420), (0, 0, 600)], 21, m["rags"], 20, 6)
    plate(m["worn_steel"], "M 14 -190 L 60 -196 Q 150 -186 188 -160 L 196 196 Q 120 214 14 200 Z", "M 188 -160 L 196 196", (0, 860), 15, .75, 260, 46, 6,
          holes="M 126 150 Q 126 134 142 134 Q 158 134 158 150 Q 158 166 142 166 Q 126 166 126 150 Z", nicks=11, nick=9, seed=8, rough=.3, blood=.42,
          grooves=[("M 40 -150 L 44 170", 3, 5)])
    for z in (700, 850, 1000):
        eye(m["rust"], z, 46, 28)
        block(m["rust"], (38, 0, z), (56, 40, 24), 4)
        studs(m["iron"], [(54, 20, z)], 8)


@axe()
def reaver_axe(m):
    """A raider's axe: a swept blade with a long beard, and a hooked spike behind."""
    at = 1050
    low = butt(m["iron"], 0, 22, 30)
    haft(m["wood"], low, 1190, 16)
    wound([(0, 0, 110), (0, 0, 300)], 18.5, m["red_rags"], 18, 4)
    wound([(0, 0, 640), (0, 0, 780)], 18.5, m["red_rags"], 18, 9)
    strip(m["red_rags"], [(-14, -8, 660), (-34, -10, 600), (-28, -12, 510)], 30, 2)
    strip(m["red_rags"], [(10, -14, 655), (26, -16, 590), (34, -14, 540)], 24, 5)
    outline = "M 8 34 Q 62 40 104 92 Q 136 130 186 138 Q 232 20 190 -110 Q 164 -190 96 -226 Q 124 -150 100 -96 Q 74 -44 8 -42 Z"
    plate(m["worn_steel"], outline, "M 186 138 Q 232 20 190 -110 Q 164 -190 96 -226", (0, at), 17, .5, 200, 30, 7, nicks=9, nick=7, seed=4, rough=.22,
          grooves=[("M 60 18 Q 110 60 156 104 Q 182 20 156 -90", 3, 6), ("M 60 -28 Q 104 -40 128 -112", 3, 6)])
    plate(m["worn_steel"], "M -8 30 Q -60 26 -84 6 Q -112 -20 -118 -78 Q -88 -36 -54 -26 Q -30 -20 -8 -26 Z", "M -84 6 Q -112 -20 -118 -78 Q -88 -36 -54 -26", (0, at), 15, .7, 120, 12, 5)
    eye(m["iron"], at, 120, 27)
    spike(m["iron"], 1180, 70, 15)


@axe()
def headsman(m):
    """The tall, thin crescent of an old execution axe, whose beard sweeps back to the haft."""
    at = 990
    low = butt(m["iron"], 0, 24)
    haft(m["dark_wood"], low, 1235, 17)
    wound([(0, 0, 150), (0, 0, 460)], 19.5, m["black_leather"], 16, 12)
    band(m["iron"], 138, 14, 25); band(m["iron"], 472, 14, 25)
    outline = "M 6 96 L 64 92 Q 74 160 40 252 Q 160 200 190 40 Q 206 -130 84 -262 Q 46 -300 10 -300 L 10 -262 Q 40 -262 62 -214 Q 92 -140 66 24 L 6 28 Z"
    plate(m["steel"], outline, "M 40 252 Q 160 200 190 40 Q 206 -130 84 -262 Q 46 -300 10 -300", (0, at), 17, .5, 260, 34, 6, nicks=3, nick=5, seed=5,
          grooves=[*runes("M 96 100 Q 140 20 122 -120", 24, 1.3, 7, 2.2, 6), ("M 80 150 Q 128 60 118 -40", .1, 0)])
    eye(m["iron"], at + 62, 100, 27)
    eye(m["iron"], at - 280, 50, 24)
    lathe([(1225, 20), (1228, 25), (1240, 25), (1250, 16), (1262, 21), (1274, 14), (1280, .5)], m["iron"])


@axe(500, (2, 7))
def butchers_axe(m):
    """Short, square and very thick, stained, with a meat hook behind."""
    at = 900
    ball(m["horn"], (0, 0, 24), 30, (1, 1, .8)); band(m["rust"], 50, 14, 24)
    haft(m["grey_wood"], 40, 1010, 20)
    wound([(0, 0, 70), (0, 0, 400)], 22, m["tan_leather"], 22, 3)
    outline = "M 8 -92 L 70 -98 L 84 -132 L 200 -140 L 206 120 L 84 108 L 70 80 L 8 76 Z"
    plate(m["worn_steel"], outline, "M 200 -140 L 206 120", (0, at), 27, .8, 240, 58, 9, nicks=8, nick=10, seed=12, rough=.28, blood=.62)
    for z in (-60, 44):
        block(m["rust"], (40, 0, at + z), (100, 66, 26), 5); studs(m["iron"], [(76, 33, at + z)], 8)
    eye(m["rust"], at, 190, 31)
    tube([(-18, 0, at - 20), (-70, 0, at - 10), (-104, 0, at - 50), (-86, 0, at - 100), (-50, 0, at - 82)], [13, 12, 11, 8, 1], m["iron"], 14)
    lathe([(995, 26), (1000, 29), (1016, 29), (1026, 20), (1028, .5)], m["rust"])


@axe()
def ravager(m):
    """Two uneven blades with edges torn into teeth."""
    at = 1010
    low = butt(m["iron"], 0, 25, 46)
    haft(m["dark_wood"], low, 1170, 18)
    wound([(0, 0, 130), (0, 0, 380)], 20, m["leather"], 20, 7)
    for z in (400, 560, 720):
        band(m["iron"], z, 16, 26)
        for a in (0, 1, 2, 3):
            d = (math.cos(a * math.pi / 2 + .4), math.sin(a * math.pi / 2 + .4))
            cone(m["iron"], (d[0] * 20, d[1] * 20, z), (d[0] * 44, d[1] * 44, z + 4), 7, 8)
    teeth = "M 118 196 L 128 150 L 158 142 L 148 104 L 182 88 L 164 52 L 196 24 L 172 -8 L 198 -46 L 166 -70 L 182 -118 L 146 -122 L 148 -168 L 104 -206"
    plate(m["dark_steel"], teeth + " Q 112 -110 70 -58 L 8 -44 L 8 50 L 70 58 Q 112 108 118 196 Z", teeth, (0, at), 20, .55, 200, 22, 7, rough=.25, seed=2,
          grooves=[("M 60 36 Q 116 70 124 120", 3, 7), ("M 60 -32 Q 114 -60 118 -130", 3, 7), ("M 50 2 L 140 0", 3, 7)])
    small = "M -96 140 L -100 104 L -130 92 L -118 58 L -148 30 L -124 4 L -146 -34 L -114 -48 L -118 -92 L -80 -106"
    plate(m["dark_steel"], small + " Q -88 -56 -56 -36 L -8 -32 L -8 38 L -56 44 Q -88 72 -96 140 Z", small, (0, at), 20, .55, 160, 20, 7, rough=.25, seed=3)
    eye(m["iron"], at, 150, 31)
    for x in (-16, 0, 16):
        cone(m["iron"], (x, 0, 1160), (x * 3.0, 0, 1230 if x else 1262), 9, 6)


@axe(540)
def skullsplitter(m):
    """A narrow, very thick wedge that drives through helmets, with an iron skull behind it."""
    at = 1060
    low = butt(m["iron"], 0, 24)
    haft(m["wood"], low, 1190, 18)
    wound([(0, 0, 130), (0, 0, 330)], 20, m["black_leather"], 18, 3)
    for x in (-18, 18):
        block(m["iron"], (x, 0, 890), (8, 24, 250), 3)
    for z in (790, 860, 930):
        studs(m["steel"], [(0, 19, z)], 7); band(m["iron"], z - 30, 9, 26)
    outline = "M 6 -46 L 70 -40 Q 120 -48 166 -92 L 204 -84 Q 216 0 200 74 L 162 82 Q 118 44 70 40 L 6 46 Z"
    plate(m["steel"], outline, "M 204 -84 Q 216 0 200 74", (0, at), 34, .75, 220, 74, 9, nicks=4, nick=6, seed=9, rough=.1,
          grooves=[("M 60 0 L 120 0", 4, 10), ("M 60 20 L 104 20", 3, 8), ("M 60 -20 L 104 -20", 3, 8)])
    eye(m["iron"], at, 130, 33)
    block(m["iron"], (-46, 0, at), (52, 46, 60), 8)
    skull(m["dark_steel"], (-96, 0, at + 8), 50)
    spike(m["iron"], 1185, 60, 20)


@axe(570)
def bloodletter(m):
    """Slender and hooked like a claw. Grooves lead the blood away from the edge."""
    at = 1000
    low = butt(m["dark_steel"], 0, 19, 60)
    haft(m["red_wood"], low, 1190, 14)
    wound([(0, 0, 150), (0, 0, 420)], 16, m["black_leather"], 14, 3, cross=True)
    for z in (140, 432, 700):
        band(m["dark_steel"], z, 12, 20)
    outline = "M 6 18 Q 70 26 104 78 Q 134 140 108 252 Q 196 150 178 -10 Q 160 -150 40 -236 Q 118 -120 106 -58 Q 90 -14 6 -22 Z"
    plate(m["steel"], outline, "M 108 252 Q 196 150 178 -10 Q 160 -150 40 -236", (0, at), 13, .6, 260, 26, 5, blood=.34, seed=5,
          grooves=[("M 124 194 Q 158 110 142 0 Q 130 -80 90 -150", 3.4, 8), ("M 122 130 Q 136 70 122 6", 2.6, 7), ("M 40 0 L 100 8", 2.6, 6)])
    plate(m["steel"], "M -6 16 Q -50 20 -92 70 Q -76 6 -50 -14 Q -30 -24 -6 -18 Z", "M -92 70 Q -76 6 -50 -14", (0, at), 11, .6, 120, 10, 4)
    eye(m["dark_steel"], at, 86, 22)
    ball(m["red_gem"], (0, -22, at), 12); ball(m["red_gem"], (0, 22, at), 12)
    spike(m["dark_steel"], 1180, 96, 13)


@axe(560)
def warlords_axe(m):
    """A commander's axe: a great and a small blade with gilded borders and woven bands."""
    at = 1010
    low = butt(m["gold"], 0, 27)
    haft(m["dark_wood"], low, 1160, 17)
    wound([(0, 0, 150), (0, 0, 400)], 19.5, m["red_rags"], 16, 3, cross=True)
    for z in (140, 412, 600, 760):
        collar(m["gold"], z, 36, 25)
    edge = "M 128 190 Q 216 70 208 -10 Q 204 -110 128 -190"
    outline = "M 8 56 L 44 56 Q 84 60 92 108 Q 94 160 128 190 Q 216 70 208 -10 Q 204 -110 128 -190 Q 94 -160 92 -108 Q 84 -60 44 -56 L 8 -56 Z"
    plate(m["steel"], outline, edge, (0, at), 18, .55, 220, 32, 7, pattern=knots(44), margin=13, cut=7)
    # A gilded border lies on the steel, inside the edge.
    plate(m["gold"], "M 122 158 Q 176 66 168 -8 Q 166 -94 122 -158 L 115 -148 Q 156 -88 158 -8 Q 166 60 115 148 Z", None, (0, at), 15, .9, 300, 1, 3)
    plate(m["steel"], "M -8 44 L -40 44 Q -66 48 -84 104 Q -128 60 -128 0 Q -128 -60 -84 -104 Q -66 -48 -40 -44 L -8 -44 Z", "M -84 104 Q -128 60 -128 0 Q -128 -60 -84 -104",
          (0, at), 17, .55, 160, 22, 6, pattern=knots(34), margin=10, cut=6)
    eye(m["gold"], at, 160, 30)
    ball(m["red_gem"], (0, -29, at), 17); ball(m["red_gem"], (0, 29, at), 17)
    ring(m["gold"], (0, -29, at), 19, 4); ring(m["gold"], (0, 29, at), 19, 4)
    lathe([(1100, 20), (1106, 29), (1118, 29), (1126, 18), (1134, 25), (1144, 14)], m["gold"])
    plate(m["steel"], "M 0 0 L 13 0 L 13 14 Q 38 40 30 60 Q 20 100 0 146 Z", "M 13 14 Q 38 40 30 60 Q 20 100 0 146", (0, 1138), 13, .6, 160, 16, 4, mirror="x")


@axe(540)
def beheader(m):
    """A slanting blade like that of a guillotine, held by two arms."""
    low = butt(m["iron"], 0, 25)
    haft(m["grey_wood"], low, 1230, 19)
    wound([(0, 0, 130), (0, 0, 350)], 21, m["rags"], 19, 8)
    outline = "M 52 -270 L 118 -300 L 216 206 L 62 226 L 62 170 L 52 150 Z"
    plate(m["dark_steel"], outline, "M 118 -300 L 216 206", (0, 980), 17, .8, 320, 44, 6, nicks=5, nick=6, seed=21, rough=.15, blood=.18,
          holes="M 84 110 L 128 104 L 134 140 L 84 146 Z M 80 -40 L 108 -44 L 112 -10 L 80 -6 Z", grooves=[("M 74 -230 L 74 -70", 3, 5)])
    for z in (1145, 790):
        block(m["iron"], (40, 0, z), (96, 44, 34), 6); eye(m["iron"], z, 60, 28); studs(m["steel"], [(74, 22, z)], 8)
    chain(m["iron"], [(-8, -24, 1110), (30, -34, 1010), (-6, -28, 930), (24, -34, 850), (0, -26, 820)], 13, 3)
    lathe([(1220, 24), (1226, 28), (1242, 28), (1250, 12), (1252, .5)], m["iron"])


@axe(560)
def doomcleaver(m):
    """Black horned blades around a skull with embers in its eyes."""
    at = 1130
    low = butt(m["black_steel"], 0, 24, 60)
    haft(m["black_steel"], low, 1260, 16)
    wound([(0, 0, 150), (0, 0, 420)], 18.5, m["black_leather"], 17, 6)
    for z in (140, 432, 600, 780):
        band(m["black_steel"], z, 14, 25)
        for x in (-1, 1):
            cone(m["black_steel"], (x * 18, 0, z), (x * 48, 0, z + 26), 8, 8, (x * 6, 0, -8))
    outline = "M 6 48 Q 52 36 78 74 Q 104 130 70 236 Q 148 196 168 110 L 196 122 L 178 56 L 206 20 L 180 -14 L 196 -78 L 164 -70 Q 140 -176 58 -240 Q 92 -140 72 -78 Q 50 -38 6 -48 Z"
    edge = "M 70 236 Q 148 196 168 110 L 196 122 L 178 56 L 206 20 L 180 -14 L 196 -78 L 164 -70 Q 140 -176 58 -240"
    plate(m["black_steel"], outline, edge, (0, at), 20, .5, 220, 26, 6, mirror="x", rough=.12,
          grooves=[*runes("M 116 150 Q 148 0 108 -150", 30, 1.35, 11, 3, 8)])
    eye(m["black_steel"], at, 160, 30)
    for y in (-1, 1):
        skull(m["dark_steel"], (0, 30 * y, at + 6), 50, y, eyes=m["ember"])
    tube([(-34, 0, at + 60), (-74, 0, at + 100), (-66, 0, at + 190)], [15, 11, .8], m["horn"], 14)
    tube([(34, 0, at + 60), (74, 0, at + 100), (66, 0, at + 190)], [15, 11, .8], m["horn"], 14)
    spike(m["black_steel"], 1230, 160, 18)


@axe(520)
def ironmaul(m):
    """Half axe, half hammer: a stout blade and a banded block of iron."""
    at = 1030
    low = butt(m["iron"], 0, 29)
    haft(m["wood"], low, 1150, 21)
    wound([(0, 0, 130), (0, 0, 370)], 23, m["leather"], 20, 14)
    for z in (390, 640, 880):
        band(m["iron"], z, 18, 29)
    outline = "M 6 -60 L 58 -58 Q 90 -70 104 -120 L 164 -108 Q 184 0 164 108 L 104 120 Q 90 70 58 58 L 6 60 Z"
    plate(m["iron"], outline, "M 164 -108 Q 184 0 164 108", (0, at), 30, .7, 200, 46, 9, nicks=4, nick=7, seed=6, rough=.2)
    block(m["iron"], (0, 0, at), (92, 78, 134), 9)
    block(m["iron"], (-80, 0, at), (90, 92, 112), 7)
    block(m["dark_steel"], (-136, 0, at), (42, 112, 142), 12)
    for x in (-46, -108):
        block(m["dark_steel"], (x, 0, at), (14, 102, 126), 4)
    studs(m["steel"], [(0, 39, at - 42), (0, 39, at + 42), (30, 39, at), (-26, 39, at)], 9)
    for x in (-24, 24):
        block(m["iron"], (x, 0, 900), (8, 26, 160), 3)
    lathe([(1096, 32), (1102, 36), (1122, 36), (1140, 22), (1152, 26), (1164, 16), (1170, .5)], m["iron"])


@axe(580)
def frostreaver(m):
    """A northern bearded axe of pale steel, with woven beasts and runes, bound in fur."""
    at = 1060
    low = butt(m["silver"], 0, 23)
    haft(m["pale_wood"], low, 1210, 16.5)
    wound([(0, 0, 140), (0, 0, 340)], 19, m["blue_rags"], 17, 4)
    tuft(m["fur"], 945, 20, 60, 260, 3); band(m["silver"], 948, 14, 25)
    tuft(m["fur"], 366, 20, 40, 160, 4); band(m["silver"], 366, 12, 24)
    outline = "M 6 40 Q 70 44 112 78 Q 150 108 188 160 Q 214 60 204 -40 Q 196 -150 150 -238 L 98 -224 Q 112 -130 84 -76 Q 60 -40 6 -40 Z"
    plate(m["cold_steel"], outline, "M 188 160 Q 214 60 204 -40 Q 196 -150 150 -238", (0, at), 16, .5, 230, 30, 6, pattern=knots(40, .32), margin=12, cut=6, nicks=2, nick=5, seed=3)
    plate(m["cold_steel"], "M -6 34 L -48 30 Q -84 52 -110 44 Q -84 18 -84 0 Q -84 -18 -110 -44 Q -84 -52 -48 -30 L -6 -34 Z", None, (0, at), 15, .7, 140, 1, 7, grooves=runes("M -62 -22 L -62 24", 24, 1.2, 4, 2.4, 6))
    eye(m["silver"], at, 110, 26)
    lathe([(1200, 19), (1204, 25), (1214, 25), (1222, 14), (1234, 20), (1246, 12), (1250, .5)], m["silver"])


@axe(560)
def worldsplitter(m):
    """The largest axe there is: two vast split blades, cracked, with fire deep in the cracks."""
    at = 1110
    low = butt(m["dark_steel"], 0, 28, 40)
    haft(m["black_steel"], low, 1330, 20)
    wound([(0, 0, 150), (0, 0, 430)], 22, m["leather"], 20, 3)
    for z in (138, 444, 590, 720):
        collar(m["dark_steel"], z, 40, 31, 20)
    edge = "M 60 316 Q 176 250 196 96 L 206 60 L 176 14 L 176 -14 L 206 -60 L 196 -96 Q 176 -250 60 -316"
    outline = "M 8 96 L 30 96 Q 52 130 34 214 Q 30 270 60 316 Q 176 250 196 96 L 206 60 L 176 14 L 120 10 L 104 0 L 120 -10 L 176 -14 L 206 -60 L 196 -96 Q 176 -250 60 -316 Q 30 -270 34 -214 Q 52 -130 30 -96 L 8 -96 Z"
    cracks = "M 104 0 L 84 26 L 92 60 L 70 92 L 80 130 M 92 60 L 122 88 L 118 130 L 140 160 M 104 0 L 84 -26 L 94 -58 L 74 -100 L 84 -150 M 94 -58 L 128 -84 L 124 -120 M 84 26 L 50 34 M 84 -26 L 46 -30"
    plate(m["dark_steel"], outline, edge, (0, at), 24, .5, 300, 36, 8, mirror="x", nicks=6, nick=7, seed=31, rough=.18, grooves=[(cracks, 5.5, 26), ("M 56 262 Q 140 210 158 96", 3, 6), ("M 56 -262 Q 140 -210 158 -96", 3, 6)])
    for x in (-1, 1):                                  # the glow lies at the bottom of the cracks
        for l in line(cracks, 6):
            tube([(x * p[0], 0, at + p[1]) for p in l[::3]], 2.6, m["ember"], 6, n=30, flat=2.0)
    eye(m["dark_steel"], at, 230, 34)
    for z in (-70, 70):
        band(m["iron"], at + z, 22, 42)
    ball(m["ember"], (0, -26, at), 15); ball(m["ember"], (0, 26, at), 15)
    for y in (-1, 1):
        ring(m["iron"], (0, 34 * y, at), 20, 6)
    spike(m["dark_steel"], 1310, 150, 24)
