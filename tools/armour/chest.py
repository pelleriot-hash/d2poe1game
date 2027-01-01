"""Armour for the chest."""
import math
import numpy as np
from armour.common import *


@piece
def knights_plate(b):
    spread_mail(b, .54, .86)
    for s in "LR":
        k = SIDES[s]
        def pr(u, v, i):
            e, on = border(u * 224, 1 - v, .97, .42, .10)
            return .0030 * e - .0018 * on + .006 * near(u, .5, .03) * (~on)
        pauldron(b, s, "steel", 3, .062, .40, first=-.052, rim=.0025, relief=pr, nu=150, nv=40)
        j = b.j["shoulder" + s]
        # A round guard before the armpit.
        b.disc(j + V([-k * .034, -.078, -.040]), (-k * .15, -1, .1), .030, .007, "steel", ["chest", "uarm" + s], spokes=8)
        for i in reversed(range(4)):                      # plates over the thighs
            z0, z1 = .668 - .032 * i, .628 - .034 * i
            arc(b, "steel", z0, z1, *sorted((k * 24, k * 104)), .034 + .004 * i, .008, nu=110, nv=26, rim=.0022, thick=.005,
                relief=lambda u, v: .0022 * scroll(u * 9, np.clip((v - .62) / .26, -1, 1)) * (v > .33), low=(lambda u: -.022 * near(u, .5, .30)) if i == 3 else None)
            p, n = on_trunk(b, k * V([32, 96]), z0 - .010, .043 + .004 * i)
            rivets(b, p, n, .0036, "gold")
        strap(b, np.stack(trunk(b, np.linspace(k * 66, k * 62, 6), np.linspace(.705, .650, 6), .034), 1), .015, .55)
        # Shoulder and side straps.
        strap(b, [trunk(b, k * 44, .905, .026), trunk(b, k * 52, .945, .022), trunk(b, k * 90, .952, -.020), trunk(b, k * 126, .940, .022)], .017, .18, bones=["chest"])
        for z in (.725, .775):
            strap(b, np.stack(trunk(b, np.linspace(k * 74, k * 116, 8), np.full(8, z), .023), 1), .014, .3)
    def relief(a, z):
        x = np.abs(a)
        hi = neckline(a) - .004
        e, on = border(a, z, hi, .019, .11)
        e2, on2 = border(a, z, .705, .022, .085)
        plain_ = ~(on | on2)
        ridge = .013 * near(a, 0, 8) * ramp(z, .70, .78) * ramp(.915 - z, 0, .03)
        fan = .0035 * np.abs(np.cos(np.radians(x) * 9 / (1 + 1.1 * ramp(z, .70, .90)))) ** 6 * (x > 14) * (x < 80) * ramp(z, .705, .735) * ramp(.862 - z, 0, .03)
        return .0032 * np.where(on, e, 0) + .0032 * np.where(on2, e2, 0) - .0016 * (on | on2) + ridge + fan * plain_
    cuirass(b, "steel", .682, .017, relief=relief, nu=520, nv=230, rim=.003)
    arc(b, "steel", .985, .930, -170, 170, -.004, -.010, bones=["neck", "chest"], nu=160, nv=26, rim=.003, relief=lambda u, v: .002 * scroll(u * 22, np.clip((v - .42) / .30, -1, 1)))
    cross = lambda paint, u, v: over(over(paint, "#1a0708", .8 * np.clip((np.abs(u - .5) < .115) * (v > .15) * (v < .68) + (np.abs(v - .33) < .055) * (np.abs(u - .5) < .33), 0, 1)),
                                     "#a3987c", np.clip((np.abs(u - .5) < .075) * (v > .17) * (v < .66) + (np.abs(v - .33) < .032) * (np.abs(u - .5) < .29), 0, 1))
    tabard(b, "#541518", cross, .675, .34, .118)
    belt(b, .676, .137, .113, .024, .008, "leather", buckle="steel", size=.021)
    p, n = on_trunk(b, np.r_[np.arange(16, 100, 11), -np.arange(16, 100, 11)], .676, .036)
    rivets(b, p, n, .0036, "gold")


@piece
def hunters_leathers(b):
    coat, trim = "#3f3021", "#5a432b"
    for s in "LR":
        wrapped(b, s, "arm", "cloth", -.08, .92, (.050, .043, .040), relief=lambda u, v: .004 * np.sin(v * 21 + 3 * np.sin(u * 9)) + .002 * ripple(u, 4), paint="#38362b", nu=90, nv=60)
        k = SIDES[s]
        for i in reversed(range(3)):                      # leather leaves on the shoulder
            pauldron(b, s, "leather", 1, .056 + .003 * i, .16 + .15 * i, first=-.050 + .012 * i, paint=("#4a3826", "#43321f", "#3b2c1c")[i], point=.012, relief=lambda u, v, i: .002 * near(v, .86, .03) + .0015 * near(u, .06, .015) + .0015 * near(u, .94, .015), nu=90)
    # The skirts of the coat: overlapping panels.
    for a, w in ((180, 62), (118, 50), (-118, 50), (66, 46), (-66, 46), (25, 40), (-25, 40)):
        arc(b, "leather", .680, .455 + .010 * math.cos(math.radians(a * 2)), a - w / 2 - 4, a + w / 2 + 4, .018 + .004 * (abs(a) < 80), .040, nu=70, nv=70, bones=["pelvis", "thighL", "thighR"], thick=.005, paint=coat,
            relief=lambda u, v: .0022 * (near(u, .07, .02) + near(u, .93, .02) + near(v, .94, .015)) + .003 * ripple(u * .5 + v * .2, 6, 4), low=lambda u: -.010 * near(u, .5, .3))
        for e in (-1, 1):
            z = np.linspace(.655, .470, 24)
            v = (.680 - z) / .22
            p = np.stack(trunk(b, a + e * (w / 2 - 1), z, .027 + .004 * (abs(a) < 80) + .040 * v), 1)
            stitches(b, p, p * [1, 1, 0], .0042, bones=["pelvis", "thighL", "thighR"])
    def relief(a, z):
        x = np.abs(a)
        panel = near(x, 40 + 60 * (z - .80), 2.2) * (z < .93) + near(z, .845, .003) * (x > 44) * (x < 84)
        return .0035 * panel + .003 * near(x, 6, 4) + .002 * ripple(a / 360 % 1, 3, 6, 3, 14) * near(z, .70, .05) + .0015 * np.sin(z * 150 + 4 * np.sin(np.radians(a) * 5)) * near(z, .69, .035)
    look = lambda a, z: (over(over(cover(len(a), coat), trim, (np.abs(a) < 11).astype(float)), "#0a0705", (np.abs(a) < 1.6).astype(float)), 1 - .7 * (np.abs(a) < 1.6))
    cuirass(b, "leather", .668, .013, relief=relief, look=look, nu=360, nv=150, rim=.0025)
    for k in (1, -1):
        z = np.linspace(.685, .925, 30)
        p, n = on_trunk(b, k * (43 + 60 * (z - .80)), z, .0215)
        stitches(b, p, n)
        p, n = on_trunk(b, np.full(30, k * 11.5), np.linspace(.69, .885, 30), .0215)
        stitches(b, p, n)
    lacing(b, .885, .715, .024)
    # A turned-down collar, a strap for the quiver and two belts.
    shell(b, lambda u, v: trunk(b, 14 + 332 * u, .985 - .050 * v, -.006 + .030 * v), 120, 20, "leather", ["neck", "chest"], axis, .005, rim=.002, paint=trim)
    line = [trunk(b, a, z, .026) for a, z in ((58, .925), (30, .865), (0, .800), (-35, .730), (-70, .690))]
    strap(b, line, .024, .30, "darkleather", size=.016)
    p, n = on_trunk(b, [44, -14, -24, -52], [.895, .775, .752, .705], .033)
    rivets(b, p, n, .0045, "gold")
    belt(b, .672, .132, .108, .030, .008, "darkleather", buckle="gold", size=.022, spokes=0)
    belt(b, .652, .138, .114, .017, .007, "leather", (.012, -.006), None)
    pouch(b, 44, .632, .136, .112, (.026, .016, .030))
    pouch(b, -58, .636, .136, .112, (.022, .015, .026))


@piece
def raiders_hauberk(b):
    teeth = lambda u: 1 - .10 * np.abs(((u * 14) % 1) - .5) * 2
    spread_mail(b, .47, .92, .0066, teeth)
    # Fur over the shoulders, with leather under it.
    base = collar(b, .970, .855, "leather", None, wide=1.0, neck=(.068, .066), out=(.196, .128), folds=.003)
    p, f = base
    normal = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    f = f if normal[:, 2].sum() > 0 else f[:, ::-1]
    b.fur((p, f), 5200, .034, ["chest", "uarmL", "uarmR"], (0, 0, -1), .62, .0021, paint="#4d4238")
    b.fur((p, f), 2200, .026, ["chest", "uarmL", "uarmR"], (0, 0, -1), .75, .0017, paint="#857663")
    for k in (1, -1):
        line = [trunk(b, a, z, .020) for a, z in ((k * 60, .900), (k * 34, .862), (k * 4, .806), (-k * 36, .745), (-k * 80, .700))]
        b.band(line, .030, .006, "leather", BODY, count=90)
        for side in (-.011, .011):
            q = V(line) + [0, -.0065, side]
            stitches(b, np.stack([np.interp(np.linspace(0, 4, 40), range(5), q[:, i]) for i in range(3)], 1), q[[2] * 40] * [1, 1, 0], .004)
        a = np.interp(np.linspace(.4, 3.6, 7), range(5), [k * 60, k * 34, k * 4, -k * 36, -k * 80])
        z = np.interp(np.linspace(.4, 3.6, 7), range(5), [.900, .862, .806, .745, .700])
        p, n = on_trunk(b, a, z, .0265)
        rivets(b, p, n, .0050, "steel")
    b.disc(trunk(b, 0, .808, .030), (0, -1, .05), .036, .012, "steel", ["chest", "spine"], spokes=6)
    a = np.arange(10) / 10 * 2 * np.pi
    c = V(trunk(b, 0, .808, .033))
    rivets(b, c + np.stack([np.cos(a) * .031, 0 * a - .004, np.sin(a) * .031], 1), [0, -1, 0], .0030, "gold")
    belt(b, .672, .126, .102, .044, .009, "leather", buckle="steel", size=.030, spokes=5)
    p, n = on_trunk(b, np.r_[np.arange(20, 175, 13), -np.arange(20, 175, 13)], .672, .031)
    rivets(b, p, n, .0050, "steel")
    for a, z1 in ((-30, .53), (-16, .555), (34, .535)):  # strap ends
        q = [trunk(b, a, z, .034) for z in (.660, .60, z1)]
        b.band(q, .017, .005, "leather", ["pelvis"], count=30)
        rivets(b, [V(q[-1]) + [0, -.006, .008]], [0, -1, 0], .0050, "steel", ["pelvis"])


@piece
def archons_regalia(b):
    # Black under-robe, red robe open in front, gold borders on everything.
    quilt = lambda a, z: .003 * np.abs(np.sin(np.radians(a) * 14)) ** .5
    cuirass(b, "cloth", .640, .006, relief=quilt, paint="#17131a", rim=0, thick=.004)
    skirt(b, .670, .055, .075, "cloth", gold_trim("#17131a", .035, .6, edges=False), open_=0, folds=.009, waves=10, fine=(420, 260), loose=.10)
    skirt(b, .678, .035, .120, "cloth", gold_trim(RED, .050, .64), seed=8, open_=62, folds=.013, waves=7, fine=(520, 280), grow=.014, loose=.12)
    for s in "LR":
        k = SIDES[s]
        sleeve(b, s, -.10, 1.98, .050, .040, "cloth", plain("#17131a", dirt=.2), loose=.004, folds=.003)
        sleeve(b, s, -.12, 1.94, .056, .100, "cloth", gold_trim(RED, .034, .36, edges=False, dirt=.2), loose=.010, folds=.008, droop=.075, fine=(260, 180), grow=.010)
    def chest(a, z):
        x = np.abs(a)
        e = 24 + 60 * np.maximum(z - .72, 0)              # the edge of the robe crosses the chest
        c = (x - e) / 5.0 - 1
        k = np.where(np.abs(c) < 1.05, np.where(np.abs(c) > .78, 1, scroll(z * 34, np.clip(c, -.8, .8)) * .85), 0) * (x > e)
        return over(over(cover(len(a), RED), "#120e14", (x < e).astype(float)), GOLD, k), (1 - .75 * near(x, e, 1.2)) * (1 + .25 * k)
    cuirass(b, "cloth", .655, .014, relief=lambda a, z: .006 * (np.abs(a) > 24 + 60 * np.maximum(z - .72, 0)) + .0022 * np.sin(np.radians(a) * 26 + 20 * z) * near(z, .70, .06), look=chest, nu=460, nv=200, rim=0, thick=.004)
    # The stole, with signs in gold.
    def signs(u, v, left):
        x, y = (u - .5) * 2, (v * 7) % 1 * 2 - 1
        r = np.hypot(x * 1.25, y * .95)
        even = np.floor(v * 7) % 2 == 0
        a = np.arctan2(y, x)
        sun = (np.abs(r - .45) < .09) | (r < .16) | ((r > .55) & (r < .85) & (np.cos(a * 8) > .45))
        cross = ((np.abs(x) < .11) & (np.abs(y) < .78)) | ((np.abs(y + .18) < .10) & (np.abs(x) < .46)) | (np.abs(np.hypot(x * 1.2, y + .18) - .33) < .07)
        e = np.minimum(u, 1 - u)
        k = np.clip(np.where(even, sun, cross) * (np.abs(x) < .72) + (np.abs(e - .055) < .030), 0, 1) * (v < .985)
        return over(cover(len(u), "#1a151c"), GOLD, k), .95 + .35 * k
    def hang(u, v):
        return (u - .5) * (.074 + .022 * v), -.128 - .055 * v ** .8 + .10 * (u - .5) ** 2, .690 - .560 * v
    b.cloth(hang, 5, 13, (130, 420), "cloth", ["pelvis"], lambda v: .05 * v, [("pelvis", V([-.04, 0, .60]), V([.04, 0, .60]), .115)], look=signs, folds=lambda u, v: .003 * np.sin(u * 8 + v * 5))
    a = np.linspace(0, 1, 11)
    p = np.stack([(a - .5) * .088, np.full(11, -.186), np.full(11, .122)], 1)
    scatter(b, TOGGLE, p, [0, 0, -1], [0, 1, 0], (.0032, .0032, .015), "gold", ["pelvis"])
    # A wide sash with gold plates and a red stone.
    b.surface(lambda u, v: (np.cos(u * 2 * np.pi) * .134 * width(b), np.sin(u * 2 * np.pi) * .110 + .004, .715 - .068 * v + .004 * np.sin(v * 22)), 200, 40, "cloth", BODY, wrap=True, paint="#2a0a10")
    for z in (.718, .647):
        ring(b, (0, .004, z), .137 * width(b), .113, .010, .005, "gold", BODY, count=140)
    for x in (-46, -24, 24, 46):
        q = V(trunk(b, x, .682, .036))
        n = q * [1, 1, 0]
        b.disc(q, n, .019, .006, "gold", BODY, spokes=4)
    b.disc(trunk(b, 0, .682, .040), (0, -1, 0), .030, .009, "gold", BODY, spokes=8)
    b.ball(trunk(b, 0, .682, .052), (.0115, .007, .0115), "gem", BODY, paint="#7a0d12")
    # A mantle and a stiff, high collar.
    def cape_look(u, v):
        c = (1 - v) / .20 * 2 - 1
        k = np.where(np.abs(c) < 1.05, np.where(np.abs(c) > .80, 1, scroll(u * 46, np.clip(c, -.85, .85)) * .85), 0)
        return over(cover(len(u), RED), GOLD, k), 1 + .25 * k
    collar(b, .962, .850, "cloth", cape_look, wide=1.02, neck=(.068, .064), out=(.198, .130), folds=.004, waves=9, fine=(520, 120))
    shell(b, lambda u, v: trunk(b, 26 + 308 * u, 1.030 - .080 * v + .035 * np.cos(np.radians(26 + 308 * u)) * -(1 - v), .030 - .036 * v), 260, 50, "cloth", ["neck", "chest"], axis, .005, edge=GOLD, paint="#2a0a10",
          relief=lambda u, v: .002 * scroll(u * 20, np.clip((v - .45) / .35, -1, 1)), rim=.002)
    chain(b, [(.085, -.105, .905), (.045, -.132, .862), (0, -.138, .838), (-.045, -.132, .862), (-.085, -.105, .905)], .0062, "gold", ["chest"], 21)
    b.disc((0, -.142, .822), (0, -1, 0), .021, .007, "gold", ["chest"], spokes=8)
    b.ball((0, -.150, .822), (.008, .005, .008), "gem", ["chest"], paint="#7a0d12")



# ================================================================ light

@piece
def padded_jerkin(b):
    cloth, dark_ = "#5b4a33", "#3b2f20"
    shirt_sleeves(b, "#6a5a42", .95)
    quilt = lambda a, z: .0062 * np.minimum(np.abs(np.sin(np.radians(a) * 9 + z * 62)), np.abs(np.sin(np.radians(a) * 9 - z * 62))) ** .55
    fan(b, (180, 125, -125, 72, -72, 26, -26), .690, .540, "cloth", cloth, 52, .014, .022,
        relief=lambda u, v: .006 * np.minimum(np.abs(np.sin(u * 8 + v * 5)), np.abs(np.sin(u * 8 - v * 5))) ** .55 * (v < .90) + .004 * near(v, .95, .03), stitched="#a08a62")
    def look(a, z):
        x = np.abs(a)
        band = (x < 7).astype(float)
        stain = ramp(ripple((a / 360) % 1, 5, 5, 2, 9) + ripple(z * 3 % 1, 8, 4), .6, 1.4)
        return over(over(cover(len(a), cloth), dark_, band), "#1c140c", .5 * stain), 1 - .65 * near(x, 7, .8)
    cuirass(b, "cloth", .672, .016, relief=lambda a, z: quilt(a, z) * (np.abs(a) > 7) + .004 * (np.abs(a) <= 7), look=look, nu=420, nv=200, rim=.004, thick=.008)
    # Toggles of horn, held by loops of cord.
    for z in np.linspace(.700, .885, 6):
        p = V(trunk(b, 0, z, .032))
        scatter(b, TOGGLE, [p], [1, 0, .08], [0, -1, 0], (.0050, .0050, .017), "bone", BODY, paint="#6b5334")
        for k in (1, -1):
            t = np.linspace(0, 2 * np.pi, 24)
            c = V(trunk(b, k * 7, z, .028))
            b.band_round(c + np.stack([np.cos(t) * .014, .001 * np.sin(2 * t), np.sin(t) * .0055], 1), .0017, "cloth", BODY, paint="#a08a62", closed=True)
    shell(b, lambda u, v: trunk(b, 12 + 336 * u, .988 - .055 * v, -.004 + .026 * v), 140, 24, "cloth", ["neck", "chest"], axis, .007, rim=.003, paint=dark_,
          relief=lambda u, v: .004 * np.abs(np.sin(u * 60)) ** .5)
    for s in "LR":
        pauldron(b, s, "cloth", 1, .054, .24, first=-.045, paint=cloth, thick=.010, rim=.003, nu=120, nv=60, relief=lambda u, v, i: .005 * np.abs(np.sin(u * 28)) ** .5)
    rope(b, np.stack(trunk(b, np.linspace(0, 360, 80, endpoint=False), np.full(80, .686), .032), 1), .0065, BODY, closed=True)
    for k in (1, -1):
        rope(b, [trunk(b, k * 2, .686, .038), trunk(b, k * 7, .655, .044), trunk(b, k * 9, .600, .050)], .0052, ["pelvis", "spine"])
        tassel(b, trunk(b, k * 9, .596, .051), .026, .0065, ["pelvis"])
    b.ball(trunk(b, 0, .686, .040), (.012, .010, .012), "cloth", BODY, paint="#8a7a5a")


@piece
def wolfskin_coat(b):
    coat, grey = "#30261d", ("#4b4a49", "#918f8a")
    shirt_sleeves(b, "#2b2620", 1.00, (.052, .046, .044), mat="leather")
    fan(b, (180, 122, -122, 70, -70, 27, -27), .685, .455, "leather", coat, 50, .018, .045)
    seam = lambda a, z: .0035 * near(np.abs(a), 38 + 50 * (z - .80), 2) + .0028 * near(np.abs(a), 5, 3) + .002 * np.sin(z * 140 + 4 * np.sin(np.radians(a) * 5)) * near(z, .69, .035)
    cuirass(b, "leather", .668, .015, relief=seam, look=lambda a, z: (over(cover(len(a), coat), "#080605", (np.abs(a) < 1.4).astype(float)), 1 - .6 * (np.abs(a) < 1.4)), nu=360, nv=150, rim=.0025)
    for k in (1, -1):
        p, n = on_trunk(b, k * (41 + 50 * (np.linspace(.69, .90, 30) - .80)), np.linspace(.69, .90, 30), .024)
        stitches(b, p, n, paint="#7b6c52")
    # Fur along the hem and the front, then the thick collar.
    legs = ["pelvis", "thighL", "thighR"]
    fur_ring(b, (0, .006, .452), (0, 0, 1), .172 * width(b), .154, .012, 3600, .034, legs, grey)
    for k in (1, -1):
        for z in np.linspace(.50, .66, 8):
            p = V(trunk(b, k * 5, z, .030 + .045 * (.685 - z) / .23))
            b.ball(p, (.008, .008, .014), "leather", legs, paint=grey[0], tone=.6)
            q = p + b.r.normal(0, 1, (110, 3)) * [.0065, .004, .012]
            b.strands(b.grow(q, np.tile([k * .1, -.8, -.4], (110, 1)), .024, (0, -.2, -1), .3, 4), .0019, "fur", legs, paint=grey[0])
    for s in "LR":
        c = along(b, s, "arm", 1.0)
        fur_ring(b, c, b.j["shoulder" + s] - b.j["elbow" + s], .048, .050, .010, 900, .026, ["uarm" + s, "farm" + s], grey)
    fur_collar(b, grey, .985, .865, (.186, .132), 6200, .042)
    # Claws on straps across the chest.
    for z in (.835, .775, .720):
        strap(b, np.stack(trunk(b, np.linspace(-30, 30, 9), np.full(9, z), .023), 1), .014, .5, "darkleather", size=.010)
        for k in (1, -1):
            scatter(b, CLAW, [trunk(b, k * 31, z + .006, .028)], [-k * .25, -.2, -1], [0, -1, 0], (.0055, .0055, .034), "bone", BODY)
    belt(b, .676, .136, .112, .030, .008, "darkleather", buckle="bone", size=.022, spokes=6)
    p, n = on_trunk(b, np.r_[np.arange(22, 170, 15), -np.arange(22, 170, 15)], .676, .037)
    rivets(b, p, n, .0040, "iron")


@piece
def raven_coat(b):
    black, sheen = "#121116", "#20232e"
    shirt_sleeves(b, "#141317", 1.0, mat="leather")
    # A tail of long feathers under the coat.
    legs = ["pelvis", "thighL", "thighR"]
    for i in range(6):
        z = .47 + .033 * i
        n = 30
        a = (np.arange(n) + .5 * (i % 2)) / n * 312 + 24 + b.r.uniform(-2, 2, n)
        v = (.68 - z) / .22
        p = np.stack(trunk(b, a, np.full(n, z + .03), .020 + .050 * v + .001 * i), 1)
        out = np.stack([np.sin(np.radians(a)), -np.cos(np.radians(a)), 0 * a], 1)
        scatter(b, FEATHER, p, out * .24 + [0, 0, -1], out, (.040, .040, .092), "hair", legs, paint=(black, sheen)[i % 2], tone=LEAF_TONE(FEATHER) * 1.25, vary=.35)
    ribs = lambda a, z: .003 * near(np.abs(a), 34 + 80 * (z - .72), 2) + .003 * near(np.abs(a), 62 - 60 * (z - .72), 2) * (z < .87) + .0015 * ripple(a / 360 % 1, 3, 6, 3, 14)
    cuirass(b, "leather", lambda a: .660 - .03 * near(a, 0, 26), .014, .006, relief=ribs, look=lambda a, z: (over(cover(len(a), black), "#050506", (np.abs(a) < 1.6).astype(float)), 1.15 - .7 * (np.abs(a) < 1.6)), nu=360, nv=160, rim=.0025)
    lacing(b, .885, .705, .025, 6, 8, "#3a3436")
    # Feathers over the shoulders and down along the opening.
    mantle_rows(b, FEATHER, 7, 58, (.034, .034, .070), "hair", paint=black, start=.16, end=1.02, stand=.20, gap=26, tone=LEAF_TONE(FEATHER) * 1.3)
    mantle_rows(b, FEATHER, 3, 40, (.024, .024, .052), "hair", paint=sheen, start=.20, end=.62, stand=.42, gap=30, lift=.020, tone=LEAF_TONE(FEATHER) * 1.5)
    shell(b, lambda u, v: trunk(b, 20 + 320 * u, 1.015 - .075 * v, .008 - .014 * v), 140, 30, "leather", ["neck", "chest"], axis, .005, rim=.002, paint=black)
    n = 26
    a = np.linspace(26, 334, n)
    p = np.stack(trunk(b, a, np.full(n, .985), .010), 1)
    out = np.stack([np.sin(np.radians(a)), -np.cos(np.radians(a)), 0 * a], 1)
    scatter(b, FEATHER, p, out * .55 + [0, 0, 1], out, (.024, .024, .062), "hair", ["neck", "chest"], paint=sheen, tone=LEAF_TONE(FEATHER) * 1.4)
    chain(b, [trunk(b, a, z, .034) for a, z in ((36, .888), (16, .855), (0, .842), (-16, .855), (-36, .888))], .0056, "iron", ["chest"], 15)
    skull(b, V(trunk(b, 0, .826, .044)), .050, ["chest"], "bird", (25, 0, 0))
    belt(b, .672, .130, .106, .026, .007, "darkleather", buckle="iron", size=.018, spokes=0)
    belt(b, .650, .136, .113, .014, .006, "darkleather", (-.010, -.005), None)


@piece
def nightstalkers_garb(b):
    black, grey = "#141315", "#242226"
    shirt_sleeves(b, "#18171a", .98, (.047, .041, .039), mat="leather")
    fan(b, (180, 132, -132, 88, -88), .672, .500, "leather", black, 50, .013, .030, low=lambda u: -.055 * near(u, .5, .28), stitched="#4a464a")
    for k in (1, -1):                                     # long points at the front
        arc(b, "leather", .672, .430, *sorted((k * 8, k * 58)), .020, .040, nu=70, nv=70, bones=["pelvis", "thighL", "thighR"], paint=grey, low=lambda u: -.050 * near(u, .5, .30), rim=.002,
            relief=lambda u, v: .0025 * (near(u, .10, .03) + near(u, .90, .03)))
    panel = lambda a, z: .004 * near(np.abs(a), 26 + 90 * (z - .72), 2.0) + .0035 * near(np.abs(a), 70 - 90 * (z - .72), 2) * (z < .86) + .003 * near(z, .720 + .0016 * np.abs(a) * (np.abs(a) < 40), .004)
    cuirass(b, "leather", .660, .009, .012, relief=panel, look=lambda a, z: (over(cover(len(a), black), grey, (np.abs(a) < 26 + 90 * (z - .72)).astype(float)), 1.15), nu=400, nv=170, rim=.002)
    # Straps that cross, full of studs.
    for i, k in enumerate((1, -1)):
        line = [trunk(b, k * a, z, .020 + .003 * i) for a, z in ((62, .915), (34, .862), (0, .795), (-34, .735), (-74, .690))]
        strap(b, line, .024, .28, "darkleather", size=.015)
        t = np.linspace(.25, 3.8, 19)
        a = np.interp(t, range(5), [62, 34, 0, -34, -74]) * k
        z = np.interp(t, range(5), [.915, .862, .795, .735, .690])
        for d in (-.007, .007):
            p, n = on_trunk(b, a, z + d, .027 + .003 * i)
            rivets(b, p[np.abs(t - 1) > .28], n[np.abs(t - 1) > .28], .0032, "steel")
    for z, s in ((.760, .016), (.725, .016), (.690, .018)):
        strap(b, np.stack(trunk(b, np.linspace(-88, 88, 20), np.full(20, z), .018), 1), s, .42, "darkleather", size=.011)
    # A high collar and pointed leather leaves on the shoulders.
    shell(b, lambda u, v: trunk(b, 16 + 328 * u, 1.030 - .095 * v, .010 - .018 * v), 160, 40, "leather", ["neck", "chest"], axis, .005, rim=.0025, paint=black)
    for k in (1, -1):
        strap(b, np.stack(trunk(b, np.linspace(k * 14, k * 40, 6), np.linspace(.965, .975, 6), .012), 1), .012, .3, "darkleather", bones=["neck", "chest"], size=.008)
    for s in "LR":
        for i in reversed(range(3)):
            pauldron(b, s, "leather", 1, .050 + .004 * i, .14 + .12 * i, first=-.050 + .012 * i, point=.030, paint=(grey, black, grey)[i], rim=.002, nu=110, nv=40)
        k = SIDES[s]
        sh = b.j["shoulder" + s]
        way = unit(b.j["elbow" + s] - sh)
        a = np.radians(np.linspace(-80, 80, 9))
        for t, r in ((.020, .060), (.050, .064)):
            q = sh + way * t + np.stack([k * np.cos(a) * r + k * .004, -np.sin(a) * r * 1.04, 0 * a + .006], 1)
            rivets(b, q, q - sh, .0034, "steel", ["uarm" + s, "chest"])
    belt(b, .668, .126, .102, .030, .008, "darkleather", buckle="steel", size=.019, spokes=0)
    for a in (-66, -52, -38):                             # small knives on the belt
        z = .655
        p = V(trunk(b, a, z, .030))
        n = unit(p * [1, 1, 0])
        b.ball(p + [0, 0, -.006], (.008, .006, .028), "darkleather", ["pelvis"], (0, 0, a))
        b.band_round(np.stack([p + [0, 0, .014 + .009 * i] for i in range(4)]) + n * .002, .0038, "iron", ["pelvis"])
        b.ball(p + [0, 0, .044] + n * .002, .0052, "steel", ["pelvis"], n=8)


# ================================================================ magical light

def robe(b, colour, hem, sleeve_look, under=None, length=.055, flare=.105, open_=0, wide_sleeves=.085, droop=.06, waves=9, chest_look=None, chest_relief=None, sleeve_end=1.94, seed=8):
    """The usual robe: a long skirt, sleeves and a chest with folds."""
    if under:
        cuirass(b, "cloth", .640, .006, paint=under, rim=0, thick=.004)
        skirt(b, .670, length, .075, "cloth", plain(under, 3, .6), open_=0, folds=.009, waves=10, fine=(300, 200), loose=.10)
    skirt(b, .678, length - .010, flare, "cloth", hem, seed=seed, open_=open_, folds=.013, waves=waves, fine=(520, 280), grow=.012, loose=.12)
    for s in "LR":
        if under:
            sleeve(b, s, -.10, 1.98, .048, .038, "cloth", plain(under, dirt=.2), loose=.004, folds=.003)
        sleeve(b, s, -.12, sleeve_end, .055, wide_sleeves, "cloth", sleeve_look, loose=.010, folds=.008, droop=droop, fine=(240, 180), grow=.010)
    fold = lambda a, z: .003 * np.sin(np.radians(a) * 24 + 20 * z) * near(z, .70, .07) + .0025 * np.sin(np.abs(a) * .16 + z * 34) * near(z, .86, .06)
    cuirass(b, "cloth", .655, .014, relief=chest_relief or fold, look=chest_look, paint=None if chest_look else colour, nu=420, nv=180, rim=0, thick=.004)


@piece
def linen_robe(b):
    linen, thread = "#675d49", "#2e271b"
    look = stitched_hem(linen, thread, .63, .020, 4, .55, 3)
    robe(b, linen, look, stitched_hem(linen, thread, .36, .016, 5, .3, 1), wide_sleeves=.062, droop=.03, waves=11, flare=.090)
    # A simple slit at the neck, tied with a string, and a small hood that lies on the back.
    for k in (1, -1):
        p, n = on_trunk(b, np.linspace(k * 1, k * 9, 14), np.linspace(.800, .905, 14), .020)
        stitches(b, p, n, .0045, paint=thread)
    p, n = on_trunk(b, np.r_[np.full(4, 4.), np.full(4, -4.)], np.tile([.835, .855, .875, .893], 2), .021)
    scatter(b, ring_form(.35, 10, 5), p, n, [0, 0, 1], .0034, "cloth", BODY, paint=thread)
    for i in range(3):
        for k in (1, -1):
            b.band_round(V([trunk(b, k * 4, .835 + .020 * i, .023), trunk(b, 0, .845 + .020 * i, .026), trunk(b, -k * 4, .855 + .020 * i, .023)]), .0015, "cloth", BODY, paint=thread)
    collar(b, .985, .872, "cloth", stitched_hem(linen, thread, .16, .014, 3, .2), wide=1.0, neck=(.074, .072), out=(.186, .124), folds=.009, waves=6, fine=(420, 110), rise=.012)
    a = np.linspace(0, 360, 90, endpoint=False)
    for z in (.690, .676):
        rope(b, np.stack(trunk(b, a, .003 * np.sin(np.radians(a) * 3) + z, .026), 1), .0075, BODY, "#a3967a", closed=True)
    b.ball(trunk(b, 6, .683, .036), (.016, .012, .017), "cloth", BODY, paint="#93866a")
    for k, long in ((3, .28), (10, .22)):
        line = [trunk(b, k * 1.0 + 3, .678, .040), trunk(b, k + 6, .620, .050), trunk(b, k + 5, .678 - long, .068)]
        rope(b, line, .0062, ["pelvis"], "#a3967a")
        tassel(b, line[-1], .045, .0085, ["pelvis"], "#a3967a", 90)


@piece
def acolytes_robe(b):
    dark_, thread = "#1f1b1c", "#7d6f58"
    look = stitched_hem(dark_, thread, .64, .034, 6, .45)
    robe(b, dark_, look, stitched_hem(dark_, thread, .36, .028, 7, .2), "#3b1115", wide_sleeves=.100, droop=.095, open_=26,
         chest_look=lambda a, z: (over(over(cover(len(a), dark_), "#3b1115", (np.abs(a) < 9 + 70 * np.maximum(z - .75, 0)).astype(float)), thread, .9 * near(np.abs(a), 12 + 70 * np.maximum(z - .75, 0), .5) * (np.sin(z * 900) > -.2)), 1 - .6 * near(np.abs(a), 9 + 70 * np.maximum(z - .75, 0), .8)))
    # A broad sash, a strip of cloth with a cross and a rope of prayer beads.
    b.surface(lambda u, v: (np.cos(u * 2 * np.pi) * .132 * width(b), np.sin(u * 2 * np.pi) * .108 + .004, .712 - .060 * v + .004 * np.sin(v * 25 + 3 * np.sin(u * 12))), 240, 60, "cloth", BODY, wrap=True, paint="#3b1115")
    stole(b, signs(("cross", "", "cross", "", "cross"), 5, "#3b1115", thread, 1.0), .070, .690, .40, .126, .045, (130, 260))
    beads = [trunk(b, a, z, g) for a, z, g in ((62, .668, .036), (52, .610, .050), (40, .560, .062), (30, .600, .056), (24, .668, .038))]
    from clay import resample
    p = resample(beads, 30)
    scatter(b, lathe([(-1, .05), (-.7, .72), (0, 1), (.7, .72), (1, .05)]), p, np.gradient(p, axis=0), [0, -1, 0], .0062, "wood", ["pelvis"], paint="#3a2416")
    from class_models import cross
    cross(b, p[15] + V([0, -.004, -.030]), .020, .0034, "iron", ["pelvis"])
    b.disc(trunk(b, 0, .682, .036), (0, -1, 0), .024, .008, "iron", BODY, spokes=4)
    collar(b, .985, .845, "cloth", stitched_hem(dark_, thread, .20, .022, 9, .2), wide=1.0, neck=(.070, .068), out=(.192, .128), folds=.007, waves=8, fine=(520, 130), rise=.014)
    b.disc((0, -.128, .905), (0, -1, .3), .017, .006, "iron", ["chest"], spokes=4)


@piece
def seers_robe(b):
    blue, silver, deep = "#39434f", "#8d9196", "#1d232c"
    hem = gold_trim(blue, .045, .64, colour_="#8d9196")
    def chest(a, z):
        x = np.abs(a)
        e = 15 + 95 * np.maximum(z - .74, 0)
        k = near(x, e + 1.5, .6) + near(x, e + 5, .5)
        return over(over(cover(len(a), blue), deep, (x < e).astype(float)), silver, np.clip(k, 0, 1)), 1 - .6 * near(x, e, .9)
    robe(b, blue, hem, gold_trim(blue, .030, .36, edges=False, dirt=.2, colour_=silver), deep, wide_sleeves=.105, droop=.10, open_=44, waves=8, chest_look=chest)
    stole(b, signs(("eye", "moon", "star"), 6, deep, silver), .078, .690, .555)
    # A sash with a stone, and small glass bottles.
    b.surface(lambda u, v: (np.cos(u * 2 * np.pi) * .132 * width(b), np.sin(u * 2 * np.pi) * .108 + .004, .712 - .056 * v + .005 * np.sin(v * 16 + 2 * np.sin(u * 19))), 240, 60, "cloth", BODY, wrap=True, paint="#262d38")
    b.disc(trunk(b, 0, .683, .036), (0, -1, 0), .029, .009, "silver", BODY, spokes=0)
    b.ball(trunk(b, 0, .683, .047), (.015, .009, .015), "gem", BODY, paint="#4c6a86")
    for a in (44, 58):
        p = V(trunk(b, a, .640, .040))
        scatter(b, lathe([(-1, .05), (-.95, .7), (-.4, 1), (.1, .8), (.4, .35), (.8, .32), (.85, .45), (1, .4), (1.02, .05)], 14), [p], [0, 0, 1], [0, 1, 0], (.012, .012, .022), "gem", ["pelvis"], paint=("#3f5a4a", "#6a4a2c")[a > 50])
        ring(b, p + [0, 0, .010], .0055, .0055, .005, .002, "silver", ["pelvis"], count=20)
    collar(b, .975, .850, "cloth", gold_trim(blue, .026, .19, edges=False, dirt=.1, colour_=silver, repeat=46), wide=1.03, neck=(.070, .068), out=(.198, .132), folds=.006, waves=9, fine=(560, 140))
    shell(b, lambda u, v: trunk(b, 24 + 312 * u, 1.035 - .085 * v, .022 - .028 * v), 220, 40, "cloth", ["neck", "chest"], axis, .005, edge=silver, paint=deep, rim=.002)
    chain(b, [(.080, -.108, .905), (.040, -.135, .855), (0, -.142, .830), (-.040, -.135, .855), (-.080, -.108, .905)], .0056, "silver", ["chest"], 23)
    b.disc((0, -.146, .812), (0, -1, 0), .022, .006, "silver", ["chest"], spokes=0)
    b.ball((0, -.153, .812), (.012, .007, .012), "gem", ["chest"], paint="#4c6a86")


@piece
def bone_vestment(b):
    black, torn = "#161416", ragged(11, .22, 14)
    look = plain(black, 4, .6)
    skirt(b, .670, .055, .075, "cloth", plain("#231a1a", 3, .6), folds=.009, waves=10, fine=(300, 200), loose=.10)
    skirt(b, .678, .040, .105, "cloth", look, seed=8, open_=36, folds=.014, waves=8, fine=(520, 280), grow=.012, loose=.12, hem=torn)
    for s in "LR":
        sleeve(b, s, -.10, 1.98, .048, .038, "cloth", plain("#231a1a", dirt=.2), loose=.004, folds=.003)
        sleeve(b, s, -.12, 1.80, .055, .095, "cloth", plain(black, 6, .4), loose=.010, folds=.008, droop=.09, fine=(240, 180), grow=.010, hem=ragged(5, .25, 9))
    cuirass(b, "cloth", .655, .012, relief=lambda a, z: .003 * np.sin(np.radians(a) * 24 + 20 * z), paint=black, nu=320, nv=140, rim=0, thick=.004)
    # The ribs: from the backbone around the sides to the breastbone.
    for i in range(7):
        z = .885 - .027 * i
        end = 8 + 1.2 * max(i - 3, 0) ** 2.2
        for k in (1, -1):
            t = np.linspace(0, 1, 40)
            a = k * (end + (172 - end) * t)
            q = np.stack(trunk(b, a, z - .034 * np.sin(np.pi * t ** .8) * (1 - .4 * t) + .020 * t, .026 + .004 * np.sin(np.pi * t)), 1)
            r = .0062 * (.70 + .5 * np.sin(np.pi * np.minimum(t * 1.4 + .12, 1)))
            b.band_round(q, r, "bone", BODY, sides=10, tone=np.repeat(1.0 - .25 * t + .06 * np.sin(t * 40 + i), 10) * b.r.uniform(.85, 1.1))
    z = np.linspace(.900, .775, 12)
    b.band_round(np.stack(trunk(b, 0 * z, z, .029), 1), .0085 * (1 + .25 * np.sin(np.arange(12) * 2.1)), "bone", BODY, sides=10)
    for k in (1, -1):                                     # collar bones
        q = np.stack(trunk(b, k * np.linspace(6, 58, 16), .905 + .022 * np.linspace(0, 1, 16) ** .8, .024), 1)
        b.band_round(q, .0068 * (1 + .35 * near(np.linspace(0, 1, 16), 0, .15) + .35 * near(np.linspace(0, 1, 16), 1, .15)), "bone", ["chest"], sides=10)
    p, n = on_trunk(b, np.tile([14, -14, 40, -40], 5), np.repeat(.868 - .030 * np.arange(5), 4), .034)
    stitches(b, p[:2] * 1, n[:2], .0045, paint="#7d6f58")
    # A girdle of bones with a skull, and small bones on strings.
    belt(b, .672, .132, .108, .034, .007, "darkleather", buckle=None)
    a = np.r_[np.arange(24, 170, 9), -np.arange(24, 170, 9)]
    q, n = on_trunk(b, a, np.full(len(a), .656), .036)
    scatter(b, BONE, q, [0, 0, 1], n, (.0050, .0050, .034), "bone", BODY)
    skull(b, V(trunk(b, 0, .678, .040)), .062, BODY)
    for a, z, long in ((18, .640, .06), (30, .645, .09), (-20, .640, .08), (-33, .645, .055)):
        c = V(trunk(b, a, z, .040))
        d = V(trunk(b, a, z - long, .052))
        b.band_round(V([c, (c + d) / 2, d]), .0014, "cloth", ["pelvis"], paint="#6d6048")
        bone_between(b, d, d + V([0, -.004, -.045]), .0042, ["pelvis"])
        b.disc(d + [0, 0, .010], (0, -1, 0), .006, .003, "bone", ["pelvis"])
    collar(b, .970, .880, "cloth", plain(black, 5, .3), wide=1.0, neck=(.072, .070), out=(.186, .118), folds=.008, waves=9, fine=(420, 100), hem=ragged(8, .3, 16))
    a = np.linspace(28, 332, 25)
    q = np.stack(trunk(b, a, np.full(25, .945), .010), 1)
    out = np.stack([np.sin(np.radians(a)), -np.cos(np.radians(a)), 0 * a], 1)
    scatter(b, CLAW, q, out * .35 + [0, 0, 1], -out, np.stack([np.full(25, .0062), np.full(25, .0062), .055 + .035 * near(a, 180, 80)], 1), "bone", ["neck", "chest"])


# ================================================================ medium

@piece
def studded_jerkin(b):
    hide, trim = "#3b291b", "#2a1d14"
    shirt_sleeves(b, "#4a4234", .92)
    fan(b, (180, 128, -128, 78, -78, 28, -28), .680, .520, "leather", hide, 50, .017, .026)
    for a in (180, 128, -128, 78, -78, 28, -28):
        for z in (.635, .600, .565, .540):
            v = (.68 - z) / .16
            p, n = on_trunk(b, a + V([-13, 0, 13]), z, .029 + .026 * v)
            rivets(b, p, n, .0058, "iron", ["pelvis", "thighL", "thighR"])
    seam = lambda a, z: .0035 * near(np.abs(a), 7, 3) + .0025 * near(np.abs(a), 64, 1.6) * (z < .84)
    cuirass(b, "leather", .664, .015, relief=seam, look=lambda a, z: (over(cover(len(a), hide), trim, (np.abs(a) < 7).astype(float)), 1), nu=360, nv=150, rim=.003)
    # Rows of iron studs.
    p, n, i = [], [], 0
    for z in np.arange(.700, .905, .0262):
        a = np.r_[np.arange(14 + 5 * (i % 2), 176, 10.5), -np.arange(14 + 5 * (i % 2), 176, 10.5)]
        a = a[z < neckline(a) - .012]
        q, m = on_trunk(b, a, z, .0225)
        p.append(q); n.append(m); i += 1
    rivets(b, np.concatenate(p), np.concatenate(n), .0062, "iron")
    for z in np.linspace(.710, .880, 5):
        strap(b, np.stack(trunk(b, np.linspace(-11, 11, 7), np.full(7, z), .023), 1), .013, .5, "darkleather", size=.009)
    for s in "LR":
        k = SIDES[s]
        pauldron(b, s, "leather", 2, .055, .30, first=-.048, paint=hide, rim=.0025, nu=110, nv=40, thick=.008)
        sh = b.j["shoulder" + s]
        way = unit(b.j["elbow" + s] - sh)
        a = np.radians(np.linspace(-84, 84, 9))
        for t, r in ((-.004, .060), (.020, .064), (.046, .0635)):
            q = sh + way * t + np.stack([k * np.cos(a) * r + k * .004, -np.sin(a) * r * 1.04, 0 * a + .006], 1)
            rivets(b, q, q - sh, .0055, "iron", ["uarm" + s, "chest"])
    shell(b, lambda u, v: trunk(b, 13 + 334 * u, .985 - .050 * v, -.006 + .030 * v), 140, 24, "leather", ["neck", "chest"], axis, .006, rim=.002, paint=trim)
    belt(b, .672, .133, .109, .034, .009, "darkleather", buckle="iron", size=.023, spokes=0)
    p, n = on_trunk(b, np.r_[np.arange(20, 172, 12), -np.arange(20, 172, 12)], .672, .035)
    rivets(b, p, n, .0050, "steel")


@piece
def chain_shirt(b):
    low = .44 if hasattr(b, "fit") else .36              # worn it ends higher than in its picture, or it looks like a dress
    spread_mail(b, low, 1.05, .0068, lambda u: 1 - .035 * np.abs(((u * 20) % 1) - .5) * 2, .008)
    # A mail collar on leather, laced at the throat, and a plain belt with a hanging end.
    def neck_(u, v):
        a = u * 360 - 180
        z = .985 - .075 * v
        return trunk(b, a, z, -.004 + .034 * v)
    mail(b, neck_, axis, .0056, ["neck", "chest"])
    arc(b, "leather", .996, .978, -180, 180, -.012, .004, bones=["neck", "chest"], nu=140, nv=12, rim=.002, thick=.007, paint="#33241a")
    for s in "LR":
        c = along(b, s, "arm", 1.03)
        ring(b, c, .046, .048, .018, .005, "leather", ["uarm" + s, "farm" + s], axis=b.j["shoulder" + s] - b.j["elbow" + s], count=50, paint="#33241a")
    belt(b, .672, .130, .106, .036, .008, "leather", buckle=None, paint="#38261a")
    strap(b, np.stack(trunk(b, np.linspace(-30, 30, 9), np.full(9, .672), .031), 1), .032, .5, "leather", size=.018)
    q = [trunk(b, a, z, g) for a, z, g in ((16, .672, .036), (20, .640, .044), (21, .560, .040), (22, .500, .042))]
    b.band(q, .028, .005, "leather", ["pelvis"], count=50, paint="#38261a")
    rivets(b, [V(trunk(b, 21.5, z, .048)) for z in (.60, .575, .55, .515)], [0, -1, 0], .0036, "iron", ["pelvis"])
    p, n = on_trunk(b, np.r_[np.arange(36, 172, 17), -np.arange(36, 172, 17)], .672, .032)
    rivets(b, p, n, .0040, "iron")
    # A split rider's hem of darker rings.
    for k in (1, -1):
        strap(b, [trunk(b, k * a, z, .020) for a, z in ((60, .905), (40, .860), (20, .800), (0, .742))], .018, .25, "leather", size=.012)
    b.disc(trunk(b, 0, .748, .024), (0, -1, 0), .024, .008, "iron", BODY, spokes=4)


@piece
def bone_harness(b):
    hide, dark_ = "#3a2c20", "#241b14"
    shirt_sleeves(b, "#33291f", .80, mat="leather")
    fan(b, (180, 120, -120, 66, -66), .680, .500, "leather", hide, 60, .016, .034, low=lambda u: .030 * ripple(u, 7, 5, 3, 11))
    cuirass(b, "leather", .662, .012, relief=lambda a, z: .003 * ripple(a / 360 % 1, 3, 6, 3, 14), paint=hide, nu=300, nv=130, rim=.002)
    # Heavy beast ribs that close in front, tied to a leather spine.
    for i in range(6):
        z = .872 - .032 * i
        for k in (1, -1):
            t = np.linspace(0, 1, 44)
            a = k * (4 + 128 * t)
            q = np.stack(trunk(b, a, z - .020 * (1 - t) ** 2 + .026 * t, .026 + .010 * np.sin(np.pi * t ** .7)), 1)
            r = .0115 * (1 - .15 * i / 5) * (.18 + .95 * np.minimum(t * 2.4, 1) ** .7) * (1 - .25 * t)
            b.band_round(q, r, "bone", BODY, sides=12, tone=np.repeat(1.05 - .35 * t + .07 * np.sin(t * 55 + 2 * i), 12) * b.r.uniform(.85, 1.1), paint="#776a50")
            for g in (.28, .58):
                j = int(43 * g)
                c, way = q[j], unit(q[j + 1] - q[j - 1])
                for e in (-.0035, 0, .0035):
                    ring(b, c + way * e, r[j] + .0015, r[j] + .0015, .0032, .0018, "leather", BODY, axis=way, count=16, paint=dark_)
    for k in (1, -1):
        for a in (38, 78):
            line = [trunk(b, k * a, z, .022) for z in (.925 if a < 60 else .815, .85 if a < 60 else .79, .76, .695)]
            b.band(line, .020, .005, "leather", BODY, count=60, paint=dark_)
    line = [trunk(b, 0, z, .022) for z in (.890, .82, .75, .690)]
    b.band(line, .026, .006, "leather", BODY, count=60, paint=dark_)
    skull(b, V(trunk(b, 0, .905, .030)), .075, ["chest"], "beast", (62, 0, 0), paint="#8a7c60")
    # Hide with fur on one side, tusks on the other shoulder.
    fur_collar(b, ("#40332a", "#6e5c49"), .970, .885, (.180, .116), 4200, .034)
    for s in "LR":
        k = SIDES[s]
        sh = b.j["shoulder" + s]
        q = [sh + V([k * x, y, z]) for x, y, z in ((.012, -.045, .040), (.040, -.018, .044), (.044, .020, .044))]
        scatter(b, CLAW, q, [k * .75, 0, .75], [0, 0, 1], [(.012, .012, .075), (.013, .013, .090), (.012, .012, .075)], "bone", ["uarm" + s, "chest"], paint="#8a7c60")
        for c in q:
            b.ball(c, .0135, "leather", ["uarm" + s, "chest"], paint=dark_, n=10)
    belt(b, .668, .133, .110, .036, .009, "leather", buckle=None, paint=dark_)
    a = np.r_[np.arange(8, 100, 9.5), -np.arange(8, 100, 9.5)]
    p, n = on_trunk(b, a, np.full(len(a), .652), .035)
    scatter(b, CLAW, p, n * .12 + [0, 0, -1], n, np.stack([np.full(len(a), .0058), np.full(len(a), .0058), b.r.uniform(.030, .046, len(a))], 1), "bone", BODY, paint="#8a7c60")
    bone_between(b, trunk(b, -20, .674, .046), trunk(b, 20, .674, .046), .0085, BODY, paint="#8a7c60")


@piece
def wardens_brigandine(b):
    dark_, cloth = "#1c2226", "#22292a"
    spread_mail(b, .56, .92, .0062, lambda u: 1 - .10 * np.abs(((u * 12) % 1) - .5) * 2)
    fan(b, (180, 126, -126, 76, -76, 28, -28), .690, .530, "cloth", cloth, 48, .018, .030, stitched="#6f6a5a",
        relief=lambda u, v: .0045 * np.minimum(1, 3 * np.abs(np.sin(v * np.pi * 3))) + .002 * near(v, .97, .02))
    for a in (180, 126, -126, 76, -76, 28, -28):
        for i in range(3):
            v = (i + .22) / 3
            p, n = on_trunk(b, a + V([-15, -9, 9, 15, 0]), .69 - .16 * v, .030 + .030 * v)
            rivets(b, p, n, .0036, "gold", ["pelvis", "thighL", "thighR"])
    # Plates show as ridges under the cloth. Each has three rivets.
    rows, wide = 7, 24.
    def plates(a, z):
        r = (z - .682) / .032
        s = a / wide + .5 * (np.floor(r) % 2)
        return .0055 * np.minimum(1, 5 * np.minimum(r % 1, 1 - r % 1)) * np.minimum(1, 9 * np.minimum(s % 1, 1 - s % 1)) * (np.abs(a) > 7) * (z < neckline(a) - .010)
    def look(a, z):
        x = np.abs(a)
        return over(cover(len(a), cloth), "#3c1417", .0 * x), 1 - .55 * near(x, 7, .8) + .1 * ripple(a / 360 % 1, 4, 6, 5, 30)
    cuirass(b, "cloth", .672, .016, relief=plates, look=look, nu=520, nv=230, rim=.003, thick=.008)
    p, n = [], []
    for i in range(rows):
        z = .682 + .032 * i + .024
        for c in np.arange(-180, 180, wide):
            c = c + wide / 2 * (1 - i % 2)
            a = c + V([-5.5, 0, 5.5])
            a = a[(np.abs((a + 180) % 360 - 180) > 10) & (z < neckline(a) - .014)]
            if len(a):
                q, m = on_trunk(b, a, z, .0285)
                p.append(q); n.append(m)
    rivets(b, np.concatenate(p), np.concatenate(n), .0036, "gold")
    for z in np.linspace(.712, .885, 5):
        strap(b, np.stack(trunk(b, np.linspace(-13, 13, 8), np.full(8, z), .026), 1), .014, .5, "leather", size=.010)
    # Layered steel leaves on the shoulders, with a wing engraved on each.
    for s in "LR":
        pauldron(b, s, "steel", 4, .058, .38, first=-.050, point=.016, rim=.002, nu=150, nv=40,
                 relief=lambda u, v, i: .0022 * scroll(u * 12, np.clip((v - .66) / .22, -1, 1)) * (v > .44) + .004 * near(u, .5, .03) * (v < .44))
    arc(b, "steel", .985, .935, -165, 165, -.006, -.008, bones=["neck", "chest"], nu=160, nv=26, rim=.0025, relief=lambda u, v: .0018 * scroll(u * 20, np.clip((v - .45) / .30, -1, 1)))
    belt(b, .678, .134, .110, .030, .008, "darkleather", buckle="steel", size=.022, spokes=8)
    p, n = on_trunk(b, np.r_[np.arange(20, 100, 13), -np.arange(20, 100, 13)], .678, .034)
    rivets(b, p, n, .0045, "gold")


# ================================================================ heavy

@piece
def iron_breastplate(b):
    padding(b, "#4a3d2b", .50)
    def relief(a, z):
        x = np.abs(a)
        dents = -.004 * near(a, 33, 6) * near(z, .80, .014) - .004 * near(a, -22, 8) * near(z, .745, .010) - .003 * near(a, -48, 5) * near(z, .86, .010)
        return .012 * near(a, 0, 14) * ramp(z, .69, .80) + .004 * near(z, neckline(a) - .012, .004) + .004 * near(z, .700, .004) + dents + .0008 * ripple(a / 360 % 1, 5, 7, 5, 30) * ripple(z * 3 % 1, 8, 5)
    cuirass(b, "iron", lambda a: .672 - .014 * near(a, 0, 40), .016, relief=relief, paint=IRON, nu=420, nv=180, rim=.0035, thick=.008)
    p, n = on_trunk(b, np.r_[np.arange(-64, 65, 16), np.arange(116, 245, 16)], .688, .031)
    rivets(b, p, n, .0050)
    a = np.r_[np.arange(-48, 49, 12)]
    p, n = on_trunk(b, a, neckline(a) - .024, .028)
    rivets(b, p, n, .0040)
    for s in "LR":
        k = SIDES[s]
        for z in (.715, .765):
            strap(b, np.stack(trunk(b, np.linspace(k * 70, k * 112, 8), np.full(8, z), .025), 1), .018, .35, size=.012)
        strap(b, [trunk(b, k * 42, .895, .026), trunk(b, k * 50, .945, .024), trunk(b, k * 90, .955, -.018), trunk(b, k * 128, .940, .022)], .024, .16, bones=["chest"], size=.014)
        wrapped(b, s, "arm", "cloth", -.06, .30, (.056, .054), paint="#4a3d2b", relief=lambda u, v: .005 * np.abs(np.sin(u * 28)) ** .5, thick=.008, nu=120)
    for i, z in enumerate((.630, .575)):
        rope(b, np.stack(trunk(b, np.linspace(0, 360, 60, endpoint=False), np.full(60, z - .05), .024 + .008 * i), 1), .003, ["pelvis"], "#6b5a40", closed=True) if i else None
    belt(b, .668, .131, .107, .030, .008, "leather", buckle="iron", size=.021, spokes=0)
    b.band([trunk(b, a, z, g) for a, z, g in ((14, .666, .034), (18, .630, .034), (19, .560, .032))], .024, .005, "leather", ["pelvis"], count=40)


@piece
def soldiers_plate(b):
    padding(b, "#33302c", .50, quilt=30)
    spread_mail(b, .53, .90, .0064)
    def relief(a, z):
        x = np.abs(a)
        bands = .0045 * near(z, .735, .0035) + .0045 * near(z, .765, .0035)
        return .015 * near(a, 0, 9) * ramp(z, .69, .78) + bands + .004 * near(z, neckline(a) - .014, .0035) - .003 * near(a, 28, 5) * near(z, .83, .012)
    cuirass(b, "steel", .688, .017, relief=relief, nu=460, nv=200, rim=.003, tone=.8)
    for i in reversed(range(6)):                          # the skirt of bands
        z0, z1, g = .704 - .029 * i, .668 - .031 * i, .017 + .0045 * i
        arc(b, "steel", z0, z1, -180, 180, g, .005, nu=260, nv=18, bones=["pelvis", "spine"], tone=.85, rim=.0022, thick=.0055, relief=lambda u, v: .0028 * near(v, .5, .10))
        a = V([0, 38, -38, 76, -76, 120, -120, 180])
        p, n = on_trunk(b, a, z1 + .010, g + .012)
        rivets(b, p, n, .0040, "gold")
    for k in (1, -1):                                     # leathers that hold the bands
        for a in (20, 57):
            q = [trunk(b, k * a, z, g) for z, g in ((.700, .028), (.62, .040), (.540, .056))]
            b.band(q, .013, .004, "leather", ["pelvis", "spine"], count=50)
            rivets(b, [trunk(b, k * a, .690 - .031 * i, .032 + .0053 * i) for i in range(6)], q[0] * V([1, 1, 0]), .0034, "steel", ["pelvis", "spine"])
        for z in (.725, .785):
            strap(b, np.stack(trunk(b, np.linspace(k * 74, k * 114, 8), np.full(8, z), .025), 1), .015, .3)
        strap(b, [trunk(b, k * 44, .905, .028), trunk(b, k * 52, .945, .024), trunk(b, k * 90, .952, -.018), trunk(b, k * 126, .940, .022)], .018, .18, bones=["chest"])
    for s in "LR":
        pauldron(b, s, "steel", 3, .060, .36, first=-.050, tone=.85, rim=.0025, nu=130, nv=36, relief=lambda u, v, i: .0028 * near(v, .82, .05))
        k = SIDES[s]
        sh = b.j["shoulder" + s]
        a = np.radians(V([-70, -35, 0, 35, 70]))
        q = sh + unit(b.j["elbow" + s] - sh) * .012 + np.stack([k * np.cos(a) * .0665 + k * .004, -np.sin(a) * .069, 0 * a + .008], 1)
        rivets(b, q, q - sh, .0042, "gold", ["uarm" + s, "chest"])
    arc(b, "steel", .978, .930, -168, 168, -.006, -.006, bones=["neck", "chest"], nu=160, nv=24, rim=.003, tone=.85)
    b.disc(trunk(b, 0, .845, .034), (0, -1, .15), .026, .006, "gold", ["chest"], spokes=6)


@piece
def gothic_plate(b):
    spread_mail(b, .55, .90, .0062, lambda u: 1 - .10 * np.abs(((u * 12) % 1) - .5) * 2)
    def rays(a, z, count, low, fan_):
        return .0050 * np.abs(np.cos(np.radians(a) * count / (1 + fan_ * ramp(z, low, .90)))) ** 5
    def relief(a, z):
        x = np.abs(a)
        up = rays(a, z, 13, .70, .9) * ramp(z, .72, .77) * (1 - ramp(z, .865 - .0004 * x, .885 - .0004 * x))
        e, on = border(a, z, neckline(a) - .003, .015, .12)
        return up * (~on) + .0028 * e * on + .016 * near(a, 0, 6) * ramp(z, .70, .80) * (~on)
    cuirass(b, "steel", lambda a: .690 - .030 * near(a, 0, 30) - .02 * near(np.abs(a), 180, 26), .017, .018, relief, nu=560, nv=240, rim=.003)
    # A second plate rises to a point over the belly, cut like a leaf.
    def belly(u, v):
        a = -66 + 132 * u
        top = .705 + .125 * near(u, .5, .10) + .040 * near(u, .5, .30)
        return trunk(b, a, top + (.668 - .022 * near(u, .5, .16) - top) * v, .027, .018)
    shell(b, belly, 300, 90, "steel", BODY, axis, .006, rim=.003, relief=lambda u, v: .0045 * np.abs(np.cos((u - .5) * 30 * (1 - .35 * v))) ** 5 * ramp(v, .06, .16) + .010 * near(u, .5, .025), edge=None)
    for i in range(5):
        rivets(b, [trunk(b, k * (54 - 0 * i), .690, .040) for k in (1, -1)], [[1, -1, 0], [-1, -1, 0]], .0042, "gold") if i == 0 else None
    for s in "LR":
        k = SIDES[s]
        pauldron(b, s, "steel", 4, .060, .44, first=-.052, point=.024, rim=.0022, nu=190, nv=44, relief=lambda u, v, i: .0042 * np.abs(np.cos((u - .5) * 34)) ** 5 * ramp(v, .12, .3) * (1 - ramp(v, .85, .95)))
        j = b.j["shoulder" + s]
        b.disc(j + V([-k * .034, -.080, -.040]), (-k * .15, -1, .1), .032, .010, "steel", ["chest", "uarm" + s], spokes=12)
        for i in reversed(range(4)):
            arc(b, "steel", .672 - .034 * i, .634 - .034 * i, *sorted((k * 6, k * 106)), .024 + .006 * i, .012, nu=190, nv=34, rim=.0022, thick=.005, low=lambda u: -.026 * near(u, .5, .20),
                relief=lambda u, v: .0042 * np.abs(np.cos((u - .5) * 26)) ** 5 * ramp(v, .1, .3) * (1 - ramp(v, .85, .95)))
        for z in (.735, .785):
            strap(b, np.stack(trunk(b, np.linspace(k * 76, k * 114, 8), np.full(8, z), .023), 1), .014, .3)
    arc(b, "steel", 1.000, .930, -160, 160, .004, -.018, bones=["neck", "chest"], nu=200, nv=40, rim=.003, low=lambda u: -.022 * near(u, .5, .08) * 0, relief=lambda u, v: .003 * np.abs(np.cos(u * 60)) ** 5 * ramp(v, .2, .4))
    strap(b, np.stack(trunk(b, np.linspace(-100, 100, 24), np.full(24, .668), .034), 1), .018, .5, "darkleather", size=.014)


@piece
def dreadplate(b):
    spread_mail(b, .50, .95, .0070, lambda u: 1 - .16 * np.abs(((u * 11) % 1) - .5) * 2, paint="#1a191a")
    worn = lambda a, z: (cover(len(a), BLACK), 1.0)
    def relief(a, z):
        x = np.abs(a)
        belly = sum(.007 * near(z, .705 + .030 * i + .0002 * x, .0035) for i in range(3)) * (x < 62)
        chest = .013 * near(x, 42, 15) * ramp(z, .775, .80) * (1 - ramp(z, .86, .90))
        return belly + chest + .006 * near(z, neckline(a) - .014, .004) - .002 * (np.abs((x * 1.7 + z * 260) % 37 - 18) < .5) * (z > .78)
    cuirass(b, "iron", lambda a: .672 - .024 * near(a, 0, 30), .024, .004, relief, worn, nu=480, nv=210, thick=.010, rim=.006)
    skull(b, V(trunk(b, 0, .828, .030)), .120, ["chest"], tone=.95)
    for k in (1, -1):                                     # spikes like ribs beside the skull
        for i in range(3):
            c = V(trunk(b, k * (32 + 4 * i), .858 - .030 * i, .034))
            scatter(b, CLAW, [c], [k, -.35, .35 - .25 * i], [0, -.4, 1], (.0075, .0075, .062 - .008 * i), "iron", ["chest"], paint="#2b292b")
        for z in (.715, .765):
            strap(b, np.stack(trunk(b, np.linspace(k * 74, k * 114, 8), np.full(8, z), .034), 1), .018, .3, "darkleather")
    for s in "LR":
        k = SIDES[s]
        pauldron(b, s, "iron", 4, .074, .50, first=-.056, paint=BLACK, thick=.010, rim=.0045, point=.014, nu=170, nv=42, relief=lambda u, v, i: .003 * near(v, .55, .06))
        sh = b.j["shoulder" + s]
        way = unit(b.j["elbow" + s] - sh)
        for t, r, long in ((-.030, .040, .070), (.004, .070, .060), (.044, .074, .046)):
            for a in np.radians([-46, 0, 46] if t > -.02 else [-50, 50]):
                q = sh + way * t + V([k * math.cos(a) * r, -math.sin(a) * r * 1.04, .012])
                scatter(b, SPIKE, [q], unit(q - sh) + [0, 0, .75], [0, 1, 0], (.0095, .0095, long), "iron", ["uarm" + s, "chest"])
        for i in reversed(range(4)):
            arc(b, "iron", .664 - .036 * i, .618 - .037 * i, *sorted((k * 9, k * 150)), .034 + .007 * i, .012, nu=200, nv=30, paint=BLACK, thick=.009, rim=.004, low=lambda u: -.018 * np.abs(np.sin(u * np.pi * 4)) ** .7)
            p, n = on_trunk(b, k * V([22, 58, 94, 130]), .636 - .037 * i, .052 + .009 * i)
            rivets(b, p, n, .0048, "iron", ["pelvis", "spine"])
    arc(b, "iron", 1.004, .925, -165, 165, .010, -.026, bones=["neck", "chest"], nu=180, nv=34, paint=BLACK, rim=.005, thick=.009)
    tabard(b, "#2a0b0d", None, .660, .33, .100, 7, back=False)
    belt(b, .676, .143, .119, .032, .010, "darkleather", buckle=None)
    chain(b, [trunk(b, a, z, .052) for a, z in ((-62, .672), (-40, .640), (-14, .664), (14, .664), (40, .640), (62, .672))], .0085, "iron", ["pelvis", "spine"], 25)
    b.disc(trunk(b, 0, .672, .046), (0, -1, 0), .028, .010, "iron", ["pelvis", "spine"], spokes=6)


# ================================================================ unique

def crossed_hammers(b, at_, facing, size, paint, bones=("chest",)):
    """The smith's sign: two hammers across each other."""
    z = unit(facing)
    x = unit(np.cross([0, 0, 1.0], z))
    y = np.cross(z, x)
    for k in (1, -1):
        way = unit(x * k * .8 + y)
        side = np.cross(z, way)
        foot, top = at_ - way * size * .62 + z * .002 * k, at_ + way * size * .50 + z * .002 * k
        b.band([foot, (foot + top) / 2, top], size * .28, .004, "gold", list(bones), out=at_ - z, count=24, paint=paint)
        b.band([top - side * size * .42, top, top + side * size * .42], size * .44, .005, "gold", list(bones), out=at_ - z, count=24, paint=paint)


@piece
def blacksmiths_pride(b):
    """Nicklas's own armour, after WB's artwork in tools/art: black steel edged with bronze, his N over an anvil, and torn red cloth.
    Broad above and narrow at the waist: the plates get smaller down the arm, lie close at the hips and leave room for a skirt."""
    black, bronze, red, dark, bright = "#46484e", "#94703f", "#511619", "#2b1618", "#d0a662"

    def trim(down, across, above=0, dull=0):
        """A bronze border below and at the sides of a plate, as shares of its height and width: how to raise it and how to paint it.
        dull is how much of the plate from above isn't worn bright, because it lies under another."""
        on = lambda u, v: 1 - ramp(np.minimum(np.minimum((1 - v) / down, v / above if above else 9), np.minimum(u, 1 - u) / across if across else 9), .8, 1.1)
        return dict(relief=lambda u, v: .0035 * on(u, v),
                    look=lambda u, v: (over(cover(len(u), black), bronze, on(u, v)), (1 + .15 * on(u, v)) * (1 - .45 * ramp(1 - v / dull, 0, .6) if dull else 1)))

    for s in "LR":
        k, j = SIDES[s], b.j["shoulder" + s]
        way = unit(b.j["elbow" + s] - j)
        # Torn red sleeves under the shoulder plates.
        wrapped(b, s, "arm", "cloth", -.08, .60, (.045, .045), paint=red, nu=90, nv=40, low=lambda u: .14 * np.abs(np.sin(u * 19)) * np.abs(np.sin(u * 7 + 1)),
                relief=lambda u, v: .004 * np.sin(u * 40 + 2 * np.sin(v * 5)))
        # A dome over the shoulder and two smaller plates down the arm: where each begins and ends, and how far it stands out there.
        for i, (t0, t1, r0, r1) in reversed(list(enumerate(((-.046, .024, .069, .073), (.008, .062, .063, .067), (.046, .100, .054, .058))))):
            def plate(u, v, k=k, j=j, way=way, i=i, t0=t0, t1=t1, r0=r0, r1=r1):
                a = np.radians(-118 + 236 * u)
                r = (r0 + (r1 - r0) * v) * (1 if i else np.sqrt(np.clip(1 - (1 - np.minimum(v / .8, 1)) ** 2, .02, 1)))
                c = j + way * (t0 + (t1 - t0) * v)[..., None]
                return c[..., 0] + k * (np.cos(a) * r + .004 - (0 if i else .026 * (1 - v) ** 1.5)), c[..., 1] - np.sin(a) * r * 1.03, c[..., 2] + .010 * (1 - v) - .012 * v * np.cos(a)
            shell(b, plate, 120, 50 if i == 0 else 30, "blacksteel", ["uarm" + s, "chest"], j - V([k * .02, 0, .03]), .007, soft=.014, **trim(.11 if i == 0 else .15, .025, dull=.14 if i == 0 else 0))
        # A round plate with the hammers in front of each shoulder, and one behind.
        for front in (-1, 1):
            c, out = j + V([-k * .018, front * (.098 if front < 0 else .080), -.008]), unit((k * .10, front, .25))
            b.disc(c, out, .036, .008, "gold", ["chest"], paint=bronze)
            b.disc(c + out * .005, out, .028, .004, "iron", ["chest"], paint="#26262a")
            crossed_hammers(b, c + out * .011, out, .024, bright)

    def seams(a, z):
        """How close a place is to the bronze strips on the breastplate. They run from the arms down to the middle of the belt."""
        x = np.abs(a)
        arch = .762 + .012 * near(a, 0, 9) - .010 * near(x, 38, 12)
        on = np.maximum(near(z, arch, .0045), near(z, neckline(a) - .005, .0050) * (x > 50) * (x < 130))
        for side in (x, 180 - x):
            on = np.maximum(on, near(side, 36 + (z - .758) * 330, 3.0) * (z > .758) * (z < .835))
            on = np.maximum(on, near(side, 36 + (z - .758) * 380, 3.0) * (z < .758))
        return np.maximum(on, near(x, 180, 2.0) * (z > .75))

    def relief(a, z):
        return .0036 * (seams(a, z) > .4) + .012 * near(a, 0, 10) * ramp(z, .70, .75) * ramp(.80 - z, 0, .05) + .006 * near(z, .80, .05) * near(a, 0, 50)

    def look(a, z):
        on = ramp(seams(a, z), .30, .55)
        return over(cover(len(a), black), bronze, on), 1 + .25 * on
    arc(b, "darkleather", .745, .630, -180, 180, .002, 0, nu=120, nv=20)
    cuirass(b, "blacksteel", lambda a: .712 - .020 * near(a, 0, 26), .018, relief=relief, look=look, nu=420, nv=180, rim=.002, thick=.007, top=dict(strap=.936, back=.920))
    # N over an anvil, a little larger than on the artwork so that they can be told at the size of the game.
    on = lambda a, z: trunk(b, a, z, .034 + .006 * near(z, .80, .05))
    for line, wide in (([(-9.5, .890), (-9.5, .862), (-9.5, .834)], .0125), ([(-9.5, .888), (0, .862), (9.5, .836)], .0135), ([(9.5, .890), (9.5, .862), (9.5, .834)], .0125),
                       ([(-15, .820), (0, .820), (17, .820)], .0135), ([(0, .818), (0, .806), (0, .790)], .027), ([(-10, .787), (0, .787), (10, .787)], .0115)):
        b.band([on(a, z) for a, z in line], wide * 1.15, .007, "gold", ["chest"], count=30, paint=bright)
    for k in (1, -1):
        a = V([24, 50, 24, 52, 62])
        p, n = on_trunk(b, k * a, V([.722, .722, .750, .750, .80]), .030)
        rivets(b, p, n, .0040, "gold")
    # The collar of steel and the scarf in it.
    arc(b, "blacksteel", .964, .930, -180, 180, .006, .022, bones=["neck", "chest"], nu=170, nv=50, low=lambda u: -.032 * np.maximum(1 - np.abs(u - .5) / .15, 0), **trim(.14, 0, .14))
    for z, rx, ry, thick in ((.944, .074, .066, .019), (.964, .065, .059, .016)):
        b.surface(lambda u, v, z=z, rx=rx, ry=ry, thick=thick: (
            np.cos(u * 2 * np.pi) * (rx + thick * np.cos(v * 2 * np.pi) + .003 * np.sin(u * 44 + v * 5)),
            np.sin(u * 2 * np.pi) * (ry + thick * np.cos(v * 2 * np.pi) + .003 * np.sin(u * 44 + v * 5)) + .006 - .004 * np.sin(u * 2 * np.pi),
            z + thick * np.sin(v * 2 * np.pi) - .010 * np.maximum(-np.sin(u * 2 * np.pi), 0) + .004 * np.sin(u * 12.6)), 90, 16, "cloth", ["neck", "chest"], wrap=True, paint=red,
                  tone=1.0)
    # Two plates over each hip, in front and behind. In front they give way to the cloth.
    for k in (1, -1):
        for a0, lean, a1, over_ in ((15, 15, 106, .006), (168, -6, 98, .003)):
            for z0, z1, out, flare in ((.668, .530, .018, .030), (.680, .606, .026, .022))[:1 if a0 > 90 else 2]:
                def plate(u, v, a0=a0, lean=lean, a1=a1, z0=z0, z1=z1, out=out + over_, flare=flare):
                    inner = a0 + lean * v * (z0 - z1) / .138
                    return trunk(b, k * (inner + (a1 - inner) * u), z0 + (z1 - .014 * u * (1 - u) * 4 - z0) * v, out + flare * v)
                shell(b, plate, 110, 50, "blacksteel", ["pelvis"], axis, .006, **trim(.075 if z1 < .6 else .13, .035))
    # One torn cloth all around: bright and long in front and behind, dark and shorter over the thighs.
    panel = lambda u: np.maximum(near(np.minimum(u, 1 - u), 0, .075), near(u, .5, .075)) > .5
    tatter, seam = ragged(21, .34, 17), lambda u: near(np.abs(np.minimum(np.minimum(u, 1 - u), np.abs(u - .5))), .062, .006)
    def cloth(u, v, left):
        on = panel(u)[:, None]
        (p, t), (q, r) = plain(red, 5, .75)(u, v, left), plain(dark, 8, .75)(u, v, left)
        return np.where(on, p, q), np.where(panel(u), t, r) * (1 - .6 * seam(u))
    def hang(u, v):
        a, r = u * 2 * np.pi - np.pi / 2, .085 * v ** 1.15
        return np.cos(a) * (.101 + r), np.sin(a) * (.083 + r), .672 - .375 * v
    legs = [("pelvis", V([-.05, 0, .60]), V([.05, 0, .60]), .063)]
    for s in "LR":
        legs += [("thigh" + s, b.j["hip" + s], b.j["knee" + s], .060), ("shin" + s, b.j["knee" + s], b.j["ankle" + s] + V([0, 0, .02]), .050)]
    b.cloth(hang, 30, 12, (260, 90), "cloth", ["pelvis"], lambda v: .02 * v + .39 * np.maximum(v - .22, 0) ** 1.1, legs, wrap=True, look=cloth, hem=lambda u: tatter(u) * np.where(panel(u), 1, .88),
            folds=lambda u, v: .008 * ramp(v, .3, .8) * (.75 * np.sin(22 * np.pi * u + 1.3 * ripple(u, 3, 3, 1, 3)) + .5 * ripple(u, 8, 5, 8, 20)))
    belt(b, .690, .134, .112, .032, .008, "leather", buckle=None, paint="#3a2417")
    p, n = on_trunk(b, 0, .690, .042)
    t = np.arange(40) / 40 * 2 * np.pi
    square = lambda x: np.sign(np.cos(x)) * np.abs(np.cos(x)) ** .3
    b.band_round(p + n * .008 + np.stack([square(t) * .025, 0 * t, square(t - np.pi / 2) * .021], 1), .0050, "gold", ["pelvis", "spine"], closed=True, paint=bright)
