class_name Defence
extends RefCounted
## Decides whether a hit reaches a character. Evasion works like in Path of Exile 1:
## it is weighed against the attacker's accuracy, and an "entropy" counter spreads the
## results evenly, so there are no long streaks of bad luck. Dodge and block are flat chances.

enum { HIT, EVADED, DODGED, BLOCKED }

const ELEMENTS: Array[String] = ["fire", "cold", "lightning"]
const LOWEST_CHANCE_TO_HIT := 5
## Without attacks for this many seconds, the counter starts over.
const RESET_SECONDS := 3.33

var random := RandomNumberGenerator.new()
var _stats: CharacterStats
var _entropy := 0
var _last_attack := -INF


func _init(stats: CharacterStats) -> void:
	_stats = stats


## The chance in percent that an attack is not evaded, from the formula Path of Exile 1 has used since 3.16.
static func chance_to_hit(accuracy: float, evasion: float) -> int:
	var skill := maxf(accuracy, 1.0)
	var chance := 125.0 * skill / (skill + pow(maxf(evasion, 0.0) / 5.0, 0.9))
	return clampi(roundi(chance), LOWEST_CHANCE_TO_HIT, 100)


## An attack with a weapon, claws and so on. `now` is the game time in seconds.
## Evading is tried first, then dodging, then blocking. Only a HIT does damage.
func receive_attack(accuracy: float, now: float) -> int:
	if now - _last_attack > RESET_SECONDS:
		_entropy = random.randi_range(0, 99)
	_last_attack = now
	_entropy += chance_to_hit(accuracy, _stats.total("evasion"))
	if _entropy < 100:
		return EVADED
	_entropy -= 100
	if _happens(_stats.total("dodge")):
		return DODGED
	return BLOCKED if _happens(_stats.total("block")) else HIT


## Spells can't be evaded or dodged, only blocked with spell block.
func receive_spell() -> int:
	return BLOCKED if _happens(_stats.total("spell_block")) else HIT


## What is left of a hit that landed, whether from close by, from afar or from a spell. `damages` says
## how much it does of each type, such as { "physical": 10, "fire": 5 }.
func damage_taken(damages: Dictionary) -> int:
	var sum := 0.0
	for type: String in damages:
		sum += reduce(damages[type], type)
	return roundi(sum)


## What is left of damage of one type: "physical", "fire", "cold", "lightning" or "magic".
## Armour only weakens physical damage and magical shield only the elements. Resistances come on top.
func reduce(damage: float, type: String) -> float:
	if type == "physical":
		return damage * (1.0 - _stats.damage_reduction("armour", damage) / 100.0)
	var left := damage
	if type in ELEMENTS:
		left *= 1.0 - _stats.damage_reduction("magical_shield", damage) / 100.0
	return left * (1.0 - minf(_stats.total(type + "_resistance"), 100.0) / 100.0)


func _happens(percent: float) -> bool:
	return random.randf() * 100.0 < percent
