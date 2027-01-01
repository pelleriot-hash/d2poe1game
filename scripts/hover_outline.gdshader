shader_type canvas_item;

// A soft line around what is drawn in one cell of a sprite sheet, fading outwards.
uniform vec4 line_color : source_color;
// How far it fades out, in pixels of the picture.
uniform float width = 3.0;
// How many cells the sheet has, across and down.
uniform vec2 cells = vec2(1.0);

void fragment() {
	if (COLOR.a < 0.5) {
		vec2 cell = floor(UV * cells);
		// How strong the line is here: full next to the picture, nothing at "width" away.
		float glow = 0.0;
		int steps = int(ceil(width));
		for (int step_out = 1; step_out <= steps; step_out++) {
			float strength = 1.0 - float(step_out - 1) / float(steps);
			for (int i = 0; i < 16; i++) {
				float angle = float(i) * TAU / 16.0;
				vec2 at = UV + vec2(cos(angle), sin(angle)) * float(step_out) * TEXTURE_PIXEL_SIZE;
				// Not into the neighbouring pictures of the sheet.
				if (floor(at * cells) == cell) {
					glow = max(glow, texture(TEXTURE, at).a * strength);
				}
			}
		}
		// The soft edge of the picture itself stays on top.
		float alpha = mix(glow * line_color.a, 1.0, COLOR.a);
		COLOR = vec4(mix(line_color.rgb, COLOR.rgb, COLOR.a / max(alpha, 0.001)), alpha);
	}
}
