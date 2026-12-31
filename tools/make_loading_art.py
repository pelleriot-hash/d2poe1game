"""Makes assets/loading/step_1.png to step_9.png, the door of the loading screen.

    python3 tools/make_loading_art.py                  cuts art_sources/loading/sheet.png, a 3 by 3 sheet
    python3 tools/make_loading_art.py 1.png ... 9.png  takes nine separate pictures, in order

If the nine pictures have no "Loading..." and bar painted on them, set PAINTED_BAR
in scripts/loading.gd to false, and the game draws its own.
"""
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
# Where each picture starts on the sheet, and its size.
LEFT, TOP, SIZE = (0, 557, 1115), (0, 313, 627), (555, 313)


def pictures(paths):
    if len(paths) == 9:
        return [Image.open(path) for path in paths]
    if paths:
        sys.exit("Give nine pictures, or none to cut the sheet.")
    sheet = Image.open(ROOT / "art_sources/loading/sheet.png")
    return [sheet.crop((x, y, x + SIZE[0], y + SIZE[1])) for y in TOP for x in LEFT]


for step, picture in enumerate(pictures(sys.argv[1:]), 1):
    picture.convert("RGB").save(ROOT / f"assets/loading/step_{step}.png", optimize=True)
