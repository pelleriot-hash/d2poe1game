class_name FlaskBar
extends Control
## The worn flasks on the bottom bar. A flask is as full as its charges. A key or a click drinks from it.

const SLOT := Vector2(34, 48)
const STEP := 41.5
const LIT_SECONDS := 0.15
const SPACE_COLOR := Color(0.03, 0.028, 0.026, 0.9)
const EDGE_COLOR := Color(0.42, 0.37, 0.29)
const LIT_COLOR := Color(0.95, 0.78, 0.42)
const EMPTY_TINT := Color(0.26, 0.26, 0.28)
## For a flask with too few charges for a drink.
const TOO_LOW_TINT := Color(0.62, 0.62, 0.62)

var flasks: Flasks
var inventory: Inventory
var _lit := {}
var _hovered := ""
var _pointed := {}
## What was drawn last, to draw again only when something changed.
var _drawn: Array = []
## Pictures without the empty space around the flask, so that each fills its slot and its level is right.
var _pictures: Dictionary[String, AtlasTexture] = {}


func setup(new_flasks: Flasks, new_inventory: Inventory) -> void:
	flasks = new_flasks
	inventory = new_inventory
	Settings.keys_changed.connect(queue_redraw)
	queue_redraw()


func slot_rect(slot: String) -> Rect2:
	return Rect2(Vector2(flasks.slots().find(slot) * STEP, 0), SLOT)


func drink(slot: String) -> void:
	if flasks.drink(slot):
		Sounds.play("potion")
		_lit[slot] = LIT_SECONDS


func _unhandled_input(event: InputEvent) -> void:
	if flasks == null:
		return
	for slot: String in flasks.slots():
		if InputMap.has_action(slot) and event.is_action_pressed(slot):
			drink(slot)
			get_viewport().set_input_as_handled()


func _process(delta: float) -> void:
	if flasks == null:
		return
	for slot: String in _lit.keys():
		_lit[slot] -= delta
		if _lit[slot] <= 0.0:
			_lit.erase(slot)
	var now: Array = [_hovered, _lit.keys()]
	for slot: String in flasks.slots():
		var item := flasks.at(slot)
		now.append([item.get("id"), item.get("rarity"), snappedf(item.get("charges", 0.0), 0.1), flasks.is_working(item)])
	if now != _drawn:
		_drawn = now
		queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_hovered = _slot_under(event.position)
	elif event is InputEventMouseButton:
		var slot := _slot_under(event.position)
		if event.button_index == MOUSE_BUTTON_LEFT and event.pressed and slot != "":
			drink(slot)
		accept_event()


func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT:
		_hovered = ""


func _slot_under(at: Vector2) -> String:
	if flasks != null:
		for slot: String in flasks.slots():
			if slot_rect(slot).has_point(at):
				return slot
	return ""


func _get_tooltip(at: Vector2) -> String:
	var slot := _slot_under(at)
	_pointed = {} if slot == "" else flasks.at(slot)
	if slot == "":
		return ""
	return "Empty flask slot (%s)" % Settings.key_name(slot) if _pointed.is_empty() else inventory.describe(_pointed)


func _make_custom_tooltip(text: String) -> Object:
	return null if _pointed.is_empty() else ItemTooltip.of(inventory, _pointed, text)


func _draw() -> void:
	if flasks == null:
		return
	for slot: String in flasks.slots():
		_draw_slot(slot, slot_rect(slot))


func _picture(path: String) -> AtlasTexture:
	if not _pictures.has(path):
		var picture := AtlasTexture.new()
		picture.atlas = load(path)
		picture.region = picture.atlas.get_image().get_used_rect()
		_pictures[path] = picture
	return _pictures[path]


func _draw_slot(slot: String, rect: Rect2) -> void:
	var item := flasks.at(slot)
	draw_rect(rect, SPACE_COLOR)
	if not item.is_empty():
		if not inventory.modifiers.is_normal(item):
			draw_rect(rect, InventoryView.back_color(inventory, item))
		var about := flasks.numbers(item)
		var charges: float = item.get("charges", 0.0)
		var picture := _picture(inventory.data(item).icon)
		var place := InventoryView.fitted(picture, rect.grow(-3.0))
		draw_texture_rect(picture, place, false, EMPTY_TINT)
		var part := clampf(charges / about.charges, 0.0, 1.0)
		var whole := picture.get_size()
		var tint := Color.WHITE if charges >= about.use else TOO_LOW_TINT
		draw_texture_rect_region(picture, Rect2(place.position + Vector2(0, place.size.y * (1.0 - part)), Vector2(place.size.x, place.size.y * part)),
				Rect2(0, whole.y * (1.0 - part), whole.x, whole.y * part), tint)
	if _lit.has(slot):
		draw_rect(rect, Color(1.0, 0.85, 0.5, 0.3))
	var bright: bool = _hovered == slot or (not item.is_empty() and flasks.is_working(item))
	draw_rect(rect.grow(1.0), Color.BLACK, false, 1.0)
	draw_rect(rect, LIT_COLOR if bright else EDGE_COLOR, false, 1.0)
	SkillBar.draw_key(self, rect, Settings.key_name(slot))
