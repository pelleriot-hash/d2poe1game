class_name TargetBar
extends Control
## The name and life of the monster under the cursor or under attack, at the top of the screen.

const SIZE := Vector2(280, 30)
const TOP := 14.0
const BACK := Color(0.025, 0.026, 0.03, 0.86)
const EDGE := Color("484849")
const LIFE := Color("6b1410")

var _monster: Monster


func _init() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	anchor_left = 0.5
	anchor_right = 0.5
	offset_left = -SIZE.x / 2.0
	offset_right = SIZE.x / 2.0
	offset_top = TOP
	offset_bottom = TOP + SIZE.y
	hide()


func show_monster(monster: Monster) -> void:
	_monster = monster
	visible = monster != null
	queue_redraw()


func _draw() -> void:
	if not is_instance_valid(_monster):
		return
	draw_rect(Rect2(Vector2.ZERO, SIZE), BACK)
	draw_rect(Rect2(Vector2.ZERO, Vector2(SIZE.x * _monster.life / _monster.max_life, SIZE.y)), LIFE)
	draw_rect(Rect2(Vector2.ZERO, SIZE), EDGE, false, 2.0)
	var font := get_theme_default_font()
	var line := Vector2(0, (SIZE.y + font.get_ascent(18) - font.get_descent(18)) / 2.0)
	draw_string_outline(font, line, _monster.title, HORIZONTAL_ALIGNMENT_CENTER, SIZE.x, 17, 5, Color.BLACK)
	var color := Color(_monster.bonus.get("color", "#ffffff"))
	draw_string(font, line, _monster.title, HORIZONTAL_ALIGNMENT_CENTER, SIZE.x, 17, color)
	if _monster.powers.is_empty():
		return
	var below := Vector2(-SIZE.x / 2.0, SIZE.y + 18.0)
	var text := ", ".join(_monster.powers)
	draw_string_outline(font, below, text, HORIZONTAL_ALIGNMENT_CENTER, SIZE.x * 2.0, 14, 5, Color.BLACK)
	draw_string(font, below, text, HORIZONTAL_ALIGNMENT_CENTER, SIZE.x * 2.0, 14, color)
