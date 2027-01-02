shader_type canvas_item;

// What a character holds. The body and its armour hide the parts of it that are behind them, and an
// item with an Axiomatic Manifestation has a thin rim, and a narrow glint that travels along it.

// How near to the camera the item and the body are in each pixel, as tools/make_characters.py draws it.
// Both have the same frames as the picture. Without them nothing is hidden.
uniform bool has_depth = false;
uniform sampler2D own_depth : filter_nearest;
uniform sampler2D body_depth : filter_nearest;
// The item wins where it is this much behind the body or less, so that the two don't flicker where they touch.
uniform float slack = 0.01;

uniform bool glows = false;
uniform vec4 first : source_color;
uniform vec4 second : source_color;
uniform float seconds = 6.0;

varying vec4 tint;

// Whether the item is not behind what the body has in a place. Both in pixels of the sheet.
bool in_front(ivec2 pixel, ivec2 place) {
	return !has_depth || texelFetch(own_depth, pixel, 0).r + slack >= texelFetch(body_depth, place, 0).r;
}

void vertex() {
	tint = COLOR;
}

void fragment() {
	vec2 size = vec2(textureSize(TEXTURE, 0));
	ivec2 last = ivec2(size) - 1;
	// The four pixels around this place, blended as a filter does, but without those that are hidden.
	vec2 at = UV * size - 0.5;
	ivec2 corner = ivec2(floor(at));
	vec2 part = fract(at);
	vec4 own = vec4(0.0);
	for (int i = 0; i < 4; i++) {
		ivec2 beside = ivec2(i % 2, i / 2);
		ivec2 pixel = clamp(corner + beside, ivec2(0), last);
		vec4 color = texelFetch(TEXTURE, pixel, 0);
		vec2 share = mix(1.0 - part, part, vec2(beside));
		float seen = in_front(pixel, pixel) ? color.a * share.x * share.y : 0.0;
		own += vec4(color.rgb * seen, seen);
	}
	own.rgb /= max(own.a, 0.001);
	COLOR = own * tint;

	if (glows) {
		vec4 light = mix(first, second, 0.5 - 0.5 * cos(TIME * TAU / seconds));
		ivec2 here = clamp(ivec2(UV * size), ivec2(0), last);
		float near = 0.0;
		float weights = 0.0;
		for (int ring = 1; ring <= 4; ring++) {
			float weight = exp(-float(ring * ring) / 7.0);
			for (int i = 0; i < 16; i++) {
				float angle = (float(i) + 0.5 * float(ring)) / 16.0 * TAU;
				vec2 there = UV + vec2(cos(angle), sin(angle)) * float(ring) * 0.8 * TEXTURE_PIXEL_SIZE;
				if (in_front(clamp(ivec2(there * size), ivec2(0), last), here)) {
					near += texture(TEXTURE, there).a * weight;
				}
				weights += weight;
			}
		}
		near = min(1.0, near / weights * 2.2);
		vec2 pixel = UV * size;
		float glint = pow(max(0.0, sin((pixel.x + pixel.y) * 0.045 - TIME * 1.7)), 40.0);
		vec3 lit = own.rgb * tint.rgb + light.rgb * glint * 0.5;
		COLOR = vec4(mix(light.rgb, lit, own.a), max(own.a * tint.a, near * (0.45 + 0.3 * glint) * (1.0 - own.a)));
	}
}
