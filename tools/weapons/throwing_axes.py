from weapon_parts import *
from . import weapon

axe = lambda: weapon("throwing_axe", (2, 3), 110)


@axe()
def throwing_axe(m):
    shaft(m["wood"], 400, 11, m=m)
    plate(m["iron"], "M 2 -24 L 34 -24 Q 64 -36 96 -70 Q 130 0 96 62 Q 64 32 34 24 L 2 24 Z", "M 96 -70 Q 130 0 96 62", (0, 354), 14, .5, 120, 20, 5)
    eye(m["iron"], 354, 56, 17); band(m["iron"], 60, 9, 15)


@axe()
def hatchet(m):
    """A woodsman's tool, with a flat poll for driving pegs."""
    tube([(10, 0, 4), (0, 0, 60), (-3, 0, 180), (0, 0, 390)], [17, 13, 12, 12], m["pale_wood"], 16, .75)
    plate(m["worn_steel"], "M 2 -30 L 40 -32 L 88 -58 L 104 -56 Q 112 0 102 44 L 88 46 L 40 32 L -34 32 L -34 -26 L 2 -26 Z", "M 104 -56 Q 112 0 102 44", (0, 350), 17, .6, 120, 26, 5, rough=.15)


@axe()
def bearded_hatchet(m):
    shaft(m["wood"], 410, 11, m=m)
    wound([(0, 0, 30), (0, 0, 120)], 12, m["leather"], 12, 3)
    plate(m["steel"], "M 2 20 L 34 20 Q 74 26 104 52 Q 128 -30 112 -134 L 62 -122 Q 70 -56 40 -28 Q 26 -20 2 -20 Z", "M 104 52 Q 128 -30 112 -134", (0, 370), 13, .5, 130, 20, 5, grooves=[("M 44 0 Q 80 0 92 -88", 2.2, 4)])
    eye(m["iron"], 370, 48, 17)


@axe()
def tomahawk(m):
    """Slim, with a spike behind and feathers below the head."""
    haft(m["red_wood"], 0, 420, 10.5)
    wound([(0, 0, 20), (0, 0, 110)], 11.5, m["tan_leather"], 11, 3)
    plate(m["dark_steel"], "M 2 -14 L 54 -14 Q 74 -22 88 -46 L 102 -42 Q 110 0 102 36 L 88 38 Q 74 18 54 14 L 2 14 Z", "M 102 -42 Q 110 0 102 36", (0, 380), 11, .6, 120, 16, 4)
    cone(m["dark_steel"], (-10, 0, 380), (-94, 0, 370), 11, 4)
    eye(m["dark_steel"], 380, 38, 16)
    wound([(0, 0, 318), (0, 0, 346)], 12, m["tan_leather"], 8, 5)
    feather(m["rags"], (-8, 324), 84, 22, -14, -12); feather(m["horn"], (6, 322), 92, 22, 10, -15)


@axe()
def francisca(m):
    """The haft curves, and the head sweeps upward."""
    tube([(26, 0, 4), (6, 0, 90), (-8, 0, 210), (-2, 0, 330), (14, 0, 400)], [14, 11, 11, 11.5, 12], m["wood"], 16)
    lathe([(0, 12), (3, 17), (12, 17), (16, 11)], m["iron"], at=(.026, 0))
    plate(m["steel"], "M -14 -22 Q 36 -26 64 -46 Q 92 -58 118 -52 Q 138 20 108 112 Q 84 72 48 44 Q 20 26 -10 26 Z", "M 118 -52 Q 138 20 108 112", (8, 352), 15, .5, 130, 20, 5, nicks=2, nick=4, grooves=[("M 40 6 Q 80 14 100 56", 2.2, 4)])
    band(m["iron"], 352, 48, 19)


@axe()
def raiders_hatchet(m):
    shaft(m["dark_wood"], 410, 12, m=m)
    tuft(m["fur"], 128, 15, 44, 170, 2); tuft(m["fur"], 90, 15, 44, 150, 3); band(m["iron"], 136, 10, 16)
    plate(m["worn_steel"], "M 2 -28 L 34 -30 Q 58 -52 70 -106 L 104 -98 Q 132 -10 114 76 L 78 86 Q 58 44 34 30 L 2 28 Z", "M 104 -98 Q 132 -10 114 76", (0, 350), 15, .5, 130, 22, 5, nicks=8, nick=7, seed=3, rough=.25, blood=.25)
    eye(m["iron"], 350, 66, 18)


@axe()
def twin_hatchet(m):
    shaft(m["wood"], 400, 11, m=m)
    wound([(0, 0, 30), (0, 0, 130)], 12, m["black_leather"], 12, 3)
    plate(m["steel"], "M 2 -22 L 26 -22 Q 48 -34 62 -82 Q 108 -44 108 0 Q 108 44 62 82 Q 48 34 26 22 L 2 22 Z", "M 62 -82 Q 108 -44 108 0 Q 108 44 62 82", (0, 340), 13, .5, 110, 18, 5, mirror="x", holes="M 56 -9 L 72 0 L 56 9 L 46 0 Z")
    eye(m["iron"], 340, 62, 17); ball(m["iron"], (0, 0, 406), 13)


@axe()
def bone_hatchet(m):
    """A wolf's jaw with its teeth outward."""
    haft(m["grey_wood"], 0, 400, 12)
    wound([(0, 0, 24), (0, 0, 110)], 13, m["rags"], 13, 4)
    tube([(-34, 0, 392), (0, 0, 372), (46, 0, 350), (92, 0, 310), (112, 0, 244)], [10, 16, 17, 15, 7], m["bone"], 14, .7)
    tube([(-20, 0, 372), (-44, 0, 402), (-40, 0, 424)], [14, 11, 5], m["bone"], 12, .6)
    for i, (x, z, l) in enumerate(((44, 366, 24), (62, 356, 28), (80, 342, 30), (96, 324, 30), (108, 302, 34), (116, 276, 46), (118, 252, 24))):
        a = .95 - i * .19
        cone(m["bone"], (x, 0, z), (x + l * math.cos(a), 0, z + l * math.sin(a)), 8, 10, (0, 0, 3))
    wound([(0, 0, 344), (0, 0, 392)], 17, m["tan_leather"], 11, 7); wound([(-14, 0, 384), (24, 0, 356)], 18, m["tan_leather"], 10, 8)


@axe()
def hurlbat(m):
    """One piece of iron, with a point at every end."""
    plate(m["dark_steel"], "M 0 0 L 9 44 L 9 280 Q 36 284 58 262 Q 92 270 96 232 Q 128 300 98 372 Q 84 342 54 338 Q 28 336 14 350 L 14 366 L 24 372 L 0 432 L -24 372 L -14 366 L -14 340 L -30 336 L -100 318 L -30 296 L -9 290 L -9 44 Z",
          "M 9 44 L 0 0 L -9 44 M 58 262 Q 92 270 96 232 Q 128 300 98 372 Q 84 342 54 338 M 24 372 L 0 432 L -24 372 M -30 336 L -100 318 L -30 296", (0, 0), 10, .9, 500, 13, 4, grooves=[("M 0 70 L 0 270", 2.4, 4)])
    wound([(0, 0, 80), (0, 0, 170)], 10, m["black_leather"], 11, 3)


@axe()
def winged_axe(m):
    """Its two blades are spread like the wings of a bird."""
    shaft(m["dark_wood"], 380, 10.5, "silver", m)
    wing = "M 2 -14 Q 40 -18 62 8 Q 88 40 122 124 Q 130 60 112 14 L 120 6 Q 110 -28 88 -44 L 92 -54 Q 66 -78 38 -76 L 36 -86 Q 18 -70 2 -40 Z"
    plate(m["steel"], wing, "M 122 124 Q 130 60 112 14 L 120 6 Q 110 -28 88 -44 L 92 -54 Q 66 -78 38 -76 L 36 -86", (0, 322), 11, .6, 140, 14, 5, mirror="x",
          grooves=[("M 24 -30 Q 74 -10 108 70", 2.4, 5), ("M 20 -44 Q 66 -36 98 6", 2.2, 5), ("M 18 -58 Q 46 -56 74 -40", 2, 4)])
    eye(m["silver"], 312, 66, 17); spike(m["silver"], 374, 50, 10)


@axe()
def skullbiter(m):
    """The edge is a row of teeth that lean inward."""
    shaft(m["dark_wood"], 410, 12, m=m)
    wound([(0, 0, 30), (0, 0, 140)], 13, m["red_rags"], 13, 3)
    teeth = "M 74 92 L 108 70 L 96 54 L 126 36 L 108 20 L 134 0 L 110 -14 L 130 -40 L 102 -46 L 114 -76 L 84 -74 L 86 -102"
    plate(m["dark_steel"], teeth + " Q 58 -60 30 -28 L 2 -26 L 2 26 L 30 28 Q 58 48 74 92 Z", teeth, (0, 346), 14, .6, 130, 14, 5, grooves=[("M 40 0 L 92 0", 2.6, 6), ("M 42 12 L 82 34", 2.2, 5), ("M 42 -12 L 82 -34", 2.2, 5)])
    cone(m["dark_steel"], (-14, 0, 346), (-62, 0, 326), 13, 6, (0, 0, 8))
    eye(m["iron"], 346, 66, 19)


@axe()
def storm_hatchet(m):
    """Lightning is etched into its blue-grey steel."""
    shaft(m["grey_wood"], 410, 11.5, m=m)
    wound([(0, 0, 30), (0, 0, 140)], 12.5, m["blue_rags"], 12, 3)
    bolt = "M 34 4 L 58 22 L 56 4 L 84 24 L 78 2 L 98 14 M 56 4 L 66 -24 L 74 -10 L 86 -48 M 66 -24 L 48 -20"
    plate(m["cold_steel"], "M 2 24 L 32 26 L 60 50 L 74 96 Q 122 40 120 -14 Q 116 -76 82 -104 L 78 -70 L 60 -44 L 32 -24 L 2 -24 Z", "M 74 96 Q 122 40 120 -14 Q 116 -76 82 -104", (0, 346), 13, .55, 130, 16, 5, grooves=[(bolt, 3, 7)])
    plate(m["cold_steel"], "M -2 18 L -34 34 L -30 14 L -76 6 L -36 -8 L -40 -26 L -2 -18 Z", None, (0, 346), 11, .5, 90, 1, 5)
    eye(m["iron"], 346, 62, 18); lathe([(404, 13), (408, 16), (416, 16), (424, .5)], m["iron"])


@axe()
def marauders_axe(m):
    """A heavy blade whose tip hooks forward."""
    shaft(m["wood"], 400, 13, "rust", m)
    wound([(0, 0, 30), (0, 0, 150)], 14, m["leather"], 14, 3)
    plate(m["worn_steel"], "M 2 -34 L 38 -36 L 58 -90 Q 92 -96 112 -84 Q 124 -10 104 38 Q 106 70 142 86 Q 104 118 68 96 Q 46 76 38 36 L 2 34 Z", "M 58 -90 Q 92 -96 112 -84 Q 124 -10 104 38 Q 106 70 142 86", (0, 336), 17, .6, 140, 24, 6, rough=.2, nicks=4, nick=5, seed=8, grooves=[("M 64 -62 Q 86 0 70 66", 3, 6)])
    eye(m["rust"], 336, 80, 21); cone(m["iron"], (0, 0, 396), (0, 0, 440), 11, 6)


@axe()
def bloodhawk(m):
    """The blade is a diving hawk, beak first."""
    shaft(m["red_wood"], 390, 11.5, "dark_steel", m)
    wound([(0, 0, 30), (0, 0, 140)], 12.5, m["black_leather"], 12, 3, cross=True)
    hawk = "M 0 -22 L 30 -20 Q 44 -60 28 -112 Q 60 -96 74 -66 L 82 -88 Q 96 -60 94 -30 Q 118 -22 134 6 Q 142 26 128 50 Q 124 26 110 24 Q 96 36 76 34 Q 70 70 96 112 Q 50 100 36 62 L 26 90 Q 8 60 0 22 Z"
    plate(m["dark_steel"], hawk, "M 28 -112 Q 60 -96 74 -66 L 82 -88 Q 96 -60 94 -30 Q 118 -22 134 6 Q 142 26 128 50", (0, 330), 13, .6, 140, 14, 5, blood=.42, seed=3,
          grooves=[("M 40 -30 Q 58 -60 50 -86", 2.2, 5), ("M 60 -24 Q 76 -44 74 -60", 2.2, 5), ("M 40 34 Q 50 66 70 90", 2.2, 5)])
    ball(m["red_gem"], (108, -10, 336), 6); ball(m["red_gem"], (108, 10, 336), 6)
    eye(m["dark_steel"], 330, 62, 18)


@axe()
def gravemaker(m):
    """A broad black head with a skull on its cheek."""
    shaft(m["black_steel"], 390, 12, "iron", m)
    wound([(0, 0, 30), (0, 0, 150)], 13.5, m["rags"], 14, 3)
    plate(m["black_steel"], "M 2 -44 L 40 -46 L 64 -108 L 122 -92 L 138 0 L 122 92 L 64 108 L 40 46 L 2 44 Z", "M 122 -92 L 138 0 L 122 92", (0, 316), 17, .6, 150, 24, 6, rough=.15)
    plate(m["black_steel"], "M -2 -26 L -30 -30 L -58 -60 L -46 -16 L -72 0 L -46 16 L -58 60 L -30 30 L -2 26 Z", None, (0, 316), 13, .5, 90, 1, 5)
    eye(m["iron"], 316, 100, 20)
    for y in (-1, 1):
        skull(m["bone"], (62, 14 * y, 322), 32, y)
    spike(m["black_steel"], 384, 46, 11)
