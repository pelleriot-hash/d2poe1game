class_name ItemModifiers
extends RefCounted
## What the rarity and modifiers of an item mean. The lists are in data/modifiers.json and data/uniques.json.
## A rolled item is a Dictionary with, next to its "id":
## - "rarity": an id from "rarities"
## - "level": the item level, which decided how good its modifiers could be
## - "mods": a list of { "id", "tier", "values" }. Tier 1 is the best. Those of a unique item have only "values".
## - "name" for a rare item, and "unique" for a unique one: its id in uniques.json.
## - "unidentified", until a scroll reveals its modifiers. Until then they do nothing.
## An item without these is a normal one.

const NORMAL := "normal"
## The defences an item can have of its own. A "local_" effect with the same name improves only those.
const DEFENCES := ["armour", "evasion", "magical_shield"]
## Effects on the numbers of the item itself, instead of on the character.
const LOCAL := ["local_physical", "local_attack_speed", "local_critical_chance", "local_armour", "local_evasion", "local_magical_shield",
		"added_physical", "added_fire", "added_cold", "added_lightning",
		"flask_recovers", "flask_faster", "flask_instant", "flask_charges", "flask_use", "flask_gain",
		"working_move_speed", "working_attack_speed", "working_armour", "working_evasion", "working_elemental_resistances"]
## Effects with this in front go to the character, but only while a flask works.
const WHILE_WORKING := "working_"
const ELEMENTS := ["fire", "cold", "lightning"]
## Effects that stand for several stats.
const TOGETHER := {
	"all_attributes": ["strength", "dexterity", "charisma", "intelligence", "wisdom", "vitality", "energy"],
	"elemental_resistances": ["fire_resistance", "cold_resistance", "lightning_resistance"],
}
## An item asks for this part of the level of its best modifier.
const LEVEL_NEEDED := 0.8

var rules: Dictionary
var uniques: Dictionary
## data/sockets.json, and the gems and axioms from it as items.
var sockets: Dictionary
var _inserts: Dictionary


func _init(new_rules: Dictionary = {}, new_uniques: Dictionary = {}, new_sockets: Dictionary = {}) -> void:
	rules = new_rules
	uniques = new_uniques
	sockets = new_sockets
	_inserts = {} if sockets.is_empty() else Sockets.items_of(sockets)


## The id of the manifestation in an item, or "".
func manifestation(item: Dictionary) -> String:
	return Sockets.manifestation_of(sockets, item)


## The effect of an item's manifestation, as ItemGlow takes it, or empty.
func effect_of(item: Dictionary) -> Dictionary:
	var made := manifestation(item)
	return {} if made == "" else sockets.manifestations[made].get("effect", {})


## The name of the gem or axiom with this id.
func insert_name(id: String) -> String:
	return _inserts[id].name if _inserts.has(id) else id


## The two numbers in a text like "Adds {0} to {1} fire damage" are 2, and so on.
static func values_in(text: String) -> int:
	return text.count("{")


func rarity(item: Dictionary) -> Dictionary:
	return rules.get("rarities", {}).get(item.get("rarity", NORMAL), {})


func color(item: Dictionary) -> Color:
	# Axioms are a class of their own, outside the rarities.
	if _inserts.get(item.get("id"), {}).get("type") == "axiom":
		return Color(sockets.axiom_color)
	if manifestation(item) != "":
		return Color(sockets.manifestation_color)
	return Color(rarity(item).get("color", "#ffffff"))


func is_unidentified(item: Dictionary) -> bool:
	return item.has("unidentified")


func is_normal(item: Dictionary) -> bool:
	return item.get("rarity", NORMAL) == NORMAL


## Each modifier of an item as { "gives", "values", "tier" }, with tier 0 when it has none.
func modifiers(item: Dictionary) -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	if is_unidentified(item):
		return found
	var mods: Array = item.get("mods", [])
	for i: int in mods.size():
		var gives: Array = uniques[item.unique].modifiers[i].gives if item.has("unique") else rules.modifiers[mods[i].id].gives
		found.append({ "gives": gives, "values": mods[i].values, "tier": int(mods[i].get("tier", 0)) })
	for id: String in item.get("inserts", []):
		if _inserts.has(id):
			var bonus: Dictionary = _inserts[id].bonuses[Sockets.place_of(item.get("socket_type", ""))]
			found.append({ "gives": bonus.gives, "values": bonus["values"], "tier": 0 })
	var completed := manifestation(item)
	if completed != "":
		found.append({ "gives": sockets.manifestations[completed].gives, "values": sockets.manifestations[completed]["values"], "tier": 0 })
	return found


## The sum of everything the modifiers do: a list of values by effect id.
func effects(item: Dictionary) -> Dictionary:
	var sums := {}
	for mod: Dictionary in modifiers(item):
		var next := 0
		for effect: String in mod.gives:
			var sum: Array = sums.get_or_add(effect, [])
			for i: int in values_in(rules.effects[effect]):
				if i == sum.size():
					sum.append(0)
				sum[i] += int(mod.values[next])
				next += 1
	return sums


## What the modifiers give the character, by stat, such as { "life": 20 }. Local ones are left out.
func for_character(item: Dictionary) -> Dictionary:
	var sum := {}
	var all := effects(item)
	for effect: String in all:
		if not effect in LOCAL:
			for stat: String in TOGETHER.get(effect, [effect]):
				sum[stat] = sum.get(stat, 0) + all[effect][0]
	return sum


## What an item adds to its wearer: its own numbers, made better by its local modifiers, and the others.
func adds(item: Dictionary, about: Dictionary) -> Dictionary:
	var sum := for_character(item)
	for id: String in about.get("adds", {}):
		sum[id] = sum.get(id, 0) + int(about.adds[id])
	var all := effects(item)
	for id: String in DEFENCES:
		if sum.has(id) and all.has("local_" + id):
			sum[id] = roundi(sum[id] * (1.0 + all["local_" + id][0] / 100.0))
	return sum


## The numbers of a weapon with its local modifiers: "damage" as [lowest, highest], "elements" with the same for each
## element it has, "speed" to multiply its attack speed with, and "critical", the percent its critical chance goes up.
func weapon(item: Dictionary, about: Dictionary) -> Dictionary:
	var all := effects(item)
	var found := {
		"speed": 1.0 + all.get("local_attack_speed", [0])[0] / 100.0,
		"critical": all.get("local_critical_chance", [0])[0],
		"elements": {},
	}
	if about.has("damage") and not all.has("added_physical") and not all.has("local_physical"):
		found.damage = about.damage
	elif about.has("damage"):
		var added: Array = all.get("added_physical", [0, 0])
		var more: float = 1.0 + all.get("local_physical", [0])[0] / 100.0
		found.damage = [roundi((about.damage[0] + added[0]) * more), roundi((about.damage[1] + added[1]) * more)]
	for element: String in ELEMENTS:
		if all.has("added_" + element):
			found.elements[element] = all["added_" + element]
	return found


## What a flask does with its modifiers: the "kind" it recovers (life or mana), how much it "recovers" in how many "seconds",
## the "charges" it holds and the ones that a drink will "use", and in percent what is "instant" and the "gain" from kills.
func flask(item: Dictionary, about: Dictionary) -> Dictionary:
	var all := effects(item)
	return {
		"kind": about.flask,
		"recovers": roundi(about.recovers * (1.0 + all.get("flask_recovers", [0])[0] / 100.0)),
		"seconds": about.seconds / (1.0 + all.get("flask_faster", [0])[0] / 100.0),
		"charges": int(about.charges) + all.get("flask_charges", [0])[0],
		"use": maxi(1, roundi(about.per_drink * (1.0 - all.get("flask_use", [0])[0] / 100.0))),
		"instant": all.get("flask_instant", [0])[0],
		"gain": all.get("flask_gain", [0])[0],
	}


## What a flask gives the character while it works, such as { "move_speed": 10 }.
func while_working(item: Dictionary) -> Dictionary:
	var sum := {}
	var all := effects(item)
	for effect: String in all:
		if effect.begins_with(WHILE_WORKING):
			var gives := effect.trim_prefix(WHILE_WORKING)
			for stat: String in TOGETHER.get(gives, [gives]):
				sum[stat] = sum.get(stat, 0) + all[effect][0]
	return sum


## The character level an item asks for because of its modifiers.
func level_needed(item: Dictionary) -> int:
	if is_unidentified(item):
		return 1
	if item.has("unique"):
		return int(uniques[item.unique].level)
	var highest := 1
	for mod: Dictionary in item.get("mods", []):
		var tiers: Array = rules.modifiers[mod.id].tiers
		highest = maxi(highest, int(tiers[clampi(int(mod.tier), 1, tiers.size()) - 1].level * LEVEL_NEEDED))
	for id: String in item.get("inserts", []):
		if _inserts.has(id):
			highest = maxi(highest, _inserts[id].level)
	return highest


## The name in the colour of its rarity, such as "Cruel Great Axe of Haste".
func title(item: Dictionary, base_name: String) -> String:
	if is_unidentified(item):
		return base_name
	if item.has("unique"):
		return uniques[item.unique].name
	if item.has("name"):
		return item.name
	if manifestation(item) != "":
		return sockets.manifestations[manifestation(item)].name
	var before := ""
	var after := ""
	for mod: Dictionary in item.get("mods", []):
		var about: Dictionary = rules.modifiers[mod.id]
		var tiers: int = about.tiers.size()
		var from_worst := tiers - clampi(int(mod.tier), 1, tiers)
		var word: String = about.names[from_worst * about.names.size() / tiers]
		if about.kind == "prefix":
			before = word + " "
		else:
			after = " " + word
	return before + base_name + after


## One line of text for each thing the modifiers do, as { "text", "tier" }.
func lines(item: Dictionary) -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	for mod: Dictionary in modifiers(item):
		var next := 0
		for effect: String in mod.gives:
			var text: String = rules.effects[effect]
			var count := values_in(text)
			var values: Array = mod.values.slice(next, next + count).map(func(value: float) -> int: return int(value))
			found.append({ "text": text.format(values), "tier": mod.tier })
			next += count
	return found


## A saved item without anything that no longer exists, so that changing the data files never breaks a character.
func clean(item: Dictionary) -> Dictionary:
	if item.has("sockets") or item.has("inserts"):
		item = _clean_sockets(item)
	# Gems and Axioms have no rarity. Some could get one from the test vendor before.
	if item.has("rarity") and _inserts.has(item.id):
		return { "id": item.id }
	if not item.has("rarity"):
		return item
	var good := item.duplicate(true)
	var mods: Array = good.mods if good.get("mods") is Array else []
	if not good.rarity is String or not rules.get("rarities", {}).has(good.rarity):
		return { "id": item.id }
	if good.has("unique"):
		if not uniques.has(good.unique) or uniques[good.unique].item != item.id:
			return { "id": item.id }
		var wanted: Array = uniques[good.unique].modifiers
		good.mods = []
		for i: int in wanted.size():
			var values: Variant = mods[i].get("values") if i < mods.size() and mods[i] is Dictionary else null
			# A modifier that was added or changed later gets its lowest roll.
			good.mods.append({ "values": values if _fits(wanted[i], values) else wanted[i].rolls.map(func(roll: Array) -> float: return roll[0]) })
		return good
	good.mods = mods.filter(func(mod: Variant) -> bool:
		return mod is Dictionary and mod.get("id") is String and rules.modifiers.has(mod.id) and mod.get("tier") is float \
				and _fits(rules.modifiers[mod.id], mod.get("values")))
	if not good.get("name", "") is String:
		good.erase("name")
	return good


func _clean_sockets(item: Dictionary) -> Dictionary:
	var good := item.duplicate(true)
	if not (good.get("sockets") is float or good.get("sockets") is int) or good.sockets < 1:
		good.erase("sockets")
		good.erase("inserts")
		good.erase("socket_type")
		return good
	good.sockets = int(good.sockets)
	if good.has("inserts"):
		var inserts: Array = good.inserts if good.inserts is Array else []
		good.inserts = inserts.filter(func(id: Variant) -> bool: return id is String and _inserts.has(id)).slice(0, good.sockets)
	if not good.get("socket_type", "") is String:
		good.erase("socket_type")
	return good


## Whether there is a number for everything a modifier gives.
func _fits(mod: Dictionary, values: Variant) -> bool:
	var count := 0
	for effect: String in mod.gives:
		count += values_in(rules.effects[effect])
	return values is Array and values.size() == count and values.all(func(value: Variant) -> bool: return value is float or value is int)
