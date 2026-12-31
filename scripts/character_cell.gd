class_name CharacterCell
extends Button
## One saved character in the grid: the figure as it stands in the game, with its name, level and class.

const BOX := preload("res://scenes/stone_box.tres")
const SIZE := Vector2(330, 118)
const GOLD := Color(0.86, 0.85, 0.81)
const GREY := Color(0.62, 0.62, 0.62)
const FEET := Vector2(56, 104)
const RING := Color(0.66, 0.68, 0.74)

var character: Dictionary = {}
var playable := false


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
	_add_line(who.name, 22, 20, GOLD)
	_add_line("Level %d" % level, 53, 14, GREY)
	_add_line(kind, 74, 14, GREY)


func _add_figure(about: Dictionary) -> void:
	var inventory := Inventory.new(GameData.inventory, GameData.items, ItemModifiers.new(GameData.modifiers, GameData.uniques, GameData.sockets))
	var saved := Characters.load_inventory(character.id)
	if saved.is_empty():
		inventory.start_with(about)
	else:
		inventory.restore(saved)
	# The same figure as in the game, standing still.
	var figure := Player.new()
	for part: String in ["Sprite", "Weapon", "LeftWeapon"]:
		var layer := Sprite2D.new()
		layer.name = part
		layer.flip_h = part == "LeftWeapon"
		figure.add_child(layer)
	figure.process_mode = Node.PROCESS_MODE_DISABLED
	add_child(figure)
	figure.ready.connect(func() -> void:
		figure.setup(null, Vector2.ZERO, about, GameData.game)
		figure.hold_weapon(inventory.held_weapon(), inventory.held_weapon(true))
		figure.position = FEET)


func _add_line(text_: String, top: float, letters: int, color: Color) -> void:
	var label := Label.new()
	label.text = text_
	label.position = Vector2(112, top)
	label.size = Vector2(SIZE.x - 124, 26)
	label.clip_text = true
	label.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	label.add_theme_font_size_override("font_size", letters)
	label.add_theme_color_override("font_color", color)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(label)


func _draw() -> void:
	var all := Rect2(Vector2.ZERO, size)
	draw_style_box(BOX, all)
	if character.is_empty():
		draw_rect(all, Color(0, 0, 0, 0.45))
	elif button_pressed:
		draw_rect(all.grow(-3), Color(0.35, 0.42, 0.6, 0.18))
		draw_rect(all.grow(-2), RING, false, 2.0)
	elif is_hovered():
		draw_rect(all.grow(-3), Color(0.8, 0.85, 1.0, 0.06))
	# The chosen one is bright, the others stand in the dark.
	modulate = Color.WHITE if button_pressed or character.is_empty() else Color(0.86, 0.86, 0.86) if is_hovered() else Color(0.68, 0.68, 0.70)
