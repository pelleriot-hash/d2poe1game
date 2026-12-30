class_name ItemTooltip
extends VBoxContainer
## What appears when the cursor is on an item: lines of text, each in its own colour,
## with the tier of a modifier small and grey behind it.

const TITLE_SIZE := 17
const TEXT_SIZE := 14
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
		_add(row, lines[i].text, lines[i].color, TITLE_SIZE if i == 0 else TEXT_SIZE)
		if lines[i].get("tier", 0) > 0:
			_add(row, "Tier %d" % lines[i].tier, TIER_COLOR, TEXT_SIZE - 3)
		add_child(row)


func _add(row: Control, text: String, color: Color, letters: int) -> void:
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", letters)
	label.add_theme_color_override("font_color", color)
	row.add_child(label)
