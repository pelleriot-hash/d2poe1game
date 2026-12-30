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


