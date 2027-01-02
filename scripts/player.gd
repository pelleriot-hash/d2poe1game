class_name Player
extends Node2D
## A character walking around an area.
## Sprite sheets have 8 rows (facing down, down-left, left, up-left, up,
## up-right, right, down-right) and 13 columns (standing, then 12 moving frames).
## Attack sheets have the same rows, and one swing from left to right.
## A class with smoother pictures says in classes.json how many columns they have,
## and can have a "stroll_sprite" for walking instead of running, and an "idle_sprite",
## one slow loop for standing still.

## A swing reached its target, or a shot left the hand.
signal struck(target: Target)

const COLUMNS := 13
const ROWS := 8
## Tiles covered by one full cycle of the moving frames, unless the class says otherwise with
## "stride". It must match the art, or the feet slide over the ground.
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
## How much of `speed` is left when walking instead of running.
var stroll_pace := 0.5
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
## The armour the body is shown in, as `wear` takes it.
var _look := ""
## The sheets of the body and of what is held, kept loaded. A sheet that nothing holds on to is read from
## disk again the next time, which would stall the game at the start and end of every swing.
var _kept: Dictionary[String, Texture2D] = {}
## Whether the current swing, or the last one, is with the left hand.
var left_swing := false
## Which pictures are shown between swings: "idle", "walk" (running) or "stroll" (walking).
var _gait := "walk"
## Seconds since it last came to a stop.
var _idle_for := 0.0
## The hand of the last swing that hit. Breaking off a swing doesn't pass the turn on.
var _hit_with_left := true
## Which way the character faces: a row of the sheets.
var _row := 0
## Seconds since dying, or below 0 while alive.
var _dead_for := -1.0

@onready var sprite: Sprite2D = $Sprite
@onready var weapon: Sprite2D = $Weapon
@onready var left_weapon: Sprite2D = $LeftWeapon


func _ready() -> void:
	for layer: Sprite2D in [weapon, left_weapon]:
		var look := ShaderMaterial.new()
		look.shader = preload("res://scripts/held_item.gdshader")
		layer.material = look


func setup(area_map: AreaMap, start: Vector2, class_data: Dictionary, game: Dictionary) -> void:
	map = area_map
	grid_position = start
	speed = game.walk_speed
	stroll_pace = game.get("stroll_pace", stroll_pace)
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


## Shows the body in an armour, by its name among the pictures ("blacksmiths_pride"), or "" for the class's own clothes.
func wear(look: String) -> void:
	if look == _look:
		return
	_look = look
	_keep_sheets()
	_show_sheets(_swing >= 0.0)


func _keep_sheets() -> void:
	var paths: Array[String] = []
	var style := "two_handed_" if _held.get("two_handed", false) else ""
	for body: String in ["sprite", "attack_sprite", "stroll_sprite", "idle_sprite"]:
		paths.append(_body_sheet(style + body))
	for item: Dictionary in [_held, _held_left]:
		for action: String in ["walk", "attack", "stroll", "idle"]:
			paths.append(_action_sheet(item, action))
			paths.append(_left_sheet(_action_sheet(item, action)))
	for path: String in paths.duplicate():
		paths.append(_depth_sheet(path))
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
			ItemGlow.show_on(layer.material, pair[1])


## Two weapons take turns, starting with the right hand.
func _choose_hand() -> void:
	if _held.is_empty() or _held_left.is_empty():
		left_swing = not _held_left.is_empty()
	else:
		left_swing = not _hit_with_left


func _show_sheets(attacking: bool) -> void:
	var action := "attack" if attacking else _gait
	var body: String = { "walk": "sprite", "attack": "attack_sprite", "stroll": "stroll_sprite", "idle": "idle_sprite" }[action]
	if _held.get("two_handed", false):
		body = "two_handed_" + body
	var left := attacking and left_swing
	_show_sheet(sprite, _body_sheet(body), _columns(action))
	# While the left hand swings, the picture is mirrored, so each hand takes the other's pictures.
	var right_hand := _action_sheet(_held, action)
	var left_hand := _action_sheet(_held_left, action)
	if left and _left_sheet(right_hand) != "":
		right_hand = _left_sheet(right_hand)
	elif attacking and left:
		right_hand = _action_sheet(_held, "walk")
	if not left and _left_sheet(left_hand) != "":
		left_hand = _left_sheet(left_hand)
	elif attacking and not left:
		left_hand = _action_sheet(_held_left, "walk")
	_show_sheet(weapon, right_hand, _sheet_columns(right_hand, action))
	_show_sheet(left_weapon, left_hand, _sheet_columns(left_hand, action))
	_hide_behind(weapon, right_hand, _body_sheet(body))
	_hide_behind(left_weapon, left_hand, _body_sheet(body))
	_show_frame(0)


## What the body, or the armour on it, has in front of an item doesn't show. Both have pictures of how near they are
## to the camera. Items without one were already cut out for the class's body, in its own clothes.
func _hide_behind(layer: Sprite2D, item: String, body: String) -> void:
	var own := _depth_sheet(item)
	var has_depth := own != "" and _depth_sheet(body) != ""
	var look: ShaderMaterial = layer.material
	look.set_shader_parameter("has_depth", has_depth)
	look.set_shader_parameter("own_depth", load(own) if has_depth else null)
	look.set_shader_parameter("body_depth", load(_depth_sheet(body)) if has_depth else null)


## The picture beside a sheet of how near it is in each pixel, or "" if it has none.
static func _depth_sheet(path: String) -> String:
	var depth := path.replace(".png", "_depth.png")
	return depth if path != "" and ResourceLoader.exists(depth) else ""


## Shows one column of the sheets. They are all drawn for the right hand. The character looks the
## same on both sides, so a picture for the left hand is the one that faces the other way, mirrored.
## A class whose two arms do different things has pictures of what is in the left one as well.
func _show_frame(column: int) -> void:
	var mirrored := (ROWS - _row) % ROWS
	var left := is_swinging() and left_swing
	sprite.flip_h = left
	sprite.frame_coords = Vector2i(column, mirrored if left else _row)
	for pair: Array in [[weapon, _held, false], [left_weapon, _held_left, true]]:
		var layer: Sprite2D = pair[0]
		var of_left: bool = pair[2]
		if _left_sheet(_action_sheet(pair[1], "walk")) != "":
			layer.flip_h = left
			layer.frame_coords = Vector2i(column, mirrored if left else _row)
			continue
		layer.flip_h = of_left
		var at := column
		if is_swinging():
			# While one hand swings, the other hangs down as when standing.
			at = column if of_left == left else 0
		elif of_left and column > 0:
			# The arms swing in turns: half a cycle later the left one is where the right one was.
			at = 1 + (column - 1 + (sprite.hframes - 1) / 2) % (sprite.hframes - 1)
		# A picture that all classes share has fewer columns than a smoother body, and no breathing.
		if _gait == "idle" and not is_swinging():
			at = 0
		elif layer.hframes != sprite.hframes and at > 0:
			if is_swinging():
				at = at * layer.hframes / sprite.hframes
			else:
				at = 1 + (at - 1) * (layer.hframes - 1) / (sprite.hframes - 1)
		layer.frame_coords = Vector2i(at, mirrored if of_left else _row)


## The picture of the body in what it wears. An armour that has been drawn on the class has a folder of its own
## next to the body's pictures, with the same file names. Without one the class's own clothes show.
func _body_sheet(body: String) -> String:
	var plain: String = _class.get(body, "")
	if plain == "" or _look == "":
		return plain
	var worn := plain.get_base_dir().path_join(_look).path_join(plain.get_file())
	return worn if ResourceLoader.exists(worn) else plain


## The sheet of what is held for "walk", "attack", "stroll" or "idle", or "" for an empty hand.
func _action_sheet(item: Dictionary, action: String) -> String:
	var path := _weapon_sheet(item.get("in_hand", {}).get("attack" if action == "attack" else "walk", ""))
	if action == "walk" or action == "attack" or path == "":
		return path
	var other := path.replace("_walk.png", "_%s.png" % action)
	return other if ResourceLoader.exists(other) else path


## The class's picture of the same thing in the left hand, or "" if it has none.
func _left_sheet(path: String) -> String:
	if path == "" or path.get_base_dir() != _class.sprite.get_base_dir():
		return ""
	var file := path.get_file()
	for action: String in ["_walk.png", "_attack.png", "_stroll.png", "_idle.png"]:
		file = file.replace(action, "_left" + action)
	var left := path.get_base_dir().path_join(file)
	return left if ResourceLoader.exists(left) else ""


func _columns(action: String) -> int:
	if action == "attack":
		return _class.get("attack_columns", ATTACK_COLUMNS)
	return _class.get({ "walk": "columns", "stroll": "stroll_columns", "idle": "idle_columns" }[action], COLUMNS)


func _sheet_columns(path: String, action: String) -> int:
	# Where there is no picture of the action, and in the hand that doesn't swing, it is the one of walking.
	if path.ends_with("_walk.png"):
		action = "walk"
	if path.get_base_dir() == _class.sprite.get_base_dir():
		return _columns(action)
	return ATTACK_COLUMNS if action == "attack" else COLUMNS


## The bodies of the classes hide different parts of a weapon, so a class can have its own
## picture of it: a file with the same name, next to the pictures of the body.
func _weapon_sheet(path: String) -> String:
	var own: String = _class.sprite.get_base_dir().path_join(path.get_file())
	return own if path != "" and ResourceLoader.exists(own) else path


static func _show_sheet(layer: Sprite2D, path: String, columns: int) -> void:
	layer.visible = path != ""
	layer.frame = 0
	layer.vframes = ROWS
	layer.hframes = columns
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
	_change_gait()
	var was_idle := _gait == "idle"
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
	# It may have set off or stopped just now.
	_change_gait()
	if _swing >= 0.0:
		_show_frame(mini(int(_swing * sprite.hframes), sprite.hframes - 1))
	elif is_walking():
		var stride: float = _class.get("stroll_stride" if _gait == "stroll" else "stride", STRIDE)
		_show_frame(1 + int(_walked / stride * (sprite.hframes - 1)) % (sprite.hframes - 1))
	elif _gait == "idle":
		_idle_for = _idle_for + delta if was_idle else 0.0
		var loop: float = _class.get("idle_seconds", 4.0)
		_show_frame(int(fmod(_idle_for, loop) / loop * sprite.hframes))
	else:
		_show_frame(0)
	if not is_walking():
		_walked = 0.0
	position = AreaMap.to_screen(grid_position)


## Changes to the pictures of standing, walking or running. A class without pictures of walking
## always runs, as the player otherwise chooses, and one without pictures of standing is still.
func _change_gait() -> void:
	var gait := "walk"
	if is_walking():
		if Settings.strolling and _class.has("stroll_sprite"):
			gait = "stroll"
	elif _class.has("idle_sprite"):
		gait = "idle"
	if gait != _gait:
		_gait = gait
		_walked = 0.0
		if _swing < 0.0:
			_show_sheets(false)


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
	var pace := speed * (stroll_pace if _gait == "stroll" else 1.0) * pace_factor(step, even_speed)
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
