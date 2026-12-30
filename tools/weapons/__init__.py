"""Every weapon in the game, grouped in a few files of like types. A weapon is a function that builds it from tools/weapon_parts.py.

Its name is the weapon's id in the game. `weapon` says how it is held and how big its picture is.
"""
import importlib, os, pkgutil

ALL = {}                         # id: (function, how it is held)


def weapon(kind, cells, grip, style="one_handed", **more):
    """grip: where the right hand holds it, in units from the bottom. cells: its size in the bag."""
    def add(f):
        ALL[f.__name__] = (f, dict(kind=kind, cells=cells, grip=grip, style=style, **more))
        return f
    return add


def load():
    for found in pkgutil.iter_modules([os.path.dirname(__file__)]):
        importlib.import_module("weapons." + found.name)
    return ALL
