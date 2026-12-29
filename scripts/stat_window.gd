class_name StatWindow
extends PanelContainer
## Lists everything about the character. The rows are made here, so a new stat only needs a new line.

const VALUE_WIDTH := 56
const FONT_SIZE := 16

var _name := ""
var _class := ""
var _stats: CharacterStats
var _values: Dictionary[String, Label] = {}

@onready var left: GridContainer = $Margin/Columns/Left
@onready var right: GridContainer = $Margin/Columns/Right


func _ready() -> void:
	_add_rows(left, ["Name", "Class", "Level", "", "Strength", "Dexterity", "Vitality", "Energy",
			"Charisma", "Intelligence", "", "Life", "Mana"])
	_add_rows(right, ["XP", "XP to next level", "", "", "Fire resistance", "Cold resistance",
			"Lightning resistance", "Magic resistance", "", "", "", "Gold find", "Magic find"])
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
			part.add_theme_font_size_override("font_size", FONT_SIZE)
		if title != "":
			_values[title] = value


func _refresh() -> void:
	_values["Name"].text = _name
	_values["Class"].text = _class
	_values["Level"].text = str(_stats.level)
	_values["XP"].text = str(_stats.xp)
	_values["XP to next level"].text = str(_stats.xp_to_next_level())
	_values["Life"].text = "%d / %d" % [_stats.life, _stats.max_life()]
	_values["Mana"].text = "%d / %d" % [_stats.mana, _stats.max_mana()]
	for id: String in _stats.attributes:
		_values[_title(id)].text = str(_stats.attributes[id])
	for id: String in _stats.bonuses:
		_values[_title(id)].text = "%d%%" % _stats.bonuses[id]


## "fire_resistance" becomes "Fire resistance".
static func _title(id: String) -> String:
	var words := id.replace("_", " ")
	return words.left(1).to_upper() + words.substr(1)
