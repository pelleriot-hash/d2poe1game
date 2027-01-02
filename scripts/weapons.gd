class_name Weapons
## Turns data/weapons.json into items. Each type says what its weapons share, and each
## weapon adds its own name, numbers and, if it differs, its own size.

const PICTURES := "res://assets/weapons/%s.png"
## Shown for a weapon whose own pictures aren't made yet: one-handed and two-handed.
const STAND_INS: Array[String] = ["iron_sword", "great_axe"]
## The grades of a series, which is one weapon that gets finer: the same shape and type, with other numbers.
const GRADES: Array[String] = ["normal", "exceptional", "elite"]
## Weapons that are no longer in the game, and what a saved character has instead.
const REPLACED: Dictionary[String, String] = { "short_sword": "iron_sword", "rapier": "iron_sword", "long_sword": "iron_sword", "hand_axe": "iron_hatchet" }


## Every weapon as an item, by id, in the order of the file.
static func items_of(rules: Dictionary) -> Dictionary:
	var items := {}
	for type: String in rules.types:
		var shared: Dictionary = rules.types[type].duplicate()
		shared.erase("weapons")
		shared.erase("plural")
		shared.type_name = shared.name
		shared.type = "weapon"
		shared.weapon_type = type
		for id: String in rules.types[type].weapons:
			var item := shared.duplicate()
			item.merge(rules.types[type].weapons[id], true)
			_add_pictures(item, id)
			items[id] = item
	return items


## The pictures are found by their file names, so new ones only have to be saved. The
## inventory's comes first. Until the one for the hand is there too, a stand-in is held.
static func _add_pictures(item: Dictionary, id: String) -> void:
	var art: String = item.get("art", id)
	var stand_in: String = STAND_INS[1 if item.get("two_handed", false) else 0]
	var has_icon := ResourceLoader.exists(PICTURES % art)
	if not has_icon:
		item.stand_in = true
	item.icon = PICTURES % (art if has_icon else stand_in)
	if not ["_walk", "_attack"].all(func(end: String) -> bool: return ResourceLoader.exists(PICTURES % (art + end))):
		art = stand_in
	item.in_hand = { "walk": PICTURES % (art + "_walk"), "attack": PICTURES % (art + "_attack") }


## Checks what `items_of` needs. The items themselves are checked with all other items.
static func validate(rules: Dictionary, other_items: Dictionary) -> PackedStringArray:
	var found: PackedStringArray = []
	var kinds: Variant = rules.get("bonus_kinds")
	var types: Variant = rules.get("types")
	if not kinds is Dictionary or not types is Dictionary:
		return ["weapons.json needs \"bonus_kinds\" and \"types\", both { } blocks."]
	var ids: Array = other_items.keys()
	for type: String in types:
		var about: Variant = types[type]
		if not about is Dictionary or not about.get("name") is String or not about.get("plural") is String \
				or not about.get("weapons") is Dictionary or about.weapons.is_empty():
			found.append("weapons.json: %s needs a \"name\", a \"plural\" and a \"weapons\" { } block." % type)
			continue
		if not about.get("can_roll") is Array or not about.can_roll.all(func(kind: Variant) -> bool: return kinds.has(kind)):
			found.append("weapons.json: %s: \"can_roll\" must be a [ ] list of ids from \"bonus_kinds\"." % type)
		for id: String in about.weapons:
			if not about.weapons[id] is Dictionary:
				found.append("weapons.json: %s must be a { } block." % id)
			if id in ids:
				found.append("weapons.json: %s: there is already an item with this id." % id)
			ids.append(id)
		_check_series(found, about.weapons)
	return found


## Each series in a type needs every grade once.
static func _check_series(found: PackedStringArray, weapons: Dictionary) -> void:
	var grades := {}
	for id: String in weapons:
		var weapon: Variant = weapons[id]
		if weapon is Dictionary and (weapon.has("series") or weapon.has("grade")):
			grades.get_or_add(weapon.get("series"), []).append(weapon.get("grade"))
	for series: Variant in grades:
		if not series is String or grades[series] != GRADES:
			found.append("weapons.json: the series %s needs one weapon of each \"grade\", in this order: %s." % [series, ", ".join(GRADES)])
