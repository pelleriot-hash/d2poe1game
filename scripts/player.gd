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
## A cursor this near the feet, in tiles, is too close to point anywhere.
const ON_FEET := 0.2
## How long a running character keeps going while the cursor is on its feet, so
## that the cursor can pass over it without a stop.
const PASS_OVER_SECONDS := 0.2
const REROUTE_SECONDS := 0.1

var map: AreaMap
var grid_position: Vector2
var speed := 3.5
var even_speed := 0.5
var _route: PackedVector2Array = []
var _walked := 0.0
var _heading := Vector2.ZERO
var _on_feet := 0.0
var _since_reroute := 0.0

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


## Follows a held cursor. Call this every frame while the button is down.
func follow(screen_point: Vector2, delta: float) -> void:
	var target := AreaMap.to_grid(screen_point)
	var offset := target - grid_position
	_since_reroute += delta
	if offset.length() < ON_FEET:
		_on_feet += delta
		if is_walking() and _on_feet < PASS_OVER_SECONDS:
			walk_to(grid_position + _heading * ON_FEET * 2.0)
		else:
			stop()
			face(offset)
		return
	_on_feet = 0.0
	# Searching a way around things every frame could make the character dither.
	if _remaining() < 0.5 or _since_reroute >= REROUTE_SECONDS or map.can_walk_straight(grid_position, target):
		walk_to(target)


## Goes to one clicked spot, or only turns if the click is on the feet.
func go_to(screen_point: Vector2) -> void:
	var target := AreaMap.to_grid(screen_point)
	_on_feet = 0.0
	if target.distance_to(grid_position) < ON_FEET:
		stop()
		face(target - grid_position)
	else:
		walk_to(target)


## Whether the character will still be on its way a moment from now.
func is_far_from_done() -> bool:
	return _remaining() > 0.15


func _remaining() -> float:
	var total := 0.0
	var here := grid_position
	for point: Vector2 in _route:
		total += here.distance_to(point)
		here = point
	return total


func walk_to(target: Vector2) -> void:
	_since_reroute = 0.0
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
			_heading = step.normalized()
			grid_position += _heading * left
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


static func facing_row(direction: Vector2) -> int:
	return posmod(roundi((direction.angle() - PI / 4.0) / (PI / 4.0)), ROWS)
