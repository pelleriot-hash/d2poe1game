class_name AreaMap
extends RefCounted
## The walkable grid of one area. Positions are measured in tiles, so
## (4.5, 13.5) is the middle of tile (4, 13). Knows nothing about drawing.

const TILE := Vector2(128, 64)
const BODY := 0.3 # Half the width of a character, in tiles.

var size: Vector2i
var _solid: Dictionary = {}
var _paths := AStarGrid2D.new()


func _init(area: Dictionary) -> void:
	var rows: Array = area.map
	size = Vector2i(rows[0].length(), rows.size())
	_paths.region = Rect2i(Vector2i.ZERO, size)
	_paths.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	_paths.update()
	for y: int in size.y:
		for x: int in size.x:
			if area.tiles[rows[y][x]].has("object"):
				_solid[Vector2i(x, y)] = true
				_paths.set_point_solid(Vector2i(x, y))


static func to_screen(point: Vector2) -> Vector2:
	return Vector2(point.x - point.y, point.x + point.y) * TILE / 2.0


static func to_grid(screen: Vector2) -> Vector2:
	var half := screen / (TILE / 2.0)
	return Vector2(half.y + half.x, half.y - half.x) / 2.0


func is_open(cell: Vector2i) -> bool:
	return Rect2i(Vector2i.ZERO, size).has_point(cell) and not _solid.has(cell)


## Whether a character fits here without overlapping something solid.
func fits(point: Vector2) -> bool:
	for corner: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(-1, 1), Vector2(1, 1)]:
		if not is_open(Vector2i((point + corner * BODY).floor())):
			return false
	return true


func can_walk_straight(from: Vector2, to: Vector2) -> bool:
	var steps := maxi(1, ceili(from.distance_to(to) / 0.1))
	for i: int in range(1, steps + 1):
		if not fits(from.lerp(to, float(i) / steps)):
			return false
	return true


## The points to walk through to get to `to`, or as close to it as possible.
func route(from: Vector2, to: Vector2) -> PackedVector2Array:
	var from_cell := Vector2i(from.floor())
	var to_cell := Vector2i(to.floor()).clamp(Vector2i.ZERO, size - Vector2i.ONE)
	var cells := _paths.get_id_path(from_cell, to_cell, true)
	var points: PackedVector2Array = []
	for cell: Vector2i in cells:
		points.append(Vector2(cell) + Vector2(0.5, 0.5))
	if not cells.is_empty() and cells[-1] == Vector2i(to.floor()):
		if fits(to):
			points.append(to)
	# Cut corners off the tile-by-tile path wherever a straight walk is possible.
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
