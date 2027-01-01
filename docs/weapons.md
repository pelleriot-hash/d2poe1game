# Weapons

WB asked for these 17 types in December 2026. In January 2027 WB decided to redo the weapons class by class, as in
Diablo 2: one base item in three grades (normal, exceptional and a higher one) that share one model. WB designs those,
with a picture and stats for each. Until then each type has only its lowest base. Everything is in `data/weapons.json`,
one line per weapon.

| Type | Class | Hands | Base |
|------|-------|-------|------|
| Bows | bow | 2 | Hunting Bow |
| Crossbows | crossbow | 2 | Light Crossbow |
| Throwing knives | throwing | 1 | Throwing Knife |
| Throwing axes | throwing | 1 | Throwing Axe |
| Short swords | sword | 1 | Short Sword |
| Thrusting swords | sword | 1 | Rapier |
| Long swords | sword | 1 | Long Sword |
| Two-handed swords | sword | 2 | Two-Handed Sword |
| One-handed axes | axe | 1 | Hand Axe |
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
- One-handed weapons that strike start at less than half the damage per second of two-handed ones.
  WB chose this in December 2026.
  One-handed weapons that shoot or are thrown didn't change: two of them already come near a bow.
- What defines a type holds for all of its weapons together: for example maces vary less in damage than axes, and
  polearms vary most. `tests/weapon_tests.gd` checks this.
- Each type needs its own attributes: strength for axes and maces, strength and dexterity for most swords, polearms, spears,
  crossbows and throwing axes, dexterity for bows, rapiers and knives, strength and wisdom for sceptres, intelligence
  for staves, intelligence and energy for wands.
- Bows and crossbows take both hands. They, thrown weapons and wands never run out of ammunition, and cost no mana.
- Wands do more damage with the bonus to spell damage, from intelligence. All other weapons use physical damage, from strength.
- Shots always hit what they were aimed at. Walls, tents and trees stop shots and swings; low things, such as fences and barrels, don't.

## Bonuses

`can_roll` says which kinds of random bonuses a type can get. `bonus_kinds` lists the kinds.

- Every weapon: attack properties.
- Sceptres also: more levels in a whole type of skills, and other stats that maces can't have.
- Staves and wands also: spell properties.

## Still open

- Whether staves and wands can also get more levels in a type of skills
- Quivers and ammunition
- Which weapons merchants sell and enemies drop
