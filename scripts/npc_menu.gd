class_name NpcMenu
extends PanelContainer
## The small menu above someone's head after clicking them: what they can do for the player, and Cancel.

signal topic_chosen(text: String)
signal trade_chosen
signal gamble_chosen
signal full_reset_chosen
signal closed
signal quest_chosen(id: String)
signal subclass_chosen(id: String)
## The character is still too low for a subclass.
signal subclass_refused

const FONT_SIZE := 17
const HOVER_COLOR := Color(0.78, 0.86, 1.0)

var npc: Npc
var quests: Quests
## The subclasses to choose from, by id as in classes.json, and the skills of the character.
var subclasses: Dictionary = {}
var skills: SkillTree

@onready var box: VBoxContainer = $Box


func open(new_npc: Npc) -> void:
	npc = new_npc
	_show_main()
	show()


func _process(_delta: float) -> void:
	if not visible or npc == null:
		return
	reset_size()
	var head := npc.get_global_transform_with_canvas() * Npc.HEAD
	var room := get_viewport_rect().size - size
	position = (head - Vector2(size.x / 2.0, size.y)).clamp(Vector2.ZERO, room.max(Vector2.ZERO)).round()


func _show_main() -> void:
	_clear()
	if quests != null:
		for id: String in quests.of_giver(npc.id):
			var button := _add_choice(quests.data[id].name, quest_chosen.emit.bind(id))
			if quests.state(id) != Quests.ACTIVE:
				button.add_theme_color_override("font_color", StatWindow.POINTS_COLOR)
	if not npc.data.get("talk", {}).is_empty():
		_add_choice("Talk", _show_topics)
	if npc.shop != null:
		_add_choice("Trade", trade_chosen.emit)
	if npc.gamble_shop != null:
		_add_choice("Gamble", gamble_chosen.emit)
	if npc.data.get("resets_character", false) and quests != null and quests.resets_left() > 0:
		_add_choice("Reset character", full_reset_chosen.emit)
	if npc.data.get("chooses_subclass", false) and skills != null and skills.subclass == "":
		var button := _add_choice("Choose your subclass", _show_subclasses if skills.can_choose_subclass() else subclass_refused.emit)
		if skills.can_choose_subclass():
			button.add_theme_color_override("font_color", StatWindow.POINTS_COLOR)
	_add_choice("Cancel", closed.emit)


## Back to the first choices, as quests may have changed.
func reopen() -> void:
	_show_main()
	show()


func _show_topics() -> void:
	_clear()
	for topic: String in npc.data.talk:
		_add_choice(topic, topic_chosen.emit.bind(npc.data.talk[topic]))
	_add_choice("Back", _show_main)


func _show_subclasses() -> void:
	_clear()
	for id: String in subclasses:
		_add_choice(subclasses[id].name, subclass_chosen.emit.bind(id))
	_add_choice("Back", _show_main)


func _clear() -> void:
	for child: Node in box.get_children():
		box.remove_child(child)
		child.queue_free()
	var title := Label.new()
	title.text = npc.data.name
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", FONT_SIZE)
	title.add_theme_color_override("font_color", InventoryView.GOLD_COLOR)
	box.add_child(title)


func _add_choice(text: String, on_chosen: Callable) -> Button:
	var button := Button.new()
	button.text = text
	button.flat = true
	button.focus_mode = Control.FOCUS_NONE
	button.add_theme_font_size_override("font_size", FONT_SIZE)
	button.add_theme_color_override("font_color", SkillView.TITLE_COLOR)
	button.add_theme_color_override("font_hover_color", HOVER_COLOR)
	button.pressed.connect(on_chosen)
	box.add_child(button)
	return button
