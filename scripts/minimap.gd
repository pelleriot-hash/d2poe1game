class_name Minimap
extends Control
## A map of the area in the top right corner, or laid see-through over the whole screen.
## Only what the character has been near is on it, and monsters never are.
## The key "map_overlay" changes between the two. How see-through it is, is in Settings.

## Screen pixels per tile, to the right and down, in the corner and over the screen.
const CORNER_SCALE := Vector2(5, 2.5)
const OVERLAY_SCALE := Vector2(12, 6)
const CORNER_SIZE := Vector2(250, 170)
const MARGIN := 16.0
## How far around the character the ground gets drawn in, in tiles. About what is on the screen.
const SIGHT := 11.0
const EDGE := Color(0.82, 0.76, 0.62)
const FLOOR := Color(0.55, 0.55, 0.58, 0.16)
const ROAD := Color(0.72, 0.55, 0.32, 0.5)

## Stays when walking into another area.
static var overlay := false

var _area: Node
## The area being shown. Walking into another area gives another one.
var _drawn: AreaMap
## What is known of each area that was visited: its whole "picture", what of it is "shown", where
## the character has "seen", and the "texture" of what is shown.
var _known: Dictionary[AreaMap, Dictionary] = {}
var _sight := _circle(int(SIGHT * AreaMap.STEPS_PER_TILE))
## Where the ground was last drawn in from.
var _looked_from := Vector2.INF
var _view := Control.new()


## `area` is the running game: what stands where is read from it all the time.
func setup(area: Node) -> void:
	_area = area
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	_view.mouse_filter = MOUSE_FILTER_IGNORE
	_view.clip_contents = true
	_view.texture_filter = TEXTURE_FILTER_LINEAR
	_view.draw.connect(_paint)
	add_child(_view)
	_place_view()


## Draws in what is around a place.
func reveal(around: Vector2) -> void:
	_looked_from = around
	var known: Dictionary = _known[_drawn]
	var half := _sight.get_width() / 2
	var corner := Vector2i(around * AreaMap.STEPS_PER_TILE) - Vector2i(half, half)
	# The part of the circle that lies on the map.
	var part := Rect2i(corner, _sight.get_size()).intersection(Rect2i(Vector2i.ZERO, known.picture.get_size()))
	var from := Rect2i(part.position - corner, part.size)
	known.shown.blit_rect_mask(known.picture.get_region(part), _sight.get_region(from), Rect2i(Vector2i.ZERO, part.size), part.position)
	known.seen.blit_rect_mask(_sight, _sight, from, part.position)
	known.texture.update(known.shown)


## Whether the character has been near a place in this area.
func has_seen(at: Vector2) -> bool:
	var seen: Image = _known[_drawn].seen
	var pixel := Vector2i(at * AreaMap.STEPS_PER_TILE).clamp(Vector2i.ZERO, seen.get_size() - Vector2i.ONE)
	return seen.get_pixelv(pixel).a > 0.0


static func _circle(radius: int) -> Image:
	var image := Image.create_empty(radius * 2 + 1, radius * 2 + 1, false, Image.FORMAT_RGBA8)
	for y: int in image.get_height():
		for x: int in image.get_width():
			if Vector2(x - radius, y - radius).length() <= radius:
				image.set_pixel(x, y, Color.WHITE)
	return image


## The walkable ground, its roads and its edges, with one pixel for each search step of the map.
static func picture(map: AreaMap, area: Dictionary) -> Image:
	var size := map.size * AreaMap.STEPS_PER_TILE
	var open := PackedByteArray()
	open.resize(size.x * size.y)
	for y: int in size.y:
		for x: int in size.x:
			open[y * size.x + x] = int(map.fits(AreaMap._step_point(Vector2i(x, y))))
	var image := Image.create_empty(size.x, size.y, false, Image.FORMAT_RGBA8)
	for y: int in size.y:
		for x: int in size.x:
			if open[y * size.x + x]:
				var tile: Dictionary = area.tiles[area.map[y / AreaMap.STEPS_PER_TILE][x / AreaMap.STEPS_PER_TILE]]
				var road: bool = tile.get("ground", "") == "dirt" or String(tile.get("floor", "")).contains("path")
				image.set_pixel(x, y, ROAD if road else FLOOR)
				continue
			for near: int in 9:
				var other := Vector2i(x + near % 3 - 1, y + near / 3 - 1)
				if other.x >= 0 and other.y >= 0 and other.x < size.x and other.y < size.y and open[other.y * size.x + other.x]:
					image.set_pixel(x, y, EDGE)
					break
	return image


func _place_view() -> void:
	if overlay:
		_view.position = Vector2.ZERO
		_view.size = size
	else:
		_view.position = Vector2(size.x - CORNER_SIZE.x - MARGIN, MARGIN)
		_view.size = CORNER_SIZE


func _process(_delta: float) -> void:
	if _area == null:
		return
	if _drawn != _area.map:
		_drawn = _area.map
		_looked_from = Vector2.INF
		if not _known.has(_drawn):
			var whole := picture(_drawn, _area._area)
			var blank := Image.create_empty(whole.get_width(), whole.get_height(), false, Image.FORMAT_RGBA8)
			_known[_drawn] = { "picture": whole, "shown": blank, "seen": blank.duplicate(), "texture": ImageTexture.create_from_image(blank) }
	if _looked_from.distance_to(_area.player.grid_position) > 0.5:
		reveal(_area.player.grid_position)
	_place_view()
	_view.modulate.a = Settings.map_opacity if overlay else 1.0
	_view.queue_redraw()


## Comes before the windows and buttons, which would use Tab to move between each other.
func _input(event: InputEvent) -> void:
	# Alt+Tab is for changing to another program.
	if _area == null or get_tree().paused or not event.is_action_pressed("map_overlay") or event is InputEventWithModifiers and event.alt_pressed:
		return
	overlay = not overlay
	get_viewport().set_input_as_handled()


func _paint() -> void:
	if _drawn == null:
		return
	var scale_now := OVERLAY_SCALE if overlay else CORNER_SCALE
	if not overlay:
		_view.draw_rect(Rect2(Vector2.ZERO, _view.size), Color(0.03, 0.03, 0.04, 0.72))
	# The character is always in the middle, where they also are on the screen.
	var to_map := Transform2D(Vector2(scale_now.x, scale_now.y), Vector2(-scale_now.x, scale_now.y), Vector2.ZERO)
	to_map.origin = _view.size / 2.0 - to_map * _area.player.grid_position
	_view.draw_set_transform_matrix(to_map)
	_view.draw_texture_rect(_known[_drawn].texture, Rect2(Vector2.ZERO, Vector2(_area.map.size)), false)
	_view.draw_set_transform_matrix(Transform2D.IDENTITY)

	var dot := 4.5 if overlay else 3.0
	for exit: Dictionary in _area._area.get("exits", []):
		var middle: Vector2 = _area._box_of(exit).get_center()
		if has_seen(middle):
			_diamond(to_map * middle, dot * 1.8, Color("e08a2e"))
	if _area._waypoint != null and has_seen(_area._waypoint.grid_position):
		_diamond(to_map * _area._waypoint.grid_position, dot * 1.8, Color("4f8dff"))
	if _area._portal_end != null and has_seen(_area._portal_end.grid_position):
		_mark(to_map * _area._portal_end.grid_position, dot * 1.3, Color("7fe6ff"))
	for chest: StashChest in _area._stashes:
		if has_seen(chest.grid_position):
			_diamond(to_map * chest.grid_position, dot * 1.3, Color("e8d24a"))
	for npc: Npc in _area._npcs:
		if has_seen(npc.grid_position):
			_mark(to_map * npc.grid_position, dot, Color("5fc45a"))
	_mark(to_map * _area.player.grid_position, dot, Color.WHITE)
	if not overlay:
		_view.draw_rect(Rect2(Vector2.ONE, _view.size - Vector2.ONE * 2.0), Color("6e5d3c"), false, 2.0)


func _mark(at: Vector2, radius: float, color: Color) -> void:
	_view.draw_circle(at, radius + 1.5, Color.BLACK)
	_view.draw_circle(at, radius, color)


func _diamond(at: Vector2, radius: float, color: Color) -> void:
	var corners := PackedVector2Array([at + Vector2(0, -radius), at + Vector2(radius, 0), at + Vector2(0, radius), at + Vector2(-radius, 0)])
	_view.draw_colored_polygon(corners, color)
	corners.append(corners[0])
	_view.draw_polyline(corners, Color.BLACK, 1.0)
