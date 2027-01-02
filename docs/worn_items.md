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
- Around the trunk it then gives the body its shape back, see [Shape](#shape).
- `posed` moves the piece with the same bones as the body, so it follows every recorded movement. Loose cloth is
  simulated. What hangs over the hips, plates and cloth alike, gives way to the thighs (`give_way`).
- The class's own clothes stay on in the slots that nothing is worn in: the Northborn keeps his fur mantle and cloak over
  the Chain Shirt. `COVERS` lists what an armour hides besides its own slot. Blacksmith's Pride has shoulder plates and a
  belt of its own, so the mantle, the cloak and the belt go. Trousers always stay on.
- `whole` draws the body and what it wears in one picture. What is worn over something else is moved a few centimetres
  towards the camera (`OVER`), which only decides what hides what, so skin never pokes through a plate. Cloth is moved
  less (`UNDER`), so it stays under the plates of its own piece.

## Shape

WB wants worn armour streamlined, with a narrow waist and a clear V from the shoulders down. Plates add to a waist much
more than they add to a chest, so a piece that stands off the same everywhere turns a strong body into a barrel. Two
tables at the top of `tools/worn.py` see to that for every piece:

- `SNUG`: how much of the room between skin and armour is left at each height. Little at the waist and hips, all of it at
  the shoulders.
- `TUCK`: how much the waist is drawn in, body and armour together, because the body under it isn't seen.

The model does the rest. What worked for Blacksmith's Pride:

- Shoulder plates that slope down from the neck and get smaller down the arm, not rings of the same size.
- Hip plates close to the body, and torn cloth over the thighs, so that he doesn't stand on two thin legs.
- Thin, dark edges. Broad bright ones turn into stripes across the body at the size of the game.
- A long hem hides the legs: the Chain Shirt ends higher on the body than in its picture.

## What a class needs

- A `Builder` in `tools/characters.py` with the joints `j`, and the skin as one part without a slot, with `uv`.
- Its own clothes tagged by slot (`b.slot`: boots, gloves, belt, chest, shoulders or helmet), so that worn pieces can
  take their place.
- Something on the legs that stays on when the chest armour changes (`north_wool` for the Northborn, see `bare`).
- Weapons drawn by `tools/make_characters.py <class> weapons`, which now gives them their depth.
