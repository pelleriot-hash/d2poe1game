extends Node
## Loads everything in the data folder. Game content lives there, not in code.
## Mistakes in those files are collected in `errors` and shown on the main menu.

## The types of items that aren't worn.
const OTHER_TYPES: Array[String] = ["charm", "scroll", "book", "gem", "axiom", "quiver"]

var game: Dictionary = {}
var classes: Dictionary = {}
var areas: Dictionary = {}
## The things that can be attacked. "targets" in areas.json says where they stand.
var targets: Dictionary = {}
## How attributes and levels turn into numbers.
var stats: Dictionary = {}
## The equipment slots, the size of the bag and charm inventory, and the weapon speeds.
var inventory: Dictionary = {}
## Everything that can be carried, with the weapons from weapons.json and the armour from armour.json included.
var items: Dictionary = {}
## The weapon types, and which kinds of bonuses each can get. The weapons in it are in `items` too.
var weapons: Dictionary = {}
## The kinds of armour for each slot, in the same way.
var armour: Dictionary = {}
## The life and mana flasks, and how they are refilled.
var flasks: Dictionary = {}
## The skill tabs of each class, and how large a tab is.
var skills: Dictionary = {}
## The people in the areas: name, look, what they say and what they sell.
var npcs: Dictionary = {}
## The gold and price rules, and the tabs of a merchant's window.
var trade: Dictionary = {}
## The things that can stand in an area, such as tents: picture, shadow, solid space and fire.
var objects: Dictionary = {}
## Where the pictures of the character screens belong. Made by tools/make_menu_art.py.
var menu: Dictionary = {}
## Rarities, and the random modifiers of items with their tiers.
var modifiers: Dictionary = {}
var uniques: Dictionary = {}
## Sockets, gems, axioms and manifestations. The gems and axioms are in `items` too. See scripts/sockets.gd.
var sockets: Dictionary = {}
## The enemies: what they can do, what they leave and how they look.
var monsters: Dictionary = {}
## Where each picture of the monsters lies in their sheets. Written by tools/make_monsters.py.
var monster_sheets: Dictionary = {}
## Hand-made pieces that wild areas are built from.
var places: Dictionary = {}
## The powers and loot of magic, rare and unique monsters.
var monster_ranks: Dictionary = {}
## The quests: who gives them, what they ask and what they give. See scripts/quests.gd.
var quests: Dictionary = {}
var errors: PackedStringArray = []


func _init() -> void:
	game = _load_json("res://data/game.json")
	classes = _load_json("res://data/classes.json")
	areas = _load_json("res://data/areas.json")
	targets = _load_json("res://data/targets.json")
	stats = _load_json("res://data/stats.json")
	inventory = _load_json("res://data/inventory.json")
	items = _load_json("res://data/items.json")
	weapons = _load_json("res://data/weapons.json")
	armour = _load_json("res://data/armour.json")
	flasks = _load_json("res://data/flasks.json")
	modifiers = _load_json("res://data/modifiers.json")
	uniques = _load_json("res://data/uniques.json")
	sockets = _load_json("res://data/sockets.json")
	monsters = _load_json("res://data/monsters.json")
	monster_sheets = _load_json("res://data/monster_sheets.json")
	places = _load_json("res://data/places.json")
	monster_ranks = _load_json("res://data/monster_ranks.json")
	skills = _load_json("res://data/skills.json")
	npcs = _load_json("res://data/npcs.json")
	trade = _load_json("res://data/trade.json")
	objects = _load_json("res://data/objects.json")
	menu = _load_json("res://data/menu.json")
	quests = _load_json("res://data/quests.json")
	if errors.is_empty():
		errors = validate_objects(objects, areas) + Weapons.validate(weapons, items)
	if errors.is_empty():
		items.merge(Weapons.items_of(weapons))
		errors = Armour.validate(armour, items)
	if errors.is_empty():
		items.merge(Armour.items_of(armour))
		errors = Flasks.validate(flasks, items)
	if errors.is_empty():
		errors = Sockets.validate(sockets, modifiers.get("effects", {}))
	if errors.is_empty():
		items.merge(Sockets.items_of(sockets))
		items.merge(Flasks.items_of(flasks))
		for area: Variant in areas.values():
			if area is Dictionary and area.has("objects"):
				area.solids = Scenery.solids_of(area, objects)
				area.walls = Scenery.solids_of(area, objects, true)
		errors = validate(game, classes, areas) + validate_stats(stats) + validate_inventory(inventory, items) + validate_targets(targets, areas)
	if errors.is_empty():
		errors = validate_starting_items(classes, inventory, items) + validate_skills(skills, classes) \
				+ validate_trade(trade, inventory) + validate_npcs(npcs, areas)
	if errors.is_empty():
		errors = validate_stock(npcs, trade, items) + validate_modifiers(modifiers, uniques, items) \
				+ validate_monsters(monsters, monster_sheets) + validate_wilds(areas, places, monsters, objects) \
				+ validate_ranks(monster_ranks, monsters) \
				+ Quests.validate(quests, npcs, areas)


## The area that `id` is built as a part of: the one that "joins" it, or else itself.
func host_of(id: String) -> String:
	for other: String in areas:
		if areas[other].get("joins", "") == id:
			return other
	return id


## An area, ready to be entered. One with a "field" is built from it. One that "joins" such an area
## becomes one map with it, and "zones" says what is where.
func make_area(id: String) -> Dictionary:
	var area: Dictionary = areas[host_of(id)]
	if area.has("joins"):
		return Wilds.join(area, host_of(id), areas[area.joins], area.joins, places, objects, randi(), monster_ranks)
	return Wilds.make(area, places, objects, randi(), monster_ranks) if area.has("field") else area


func _load_json(path: String) -> Dictionary:
	var json := JSON.new()
	if json.parse(FileAccess.get_file_as_string(path)) != OK:
		errors.append("%s, near line %d: %s" % [path, json.get_error_line() + 1, json.get_error_message()])
		return {}
	if not json.data is Dictionary:
		errors.append("%s: the file must start with { and end with }" % path)
		return {}
	return json.data


## The ids of the classes offered for a new character. Hidden ones still work for existing characters.
static func starting_classes(classes_: Dictionary) -> Array[String]:
	var ids: Array[String] = []
	for id: String in classes_:
		if not classes_[id] is Dictionary or not is_same(classes_[id].get("hidden"), true):
			ids.append(id)
	return ids


## Returns one plain sentence per problem, or nothing when all is well.
static func validate(game_: Dictionary, classes_: Dictionary, areas_: Dictionary) -> PackedStringArray:
	var found: PackedStringArray = []
	if not game_.get("title") is String:
		found.append("game.json: \"title\" is missing.")
	if not game_.get("walk_speed") is float or game_.walk_speed <= 0:
		found.append("game.json: \"walk_speed\" must be a number above 0.")
	if not game_.get("even_speed") is float or game_.even_speed < 0 or game_.even_speed > 1:
		found.append("game.json: \"even_speed\" must be a number from 0 to 1.")
	if not game_.get("attack_reach") is float or game_.attack_reach <= 0:
		found.append("game.json: \"attack_reach\" must be a number above 0.")
	if not game_.get("camera_zoom") is float or game_.camera_zoom <= 0:
		found.append("game.json: \"camera_zoom\" must be a number above 0.")
	if not game_.get("test_keys", false) is bool:
		found.append("game.json: \"test_keys\" must be true or false.")
	if not areas_.has(game_.get("starting_area")):
		found.append("game.json: \"starting_area\" does not match any area in areas.json.")
	if classes_.is_empty():
		found.append("classes.json: there are no classes.")
	elif starting_classes(classes_).is_empty():
		found.append("classes.json: every class is hidden, so no character can be created.")
	for id: String in classes_:
		var entry: Variant = classes_[id]
		if not entry is Dictionary:
			found.append("classes.json: %s must be a { } block." % id)
			continue
		for key: String in ["name", "description", "sprite", "tint"]:
			if not entry.get(key) is String:
				found.append("classes.json: %s has no \"%s\"." % [id, key])
		for sheet: String in ["sprite", "attack_sprite", "two_handed_sprite", "two_handed_attack_sprite"]:
			_check_image(found, "classes.json: " + id, entry.get(sheet))
		if entry.has("idle_sprite"):
			for sheet: String in ["idle_sprite", "two_handed_idle_sprite"]:
				_check_image(found, "classes.json: " + id, entry.get(sheet))
		if entry.has("stroll_sprite"):
			for sheet: String in ["stroll_sprite", "two_handed_stroll_sprite"]:
				_check_image(found, "classes.json: " + id, entry.get(sheet))
		if not entry.get("hidden", false) is bool:
			found.append("classes.json: %s needs \"hidden\" to be true or false." % id)
		_check_whole_numbers(found, "classes.json: %s, \"attributes\"" % id, entry.get("attributes"), CharacterStats.ATTRIBUTES)
		_check_whole_numbers(found, "classes.json: %s" % id, entry, ["life_per_vitality", "mana_per_energy"], 1)
		if entry.has("base_life"):
			_check_whole_numbers(found, "classes.json: %s" % id, entry, ["base_life"])
		if entry.has("dual_wield"):
			_check_whole_numbers(found, "classes.json: %s, \"dual_wield\"" % id, entry.dual_wield, CharacterStats.DUAL_WIELD)
		_check_subclasses(found, "classes.json: " + id, entry.get("subclasses", {}))
	for id: String in areas_:
		if areas_[id] is Dictionary:
			_check_area(found, "areas.json: " + id, areas_[id])
		else:
			found.append("areas.json: %s must be a { } block." % id)
	return found


static func validate_objects(objects_: Dictionary, areas_: Dictionary) -> PackedStringArray:
	var found: PackedStringArray = []
	for id: String in objects_:
		var where := "objects.json: " + id
		var thing: Variant = objects_[id]
		if not thing is Dictionary or not _is_box(thing.get("space")):
			found.append("%s needs a \"space\", like [-0.5, -0.5, 0.5, 0.5]." % where)
			continue
		if not thing.get("solid", []) is Array or not thing.get("solid", []).all(_is_box):
			found.append("%s: \"solid\" must be a [ ] list of boxes, like [[-0.5, -0.5, 0.5, 0.5]]." % where)
		if thing.has("indoors") and not _is_box(thing.indoors):
			found.append("%s: \"indoors\" must be a box, like [-2, -2, 2, 2]." % where)
		if not thing.get("low", false) is bool:
			found.append("%s: \"low\" must be true or false." % where)
		if not thing.get("stash", false) is bool:
			found.append("%s: \"stash\" must be true or false." % where)
		elif thing.get("stash", false):
			_check_image(found, where, thing.get("open_image"))
		if not thing.get("parts", []) is Array:
			found.append("%s: \"parts\" must be a [ ] list." % where)
			continue
		for part: Variant in Scenery.parts_of(thing):
			if not part is Dictionary or not part.get("sort", "middle") in ["front", "middle", "back"]:
				found.append("%s: every part must be a { } block, with \"sort\" front, middle or back." % where)
				continue
			_check_image(found, where, part.get("image"))
			if part.has("space") and not _is_box(part.space):
				found.append("%s: a part's \"space\" must be a box, like [-2, -2, 2, 2]." % where)
			if part.get("image") is String:
				var folder := "res://assets/camp/sharp/" if Scenery.is_only_sharp(part.image) else "res://assets/camp/"
				var known := Scenery.sharp_origins() if Scenery.is_only_sharp(part.image) else Scenery.origins()
				if not known.has(part.image.get_file().get_basename()):
					found.append("%s: %s is not in %sorigins.json." % [where, part.image, folder])
		if thing.has("fire"):
			var fire: Variant = thing.fire
			if not fire is Dictionary or not fire.get("height") is float or not fire.get("light") is float \
					or not fire.get("strength") is float or not fire.get("color") is String:
				found.append("%s: \"fire\" needs \"height\", \"light\", \"strength\" and \"color\"." % where)
			elif fire.has("image"):
				_check_image(found, where, fire.image)
			if fire is Dictionary and fire.has("offset") and not _are_numbers(fire.offset, -1000):
				found.append("%s: the \"offset\" of a \"fire\" must be two numbers, like [0.2, 0.0]." % where)
		if thing.has("foot") and not (thing.foot is Array and thing.foot.size() == 4):
			found.append("%s: \"foot\" must be a line, like [-1, -0.2, 1, 0.2]." % where)
	for id: String in areas_:
		if not areas_[id] is Dictionary or not areas_[id].has("objects"):
			continue
		if not areas_[id].objects is Array:
			found.append("areas.json: %s: \"objects\" must be a [ ] list." % id)
			continue
		for placed: Variant in areas_[id].objects:
			if not placed is Dictionary or not objects_.has(placed.get("id")) or not _are_numbers(placed.get("at"), -1000):
				found.append("areas.json: %s: every one of \"objects\" needs an \"id\" from objects.json and an \"at\", like [6.5, 10.5]. Wrong: %s" % [id, placed])
	return found


static func _is_box(value: Variant) -> bool:
	return value is Array and value.size() == 4 and value.all(func(number: Variant) -> bool: return number is float) \
			and value[0] < value[2] and value[1] < value[3]


static func validate_stats(stats_: Dictionary) -> PackedStringArray:
	var found: PackedStringArray = []
	_check_whole_numbers(found, "stats.json", stats_, ["xp_per_level", "points_per_level", "max_level"], 1)
	_check_whole_numbers(found, "stats.json, \"caps\"", stats_.get("caps"), ["dodge", "block", "spell_block", "damage_reduction"])
	_check_whole_numbers(found, "stats.json", stats_, ["defence_per_damage"], 1)
	_check_whole_numbers(found, "stats.json", stats_, ["critical_chance", "critical_damage", "accuracy", "accuracy_per_level"])
	var regeneration: Variant = stats_.get("regeneration")
	if not regeneration is Dictionary or not ["life", "mana"].all(func(key: String) -> bool:
			return regeneration.get(key) is float and regeneration[key] >= 0):
		found.append("stats.json: \"regeneration\" needs \"life\" and \"mana\", 0 or more.")
	if not stats_.get("base_attacks_per_second") is float or stats_.base_attacks_per_second <= 0:
		found.append("stats.json: \"base_attacks_per_second\" must be a number above 0.")
	if not _are_numbers(stats_.get("bare_hands_damage"), 0, true) or stats_.bare_hands_damage[0] > stats_.bare_hands_damage[1]:
		found.append("stats.json: \"bare_hands_damage\" must be the lowest and highest damage, like [1, 2].")
	_check_whole_numbers(found, "stats.json, \"dual_wield\"", stats_.get("dual_wield"), CharacterStats.DUAL_WIELD)
	var per_point: Variant = stats_.get("per_point")
	if not per_point is Dictionary:
		found.append("stats.json: \"per_point\" must be a { } block.")
	else:
		for id: String in per_point:
			if not id in CharacterStats.ATTRIBUTES or not per_point[id] is Dictionary:
				found.append("stats.json, \"per_point\": \"%s\" must be an attribute with a { } block." % id)
				continue
			for effect: String in per_point[id]:
				if not CharacterStats.EFFECTS.has(effect):
					found.append("stats.json, \"per_point\": %s has \"%s\", which is not a known effect." % [id, effect])
				elif not per_point[id][effect] is float or per_point[id][effect] < 0:
					found.append("stats.json, \"per_point\": %s, \"%s\" must be a number, 0 or higher." % [id, effect])
	_check_whole_numbers(found, "stats.json, \"starting_bonuses\"", stats_.get("starting_bonuses"), CharacterStats.BONUSES, -100)
	return found


static func validate_targets(targets_: Dictionary, areas_: Dictionary) -> PackedStringArray:
	var found: PackedStringArray = []
	for id: String in targets_:
		var about: Variant = targets_[id]
		if not about is Dictionary or not about.get("name") is String or not about.get("size") is float or about.size <= 0:
			found.append("targets.json: %s needs a \"name\", an \"image\" and a \"size\" above 0." % id)
			continue
		_check_image(found, "targets.json: " + id, about.get("image"))
		if about.has("shadow"):
			_check_image(found, "targets.json: " + id, about.shadow)
	for id: String in areas_:
		var placed: Variant = areas_[id].get("targets", []) if areas_[id] is Dictionary else []
		if not placed is Array:
			found.append("areas.json: %s: \"targets\" must be a [ ] list." % id)
			continue
		for entry: Variant in placed:
			if not entry is Dictionary or not targets_.has(entry.get("id")) or not _are_numbers(entry.get("at"), 0):
				found.append("areas.json: %s: every target needs an \"id\" from targets.json and an \"at\", like [4.5, 13]." % id)
	return found


static func validate_inventory(rules: Dictionary, items_: Dictionary) -> PackedStringArray:
	var found: PackedStringArray = []
	_check_whole_numbers(found, "inventory.json", rules, ["cell_pixels", "stash_gold"], 1)
	for grid: String in Inventory.GRIDS:
		if not _are_numbers(rules.get(grid), 1, true):
			found.append("inventory.json: \"%s\" must be two whole numbers, like [12, 8]." % grid)
	var speeds: Variant = rules.get("attack_speeds")
	if not speeds is Dictionary:
		found.append("inventory.json: \"attack_speeds\" must be a { } block.")
	else:
		for id: String in speeds:
			if not speeds[id] is Dictionary or not speeds[id].get("name") is String \
					or not speeds[id].get("multiplier") is float or speeds[id].multiplier <= 0:
				found.append("inventory.json: attack speed %s needs a \"name\" and a \"multiplier\" above 0." % id)
	var types: Array = []
	types.append_array(OTHER_TYPES)
	if not rules.get("slots") is Dictionary:
		found.append("inventory.json: \"slots\" must be a { } block.")
	else:
		for id: String in rules.slots:
			var slot: Variant = rules.slots[id]
			if not slot is Dictionary or not slot.get("name") is String or not slot.get("accepts") is String \
					or not _are_numbers(slot.get("at"), 0) or not _are_numbers(slot.get("size"), 0.5):
				found.append("inventory.json: slot %s needs \"name\", \"accepts\", \"at\" and \"size\"." % id)
			else:
				types.append(slot.accepts)
	if not found.is_empty():
		return found
	for id: String in items_:
		_check_item(found, id, items_[id], rules, types)
	return found


static func _check_item(found: PackedStringArray, id: String, item: Variant, rules: Dictionary, types: Array) -> void:
	var file := "items.json"
	if item is Dictionary and item.has("weapon_type"):
		file = "weapons.json"
	elif item is Dictionary and item.has("armour_type"):
		file = "armour.json"
	elif item is Dictionary and item.has("flask"):
		file = "flasks.json"
	var where := "%s: %s" % [file, id]
	if not item is Dictionary:
		found.append("%s must be a { } block." % where)
		return
	if not item.get("name") is String:
		found.append("%s has no \"name\"." % where)
	if not item.get("type") in types:
		found.append("%s: \"type\" must be one that a slot in inventory.json accepts, or one of: %s." % [where, ", ".join(OTHER_TYPES)])
	var grid: String = "charms" if is_same(item.get("type"), "charm") else "bag"
	if not _are_numbers(item.get("size"), 1, true) or item.size[0] > rules[grid][0] or item.size[1] > rules[grid][1]:
		found.append("%s: \"size\" must be two whole numbers, like [2, 3], that fit in the inventory." % where)
	if is_same(item.get("type"), "weapon") and not item.get("weapon_class") is String:
		found.append("%s has no \"weapon_class\", like \"sword\"." % where)
	if not item.get("two_handed", false) is bool:
		found.append("%s needs \"two_handed\" to be true or false." % where)
	if item.has("damage") and (not _are_numbers(item.damage, 0, true) or item.damage[0] > item.damage[1]):
		found.append("%s: \"damage\" must be the lowest and highest damage, like [2, 5]." % where)
	if item.has("attack_speed") and not rules.attack_speeds.has(item.attack_speed):
		found.append("%s: \"attack_speed\" must be one of: %s." % [where, ", ".join(rules.attack_speeds.keys())])
	if item.has("reach") and (not item.reach is float or item.reach <= 0):
		found.append("%s: \"reach\" must be a number of tiles above 0." % where)
	if item.has("projectile") and (not item.projectile in Projectile.KINDS or not item.get("projectile_speed") is float or item.projectile_speed <= 0):
		found.append("%s: \"projectile\" must be one of: %s. It needs a \"projectile_speed\" above 0." % [where, ", ".join(Projectile.KINDS)])
	if item.has("damage_from") and not CharacterStats.EFFECTS.has(item.damage_from):
		found.append("%s: \"damage_from\" must be an effect, like \"spell_damage\"." % where)
	if item.get("type") in ["scroll", "book"]:
		if not item.get("use") in Inventory.USES:
			found.append("%s: \"use\" must be one of: %s." % [where, ", ".join(Inventory.USES)])
		_check_whole_numbers(found, where, item, ["holds"], 1)
		if not _is_above(item.get("drop_chance", 0.0), 0, true):
			found.append("%s: \"drop_chance\" must be a percentage." % where)
	if item.has("price"):
		_check_whole_numbers(found, where, item, ["price"], 1)
	var needs: Variant = item.get("requires", {})
	if not needs is Dictionary:
		found.append("%s: \"requires\" must be a { } block." % where)
	else:
		for id_: String in needs:
			if not (id_ in CharacterStats.ATTRIBUTES or id_ == Inventory.LEVEL) or not needs[id_] is float:
				found.append("%s: \"requires\" must be attributes or \"level\" with a number, like { \"strength\": 20 }." % where)
	var adds: Variant = item.get("adds", {})
	if not adds is Dictionary:
		found.append("%s: \"adds\" must be a { } block." % where)
	else:
		for bonus: String in adds:
			if not (bonus in CharacterStats.ATTRIBUTES or bonus in CharacterStats.BONUSES or bonus in CharacterStats.ITEM_BONUSES or bonus == CharacterStats.MOVE_PENALTY):
				found.append("%s: \"adds\" has \"%s\", which is not a known stat." % [where, bonus])
			elif not adds[bonus] is float or adds[bonus] != floorf(adds[bonus]):
				found.append("%s: \"%s\" must be a whole number." % [where, bonus])
	_check_image(found, where, item.get("icon"))
	if is_same(item.get("type"), "weapon"):
		# WB's rule: every weapon is seen in the hand, looking the same as in the inventory.
		var in_hand: Variant = item.get("in_hand")
		if in_hand is Dictionary:
			_check_image(found, where, in_hand.get("walk"))
			_check_image(found, where, in_hand.get("attack"))
		else:
			found.append("%s needs \"in_hand\" with a \"walk\" and an \"attack\" picture." % where)


static func validate_starting_items(classes_: Dictionary, rules: Dictionary, items_: Dictionary) -> PackedStringArray:
	var found: PackedStringArray = []
	for id: String in classes_:
		var worn: Variant = classes_[id].get("starting_equipment", {})
		var bag: Variant = classes_[id].get("starting_bag", [])
		if not worn is Dictionary or not bag is Array:
			found.append("classes.json: %s: \"starting_equipment\" must be a { } block and \"starting_bag\" a [ ] list." % id)
			continue
		for slot: String in worn:
			if not rules.slots.has(slot) or not items_.has(worn[slot]) or not Inventory.fits_slot(rules.slots[slot], items_[worn[slot]]):
				found.append("classes.json: %s can't start with %s in the slot %s." % [id, worn[slot], slot])
		for item: Variant in bag:
			if not items_.has(item):
				found.append("classes.json: %s starts with %s, which is not in items.json." % [id, item])
	return found


static func validate_skills(rules: Dictionary, classes_: Dictionary) -> PackedStringArray:
	var found: PackedStringArray = []
	_check_whole_numbers(found, "skills.json", rules, ["columns", "rows", "points_per_level", "max_points"], 1)
	if not rules.get("classes") is Dictionary:
		found.append("skills.json: \"classes\" must be a { } block.")
	if not rules.get("tabs") is Array or rules.tabs.is_empty() or not rules.tabs.all(func(tab: Variant) -> bool:
			return tab is Dictionary and tab.get("name") is String and tab.get("passive") is bool):
		found.append("skills.json: \"tabs\" must be a [ ] list, each with a \"name\" and \"passive\" true or false.")
	var levels: Variant = rules.get("row_levels")
	if not _are_whole_levels(levels, rules.get("rows")):
		found.append("skills.json: \"row_levels\" must be a [ ] list with one whole number, 1 or higher, for each row.")
	_check_whole_numbers(found, "skills.json", rules, ["subclass_level"], 1)
	var subclass_levels: Variant = rules.get("subclass_row_levels")
	if not _are_whole_levels(subclass_levels, rules.get("rows")):
		found.append("skills.json: \"subclass_row_levels\" must be a [ ] list with one whole number, 1 or higher, for each row.")
	if not rules.get("subclasses") is Dictionary:
		found.append("skills.json: \"subclasses\" must be a { } block.")
	if not found.is_empty():
		return found
	_check_subclass_skills(found, rules, classes_)
	for class_id: String in rules.classes:
		var where := "skills.json: " + class_id
		var tabs: Variant = rules.classes[class_id]
		if not classes_.has(class_id):
			found.append("%s is not a class in classes.json." % where)
		if not tabs is Array or tabs.size() != rules.tabs.size():
			found.append("%s must be a [ ] list of %d tabs." % [where, rules.tabs.size()])
			continue
		var ids: Array[String] = []
		for i: int in tabs.size():
			var tab: Variant = tabs[i]
			var where_tab := "%s, tab %d" % [where, i + 1]
			if not tab is Dictionary or not tab.get("name") is String or not tab.get("skills") is Dictionary:
				found.append("%s needs a \"name\" and a \"skills\" { } block." % where_tab)
				continue
			_check_tab(found, where_tab, tab.skills, rules)
			for id: String in tab.skills:
				if id in ids:
					found.append("%s: %s is already in another tab. Each skill needs its own id." % [where_tab, id])
				ids.append(id)
	return found


static func _are_whole_levels(levels: Variant, rows: Variant) -> bool:
	return levels is Array and levels.size() == rows \
			and levels.all(func(level: Variant) -> bool: return level is float and level >= 1 and level == floorf(level))


static func _check_subclass_skills(found: PackedStringArray, rules: Dictionary, classes_: Dictionary) -> void:
	var known: Array = []
	var taken: Array = []
	for class_id: String in classes_:
		known.append_array(classes_[class_id].get("subclasses", {}).keys())
	for tabs: Variant in rules.classes.values():
		for tab: Variant in tabs if tabs is Array else []:
			if tab is Dictionary and tab.get("skills") is Dictionary:
				taken.append_array(tab.skills.keys())
	for id: String in rules.subclasses:
		var where := "skills.json: subclass " + id
		var about: Variant = rules.subclasses[id]
		if not id in known:
			found.append("%s is not a subclass in classes.json." % where)
		if not about is Dictionary or not about.get("skills") is Dictionary or not about.get("look", {}) is Dictionary:
			found.append("%s needs a \"skills\" { } block, and \"look\" must be one too if it is there." % where)
			continue
		var look: Dictionary = about.get("look", {})
		for key: String in ["edge", "title", "quiet", "back"]:
			if look.has(key) and not (look[key] is String and Color.html_is_valid(look[key])):
				found.append("%s: \"%s\" must be a colour, like \"#5f7f96\"." % [where, key])
		if look.has("panel"):
			_check_image(found, where, look.panel)
		_check_tab(found, where, about.skills, rules)
		for skill: String in about.skills:
			if skill in taken:
				found.append("%s: %s is already another skill. Each skill needs its own id." % [where, skill])
			taken.append(skill)


## The numbers of a skill that is a blow with pulses after it. See SkillNumbers.
static func _is_strike(about: Variant) -> bool:
	if not about is Dictionary:
		return false
	for part: String in ["attack_rating", "convert", "pulse", "chill"]:
		if not about.get(part) is Dictionary:
			return false
	var pulse: Dictionary = about.pulse
	return ["first", "step", "growth"].all(func(key: String) -> bool: return about.attack_rating.get(key) is float) \
			and about.convert.get("from") is String and about.convert.get("to") is String and about.convert.get("percent") is float \
			and ["chance", "slow", "seconds"].all(func(key: String) -> bool: return about.chill.get(key) is float) \
			and _is_above(pulse.get("seconds"), 0) and _is_above(pulse.get("radius"), 0) and _are_numbers(pulse.get("damage"), 0) \
			and _are_numbers(pulse.get("every"), 0) and pulse.every[0] > 0 and pulse.every[1] > 0


static func _check_tab(found: PackedStringArray, where: String, skills_: Dictionary, rules: Dictionary) -> void:
	var taken := {}
	for id: String in skills_:
		var skill: Variant = skills_[id]
		if not skill is Dictionary or not skill.get("name") is String or not skill.get("description") is String \
				or not _are_numbers(skill.get("at"), 0, true) or skill.at[0] >= rules.columns or skill.at[1] >= rules.rows:
			found.append("%s: %s needs a \"name\", a \"description\" and an \"at\" inside the tab, like [0, 0]." % [where, id])
			return
		if taken.has(skill.at):
			found.append("%s: %s is in the same place as %s." % [where, id, taken[skill.at]])
		taken[skill.at] = id
		if skill.has("icon"):
			_check_image(found, "%s: %s" % [where, id], skill.icon)
		if skill.has("strike") and not _is_strike(skill.strike):
			found.append("%s: %s: \"strike\" needs \"attack_rating\", \"convert\", \"pulse\" and \"chill\", each with all its numbers." % [where, id])
	for id: String in skills_:
		var after: Variant = skills_[id].get("after", [])
		if not after is Array:
			found.append("%s: %s: \"after\" must be a [ ] list." % [where, id])
			continue
		for before: Variant in after:
			if not skills_.has(before) or skills_[before].at[1] >= skills_[id].at[1]:
				found.append("%s: %s comes after %s, which must be a skill higher up in the same tab." % [where, id, before])


static func validate_trade(rules: Dictionary, inventory_: Dictionary) -> PackedStringArray:
	var found: PackedStringArray = []
	_check_whole_numbers(found, "trade.json", rules, ["starting_gold"])
	_check_whole_numbers(found, "trade.json", rules, ["gold_per_level", "highest_sell_price"], 1)
	if not rules.get("sell_fraction") is float or rules.sell_fraction <= 0 or rules.sell_fraction > 1:
		found.append("trade.json: \"sell_fraction\" must be a number above 0 and up to 1.")
	if not _are_numbers(rules.get("grid"), 1, true):
		found.append("trade.json: \"grid\" must be two whole numbers, like [10, 10].")
	var test_shop: Variant = rules.get(AdminShop.LAYOUT)
	var bag: Array = inventory_.bag
	if not test_shop is Dictionary or not _are_numbers(test_shop.get("grid"), 1, true) or test_shop.grid[0] < bag[0] \
			or test_shop.grid[1] < bag[1] or not test_shop.get("cell_pixels") is float or test_shop.cell_pixels <= 0:
		found.append("trade.json: \"test_shop\" needs a \"grid\" at least as large as the bag, and \"cell_pixels\" above 0.")
	var types: Array = inventory_.slots.values().map(func(slot: Dictionary) -> String: return slot.accepts) + OTHER_TYPES
	var gamble: Variant = rules.get("gamble")
	if not gamble is Dictionary or not gamble.get("price") is float or gamble.price < 1 or not gamble.get("price_per_level") is float \
			or gamble.price_per_level < 0 or not gamble.get("price_factor") is Dictionary or not gamble.get("types") is Array \
			or not gamble.get("odds") is Dictionary or not gamble.odds.keys().all(func(rarity: String) -> bool: return rarity in ["magic", "rare", "unique"]) \
			or not gamble.odds.values().any(func(odds: Variant) -> bool: return odds is float and odds > 0):
		found.append("trade.json: \"gamble\" needs \"price\", \"price_per_level\", \"price_factor\", \"types\" and \"odds\" for magic, rare or unique.")
	if not rules.get("tabs") is Array or rules.tabs.is_empty():
		found.append("trade.json: \"tabs\" must be a [ ] list.")
		return found
	for tab: Variant in rules.tabs:
		if not tab is Dictionary or not tab.get("name") is String or not tab.get("types") is Array:
			found.append("trade.json: every tab needs a \"name\" and a [ ] list of \"types\".")
			continue
		for type: Variant in tab.types:
			if not type in types:
				found.append("trade.json: tab %s has the type %s, which no item can have." % [tab.name, type])
	return found


static func validate_npcs(npcs_: Dictionary, areas_: Dictionary) -> PackedStringArray:
	var found: PackedStringArray = []
	for id: String in npcs_:
		var where := "npcs.json: " + id
		var npc: Variant = npcs_[id]
		if not npc is Dictionary:
			found.append("%s must be a { } block." % where)
			continue
		for key: String in ["name", "tint"]:
			if not npc.get(key) is String:
				found.append("%s has no \"%s\"." % [where, key])
		_check_image(found, where, npc.get("sprite"))
		var talk: Variant = npc.get("talk", {})
		if not talk is Dictionary or not talk.values().all(func(text: Variant) -> bool: return text is String):
			found.append("%s: \"talk\" must be a { } block of topics, each with a text." % where)
		if not npc.get("stock", []) is Array:
			found.append("%s: \"stock\" must be a [ ] list of item ids." % where)
		if not npc.get("magic_stock", []) is Array:
			found.append("%s: \"magic_stock\" must be a [ ] list of item ids." % where)
		if npc.has("seconds") and not (npc.seconds is float and npc.seconds > 0.0 and npc.get("columns") is float):
			found.append("%s: \"seconds\" must be a number above 0, with \"columns\" for how many pictures there are." % where)
		if not npc.get("sells_everything", false) is bool:
			found.append("%s needs \"sells_everything\" to be true or false." % where)
		if not npc.get("gambles", false) is bool:
			found.append("%s needs \"gambles\" to be true or false." % where)
		if not npc.get("resets_character", false) is bool:
			found.append("%s needs \"resets_character\" to be true or false." % where)
		if not npc.get("chooses_subclass", false) is bool:
			found.append("%s needs \"chooses_subclass\" to be true or false." % where)
	var choosers: Array = npcs_.keys().filter(func(id: String) -> bool: return npcs_[id] is Dictionary and npcs_[id].get("chooses_subclass", false))
	for area_id: String in areas_:
		var area: Variant = areas_[area_id]
		if not area is Dictionary or not area.has("npcs"):
			continue
		var where := "areas.json: " + area_id
		if not area.npcs is Array:
			found.append("%s: \"npcs\" must be a [ ] list." % where)
			continue
		var problems: PackedStringArray = []
		_check_area(problems, where, area)
		if not problems.is_empty():
			continue # Already reported by `validate`.
		var map := AreaMap.new(area)
		for npc: Variant in area.npcs:
			if not npc is Dictionary or not npcs_.has(npc.get("id")) or not _are_numbers(npc.get("at"), 0):
				found.append("%s: every one of \"npcs\" needs an \"id\" from npcs.json and an \"at\", like [6.5, 10.5]." % where)
				continue
			var at := Vector2(npc.at[0], npc.at[1])
			if not map.fits(at):
				found.append("%s: %s stands somewhere blocked or outside the map." % [where, npc.id])
			map.block(Rect2(at, Vector2.ZERO).grow(Npc.BODY))
		# The Lorekeeper is in every town.
		if area.get("town", false) and not area.npcs.any(func(npc: Variant) -> bool: return npc is Dictionary and npc.get("id") in choosers):
			found.append("%s is a town, so it needs someone who \"chooses_subclass\"." % where)
		if not map.fits(Vector2(area.start[0] + 0.5, area.start[1] + 0.5)):
			found.append("%s: someone stands on the \"start\"." % where)
	return found


static func validate_stock(npcs_: Dictionary, rules: Dictionary, items_: Dictionary) -> PackedStringArray:
	var found: PackedStringArray = []
	for id: String in npcs_:
		for item: Variant in npcs_[id].get("stock", []) + npcs_[id].get("magic_stock", []):
			var where := "npcs.json: %s sells %s" % [id, item]
			if not items_.has(item):
				found.append("%s, which is not in items.json." % where)
			elif not items_[item].has("price"):
				found.append("%s, which has no \"price\" in items.json." % where)
			elif Shop.tab_of(rules, items_[item].type) == -1:
				found.append("%s, but no tab in trade.json has the type %s." % [where, items_[item].type])
			elif items_[item].size[0] > rules.grid[0] or items_[item].size[1] > rules.grid[1]:
				found.append("%s, which is too big for the \"grid\" in trade.json." % where)
	return found


static func validate_ranks(ranks_: Dictionary, monsters_: Dictionary) -> PackedStringArray:
	var found: PackedStringArray = []
	var powers: Dictionary = ranks_.get("powers", {})
	for id: String in ["magic", "rare", "unique"]:
		if not ranks_.get("ranks", {}).get(id, {}).has_all(["color", "tint", "scale", "life", "damage", "xp", "gold", "powers", "items", "item_chance", "magic_find"]):
			found.append("monster_ranks.json: the rank \"%s\" is missing or incomplete." % id)
	for id: String in ranks_.get("uniques", {}):
		var about: Dictionary = ranks_.uniques[id]
		if not about.has("name") or not monsters_.has(about.get("monster")) or about.get("powers", []).is_empty() or not powers.has_all(about.powers):
			found.append("monster_ranks.json: %s needs a \"name\", a \"monster\" from monsters.json and \"powers\" from the list." % id)
	return found


static func validate_monsters(monsters_: Dictionary, sheets_: Dictionary) -> PackedStringArray:
	var found: PackedStringArray = []
	for id: String in monsters_:
		var where := "monsters.json: " + id
		var about: Variant = monsters_[id]
		if not about is Dictionary or not about.get("name") is String or not about.get("damage_kind") in ["physical", "fire", "cold", "lightning", "magic"]:
			found.append("%s needs a \"name\", and a \"damage_kind\": physical, fire, cold, lightning or magic." % where)
			continue
		for key: String in ["level", "attacks_per_second", "reach", "size", "speed", "sight", "stride", "accuracy"]:
			if not _is_above(about.get(key), 0):
				found.append("%s: \"%s\" must be a number above 0." % [where, key])
		_check_whole_numbers(found, where, about, ["evasion", "xp", "gold_chance", "item_chance"])
		for key: String in ["life", "damage", "gold"]:
			if not _are_numbers(about.get(key), 1 if key == "life" else 0, true) or about[key][0] > about[key][1]:
				found.append("%s: \"%s\" must be the lowest and highest number, like [4, 8]." % [where, key])
		var resistances: Variant = about.get("resistances", {})
		if not resistances is Dictionary or not resistances.values().all(func(percent: Variant) -> bool: return percent is float and percent <= 100):
			found.append("%s: \"resistances\" must be a { } block, like { \"cold\": 50 }." % where)
		for key: String in ["through_walls", "leaves_body", "tinted"]:
			if not about.get(key, false) is bool:
				found.append("%s: \"%s\" must be true or false." % [where, key])
		var pictures: Variant = sheets_.get(about.get("sheets"))
		if not pictures is Dictionary or not _is_above(pictures.get("density"), 0) or not _is_above(pictures.get("stand_seconds"), 0):
			found.append("%s: \"sheets\" must be a name from monster_sheets.json." % where)
			continue
		for sheet: String in ["stand", "walk", "attack", "die"]:
			var picture: Variant = pictures.get(sheet)
			if not picture is Dictionary or not _is_above(picture.get("columns"), 1) or not picture.get("cells") is Array or picture.cells.size() != 8 \
					or not picture.cells.all(func(row: Variant) -> bool: return row is Array and row.size() == int(picture.columns)):
				found.append("monster_sheets.json: %s needs \"%s\", with an \"image\", \"columns\" and 8 rows of \"cells\"." % [about.sheets, sheet])
			else:
				_check_image(found, "monster_sheets.json: " + about.sheets, picture.get("image"))
	return found


## Checks the exits of all areas, the monsters in them, and what wild areas are made of.
static func validate_wilds(areas_: Dictionary, places_: Dictionary, monsters_: Dictionary, objects_: Dictionary) -> PackedStringArray:
	var found: PackedStringArray = []
	for id: String in places_:
		var place: Variant = places_[id]
		if not place is Dictionary or not _are_numbers(place.get("size"), 1) or not place.get("objects") is Array or not place.get("dirt", []) is Array:
			found.append("places.json: %s needs a \"size\", like [12, 10], and \"objects\"." % id)
			continue
		_check_placed(found, "places.json: %s, \"objects\"" % id, place.objects, objects_)
		_check_placed(found, "places.json: %s, \"monsters\"" % id, place.get("monsters", []), monsters_)
		if not place.get("dirt", []).all(_is_box):
			found.append("places.json: %s: \"dirt\" must be boxes, like [[2, 0, 4, 9]]." % id)
	for id: String in areas_:
		var area: Variant = areas_[id]
		if not area is Dictionary:
			continue
		var where := "areas.json: " + id
		_check_placed(found, where + ", \"monsters\"", area.get("monsters", []), monsters_)
		if not area.get("mist", 0.0) is float:
			found.append("%s: \"mist\" must be a number, 0 to 1." % where)
		for exit: Variant in area.get("exits", []) if area.get("exits", []) is Array else [null]:
			if not exit is Dictionary or not areas_.has(exit.get("to")) or not _is_box(exit.get("box")) or not _are_numbers(exit.get("arrive"), 0):
				found.append("%s: every one of \"exits\" needs \"to\", an area, a \"box\" and \"arrive\", like [6.5, 10.5]." % where)
		if not area.has("field"):
			continue
		var rules: Variant = area.field
		if not rules is Dictionary or not _are_numbers(rules.get("size"), 50, true) or not areas_.has(rules.get("back_to")) \
				or not _are_numbers(rules.get("waypoint"), 0) or not rules.get("road") is Array or rules.road.size() < 2 \
				or not rules.road.all(func(point: Variant) -> bool: return _are_numbers(point, 0)):
			found.append("%s: \"field\" needs a \"size\" of at least [50, 50], \"back_to\", an area, a \"waypoint\" and a \"road\" of two points or more." % where)
			continue
		_check_whole_numbers(found, where + ", \"field\"", rules, ["gate", "seed"])
		_check_placed(found, where + ", \"places\"", rules.get("places"), places_)
		var packs: Variant = rules.get("packs", [])
		if not packs is Array or not packs.all(func(pack: Variant) -> bool: return pack is Dictionary and _are_numbers(pack.get("at"), 0) \
				and pack.get("monsters") is Array and pack.monsters.all(func(key: Variant) -> bool: return monsters_.has(key))):
			found.append("%s: each of \"packs\" needs an \"at\" and \"monsters\", a list of known ones." % where)
		var edge: Variant = rules.get("edge")
		if not edge is Dictionary or edge.is_empty() or not edge.keys().all(func(key: String) -> bool: return objects_.has(key)) \
				or not edge.values().all(func(chance: Variant) -> bool: return _is_above(chance, 0)):
			found.append("%s: \"edge\" must say how likely each tree is, like { \"pine\": 2 }." % where)
	return found


static func _check_placed(found: PackedStringArray, where: String, placed: Variant, known: Dictionary) -> void:
	if not placed is Array:
		found.append("%s must be a [ ] list." % where)
		return
	for entry: Variant in placed:
		if not entry is Dictionary or not known.has(entry.get("id")) or not _are_numbers(entry.get("at"), -1000):
			found.append("%s: each needs a known \"id\" and an \"at\", like [4.5, 3]. Wrong: %s" % [where, entry])


static func validate_modifiers(rules: Dictionary, uniques_: Dictionary, items_: Dictionary) -> PackedStringArray:
	var found: PackedStringArray = []
	for part: String in ["rarities", "effects", "rare_names", "modifiers"]:
		if not rules.get(part) is Dictionary:
			found.append("modifiers.json: \"%s\" must be a { } block." % part)
	if not found.is_empty():
		return found
	for id: String in ["normal", "magic", "rare", "unique", "legendary"]:
		var rarity: Variant = rules.rarities.get(id)
		if not rarity is Dictionary or not rarity.get("name") is String or not rarity.get("color") is String \
				or not Color.html_is_valid(rarity.color) or not _is_above(rarity.get("chance"), 0, true) or not _is_above(rarity.get("price"), 0):
			found.append("modifiers.json: the rarity %s needs a \"name\", a \"color\" like \"#ffff64\", a \"chance\" and a \"price\"." % id)
		elif id in ["magic", "rare"]:
			_check_whole_numbers(found, "modifiers.json: " + id, rarity, ["most_of_a_kind"], 1)
			var counts: Variant = rarity.get("modifiers")
			if not counts is Dictionary or counts.is_empty() or not counts.keys().all(func(count: String) -> bool: return count.is_valid_int()) \
					or not counts.values().all(func(chance: Variant) -> bool: return _is_above(chance, 0)):
				found.append("modifiers.json: %s: \"modifiers\" must say how likely each number of modifiers is, like { \"1\": 2, \"2\": 1 }." % id)
	for id: String in rules.effects:
		var known: bool = id in ItemModifiers.LOCAL or ItemModifiers.TOGETHER.has(id) or id in CharacterStats.ATTRIBUTES \
				or id in CharacterStats.BONUSES or id in CharacterStats.ITEM_BONUSES
		if not known or not rules.effects[id] is String:
			found.append("modifiers.json, \"effects\": \"%s\" is not something the game knows, or has no text." % id)
	var names: Dictionary = rules.rare_names
	if not names.get("last") is Dictionary or not names.last.has("other") \
			or not ([names.get("first")] + names.last.values()).all(func(list: Variant) -> bool: return list is Array and not list.is_empty()):
		found.append("modifiers.json: \"rare_names\" needs a list \"first\", and lists in \"last\", one of them called \"other\".")
	if not found.is_empty():
		return found
	for id: String in rules.modifiers:
		var where := "modifiers.json: " + id
		var mod: Variant = rules.modifiers[id]
		if not mod is Dictionary or not mod.get("kind") in ["prefix", "suffix"] or not mod.get("on") is Array or not _is_above(mod.get("common"), 0) \
				or not mod.get("names") is Array or mod.names.is_empty() or not mod.get("tiers") is Array or mod.tiers.is_empty():
			found.append("%s needs \"kind\" (prefix or suffix), \"on\", \"gives\", \"common\", \"names\" and \"tiers\"." % where)
			continue
		var level := INF
		for tier: Variant in mod.tiers:
			if not tier is Dictionary or not _is_above(tier.get("level"), 0) or not _is_above(tier.get("weight"), 0):
				found.append("%s: every tier needs a \"level\", a \"weight\" and \"rolls\"." % where)
				break
			if tier.level >= level:
				found.append("%s: the tiers must go from the best, with the highest level, to the worst." % where)
			level = tier.level
			_check_rolls(found, where, mod.get("gives"), tier.get("rolls"), rules.effects)
	for id: String in uniques_:
		var where := "uniques.json: " + id
		var unique: Variant = uniques_[id]
		if not unique is Dictionary or not unique.get("name") is String or not items_.has(unique.get("item")) or not _is_above(unique.get("level"), 0) \
				or not _is_above(unique.get("common"), 0) or not unique.get("modifiers") is Array or unique.modifiers.size() > 6:
			found.append("%s needs a \"name\", an \"item\" from the item list, a \"level\", \"common\", and up to 6 \"modifiers\"." % where)
			continue
		for mod: Variant in unique.modifiers:
			if mod is Dictionary:
				_check_rolls(found, where, mod.get("gives"), mod.get("rolls"), rules.effects)
			else:
				found.append("%s: every modifier must be a { } block." % where)
	return found


## There must be a lowest and highest roll for every number in the texts of what a modifier gives.
static func _check_rolls(found: PackedStringArray, where: String, gives: Variant, rolls: Variant, effects: Dictionary) -> void:
	if not gives is Array or gives.is_empty() or not gives.all(func(id: Variant) -> bool: return effects.has(id)):
		found.append("%s: \"gives\" must be a list of \"effects\" in modifiers.json." % where)
		return
	var count := 0
	for id: String in gives:
		count += ItemModifiers.values_in(effects[id])
	if not rolls is Array or rolls.size() != count \
			or not rolls.all(func(roll: Variant) -> bool: return _are_numbers(roll, 0, true) and roll[0] <= roll[1]):
		found.append("%s: \"rolls\" must be %d times a lowest and highest whole number, like [[5, 10]]." % [where, count])


static func _is_above(value: Variant, limit: float, or_equal := false) -> bool:
	return value is float and (value > limit or or_equal and value == limit)


static func _are_numbers(value: Variant, lowest: float, whole := false) -> bool:
	return value is Array and value.size() == 2 and value.all(func(number: Variant) -> bool:
		return number is float and number >= lowest and (not whole or number == floorf(number)))


static func _check_whole_numbers(found: PackedStringArray, where: String, block: Variant, keys: Array, lowest := 0) -> void:
	if not block is Dictionary:
		found.append("%s must be a { } block." % where)
		return
	for key: String in keys:
		var number: Variant = block.get(key)
		if not number is float or number != floorf(number) or number < lowest:
			found.append("%s: \"%s\" must be a whole number, %d or higher." % [where, key, lowest])


static func _check_subclasses(found: PackedStringArray, where: String, subclasses: Variant) -> void:
	if not subclasses is Dictionary:
		found.append("%s: \"subclasses\" must be a { } block." % where)
		return
	for id: String in subclasses:
		if not subclasses[id] is Dictionary:
			found.append("%s: subclass %s must be a { } block." % [where, id])
			continue
		for key: String in ["name", "description"]:
			if not subclasses[id].get(key) is String:
				found.append("%s: subclass %s has no \"%s\"." % [where, id, key])


static func _check_area(found: PackedStringArray, where: String, area: Dictionary) -> void:
	if not area.get("name") is String:
		found.append("%s has no \"name\"." % where)
	if area.has("field"):
		return # Its map is made from that. See `validate_wilds`.
	var tiles: Variant = area.get("tiles")
	var rows: Variant = area.get("map")
	var start: Variant = area.get("start")
	if not tiles is Dictionary or not rows is Array or rows.is_empty():
		found.append("%s needs both \"tiles\" and \"map\"." % where)
		return
	for symbol: String in tiles:
		if not tiles[symbol] is Dictionary:
			found.append("%s: tile \"%s\" must be a { } block." % [where, symbol])
			return
		if not tiles[symbol].has("ground") and not tiles[symbol].get("bare", false):
			_check_image(found, "%s: tile \"%s\"" % [where, symbol], tiles[symbol].get("floor"))
		elif tiles[symbol].has("ground") and not tiles[symbol].ground in Ground.KINDS:
			found.append("%s: tile \"%s\": \"ground\" must be one of: %s." % [where, symbol, ", ".join(Ground.KINDS)])
		if tiles[symbol].has("object"):
			_check_image(found, "%s: tile \"%s\"" % [where, symbol], tiles[symbol].object)
			var width: Variant = tiles[symbol].get("object_size", 1.0)
			if not width is float or width <= 0 or width > 1:
				found.append("%s: tile \"%s\" needs an \"object_size\" above 0 and up to 1." % [where, symbol])
				return
	for y: int in rows.size():
		if not rows[y] is String or rows[y].length() != str(rows[0]).length():
			found.append("%s: map row %d is not the same length as row 1." % [where, y + 1])
			return
		for symbol: String in rows[y]:
			if not tiles.has(symbol):
				found.append("%s: map row %d uses \"%s\", which is not in \"tiles\"." % [where, y + 1, symbol])
				return
	if area.has("darkness") and not (area.darkness is String and Color.html_is_valid(area.darkness)):
		found.append("%s: \"darkness\" must be a colour, like \"#8088a0\"." % where)
	if not area.get("rain", 0.0) is float:
		found.append("%s: \"rain\" must be a number of drops." % where)
	if not start is Array or start.size() != 2 or not start[0] is float or not start[1] is float:
		found.append("%s: \"start\" must be two numbers, like [4, 13]." % where)
	elif not AreaMap.new(area).fits(Vector2(start[0] + 0.5, start[1] + 0.5)):
		found.append("%s: \"start\" is blocked or outside the map." % where)
	else:
		for key: String in ["waypoint", "portal"]:
			var at: Variant = area.get(key)
			# An area with a "field" only says that it has one. Where is in there.
			if at == null or (key == "waypoint" and at is bool and at):
				continue
			if not _are_numbers(at, 0) or at.size() != 2:
				found.append("%s: \"%s\" must be two numbers, like [4, 13]." % [where, key])
			elif not AreaMap.new(area).fits(Vector2(at[0], at[1])):
				found.append("%s: \"%s\" is blocked or outside the map." % [where, key])


static func _check_image(found: PackedStringArray, where: String, path: Variant) -> void:
	if not path is String or not ResourceLoader.exists(path):
		found.append("%s: cannot find the image %s." % [where, path])
