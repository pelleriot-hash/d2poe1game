class_name StatWindow
extends PanelContainer
## Everything about the character, in carved boxes. Each stat has a line in one of the lists
## below, and what it shows is filled in by _refresh.

## The button at the top right asks to open or close the window with the details.
signal details_pressed

const BOX := preload("res://scenes/stone_box.tres")
const MOUNT := preload("res://assets/ui/stone/mount.png")
const TITLE_COLOR := Color(0.83, 0.82, 0.8)
## The name and class at the top.
const NAME_COLOR := Color(0.88, 0.84, 0.74)
const VALUE_COLOR := Color(0.95, 0.92, 0.85)
const POINTS_COLOR := Color(1.0, 0.72, 0.25)
## The titles of the resistances are tinted, to tell them apart at a glance.
const TITLE_COLORS := {
	"Fire resistance": Color(0.9, 0.42, 0.36),
	"Cold resistance": Color(0.55, 0.7, 0.95),
	"Lightning resistance": Color(0.93, 0.85, 0.42),
	"Magic resistance": Color(0.78, 0.6, 0.88),
}
const SHIFT_POINTS := 10
const TITLE_SIZE := 12
const VALUE_SIZE := 14
const BOARD := Pane.SIZE
## The attributes stand in one column on the left, with the numbers that go with them beside them.
const ATTRIBUTES_TOP := 81.0
const MOUNT_STEP := 34.0
## An attribute's plate starts this far in, after the ornament of its mount.
const ATTRIBUTE_LEFT := 18.0
const ATTRIBUTE_WIDTH := 128.0
const ATTRIBUTE_VALUE_WIDTH := 36.0
const SIDE_LEFT := 184.0
const SIDE_WIDTH := 152.0
const SIDE_VALUE_WIDTH := 74.0
## The number to the right of an attribute.
const BESIDE: Dictionary[String, String] = { "strength": "Damage", "vitality": "Life", "energy": "Mana" }
## The two columns below.
const LEFT := 0.0
const RIGHT := 170.0
const WIDTH := 166.0
const BOX_HEIGHT := 24.0
const BOX_STEP := 25.0
## Where the headings of the two blocks stand, under the attributes.
const DEFENCES_TOP := 356.0
const RESISTANCES_TOP := 464.0
const HEADING_HEIGHT := 22.0

var _name := ""
var _class := ""
var _stats: CharacterStats
var _values: Dictionary[String, Label] = {}
var _titles: Dictionary[String, Label] = {}
var _boxes: Dictionary[String, Panel] = {}
## The + button of each attribute.
var _buttons: Dictionary[String, Button] = {}
## Opens the details, see DetailsWindow.
var details_button: Button

@onready var board: Control = $Board


func _ready() -> void:
	board.custom_minimum_size = BOARD
	_add_wide("Name", Rect2(0, 0, 166, 30))
	_add_wide("Class", Rect2(169, 0, 140, 30))
	details_button = _make_small_button(">", "More details")
	details_button.pressed.connect(details_pressed.emit)
	board.add_child(details_button)
	details_button.position = Vector2(312, 0)
	details_button.size = Vector2(24, 30)
	_add_tall("Level", Rect2(0, 33, 76, 44))
	_add_tall("XP", Rect2(79, 33, 112, 44))
	_add_tall("XP to next level", Rect2(194, 33, 142, 44))
	var top := ATTRIBUTES_TOP
	for id: String in CharacterStats.ATTRIBUTES:
		_add_attribute(id, top)
		if BESIDE.has(id):
			_add_box(BESIDE[id], Rect2(SIDE_LEFT, top + 6.0, SIDE_WIDTH, 26), SIDE_VALUE_WIDTH)
		top += MOUNT_STEP
	_add_box("Points to spend", Rect2(ATTRIBUTE_LEFT, top + 8.0, ATTRIBUTE_WIDTH + 25.0, BOX_HEIGHT), ATTRIBUTE_VALUE_WIDTH)
	_add_defences()
	_add_resistances()
	hide()


func setup(character_name: String, character_class: String, stats: CharacterStats) -> void:
	_name = character_name
	_class = character_class
	_stats = stats
	_refresh()


## For when a subclass is chosen.
func rename_class(title: String) -> void:
	_class = title
	if _stats != null:
		_refresh()


func _process(_delta: float) -> void:
	if visible:
		_refresh()


## The defences in one block: three rows on each side of it.
func _add_defences() -> void:
	_add_heading("Defences", DEFENCES_TOP)
	var left := LEFT
	for column: Array in [["Armour", "Evasion", "Dodge"], ["Block", "Spell block", "Magical shield"]]:
		var top := DEFENCES_TOP + HEADING_HEIGHT + 3.0
		for title: String in column:
			_add_box(title, Rect2(left, top, WIDTH, BOX_HEIGHT), 46.0)
			top += BOX_STEP
		left = RIGHT


## A box across the window with the name of the block under it.
func _add_heading(title: String, top: float) -> void:
	var box := _add_panel(Rect2(0, top, BOARD.x, HEADING_HEIGHT))
	_add_label(box, Rect2(0, 0, BOARD.x, HEADING_HEIGHT), TITLE_SIZE + 1, NAME_COLOR).text = title


## The four resistances in a row under one heading.
func _add_resistances() -> void:
	_add_heading("Resistances", RESISTANCES_TOP)
	var left := 0.0
	for element: String in ["Fire", "Cold", "Lightning", "Magic"]:
		var title := element + " resistance"
		_add_tall(title, Rect2(left, RESISTANCES_TOP + HEADING_HEIGHT + 3.0, 82, 38))
		_titles[title].text = element
		_titles[title].add_theme_color_override("font_color", TITLE_COLORS[title])
		_boxes[title] = _values[title].get_parent()
		left += 84.0 + (2.0 / 3.0)


## A box with only the value in it.
func _add_wide(title: String, place: Rect2) -> void:
	_values[title] = _add_label(_add_panel(place), Rect2(Vector2.ZERO, place.size), VALUE_SIZE + 2, NAME_COLOR)


## A box with the title above the value.
func _add_tall(title: String, place: Rect2) -> void:
	var box := _add_panel(place)
	var top := floorf((place.size.y - 34.0) / 2.0)
	_titles[title] = _add_label(box, Rect2(0, top, place.size.x, 16), TITLE_SIZE - 1, TITLE_COLOR)
	_titles[title].text = title
	_values[title] = _add_label(box, Rect2(0, top + 15.0, place.size.x, 19), VALUE_SIZE + 1, VALUE_COLOR)


## A box for the title with a box for the value right of it.
func _add_box(title: String, place: Rect2, value_width: float) -> void:
	var title_width := place.size.x - value_width + 1.0
	# The capitals of the font sit a pixel high in a line of their own.
	var lowered := Vector2(0, 1)
	var box := _add_panel(Rect2(place.position, Vector2(title_width, place.size.y)))
	_boxes[title] = box
	_titles[title] = _add_label(box, Rect2(lowered + Vector2(4, 0), Vector2(title_width - 8, place.size.y)), TITLE_SIZE, TITLE_COLORS.get(title, TITLE_COLOR))
	_titles[title].text = title
	var value := _add_panel(Rect2(place.position + Vector2(title_width, 0), Vector2(value_width - 1.0, place.size.y)))
	_values[title] = _add_label(value, Rect2(lowered + Vector2(3, 0), Vector2(value_width - 7.0, place.size.y)), VALUE_SIZE, VALUE_COLOR)


func _add_attribute(id: String, top: float) -> void:
	var mount := TextureRect.new()
	mount.texture = MOUNT
	mount.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	mount.position = Vector2(0, top - 1.0)
	mount.size = Vector2(ATTRIBUTE_LEFT + ATTRIBUTE_WIDTH + 36.0, MOUNT.get_height())
	mount.mouse_filter = Control.MOUSE_FILTER_IGNORE
	board.add_child(mount)
	_add_box(_title(id), Rect2(ATTRIBUTE_LEFT, top + 6.0, ATTRIBUTE_WIDTH, 26), ATTRIBUTE_VALUE_WIDTH)
	var button := _make_button(id)
	board.add_child(button)
	button.position = Vector2(ATTRIBUTE_LEFT + ATTRIBUTE_WIDTH + 3.0, top + 8.0)
	button.size = Vector2(22, 22)


func _add_panel(place: Rect2) -> Panel:
	var panel := Panel.new()
	panel.position = place.position
	panel.size = place.size
	panel.mouse_filter = Control.MOUSE_FILTER_PASS
	panel.add_theme_stylebox_override("panel", BOX)
	board.add_child(panel)
	return panel


func _add_label(parent: Control, place: Rect2, font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.clip_text = true
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	label.set_meta("letters", font_size)
	parent.add_child(label)
	# Sized once it is in the window: before that it can't be lower than a line of the menus' letters.
	label.position = place.position
	label.size = place.size
	return label


func _make_button(attribute: String) -> Button:
	var button := _make_small_button("+", "")
	button.pressed.connect(_spend.bind(attribute))
	_buttons[attribute] = button
	return button


## One point, or with Shift as many of ten as there are.
func _spend(attribute: String) -> void:
	for i: int in SHIFT_POINTS if Input.is_key_pressed(KEY_SHIFT) else 1:
		if not _stats.spend(attribute):
			return


func _make_small_button(text: String, tooltip: String) -> Button:
	var button := Button.new()
	button.tooltip_text = tooltip
	button.focus_mode = Control.FOCUS_NONE
	if text == "+":
		# The plus is drawn, so that it can be large without making the button taller.
		button.draw.connect(func() -> void:
			var middle := button.size / 2.0
			button.draw_rect(Rect2(middle - Vector2(6, 1.5), Vector2(12, 3)), NAME_COLOR)
			button.draw_rect(Rect2(middle - Vector2(1.5, 6), Vector2(3, 12)), NAME_COLOR))
	else:
		button.text = text
		button.add_theme_font_size_override("font_size", 12)
		button.add_theme_color_override("font_color", NAME_COLOR)
	for state: String in ["normal", "hover", "pressed", "disabled"]:
		var look := StyleBoxFlat.new()
		look.bg_color = Color(0.45, 0.12, 0.06) if state == "hover" else Color(0.26, 0.05, 0.03)
		look.border_color = Color(0.56, 0.55, 0.53)
		look.set_border_width_all(1)
		look.set_content_margin_all(0)
		button.add_theme_stylebox_override(state, look)
	return button


## What an attribute does right now, such as "+10% physical damage".
func _describe(id: String) -> String:
	var lines: PackedStringArray = [_title(id)]
	if id == "vitality":
		lines.append("+%d life" % _stats.max_life())
	elif id == "energy":
		lines.append("+%d mana" % _stats.max_mana())
	var effects: Dictionary = GameData.stats.per_point.get(id, {})
	for effect: String in effects:
		lines.append(CharacterStats.EFFECTS[effect] % _whole(_stats.total(id) * effects[effect]))
	return "\n".join(lines)


## What the damage is made of, and critical hits.
func _describe_damage() -> String:
	var lines: PackedStringArray = ["Damage"]
	if _stats.is_dual_wielding():
		lines[0] = "Damage on average"
		_describe_hand(lines, "Right hand", false)
		_describe_hand(lines, "Left hand", true)
		for id: String in CharacterStats.DUAL_WIELD:
			if _stats.dual_wield(id) > 0:
				lines.append("Two weapons: +%d%% %s" % [_stats.dual_wield(id), _title(id).to_lower()])
	else:
		_describe_hand(lines, "From the weapon" if _stats.in_hand(false).has("damage") else "Bare hands", false)
	lines.append("Critical hits do %s%% damage" % _whole(_stats.critical_multiplier() * 100.0))
	lines.append("Attacks per minute: %s" % _per_minute(_stats.attacks_per_second()))
	lines.append("Attack rating: %d" % _stats.accuracy())
	lines.append("%d%% chance to hit an enemy of your level (%d)" % [Defence.chance_to_hit_equal(_stats), _stats.level])
	return "\n".join(lines)


func _describe_hand(lines: PackedStringArray, title: String, left: bool) -> void:
	var elements: Dictionary = _stats.in_hand(left).get("elements", {})
	var physical := _stats.damage(left)
	for element: String in elements:
		physical -= Vector2(elements[element][0], elements[element][1])
	lines.append("%s: %s-%s" % [title, _whole(physical.x), _whole(physical.y)])
	for element: String in elements:
		lines.append("%s: %s-%s" % [_title(element), _whole(elements[element][0]), _whole(elements[element][1])])
	lines.append("%s%% chance of a critical hit" % _whole(_stats.critical_chance(left)))


## Stats are shown as whole numbers. The sums behind them keep their fractions.
static func _whole(number: float) -> String:
	return str(roundi(number))


## Rates are counted by the minute, where a second would round most of them to the same number.
static func _per_minute(per_second: float) -> String:
	return str(roundi(per_second * 60.0))


## Fills in a value, in smaller letters when it is too long for its box.
func _show(title: String, text: String) -> void:
	var label := _values[title]
	if label.text == text:
		return
	label.text = text
	var letters: int = label.get_meta("letters")
	while letters > 8 and label.get_theme_font("font").get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, letters).x > label.size.x:
		letters -= 1
	label.add_theme_font_size_override("font_size", letters)


func _refresh() -> void:
	_show("Name", _name)
	_show("Class", _class)
	_show("Level", str(_stats.level))
	_show("XP", str(_stats.xp))
	_show("XP to next level", "-" if _stats.at_max_level() else str(_stats.xp_to_next_level()))
	_show("Life", "%d / %d" % [_stats.life, _stats.max_life()])
	_show("Mana", "%d / %d" % [_stats.mana, _stats.max_mana()])
	for id: String in CharacterStats.ATTRIBUTES:
		_show(_title(id), _whole(_stats.total(id)))
		_boxes[_title(id)].tooltip_text = _describe(id)
		# Invisible instead of hidden, so nothing moves when points are gained or spent.
		_buttons[id].modulate.a = 1.0 if _stats.unspent_points() > 0 else 0.0
		_buttons[id].disabled = _stats.unspent_points() == 0
	_show("Points to spend", str(_stats.unspent_points()))
	_values["Points to spend"].modulate = POINTS_COLOR if _stats.unspent_points() > 0 else Color.WHITE
	var damage := _stats.average_damage()
	_show("Damage", "-" if damage == Vector2.ZERO else "%s-%s" % [_whole(damage.x), _whole(damage.y)])
	_boxes["Damage"].tooltip_text = _describe_damage()
	for id: String in CharacterStats.BONUSES:
		# Gold and magic find are only in the details.
		if not _values.has(_title(id)):
			continue
		var unit := "" if id in CharacterStats.PLAIN_BONUSES else "%"
		_show(_title(id), _whole(_stats.total(id)) + unit)
	_explain("Armour", "armour", "physical")
	_explain("Magical shield", "magical_shield", "fire, cold and lightning")


## What a defence does to a small and a big hit, for the character's level.
func _explain(title: String, id: String, types: String) -> void:
	var lines: PackedStringArray = ["%s weakens %s damage" % [title, types]]
	for hit: int in [5 + _stats.level, 3 * (5 + _stats.level)]:
		lines.append("A hit of %d: %s%% less" % [hit, _whole(_stats.damage_reduction(id, hit))])
	_boxes[title].tooltip_text = "\n".join(lines)


## "fire_resistance" becomes "Fire resistance".
static func _title(id: String) -> String:
	var words := id.replace("_", " ")
	return words.left(1).to_upper() + words.substr(1)
