class_name Waypoint
extends TravelSpot
## A round stone floor with four bowls around it. Once it is found, cold flames burn in the bowls and
## its signs glow, and the character can travel between all waypoints that were found.

## Where the bowls stand, in tiles from the middle.
const BOWLS: Array[Vector2] = [Vector2(-0.98, -0.98), Vector2(0.98, -0.98), Vector2(-0.98, 0.98), Vector2(0.98, 0.98)]
const RADIUS := 1.05
const FLAME := { "image": "res://assets/camp/flame_waypoint.png", "height": 0.56, "sparks": false }
## One light for all four, because only a limited number of lights can shine on each piece of ground.
const GLOW := { "height": 0.3, "light": 4.6, "color": "#7d98bd", "strength": 0.34 }
const LIGHT_UP_SECONDS := 0.9

var lit := false
var _flames: Array[Fire] = []
var _floor: Array[CanvasItem] = []
var _signs := Sprite2D.new()


## `ground` and `shadows` are the layers of the area for flat things and shadows.
func setup(at: Vector2, objects: Dictionary, ground: Node2D, shadows: Node2D, sharp := false) -> void:
	_set_up(at, "Waypoint", 62.0)
	y_sort_enabled = true
	var before := ground.get_child_count()
	var paving := Scenery.new()
	paving.setup(objects.waypoint, at, ground, shadows, sharp)
	paving.free()
	for i: int in range(before, ground.get_child_count()):
		_floor.append(ground.get_child(i))
	var origin: Array = Scenery.origins().waypoint_glow
	_signs.texture = load("res://assets/camp/waypoint_glow.png")
	_signs.centered = false
	_signs.position = position - Vector2(origin[0], origin[1])
	_signs.material = Fire.glowing()
	_signs.add_to_group("unlit")
	_signs.modulate.a = 0.0
	ground.add_child(_signs)
	for spot: Vector2 in BOWLS:
		var bowl := Scenery.new()
		bowl.setup(objects.waypoint_bowl, at + spot, ground, shadows, sharp)
		# Scenery places itself on the whole map, but this node already stands at its own spot.
		bowl.position = -position
		add_child(bowl)
	for i: int in BOWLS.size() + 1:
		var fire := Fire.new()
		if i < BOWLS.size():
			fire.setup(FLAME, AreaMap.to_screen(BOWLS[i]), 2.0)
		else:
			fire.setup(GLOW, Vector2.ZERO, 2.0)
		fire.visible = false
		add_child(fire)
		_flames.append(fire)


## The spaces its bowls take up.
static func solids(at: Vector2, objects: Dictionary) -> Array[Rect2]:
	var bowls: Array = BOWLS.map(func(spot: Vector2) -> Dictionary: return { "id": "waypoint_bowl", "at": [at.x + spot.x, at.y + spot.y] })
	return Scenery.solids_of({ "objects": bowls }, objects)


## Lights the bowls: at once, or slowly when it is found just now.
func light_up(slowly := false) -> void:
	if lit:
		return
	lit = true
	for fire: Fire in _flames:
		fire.show()
	_signs.modulate.a = 1.0
	if slowly:
		for item: CanvasItem in _flames + [_signs]:
			item.modulate.a = 0.0
			create_tween().tween_property(item, "modulate:a", 1.0, LIGHT_UP_SECONDS)


func highlight(on: bool) -> void:
	super(on)
	for item: CanvasItem in _floor:
		item.modulate = HOVER_COLOR if on else Color.WHITE


func is_under(screen_point: Vector2) -> bool:
	var tiles := AreaMap.to_grid(screen_point - position)
	if tiles.length() < RADIUS:
		return true
	return BOWLS.any(func(spot: Vector2) -> bool: return Rect2(-14, -58, 28, 64).has_point(screen_point - position - AreaMap.to_screen(spot)))


func use_distance() -> float:
	return 0.9
