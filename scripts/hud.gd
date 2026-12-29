extends Control
## What is always on screen while playing: the globes, and the stat window when it is open.

var stats: CharacterStats

@onready var stat_window: StatWindow = $StatWindow


func setup(character_name: String, character_class: String, new_stats: CharacterStats) -> void:
	stats = new_stats
	stat_window.setup(character_name, character_class, stats)
	_show_amounts()


func _process(_delta: float) -> void:
	_show_amounts()


func _show_amounts() -> void:
	$LifeGlobe.show_amount(stats.life, stats.max_life())
	$ManaGlobe.show_amount(stats.mana, stats.max_mana())


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("stat_window"):
		stat_window.visible = not stat_window.visible
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("ui_cancel") and stat_window.visible:
		stat_window.hide()
		get_viewport().set_input_as_handled()
