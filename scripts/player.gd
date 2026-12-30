class_name Player
extends Node2D
## A character walking around an area.
## Sprite sheets have 8 rows (facing down, down-left, left, up-left, up,
## up-right, right, down-right) and 13 columns (standing, then 12 moving frames).
## Attack sheets have the same rows, and one swing from left to right.

## A swing reached its target, or a shot left the hand.
signal struck(target: Target)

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
const ATTACK_COLUMNS := 10
## How far into a swing the hit lands. It must match the art.
const HIT_AT := 0.4
const FALL_SECONDS := 0.5
const FALL_DEGREES := 82.0

var map: AreaMap
var grid_position: Vector2
var speed := 3.5
var even_speed := 0.5
var attacks_per_second := 1.0
## How far from the edge of a target an attack still hits, in tiles. Weapons bring their own.
var reach := 0.5
var _bare_reach := 0.5
var _route: PackedVector2Array = []
var _walked := 0.0
var _heading := Vector2.ZERO
var _on_feet := 0.0
var _since_reroute := 0.0
var _target: Target
## The attack button is down, so swing again and again.
var _attack_held := false
## A click that hasn't had its swing yet.
var _attack_waiting := false
## How much of the current swing is done, from 0 to 1. Below 0 there is no swing.
var _swing := -1.0
var _swing_seconds := 1.0
## What is left of a swing that was broken off after its hit. Walking is free at
## once, but the next swing has to wait, so breaking off never makes attacks faster.
var _recovery := 0.0
## The skill to attack with, and that of the current or last swing. "" is a normal attack.
var _skill := ""
var swing_skill := ""
var _class: Dictionary
## The data of the item in the hand, or empty.
var _held: Dictionary = {}
var _held_left: Dictionary = {}
## The sheets of the body and of what is held, kept loaded. A sheet that nothing holds on to is read from
## disk again the next time, which would stall the game at the start and end of every swing.
var _kept: Dictionary[String, Texture2D] = {}
## Whether the current swing, or the last one, is with the left hand.
var left_swing := false
## The hand of the last swing that hit. Breaking off a swing doesn't pass the turn on.
var _hit_with_left := true
## Which way the character faces: a row of the sheets.
var _row := 0
## Seconds since dying, or below 0 while alive.
var _dead_for := -1.0

@onready var sprite: Sprite2D = $Sprite
@onready var weapon: Sprite2D = $Weapon
@onready var left_weapon: Sprite2D = $LeftWeapon


func setup(area_map: AreaMap, start: Vector2, class_data: Dictionary, game: Dictionary) -> void:
	map = area_map
	grid_position = start
	speed = game.walk_speed
	even_speed = game.even_speed
	_bare_reach = game.attack_reach
	reach = _bare_reach
	_class = class_data
	_keep_sheets()
	_show_sheets(false)
	sprite.modulate = Color.from_string(class_data.tint, Color.WHITE)
	position = AreaMap.to_screen(grid_position)


## Shows the weapon of each hand, from their data. Empty for a hand without one.
func hold_weapon(item: Dictionary, left_item: Dictionary = {}) -> void:
	if item != _held or left_item != _held_left:
		# New weapons start with the right hand again.
		_hit_with_left = true
	_held = item
	_held_left = left_item
	if not item.is_empty() and not left_item.is_empty():
		# Near enough for both hands.
		reach = minf(item.get("reach", _bare_reach), left_item.get("reach", _bare_reach))
	else:
		left_swing = item.is_empty() and not left_item.is_empty()
		reach = item.merged(left_item).get("reach", _bare_reach)
	_keep_sheets()
	_show_sheets(_swing >= 0.0)


func _keep_sheets() -> void:
	var paths: Array[String] = []
	for body: String in ["sprite", "attack_sprite", "two_handed_sprite", "two_handed_attack_sprite"]:
		paths.append(_class.get(body, ""))
	for item: Dictionary in [_held, _held_left]:
		for sheet: String in ["walk", "attack"]:
			paths.append(_weapon_sheet(item.get("in_hand", {}).get(sheet, "")))
	var kept: Dictionary[String, Texture2D] = {}
	for path: String in paths:
		if path != "":
			kept[path] = load(path)
	_kept = kept


## The effect on the weapon of each hand, as ItemGlow takes it, or empty for none.
func glow(effect: Dictionary, left_effect: Dictionary = {}) -> void:
	for pair: Array in [[weapon, effect], [left_weapon, left_effect]]:
		var layer: Sprite2D = pair[0]
		if pair[1] != layer.get_meta("effect", {}):
			layer.set_meta("effect", pair[1])
			layer.material = null if pair[1].is_empty() else ItemGlow.material(pair[1])


## Two weapons take turns, starting with the right hand.
func _choose_hand() -> void:
	if _held.is_empty() or _held_left.is_empty():
		left_swing = not _held_left.is_empty()
	else:
		left_swing = not _hit_with_left


func _show_sheets(attacking: bool) -> void:
	var body := "attack_sprite" if attacking else "sprite"
	if _held.get("two_handed", false):
		body = "two_handed_" + body
	var left := attacking and left_swing
	_show_sheet(sprite, _class[body], attacking)
	_show_weapon(weapon, _held, attacking and not left)
	_show_weapon(left_weapon, _held_left, left)
	_show_frame(0)


func _show_weapon(layer: Sprite2D, item: Dictionary, attacking: bool) -> void:
	_show_sheet(layer, _weapon_sheet(item.get("in_hand", {}).get("attack" if attacking else "walk", "")), attacking)


## Shows one column of the sheets. All of them are drawn for the right hand. The character looks the
## same on both sides, so a picture for the left hand is the one that faces the other way, mirrored.
func _show_frame(column: int) -> void:
	var mirrored := (ROWS - _row) % ROWS
	var left := is_swinging() and left_swing
	sprite.flip_h = left
	sprite.frame_coords = Vector2i(column, mirrored if left else _row)
	# While one hand swings, the other hangs down as when standing.
	weapon.frame_coords = Vector2i(0 if left else column, _row)
	var left_column := column
	if is_swinging():
		left_column = column if left else 0
	elif column > 0:
		# The arms swing in turns: half a cycle later the left one is where the right one was.
		left_column = 1 + (column - 1 + (COLUMNS - 1) / 2) % (COLUMNS - 1)
	left_weapon.frame_coords = Vector2i(left_column, mirrored)


## The bodies of the classes hide different parts of a weapon, so a class can have its own
## picture of it: a file with the same name, next to the pictures of the body.
func _weapon_sheet(path: String) -> String:
	var own: String = _class.sprite.get_base_dir().path_join(path.get_file())
	return own if path != "" and ResourceLoader.exists(own) else path


static func _show_sheet(layer: Sprite2D, path: String, attacking: bool) -> void:
	layer.visible = path != ""
	layer.frame = 0
	layer.vframes = ROWS
	layer.hframes = ATTACK_COLUMNS if attacking else COLUMNS
	if layer.visible:
		layer.texture = load(path)
		layer.offset.y = FEET_FROM_BOTTOM - layer.texture.get_height() / float(ROWS) / 2.0


## Walks up to a target and swings at it: once, or until `release_attack` or another order.
## With a skill, the swings are that skill.
func attack(target: Target, skill := "") -> void:
	if target != _target:
		cancel_attack()
		_target = target
		if not _in_reach():
			walk_to(target.grid_position)
	_skill = skill
	_attack_held = true
	_attack_waiting = true


## Stops where it is and swings once that way, with nothing there to hit.
func swing_at_nothing(way: Vector2, skill := "") -> void:
	cancel_attack()
	stop()
	face(way)
	swing_skill = skill
	_swing = 0.0
	_swing_seconds = 1.0 / attacks_per_second
	_choose_hand()
	_show_sheets(true)


## The attack button went up. The swing that was asked for still happens.
func release_attack() -> void:
	_attack_held = false


func cancel_attack() -> void:
	if _swing >= HIT_AT:
		_recovery = (1.0 - _swing) * _swing_seconds
	_end_swing()
	_target = null
	_attack_held = false
	_attack_waiting = false


func is_dead() -> bool:
	return _dead_for >= 0.0


## Gets up again after dying.
func revive() -> void:
	_dead_for = -1.0
	for layer: Sprite2D in [sprite, weapon, left_weapon]:
		layer.rotation_degrees = 0.0


## Falls over and stays down, until revive().
func die() -> void:
	cancel_attack()
	stop()
	_show_frame(0)
	_dead_for = 0.0


## The monster being attacked, or null.
func attacked_monster() -> Monster:
	return _target as Monster


## A monster moves, so the way to it changes.
func _keep_after_target(delta: float) -> void:
	if _target == null or _swing >= 0.0:
		return
	if _target.is_dead():
		_target = null
		_attack_waiting = false
		stop()
		return
	_since_reroute += delta
	if _target is Monster and _since_reroute >= REROUTE_SECONDS and not _in_reach():
		walk_to(_target.grid_position)


func is_swinging() -> bool:
	return _swing >= 0.0


func _in_reach() -> bool:
	return _target.distance_from(grid_position) <= reach and map.can_hit_across(grid_position, _target.grid_position)


func _end_swing() -> void:
	if _swing >= 0.0:
		_swing = -1.0
		_show_sheets(false)


## Follows a held cursor. Call this every frame while the button is down.
func follow(screen_point: Vector2, delta: float) -> void:
	cancel_attack()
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
	cancel_attack()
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
		_row = facing_row(direction)
		_show_frame(sprite.frame_coords.x)


## Puts the character on a spot, or as near to it as there is room.
func arrive(at: Vector2) -> void:
	stop()
	grid_position = at
	for i: int in 200:
		if map.fits(grid_position):
			break
		grid_position = at + Vector2.from_angle(i * 2.4) * i * 0.03
	position = AreaMap.to_screen(grid_position)


func stop() -> void:
	_route.clear()


func is_walking() -> bool:
	return not _route.is_empty()


func _process(delta: float) -> void:
	if is_dead():
		_dead_for += delta
		sprite.rotation_degrees = FALL_DEGREES * ease(minf(_dead_for / FALL_SECONDS, 1.0), 2.4)
		weapon.rotation_degrees = sprite.rotation_degrees
		left_weapon.rotation_degrees = sprite.rotation_degrees
		return
	_keep_after_target(delta)
	var time_left := delta
	while time_left > 0.0:
		var before := time_left
		if _swing >= 0.0:
			time_left = _go_on_swinging(time_left)
		elif _target != null and _in_reach():
			stop()
			face(_target.grid_position - grid_position)
			if _recovery > 0.0:
				var pause := minf(_recovery, time_left)
				time_left -= pause
				# Rounding could leave a tiny rest that never runs out.
				_recovery = 0.0 if pause == _recovery else _recovery - pause
				continue
			else:
				_swing = 0.0
				_swing_seconds = 1.0 / attacks_per_second
				_attack_waiting = false
				swing_skill = _skill
				_choose_hand()
				_show_sheets(true)
		elif is_walking():
			time_left = _go_on_walking(time_left)
		else:
			# Nothing to do, or no way to get to the target.
			_target = null
			time_left = 0.0
		_recovery = maxf(0.0, _recovery - (before - time_left))
	if _swing >= 0.0:
		_show_frame(mini(int(_swing * sprite.hframes), sprite.hframes - 1))
	elif is_walking():
		_show_frame(1 + int(_walked / STRIDE * (COLUMNS - 1)) % (COLUMNS - 1))
	else:
		_show_frame(0)
	if not is_walking():
		_walked = 0.0
	position = AreaMap.to_screen(grid_position)


## Returns the time that is left when the swing ends, so that attack speed is
## exact at any frame rate.
func _go_on_swinging(time: float) -> float:
	var before := _swing
	_swing += time / _swing_seconds
	if before < HIT_AT and _swing >= HIT_AT and _target != null:
		_hit_with_left = left_swing
		struck.emit(_target)
	if _swing < 1.0:
		return 0.0
	var left := (_swing - 1.0) * _swing_seconds
	_end_swing()
	if not (_attack_held or _attack_waiting):
		_target = null
	return left


## Walks one straight piece of the route. Returns the time that is left at its end.
func _go_on_walking(time: float) -> float:
	var step := _route[0] - grid_position
	face(step)
	var pace := speed * pace_factor(step, even_speed)
	var way := pace * time
	if step.length() <= way:
		_walked += step.length()
		grid_position = _route[0]
		_route.remove_at(0)
		return time - step.length() / pace
	_heading = step.normalized()
	grid_position += _heading * way
	_walked += way
	return 0.0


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
