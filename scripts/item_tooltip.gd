class_name ItemTooltip
extends VBoxContainer
## What appears when the cursor is on an item: lines of text, each in its own colour,
## with the tier of a modifier small and grey behind it.

const TITLE_SIZE := 17
const TEXT_SIZE := 14
## The story of a unique item is in smaller, slanted letters.
const FLAVOUR_SIZE := 13
const FLAVOUR_FONT := preload("res://assets/fonts/fell_italic.ttf")
## A longer line than this many letters is folded to the width below.
const LONG := 70
const WIDTH := 460
const TIER_COLOR := Color(0.55, 0.52, 0.47)
## Nearly black behind the text, so that its colours are easy to tell apart.
const BACK_COLOR := Color(0, 0, 0, 0.88)


func _enter_tree() -> void:
	var holder := get_parent() as PopupPanel
	if holder != null:
		var back := StyleBoxFlat.new()
		back.bg_color = BACK_COLOR
		back.set_content_margin_all(10)
		holder.add_theme_stylebox_override("panel", back)


## For an item, from the plain text of its tooltip: what comes after the description of the item, such as its price, is gold.
static func of(inventory: Inventory, item: Dictionary, text: String) -> ItemTooltip:
	var lines := inventory.describe_lines(item)
	for more: String in text.split("\n").slice(lines.size()):
		lines.append({ "text": more, "color": InventoryView.GOLD_COLOR })
	return ItemTooltip.new(lines)


## Each line is { "text", "color" }, with "tier" for a modifier that has one. The first line is the name.
func _init(lines: Array[Dictionary]) -> void:
	add_theme_constant_override("separation", 1)
	for i: int in lines.size():
		var row := HBoxContainer.new()
		row.alignment = BoxContainer.ALIGNMENT_CENTER
		row.add_theme_constant_override("separation", 8)
		var flavour: bool = lines[i].get("flavour", false)
		var label := _add(row, lines[i].text, lines[i].color, FLAVOUR_SIZE if flavour else TITLE_SIZE if i == 0 else TEXT_SIZE)
		if flavour:
			label.add_theme_font_override("font", FLAVOUR_FONT)
		if lines[i].get("tier", 0) > 0:
			_add(row, "Tier %d" % lines[i].tier, TIER_COLOR, TEXT_SIZE - 3)
		add_child(row)


func _add(row: Control, text: String, color: Color, letters: int) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", letters)
	label.add_theme_color_override("font_color", color)
	if text.length() > LONG:
		label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		label.custom_minimum_size.x = WIDTH
	row.add_child(label)
	return label
