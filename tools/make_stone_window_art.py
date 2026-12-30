"""Cuts the grey stone window of WB's drawing in art/windows.png into assets/ui/stone.

Run: python make_stone_window_art.py
The frame and the ends of the attribute plates are WB's. The floor of the window and the
boxes are drawn here, because the drawing has words all over its own."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from make_window_art import clouds, light, cracks

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "assets", "ui", "stone")
# The character window in the drawing, and what is inside its frame.
WINDOW = (26, 8, 792, 773)
INSIDE = [(108, 64), (384, 64), (398, 70), (412, 82), (426, 70), (440, 64), (712, 64), (712, 720), (442, 720),
    (412, 708), (382, 720), (108, 720)]
# Below this the left side is hidden by the life globe, so the right side is mirrored there.
HIDDEN_FROM = 652
COLUMN_JOINT = 362


def save(rgb, alpha, name):
    a = rgb if alpha is None else np.dstack([rgb, alpha])
    Image.fromarray(np.clip(a, 0, 255).astype("uint8")).save(os.path.join(OUT, name + ".png"), optimize=True)


def floor(w, h):
    """Dark grey stone with a faint pattern of diamonds."""
    n = 512
    y, x = np.mgrid[:n, :n].astype(float)
    pattern = np.abs(np.sin((x + y) * np.pi / 32) * np.sin((x - y) * np.pi / 32))
    height = clouds(n, 1.4, 3) * 1.0 + clouds(n, 0.8, 20) * 0.5 + pattern * 1.4 - cracks(n, 14, 1.6) * 2.5
    tone = 1 + clouds(n, 2.0) * 0.14
    rgb = np.array([34, 35, 37]) * (light(height, 0.4) * tone)[..., None]
    return np.tile(rgb, (h // n + 1, w // n + 1, 1))[:h, :w]


def mirror_right(art, whole, box, feather=0):
    """Covers a box of the left half with its mirror image from the right, fading in over `feather` pixels."""
    across = WINDOW[0] + WINDOW[2]          # twice the middle between the two columns
    left, top, right, bottom = box
    part = art.crop((across - right, top, across - left, bottom)).transpose(Image.FLIP_LEFT_RIGHT)
    mask = np.full((part.height, part.width), 255.0)
    if feather:
        mask[:, -feather:] = np.linspace(255, 0, feather)
    whole.paste(part, (left, top), Image.fromarray(mask.astype("uint8")))


def frame(art):
    whole = art.copy()
    # The whole lower part of the left column, from the ledge under the statue, so no line shows in
    # it, and the bottom rail beside it.
    mirror_right(art, whole, (WINDOW[0], HIDDEN_FROM, 330, WINDOW[3]), 12)
    mirror_right(art, whole, (WINDOW[0], COLUMN_JOINT, 112, WINDOW[3]))
    part = whole.crop(WINDOW)
    mask = Image.new("L", (part.width * 2, part.height * 2), 0)
    ImageDraw.Draw(mask).polygon([((x - WINDOW[0]) * 2, (y - WINDOW[1]) * 2) for x, y in INSIDE], fill=255)
    mask = mask.resize(part.size, Image.LANCZOS)
    # The frame throws a soft shadow onto the floor.
    near = np.array(mask.filter(ImageFilter.GaussianBlur(9)), float) / 255
    ground = floor(part.width, part.height) * np.clip(near * 1.6 - 0.45, 0.35, 1)[..., None]
    inside = np.array(mask, float)[..., None] / 255
    save(np.array(part, float) * (1 - inside) + ground * inside, None, "window")


def panel(art, scale, name):
    """A plain frame of the same stone for windows of another shape: WB's corner rosette and
    a stretch of the top rail, turned for each side. The middle of each repeats."""
    def piece(box):
        part = art.crop(box)
        return part.resize((round(part.width * scale), round(part.height * scale)), Image.LANCZOS)
    corner = piece((27, 10, 105, 88))
    rail = piece((150, 10, 310, 66))
    c, long, thick = corner.width, rail.width, rail.height
    n = c * 2 + long
    out = Image.fromarray(np.clip(floor(n, n), 0, 255).astype("uint8"))
    left = rail.transpose(Image.ROTATE_90)
    out.paste(rail, (c, 0))
    out.paste(rail.transpose(Image.FLIP_TOP_BOTTOM), (c, n - thick))
    out.paste(left, (0, c))
    out.paste(left.transpose(Image.FLIP_LEFT_RIGHT), (n - thick, c))
    flips = [((0, 0), []), ((n - c, 0), [Image.FLIP_LEFT_RIGHT]), ((0, n - c), [Image.FLIP_TOP_BOTTOM]),
            ((n - c, n - c), [Image.FLIP_LEFT_RIGHT, Image.FLIP_TOP_BOTTOM])]
    for at, turns in flips:
        turned = corner
        for turn in turns:
            turned = turned.transpose(turn)
        out.paste(turned, at)
    out.save(os.path.join(OUT, name + ".png"), optimize=True)
    return c


def box(n=48):
    """The box behind every number: a thin worn edge of grey metal around a black floor."""
    y, x = np.mgrid[:n, :n] + 0.5
    d = np.minimum(np.minimum(x, n - x), np.minimum(y, n - y))
    rough, fine = clouds(n, 1.2, 2), clouds(n, 0.4, 6)
    solid = d < 3.2
    height = np.where(solid, 2.4 * np.sqrt(np.clip(1 - ((d - 1.7) / 1.7) ** 2, 0, 1)), -2.0)
    shade = light(height + np.where(solid, rough * 0.3 + fine * 0.2, 0), 0.6)
    metal = np.array([112, 110, 106]) * (shade * (1 + 0.14 * rough))[..., None]
    black = np.array([13, 13, 14]) * (1 + 0.1 * fine[..., None])
    rgb = np.where(solid[..., None], metal, black * np.clip(0.4 + (d - 3.2) / 7, 0, 1)[..., None])
    save(rgb, np.where(d < 0.7, 180, np.where(solid, 255, 232)), "box")


def mount(art, w=240, h=40):
    """The pointed ends of the plate that holds each attribute. The boxes cover the middle."""
    out = Image.new("RGBA", (w, h))
    # Where the Strength plate is in the drawing: its two ends, each with the outline of its point.
    ends = [((117, 196, 150, 237), [(1, 20), (14, 7), (12, 3), (22, 1), (33, 5), (33, 36), (22, 40), (12, 38), (14, 33)], 0),
            ((385, 201, 402, 232), [(0, 0), (6, 6), (16, 15), (6, 25), (0, 30)], 219)]
    for rect, outline, at in ends:
        piece = art.crop(rect).convert("RGBA")
        mask = Image.new("L", (piece.width * 4, piece.height * 4), 0)
        ImageDraw.Draw(mask).polygon([(x * 4, y * 4) for x, y in outline], fill=255)
        piece.putalpha(mask.resize(piece.size, Image.LANCZOS))
        scale = 0.8
        piece = piece.resize((round(piece.width * scale), round(piece.height * scale)), Image.LANCZOS)
        out.alpha_composite(piece, (at, (h - piece.height) // 2))
    out.save(os.path.join(OUT, "mount.png"), optimize=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    art = Image.open(os.path.join(HERE, "art", "windows.png")).convert("RGB")
    frame(art)
    # The details beside the character window, and the thinner frame of all other windows.
    panel(art, 0.5, "panel")
    panel(art, 0.36, "thin_panel")
    box()
    mount(art)
    # The floor alone, for windows that are put together from pieces of the frame, see stone_frame.gd.
    save(floor(512, 512), None, "floor")
