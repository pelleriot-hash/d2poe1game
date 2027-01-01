extends CanvasLayer
## The loading screen: a loading bar over the main menu's background. It stays on top while the scenes
## behind it are changed.

## Loading is done and the screen is gone.
signal finished

## When true, the screen shows a door that opens instead. Its pictures are made by tools/make_loading_art.py.
const DOOR := false
const BACKGROUND := preload("res://scenes/main_menu_background.tscn")
const BAR_SIZE := Vector2(560, 40)
const CROSS_SIZE := Vector2(60, 52)
const STEPS := 9
const FOLDER := "res://assets/loading/step_%d.png"
## The pictures of now have "Loading..." and the bar painted on them. When false, the game draws both.
const PAINTED_BAR := true
## What the world is built from. It is fetched in the background, which the door can follow.
const WORLD_FOLDERS: Array[String] = ["res://assets/camp", "res://assets/monsters", "res://assets/npcs",
		"res://assets/minimap", "res://assets/ui/stone"]
## How much of the whole the fetching is. Building the world is the rest.
const FETCHED := 0.75
## How fast the door can swing, in whole openings a second, so that it never jumps.
const SWING := 4.0
## How long the open door is seen, and how long it takes to fade away.
const OPEN_SECONDS := 0.15
const FADE_SECONDS := 0.3

var busy := false
## How much is loaded, and how far the door has got, both from 0 to 1.
var progress := 0.0
var shown := 0.0

var _screen := Control.new()
var _door := TextureRect.new()
var _next := TextureRect.new()
var _bar := ProgressBar.new()
var _steps: Array[Texture2D] = []


func _ready() -> void:
	layer = 100
	process_mode = Node.PROCESS_MODE_ALWAYS
	_screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_screen)
	if DOOR:
		_add_door()
	else:
		_screen.add_child(BACKGROUND.instantiate())
	if not (DOOR and PAINTED_BAR):
		_add_bar()
	_screen.hide()
	set_process(false)


func _add_door() -> void:
	var black := ColorRect.new()
	black.color = Color.BLACK
	black.set_anchors_preset(Control.PRESET_FULL_RECT)
	_screen.add_child(black)
	for picture: TextureRect in [_door, _next]:
		picture.set_anchors_preset(Control.PRESET_FULL_RECT)
		picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		picture.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
		_screen.add_child(picture)


func _add_bar() -> void:
	var box := VBoxContainer.new()
	box.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	box.grow_horizontal = Control.GROW_DIRECTION_BOTH
	box.grow_vertical = Control.GROW_DIRECTION_BEGIN
	box.offset_bottom = -48.0
	box.add_theme_constant_override("separation", 10)
	var label := Label.new()
	label.text = "LOADING..."
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_color_override("font_outline_color", Color.BLACK)
	label.add_theme_constant_override("outline_size", 6)
	label.add_theme_font_size_override("font_size", 24)
	box.add_child(label)
	box.add_child(_carved_bar())
	_screen.add_child(box)


## The bar in the carved stone of the game windows, filled with embers, with a cross at each end.
func _carved_bar() -> Control:
	var holder := Control.new()
	holder.custom_minimum_size = BAR_SIZE
	var frame := Panel.new()
	frame.set_anchors_preset(Control.PRESET_FULL_RECT)
	var stone := StyleBoxTexture.new()
	stone.texture = load("res://assets/main_menu/button.png")
	stone.set_texture_margin_all(20.0)
	frame.add_theme_stylebox_override("panel", stone)
	holder.add_child(frame)

	var embers := Gradient.new()
	embers.offsets = PackedFloat32Array([0.0, 0.35, 0.55, 1.0])
	embers.colors = PackedColorArray([Color("f2a744"), Color("c2561a"), Color("93300e"), Color("3d1005")])
	var glow := GradientTexture2D.new()
	glow.gradient = embers
	glow.fill_to = Vector2(0, 1)
	glow.width = 8
	glow.height = 32
	var fill := StyleBoxTexture.new()
	fill.texture = glow
	_bar.add_theme_stylebox_override("background", StyleBoxEmpty.new())
	_bar.add_theme_stylebox_override("fill", fill)
	_bar.max_value = 1.0
	_bar.step = 0.0
	_bar.show_percentage = false
	_bar.set_anchors_preset(Control.PRESET_FULL_RECT)
	_bar.offset_left = 13.0
	_bar.offset_top = 12.0
	_bar.offset_right = -13.0
	_bar.offset_bottom = -12.0
	holder.add_child(_bar)

	for right: bool in [false, true]:
		var cross := TextureRect.new()
		cross.texture = load("res://assets/main_menu/bar_ornament.png")
		cross.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
		cross.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		cross.size = CROSS_SIZE
		cross.position = Vector2(BAR_SIZE.x if right else 0.0, BAR_SIZE.y / 2.0) - CROSS_SIZE / 2.0
		holder.add_child(cross)
	return holder


## Changes to the scene of the world with the door in front, for the character in Characters.current.
func enter(path: String) -> void:
	if busy:
		return
	busy = true
	progress = 0.0
	shown = 0.0
	if DOOR and _steps.is_empty():
		for step: int in STEPS:
			_steps.append(load(FOLDER % (step + 1)))
	_show_door()
	_screen.modulate.a = 1.0
	_screen.show()
	set_process(true)
	await _drawn()

	var wanted: Array[String] = [path]
	for folder: String in WORLD_FOLDERS + ["res://assets/characters/" + str(Characters.current.get("class", ""))]:
		_add_pictures(folder, wanted)
	for file: String in wanted:
		ResourceLoader.load_threaded_request(file)
	# Holding on to what was fetched keeps it until the world has taken it over.
	var fetched: Dictionary[String, Resource] = {}
	while fetched.size() < wanted.size():
		await get_tree().process_frame
		for file: String in wanted:
			if not fetched.has(file) and ResourceLoader.load_threaded_get_status(file) != ResourceLoader.THREAD_LOAD_IN_PROGRESS:
				fetched[file] = ResourceLoader.load_threaded_get(file)
		progress = FETCHED * fetched.size() / wanted.size()

	# Building the world holds everything up, so the door is brought up to date first.
	shown = progress
	_show_door()
	await _drawn()
	get_tree().change_scene_to_packed(fetched[path])
	await get_tree().scene_changed
	progress = 0.9
	# The first pictures of a new world take longer than the ones after.
	await _drawn()
	await _drawn()
	progress = 1.0

	while shown < 1.0:
		await get_tree().process_frame
	await get_tree().create_timer(OPEN_SECONDS).timeout
	var fade := create_tween()
	fade.tween_property(_screen, "modulate:a", 0.0, FADE_SECONDS)
	await fade.finished
	_screen.hide()
	set_process(false)
	busy = false
	finished.emit()


static func _add_pictures(folder: String, to: Array[String]) -> void:
	for file: String in ResourceLoader.list_directory(folder):
		if file.get_extension() == "png":
			to.append(folder.path_join(file))


## Waits until a frame is on the screen. Without a screen, as in the tests, only for the next frame.
func _drawn() -> void:
	await get_tree().process_frame
	if DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw


func _process(delta: float) -> void:
	# A frame that took long must not make the door leap.
	shown = move_toward(shown, progress, minf(delta, 0.05) * SWING)
	_show_door()


## Shows the step the door is at, blending into the next one.
func _show_door() -> void:
	_bar.value = shown
	if not DOOR:
		return
	var at := shown * (STEPS - 1)
	var step := mini(int(at), STEPS - 1)
	_door.texture = _steps[step]
	_next.texture = _steps[mini(step + 1, STEPS - 1)]
	_next.modulate.a = at - step


## Nothing behind the door can be clicked or typed at.
func _input(_event: InputEvent) -> void:
	if busy:
		get_viewport().set_input_as_handled()
