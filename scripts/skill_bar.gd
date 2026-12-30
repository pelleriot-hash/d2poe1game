class_name SkillBar
extends Control
## The ten slots on the bottom bar. Clicking one asks for the list to choose what is bound there.

signal slot_clicked(slot: String)
## A bound button or key other than the left button went down. `what` is a skill id or "attack".
## Most skills do nothing yet, so for them the slot only lights up.
signal used(slot: String, what: String)
## It went up again, even if something else is bound by now.
signal released(slot: String, what: String)

const COLUMNS := 5
const SLOT := 34.0
const STEP := Vector2(40, 36)
## Extra space between the mouse buttons and the keys.
const MOUSE_GAP := 6.0
const LIT_SECONDS := 0.15
const KEY_COLOR := Color(0.87, 0.87, 0.85)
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
	Settings.keys_changed.connect(queue_redraw)
	queue_redraw()


func slot_rect(slot: String) -> Rect2:
	var index := SkillBinds.SLOTS.find(slot)
	var place := Vector2(index % COLUMNS, floori(index / float(COLUMNS)))
	return Rect2(place * STEP + Vector2(MOUSE_GAP if place.x > 0 else 0.0, 0), Vector2.ONE * SLOT)


## What the player calls a slot: its mouse button or its present key.
static func slot_name(slot: String) -> String:
	return SkillBinds.MOUSE_SLOTS[slot] if SkillBinds.MOUSE_SLOTS.has(slot) else Settings.key_name("skill_" + slot)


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
	for slot: String in SkillBinds.SLOTS:
		if not SkillBinds.MOUSE_SLOTS.has(slot) and event.is_action_released("skill_" + slot):
			release(slot)


func _unhandled_input(event: InputEvent) -> void:
	if binds == null:
		return
	# The left button is not handled here: it walks and talks whatever is bound to it.
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_RIGHT and event.pressed:
		press("right")
	for slot: String in SkillBinds.SLOTS:
		if not SkillBinds.MOUSE_SLOTS.has(slot) and event.is_action_pressed("skill_" + slot):
			press(slot)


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
	var lines: PackedStringArray = ["%s: %s" % [slot_name(slot), binds.describe(slot)]]
	var what := binds.at(slot)
	if what == SkillBinds.ATTACK:
		lines.append_array(binds.tree.attack_numbers())
	elif binds.skills.has(what):
		lines.append_array(binds.tree.numbers(what))
	lines.append("Click to change")
	return "\n".join(lines)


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
			draw_rect(rect.grow(-4.0), Color(0.8, 0.85, 1.0, 0.35))
		if SkillBinds.MOUSE_SLOTS.has(slot):
			_draw_mouse(rect.end - Vector2(12, 15), slot == "left")
		else:
			draw_key(self, rect, slot_name(slot))


## The key in the corner. Long names get smaller, and names of two words become initials.
static func draw_key(on: Control, rect: Rect2, key: String) -> void:
	var font := on.get_theme_default_font()
	var text := SkillIcon.initials(key) if key.contains(" ") else key
	var letters := KEY_FONT_SIZE
	while letters > 7 and font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, letters).x > SLOT - 2.0:
		letters -= 1
	var at := Vector2(rect.end.x - maxf(font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, letters).x, 9.0) - 1.0, rect.end.y - 3.0)
	on.draw_string_outline(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, letters, 5, Color.BLACK)
	on.draw_string(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, letters, KEY_COLOR)


## A small mouse with one button marked.
func _draw_mouse(at: Vector2, left: bool) -> void:
	var body := StyleBoxFlat.new()
	body.bg_color = Color(0.17, 0.17, 0.18)
	body.border_color = KEY_COLOR
	body.set_border_width_all(1)
	body.set_corner_radius_all(5)
	draw_style_box(body, Rect2(at, Vector2(12, 16)))
	var button := StyleBoxFlat.new()
	button.bg_color = KEY_COLOR
	button.corner_radius_top_left = 5 if left else 0
	button.corner_radius_top_right = 0 if left else 5
	draw_style_box(button, Rect2(at + Vector2(0 if left else 6, 0), Vector2(6, 7)))


func _make_custom_tooltip(for_text: String) -> Object:
	return SkillTooltip.new(for_text)
