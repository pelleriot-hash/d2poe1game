"""Every piece of armour in data/armour.json, one file per slot and one function per piece. PIECES has them by item id.

A function gets a Builder and adds the parts of its piece around the joints b.j, in the pose of rest, so the same
model fits all classes, follows their bones and is drawn in the inventory by make_armour_art.py.
"""
import importlib, os, pkgutil

for found in sorted(m.name for m in pkgutil.iter_modules([os.path.dirname(__file__)])):
    importlib.import_module("armour." + found)
from armour.common import PIECES
