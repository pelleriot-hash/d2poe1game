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

var size: Vector2i
## The space each object takes up, grown by BODY: where a character's middle can't be.
var _blocked: Array[Rect2] = []
var _paths := AStarGrid2D.new()


func _init(area: Dictionary) -> void:
	var rows: Array = area.map
	size = Vector2i(rows[0].length(), rows.size())
	for y: int in size.y:
		for x: int in size.x:
			var tile: Dictionary = area.tiles[rows[y][x]]
			if tile.has("object"):
				var half: float = tile.get("object_size", 1.0) / 2.0 + BODY
				var middle := Vector2(x + 0.5, y + 0.5)
				_blocked.append(Rect2(middle - Vector2(half, half), Vector2(half, half) * 2.0))
	_paths.region = Rect2i(Vector2i.ZERO, size * STEPS_PER_TILE)
	_paths.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	_paths.update()
	for y: int in _paths.region.size.y:
		for x: int in _paths.region.size.x:
			if not fits(_step_point(Vector2i(x, y))):
				_paths.set_point_solid(Vector2i(x, y))


## Makes the ground under something solid, such as Rect2(4.0, 2.0, 0.5, 0.5).
func block(footprint: Rect2) -> void:
	var rect := footprint.grow(BODY)
	_blocked.append(rect)
	for y: int in _paths.region.size.y:
		for x: int in _paths.region.size.x:
			if rect.has_point(_step_point(Vector2i(x, y))):
				_paths.set_point_solid(Vector2i(x, y))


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
	for rect: Rect2 in _blocked:
		if rect.has_point(point):
			return false
	return true


func can_walk_straight(from: Vector2, to: Vector2) -> bool:
	if not fits(from) or not fits(to):
		return false
	var bounds := Rect2(from, Vector2.ZERO).expand(to).grow(0.001)
	for rect: Rect2 in _blocked:
		# Touching an edge is fine, so walking along a wall is allowed.
		if rect.intersects(bounds) and _crosses(rect.grow(-0.0001), from, to):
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
	var start := _nearest_step(from, from, true)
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
## With `reachable`, only one that can be walked to in a straight line.
func _nearest_step(point: Vector2, from: Vector2, reachable: bool) -> Vector2i:
	var steps := _paths.region.size
	var middle := Vector2i((point * STEPS_PER_TILE).floor()).clamp(Vector2i.ZERO, steps - Vector2i.ONE)
	for ring: int in maxi(steps.x, steps.y):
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
