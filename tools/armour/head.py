"""Helmets, hoods and crowns."""
import math
import numpy as np
from armour.common import *


# ---------------------------------------------------------------- helmets

def slit(a, z, z0=.02, wide=40, thin=.035):
    return ((np.abs(a) < wide) & (np.abs(z - z0) < thin)).astype(float)


def dark(mask, paint=None, tone=None):
    """A hole in a helmet: deep shadow."""
    n = len(mask)
    base = np.zeros((n, 4)) if paint is None else cover(n, paint)
    return over(base, "#050505", mask), (1 if tone is None else tone) * (1 - .9 * mask)


@piece
def iron_helm(b):
    bowl(b, "iron", opening(48, .20, -.34, -.12), relief=lambda a, z: .035 * near(z, .20, .035) + .03 * (near(a, 0, 5) + near(np.abs(a), 180, 5) + near(np.abs(a), 90, 5)) * (z > .22), paint=IRON, rim=.002)
    a = np.radians(np.arange(0, 360, 30) + 15)
    rivets(b, np.stack([np.sin(a) * .485, -np.cos(a) * .575 + .04, 0 * a + .20], 1) * HEAD + FACE, np.stack([np.sin(a), -np.cos(a), 0 * a], 1), .0040, bones=["head"])


@piece
def soldiers_bascinet(b):
    holes = lambda a, z: np.clip(slit(a, z, .03, 44, .030) * (np.abs(a) > 5) + (np.hypot((a - 18 * np.sign(a)) / 90, z + .32) % .075 < .034) * (np.abs(np.abs(a) - 18) < 11) * (np.abs(z + .32) < .11), 0, 1)
    bowl(b, "steel", lambda a: -.56 - .10 * near(np.abs(a), 180, 60), (.45, .56, .47), tall=.30, sharp=1.6, relief=lambda a, z: .02 * near(np.abs(a), 0, 3) * (z > .2), tone=.8, back=.15)
    def visor(u, v):                                      # a pointed face over it
        a = np.radians(-72 + 144 * u)
        z = .22 - .74 * v
        out = 1 + .42 * near(u, .5, .20) * near(v, .55, .42)
        return np.sin(a) * .475 * HEAD, (-np.cos(a) * .575 * out + .04) * HEAD + FACE[1], z * HEAD + FACE[2]
    shell(b, visor, 110, 60, "steel", ["head"], head_at(0, .05, 0), look=lambda u, v: dark(holes(-72 + 144 * u, .22 - .74 * v)), rim=.002)
    rivets(b, [head_at(k * .47, -.10, .12) for k in (1, -1)], [[1, 0, 0], [-1, 0, 0]], .0085, bones=["head"])


@piece
def knights_great_helm(b):
    def look(a, z):
        m = slit(a, z, .06, 46, .032) * (np.abs(a) > 3)
        breath = (np.abs((a - 24) % 9 - 4.5) < 2.0) * (np.abs((z + .30) % .10 - .05) < .022) * (np.abs(a - 24) < 16) * (np.abs(z + .30) < .15)
        return dark(np.clip(m + breath, 0, 1))
    bowl(b, "steel", lambda a: -.60 - .14 * near(a, 0, 40), (.47, .57, .50), .42, flare=.10, relief=lambda a, z: .035 * (near(a, 0, 3.5) * (z > -.5) * (z < .46) + near(z, .06, .10) * near(np.abs(a), 0, 54) * (1 - slit(a, z, .06, 46, .045))) + .02 * near(z, .47, .03), look=look, rim=.002)
    a = np.radians(np.arange(0, 360, 24))
    rivets(b, np.stack([np.sin(a) * .505, -np.cos(a) * .61 + .04, 0 * a + .50], 1) * HEAD + FACE, np.stack([np.sin(a), -np.cos(a), 0 * a], 1), .0038, bones=["head"])


@piece
def gothic_sallet(b):
    ridges = lambda a, z: .10 * near(a, 0, 3.5) * (z > .1) + .10 * near(np.abs(a), 180, 4) * (z > -.1) + .025 * np.abs(np.cos(np.radians(a) * 7)) ** 3 * (z > .24) * (np.abs(a) > 24)
    bowl(b, "steel", lambda a: -.12 - .16 * ramp(np.abs(a), 60, 180), (.47, .58, .48), relief=ridges, look=lambda a, z: dark(slit(a, z, .03, 50, .032)), flare=.55, back=1.9, tall=.05, rim=.002)
    def chin(u, v):
        a = np.radians(-80 + 160 * u)
        flare = 1 + .10 * near(u, .5, .12) * (1 - v) + .28 * v
        return np.sin(a) * .42 * flare * HEAD, (-np.cos(a) * .55 * flare + .05) * HEAD + FACE[1], (-.13 - .10 * near(u, .5, .18) * 0 - (.56 + .16 * near(u, .5, .25)) * v) * HEAD + FACE[2]
    shell(b, chin, 80, 30, "steel", ["head", "neck"], head_at(0, .05, -.4), relief=lambda u, v: .006 * near(u, .5, .03), rim=.002)


@piece
def dreadplate_helm(b):
    """A face like a skull, with two horns."""
    def look(a, z):
        x = np.abs(a)
        eyes = ((x - 20) / 13) ** 2 + ((z - .02 - .004 * (x - 20)) / .085) ** 2 < 1
        nose = (x < 5 - 30 * np.maximum(z + .16, 0)) & (z > -.26) & (z < -.05)
        teeth = (np.abs(z + .42) < .10) & (x < 25) & (np.abs((a + 2.5) % 5 - 2.5) < .9)
        return dark((eyes | nose | teeth).astype(float), BLACK)
    bones = lambda a, z: .06 * near(np.abs(a), 20, 16) * near(z, .15, .05) + .05 * near(np.abs(a), 34, 10) * near(z, -.14, .06) + .05 * near(a, 0, 5) * (z > .16) - .04 * near(np.abs(a), 40, 12) * near(z, -.34, .10)
    bowl(b, "iron", lambda a: -.60 + .10 * ramp(np.abs(a), 40, 80) - .06 * ramp(np.abs(a), 120, 180), (.46, .57, .49), relief=bones, look=look, flare=.10, thick=.008, rim=.003)
    for k in (1, -1):
        t = np.linspace(0, 1, 26)
        line = np.stack([k * (.43 + .42 * np.sin(t * 1.9)), .02 + .10 * t, .34 + .95 * t ** 1.7 - .10 * np.sin(t * 3.1)], 1) * HEAD + FACE
        b.band_round(line, .098 * HEAD * (1 - t ** 1.5) * (1 + .09 * np.sin(t * 60)) + .001, "bone", ["head"], paint="#2b2622", tone=np.repeat(.7 + .9 * t, 8), sides=8)
        ring(b, line[1], .020, .020, .012, .005, "iron", ["head"], axis=line[2] - line[0])
