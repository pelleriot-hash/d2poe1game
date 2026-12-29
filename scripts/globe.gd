class_name Globe
extends Control
## A ball of liquid held by a statue. It empties from the top, with the numbers written on it.
## The statue image has a hole where the ball is seen, and covers this whole control.

const POINTS := 48
const LIQUID := preload("res://assets/ui/globe_liquid.png")
const GLASS := preload("res://assets/ui/globe_glass.png")

@export var color := Color.RED
@export var statue: Texture2D
## Where the ball is in the statue image, and its size.
@export var middle := Vector2(113, 154)
@export var radius := 62.0

var amount := 0
var maximum := 0
var _solid := BitMap.new()


func _ready() -> void:
	_solid.create_from_image_alpha(statue.get_image())
	var numbers: Label = $Numbers
	numbers.position = middle - numbers.size / 2.0


func show_amount(new_amount: int, new_maximum: int) -> void:
	if new_amount == amount and new_maximum == maximum:
		return
	amount = new_amount
	maximum = new_maximum
	$Numbers.text = "%d / %d" % [amount, maximum]
	queue_redraw()


## The ball and the statue catch clicks, but not the empty space around them.
func _has_point(point: Vector2) -> bool:
	if point.distance_to(middle) <= radius:
		return true
	return Rect2(Vector2.ZERO, _solid.get_size()).has_point(point) and _solid.get_bitv(Vector2i(point))


func _draw() -> void:
	var ball := Rect2(middle - Vector2.ONE * radius, Vector2.ONE * radius * 2.0)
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
	draw_texture_rect(GLASS, ball, false)
	draw_texture(statue, Vector2.ZERO)
