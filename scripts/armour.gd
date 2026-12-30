class_name Armour
## Turns data/armour.json into items. Each type is one kind of armour for one slot, and says
## what its pieces share. Each piece adds its own name and numbers.

const CLASSES: Array[String] = ["light", "medium", "heavy"]
const PICTURES := "res://assets/armour/%s.png"
## Shown for a piece whose own picture isn't made yet: the faint shape of its slot.
const STAND_INS := "res://assets/ui/slots/%s.png"
## Shields and cloaks have a stand-in of their own, by type, so that a worn one doesn't look like an empty slot.
const PLACEHOLDERS := "res://assets/placeholder/items/%s.png"


## Every piece as an item, by id, in the order of the file.
static func items_of(rules: Dictionary) -> Dictionary:
	var items := {}
	for type: String in rules.types:
		var shared: Dictionary = rules.types[type].duplicate()
		shared.erase("pieces")
		shared.erase("plural")
		shared.type_name = shared.name
		shared.armour_type = type
		for id: String in rules.types[type].pieces:
			var item := shared.duplicate()
			item.merge(rules.types[type].pieces[id], true)
			item.icon = PICTURES % id
			if not ResourceLoader.exists(item.icon):
				item.icon = PLACEHOLDERS % item.type
				if not ResourceLoader.exists(item.icon):
					item.icon = STAND_INS % item.type
				item.stand_in = true
			items[id] = item
	return items


## Checks what `items_of` needs. The items themselves are checked with all other items.
static func validate(rules: Dictionary, other_items: Dictionary) -> PackedStringArray:
	var found: PackedStringArray = []
	var kinds: Variant = rules.get("bonus_kinds")
	var types: Variant = rules.get("types")
	if not kinds is Dictionary or not types is Dictionary:
		return ["armour.json needs \"bonus_kinds\" and \"types\", both { } blocks."]
	var ids: Array = other_items.keys()
	for type: String in types:
		var about: Variant = types[type]
		if not about is Dictionary or not about.get("name") is String or not about.get("plural") is String \
				or not about.get("type") is String or not about.get("pieces") is Dictionary or about.pieces.is_empty():
			found.append("armour.json: %s needs a \"name\", a \"plural\", a \"type\" and a \"pieces\" { } block." % type)
			continue
		if not about.get("armour_class") in CLASSES:
			found.append("armour.json: %s: \"armour_class\" must be one of: %s." % [type, ", ".join(CLASSES)])
		if not about.get("can_roll") is Array or not about.can_roll.all(func(kind: Variant) -> bool: return kinds.has(kind)):
			found.append("armour.json: %s: \"can_roll\" must be a [ ] list of ids from \"bonus_kinds\"." % type)
		for id: String in about.pieces:
			if not about.pieces[id] is Dictionary:
				found.append("armour.json: %s must be a { } block." % id)
			if id in ids:
				found.append("armour.json: %s: there is already an item with this id." % id)
			ids.append(id)
	return found
