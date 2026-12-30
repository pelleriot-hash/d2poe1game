class_name Projectile
extends Node2D
## Something that was shot or thrown at a target. It hits when it gets there.
## With the right quiver it can also fly straight, pierce, jump from one enemy to the next or split.
## Which weapon makes which kind is in data/weapons.json.

const KINDS: Array[String] = ["arrow", "bolt", "thrown", "magic"]
## How high above the ground it flies, in pixels.
const HEIGHT := 52.0
## The length of an arrow and a bolt, in tiles.
const LENGTHS: Dictionary[String, float] = { "arrow": 0.55, "bolt": 0.36 }
const WOOD := Color("5c452f")
const IRON := Color("9a9a98")
const FEATHERS := Color("8a8274")
const MAGIC := Color("5a78b4")
const TURNS_PER_SECOND := 2.5
## How many pixels of a thrown weapon there are for each inventory space of its length.
const THROWN_PIXELS := 15.0
## How far an arrow or bolt goes on after it pierced or split, and how far it can jump to the next enemy, in tiles.
const ONWARD := 5.0
const JUMP := 4.0
const SPLIT_DEGREES := 30.0

var _kind: String
var _speed: float
var _from: Vector2
var _at: Vector2
var _target: Target
var _damage: int
var _critical: bool
var _age := 0.0
var _thrown: Sprite2D
var _weapon: Dictionary
## Where it flies when it has no target, and how far it still goes.
var _way := Vector2.RIGHT
var _left := 0.0
## How many more enemies it goes through and jumps to, and into how many it splits.
var _pierce := 0
var _chain := 0
var _split := 0
## Those it has hit, so that none is hit twice.
var _hit: Array[Target] = []
var _others := Callable()
var _strike := Callable()
var _map: AreaMap


func _init(weapon: Dictionary, from: Vector2, target: Target, damage: int, critical := false) -> void:
	_kind = weapon.projectile
	_speed = weapon.projectile_speed
	_from = from
	_at = from
	_target = target
	_damage = damage
	_critical = critical
	_weapon = weapon
	if target != null:
		_way = (target.grid_position - from).normalized()
	position = AreaMap.to_screen(_at)
	if _kind == "thrown":
		_thrown = Sprite2D.new()
		_thrown.texture = load(weapon.icon)
		_thrown.scale = Vector2.ONE * weapon.size[1] * THROWN_PIXELS / _thrown.texture.get_height()
		_thrown.position.y = -HEIGHT
		add_child(_thrown)
	elif _kind == "magic":
		material = CanvasItemMaterial.new()
		material.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD


## What a quiver does: `worn` has "pierce", "chain" and "split". `others` returns every target there is,
## and `strike` rolls an attack on one of them, coming from a point.
func goes_on(worn: Dictionary, others: Callable, strike: Callable, map: AreaMap) -> void:
	_pierce = int(worn.get("pierce", 0))
	_chain = int(worn.get("chain", 0))
	_split = int(worn.get("split", 0))
	_others = others
	_strike = strike
	_map = map


## Flies straight instead of at a target, and hits the first enemy it meets.
func fly(way: Vector2, far: float) -> void:
	_target = null
	_way = way.normalized()
	_left = far


func _process(delta: float) -> void:
	_age += delta
	if _target != null:
		if not is_instance_valid(_target) or _target.is_dead():
			queue_free()
			return
		_way = (_target.grid_position - _from).normalized()
		_at = _at.move_toward(_target.grid_position, _speed * delta)
		if _target.distance_from(_at) <= 0.0:
			var reached := _target
			_target = null
			_hit.append(reached)
			# The damage of the one aimed at was rolled when it was shot.
			if _damage >= 0:
				reached.take_hit(_damage, _from, _critical)
				_damage = -1
			else:
				_strike.call(reached, _from)
			_after_hit(reached)
	else:
		var step := minf(_speed * delta, _left)
		var next := _at + _way * step
		if _left <= 0.0 or (_map != null and not _map.can_hit_across(_at, next)):
			queue_free()
			return
		_left -= step
		_at = next
		for other: Target in _others.call().duplicate() if _others.is_valid() else []:
			if not other.is_dead() and not other in _hit and other.distance_from(_at) <= 0.1:
				_hit.append(other)
				_damage = -1
				_strike.call(other, _from)
				_after_hit(other)
				break
	position = AreaMap.to_screen(_at)
	if _thrown != null:
		var side := 1.0 if _direction().x >= 0.0 else -1.0
		_thrown.rotation = _age * TAU * TURNS_PER_SECOND * side
	queue_redraw()


## Splits, pierces or jumps on after hitting an enemy, or else is used up.
func _after_hit(reached: Target) -> void:
	_from = _at
	if _split > 0:
		for i: int in _split:
			var half := Projectile.new(_weapon, _at, null, 0)
			half._others = _others
			half._strike = _strike
			half._map = _map
			half._hit = _hit.duplicate()
			half.fly(_way.rotated(deg_to_rad(SPLIT_DEGREES) * (i - (_split - 1) / 2.0)), ONWARD)
			get_parent().add_child(half)
		_split = 0
	if _pierce > 0:
		_pierce -= 1
		_left = ONWARD
		return
	if _chain > 0:
		var nearest: Target = null
		for other: Target in _others.call():
			if not other.is_dead() and not other in _hit and other.distance_from(_at) <= JUMP and _map.can_hit_across(_at, other.grid_position) \
					and (nearest == null or other.distance_from(_at) < nearest.distance_from(_at)):
				nearest = other
		if nearest != null:
			_chain -= 1
			_target = nearest
			return
	queue_free()


## One tile of its way, as seen on the screen.
func _direction() -> Vector2:
	return AreaMap.to_screen(_way)


func _draw() -> void:
	var middle := Vector2(0, -HEIGHT)
	if _kind == "magic":
		var back := -_direction() * 0.12
		for i: int in range(5, 0, -1):
			draw_circle(middle + back * i, 7.0 - i, Color(MAGIC, 0.3 - i * 0.045))
		draw_circle(middle, 13.0 + sin(_age * 40.0), Color(MAGIC, 0.16))
		draw_circle(middle, 7.0, Color(MAGIC, 0.5))
		draw_circle(middle, 3.0, Color(MAGIC.lightened(0.5), 0.8))
	elif LENGTHS.has(_kind):
		var half := _direction() * LENGTHS[_kind] / 2.0
		var along := half.normalized()
		var side := along.orthogonal()
		var tip := middle + half
		var tail := middle - half
		draw_line(tail, tip, WOOD, 2.5 if _kind == "arrow" else 3.5, true)
		draw_colored_polygon([tip + along * 5.0, tip - along * 4.0 + side * 3.0, tip - along * 4.0 - side * 3.0], IRON)
		for i: int in 3:
			var root := tail + along * i * 3.0
			draw_line(root - along * 3.0 + side * 3.5, root, FEATHERS, 1.5, true)
			draw_line(root - along * 3.0 - side * 3.5, root, FEATHERS, 1.5, true)
