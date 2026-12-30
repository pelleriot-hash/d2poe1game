class_name GroundItem
extends Node2D
## An item lying on the ground, with its name in the colour of its rarity. Click it to pick it up.

## The longest side of the picture on the ground, in pixels.
const LENGTH := 74.0
const LETTERS := 16
const BACK_COLOR := Color(0.02, 0.018, 0.016, 0.8)
const HOVER_COLOR := Color(0.2, 0.17, 0.13, 0.92)

var item: Dictionary
var grid_position: Vector2
var _picture := Sprite2D.new()
var _name := Label.new()
var _back := StyleBoxFlat.new()


func _init(new_item: Dictionary, at: Vector2, title: String, color: Color, icon: Texture2D) -> void:
	item = new_item
	grid_position = at
	position = AreaMap.to_screen(at)
	_picture.texture = icon
	_picture.scale = Vector2.ONE * LENGTH / maxf(icon.get_width(), icon.get_height())
	# Long things lie on their side.
	if icon.get_height() > icon.get_width() * 1.5:
		_picture.rotation_degrees = 68.0
	add_child(_picture)
	_name.text = title
	_name.z_index = LightLayer.Z + 5
	_name.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_name.add_theme_font_size_override("font_size", LETTERS)
	_name.add_theme_color_override("font_color", color)
	_back.bg_color = BACK_COLOR
	_back.set_content_margin_all(2)
	_back.content_margin_left = 7
	_back.content_margin_right = 7
	_name.add_theme_stylebox_override("normal", _back)
	# The darkness of an area is for the things in it, not for writing.
	var bright := CanvasItemMaterial.new()
	bright.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	_name.material = bright
	add_child(_name)


func _ready() -> void:
	_name.reset_size()
	place_name(0.0)


## Where the name is on the ground, for finding names that overlap.
func name_rect() -> Rect2:
	return Rect2(position + _name.position, _name.size)


## Puts the name this many pixels higher than usual.
func place_name(higher: float) -> void:
	_name.position = Vector2(-_name.size.x / 2.0, -26.0 - _name.size.y - higher)


func is_under(point: Vector2) -> bool:
	return name_rect().has_point(point) or point.distance_to(position) < LENGTH * 0.3


func highlight(on: bool) -> void:
	_back.bg_color = HOVER_COLOR if on else BACK_COLOR
	_name.z_index = LightLayer.Z + (6 if on else 5)
	_picture.modulate = Color(1.4, 1.4, 1.4) if on else Color.WHITE


## Moves names up until none covers another. The lowest one stays where it is.
static func spread_names(all: Array[GroundItem]) -> void:
	var sorted := all.duplicate()
	sorted.sort_custom(func(a: GroundItem, b: GroundItem) -> bool: return a.position.y > b.position.y)
	var placed: Array[Rect2] = []
	for one: GroundItem in sorted:
		var higher := 0.0
		one.place_name(higher)
		var again := true
		while again:
			again = false
			for other: Rect2 in placed:
				if other.grow(1.0).intersects(one.name_rect()):
					higher += one.name_rect().end.y - other.position.y + 2.0
					one.place_name(higher)
					again = true
		placed.append(one.name_rect())
