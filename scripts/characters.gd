extends Node
## Saved characters. Each one is a small file in the player's own save folder.

const NAME_MIN := 2
const NAME_MAX := 15

var folder := "user://characters"
## The character being played: { id, name, class }.
var current: Dictionary = {}


func list() -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	if not DirAccess.dir_exists_absolute(folder):
		return found
	for file: String in DirAccess.get_files_at(folder):
		if file.get_extension() != "json":
			continue
		var json := JSON.new()
		var text := FileAccess.get_file_as_string(folder.path_join(file))
		if json.parse(text) != OK or not json.data is Dictionary \
				or not json.data.get("name") is String or not json.data.get("class") is String:
			push_warning("Skipped unreadable character file: " + file)
			continue
		found.append({ "id": file.get_basename(), "name": json.data.name, "class": json.data.class })
	found.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.name.naturalnocasecmp_to(b.name) < 0)
	return found


## Returns what is wrong with a name, or an empty string when it is fine.
func name_problem(wanted: String) -> String:
	var clean := wanted.strip_edges()
	if clean.length() < NAME_MIN or clean.length() > NAME_MAX:
		return "Use %d to %d characters." % [NAME_MIN, NAME_MAX]
	for character: Dictionary in list():
		if character.name.to_lower() == clean.to_lower():
			return "You already have a character with that name."
	return ""


## Saves a new character. Returns it, or an empty Dictionary if it could not be saved.
func create(wanted: String, class_id: String) -> Dictionary:
	if name_problem(wanted) != "" or not GameData.classes.has(class_id):
		return {}
	DirAccess.make_dir_recursive_absolute(folder)
	var id := "%d_%04d" % [int(Time.get_unix_time_from_system()), randi() % 10000]
	var file := FileAccess.open(folder.path_join(id + ".json"), FileAccess.WRITE)
	if file == null:
		return {}
	var character := { "name": wanted.strip_edges(), "class": class_id }
	file.store_string(JSON.stringify(character, "\t"))
	file.close()
	character["id"] = id
	return character


func delete(id: String) -> void:
	DirAccess.remove_absolute(folder.path_join(id + ".json"))


## What the character carries and wears, or nothing if it was never saved.
func load_inventory(id: String) -> Dictionary:
	return _load_part(id, "inventory")


func save_inventory(id: String, inventory: Dictionary) -> void:
	_save_part(id, "inventory", inventory)


## The level, XP and spent stat points, or nothing if they were never saved.
func load_progress(id: String) -> Dictionary:
	return _load_part(id, "progress")


func save_progress(id: String, progress: Dictionary) -> void:
	_save_part(id, "progress", progress)


## The points in each skill, or nothing if none were ever spent.
func load_skills(id: String) -> Dictionary:
	return _load_part(id, "skills")


func save_skills(id: String, skills: Dictionary) -> void:
	_save_part(id, "skills", skills)


## What the mouse buttons and keys are bound to, or nothing if that was never changed.
func load_binds(id: String) -> Dictionary:
	return _load_part(id, "binds")


func save_binds(id: String, binds: Dictionary) -> void:
	_save_part(id, "binds", binds)


## The id of the character's subclass, or "" before it is chosen.
func load_subclass(id: String) -> String:
	var saved: Variant = _read(id).get("subclass")
	return saved if saved is String else ""


func save_subclass(id: String, subclass: String) -> void:
	_save_part(id, "subclass", subclass)


## The waypoints the character has found, or nothing if there are none.
func load_waypoints(id: String) -> Dictionary:
	return _load_part(id, "waypoints")


func save_waypoints(id: String, waypoints: Dictionary) -> void:
	_save_part(id, "waypoints", waypoints)


## The quests taken and how far they are, or nothing if there are none.
func load_quests(id: String) -> Dictionary:
	return _load_part(id, "quests")


func save_quests(id: String, quests: Dictionary) -> void:
	_save_part(id, "quests", quests)


func _load_part(id: String, part: String) -> Dictionary:
	var saved: Variant = _read(id).get(part)
	return saved if saved is Dictionary else {}


func _save_part(id: String, part: String, value: Variant) -> void:
	var character := _read(id)
	if character.is_empty():
		return
	character[part] = value
	# Written next to the old file first, so a crash halfway can't damage the character.
	var path := folder.path_join(id + ".json")
	var file := FileAccess.open(path + ".new", FileAccess.WRITE)
	if file == null or not file.store_string(JSON.stringify(character, "\t")):
		push_warning("The character could not be saved.")
		return
	file.close()
	DirAccess.rename_absolute(path + ".new", path)


func _read(id: String) -> Dictionary:
	var path := folder.path_join(id + ".json")
	if not FileAccess.file_exists(path):
		return {}
	var json := JSON.new()
	if json.parse(FileAccess.get_file_as_string(path)) != OK or not json.data is Dictionary:
		return {}
	return json.data
