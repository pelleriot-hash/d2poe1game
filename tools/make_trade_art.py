"""Draws the two cursors used while trading: a solid arrow for buying and a hollow one for selling.

Needs Python with Pillow.
"""
import os
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "ui")
ARROW = [(1, 1), (1, 25), (7, 20), (11, 29), (16, 27), (12, 18), (20, 18)]
GOLD, DARK = (222, 184, 98, 255), (24, 18, 12, 255)
SS = 8


def cursor(name, hollow):
    im = Image.new("RGBA", (32 * SS, 32 * SS))
    d = ImageDraw.Draw(im)
    points = [(x * SS + SS // 2, y * SS + SS // 2) for x, y in ARROW]
    loop = points + points[:2]
    if not hollow:
        d.polygon(points, fill=GOLD)
    d.line(loop, fill=DARK, width=4 * SS, joint="curve")
    d.line(loop, fill=GOLD, width=2 * SS, joint="curve")
    im.resize((32, 32), Image.LANCZOS).save(os.path.join(OUT, name))


if __name__ == "__main__":
    cursor("cursor_buy.png", False)
    cursor("cursor_sell.png", True)
