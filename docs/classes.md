# Classes

What WB has decided so far. Anything under "Still open" is WB's to define, so don't fill it in.

A character starts as a base class and chooses a subclass later in the game.
The names and short descriptions the game uses are in `data/classes.json`.

## Learning skills

Each class has five skill tabs, opened with T. All five belong to the base class: WB decided that
subclasses get a window of their own, which comes later.

Every class divides its tabs the same way: three for active skills, one for offensive passives and one for defensive passives.
The order, active skills first, is a guess.

WB also decided that learning skills works like in Diablo 2:

- Each level after the first gives one skill point, to spend in the trees of the class.
- Each row of a tree needs a character level, and an arrow means the skill above has to be learned first.

These numbers follow Diablo 2 and can be changed in `data/skills.json`: rows need level 1, 6, 12, 18, 24 and 30,
a skill takes up to 20 points, and every next point in the same skill needs one more character level.

Still open: whether spent points can be taken back.

## Northborn

The first starting class.

| Subclass | What it is |
|----------|------------|
| **Jökul Warden** | Somewhat of a special class, with some different mechanics. Relevant to the lore. |
| **Viking** | A ferocious warrior focusing on melee and ranged combat: swords, axes, maces, mauls, spears, shields and so on. |
| **Runebound** | A rune-oriented seer and mage, based on Nordic lore and related to Odin, rune magic and so on. |

Starting attributes: 20 strength, 18 dexterity, 20 vitality, 10 energy, 12 charisma, 12 intelligence, 15 wisdom.
Each point of vitality gives 5 life and each point of energy gives 3 mana.

For now the five skill tabs hold numbered placeholders in `data/skills.json`.

### Still open

- The Northborn's own description, look and lore
- What is different about the Jökul Warden's mechanics, and its part in the lore
- When and how a character chooses a subclass
- Weapon classes
- The names of the three active skill tabs, and the skills in all five
- The skills of the subclasses, in a window of their own
- What armour does
- The real numbers in `data/stats.json`, which are placeholders

## Nobleman

The second starting class.

| Subclass | Theme | Traits |
|----------|-------|--------|
| **Aristocrat** | Authority / Influence | Leadership. Wealth and resources. Retainers and servants. Political influence. Prestige and command. |
| **Duelist** | Precision / Finesse | Rapier and swordsmanship. Critical strikes. Parrying and counterattacks. Evasion and agility. One-on-one combat mastery. |

WB will define the abilities later.
Starting attributes: 15 strength, 22 dexterity, 14 vitality, 12 energy, 20 charisma, 15 intelligence, 16 wisdom.
Each point of vitality gives 3 life and each point of energy gives 3 mana.
The Nobleman starts with no items, and the five skill tabs are empty.

### Still open

- The Nobleman's own description, look and lore
- Starting equipment
- The names of the three active skill tabs, and the skills in all five
- How retainers and servants work: whether they fight, and how many there can be
- What wealth, political influence and prestige do in the game
- How parrying differs from block, and how counterattacks work
- Whether rapiers are their own weapon class or belong to swords

## Acolyte

The third starting class.

Core identity: faith, devotion, spiritual discipline and divine power.
Summed up as: divine devotion, sacred traditions, spiritual power.

| Subclass | Theme |
|----------|-------|
| **Ascetic** | Discipline / Self-mastery |
| **Crusader** | Warfare / Protection |
| **Priest** | Miracles / Divine magic |

WB's notes also mention unarmed combat and bodily enhancement, probably for the Ascetic.

The pictures in the screenshot show the Ascetic as a shaven-headed monk praying in plain, dark robes,
the Crusader in ornate silver and gold plate with a glowing sword and a sun shield, and the Priest in
white and gold vestments, surrounded by golden light.

Starting attributes: 15 strength, 15 dexterity, 15 vitality, 15 energy, 15 charisma, 15 intelligence, 15 wisdom.
Each point of vitality gives 4 life and each point of energy gives 3 mana.
The Acolyte starts with no items, and the five skill tabs are empty.

### Still open

- The Acolyte's own description, look and lore, including which god or faith it follows
- Starting equipment
- The names of the three active skill tabs, and the skills in all five
- What unarmed combat and bodily enhancement do, and which subclass has them
- Whether divine power uses mana or something of its own

## Mystic

The fourth starting class.

Summed up as: arcane forces, supernatural knowledge, mystical power.

| Subclass | What it is |
|----------|------------|
| **Sorceress** | Innate magic, elemental manipulation and raw magical power. |
| **Necromancer** | Death, souls, undead, curses and life manipulation. |

WB has left a third subclass undecided, and there may not be one.

The pictures in WB's screenshot show the Sorceress as a red-haired woman in a hooded, tattered black gown, with fire
in one hand and lightning in the other, and the Necromancer as a dark-haired woman in black robes with a bone shoulder
piece, a skull-topped staff and green magic, surrounded by skeletons.

Starting attributes: 12 strength, 14 dexterity, 12 vitality, 25 energy, 15 charisma, 25 intelligence, 25 wisdom.
The Mystic starts with 50 life: 26 of its own, and 2 for each point of vitality. Each point of energy gives 6 mana.
The Mystic starts with no items, and the five skill tabs are empty.

### Still open

- Whether there is a third subclass, and what it is
- The Mystic's own description, look and lore
- Starting equipment
- The names of the three active skill tabs, and the skills in all five
- Which elements the Sorceress uses (the picture shows fire and lightning)
- How the undead work: whether they follow and fight, and how many there can be
- What curses, souls and life manipulation do

## Outcast

The fifth starting class.

| Subclass | Theme | What it is |
|----------|-------|------------|
| **Assassin** | Dual daggers / Precision / Critical strikes | A lethal close-combat specialist relying on speed, evasion and deadly precision. |
| **Gambler** | Tarot / Occult dice / Causality | Manipulates probability and fate through sinister tarot cards and ominous dice. |
| **Saboteur** | Traps / Mines / Explosives | Controls the battlefield through carefully placed devices, mechanical contraptions and destructive explosives. |

WB's screenshot describes the three subclasses, but not the Outcast itself.

The pictures in it show the Assassin as a masked, hooded figure in dark leather and a tattered cloak with a blade in
each hand, the Gambler as a hooded woman in dark robes and gold amulets over a glowing ring of tarot cards, and the
Saboteur as a hooded figure in rough, dark clothes, crouching to place a device beside glowing orange runes.

Starting attributes: 15 strength, 30 dexterity, 15 vitality, 10 energy, 15 charisma, 16 intelligence, 12 wisdom.
Each point of vitality gives 3 life and each point of energy gives 3 mana.
The Outcast starts with no items, and the five skill tabs are empty.

Every class can fight with a weapon in each hand (see [stats.md](stats.md)). WB wants the Outcast to have a minor bonus
for it and the Assassin really strong ones on top. The numbers are first guesses:

| Who | Attack speed | Damage | Block | More |
|-----|--------------|--------|-------|------|
| Outcast, in the game now (`dual_wield` in `data/classes.json`) | +5% | +5% | | |
| Assassin, on top of that, once subclasses exist | +15% | +25% | +5% | +50% chance of a critical hit, and every fourth attack strikes with both weapons at once |

### Still open

- The Outcast's own description, look and lore, including what they were cast out from
- Starting equipment
- The names of the three active skill tabs, and the skills in all five
- The real numbers of the Assassin's bonuses with two weapons, and when they start, as subclasses can't be chosen yet
- What tarot cards and dice do, and how much is left to chance
- How traps and mines work: how many there can be, and what sets them off
- How the Assassin and the Duelist differ, as both have critical strikes, precision and evasion
