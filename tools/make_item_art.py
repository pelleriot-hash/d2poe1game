"""Draws the placeholder item pictures and the faint shapes in empty equipment slots.

Items are 64 pixels per inventory space. Needs Python with numpy, scipy and Pillow.
"""
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
SS = 3
rng = np.random.default_rng(5)


class Picture:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.rgb = np.zeros((h * SS, w * SS, 3))
        self.solid = np.zeros((h * SS, w * SS), bool)

    def mask(self, *shapes):
        im = Image.new("L", (self.w * SS, self.h * SS))
        d = ImageDraw.Draw(im)
        for kind, points in shapes:
            points = [(x * SS, y * SS) for x, y in points]
            getattr(d, kind)(points, fill=255)
        return np.array(im) > 0

    def part(self, mask, color, bevel=4, gloss=0.3, rough=0.1, grain=(1, 1), folds=None):
        """Adds a rounded, worn piece lit from the top left, with a dark edge around it."""
        inside = distance_transform_edt(mask) / SS
        height = np.sqrt(np.clip(1 - (1 - np.minimum(inside / bevel, 1)) ** 2, 0, 1)) * bevel
        noise = gaussian_filter(rng.normal(size=mask.shape), [g * SS for g in grain])
        noise /= noise.std()
        height = height + noise * rough * 2 + (0 if folds is None else folds)
        gy, gx = np.gradient(gaussian_filter(height, SS * 0.5))
        gx, gy = gx * SS, gy * SS
        n = np.sqrt(gx ** 2 + gy ** 2 + 1)
        lit = np.clip((0.5 * gx + 0.55 * gy + 0.67) / n, 0, 1)
        shade = 0.25 + 1.05 * lit
        out = np.array(color) * (shade * (1 + noise * rough))[..., None] + (gloss * 255 * lit ** 14)[..., None]
        edge = binary_dilation(mask, iterations=SS) & ~mask
        self.rgb[edge] = self.rgb[edge] * 0.25
        self.rgb[mask] = out[mask]
        self.solid |= mask | edge

    def save(self, name):
        a = np.dstack([np.clip(self.rgb, 0, 255), self.solid * 255.0]).astype("uint8")
        Image.fromarray(a).resize((self.w, self.h), Image.BOX).save(os.path.join(ASSETS, "placeholder", "items", name))


def curve(a, b, c, n=24):
    """Points along a bend from a to c, pulled towards b."""
    a, b, c = map(np.array, (a, b, c))
    return [tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c) for t in np.linspace(0, 1, n)]


def mirrored(points, middle):
    return [(2 * middle - x, y) for x, y in points]


WOOD, LEATHER = (92, 62, 38), (70, 44, 28)
STEEL, IRON, BRASS = (128, 130, 134), (84, 82, 82), (128, 98, 50)


def axe():
    p = Picture(128, 512)
    p.part(p.mask(("polygon", [(58, 30), (70, 30), (71, 490), (57, 490)])), WOOD, 6, 0.05, 0.14, (14, 0.5))
    for top in range(330, 455, 11):
        p.part(p.mask(("polygon", [(55, top + 5), (73, top), (73, top + 9), (55, top + 14)])), LEATHER, 4, 0.05)
    p.part(p.mask(("polygon", [(54, 482), (74, 482), (76, 494), (64, 508), (52, 494)])), IRON, 6, 0.25)
    blade = [(56, 78)] + curve((56, 78), (34, 72), (16, 26)) + curve((16, 26), (-8, 104), (14, 194)) + curve((14, 194), (34, 142), (56, 134))
    edge = curve((16, 26), (-8, 104), (14, 194)) + curve((14, 194), (8, 104), (16, 26))
    for flip in (False, True):
        shape = lambda points: ("polygon", mirrored(points, 64) if flip else points)
        p.part(p.mask(shape(blade)), IRON, 12, 0.2, 0.1, (2, 2))
        p.part(p.mask(shape(edge)), STEEL, 3, 0.4, 0.05)
    p.part(p.mask(("polygon", [(52, 66), (76, 66), (78, 106), (76, 146), (52, 146), (50, 106)])), IRON, 6, 0.3)
    p.part(p.mask(("polygon", [(64, 4), (72, 34), (70, 66), (58, 66), (56, 34)])), STEEL, 7, 0.4)
    for y in (82, 130):
        p.part(p.mask(("ellipse", [(59, y - 5), (69, y + 5)])), BRASS, 5, 0.4)
    p.save("two_handed_axe.png")


def sword():
    p = Picture(64, 192)
    p.part(p.mask(("polygon", [(32, 6), (41, 26), (40, 132), (24, 132), (23, 26)])), STEEL, 8, 0.35, 0.05, (6, 1))
    p.part(p.mask(("polygon", [(32, 26), (34, 32), (34, 126), (30, 126), (30, 32)])), IRON, 2, 0.1)
    p.part(p.mask(("polygon", [(29, 138), (35, 138), (36, 176), (28, 176)])), LEATHER, 4, 0.05)
    for top in range(141, 172, 7):
        p.part(p.mask(("polygon", [(27, top + 3), (37, top), (37, top + 5), (27, top + 8)])), LEATHER, 3, 0.08)
    p.part(p.mask(("polygon", [(12, 128), (52, 128), (54, 139), (10, 139)])), IRON, 5, 0.25)
    p.part(p.mask(("ellipse", [(24, 172), (40, 188)])), IRON, 7, 0.3)
    p.save("short_sword.png")


def tunic():
    p = Picture(128, 192)
    y, x = np.mgrid[:192 * SS, :128 * SS] / SS
    cloth, dark = (78, 55, 36), (54, 36, 23)
    folds = 1.6 * np.sin((x - 64) / 6.5 + np.sin(y / 30)) * np.clip((y - 95) / 70, 0, 1)
    sleeve = [(36, 26), (18, 38), (5, 96), (28, 104), (42, 66)]
    creases = 1.0 * np.sin((y + np.abs(x - 64) * 0.5) / 4)
    for points in (sleeve, mirrored(sleeve, 64)):
        p.part(p.mask(("polygon", points)), cloth, 11, 0, 0.1, (0.6, 0.6), creases)
    for points in ([(5, 90), (28, 98), (27, 106), (3, 98)],):
        for side in (points, mirrored(points, 64)):
            p.part(p.mask(("polygon", side)), dark, 3, 0)
    body = [(46, 18), (34, 27), (35, 96), (22, 180), (44, 185), (64, 187), (84, 185), (106, 180), (93, 96), (94, 27), (82, 18)]
    p.part(p.mask(("polygon", body)), cloth, 15, 0, 0.1, (0.6, 0.6), folds)
    p.part(p.mask(("polygon", [(48, 17)] + curve((48, 17), (64, 38), (80, 17)) + [(80, 17), (64, 24)])), (30, 20, 14), 3, 0)
    p.part(p.mask(("polygon", [(60, 27), (68, 27), (64, 62)])), (30, 20, 14), 2, 0)
    for top in (34, 43, 52):
        p.part(p.mask(("line", [(56, top), (72, top + 6)]), ("line", [(72, top), (56, top + 6)])) , (150, 122, 84), 1, 0)
    p.part(p.mask(("polygon", [(34, 102), (94, 102), (95, 112), (33, 112)])), LEATHER, 4, 0.05)
    p.part(p.mask(("polygon", [(58, 100), (70, 100), (70, 114), (58, 114)])), IRON, 3, 0.25)
    p.save("peasant_tunic.png")


def both(points):
    """A shape and its mirror image, in a slot 100 wide."""
    return [("polygon", points), ("polygon", mirrored(points, 50))]


# Width, height, and shapes drawn on (1) or cut out of (0) the slot.
SLOTS = {
    "helmet": (100, 100, [(1, [("polygon", curve((16, 58), (14, 8), (50, 8)) + curve((50, 8), (86, 8), (84, 58)) + [(80, 92), (60, 82), (40, 82), (20, 92)])]),
                          (0, both([(26, 50), (46, 54), (46, 62), (28, 60)]) + [("polygon", [(47, 60), (53, 60), (53, 84), (47, 84)])])]),
    "shoulders": (100, 100, [(1, both([(46, 34)] + curve((46, 34), (20, 14), (6, 54)) + [(4, 74), (32, 70), (44, 58)])), (0, both([(8, 58), (42, 48), (42, 51), (8, 62)]))]),
    "amulet": (100, 100, [(1, [("ellipse", [(18, 4), (82, 72)])]), (0, [("ellipse", [(25, 10), (75, 66)])]), (1, [("polygon", [(50, 56), (68, 76), (50, 97), (32, 76)])])]),
    "ring": (100, 100, [(1, [("ellipse", [(20, 30), (80, 92)])]), (0, [("ellipse", [(33, 43), (67, 79)])]), (1, [("polygon", [(38, 8), (62, 8), (70, 22), (50, 40), (30, 22)])])]),
    "chest": (100, 150, [(1, [("polygon", [(30, 12), (50, 28), (70, 12), (94, 26), (90, 62), (78, 66), (84, 138), (50, 146), (16, 138), (22, 66), (10, 62), (6, 26)])]),
                         (0, [("polygon", [(49, 40), (51, 40), (51, 138), (49, 138)])])]),
    "gloves": (100, 100, [(1, both([(10, 92), (8, 62), (12, 28), (18, 10), (24, 24), (28, 8), (33, 26), (38, 14), (41, 34), (40, 56), (47, 44), (48, 54), (38, 72), (38, 92)])), (0, both([(8, 76), (40, 76), (40, 79), (8, 79)]))]),
    "belt": (100, 50, [(1, [("polygon", [(2, 16), (98, 16), (98, 36), (2, 36)]), ("polygon", [(36, 8), (64, 8), (64, 44), (36, 44)])]), (0, [("polygon", [(43, 16), (57, 16), (57, 36), (43, 36)])])]),
    "boots": (100, 100, [(1, both([(22, 8), (42, 8), (41, 64), (45, 78), (44, 92), (4, 92), (6, 80), (22, 66)])), (0, both([(20, 20), (44, 20), (44, 23), (20, 23)]))]),
    "weapon": (100, 400, [(1, [("polygon", [(50, 20), (64, 56), (60, 280), (40, 280), (36, 56)]), ("polygon", [(14, 280), (86, 280), (86, 296), (14, 296)]), ("polygon", [(43, 296), (57, 296), (57, 360), (43, 360)]), ("ellipse", [(37, 354), (63, 380)])]),
                          (0, [("polygon", [(49, 66), (51, 66), (51, 270), (49, 270)])])]),
    "shield": (100, 200, [(1, [("polygon", [(50, 34), (90, 46)] + curve((90, 46), (92, 130), (50, 170)) + curve((50, 170), (8, 130), (10, 46)))]),
                          (0, [("polygon", [(48, 50), (52, 50), (52, 152), (48, 152)]), ("polygon", [(20, 88), (80, 88), (80, 92), (20, 92)])])]),
    "back": (100, 150, [(1, [("polygon", [(34, 12), (66, 12), (76, 28), (92, 134), (74, 144), (62, 136), (50, 146), (38, 136), (26, 144), (8, 134), (24, 28)])]),
                        (0, both([(38, 34), (40, 34), (30, 128), (27, 128)]) + [("ellipse", [(46, 14), (54, 22)])])]),
    "trinket": (100, 100, [(1, [("polygon", [(50, 6), (60, 40), (94, 50), (60, 60), (50, 94), (40, 60), (6, 50), (40, 40)])]), (0, [("ellipse", [(43, 43), (57, 57)])])]),
}


def slots():
    for name, (w, h, layers) in SLOTS.items():
        im = Image.new("L", (w * 4, h * 4))
        d = ImageDraw.Draw(im)
        for on, shapes in layers:
            for kind, points in shapes:
                getattr(d, kind)([(x * 4, y * 4) for x, y in points], fill=255 * on)
        alpha = np.array(im.resize((w, h), Image.LANCZOS)).astype(float) * 0.42
        lit = np.linspace(1.15, 0.75, h)[:, None, None] * np.ones((h, w, 1)) * [104, 92, 74]
        Image.fromarray(np.dstack([lit, alpha]).astype("uint8")).save(os.path.join(ASSETS, "ui", "slots", name + ".png"))


if __name__ == "__main__":
    os.makedirs(os.path.join(ASSETS, "placeholder", "items"), exist_ok=True)
    os.makedirs(os.path.join(ASSETS, "ui", "slots"), exist_ok=True)
    axe()
    sword()
    tunic()
    slots()
