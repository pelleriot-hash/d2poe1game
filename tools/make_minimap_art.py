"""Cuts the minimap's frame, buttons and icons out of WB's drawing in art/minimap.png.

Run: python make_minimap_art.py
All shapes are traced on the drawing cropped to CROP and doubled in size."""
import os
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "assets", "minimap")
CROP = (610, 0, 1520, 840)
# Drawn size in the game is half of this.
SHRINK = 600 / 1773

OUTSIDE = [(24, 101), (100, 122), (140, 92), (225, 60), (285, 80), (298, 112), (292, 150), (690, 152), (722, 137), (728, 120),
    (790, 98), (904, 12), (1015, 98), (1080, 130), (1097, 118), (1120, 143), (1135, 152), (1515, 152), (1515, 100), (1590, 58),
    (1680, 90), (1712, 120), (1790, 100), (1788, 150), (1770, 320), (1772, 500), (1795, 545), (1772, 575), (1772, 1388),
    (1790, 1400), (1788, 1440), (1700, 1442), (1665, 1432), (1520, 1435), (1510, 1455), (1510, 1570), (1485, 1578),
    (1465, 1560), (1440, 1545), (1385, 1586), (980, 1578), (935, 1600), (906, 1645), (878, 1600), (830, 1578), (440, 1590),
    (400, 1545), (345, 1545), (320, 1578), (305, 1565), (305, 1440), (270, 1435), (100, 1440), (30, 1445), (24, 1400),
    (36, 1385), (36, 575), (22, 545), (24, 270)]
# The window the map shows through.
WINDOW = [(104, 545), (134, 450), (135, 345), (190, 335), (222, 410), (250, 360), (290, 300), (322, 330), (340, 290),
    (355, 260), (430, 222), (465, 260), (505, 218), (680, 222), (715, 297), (750, 240), (820, 260), (880, 320), (904, 398),
    (930, 320), (990, 262), (1055, 235), (1085, 300), (1120, 222), (1345, 222), (1350, 262), (1395, 232), (1430, 270),
    (1462, 262), (1490, 335), (1515, 322), (1560, 345), (1600, 356), (1700, 356), (1718, 420), (1715, 1250), (1672, 1290),
    (1660, 1335), (1620, 1340), (1520, 1336), (1500, 1370), (1452, 1388), (1396, 1322), (425, 1322), (340, 1400),
    (295, 1338), (245, 1360), (215, 1335), (140, 1325), (130, 1290), (100, 1250)]
# The inside of the name plate, painted over so the game can write the name of the area there.
PLATE = (492, 1362, 1322, 1532)
BUTTONS = { "zoom_in": (1560, 356, 1700, 500), "zoom_out": (1560, 514, 1700, 648), "overlay": (1560, 656, 1704, 804) }


def polygon_mask(size, points):
    large = Image.new("L", (size[0] * 2, size[1] * 2), 0)
    ImageDraw.Draw(large).polygon([(x * 2, y * 2) for x, y in points], fill=255)
    return large.resize(size, Image.LANCZOS)


def small(image):
    return image.resize((round(image.width * SHRINK), round(image.height * SHRINK)), Image.LANCZOS)


def save(image, name):
    image.save(os.path.join(OUT, name + ".png"), optimize=True)


def cut(art, mask, name, height):
    """An icon: what the mask lets through, trimmed and made `height` pixels high."""
    icon = art.copy()
    icon.putalpha(mask)
    icon = icon.crop(mask.point(lambda v: 255 if v > 20 else 0).getbbox())
    save(icon.resize((max(1, round(icon.width * height / icon.height)), height), Image.LANCZOS), name)


def bright(art, box, least=70):
    """Where a gold or pale icon is, inside a box of black ground."""
    mask = Image.new("L", art.size, 0)
    part = art.crop(box).convert("L").point(lambda v: 255 if v > least else 0)
    mask.paste(part.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.8)), box[:2])
    return mask


def stone_colours(image):
    """The colours of its pixels that are neither see-through nor strongly coloured."""
    px = np.array(image.convert("RGBA"), float).reshape(-1, 4)
    colour = px[px[:, 3] > 240][:, :3]
    return colour[colour.max(1) - colour.min(1) < 45]


def match_bar(image, reference, ratio, strength=0.75):
    """Brings the light and the tint of the drawn stone to those of the stone on the bottom bar."""
    px = np.array(image.convert("RGBA"), float)
    light = px[..., :3] @ [0.299, 0.587, 0.114]
    steps = np.linspace(0, 100, 41)
    wanted = np.interp(light, np.percentile(reference[0], steps), np.percentile(reference[1], steps))
    wanted = light + (wanted - light) * strength
    tinted = wanted[..., None] * ratio
    px[..., :3] = np.clip(px[..., :3] * (1 - strength) * (wanted / np.maximum(light, 1.0))[..., None] + tinted * strength, 0, 255)
    return Image.fromarray(px.astype(np.uint8), "RGBA")


def bronze(image):
    """The rim that the buttons on the bottom bar have."""
    draw = ImageDraw.Draw(image)
    draw.rectangle((1, 1, image.width - 2, image.height - 2), outline=(128, 104, 62, 255), width=2)
    return image


def main():
    os.makedirs(OUT, exist_ok=True)
    art = Image.open(os.path.join(HERE, "art", "minimap.png")).convert("RGBA").crop(CROP)
    art = art.resize((art.width * 2, art.height * 2), Image.LANCZOS)

    frame = art.copy()
    # Plain stone from beside the lettering covers the words.
    stone = frame.crop((500, 1366, 640, 1528))
    for i, x in enumerate(range(PLATE[0], PLATE[2], stone.width)):
        tile = stone if i % 2 == 0 else stone.transpose(Image.FLIP_LEFT_RIGHT)
        width = min(stone.width, PLATE[2] - x)
        frame.paste(tile.crop((0, 0, width, stone.height)), (x, 1366))
    alpha = ImageChops.subtract(polygon_mask(art.size, OUTSIDE), polygon_mask(art.size, WINDOW))
    buttons = Image.new("L", art.size, 0)
    for box in BUTTONS.values():
        ImageDraw.Draw(buttons).rectangle(box, fill=255)
    frame.putalpha(ImageChops.lighter(alpha, buttons))
    left, top, right, bottom = 22, 10, 1795, 1646
    frame = small(frame.crop((left, top, right, bottom)))
    bar = stone_colours(Image.open(os.path.join(HERE, "..", "assets", "ui", "bottom_bar.png")))
    lights = [stone_colours(frame) @ [0.299, 0.587, 0.114], bar @ [0.299, 0.587, 0.114]]
    ratio = bar.mean(0) / (bar.mean(0) @ [0.299, 0.587, 0.114])
    frame = match_bar(frame, lights, ratio)
    for name, box in BUTTONS.items():
        # The same buttons on the frame and on their own.
        button = bronze(match_bar(small(art.crop(box)), lights, ratio))
        frame.paste(button, (round((box[0] - left) * SHRINK), round((box[1] - top) * SHRINK)))
        save(button, name)
    save(frame, "frame")
    for name, box in BUTTONS.items():
        print(name, [round((box[0] - left) * SHRINK / 2), round((box[1] - top) * SHRINK / 2),
            round((box[2] - box[0]) * SHRINK / 2), round((box[3] - box[1]) * SHRINK / 2)])
    for name, box in (("plate", PLATE), ("window", (100, 218, 1718, 1388))):
        print(name, [round((box[0] - left) * SHRINK / 2), round((box[1] - top) * SHRINK / 2),
            round((box[2] - box[0]) * SHRINK / 2), round((box[3] - box[1]) * SHRINK / 2)])

    cut(art, bright(art, (1036, 922, 1158, 994)), "anvil", 30)
    cut(art, polygon_mask(art.size, [(1313, 962), (1335, 948), (1392, 948), (1412, 964), (1412, 1020), (1315, 1020)]), "chest", 34)
    cut(art, polygon_mask(art.size, [(628, 532), (720, 532), (712, 545), (712, 636), (692, 630), (683, 640), (682, 712), (668, 712),
        (668, 634), (650, 640), (634, 638), (634, 545)]), "banner", 56)
    flask = polygon_mask(art.size, [(1320, 738), (1354, 738), (1354, 756), (1346, 758), (1346, 774), (1328, 774), (1328, 758), (1320, 756)])
    ImageDraw.Draw(flask).ellipse((1297, 766, 1377, 848), fill=255)
    cut(art, flask, "flask", 44)
    quest = polygon_mask(art.size, [(1150, 506), (1214, 569), (1150, 632), (1087, 569)])
    cut(art, quest, "quest", 44)
    # The swirl is the blue on black.
    r, g, b, _ = art.split()
    blue = ImageChops.subtract(b, r).point(lambda v: min(255, max(0, v - 30) * 3))
    swirl = Image.new("L", art.size, 0)
    swirl.paste(blue.crop((855, 1100, 958, 1202)), (855, 1100))
    cut(art, swirl, "swirl", 40)
    dot = Image.new("L", art.size, 0)
    ImageDraw.Draw(dot).ellipse((752, 709, 795, 752), fill=255)
    cut(art, dot.filter(ImageFilter.GaussianBlur(0.7)), "dot", 18)
    cut(art, polygon_mask(art.size, [(892, 806), (908, 898), (872, 872), (826, 878)]), "arrow", 34)


if __name__ == "__main__":
    main()
