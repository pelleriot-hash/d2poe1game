"""Draws the background and frame shared by all game windows, the glass and liquid
of the life and mana globes, and the frame around skills, in assets/ui.

Needs Python with numpy, scipy and Pillow.
"""
import math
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
    """The liquid in a globe, white so the game can colour it, and the dark old glass over it."""
    y, x = (np.mgrid[:n, :n] + 0.5) / n * 2 - 1
    r = np.hypot(x, y)
    deep = np.sqrt(np.clip(1 - r * r, 0, 1))
    # Slow smoke in the liquid, wrapped around the ball.
    wind = clouds(n, 1.9, 2), clouds(n, 1.9, 2)
    smoke = clouds(n, 1.8, 2)
    row, column = np.mgrid[:n, :n]
    smoke = smoke[(row + wind[0] * n * 0.07).astype(int) % n, (column + wind[1] * n * 0.07).astype(int) % n]
    smoke = gaussian_filter(smoke, 1.5)
    veins = np.exp(-(smoke / 0.16) ** 2)
    lit = np.exp(-((x + 0.22) ** 2 + (y + 0.25) ** 2) / 0.42)
    grey = np.clip((0.2 + 0.75 * lit + 0.11 * smoke + 0.12 * veins * deep) * np.clip(deep * 1.5, 0, 1) ** 1.1, 0, 1)
    save(np.repeat((grey * 255)[..., None], 3, 2), None, "globe_liquid.png")
    # The glass: nearly black towards the edge, a small sharp light and a faint one from below.
    rim = np.clip((r - 0.62) / 0.38, 0, 1) ** 1.7 * 0.9
    shine = np.exp(-((x + 0.3) ** 2 + (y + 0.42) ** 2) / 0.0028) * 0.85 + np.exp(-((x + 0.3) ** 2 * 2.2 + (y + 0.44) ** 2 * 7) / 0.09) * 0.16
    below = np.exp(-((r - 0.86) / 0.05) ** 2) * np.clip(x * 0.6 + y * 0.8, 0, 1) ** 3 * 0.2
    white = np.clip(shine + below, 0, 1)
    alpha = np.clip(white + rim * (1 - white), 0, 1) * (r < 1)
    save(np.repeat((white / np.maximum(alpha, 1e-3) * 255)[..., None], 3, 2), alpha * 255, "globe_glass.png")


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


def tarnish(height, solid, rough, fine, colour, strength=0.6):
    """Colours a raised metal shape: lit from the top left, dark in the grooves, worn on the edges."""
    height = height + np.where(solid, rough * 0.25 + fine * 0.15, 0)
    shade = light(gaussian_filter(height, 0.6), strength)
    groove = np.clip((gaussian_filter(height, 3) - height) * 0.2, 0, 0.75)
    metal = np.array(colour) * (1 + 0.12 * rough[..., None])
    return metal * (shade * (1 - groove) * (1 + fine * 0.06))[..., None] + np.clip(shade - 1.2, 0, 1)[..., None] * [80, 70, 48]


def stat_box(n=48):
    """The sunken box behind every number: a thin bronze edge around a black stone floor."""
    y, x = np.mgrid[:n, :n] + 0.5
    d = np.minimum(np.minimum(x, n - x), np.minimum(y, n - y))
    rough, fine = clouds(n, 1.2, 2), clouds(n, 0.4, 6)
    solid = d < 3.6
    height = np.where(solid, 2.6 * np.sqrt(np.clip(1 - ((d - 2) / 2.0) ** 2, 0, 1)), -2.5)
    rgb = np.where(solid[..., None], tarnish(height, solid, rough, fine, [128, 106, 68]), (np.array([15, 13, 12]) * (1 + 0.1 * fine[..., None])))
    rgb *= np.where(solid, 1, np.clip(0.45 + (d - 3.6) / 7, 0, 1))[..., None]
    save(rgb, np.where(d < 0.8, 170, np.where(solid, 255, 225)), "stat_box.png")


def stat_mount(w=240, h=46):
    """The thorny, twisted bronze that holds each attribute. Its right end is a point for the + button."""
    n = 256
    y, x = np.mgrid[:h, :w] + 0.5
    rough, fine = clouds(n, 1.2, 3)[:h, :w], clouds(n, 0.4, 20)[:h, :w]
    middle = h / 2
    height, solid = np.full((h, w), -3.0), np.zeros((h, w), bool)

    def add(shape, on):
        nonlocal height, solid
        height, solid = np.where(on, np.maximum(height, shape), height), solid | on
    # The plate behind the box, which narrows to a point.
    half = np.minimum(15.0, np.maximum(0, (w - 3 - x) * 0.72))
    inside = half - np.abs(y - middle)
    add(np.minimum(inside, 2.5), (inside > 0) & (x > 3))
    # Two twisted vines above and below it, thinning out towards the point.
    reach = np.interp(x, [0, 8, 150, 212], [0.5, 1.0, 0.9, 0.25])
    end = np.clip((x - 176) / 40, 0, 1) ** 1.5 * 9
    for way in (-1, 1):
        line = middle + way * (16.5 - end)
        for turn in (0, math.pi):
            t = x / 7.5 + turn
            d = np.abs(y - line - 3.0 * reach * np.sin(t)) / np.sqrt(1 + (0.4 * np.cos(t)) ** 2)
            r = 2.3 * reach
            add(3 + 2.6 * np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1)) + 1.6 * np.cos(t), (d < r) & (x < 212) & (x > 2))
        for i, at in enumerate(range(14, 190, 23)):         # thorns
            up = way * (y - line) - 1.5
            tall = 5.5 if i % 2 else 4.2
            d = np.abs(x - at - up * 0.8) - 2.1 * np.clip(1 - up / tall, 0, 1)
            add(3.5 - np.abs(x - at - up * 0.8), (d < 0) & (up > -2) & (up < tall))
    shadow = gaussian_filter(np.roll(solid.astype(float), (2, 1), (0, 1)), 2) * 0.8
    rgb = tarnish(height, solid, rough, fine, [104, 84, 52])
    save(np.where(solid[..., None], rgb, 0), np.where(solid, 1, shadow) * 255, "stat_mount.png")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    background()
    frame()
    globe()
    skill_frame()
    stat_box()
    stat_mount()
