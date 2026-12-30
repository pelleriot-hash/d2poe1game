class_name TestWeapons
extends PanelContainer
## Only for testing: a window with every weapon in the game, for free.
## It can't be opened when "test_keys" in data/game.json is false.

const COLUMNS := 5
const CARD := Vector2(87, 158)
const HINT := "Click: take it in hand now, whatever it requires.   Right-click: put it in the bag."
const STAND_IN := "Its own picture isn't made yet."

var inventory: Inventory
var open_type := ""
var _types: Dictionary
var _tabs: Dictionary[String, Button] = {}
var _cards := GridContainer.new()
var _note := Label.new()


func setup(types: Dictionary, new_inventory: Inventory) -> void:
	_types = types
	inventory = new_inventory
	var box := VBoxContainer.new()
	add_child(box)
	box.add_child(_label("TEST ONLY: every weapon", 20, InventoryView.GOLD_COLOR))
	var halves := HBoxContainer.new()
	halves.add_theme_constant_override("separation", 12)
	box.add_child(halves)
	var list := VBoxContainer.new()
	list.add_theme_constant_override("separation", 0)
	halves.add_child(list)
	for type: String in _types:
		var tab := Button.new()
		tab.text = _types[type].plural
		tab.flat = true
		tab.alignment = HORIZONTAL_ALIGNMENT_LEFT
		tab.focus_mode = Control.FOCUS_NONE
		tab.add_theme_font_size_override("font_size", 14)
		tab.pressed.connect(show_type.bind(type))
		list.add_child(tab)
		_tabs[type] = tab
	_cards.columns = COLUMNS
	halves.add_child(_cards)
	_note.text = HINT
	_style(_note, 14, InventoryView.TITLE_COLOR)
	box.add_child(_note)
	show_type(_types.keys()[0])


func show_type(type: String) -> void:
	open_type = type
	_note.text = HINT
	for id: String in _tabs:
		var color := InventoryView.GOLD_COLOR if id == type else InventoryView.TITLE_COLOR
		_tabs[id].add_theme_color_override("font_color", color)
	for card: Node in _cards.get_children():
		_cards.remove_child(card)
		card.queue_free()
	for id: String in _types[type].weapons:
		_cards.add_child(_card(id))


func _card(id: String) -> Button:
	var item := { "id": id }
	var about := inventory.data(item)
	var card := Button.new()
	card.custom_minimum_size = CARD
	card.focus_mode = Control.FOCUS_NONE
	card.tooltip_text = "%s\n%s" % [inventory.describe(item), about.about]
	if about.has("stand_in"):
		card.tooltip_text += "\n" + STAND_IN
	card.gui_input.connect(_on_card_input.bind(id))
	var picture := TextureRect.new()
	picture.texture = load(about.icon)
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	picture.position = Vector2(6, 6)
	picture.size = Vector2(CARD.x - 12, CARD.y - 50)
	picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	# A stand-in is faint, so that nobody takes it for the real picture.
	picture.modulate.a = 0.3 if about.has("stand_in") else 1.0
	card.add_child(picture)
	var title := _label(about.name, 10, InventoryView.TITLE_COLOR)
	title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	# Setting the size would be refused while the text isn't wrapped yet.
	title.offset_left = 2
	title.offset_right = CARD.x - 2
	title.offset_top = CARD.y - 42
	title.offset_bottom = CARD.y - 2
	title.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	title.mouse_filter = Control.MOUSE_FILTER_IGNORE
	card.add_child(title)
	return card


func _on_card_input(event: InputEvent, id: String) -> void:
	if not event is InputEventMouseButton or not event.pressed:
		return
	var title: String = inventory.data({ "id": id }).name
	if event.button_index == MOUSE_BUTTON_LEFT:
		_note.text = "In hand: %s" % title if inventory.try_out(id) else "Make room in the bag for what is in your hands."
	elif event.button_index == MOUSE_BUTTON_RIGHT:
		_note.text = "In the bag: %s" % title if inventory.add({ "id": id }, 0) else "There is no room in the bag."


static func _label(text: String, font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.text = text
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_style(label, font_size, color)
	return label


static func _style(label: Label, font_size: int, color: Color) -> void:
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
