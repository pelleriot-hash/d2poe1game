# Worn armour on the characters

What a character wears shows on the body, in the game and on the selection screen. The first piece is the unique
chest armour Blacksmith's Pride on the Northborn.

## How the game shows it

`Inventory.worn_look()` names the worn chest armour: its unique, or else the kind of item. `Player.wear(look)` then
shows the body's pictures from a folder with that name next to the class's own ones:

    assets/characters/northborn/walk.png                       the class's own clothes
    assets/characters/northborn/blacksmiths_pride/walk.png     in Blacksmith's Pride

The files have the same names, sizes and columns as the body's own: `walk`, `stroll`, `attack` and `idle`, and the
same four with `two_handed_` in front. A piece without such a folder changes nothing, so armour can be drawn one at
a time. Only the sheets of what is worn right now are in memory, so the number of drawn armours costs disk space only
(about as much as a body, see the folder) and no memory.

## How it is drawn

    python3 tools/worn.py northborn blacksmiths_pride blacksmiths_pride:chest

`tools/armour/*.py` has the models, made around the joints of a standard body. `tools/worn.py` puts them on a class:

- `Fit` moves every point from the standard joints to those of the class, and lifts what ends up inside the skin.
- `posed` moves the piece with the same bones as the body, so it follows every recorded movement. Loose cloth is
  simulated.
- `COVERS` lists which of the class's own clothes an armour hides besides the chest. Blacksmith's Pride has shoulder
  plates and a belt of its own, so the fur mantle, the cloak and the belt go. Trousers always stay on.
- `whole` draws the body and what it wears in one picture. A worn piece is moved a few centimetres towards the
  camera (`OVER`), which only decides what hides what, so skin never pokes through a plate.

## Many pieces at once

With helmets, gloves, boots, belts and shoulders there are far too many combinations to draw each. `column` draws
every piece on its own, in every frame and direction, together with how near it is to the camera in each pixel.
`together` keeps the nearest layer in each pixel, so there is no list of what goes in front of what, and any
combination fits. Trimmed to what is visible, a piece is small on disk, and the game would put the layers together
once, when something is put on or taken off, so that only one finished set of pictures is in memory. Tried with a full
set of iron armour and a broad axe, standing still. The game can't put layers together yet.

## What a class needs

- A `Builder` in `tools/characters.py` with the joints `j`, and the skin as one part without a slot, with `uv`.
- Its own clothes tagged by slot (`b.slot`: boots, gloves, belt, chest, shoulders or helmet), so that worn pieces can
  take their place.
- Something on the legs that stays on when the chest armour changes (`north_wool` for the Northborn, see `bare`).

## Not done

- What is held is cut out for the body without armour, so a weapon can show in front of a shoulder plate that should hide
  a bit of it.
- `bare` leaves out simulated cloth of the class's own clothes. An armour that doesn't cover the shoulders needs it.
