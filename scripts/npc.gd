class_name Npc
extends Node2D
## A person standing in an area. Who they are is in data/npcs.json, and where they stand is in data/areas.json.

## Half the width of the space they take up, in tiles.
const BODY := 0.2
## The part of the picture that can be clicked, measured from the feet.
const CLICK_AREA := Rect2(-26, -98, 52, 108)
const HEAD := Vector2(0, -104)
const HOVER_COLOR := Color(1.35, 1.35, 1.35)

var data: Dictionary
var grid_position: Vector2
## What they sell, or null if they don't trade.
var shop: Shop
var _sprite := Sprite2D.new()
var _name := Label.new()


func setup(npc_data: Dictionary, at: Vector2) -> void:
	data = npc_data
	grid_position = at
	position = AreaMap.to_screen(at)
	_sprite.texture = load(data.sprite)
	_sprite.hframes = Player.COLUMNS
	_sprite.vframes = Player.ROWS
	_sprite.offset.y = Player.FEET_FROM_BOTTOM - _sprite.texture.get_height() / float(Player.ROWS) / 2.0
	_sprite.self_modulate = Color.from_string(data.tint, Color.WHITE)
	add_child(_sprite)
	_name.text = data.name
	_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_name.size = Vector2(300, 30)
	_name.position = HEAD - Vector2(150, 32)
	_name.z_index = 10
	_name.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_name.add_theme_font_size_override("font_size", 22)
	_name.add_theme_constant_override("outline_size", 6)
	_name.add_theme_color_override("font_outline_color", Color.BLACK)
	_name.hide()
	add_child(_name)


## Lights them up and shows their name while the cursor is on them.
func highlight(on: bool) -> void:
	_sprite.modulate = HOVER_COLOR if on else Color.WHITE
	_name.visible = on


func face(point: Vector2) -> void:
	_sprite.frame_coords.y = Player.facing_row(point - grid_position)


func is_under(screen_point: Vector2) -> bool:
	return CLICK_AREA.has_point(screen_point - position)
