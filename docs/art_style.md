# Art style

What WB has decided. Read this before making art for any area, creature, item or window.

- Old-school graphics like Diablo 2's, with a bit more detail. Not like Path of Exile 1 or 2, or Diablo 2 Resurrected.
- **Dark and gothic, with a hellish feel**, in every area. Colours are toned down.
  The first camp was too bright, above all its wooden palisade and its roofs.
  WB has approved how dark the camp is now (December 2026), so match it: not brighter, and no need to go darker.
- **Fires look real and are not too bright.** Their light is soft and even. The first ones were too bright and looked fake.
- Models are made in Blender and saved as flat 2D pictures.
- **A weapon in the inventory looks the same as the weapon in the character's hand.** This goes for every weapon.
  Model it once and make both pictures from that model, as `tools/make_weapon_art.py` does.
- **Every weapon can be told apart by its outline**, not only by its colour, also within its type. The pictures of items in the bag
  have the feel of Diablo 2's, which WB picked from samples: leaning, seen slightly from the side, grainy. Their light
  and tone are in `tools/item_look.py`. Metal is worn and grey,
  glow and blood are rare.
- The Great Axe has two broad crescent blades with engraved feathers, a spike on top and a long haft wound with
  red-brown leather, after a picture WB sent. Take inspiration from such pictures, but don't copy them.
- **WB's character paintings show each person's stall** (bottom right of the picture). Nicklas's forge and Lucy's
  tent follow them (December 2026). Lucy's colours are a dark night blue with old gold, stars and a crescent.
  Nicklas's are soot, stone, canvas and a dull red banner with crossed hammers.
- **Less yellow and red does not mean grey.** WB found a grey and blue version of the camp far too grey.
  Deep, dark browns are good: wood, thatch, roofs, mud and stone keep their warmth.

- **The newest look, chosen by Pelle in January 2027** from a painted picture of the camp: sharp surfaces (wood grain, single shingles,
  worn stone), a neutral brown and grey base, and warm light only near the fires. The camp has it. Make new scenery with
  `tools/make_sharp_art.py`. Where this disagrees with what is below, this counts.

## The mood

In December 2026 WB shared five pictures as the general feel of the game. They are other artists' work, so they
are not in the repository: take the mood from them, not the designs. What they have in common:

- **Night or dead grey daylight.** Cold blue-grey or brown-grey, nearly without colour. Heavy cloud, a veiled moon or
  a weak, low sun.
- **One small warm or red light** in all that cold, such as a red glow in the windows of a ruin or a fire behind a gate.
- **Mist** that hides the ground and turns everything far away into flat, pale shapes.
- **Something huge in the distance**: a ruined cathedral, a black castle on a rock, giant statues in the haze.
- **Dead and abandoned places**: bare twisted trees, crooked gravestones, gallows, broken carts and fences,
  collapsed timber houses, a battlefield full of stakes, crows everywhere.
- **The north**: thatched log houses under thin snow, a muddy road, standing stones, a dragon-headed longship,
  and a line of ragged, bent people walking to a gate.

The main menu background is a picture WB supplied: a barred church door between two statues, lit by two braziers.

## How the camp does it

These are starting points, not decisions. Use them so that new areas match.

- Materials are dark and dirty: old wood, thatch and cloth are near black in the shadows and only dull brown or grey in
  the light. Nothing looks new, clean or pale. The colours are in `MATERIALS` in `tools/make_camp_art.py`.
- Every rendered picture goes through `grim()` in that file, which drains colour and deepens shadows.
  Use the same function for new art.
- Fire is the brightest thing, but not glaring. Its light is a muted orange (`fire` in `data/objects.json`),
  against a cold, dim surrounding (`darkness` in `data/areas.json`).
- Compare new art in the game, next to the camp, and not on its own: the darkness of the area comes on top.
- Flames are pictures of a simulated 3D fire (`burn()` in `tools/make_camp_art.py`), see-through and never white.
  Their light reaches far but is weak, has no visible edge or bright middle, and wavers slowly (`scripts/fire.gd`).
- Magic is cold and dim, not colourful: waypoints and town portals are grey-blue and nearly black, their light is weaker
  than a torch's, and nothing in them is white (`tools/make_travel_art.py`).
