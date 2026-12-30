class_name Minimap
extends Control
## A map of the area in the top right corner, or laid see-through over the whole screen.
## The key "map_overlay" changes between the two. How see-through it is, is in Settings.

## Screen pixels per tile, to the right and down, in the corner and over the screen.
const CORNER_SCALE := Vector2(5, 2.5)
const OVERLAY_SCALE := Vector2(12, 6)
const CORNER_SIZE := Vector2(250, 170)
const MARGIN := 16.0
const EDGE := Color(0.82, 0.76, 0.62)
const FLOOR := Color(0.55, 0.55, 0.58, 0.16)
const ROAD := Color(0.72, 0.55, 0.32, 0.5)

## Stays when walking into another area.
static var overlay := false

var _area: Node
## The area the picture was made of. Walking into another area gives another one.
var _drawn: AreaMap
var _picture: ImageTexture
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
		_picture = ImageTexture.create_from_image(picture(_drawn, _area._area))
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
	if _picture == null:
		return
	var scale_now := OVERLAY_SCALE if overlay else CORNER_SCALE
	if not overlay:
		_view.draw_rect(Rect2(Vector2.ZERO, _view.size), Color(0.03, 0.03, 0.04, 0.72))
	# The character is always in the middle, where they also are on the screen.
	var to_map := Transform2D(Vector2(scale_now.x, scale_now.y), Vector2(-scale_now.x, scale_now.y), Vector2.ZERO)
	to_map.origin = _view.size / 2.0 - to_map * _area.player.grid_position
	_view.draw_set_transform_matrix(to_map)
	_view.draw_texture_rect(_picture, Rect2(Vector2.ZERO, Vector2(_area.map.size)), false)
	_view.draw_set_transform_matrix(Transform2D.IDENTITY)

	var dot := 4.5 if overlay else 3.0
	for exit: Dictionary in _area._area.get("exits", []):
		_diamond(to_map * _area._box_of(exit).get_center(), dot * 1.8, Color("e08a2e"))
	if _area._waypoint != null:
		_diamond(to_map * _area._waypoint.grid_position, dot * 1.8, Color("4f8dff"))
	if _area._portal_end != null:
		_mark(to_map * _area._portal_end.grid_position, dot * 1.3, Color("7fe6ff"))
	for chest: StashChest in _area._stashes:
		_diamond(to_map * chest.grid_position, dot * 1.3, Color("e8d24a"))
	for npc: Npc in _area._npcs:
		_mark(to_map * npc.grid_position, dot, Color("5fc45a"))
	for monster: Monster in _area.monsters:
		_mark(to_map * monster.grid_position, dot * 0.85, Color("d8452e"))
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
