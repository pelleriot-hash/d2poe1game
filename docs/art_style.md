# Art style

What WB has decided. Read this before making art for any area, creature, item or window.

- Old-school graphics like Diablo 2's, with a bit more detail. Not like Path of Exile 1 or 2, or Diablo 2 Resurrected.
- **Dark and gothic, with a hellish feel**, in every area. Colours are toned down.
  The first camp was too bright, above all its wooden palisade and its roofs.
  WB has approved how dark the camp is now (December 2026), so match it: not brighter, and no need to go darker.
- Models are made in Blender and saved as flat 2D pictures.
- **A weapon in the inventory looks the same as the weapon in the character's hand.** This goes for every weapon.
  Model it once and make both pictures from that model, as `tools/make_weapon_art.py` does.
- The Great Axe has two broad crescent blades with engraved feathers, a spike on top and a long haft wound with
  red-brown leather, after a picture WB sent. Take inspiration from such pictures, but don't copy them.

## How the camp does it

These are starting points, not decisions. Use them so that new areas match.

- Materials are dark and dirty: old wood, thatch and cloth are near black in the shadows and only dull brown or grey in
  the light. Nothing looks new, clean or pale. The colours are in `MATERIALS` in `tools/make_camp_art.py`.
- Every rendered picture goes through `grim()` in that file, which drains colour and deepens shadows.
  Use the same function for new art.
- Fire is the only bright thing. Its light is a deep orange red (`fire` in `data/objects.json`),
  against a cold, dim surrounding (`darkness` in `data/areas.json`).
- Compare new art in the game, next to the camp, and not on its own: the darkness of the area comes on top.
