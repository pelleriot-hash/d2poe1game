class_name Campfire
extends Control
## The living campfire scene behind the character screens, with the classes standing around it.
## Pictures and their places come from tools/make_menu_art.py, by way of data/menu.json.

## A class was clicked.
signal picked(class_id: String)

const FOLDER := "res://assets/menu/"
const FLAME_FRAMES := 32
const FLAME_SPEED := 16.0
const FLAME_SIZE := 1.6
## How long one breath takes, by the fire and in the pose.
const BREATH_SECONDS := 4.0
const STEP_SECONDS := 1.7
## Stepping back is quicker than stepping forward.
const BACK_SPEED := 1.5
const BLEND_SECONDS := 0.18
## At least this much of the picture's width is always shown, so that everyone is in it.
const NEEDED_WIDTH := 1800.0
const DIM := Color(0.80, 0.80, 0.86)
const HOVERED := Color(1.35, 1.25, 1.15)

## The classes to show around the fire. Set it before adding the scene.
var class_ids: Array[String] = []

var _about: Dictionary = GameData.menu
var _stage := Node2D.new()
var _firelight := Sprite2D.new()
var _flame := Sprite2D.new()
var _figures: Dictionary[String, Figure] = {}
var _selected := ""
var _hovered := ""
var _time := randf() * 100.0


static func has_figure(class_id: String) -> bool:
	return GameData.menu.figures.has(class_id)


func _ready() -> void:
	Sounds.place("campfire")
	clip_contents = true
	# Everything else on the screen is in front, however the figures are sorted among themselves.
	z_index = -200
	_stage.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	add_child(_stage)
	_add_picture(Sprite2D.new(), "scene")
	_add_picture(_firelight, "scene_firelight")
	_firelight.material = _added_light()
	for id: String in class_ids:
		if has_figure(id):
			_figures[id] = Figure.new(id, _about.figures[id])
			_stage.add_child(_figures[id])
	_add_fire(Vector2(_about.middle[0], _about.middle[1]))
	resized.connect(_fit)
	_fit()


func _add_picture(sprite: Sprite2D, picture: String) -> void:
	sprite.texture = load(FOLDER + picture + ".webp")
	sprite.centered = false
	_stage.add_child(sprite)


static func _added_light() -> CanvasItemMaterial:
	var added := CanvasItemMaterial.new()
	added.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	return added


func _add_fire(at: Vector2) -> void:
	_flame.texture = load(FOLDER + "flame.webp")
	_flame.hframes = FLAME_FRAMES
	_flame.offset.y = -_flame.texture.get_height() / 2.0
	_flame.position = at + Vector2(0, 8)
	_flame.scale = Vector2.ONE * FLAME_SIZE
	_flame.z_index = 100
	_stage.add_child(_flame)
	var sparks := CPUParticles2D.new()
	sparks.position = at - Vector2(0, 90)
	sparks.z_index = 101
	sparks.amount = 26
	sparks.lifetime = 3.4
	sparks.preprocess = 4.0
	sparks.emission_shape = CPUParticles2D.EMISSION_SHAPE_SPHERE
	sparks.emission_sphere_radius = 34.0
	sparks.direction = Vector2.UP
	sparks.spread = 24.0
	sparks.gravity = Vector2(9, -34)
	sparks.initial_velocity_min = 40.0
	sparks.initial_velocity_max = 130.0
	sparks.tangential_accel_min = -30.0
	sparks.tangential_accel_max = 30.0
	sparks.scale_amount_min = 1.5
	sparks.scale_amount_max = 3.2
	var fade := Gradient.new()
	fade.set_color(0, Color(1.0, 0.62, 0.22, 1.0))
	fade.set_color(1, Color(0.7, 0.1, 0.0, 0.0))
	sparks.color_ramp = fade
	sparks.material = _added_light()
	_stage.add_child(sparks)


## Covers the whole screen. On a narrow screen everyone stays in the picture instead.
func _fit() -> void:
	var whole := Vector2(_about.size[0], _about.size[1])
	var zoom := minf(maxf(size.x / whole.x, size.y / whole.y), size.x / NEEDED_WIDTH)
	_stage.scale = Vector2.ONE * zoom
	_stage.position = (size - whole * zoom) / 2.0


func _process(delta: float) -> void:
	_time += delta
	_flame.frame = int(_time * FLAME_SPEED) % FLAME_FRAMES
	var wave := sin(_time * 2.3) * 0.4 + sin(_time * 5.1 + 1.0) * 0.35 + sin(_time * 11.3 + 2.0) * 0.25
	var glow := 0.92 + 0.10 * wave
	_firelight.modulate = Color(glow, glow, glow)
	for figure: Figure in _figures.values():
		figure.wavering = 1.0 + 0.05 * wave


## The class steps forward into the light, and whoever stood there steps back. "" sends everyone back.
func select(class_id: String) -> void:
	_selected = class_id
	for id: String in _figures:
		_figures[id].chosen = id == class_id
		_figures[id].hovered = id == _hovered


func selected() -> String:
	return _selected


## The class at a spot of this control, or "".
func class_at(spot: Vector2) -> String:
	var at := (spot - _stage.position) / _stage.scale
	var best := ""
	for id: String in _figures:
		if _figures[id].body().has_point(at) and (best == "" or _figures[id].z_index > _figures[best].z_index):
			best = id
	return best


func figure(class_id: String) -> Figure:
	return _figures.get(class_id)


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_hover(class_at(event.position))
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var id := class_at(event.position)
		if id != "":
			picked.emit(id)


func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT:
		_hover("")


func _hover(class_id: String) -> void:
	if class_id == _hovered:
		return
	_hovered = class_id
	mouse_default_cursor_shape = CURSOR_POINTING_HAND if class_id != "" else CURSOR_ARROW
	for id: String in _figures:
		_figures[id].hovered = id == class_id


## One class by the fire: it breathes, steps forward when chosen, and holds its pose.
class Figure extends Node2D:
	var chosen := false
	var hovered := false
	var wavering := 1.0
	## 0 is standing by the fire, 1 is standing in front.
	var forward := 0.0

	var _about: Dictionary
	var _path: String
	var _pose := ""
	## How far the movement is from the picture shown to the next, from 0 to 1.
	var _blend := 0.0
	var _time := randf() * 10.0
	## Pictures that are still being loaded, and those that are kept at hand.
	var _fetching: Array[String] = []
	var _sheets: Dictionary[String, Texture2D] = {}
	var _shadow := Sprite2D.new()
	var _body := Sprite2D.new()
	## The picture that comes next, shown faintly over this one, so that a movement runs smoothly between them.
	var _next := Sprite2D.new()
	## The last picture before a change of pose, which fades out so that nothing jumps.
	var _before := Sprite2D.new()

	func _init(class_id: String, about: Dictionary) -> void:
		_about = about
		_path = FOLDER + class_id + "_"
		for sprite: Sprite2D in [_shadow, _body, _next, _before]:
			sprite.centered = false
			add_child(sprite)
		_shadow.modulate.a = 0.9
		_before.modulate.a = 0.0
		# The other pictures are fetched while the player looks around.
		for pose: String in ["selected", "hold"]:
			for kind: String in ["", "_shadow"]:
				_fetching.append(_path + pose + kind + ".webp")
				ResourceLoader.load_threaded_request(_fetching[-1])
		_show("idle", 0)

	func _fetch(path: String) -> Texture2D:
		if path not in _fetching:
			return load(path)
		_fetching.erase(path)
		return ResourceLoader.load_threaded_get(path)

	func _exit_tree() -> void:
		for path: String in _fetching.duplicate():
			_fetch(path)

	## The space the body takes up in the picture, for the mouse.
	func body() -> Rect2:
		var now: Dictionary = _about[_pose]
		var all := Rect2(now.at[0], now.at[1], now.size[0], now.size[1])
		return all.grow_individual(-all.size.x * 0.12, 0, -all.size.x * 0.12, 0)

	func pose() -> String:
		return _pose

	func _process(delta: float) -> void:
		for path: String in _fetching.duplicate():
			if ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_LOADED:
				_sheets[path] = _fetch(path)
		_time += delta
		forward = move_toward(forward, 1.0 if chosen else 0.0, delta / float(_about.get("step_seconds", STEP_SECONDS)) * (1.0 if chosen else BACK_SPEED))
		if forward == 0.0:
			_play("idle", _breath(_about.idle.frames))
		elif forward == 1.0:
			_play("hold", _breath(_about.hold.frames))
		else:
			_play("selected", forward * (_about.selected.frames - 1))
		var tone := HOVERED if hovered and not chosen else DIM.lerp(Color.WHITE, forward)
		tone = Color(tone.r * wavering, tone.g * wavering, tone.b * wavering)
		_body.modulate = _body.modulate.lerp(tone, minf(1.0, delta * 9.0))
		_before.modulate = Color(_body.modulate, maxf(0.0, _before.modulate.a - delta / BLEND_SECONDS))
		_next.modulate = Color(_body.modulate, _blend)
		z_index = roundi(lerpf(_about.depth[0], _about.depth[1], smoothstep(0.0, 1.0, forward)) * 50.0) + 50

	## Which picture of a breath it is, with how far on it is towards the next one.
	func _breath(frames: float) -> float:
		return fposmod(_time / BREATH_SECONDS, 1.0) * frames

	func _play(pose_: String, at: float) -> void:
		var frames := int(_about[pose_].frames)
		var frame := mini(int(at), frames - 1)
		_blend = at - frame
		if pose_ != _pose:
			if pose_ != "selected" and _pose == "selected" or pose_ == "selected":
				_time = 0.0
			for value: String in ["texture", "hframes", "vframes", "frame", "position"]:
				_before.set(value, _body.get(value))
			_before.modulate.a = 1.0
			_show(pose_, 0 if pose_ != "selected" else frame)
		else:
			_body.frame = frame
			_shadow.frame = frame
		# A breath comes round to its first picture again. The steps forward end on their last one.
		_next.frame = mini(_body.frame + 1, frames - 1) if pose_ == "selected" else (_body.frame + 1) % frames

	func _show(pose_: String, frame: int) -> void:
		_pose = pose_
		var now: Dictionary = _about[pose_]
		_set_sheet(_body, _path + pose_ + ".webp", now.at, now.size, now.columns, frame)
		_set_sheet(_next, _path + pose_ + ".webp", now.at, now.size, now.columns, frame)
		_set_sheet(_shadow, _path + pose_ + "_shadow.webp", now.shadow_at, now.shadow_size, now.shadow_columns, frame)

	func _set_sheet(sprite: Sprite2D, path: String, at: Array, across: Array, columns: float, frame: int) -> void:
		sprite.frame = 0
		if not _sheets.has(path):
			_sheets[path] = _fetch(path)
		sprite.texture = _sheets[path]
		sprite.hframes = int(columns)
		sprite.scale = Vector2.ONE * across[0] * columns / sprite.texture.get_width()
		sprite.vframes = roundi(sprite.texture.get_height() * sprite.scale.y / across[1])
		sprite.position = Vector2(at[0], at[1])
		sprite.frame = frame
