class_name SkillView
extends Control
## Draws the skill tabs of one class and the skills of the open tab, from data/skills.json.

const CELL := 80.0
const ICON := 54.0
const TITLE_HEIGHT := 28.0
const TAB_WIDTH := 92.0
const TAB_GAP := 5.0
const TAB_FONT_SIZE := 15
const TITLE_FONT_SIZE := 18
## The most letters on one line of a tooltip.
const TOOLTIP_LETTERS := 44
const TREE_COLOR := Color(0.03, 0.028, 0.026, 0.72)
const TAB_COLOR := Color(0.03, 0.028, 0.026, 0.45)
const HOVER_COLOR := Color(0.3, 0.26, 0.2, 0.45)
const EDGE_COLOR := Color(0.42, 0.37, 0.29)
const TITLE_COLOR := Color(0.88, 0.82, 0.7)
const QUIET_COLOR := Color(0.62, 0.58, 0.5)
const PATH_COLOR := Color(0.5, 0.44, 0.34)
const FRAME := preload("res://assets/ui/skill_frame.png")

## Which tab is open, counted from 0.
var open_tab := 0
var _tabs: Array = []
var _grid := Vector2i.ONE
var _hovered_tab := -1
var _hovered_skill := ""
## Pictures in use. Without this they are thrown away before they reach the screen.
var _pictures: Dictionary[String, Texture2D] = {}


func setup(rules: Dictionary, class_id: String) -> void:
	_grid = Vector2i(int(rules.columns), int(rules.rows))
	_tabs = tabs_of(rules, class_id)
	open_tab = 0
	custom_minimum_size = Vector2(_grid.x * CELL + TAB_WIDTH, TITLE_HEIGHT + _grid.y * CELL)
	queue_redraw()


## A class without skills yet gets empty, numbered tabs.
static func tabs_of(rules: Dictionary, class_id: String) -> Array:
	if rules.classes.has(class_id):
		return rules.classes[class_id]
	return range(int(rules.tabs)).map(func(i: int) -> Dictionary: return { "name": "Tab %d" % (i + 1), "skills": {} })


func tree_rect() -> Rect2:
	return Rect2(0, TITLE_HEIGHT, _grid.x * CELL, _grid.y * CELL)


func tab_rect(index: int) -> Rect2:
	var height := (_grid.y * CELL + TAB_GAP) / _tabs.size()
	return Rect2(_grid.x * CELL, TITLE_HEIGHT + index * height, TAB_WIDTH, height - TAB_GAP)


## Where a skill of the open tab is.
func skill_rect(id: String) -> Rect2:
	var at: Array = _tabs[open_tab].skills[id].at
	var middle := tree_rect().position + (Vector2(at[0], at[1]) + Vector2(0.5, 0.5)) * CELL
	return Rect2(middle - Vector2.ONE * ICON / 2.0, Vector2.ONE * ICON)


func _tab_under(at: Vector2) -> int:
	for i: int in _tabs.size():
		if tab_rect(i).has_point(at):
			return i
	return -1


func _skill_under(at: Vector2) -> String:
	if not _tabs.is_empty():
		for id: String in _tabs[open_tab].skills:
			if skill_rect(id).has_point(at):
				return id
	return ""


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_hover(event.position)
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		var tab := _tab_under(event.position)
		if event.pressed and tab != -1:
			open_tab = tab
			queue_redraw()
		accept_event()


func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT or what == NOTIFICATION_VISIBILITY_CHANGED:
		_hover(Vector2.INF)


func _hover(at: Vector2) -> void:
	var tab := _tab_under(at)
	var skill := _skill_under(at)
	if tab != _hovered_tab or skill != _hovered_skill:
		_hovered_tab = tab
		_hovered_skill = skill
		queue_redraw()


func _get_tooltip(at: Vector2) -> String:
	var id := _skill_under(at)
	if id == "":
		return ""
	var skill: Dictionary = _tabs[open_tab].skills[id]
	return "%s\n%s" % [skill.name, _wrap(skill.description)]


## Tooltips don't break long lines themselves.
static func _wrap(text: String) -> String:
	var lines: PackedStringArray = []
	for paragraph: String in text.split("\n"):
		var line := ""
		for word: String in paragraph.split(" "):
			if line != "" and line.length() + 1 + word.length() > TOOLTIP_LETTERS:
				lines.append(line)
				line = word
			else:
				line = word if line == "" else line + " " + word
		lines.append(line)
	return "\n".join(lines)


func _draw() -> void:
	if _tabs.is_empty():
		return
	var tree := tree_rect()
	draw_rect(tree, TREE_COLOR)
	for i: int in _tabs.size():
		_draw_tab(i)
	_draw_tree_edge(tree)
	draw_string(get_theme_default_font(), Vector2(0, 17), _tabs[open_tab].name,
			HORIZONTAL_ALIGNMENT_CENTER, tree.size.x, TITLE_FONT_SIZE, TITLE_COLOR)
	var skills: Dictionary = _tabs[open_tab].skills
	for id: String in skills:
		for before: String in skills[id].get("after", []):
			_draw_path(skill_rect(before), skill_rect(id))
	for id: String in skills:
		_draw_skill(id)


func _draw_tab(index: int) -> void:
	var rect := tab_rect(index)
	var is_open := index == open_tab
	draw_rect(rect, TREE_COLOR if is_open else TAB_COLOR)
	if index == _hovered_tab and not is_open:
		draw_rect(rect, HOVER_COLOR)
	var edge := EDGE_COLOR if is_open else EDGE_COLOR.darkened(0.4)
	draw_polyline([rect.position, Vector2(rect.end.x, rect.position.y), rect.end, Vector2(rect.position.x, rect.end.y)], edge, 1.0)
	var text := TextParagraph.new()
	text.width = rect.size.x - 10.0
	text.alignment = HORIZONTAL_ALIGNMENT_CENTER
	text.break_flags |= TextServer.BREAK_TRIM_START_EDGE_SPACES | TextServer.BREAK_TRIM_END_EDGE_SPACES
	text.max_lines_visible = 4
	text.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	text.add_string(_tabs[index].name, get_theme_default_font(), TAB_FONT_SIZE)
	text.draw(get_canvas_item(), rect.position + Vector2(5.0, (rect.size.y - text.get_size().y) / 2.0),
			TITLE_COLOR if is_open else QUIET_COLOR)


## The edge is left open beside the open tab, so the two look like one piece.
func _draw_tree_edge(tree: Rect2) -> void:
	var tab := tab_rect(open_tab)
	var corner := Vector2(tree.end.x, tree.position.y)
	draw_polyline([tab.position, corner, tree.position, Vector2(tree.position.x, tree.end.y), tree.end,
			Vector2(tree.end.x, tab.end.y)], EDGE_COLOR, 1.0)


func _draw_skill(id: String) -> void:
	var skill: Dictionary = _tabs[open_tab].skills[id]
	var rect := skill_rect(id)
	draw_rect(rect.grow(-4.0), Color(0.045, 0.04, 0.037))
	if skill.has("icon"):
		draw_texture_rect(_pictures.get_or_add(skill.icon, load(skill.icon)), rect.grow(-6.0), false)
	draw_texture_rect(FRAME, rect, false, Color(1.45, 1.4, 1.3) if id == _hovered_skill else Color.WHITE)


## An arrow down from one skill to the next, turning just above the lower one.
func _draw_path(from: Rect2, to: Rect2) -> void:
	var start := Vector2(from.get_center().x, from.end.y)
	var end := Vector2(to.get_center().x, to.position.y - 1.0)
	var turn := end.y - (CELL - ICON) * 0.62
	var points := PackedVector2Array([start, end + Vector2(0, -6)])
	if start.x != end.x:
		points = [start, Vector2(start.x, turn), Vector2(end.x, turn), end + Vector2(0, -6)]
	draw_polyline(points, Color.BLACK, 6.0)
	draw_colored_polygon([end + Vector2(-8, -10), end + Vector2(8, -10), end + Vector2(0, 1)], Color.BLACK)
	draw_polyline(points, PATH_COLOR, 3.0)
	draw_colored_polygon([end + Vector2(-5.5, -8.5), end + Vector2(5.5, -8.5), end + Vector2(0, -1)], PATH_COLOR)
