class_name CharacterCell
extends Button
## One saved character in the grid: the figure as it looks in the game, with its name, level and class.

const EMPTY := preload("res://assets/character_select/slot_empty.png")
const FILLED := preload("res://assets/character_select/slot.png")
const CHOSEN := preload("res://assets/character_select/slot_chosen.png")
const SIZE := Vector2(492, 141)
## Where the figure has to stay, well inside the box's frame.
const PORTRAIT := Rect2(20, 11, 136, 119)
## The figures are shown this much larger than their pictures, unless that would not fit.
const ZOOM := 1.4
const TEXT_LEFT := 174.0
const GOLD := Color(0.88, 0.85, 0.79)
const GREY := Color(0.68, 0.67, 0.65)

## The pixels that are drawn on in a frame of a sheet, so that each is only looked for once.
static var _used: Dictionary[String, Rect2] = {}

var character: Dictionary = {}
var playable := false
var _figure: Player


## An empty Dictionary makes an empty place.
func _init(who: Dictionary) -> void:
	character = who
	custom_minimum_size = SIZE
	toggle_mode = true
	for state: String in ["normal", "hover", "pressed", "hover_pressed", "disabled", "focus"]:
		add_theme_stylebox_override(state, StyleBoxEmpty.new())
	if who.is_empty():
		disabled = true
		focus_mode = Control.FOCUS_NONE
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		return
	playable = GameData.classes.has(who.class)
	var level := 1
	var kind := "Class no longer exists"
	if playable:
		var about: Dictionary = GameData.classes[who.class]
		var stats := CharacterStats.new(about, GameData.stats)
		stats.restore(Characters.load_progress(who.id))
		level = stats.level
		kind = about.name
		_add_figure(about)
	_add_line(who.name, 22, 27, GOLD)
	_add_line("Level %d" % level, 60, 21, GREY)
	_add_line(kind, 89, 21, GREY)


func _add_figure(about: Dictionary) -> void:
	var inventory := Inventory.new(GameData.inventory, GameData.items, ItemModifiers.new(GameData.modifiers, GameData.uniques, GameData.sockets))
	var saved := Characters.load_inventory(character.id)
	if saved.is_empty():
		inventory.start_with(about)
	else:
		inventory.restore(saved)
	# The same figure as in the game, standing still, with what it wears and holds and how that glows.
	_figure = Player.new()
	for part: String in ["Sprite", "Weapon", "LeftWeapon"]:
		var layer := Sprite2D.new()
		layer.name = part
		layer.flip_h = part == "LeftWeapon"
		_figure.add_child(layer)
	_figure.process_mode = Node.PROCESS_MODE_DISABLED
	_figure.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	add_child(_figure)
	_figure.ready.connect(func() -> void:
		_figure.setup(null, Vector2.ZERO, about, GameData.game)
		_figure.wear(inventory.worn_look())
		_figure.hold_weapon(inventory.held_weapon(), inventory.held_weapon(true))
		_figure.glow(inventory.held_effect(), inventory.held_effect(true))
		fit_figure())


## Sizes and places the figure so that all of it, weapons too, is inside PORTRAIT.
func fit_figure() -> void:
	var drawn := _drawn()
	var zoom := minf(ZOOM, minf(PORTRAIT.size.x / drawn.size.x, PORTRAIT.size.y / drawn.size.y))
	_figure.scale = Vector2.ONE * zoom
	_figure.position = PORTRAIT.get_center() - drawn.get_center() * zoom


## The space the figure takes up in the box, or nothing for an empty place.
func figure_box() -> Rect2:
	if _figure == null:
		return Rect2()
	var drawn := _drawn()
	return Rect2(_figure.position + drawn.position * _figure.scale.x, drawn.size * _figure.scale.x)


## What is drawn of the figure, around its feet.
func _drawn() -> Rect2:
	var all := Rect2()
	for layer: Sprite2D in _figure.get_children():
		if not layer.visible:
			continue
		var frame := Vector2(layer.texture.get_width() / layer.hframes, layer.texture.get_height() / layer.vframes)
		var key := "%s %s %s" % [layer.texture.resource_path, layer.frame_coords, Vector2i(layer.hframes, layer.vframes)]
		if not _used.has(key):
			var sheet := layer.texture.get_image()
			_used[key] = _solid(sheet.get_region(Rect2i(Vector2i(Vector2(layer.frame_coords) * frame), Vector2i(frame))))
		var part := _used[key]
		if part.size == Vector2.ZERO:
			continue
		if layer.flip_h:
			part.position.x = frame.x - part.end.x
		part.position += layer.offset - frame / 2.0
		all = part if all.size == Vector2.ZERO else all.merge(part)
	return all


## The part of a picture that can be seen well. The faint edge of a shadow doesn't count.
static func _solid(picture: Image) -> Rect2:
	picture.convert(Image.FORMAT_RGBA8)
	var bytes := picture.get_data()
	var width := picture.get_width()
	var low := Vector2i(width, picture.get_height())
	var high := Vector2i(-1, -1)
	for i: int in width * picture.get_height():
		if bytes[i * 4 + 3] > 100:
			var at := Vector2i(i % width, i / width)
			low = low.min(at)
			high = high.max(at)
	return Rect2(low, high - low + Vector2i.ONE) if high.x >= 0 else Rect2()


func _add_line(text_: String, top: float, letters: int, color: Color) -> void:
	var label := Label.new()
	label.text = text_
	label.position = Vector2(TEXT_LEFT, top)
	label.size = Vector2(SIZE.x - TEXT_LEFT - 18, 30)
	label.clip_text = true
	label.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", letters)
	label.add_theme_color_override("font_color", color)
	label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(label)


func _draw() -> void:
	var all := Rect2(Vector2.ZERO, SIZE)
	draw_texture_rect(EMPTY if character.is_empty() else CHOSEN if button_pressed else FILLED, all, false)
	if character.is_empty():
		return
	if button_pressed:
		draw_rect(all.grow(-3), Color(0.9, 0.86, 0.76, 0.07))
		draw_rect(all.grow(-1), Color(0.86, 0.82, 0.72, 0.85), false, 2.0)
	elif is_hovered():
		draw_rect(all.grow(-10), Color(1, 0.95, 0.85, 0.05))
