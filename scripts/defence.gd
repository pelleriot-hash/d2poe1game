class_name Defence
extends RefCounted
## Decides whether a hit reaches its target. Evasion works like in Path of Exile 1:
## it is weighed against the attacker's accuracy. The levels of the two count as in Diablo 2.
## For hits on the player, an "entropy" counter spreads the
## results evenly, so there are no long streaks of bad luck. Dodge and block are flat chances.

enum { HIT, EVADED, DODGED, BLOCKED }

const ELEMENTS: Array[String] = ["fire", "cold", "lightning"]
## As in Diablo 2, nothing always hits and nothing always misses.
const LOWEST_CHANCE_TO_HIT := 5
const HIGHEST_CHANCE_TO_HIT := 95
## Without attacks for this many seconds, the counter starts over.
const RESET_SECONDS := 3.33

var random := RandomNumberGenerator.new()
var _stats: CharacterStats
var _entropy := 0
var _last_attack := -INF


func _init(stats: CharacterStats) -> void:
	_stats = stats


## The chance in percent that an attack hits. What accuracy gets through evasion is Path of Exile 1's
## formula since 3.16. That is then multiplied with Diablo 2's level factor,
## 2 x attacker level / (attacker level + defender level): 1 between equals, more for the higher of the two.
static func chance_to_hit(accuracy: float, evasion: float, attacker_level := 1, defender_level := 1) -> int:
	var skill := maxf(accuracy, 1.0)
	var chance := 125.0 * skill / (skill + pow(maxf(evasion, 0.0) / 5.0, 0.9))
	# Without any evasion, the whole accuracy gets through and a quarter to spare.
	chance *= 2.0 * attacker_level / float(attacker_level + defender_level)
	return clampi(roundi(chance), LOWEST_CHANCE_TO_HIT, HIGHEST_CHANCE_TO_HIT)


## The average of a number over the kinds of monsters, for "an enemy of your level".
static func _average_of_monsters(key: String) -> float:
	var sum := 0.0
	for kind: String in GameData.monsters:
		sum += GameData.monsters[kind][key]
	return sum / maxi(1, GameData.monsters.size())


static func typical_evasion() -> float:
	return _average_of_monsters("evasion")


## What `scale_to` in monster.gd gives a monster of this level, on average.
static func typical_accuracy(level: int) -> float:
	return _average_of_monsters("accuracy") * (1.0 + GameData.monster_ranks.per_level.accuracy * (level - 1))


## The chance that the character hits an enemy of its own level. A skill can raise the attack rating.
static func chance_to_hit_equal(stats: CharacterStats, raised := 0) -> int:
	return chance_to_hit(stats.accuracy(raised), typical_evasion(), stats.level, stats.level)


## The chance that an enemy of the character's level does not miss by the character's evasion.
static func chance_to_be_hit_equal(stats: CharacterStats) -> int:
	return chance_to_hit(typical_accuracy(stats.level), stats.total("evasion"), stats.level, stats.level)


## An attack with a weapon, claws and so on. `now` is the game time in seconds.
## Evading is tried first, then dodging, then blocking. Only a HIT does damage.
func receive_attack(accuracy: float, now: float, attacker_level := _stats.level) -> int:
	if now - _last_attack > RESET_SECONDS:
		_entropy = random.randi_range(0, 99)
	_last_attack = now
	_entropy += chance_to_hit(accuracy, _stats.total("evasion"), attacker_level, _stats.level)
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
		return damage * (1.0 - _stats.damage_reduction("armour", damage) / 100.0) * (1.0 - _stats.temper_reduction() / 100.0)
	var left := damage
	if type in ELEMENTS:
		left *= 1.0 - _stats.damage_reduction("magical_shield", damage) / 100.0
	return left * (1.0 - minf(_stats.total(type + "_resistance"), 100.0) / 100.0)


func _happens(percent: float) -> bool:
	return random.randf() * 100.0 < percent
