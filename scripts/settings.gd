extends Node
## Display, audio and key settings. Saved on this computer and applied when the game starts.

signal keys_changed

enum Mode { WINDOWED, WINDOWED_FULLSCREEN, FULLSCREEN }

const DEFAULT_SIZE := Vector2i(1280, 720)
const SIZES: Array[Vector2i] = [
	Vector2i(1280, 720), Vector2i(1366, 768), Vector2i(1600, 900), Vector2i(1920, 1080),
	Vector2i(1920, 1200), Vector2i(2560, 1440), Vector2i(3440, 1440), Vector2i(3840, 2160),
]
## The audio buses in default_bus_layout.tres. All others play through Master.
const BUSES: Array[String] = ["Master", "Effects", "Speech", "Music"]
## The actions whose key can be changed, and what the player sees them called.
## Their first keys are in the project settings, under Input Map.
const KEY_ACTIONS := {
	"skill_q": "Skill slot 1",
	"skill_w": "Skill slot 2",
	"skill_e": "Skill slot 3",
	"skill_r": "Skill slot 4",
	"skill_a": "Skill slot 5",
	"skill_s": "Skill slot 6",
	"skill_d": "Skill slot 7",
	"skill_f": "Skill slot 8",
	"flask_1": "Flask 1",
	"flask_2": "Flask 2",
	"flask_3": "Flask 3",
	"flask_4": "Flask 4",
	"flask_5": "Flask 5",
	"stat_window": "Stat window",
	"inventory": "Inventory",
	"skill_window": "Skill window",
	"quest_journal": "Quest journal",
	"town_portal": "Town portal",
	"walk_run": "Walk or run",
	"map_overlay": "Map over screen",
	"fps_counter": "FPS counter",
	"test_level_up": "Gain a level (test)",
	"test_weapons": "Every item (test)",
	"test_drop_items": "Drop random items (test)",
}
const MOUSE_NAMES := {
	MOUSE_BUTTON_MIDDLE: "Middle mouse",
	MOUSE_BUTTON_XBUTTON1: "Mouse 4",
	MOUSE_BUTTON_XBUTTON2: "Mouse 5",
}
## Saves are kept in a folder with the game's name, which used to be this.
const OLD_NAME := "Untitled ARPG"
## Esc always opens the menu, and the Windows key belongs to the computer.
const RESERVED_KEYS: Array[int] = [KEY_NONE, KEY_ESCAPE, KEY_META, KEY_UNKNOWN]

var file := "user://settings.cfg"
var mode := Mode.WINDOWED
## The size of the game when windowed. Full screen always uses the monitor's own.
var window_size := DEFAULT_SIZE
## From 0, silent, to 1, the sound's own volume.
var volumes := {}
## How solid the map is when it lies over the screen, from 0.1 to 1.
var map_opacity := 0.5
## Walking instead of running, for the classes that can. It isn't saved: a new game starts running.
var strolling := false
## The key code of each action, or a mouse button as a negative number. 0 is no key.
var keys := {}
var _first_keys := {}


func _ready() -> void:
	add_child(FpsCounter.new())
	for bus: String in BUSES:
		volumes[bus] = 1.0
	for action: String in KEY_ACTIONS:
		_first_keys[action] = code_of(InputMap.action_get_events(action)[0])
	keys = _first_keys.duplicate()
	bring_old_saves(OS.get_user_data_dir().get_base_dir().path_join(OLD_NAME), OS.get_user_data_dir())
	load_file()
	for bus: String in BUSES:
		set_volume(bus, volumes[bus])
	_apply_keys()
	if mode != Mode.WINDOWED or window_size != DEFAULT_SIZE:
		apply()


## Copies the settings and characters kept under the old name, unless the new folder has its own.
## The old folder stays as it was.
static func bring_old_saves(from: String, to: String) -> void:
	for found: String in ["settings.cfg", "characters"]:
		var old := from.path_join(found)
		var new := to.path_join(found)
		if FileAccess.file_exists(new) or DirAccess.dir_exists_absolute(new):
			continue
		if FileAccess.file_exists(old):
			DirAccess.make_dir_recursive_absolute(to)
			DirAccess.copy_absolute(old, new)
		elif DirAccess.dir_exists_absolute(old):
			_copy_folder(old, new)


static func _copy_folder(from: String, to: String) -> void:
	DirAccess.make_dir_recursive_absolute(to)
	for name_: String in DirAccess.get_files_at(from):
		DirAccess.copy_absolute(from.path_join(name_), to.path_join(name_))
	for name_: String in DirAccess.get_directories_at(from):
		_copy_folder(from.path_join(name_), to.path_join(name_))


func load_file() -> void:
	var config := ConfigFile.new()
	if config.load(file) != OK:
		return
	var saved_mode: Variant = config.get_value("display", "mode", Mode.WINDOWED)
	if saved_mode is int and saved_mode in Mode.values():
		mode = saved_mode
	var saved_size: Variant = config.get_value("display", "window_size", DEFAULT_SIZE)
	if saved_size is Vector2i and saved_size in SIZES:
		window_size = saved_size
	for bus: String in BUSES:
		var saved_volume: Variant = config.get_value("audio", bus, 1.0)
		if saved_volume is float or saved_volume is int:
			volumes[bus] = clampf(saved_volume, 0.0, 1.0)
	var saved_opacity: Variant = config.get_value("display", "map_opacity", 0.5)
	if saved_opacity is float or saved_opacity is int:
		map_opacity = clampf(saved_opacity, 0.1, 1.0)
	_load_keys(config)


func _load_keys(config: ConfigFile) -> void:
	keys.clear()
	for action: String in KEY_ACTIONS:
		var code: Variant = config.get_value("keys", action, "")
		if code is int and (code == 0 or can_use(code) and not code in keys.values()):
			keys[action] = code
	# An action that is newer than the file gets its first key, unless the player already uses that one.
	for action: String in KEY_ACTIONS:
		if not action in keys:
			keys[action] = 0 if _first_keys[action] in keys.values() else _first_keys[action]


func save_file() -> void:
	var config := ConfigFile.new()
	config.set_value("display", "mode", mode)
	config.set_value("display", "window_size", window_size)
	config.set_value("display", "map_opacity", map_opacity)
	for bus: String in BUSES:
		config.set_value("audio", bus, volumes[bus])
	for action: String in KEY_ACTIONS:
		config.set_value("keys", action, keys[action])
	config.save(file)


func set_volume(bus: String, volume: float) -> void:
	volumes[bus] = clampf(volume, 0.0, 1.0)
	var index := AudioServer.get_bus_index(bus)
	AudioServer.set_bus_volume_db(index, linear_to_db(maxf(volumes[bus], 0.0001)))
	AudioServer.set_bus_mute(index, volumes[bus] == 0.0)


## The number a key or mouse button is saved as, or 0 for any other event.
func code_of(event: InputEvent) -> int:
	if event is InputEventKey:
		return event.keycode
	if event is InputEventMouseButton:
		return -event.button_index
	return 0


func can_use(code: int) -> bool:
	return -code in MOUSE_NAMES if code < 0 else not code in RESERVED_KEYS


## Gives an action a key. An action that already had this key gets the old one in
## return, so a key never does two things. Returns that other action, or "".
func set_key(action: String, code: int) -> String:
	var other: Variant = keys.find_key(code)
	if not can_use(code) or other == action:
		return ""
	if other != null:
		keys[other] = keys[action]
	keys[action] = code
	_apply_keys()
	return "" if other == null else other


func reset_keys() -> void:
	keys = _first_keys.duplicate()
	_apply_keys()


## What to call an action's key on screen, such as "Q", "Space" or "Mouse 4".
func key_name(action: String) -> String:
	var code: int = keys[action]
	if code == 0:
		return "Not set"
	return MOUSE_NAMES[-code] if code < 0 else OS.get_keycode_string(code)


func _apply_keys() -> void:
	for action: String in KEY_ACTIONS:
		InputMap.action_erase_events(action)
		var code: int = keys[action]
		if code > 0:
			var key := InputEventKey.new()
			key.keycode = code as Key
			InputMap.action_add_event(action, key)
		elif code < 0:
			var button := InputEventMouseButton.new()
			button.button_index = -code as MouseButton
			InputMap.action_add_event(action, button)
	keys_changed.emit()


func screen_size() -> Vector2i:
	return DisplayServer.screen_get_size(get_window().current_screen)


## The window sizes that fit on this monitor.
func available_sizes() -> Array[Vector2i]:
	var screen := screen_size()
	var fitting: Array[Vector2i] = SIZES.filter(
			func(option: Vector2i) -> bool: return option.x <= screen.x and option.y <= screen.y)
	if fitting.is_empty():
		fitting.append(DEFAULT_SIZE)
	return fitting


## While the game runs inside the Godot editor, the editor controls its window.
func can_apply() -> bool:
	return not Engine.is_embedded_in_editor()


func apply() -> void:
	if not can_apply():
		return
	var window := get_window()
	match mode:
		Mode.FULLSCREEN:
			window.mode = Window.MODE_EXCLUSIVE_FULLSCREEN
		Mode.WINDOWED_FULLSCREEN:
			window.mode = Window.MODE_FULLSCREEN
		Mode.WINDOWED:
			window.mode = Window.MODE_WINDOWED
			# Leaving full screen takes a moment, and would undo the new size.
			await get_tree().process_frame
			if mode != Mode.WINDOWED:
				return
			if not window_size in available_sizes():
				window_size = available_sizes()[-1]
			window.size = window_size
			# Centred, with the title bar always within reach.
			var usable := DisplayServer.screen_get_usable_rect(window.current_screen)
			var title_bar := window.position - window.get_position_with_decorations()
			window.position = (usable.position + (usable.size - window_size) / 2).max(usable.position + title_bar)
