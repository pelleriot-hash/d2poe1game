# Sockets, gems, Axioms and Axiomatic Manifestations

WB designed the Axioms for the Metaconceptica theme: fundamental principles, carved into reality itself. An **Axiomatic
Manifestation** is what a completed combination of them makes. Everything is in `data/sockets.json`. The bonuses, numbers and the two
combinations are first proposals.

## The Axioms

The Latin word is the name. All are equally rare for now. Axioms are a class of their own: they are never normal, magic or rare,
and their names have their own orange colour.

| Axiom | Concept | Possible gameplay association | In a weapon now | In armour and shields now |
|-------|---------|-------------------------------|-----------------|---------------------------|
| Vitae | Life | Vitality, regeneration | vitality | life |
| Mortis | Death | Damage, execution | physical damage % | critical damage |
| Ordo | Order | Defence, stability | attack rating | armour |
| Chaos | Chaos | Randomness, volatility | lightning damage, 1 to 20 | magic find |
| Motus | Motion | Speed, movement | attack speed | movement speed |
| Stasis | Stillness | Freezing, immobilisation | cold damage | cold resistance |
| Umbra | Shadow | Concealment, evasion | critical hit chance | dodge |
| Ignis | Flame | Fire, combustion | fire damage | fire resistance |
| Sanguis | Blood | Leech, sacrifice | life for each hit | life for each kill |
| Ruina | Ruin | Decay, destruction | physical damage | magic resistance |
| Spiritus | Spirit | Mana, spiritual power | mana for each hit | mana |
| Vinculum | Binding | Restraint, imprisonment | strength | block |

Freezing, immobilising, execution and decay don't exist in the game yet, so Stasis, Vinculum, Mortis and Ruina give stand-ins.

## The mechanics WB wants

| Mechanic | Description | Built? |
|----------|-------------|--------|
| Conjunction | Combining two or more principles produces a new effect | Yes |
| Opposition | Combining opposing principles creates unusual effects | Duality |
| Resonance | Certain combinations amplify each other | No |
| Corruption | Rare principles can distort ordinary combinations | No |
| Manifestation | A completed combination produces a unique item property | Yes |

WB dropped Transmutation, turning one Axiom into another, as too advanced.

## Manifestations

The right Axioms in a **normal** item with exactly that many sockets, in the order below. The item takes the manifestation's name.

| Manifestation | Axioms | In | Gives on top |
|---------------|--------|----|--------------|
| Duality | Mortis and Vitae, either way round | a weapon | 60% physical damage, 3% life steal, 4 life per hit, 2% of the enemy's current life as damage, and hit enemies regain no life for 5 seconds. Its effect: a faint red and bone rim, with a few embers rising |
| Bastion | Ordo, then Vinculum | body armour | life, armour, block. Its effect: a band of dull gold light that now and then passes over it |

WB designed Duality. Its numbers are first guesses. Enemies don't regenerate yet, so for now "no life regained" only stops the
ones that take life with their blows.

The key that drops test items (H) also drops a short sword and a tunic with 2 sockets, four Axioms and a ruby. The window with every
weapon (G) has a tab with a finished item for each manifestation.

## Sockets and gems

- Only weapons, shields, body armour and helmets have sockets: at most 4 in a two-handed weapon, 3 in a one-handed weapon, shield or
  body armour, and 2 in a helmet.
- Dropped normal items have sockets 25% of the time. Magic items (10%) and rare ones (5%) have at most 1. Unique items have none.
- Click a gem or Axiom and then the item. It stays there for good. The item has to be identified.
- A worn item refuses one that the character hasn't the level for.
- There are six kinds of gem (Ruby, Sapphire, Topaz, Emerald, Amethyst, Onyx), each Rough, Cut or Radiant.

## The look

WB's direction: geometric constructions, circles, intersecting lines and broken symmetry, ancient inscriptions that look almost
mathematical, symbols that appear carved into reality itself, and different materials for different rarities. WB approved the
style: amber symbols carved into dark stone, drawn by `tools/make_axiom_art.py`. All Axioms are equally rare, so they share one
material. The gem pictures are still placeholders.

## In the code

`scripts/sockets.gd` makes the items and finds manifestations, and `scripts/item_modifiers.gd` adds what is in the sockets to the item.
