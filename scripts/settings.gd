extends Node
## Display settings. Saved on this computer and applied when the game starts.

enum Mode { WINDOWED, WINDOWED_FULLSCREEN, FULLSCREEN }

const FILE := "user://settings.cfg"
const DEFAULT_SIZE := Vector2i(1280, 720)
const SIZES: Array[Vector2i] = [
	Vector2i(1280, 720), Vector2i(1366, 768), Vector2i(1600, 900), Vector2i(1920, 1080),
	Vector2i(1920, 1200), Vector2i(2560, 1440), Vector2i(3440, 1440), Vector2i(3840, 2160),
]

var mode := Mode.WINDOWED
## The size of the game when windowed. Full screen always uses the monitor's own.
var window_size := DEFAULT_SIZE


func _ready() -> void:
	load_file()
	if mode != Mode.WINDOWED or window_size != DEFAULT_SIZE:
		apply()


func load_file() -> void:
	var config := ConfigFile.new()
	if config.load(FILE) != OK:
		return
	var saved_mode: Variant = config.get_value("display", "mode", Mode.WINDOWED)
	if saved_mode is int and saved_mode in Mode.values():
		mode = saved_mode
	var saved_size: Variant = config.get_value("display", "window_size", DEFAULT_SIZE)
	if saved_size is Vector2i and saved_size in SIZES:
		window_size = saved_size


func save_file() -> void:
	var config := ConfigFile.new()
	config.set_value("display", "mode", mode)
	config.set_value("display", "window_size", window_size)
	config.save(FILE)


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
