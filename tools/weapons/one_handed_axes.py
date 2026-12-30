from weapon_parts import *
from . import weapon

axe = lambda cells=(2, 4), grip=150: weapon("one_handed_axe", cells, grip)


@axe((2, 3), 120)
def hand_axe(m):
    """A plain wedge on a worn handle."""
    shaft(m["wood"], 470, 14, m=m)
    wound([(0, 0, 40), (0, 0, 150)], 15, m["tan_leather"], 15, 2)
    plate(m["iron"], "M 4 -34 L 44 -34 Q 84 -46 128 -78 L 146 -74 Q 156 0 142 66 L 126 66 Q 88 38 44 32 L 4 32 Z", "M 146 -74 Q 156 0 142 66", (0, 410), 20, .5, 150, 30, 6, nicks=3, nick=4, rough=.2)
    block(m["iron"], (-22, 0, 410), (30, 34, 58), 5)
    eye(m["iron"], 410, 76, 21)


@axe()
def bearded_axe(m):
    """The lower edge reaches far down, to hook a shield."""
    shaft(m["wood"], 640, 14, m=m)
    wound([(0, 0, 50), (0, 0, 210)], 15.5, m["leather"], 15, 3)
    plate(m["steel"], "M 4 26 L 50 28 Q 100 40 150 74 Q 184 -30 168 -186 L 96 -178 Q 104 -80 66 -44 Q 46 -28 4 -28 Z", "M 150 74 Q 184 -30 168 -186", (0, 575), 16, .5, 190, 30, 6, nicks=3, nick=5,
          grooves=[("M 60 6 Q 104 10 130 34", 2.6, 5), ("M 60 -14 Q 104 -26 118 -130", 2.6, 5)])
    eye(m["iron"], 575, 84, 22); block(m["iron"], (-24, 0, 575), (24, 30, 40), 5)
    lathe([(636, 16), (640, 19), (650, 19), (658, .5)], m["iron"])


@axe()
def broad_axe(m):
    """A wide, flat blade, as tall as half the haft."""
    shaft(m["grey_wood"], 590, 15, m=m)
    wound([(0, 0, 40), (0, 0, 180)], 16.5, m["black_leather"], 17, 3)
    plate(m["steel"], "M 4 -44 L 40 -46 Q 60 -90 98 -156 L 156 -170 Q 206 0 156 170 L 98 156 Q 60 90 40 46 L 4 44 Z", "M 156 -170 Q 206 0 156 170", (0, 490), 13, .6, 200, 44, 5, nicks=4, nick=5, seed=4, rough=.12,
          grooves=[("M 92 -92 Q 118 0 92 92", 2.6, 5)])
    eye(m["iron"], 490, 110, 23)
    studs(m["iron"], [(38, 13, 516), (38, 13, 464)], 6)


@axe()
def spiked_axe(m):
    """A short blade, and behind it a spike as long as a hand."""
    shaft(m["dark_wood"], 630, 14, m=m)
    wound([(0, 0, 50), (0, 0, 220)], 15.5, m["black_leather"], 15, 5, cross=True)
    plate(m["steel"], "M 4 -28 L 48 -30 Q 82 -44 104 -102 Q 158 -60 158 8 Q 158 66 118 104 Q 86 46 48 30 L 4 28 Z", "M 104 -102 Q 158 -60 158 8 Q 158 66 118 104", (0, 560), 17, .5, 160, 26, 6)
    cone(m["steel"], (-16, 0, 560), (-168, 0, 534), 19, 4, (0, 0, 9))
    eye(m["iron"], 560, 80, 23)
    spike(m["iron"], 622, 76, 13)
    band(m["iron"], 420, 10, 18)


@axe()
def raiding_axe(m):
    """Thin and quick, from the north."""
    shaft(m["pale_wood"], 660, 12.5, m=m)
    wound([(0, 0, 40), (0, 0, 170)], 14, m["blue_rags"], 14, 3)
    plate(m["cold_steel"], "M 4 18 L 38 18 Q 96 30 152 92 Q 172 0 150 -104 Q 124 -58 38 -22 L 4 -20 Z", "M 152 92 Q 172 0 150 -104", (0, 600), 12, .5, 170, 22, 5,
          grooves=runes("M 60 -4 L 134 -2", 28, 1.3, 5, 2.2, 5))
    eye(m["iron"], 600, 58, 19)
    lathe([(656, 13), (660, 16), (668, 16), (674, .5)], m["iron"])
    ring(m["iron"], (0, 0, 0), 14, 3.4)


@axe()
def double_axe(m):
    """Two matching blades."""
    shaft(m["wood"], 600, 14, m=m)
    wound([(0, 0, 50), (0, 0, 230)], 15.5, m["leather"], 16, 3)
    plate(m["steel"], "M 4 -34 L 34 -34 Q 70 -52 92 -128 Q 158 -70 158 0 Q 158 70 92 128 Q 70 52 34 34 L 4 34 Z", "M 92 -128 Q 158 -70 158 0 Q 158 70 92 128", (0, 520), 17, .5, 160, 26, 6, mirror="x",
          grooves=[("M 60 0 L 112 0", 3, 6), ("M 58 14 Q 90 26 108 66", 2.6, 6), ("M 58 -14 Q 90 -26 108 -66", 2.6, 6)])
    eye(m["iron"], 520, 100, 24); ball(m["iron"], (0, -22, 520), 9)
    spike(m["iron"], 592, 60, 13); band(m["iron"], 330, 12, 19)


@axe()
def cleaver(m):
    """A butcher's blade that has seen much work."""
    shaft(m["grey_wood"], 610, 16, "rust", m)
    wound([(0, 0, 40), (0, 0, 200)], 17.5, m["rags"], 18, 6)
    plate(m["worn_steel"], "M 8 -128 L 130 -134 Q 146 -132 148 -110 L 156 108 L 12 116 Z", "M 146 -126 L 156 108", (0, 494), 12, .75, 200, 38, 5, nicks=8, nick=7, seed=5, rough=.25, blood=.5,
          holes="M 104 78 Q 104 66 116 66 Q 128 66 128 78 Q 128 90 116 90 Q 104 90 104 78 Z")
    for z in (404, 580):
        band(m["rust"], z, 26, 22); block(m["rust"], (30, 0, z), (44, 32, 20), 3); studs(m["iron"], [(42, 16, z)], 6)


@axe()
def war_axe(m):
    """A soldier's axe with steel straps down the haft."""
    shaft(m["wood"], 620, 14.5, m=m)
    wound([(0, 0, 50), (0, 0, 210)], 16, m["black_leather"], 16, 3)
    for y in (-14, 14):
        block(m["steel"], (0, y, 420), (15, 5, 200), 1.5)
    studs(m["iron"], [(0, 17, z) for z in (340, 400, 460)], 6)
    plate(m["steel"], "M 4 -36 L 50 -38 Q 76 -60 84 -112 L 126 -128 Q 176 -40 168 40 Q 164 86 136 124 L 100 100 Q 80 54 50 38 L 4 36 Z", "M 126 -128 Q 176 -40 168 40 Q 164 86 136 124", (0, 550), 18, .5, 180, 30, 7, grooves=[("M 84 70 Q 116 0 98 -84", 2.8, 5)])
    plate(m["steel"], "M -4 -26 L -40 -26 L -58 -40 L -66 -40 L -66 40 L -58 40 L -40 26 L -4 26 Z", None, (0, 550), 20, .9, 120, 1, 6)
    eye(m["iron"], 550, 96, 24)
    lathe([(612, 16), (617, 20), (628, 20), (640, 9), (642, .5)], m["iron"])


@axe()
def crescent_axe(m):
    """A thin half-moon on two slender arms."""
    shaft(m["dark_wood"], 640, 13, m=m)
    wound([(0, 0, 50), (0, 0, 210)], 14.5, m["red_rags"], 13, 3, cross=True)
    plate(m["steel"], "M 4 -12 L 104 -28 Q 96 -96 40 -168 Q 172 -120 172 0 Q 172 120 40 168 Q 96 96 104 28 L 4 12 Z", "M 40 -168 Q 172 -120 172 0 Q 172 120 40 168", (0, 510), 12, .6, 190, 24, 5,
          holes="M 112 -14 L 134 -8 L 134 8 L 112 14 Z", grooves=[("M 118 -40 Q 122 -84 92 -120", 2.4, 5), ("M 118 40 Q 122 84 92 120", 2.4, 5)])
    eye(m["dark_steel"], 510, 60, 20)
    ball(m["dark_steel"], (0, 0, 650), 19); band(m["dark_steel"], 632, 8, 18)


@axe()
def horned_axe(m):
    """Two horns curl around the blade."""
    shaft(m["dark_wood"], 610, 15, m=m)
    wound([(0, 0, 50), (0, 0, 220)], 16.5, m["leather"], 17, 3)
    plate(m["dark_steel"], "M 4 -40 L 50 -44 Q 84 -56 110 -100 L 142 -96 Q 160 0 142 96 L 110 100 Q 84 56 50 44 L 4 40 Z", "M 142 -96 Q 160 0 142 96", (0, 520), 19, .5, 170, 28, 7, rough=.15, nicks=3, nick=5)
    eye(m["iron"], 520, 120, 27)
    for s in (-1, 1):
        tube([(-10, 0, 520 + s * 46), (30, 0, 520 + s * 92), (92, 0, 520 + s * 134), (160, 0, 520 + s * 118), (168, 0, 520 + s * 84)], [17, 16, 13, 8, .8], m["horn"], 16)
        band(m["iron"], 520 + s * 66, 12, 26)
    tube([(-16, 0, 520), (-60, 0, 526), (-92, 0, 566)], [16, 11, .8], m["horn"], 16)


@axe()
def saw_axe(m):
    """Its edge is a row of ragged teeth."""
    shaft(m["grey_wood"], 620, 15, "rust", m)
    wound([(0, 0, 40), (0, 0, 190)], 16.5, m["red_rags"], 18, 9)
    teeth = "M 110 130 L 126 108 L 162 104 L 142 82 L 176 66 L 150 48 L 184 26 L 154 10 L 186 -14 L 154 -28 L 182 -52 L 148 -64 L 172 -92 L 138 -98 L 152 -128 L 112 -126"
    plate(m["rust"], teeth + " Q 96 -70 46 -38 L 4 -36 L 4 36 L 46 38 Q 92 66 110 130 Z", teeth, (0, 540), 15, .6, 190, 14, 5, rough=.35, seed=7, grooves=[("M 70 30 Q 104 50 116 90", 2.6, 6), ("M 70 -30 Q 104 -50 116 -90", 2.6, 6)])
    eye(m["rust"], 540, 96, 24)
    chain(m["iron"], [(-14, -18, 500), (-30, -20, 440), (-18, -20, 390), (4, -20, 360)], 10, 2.4)


@axe()
def bone_reaver(m):
    """The sharpened shoulder blade of something huge, lashed to its leg bone."""
    tube([(0, 0, 14), (4, 0, 200), (-3, 0, 420), (0, 0, 640)], [17, 14, 14, 18], m["bone"], 18)
    for x in (-10, 10):
        ball(m["bone"], (x, 0, 12), 18); ball(m["bone"], (x, 0, 644), 18)
    wound([(1, 0, 60), (3, 0, 220)], 16.5, m["black_leather"], 16, 3)
    plate(m["bone"], "M 4 -30 Q 60 -34 92 -84 Q 118 -130 158 -152 Q 186 -60 176 30 Q 170 100 132 138 Q 116 84 70 50 Q 40 32 4 34 Z", "M 158 -152 Q 186 -60 176 30 Q 170 100 132 138", (0, 530), 17, .45, 190, 24, 9, rough=.35, nicks=5, nick=6, seed=6,
          ridges=[("M 10 6 Q 80 4 150 -20", 9, 9)], grooves=[("M 96 -40 L 130 -84 L 126 -104", 2, 5), ("M 110 60 L 140 74", 2, 5)])
    wound([(0, 0, 486), (0, 0, 574)], 19, m["rags"], 15, 8)
    wound([(-20, 0, 500), (36, 0, 566)], 17, m["rags"], 13, 9)


@axe()
def berserkers_axe(m):
    """Scarred by a hundred fights, with bear hide around the haft."""
    shaft(m["wood"], 630, 15, m=m)
    wound([(0, 0, 40), (0, 0, 130)], 16.5, m["leather"], 17, 3)
    for z in (400, 360, 320):
        tuft(m["fur"], z, 20, 54, 170, z)
    band(m["iron"], 412, 12, 21)
    plate(m["worn_steel"], "M 4 -40 L 52 -44 Q 86 -70 100 -152 L 152 -140 Q 190 -10 166 128 L 112 142 Q 88 66 52 42 L 4 40 Z", "M 152 -140 Q 190 -10 166 128", (0, 540), 20, .5, 190, 34, 7, nicks=10, nick=9, seed=14, rough=.25, blood=.3,
          grooves=[("M 70 60 L 140 10", 2.2, 7), ("M 92 -50 L 150 -96", 2.2, 7), ("M 82 -8 L 132 -44", 1.8, 5)])
    cone(m["iron"], (-20, 0, 552), (-84, 0, 552), 16, 4)
    eye(m["iron"], 540, 104, 25)


@axe()
def gallows_axe(m):
    """Black, plain and square, with the hangman's rope around it."""
    shaft(m["dark_wood"], 640, 15, m=m)
    wound([(0, 0, 60), (0, 0, 400)], 17, m["string"], 13, 3)
    tube([(16, -8, 402), (40, -14, 380), (58, -14, 320), (40, -14, 262), (18, -14, 300), (30, -14, 366), (44, -14, 392)], 6.5, m["string"], 10, n=90)
    plate(m["black_steel"], "M 4 -30 L 56 -30 L 56 -128 L 148 -152 L 172 92 L 56 74 L 56 34 L 4 34 Z", "M 148 -152 L 172 92", (0, 560), 15, .7, 190, 30, 6, holes="M 84 -92 L 110 -98 L 124 44 L 98 40 Z", nicks=2, nick=5)
    eye(m["black_steel"], 560, 90, 24)
    lathe([(632, 17), (636, 21), (648, 21), (654, 12), (656, .5)], m["black_steel"])


@axe()
def soulcleaver(m):
    """Faces scream in the cold steel of its blade."""
    shaft(m["black_steel"], 610, 13, "silver", m)
    wound([(0, 0, 50), (0, 0, 230)], 15, m["black_leather"], 14, 3, cross=True)
    faces = []
    for x, z, s, a in ((104, 70, 1.0, 10), (118, -12, 1.15, -4), (98, -92, .9, -20)):
        c, d = math.cos(math.radians(a)) * s, math.sin(math.radians(a)) * s
        at = lambda *p: " L ".join("%f %f" % (x + u * c - w * d, z + u * d + w * c) for u, w in p)
        faces += [("M " + at((-11, 9), (-5, 6)), 4.2, 9), ("M " + at((11, 9), (5, 6)), 4.2, 9), ("M " + at((0, -8), (0, -22)), 5.0, 10),
                  ("M " + at((-19, 14), (-10, 28), (10, 28), (19, 14), (13, -20), (0, -34), (-13, -20), (-19, 14)), 1.8, 4)]
    plate(m["cold_steel"], "M 4 -34 L 36 -36 Q 58 -60 54 -150 Q 100 -168 128 -194 Q 190 -60 172 60 Q 158 130 100 176 Q 96 130 60 116 Q 62 60 36 36 L 4 34 Z", "M 128 -194 Q 190 -60 172 60 Q 158 130 100 176", (0, 520), 17, .6, 220, 22, 7, grooves=faces)
    plate(m["cold_steel"], "M -4 -26 L -30 -22 Q -60 -30 -88 -72 Q -80 0 -104 60 Q -60 30 -30 24 L -4 26 Z", "M -88 -72 Q -80 0 -104 60", (0, 520), 13, .6, 120, 10, 5)
    eye(m["silver"], 520, 100, 22)
    for s in (-1, 1):
        ball(m["ghost"], (0, 20 * s, 520), 10)
    spike(m["silver"], 602, 70, 12)
