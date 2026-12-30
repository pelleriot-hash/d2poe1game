shader_type canvas_item;
render_mode unshaded;

// In the light picture, half grey leaves a thing's own colours as they are.
void fragment() {
	COLOR = vec4(vec3(0.5), COLOR.a);
}
