class_name Sockets
extends RefCounted
## Sockets in items, the gems and axioms that go in them, and manifestations: axioms in the right order.
## They are in data/sockets.json. An item with sockets has, next to its "id":
## - "sockets": how many it has
## - "inserts": the ids of the gems and axioms in them, in the order they were put in
## - "socket_type": the type of item it is, such as "chest", saved when the first one is put in

const TYPES: Array[String] = ["gem", "axiom"]
const PICTURES := "res://assets/placeholder/items/%s.png"


## The gems and axioms as items, to go in with the others.
static func items_of(rules: Dictionary) -> Dictionary:
	var items := {}
	for kind: String in rules.gems:
		var gem: Dictionary = rules.gems[kind]
		for i: int in rules.gem_qualities.size():
			var quality: Dictionary = rules.gem_qualities[i]
			var id: String = "%s_%s" % [quality.id, kind]
			var bonuses := {}
			for place: String in ["weapon", "armour", "shield"]:
				bonuses[place] = { "gives": gem[place].gives, "values": gem[place]["values"][i] }
			items[id] = _item("%s %s" % [quality.name, gem.name], "gem", quality, bonuses, gem.color, PICTURES % id)
	for kind: String in rules.axioms:
		var axiom: Dictionary = rules.axioms[kind]
		var id: String = kind + "_axiom"
		var bonuses := {}
		for place: String in ["weapon", "armour", "shield"]:
			# A shield takes what armour does, unless the axiom says otherwise.
			var bonus: Dictionary = axiom.get(place, axiom.armour)
			bonuses[place] = { "gives": bonus.gives, "values": bonus["values"] }
		var about := { "level": axiom.level, "common": axiom.common, "price": 500.0 }
		items[id] = _item(axiom.name, "axiom", about, bonuses, "#ffb347", PICTURES % id)
		items[id].concept = axiom.concept
	return items


static func _item(name: String, type: String, about: Dictionary, bonuses: Dictionary, color: String, icon: String) -> Dictionary:
	return {
		"name": name, "type": type, "size": [1.0, 1.0], "price": float(about.price), "level": int(about.level),
		"common": about.common, "bonuses": bonuses, "color": color, "icon": icon,
	}


static func is_insert(about: Dictionary) -> bool:
	return about.get("type") in TYPES


## The most sockets an item can have, 0 for those that never have any.
static func most(rules: Dictionary, about: Dictionary) -> int:
	if rules.is_empty():
		return 0
	if about.type == "weapon":
		return int(rules.most["two_handed" if about.get("two_handed", false) else "one_handed"])
	return int(rules.most.get(about.type, 0))


## Which of a gem's or axiom's bonuses counts in an item of a type.
static func place_of(type: String) -> String:
	return type if type in ["weapon", "shield"] else "armour"


## The id of the manifestation that an item's axioms make, or "". Only a normal item can hold one, with every socket filled.
static func manifestation_of(rules: Dictionary, item: Dictionary) -> String:
	if rules.is_empty() or item.has("rarity") or not item.has("inserts") or item.inserts.size() != int(item.get("sockets", 0)):
		return ""
	for id: String in rules.manifestations:
		var manifestation: Dictionary = rules.manifestations[id]
		var wanted: Array = manifestation.axioms.map(func(axiom: String) -> String: return axiom + "_axiom")
		var found: Array = item.inserts.duplicate()
		# Some don't mind which Axiom went in first.
		if manifestation.get("any_order", false):
			wanted.sort()
			found.sort()
		if item.get("socket_type") in manifestation.on and wanted == found:
			return id
	return ""


## Returns one plain sentence per problem in sockets.json, or nothing when all is well.
static func validate(rules: Dictionary, effects: Dictionary) -> PackedStringArray:
	var found: PackedStringArray = []
	for key: String in ["most", "chance", "gems", "axioms", "manifestations"]:
		if not rules.get(key) is Dictionary:
			found.append("sockets.json: \"%s\" is missing." % key)
	if not rules.get("gem_qualities") is Array:
		found.append("sockets.json: \"gem_qualities\" is missing.")
	if not found.is_empty():
		return found
	var checked: Array = []
	for kind: String in rules.gems:
		for place: String in ["weapon", "armour", "shield"]:
			var bonus: Dictionary = rules.gems[kind].get(place, {})
			for values: Array in bonus.get("values", [[]]):
				checked.append(["%s in %s" % [kind, place], bonus.get("gives", []), values])
	for kind: String in rules.axioms:
		for place: String in ["weapon", "armour"]:
			var bonus: Dictionary = rules.axioms[kind].get(place, {})
			checked.append(["%s in %s" % [kind, place], bonus.get("gives", []), bonus.get("values", [])])
	for id: String in rules.manifestations:
		var manifestation: Dictionary = rules.manifestations[id]
		checked.append([id, manifestation.gives, manifestation["values"]])
		if not manifestation.axioms.all(func(axiom: String) -> bool: return rules.axioms.has(axiom)):
			found.append("sockets.json: %s uses an Axiom that doesn't exist." % id)
	for entry: Array in checked:
		var count := 0
		for effect: String in entry[1]:
			if not effects.has(effect):
				found.append("sockets.json: %s gives \"%s\", which is not in the effects of modifiers.json." % [entry[0], effect])
			else:
				count += ItemModifiers.values_in(effects[effect])
		if entry[1].is_empty() or count != entry[2].size():
			found.append("sockets.json: %s needs one number for each {0} in its effects." % entry[0])
	return found
