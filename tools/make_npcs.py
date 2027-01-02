"""Renders the people of the camp into assets/npcs/<name>.png, seen from eight sides, row by row as in the character
sheets. Those with a movement of their own (MOVING in townsfolk.py) have one picture of it per column, the others one in all.

Needs the same Python as make_characters.py. Run: python make_npcs.py [name ...]
"""
import os, sys
from multiprocessing import get_context
import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "npcs")
BIGGER = 1.25                    # drawn as large in the world as the rebuilt classes


def column(job):
    """One moment of someone's movement, from all eight sides."""
    who, col, count = job
    import make_characters as mc, townsfolk
    townsfolk.register()
    mc.WORLD[who] = BIGGER
    w, h = mc.size(who, "one_handed", 0)
    moving = who in townsfolk.MOVING
    _, out = mc.column((who, "one_handed", 0, 0, "stand" if moving else "idle", col / count, True, []))
    a = mc.finish(out["body"], w, h, True, BIGGER)
    return job, np.concatenate([a[:, row * w:(row + 1) * w] for row in range(8)], 0)


def save(who, columns):
    """Joins the columns, without the empty room around the feet's middle and above the head."""
    h, w = columns[0].shape[0] // 8, columns[0].shape[1]
    every = np.stack(columns).reshape(len(columns), 8, h, w, 4)[..., 3].max((0, 1)) > 8
    x, y = np.nonzero(every.any(0))[0], np.nonzero(every.any(1))[0]
    half = min(w // 2, 8 * int(np.ceil(max(w // 2 - x[0], x[-1] + 1 - w // 2) / 8)))
    top = max(0, h - 8 * int(np.ceil((h - y[0] + 2) / 8)))
    sheet = np.concatenate([c.reshape(8, h, w, 4)[:, top:, w // 2 - half:w // 2 + half].reshape(-1, 2 * half, 4) for c in columns], 1)
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(sheet).save(os.path.join(OUT, who + ".png"), optimize=True)
    print(who, sheet.shape, flush=True)


if __name__ == "__main__":
    import townsfolk
    names = [n for n in sys.argv[1:] if n in townsfolk.NPCS] or list(townsfolk.NPCS)
    jobs = [(who, i, n) for who in names for n in [townsfolk.PICTURES_OF.get(who, 1)] for i in range(n)]
    done = {}
    # The cloth is simulated once per process, so neighbours go to the same one.
    with get_context("spawn").Pool(min(len(jobs), os.cpu_count())) as pool:
        for (who, i, n), a in pool.imap_unordered(column, jobs, chunksize=max(1, len(jobs) // os.cpu_count() // 2)):
            done[who, i] = a
            print(who, i, flush=True)
            if all((who, k) in done for k in range(n)):
                save(who, [done.pop((who, k)) for k in range(n)])
