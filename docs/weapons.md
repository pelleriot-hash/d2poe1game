# Weapons

WB asked for these 17 types in December 2026, each with a ladder of named weapons from weak to strong. The two-handed
axes are WB's own list. The other names and all numbers except those of the Short Sword and the Great Axe are first
guesses. Everything is in `data/weapons.json`, one line per weapon.

| Type | Class | Hands | Attack speed | Reach | First damage | Last damage | The last one needs |
|------|-------|-------|--------------|-------|--------------|-------------|--------------------|
| Bows | bow | 2 | normal to very fast | 7.5-10 | 3-7 | 25-58 | 150 dexterity |
| Crossbows | crossbow | 2 | very slow to normal | 8-10 | 5-8 | 60-99 | 80 strength, 100 dexterity |
| Throwing knives | throwing | 1 | fast to very fast | 5-6.5 | 2-4 | 17-35 | 145 dexterity |
| Throwing axes | throwing | 1 | fast | 3.5-4.5 | 2-6 | 18-48 | 95 strength, 65 dexterity |
| Short swords | sword | 1 | fast to very fast | 0.45-0.55 | 2-5 | 29-60 | 65 strength, 80 dexterity |
| Thrusting swords | sword | 1 | very fast | 0.75-0.95 | 2-4 | 31-51 | 150 dexterity |
| Long swords | sword | 1 | normal to fast | 0.65-0.8 | 2-5 | 32-67 | 100 strength, 70 dexterity |
| Two-handed swords | sword | 2 | normal to fast | 0.8-1.05 | 6-13 | 44-115 | 130 strength, 50 dexterity |
| One-handed axes | axe | 1 | slow to fast | 0.45-0.55 | 3-6 | 35-92 | 140 strength |
| Two-handed axes | axe | 2 | normal to fast | 0.65-0.85 | 6-11 | 45-120 | 160 strength |
| One-handed maces | mace | 1 | slow to fast | 0.45-0.55 | 3-5 | 50-72 | 140 strength |
| Two-handed maces | mace | 2 | very slow to normal | 0.7-0.85 | 10-16 | 105-164 | 175 strength |
| Polearms | polearm | 2 | slow to fast | 1.3-1.6 | 4-14 | 24-133 | 125 strength, 65 dexterity |
| Spears | spear | 2 | normal to fast | 1.45-1.8 | 7-10 | 57-73 | 85 strength, 110 dexterity |
| Sceptres | mace | 1 | normal to fast | 0.5-0.55 | 3-4 | 41-55 | 75 strength, 90 wisdom |
| Staves | staff | 2 | normal | 0.9-1 | 5-8 | 40-75 | 145 intelligence |
| Wands | wand | 1 | slow to fast | 6.5-8 | 2-4 | 17-35 | 100 intelligence, 70 energy |

Reach is in tiles, from the edge of the target. For weapons that shoot or are thrown it is how far they fly.

## Rules

- Every type has 15 grades. They need level 1, 4, 8, 12, 16, 20, 25, 30, 35, 40, 45, 50, 56, 62 and 70.
- Each grade does more damage per second than the one before. Fast weapons do less damage per hit than slow ones,
  and a long reach costs a little damage. That is how weapons of one type differ.
- One-handed weapons that strike start at less than half the damage per second of two-handed ones, and catch up with each grade.
  WB chose this in December 2026, so that a weapon in each hand ends at about three quarters of a two-handed weapon.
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

## The grades

- **Bows:** Hunting Bow, Short Bow, Yew Bow, Recurve Bow, Horn Bow, Longbow, Raven Bow, Bone Bow, Warden's Bow, Thorn Bow, Wraith Bow, Siege Longbow, Serpent Bow, Nightfall, Widowmaker
- **Crossbows:** Light Crossbow, Hunter's Crossbow, Iron Crossbow, Heavy Crossbow, Repeating Crossbow, Arbalest, Gatebreaker, Bone Crossbow, Inquisitor's Crossbow, Ballista Crossbow, Vulture, Black Arbalest, Spinebreaker, Gargoyle Crossbow, Last Verdict
- **Throwing knives:** Throwing Knife, Balanced Knife, Fishbone Knife, Throwing Dart, Leaf Blade, Cutpurse, War Dart, Crow's Beak, Throwing Star, Gutting Knife, Bone Shard, Assassin's Knife, Winged Dagger, Viper's Fang, Silent Death
- **Throwing axes:** Throwing Axe, Hatchet, Bearded Hatchet, Tomahawk, Francisca, Raider's Hatchet, Twin Hatchet, Bone Hatchet, Hurlbat, Winged Axe, Skullbiter, Storm Hatchet, Marauder's Axe, Bloodhawk, Gravemaker
- **Short swords:** Short Sword, Gladius, Seax, Falchion, Cinquedea, Cutlass, Leafblade, Baselard, Hooked Sword, Wolf Fang, Grave Blade, Twinfang, Sacrificial Blade, Hellforged Blade, Kingslayer
- **Thrusting swords:** Rapier, Smallsword, Estoc, Duelling Rapier, Needle, Cup-Hilt Rapier, Flamberge Rapier, Tuck, Colichemarde, Nobleman's Rapier, Wasp, Thornblade, Heartseeker, Spider's Leg, Requiem
- **Long swords:** Long Sword, Arming Sword, Broadsword, Northern Sword, Sabre, Knight's Sword, Backsword, Scimitar, Crusader Sword, Rune Sword, Gothic Sword, Executioner's Sword, Bat-Wing Sword, Dread Sword, Oathbreaker
- **Two-handed swords:** Two-Handed Sword, Bastard Sword, Claymore, Longsword of War, Greatsword, Flamberge, Moonblade, Zweihander, Mercenary's Blade, Slab Sword, Wraithblade, Cathedral Sword, Dragonspine, Raven's Wing, Godslayer
- **One-handed axes:** Hand Axe, Bearded Axe, Broad Axe, Spiked Axe, Raiding Axe, Double Axe, Cleaver, War Axe, Crescent Axe, Horned Axe, Saw Axe, Bone Reaver, Berserker's Axe, Gallows Axe, Soulcleaver
- **Two-handed axes:** Great Axe, Executioner's Axe, War Cleaver, Reaver Axe, Headsman, Butcher's Axe, Ravager, Skullsplitter, Bloodletter, Warlord's Axe, Beheader, Doomcleaver, Ironmaul, Frostreaver, Worldsplitter
- **One-handed maces:** Club, Cudgel, Mace, Spiked Club, Flanged Mace, War Hammer, Morning Star, Bell Mace, Knobbed Mace, Bone Mace, Jagged Star, Black Hammer, Skull Mace, Penitent's Mace, Ruinbringer
- **Two-handed maces:** Great Club, Maul, Iron Maul, Great Mace, Sledgehammer, Spiked Maul, War Maul, Tombstone Maul, Great Star, Anvil Hammer, Bonecrusher, Cathedral Maul, Ogre's Hammer, Thunder Maul, Earthshaker
- **Polearms:** Bill, Glaive, Voulge, War Scythe, Halberd, Bardiche, Poleaxe, Fauchard, Guisarme, Lochaber Axe, Crow Bill, Moon Glaive, Grim Scythe, Gatekeeper's Halberd, Harvester
- **Spears:** Spear, Boar Spear, Pike, Trident, Winged Spear, Barbed Spear, Partisan, Awl Pike, Fuscina, Bone Spear, War Fork, Banner Spear, Serpent Spear, Impaler, Saint's Lance
- **Sceptres:** Sceptre, Acolyte's Rod, Chapel Sceptre, Bone Sceptre, Censer Sceptre, Bishop's Sceptre, Star Sceptre, War Sceptre, Relic Sceptre, Raven Sceptre, Sun Sceptre, Martyr's Rod, Inquisitor's Sceptre, Crown Sceptre, Voice of Heaven
- **Staves:** Gnarled Staff, Walking Staff, Quarterstaff, Hermit's Staff, Forked Staff, Lantern Staff, Bone Staff, Rune Staff, Crescent Staff, Serpent Staff, Oracle's Staff, Abbot's Crook, Plague Staff, Witch-Queen's Staff, Worldroot
- **Wands:** Yew Wand, Willow Wand, Bone Wand, Hazel Wand, Crystal Wand, Thorn Wand, Grim Wand, Silver Wand, Raven Wand, Burnt Wand, Petrified Wand, Serpent Wand, Lich Wand, Hollow Wand, Dying Star

## Still open

- Whether staves and wands can also get more levels in a type of skills
- Quivers and ammunition
- Which weapons merchants sell and enemies drop
