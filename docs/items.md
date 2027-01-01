# Item rarities and modifiers

WB asked for this in December 2026: rarities like in Diablo 2 and Path of Exile, and random modifiers with tiers that
work mostly like in Path of Exile 1. The numbers, names and chances are first guesses. They are all in
`data/modifiers.json`, and unique items are in `data/uniques.json`.

| Rarity | Colour | Modifiers | Of 1000 drops |
|--------|--------|-----------|---------------|
| Normal | white | none | 600 |
| Magic | blue | 1 or 2: at most one prefix and one suffix | 290 |
| Rare | yellow | 4 to 6: at most three prefixes and three suffixes | 95 |
| Unique | beige, as in Diablo 2 | up to 6, always the same ones, but each still rolls in a range | 15 |
| Legendary | bright purple | WB will design these later | 0 |

Magic find makes everything better than normal more likely.

## Decided by WB

- Magic items have up to 2 modifiers, rare and unique ones up to 6.
- Tiers are a ladder: a higher tier is stronger and rarer. A kind of modifier can have fewer than 10 tiers.
- Modifiers on a weapon change the weapon itself: 100% increased physical damage makes 10-20 into 20-40.
- Weapons can roll physical damage, physical damage with attack speed, attack speed and attack rating.

- Magic, rare and unique items drop **unidentified**. A scroll reveals them.
- There are four things to read: Identification Scroll, Scroll of Town Portal, Book of Identification and Book of Town Portal.

## Identifying

An unidentified item shows its normal name in the colour of its rarity, and nothing about its modifiers. It can be sold or carried but not
worn. Right-click a scroll or book and then click the item. Right-click again to stop. The admin vendor's goods are always identified.

Scrolls stack up to 20. A book holds 20 scrolls of its kind, takes up 1 x 2 spaces and is bought with 5 in it. Scrolls that are picked up or
bought go into a book in the bag first, then onto a stack. An empty book stays and can be filled again. Lucy sells all four
and never runs out. The prices, the 5 scrolls and the chances to drop (`drop_chance`, in percent) are first guesses, in `data/items.json`.

The Skill Reset Scroll takes back all spent skill points, see [classes.md](classes.md). It no longer drops and no merchant sells it.

## How a drop is rolled

First, each scroll and book has its own chance to drop instead of gear. For gear:

1. The rarity, from the `chance` numbers. A unique then picks one from `uniques.json` that fits the level. If none does, the
   item becomes rare.
2. The item. Every weapon type and every kind of armour is equally likely, then every grade that the level allows. Rings are
   4 times as likely as one such type, amulets and charms twice (`drop_weight` in `data/items.json`).
3. How many modifiers, and which. `common` says how often a modifier appears compared to the others.
4. The tier of each. Tier 1 is the best. Every tier has the item level it needs and a `weight`: for physical damage, tier 10
   has 1000 and tier 1 has 24.
5. The number, evenly within the range of the tier.

The item level is that of what dropped it. The best tiers need 60 to 80. An item asks for a character level of 80% of the level of its
best modifier, or for what the item itself requires if that is more.

## What modifiers do

- **On the item itself:** physical damage, added fire, cold and lightning damage, attack speed and critical hit chance on weapons,
  and the percentages of armour, evasion and magical shield. Added damage counts before percentages, and percentages add up.
- Fire, cold and lightning damage is not raised by strength. For now it is simply added to the damage.
- **Attack rating** is accuracy. A character has 100, and 10 more for each level. It does nothing until there are enemies with evasion.
- **Critical hits** happen 5% of the time and do 150% damage. "50% increased" chance makes 5% into 7.5%.
- **More levels of all skills** raise every learned skill, also above 20. Only Frozen Heartbeat does something yet.
- **Area of effect** makes the circle of such skills larger. As in Path of Exile it counts for the area, so 44% more makes it 20% wider.
- A modifier with `needs`, such as `"armour"`, only appears on items that have that.
- Magic items are named after their modifiers, which is what `names` is for: the first is for the worst tiers and the last
  for the best. Rare items get two random words from `rare_names`.

## Changing things

A modifier in `modifiers.json` names in `on` where it can appear: a type of item such as `ring` or `boots`, or a kind of bonus from
`can_roll` of a weapon type (`attack`, `spell`, `support`, `skill_types`). `attack_two_handed` and so on are only for weapons for one or
two hands. `spell_armour` is armour that can roll `spell`. `rolls` has the lowest and highest number for everything in `gives`,
two of them for "Adds {0} to {1}". Put the tiers in order, the best first.

A unique item names the normal item it is made from (`item`), its `level`, how `common` it is among uniques, and its `modifiers`.
"Test Blade" is only there to try them out. `icon` gives one a picture of its own, and `boss_only` keeps it out of
ordinary drops and gambling. Items that characters already have keep their numbers when tiers change. If a modifier is
removed, it disappears from them.

## The Second Toll

The first real unique item, an amulet. WB picked it. The numbers are first guesses.

- A killing blow leaves you at 1 life instead, once every 180 to 240 seconds (rolled; the tooltip shows the time left).
  Nothing can hurt you for 1 second after, so the rest of the same blow doesn't finish you.
- +25 to 40 life, +8 to 12% to fire, cold and lightning resistance, and the 8 vitality of the Garnet Amulet it is made from.
- It asks for level 5, and drops unidentified.
- Only The Corrupted Priest in the Cathedral Cellar drops it, with a 10% chance (`drops` in `data/areas.json`). Magic find
  doesn't change that. It is never found elsewhere or gambled for. The admin vendor shows it.

## Blacksmith's Pride

WB designed it. Heavy chest armour made from the Iron Breastplate (so it has its armour, 5% slower movement and 20 strength
requirement), level 6, +5 strength, +5 vitality.

- **Tempered Resolve:** each hit of physical damage that hurts adds a stack of Temper. A stack is 5% less physical damage
  taken, after armour, up to 5 stacks. All stacks last 3 seconds from the last hit.
- It drops like any unique, from level 6.

The story of a unique item shows in small slanted letters (IM Fell English, `assets/fonts`).

## Jewellery and charms

WB asked for rings, amulets, cloaks, shields and charms. The names and numbers are first guesses. Shields and cloaks are in
[armour.md](armour.md). The others are in `data/items.json`. All pictures are made by `tools/make_jewellery_art.py`.

- **Rings** (8, two can be worn): each gives one thing of its own, such as life, mana or a resistance.
- **Amulets** (7): each raises one attribute.
- **Charms** work while they are identified and in the charm inventory, if the character has their level. They are always
  magic, and have weak modifiers of their own (`charm_...`). The Knucklebone Charm is 1 x 1 with 1 modifier, the Antler
  Charm 1 x 2 with 1 or 2, and the Effigy Charm 1 x 3 with 2. `power` makes the numbers of the bigger ones bigger.

## Still open

- The other unique items, and what makes legendary ones special
- Trinkets don't exist yet

## In the code

`scripts/item_roller.gd` rolls, `scripts/item_modifiers.gd` says what an item's modifiers mean, and `drop_item` in `scripts/area.gd`
puts an item on the ground. A drop is `drop_item(roller.drop(level, magic_find), where)`.
