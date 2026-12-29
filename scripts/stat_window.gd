class_name StatWindow
extends PanelContainer
## Lists everything about the character. The rows are made here, so a new stat only needs a new line.

const VALUE_WIDTH := 56
const FONT_SIZE := 16
## A small gap between groups, and a full empty row. Both columns need their gaps in the same rows.
const GAP := ""
const EMPTY := " "
const GAP_FONT_SIZE := 5

var _name := ""
var _class := ""
var _stats: CharacterStats
var _values: Dictionary[String, Label] = {}

@onready var left: GridContainer = $Margin/Columns/Left
@onready var right: GridContainer = $Margin/Columns/Right


func _ready() -> void:
	_add_rows(left, ["Name", "Class", "Level", GAP, "Strength", "Dexterity", "Vitality", "Energy",
			"Charisma", "Intelligence", GAP, "Life", "Mana", "Gold find", "Magic find"])
	_add_rows(right, ["XP", "XP to next level", EMPTY, GAP, "Armour", "Dodge", "Evasion", "Block",
			"Spell block", EMPTY, GAP, "Fire resistance", "Cold resistance", "Lightning resistance", "Magic resistance"])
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
		column.add_child(value)
		for part: Label in [label, value]:
			part.add_theme_font_size_override("font_size", GAP_FONT_SIZE if title == GAP else FONT_SIZE)
		if title != GAP and title != EMPTY:
			_values[title] = value


func _refresh() -> void:
	_values["Name"].text = _name
	_values["Class"].text = _class
	_values["Level"].text = str(_stats.level)
	_values["XP"].text = str(_stats.xp)
	_values["XP to next level"].text = str(_stats.xp_to_next_level())
	_values["Life"].text = "%d / %d" % [_stats.life, _stats.max_life()]
	_values["Mana"].text = "%d / %d" % [_stats.mana, _stats.max_mana()]
	for id: String in CharacterStats.ATTRIBUTES:
		_values[_title(id)].text = str(_stats.total(id))
	for id: String in CharacterStats.BONUSES:
		var unit := "" if id in CharacterStats.PLAIN_BONUSES else "%"
		_values[_title(id)].text = str(_stats.total(id)) + unit


## "fire_resistance" becomes "Fire resistance".
static func _title(id: String) -> String:
	var words := id.replace("_", " ")
	return words.left(1).to_upper() + words.substr(1)
