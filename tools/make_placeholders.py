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

FEET = 24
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

SWING_FRAMES = 10                # same as ATTACK_COLUMNS in player.gd
# The frame sizes of the walking and attack sheets, with room for the weapon in the hand.
SIZES = {"one_handed": ((128, 128), (192, 176)), "two_handed": ((176, 160), (272, 224))}
# How a weapon is held: where the right hand is (forward, right, up), where the weapon
# points, and which way its flat side faces.
REST = {
    "one_handed": ((.04, .22, .50), (.35, .05, -.80), (.6, 1, 0)),
    "two_handed": ((.20, .13, .76), (.05, .62, .78), (1, .25, 0)),
}
LEFT_HAND = .33                  # how far behind the right hand the left one holds a two-handed weapon
# One swing: when, the same three things, and how far the body leans forward.
# The hit, HIT_AT in player.gd, is at 0.4.
SWING = {
    "one_handed": [
        (0.00, *REST["one_handed"], .00),
        (0.24, (-.12, .27, 1.12), (-.75, .15, .65), (.2, 1, 0), -.05),
        (0.32, (.15, .24, 1.20), (.10, .10, 1.00), (0, 1, 0), .05),
        (0.42, (.45, .06, .84), (1.00, -.10, -.05), (.1, 1, .2), .13),
        (0.54, (.34, -.16, .60), (.55, -.80, -.45), (.6, .6, .3), .12),
        (0.70, (.25, -.12, .55), (.45, -.70, -.55), (.6, .6, .2), .07),
        (1.00, *REST["one_handed"], .00),
    ],
    "two_handed": [
        (0.00, *REST["two_handed"], .00),
        (0.24, (.00, .22, 1.10), (-.70, .30, .62), (.3, 1, 0), -.06),
        (0.32, (.16, .15, 1.20), (-.05, .12, 1.00), (.1, 1, 0), .04),
        (0.42, (.45, .02, .80), (1.00, -.08, -.28), (.1, 1, .1), .14),
        (0.54, (.40, -.04, .64), (.85, -.30, -.45), (.4, 1, .1), .14),
        (0.70, (.32, .00, .66), (.65, -.15, .05), (.5, 1, 0), .08),
        (1.00, *REST["two_handed"], .00),
    ],
}

def swing_pose(style, t):
    keys = SWING[style]
    times = [k[0] for k in keys]
    mix = lambda part: np.array([np.interp(t, times, [k[part][i] for k in keys]) for i in range(3)])
    return mix(1), mix(2), mix(3), np.interp(t, times, [k[4] for k in keys])

def frames(style):
    """Every frame of the walking sheet and of the attack sheet, row by row, as arguments for pose()."""
    walks = [(row, None if col == 0 else (col - 1) / FRAMES, None, style) for row in range(8) for col in range(FRAMES + 1)]
    blows = [(row, None, (col + .5) / SWING_FRAMES, style) for row in range(8) for col in range(SWING_FRAMES)]
    return walks, blows

def pose(facing, phase, swing=None, style="one_handed"):
    """A jointed mannequin made of balls, and how it holds its weapon.

    phase None = standing, else 0..1 through the run. swing is 0..1 through an attack.
    Returns the balls (middle, radius, tone), and the right hand, the way the weapon
    points and the way its flat side faces. tools/make_weapon_art.py puts the weapon there.
    """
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
    two = style == "two_handed"
    grip, along, flat = REST[style]
    if swing is not None:
        grip, along, flat, lean = swing_pose(style, swing)
    elif moving and two:
        # The weapon sways with the steps.
        sway = math.sin(phase * 2 * math.pi)
        grip = (grip[0] + .05 + .03 * sway, grip[1] + .03 * sway, grip[2] + bob - .02)
    grip, along, flat = at(*grip), at(*along), at(*flat)
    along = along / np.linalg.norm(along)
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
            hand = grip
        if two:
            hand = grip if s == 1 else grip - along * LEFT_HAND
        elbow = (shoulder + hand) / 2 - fwd * (.1 if moving and not two else .04) - up * (.06 if two else 0)
        limb(shoulder, elbow, .055, .045, 175); limb(elbow, hand, .045, .04, 175)
        if s == 1:
            grip = hand
    limb(at(0, 0, .54 + bob), at(lean, 0, .84 + bob), .11, .13, 185)
    limb(at(lean, -.07, .84 + bob), at(lean, .07, .84 + bob), .11, .11, 185)
    balls.append((at(lean * 1.5 + .01, 0, 1.08 + bob), .1, 215))
    balls.append((at(lean * 1.5 + .1, 0, 1.07 + bob), .03, 235))      # nose, shows the facing
    return balls, grip, along, flat

def figure(facing, phase, swing=None, style="one_handed"):
    """Draws one frame of the mannequin, without its weapon."""
    W, H = SIZES[style][swing is not None]
    balls = pose(facing, phase, swing, style)[0]
    w, h = W * SS, H * SS
    img = np.zeros((h, w, 4)); depth = np.full((h, w), -1e9)
    yy, xx = np.mgrid[0:h, 0:w]
    gx, gy = (xx - w / 2) / SS, (yy - (H - FEET) * SS) / SS
    # Flat ground shadow, a fixed-strength see-through ellipse.
    img[(gx / 24) ** 2 + (gy / 12) ** 2 < 1] = (0, 0, 0, 90)
    c, s30 = math.cos(math.radians(30)), 0.5
    r2 = 1 / math.sqrt(2)
    right_v = np.array([r2, -r2, 0]); view = np.array([r2 * c, r2 * c, s30]); up_v = np.cross(view, right_v)
    if up_v[2] < 0: up_v = -up_v
    for pos, r, tone in balls:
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
    a = np.array(shrink(img, W, H))
    a[..., 3] = np.where(a[..., 3] > 170, 255, np.where(a[..., 3] > 45, 90, 0))
    return Image.fromarray(a)

if __name__ == "__main__":
    save = lambda im, n: im.save(os.path.join(OUT, n + ".png"))
    save(floor(66), "floor"); save(floor(92), "path")
    save(block(0.5, 0.9), "wall"); save(block(0.27, 1.3), "pillar")
    with Pool() as pool:
        for style, name in (("one_handed", "character"), ("two_handed", "character_two_handed")):
            for poses, (w, h), end in zip(frames(style), SIZES[style], ("", "_attack")):
                columns = len(poses) // 8
                sheet = Image.new("RGBA", (w * columns, h * 8))
                for i, im in enumerate(pool.starmap(figure, poses)):
                    sheet.paste(im, (i % columns * w, i // columns * h))
                save(sheet, name + end)
