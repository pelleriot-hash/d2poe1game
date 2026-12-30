class_name TravelSpot
extends Node2D
## Something to click that takes the character elsewhere: a waypoint or a town portal.

const HOVER_COLOR := Color(1.3, 1.3, 1.3)

var grid_position: Vector2
var _name := Label.new()


## `top` is how many pixels above the ground its name hangs.
func _set_up(at: Vector2, title: String, top: float) -> void:
	grid_position = at
	position = AreaMap.to_screen(at).round()
	_name.text = title
	_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_name.size = Vector2(300, 30)
	_name.position = Vector2(-150, -top - 34)
	_name.z_index = 10
	_name.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_name.add_theme_font_size_override("font_size", 22)
	_name.add_theme_constant_override("outline_size", 6)
	_name.add_theme_color_override("font_outline_color", Color.BLACK)
	_name.hide()
	add_child(_name)


## Lights it up and shows its name while the cursor is on it.
func highlight(on: bool) -> void:
	_name.visible = on


func is_under(_screen_point: Vector2) -> bool:
	return false


## How near the character has to be to use it, in tiles.
func use_distance() -> float:
	return 0.6
