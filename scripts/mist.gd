class_name Mist
extends Polygon2D
## Slow, cold mist over an area. It covers what the camera sees and keeps its place on the ground.

const REACH := 200.0


## `amount` is how thick it is: 0 is clear, 1 is thick.
func setup(amount: float) -> void:
	z_index = 40
	var look := ShaderMaterial.new()
	look.shader = preload("res://scripts/mist.gdshader")
	look.set_shader_parameter("amount", amount)
	material = look


func _process(_delta: float) -> void:
	var view := (get_canvas_transform().affine_inverse() * get_viewport_rect()).grow(REACH)
	polygon = [view.position, Vector2(view.end.x, view.position.y), view.end, Vector2(view.position.x, view.end.y)]
