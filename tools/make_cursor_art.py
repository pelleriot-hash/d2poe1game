"""Makes the mouse cursor, a pointing gauntlet, from the picture in art_sources/ui.

Needs Python with Pillow.
"""
import os
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SOURCE = os.path.join(ROOT, "art_sources", "ui", "gauntlet.png")
OUT = os.path.join(ROOT, "assets", "ui", "cursor_gauntlet.png")
HEIGHT = 48


def main():
    im = Image.open(SOURCE).convert("RGBA")
    # The faint haze round the gauntlet is not part of it.
    alpha = im.getchannel("A").point(lambda a: a if a > 32 else 0)
    im.putalpha(alpha)
    im = im.crop(alpha.point(lambda a: 255 if a > 128 else 0).getbbox())
    width = round(im.width * HEIGHT / im.height)
    # Premultiplied, so the colour of clear pixels doesn't bleed into the edge.
    small = im.convert("RGBa").resize((width, HEIGHT), Image.LANCZOS).convert("RGBA")
    small.save(OUT)
    # The hot spot is the tip of the finger, the highest solid pixel.
    solid = small.getchannel("A").load()
    y = next(y for y in range(HEIGHT) if any(solid[x, y] > 100 for x in range(width)))
    x = next(x for x in range(width) if solid[x, y] > 100)
    print(small.size, "hot spot", (x, y))


if __name__ == "__main__":
    main()
