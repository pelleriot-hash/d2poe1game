# Classes

What WB has decided so far. Anything under "Still open" is WB's to define, so don't fill it in.

A character starts as a base class and chooses a subclass at level 30, from The Lorekeeper, who is in every town. It works the same
for every class, there are no other requirements, and the choice is permanent. WB decided this on 30 December 2026, for now, instead of
the hard trial that was planned before. It is built.
The names and short descriptions the game uses are in `data/classes.json`. The descriptions are the taglines from WB's concept art.

**Gender:** each class has one gender, and it never changes, whatever subclass is chosen.
The Mystic is a woman, also as a Necromancer. The Northborn, Nobleman, Acolyte and Outcast are men.
WB's sheet for the Mystic shows the Necromancer as a man, which is a mistake.

**Looks:** WB's concept art (30 December 2026) shows the subclasses only, and is the guide for them. The base classes in the game are
plainer versions made from what the subclasses share. Their models are in `tools/class_models.py`.

## Learning skills

Each class has five skill tabs, opened with T. All five belong to the base class: WB decided that
subclasses get a window of their own: a second tab at the top of the skill window, which changes the whole window. For the Jökul Warden
it becomes blue and icy. The other subclasses have the usual look and no skills yet.

Every class divides its tabs the same way: three for active skills, one for offensive passives and one for defensive passives.
The order, active skills first, is a guess.

WB also decided that learning skills works like in Diablo 2:

- Each level after the first gives one skill point, to spend in the trees of the class.
- Each row of a tree needs a character level, and an arrow means the skill above has to be learned first.

These numbers follow Diablo 2 and can be changed in `data/skills.json`: rows need level 1, 6, 12, 18, 24 and 30,
a skill takes up to 20 points, and every next point in the same skill needs one more character level.

Only the quest in the cathedral cellar gives a reset, which takes back all skill points and stat points once. Lucy does it. WB decided this on
30 December 2026, instead of three free resets and a rare scroll. The Skill Reset Scroll is still in the game's files and with the test vendor, but no longer drops.
Skills that are no longer learned leave the skill bar.

## Northborn

The first starting class.

| Subclass | What it is |
|----------|------------|
| **Jökul Warden** | Somewhat of a special class, with some different mechanics. Relevant to the lore. |
| **Viking** | A ferocious warrior focusing on melee and ranged combat: swords, axes, maces, mauls, spears, shields and so on. |
| **Runebound** | A rune-oriented seer and mage, based on Nordic lore and related to Odin, rune magic and so on. |

Look: big and bare-armed, with long ash-blond hair, braids and a braided beard, blue war paint and tattoos, a mantle of dark fur with a
silver brooch, crossed leather straps, bracers, wide belts and a torn wool skirt with leather strips. The Jökul Warden adds a wolf pelt, a cloak
and an antler staff, the Viking a bearded axe and a round shield, and the Runebound a hooded cloak and glowing blue runes.

### Frozen Heartbeat

The Jökul Warden's first skill, which WB designed on 30 December 2026 as a cold remake of Static Strike from Path of Exile. The numbers are in
`data/skills.json`. WB's part:

- One hit, and for 5 seconds a circle around the character pulses with damage. Another hit makes it last its full time again.
- 50% of the physical damage becomes cold damage.
- It raises attack rating by 7% at level 1, with bigger steps at higher levels.
- It pulses every 0.76 s at level 1 and every 0.43 s at level 20, for 31% to 50% weapon damage, 1% more for each level.
- 25% chance to chill: 10% slower movement and attacks.
- More area of effect makes the circle larger. Levels above 20, from items, keep improving all of it.

Filled in, so WB may change it: the attack rating steps (131% at level 20), a radius of 2.5 tiles, 2 seconds of chill, that it needs level 30 and a melee weapon
or bare hands, that it costs no mana, and that pulses never miss, can be critical hits and don't go through walls. Wisdom makes the
chill stronger, as it does all debuffs. No monster resists cold yet (`resistances` in `data/monsters.json`), so for now cold and physical damage come to the same.

Starting attributes: 20 strength, 18 dexterity, 20 vitality, 10 energy, 12 charisma, 12 intelligence, 15 wisdom.
Each point of vitality gives 5 life and each point of energy gives 3 mana.

The three active skill tabs are Weapons, Frost and Runes, which WB chose in December 2026.
The five tabs hold 50 drafted skills in `data/skills.json`, with names, descriptions, rows and arrows. They are placeholders:
WB wants them in for now and will redesign them later. They can be learned, but do nothing yet, so don't build what they do.

### Still open

- The Northborn's own lore
- What is different about the Jökul Warden's mechanics, and its part in the lore
- Weapon classes
- The final skills in all five tabs
- The other skills of the Jökul Warden, and those of the Viking and the Runebound
- What armour does
- The real numbers in `data/stats.json`, which are placeholders

## Nobleman

The second starting class.

| Subclass | Theme | Traits |
|----------|-------|--------|
| **Aristocrat** | Authority / Influence | Leadership. Wealth and resources. Retainers and servants. Political influence. Prestige and command. |
| **Duelist** | Precision / Finesse | Rapier and swordsmanship. Critical strikes. Parrying and counterattacks. Evasion and agility. One-on-one combat mastery. |

WB will define the abilities later.
Look: a black coat embroidered in gold, a white cravat and lace cuffs, black gloves and high boots, and a wine red cape with a golden lion
and a fur collar. Dark hair and a trimmed beard. The Aristocrat adds a full fur cloak, a chain of office and a goblet, and the Duelist
an engraved shoulder plate, a cape over one shoulder and a rapier.

Starting attributes: 15 strength, 22 dexterity, 14 vitality, 12 energy, 20 charisma, 15 intelligence, 16 wisdom.
Each point of vitality gives 3 life and each point of energy gives 3 mana.
The Nobleman starts with an Iron Sword, as the rapiers were taken out in January 2027, and a peasant tunic. The three active skill tabs are Swordplay,
Command and Wealth. The skills in them are still to come.

### Still open

- The Nobleman's own lore
- The skills in all five tabs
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

An older screenshot shows the Ascetic as a shaven-headed monk praying in plain, dark robes,
the Crusader in ornate silver and gold plate with a glowing sword and a sun shield, and the Priest in
white and gold vestments, surrounded by golden light.

Look: a shaven, scarred head and a grey beard, a coarse habit with a cowl, a pale cloth with a dark red cross over it, prayer beads with a
cross, a wide belt with a round cross buckle, and linen around the forearms. The Ascetic wears rags and wooden beads and has tattoos, the Crusader
plate and mail under a white surcoat with a red cross, with a flanged mace and a shield, and the Priest a dark hooded robe with gold
embroidery, with a book and a tall cross staff.

Starting attributes: 15 strength, 15 dexterity, 15 vitality, 15 energy, 15 charisma, 15 intelligence, 15 wisdom.
Each point of vitality gives 4 life and each point of energy gives 3 mana.
The Acolyte starts with a club (a one-handed mace) and a peasant tunic. The three active skill tabs are Discipline,
Holy arms and Miracles. The skills in them are still to come.

### Still open

- The Acolyte's own lore, including which god or faith it follows
- The skills in all five tabs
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

An older screenshot shows the Sorceress as a red-haired woman in a hooded, tattered black gown, with fire
in one hand and lightning in the other, and the Necromancer as a dark-haired woman in black robes with a bone shoulder
piece, a skull-topped staff and green magic, surrounded by skeletons.

Look: a woman with long black hair, dark paint running down from her eyes, a violet hooded mantle and cape with gold embroidery and a sun,
a laced corset, and a long dark gown with a belt of charms. The Sorceress has a staff with a violet crystal and violet magic. The Necromancer
wears torn dark rags with a horned skull and bones, with a skull staff and green magic, and is still a woman.

Starting attributes: 12 strength, 14 dexterity, 12 vitality, 25 energy, 15 charisma, 25 intelligence, 25 wisdom.
The Mystic starts with 50 life: 26 of its own, and 2 for each point of vitality. Each point of energy gives 6 mana.
The Mystic starts with a gnarled staff and a peasant tunic. The three active skill tabs are Elements, Death and
Curses. The skills in them are still to come.

### Still open

- A third subclass, maybe later. There are two for now
- The Mystic's own lore
- The skills in all five tabs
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

The older pictures in it show the Assassin as a masked, hooded figure in dark leather and a tattered cloak with a blade in
each hand, the Gambler as a hooded woman in dark robes and gold amulets over a glowing ring of tarot cards, and the
Saboteur as a hooded figure in rough, dark clothes, crouching to place a device beside glowing orange runes.

Look: a dark hood, a torn wine red scarf, layered leather on the shoulders, crossed straps and belts with pouches and knives, bracers, and a
ragged coat and cloak. The Assassin has two curved daggers, the Gambler no hood, a long embroidered coat, tarot cards and dice, and
the Saboteur a mask, a backpack, bombs and traps.

Starting attributes: 15 strength, 30 dexterity, 15 vitality, 10 energy, 15 charisma, 16 intelligence, 12 wisdom.
Each point of vitality gives 3 life and each point of energy gives 3 mana.
Every class can fight with a weapon in each hand (see [stats.md](stats.md)). WB wants the Outcast to have a minor bonus
for it and the Assassin really strong ones on top. The numbers are first guesses:

| Who | Attack speed | Damage | Block | More |
|-----|--------------|--------|-------|------|
| Outcast, in the game now (`dual_wield` in `data/classes.json`) | +5% | +5% | | |
| Assassin, on top of that, once subclasses exist | +15% | +25% | +5% | +50% chance of a critical hit, and every fourth attack strikes with both weapons at once |

The Outcast starts with two short swords and a peasant tunic. The three active skill tabs are Blades, Fate and Traps.
The skills in them are still to come.

### Still open

- The Outcast's own lore, including what they were cast out from
- The skills in all five tabs
- The real numbers of the Assassin's bonuses with two weapons, and when they start, as subclasses can't be chosen yet
- What tarot cards and dice do, and how much is left to chance
- How traps and mines work: how many there can be, and what sets them off
- How the Assassin and the Duelist differ, as both have critical strikes, precision and evasion
