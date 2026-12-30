class_name Projectile
extends Node2D
## Something that was shot or thrown at a target. It hits when it gets there.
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

var _kind: String
var _speed: float
var _from: Vector2
var _at: Vector2
var _target: Target
var _damage: int
var _critical: bool
var _age := 0.0
var _thrown: Sprite2D


func _init(weapon: Dictionary, from: Vector2, target: Target, damage: int, critical := false) -> void:
	_kind = weapon.projectile
	_speed = weapon.projectile_speed
	_from = from
	_at = from
	_target = target
	_damage = damage
	_critical = critical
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


func _process(delta: float) -> void:
	if not is_instance_valid(_target) or _target.is_dead():
		queue_free()
		return
	_age += delta
	_at = _at.move_toward(_target.grid_position, _speed * delta)
	position = AreaMap.to_screen(_at)
	if _target.distance_from(_at) <= 0.0:
		_target.take_hit(_damage, _from, _critical)
		queue_free()
		return
	if _thrown != null:
		var way := 1.0 if _direction().x >= 0.0 else -1.0
		_thrown.rotation = _age * TAU * TURNS_PER_SECOND * way
	queue_redraw()


## One tile of its way, as seen on the screen.
func _direction() -> Vector2:
	return AreaMap.to_screen((_target.grid_position - _from).normalized())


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
