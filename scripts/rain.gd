class_name Rain
extends Node2D
## Rain around the camera. Each drop falls to a spot on the ground and leaves a small splash there.

const FALL_SPEED := 900.0
const SLANT := Vector2(-0.06, 1.0)
const FALL := 420.0
const SPLASH_SECONDS := 0.16
const DROP := Color(0.72, 0.78, 0.88, 0.55)
const SPLASH := Color(0.75, 0.8, 0.9, 0.5)

## Where each drop lands, and the seconds until it does.
var _spots: PackedVector2Array = []
var _times: PackedFloat32Array = []


## `drops` is about how many are on a 1280 x 720 screen.
func setup(drops: int) -> void:
	# Under the LightLayer, so the night darkens it.
	z_index = LightLayer.Z - 1
	for i: int in drops:
		_spots.append(Vector2(randf(), randf()))
		_times.append(randf() * (FALL / FALL_SPEED + SPLASH_SECONDS) - SPLASH_SECONDS)


func _process(delta: float) -> void:
	for i: int in _times.size():
		_times[i] -= delta
		if _times[i] < -SPLASH_SECONDS:
			_times[i] = FALL / FALL_SPEED * randf_range(0.7, 1.0)
			_spots[i] = Vector2(randf(), randf())
	queue_redraw()


func _draw() -> void:
	var view := get_canvas_transform().affine_inverse() * get_viewport_rect()
	view = view.grow_individual(20, 20, 20, 200)
	for i: int in _spots.size():
		# Drops keep their place on the ground while the camera moves.
		var spot := view.position + (_spots[i] * view.size - view.position).posmodv(view.size)
		var time := _times[i]
		if time > 0.0:
			var tip := spot - SLANT * FALL_SPEED * time
			draw_line(tip - SLANT * 22.0, tip, DROP, 1.0)
		else:
			var grown := -time / SPLASH_SECONDS
			var color := SPLASH
			color.a *= 1.0 - grown
			for side: float in [-1.0, 1.0]:
				draw_line(spot + Vector2(side * 2.0, -1.0), spot + Vector2(side * (3.0 + 4.0 * grown), -2.0 - 4.0 * grown), color, 1.0)
