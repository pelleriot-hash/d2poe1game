shader_type canvas_item;
render_mode unshaded, blend_disabled;

uniform sampler2D screen : hint_screen_texture, filter_nearest;
uniform sampler2D light : filter_linear;
// What shows where nothing is drawn. It stays as it is, since there is nothing there to light.
uniform vec3 background;

void fragment() {
	vec3 world = texture(screen, SCREEN_UV).rgb;
	vec3 lit = world * texture(light, SCREEN_UV).rgb * 2.0;
	COLOR = vec4(all(lessThan(abs(world - background), vec3(0.5 / 255.0))) ? world : lit, 1.0);
}
