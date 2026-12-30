shader_type canvas_item;
render_mode unshaded;

uniform float amount = 0.5;
const vec3 COLD = vec3(0.27, 0.29, 0.32);

varying vec2 spot;

void vertex() {
	spot = VERTEX;
}

float grain(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1030));
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.x);
}

float smooth_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(grain(i), grain(i + vec2(1, 0)), f.x), mix(grain(i + vec2(0, 1)), grain(i + vec2(1, 1)), f.x), f.y);
}

float clouds(vec2 p) {
	return smooth_noise(p) * 0.55 + smooth_noise(p * 2.1 + 7.0) * 0.28 + smooth_noise(p * 4.3 + 19.0) * 0.17;
}

void fragment() {
	// Mist lies flat, so it is twice as wide as it is high on the screen.
	vec2 p = spot / vec2(420.0, 170.0) + 400.0;
	float low = clouds(p + vec2(TIME * 0.022, TIME * 0.006));
	float high = clouds(p * 0.6 - vec2(TIME * 0.015, 0.0));
	COLOR = vec4(COLD, amount * smoothstep(0.30, 0.85, low * 0.65 + high * 0.45) * 0.75);
}
