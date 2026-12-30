class_name ItemRoller
extends RefCounted
## Makes the items that drop. Some are scrolls or books. For the others, first the rarity is rolled, then which item it is, then its modifiers.
## The chances are in data/modifiers.json. A modifier can only roll the tiers its item level allows, and
## better tiers have a lower weight, so they are rarer.

var random := RandomNumberGenerator.new()
var _items: Dictionary
var _rules: Dictionary
var _uniques: Dictionary
var _sockets: Dictionary


func _init(items: Dictionary, rules: Dictionary, uniques: Dictionary, sockets: Dictionary = {}) -> void:
	_items = items
	_rules = rules
	_uniques = uniques
	_sockets = sockets


## A random item from something of this level. Magic find is in percent.
## Everything better than normal has to be identified first.
func drop(level: int, magic_find := 0.0) -> Dictionary:
	for id: String in _items:
		if random.randf() * 100.0 < _items[id].get("drop_chance", 0.0):
			return { "id": id }
	for type: String in Sockets.TYPES:
		if random.randf() * 100.0 < _sockets.get(type + "_drop_chance", 0.0):
			var insert := _pick_insert(type, level)
			if insert != "":
				return { "id": insert }
	var item := _drop_gear(level, magic_find)
	if item.has("rarity"):
		item.unidentified = true
	return item


## A piece of gear of at least this rarity, for the stronger monsters.
func drop_at_least(level: int, magic_find: float, lowest: String) -> Dictionary:
	var order := ["normal", "magic", "rare", "unique"]
	var rarity := roll_rarity(magic_find)
	if order.find(rarity) < order.find(lowest):
		rarity = lowest
	var item := _drop_gear(level, magic_find, rarity)
	if item.has("rarity"):
		item.unidentified = true
	return item


func _drop_gear(level: int, magic_find: float, rarity := "") -> Dictionary:
	if rarity == "":
		rarity = roll_rarity(magic_find)
	if rarity == "unique":
		var chances := {}
		for id: String in _uniques:
			if _uniques[id].level <= level and not _uniques[id].get("boss_only", false):
				chances[id] = _uniques[id].common
		if not chances.is_empty():
			return roll_unique(pick(chances), level)
		# Nothing unique exists for this level yet.
		rarity = "rare"
	var id := _pick_base(level)
	# A charm is nothing without its modifiers.
	if _items[id].type == "charm":
		rarity = "magic"
	var item := roll(id, level, rarity)
	if not _sockets.is_empty() and random.randf() * 100.0 < _sockets.chance.get(item.get("rarity", ItemModifiers.NORMAL), 0.0):
		add_sockets(item)
	return item


## Gives an item from 1 to as many sockets as it can have. One with modifiers has fewer. Others get none.
func add_sockets(item: Dictionary) -> void:
	var most := Sockets.most(_sockets, _items[item.id])
	if item.has("rarity"):
		most = mini(most, int(_sockets.get("most_with_modifiers", 0)))
	if most > 0:
		item.sockets = random.randi_range(1, most)


func _pick_insert(type: String, level: int) -> String:
	var chances := {}
	for id: String in _items:
		if _items[id].type == type and _items[id].level <= level:
			chances[id] = _items[id].common
	return "" if chances.is_empty() else pick(chances)


## Magic find makes everything better than normal more likely.
func roll_rarity(magic_find := 0.0) -> String:
	var chances := {}
	for id: String in _rules.rarities:
		chances[id] = _rules.rarities[id].chance * (1.0 if id == ItemModifiers.NORMAL else 1.0 + magic_find / 100.0)
	return pick(chances)


## An item with random modifiers. Normal ones have none, nor do things such as scrolls. Flasks are never rare, as in Path of Exile,
## and neither are charms.
func roll(id: String, level: int, rarity: String) -> Dictionary:
	if rarity == "rare" and _items[id].type in ["flask", "charm"]:
		rarity = "magic"
	if rarity == ItemModifiers.NORMAL or _items[id].has("use") or Sockets.is_insert(_items[id]):
		return { "id": id }
	var about: Dictionary = _rules.rarities[rarity]
	var item := { "id": id, "rarity": rarity, "level": level, "mods": [] }
	var left := int(pick(_items[id].get("mod_counts", about.modifiers)))
	var room := { "prefix": int(about.most_of_a_kind), "suffix": int(about.most_of_a_kind) }
	var possible := possible_modifiers(id, level)
	while left > 0:
		var chances := {}
		for mod: String in possible:
			if room[_rules.modifiers[mod].kind] > 0:
				chances[mod] = _rules.modifiers[mod].common
		if chances.is_empty():
			break
		var chosen: String = pick(chances)
		possible.erase(chosen)
		room[_rules.modifiers[chosen].kind] -= 1
		left -= 1
		var mod := _roll_modifier(chosen, level)
		# A bigger charm has bigger numbers.
		var power: float = _items[id].get("power", 1.0)
		mod.values = mod.values.map(func(value: int) -> int: return roundi(value * power))
		item.mods.append(mod)
	# The ones in the name come first, as in Path of Exile.
	var prefixes: Array = item.mods.filter(func(mod: Dictionary) -> bool: return _rules.modifiers[mod.id].kind == "prefix")
	item.mods = prefixes + item.mods.filter(func(mod: Dictionary) -> bool: return not mod in prefixes)
	if rarity == "rare":
		item.name = _rare_name(_items[id])
	return item


func roll_unique(unique: String, level: int) -> Dictionary:
	var about: Dictionary = _uniques[unique]
	return {
		"id": about.item, "rarity": "unique", "level": level, "unique": unique,
		"mods": about.modifiers.map(func(mod: Dictionary) -> Dictionary: return { "values": _roll_values(mod.rolls) }),
	}


## The level from which a unique item can be had.
func level_of(unique: String) -> int:
	return int(_uniques[unique].level)


## Some unique items only come from a certain boss, and are never found or gambled for anywhere else.
func is_boss_only(unique: String) -> bool:
	return _uniques[unique].get("boss_only", false)


## The ids of the unique versions of an item.
func uniques_of(id: String) -> Array[String]:
	var found: Array[String] = []
	for unique: String in _uniques:
		if _uniques[unique].item == id:
			found.append(unique)
	return found


## The ids of all modifiers an item of this level can get.
func possible_modifiers(id: String, level: int) -> Array[String]:
	var kinds := kinds_of(_items[id])
	var found: Array[String] = []
	for mod: String in _rules.modifiers:
		var about: Dictionary = _rules.modifiers[mod]
		if not about.on.any(func(kind: String) -> bool: return kind in kinds):
			continue
		# "20% more armour" needs an item with armour.
		var base: Dictionary = _items[id]
		if about.has("needs") and not (base.has(about.needs) or base.get("adds", {}).has(about.needs) or about.needs in base.get("can_roll", [])):
			continue
		if about.tiers.any(func(tier: Dictionary) -> bool: return tier.level <= level):
			found.append(mod)
	return found


## What the "on" of a modifier can name: the type of an item, or for weapons each kind of bonus they "can_roll",
## also with "_one_handed" or "_two_handed" behind it. Armour that can roll "spell" is also "spell_armour".
static func kinds_of(about: Dictionary) -> Array[String]:
	var kinds: Array[String] = []
	if about.type != "weapon":
		kinds.append(about.type)
		if "spell" in about.get("can_roll", []):
			kinds.append("spell_armour")
		return kinds
	for kind: String in about.get("can_roll", ["attack"]):
		kinds.append(kind)
		kinds.append(kind + ("_two_handed" if about.get("two_handed", false) else "_one_handed"))
	return kinds


## Each kind of item is equally likely, however many different ones there are, except for those
## with a "drop_weight", which says how many times as likely they are.
func _pick_base(level: int) -> String:
	var types := {}
	for id: String in _items:
		if not _items[id].has("use") and not Sockets.is_insert(_items[id]) and _items[id].get("requires", {}).get("level", 1) <= level:
			types.get_or_add(_items[id].get("type_name", _items[id].type), []).append(id)
	var weights := {}
	for type: String in types:
		weights[type] = _items[types[type][0]].get("drop_weight", 1.0)
	var chosen: Array = types[pick(weights)]
	# Some of a kind are rarer than the others: "drop_share" says how likely each is beside them.
	if not chosen.any(func(id: String) -> bool: return _items[id].has("drop_share")):
		return chosen[random.randi() % chosen.size()]
	var shares := {}
	for id: String in chosen:
		shares[id] = _items[id].get("drop_share", 1.0)
	return pick(shares)


func _roll_modifier(mod: String, level: int) -> Dictionary:
	var tiers: Array = _rules.modifiers[mod].tiers
	var chances := {}
	for i: int in tiers.size():
		if tiers[i].level <= level:
			chances[i] = tiers[i].weight
	var tier: int = pick(chances)
	return { "id": mod, "tier": tier + 1, "values": _roll_values(tiers[tier].rolls) }


func _roll_values(rolls: Array) -> Array:
	return rolls.map(func(roll_: Array) -> int: return random.randi_range(int(roll_[0]), int(roll_[1])))


func _rare_name(about: Dictionary) -> String:
	var names: Dictionary = _rules.rare_names
	var last: Array = names.last.get(about.get("weapon_class", about.type), names.last.other)
	return "%s %s" % [names.first[random.randi() % names.first.size()], last[random.randi() % last.size()]]


## One of the keys. The higher its number compared to the others, the more likely it is.
func pick(chances: Dictionary) -> Variant:
	var sum := 0.0
	for chance: float in chances.values():
		sum += chance
	var at := random.randf() * sum
	var last: Variant = null
	for key: Variant in chances:
		if chances[key] <= 0:
			continue
		last = key
		at -= chances[key]
		if at < 0.0:
			break
	return last
