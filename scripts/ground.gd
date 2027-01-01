class_name Ground
extends Node2D
## Paints the ground of an area: the "ground" of its tiles, blended into each other with ragged edges.
## It goes on past the edge of the map, so that the camera never shows emptiness.

const KINDS: Array[String] = ["grass", "dirt", "mud", "cobble"]
const PIXELS_PER_TILE := 8
const BEYOND := Vector2(1400, 800)
const CHUNK := Vector2(512, 256)


func setup(area: Dictionary) -> void:
	var size := Vector2i(area.map[0].length(), area.map.size())
	var look := ShaderMaterial.new()
	look.shader = preload("res://scripts/ground.gdshader")
	var sharp: bool = area.get("objects", []).any(func(placed: Dictionary) -> bool: return placed.get("sharp", false))
	for kind: String in KINDS:
		look.set_shader_parameter(kind, load("res://assets/camp/ground_%s.png" % kind))
		if sharp:
			look.set_shader_parameter("sharp_" + kind, load(Scenery.SHARP_FOLDER + "ground_%s.png" % kind))
	look.set_shader_parameter("mask", ImageTexture.create_from_image(_mask(area, size)))
	look.set_shader_parameter("map_size", Vector2(size))
	var from := Vector2(-size.y, 0) * AreaMap.TILE / 2.0 - BEYOND
	var to := Vector2(size.x, size.x + size.y) * AreaMap.TILE / 2.0 + BEYOND
	# In pieces, because only a limited number of lights can shine on each.
	var y := from.y
	while y < to.y:
		var x := from.x
		while x < to.x:
			var chunk := Polygon2D.new()
			chunk.polygon = [Vector2(x, y), Vector2(x + CHUNK.x, y), Vector2(x + CHUNK.x, y + CHUNK.y), Vector2(x, y + CHUNK.y)]
			chunk.material = look
			add_child(chunk)
			x += CHUNK.x
		y += CHUNK.y


## Red is how much dirt there is, green how much mud and blue how much cobbled stone.
## Opacity is how much of the sharper look there is: all of it around the things that have it.
static func _mask(area: Dictionary, size: Vector2i) -> Image:
	var mask := Image.create_empty(size.x, size.y, false, Image.FORMAT_RGBA8)
	for y: int in size.y:
		for x: int in size.x:
			var kind: String = area.tiles[area.map[y][x]].get("ground", "grass")
			mask.set_pixel(x, y, Color(1.0 if kind == "dirt" else 0.0, 1.0 if kind == "mud" else 0.0, 1.0 if kind == "cobble" else 0.0, 0.0))
	for placed: Dictionary in area.get("objects", []):
		if placed.get("sharp", false):
			var near := Rect2i(Vector2i(placed.at[0], placed.at[1]) - Vector2i(2, 2), Vector2i(5, 5)).intersection(Rect2i(Vector2i.ZERO, size))
			for y: int in range(near.position.y, near.end.y):
				for x: int in range(near.position.x, near.end.x):
					var kinds := mask.get_pixel(x, y)
					mask.set_pixel(x, y, Color(kinds.r, kinds.g, kinds.b, 1.0))
	mask.resize(size.x * PIXELS_PER_TILE, size.y * PIXELS_PER_TILE, Image.INTERPOLATE_CUBIC)
	return mask
