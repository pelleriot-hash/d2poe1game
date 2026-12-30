"""Makes the icy window of the Jökul Warden and the picture of Frozen Heartbeat.
Run: python3 tools/make_ice_art.py (needs numpy and Pillow). The window is made from the usual one, so run it again when that changes."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent / "assets"
RNG = np.random.default_rng(7)


def noise(size, cell):
    """Soft noise from 0 to 1 that repeats at the edges."""
    grid = RNG.random((size // cell, size // cell))
    wide = np.tile(grid, (3, 3))
    image = Image.fromarray((wide * 255).astype("uint8")).resize((size * 3, size * 3), Image.BICUBIC)
    return np.asarray(image, float)[size:size * 2, size:size * 2] / 255


def layered(size, cells):
    parts = [noise(size, cell) / (i + 1) for i, cell in enumerate(cells)]
    total = sum(parts)
    return (total - total.min()) / (total.max() - total.min())


def tinted(grey, dark, light):
    grey = np.clip(grey, 0, 1)[..., None]
    return np.array(dark) * (1 - grey) + np.array(light) * grey


def background():
    old = np.asarray(Image.open(ROOT / "ui/window_background.png").convert("RGB"), float) / 255
    # The blood stains go: red counts like the other colours.
    grey = old[..., 1:].mean(axis=2) * 3.0
    size = grey.shape[0]
    cloudy = layered(size, [128, 64, 32])
    colour = tinted(grey * 0.62 + cloudy * 0.3, (8, 14, 22), (92, 124, 146))
    # Pale veins, as in thick ice.
    for cells in ([128, 64], [128, 64, 32]):
        vein = np.clip(1 - np.abs(layered(size, cells) - 0.5) * 70, 0, 1) * (0.25 + 0.75 * noise(size, 64))
        colour += vein[..., None] * np.array((38, 52, 62))
    Image.fromarray(np.clip(colour, 0, 255).astype("uint8")).save(ROOT / "ui/window_background_ice.png")


def frame():
    old = np.asarray(Image.open(ROOT / "ui/window_frame.png").convert("RGBA"), float)
    size = old.shape[0]
    grey = old[..., :3].mean(axis=2) / 255
    colour = tinted(grey * 1.25, (6, 10, 16), (126, 152, 170))
    alpha = old[..., 3] / 255
    # Frost grows inwards from the iron. Its noise repeats every 128 pixels, as the sides of the frame do.
    y, x = np.mgrid[0:size, 0:size]
    edge = np.minimum(np.minimum(x, size - 1 - x), np.minimum(y, size - 1 - y)).astype(float)
    grain = np.tile(layered(128, [32, 16, 8, 4]), (2, 2))
    fine = np.tile(layered(128, [4, 2]), (2, 2))
    corner = np.minimum(np.hypot(np.minimum(x, size - 1 - x), np.minimum(y, size - 1 - y)) / 62, 1)
    reach = 16 + 22 * grain + 22 * (1 - corner)
    frost = np.clip((reach - edge) / 16, 0, 1) * (0.4 + 0.6 * fine) * 0.58
    frost[(edge < 2) & (alpha < 0.5)] = 0
    white = np.array((140, 168, 188))
    out_alpha = frost + alpha * (1 - frost)
    mixed = (white * frost[..., None] + colour * (alpha * (1 - frost))[..., None]) / np.maximum(out_alpha, 0.001)[..., None]
    out = np.dstack([mixed, out_alpha * 255])
    Image.fromarray(np.clip(out, 0, 255).astype("uint8"), "RGBA").save(ROOT / "ui/window_frame_ice.png")


def heartbeat():
    """A heart of cut ice with frost rings around it, seen in the dark."""
    s = 512
    y, x = np.mgrid[0:s, 0:s] / s - 0.5
    y = y + 0.0
    # Rings, flattened like the ground in the game.
    far = np.hypot(x, (y - 0.16) * 2.0)
    light = np.zeros((s, s))
    for ring, power in ((0.24, 0.55), (0.36, 0.4), (0.47, 0.26)):
        rough = (layered(s, [64, 32, 16]) - 0.5) * 0.03
        light += np.exp(-((far + rough - ring) / 0.011) ** 2) * power + np.exp(-((far - ring) / 0.035) ** 2) * power * 0.3
    glow = np.exp(-(np.hypot(x, y + 0.03) / 0.27) ** 2)
    colour = tinted(glow * 0.42 + light * 0.75, (7, 11, 17), (150, 186, 208))
    base = Image.fromarray(np.clip(colour, 0, 255).astype("uint8")).convert("RGB")

    # The outline of the heart, cut into facets from its middle.
    t = np.linspace(0, 2 * np.pi, 17)[:-1] + 0.1
    hx = 16 * np.sin(t) ** 3
    hy = -(13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))
    outline = np.stack([hx, hy], 1) * 9.6 + (256, 226)
    middle = outline * 0.52 + np.array((252, 214)) * 0.48 + RNG.normal(0, 5, outline.shape)
    core = np.array((250.0, 212.0))
    heart = Image.new("RGBA", (s, s))
    draw = ImageDraw.Draw(heart)
    sun = np.array((-0.55, -0.83))

    def facet(points, lift):
        points = np.array(points)
        way = points.mean(axis=0) - core
        way = way / (np.hypot(*way) + 1)
        shade = np.clip(0.4 + 0.38 * (way @ sun) + lift + RNG.normal(0, 0.05), 0.05, 1)
        rgb = tinted(np.array(shade), (18, 36, 54), (196, 220, 232)).ravel()
        draw.polygon([tuple(p) for p in points], fill=tuple(int(v) for v in rgb) + (255,))

    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        facet([outline[i], outline[j], middle[i]], -0.06)
        facet([outline[j], middle[j], middle[i]], 0.02)
        facet([middle[i], middle[j], core], 0.12)
    for i in range(n):
        draw.line([tuple(outline[i]), tuple(middle[i]), tuple(core)], fill=(190, 214, 228, 70), width=2)
    draw.line([tuple(p) for p in outline] + [tuple(outline[0])], fill=(12, 22, 32, 255), width=6)
    # Cracks with a cold light behind them.
    cracks = Image.new("RGBA", (s, s))
    pen = ImageDraw.Draw(cracks)
    for start, turn in ((core, 1.9), (core, 0.4), (core, -2.2), (core, 3.6)):
        at, way = np.array(start), turn
        for _ in range(6):
            to = at + np.array((np.cos(way), np.sin(way))) * RNG.uniform(12, 24)
            pen.line([tuple(at), tuple(to)], fill=(214, 236, 246, 230), width=4)
            at, way = to, way + RNG.normal(0, 0.6)
    shape = heart.getchannel("A")
    soft = cracks.filter(ImageFilter.GaussianBlur(9))
    for layer in (soft, soft, cracks):
        heart.paste(Image.alpha_composite(heart, layer), (0, 0), shape)
    base.paste(heart, (0, 0), shape)
    out = np.asarray(base.crop((66, 52, 446, 432)).resize((128, 128), Image.LANCZOS), float)
    out += RNG.normal(0, 5, out.shape[:2])[..., None]
    Image.fromarray(np.clip(out, 0, 255).astype("uint8")).save(ROOT / "skills/frozen_heartbeat.png")


background()
frame()
heartbeat()
