class_name CharacterStats
extends RefCounted
## The numbers of the character being played. The rules behind them are in data/stats.json,
## and what vitality and energy give is in data/classes.json.

## The level, XP or spent points changed.
signal progressed

const ATTRIBUTES: Array[String] = ["strength", "dexterity", "charisma", "intelligence", "wisdom", "vitality", "energy"]
const BONUSES: Array[String] = ["armour", "dodge", "evasion", "magical_shield", "block", "spell_block",
		"fire_resistance", "cold_resistance", "lightning_resistance",
		"magic_resistance", "gold_find", "magic_find"]
## The bonuses that are plain numbers. The others are percentages.
const PLAIN_BONUSES: Array[String] = ["armour", "evasion", "magical_shield"]
## What only the modifiers of items give, with their texts in modifiers.json.
const ITEM_BONUSES: Array[String] = ["life", "mana", "life_on_hit", "life_on_kill", "life_steal", "current_life_damage", "no_healing", "mana_on_hit", "accuracy",
		"critical_damage", "attack_speed", "spell_damage", "buff_effect", "debuff_effect", "move_speed", "skill_levels", "area_of_effect", "death_save", "temper",
		"extra_projectiles", "split", "pierce", "chain", "projectile_speed"]
## Stacks of Temper all run out together, this long after the last physical hit.
const TEMPER_SECONDS := 3.0
const TEMPER_MOST := 5
## How long nothing can hurt the character after being saved from death.
const DEATH_SAVE_GRACE := 1.0
## How many percent heavy armour slows its wearer. Only items have it.
const MOVE_PENALTY := "move_penalty"
## What fighting with a weapon in each hand gives, in percent. "dual_wield" in stats.json has it for
## everyone, and a class in classes.json can add its own.
const DUAL_WIELD: Array[String] = ["attack_speed", "damage", "block"]
## What "per_point" in stats.json can raise, and how the stat window says it.
const EFFECTS: Dictionary[String, String] = {
	"physical_damage": "+%s%% physical damage",
	"less_move_penalty": "%s%% less slowdown from heavy armour",
	"attack_speed": "+%s%% attack speed",
	"dodge": "+%s%% chance to dodge",
	"evasion": "+%s%% evasion from items",
	"block": "+%s%% chance to block with a shield or two weapons",
	"spell_damage": "+%s%% spell damage",
	"buff_effect": "+%s%% effect of your buffs",
	"debuff_effect": "+%s%% effect of your curses and debuffs",
	"xp_gain": "+%s%% XP gained",
	"quest_rewards": "+%s%% quest rewards",
}

var level := 1
## XP gathered since reaching the current level.
var xp := 0
## What the class starts with.
var attributes: Dictionary[String, int] = {}
## Stat points put into each attribute.
var spent: Dictionary[String, int] = {}
var bonuses: Dictionary[String, int] = {}
## What worn items add, by attribute or bonus id. Set it with `wear`.
var worn: Dictionary = {}
## The worn weapon: { "class", "damage": [lowest, highest], "speed", "damage_from" }, or empty.
## Modifiers can add "elements", the lowest and highest damage by element, and "critical", how many percent
## its chance of a critical hit goes up.
## "damage_from" is the effect that raises its damage, when that isn't physical damage.
var weapon: Dictionary = {}
## The same for a weapon in the left hand.
var left_weapon: Dictionary = {}
var life := 0
var mana := 0
## Seconds until an item can save from death again, and until the character can be hurt after it did.
var death_save_left := 0.0
var death_save_grace := 0.0
## Stacks of Temper from being hit, and the seconds until they are gone.
var temper := 0
var temper_left := 0.0
var _class: Dictionary
var _rules: Dictionary
## The part of an XP bonus that was too small to be a whole point yet.
var _xp_left_over := 0.0
## Regenerated life and mana that don't make a whole point yet.
var _regenerated := Vector2.ZERO


func _init(class_data: Dictionary, rules: Dictionary) -> void:
	_class = class_data
	_rules = rules
	for id: String in ATTRIBUTES:
		attributes[id] = int(class_data.attributes[id])
		spent[id] = 0
	for id: String in BONUSES:
		bonuses[id] = int(rules.starting_bonuses[id])
	life = max_life()
	mana = max_mana()


## An attribute or bonus with everything counted, such as total("armour").
func total(id: String) -> float:
	var sum := float(attributes.get(id, 0) + spent.get(id, 0) + bonuses.get(id, 0) + int(worn.get(id, 0)))
	match id:
		"evasion":
			sum *= multiplier("evasion")
		"dodge":
			sum += effect("dodge")
		"block":
			sum += dual_wield("block")
			# Without a shield or a second weapon there is nothing to block with.
			sum += effect("block") if sum > 0 else 0.0
	return clampf(sum, 0.0, _rules.caps[id]) if _rules.caps.has(id) else sum


## How many percent the attributes together give to one of the EFFECTS.
func effect(id: String) -> float:
	# Items give some effects directly. Those in BONUSES are counted in `total`.
	var sum := float(worn.get(id, 0)) if id in ITEM_BONUSES else 0.0
	for attribute: String in _rules.per_point:
		sum += total(attribute) * _rules.per_point[attribute].get(id, 0.0)
	return sum


## The same as something to multiply with: 10 percent is 1.1.
func multiplier(id: String) -> float:
	return 1.0 + effect(id) / 100.0


## Call this whenever equipment changes, with the sum of what all worn items add,
## such as { "armour": 5, "vitality": 2 }, and the weapon in each hand.
func wear(sum: Dictionary, new_weapon: Dictionary = {}, new_left_weapon: Dictionary = {}) -> void:
	worn = sum
	weapon = new_weapon
	left_weapon = new_left_weapon
	life = mini(life, max_life())
	mana = mini(mana, max_mana())


func max_life() -> int:
	return int(_class.get("base_life", 0) + total("vitality") * _class.life_per_vitality) + int(worn.get("life", 0))


func max_mana() -> int:
	return int(total("energy") * _class.mana_per_energy) + int(worn.get("mana", 0))


## How much life comes back by itself each second. See "regeneration" in stats.json, in percent of the most.
func life_regeneration() -> float:
	return max_life() * _rules.regeneration.life / 100.0


func mana_regeneration() -> float:
	return max_mana() * _rules.regeneration.mana / 100.0


## Call this as time passes, while the character is alive.
func regenerate(delta: float) -> void:
	# Nothing is saved up while life or mana is full.
	_regenerated.x = _regenerated.x + life_regeneration() * delta if life < max_life() else 0.0
	_regenerated.y = _regenerated.y + mana_regeneration() * delta if mana < max_mana() else 0.0
	life = mini(life + int(_regenerated.x), max_life())
	mana = mini(mana + int(_regenerated.y), max_mana())
	_regenerated -= _regenerated.floor()


func is_dual_wielding() -> bool:
	return not weapon.is_empty() and not left_weapon.is_empty()


## The weapon that an attack with one hand uses. A single weapon is used whichever hand it is in.
func in_hand(left: bool) -> Dictionary:
	return left_weapon if weapon.is_empty() or (left and not left_weapon.is_empty()) else weapon


## One of the DUAL_WIELD bonuses, or 0 without a weapon in each hand.
func dual_wield(id: String) -> int:
	if not is_dual_wielding():
		return 0
	return int(_rules.dual_wield[id]) + int(_class.get("dual_wield", {}).get(id, 0))


## The lowest and highest damage of one attack on average, as the hands take turns.
func average_damage() -> Vector2:
	return (damage(false) + damage(true)) / 2.0


## The lowest and highest damage of one attack. Without a weapon that has damage, that of bare hands.
func damage(left := false) -> Vector2:
	var base := _base_damage(left)
	var sum := Vector2(base[0], base[1]) * _damage_multiplier(left)
	for element: Array in in_hand(left).get("elements", {}).values():
		sum += Vector2(element[0], element[1])
	return sum


## The damage of one hit. Every whole number of the weapon is equally likely. What bonuses
## make of it is rounded up or down by chance: 5.5 is 5 half of the time and 6 the other
## half. That way even a tiny bonus counts.
func roll_damage(critical := false, left := false) -> int:
	var exact := 0.0
	for part: float in roll_damages(critical, left).values():
		exact += part
	return round_by_chance(exact)


## The same before rounding, by type: "physical" and the elements of the weapon.
func roll_damages(critical := false, left := false) -> Dictionary:
	var base := _base_damage(left)
	var times := critical_multiplier() if critical else 1.0
	var found := { "physical": randi_range(int(base[0]), int(base[1])) * _damage_multiplier(left) * times }
	var elements: Dictionary = in_hand(left).get("elements", {})
	for element: String in elements:
		found[element] = randi_range(int(elements[element][0]), int(elements[element][1])) * times
	return found


static func round_by_chance(exact: float) -> int:
	# The tiny extra keeps a result like 2.9999999 from ever being 2.
	return int(exact + 0.000001 + randf() * 0.999999)


## The chance of a critical hit, in percent.
func critical_chance(left := false) -> float:
	return minf(_rules.critical_chance * (1.0 + in_hand(left).get("critical", 0) / 100.0), 100.0)


## What the damage of a critical hit is multiplied with.
func critical_multiplier() -> float:
	return (_rules.critical_damage + int(worn.get("critical_damage", 0))) / 100.0


func roll_critical(left := false) -> bool:
	return randf() * 100.0 < critical_chance(left)


## The attack rating, to weigh against the evasion of an enemy with Defence.chance_to_hit.
## A skill can raise it by some percent.
func accuracy(raised := 0) -> int:
	var plain := int(_rules.accuracy + _rules.accuracy_per_level * (level - 1)) + int(worn.get("accuracy", 0))
	return roundi(plain * (1.0 + raised / 100.0))


## Life that was stolen but doesn't make a whole point yet.
var _stolen := 0.0


## The extra damage on an enemy that has this much life left.
func current_life_damage(enemy_life: int) -> int:
	return ceili(enemy_life * int(worn.get("current_life_damage", 0)) / 100.0)


## For how many seconds a hit stops an enemy from regaining life.
func no_healing_seconds() -> int:
	return int(worn.get("no_healing", 0))


## Call this with the life that an attack takes from an enemy.
func steal_life(damage: int) -> void:
	_stolen += damage * int(worn.get("life_steal", 0)) / 100.0
	var whole := int(_stolen)
	_stolen -= whole
	life = mini(life + whole, max_life())


## Call this for every enemy that dies.
func gain_on_kill() -> void:
	life = mini(life + int(worn.get("life_on_kill", 0)), max_life())


## Call this for every attack that hits something.
func gain_on_hit() -> void:
	life = mini(life + int(worn.get("life_on_hit", 0)), max_life())
	mana = mini(mana + int(worn.get("mana_on_hit", 0)), max_mana())


func _base_damage(left: bool) -> Array:
	return in_hand(left).get("damage", _rules.bare_hands_damage)


func _damage_multiplier(left: bool) -> float:
	return multiplier(in_hand(left).get("damage_from", "physical_damage")) * (1.0 + dual_wield("damage") / 100.0)


## How many percent armour takes off a hit of physical damage, or magical shield off a hit of fire, cold
## or lightning. As in Path of Exile 1, small hits are weakened more than big ones.
func damage_reduction(defence: String, damage_of_hit: float) -> float:
	var points := maxf(0.0, total(defence))
	if points == 0.0:
		return 0.0
	return minf(100.0 * points / (points + _rules.defence_per_damage * maxf(0.0, damage_of_hit)), _rules.caps.damage_reduction)


func attacks_per_second() -> float:
	var speed: float = in_hand(false).get("speed", 1.0)
	if is_dual_wielding():
		speed = (speed + left_weapon.get("speed", 1.0)) / 2.0 * (1.0 + dual_wield("attack_speed") / 100.0)
	return _rules.base_attacks_per_second * speed * multiplier("attack_speed")


func spell_damage_multiplier() -> float:
	return multiplier("spell_damage")


func buff_multiplier() -> float:
	return multiplier("buff_effect")


## For curses and other magic that weakens enemies.
func debuff_multiplier() -> float:
	return multiplier("debuff_effect")


## What walking speed is multiplied with: 1, less in heavy armour, more with movement speed on items.
func move_multiplier() -> float:
	var kept := maxf(0.0, 1.0 - effect("less_move_penalty") / 100.0)
	return (1.0 - clampf(int(worn.get(MOVE_PENALTY, 0)) * kept, 0.0, 90.0) / 100.0) * (1.0 + int(worn.get("move_speed", 0)) / 100.0)


func quest_reward(amount: int) -> int:
	return roundi(amount * multiplier("quest_rewards"))


## Whether the character has at least these attributes, such as { "charisma": 25 }.
## For choices, tasks and events that ask for something.
func meets(needed: Dictionary) -> bool:
	return needed.keys().all(func(id: String) -> bool: return total(id) >= needed[id])


## Whether there is no level left to gain. See "max_level" in stats.json.
func at_max_level() -> bool:
	return level >= int(_rules.max_level)


## How much more XP the next level takes. Nothing at the highest level.
func xp_to_next_level() -> int:
	if at_max_level():
		return 0
	return level * int(_rules.xp_per_level) - xp


## XP earned by playing, which charisma adds to.
func gain_xp(amount: int) -> void:
	# The tiny extra keeps a bonus like 0.99999 from losing a point.
	var earned := amount * multiplier("xp_gain") + _xp_left_over + 0.000001
	_xp_left_over = earned - floorf(earned)
	add_xp(int(earned))


## Adds exactly this much XP, and the levels it is enough for.
func add_xp(amount: int) -> void:
	xp += amount
	while not at_max_level() and xp_to_next_level() <= 0:
		xp -= level * int(_rules.xp_per_level)
		level += 1
	if at_max_level():
		xp = 0
	progressed.emit()


## What dying costs: this many percent of the XP that the whole level takes, but never a level.
## Returns how much was lost.
func lose_xp(percent: float) -> int:
	var lost := mini(xp, int(level * _rules.xp_per_level * percent / 100.0))
	xp -= lost
	progressed.emit()
	return lost


func unspent_points() -> int:
	var used := 0
	for id: String in spent:
		used += spent[id]
	return maxi(0, (level - 1) * int(_rules.points_per_level) - used)


## Puts one stat point in an attribute. Returns whether that was possible.
func spend(id: String) -> bool:
	if unspent_points() == 0 or not spent.has(id):
		return false
	var life_before := max_life()
	var mana_before := max_mana()
	spent[id] += 1
	life += max_life() - life_before
	mana += max_mana() - mana_before
	progressed.emit()
	return true


## Takes all stat points back, to spend them again.
func take_points_back() -> void:
	for id: String in spent:
		spent[id] = 0
	life = mini(life, max_life())
	mana = mini(mana, max_mana())
	progressed.emit()


## Turns a killing blow into 1 life left, if something worn does that and has had its rest. Returns whether it did.
func save_from_death() -> bool:
	var rest := total("death_save")
	if rest <= 0 or death_save_left > 0.0:
		return false
	life = 1
	death_save_left = rest
	death_save_grace = DEATH_SAVE_GRACE
	return true


func advance_death_save(delta: float) -> void:
	death_save_left = maxf(0.0, death_save_left - delta)
	death_save_grace = maxf(0.0, death_save_grace - delta)


## A hit of physical damage, with something worn that tempers. Returns whether it added a stack.
func gain_temper() -> bool:
	if total("temper") <= 0:
		return false
	temper_left = TEMPER_SECONDS
	if temper >= TEMPER_MOST:
		return false
	temper += 1
	return true


func advance_temper(delta: float) -> void:
	temper_left = maxf(0.0, temper_left - delta)
	if temper_left == 0.0:
		temper = 0


## How many percent less physical damage is taken because of Temper.
func temper_reduction() -> float:
	return temper * total("temper")


func to_save() -> Dictionary:
	# Kept, so that leaving the game doesn't ready it again.
	return { "level": level, "xp": xp, "spent": spent, "death_save_left": death_save_left }


## Loads what `to_save` made. Anything that makes no sense counts as nothing.
func restore(saved: Dictionary) -> void:
	level = clampi(_whole(saved.get("level")), 1, int(_rules.max_level))
	var left: Variant = saved.get("death_save_left")
	death_save_left = maxf(0.0, left) if left is float else 0.0
	xp = 0 if at_max_level() else clampi(_whole(saved.get("xp")), 0, level * int(_rules.xp_per_level) - 1)
	var points: Variant = saved.get("spent")
	for id: String in ATTRIBUTES:
		spent[id] = maxi(0, _whole(points.get(id))) if points is Dictionary else 0
	life = max_life()
	mana = max_mana()


static func _whole(value: Variant) -> int:
	return int(value) if value is float or value is int else 0
