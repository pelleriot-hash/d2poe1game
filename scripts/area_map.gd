class_name AreaMap
extends RefCounted
## The walkable space of one area. Positions are measured in tiles, so
## (4.5, 13.5) is the middle of tile (4, 13). Knows nothing about drawing.
##
## Tiles only decide where things are placed. Characters move freely between
## them, and an object blocks only the space it really takes up.

const TILE := Vector2(128, 64)
const BODY := 0.22 # Half the width of a character, in tiles.
const STEPS_PER_TILE := 4 # How finely routes are searched.
const REACH_STEPS := 16 # How far a route looks for a first step it can walk straight to.

var size: Vector2i
## The space each object takes up, grown by BODY: where a character's middle can't be.
## Listed under every tile it touches, so that only what is near has to be checked.
var _blocked: Dictionary[Vector2i, Array] = {}
## The same for what stops shots and swings, without BODY.
var _walls: Dictionary[Vector2i, Array] = {}
var _paths := AStarGrid2D.new()


func _init(area: Dictionary) -> void:
	var rows: Array = area.map
	size = Vector2i(rows[0].length(), rows.size())
	_paths.region = Rect2i(Vector2i.ZERO, size * STEPS_PER_TILE)
	_paths.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	_paths.update()
	for y: int in size.y:
		for x: int in size.x:
			var tile: Dictionary = area.tiles[rows[y][x]]
			# Solid rock, such as around a cellar.
			if tile.get("closed", false):
				block(Rect2(x, y, 1, 1))
				_list(_walls, Rect2(x, y, 1, 1))
			if tile.has("object"):
				var half: float = tile.get("object_size", 1.0) / 2.0
				var space := Rect2(x + 0.5, y + 0.5, 0.0, 0.0).grow(half)
				block(space)
				_list(_walls, space)
	for space: Rect2 in area.get("solids", []):
		block(space)
	for space: Rect2 in area.get("walls", []):
		_list(_walls, space)
	# Along the edge of the map there is no room for a whole body.
	for y: int in _paths.region.size.y:
		for x: int in _paths.region.size.x:
			if (x == 0 or y == 0 or x == _paths.region.size.x - 1 or y == _paths.region.size.y - 1) and not fits(_step_point(Vector2i(x, y))):
				_paths.set_point_solid(Vector2i(x, y))


## Makes a space solid, such as where a tent or a person stands.
func block(space: Rect2) -> void:
	var rect := space.grow(BODY)
	var tiles := _list(_blocked, rect)
	var steps := Rect2i(tiles.position * STEPS_PER_TILE, tiles.size * STEPS_PER_TILE)
	for y: int in range(steps.position.y, steps.end.y):
		for x: int in range(steps.position.x, steps.end.x):
			if rect.has_point(_step_point(Vector2i(x, y))):
				_paths.set_point_solid(Vector2i(x, y))


## Lists a space under every tile it touches, and returns those tiles.
func _list(spaces: Dictionary[Vector2i, Array], rect: Rect2) -> Rect2i:
	var tiles := Rect2i(Vector2i.ZERO, size).intersection(_tiles_of(rect))
	for y: int in range(tiles.position.y, tiles.end.y):
		for x: int in range(tiles.position.x, tiles.end.x):
			spaces.get_or_add(Vector2i(x, y), []).append(rect)
	return tiles


static func _tiles_of(rect: Rect2) -> Rect2i:
	var from := Vector2i(rect.position.floor())
	return Rect2i(from, Vector2i(rect.end.floor()) - from + Vector2i.ONE)


static func to_screen(point: Vector2) -> Vector2:
	return Vector2(point.x - point.y, point.x + point.y) * TILE / 2.0


static func to_grid(screen: Vector2) -> Vector2:
	var half := screen / (TILE / 2.0)
	return Vector2(half.y + half.x, half.y - half.x) / 2.0


static func _step_point(step: Vector2i) -> Vector2:
	return (Vector2(step) + Vector2(0.5, 0.5)) / STEPS_PER_TILE


## Whether a character fits here without overlapping something solid.
func fits(point: Vector2) -> bool:
	if point.x < BODY or point.y < BODY or point.x > size.x - BODY or point.y > size.y - BODY:
		return false
	for rect: Rect2 in _blocked.get(Vector2i(point.floor()), []):
		if rect.has_point(point):
			return false
	return true


func can_walk_straight(from: Vector2, to: Vector2) -> bool:
	return fits(from) and fits(to) and _is_clear(_blocked, from, to)


## Whether an attack from one point can hit something at the other: no wall, tent or tree between them.
func can_hit_across(from: Vector2, to: Vector2) -> bool:
	return _is_clear(_walls, from, to)


static func _is_clear(spaces: Dictionary[Vector2i, Array], from: Vector2, to: Vector2) -> bool:
	# Row by row, the tiles that the line passes through.
	var first := floori(minf(from.y, to.y))
	var last := floori(maxf(from.y, to.y))
	for y: int in range(first, last + 1):
		var a := from.x
		var b := to.x
		if first != last:
			a = lerpf(from.x, to.x, clampf((y - from.y) / (to.y - from.y), 0.0, 1.0))
			b = lerpf(from.x, to.x, clampf((y + 1 - from.y) / (to.y - from.y), 0.0, 1.0))
		for x: int in range(floori(minf(a, b) - 0.001), floori(maxf(a, b) + 0.001) + 1):
			for rect: Rect2 in spaces.get(Vector2i(x, y), []):
				# Touching an edge is fine, so walking along a wall is allowed.
				if _crosses(rect.grow(-0.0001), from, to):
					return false
	return true


static func _crosses(rect: Rect2, from: Vector2, to: Vector2) -> bool:
	var enter := 0.0
	var leave := 1.0
	for axis: int in 2:
		var step := to[axis] - from[axis]
		if absf(step) < 0.000001:
			if from[axis] < rect.position[axis] or from[axis] > rect.end[axis]:
				return false
			continue
		var a := (rect.position[axis] - from[axis]) / step
		var b := (rect.end[axis] - from[axis]) / step
		enter = maxf(enter, minf(a, b))
		leave = minf(leave, maxf(a, b))
	return enter <= leave


## The points to walk through to get to `to`, or as close to it as possible.
func route(from: Vector2, to: Vector2) -> PackedVector2Array:
	if can_walk_straight(from, to):
		return [to]
	# Straight up to a wall or object, when only that is in the way.
	var touching := _furthest(from, to)
	if touching.distance_to(from) > 0.05 and not _opens_up(touching, to):
		return [touching]
	# Monsters that push each other can end up inside something. No straight line leads anywhere from
	# there, so they make for the nearest open step, to get out.
	var start := _nearest_step(from, from, fits(from))
	var end := _nearest_step(to, from, false)
	if start.x < 0 or end.x < 0:
		return []
	var points: PackedVector2Array = []
	for step: Vector2i in _paths.get_id_path(start, end, true):
		points.append(_step_point(step))
	if points.is_empty():
		return []
	# Finish exactly on the target, or right up against whatever is in the way.
	points.append(_slide(points[-1], to))
	# Skip every point that a straight walk makes unnecessary.
	var result: PackedVector2Array = []
	var here := from
	var next := 0
	while next < points.size():
		for i: int in range(points.size() - 1, next - 1, -1):
			if i == next or can_walk_straight(here, points[i]):
				next = i
				break
		here = points[next]
		result.append(here)
		next += 1
	return result


## The closest open search step, or (-1, -1). Of steps that are about as close,
## takes one on the side of `from`, so clicking an object goes to its near side.
## With `reachable`, only one that can be walked to in a straight line, and only one close by: trying
## every step of a large map that way takes long enough to stall the game.
func _nearest_step(point: Vector2, from: Vector2, reachable: bool) -> Vector2i:
	var steps := _paths.region.size
	var middle := Vector2i((point * STEPS_PER_TILE).floor()).clamp(Vector2i.ZERO, steps - Vector2i.ONE)
	for ring: int in (REACH_STEPS if reachable else maxi(steps.x, steps.y)):
		var best := Vector2i(-1, -1)
		var best_distance := INF
		for y: int in range(-ring, ring + 1):
			for x: int in range(-ring, ring + 1, 1 if absi(y) == ring else maxi(1, ring * 2)):
				var step := middle + Vector2i(x, y)
				if not _paths.is_in_boundsv(step) or _paths.is_point_solid(step):
					continue
				var distance := _step_point(step).distance_to(point) + _step_point(step).distance_to(from) / 4.0
				if distance < best_distance and (not reachable or can_walk_straight(point, _step_point(step))):
					best = step
					best_distance = distance
		if best.x >= 0:
			return best
	return Vector2i(-1, -1)


## Moves from `from` towards `to` until something solid is touched, then along it.
func _slide(from: Vector2, to: Vector2) -> Vector2:
	var here := _furthest(from, to)
	here = _furthest(here, Vector2(to.x, here.y))
	return _furthest(here, Vector2(here.x, to.y))


## The last open point on the straight line from `from` to `to`.
func _furthest(from: Vector2, to: Vector2) -> Vector2:
	if can_walk_straight(from, to):
		return to
	var low := 0.0
	var high := 1.0
	while from.distance_to(to) * (high - low) > 0.0005:
		var half := (low + high) / 2.0
		if can_walk_straight(from, from.lerp(to, half)):
			low = half
		else:
			high = half
	return from.lerp(to, low)


## Whether there is open floor again further along a blocked line.
func _opens_up(from: Vector2, to: Vector2) -> bool:
	var steps := ceili(from.distance_to(to) / 0.1)
	for i: int in range(1, steps + 1):
		var point := from.lerp(to, float(i) / steps)
		if point.distance_to(from) > 0.05 and fits(point):
			return true
	return false
