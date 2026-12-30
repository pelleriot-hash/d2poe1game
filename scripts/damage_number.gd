class_name DamageNumber
extends Label
## A number that floats up from something that was hit, and fades.

const SECONDS := 0.9
const RISE := 48.0

## Whether hits show their damage. See "damage_numbers" in game.json.
static var numbers := false

var _age := 0.0
var _start: Vector2


func _init(damage: int, above: float, critical := false) -> void:
	text = "Miss" if damage <= 0 else ("%d!" % damage if critical else str(damage))
	z_index = 2
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_font_size_override("font_size", 36 if critical else 26)
	add_theme_color_override("font_color", Color("ff9d42") if critical else Color("f0d9a0"))
	add_theme_constant_override("outline_size", 8)
	add_theme_color_override("font_outline_color", Color.BLACK)
	# Fast hits land next to each other instead of on top of each other.
	_start = Vector2(randf_range(-22.0, 22.0), above + 14.0)


func _ready() -> void:
	reset_size()
	_start.x -= size.x / 2.0
	position = _start


func _process(delta: float) -> void:
	_age += delta
	if _age >= SECONDS:
		queue_free()
		return
	var done := _age / SECONDS
	position.y = _start.y - RISE * (1.0 - pow(1.0 - done, 2.0))
	modulate.a = minf(1.0, (1.0 - done) * 3.0)
