"""Draws the background and frame shared by all game windows, the glass and liquid
of the life and mana globes, and the frame around skills, in assets/ui.

Needs Python with numpy, scipy and Pillow.
"""
import os
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "ui")
rng = np.random.default_rng(11)


def clouds(n, power, low=1.0):
    """Noise that repeats at the edges. A higher power makes it softer."""
    f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None]) * n
    f[0, 0] = 1
    a = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * (f >= low) / f ** power).real
    return (a - a.mean()) / a.std()


def light(height, strength):
    """Shades a height map as if lit from the top left."""
    gy, gx = (np.roll(height, -1, 0) - np.roll(height, 1, 0)), (np.roll(height, -1, 1) - np.roll(height, 1, 1))
    nx, ny, nz = -gx * strength, -gy * strength, np.ones_like(height)
    return np.clip((-0.5 * nx - 0.65 * ny + 0.57 * nz) / np.sqrt(nx ** 2 + ny ** 2 + nz ** 2), 0, 1) / 0.57


def cracks(n, cells, width):
    """Distance to the edges between random cells, wobbled, repeating at the edges."""
    points = rng.random((cells, 2)) * n
    tiled = np.concatenate([points + [i * n, j * n] for i in (-1, 0, 1) for j in (-1, 0, 1)])
    y, x = np.mgrid[:n, :n].astype(float)
    y, x = y + clouds(n, 1.6, 3) * 5, x + clouds(n, 1.6, 3) * 5
    d, _ = cKDTree(tiled).query(np.stack([y, x], -1), k=2)
    fade = np.clip(clouds(n, 1.8, 2) * 0.9 + 0.1, 0, 1)      # most cracks run out
    return np.exp(-((d[..., 1] - d[..., 0]) / width) ** 2) * fade


def save(rgb, alpha, name):
    a = np.dstack([rgb, alpha]) if alpha is not None else rgb
    Image.fromarray(np.clip(a, 0, 255).astype("uint8")).save(os.path.join(OUT, name))


def background(n=512):
    crack = cracks(n, 16, 1.8)
    height = clouds(n, 1.5, 3) * 1.1 + clouds(n, 0.8, 20) * 0.35 - crack * 3.5
    pits = np.clip(clouds(n, 0.9, 25) - 1.9, 0, 1)
    height -= pits * 2
    shade = light(height, 0.32)
    tone = 1 + clouds(n, 2.0) * 0.16
    rgb = np.array([33, 29, 26]) * (shade * tone * (1 - 0.65 * crack))[..., None]
    grime = np.clip(clouds(n, 2.0, 2) - 0.5, 0, 1)[..., None]
    rgb = rgb * (1 - 0.35 * grime)
    blood = np.clip(clouds(n, 1.7, 2) - 0.9, 0, 1)[..., None]
    rgb = rgb * (1 - blood * [0.0, 0.5, 0.5]) + blood * [9, 0, 0]
    save(rgb, None, "window_background.png")


def frame(n=256, corner=64, wide=14):
    """A nine-part frame: corners stay as they are and the sides between them repeat."""
    y, x = np.mgrid[:n, :n] + 0.5
    left, top = np.minimum(x, n - x), np.minimum(y, n - y)
    side = n - 2 * corner
    # Noise that repeats over the length of a side, so the repeats don't show.
    rough = np.tile(clouds(side, 1.1, 2), (3, 3))[side - corner:, side - corner:][:n, :n]
    fine = np.tile(clouds(side, 0.5, 8), (3, 3))[side - corner:, side - corner:][:n, :n]
    d = np.minimum(left, top)
    height = np.full((n, n), -9.0)
    bar = d + rough * 0.7 * (d > wide / 2)
    inside = (bar < wide) & (d > 0.8 + 0.5 * np.maximum(rough, 0))
    # Two raised rails with a groove between them.
    profile = 3.2 * np.exp(-((d - 3.6) / 2.5) ** 4) + 2.2 * np.exp(-((d - 11.2) / 1.7) ** 4)
    height = np.where(inside, profile, height)
    # Studs in the groove along the sides.
    for along, across in ((x, top), (y, left)):
        u = (along - corner) % (side / 2) - side / 4
        r = np.hypot(u, across - 7.4)
        on_side = (along > corner - 2) & (along < n - corner + 2)
        height = np.where(on_side & (r < 4.2) & inside, 1.5 + np.sqrt(np.maximum(4.2 ** 2 - r ** 2, 0)), height)
    # Corner plates: a pointed, notched plate of iron with a spike and a big rivet.
    a, b = np.maximum(left, top), np.minimum(left, top)
    edge = 35 - (a + b)
    fang = 5.5 * np.clip(1 - (a - 16) / 34, 0, 1) - np.abs(b - 7.5)
    diagonal = 4.5 * np.clip(1 - (a + b - 28) / 24, 0, 1) - np.abs(a - b) * 0.8
    plate = np.maximum(np.maximum(edge, fang), diagonal) + rough * 0.5 - 1.0
    on_plate = (plate > 0) & (d > 0.8 + 0.4 * np.maximum(rough, 0)) & (a < corner - 1)
    height = np.where(on_plate, 3.4 + 2.2 * np.minimum(plate, 3.0) / 3.0, height)
    r = np.hypot(left - 11.5, top - 11.5)
    height = np.where(r < 7, 5.4 - 2.2 * np.exp(-((r - 6.2) / 1.2) ** 2) + 0.9 * np.sqrt(np.maximum(27 - r ** 2, 0)), height)
    solid = inside | on_plate
    height += np.where(solid, rough * 0.35 + fine * 0.22, 0)
    shade = light(gaussian_filter(height, 0.5), 0.62)
    groove = np.clip((gaussian_filter(height, 4) - height) * 0.22, 0, 0.75)
    rust = np.clip(rough * 0.5 + 0.35, 0, 1)[..., None]
    metal = np.array([82, 76, 68]) * (1 - rust) + np.array([78, 54, 38]) * rust
    worn = np.clip(shade - 1.25, 0, 1)[..., None] * [70, 66, 58]
    rgb = metal * (shade * (1 - groove) * (1 + fine * 0.07))[..., None] + worn
    # The frame throws a soft shadow onto the window.
    shadow = np.clip(gaussian_filter(solid.astype(float), 7) * 1.5, 0, 0.85) * (d > 1)
    vignette = 0.45 * np.exp(-d / 18) * (d > 1)
    alpha = np.where(solid, 1, np.maximum(shadow, vignette))
    save(np.where(solid[..., None], rgb, 0), alpha * 255, "window_frame.png")


def globe(n=256):
    """Made twice as large as on screen. The liquid is grey and gets its colour in the game."""
    y, x = (np.mgrid[:n, :n] + 0.5) / n * 2 - 1
    r = np.hypot(x, y)
    a = 1.5 * (1 - r) + clouds(n, 2.2) * 0.12
    turned = [np.cos(a) * x - np.sin(a) * y, np.sin(a) * x + np.cos(a) * y]
    swirl = clouds(n, 1.9, 2)[tuple(np.clip((t[..., None] + 1) / 2 * n, 0, n - 1).astype(int)[..., 0] for t in turned[::-1])]
    depth = np.sqrt(np.clip(1 - r ** 2, 0, 1))
    grey = (0.35 + 0.65 * depth) * (0.8 + 0.2 * gaussian_filter(swirl, 1.2))
    save(np.repeat((grey * 255)[..., None], 3, 2), None, "globe_liquid.png")
    # Dark towards the rim, with a window-like glint at the top left and a faint one below.
    edge = np.clip(1 - depth, 0, 1) ** 1.6 * 0.8
    glint = np.exp(-(((x + 0.36) * 0.8 + (y + 0.52) * 0.6) / 0.3) ** 2 - ((-(x + 0.36) * 0.6 + (y + 0.52) * 0.8) / 0.13) ** 2) * 0.55
    glint += np.exp(-((r - 0.86) / 0.05) ** 2) * np.clip((x + y) / 1.2, 0, 1) ** 3 * 0.3
    alpha = np.clip(edge + glint, 0, 1) * np.clip((1 - r) * n / 2, 0, 1)
    white = glint / np.maximum(edge + glint, 1e-4)
    save(np.repeat((white * 255)[..., None], 3, 2), alpha * 255, "globe_glass.png")


def skill_frame(n=128, wide=15):
    """A worn iron square with a rivet in each corner and an empty middle."""
    y, x = np.mgrid[:n, :n].astype(float)
    a, b = np.minimum(x, n - 1 - x), np.minimum(y, n - 1 - y)
    d = np.minimum(a, b)
    rough, fine = clouds(n, 1.1, 2), clouds(n, 0.5, 8)
    solid = (d > 1.2 + 0.7 * np.maximum(rough, 0)) & (d + rough * 0.6 < wide)
    height = np.where(solid, 4.5 * np.exp(-((d - 7.5) / 5.5) ** 4), -7)
    r = np.hypot(a - 11, b - 11)
    plate = (a + b < 38) & (d > 2)
    solid |= plate
    height = np.where(plate, 5.5, height)
    height = np.where(r < 6, 5.5 + 0.8 * np.sqrt(np.maximum(36 - r ** 2, 0)), height)
    height += np.where(solid, rough * 0.4 + fine * 0.25, 0)
    shade = light(gaussian_filter(height, 0.7), 0.5)
    rust = np.clip(rough * 0.45 + 0.3, 0, 1)[..., None]
    metal = np.array([92, 85, 75]) * (1 - rust) + np.array([88, 60, 42]) * rust
    shadow = 0.8 * np.exp(-np.maximum(d - wide, 0) / 9) * (d > 1)
    save(np.where(solid[..., None], metal * (shade * (1 + fine * 0.06))[..., None], 0),
         np.where(solid, 1, shadow) * 255, "skill_frame.png")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    background()
    frame()
    globe()
    skill_frame()
