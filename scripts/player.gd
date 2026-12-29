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
const HEIGHT := 90.0 # From feet to head, in pixels.
## A cursor this near, in tiles, makes the character turn instead of run. It is
## a little wider once standing, so the character doesn't flicker between them.
const NEAR_RUNNING := 0.6
const NEAR_STANDING := 0.75

var map: AreaMap
var grid_position: Vector2
var speed := 3.5
var even_speed := 0.5
var _route: PackedVector2Array = []
var _walked := 0.0

@onready var sprite: Sprite2D = $Sprite


func setup(area_map: AreaMap, start: Vector2, class_data: Dictionary, game: Dictionary) -> void:
	map = area_map
	grid_position = start
	speed = game.walk_speed
	even_speed = game.even_speed
	sprite.texture = load(class_data.sprite)
	sprite.hframes = COLUMNS
	sprite.vframes = ROWS
	sprite.offset.y = FEET_FROM_BOTTOM - sprite.texture.get_height() / float(ROWS) / 2.0
	sprite.modulate = Color.from_string(class_data.tint, Color.WHITE)
	position = AreaMap.to_screen(grid_position)


## Runs to a spot on the screen, or only turns to it when it is close by.
func go_towards(screen_point: Vector2) -> void:
	var offset := screen_point - position
	if distance_from_body(offset) < (NEAR_RUNNING if is_walking() else NEAR_STANDING):
		stop()
		face(AreaMap.to_grid(offset + Vector2(0, HEIGHT / 2.0)))
	else:
		walk_to(AreaMap.to_grid(screen_point))


func walk_to(target: Vector2) -> void:
	_route = map.route(grid_position, target)
	if not _route.is_empty() and _route[-1].distance_to(grid_position) < 0.01:
		# Something is in the way.
		stop()
		face(target - grid_position)


func face(direction: Vector2) -> void:
	if direction.length() > 0.001:
		sprite.frame_coords.y = facing_row(direction)


func stop() -> void:
	_route.clear()


func is_walking() -> bool:
	return not _route.is_empty()


func _process(delta: float) -> void:
	var time_left := delta
	while time_left > 0.0 and is_walking():
		var step := _route[0] - grid_position
		face(step)
		var pace := speed * pace_factor(step, even_speed)
		var left := pace * time_left
		if step.length() <= left:
			time_left -= step.length() / pace
			_walked += step.length()
			grid_position = _route[0]
			_route.remove_at(0)
		else:
			grid_position += step.normalized() * left
			_walked += left
			time_left = 0.0
	if is_walking():
		sprite.frame_coords.x = 1 + int(_walked / STRIDE * (COLUMNS - 1)) % (COLUMNS - 1)
	else:
		sprite.frame_coords.x = 0
		_walked = 0.0
	position = AreaMap.to_screen(grid_position)


## The camera looks down at an angle, so the same speed over the ground looks half
## as fast going up or down the screen as going sideways. This makes up for some
## of that: 0 keeps the true ground speed, 1 looks equally fast in all directions.
static func pace_factor(direction: Vector2, evenness: float) -> float:
	if direction.is_zero_approx():
		return 1.0
	var seen := AreaMap.to_screen(direction.normalized()).length()
	return pow(AreaMap.to_screen(Vector2.RIGHT).length() / seen, evenness)


## How far a spot is from the character, in tiles, counting the whole body and
## not just the feet. `offset` is measured on the screen, from the feet.
static func distance_from_body(offset: Vector2) -> float:
	return AreaMap.to_grid(offset - Vector2(0, clampf(offset.y, -HEIGHT, 0.0))).length()


static func facing_row(direction: Vector2) -> int:
	return posmod(roundi((direction.angle() - PI / 4.0) / (PI / 4.0)), ROWS)
