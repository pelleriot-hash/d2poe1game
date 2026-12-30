"""Draws the placeholder pictures of items other than weapons and the faint shapes in empty equipment slots.

Weapons come from make_weapon_art.py. Items are 64 pixels per inventory space. Needs Python with numpy, scipy and Pillow.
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


RED, BLUE, GREEN = (74, 22, 18), (32, 44, 76), (40, 66, 40)
PARCHMENT = (134, 112, 78)


def scroll(name, ribbon):
    p = Picture(64, 64)
    turn = lambda points: [(32 + (x - 32) * 0.82 - (y - 32) * 0.57, 32 + (x - 32) * 0.57 + (y - 32) * 0.82) for x, y in points]
    p.part(p.mask(("polygon", turn([(4, 23), (60, 23), (60, 42), (4, 42)]))), PARCHMENT, 9, 0.02, 0.1, (0.6, 0.6))
    for x in (4, 60):
        p.part(p.mask(("polygon", turn([(x - 3, 21), (x + 3, 21), (x + 3, 44), (x - 3, 44)]))), (92, 72, 46), 3, 0.02)
    p.part(p.mask(("polygon", turn([(27, 21), (37, 21), (37, 44), (27, 44)]))), ribbon, 4, 0.08)
    p.part(p.mask(("ellipse", [(25, 26), (39, 40)])), tuple(c * 1.25 for c in ribbon), 5, 0.3)
    p.save(name)


def book(name, cover):
    p = Picture(64, 128)
    p.part(p.mask(("polygon", [(12, 22), (56, 18), (57, 106), (13, 112)])), PARCHMENT, 3, 0, 0.1, (0.3, 3))
    p.part(p.mask(("polygon", [(7, 18), (52, 14), (53, 104), (8, 110)])), cover, 5, 0.06, 0.12)
    p.part(p.mask(("polygon", [(7, 18), (15, 17), (16, 109), (8, 110)])), tuple(c * 0.6 for c in cover), 4, 0.05)
    for corner in ([(52, 14), (40, 15), (52, 28)], [(53, 104), (41, 105.5), (53, 90)]):
        p.part(p.mask(("polygon", corner)), BRASS, 2, 0.25)
    for y in (32, 88):
        p.part(p.mask(("polygon", [(7, y), (17, y - 1), (17, y + 5), (7, y + 6)])), BRASS, 2, 0.2)
    p.part(p.mask(("ellipse", [(22, 47), (46, 75)])), BRASS, 3, 0.25)
    p.part(p.mask(("ellipse", [(26, 51), (42, 71)])), tuple(min(255, c * 1.5) for c in cover), 6, 0.4)
    p.save(name)


def scrolls_and_books():
    for use, color in (("identification", RED), ("town_portal", BLUE)):
        scroll(use + "_scroll.png", color)
        book(use + "_book.png", color)
    scroll("skill_reset_scroll.png", GREEN)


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


def jewellery():
    """Stand-ins until the real pictures: the shape of the empty slot, made solid and given a colour."""
    for name, shape, color, w, h in (("shield", "shield", WOOD, 128, 192), ("back", "back", RED, 128, 192),
                                     ("ring", "ring", BRASS, 64, 64), ("amulet", "amulet", BRASS, 64, 64),
                                     ("knucklebone_charm", "trinket", PARCHMENT, 64, 64),
                                     ("antler_charm", "trinket", PARCHMENT, 64, 128),
                                     ("effigy_charm", "trinket", PARCHMENT, 64, 192)):
        sw, sh, layers = SLOTS[shape]
        im = Image.new("L", (w * SS, h * SS))
        d = ImageDraw.Draw(im)
        scale = min(w / sw, h / sh) * 0.92
        sx, sy = scale, scale
        if name.endswith("charm"):
            sx, sy = w / sw * 0.92, h / sh * 0.92
        for on, shapes in layers:
            for kind, points in shapes:
                getattr(d, kind)([((w / 2 + (x - sw / 2) * sx) * SS, (h / 2 + (y - sh / 2) * sy) * SS) for x, y in points], fill=255 * on)
        p = Picture(w, h)
        p.part(np.array(im) > 0, color, 7, 0.2)
        p.save(name + ".png")


# The strokes of the mark cut into each Axiom stone, on a 64 x 64 picture.
MARKS = {
    "vitae": [[(24, 18), (32, 46), (40, 18)]],
    "mortis": [[(32, 17), (42, 28), (32, 39), (22, 28), (32, 17)], [(32, 39), (32, 48)]],
    "ordo": [[(24, 18), (24, 46)], [(24, 24), (42, 18)], [(24, 36), (42, 30)]],
    "chaos": [[(23, 46), (32, 18), (41, 46)], [(26, 36), (38, 36)]],
    "motus": [[(32, 17), (32, 47)], [(22, 26), (32, 36), (42, 26)]],
    "stasis": [[(22, 20), (42, 20), (32, 46), (22, 20)]],
    "umbra": [[(22, 18), (32, 30), (42, 18)], [(32, 30), (32, 48)], [(24, 40), (40, 40)]],
    "ignis": [[(38, 16), (25, 33), (39, 32), (26, 49)]],
    "sanguis": [[(21, 46), (21, 20), (32, 34), (43, 20), (43, 46)]],
    "spiritus": [[(32, 46), (22, 34), (32, 18), (42, 34), (32, 46)]],
    "vinculum": [[(22, 22), (42, 42)], [(42, 22), (22, 42)], [(22, 32), (42, 32)]],
    "ruina": [[(20, 24), (32, 16), (44, 24)], [(32, 16), (32, 48)], [(23, 48), (41, 48)]],
}
GEMS = {"ruby": (150, 36, 30), "sapphire": (40, 76, 160), "topaz": (172, 140, 30), "emerald": (32, 128, 58),
        "amethyst": (112, 52, 150), "onyx": (62, 60, 72)}
STONE = (98, 94, 86)


def axioms_and_gems():
    for name, strokes in MARKS.items():
        p = Picture(64, 64)
        stone = [(18, 6), (46, 8), (56, 20), (55, 50), (44, 58), (17, 57), (8, 44), (9, 17)]
        p.part(p.mask(("polygon", stone)), STONE, 9, 0.04, 0.18, (0.8, 0.8))
        for stroke in strokes:
            im = Image.new("L", (64 * SS, 64 * SS))
            ImageDraw.Draw(im).line([(x * SS, y * SS) for x, y in stroke], fill=255, width=4 * SS, joint="curve")
            p.part(np.array(im) > 0, (214, 176, 100), 2, 0.1)
        p.save(name + "_axiom.png")
    for name, color in GEMS.items():
        for quality, size, gloss in (("rough", 0.66, 0.1), ("cut", 0.82, 0.35), ("radiant", 1.0, 0.6)):
            p = Picture(64, 64)
            at = lambda points: [(32 + (x - 32) * size, 32 + (y - 32) * size) for x, y in points]
            outer = [(20, 8), (44, 8), (58, 24), (32, 58), (6, 24)]
            if quality == "rough":
                outer = [(18, 12), (40, 6), (56, 22), (50, 46), (30, 56), (10, 40)]
            p.part(p.mask(("polygon", at(outer))), color, 6 if quality == "rough" else 12, gloss, 0.14 if quality == "rough" else 0.02)
            if quality != "rough":
                p.part(p.mask(("polygon", at([(22, 15), (42, 15), (48, 24), (32, 34), (16, 24)]))), tuple(c * 1.3 for c in color), 4, gloss)
            p.save(quality + "_" + name + ".png")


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
    tunic()
    slots()
    scrolls_and_books()
    jewellery()
    axioms_and_gems()
