class_name WaypointView
extends VBoxContainer
## The waypoint window, as in Diablo 2: a tab for each act, with all its waypoints in order.
## Those not found yet are dark and can't be chosen.

signal chosen(area: String)
signal close_pressed

const WIDTH := Pane.SIZE.x
const ROW := Vector2(WIDTH, 41)
const ROWS := 8
const PICTURE_SCALE := 0.3
const NUMERALS: Array[String] = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
const FAINT_COLOR := Color(0.38, 0.38, 0.39)
const STONE: Texture2D = preload("res://assets/camp/waypoint.png")
const SIGNS: Texture2D = preload("res://assets/camp/waypoint_glow.png")

var waypoints: Waypoints
var act := 1
var _here := ""
var _tabs := HBoxContainer.new()
var _list := VBoxContainer.new()


func setup(new_waypoints: Waypoints) -> void:
	waypoints = new_waypoints
	add_theme_constant_override("separation", 6)
	var title := Label.new()
	title.text = "Waypoints"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 19)
	title.add_theme_color_override("font_color", InventoryView.GOLD_COLOR)
	add_child(title)
	_tabs.add_theme_constant_override("separation", 2)
	add_child(_tabs)
	_list.custom_minimum_size = Vector2(WIDTH, ROW.y * ROWS)
	_list.add_theme_constant_override("separation", 0)
	add_child(_list)
	custom_minimum_size = Pane.SIZE
	# The Close button sits at the bottom of the panel.
	var space := Control.new()
	space.size_flags_vertical = Control.SIZE_EXPAND_FILL
	add_child(space)
	var close := _button("Close", InventoryView.TITLE_COLOR)
	close.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	close.pressed.connect(close_pressed.emit)
	add_child(close)


## `here` is the area of the waypoint the character stands on.
func open(here: String) -> void:
	_here = here
	show_act(waypoints.act_of(here))


func show_act(which: int) -> void:
	act = which
	var acts := waypoints.by_act()
	_clear(_tabs)
	for number: int in acts:
		var tab := _button("Act " + NUMERALS[number - 1], InventoryView.GOLD_COLOR if number == act else FAINT_COLOR)
		tab.pressed.connect(show_act.bind(number))
		_tabs.add_child(tab)
	_clear(_list)
	for area: String in acts.get(act, []):
		_list.add_child(_row(area))


func _row(area: String) -> Button:
	var found := waypoints.is_found(area)
	var row := _button("", InventoryView.TITLE_COLOR)
	row.name = area
	row.custom_minimum_size = ROW
	row.disabled = not found or area == _here
	row.pressed.connect(chosen.emit.bind(area))
	for texture: Texture2D in [STONE, SIGNS]:
		if texture == SIGNS and not found:
			continue
		var origin: Array = Scenery.origins()[texture.resource_path.get_file().get_basename()]
		var picture := TextureRect.new()
		picture.texture = texture
		picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		picture.size = texture.get_size() * PICTURE_SCALE
		picture.position = Vector2(44, ROW.y / 2.0 + 1.0) - Vector2(origin[0], origin[1]) * PICTURE_SCALE
		picture.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
		picture.modulate = Color(1.7, 1.7, 1.7) if found else Color(0.8, 0.8, 0.8, 0.7)
		row.add_child(picture)
	var text := Label.new()
	text.text = waypoints.title(area)
	text.position = Vector2(92, 0)
	text.size = Vector2(ROW.x - 92, ROW.y)
	text.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	text.mouse_filter = Control.MOUSE_FILTER_IGNORE
	text.add_theme_font_size_override("font_size", 17)
	var color := SkillView.TITLE_COLOR if found else FAINT_COLOR
	if area == _here:
		color = InventoryView.GOLD_COLOR
		row.tooltip_text = "You are here."
	elif not found:
		row.tooltip_text = "Not found yet."
	else:
		row.mouse_entered.connect(text.add_theme_color_override.bind("font_color", NpcMenu.HOVER_COLOR))
		row.mouse_exited.connect(text.add_theme_color_override.bind("font_color", color))
	text.add_theme_color_override("font_color", color)
	row.add_child(text)
	return row


static func _button(text: String, color: Color) -> Button:
	var button := Button.new()
	button.text = text
	button.flat = true
	button.focus_mode = Control.FOCUS_NONE
	button.add_theme_font_size_override("font_size", 15)
	button.add_theme_color_override("font_color", color)
	button.add_theme_color_override("font_hover_color", NpcMenu.HOVER_COLOR)
	return button


static func _clear(parent: Node) -> void:
	for child: Node in parent.get_children():
		parent.remove_child(child)
		child.queue_free()
