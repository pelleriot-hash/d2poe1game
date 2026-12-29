class_name SkillIcon
extends RefCounted
## Draws a skill the same way everywhere: its icon, or its initials when it has none, in an iron frame.

const FRAME := preload("res://assets/ui/skill_frame.png")
const HOLE_COLOR := Color(0.045, 0.04, 0.037)
const TEXT_COLOR := Color(0.62, 0.58, 0.5)
const LIT := Color(1.45, 1.4, 1.3)

## Pictures in use. Without this they are thrown away before they reach the screen.
static var _pictures: Dictionary[String, Texture2D] = {}


## An empty `skill` draws just the frame.
static func draw(on: Control, rect: Rect2, skill: Dictionary, lit := false) -> void:
	on.draw_rect(rect.grow(-rect.size.x * 0.075), HOLE_COLOR)
	if skill.has("icon"):
		on.draw_texture_rect(_pictures.get_or_add(skill.icon, load(skill.icon)), rect.grow(-rect.size.x * 0.11), false)
	elif not skill.is_empty():
		var font := on.get_theme_default_font()
		var letters := int(rect.size.x * 0.36)
		on.draw_string(font, Vector2(rect.position.x, rect.get_center().y + letters * 0.36), initials(skill.name),
				HORIZONTAL_ALIGNMENT_CENTER, rect.size.x, letters, TEXT_COLOR)
	on.draw_texture_rect(FRAME, rect, false, LIT if lit else Color.WHITE)


## "Skill 10" becomes "S10".
static func initials(title: String) -> String:
	var letters := ""
	for word: String in title.split(" ", false):
		letters += word if word.is_valid_int() else word.left(1).to_upper()
	return letters.left(3)


## A sword, for the basic attack.
static func draw_attack(on: Control, rect: Rect2, lit := false) -> void:
	draw(on, rect, {}, lit)
	var unit := rect.size.x / 34.0
	var place := func(x: float, y: float) -> Vector2: return rect.get_center() + Vector2(x, y).rotated(PI / 4.0) * unit
	on.draw_colored_polygon([place.call(-1.8, 4), place.call(-1.8, -9), place.call(0, -12), place.call(1.8, -9), place.call(1.8, 4)], TEXT_COLOR)
	on.draw_line(place.call(-4.5, 4.5), place.call(4.5, 4.5), TEXT_COLOR, 2.0 * unit)
	on.draw_line(place.call(0, 4.5), place.call(0, 10), TEXT_COLOR.darkened(0.25), 2.4 * unit)


## Arrows in four directions, for walking.
static func draw_move(on: Control, rect: Rect2, lit := false) -> void:
	draw(on, rect, {}, lit)
	var middle := rect.get_center()
	var reach := rect.size.x * 0.27
	for way: Vector2 in [Vector2.UP, Vector2.RIGHT, Vector2.DOWN, Vector2.LEFT]:
		var side := way.orthogonal() * reach * 0.42
		on.draw_line(middle, middle + way * reach * 0.6, TEXT_COLOR, 2.0)
		on.draw_colored_polygon([middle + way * reach, middle + way * reach * 0.5 + side, middle + way * reach * 0.5 - side], TEXT_COLOR)
