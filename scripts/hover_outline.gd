class_name HoverOutline
## The soft outline around whoever the cursor is on.

const PERSON := Color(0.86, 0.74, 0.48, 0.6)
const ENEMY := Color(0.78, 0.16, 0.11, 0.65)
## How far it fades out, in pixels.
const WIDTH := 3.0
const SHADER := preload("res://scripts/hover_outline.gdshader")


## `density` is how many pixels of the picture there are for one of the game.
static func show_on(sprite: Sprite2D, on: bool, color: Color, density := 1.0) -> void:
	if not on:
		sprite.material = null
		return
	if sprite.material != null:
		return
	var look := ShaderMaterial.new()
	look.shader = SHADER
	look.set_shader_parameter("line_color", color)
	look.set_shader_parameter("width", WIDTH * density)
	sprite.material = look
	# A monster changes sheets while it is pointed at, and they have different numbers of cells.
	if not sprite.item_rect_changed.is_connected(_fit):
		sprite.item_rect_changed.connect(_fit.bind(sprite))
	_fit(sprite)


static func _fit(sprite: Sprite2D) -> void:
	var look := sprite.material as ShaderMaterial
	if look != null:
		look.set_shader_parameter("cells", Vector2(sprite.hframes, sprite.vframes))
