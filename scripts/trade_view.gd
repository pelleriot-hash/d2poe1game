class_name TradeView
extends Control
## The merchant's half of the trade window: tabs with goods, and the Buy, Sell and Close buttons.

signal close_pressed
## Something should only happen after a yes.
signal question(text: String, on_yes: Callable)

enum Mode { NONE, BUY, SELL }

const TITLE_HEIGHT := 28.0
const TAB_HEIGHT := 28.0
## The row to turn pages, for a merchant with more than one page on a tab.
const PAGE_HEIGHT := 28.0
const ARROW_WIDTH := 40.0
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
var _page_menu := PopupMenu.new()


func _ready() -> void:
	add_child(_page_menu)
	_page_menu.add_theme_stylebox_override("panel", get_theme_stylebox("panel", "TooltipPanel"))
	_page_menu.add_theme_font_size_override("font_size", 15)
	_page_menu.add_theme_constant_override("v_separation", 2)
	_page_menu.id_pressed.connect(func(page: int) -> void: shop.turn_to(open_tab, page))


func open(merchant: String, new_shop: Shop) -> void:
	if shop != null:
		shop.changed.disconnect(queue_redraw)
	shop = new_shop
	shop.changed.connect(queue_redraw)
	_title = merchant
	_cell = shop.cell_pixels()
	message = ""
	# Starts on the first tab with something on it.
	open_tab = 0
	for i: int in range(shop.tabs.size() - 1, -1, -1):
		if not shop.tabs[i].is_empty():
			open_tab = i
	set_mode(Mode.NONE)
	custom_minimum_size = Vector2(grid_rect().size.x, grid_rect().end.y + MESSAGE_HEIGHT + BUTTON_HEIGHT)
	# A smaller merchant's window doesn't shrink by itself.
	(get_parent() as Control).reset_size()


func set_mode(new_mode: Mode) -> void:
	mode = new_mode
	var cursors: Array = [null, BUY_CURSOR, SELL_CURSOR]
	Input.set_custom_mouse_cursor(cursors[mode])
	queue_redraw()


func say(text: String) -> void:
	message = text
	queue_redraw()


func has_pages() -> bool:
	return range(shop.tabs.size()).any(func(tab: int) -> bool: return not shop.page_names(tab).is_empty())


func grid_rect() -> Rect2:
	var top := TITLE_HEIGHT + TAB_HEIGHT + (PAGE_HEIGHT if has_pages() else 0.0) + (0.0 if shop.choices().is_empty() else PAGE_HEIGHT)
	return Rect2(Vector2(0, top), Vector2(shop.size()) * _cell)


## The row right above the goods, for a merchant with choices.
func choice_rect(index: int) -> Rect2:
	var width := grid_rect().size.x / shop.choices().size()
	return Rect2(index * width, grid_rect().position.y - PAGE_HEIGHT, width, PAGE_HEIGHT)


## The row to turn pages: 0 is the arrow back, 1 the page's name and 2 the arrow on.
func page_rect(part: int) -> Rect2:
	var width := grid_rect().size.x
	var from: float = [0.0, ARROW_WIDTH, width - ARROW_WIDTH][part]
	var to: float = [ARROW_WIDTH, width - ARROW_WIDTH, width][part]
	return Rect2(from, TITLE_HEIGHT + TAB_HEIGHT, to - from, PAGE_HEIGHT)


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
	elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
		shop.turn_to(open_tab, shop.page(open_tab) + 1)
	elif event.button_index == MOUSE_BUTTON_WHEEL_UP:
		shop.turn_to(open_tab, shop.page(open_tab) - 1)
	elif event.button_index == MOUSE_BUTTON_RIGHT and shop.inventory.held.is_empty():
		var index := _goods_under(event.position)
		if index != Inventory.EMPTY:
			say(shop.buy(open_tab, index))


func _click(at: Vector2) -> void:
	say("")
	for i: int in shop.tabs.size():
		if tab_rect(i).has_point(at):
			open_tab = i
	for i: int in shop.choices().size():
		if choice_rect(i).has_point(at):
			shop.choose(open_tab, i)
	if has_pages():
		if page_rect(0).has_point(at):
			shop.turn_to(open_tab, shop.page(open_tab) - 1)
		elif page_rect(1).has_point(at):
			_show_page_menu()
		elif page_rect(2).has_point(at):
			shop.turn_to(open_tab, shop.page(open_tab) + 1)
	match _button_under(at):
		0: set_mode(Mode.NONE if mode == Mode.BUY else Mode.BUY)
		1: set_mode(Mode.NONE if mode == Mode.SELL else Mode.SELL)
		2: close_pressed.emit()
	if grid_rect().has_point(at) and not shop.inventory.held.is_empty():
		sell_held()
	elif _goods_under(at) != Inventory.EMPTY and mode != Mode.SELL:
		_ask_to_buy(_goods_under(at))


## A list of all pages of the open tab, to jump to one.
func _show_page_menu() -> void:
	_page_menu.clear()
	for page_name: String in shop.page_names(open_tab):
		_page_menu.add_item(page_name)
	if _page_menu.item_count > 0:
		_page_menu.set_focused_item(shop.page(open_tab))
		var below := get_screen_position() + Vector2(page_rect(1).position.x, page_rect(1).end.y)
		_page_menu.popup(Rect2i(Vector2i(below), Vector2i(int(page_rect(1).size.x), 0)))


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
		var pays := shop.sell_price(item)
		var title := shop.inventory.title(item)
		question.emit("Sell %s for %d gold?" % [title, pays] if pays > 0 else "Give back %s for nothing?" % title, finish)


func _ask_to_buy(index: int) -> void:
	var item: Dictionary = shop.tabs[open_tab][index].item
	say(shop.buying_problem(item))
	if message == "" and shop.price(item) == 0:
		say(shop.buy(open_tab, index))
	elif message == "":
		var from_stash := shop.paid_from_stash(item)
		var note := " %d of it comes from your stash." % from_stash if from_stash > 0 else ""
		question.emit("Buy %s for %d gold?%s" % [shop.inventory.title(item), shop.price(item), note],
				func() -> void: say(shop.buy(open_tab, index)))


func _show_tab_of(item: Dictionary) -> void:
	var tab := Shop.tab_of(shop.rules, shop.inventory.data(item).type)
	if tab != -1 and shop.shows_sold:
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
	var cost := "Cost: %d gold" % shop.price(item) if shop.price(item) > 0 else "Free"
	var text := "%s\n%s" % [shop.inventory.describe(item), cost]
	if shop is GambleShop:
		text += "\nWhat you get is a surprise"
	if shop.inventory.data(item).has("stand_in"):
		text += "\nIts own picture isn't made yet"
	return text


func _make_custom_tooltip(text: String) -> Object:
	return null if _pointed.is_empty() else ItemTooltip.of(shop.inventory, _pointed, text)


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
	if has_pages():
		var names := shop.page_names(open_tab)
		var texts: Array[String] = ["<", names[shop.page(open_tab)] if not names.is_empty() else "Nothing here yet", ">"]
		for part: int in 3:
			_draw_button(page_rect(part), texts[part], part == 1, SkillView.TREE_COLOR, mouse)
	var choices := shop.choices()
	for i: int in choices.size():
		_draw_button(choice_rect(i), choices[i].text, choices[i].on, PRESSED_COLOR, mouse, choices[i].color)
	_draw_goods(mouse)
	# Smaller when it is too long for the window, as the name of an item can be.
	var letters := 15
	while letters > 10 and font.get_string_size(message, HORIZONTAL_ALIGNMENT_LEFT, -1, letters).x > size.x:
		letters -= 1
	draw_string(font, Vector2(0, grid_rect().end.y + 22), message, HORIZONTAL_ALIGNMENT_CENTER, size.x, letters, InventoryView.GOLD_COLOR)
	for i: int in BUTTONS.size():
		_draw_button(button_rect(i), BUTTONS[i], i + 1 == mode, PRESSED_COLOR, mouse)


func _draw_button(rect: Rect2, text: String, is_on: bool, on_color: Color, mouse: Vector2, tint := Color.WHITE) -> void:
	draw_rect(rect, on_color if is_on else SkillView.TAB_COLOR)
	if rect.has_point(mouse) and not is_on:
		draw_rect(rect, SkillView.HOVER_COLOR)
	draw_rect(rect, SkillView.EDGE_COLOR if is_on else SkillView.EDGE_COLOR.darkened(0.3), false, 1.0)
	draw_string(get_theme_default_font(), Vector2(rect.position.x, rect.get_center().y + 5), text,
			HORIZONTAL_ALIGNMENT_CENTER, rect.size.x, 15, (SkillView.TITLE_COLOR if is_on else SkillView.QUIET_COLOR) if tint == Color.WHITE else tint)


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
		InventoryView.draw_count(self, shop.inventory, entry.item, goods_rect(entry))
		InventoryView.draw_sockets(self, shop.inventory, entry.item, goods_rect(entry))
	if not shop.inventory.held.is_empty() and rect.has_point(mouse):
		var color := InventoryView.YES_COLOR if shop.selling_problem(shop.inventory.held) == "" else InventoryView.NO_COLOR
		draw_rect(rect, Color(color, 0.14))
	draw_rect(rect.grow(1.0), Color.BLACK, false, 1.0)
	draw_rect(rect, InventoryView.EDGE_COLOR, false, 1.0)
