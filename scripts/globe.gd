class_name Globe
extends Control
## A round gauge that empties from the top, with the numbers written on it.

const RIM := 5.0
const POINTS := 48

@export var color := Color.RED

var amount := 0
var maximum := 0


func show_amount(new_amount: int, new_maximum: int) -> void:
	if new_amount == amount and new_maximum == maximum:
		return
	amount = new_amount
	maximum = new_maximum
	$Numbers.text = "%d / %d" % [amount, maximum]
	queue_redraw()


## Only the circle itself catches clicks, not the corners around it.
func _has_point(point: Vector2) -> bool:
	return point.distance_to(size / 2.0) <= size.x / 2.0


func _draw() -> void:
	var middle := size / 2.0
	var radius := size.x / 2.0 - RIM
	draw_circle(middle, radius, Color(0.06, 0.06, 0.07))
	var filled := clampf(float(amount) / maximum, 0.0, 1.0) if maximum > 0 else 0.0
	if filled > 0.0:
		# The part of the circle below the surface of the liquid.
		var half := acos(1.0 - 2.0 * filled)
		var outline: PackedVector2Array = []
		for i: int in POINTS:
			outline.append(middle + Vector2.from_angle(PI / 2.0 - half + 2.0 * half * i / POINTS) * radius)
		if filled < 1.0:
			outline.append(middle + Vector2.from_angle(PI / 2.0 + half) * radius)
		draw_colored_polygon(outline, color)
	draw_arc(middle, radius + RIM / 2.0, 0.0, TAU, 96, Color(0.42, 0.4, 0.37), RIM, true)
