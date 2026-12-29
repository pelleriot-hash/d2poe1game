class_name StatWindow
extends PanelContainer
## Lists everything about the character. The rows are made here, so a new stat only needs a new line.

const VALUE_WIDTH := 56
const PLUS_SIZE := Vector2(20, 20)
const FONT_SIZE := 16
## A small gap between groups, and a full empty row. Both columns need their gaps in the same rows.
const GAP := ""
const EMPTY := " "
const GAP_FONT_SIZE := 5

var _name := ""
var _class := ""
var _stats: CharacterStats
var _values: Dictionary[String, Label] = {}
var _titles: Dictionary[String, Label] = {}
## The + button of each attribute.
var _buttons: Dictionary[String, Button] = {}

@onready var left: GridContainer = $Margin/Columns/Left
@onready var right: GridContainer = $Margin/Columns/Right


func _ready() -> void:
	_add_rows(left, ["Name", "Class", "Level", GAP, "Strength", "Dexterity", "Vitality", "Energy",
			"Charisma", "Intelligence", "Wisdom", "Points to spend", GAP, "Life", "Mana", "Gold find", "Magic find"])
	_add_rows(right, ["XP", "XP to next level", EMPTY, GAP, "Armour", "Dodge", "Evasion", "Block",
			"Spell block", "Damage", "Attacks per second", "Spell damage", GAP, "Fire resistance", "Cold resistance", "Lightning resistance", "Magic resistance"])
	hide()


func setup(character_name: String, character_class: String, stats: CharacterStats) -> void:
	_name = character_name
	_class = character_class
	_stats = stats
	_refresh()


func _process(_delta: float) -> void:
	if visible:
		_refresh()


func _add_rows(column: GridContainer, titles: Array[String]) -> void:
	for title: String in titles:
		var label := Label.new()
		label.text = title
		label.modulate = Color(1, 1, 1, 0.65)
		label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		column.add_child(label)
		var value := Label.new()
		value.custom_minimum_size.x = VALUE_WIDTH
		value.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		var attribute := title.to_lower()
		if attribute in CharacterStats.ATTRIBUTES:
			var cell := HBoxContainer.new()
			cell.mouse_filter = Control.MOUSE_FILTER_IGNORE
			cell.add_child(_make_button(attribute))
			value.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			cell.add_child(value)
			column.add_child(cell)
			label.mouse_filter = Control.MOUSE_FILTER_PASS
		else:
			column.add_child(value)
		for part: Label in [label, value]:
			part.add_theme_font_size_override("font_size", GAP_FONT_SIZE if title == GAP else FONT_SIZE)
		if title != GAP and title != EMPTY:
			_values[title] = value
			_titles[title] = label


func _make_button(attribute: String) -> Button:
	var button := Button.new()
	button.text = "+"
	button.custom_minimum_size = PLUS_SIZE
	button.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	button.focus_mode = Control.FOCUS_NONE
	button.add_theme_font_size_override("font_size", 14)
	for state: String in ["normal", "hover", "pressed", "disabled"]:
		var look := StyleBoxFlat.new()
		look.bg_color = Color(0.36, 0.27, 0.12) if state == "hover" else Color(0.2, 0.15, 0.08)
		look.border_color = Color(0.72, 0.58, 0.3)
		look.set_border_width_all(1)
		button.add_theme_stylebox_override(state, look)
	button.pressed.connect(func() -> void: _stats.spend(attribute))
	_buttons[attribute] = button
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
		lines.append(CharacterStats.EFFECTS[effect] % _short(_stats.total(id) * effects[effect]))
	return "\n".join(lines)


## A number with one decimal, or none when it is whole.
static func _short(number: float) -> String:
	return String.num(snappedf(number, 0.1), 1).trim_suffix(".0")


func _refresh() -> void:
	_values["Name"].text = _name
	_values["Class"].text = _class
	_values["Level"].text = str(_stats.level)
	_values["XP"].text = str(_stats.xp)
	_values["XP to next level"].text = str(_stats.xp_to_next_level())
	_values["Life"].text = "%d / %d" % [_stats.life, _stats.max_life()]
	_values["Mana"].text = "%d / %d" % [_stats.mana, _stats.max_mana()]
	for id: String in CharacterStats.ATTRIBUTES:
		_values[_title(id)].text = _short(_stats.total(id))
		_titles[_title(id)].tooltip_text = _describe(id)
		# Invisible instead of hidden, so nothing moves when points are gained or spent.
		_buttons[id].modulate.a = 1.0 if _stats.unspent_points() > 0 else 0.0
		_buttons[id].disabled = _stats.unspent_points() == 0
	_values["Points to spend"].text = str(_stats.unspent_points())
	var damage := _stats.damage()
	_values["Damage"].text = "-" if damage == Vector2.ZERO else "%s-%s" % [_short(damage.x), _short(damage.y)]
	_values["Attacks per second"].text = "%.2f" % _stats.attacks_per_second()
	_values["Spell damage"].text = "+%s%%" % _short(_stats.effect("spell_damage"))
	for id: String in CharacterStats.BONUSES:
		var unit := "" if id in CharacterStats.PLAIN_BONUSES else "%"
		_values[_title(id)].text = _short(_stats.total(id)) + unit


## "fire_resistance" becomes "Fire resistance".
static func _title(id: String) -> String:
	var words := id.replace("_", " ")
	return words.left(1).to_upper() + words.substr(1)
