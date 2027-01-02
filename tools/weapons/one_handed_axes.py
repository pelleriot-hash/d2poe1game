"""One-handed axes. Each series is one axe in three grades, which share their shape and get finer. Sizes are in thousandths of a tile."""
from weapon_parts import *
from . import weapon

axe = lambda cells=(1, 3): weapon("one_handed_axe", cells, 140, slim=False, shown=0)

# --- the Iron Hatchet, the Steel Axe and the Battle Axe, after WB's picture ------------------------


def shaft(m, top, low=4):
    """An ash haft, a little bent, that the head sits on. Its end shows above the head."""
    tube([(3, 0, low), (0, 0, top * .3), (-3, 0, top * .62), (0, 0, top * .85), (0, 0, top)], [17, 16, 15.5, 16, 16.5], m["ash_wood"], flat=.9)


def straps(m, low, high, hide, strap, crossed=True):
    """The grip: leather with a strap wound over it, or two that cross."""
    line_ = [(1, 0, low), (-1, 0, high)]
    tube(line_, 16.5, m[hide], flat=.92)
    for hand in (1, -1) if crossed else (1,):
        for start in (0, math.pi) if crossed else (0,):
            ribbon(line_, 16.8, m[strap], 11, 72 if crossed else 44, 2.4, 3, .92, hand, start + .6, 0, 48)


def ferrule(m, metal, low, high, radius, nails=6):
    """An iron sleeve with a lip at both ends, nailed on all around."""
    lathe([(low, radius * .8), (low + 1, radius + 2), (low + 7, radius + 2), (low + 8, radius), (high - 8, radius), (high - 7, radius + 2), (high - 1, radius + 2), (high, radius * .8)], m[metal])
    for a in np.linspace(0, 2 * math.pi, nails, False) + math.pi / 2:
        ball(m["steel"], (radius * math.cos(a), radius * math.sin(a), (low + high) / 2), 3.6)


def hewn(m, metal, middle, size, cut):
    """A forged block with its upright corners cut off."""
    half = np.array(size) / 2

    def field(x, y, z):
        x, y, z = np.abs(x - middle[0]), np.abs(y - middle[1]), np.abs(z - middle[2])
        sides = [x - half[0], y - half[1], z - half[2], (x + y - half[0] - half[1] + cut) * .7, (x + z - half[0] - half[2] + 3) * .7, (y + z - half[1] - half[2] + 3) * .7]
        return np.max(sides, axis=0)
    sculpt(field, [(c - h - 4, c + h + 4) for c, h in zip(middle, half)], 1.5, m[metal])


def head(m, metal, middle, tall, blade, edge, stud=False, **more):
    """The eye around the haft, a flat poll behind it, and the blade. blade and edge: points from the middle of the eye."""
    hewn(m, metal, (-32, 0, middle), (34, 34, tall - 8), 6)
    hewn(m, metal, (-1, 0, middle), (52, 48, tall), 15)
    if stud:
        studs(m["bright_steel"], [(-1, 24, middle)], 7)
    plate(m[metal], "M " + blade, "M " + edge, (0, middle), 15, .45, 150, more.pop("grind", 17), 3, step=.8, **more)


@axe()
def iron_hatchet(m):
    """A woodcutter's tool: a hammered, rusty head on a plain haft with one strap around it."""
    shaft(m, 562)
    straps(m, 92, 240, "ash_wood", "brown_leather", False)
    ribbon([(0, 0, 236), (0, 0, 254)], 17, m["brown_leather"], 15, 9, 2.6, 2, .92)
    edge = "114 48 Q 130 0 121 -44 Q 114 -82 96 -119"
    head(m, "rusty_iron", 516, 60, "14 27 Q 74 28 " + edge + " L 78 -88 Q 70 -44 40 -32 L 14 -28 Z", edge, grind=14, nicks=9, nick=3, rough=.4, seed=3)


@axe()
def steel_axe(m):
    """The same axe in good steel, with a longer beard, a riveted eye and iron fittings on the haft."""
    shaft(m, 576, 12)
    straps(m, 48, 246, "black_leather", "brown_leather")
    ferrule(m, "steel", 456, 506, 22)
    ferrule(m, "steel", 242, 264, 20)
    ferrule(m, "steel", 12, 50, 21)
    lathe([(0, 2), (3, 15), (13, 20)], m["ash_wood"])
    edge = "129 53 Q 151 6 145 -42 Q 138 -98 109 -152"
    head(m, "steel", 531, 62, "14 24 Q 84 30 " + edge + " L 84 -100 Q 82 -44 44 -31 L 14 -27 Z", edge, True, grind=19, nicks=3, nick=2, rough=.2, seed=5)


@axe()
def battle_axe(m):
    """The finest: a great, long-bearded blade with woven cords inside a border, red leather and a pointed steel butt."""
    shaft(m, 604, 30)
    straps(m, 60, 272, "red_leather", "red_leather")
    ferrule(m, "bright_steel", 456, 518, 23, 8)
    ferrule(m, "bright_steel", 268, 300, 21, 8)
    ferrule(m, "bright_steel", 28, 64, 23, 8)
    lathe([(0, .5), (10, 9), (20, 18), (29, 22)], m["steel"])
    edge = "132 77 Q 168 24 164 -30 Q 157 -116 106 -192"
    cords = drawn(braid("M 30 2 Q 76 6 96 10 Q 122 -2 122 -46 Q 120 -86 106 -116", 6, 9, 52))
    head(m, "bright_steel", 548, 72, "14 28 Q 86 32 " + edge + " L 82 -122 Q 96 -62 62 -42 Q 46 -35 14 -32 Z", edge, True, grind=23, seed=6,
         pattern=lambda x, z: .36 + .64 * cords(x, z), margin=6, cut=5)
