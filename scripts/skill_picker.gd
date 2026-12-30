class_name SkillPicker
extends PanelContainer
## The list that opens above the skill bar, to choose what a slot does. Each row is one skill tab.

const ICON := 36.0
const STEP := 40.0
const NAME_WIDTH := 104.0
const HEAD := 46.0
const FONT_SIZE := 15
const TITLE_COLOR := Color(0.88, 0.82, 0.7)
const QUIET_COLOR := Color(0.62, 0.58, 0.5)
## Space between the bar and this list.
const ABOVE := 8.0
## Room for the name in front of a choice that is not a skill.
const BASIC_NAME := 88.0
const LEAST_WIDTH := 360.0

var binds: SkillBinds
var _bar: SkillBar
var _slot := ""
var _tabs: Array = []

@onready var view: Control = $View


func setup(new_binds: SkillBinds, bar: SkillBar) -> void:
	binds = new_binds
	_bar = bar
	view.picker = self
	_list_skills()
	bar.slot_clicked.connect(_on_slot_clicked)
	close()


## Only learned active skills are listed, and only tabs that have some.
func _list_skills() -> void:
	_tabs.clear()
	var most := 0
	for tab: Dictionary in binds.tree.pages():
		var learned: Array = tab.skills.keys().filter(func(id: String) -> bool: return binds.tree.can_bind(id))
		if not learned.is_empty():
			_tabs.append({ "name": tab.name, "skills": learned })
			most = maxi(most, learned.size())
	view.custom_minimum_size = Vector2(maxf(NAME_WIDTH + most * STEP, LEAST_WIDTH), HEAD + maxi(1, _tabs.size()) * STEP)


func close() -> void:
	hide()
	_slot = ""
	_bar.choosing = ""


func _on_slot_clicked(slot: String) -> void:
	if visible and slot == _slot:
		close()
		return
	_slot = slot
	_bar.choosing = slot
	_list_skills()
	reset_size()
	var wanted := _bar.global_position + Vector2(_bar.size.x - size.x, -size.y - ABOVE)
	global_position = wanted.clamp(Vector2.ZERO, (get_viewport_rect().size - size).max(Vector2.ZERO))
	show()
	view.queue_redraw()


## A click anywhere else closes the list.
func _input(event: InputEvent) -> void:
	if visible and event is InputEventMouseButton and event.pressed:
		if not get_global_rect().has_point(event.global_position) and not _bar.get_global_rect().has_point(event.global_position):
			close()


## Everything that can be chosen, with its place: "attack", "move" or "" and the skill ids.
func choices() -> Dictionary[String, Rect2]:
	var found: Dictionary[String, Rect2] = {}
	var x := view.custom_minimum_size.x
	for basic: String in SkillBinds.basics(_slot):
		x -= ICON
		found[basic] = Rect2(x, 0, ICON, ICON)
		x -= BASIC_NAME
	for row: int in _tabs.size():
		var column := 0
		for id: String in _tabs[row].skills:
			found[id] = Rect2(NAME_WIDTH + column * STEP, HEAD + row * STEP, ICON, ICON)
			column += 1
	return found


func choice_under(at: Vector2) -> Variant:
	var all := choices()
	for what: String in all:
		if all[what].has_point(at):
			return what
	return null


func choose(what: String) -> void:
	binds.bind(_slot, what)
	close()


func tooltip(at: Vector2) -> String:
	var what: Variant = choice_under(at)
	if what == null:
		return ""
	if not binds.skills.has(what):
		match what:
			SkillBinds.ATTACK: return "\n".join(["Attack with your weapon"] + Array(binds.tree.attack_numbers()))
			SkillBinds.MOVE: return "Only walk, never attack or use a skill"
		return "Leave this empty"
	return "\n".join([SkillView.describe(binds.skills[what])] + Array(binds.tree.numbers(what)))


func draw_on(on: Control, mouse: Vector2) -> void:
	var font := on.get_theme_default_font()
	on.draw_string(font, Vector2(0, 24), "" if _slot == "" else SkillBar.slot_name(_slot), HORIZONTAL_ALIGNMENT_LEFT, 130, 18, TITLE_COLOR)
	for row: int in _tabs.size():
		on.draw_string(font, Vector2(0, HEAD + row * STEP + ICON / 2.0 + 5.0), _tabs[row].name,
				HORIZONTAL_ALIGNMENT_LEFT, NAME_WIDTH - 8.0, FONT_SIZE, QUIET_COLOR)
	if _tabs.is_empty():
		on.draw_string(font, Vector2(0, HEAD + ICON / 2.0 + 5.0), "Active skills you learn appear here.",
				HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE, QUIET_COLOR)
	var all := choices()
	for basic: String in SkillBinds.basics(_slot):
		on.draw_string(font, Vector2(all[basic].position.x - BASIC_NAME, 23), SkillBinds.choice_name(basic),
				HORIZONTAL_ALIGNMENT_RIGHT, BASIC_NAME - 8.0, FONT_SIZE, QUIET_COLOR)
	for what: String in all:
		var lit := all[what].has_point(mouse)
		if what == SkillBinds.MOVE:
			SkillIcon.draw_move(on, all[what], lit)
		elif what == SkillBinds.ATTACK:
			SkillIcon.draw_attack(on, all[what], lit)
		else:
			SkillIcon.draw(on, all[what], binds.skills.get(what, {}), lit)
		if _slot != "" and what == binds.at(_slot):
			on.draw_rect(all[what].grow(1.0), Color(0.9, 0.7, 0.35), false, 2.0)
