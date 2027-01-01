class_name InventoryView
extends Control
## Draws the equipment, bag and charm inventory, and lets the mouse move items.
## Click to pick up and click again to put down, or drag.

const GAP := 10.0
const DRAG_DISTANCE := 8.0
## The carved box of the character window, around the slots and grids.
const BOX := preload("res://scenes/stone_box.tres")
## Between the spaces of a carved grid.
const CARVED_LINE := Color(0.42, 0.42, 0.43, 0.5)
## How far a box reaches past what it holds.
const BOX_REACH := 3.0
## How far the box around a grid reaches past its spaces. Windows leave this much room.
const GRID_REACH := 4.0
## Inside a plate button that is on, or under the cursor.
const ON_COLOR := Color(0.3, 0.32, 0.37, 0.85)
const LIT_COLOR := Color(0.8, 0.85, 1.0, 0.12)
const VALUE_COLOR := Color(0.95, 0.95, 0.93)
## The pictures in the empty equipment slots.
const EMPTY_SLOT := "res://assets/ui/empty_slots/%s.png"
## Faint, so that an empty slot looks empty.
const EMPTY_TINT := Color(1.0, 1.0, 1.0, 0.35)
const ITEM_COLOR := Color(0.2, 0.22, 0.3, 0.4)
const TITLE_COLOR := Color(0.72, 0.72, 0.7)
const GOLD_COLOR := Color(0.92, 0.77, 0.42)
const YES_COLOR := Color(0.3, 0.7, 0.3, 0.3)
const NO_COLOR := Color(0.8, 0.15, 0.1, 0.3)
const REVEAL_COLOR := Color(0.95, 0.85, 0.5)
const COUNT_COLOR := Color(0.95, 0.92, 0.85)

## An item was dragged and let go outside this window.
signal dropped_outside(at: Vector2)
## A scroll or book was right-clicked that does something in the world, such as "town_portal".
signal use_asked(use: String, item: Dictionary)
## A click on an item in the bag or charm inventory while trading that should sell it.
signal sell_clicked(grid: String, index: int, at_once: bool)

var inventory: Inventory
## The merchant's shop while trading, otherwise null.
var shop: Shop
## Whether a normal click sells, because the Sell button is on.
var selling := false
## The grid that Ctrl and click moves an item to, or "" when there is none.
var quick_to := ""
var _cell := 28.0
var _slots_size := Vector2.ZERO
var _picked_at := Vector2.INF
## The item the cursor is on, for its tooltip.
var _pointed: Dictionary = {}
## Pictures in use. Without this they are thrown away before they reach the screen.
var _pictures: Dictionary[String, Texture2D] = {}
## The same for what sits in sockets.
static var _insert_pictures: Dictionary[String, Texture2D] = {}


func setup(new_inventory: Inventory) -> void:
	inventory = new_inventory
	inventory.changed.connect(queue_redraw)
	inventory.reading_changed.connect(queue_redraw)
	visibility_changed.connect(func() -> void: inventory.read({}))
	inventory.stats.progressed.connect(queue_redraw)
	_cell = inventory.rules.cell_pixels
	for id: String in inventory.rules.slots:
		_slots_size = _slots_size.max(_slot_place(id).end)
	var bag := Vector2(inventory.size("bag")) * _cell
	var charms := Vector2(inventory.size("charms")) * _cell
	custom_minimum_size = Vector2(maxf(maxf(_slots_size.x, bag.x), charms.x), _slots_size.y + GAP + bag.y + GAP + charms.y).max(Pane.SIZE)
	queue_redraw()


## The grids this window shows.
func shown_grids() -> Array[String]:
	return ["bag", "charms"]


## The equipment slots this window shows.
func shown_slots() -> Array:
	return inventory.rules.slots.keys()


func slot_rect(id: String) -> Rect2:
	var place := _slot_place(id)
	place.position.x += (size.x - _slots_size.x) / 2.0
	return place


func grid_rect(grid: String) -> Rect2:
	var area := Vector2(inventory.size(grid)) * _cell
	var top := _slots_size.y + GAP
	if grid == "charms":
		top += inventory.size("bag").y * _cell + GAP
	return Rect2(Vector2((size.x - area.x) / 2.0, top), area)


func _slot_place(id: String) -> Rect2:
	var slot: Dictionary = inventory.rules.slots[id]
	return Rect2(Vector2(slot.at[0], slot.at[1]) * _cell, Vector2(slot.size[0], slot.size[1]) * _cell)


func _process(_delta: float) -> void:
	if inventory != null and is_visible_in_tree() and not (inventory.held.is_empty() and inventory.reading.is_empty() and not _any_glows()):
		queue_redraw()


## Whether something on show has a light that changes.
func _any_glows() -> bool:
	var shown: Array[Dictionary] = []
	for id: String in shown_slots():
		if inventory.equipped.has(id):
			shown.append(inventory.equipped[id])
	for grid: String in shown_grids():
		for entry: Dictionary in inventory.grids[grid]:
			shown.append(entry.item)
	return shown.any(func(item: Dictionary) -> bool: return not inventory.modifiers.effect_of(item).is_empty())


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_RIGHT and event.pressed:
		_use(event.position)
		accept_event()
	if not event is InputEventMouseButton or event.button_index != MOUSE_BUTTON_LEFT:
		return
	if event.pressed:
		if not inventory.reading.is_empty():
			inventory.identify(_item_under(event.position))
			accept_event()
			return
		if shop != null and inventory.held.is_empty() and (selling or event.is_command_or_control_pressed()):
			var grid := _grid_under(event.position)
			var index := inventory.item_at(grid, _space_under(grid, event.position)) if grid != "" else Inventory.EMPTY
			if index != Inventory.EMPTY:
				sell_clicked.emit(grid, index, event.is_command_or_control_pressed())
			accept_event()
			return
		if quick_to != "" and inventory.held.is_empty() and event.is_command_or_control_pressed():
			var grid := _grid_under(event.position)
			var index := inventory.item_at(grid, _space_under(grid, event.position)) if grid != "" else Inventory.EMPTY
			if index != Inventory.EMPTY:
				inventory.move(grid, index, quick_to)
			accept_event()
			return
		var was_empty := inventory.held.is_empty()
		_click(event.position)
		_picked_at = event.position if was_empty and not inventory.held.is_empty() else Vector2.INF
	elif _picked_at.is_finite() and event.position.distance_to(_picked_at) > DRAG_DISTANCE:
		if Rect2(Vector2.ZERO, size).has_point(event.position):
			_click(event.position)
		else:
			dropped_outside.emit(global_position + event.position)
		_picked_at = Vector2.INF
	accept_event()


## Reads the scroll or book at a point. Another right-click stops reading.
func _use(at: Vector2) -> void:
	var item := _item_under(at)
	var use: String = inventory.data(item).get("use", "") if not item.is_empty() else ""
	if not inventory.reading.is_empty() or use == "" or not inventory.held.is_empty() or inventory.count(item) == 0:
		inventory.read({})
	elif use == "identify":
		inventory.read(item)
	else:
		use_asked.emit(use, item)


func _item_under(at: Vector2) -> Dictionary:
	var slot := _slot_under(at)
	var grid := _grid_under(at)
	if slot != "":
		return inventory.equipped.get(slot, {})
	var index := inventory.item_at(grid, _space_under(grid, at)) if grid != "" else Inventory.EMPTY
	return inventory.grids[grid][index].item if index != Inventory.EMPTY else {}


## An item was dragged here from another window and let go.
func drop(at: Vector2) -> void:
	_click(at - global_position)


func _click(at: Vector2) -> void:
	var slot := _slot_under(at)
	var grid := _grid_under(at)
	if slot != "":
		inventory.click_slot(slot)
	elif grid != "":
		inventory.click_grid(grid, _space_under(grid, at))


func _slot_under(at: Vector2) -> String:
	for id: String in shown_slots():
		if slot_rect(id).has_point(at):
			return id
	return ""


func _grid_under(at: Vector2) -> String:
	for grid: String in shown_grids():
		if grid_rect(grid).has_point(at):
			return grid
	return ""


## The space under the cursor. While holding an item it is the item's top left
## space, with the item centred on the cursor and kept inside the grid.
func _space_under(grid: String, at: Vector2) -> Vector2i:
	var spaces := (at - grid_rect(grid).position) / _cell
	if inventory.held.is_empty():
		return Vector2i(spaces)
	var item := inventory.item_size(inventory.held)
	return Vector2i((spaces - item / 2.0).round()).clamp(Vector2i.ZERO, (inventory.size(grid) - item).max(Vector2i.ZERO))


func _get_tooltip(at: Vector2) -> String:
	_pointed = {}
	if not inventory.held.is_empty():
		return ""
	var slot := _slot_under(at)
	if slot != "":
		return _describe(inventory.equipped[slot]) if inventory.equipped.has(slot) else str(inventory.rules.slots[slot].name)
	var grid := _grid_under(at)
	if grid == "":
		return ""
	var index := inventory.item_at(grid, _space_under(grid, at))
	if index != Inventory.EMPTY:
		return _describe(inventory.grids[grid][index].item)
	return "Charms" if grid == "charms" else ""


func _describe(item: Dictionary) -> String:
	_pointed = item
	var text := inventory.describe(item)
	if shop != null:
		text += "\n" + shop.offer(item)
	return text


func _make_custom_tooltip(text: String) -> Object:
	return null if _pointed.is_empty() else ItemTooltip.of(inventory, _pointed, text)


## The colour behind an item. Better than normal ones have that of their rarity.
static func back_color(inventory_: Inventory, item: Dictionary) -> Color:
	return ITEM_COLOR if inventory_.modifiers.is_normal(item) and inventory_.modifiers.manifestation(item) == "" else Color(inventory_.color(item), 0.2)


func _draw() -> void:
	if inventory == null:
		return
	for id: String in shown_slots():
		_draw_slot(id)
	for grid: String in shown_grids():
		_draw_grid(grid)
	_draw_plates()
	if not inventory.held.is_empty():
		_draw_target(get_local_mouse_position())
		var area := Vector2(inventory.item_size(inventory.held)) * _cell
		_draw_icon(inventory.held, Rect2(get_local_mouse_position() - area / 2.0, area))
	if not inventory.reading.is_empty():
		var mouse := get_local_mouse_position()
		_draw_fitted(inventory.data(inventory.reading).icon, Rect2(mouse + Vector2(10, 8), Vector2.ONE * _cell), Color.WHITE)


## The carved box around a grid. It reaches GRID_REACH past the spaces.
static func draw_grid_box(view: Control, rect: Rect2) -> void:
	view.draw_style_box(BOX, rect.grow(GRID_REACH))


## The lines between the spaces of a grid.
static func draw_grid_lines(view: Control, rect: Rect2, spaces: Vector2i, cell: float) -> void:
	for x: int in range(1, spaces.x):
		view.draw_line(rect.position + Vector2(x * cell, 0), Vector2(rect.position.x + x * cell, rect.end.y), CARVED_LINE)
	for y: int in range(1, spaces.y):
		view.draw_line(rect.position + Vector2(0, y * cell), Vector2(rect.end.x, rect.position.y + y * cell), CARVED_LINE)


## Words on a carved plate. They shrink when they are too long for it.
static func draw_plate(view: Control, rect: Rect2, text: String, color: Color, letters := 13) -> void:
	view.draw_style_box(BOX, rect)
	var font := view.get_theme_default_font()
	while letters > 9 and font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, letters).x > rect.size.x - 8.0:
		letters -= 1
	view.draw_string(font, Vector2(rect.position.x, rect.get_center().y + letters * 0.36), text,
			HORIZONTAL_ALIGNMENT_CENTER, rect.size.x, letters, color)


## A plate that can be clicked: it lights up under the cursor and while it is on,
## and is faded when it would do nothing.
static func draw_plate_button(view: Control, rect: Rect2, text: String, mouse: Vector2, is_on := false,
		usable := true, color := Color.TRANSPARENT, letters := 13) -> void:
	var words := color if color.a > 0.0 else (VALUE_COLOR if is_on else TITLE_COLOR)
	draw_plate(view, rect, "", words)
	if is_on:
		view.draw_rect(rect.grow(-4.0), ON_COLOR)
	elif usable and rect.has_point(mouse):
		view.draw_rect(rect.grow(-4.0), LIT_COLOR)
	var font := view.get_theme_default_font()
	while letters > 9 and font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, letters).x > rect.size.x - 8.0:
		letters -= 1
	view.draw_string(font, Vector2(rect.position.x, rect.get_center().y + letters * 0.36), text,
			HORIZONTAL_ALIGNMENT_CENTER, rect.size.x, letters, words if usable else words.darkened(0.55))


## The name of the charm inventory and the gold, each on a plate beside the charms.
func _draw_plates() -> void:
	var charms := grid_rect("charms")
	var plate := Vector2(minf(charms.position.x - GAP * 3.0, 116.0), 32.0)
	for side: int in 2:
		var x := charms.position.x - GAP * 1.5 - plate.x if side == 0 else charms.end.x + GAP * 1.5
		var rect := Rect2(Vector2(x, charms.get_center().y - plate.y / 2.0), plate)
		draw_plate(self, rect, "Charms" if side == 0 else "Gold: %d" % inventory.gold, TITLE_COLOR if side == 0 else GOLD_COLOR)


func _draw_slot(id: String) -> void:
	var rect := slot_rect(id)
	draw_style_box(BOX, rect.grow(BOX_REACH))
	if inventory.equipped.has(id):
		draw_rect(rect, back_color(inventory, inventory.equipped[id]))
		_draw_icon(inventory.equipped[id], rect.grow(-2.0))
	else:
		var two_handed := inventory.two_handed_slot()
		if inventory.rules.slots[id].accepts == "shield" and two_handed != "":
			# Both hands are on the weapon, so it shows faintly here too.
			_draw_icon(inventory.equipped[two_handed], rect.grow(-2.0), Color(1, 1, 1, 0.3))
		else:
			var picture := EMPTY_SLOT % inventory.rules.slots[id].accepts
			if ResourceLoader.exists(picture):
				_draw_fitted(picture, rect.grow(-2.0), EMPTY_TINT)


func _draw_grid(grid: String) -> void:
	var rect := grid_rect(grid)
	draw_grid_box(self, rect)
	for entry: Dictionary in inventory.grids[grid]:
		# Red when the character can't use it yet.
		var back := back_color(inventory, entry.item) if inventory.meets_requirements(entry.item) else NO_COLOR
		draw_rect(_spaces_rect(grid, entry.at, entry.item), back)
	draw_grid_lines(self, rect, inventory.size(grid), _cell)
	for entry: Dictionary in inventory.grids[grid]:
		_draw_icon(entry.item, _spaces_rect(grid, entry.at, entry.item))
		if not inventory.reading.is_empty() and inventory.modifiers.is_unidentified(entry.item):
			draw_rect(_spaces_rect(grid, entry.at, entry.item).grow(-1.0), REVEAL_COLOR, false, 2.0)


## Shows where the held item would go, green if it can and red if it can't.
func _draw_target(mouse: Vector2) -> void:
	var held := inventory.held
	var slot := _slot_under(mouse)
	var grid := _grid_under(mouse)
	if slot != "":
		var fits := inventory.can_wear(slot, held) or (inventory.equipped.has(slot) and inventory.can_socket(inventory.equipped[slot], held))
		draw_rect(slot_rect(slot), YES_COLOR if fits else NO_COLOR)
	elif grid != "":
		var at := _space_under(grid, mouse)
		var target := _spaces_rect(grid, at, held).intersection(grid_rect(grid))
		draw_rect(target, NO_COLOR if inventory.placing(held, grid, at) == Inventory.REFUSED else YES_COLOR)


func _spaces_rect(grid: String, at: Vector2i, item: Dictionary) -> Rect2:
	return Rect2(grid_rect(grid).position + Vector2(at) * _cell, Vector2(inventory.item_size(item)) * _cell)


func _draw_icon(item: Dictionary, rect: Rect2, tint := Color.WHITE) -> void:
	var effect := inventory.modifiers.effect_of(item)
	var path: String = inventory.data(item).icon
	var drawn := Rect2()
	if not effect.is_empty():
		var picture: Texture2D = _pictures.get_or_add(path, load(path))
		drawn = fitted(picture, rect)
		ItemGlow.draw_behind(self, path, drawn, effect)
	_draw_fitted(path, rect, tint)
	if not effect.is_empty():
		ItemGlow.draw_over(self, path, drawn, effect)
	draw_count(self, inventory, item, rect)
	draw_sockets(self, inventory, item, rect)


## The sockets of an item over its picture, one above the other, each showing what is in it.
static func draw_sockets(view: Control, inventory_: Inventory, item: Dictionary, rect: Rect2) -> void:
	var count := int(item.get("sockets", 0))
	if count == 0:
		return
	var columns := 2 if count > 3 and rect.size.x >= 40.0 else 1
	var rows := ceili(count / float(columns))
	var size := minf(minf(rect.size.x / columns, rect.size.y / rows), 30.0)
	var top_left := rect.get_center() - Vector2(columns, rows) * size / 2.0
	var inserts: Array = item.get("inserts", [])
	for i: int in count:
		var middle := top_left + (Vector2(i % columns, i / columns) + Vector2.ONE * 0.5) * size
		if i < inserts.size():
			var path: String = inventory_.data({ "id": inserts[i] }).icon
			var picture: Texture2D = _insert_pictures.get_or_add(path, load(path))
			view.draw_texture_rect(picture, Rect2(middle - Vector2.ONE * size * 0.47, Vector2.ONE * size * 0.94), false)
		else:
			view.draw_circle(middle, size * 0.3, Color(0.02, 0.02, 0.02, 0.8), true, -1.0, true)
			view.draw_arc(middle, size * 0.3, 0.0, TAU, 24, Color(0.52, 0.52, 0.53, 0.9), 1.2, true)


## As large as fits in the rect without stretching.
func _draw_fitted(path: String, rect: Rect2, tint: Color) -> void:
	var picture: Texture2D = _pictures.get_or_add(path, load(path))
	draw_texture_rect(picture, fitted(picture, rect), false, tint)


## How many scrolls there are, in the corner of a stack or book.
static func draw_count(view: Control, inventory_: Inventory, item: Dictionary, rect: Rect2) -> void:
	if not inventory_.data(item).has("use") or (inventory_.count(item) == 1 and not item.has("count")):
		return
	var text := str(inventory_.count(item))
	var at := Vector2(rect.position.x, rect.end.y - 3.0)
	view.draw_string_outline(view.get_theme_default_font(), at, text, HORIZONTAL_ALIGNMENT_RIGHT, rect.size.x - 3.0, 12, 5, Color.BLACK)
	view.draw_string(view.get_theme_default_font(), at, text, HORIZONTAL_ALIGNMENT_RIGHT, rect.size.x - 3.0, 12, COUNT_COLOR)


static func fitted(picture: Texture2D, rect: Rect2) -> Rect2:
	var whole := picture.get_size()
	var drawn := whole * minf(rect.size.x / whole.x, rect.size.y / whole.y)
	return Rect2(rect.get_center() - drawn / 2.0, drawn)
