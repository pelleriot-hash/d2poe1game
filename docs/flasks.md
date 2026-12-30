# Life and mana flasks

WB chose in December 2026 that healing works as in Path of Exile 1: flasks that kills refill. How it works there was looked up
on [PoEDB](https://poedb.tw/us/Flasks). The amounts of life and mana are first guesses for this game.

## How they work

- A character has five flask slots, for the keys 1 to 5. Any flask fits in any slot. Everyone starts with a small life flask and
  a small mana flask, and characters from before there were flasks get them too.
- A drink uses some of the flask's charges and recovers life or mana over a few seconds. It ends when life or mana is full.
- Drinks of the same kind don't add up: the fastest works first and the others wait. Life and mana recover side by side.
- At full life or mana nothing is drunk, so no charges are wasted.
- **Kills give charges** to every worn flask: 1 for a normal monster, 3.5 for a magic one, 6 for a rare one and 11 for a unique one.
- **A town refills them** within a few seconds. An area is a town when it has `"town": true` in `data/areas.json`.
- Outside a town, a flask from the bag starts empty when it is put on. Otherwise a bag full of flasks would be endless healing.
- Flasks can be normal, magic or unique, but **never rare**. No unique ones exist yet.
- Magic flasks drop unidentified, like other items, and can only be put on once a scroll has revealed them.
- Magic flasks have at most one prefix, which changes the flask itself, and one suffix, which helps the character while the flask works.

## Changing things

In `data/flasks.json`, `recovers` is how much life or mana one drink gives and `seconds` how long that takes. `charges` is what
the flask holds and `per_drink` what a drink takes. The modifiers are in `data/modifiers.json`: those that start with `flask_` change the flask, and
`working_` in front of a stat gives that stat while the flask works.

The pictures are in `assets/flasks`, named after the id of the flask. `tools/make_flask_art.py` makes them.

## In the code

`scripts/flasks.gd` has the rules and `scripts/flask_bar.gd` draws the slots on the bottom bar. In `scripts/area.gd`, call
`flasks.gain_from_kill(rarity)` when the character kills something and `flasks.stop()` when the character dies.
