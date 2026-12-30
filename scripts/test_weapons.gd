class_name TestWeapons
extends PanelContainer
## Only for testing: a window with every weapon in the game, for free, and a tab with a ready-made item for each
## Axiomatic Manifestation.
## It can't be opened when "test_keys" in data/game.json is false.

const COLUMNS := 5
const CARD := Vector2(87, 158)
const HINT := "Click: take it in hand now, whatever it requires.   Right-click: put it in the bag."
## The tab of the manifestations. No weapon type has this id.
const MANIFESTATIONS := "manifestations"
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
	for type: String in [MANIFESTATIONS] + _types.keys():
		var tab := Button.new()
		tab.text = "Manifestations" if type == MANIFESTATIONS else _types[type].plural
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
	if type == MANIFESTATIONS:
		var made: Dictionary = inventory.modifiers.sockets.get("manifestations", {})
		for id: String in made:
			if made[id].has("sample"):
				_cards.add_child(_card(sample(id)))
		return
	for id: String in _types[type].weapons:
		_cards.add_child(_card({ "id": id }))


## An item with this manifestation already made in it.
func sample(manifestation: String) -> Dictionary:
	var made: Dictionary = inventory.modifiers.sockets.manifestations[manifestation]
	var inserts: Array = made.axioms.map(func(axiom: String) -> String: return axiom + "_axiom")
	return {
		"id": made.sample, "sockets": inserts.size(), "socket_type": inventory.data({ "id": made.sample }).type,
		"inserts": inserts, AdminShop.ANY_LEVEL: true,
	}


func _card(item: Dictionary) -> Button:
	var about := inventory.data(item)
	var card := ItemCard.new()
	card.inventory = inventory
	card.item = item
	card.custom_minimum_size = CARD
	card.focus_mode = Control.FOCUS_NONE
	card.tooltip_text = inventory.describe(item)
	if about.has("stand_in"):
		card.tooltip_text += "\n" + STAND_IN
	card.gui_input.connect(_on_card_input.bind(item))
	var picture := TextureRect.new()
	picture.texture = load(about.icon)
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	picture.position = Vector2(6, 6)
	picture.size = Vector2(CARD.x - 12, CARD.y - 50)
	picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	# A stand-in is faint, so that nobody takes it for the real picture.
	picture.modulate.a = 0.3 if about.has("stand_in") else 1.0
	var effect := inventory.modifiers.effect_of(item)
	var drawn := InventoryView.fitted(picture.texture, Rect2(picture.position, picture.size))
	if not effect.is_empty():
		_add_drawing(card, func(layer: Control) -> void: ItemGlow.draw_behind(layer, about.icon, drawn, effect), true)
	card.add_child(picture)
	if item.has("sockets"):
		_add_drawing(card, func(layer: Control) -> void:
			if not effect.is_empty():
				ItemGlow.draw_over(layer, about.icon, drawn, effect)
			InventoryView.draw_sockets(layer, inventory, item, drawn), not effect.is_empty())
	var title := _label(inventory.title(item), 10, InventoryView.TITLE_COLOR)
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


## A layer on a card that draws something, again and again if it moves.
func _add_drawing(card: Control, drawing: Callable, moves: bool) -> void:
	var layer := Control.new()
	layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.draw.connect(drawing.bind(layer))
	if moves:
		layer.create_tween().set_loops().tween_callback(layer.queue_redraw).set_delay(0.04)
	card.add_child(layer)


## A card whose tooltip has the colours of an item's tooltip.
class ItemCard extends Button:
	var inventory: Inventory
	var item: Dictionary

	func _make_custom_tooltip(_text: String) -> Object:
		var lines := inventory.describe_lines(item)
		if inventory.data(item).has("stand_in"):
			lines.append({ "text": TestWeapons.STAND_IN, "color": InventoryView.TITLE_COLOR })
		return ItemTooltip.new(lines)


func _on_card_input(event: InputEvent, item: Dictionary) -> void:
	if not event is InputEventMouseButton or not event.pressed:
		return
	var title := inventory.title(item)
	if event.button_index == MOUSE_BUTTON_LEFT:
		var taken := "In hand" if inventory.data(item).type == "weapon" else "Worn"
		_note.text = "%s: %s" % [taken, title] if inventory.try_out_item(item) else "Make room in the bag for what is in your hands."
	elif event.button_index == MOUSE_BUTTON_RIGHT:
		_note.text = "In the bag: %s" % title if inventory.add(item.duplicate(true), 0) else "There is no room in the bag."


static func _label(text: String, font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.text = text
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_style(label, font_size, color)
	return label


static func _style(label: Label, font_size: int, color: Color) -> void:
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
