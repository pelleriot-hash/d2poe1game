class_name GoldPile
extends Node2D
## Gold on the ground. The character picks it up by walking over it.

const PICK_UP_DISTANCE := 0.75
const DARK := Color("4a3512")
const MIDDLE := Color("8a6a26")
const LIGHT := Color("c9a850")

var amount: int
var grid_position: Vector2
var _coins: Array[Vector3] = []


func _init(gold: int, at: Vector2) -> void:
	amount = gold
	grid_position = at
	position = AreaMap.to_screen(at)
	for i: int in clampi(5 + gold / 2, 6, 22):
		var off := Vector2.from_angle(randf() * TAU) * randf() * 13.0
		_coins.append(Vector3(off.x, off.y * 0.5, randf_range(2.4, 3.4)))
	_coins.sort_custom(func(a: Vector3, b: Vector3) -> bool: return a.y < b.y)


func _draw() -> void:
	for coin: Vector3 in _coins:
		# Seen from the camera's angle, a coin that lies down is half as high as it is wide.
		draw_set_transform(Vector2(coin.x, coin.y + 1.2), 0.0, Vector2(1.0, 0.5))
		draw_circle(Vector2.ZERO, coin.z, DARK)
		draw_set_transform(Vector2(coin.x, coin.y), 0.0, Vector2(1.0, 0.5))
		draw_circle(Vector2.ZERO, coin.z, MIDDLE)
		draw_circle(Vector2(-0.5, -0.6), coin.z * 0.5, LIGHT)
