"""Draws the pictures in the empty equipment slots of the inventory: engraved, worn pieces of
gear in dim bronze, in assets/ui/empty_slots. Needs Python with numpy, scipy and Pillow.

The plain shapes in assets/ui/slots, from make_item_art.py, still stand in for items without
a picture of their own.
"""
import math, os
import numpy as np
from PIL import Image
from make_item_art import ASSETS, SS, Picture, curve, mirrored

OUT = os.path.join(ASSETS, "ui", "empty_slots")
PLATE, DARK, TRIM, HOLE = (132, 130, 128), (84, 80, 76), (176, 160, 128), (24, 22, 20)


def poly(p, points, color=PLATE, bevel=5, gloss=0.25, **more):
    p.part(p.mask(("polygon", points)), color, bevel, gloss, 0.09, (0.8, 0.8), **more)


def oval(p, box, color=PLATE, bevel=5, gloss=0.3):
    p.part(p.mask(("ellipse", [box[:2], box[2:]])), color, bevel, gloss, 0.07)


def ring_of(p, box, width, color=PLATE, bevel=4):
    x0, y0, x1, y1 = box
    outer = p.mask(("ellipse", [(x0, y0), (x1, y1)]))
    inner = p.mask(("ellipse", [(x0 + width, y0 + width), (x1 - width, y1 - width)]))
    p.part(outer & ~inner, color, bevel, 0.35, 0.07)


def line(p, points, width, color=HOLE, bevel=1.2):
    mask = np.zeros((p.h * SS, p.w * SS), bool)
    for a, b in zip(points, points[1:]):
        for t in np.linspace(0, 1, 60):
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            mask |= p.mask(("ellipse", [(x - width / 2, y - width / 2), (x + width / 2, y + width / 2)]))
    p.part(mask, color, bevel, 0.1, 0.03)


def rivets(p, points, size=2.6):
    for x, y in points:
        oval(p, (x - size, y - size, x + size, y + size), TRIM, size, 0.5)


def both(draw, p, points, middle=50, **more):
    draw(p, points, **more)
    draw(p, mirrored(points, middle), **more)


def helmet(p):
    dome = curve((17, 56), (14, 7), (50, 7)) + curve((50, 7), (86, 7), (83, 56))
    poly(p, dome + [(80, 86), (66, 94), (52, 84), (48, 84), (34, 94), (20, 86)], bevel=22, gloss=0.35)
    poly(p, [(46, 6), (50, 1), (54, 6), (53, 46), (47, 46)], TRIM, 4)
    poly(p, [(15, 40), (50, 34), (85, 40), (84, 50), (50, 44), (16, 50)], TRIM, 4)
    both(poly, p, [(22, 53), (45, 50), (44, 58), (27, 60)], color=HOLE, bevel=1, gloss=0)
    poly(p, [(46, 45), (54, 45), (55, 70), (50, 76), (45, 70)], TRIM, 4)
    for x in (33, 39, 61, 67):
        line(p, [(x, 68), (x, 80)], 2.4)
    rivets(p, [(22, 45), (34, 42), (66, 42), (78, 45)])


def shoulders(p):
    for flip in (False, True):
        f = (lambda pts: mirrored(pts, 50)) if flip else (lambda pts: pts)
        for i, drop in ((2, 22), (1, 11), (0, 0)):
            top = curve((46 - i, 30 + drop), (22, 8 + drop), (6 + i * 2, 46 + drop))
            poly(p, f(top + curve((6 + i * 2, 46 + drop), (24, 36 + drop), (47 - i, 52 + drop))), PLATE if i != 1 else DARK, 8)
        line(p, f(curve((45, 33), (23, 13), (8, 45), 8)), 2.6, TRIM)
        poly(p, f([(20, 20), (10, 3), (30, 15)]), TRIM, 3)
        rivets(p, f([(14, 46), (39, 46), (14, 68), (39, 68)]))


def amulet(p):
    chain = curve((12, 6), (8, 58), (50, 62), 10) + curve((50, 62), (92, 58), (88, 6), 10)[1:]
    for i, (x, y) in enumerate(chain):
        ring_of(p, (x - 4.6, y - 4.6, x + 4.6, y + 4.6), 2.6, TRIM if i % 2 else PLATE, 2)
    poly(p, [(50, 54), (66, 64), (68, 80), (50, 98), (32, 80), (34, 64)], PLATE, 6)
    ring_of(p, (38, 65, 62, 89), 4, TRIM)
    oval(p, (43, 70, 57, 84), DARK, 7, 0.7)


def ring(p):
    ring_of(p, (16, 26, 84, 94), 13, PLATE, 6)
    ring_of(p, (20, 30, 80, 90), 3, TRIM, 2)
    poly(p, [(30, 34), (36, 14), (64, 14), (70, 34), (60, 42), (40, 42)], TRIM, 5)
    poly(p, [(40, 18), (50, 6), (60, 18), (55, 34), (45, 34)], DARK, 8, 0.8)
    for x, y in ((38, 20), (62, 20), (43, 35), (57, 35)):
        oval(p, (x - 3, y - 3, x + 3, y + 3), TRIM, 3, 0.5)


def chest(p):
    both(poly, p, [(30, 10), (8, 20), (4, 46), (20, 54), (30, 32)], bevel=9)
    body = [(30, 10), (40, 20), (50, 24), (60, 20), (70, 10), (78, 30), (82, 60), (76, 98), (50, 108), (24, 98), (18, 60), (22, 30)]
    poly(p, body, bevel=16, gloss=0.35)
    line(p, [(50, 26), (50, 104)], 3.2, TRIM)
    both(line, p, [(25, 48), (36, 58), (48, 54)], width=2.4, color=DARK)
    both(line, p, [(28, 72), (40, 78), (48, 76)], width=2, color=DARK)
    poly(p, curve((30, 10), (50, 36), (70, 10)) + curve((70, 10), (50, 28), (30, 10)), TRIM, 3)
    for y, grow in ((100, 0), (114, 4), (128, 8)):
        both(poly, p, [(25 - grow, y), (48, y + 6), (47, y + 18), (23 - grow, y + 14)], color=PLATE if grow != 4 else DARK, bevel=5)
    poly(p, [(22, 94), (50, 103), (78, 94), (78, 102), (50, 112), (22, 102)], DARK, 4)
    poly(p, [(43, 101), (57, 101), (57, 115), (43, 115)], TRIM, 4)
    rivets(p, [(27, 30), (73, 30), (24, 66), (76, 66), (12, 34), (88, 34)])


def gloves(p):
    for flip in (False, True):
        f = (lambda pts: mirrored(pts, 50)) if flip else (lambda pts: pts)
        poly(p, f([(6, 96), (10, 66), (40, 66), (44, 96)]), PLATE, 7)
        line(p, f([(8, 88), (43, 88)]), 3, TRIM)
        for x, top in ((9, 16), (17, 8), (25, 7), (33, 14)):
            poly(p, f([(x, 44), (x, top + 4), (x + 3.5, top), (x + 7, top + 4), (x + 7, 44)]), PLATE, 3.5)
            for k in (0.33, 0.66):
                line(p, f([(x, top + (44 - top) * k), (x + 7, top + (44 - top) * k)]), 1.6)
        poly(p, f([(9, 40), (40, 40), (40, 66), (10, 66)]), DARK, 8)
        poly(p, f([(38, 46), (47, 30), (49, 40), (43, 58), (38, 62)]), PLATE, 4)
        poly(p, f([(9, 40), (40, 40), (38, 50), (11, 50)]), PLATE, 4)
        line(p, f([(10, 64), (40, 64)]), 4, TRIM)
        rivets(p, f([(15, 45), (25, 45), (34, 45), (15, 76), (35, 76)]), 2.2)


def belt(p):
    poly(p, [(1, 15), (99, 15), (99, 37), (1, 37)], DARK, 6)
    line(p, [(2, 18.5), (98, 18.5)], 2, TRIM)
    line(p, [(2, 33.5), (98, 33.5)], 2, TRIM)
    rivets(p, [(9, 26), (19, 26), (81, 26), (91, 26)], 3)
    poly(p, [(33, 7), (67, 7), (72, 26), (67, 45), (33, 45), (28, 26)], PLATE, 7)
    poly(p, [(39, 14), (61, 14), (61, 38), (39, 38)], HOLE, 2, 0)
    poly(p, [(50, 17), (57, 26), (50, 35), (43, 26)], TRIM, 5, 0.6)


def boots(p):
    for flip in (False, True):
        f = (lambda pts: mirrored(pts, 50)) if flip else (lambda pts: pts)
        poly(p, f([(19, 10), (43, 10), (42, 60), (44, 76), (44, 88), (6, 88), (5, 80), (22, 68), (22, 40)]), PLATE, 9)
        poly(p, f([(16, 4), (31, 12), (46, 4), (45, 20), (31, 26), (17, 20)]), TRIM, 5)
        for y in (40, 52):
            line(p, f([(22, y), (42, y)]), 3.4, DARK)
        line(p, f([(31, 26), (31, 66)]), 2, TRIM)
        line(p, f([(10, 80), (24, 72), (43, 70)]), 2.4, DARK)
        poly(p, f([(4, 87), (45, 87), (45, 95), (4, 95)]), DARK, 3)
        rivets(p, f([(25, 16), (38, 16), (25, 46), (39, 46)]), 2.2)


def weapon(p):
    poly(p, [(50, 8), (62, 40), (59, 272), (41, 272), (38, 40)], PLATE, 8, 0.5)
    line(p, [(50, 46), (50, 258)], 4.5, DARK)
    poly(p, [(8, 262), (22, 272), (50, 268), (78, 272), (92, 262), (90, 288), (70, 290), (50, 300), (30, 290), (10, 288)], TRIM, 7)
    oval(p, (43, 274, 57, 290), DARK, 7, 0.8)
    poly(p, [(43, 298), (57, 298), (56, 358), (44, 358)], DARK, 6)
    for y in range(304, 356, 9):
        line(p, [(43, y), (57, y + 6)], 2.6, TRIM)
    oval(p, (34, 354, 66, 388), TRIM, 10, 0.5)
    oval(p, (43, 363, 57, 379), DARK, 7, 0.8)
    poly(p, [(46, 386), (54, 386), (50, 398)], PLATE, 3)


def shield(p):
    edge = [(50, 26), (92, 40)] + curve((92, 40), (96, 134), (50, 180)) + curve((50, 180), (4, 134), (8, 40))
    poly(p, edge, TRIM, 7)
    inner = [(50, 36), (83, 48)] + curve((83, 48), (86, 128), (50, 166)) + curve((50, 166), (14, 128), (17, 48))
    poly(p, inner, DARK, 24, 0.3)
    poly(p, [(45, 42), (55, 42), (55, 158), (50, 164), (45, 158)], PLATE, 4)
    poly(p, [(20, 84), (80, 84), (80, 95), (20, 95)], PLATE, 4)
    oval(p, (35, 74, 65, 104), PLATE, 14, 0.6)
    oval(p, (44, 83, 56, 95), TRIM, 6, 0.6)
    rivets(p, [(50, 31), (15, 45), (85, 45), (13, 75), (87, 75), (17, 108), (83, 108), (28, 140), (72, 140), (50, 173)], 2.8)


def back(p):
    hem = [(92, 130), (82, 144), (72, 132), (62, 148), (50, 138), (38, 148), (28, 134), (18, 144), (8, 130)]
    y, x = np.mgrid[:p.h * SS, :p.w * SS] / SS
    folds = 2.6 * np.sin((x - 50) / (3.5 + y / 40)) * np.clip((y - 30) / 60, 0, 1)
    p.part(p.mask(("polygon", [(30, 14), (70, 14), (78, 32)] + hem + [(22, 32)])), DARK, 14, 0.1, 0.1, (0.8, 0.8), folds)
    for top, low in (((34, 44), (24, 132)), ((44, 48), (40, 138)), ((57, 48), (63, 138)), ((68, 44), (78, 130))):
        line(p, curve(top, ((top[0] + low[0]) / 2 - 3, 92), low, 10), 3.4, PLATE, 2)
    poly(p, curve((24, 26), (50, 2), (76, 26)) + curve((76, 26), (50, 46), (24, 26)), PLATE, 10)
    poly(p, curve((34, 26), (50, 14), (66, 26)) + curve((66, 26), (50, 36), (34, 26)), HOLE, 3, 0)
    line(p, curve((28, 32), (50, 52), (72, 32), 10), 3, TRIM)
    for cx in (27, 73):
        oval(p, (cx - 8, 25, cx + 8, 41), TRIM, 8, 0.6)
        oval(p, (cx - 3, 30, cx + 3, 36), DARK, 3, 0.6)


def trinket(p):
    ring_of(p, (41, 1, 59, 19), 4, TRIM, 2)
    oval(p, (10, 14, 90, 94), PLATE, 14, 0.3)
    ring_of(p, (10, 14, 90, 94), 7, TRIM, 3.5)
    oval(p, (22, 26, 78, 82), DARK, 10, 0.3)
    star = []
    for i in range(16):
        r = (28 if i % 4 == 0 else 17) if i % 2 == 0 else 8
        a = i * math.pi / 8
        star.append((50 + r * math.sin(a), 54 - r * math.cos(a)))
    poly(p, star, TRIM, 4, 0.5)
    oval(p, (43, 47, 57, 61), DARK, 7, 0.8)


def flask(p):
    poly(p, [(40, 22), (60, 22), (60, 40), (40, 40)], DARK, 5)
    poly(p, [(42, 8), (58, 8), (56, 26), (44, 26)], PLATE, 5)
    body = [(40, 38), (60, 38), (62, 66)] + curve((62, 66), (96, 96), (84, 150)) + curve((84, 150), (74, 188), (50, 188)) \
        + curve((50, 188), (26, 188), (16, 150)) + curve((16, 150), (4, 96), (38, 66))
    poly(p, body, DARK, 30, 0.7)
    line(p, [(32, 100), (26, 130), (30, 156)], 4, TRIM)
    poly(p, [(34, 34), (66, 34), (66, 44), (34, 44)], TRIM, 4)


# Width, height and the drawing of each slot, named after what the slot accepts.
SLOTS = {"helmet": (100, 100, helmet), "shoulders": (100, 100, shoulders), "amulet": (100, 100, amulet), "ring": (100, 100, ring),
         "chest": (100, 150, chest), "gloves": (100, 100, gloves), "belt": (100, 50, belt), "boots": (100, 100, boots),
         "weapon": (100, 400, weapon), "shield": (100, 200, shield), "back": (100, 150, back), "trinket": (100, 100, trinket),
         "flask": (100, 200, flask)}


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, (w, h, draw) in SLOTS.items():
        p = Picture(w, h)
        draw(p)
        a = np.dstack([np.clip(p.rgb, 0, 255), p.solid * 255.0]).astype("uint8")
        a = np.array(Image.fromarray(a).convert("RGBa").resize((w, h), Image.LANCZOS).convert("RGBA")).astype(float)
        grey = a[..., :3] @ [0.3, 0.55, 0.15]
        lit = np.clip(grey[..., None] * [1.1, 0.95, 0.68], 0, 255)
        Image.fromarray(np.dstack([lit, a[..., 3] * 0.82]).astype("uint8")).save(os.path.join(OUT, name + ".png"))


if __name__ == "__main__":
    main()
