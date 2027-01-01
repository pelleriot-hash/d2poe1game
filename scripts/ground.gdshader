shader_type canvas_item;

uniform sampler2D grass : source_color, repeat_enable, filter_linear;
uniform sampler2D dirt : source_color, repeat_enable, filter_linear;
uniform sampler2D mud : source_color, repeat_enable, filter_linear;
uniform sampler2D cobble : source_color, repeat_enable, filter_linear;
uniform sampler2D sharp_grass : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D sharp_dirt : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D sharp_mud : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D sharp_cobble : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D mask : repeat_disable, filter_linear;
uniform vec2 map_size;

varying vec2 spot;

void vertex() {
	spot = VERTEX;
}

float brightness(vec3 color) {
	return dot(color, vec3(0.4, 0.4, 0.2));
}

// Trodden stones are duller than their picture, and puddles greyer.
vec3 worn(vec3 color) {
	color *= mix(1.0, 0.66, smoothstep(0.18, 0.5, brightness(color)));
	return mix(color, vec3(brightness(color)) * vec3(0.95, 1.0, 1.1), 0.5 * smoothstep(0.0, 0.06, color.b - color.r));
}

void fragment() {
	vec2 size = vec2(textureSize(grass, 0));
	vec2 uv = spot / size;
	vec2 tile = vec2(spot.y / 64.0 + spot.x / 128.0, spot.y / 64.0 - spot.x / 128.0);
	vec3 grass_color = texture(grass, uv).rgb;
	vec3 dirt_color = texture(dirt, uv).rgb;
	dirt_color = mix(vec3(brightness(dirt_color)), dirt_color, 0.8) * 0.88;
	vec3 mud_color = texture(mud, uv).rgb;
	// Slow changes, so that the repeating picture doesn't show and edges aren't straight.
	float wave = sin(tile.x * 1.9 + sin(tile.y * 1.3) * 1.7) * sin(tile.y * 2.3 + sin(tile.x * 0.9) * 2.1);
	vec4 about = texture(mask, tile / map_size);
	vec3 amount = about.rgb;
	vec3 cobble_color = texture(cobble, uv).rgb;
	// The sharper look of the camp, with a ragged edge to the land beyond it.
	float sharp = smoothstep(0.2, 0.8, about.a + wave * 0.3 * smoothstep(0.0, 0.2, about.a) * smoothstep(1.0, 0.8, about.a));
	grass_color = mix(grass_color, texture(sharp_grass, uv).rgb, sharp);
	dirt_color = mix(dirt_color, texture(sharp_dirt, uv).rgb, sharp);
	mud_color = mix(mud_color, worn(texture(sharp_mud, uv).rgb), sharp);
	cobble_color = mix(cobble_color, worn(texture(sharp_cobble, uv).rgb), sharp);
	float ragged = (brightness(dirt_color) - brightness(grass_color)) * 1.9 + wave * 0.2;
	float dirty = smoothstep(0.24, 0.72, amount.r + ragged * smoothstep(0.02, 0.3, amount.r));
	float muddy = smoothstep(0.24, 0.72, amount.g + ragged * smoothstep(0.02, 0.3, amount.g));
	float stony = smoothstep(0.24, 0.72, amount.b + wave * 0.25 * smoothstep(0.02, 0.3, amount.b));
	vec3 color = mix(mix(mix(grass_color, dirt_color, dirty), mud_color, muddy), cobble_color, stony);
	float slow = sin(tile.x * 0.53 + 1.0) * sin(tile.y * 0.61) + 0.5 * sin(tile.x * 0.23 - tile.y * 0.31);
	COLOR.rgb = color * (1.0 + 0.10 * slow);
}
