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
