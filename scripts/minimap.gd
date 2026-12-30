class_name Minimap
extends Control
## A map of the area in a stone frame in the top right corner, or laid see-through over the whole screen.
## Only what the character has been near is on it, and monsters never are.
## The key "map_overlay" changes between the two. How see-through it is, is in Settings.

## Screen pixels per tile, to the right and down: what + and - step through in the corner, and over the screen.
const ZOOMS: Array[Vector2] = [Vector2(3, 1.5), Vector2(4.5, 2.25), Vector2(6, 3), Vector2(8.5, 4.25), Vector2(12, 6)]
const OVERLAY_SCALE := Vector2(12, 6)
## The size of the frame's parts, from what tools/make_minimap_art.py prints. FRAME makes all of it larger or smaller.
const FRAME := 0.87
const SIZE := Vector2(300, 277)
const WINDOW := Rect2(13, 35, 274, 198)
const PLATE := Rect2(80, 229, 140, 29)
const BUTTONS := { "zoom_in": Rect2(260, 59, 24, 24), "zoom_out": Rect2(260, 85, 24, 23), "overlay": Rect2(260, 109, 24, 25) }
## The way the arrow points in its picture, from its middle to its tip.
const ARROW_AIM := Vector2(20, -66)
const ART := "res://assets/minimap/%s.png"
## How far around the character the ground gets drawn in, in tiles. About what is on the screen.
const SIGHT := 11.0
const EDGE := Color(0.64, 0.55, 0.41)
const FLOOR := Color(0.5, 0.43, 0.36, 0.34)
const ROAD := Color(0.62, 0.45, 0.28, 0.52)

## Stays when walking into another area.
static var overlay := false
## Which of ZOOMS the corner map has.
static var zoom := 2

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
## Catches clicks on the frame, so that they don't make the character walk.
var _body := Control.new()
var _frame := TextureRect.new()
var _name := Label.new()
## The smaller second line, for an area that has a "subtitle".
var _subtitle := Label.new()
var _buttons: Dictionary[String, TextureButton] = {}
var _icons: Dictionary[String, Texture2D] = {}
## Where the character was a moment ago, and the way the arrow points.
var _was_at := Vector2.INF
var _heading := Vector2(0, -1)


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
	for icon: String in ["anvil", "arrow", "banner", "chest", "dot", "flask", "quest", "swirl"]:
		_icons[icon] = load(ART % icon)
	_body.mouse_filter = MOUSE_FILTER_STOP
	add_child(_body)
	_frame.texture = load(ART % "frame")
	_frame.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_frame.texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_frame.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_frame)
	_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_name.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_name.clip_text = true
	_name.mouse_filter = MOUSE_FILTER_IGNORE
	_name.add_theme_color_override("font_color", Color("e0d3b5"))
	add_child(_name)
	_subtitle.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_subtitle.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_subtitle.mouse_filter = MOUSE_FILTER_IGNORE
	_subtitle.add_theme_color_override("font_color", Color("a3957a"))
	_subtitle.add_theme_font_size_override("font_size", 9)
	add_child(_subtitle)
	var presses := { "zoom_in": zoom_by.bind(1), "zoom_out": zoom_by.bind(-1), "overlay": toggle }
	var hints := { "zoom_in": "Zoom in", "zoom_out": "Zoom out", "overlay": "Map over the screen" }
	for id: String in BUTTONS:
		var button := TextureButton.new()
		button.texture_normal = load(ART % id)
		button.ignore_texture_size = true
		button.stretch_mode = TextureButton.STRETCH_SCALE
		button.texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		button.focus_mode = FOCUS_NONE
		button.tooltip_text = hints[id]
		button.pressed.connect(presses[id])
		button.mouse_entered.connect(func() -> void: button.self_modulate = Color(1.4, 1.35, 1.25))
		button.mouse_exited.connect(func() -> void: button.self_modulate = Color.WHITE)
		add_child(button)
		_buttons[id] = button
	_place_view()


func zoom_by(steps: int) -> void:
	zoom = clampi(zoom + steps, 0, ZOOMS.size() - 1)


func toggle() -> void:
	overlay = not overlay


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
				var road: bool = tile.get("ground", "") in ["dirt", "cobble"] or String(tile.get("floor", "")).contains("path")
				image.set_pixel(x, y, ROAD if road else FLOOR)
				continue
			for near: int in 9:
				var other := Vector2i(x + near % 3 - 1, y + near / 3 - 1)
				if other.x >= 0 and other.y >= 0 and other.x < size.x and other.y < size.y and open[other.y * size.x + other.x]:
					image.set_pixel(x, y, EDGE)
					break
	return image


## The frame stands right in the corner. Over the screen, only its button for going back stays.
func _place_view() -> void:
	var corner := Vector2(size.x - SIZE.x * FRAME, 0)
	for id: String in _buttons:
		_buttons[id].position = corner + BUTTONS[id].position * FRAME
		_buttons[id].size = BUTTONS[id].size * FRAME
		_buttons[id].visible = not overlay or id == "overlay"
	_frame.position = corner
	_frame.size = SIZE * FRAME
	_name.position = corner + PLATE.position * FRAME
	_name.size = PLATE.size * FRAME
	if _subtitle.text != "":
		_name.position.y -= 1.0
		_name.size.y *= 0.62
		_subtitle.position = _name.position + Vector2(0, _name.size.y - 4.0)
		_subtitle.size = Vector2(_name.size.x, PLATE.size.y * FRAME - _name.size.y)
	_body.position = corner + WINDOW.position * FRAME
	_body.size = Vector2(WINDOW.size.x, PLATE.end.y - WINDOW.position.y) * FRAME
	for part: Control in [_body, _frame, _name, _subtitle]:
		part.visible = not overlay
	if overlay:
		_view.position = Vector2.ZERO
		_view.size = size
	else:
		_view.position = _body.position
		_view.size = WINDOW.size * FRAME


## Writes the name of the area on the plate, smaller when it is a long one.
func _write_name(text: String) -> void:
	_name.text = text
	var letters := 14
	var width := PLATE.size.x * FRAME - 4.0
	while letters > 8 and _name.get_theme_font("font").get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, letters).x > width:
		letters -= 1
	_name.add_theme_font_size_override("font_size", letters)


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
	var here: Vector2 = _area.player.grid_position
	var step := AreaMap.to_screen(here) - AreaMap.to_screen(_was_at) if _was_at != Vector2.INF else Vector2.ZERO
	# Arriving somewhere else at once is not walking.
	if step.length() > 0.5 and step.length() < 64.0:
		_heading = step.normalized()
	_was_at = here
	var area_name: String = _area._area.name
	if _name.text != area_name:
		_write_name(area_name)
		_subtitle.text = String(_area._area.get("subtitle", "")).to_upper()
	# The plate says where we are, so the words in the other corner are only needed without it.
	_area.get_node("Interface/AreaName").visible = overlay
	_area.get_node("Interface/CharacterName").position.y = 50.0 if overlay else 20.0
	_place_view()
	_view.modulate.a = Settings.map_opacity if overlay else 1.0
	_view.queue_redraw()


## Comes before the windows and buttons, which would use Tab to move between each other.
func _input(event: InputEvent) -> void:
	# Alt+Tab is for changing to another program.
	if _area == null or get_tree().paused or not event.is_action_pressed("map_overlay") or event is InputEventWithModifiers and event.alt_pressed:
		return
	toggle()
	get_viewport().set_input_as_handled()


func _paint() -> void:
	if _drawn == null:
		return
	var scale_now := OVERLAY_SCALE if overlay else ZOOMS[zoom]
	if not overlay:
		_view.draw_rect(Rect2(Vector2.ZERO, _view.size), Color(0.035, 0.033, 0.032, 0.94))
	# The character is always in the middle, where they also are on the screen.
	var to_map := Transform2D(Vector2(scale_now.x, scale_now.y), Vector2(-scale_now.x, scale_now.y), Vector2.ZERO)
	to_map.origin = _view.size / 2.0 - to_map * _area.player.grid_position
	_view.draw_set_transform_matrix(to_map)
	_view.draw_texture_rect(_known[_drawn].texture, Rect2(Vector2.ZERO, Vector2(_area.map.size)), false)
	_view.draw_set_transform_matrix(Transform2D.IDENTITY)

	# The pictures are drawn at this part of their own size.
	var large := 0.75 if overlay else 0.48
	for exit: Dictionary in _area._area.get("exits", []):
		var middle: Vector2 = _area._box_of(exit).get_center()
		if has_seen(middle):
			_icon("banner", to_map * middle, large)
	if _area._waypoint != null and has_seen(_area._waypoint.grid_position):
		_icon("swirl", to_map * _area._waypoint.grid_position, large)
	if _area._portal_end != null and has_seen(_area._portal_end.grid_position):
		_icon("swirl", to_map * _area._portal_end.grid_position, large * 0.75)
	for chest: StashChest in _area._stashes:
		if has_seen(chest.grid_position):
			_icon("chest", to_map * chest.grid_position, large)
	for npc: Npc in _area._npcs:
		if has_seen(npc.grid_position):
			var icon: String = "quest" if _area.quests.wants_player(npc.id) else npc.data.get("map_icon", "dot")
			_icon(icon, to_map * npc.grid_position, large)
	var middle_of_map: Vector2 = to_map * _area.player.grid_position
	_view.draw_circle(middle_of_map, 16.0 * large, Color(0.2, 0.45, 1.0, 0.3))
	_view.draw_set_transform(middle_of_map, _heading.angle() - ARROW_AIM.angle())
	_icon("arrow", Vector2.ZERO, large)
	_view.draw_set_transform(Vector2.ZERO)


func _icon(icon: String, at: Vector2, part: float) -> void:
	var extent := _icons[icon].get_size() * part
	_view.draw_texture_rect(_icons[icon], Rect2(at - extent / 2.0, extent), false)
