class_name CharacterStats
extends RefCounted
## The numbers of the character being played. The rules behind them are in data/stats.json.

const ATTRIBUTES: Array[String] = ["strength", "dexterity", "vitality", "energy", "charisma", "intelligence"]
const BONUSES: Array[String] = ["armour", "dodge", "evasion", "block", "spell_block",
		"fire_resistance", "cold_resistance", "lightning_resistance",
		"magic_resistance", "gold_find", "magic_find"]
## The bonuses that are plain numbers. The others are percentages.
const PLAIN_BONUSES: Array[String] = ["armour", "evasion"]

var level := 1
## XP gathered since reaching the current level.
var xp := 0
var attributes: Dictionary[String, int] = {}
var bonuses: Dictionary[String, int] = {}
## What worn items add, by attribute or bonus id. Set it with `wear`.
var worn: Dictionary = {}
var life := 0
var mana := 0
var _rules: Dictionary


func _init(class_data: Dictionary, rules: Dictionary) -> void:
	_rules = rules
	for id: String in ATTRIBUTES:
		attributes[id] = int(class_data.attributes[id])
	for id: String in BONUSES:
		bonuses[id] = int(rules.starting_bonuses[id])
	life = max_life()
	mana = max_mana()


## An attribute or bonus with everything counted, such as total("armour").
func total(id: String) -> int:
	return attributes.get(id, 0) + bonuses.get(id, 0) + int(worn.get(id, 0))


## Call this whenever equipment changes, with the sum of what all worn items add,
## such as { "armour": 5, "vitality": 2 }.
func wear(sum: Dictionary) -> void:
	worn = sum
	life = mini(life, max_life())
	mana = mini(mana, max_mana())


func max_life() -> int:
	return total("vitality") * int(_rules.life_per_vitality)


func max_mana() -> int:
	return total("energy") * int(_rules.mana_per_energy)


## How much more XP the next level takes.
func xp_to_next_level() -> int:
	return level * int(_rules.xp_per_level) - xp
