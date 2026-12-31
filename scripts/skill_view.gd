class_name SkillView
extends Control
## Draws the skill tabs of one class and the skills of the open tab. A click on a skill puts a point in it.
## The two tabs at the top switch between the class and the subclass, which has a page and a look of its own.

## The class or the subclass was opened, or the subclass was chosen.
signal page_changed

const CELL := 80.0
const ICON := 54.0
const PAGE_HEIGHT := 30.0
## Where the skills start, below the tabs at the top and the title.
const TITLE_HEIGHT := PAGE_HEIGHT + 28.0
const TAB_WIDTH := 92.0
const TAB_GAP := 5.0
const TAB_FONT_SIZE := 14
const TITLE_FONT_SIZE := 17
## The most letters on one line of a tooltip.
const TOOLTIP_LETTERS := 44
const TREE_COLOR := Color(0.027, 0.028, 0.032, 0.72)
const TAB_COLOR := Color(0.027, 0.028, 0.032, 0.45)
const HOVER_COLOR := Color(0.27, 0.29, 0.33, 0.45)
const EDGE_COLOR := Color(0.42, 0.42, 0.43)
const TITLE_COLOR := Color(0.85, 0.85, 0.83)
const QUIET_COLOR := Color(0.6, 0.6, 0.6)
const POINTS_COLOR := Color(1.0, 0.72, 0.25)
const PATH_COLOR := Color(0.47, 0.48, 0.51)
const NO_SUBCLASS := "Subclass"

## Which tab is open, counted from 0.
var open_tab := 0
## 0 is the class, 1 the subclass.
var page := 0
var tree: SkillTree
var _hovered_tab := -1
var _hovered_skill := ""
var _hovered_page := -1
var _class_name := ""


func setup(new_tree: SkillTree, title: String) -> void:
	tree = new_tree
	_class_name = title
	open_tab = 0
	page = 0
	custom_minimum_size = Vector2(tree.columns * CELL + TAB_WIDTH, TITLE_HEIGHT + tree.rows * CELL).max(Pane.SIZE)
	queue_redraw()


func open_page(index: int) -> void:
	page = index
	open_tab = 0
	page_changed.emit()
	queue_redraw()


## The tab at the top for the class (0) or the subclass (1).
func page_rect(index: int) -> Rect2:
	var width := custom_minimum_size.x / 2.0
	return Rect2(index * width, 0, width - (TAB_GAP if index == 0 else 0.0), PAGE_HEIGHT - 2.0)


## The tabs of the open page. The subclass has a single one, or none before it is chosen.
func _tabs() -> Array:
	if page == 0:
		return tree.tabs
	return [] if tree.subclass == "" else [tree.subclass_page]


func _skills() -> Dictionary:
	var tabs := _tabs()
	return {} if tabs.is_empty() else tabs[open_tab].skills


## A colour of the open page, or the usual one.
func _look(key: String, usual: Color) -> Color:
	return Color(tree.subclass_look[key]) if page == 1 and tree.subclass_look.has(key) else usual


## Without tabs at the side, the skills have the whole width.
func tree_rect() -> Rect2:
	return Rect2(0, TITLE_HEIGHT, tree.columns * CELL + (TAB_WIDTH if page == 1 else 0.0), tree.rows * CELL)


## The space one skill has.
func _cell() -> Vector2:
	return Vector2(tree_rect().size.x / tree.columns, CELL)


func tab_rect(index: int) -> Rect2:
	var height := (tree.rows * CELL + TAB_GAP) / tree.tabs.size()
	return Rect2(tree.columns * CELL, TITLE_HEIGHT + index * height, TAB_WIDTH, height - TAB_GAP)


## Where a skill of the open tab is.
func skill_rect(id: String) -> Rect2:
	var at: Array = _skills()[id].at
	var middle := tree_rect().position + (Vector2(at[0], at[1]) + Vector2(0.5, 0.5)) * _cell()
	return Rect2(middle - Vector2.ONE * ICON / 2.0, Vector2.ONE * ICON)


func _tab_under(at: Vector2) -> int:
	if tree == null or page == 1:
		return -1
	for i: int in tree.tabs.size():
		if tab_rect(i).has_point(at):
			return i
	return -1


func _page_under(at: Vector2) -> int:
	for i: int in 2 if tree != null else 0:
		if page_rect(i).has_point(at):
			return i
	return -1


func _skill_under(at: Vector2) -> String:
	if tree == null:
		return ""
	for id: String in _skills():
		if skill_rect(id).has_point(at):
			return id
	return ""


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_hover(event.position)
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		var tab := _tab_under(event.position)
		if event.pressed and _page_under(event.position) != -1:
			open_page(_page_under(event.position))
		elif event.pressed and tab != -1:
			open_tab = tab
			queue_redraw()
		elif event.pressed:
			tree.learn(_skill_under(event.position))
		accept_event()


func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT or what == NOTIFICATION_VISIBILITY_CHANGED:
		_hover(Vector2.INF)


func _hover(at: Vector2) -> void:
	var tab := _tab_under(at)
	var skill := _skill_under(at)
	var over := _page_under(at)
	if tab != _hovered_tab or skill != _hovered_skill or over != _hovered_page:
		_hovered_page = over
		_hovered_tab = tab
		_hovered_skill = skill
		queue_redraw()


func _get_tooltip(at: Vector2) -> String:
	var id := _skill_under(at)
	if id == "":
		return ""
	var lines: PackedStringArray = [describe(tree.skills[id]), "Points: %d / %d" % [tree.rank(id), tree.max_rank()]]
	if tree.skills[id].passive:
		lines.insert(1, "Passive: always works once learned")
	lines.append_array(tree.missing(id))
	lines.append_array(tree.numbers(id))
	if tree.can_learn(id):
		lines.append("Click to add a point")
	return "\n".join(lines)


static func describe(skill: Dictionary) -> String:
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
	if tree == null:
		return
	var area := tree_rect()
	draw_rect(area, _look("back", TREE_COLOR))
	for i: int in 2:
		_draw_page_tab(i)
	if page == 0:
		for i: int in tree.tabs.size():
			_draw_tab(i)
		_draw_tree_edge(area)
		draw_string(get_theme_default_font(), Vector2(0, PAGE_HEIGHT + 17), tree.tabs[open_tab].name,
				HORIZONTAL_ALIGNMENT_CENTER, area.size.x, TITLE_FONT_SIZE, TITLE_COLOR)
	else:
		draw_rect(area, _look("edge", EDGE_COLOR), false, 1.0)
		if _skills().is_empty():
			_draw_note(area, "Reach level %d and speak to The Lorekeeper in town to choose your subclass." % tree.subclass_level()
					if tree.subclass == "" else "The skills of this subclass come later.")
	var points := tree.unspent_points()
	draw_string(get_theme_default_font(), Vector2(tree.columns * CELL, PAGE_HEIGHT + 17), "Points: %d" % points,
			HORIZONTAL_ALIGNMENT_CENTER, TAB_WIDTH, TAB_FONT_SIZE, POINTS_COLOR if points > 0 else _look("quiet", QUIET_COLOR))
	var skills := _skills()
	for id: String in skills:
		for before: String in skills[id].get("after", []):
			var color := _look("edge", PATH_COLOR)
			_draw_path(path(before, id), color if tree.rank(before) > 0 else color.darkened(0.45))
	for id: String in skills:
		_draw_skill(id)


func _draw_page_tab(index: int) -> void:
	var rect := page_rect(index)
	var is_open := index == page
	draw_rect(rect, _look("back", TREE_COLOR) if is_open else TAB_COLOR)
	if index == _hovered_page and not is_open:
		draw_rect(rect, HOVER_COLOR)
	draw_rect(rect, _look("edge", EDGE_COLOR).darkened(0.0 if is_open else 0.4), false, 1.0)
	var title := _class_name
	if index == 1:
		title = NO_SUBCLASS if tree.subclass == "" else str(tree.subclass_page.name)
	draw_string(get_theme_default_font(), rect.position + Vector2(0, 20), title, HORIZONTAL_ALIGNMENT_CENTER, rect.size.x,
			TITLE_FONT_SIZE - 1, _look("title", TITLE_COLOR) if is_open else _look("quiet", QUIET_COLOR))


## A few words in the middle of a page without skills.
func _draw_note(area: Rect2, words: String) -> void:
	draw_multiline_string(get_theme_default_font(), area.position + Vector2(30.0, area.size.y * 0.4), words,
			HORIZONTAL_ALIGNMENT_CENTER, area.size.x - 60.0, TAB_FONT_SIZE + 1, -1, _look("quiet", QUIET_COLOR))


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
	text.add_string(tree.tabs[index].name, get_theme_default_font(), TAB_FONT_SIZE)
	text.draw(get_canvas_item(), rect.position + Vector2(5.0, (rect.size.y - text.get_size().y) / 2.0),
			TITLE_COLOR if is_open else QUIET_COLOR)


## The edge is left open beside the open tab, so the two look like one piece.
func _draw_tree_edge(area: Rect2) -> void:
	var tab := tab_rect(open_tab)
	var corner := Vector2(area.end.x, area.position.y)
	draw_polyline([tab.position, corner, area.position, Vector2(area.position.x, area.end.y), area.end,
			Vector2(area.end.x, tab.end.y)], EDGE_COLOR, 1.0)


## Skills that can't be learned yet are dark. The number is how many points are in a skill, and is golden
## when another can be added.
func _draw_skill(id: String) -> void:
	var rect := skill_rect(id)
	var points := tree.rank(id)
	var open := tree.can_learn(id)
	SkillIcon.draw(self, rect, tree.skills[id], id == _hovered_skill)
	if points == 0 and not open:
		draw_rect(rect, Color(0, 0, 0, 0.5))
		return
	var box := Rect2(rect.end - Vector2(20, 17), Vector2(22, 19))
	draw_rect(box, Color(0.042, 0.043, 0.048))
	draw_rect(box, POINTS_COLOR if open else _look("edge", EDGE_COLOR), false, 1.0)
	draw_string(get_theme_default_font(), box.position + Vector2(0, 14.5), str(points),
			HORIZONTAL_ALIGNMENT_CENTER, box.size.x, 14, POINTS_COLOR if open else _look("title", TITLE_COLOR))


## An arrow down from one skill to the next, turning just above the lower one.
## The line from one skill of the open tab down to another, which ends at the arrow's tip. It keeps clear of the
## skills in between: it goes down below the first skill, or else above the second, or else between two columns.
func path(before: String, id: String) -> PackedVector2Array:
	var from: Array = _skills()[before].at
	var to: Array = _skills()[id].at
	var start := Vector2(skill_rect(before).get_center().x, skill_rect(before).end.y)
	var end := Vector2(skill_rect(id).get_center().x, skill_rect(id).position.y - 1.0)
	var low := end.y - (CELL - ICON) * 0.62
	var high: float = low - (to[1] - from[1] - 1) * CELL
	if _is_clear(from[0], from[1], to[1]):
		return [start, end] if from[0] == to[0] else [start, Vector2(start.x, low), Vector2(end.x, low), end]
	if from[0] != to[0] and _is_clear(to[0], from[1], to[1]):
		return [start, Vector2(start.x, high), Vector2(end.x, high), end]
	var side := 1.0 if to[0] > from[0] or from[0] == 0 else -1.0
	var lane := start.x + side * _cell().x / 2.0
	return [start, Vector2(start.x, high), Vector2(lane, high), Vector2(lane, low), Vector2(end.x, low), end]


## Whether no skill of the open tab is in a column between two rows.
func _is_clear(column: int, above: int, below: int) -> bool:
	return not _skills().values().any(
			func(skill: Dictionary) -> bool: return skill.at[0] == column and skill.at[1] > above and skill.at[1] < below)


func _draw_path(points: PackedVector2Array, color: Color) -> void:
	var end := points[-1]
	points[-1] = end + Vector2(0, -6)
	draw_polyline(points, Color.BLACK, 6.0)
	draw_colored_polygon([end + Vector2(-8, -10), end + Vector2(8, -10), end + Vector2(0, 1)], Color.BLACK)
	draw_polyline(points, color, 3.0)
	draw_colored_polygon([end + Vector2(-5.5, -8.5), end + Vector2(5.5, -8.5), end + Vector2(0, -1)], color)


func _make_custom_tooltip(for_text: String) -> Object:
	return SkillTooltip.new(for_text)
