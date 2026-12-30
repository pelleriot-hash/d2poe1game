# Sockets, gems, runes and vows

WB asked for sockets with gems and runes, and runes that make something more in the right order. WB also asked that nothing be
copied from Diablo 2: names, combinations or texts. **The names, numbers and combinations here are first proposals, waiting for WB.**
Everything is in `data/sockets.json`.

## Sockets

- Only weapons, shields, body armour and helmets have them: at most 4 in a two-handed weapon, 3 in a one-handed weapon, shield or body
  armour, and 2 in a helmet.
- Dropped normal items have sockets 25% of the time. Magic items (10%) and rare ones (5%) have at most 1. Unique items have none.
- Click a gem or rune and then the item. It stays there for good. The item has to be identified.
- A worn item refuses a gem or rune that the character hasn't the level for.

## Gems and runes

There are six kinds of gem (Ruby, Sapphire, Topaz, Emerald, Amethyst, Onyx), each Rough, Cut or Radiant, and ten runes: Vael, Orun,
Skarn, Hesk, Ivra, Dhum, Yrsa, Ulka, Myr and Teyn, from common to rare. What each gives depends on whether it sits in a weapon,
a shield or other armour. They drop from monsters. The pictures are placeholders, made by `tools/make_item_art.py`.

## Vows

A vow is made by the right runes in the right order in a **normal** item with exactly that many sockets. The item takes the vow's
name and gets its bonuses on top of those of the runes. Two examples are built:

| Vow | Runes, in order | In |
|-----|-----------------|----|
| Vow of Embers | Hesk, Orun | a weapon |
| Vow of the Long Night | Vael, Skarn | body armour |

The key that drops test items (H) also drops a short sword and a tunic with 2 sockets, the four runes above and a ruby.

## In the code

`scripts/sockets.gd` makes the items and finds vows, and `scripts/item_modifiers.gd` adds what is in the sockets to the item.
