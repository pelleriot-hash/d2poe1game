# d2poe1game
Diablo 2 and Path of Exile 1 inspired game in development

Everything you see right now is a placeholder: the title, area, colours and models.
The first real classes are the Northborn, the Nobleman, the Acolyte, the Mystic and the Outcast. What is decided about classes so far is in [docs/classes.md](docs/classes.md), and what the stats do is in [docs/stats.md](docs/stats.md). Everything else WB has decided about Metaconceptica is in [docs/design.md](docs/design.md).

## Run the game

1. Open Godot 4.8. The Project Manager appears.
2. Click **Import**, go to this folder, pick `project.godot`, and confirm.
3. When the editor opens, press **F5** (or the play button at the top right).

When you enter the world, a loading bar shows over the main menu background while it loads. There is also a door that
opens instead, switched off for now with `DOOR` in `scripts/loading.gd`; its pictures are made by `tools/make_loading_art.py`.

The scroll wheel zooms in and out. Click or hold the left mouse button to move. The mouse cursor is a pointing gauntlet, made by `tools/make_cursor_art.py`; it points with the tip of its finger. Z changes between running and walking, for the Northborn and the Outcast so far. 1 to 5 drink from your flasks. Tab lays the map from the top right corner over the screen, and back; how see-through it then is, is set under **User Interface** in the settings or the Esc menu. The map fills in as you explore and doesn't show monsters. The + and - on its frame zoom the corner map, and the button under them does the same as Tab. C opens the stat window. I opens the inventory. T opens the skills, with your class and your subclass as two tabs at the top. J opens the quest journal. N shows and hides the frames per second. Esc opens the menu, which pauses the game.
Click an item on the ground to pick it up. To put a gem or Axiom in a socket, click it and then the item. To identify an item, right-click a scroll or book of identification and then click the item. To try out drops, H drops six random items of your level and some scrolls, and Shift with H the same of level 80.
Esc, then **Keybinds**, **Audio** or **User Interface**, changes the keys, the volumes and how see-through the map is. All three are also in the main menu, under **Settings**.
Click a slot on the skill bar at the bottom right to choose what that mouse button or key does.
Whoever the mouse points at gets a soft outline: gold for people, red for enemies and the training dummy.
Click a person to walk up and talk to them. Nicklas sells weapons and armour. Lucy sells flasks, scrolls and magic items, and does the character reset that a quest gives.
Click a waypoint to walk to it and travel to another one you have found. B uses a Scroll of Town Portal, or the book, which opens a portal to the camp and back.
The Lorekeeper lets you choose a subclass from level 30. To try that at once, Shift with L takes you to level 30.
People with a ! above their head have a quest for you, are waiting for you to report back, or have a subclass for you to choose. Choose the quest in their menu to take it or hand it in.
Click the training dummy to walk up and hit it once, or hold the button to keep hitting.

Click the stash, the large chest near the fire in the camp, to keep items and gold there. Drag items between it and the inventory,
or hold Ctrl and click one to move it at once. What is in the stash belongs to that character and is the same in every town.

While trading, click goods to buy them, or right-click to buy at once. To sell, drop an item on the merchant's goods,
use the Sell button, or hold Ctrl and click the item. Esc closes the trade.
When you don't carry enough gold, the rest is paid from your stash.
Lucy also lets you gamble, as in Diablo 2: you see only what kind of thing you buy. It turns out magic, sometimes rare and seldom unique.

Godot normally runs the game inside its own editor, where the display settings can't take effect.
To give the game its own window, open Godot's **Game** tab, click the last of the three small
window buttons at the top ("Run the game in a floating window without the toolbar"), then press F5.

## Change the game

Game content is in the `data` folder, as text files you can open in any text editor.

| File | What it holds |
|------|---------------|
| `data/game.json` | Game title, movement speed, how even it looks in all directions (`even_speed`), how far bare hands reach (`attack_reach`, in tiles), camera zoom (lower shows more), starting area, `damage_numbers` (whether hits show their damage), `test_keys` (set to `false` to turn off the L key that gives a level the G key that shows every item, and the admin vendor) |
| `data/classes.json` | Classes: name, description, sprite, colour tint, life before vitality (`base_life`, optional), life per vitality, mana per energy, starting attributes, starting equipment and bag, subclasses |
| `data/stats.json` | XP and stat points per level, the highest level, what dying costs, what each attribute point gives (`per_point`), limits (`caps`), starting armour, block, resistances and other bonuses |
| `data/items.json` | Scrolls, books, rings, amulets and charms: name, type, size in the bag, icon |
| `data/weapons.json` | The weapon types and every weapon: damage, attack speed, reach and what it requires. See [docs/weapons.md](docs/weapons.md) |
| `data/armour.json` | Armour, shields and cloaks: 32 types, each with 5 pieces: name, class, defences and what they require. See [docs/armour.md](docs/armour.md) |
| `data/flasks.json` | Life and mana flasks: what they recover, their charges, and how many charges a kill gives. See [docs/flasks.md](docs/flasks.md) |
| `data/modifiers.json` | Rarities with their colours and chances, and every random modifier with its tiers. Explained in [docs/items.md](docs/items.md) |
| `data/uniques.json` | Unique items and their modifiers |
| `data/sockets.json` | Sockets, gems, Axioms and Axiomatic Manifestations. See [docs/sockets.md](docs/sockets.md) |
| `data/sounds.json` | Which sounds and music play when, and how loud. Where they come from is in [docs/sounds.md](docs/sounds.md) |
| `data/inventory.json` | Bag, charm inventory and stash size, the most gold the stash holds (`stash_gold`), equipment slots, and the multiplier of each attack speed |
| `data/skills.json` | The five skill tabs of each class: their names, and the name, description and place of every skill. `subclasses` has the skills and the look of the window of each subclass |
| `data/monsters.json` | Monsters: life, damage, speed, how far they see, what they drop, how many tiles one cycle of their walk covers (`stride`), whose pictures they use (`sheets`), and `"tinted": false` for one that keeps its own colours when it is magic, rare or a boss |
| `data/monster_sheets.json` | Where each picture of the monsters lies in their sheets. Made by `tools/make_monsters.py`, so don't change it by hand |
| `data/monster_ranks.json` | Magic, rare and unique monsters: how often they come, how much stronger they are, what more they drop, their powers, and the named uniques |
| `data/quests.json` | Quests: who gives each one, what it asks (`goal`: the area to `clear` of monsters), what the giver says, the `rewards` (`xp`, `gold`, `skill_points` and `resets`, a reset of all skill and stat points), and the quests that have to be done first (`after`) |
| `data/areas.json` | Areas: name, start tile, tile types, and the map drawn as text |
| `data/objects.json` | Things that stand in an area, such as tents: picture, solid space and fire |
| `data/menu.json` | Where the campfire's pictures belong. Made by `tools/make_menu_art.py`, so don't change it by hand |
| `data/targets.json` | Things that can be attacked, for now the training dummy: name, image, shadow and how much ground it takes up (`size`, in tiles) |
| `data/npcs.json` | People: name, look (`columns` is how many pictures their movement has and `seconds` how long it takes), what they say about each topic, the items a merchant sells, and `magic_stock`, items sold with magic modifiers |
| `data/trade.json` | Starting gold, how much gold can be carried, what merchants pay, and the tabs and size of their window |

Going from level N to the next takes N times `xp_per_level` XP.
In `per_point`, `"physical_damage": 0.5` means every point adds 0.5%. An effect can be moved to another attribute.
An item with `"adds": { "move_penalty": 10 }` slows its wearer by 10%, before strength takes some of that away.

In a map, each symbol is one tile. A tile type with an `object` blocks the way.
`targets` in an area lists what stands there to be attacked: an `id` from `targets.json` and `at`, a position in tiles.
`object_size` is how much of the tile it takes up: 1 is the whole tile, 0.5 is half as wide.
An item's `type` decides where it can be worn: it must match what a slot in `inventory.json` `accepts`. One-handed weapons also go in the shield slot.
`dual_wield` in `stats.json` is what fighting with two weapons gives everyone, in percent. A class can have its own on top.
`size` and all bag sizes are width first, then height. `adds` is what a worn item gives, such as
`{ "armour": 5 }`, using the ids in `stats.json` and the attributes. `requires` is what the character needs to wear it, such as `{ "strength": 20 }`.
In `weapons.json`, everything a type says goes for all its weapons, and a weapon can say something else for itself, such as another `size`.
`requires` can also ask for a `level`. `reach` is in tiles. `projectile` is what a weapon shoots: `arrow`, `bolt`, `magic` or `thrown`, the weapon itself.

Bows and crossbows shoot only while the matching quiver (`"type": "quiver"`, `"ammo": "bow"` or `"crossbow"`) is worn in the shield slot. Its `tip` is added to the weapon's damage, and `drop_share` can make one quiver rarer than the others. The quiver modifiers `extra_projectiles`, `split`, `pierce`, `chain` and `projectile_speed` change how arrows and bolts fly.
Only items of type `charm` go in the charm inventory.
An item's `price` is what a merchant asks for it. Merchants pay `sell_fraction` of that (0.25 is a quarter), at most
`highest_sell_price`. An item without a `price` can't be bought or sold. A character carries up to `gold_per_level` gold per level.
In an area, `npcs` lists who stands where: `{ "id": "merchant_1", "at": [6.5, 10.5] }`, in tiles, where .5 is the middle of a tile.
A person without `stock` has no Trade button. One with `"chooses_subclass": true` offers the subclasses. Every town needs one. One with `"gambles": true` has a Gamble button, with odds and prices under `gamble` in `trade.json`. One with `"sells_everything": true` is a test vendor with every item in the game, for free, in every rarity. Merchants get their starting goods back each time you enter the game.
Changed starting items only apply to characters whose inventory was never changed.
In `skills.json`, `at` is a skill's place in its tab, column first, then row, counted from 0. `after` lists the
skills an arrow comes from, which must be higher up in the same tab. `icon` is optional, such as `"res://assets/skills/name.png"`.
The `tabs` at the top say which tabs hold active skills and which hold passives, for every class. Passives can't be put
on the skill bar. A class that isn't in the file gets empty tabs. Spent points come back only with the `resets` a quest gives,
from anyone with `"resets_character": true` in `npcs.json`. Each level gives `points_per_level` skill points, and a skill takes up to `max_points`.
`row_levels` is the character level each row needs, from the top. Every point already in a skill raises that by one.
An arrow means that the skill above has to be learned first. Learned skills can be put on the skill bar, but only those with a `strike` do anything yet: for now Frozen Heartbeat. A skill without an `icon` shows its initials there.
`subclass_level` is when a subclass can be chosen, and `subclass_row_levels` are the levels its rows need. Its `look` has the window (`panel`) and colours.
In a `strike`, `attack_rating` is in percent: it starts at `first`, the next level adds `step`, and each one after that `growth` more than the one before.
`convert` turns part of one type of damage into another. In `pulse`, `seconds` is how long the pulses go on, `radius` is in tiles, and `every` (the pause in seconds)
and `damage` (percent of weapon damage) have the numbers for level 1 and level 20. Higher levels go on in the same way. `chill` slows by `slow` percent.
A class with `"hidden": true` is not offered for new characters, but existing characters keep it.
Keep the ids (such as `northborn` or `short_sword`) once characters use them; change `name` instead.
If a file has a mistake, the main menu says which file and where.

## Travel

`"town": true` marks an area as a town: its waypoint is known from the start, and town portals lead to it.
`"waypoint": [13.6, 13.2]` puts a waypoint in an area, in tiles. It needs about 3 x 3 tiles of room. A wild area with a "field" has
`"waypoint": true` there, and says where in its "field". The waypoint window lists the areas in the order of the file, with a tab for each `"act"` (1 without it).
`"portal": [18.2, 16.2]` is where the other end of a town portal stands in a town.
A town with "joins" in areas.json is one map with that wild area, so you walk out of camp with no loading. Monsters stay out of town. Areas stay as they were left until you leave the game: monsters and items on the ground.
Found waypoints are saved with the character. Portals are not.

## Change the Grave Fields

A wild area is a rectangle laid out by hand, the same every time. Its `field` in `data/areas.json` has the `size` in tiles
(tiles to the lower right, then to the lower left), the height of the bridge (`gate`), the `road` as a list of points, the
`waypoint`, the `places` from `data/places.json` and where each stands, and the `packs` of monsters with where each waits.
`edge` says how likely each tree of the forest around it is, and `seed` keeps that forest and the mud as they are. Only which
monsters are magic, rare or unique changes from game to game. The cathedral has to be the last of the `places`.

## Change the camp

The camp is the area `camp` in `data/areas.json`. Its `map` paints only the ground: `.` is grass, `,` is dirt
and `m` is mud. `darkness` tints everything the fires don't light (lighter means brighter), and `rain` is the
number of drops, 0 for dry weather.

`objects` lists what stands there. To move something, change its `at`: tiles to the lower right, then tiles to
the lower left, with decimals. To add something, copy a line and use any id from `data/objects.json`.

In `data/objects.json`, all boxes are left, top, right, bottom in tiles, measured from where the thing is placed:

- `space` is the ground it covers. It decides whether a character is drawn in front of it or behind it.
- `solid` are the boxes that block the way. Leave it out for things that can be walked through.
- `low` things block the way, but shots and long weapons reach over them.
- `stash` things open the stash when clicked, and need an `open_image`. Put a `stash` in every town: they all hold the same things.
- `flat` things lie on the ground, under everyone's feet.
- `fire` gives it a flame and a light: `light` is how many tiles far it shines, `strength` how bright.
- `sharp_fire` is what changes in its light when it has the sharper look (see below).

### The sharper look

A town with `"sharp": true` uses the pictures in `assets/camp/sharp`, which are twice as large, from its bridge on, the ground
and the nearby forest included. Take it away to get the old look back. The wild areas still have the old one.
`tools/make_sharp_art.py` makes the pictures: the models of `tools/make_camp_art.py` with new surfaces and light, and new models
for the cottages, small tents, torches, ground, shingle roofs and the wall with its gate. Anything you add to the camp needs a
picture in both folders; list things that only the sharper look has in `NEW`, and the tool makes both.
New pictures there need **Mipmaps > Generate** switched on in Godot's Import tab, or they shimmer when zoomed out.

### The inside of the cathedral

The Main Hall and the Cellar are each one whole scene, lit by their own candles, torches and windows, and cut into pictures in
`assets/camp/sharp`: `hall_...` and `vault_...`. `tools/make_hall_art.py` and `tools/make_vault_art.py` make them. The light of
the candles is part of the pictures, so moving something means changing `layout()` in the tool and running it again:

- `python make_hall_art.py preview` draws the whole room quickly and small, to look at.
- `python make_hall_art.py render` draws the pictures (about half an hour), or only the ones named after it.
- `python make_hall_art.py data` then writes the things into `data/objects.json` and `data/areas.json`, with the space they take up.

The cellar's tool builds its walls and floor from the cellar's `map`. In `data/objects.json` these rooms also use:

- `foot`, the line a thing that stands askew rests on, which decides who is drawn in front.
- `shine` for light in the air, which is laid over everything.
- `offset` in a `fire`, for a flame that isn't where the thing is placed, such as a torch on a wall.

## Replace the placeholder art

The look of the game, dark and gothic, is described in [docs/art_style.md](docs/art_style.md). Read it first.

Art is made as 3D models in Blender and saved as flat 2D images. To match the game:

- **Camera:** orthographic, tilted 30 degrees down from horizontal, turned 45 degrees to the tiles.
- **Tiles:** a floor tile is 128 x 64 pixels. Objects are 128 wide and as tall as needed,
  with the front corner of the tile at the bottom of the image.
- **Characters:** one PNG with 8 rows and 13 columns. Placeholder frames are 128 x 128 pixels.
  Frames can be another size, with the feet centred 24 pixels above the bottom edge.
  Rows face down, down-left, left, up-left, up, up-right, right, down-right.
  Column 1 is standing and columns 2 to 13 are one full
  cycle of two steps, covering 1.6 tiles. If the art covers another distance, change `STRIDE`
  in `scripts/player.gd` to match, or the feet will slide. A class with smoother pictures sets `columns`,
  `attack_columns` and `stride` in `classes.json`. With `stroll_sprite` and `two_handed_stroll_sprite`
  (and `stroll_columns`, `stroll_stride`) it can also walk, and with
  `idle_sprite`, `two_handed_idle_sprite`, `idle_columns` and `idle_seconds` it breathes while standing. The Northborn and the Outcast do, and have `_left` pictures of
  what is in the left hand, since its arms don't mirror each other.
- **Attacks:** a second sheet (`attack_sprite` in `classes.json`) with the same 8 rows and 10 columns: one swing.
  The blow has to land 40% of the way through. Placeholder frames are 192 x 176 pixels.
- **Two hands:** `two_handed_sprite` and `two_handed_attack_sprite` are the same two sheets for a character who
  holds a two-handed weapon. Placeholder frames are 176 x 160 and 272 x 224 pixels.
- **Weapons:** save a weapon's pictures in `assets/weapons` under its id from `weapons.json`, and the game finds them. A missing one is
  replaced by the Short Sword's or the Great Axe's. There is one for the inventory and two for the hand, `_walk` and `_attack`,
  which are drawn over the character's sheets and have the same frames. All three must show the same weapon, so
  `tools/make_weapon_art.py` makes them from one Blender model.
- **Armour:** save a piece's inventory picture in `assets/armour` under its id from `armour.json`, and the game finds it.
  Until then it shows the faint shape of the slot.
- **Main menu background:** `assets/main_menu/background.jpg`. To change it, save another picture over it with the same
  name. Any size works; it is now 1774 x 887, a little wider than a 16:9 screen. It fills the screen without stretching, so a
  wider screen cuts off some of the top and bottom, and a narrower one some of the sides. Keep the middle calm for the menu.
- **Main menu title:** `assets/main_menu/title.png`, a see-through picture of the name. Changing `title` in
  `data/game.json` does not change this picture.

- **Per class:** each class has its own sheets in `assets/characters`. The bodies hide different parts of a weapon, so the class's
  own picture of it lies there too, with the same file name as in `assets/weapons`.

`tools/make_button_font.py` cuts the button letters (`assets/fonts/carved.fnt`) out of a drawing of them and gives them a thin dark outline.
their look and letters from `scenes/stone_buttons.tres`.
`tools/make_characters.py` renders the five classes and the weapons in their hands. Give it names to make only those, such as
`python make_characters.py mystic one_handed`. `class_models.py` has the models, `character_parts.py` the materials, cloth and hair,
`character_rig.py` the skeleton, `game_poses.py` the movements in the game and `characters.py` the poses for the character screen.
Beside each sheet, of a body or of what it holds, is a `_depth` picture of how near it is in every pixel, and `hands.json` says where the hands are in every frame.
The game hides what is behind the body with them (`scripts/held_item.gdshader`). `tools/worn.py` renders a class in a piece of armour, see [docs/worn_items.md](docs/worn_items.md).

`tools/make_npcs.py` renders the people of the camp into `assets/npcs`. `townsfolk.py` has their models and `town_moves.py` the movement each of them has while waiting.
`tools/make_placeholders.py` draws the grey figure that people in the camp still have, and has the keyframes of the swings.
`tools/make_weapon_art.py` renders the weapons for the inventory and the hand. The models are in `tools/weapons`, grouped in files of like types,
and are built from the parts in `tools/weapon_parts.py`.
`tools/make_training_dummy.py` models and renders the training dummy with Blender.
`tools/make_monsters.py` renders the monsters: standing, walking, one blow and the death, each from eight sides. Give it names to
make only those, such as `python make_monsters.py skeleton --sheets=walk`. Every picture is cut to what is drawn in it, and they are packed
close together, at 1.5 pixels or more for each pixel of the game, so that they are sharp on large screens. `monster_bodies.py` has the
bodies, their movements and how fast each one goes, and `monster_models.py` the bones and the moving cloth.
`tools/make_camp_art.py` models and renders everything in the camp. Give it names to make only those pieces.
`tools/make_travel_art.py` models and renders the waypoint and its cold flames, and makes the town portal.
`tools/make_window_art.py` draws the background and frame all game windows share, and the frame around skills. The character window has the grey stone look of the drawing in `tools/art/windows.png` instead, which `tools/make_stone_window_art.py` cuts into `assets/ui/stone`.
`tools/make_menu_art.py` renders the campfire where characters are created, and the classes standing around it.
It poses the figures of `tools/characters.py`: `idle` by the fire, `selected` stepping forward, and `hold` in front.
A new class needs a place in `PLACES` there. Until it has pictures, it is a button on that screen.
`tools/make_bottom_bar.py` renders the bottom bar, and `tools/globe_art.py` cuts the two globe statues out of WB's painting in `tools/art/globes.png`.

`tools/make_trade_art.py` draws the two cursors for buying and selling.

`tools/make_armour_art.py` models and renders the 120 pieces of body armour for the inventory. The models are in `tools/armour`,
one file per slot, built from the parts in `tools/armour_parts.py`. Each model fits all five classes, so it can later be
drawn on the character too. `tools/item_look.py` gives weapons and armour the same light and tone.
`tools/make_item_art.py` draws the item pictures and the plain shapes that stand in for missing armour pictures.
`tools/make_slot_art.py` draws the engraved pictures in the empty equipment slots.
Item pictures are 64 pixels per inventory space, so a 2 x 8 item is 128 x 512.

`tools/make_flask_art.py` models the flasks and renders their pictures.

## Add sounds

There are no sounds yet. When adding one, set the `bus` of its AudioStreamPlayer to `Effects`, `Speech` or `Music`,
and the volume sliders control it.

## Check the game

`godot --headless --path . -s res://tests/run_tests.gd`
