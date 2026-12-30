extends Control


func _ready() -> void:
	Sounds.place("menu")
	$Center/Box/Title.text = str(GameData.game.get("title", "Untitled"))
	$Center/Box/Play.disabled = not GameData.errors.is_empty()
	$Center/Box/Problems.text = "\n".join(GameData.errors)
	$Center/Box/Problems.visible = not GameData.errors.is_empty()
	if GameData.errors.is_empty():
		$Center/Box/Play.grab_focus()


func _on_play_pressed() -> void:
	get_tree().change_scene_to_file("res://scenes/character_select.tscn")


func _on_settings_pressed() -> void:
	get_tree().change_scene_to_file("res://scenes/settings_menu.tscn")


func _on_quit_pressed() -> void:
	get_tree().quit()
