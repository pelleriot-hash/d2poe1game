class_name ItemGlow
extends RefCounted
## The quiet effect of an item with an Axiomatic Manifestation. Each manifestation has its own, a
## Dictionary with a "kind" and two "colors":
## - "embers": a faint rim that turns slowly from one colour to the other, and a few sparks rising
## - "sheen": a faint rim, and now and then a band of light that passes over the item

## How long the rim takes to go to the other colour and back.
const SECONDS := 6.0
## How far the rim reaches, in pixels of the item's picture.
const REACH := 14
const RIM_STRENGTH := 0.55
const SPARKS := 7
## How often the band of light comes, and how long it takes.
const SHEEN_EVERY := 4.5
const SHEEN_SECONDS := 1.6

## For the weapon in the character's hand: a thin rim, and a narrow glint that travels along it.
const SHADER := """
shader_type canvas_item;
uniform vec4 first : source_color;
uniform vec4 second : source_color;
uniform float seconds = 6.0;
varying vec4 tint;

void vertex() {
	tint = COLOR;
}

void fragment() {
	vec4 own = texture(TEXTURE, UV);
	vec4 light = mix(first, second, 0.5 - 0.5 * cos(TIME * TAU / seconds));
	float near = 0.0;
	float weights = 0.0;
	for (int ring = 1; ring <= 4; ring++) {
		float weight = exp(-float(ring * ring) / 7.0);
		for (int i = 0; i < 16; i++) {
			float angle = (float(i) + 0.5 * float(ring)) / 16.0 * TAU;
			vec2 away = vec2(cos(angle), sin(angle)) * float(ring) * 0.8 * TEXTURE_PIXEL_SIZE;
			near += texture(TEXTURE, UV + away).a * weight;
			weights += weight;
		}
	}
	near = min(1.0, near / weights * 2.2);
	vec2 at = UV / TEXTURE_PIXEL_SIZE;
	float glint = pow(max(0.0, sin((at.x + at.y) * 0.045 - TIME * 1.7)), 40.0);
	vec3 lit = own.rgb * tint.rgb + light.rgb * glint * 0.5;
	COLOR = vec4(mix(light.rgb, lit, own.a), max(own.a * tint.a, near * (0.45 + 0.3 * glint) * (1.0 - own.a)));
}
"""

static var _rims: Dictionary[String, Texture2D] = {}
static var _spark: Texture2D
## One for all weapons, so that it is only built once.
static var _shader: Shader


static func colors(effect: Dictionary) -> Array[Color]:
	var found: Array[Color] = []
	for color: String in effect.colors:
		found.append(Color(color))
	return found


## The colour the rim has now.
static func now(effect: Dictionary) -> Color:
	var two := colors(effect)
	var turn := Time.get_ticks_msec() / 1000.0 / SECONDS
	return two[0].lerp(two[1], 0.5 - 0.5 * cos(turn * TAU))


## Call this before drawing the picture of the item in `rect`.
static func draw_behind(view: CanvasItem, path: String, rect: Rect2, effect: Dictionary) -> void:
	var picture: Texture2D = load(path)
	var scale := rect.size.x / picture.get_width()
	view.draw_texture_rect(_rim(path, picture), rect.grow(REACH * scale), false, Color(now(effect), RIM_STRENGTH))


## Call this after drawing the picture.
static func draw_over(view: CanvasItem, path: String, rect: Rect2, effect: Dictionary) -> void:
	var seconds := Time.get_ticks_msec() / 1000.0
	if effect.kind == "embers":
		var two := colors(effect)
		for i: int in SPARKS:
			# Each rises at its own pace from its own place, and fades in and out.
			var life := fposmod(seconds * (0.16 + 0.025 * i) + i * 0.37, 1.0)
			var across := fposmod(i * 0.618, 1.0) * 0.8 + 0.1 + sin(seconds * 0.9 + i * 2.1) * 0.05
			var at := rect.position + Vector2(across, 0.9 - life * 0.75 - fposmod(i * 0.23, 0.15)) * rect.size
			var size := 3.0 + 2.0 * fposmod(i * 0.41, 1.0)
			view.draw_texture_rect(_spark_picture(), Rect2(at - Vector2.ONE * size, Vector2.ONE * size * 2.0), false,
					Color(two[i % 2].lightened(0.25), sin(life * PI) * 0.85))
	elif effect.kind == "sheen":
		var passed := fposmod(seconds, SHEEN_EVERY) / SHEEN_SECONDS
		if passed > 1.0:
			return
		# A slanted band from the lower left to the upper right, drawn in small squares of the picture.
		var picture: Texture2D = load(path)
		var color := colors(effect)[0]
		var steps := Vector2i(16, 24)
		var cell := rect.size / Vector2(steps)
		var part := picture.get_size() / Vector2(steps)
		for x: int in steps.x:
			for y: int in steps.y:
				var along := (float(x) / steps.x + 1.0 - float(y) / steps.y) / 2.0
				var strength := exp(-pow((along - (passed * 1.4 - 0.2)) / 0.07, 2.0))
				if strength > 0.05:
					view.draw_texture_rect_region(picture, Rect2(rect.position + Vector2(x, y) * cell, cell),
							Rect2(Vector2(x, y) * part, part), Color(color.r * 4.0, color.g * 4.0, color.b * 4.0, strength * 0.55))


static func _spark_picture() -> Texture2D:
	if _spark == null:
		var image := Image.create_empty(32, 32, false, Image.FORMAT_RGBA8)
		for y: int in 32:
			for x: int in 32:
				var far := Vector2(x - 15.5, y - 15.5).length() / 15.5
				image.set_pixel(x, y, Color(1, 1, 1, pow(maxf(0.0, 1.0 - far), 1.8)))
		_spark = ImageTexture.create_from_image(image)
	return _spark


## A soft white shape a little larger than the picture.
static func _rim(path: String, picture: Texture2D) -> Texture2D:
	if _rims.has(path):
		return _rims[path]
	var source := picture.get_image()
	if source.is_compressed():
		source.decompress()
	var size := source.get_size() + Vector2i.ONE * REACH * 2
	var alpha := PackedFloat32Array()
	alpha.resize(size.x * size.y)
	for y: int in source.get_height():
		for x: int in source.get_width():
			alpha[(y + REACH) * size.x + x + REACH] = source.get_pixel(x, y).a
	# Blurred three times over, which is close to a smooth bell curve.
	for turn: int in 3:
		alpha = _blurred(alpha, size.y, size.x, 1, size.x)
		alpha = _blurred(alpha, size.x, size.y, size.x, 1)
	var image := Image.create_empty(size.x, size.y, false, Image.FORMAT_RGBA8)
	for y: int in size.y:
		for x: int in size.x:
			image.set_pixel(x, y, Color(1, 1, 1, minf(1.0, alpha[y * size.x + x] * 2.0)))
	_rims[path] = ImageTexture.create_from_image(image)
	return _rims[path]


## Every line of `count` values, `step` apart, averaged with its neighbours.
static func _blurred(from: PackedFloat32Array, lines: int, count: int, step: int, line_step: int) -> PackedFloat32Array:
	const RADIUS := 4
	var to := PackedFloat32Array()
	to.resize(from.size())
	for line: int in lines:
		var start := line * line_step
		var sum := 0.0
		for i: int in mini(RADIUS, count):
			sum += from[start + i * step]
		for i: int in count:
			if i + RADIUS < count:
				sum += from[start + (i + RADIUS) * step]
			if i - RADIUS - 1 >= 0:
				sum -= from[start + (i - RADIUS - 1) * step]
			to[start + i * step] = sum / (RADIUS * 2 + 1)
	return to


static func material(effect: Dictionary) -> ShaderMaterial:
	if _shader == null:
		_shader = Shader.new()
		_shader.code = SHADER
	var made := ShaderMaterial.new()
	made.shader = _shader
	var two := colors(effect)
	made.set_shader_parameter("first", two[0])
	made.set_shader_parameter("second", two[1])
	made.set_shader_parameter("seconds", SECONDS)
	return made
