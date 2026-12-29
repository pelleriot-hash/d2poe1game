class_name Player
extends Node2D
## A character walking around an area.
## Sprite sheets have 8 rows (facing down, down-left, left, up-left, up,
## up-right, right, down-right) and 13 columns (standing, then 12 moving frames).

const COLUMNS := 13
const ROWS := 8
## Tiles covered by one full cycle of the moving frames. It must match the art,
## or the feet slide over the ground.
const STRIDE := 1.6
const FEET_FROM_BOTTOM := 24.0

var map: AreaMap
var grid_position: Vector2
var speed := 3.5
var _route: PackedVector2Array = []
var _walked := 0.0

@onready var sprite: Sprite2D = $Sprite


func setup(area_map: AreaMap, start: Vector2, class_data: Dictionary, walk_speed: float) -> void:
	map = area_map
	grid_position = start
	speed = walk_speed
	sprite.texture = load(class_data.sprite)
	sprite.hframes = COLUMNS
	sprite.vframes = ROWS
	sprite.offset.y = FEET_FROM_BOTTOM - sprite.texture.get_height() / float(ROWS) / 2.0
	sprite.modulate = Color.from_string(class_data.tint, Color.WHITE)
	position = AreaMap.to_screen(grid_position)


func walk_to(target: Vector2) -> void:
	_route = map.route(grid_position, target)


func stop() -> void:
	_route.clear()


func is_walking() -> bool:
	return not _route.is_empty()


func _process(delta: float) -> void:
	var left := speed * delta
	while left > 0.0 and is_walking():
		var step := _route[0] - grid_position
		if step.length() > 0.001:
			sprite.frame_coords.y = facing_row(step)
		if step.length() <= left:
			left -= step.length()
			_walked += step.length()
			grid_position = _route[0]
			_route.remove_at(0)
		else:
			grid_position += step.normalized() * left
			_walked += left
			left = 0.0
	if is_walking():
		sprite.frame_coords.x = 1 + int(_walked / STRIDE * (COLUMNS - 1)) % (COLUMNS - 1)
	else:
		sprite.frame_coords.x = 0
		_walked = 0.0
	position = AreaMap.to_screen(grid_position)


static func facing_row(direction: Vector2) -> int:
	return posmod(roundi((direction.angle() - PI / 4.0) / (PI / 4.0)), ROWS)
