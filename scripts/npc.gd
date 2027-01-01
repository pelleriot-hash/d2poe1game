class_name Npc
extends Node2D
## A person standing in an area. Who they are is in data/npcs.json, and where they stand is in data/areas.json.

## Half the width of the space they take up, in tiles.
const BODY := 0.2
## The part of the picture that can be clicked, measured from the feet.
const CLICK_AREA := Rect2(-32, -122, 64, 132)
const HEAD := Vector2(0, -128)
const HOVER_COLOR := Color(1.35, 1.35, 1.35)

var data: Dictionary
## Their id in npcs.json.
var id := ""
var grid_position: Vector2
## What they sell, or null if they don't trade.
var shop: Shop
## Goods to gamble on, or null.
var gamble_shop: GambleShop
var _sprite := Sprite2D.new()
## How long their movement takes before it starts again, or 0 for someone who stands still.
var _loop := 0.0
var _time := 0.0
var _name := Label.new()
var _mark := Label.new()


func setup(npc_data: Dictionary, at: Vector2) -> void:
	data = npc_data
	grid_position = at
	position = AreaMap.to_screen(at)
	_sprite.texture = load(data.sprite)
	# Their own pictures are seen from eight sides, with one column for each moment of their movement.
	_sprite.hframes = int(data.get("columns", Player.COLUMNS))
	_loop = data.get("seconds", 0.0)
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
	_name.add_theme_font_size_override("font_size", 21)
	_name.add_theme_constant_override("outline_size", 6)
	_name.add_theme_color_override("font_outline_color", Color.BLACK)
	_name.hide()
	add_child(_name)
	_mark.text = "!"
	_mark.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_mark.size = Vector2(60, 50)
	_mark.position = HEAD - Vector2(30, 74)
	_mark.z_index = LightLayer.Z + 10
	_mark.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_mark.add_theme_font_size_override("font_size", 39)
	_mark.add_theme_constant_override("outline_size", 8)
	_mark.add_theme_color_override("font_color", Color(1.0, 0.78, 0.25))
	_mark.add_theme_color_override("font_outline_color", Color.BLACK)
	# Bright even at night.
	var bright := CanvasItemMaterial.new()
	bright.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	_mark.material = bright
	_mark.hide()
	add_child(_mark)


func _process(delta: float) -> void:
	if _loop > 0.0:
		_time = fmod(_time + delta, _loop)
		_sprite.frame_coords.x = int(_time / _loop * _sprite.hframes)


## Shows the ! of someone with a new quest, or one to hand in.
func mark(on: bool) -> void:
	_mark.visible = on


## Lights them up, outlines them and shows their name while the cursor is on them.
func highlight(on: bool) -> void:
	_sprite.modulate = HOVER_COLOR if on else Color.WHITE
	_name.visible = on
	HoverOutline.show_on(_sprite, on, HoverOutline.PERSON)


func face(point: Vector2) -> void:
	_sprite.frame_coords.y = Player.facing_row(point - grid_position)


func is_under(screen_point: Vector2) -> bool:
	return CLICK_AREA.has_point(screen_point - position)
