class_name Fire
extends Node2D
## A flame, its sparks and its soft, slowly wavering light. The settings are the "fire" block in data/objects.json.

const FRAMES := 32
const FRAMES_PER_SECOND := 18.0
const LIGHT: Texture2D = preload("res://assets/camp/firelight.png")

## Null for a flame without a light of its own.
var _light: PointLight2D
var _flame: Sprite2D
var _strength := 1.0
var _time := randf() * 100.0


## `at` is the spot on the ground, on the screen. `front` is how far in front of it the fire is sorted.
func setup(fire: Dictionary, at: Vector2, front: float) -> void:
	position = at + Vector2(0, front)
	var middle := Vector2(0, -front - fire.height * 78.4)
	# Several flames close together can share the light of one.
	if fire.has("light"):
		_light = PointLight2D.new()
		_strength = fire.strength
		_light.texture = LIGHT
		_light.texture_scale = fire.light * 2.0 * AreaMap.TILE.x / LIGHT.get_width()
		_light.color = Color(fire.color)
		_light.position = Vector2(0, -front)
		# The LightLayer draws it.
		_light.enabled = false
		_light.add_to_group("lamps")
		add_child(_light)
	if fire.has("image"):
		_flame = Sprite2D.new()
		_flame.texture = load(fire.image)
		_flame.hframes = FRAMES
		_flame.material = glowing()
		_flame.add_to_group("unlit")
		_flame.offset.y = -_flame.texture.get_height() / 2.0 + 6.0
		_flame.position = middle
		# A wider or smaller opening can have the same flame, larger or smaller.
		var size: float = fire.get("scale", 1.0)
		_flame.scale = Vector2.ONE * size
		add_child(_flame)
		if fire.get("sparks", true):
			_add_sparks(middle, _flame.texture.get_height() / 128.0 * size)


static func glowing() -> CanvasItemMaterial:
	var look := CanvasItemMaterial.new()
	look.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	return look


func _add_sparks(from: Vector2, size: float) -> void:
	var sparks := CPUParticles2D.new()
	sparks.position = from - Vector2(0, 30.0 * size)
	sparks.amount = maxi(2, int(6 * size))
	sparks.lifetime = 1.6
	sparks.preprocess = 2.0
	sparks.emission_shape = CPUParticles2D.EMISSION_SHAPE_SPHERE
	sparks.emission_sphere_radius = 14.0 * size
	sparks.direction = Vector2.UP
	sparks.spread = 22.0
	sparks.gravity = Vector2(6, -30)
	sparks.initial_velocity_min = 20.0
	sparks.initial_velocity_max = 60.0 * maxf(size, 0.6)
	sparks.scale_amount_min = 1.0
	sparks.scale_amount_max = 1.6
	var fade := Gradient.new()
	fade.set_color(0, Color(0.95, 0.5, 0.16, 0.9))
	fade.set_color(1, Color(0.6, 0.1, 0.0, 0.0))
	sparks.color_ramp = fade
	sparks.material = glowing()
	# Too small and quick to copy into the light picture, so they are drawn above it.
	sparks.z_index = LightLayer.Z + 1
	add_child(sparks)


func _process(delta: float) -> void:
	_time += delta
	if _flame != null:
		_flame.frame = int(_time * FRAMES_PER_SECOND) % FRAMES
	var wave := sin(_time * 2.3) * 0.5 + sin(_time * 4.1 + 1.0) * 0.3 + sin(_time * 7.3 + 2.0) * 0.2
	if _light != null:
		_light.energy = modulate.a * _strength * (1.0 + 0.05 * wave)
