class_name DetailsWindow
extends PanelContainer
## Rows of everything there is to know about the character. It opens beside the stat window.

const WIDTH := Pane.SIZE.x
## Space between the rows and the frame, at the sides and at the top and bottom.
const PADDING := Vector2i(16, 10)
const HEADING_COLOR := Color(0.88, 0.84, 0.74)
const TITLE_COLOR := Color(0.72, 0.72, 0.7)
const VALUE_COLOR := Color(0.95, 0.92, 0.85)
const FONT_SIZE := 12

var _stats: CharacterStats
var _list := VBoxContainer.new()
## The value of each row, by its title.
var values: Dictionary[String, Label] = {}
## The rows filled in this time round.
var _filled: Dictionary[String, bool] = {}


func _init() -> void:
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size.x = WIDTH - 2 * PADDING.x
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	var margins := MarginContainer.new()
	margins.add_theme_constant_override("margin_left", PADDING.x)
	margins.add_theme_constant_override("margin_right", PADDING.x)
	margins.add_theme_constant_override("margin_top", PADDING.y)
	margins.add_theme_constant_override("margin_bottom", PADDING.y)
	add_child(margins)
	margins.add_child(scroll)
	_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_list.add_theme_constant_override("separation", 0)
	scroll.add_child(_list)


func setup(stats: CharacterStats) -> void:
	_stats = stats
	_refresh()


func _process(_delta: float) -> void:
	if visible:
		_refresh()


func _refresh() -> void:
	if _stats == null:
		return
	_filled.clear()
	var whole := StatWindow._whole
	var per_minute := StatWindow._per_minute
	var percent := func(number: float) -> String: return "%s%%" % whole.call(number)
	var more := func(number: float) -> String: return "+%s%%" % whole.call(number)
	var worn := func(id: String) -> float: return float(_stats.worn.get(id, 0))
	var damage := _stats.average_damage()

	_heading("Offence")
	_row("Damage", "%s-%s" % [whole.call(damage.x), whole.call(damage.y)])
	for left: bool in ([false, true] if _stats.is_dual_wielding() else [false]):
		var hand := ("Left hand " if left else "Right hand ") if _stats.is_dual_wielding() else ""
		var types := SkillNumbers.damage_ranges(_stats, left)
		for type: String in ["physical", "fire", "cold", "lightning"]:
			var span: Vector2 = types.get(type, Vector2.ZERO)
			if type != "physical" and span == Vector2.ZERO:
				continue
			var title: String = (hand + type + " damage").strip_edges()
			_row(title.left(1).to_upper() + title.substr(1), "%s-%s" % [whole.call(span.x), whole.call(span.y)])
		_row((hand + "critical chance").left(1).to_upper() + (hand + "critical chance").substr(1),
				percent.call(_stats.critical_chance(left)))
	_row("Critical damage", percent.call(_stats.critical_multiplier() * 100.0))
	_row("Attacks per minute", per_minute.call(_stats.attacks_per_second()))
	_row("Attack rating", str(_stats.accuracy()))
	_row("Chance to hit, your level", percent.call(Defence.chance_to_hit_equal(_stats)))
	_row("Spell damage", more.call(_stats.effect("spell_damage")))
	_row("Area of effect", more.call(_stats.effect("area_of_effect")))
	_row("Added skill levels", "+%d" % worn.call("skill_levels"))
	_row("Life stolen", percent.call(worn.call("life_steal")))
	_row("Life on hit", whole.call(worn.call("life_on_hit")))
	_row("Life on kill", whole.call(worn.call("life_on_kill")))
	_row("Mana on hit", whole.call(worn.call("mana_on_hit")))
	_row("Extra damage from enemy life", percent.call(worn.call("current_life_damage")))

	_heading("Defence")
	_row("Life", "%d / %d" % [_stats.life, _stats.max_life()])
	_row("Mana", "%d / %d" % [_stats.mana, _stats.max_mana()])
	_row("Life regenerated per minute", per_minute.call(_stats.life_regeneration()))
	_row("Mana regenerated per minute", per_minute.call(_stats.mana_regeneration()))
	_row("Armour", whole.call(_stats.total("armour")))
	_row("Magical shield", whole.call(_stats.total("magical_shield")))
	_row("Evasion", whole.call(_stats.total("evasion")))
	_row("Enemy's chance to hit you", percent.call(Defence.chance_to_be_hit_equal(_stats)))
	for id: String in ["dodge", "block", "spell_block", "fire_resistance", "cold_resistance",
			"lightning_resistance", "magic_resistance"]:
		_row(StatWindow._title(id), percent.call(_stats.total(id)))

	_heading("Other")
	_row("Movement speed", percent.call(_stats.move_multiplier() * 100.0))
	_row("Effect of your buffs", more.call(_stats.effect("buff_effect")))
	_row("Effect of your debuffs", more.call(_stats.effect("debuff_effect")))
	_row("XP gained", more.call(_stats.effect("xp_gain")))
	_row("Quest rewards", more.call(_stats.effect("quest_rewards")))
	_row("Gold find", percent.call(_stats.total("gold_find")))
	_row("Magic find", percent.call(_stats.total("magic_find")))
	# Rows for a second weapon that is gone.
	for title: String in values:
		var row := values[title].get_parent() as HBoxContainer
		if row != null:
			row.visible = _filled.has(title)


func _heading(title: String) -> void:
	if not values.has(title):
		values[title] = _label(_list, title, HEADING_COLOR, FONT_SIZE + 2)
		values[title].horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER


## Makes the row the first time, and fills in its value.
func _row(title: String, value: String) -> void:
	if not values.has(title):
		var row := HBoxContainer.new()
		_list.add_child(row)
		_label(row, title, TITLE_COLOR, FONT_SIZE).size_flags_horizontal = Control.SIZE_EXPAND_FILL
		values[title] = _label(row, "", VALUE_COLOR, FONT_SIZE)
	values[title].text = value
	_filled[title] = true


func _label(parent: Control, text: String, color: Color, font_size: int) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_color_override("font_color", color)
	label.add_theme_font_size_override("font_size", font_size)
	parent.add_child(label)
	return label
