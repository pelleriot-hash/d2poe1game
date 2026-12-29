class_name Globe
extends Control
## A ball of liquid that empties from the top. The bottom bar draws the statue that holds it.

const POINTS := 48
const LIQUID := preload("res://assets/ui/globe_liquid.png")
const GLASS := preload("res://assets/ui/globe_glass.png")

@export var color := Color.RED
@export var numbers: Label

var amount := 0
var maximum := 0


func show_amount(new_amount: int, new_maximum: int) -> void:
	if new_amount == amount and new_maximum == maximum:
		return
	amount = new_amount
	maximum = new_maximum
	numbers.text = "%d / %d" % [amount, maximum]
	queue_redraw()


func _draw() -> void:
	var middle := size / 2.0
	var radius := size.x / 2.0
	draw_circle(middle, radius, Color(0.03, 0.03, 0.035))
	var filled := clampf(float(amount) / maximum, 0.0, 1.0) if maximum > 0 else 0.0
	if filled > 0.0:
		# The part of the circle below the surface of the liquid.
		var half := acos(1.0 - 2.0 * filled)
		var outline: PackedVector2Array = []
		var on_image: PackedVector2Array = []
		for i: int in POINTS + (1 if filled < 1.0 else 0):
			var way := Vector2.from_angle(PI / 2.0 - half + 2.0 * half * i / POINTS)
			outline.append(middle + way * radius)
			on_image.append(Vector2(0.5, 0.5) + way * 0.5)
		draw_colored_polygon(outline, color, on_image, LIQUID)
		if filled < 1.0:
			draw_line(outline[0], outline[-1], color.lightened(0.25), 1.5)
	draw_texture_rect(GLASS, Rect2(Vector2.ZERO, size), false)
