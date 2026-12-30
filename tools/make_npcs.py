"""Renders the people of the camp into assets/npcs/<name>.png: one picture, seen from eight sides, row by row
as in the character sheets.

Needs the same Python as make_characters.py. Run: python make_npcs.py [name ...]
"""
import os, sys
from multiprocessing import get_context
import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "npcs")
BIGGER = 1.25                    # drawn as large in the world as the rebuilt classes


def render(who):
    import make_characters as mc, townsfolk
    townsfolk.register()
    mc.WORLD[who] = BIGGER
    _, out = mc.column((who, "one_handed", 0, 0, "idle", 0.0, True, []))
    w, h = mc.size(who, "one_handed", 0)
    a = mc.finish(out["body"], w, h, True, BIGGER)
    sheet = np.concatenate([a[:, row * w:(row + 1) * w] for row in range(8)], 0)
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(sheet).save(os.path.join(OUT, who + ".png"), optimize=True)
    print(who, "done", flush=True)


if __name__ == "__main__":
    import townsfolk
    names = sys.argv[1:] or list(townsfolk.NPCS)
    with get_context("spawn").Pool(min(len(names), os.cpu_count())) as pool:
        pool.map(render, names)
