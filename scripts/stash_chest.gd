class_name StashChest
extends Node2D
## The chest that opens the stash. Any object with "stash" in data/objects.json is one, in every area
## it is placed in, and all of them hold the same things: those of the character being played.

## How long the lid stays up after the stash is closed. The windows hide it before that.
const LID_SECONDS := 1.0
const HOVER_COLOR := Color(1.35, 1.35, 1.35)

var grid_position: Vector2
var _ground: Rect2
var _picture: Rect2
var _closed: Scenery
var _open := Scenery.new()
var _wanted_open := false
var _name := Label.new()


## `closed` is the scenery of the closed chest, which this takes over.
func setup(thing: Dictionary, at: Vector2, closed: Scenery, sharp := false) -> void:
	y_sort_enabled = true
	grid_position = at
	_ground = Rect2(at.x + thing.space[0], at.y + thing.space[1], thing.space[2] - thing.space[0], thing.space[3] - thing.space[1])
	_closed = closed
	add_child(_closed)
	var opened := thing.duplicate()
	opened.image = thing.open_image
	_open.setup(opened, at, self, self, sharp)
	_open.hide()
	add_child(_open)
	var spot := AreaMap.to_screen(at).round()
	var origin: Array = Scenery.origins()[thing.image.get_file().get_basename()]
	_picture = Rect2(spot - Vector2(origin[0], origin[1]), (load(thing.image) as Texture2D).get_size())
	_name.text = "Stash"
	_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_name.size = Vector2(300, 30)
	_name.position = Vector2(_picture.get_center().x - 150, _picture.position.y - 34)
	_name.z_index = 10
	_name.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_name.add_theme_font_size_override("font_size", 21)
	_name.add_theme_constant_override("outline_size", 6)
	_name.add_theme_color_override("font_outline_color", Color.BLACK)
	_name.hide()
	add_child(_name)


func set_open(open: bool) -> void:
	_wanted_open = open
	if not open:
		await get_tree().create_timer(LID_SECONDS, false).timeout
		if _wanted_open:
			return
	_open.visible = open
	_closed.visible = not open


func is_open() -> bool:
	return _open.visible


## Lights it up and shows its name while the cursor is on it.
func highlight(on: bool) -> void:
	_closed.modulate = HOVER_COLOR if on else Color.WHITE
	_open.modulate = _closed.modulate
	_name.visible = on


func is_under(screen_point: Vector2) -> bool:
	return _picture.has_point(screen_point)


## How far a point is from its edge, in tiles.
func distance_from(point: Vector2) -> float:
	return point.distance_to(point.clamp(_ground.position, _ground.end))


## The free spot beside it that is nearest to `from`, to walk to. Walking to the chest itself
## could end at something that stands in front of it.
func spot_beside(map: AreaMap, from: Vector2) -> Vector2:
	var around := _ground.grow(AreaMap.BODY + 0.1)
	var best := grid_position
	for i: int in 9:
		var along := around.position + around.size * i / 8.0
		for spot: Vector2 in [Vector2(along.x, around.position.y), Vector2(along.x, around.end.y),
				Vector2(around.position.x, along.y), Vector2(around.end.x, along.y)]:
			if map.fits(spot) and (best == grid_position or spot.distance_to(from) < best.distance_to(from)):
				best = spot
	return best
