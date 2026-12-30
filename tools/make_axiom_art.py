"""Draws the pictures of the twelve Axioms: geometric symbols carved into dark stone and lit from inside, after WB's reference.

Needs Python with numpy, scipy and Pillow.
"""
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, distance_transform_edt

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "placeholder", "items")
S = 768
rng = np.random.default_rng(11)


def layer(shapes):
    im = Image.new("L", (S, S))
    d = ImageDraw.Draw(im)
    for kind, *a in shapes:
        if kind == "line":
            pts, w = a
            d.line(pts, fill=255, width=w, joint="curve")
            for x, y in pts:
                d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=255)
        elif kind == "arc":
            (cx, cy), r, start, end, w = a
            d.arc([cx - r, cy - r, cx + r, cy + r], start, end, fill=255, width=w)
        elif kind == "dot":
            (cx, cy), r = a
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    return np.array(im) / 255.0


def noise(sigma):
    n = gaussian_filter(rng.normal(size=(S, S)), sigma)
    return n / n.std()


def stone():
    edge = [(120, 40), (612, 28), (728, 130), (740, 640), (640, 736), (130, 744), (34, 650), (26, 128)]
    im = Image.new("L", (S, S))
    ImageDraw.Draw(im).polygon(edge, fill=255)
    mask = np.array(im) > 0
    inside = distance_transform_edt(mask)
    height = np.minimum(inside / 46, 1) ** 0.5 * 26 + noise(9) * 3 + noise(2.5) * 0.9 + noise(34) * 6
    gy, gx = np.gradient(gaussian_filter(height, 1.2))
    light = np.clip((gx * 0.6 + gy * 0.7 + 0.55) / np.sqrt(gx ** 2 + gy ** 2 + 1), 0, 1)
    tone = 1 + noise(30) * 0.09 + noise(3) * 0.07 + noise(0.8) * 0.04
    rgb = np.array([62, 66, 72]) * (0.3 + 1.0 * light)[..., None] * tone[..., None]
    for _ in range(9):
        p = [tuple(rng.uniform(90, 680, 2))]
        for _ in range(9):
            p.append((p[-1][0] + rng.uniform(-18, 34), p[-1][1] + rng.uniform(-28, 30)))
        rgb *= 1 - gaussian_filter(layer([("line", p, 2)]), 0.8)[..., None] * 0.5
    return rgb, mask


def carve(name, main, fine):
    rgb, mask = stone()
    cut = gaussian_filter(layer(main), 1.5)
    thin = gaussian_filter(layer(fine), 0.9)
    groove = np.clip(cut + thin * 0.8, 0, 1)
    # A dark lip on the upper left of the groove and a lit one on the lower right.
    wide = gaussian_filter(groove, 6)
    rgb *= 1 - np.clip(wide * 1.5, 0, 0.7)[..., None]
    lip = np.clip(np.roll(groove, (6, 6), (0, 1)) - groove, 0, 1)
    rgb += lip[..., None] * np.array([70, 62, 54])
    glow = gaussian_filter(groove, 26) * 2.2 + gaussian_filter(groove, 9) * 1.1
    rgb += glow[..., None] * np.array([190, 84, 12])
    flicker = np.clip(0.85 + noise(5) * 0.18, 0.5, 1.15)
    core = gaussian_filter(layer(main), 4.5) ** 2
    hot = cut[..., None] * np.array([255, 150, 40]) + core[..., None] * np.array([30, 90, 110])
    a = (cut * flicker)[..., None]
    rgb = rgb * (1 - a) + np.clip(hot, 0, 255) * a
    ember = (thin * flicker)[..., None] * 0.6
    rgb = rgb * (1 - ember) + np.array([230, 130, 40]) * ember
    out = np.dstack([np.clip(rgb, 0, 255), mask * 255.0]).astype("uint8")
    Image.fromarray(out).resize((64, 64), Image.LANCZOS).save(os.path.join(OUT, name + "_axiom.png"))


C = 384
# Life: an open circle that a rising stem breaks out of, branching unevenly.
VITAE = [("arc", (C, 440), 150, -62, 242, 24),
         ("line", [(C, 620), (C, 140)], 24),
         ("line", [(C, 300), (262, 180)], 20), ("line", [(C, 252), (478, 164), (478, 118)], 20),
         ("dot", (C, 440), 36), ("dot", (262, 132), 19)]
VITAE_FINE = [("arc", (C, 440), 206, 0, 360, 5), ("line", [(150, 440), (618, 440)], 5),
              ("line", [(208, 616), (C, 310), (560, 616), (208, 616)], 5)]
# Death: the same circle closing downward, its line cut short and struck through.
MORTIS = [("arc", (C, 318), 150, 118, 62, 24),
          ("line", [(C, 130), (C, 640)], 24),
          ("line", [(222, 540), (546, 430)], 22), ("line", [(302, 640), (466, 640)], 20),
          ("line", [(280, 214), (488, 422)], 18), ("dot", (548, 176), 21)]
MORTIS_FINE = [("arc", (C, 318), 204, 20, 310, 5), ("line", [(174, 318), (594, 318)], 5),
               ("line", [(194, 208), (C, 640), (574, 208), (194, 208)], 5)]

# Order: a square held level inside a circle, the one symbol that is almost symmetrical.
ORDO = [("line", [(262, 262), (506, 262), (506, 506), (262, 506), (262, 262)], 22), ("line", [(C, 140), (C, 628)], 22),
        ("line", [(170, C), (262, C)], 20), ("line", [(506, C), (598, C)], 20), ("dot", (C, C), 30), ("dot", (598, 262), 18)]
ORDO_FINE = [("arc", (C, C), 214, 0, 360, 5), ("line", [(262, 262), (506, 506)], 5), ("line", [(506, 262), (262, 506)], 5)]
# Chaos: arrows of unequal length thrown out from an off-centre point.
CHAOS = [("line", [(352, 410), (352, 140)], 20), ("line", [(352, 410), (604, 250)], 20), ("line", [(352, 410), (560, 590)], 20),
         ("line", [(352, 410), (282, 636)], 20), ("line", [(352, 410), (150, 470)], 20), ("line", [(352, 410), (196, 232)], 20),
         ("line", [(316, 184), (352, 140), (388, 184)], 16), ("line", [(548, 244), (604, 250), (586, 302)], 16),
         ("dot", (196, 232), 24), ("dot", (482, 160), 17), ("arc", (352, 410), 92, 200, 80, 18)]
CHAOS_FINE = [("arc", (420, 370), 200, 40, 330, 5), ("line", [(150, 190), (640, 610)], 5), ("line", [(196, 232), (560, 590), (150, 470), (604, 250)], 5)]
# Motion: chevrons climbing a slanted line.
MOTUS = [("line", [(246, 630), (522, 138)], 22), ("line", [(408, 160), (522, 138), (556, 250)], 22),
         ("line", [(262, 372), (402, 352), (440, 486)], 20), ("line", [(196, 486), (336, 468), (372, 596)], 18),
         ("arc", (C, C), 190, 300, 40, 20), ("dot", (246, 290), 20)]
MOTUS_FINE = [("arc", (C, C), 226, 90, 270, 5), ("line", [(150, 530), (600, 250)], 5), ("line", [(170, 610), (620, 330)], 5)]
# Stillness: one line held between two bars, closed in a diamond.
STASIS = [("line", [(C, 150), (C, 618)], 22), ("line", [(250, 150), (518, 150)], 24), ("line", [(286, 618), (482, 618)], 24),
          ("line", [(C, 244), (524, C), (C, 524), (244, C), (C, 244)], 20), ("line", [(300, C), (468, C)], 20), ("dot", (590, C), 18)]
STASIS_FINE = [("arc", (C, C), 182, 0, 360, 5), ("line", [(244, 244), (524, 244), (524, 524), (244, 524), (244, 244)], 5)]
# Shadow: a crescent beside a broken circle, the eye half hidden.
UMBRA = [("arc", (C, 370), 164, 70, 290, 26), ("arc", (466, 370), 164, 122, 238, 20), ("arc", (C, 370), 164, 325, 35, 14),
         ("dot", (318, 370), 32), ("line", [(C, 534), (C, 644)], 20), ("line", [(322, 610), (446, 564)], 18), ("dot", (516, 200), 16)]
UMBRA_FINE = [("arc", (C, 370), 214, 0, 360, 5), ("line", [(170, 370), (600, 370)], 5), ("line", [(220, 220), (548, 540)], 5)]
# Flame: a rising triangle with tongues breaking out of its top.
IGNIS = [("line", [(214, 566), (C, 254), (554, 566), (214, 566)], 22), ("line", [(C, 254), (C, 126)], 22),
         ("line", [(C, 254), (286, 170), (298, 122)], 18), ("line", [(C, 318), (506, 210)], 18),
         ("arc", (C, 468), 46, 0, 360, 18), ("line", [(C, 566), (C, 646)], 20)]
IGNIS_FINE = [("arc", (C, 452), 196, 0, 360, 5), ("line", [(214, 350), (554, 350), (C, 650), (214, 350)], 5)]
# Blood: a drop with a cross through it, one arm longer.
SANGUIS = [("line", [(C, 150), (262, 392)], 24), ("line", [(C, 150), (506, 392)], 24), ("arc", (C, 448), 134, 335, 205, 24),
           ("line", [(C, 318), (C, 644)], 20), ("line", [(318, 462), (574, 462)], 20), ("dot", (574, 462), 22), ("dot", (C, 318), 24)]
SANGUIS_FINE = [("arc", (C, 448), 188, 0, 360, 5), ("line", [(196, 448), (572, 448)], 5), ("line", [(232, 560), (C, 150), (536, 560), (232, 560)], 5)]
# Ruin: a circle and a line that have come apart.
RUINA = [("arc", (362, 372), 160, 100, 220, 24), ("arc", (380, 356), 160, 245, 345, 24), ("arc", (392, 390), 160, 10, 72, 24),
         ("line", [(384, 134), (384, 330)], 22), ("line", [(408, 384), (362, 640)], 22), ("line", [(292, 320), (402, 420), (352, 462)], 16),
         ("dot", (214, 586), 18), ("dot", (262, 632), 12), ("dot", (576, 580), 15)]
RUINA_FINE = [("arc", (C, C), 210, 20, 330, 5), ("line", [(180, 250), (600, 520)], 5), ("line", [(560, 170), (220, 600)], 5)]
# Spirit: a small circle lifted on open arms.
SPIRITUS = [("arc", (C, 232), 80, 0, 360, 22), ("line", [(C, 312), (C, 640)], 22), ("arc", (C, 300), 188, 25, 155, 22),
            ("line", [(312, 560), (456, 560)], 18), ("dot", (C, 232), 24), ("dot", (206, 244), 18), ("dot", (566, 206), 13),
            ("line", [(C, 152), (C, 124)], 18)]
SPIRITUS_FINE = [("arc", (C, 300), 226, 0, 360, 5), ("line", [(196, 380), (C, 640), (572, 380)], 5), ("line", [(158, 300), (610, 300)], 5)]
# Binding: two rings locked together and pinned.
VINCULUM = [("arc", (312, C), 122, 0, 360, 22), ("arc", (456, C), 122, 0, 360, 22), ("line", [(C, 148), (C, 620)], 22),
            ("line", [(310, 148), (458, 148)], 20), ("line", [(322, 572), (446, 620)], 20), ("dot", (312, C), 22), ("line", [(578, C), (640, C)], 18)]
VINCULUM_FINE = [("arc", (C, C), 222, 0, 360, 5), ("line", [(190, 250), (578, 518)], 5), ("line", [(578, 250), (190, 518)], 5)]

NAMES = ["vitae", "mortis", "ordo", "chaos", "motus", "stasis", "umbra", "ignis", "sanguis", "ruina", "spiritus", "vinculum"]

if __name__ == "__main__":
    for name in NAMES:
        carve(name, globals()[name.upper()], globals()[name.upper() + "_FINE"])
