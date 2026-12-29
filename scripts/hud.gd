extends Control
## What is always on screen while playing: the globes, and the stat, inventory and skill windows when they are open.
## The skill bar and the list to choose skills from look after themselves, except for Esc.

var stats: CharacterStats

@onready var stat_window: StatWindow = $StatWindow
@onready var inventory_window: Control = $InventoryWindow
@onready var skill_window: Control = $SkillWindow
@onready var skill_bar: SkillBar = $Bar/SkillBarPlace/SkillBar
@onready var skill_picker: SkillPicker = $SkillPicker


func setup(character_name: String, character_class: String, new_stats: CharacterStats, inventory: Inventory) -> void:
	stats = new_stats
	stat_window.setup(character_name, character_class, stats)
	$InventoryWindow/View.setup(inventory)
	# Something was on the cursor when the game closed, and there is no room for it.
	inventory_window.visible = not inventory.put_away()
	_show_amounts()


## Shows the skill tabs of a class, and what its character has bound.
func setup_skills(rules: Dictionary, class_id: String, binds: SkillBinds) -> void:
	$SkillWindow/View.setup(rules, class_id)
	skill_bar.setup(binds)
	skill_picker.setup(binds, SkillView.tabs_of(rules, class_id), skill_bar)


func _process(_delta: float) -> void:
	_show_amounts()


func _show_amounts() -> void:
	$LifeGlobe.show_amount(stats.life, stats.max_life())
	$ManaGlobe.show_amount(stats.mana, stats.max_mana())


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("stat_window"):
		stat_window.visible = not stat_window.visible
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("inventory"):
		if inventory_window.visible:
			_close_inventory()
		else:
			skill_window.hide()
			inventory_window.show()
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("skill_window"):
		# It takes the place of the inventory, so that one has to close first.
		_close_inventory()
		skill_window.visible = not skill_window.visible and not inventory_window.visible
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("ui_cancel") and skill_picker.visible:
		skill_picker.close()
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("ui_cancel") and (stat_window.visible or inventory_window.visible or skill_window.visible):
		stat_window.hide()
		skill_window.hide()
		_close_inventory()
		get_viewport().set_input_as_handled()


## Stays open while an item is on the cursor and there is no room to put it back.
func _close_inventory() -> void:
	inventory_window.visible = not $InventoryWindow/View.inventory.put_away()
