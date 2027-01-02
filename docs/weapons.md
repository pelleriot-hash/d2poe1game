# Weapons

WB asked for 17 types in December 2026, three of them one-handed swords, which are one type since January 2027. Then WB decided to redo the weapons class by class, as in
Diablo 2: one base item in three grades (normal, exceptional and a higher one) that share one model. WB designs those,
with a picture and stats for each. Until then a type has only its lowest base. The one-handed swords and axes are done. Everything is in `data/weapons.json`,
one line per weapon.

| Type | Class | Hands | Base |
|------|-------|-------|------|
| Bows | bow | 2 | Hunting Bow |
| Crossbows | crossbow | 2 | Light Crossbow |
| Throwing knives | throwing | 1 | Throwing Knife |
| Throwing axes | throwing | 1 | Throwing Axe |
| One-handed swords | sword | 1 | Iron Sword, Steel Sword, Knight's Sword |
| Two-handed swords | sword | 2 | Two-Handed Sword |
| One-handed axes | axe | 1 | Iron Hatchet, Steel Axe, Battle Axe |
| Two-handed axes | axe | 2 | Great Axe |
| One-handed maces | mace | 1 | Club |
| Two-handed maces | mace | 2 | Great Club |
| Polearms | polearm | 2 | Bill |
| Spears | spear | 2 | Spear |
| Sceptres | mace | 1 | Sceptre |
| Staves | staff | 2 | Gnarled Staff |
| Wands | wand | 1 | Yew Wand |

## Rules

- Fast weapons do less damage per hit than slow ones,
  and a long reach costs a little damage.
- WB's own numbers for a series go before the rules here. The other types are weaker until they are redone.
- One-handed weapons that strike start at less than half the damage per second of two-handed ones.
  WB chose this in December 2026.
  One-handed weapons that shoot or are thrown didn't change: two of them already come near a bow.
- What defines a type holds for all of its weapons together: for example maces vary less in damage than axes, and
  polearms vary most. `tests/weapon_tests.gd` checks this.
- Each type needs its own attributes: strength for axes and maces, strength and dexterity for most swords, polearms, spears,
  crossbows and throwing axes, dexterity for bows and knives, strength and wisdom for sceptres, intelligence
  for staves, intelligence and energy for wands.
- Bows and crossbows take both hands. They, thrown weapons and wands never run out of ammunition, and cost no mana.
- Wands do more damage with the bonus to spell damage, from intelligence. All other weapons use physical damage, from strength.
- Shots always hit what they were aimed at. Walls, tents and trees stop shots and swings; low things, such as fences and barrels, don't.

## A series

A series is one weapon in three grades. Each grade is a weapon of its own in `data/weapons.json`, with the same `series` (the id of
the normal one) and a `grade`: `normal`, `exceptional` or `elite`, in that order. They have their own name, damage, requirements and price.

| Series | Grade | Damage | Speed | Level | Strength | Dexterity |
|--------|-------|--------|-------|-------|----------|-----------|
| Iron Sword | normal | 3-7 | fast | 1 | 12 | 10 |
| Steel Sword | exceptional | 23-31 | fast | 14 | 30 | 22 |
| Knight's Sword | elite | 40-48 | fast | 30 | 65 | 40 |
| Iron Hatchet | normal | 4-9 | normal | 1 | 16 | 8 |
| Steel Axe | exceptional | 27-36 | normal | 13 | 38 | 16 |
| Battle Axe | elite | 46-55 | normal | 31 | 75 | 30 |

WB's rule for how they look: it is the same item, and its beauty and intricacy grow with each grade. So the three share their
shape and size, and the finer ones get better metal, engraving and ornaments. `tools/weapons/one_handed_swords.py` and `one_handed_axes.py` do it with shared parts.

To add a series: put its three weapons in `data/weapons.json`, model them in `tools/weapons`, add their names to `armoury` in
`tools/make_characters.py`, and run `make_weapon_art.py <ids> icon` and `make_characters.py <ids> <one_handed or two_handed>`. Until the
pictures are there, the Iron Sword or the Great Axe is shown. A weapon that is taken away can be replaced in saved characters
with `REPLACED` in `scripts/weapons.gd`.

Skills for swords or axes ask for the `weapon_class` `sword` or `axe`, and those for one-handed ones also that `two_handed` is false.

## Bonuses

`can_roll` says which kinds of random bonuses a type can get. `bonus_kinds` lists the kinds.

- Every weapon: attack properties.
- Sceptres also: more levels in a whole type of skills, and other stats that maces can't have.
- Staves and wands also: spell properties.

## Still open

- Whether staves and wands can also get more levels in a type of skills
- Quivers and ammunition
- Which weapons merchants sell and enemies drop
