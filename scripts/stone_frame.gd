@tool
class_name StoneFrame
extends StyleBox
## The carved frame of the character window, put together from WB's drawing at any size: the two
## columns with their statues, a rail above and below, and the ornament in the middle of each rail.

const ART := preload("res://assets/ui/stone/window.png")
const FLOOR := preload("res://assets/ui/stone/floor.png")
## Screen pixels for each pixel of the drawing.
const SCALE := 0.76
## Where the pieces are in ART.
const LEFT_COLUMN := 82.0
const RIGHT_COLUMN := 80.0
const TOP_RAIL := 57.0
const BOTTOM_RAIL := 54.0
const ORNAMENT := Vector2(386.0, 70.0)      # its middle, and half its width
const ORNAMENT_HEIGHT := Vector2(76.0, 70.0)    # at the top and at the bottom

@export var tint := Color.WHITE


func _draw(canvas_item: RID, rect: Rect2) -> void:
	var size := ART.get_size()
	var left := roundf(LEFT_COLUMN * SCALE)
	var right := roundf(RIGHT_COLUMN * SCALE)
	RenderingServer.canvas_item_add_texture_rect(canvas_item, rect.grow(-4.0), FLOOR.get_rid(), true, tint)
	# Each rail is stretched from a column to its ornament, so that nothing is cut off in the middle.
	var ornament := roundf(ORNAMENT.y * SCALE)
	var middle := rect.position.x + left + (rect.size.x - left - right) / 2.0
	for bottom: bool in [false, true]:
		var tall := BOTTOM_RAIL if bottom else TOP_RAIL
		var from := size.y - tall if bottom else 0.0
		var y := rect.end.y - tall * SCALE if bottom else rect.position.y
		_piece(canvas_item, Rect2(rect.position.x + left, y, middle - ornament - rect.position.x - left, tall * SCALE),
				Rect2(LEFT_COLUMN, from, ORNAMENT.x - ORNAMENT.y - LEFT_COLUMN, tall))
		_piece(canvas_item, Rect2(middle + ornament, y, rect.end.x - right - middle - ornament, tall * SCALE),
				Rect2(ORNAMENT.x + ORNAMENT.y, from, size.x - RIGHT_COLUMN - ORNAMENT.x - ORNAMENT.y, tall))
		var deep := ORNAMENT_HEIGHT.y if bottom else ORNAMENT_HEIGHT.x
		_piece(canvas_item, Rect2(middle - ornament, rect.end.y - deep * SCALE if bottom else rect.position.y,
				ornament * 2.0, deep * SCALE),
				Rect2(ORNAMENT.x - ORNAMENT.y, size.y - deep if bottom else 0.0, ORNAMENT.y * 2.0, deep))
	_piece(canvas_item, Rect2(rect.position, Vector2(left, rect.size.y)), Rect2(0, 0, LEFT_COLUMN, size.y))
	_piece(canvas_item, Rect2(rect.end.x - right, rect.position.y, right, rect.size.y),
			Rect2(size.x - RIGHT_COLUMN, 0, RIGHT_COLUMN, size.y))


func _piece(canvas_item: RID, to: Rect2, from: Rect2) -> void:
	RenderingServer.canvas_item_add_texture_rect_region(canvas_item, to, ART.get_rid(), from, tint)
