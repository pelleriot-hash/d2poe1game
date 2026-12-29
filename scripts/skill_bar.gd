class_name SkillBar
extends Control
## The ten slots on the bottom bar. Clicking one asks for the list to choose what is bound there.

signal slot_clicked(slot: String)
## A bound button or key other than the left button went down. `what` is a skill id or "attack".
## Nothing can be done with skills yet, so for them the slot only lights up.
signal used(slot: String, what: String)
## It went up again, even if something else is bound by now.
signal released(slot: String, what: String)

const COLUMNS := 5
const SLOT := 34.0
const STEP := Vector2(40, 36)
## Extra space between the mouse buttons and the keys.
const MOUSE_GAP := 6.0
const LIT_SECONDS := 0.15
const KEY_COLOR := Color(0.95, 0.88, 0.72)
const KEY_FONT_SIZE := 12

var binds: SkillBinds
## The slot whose list is open.
var choosing := "":
	set(slot):
		choosing = slot
		queue_redraw()
var _hovered := ""
var _lit: Dictionary[String, float] = {}
## What each button or key that is down was used for.
var _down: Dictionary[String, String] = {}


func setup(new_binds: SkillBinds) -> void:
	binds = new_binds
	binds.changed.connect(queue_redraw)
	queue_redraw()


func slot_rect(slot: String) -> Rect2:
	var index := SkillBinds.SLOTS.keys().find(slot)
	var place := Vector2(index % COLUMNS, floori(index / float(COLUMNS)))
	return Rect2(place * STEP + Vector2(MOUSE_GAP if place.x > 0 else 0.0, 0), Vector2.ONE * SLOT)


## Uses what is bound to a slot, if there is something.
func press(slot: String) -> void:
	var what := binds.at(slot)
	if what == SkillBinds.EMPTY:
		return
	_down[slot] = what
	_lit[slot] = LIT_SECONDS
	queue_redraw()
	used.emit(slot, what)


func release(slot: String) -> void:
	if _down.has(slot):
		var what := _down[slot]
		_down.erase(slot)
		released.emit(slot, what)


## Releases are caught here, so one above a window is not missed.
func _input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_RIGHT and not event.pressed:
		release("right")
	elif event is InputEventKey and not event.pressed and SkillBinds.KEYS.has(event.keycode):
		release(SkillBinds.KEYS[event.keycode])


func _unhandled_input(event: InputEvent) -> void:
	if binds == null:
		return
	# The left button is not handled here: it walks and talks whatever is bound to it.
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_RIGHT and event.pressed:
		press("right")
	elif event is InputEventKey and event.pressed and not event.echo and SkillBinds.KEYS.has(event.keycode):
		press(SkillBinds.KEYS[event.keycode])


func _process(delta: float) -> void:
	for slot: String in _lit.keys():
		_lit[slot] -= delta
		if _lit[slot] <= 0.0:
			_lit.erase(slot)
			queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_hover(event.position)
	elif event is InputEventMouseButton:
		var slot := _slot_under(event.position)
		if event.button_index == MOUSE_BUTTON_LEFT and event.pressed and slot != "":
			slot_clicked.emit(slot)
		accept_event()


func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT:
		_hover(Vector2.INF)
	elif what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_PAUSED:
		# The key may go up while the game can't see it.
		for slot: String in _down.keys():
			release(slot)


func _hover(at: Vector2) -> void:
	var slot := _slot_under(at)
	if slot != _hovered:
		_hovered = slot
		queue_redraw()


func _slot_under(at: Vector2) -> String:
	for slot: String in SkillBinds.SLOTS:
		if slot_rect(slot).has_point(at):
			return slot
	return ""


func _get_tooltip(at: Vector2) -> String:
	var slot := _slot_under(at)
	if slot == "" or choosing != "":
		return ""
	return "%s: %s\nClick to change" % [SkillBinds.SLOTS[slot], binds.describe(slot)]


func _draw() -> void:
	if binds == null:
		return
	for slot: String in SkillBinds.SLOTS:
		var rect := slot_rect(slot)
		var what := binds.at(slot)
		var lit := slot == _hovered or slot == choosing or _lit.has(slot)
		if what == SkillBinds.MOVE:
			SkillIcon.draw_move(self, rect, lit)
		elif what == SkillBinds.ATTACK:
			SkillIcon.draw_attack(self, rect, lit)
		else:
			SkillIcon.draw(self, rect, binds.skills.get(what, {}), lit)
		if _lit.has(slot):
			draw_rect(rect.grow(-4.0), Color(1.0, 0.85, 0.5, 0.35))
		if slot == "left" or slot == "right":
			_draw_mouse(rect.end - Vector2(12, 15), slot == "left")
		else:
			var at := rect.end - Vector2(14, 3)
			var font := get_theme_default_font()
			draw_string_outline(font, at, SkillBinds.SLOTS[slot], HORIZONTAL_ALIGNMENT_CENTER, 14, KEY_FONT_SIZE, 5, Color.BLACK)
			draw_string(font, at, SkillBinds.SLOTS[slot], HORIZONTAL_ALIGNMENT_CENTER, 14, KEY_FONT_SIZE, KEY_COLOR)


## A small mouse with one button marked.
func _draw_mouse(at: Vector2, left: bool) -> void:
	var body := StyleBoxFlat.new()
	body.bg_color = Color(0.2, 0.18, 0.15)
	body.border_color = KEY_COLOR
	body.set_border_width_all(1)
	body.set_corner_radius_all(5)
	draw_style_box(body, Rect2(at, Vector2(12, 16)))
	var button := StyleBoxFlat.new()
	button.bg_color = KEY_COLOR
	button.corner_radius_top_left = 5 if left else 0
	button.corner_radius_top_right = 0 if left else 5
	draw_style_box(button, Rect2(at + Vector2(0 if left else 6, 0), Vector2(6, 7)))
