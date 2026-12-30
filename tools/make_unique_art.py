"""Makes the inventory pictures of unique items from WB's artwork in tools/art.

Each piece of art has an outline traced around the item, from which the exact edge is found.
Needs Python with numpy, opencv and Pillow. Run: python make_unique_art.py
"""
import os
import cv2
import numpy as np
from PIL import Image
from item_look import finish

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets")

# name: (folder in assets, size of the picture, light, outline in the pixels of the artwork)
UNIQUES = {
    "blacksmiths_pride": ("armour", (128, 192), .84, [
        (240, 62), (275, 25), (330, 12), (400, 22), (460, 60), (505, 100), (500, 85), (550, 100), (600, 165), (655, 240),
        (674, 268), (645, 290), (640, 350), (628, 418), (600, 420), (585, 365), (575, 340), (575, 520), (590, 575), (620, 660),
        (665, 815), (590, 852), (565, 815), (555, 860), (525, 900), (500, 925), (455, 912), (425, 830), (385, 775), (362, 838),
        (320, 835), (265, 900), (232, 870), (222, 830), (135, 815), (145, 770), (200, 625), (232, 560), (228, 450), (200, 390),
        (165, 420), (125, 425), (100, 390), (40, 390), (15, 250), (40, 225), (105, 130), (170, 80)]),
}


def cut_out(art, outline):
    """The art with everything around the item see-through."""
    rgb = np.array(art.convert("RGB"))
    inside = np.zeros(rgb.shape[:2], np.uint8)
    cv2.fillPoly(inside, [np.array(outline)], 1)
    # The outline is rough: what is near it is looked at again, the middle is surely the item.
    mask = np.where(cv2.dilate(inside, np.ones((9, 9))) > 0, cv2.GC_PR_BGD, cv2.GC_BGD).astype(np.uint8)
    mask[inside > 0] = cv2.GC_PR_FGD
    mask[cv2.erode(inside, np.ones((31, 31))) > 0] = cv2.GC_FGD
    cv2.setRNGSeed(1)
    cv2.grabCut(rgb[..., ::-1].copy(), mask, None, np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_MASK)
    alpha = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    return Image.fromarray(np.dstack([rgb, alpha]))


def make(name):
    folder, (w, h), light, outline = UNIQUES[name]
    item = cut_out(Image.open(os.path.join(HERE, "art", name + ".png")), outline)
    item = item.crop(item.getchannel("A").getbbox())
    # As large as fits, in the shape of the picture.
    scale = max(item.width / (w * .96), item.height / (h * .97))
    whole = Image.new("RGBA", (round(w * scale), round(h * scale)))
    whole.paste(item, ((whole.width - item.width) // 2, (whole.height - item.height) // 2))
    finish(whole, w, h, light, shades=96, grain=4).save(os.path.join(ASSETS, folder, name + ".png"), optimize=True)


if __name__ == "__main__":
    for name in UNIQUES:
        make(name)
        print(name, "done")
