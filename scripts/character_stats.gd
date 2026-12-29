class_name CharacterStats
extends RefCounted
## The numbers of the character being played. The rules behind them are in data/stats.json.

const ATTRIBUTES: Array[String] = ["strength", "dexterity", "vitality", "energy", "charisma", "intelligence"]
## All of these are percentages.
const BONUSES: Array[String] = ["fire_resistance", "cold_resistance", "lightning_resistance",
		"magic_resistance", "gold_find", "magic_find"]

var level := 1
## XP gathered since reaching the current level.
var xp := 0
var attributes: Dictionary[String, int] = {}
var bonuses: Dictionary[String, int] = {}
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


func max_life() -> int:
	return attributes.vitality * int(_rules.life_per_vitality)


func max_mana() -> int:
	return attributes.energy * int(_rules.mana_per_energy)


## How much more XP the next level takes.
func xp_to_next_level() -> int:
	return level * int(_rules.xp_per_level) - xp
