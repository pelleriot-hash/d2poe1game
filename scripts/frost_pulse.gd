class_name FrostPulse
extends Node2D
## One pulse of Frozen Heartbeat: a ring of frost that runs outwards over the ground and fades.
## Dim and grey-blue, like all magic in the game. See docs/art_style.md.

const SECONDS := 0.55
const FROST := Color(0.56, 0.7, 0.82)
const SPIKES := 30

var _radius: float
var _age := 0.0
var _lengths: PackedFloat32Array = []


## `at` and `radius` are in tiles.
func _init(at: Vector2, radius: float) -> void:
	_radius = radius
	position = AreaMap.to_screen(at)
	for i: int in SPIKES:
		_lengths.append(randf_range(0.1, 0.32))


func _process(delta: float) -> void:
	_age += delta
	if _age >= SECONDS:
		queue_free()
	queue_redraw()


func _draw() -> void:
	var done := clampf(_age / SECONDS, 0.0, 1.0)
	var reach := _radius * (1.0 - pow(1.0 - done, 2.5))
	var fade := pow(1.0 - done, 1.2)
	var inside: PackedVector2Array = []
	var ring: PackedVector2Array = []
	for i: int in 49:
		var way := Vector2.from_angle(TAU * i / 48.0)
		ring.append(AreaMap.to_screen(way * reach))
		if i < 48:
			inside.append(AreaMap.to_screen(way * reach))
	if reach > 0.05:
		draw_colored_polygon(inside, Color(FROST, 0.1 * fade))
	draw_polyline(ring, Color(FROST, 0.16 * fade), 14.0, true)
	draw_polyline(ring, Color(FROST, 0.5 * fade), 2.5, true)
	# Splinters of ice along the ring, lying on the ground.
	for i: int in SPIKES:
		var angle := TAU * (i + _lengths[i]) / SPIKES
		var way := Vector2.from_angle(angle)
		var side := way.orthogonal() * 0.035
		var tip := way * (reach + _lengths[i] * 0.4)
		var root := way * maxf(0.0, reach - _lengths[i] * 1.6)
		draw_colored_polygon([AreaMap.to_screen(root + side), AreaMap.to_screen(tip), AreaMap.to_screen(root - side)],
				Color(FROST.lightened(0.15), 0.55 * fade))
