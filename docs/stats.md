# Stats

What WB has decided about levels and attributes. The numbers per point are first guesses, in `data/stats.json`.

Every level gives 5 stat points to spend in the stat window (C).

| Attribute | What it does | Per point now |
|-----------|--------------|---------------|
| Strength | Physical damage, less slowdown from heavy armour | +0.5%, 0.5% less |
| Dexterity | Attack speed, dodge, evasion, block | +0.1%, +0.1%, +0.5% of the evasion on items, +0.1% |
| Vitality | Life | 4 for Northborn |
| Energy | Mana | 3 for Northborn |
| Intelligence | Spell damage | +0.5% |
| Charisma | XP and quest rewards. Will also unlock events, tasks, options and factions. | +0.1%, +0.2% |
| Wisdom | The effect of buffs, curses and other debuffs | +0.5% |

## When something attacks

1. **Evade:** evasion comes from items and is weighed against the attacker's accuracy, with Path of Exile 1's
   formula: `1.25 x accuracy / (accuracy + (evasion / 5) ^ 0.9)` is the chance to be hit, never below 5%.
   A counter spreads the results evenly, so there are no long streaks of bad luck.
2. **Dodge:** if evading failed, a flat chance to avoid all damage.
3. **Block:** if dodging failed, a flat chance to block. It needs an item that gives block, such as a shield.

Dodge, block and spell block stop at 75%. Spells can only be stopped by spell block.

## Still open

- What charisma unlocks: events, tasks, options and factions
- Damage with bare hands, and of the two-handed axe
- The player's own accuracy
- Critical hits. In Path of Exile 1, evasion can also turn a critical hit into a normal one.
- What armour does

## In the code

`scripts/character_stats.gd` has the numbers, `scripts/defence.gd` decides whether a hit lands. Combat, spells and
quests don't exist yet. When they do, they should use `damage`, `attacks_per_second`, `spell_damage_multiplier`,
`buff_multiplier`, `debuff_multiplier`, `gain_xp`, `quest_reward` and `meets` (for "needs 25 charisma").
