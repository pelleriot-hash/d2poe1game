# d2poe1game
Diablo 2 and Path of Exile 1 inspired game in development

Everything you see right now is a placeholder: the title, classes, area, colours and models.

## Run the game

1. Open Godot 4.8. The Project Manager appears.
2. Click **Import**, go to this folder, pick `project.godot`, and confirm.
3. When the editor opens, press **F5** (or the play button at the top right).

Click or hold the left mouse button to walk. Esc opens the menu.

## Change the game

Game content is in the `data` folder, as text files you can open in any text editor.

| File | What it holds |
|------|---------------|
| `data/game.json` | Game title, walking speed, starting area |
| `data/classes.json` | Classes: name, description, sprite, colour tint |
| `data/areas.json` | Areas: name, start tile, tile types, and the map drawn as text |

In a map, each symbol is one tile. A tile type with an `object` blocks the way.
Keep the ids (such as `class_1`) once characters use them; change `name` instead.
If a file has a mistake, the main menu says which file and where.

## Replace the placeholder art

Art is made as 3D models in Blender and saved as flat 2D images. To match the game:

- **Camera:** orthographic, tilted 30 degrees down from horizontal, turned 45 degrees to the tiles.
- **Tiles:** a floor tile is 128 x 64 pixels. Objects are 128 wide and as tall as needed,
  with the front corner of the tile at the bottom of the image.
- **Characters:** one PNG with 8 rows and 9 columns. Placeholder frames are 96 x 128 pixels.
  Frames can be another size, with the feet centred 24 pixels above the bottom edge.
  Rows face down, down-left, left, up-left, up, up-right, right, down-right.
  Column 1 is standing and columns 2 to 9 are the walk.

`tools/make_placeholders.py` draws the current grey placeholders.

## Check the game

`godot --headless --path . -s res://tests/run_tests.gd`
