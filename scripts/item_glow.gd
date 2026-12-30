class_name ItemGlow
extends RefCounted
## The light around an item that stands out, such as one with an Axiomatic Manifestation. It moves
## slowly from one of its two colours to the other and back.

## How long it takes to go there and back.
const SECONDS := 2.4
## How far the light reaches, in pixels of the item's picture.
const REACH := 28

## For the weapon in the character's hand: light around the picture, and a little of it on the picture.
const SHADER := """
shader_type canvas_item;
uniform vec4 first : source_color;
uniform vec4 second : source_color;
uniform float seconds = 2.4;
varying vec4 tint;

void vertex() {
	tint = COLOR;
}

void fragment() {
	vec4 own = texture(TEXTURE, UV);
	vec4 light = mix(first, second, 0.5 - 0.5 * cos(TIME * TAU / seconds));
	float near = 0.0;
	for (int ring = 1; ring <= 3; ring++) {
		for (int i = 0; i < 12; i++) {
			float angle = float(i) / 12.0 * TAU;
			vec2 away = vec2(cos(angle), sin(angle)) * float(ring) * 1.6 * TEXTURE_PIXEL_SIZE;
			near = max(near, texture(TEXTURE, UV + away).a * (1.0 - float(ring - 1) * 0.28));
		}
	}
	vec3 lit = own.rgb * tint.rgb + light.rgb * 0.12;
	COLOR = vec4(mix(light.rgb, lit, own.a), max(own.a * tint.a, near * 0.6 * (1.0 - own.a)));
}
"""

static var _halos: Dictionary[String, Texture2D] = {}


## The colour it has now.
static func now(colors: Array[Color]) -> Color:
	var turn := Time.get_ticks_msec() / 1000.0 / SECONDS
	return colors[0].lerp(colors[1], 0.5 - 0.5 * cos(turn * TAU))


## Draws the light around a picture that is drawn in `rect`. Call it before drawing the picture.
static func draw(view: CanvasItem, path: String, rect: Rect2, colors: Array[Color]) -> void:
	var picture: Texture2D = load(path)
	var halo := _halo(path, picture)
	var scale := rect.size.x / picture.get_width()
	view.draw_texture_rect(halo, rect.grow(REACH * scale), false, now(colors))


## A soft white shape a little larger than the picture.
static func _halo(path: String, picture: Texture2D) -> Texture2D:
	if _halos.has(path):
		return _halos[path]
	var source := picture.get_image()
	if source.is_compressed():
		source.decompress()
	source.convert(Image.FORMAT_RGBA8)
	var size := source.get_size() + Vector2i.ONE * REACH * 2
	var image := Image.create_empty(size.x, size.y, false, Image.FORMAT_RGBA8)
	image.blit_rect(source, Rect2i(Vector2i.ZERO, source.get_size()), Vector2i.ONE * REACH)
	# Made small and large again, it blurs.
	image.resize(maxi(1, size.x / 16), maxi(1, size.y / 16), Image.INTERPOLATE_BILINEAR)
	image.resize(size.x, size.y, Image.INTERPOLATE_CUBIC)
	for y: int in size.y:
		for x: int in size.x:
			image.set_pixel(x, y, Color(1, 1, 1, minf(1.0, image.get_pixel(x, y).a * 2.2)))
	_halos[path] = ImageTexture.create_from_image(image)
	return _halos[path]


static func material(colors: Array[Color]) -> ShaderMaterial:
	var shader := Shader.new()
	shader.code = SHADER
	var made := ShaderMaterial.new()
	made.shader = shader
	made.set_shader_parameter("first", colors[0])
	made.set_shader_parameter("second", colors[1])
	made.set_shader_parameter("seconds", SECONDS)
	return made
