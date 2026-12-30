# Stats

What WB has decided about levels and attributes. The numbers per point are first guesses, in `data/stats.json`.

Every level gives 5 stat points to spend in the stat window (C). The highest level is 99. Dying costs 5% of the XP
the level needs, never a whole level, and half of the carried gold (`data/stats.json`).

| Attribute | What it does | Per point now |
|-----------|--------------|---------------|
| Strength | Physical damage, less slowdown from heavy armour | +0.5%, 0.5% less |
| Dexterity | Attack speed, dodge, evasion, block | +0.1%, +0.1%, +0.5% of the evasion on items, +0.1% |
| Vitality | Life | 5 for Northborn, 4 for Acolyte, 3 for Nobleman and Outcast, 2 for Mystic |
| Energy | Mana | 6 for Mystic, 3 for the other classes |
| Intelligence | Spell damage | +0.5% |
| Charisma | XP and quest rewards. Will also unlock events, tasks, options and factions. | +0.1%, +0.2% |
| Wisdom | The effect of buffs, curses and other debuffs | +0.5% |

Life and mana come back slowly by themselves: each second 0.25% of the most life and 1% of the most mana (`regeneration` in
`data/stats.json`), in a fight too.

## Chance to hit

The same for the player and for monsters. What accuracy (attack rating) gets through evasion is Path of Exile 1's formula,
`1.25 x accuracy / (accuracy + (evasion / 5) ^ 0.9)`, multiplied with Diablo 2's level factor,
`2 x attacker level / (attacker level + defender level)`. As in Diablo 2 it is never below 5% or above 95%.
An "enemy of your level", as the stat window and the tooltips say it, has the average evasion and accuracy of the
monsters in `data/monsters.json`. The training dummy is always hit.

## When something attacks

1. **Evade:** evasion comes from items and is weighed against the attacker's accuracy and level, see above.
   A counter spreads the results evenly, so there are no long streaks of bad luck.
2. **Dodge:** if evading failed, a flat chance to avoid all damage.
3. **Block:** if dodging failed, a flat chance to block. It needs an item that gives block, such as a shield.

4. **Weaken:** what lands is weakened, each type of damage on its own. **Armour** only weakens physical damage, and
   **magical shield** only fire, cold and lightning, whether from melee, ranged attacks or spells. Both use Path of
   Exile 1's armour formula: `defence / (defence + 5 x damage of the hit)` is the share taken off, at most 90%. So they are
   best against many small hits. After that, resistances take off their percentage. Magic damage is only
   weakened by magic resistance.

Dodge, block and spell block stop at 75%. Spells can only be stopped by spell block.

## When the player attacks

These rules are first guesses.

- A swing takes 1 second divided by attacks per second. The hit lands 40% of the way through.
- Damage is a whole number from the weapon's range, times the bonus from strength. What is left of a point is a
  chance: 5.5 is 5 half of the time and 6 the other half, so every bit of strength counts.
- Every weapon has its own reach (see [weapons.md](weapons.md)). Bare hands reach 0.5 tiles from the edge of the target
  (`attack_reach` in `data/game.json`).
- **A weapon in each hand:** every class can wear a second one-handed weapon in the shield slot. As in Path of Exile 1, attacks
  take turns, starting with the right hand, and each uses the damage, elements and critical chance of its own weapon. The speed is
  the average of both weapons, and 10% faster, with 15% chance to block (`dual_wield` in `data/stats.json`). The Outcast gets a bit more.
  The character walks up until both weapons reach.
- Two weapons that shoot or are thrown go together, and two that don't. One of each doesn't: the weapon that was worn first comes off.
- Walking away breaks off a swing at once. Before the hit it does no damage. After the hit, the next swing still
  waits until this one would have ended.
- 5% of hits are critical and do 150% damage (`critical_chance` and `critical_damage` in `data/stats.json`). Items can raise both,
  see [items.md](items.md).
- Bare hands, and weapons without damage of their own, do 1-2 (`bare_hands_damage` in `data/stats.json`).
- The training dummy can't evade, dodge or block, and it never breaks.

## Still open

- What charisma unlocks: events, tasks, options and factions
- Whether 1-2 is right for bare hands
- Whether dexterity should raise attack rating (accuracy), as in Diablo 2 and Path of Exile. For now only levels and items do.
- In Path of Exile 1, evasion can also turn a critical hit into a normal one.
- Whether resistances have a limit, such as Path of Exile's 75%. For now it is 100%.

## In the code

`scripts/character_stats.gd` has the numbers, `scripts/defence.gd` decides whether a hit on the player lands and what is left of its damage (`damage_taken`, or `reduce` for one type).
Attacks use `roll_damage` and `attacks_per_second`. Enemies, spells and quests don't exist yet. When they do, they should use `spell_damage_multiplier`,
`buff_multiplier`, `debuff_multiplier`, `gain_xp`, `quest_reward` and `meets` (for "needs 25 charisma").
