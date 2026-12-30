class_name FloatingText
extends Label
## A short message above the character that rises and fades.

const SECONDS := 1.6
const RISE := 20.0

var _age := 0.0
var _top: float


func _init(message: String, above: float) -> void:
	text = message
	_top = above
	z_index = 8
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_font_size_override("font_size", 20)
	add_theme_constant_override("outline_size", 6)
	add_theme_color_override("font_outline_color", Color.BLACK)


func _process(delta: float) -> void:
	_age += delta
	if _age >= SECONDS:
		queue_free()
		return
	position = Vector2(-size.x / 2.0, _top - size.y - RISE * _age / SECONDS)
	modulate.a = minf(1.0, (SECONDS - _age) * 2.0)
