"""Draws the grey placeholder images in assets/placeholder.

They share the game's camera angle, so real renders from Blender can replace
them one for one. Needs Python with numpy and Pillow.
"""
import math, os
from multiprocessing import Pool
import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "placeholder")
SS = 4                           # drawn this much larger, then shrunk
UNIT = 64 * math.sqrt(2)         # pixels per tile edge, before foreshortening
UP = UNIT * math.cos(math.radians(30))
LIGHT = np.array([-0.15, 0.55, 0.82]); LIGHT /= np.linalg.norm(LIGHT)
rng = np.random.default_rng(1)

def project(x, y, z):
    return (x - y) * 64, (x + y) * 32 - z * UP

def shrink(a, w, h):
    return Image.fromarray(a.astype("uint8")).resize((w, h), Image.BOX)

def polygon_image(w, h, faces):
    from PIL import ImageDraw
    im = Image.new("RGBA", (w * SS, h * SS))
    for pts, shade in faces:
        # Bottom of the image is the front corner of the tile.
        xy = [((w / 2 + px) * SS, (h - 32 + py) * SS) for px, py in (project(*p) for p in pts)]
        ImageDraw.Draw(im).polygon(xy, fill=(shade, shade, shade, 255))
    a = np.array(im.resize((w, h), Image.BOX)).astype(float)
    a[..., :3] += rng.normal(0, 5, (h, w, 1))
    a[..., 3] = np.where(a[..., 3] > 127, 255, 0)
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))

def floor(shade):
    e, i = 0.505, 0.485
    sq = lambda r: [(-r, -r, 0), (r, -r, 0), (r, r, 0), (-r, r, 0)]
    return polygon_image(128, 64, [(sq(e), shade - 12), (sq(i), shade)])

def block(r, height):
    top = [(-r, -r, height), (r, -r, height), (r, r, height), (-r, r, height)]
    left = [(-r, r, 0), (r, r, 0), (r, r, height), (-r, r, height)]
    right = [(r, r, 0), (r, -r, 0), (r, -r, height), (r, r, height)]
    return polygon_image(128, 64 + math.ceil(height * UP), [(left, 104), (right, 72), (top, 142)])

W, H, FEET = 96, 128, 24
STEEL = 225
FRAMES = 12                      # moving frames in one full cycle
STRIDE = 1.6                     # tiles covered per cycle, same as in player.gd
PLANTED = 0.3                    # share of the cycle each foot is on the ground

def foot_at(phase):
    """How far ahead of the hips a foot is, and how high.

    While planted it moves back exactly as fast as the body moves forward, so
    it stays still on the ground. Otherwise the character seems to skate.
    """
    phase %= 1
    ahead = STRIDE * PLANTED / 2
    if phase < PLANTED:
        return ahead - STRIDE * phase, 0
    t = (phase - PLANTED) / (1 - PLANTED)
    return -ahead * math.cos(math.pi * t), 0.2 * math.sin(math.pi * t)

SWING_W, SWING_H = 192, 176      # attack frames are larger, for the sword
SWING_FRAMES = 10                # same as ATTACK_COLUMNS in player.gd
# One swing: when, where the right hand is (forward, right, up), where the sword
# points, and how far the body leans forward. The hit, HIT_AT in player.gd, is at 0.4.
SWING = [
    (0.00, (.04, .22, .50), (.35, .05, -.80), .00),
    (0.24, (-.12, .27, 1.12), (-.75, .15, .65), -.05),
    (0.32, (.15, .24, 1.20), (.10, .10, 1.00), .05),
    (0.42, (.45, .06, .84), (1.00, -.10, -.05), .13),
    (0.54, (.34, -.16, .60), (.55, -.80, -.45), .12),
    (0.70, (.25, -.12, .55), (.45, -.70, -.55), .07),
    (1.00, (.04, .22, .50), (.35, .05, -.80), .00),
]

def swing_pose(t):
    times = [k[0] for k in SWING]
    mix = lambda get: np.array([np.interp(t, times, [get(k)[i] for k in SWING]) for i in range(3)])
    return mix(lambda k: k[1]), mix(lambda k: k[2]), np.interp(t, times, [k[3] for k in SWING])

def figure(facing, phase, swing=None, sword=False, size=(96, 128)):
    """A jointed mannequin made of balls. phase None = standing, else 0..1 through the run.

    swing is 0..1 through an attack. With sword, only the part of the sword that the
    body doesn't cover is drawn, to lay over the same frame without it.
    """
    W, H = size
    ang = math.radians(45 + 45 * facing)
    fwd = np.array([math.cos(ang), math.sin(ang), 0]); side = np.array([-fwd[1], fwd[0], 0])
    up = np.array([0, 0, 1.0])
    at = lambda f, s, u: fwd * f + side * s + up * u
    balls = []
    def limb(a, b, r1, r2, tone):
        for t in np.linspace(0, 1, 14):
            balls.append((a * (1 - t) + b * t, r1 * (1 - t) + r2 * t, tone))
    moving = phase is not None
    bob = 0.03 * abs(math.sin(phase * 2 * math.pi)) - 0.05 if moving else 0
    lean = 0.07 if moving else 0
    if swing is not None:
        swing_hand, swing_sword, lean = swing_pose(swing)
    for s in (1, -1):
        reach, lift = foot_at(phase + (0 if s == 1 else .5)) if moving else (0, 0)
        if swing is not None:
            reach = max(0, lean) * (-1.0 if s == 1 else 1.6)     # a step into the blow
        hip, foot = at(0, .075 * s, .52 + bob), at(reach, .085 * s, .05 + lift)
        knee = (hip + foot) / 2 + fwd * (.03 + lift * .6)
        limb(hip, knee, .075, .06, 150); limb(knee, foot, .06, .045, 150)
        limb(foot, foot + fwd * .1, .045, .035, 105)
        shoulder = at(lean, .17 * s, .88 + bob)
        hand = at(lean - .8 * reach + .1, .2 * s, .66 + bob) if moving else at(.04, .22 * s, .5)
        if swing is not None and s == 1:
            hand = at(*swing_hand)
        elbow = (shoulder + hand) / 2 - fwd * (.1 if moving else .04)
        limb(shoulder, elbow, .055, .045, 175); limb(elbow, hand, .045, .04, 175)
        if sword and s == 1:
            point = at(*(swing_sword if swing is not None else (.35, .05, -.80)))
            point = point / np.linalg.norm(point)
            across = np.cross(point, side); across /= np.linalg.norm(across)
            blade = len(balls)
            limb(hand - point * .07, hand + point * .05, .022, .022, STEEL - 110)
            limb(hand + point * .05 - across * .07, hand + point * .05 + across * .07, .02, .02, STEEL - 60)
            for t in np.linspace(.07, .50, 40):
                balls.append((hand + point * t, .026 if t < .42 else .026 * (.52 - t) / .10, STEEL))
            blade = range(blade, len(balls))
    limb(at(0, 0, .54 + bob), at(lean, 0, .84 + bob), .11, .13, 185)
    limb(at(lean, -.07, .84 + bob), at(lean, .07, .84 + bob), .11, .11, 185)
    balls.append((at(lean * 1.5 + .01, 0, 1.08 + bob), .1, 215))
    balls.append((at(lean * 1.5 + .1, 0, 1.07 + bob), .03, 235))      # nose, shows the facing
    w, h = W * SS, H * SS
    is_sword = np.zeros((h, w), bool)
    img = np.zeros((h, w, 4)); depth = np.full((h, w), -1e9)
    yy, xx = np.mgrid[0:h, 0:w]
    gx, gy = (xx - w / 2) / SS, (yy - (H - FEET) * SS) / SS
    # Flat ground shadow, a fixed-strength see-through ellipse.
    if not sword:
        img[(gx / 24) ** 2 + (gy / 12) ** 2 < 1] = (0, 0, 0, 90)
    c, s30 = math.cos(math.radians(30)), 0.5
    r2 = 1 / math.sqrt(2)
    right_v = np.array([r2, -r2, 0]); view = np.array([r2 * c, r2 * c, s30]); up_v = np.cross(view, right_v)
    if up_v[2] < 0: up_v = -up_v
    for i, (pos, r, tone) in enumerate(balls):
        cx, cy = project(*pos)
        u, v = (gx - cx) / (r * UNIT), (gy - cy) / (r * UNIT)
        d2 = u * u + v * v
        inside = d2 < 1
        n = np.sqrt(1 - d2[inside])
        z = pos @ view + n * r
        normal = u[inside][:, None] * right_v - v[inside][:, None] * up_v + n[:, None] * view
        shade = tone * (0.35 + 0.7 * np.clip(normal @ LIGHT, 0, 1))
        idx = np.argwhere(inside); near = z > depth[inside]
        p = idx[near]
        depth[p[:, 0], p[:, 1]] = z[near]
        img[p[:, 0], p[:, 1], :3] = np.clip(shade[near], 0, 255)[:, None]
        img[p[:, 0], p[:, 1], 3] = 255
        is_sword[p[:, 0], p[:, 1]] = sword and i in blade
    if sword:
        # Shrinking mixes neighbours, so the see-through part gets the sword's colour, not the body's.
        img[~is_sword] = (120, 120, 125, 0)
        a = np.array(shrink(img, W, H))
        a[..., 3] = np.where(a[..., 3] > 90, 255, 0)
        return Image.fromarray(a)
    a = np.array(shrink(img, W, H))
    a[..., 3] = np.where(a[..., 3] > 170, 255, np.where(a[..., 3] > 45, 90, 0))
    return Image.fromarray(a)

if __name__ == "__main__":
    save = lambda im, n: im.save(os.path.join(OUT, n + ".png"))
    save(floor(66), "floor"); save(floor(92), "path")
    save(block(0.5, 0.9), "wall"); save(block(0.27, 1.3), "pillar")
    for name, sword in (("character", False), ("sword", True)):
        sheet = Image.new("RGBA", (W * (FRAMES + 1), H * 8))
        swings = Image.new("RGBA", (SWING_W * SWING_FRAMES, SWING_H * 8))
        walks = [(row, None if col == 0 else (col - 1) / FRAMES, None, sword) for row in range(8) for col in range(FRAMES + 1)]
        blows = [(row, None, (col + .5) / SWING_FRAMES, sword, (SWING_W, SWING_H)) for row in range(8) for col in range(SWING_FRAMES)]
        with Pool() as pool:
            for i, im in enumerate(pool.starmap(figure, walks)):
                sheet.paste(im, (i % (FRAMES + 1) * W, i // (FRAMES + 1) * H))
            for i, im in enumerate(pool.starmap(figure, blows)):
                swings.paste(im, (i % SWING_FRAMES * SWING_W, i // SWING_FRAMES * SWING_H))
        save(sheet, name); save(swings, name + "_attack")
