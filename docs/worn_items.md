# Worn armour on the characters

What a character wears shows on the body, in the game and on the selection screen. Drawn so far, on the Northborn:

- **Blacksmith's Pride**, the unique chest armour
- **Chain Shirt**, as the first ordinary piece

## How the game shows it

`Inventory.worn_look()` names the worn chest armour: its unique, or else the kind of item. `Player.wear(look)` then
shows the body's pictures from a folder with that name next to the class's own ones:

    assets/characters/northborn/walk.png                       the class's own clothes
    assets/characters/northborn/blacksmiths_pride/walk.png     in Blacksmith's Pride

The files have the same names, sizes and columns as the body's own: `walk`, `stroll`, `attack` and `idle`, the same four
with `two_handed_` in front, and a `_depth` picture beside each. A piece without such a folder changes nothing, so armour
can be drawn one at a time. Only the sheets of what is worn right now are in memory.

**Weapons** are drawn whole, without a body. A `_depth` picture says how near to the camera something is in every pixel.
`scripts/held_item.gdshader` compares that of the weapon with that of the body and hides what is behind. So one picture
of a weapon fits the body in any armour. Weapons of classes without such pictures are still cut out for the body in
its own clothes, and show as before.

## How it is drawn

    python3 tools/worn.py northborn blacksmiths_pride blacksmiths_pride:chest

`tools/armour/*.py` has the models, made around the joints of a standard body. They are the same that the pictures in
the inventory are made from. `tools/worn.py` puts them on a class:

- `Fit` moves every point from the standard joints to those of the class, and lifts what ends up inside the skin.
- `posed` moves the piece with the same bones as the body, so it follows every recorded movement. Loose cloth is
  simulated.
- The class's own clothes stay on in the slots that nothing is worn in: the Northborn keeps his fur mantle and cloak over
  the Chain Shirt. `COVERS` lists what an armour hides besides its own slot. Blacksmith's Pride has shoulder plates and a
  belt of its own, so the mantle, the cloak and the belt go. Trousers always stay on.
- `whole` draws the body and what it wears in one picture. What is worn over something else is moved a few centimetres
  towards the camera (`OVER`), which only decides what hides what, so skin never pokes through a plate.

## What a class needs

- A `Builder` in `tools/characters.py` with the joints `j`, and the skin as one part without a slot, with `uv`.
- Its own clothes tagged by slot (`b.slot`: boots, gloves, belt, chest, shoulders or helmet), so that worn pieces can
  take their place.
- Something on the legs that stays on when the chest armour changes (`north_wool` for the Northborn, see `bare`).
- Weapons drawn by `tools/make_characters.py <class> weapons`, which now gives them their depth.
