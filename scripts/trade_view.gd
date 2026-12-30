class_name TradeView
extends Control
## The merchant's half of the trade window: tabs with goods, and the Buy, Sell and Close buttons.

signal close_pressed
## Something should only happen after a yes.
signal question(text: String, on_yes: Callable)

enum Mode { NONE, BUY, SELL }

const TITLE_HEIGHT := 28.0
const TAB_HEIGHT := 28.0
const TAB_GAP := 4.0
const MESSAGE_HEIGHT := 34.0
const BUTTON_HEIGHT := 34.0
const BUTTONS: Array[String] = ["Buy", "Sell", "Close"]
const HINTS: Array[String] = [
	"Then click goods to buy them.\nRight-clicking goods buys them at once.",
	"Then click your own items to sell them.\nCtrl and click sells at once.\nYou can also drop an item on the merchant's goods.",
	"Stop trading.",
]
const BUY_CURSOR := preload("res://assets/ui/cursor_buy.png")
const SELL_CURSOR := preload("res://assets/ui/cursor_sell.png")
const PRESSED_COLOR := Color(0.36, 0.24, 0.12, 0.85)

var shop: Shop
var open_tab := 0
var mode := Mode.NONE
var message := ""
var _title := ""
## The goods the cursor is on, for their tooltip.
var _pointed: Dictionary = {}
var _cell := 28.0
## Pictures in use. Without this they are thrown away before they reach the screen.
var _pictures: Dictionary[String, Texture2D] = {}


func open(merchant: String, new_shop: Shop) -> void:
	if shop != null:
		shop.changed.disconnect(queue_redraw)
	shop = new_shop
	shop.changed.connect(queue_redraw)
	_title = merchant
	_cell = shop.inventory.rules.cell_pixels
	message = ""
	# Starts on the first tab with something on it.
	open_tab = 0
	for i: int in range(shop.tabs.size() - 1, -1, -1):
		if not shop.tabs[i].is_empty():
			open_tab = i
	set_mode(Mode.NONE)
	custom_minimum_size = Vector2(grid_rect().size.x, TITLE_HEIGHT + TAB_HEIGHT + grid_rect().size.y + MESSAGE_HEIGHT + BUTTON_HEIGHT)


func set_mode(new_mode: Mode) -> void:
	mode = new_mode
	var cursors: Array = [null, BUY_CURSOR, SELL_CURSOR]
	Input.set_custom_mouse_cursor(cursors[mode])
	queue_redraw()


func say(text: String) -> void:
	message = text
	queue_redraw()


func grid_rect() -> Rect2:
	return Rect2(Vector2(0, TITLE_HEIGHT + TAB_HEIGHT), Vector2(shop.size()) * _cell)


func tab_rect(index: int) -> Rect2:
	var width := (grid_rect().size.x + TAB_GAP) / shop.tabs.size()
	return Rect2(index * width, TITLE_HEIGHT, width - TAB_GAP, TAB_HEIGHT)


func button_rect(index: int) -> Rect2:
	var width := (grid_rect().size.x + TAB_GAP) / BUTTONS.size()
	return Rect2(index * width, grid_rect().end.y + MESSAGE_HEIGHT, width - TAB_GAP, BUTTON_HEIGHT)


func goods_rect(entry: Dictionary) -> Rect2:
	return Rect2(grid_rect().position + Vector2(entry.at) * _cell, Vector2(shop.inventory.item_size(entry.item)) * _cell)


func _goods_under(at: Vector2) -> int:
	if not grid_rect().has_point(at):
		return Inventory.EMPTY
	return shop.item_at(open_tab, Vector2i((at - grid_rect().position) / _cell))


func _button_under(at: Vector2) -> int:
	for i: int in BUTTONS.size():
		if button_rect(i).has_point(at):
			return i
	return -1


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		queue_redraw()
	if not event is InputEventMouseButton:
		return
	accept_event()
	if not event.pressed:
		return
	if event.button_index == MOUSE_BUTTON_LEFT:
		_click(event.position)
	elif event.button_index == MOUSE_BUTTON_RIGHT and shop.inventory.held.is_empty():
		var index := _goods_under(event.position)
		if index != Inventory.EMPTY:
			say(shop.buy(open_tab, index))


func _click(at: Vector2) -> void:
	say("")
	for i: int in shop.tabs.size():
		if tab_rect(i).has_point(at):
			open_tab = i
	match _button_under(at):
		0: set_mode(Mode.NONE if mode == Mode.BUY else Mode.BUY)
		1: set_mode(Mode.NONE if mode == Mode.SELL else Mode.SELL)
		2: close_pressed.emit()
	if grid_rect().has_point(at) and not shop.inventory.held.is_empty():
		sell_held()
	elif _goods_under(at) != Inventory.EMPTY and mode != Mode.SELL:
		_ask_to_buy(_goods_under(at))


## Sells what is on the cursor and shows the tab it went to.
func sell_held() -> void:
	var item := shop.inventory.held
	say(shop.sell_held())
	if message == "":
		_show_tab_of(item)


## Sells an item from the character's bag or charm inventory, after a question or at once.
func sell(grid: String, index: int, at_once: bool) -> void:
	var item: Dictionary = shop.inventory.grids[grid][index].item
	say(shop.selling_problem(item))
	if message != "":
		return
	var finish := func() -> void:
		say(shop.sell(grid, index))
		_show_tab_of(item)
	if at_once:
		finish.call()
	else:
		question.emit("Sell %s for %d gold?" % [shop.inventory.title(item), shop.sell_price(item)], finish)


func _ask_to_buy(index: int) -> void:
	var item: Dictionary = shop.tabs[open_tab][index].item
	say(shop.buying_problem(item))
	if message == "":
		question.emit("Buy %s for %d gold?" % [shop.inventory.title(item), shop.price(item)],
				func() -> void: say(shop.buy(open_tab, index)))


func _show_tab_of(item: Dictionary) -> void:
	var tab := Shop.tab_of(shop.rules, shop.inventory.data(item).type)
	if tab != -1:
		open_tab = tab
	queue_redraw()


func _get_tooltip(at: Vector2) -> String:
	_pointed = {}
	if shop == null or not shop.inventory.held.is_empty():
		return ""
	var button := _button_under(at)
	if button != -1:
		return HINTS[button]
	var index := _goods_under(at)
	if index == Inventory.EMPTY:
		return ""
	var item: Dictionary = shop.tabs[open_tab][index].item
	_pointed = item
	return "%s\nCost: %d gold" % [shop.inventory.describe(item), shop.price(item)]


func _make_custom_tooltip(_text: String) -> Object:
	if _pointed.is_empty():
		return null
	var lines := shop.inventory.describe_lines(_pointed)
	lines.append({ "text": "Cost: %d gold" % shop.price(_pointed), "color": InventoryView.GOLD_COLOR })
	return ItemTooltip.new(lines)


func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT:
		queue_redraw()
	elif (what == NOTIFICATION_VISIBILITY_CHANGED and not is_visible_in_tree()) or what == NOTIFICATION_EXIT_TREE:
		if mode != Mode.NONE:
			set_mode(Mode.NONE)


func _draw() -> void:
	if shop == null:
		return
	var font := get_theme_default_font()
	var mouse := get_local_mouse_position()
	draw_string(font, Vector2(0, 17), _title, HORIZONTAL_ALIGNMENT_CENTER, size.x, 18, SkillView.TITLE_COLOR)
	for i: int in shop.tabs.size():
		_draw_button(tab_rect(i), shop.rules.tabs[i].name, i == open_tab, SkillView.TREE_COLOR, mouse)
	_draw_goods(mouse)
	draw_string(font, Vector2(0, grid_rect().end.y + 22), message, HORIZONTAL_ALIGNMENT_CENTER, size.x, 15, InventoryView.GOLD_COLOR)
	for i: int in BUTTONS.size():
		_draw_button(button_rect(i), BUTTONS[i], i + 1 == mode, PRESSED_COLOR, mouse)


func _draw_button(rect: Rect2, text: String, is_on: bool, on_color: Color, mouse: Vector2) -> void:
	draw_rect(rect, on_color if is_on else SkillView.TAB_COLOR)
	if rect.has_point(mouse) and not is_on:
		draw_rect(rect, SkillView.HOVER_COLOR)
	draw_rect(rect, SkillView.EDGE_COLOR if is_on else SkillView.EDGE_COLOR.darkened(0.3), false, 1.0)
	draw_string(get_theme_default_font(), Vector2(rect.position.x, rect.get_center().y + 5), text,
			HORIZONTAL_ALIGNMENT_CENTER, rect.size.x, 15, SkillView.TITLE_COLOR if is_on else SkillView.QUIET_COLOR)


func _draw_goods(mouse: Vector2) -> void:
	var rect := grid_rect()
	draw_rect(rect, InventoryView.SPACE_COLOR)
	for entry: Dictionary in shop.tabs[open_tab]:
		draw_rect(goods_rect(entry), InventoryView.back_color(shop.inventory, entry.item))
	for x: int in range(1, shop.size().x):
		draw_line(rect.position + Vector2(x * _cell, 0), Vector2(x * _cell, rect.end.y), InventoryView.LINE_COLOR)
	for y: int in range(1, shop.size().y):
		draw_line(rect.position + Vector2(0, y * _cell), rect.position + Vector2(rect.size.x, y * _cell), InventoryView.LINE_COLOR)
	var pointed := _goods_under(mouse)
	for i: int in shop.tabs[open_tab].size():
		var entry: Dictionary = shop.tabs[open_tab][i]
		if i == pointed and shop.inventory.held.is_empty():
			draw_rect(goods_rect(entry), SkillView.HOVER_COLOR)
		var path: String = shop.inventory.data(entry.item).icon
		var picture: Texture2D = _pictures.get_or_add(path, load(path))
		draw_texture_rect(picture, InventoryView.fitted(picture, goods_rect(entry)), false)
	if not shop.inventory.held.is_empty() and rect.has_point(mouse):
		var color := InventoryView.YES_COLOR if shop.selling_problem(shop.inventory.held) == "" else InventoryView.NO_COLOR
		draw_rect(rect, Color(color, 0.14))
	draw_rect(rect.grow(1.0), Color.BLACK, false, 1.0)
	draw_rect(rect, InventoryView.EDGE_COLOR, false, 1.0)
