"""Cuts the two globe statues out of WB's painting (art/globes.png) and puts them on the bar.

The woman holds the life globe at the left. The man is mirrored to hold the mana globe at the
right; the rune on his shield is turned back. The glass of each globe is cut out of the picture
and saved on its own, so the game can fill it up and drain it behind the hands.
"""
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art", "globes.png")
SIZE = 0.3                      # screen pixels per pixel of the painting
LIQUID = 190                    # radius of a globe in the painting
GLASS = 185                     # the part of it that is cut out, inside its rim
GLOBES = {"life": (712, 418), "mana": (1855, 415)}
HALVES = {"life": (0, 1100), "mana": (1100, 2172)}
# What lies in front of the glass, traced on the painting. x, y.
IN_FRONT = {
    "life": [
        [(465, 355), (490, 335), (520, 305), (545, 290), (577, 285), (579, 293), (560, 303), (555, 310), (577, 319),
         (573, 326), (550, 333), (540, 350), (530, 365), (515, 380), (465, 395)],
        [(757, 210), (770, 190), (820, 220), (845, 280), (843, 298), (832, 298), (820, 285), (810, 265), (800, 273),
         (790, 275), (782, 253), (770, 235)],
        [(470, 450), (500, 470), (525, 490), (545, 510), (565, 530), (585, 548), (605, 560), (635, 562), (660, 570),
         (690, 570), (690, 640), (470, 640)],
        [(650, 587), (680, 565), (715, 538), (750, 563), (780, 585), (820, 590), (820, 640), (650, 640)],
        [(820, 565), (840, 550), (860, 530), (875, 505), (900, 490), (950, 490), (950, 640), (820, 640)],
    ],
    "mana": [
        [(1610, 400), (1665, 395), (1695, 385), (1710, 370), (1718, 350), (1725, 335), (1735, 322), (1748, 312),
         (1753, 318), (1748, 333), (1740, 345), (1740, 363), (1760, 362), (1780, 360), (1800, 350), (1823, 334),
         (1828, 339), (1820, 351), (1805, 363), (1793, 373), (1795, 378), (1825, 367), (1848, 358), (1853, 364),
         (1840, 378), (1820, 388), (1800, 393), (1803, 400), (1843, 390), (1848, 394), (1840, 405), (1830, 413),
         (1838, 411), (1839, 417), (1825, 423), (1800, 426), (1770, 418), (1740, 425), (1720, 433), (1690, 440),
         (1660, 445), (1610, 455)],
        [(1610, 450), (1650, 455), (1665, 475), (1680, 490), (1700, 510), (1720, 545), (1735, 545), (1760, 570),
         (1790, 575), (1810, 590), (1810, 640), (1610, 640)],
        [(1790, 578), (1825, 555), (1855, 535), (1890, 558), (1920, 575), (1930, 578), (1930, 640), (1790, 640)],
        [(1980, 565), (2005, 535), (2030, 510), (2040, 470), (2090, 470), (2090, 640), (1980, 640)],
    ],
}
SHIELD = (1876, 627, 56, 80)    # middle and half sizes of the shield with the rune


def cut_out():
    """The painting with its black surroundings made see-through."""
    rgb = np.array(Image.open(ART).convert("RGB")).astype(float)
    light = ndimage.gaussian_filter(rgb.max(2), 1.0)
    solid = ndimage.binary_closing(light > 23, iterations=4)
    solid = ndimage.binary_opening(ndimage.binary_fill_holes(solid))
    labels, count = ndimage.label(solid)
    sizes = ndimage.sum(solid, labels, range(1, count + 1))
    solid = np.isin(labels, 1 + np.flatnonzero(sizes > 1500))
    alpha = ndimage.gaussian_filter(solid.astype(float), 1.2)
    return rgb, np.clip(alpha * 1.3 - 0.15, 0, 1)


def glass_of(name, shape):
    """1 where the glass of a globe shows, 0 where something is in front of it."""
    y, x = np.mgrid[:shape[0], :shape[1]]
    cx, cy = GLOBES[name]
    disc = np.clip(GLASS - np.hypot(x - cx, y - cy) + 0.5, 0, 1)
    mask = Image.new("L", (shape[1], shape[0]), 0)
    pen = ImageDraw.Draw(mask)
    for outline in IN_FRONT[name]:
        pen.polygon(outline, fill=255)
    return disc * (1 - ndimage.gaussian_filter(np.array(mask) / 255.0, 1.0))


def place(bar, folder, larger, places):
    """Puts the figures on the picture of the bar and saves the liquids.
    places: where the middle of each globe is, in screen pixels of the bar."""
    rgb, alpha = cut_out()
    cx, cy, rx, ry = SHIELD
    y, x = np.mgrid[:rgb.shape[0], :rgb.shape[1]]
    shield = np.clip((1 - np.hypot((x - cx) / rx, (y - cy) / ry)) * 4, 0, 1)[..., None]
    flipped = rgb[:, np.clip(2 * cx - np.arange(rgb.shape[1]), 0, rgb.shape[1] - 1)]
    for name, (gx, gy) in GLOBES.items():
        r = LIQUID
        disc = Image.fromarray(rgb[gy - r:gy + r, gx - r:gx + r].astype("uint8"))
        if name == "mana":
            disc = disc.transpose(Image.FLIP_LEFT_RIGHT)
        disc.resize((256, 256), Image.LANCZOS).save(os.path.join(folder, "globe_%s.png" % name))
        own = alpha * (1 - glass_of(name, alpha.shape))
        left, right = HALVES[name]
        colour = rgb + (flipped - rgb) * shield if name == "mana" else rgb
        half = Image.fromarray(np.dstack([colour, own * 255]).astype("uint8")[:, left:right], "RGBA")
        gx -= left
        if name == "mana":
            half = half.transpose(Image.FLIP_LEFT_RIGHT)
            gx = half.width - 1 - gx
        scale = SIZE * larger
        small = half.convert("RGBa").resize((round(half.width * scale), round(half.height * scale)), Image.LANCZOS).convert("RGBA")
        at = (round(places[name][0] * larger - gx * scale), round(places[name][1] * larger - gy * scale))
        figure = Image.new("RGBA", bar.size)
        figure.paste(small, at)
        # What reaches past the edge of the picture fades out, so it does not end in a straight cut.
        fade = np.array(figure).astype(float)
        edge = np.arange(bar.width) if name == "life" else bar.width - np.arange(bar.width)
        fade[..., 3] *= np.clip(edge / (24.0 * larger), 0, 1)
        figure = Image.fromarray(fade.astype("uint8"), "RGBA")
        # A soft shadow on the stone behind, so the figure stands on the bar.
        under = np.array(bar).astype(float)
        cast = ndimage.gaussian_filter(np.array(figure)[..., 3] / 255.0, 5 * larger)
        # The glass must stay clear: it is a hole, not something behind the figure.
        hole = Image.new("L", bar.size)
        px, py = places[name][0] * larger, places[name][1] * larger
        ImageDraw.Draw(hole).ellipse((px - GLASS * scale, py - GLASS * scale, px + GLASS * scale, py + GLASS * scale), fill=255)
        under[..., :3] *= (1 - 0.6 * cast)[..., None]
        under[..., 3] *= 1 - np.array(hole) / 255.0
        bar = Image.fromarray(under.astype("uint8"), "RGBA")
        bar.alpha_composite(figure)
    return bar
