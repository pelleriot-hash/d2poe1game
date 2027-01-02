"""One-handed swords. Each series is one sword in three grades, which share their shape and get finer. Sizes are in thousandths of a tile."""
from weapon_parts import *
from . import weapon
from .swords import path

sword = lambda cells=(1, 3): weapon("one_handed_sword", cells, 108, front=-1)

# --- the Iron Sword, the Steel Sword and the Knight's Sword, after WB's picture ------------------------

GUARD, LENGTH = 178, 505         # where the guard is, and how long the blade is from there


def straight_blade(m, metal, fuller, nicks=0, rough=0.0):
    """Long and slender, with a straight taper and a keen point. fuller: a channel down the middle, or else a ridge."""
    edge = [(25, 0), (23.5, 200), (20.5, 360), (16.5, 430), (10.5, 475), (5, 495), (0, LENGTH)]
    grooves = [("M 5.5 0 L 4.8 385 L 0 418", 1.5, 3.2)] if fuller else []
    ridges = [("M 0 0 L 0 380", 1.3, 1.0)] if fuller else [("M 0 0 L 0 490", 2.0, 2.2)]
    plate(m[metal], path([(0, 0)] + edge), edge, (0, GUARD), 9.5, .8, LENGTH, 15, 0, mirror="x", step=.8,
          grooves=grooves, ridges=ridges, nicks=nicks, nick=2.2, seed=4, rough=rough)


def grip(m, hide, cross=False):
    tube([(0, 0, 42), (0, 0, GUARD - 6)], [15, 19, 19.5, 18], m[hide])
    if cross:                                            # a cord laid in crosses, the same on both sides
        for hand in (1, -1):
            for start in (0, math.pi):
                ribbon([(0, 0, 46), (0, 0, GUARD - 10)], 18.5, m[hide], 6, 62, 2.2, 3, 1, hand, start, 0, 48)
    else:
        ribbon([(0, 0, 44), (0, 0, GUARD - 8)], 18, m[hide], 17, 13, 3.0, 5, lap=.6)


def flared_guard(m, metal, **more):
    """Dips to a point in the middle and widens to both ends, which curl up a little."""
    shape = "M 0 13 Q 24 12 48 9 Q 66 8 78 17 L 84 -9 Q 70 -6 48 -7 Q 22 -9 0 -21 Z"
    plate(m[metal], shape, None, (0, GUARD + 2), 15, .75, 90, 1, 5, mirror="x", step=.8, **more)


def boss(m, metal, size=12):
    """The pointed diamond in the middle of the guard, on both sides."""
    for y in (1, -1):
        p = [(-size * .8, 0, 0), (0, 0, size * 1.25), (size * .8, 0, 0), (0, 0, -size * 1.25), (0, y * 7, 0)]
        faces = [(i, (i + 1) % 4, 4) for i in range(4)]
        mesh((np.array(p) + (0, y * 13, GUARD - 1)) * K, faces if y < 0 else [f[::-1] for f in faces], m[metal], smooth=False)


def round_pommel(m, metal, **more):
    circle = [(24 * math.cos(a), 24 * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 40)]
    plate(m[metal], path(circle), None, (0, 24), 14, .9, 40, 1, 5, mirror="x", step=.6, **more)
    band(m[metal], 49, 8, 20)


def arc(radius):
    return [(radius * math.cos(a), radius * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 50)]


@sword()
def iron_sword(m):
    """Plain and rusted, with a straight iron guard and a ball for a pommel."""
    ball(m["iron"], (0, 0, 24), 24, (1.25, 1.25, 1), sides=28)   # the picture makes round things slimmer, see slim()
    band(m["iron"], 48, 7, 20)
    grip(m, "brown_leather")
    plate(m["iron"], "M 0 9 L 62 8 L 80 11 L 80 -10 L 62 -8 L 0 -10 Z", None, (0, GUARD + 1), 14, .8, 90, 1, 4, mirror="x", step=.8, rough=.3)
    straight_blade(m, "rusty_iron", False, 7, .25)


@sword()
def steel_sword(m):
    """The same sword in clean steel: a groove down the blade, a flared guard with a diamond and a flat round pommel."""
    round_pommel(m, "steel", grooves=[(arc(15), 1.8, 4)])
    grip(m, "brown_leather")
    flared_guard(m, "steel")
    boss(m, "steel")
    straight_blade(m, "bright_steel", True)


@sword()
def knights_sword(m):
    """The finest: engraved gilt on the guard, which climbs up the blade, red leather and a cross on the pommel."""
    cross = "M 2.2 0 L 6.5 15 L 0 15 L 0 -15 L 6.5 -15 L 2.2 0 L 15 6.5 L 15 -6.5 Z"
    round_pommel(m, "old_gold", grooves=[(arc(19), 1.5, 4)])
    for y in (1, -1):
        plate(m["old_gold"], cross, None, (0, 24), 4, .9, 30, 1, 1.5, mirror="x", step=.5, y=y * 14)
    grip(m, "red_leather", True)
    band(m["old_gold"], GUARD - 14, 7, 23)
    vine = [("M 14 2 Q 26 9 36 1 Q 46 -5 56 2 Q 64 7 74 3", 1.5, 5), ("M 22 -7 Q 30 -2 36 1", 1.3, 4), ("M 46 6 Q 50 2 56 2", 1.3, 4)]
    flared_guard(m, "old_gold", grooves=vine)
    boss(m, "old_gold")
    # The gilt tongue on the blade.
    plate(m["old_gold"], "M 0 118 Q 4 62 13 36 Q 18 20 25 9 L 0 9 Z", None, (0, GUARD), 13, .9, 120, 1, 2, mirror="x", step=.5,
          grooves=[("M 0 92 Q 3 58 9 36 Q 13 22 18 14", 1.3, 4), ("M 0 62 Q 7 48 2 36 Q 0 26 9 17", 1.4, 4)])
    straight_blade(m, "bright_steel", True)
