shader_type canvas_item;

// A thin line around what is drawn in one cell of a sprite sheet.
uniform vec4 line_color : source_color;
// In pixels of the picture.
uniform float width = 1.6;
// How many cells the sheet has, across and down.
uniform vec2 cells = vec2(1.0);

void fragment() {
	if (COLOR.a < 0.5) {
		vec2 cell = floor(UV * cells);
		float near = 0.0;
		for (int i = 0; i < 16; i++) {
			float angle = float(i) * TAU / 16.0;
			vec2 at = UV + vec2(cos(angle), sin(angle)) * width * TEXTURE_PIXEL_SIZE;
			// Not into the neighbouring pictures of the sheet.
			if (floor(at * cells) == cell) {
				near = max(near, texture(TEXTURE, at).a);
			}
		}
		COLOR = mix(COLOR, vec4(line_color.rgb, line_color.a), step(0.5, near));
	}
}
