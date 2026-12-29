extends Node
## Loads everything in the data folder. Game content lives there, not in code.
## Mistakes in those files are collected in `errors` and shown on the main menu.

var game: Dictionary = {}
var classes: Dictionary = {}
var areas: Dictionary = {}
## How attributes and levels turn into numbers.
var stats: Dictionary = {}
var errors: PackedStringArray = []


func _init() -> void:
	game = _load_json("res://data/game.json")
	classes = _load_json("res://data/classes.json")
	areas = _load_json("res://data/areas.json")
	stats = _load_json("res://data/stats.json")
	if errors.is_empty():
		errors = validate(game, classes, areas) + validate_stats(stats)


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
	if not game_.get("camera_zoom") is float or game_.camera_zoom <= 0:
		found.append("game.json: \"camera_zoom\" must be a number above 0.")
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
		_check_image(found, "classes.json: " + id, entry.get("sprite"))
		if not entry.get("hidden", false) is bool:
			found.append("classes.json: %s needs \"hidden\" to be true or false." % id)
		_check_whole_numbers(found, "classes.json: %s, \"attributes\"" % id, entry.get("attributes"), CharacterStats.ATTRIBUTES)
		_check_subclasses(found, "classes.json: " + id, entry.get("subclasses", {}))
	for id: String in areas_:
		if areas_[id] is Dictionary:
			_check_area(found, "areas.json: " + id, areas_[id])
		else:
			found.append("areas.json: %s must be a { } block." % id)
	return found


static func validate_stats(stats_: Dictionary) -> PackedStringArray:
	var found: PackedStringArray = []
	_check_whole_numbers(found, "stats.json", stats_, ["life_per_vitality", "mana_per_energy", "xp_per_level"], 1)
	_check_whole_numbers(found, "stats.json, \"starting_bonuses\"", stats_.get("starting_bonuses"), CharacterStats.BONUSES, -100)
	return found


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
		_check_image(found, "%s: tile \"%s\"" % [where, symbol], tiles[symbol].get("floor"))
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
	if not start is Array or start.size() != 2 or not start[0] is float or not start[1] is float:
		found.append("%s: \"start\" must be two numbers, like [4, 13]." % where)
	elif not AreaMap.new(area).fits(Vector2(start[0] + 0.5, start[1] + 0.5)):
		found.append("%s: \"start\" is blocked or outside the map." % where)


static func _check_image(found: PackedStringArray, where: String, path: Variant) -> void:
	if not path is String or not ResourceLoader.exists(path):
		found.append("%s: cannot find the image %s." % [where, path])
