extends Control

var _note_fade: Tween


func _ready() -> void:
	Sounds.place("menu")
	$Center/Box/Play.disabled = not GameData.errors.is_empty()
	$Center/Box/Problems.text = "\n".join(GameData.errors)
	$Center/Box/Problems.visible = not GameData.errors.is_empty()
	if GameData.errors.is_empty():
		$Center/Box/Play.grab_focus()


func _on_play_pressed() -> void:
	get_tree().change_scene_to_file("res://scenes/character_select.tscn")


## There is no multiplayer yet, so the button only says so.
func _on_multiplayer_pressed() -> void:
	if _note_fade:
		_note_fade.kill()
	$Center/Box/Note.modulate.a = 1.0
	_note_fade = create_tween()
	_note_fade.tween_property($Center/Box/Note, "modulate:a", 0.0, 0.6).set_delay(2.0)


func _on_settings_pressed() -> void:
	get_tree().change_scene_to_file("res://scenes/settings_menu.tscn")


func _on_quit_pressed() -> void:
	get_tree().quit()
