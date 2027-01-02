# Armour

WB asked for these classes in December 2026. The class is stated on every piece, as on weapons. The names and all
numbers are first guesses. Everything is in `data/armour.json`, one line per piece.

| Armour | Class | First full set | Last full set | First chest needs | Last chest needs |
|--------|-------|----------------|---------------|-------------------|------------------|
| Light | light | 42 evasion | 662 evasion | 17 dexterity | 150 dexterity |
| Magical light, more like robes | light | 42 magical shield, 7 armour, 7 evasion | 662 magical shield, 80 armour, 80 evasion | 16 intelligence | 145 intelligence |
| Medium | medium | 28 evasion, 21 armour | 457 armour, 304 evasion | 9 strength, 11 dexterity | 105 strength, 70 dexterity |
| Heavy | heavy | 45 armour | 695 armour | 20 strength | 175 strength |

## What WB decided

- **Heavy:** big armour, no or low evasion, requires a lot of strength.
- **Medium:** a mix that requires both strength and dexterity. As in Path of Exile 1, a piece with more evasion than
  armour requires more dexterity than strength, and the other way round.
- **Light:** evasion, and highly dexterity focused.
- **Magical light:** low armour and evasion, but it has **magical shield**, which does for elemental damage what armour does
  for physical damage. It can look more like robes.
- Every piece looks unique when worn on the character.

## Rules that are first guesses

- Six slots: helmet, shoulders, chest, gloves, belt and boots. Since January 2027 each kind has only its first
  grade (the medium chest also the Chain Shirt), until WB has designed the new bases. The table above shows the range
  the five grades had.
- Magical light armour requires intelligence.
- Heavy armour slows the wearer: 5% for the chest, 2% for shoulders and boots, 1% for the rest, 12% in all. Strength takes
  some of that away. Medium chest armour slows by 2%. Light armour doesn't.
- The Northborn's Peasant Tunic is light armour. It keeps its 5 armour and has no evasion. It is in `data/items.json`.
- How armour and magical shield weaken a hit is in [stats.md](stats.md).
- `can_roll` says which kinds of random bonuses a type can get. `bonus_kinds` lists the kinds.

`tests/armour_tests.gd` checks that every piece keeps to its class.

## The pieces

- **Light helmets:** Leather Cap, Hunter's Hood, Wolfskin Hood, Raven Mask, Nightstalker Hood
- **Light shoulders:** Leather Mantle, Hunter's Mantle, Wolfskin Mantle, Raven Mantle, Nightstalker Mantle
- **Light chest armour:** Padded Jerkin, Hunter's Leathers, Wolfskin Coat, Raven Coat, Nightstalker's Garb
- **Light gloves:** Leather Gloves, Hunter's Gloves, Wolfskin Gloves, Raven Gloves, Nightstalker Grips
- **Light belts:** Rope Belt, Hunter's Belt, Wolfskin Belt, Raven Sash, Nightstalker Belt
- **Light boots:** Leather Shoes, Hunter's Boots, Wolfskin Boots, Raven Boots, Nightstalker Boots
- **Magical light helmets:** Linen Cowl, Acolyte's Hood, Seer's Circlet, Bone Crown, Archon's Mitre
- **Magical light shoulders:** Linen Shawl, Acolyte's Mantle, Seer's Mantle, Bone Mantle, Archon's Mantle
- **Magical light chest armour:** Linen Robe, Acolyte's Robe, Seer's Robe, Bone Vestment, Archon's Regalia
- **Magical light gloves:** Linen Wraps, Acolyte's Gloves, Seer's Gloves, Bone Gloves, Archon's Gloves
- **Magical light belts:** Cord Belt, Acolyte's Sash, Seer's Sash, Bone Girdle, Archon's Girdle
- **Magical light boots:** Linen Shoes, Acolyte's Sandals, Seer's Slippers, Bone Slippers, Archon's Boots
- **Medium helmets:** Studded Cap, Chain Coif, Raider's Helm, Bone Helm, Warden's Helm
- **Medium shoulders:** Studded Pads, Chain Mantle, Raider's Pads, Bone Pads, Warden's Pauldrons
- **Medium chest armour:** Studded Jerkin, Chain Shirt, Raider's Hauberk, Bone Harness, Warden's Brigandine
- **Medium gloves:** Studded Gloves, Chain Gloves, Raider's Gloves, Bone Grips, Warden's Gloves
- **Medium belts:** Studded Belt, Chain Belt, Raider's Belt, Bone Belt, Warden's Belt
- **Medium boots:** Studded Boots, Chain Boots, Raider's Boots, Bone Boots, Warden's Boots
- **Heavy helmets:** Iron Helm, Soldier's Bascinet, Knight's Great Helm, Gothic Sallet, Dreadplate Helm
- **Heavy shoulders:** Iron Pauldrons, Soldier's Pauldrons, Knight's Pauldrons, Gothic Pauldrons, Dreadplate Pauldrons
- **Heavy chest armour:** Iron Breastplate, Soldier's Plate, Knight's Plate, Gothic Plate, Dreadplate
- **Heavy gloves:** Iron Gauntlets, Soldier's Gauntlets, Knight's Gauntlets, Gothic Gauntlets, Dreadplate Gauntlets
- **Heavy belts:** Iron Girdle, Soldier's Girdle, Knight's Girdle, Gothic Girdle, Dreadplate Girdle
- **Heavy boots:** Iron Greaves, Soldier's Greaves, Knight's Sabatons, Gothic Sabatons, Dreadplate Sabatons

## Shields and cloaks

Both come in the same four kinds and 5 grades, so every piece has a class. All numbers and names are first guesses. The
pictures are made by `tools/make_jewellery_art.py`.

- **Shields** give the defence of their kind and a chance to block, from 14% to 32%. Heavy ones block the most and slow by 2%.
- **Cloaks** go on the back and give about a third of a chest armour's defence. Heavy ones slow by 1%.

## Pictures

Helmets, shoulders, chests, gloves, belts and boots are modelled in `tools/armour` and rendered by
`tools/make_armour_art.py`, in the look of the weapons and a little darker. How they get onto the
characters, and which ones are drawn so far, is in [worn_items.md](worn_items.md).

## Still open

- How shields and cloaks look on the character
- Which armour merchants sell and enemies drop
