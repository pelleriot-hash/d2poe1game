extends Control

var _characters: Array[Dictionary] = []

@onready var item_list: ItemList = $Center/Box/List
@onready var play: Button = $Center/Box/Buttons/Play
@onready var delete: Button = $Center/Box/Buttons/Delete
@onready var confirm: ConfirmationDialog = $ConfirmDelete


func _ready() -> void:
	_refresh()


func _refresh() -> void:
	# A character whose class has been removed from the data can't be played.
	_characters = Characters.list()
	item_list.clear()
	for character: Dictionary in _characters:
		var known: bool = GameData.classes.has(character.class)
		var label: String = GameData.classes[character.class].name if known else "class no longer exists"
		item_list.add_item("%s    %s" % [character.name, label])
	$Center/Box/Empty.visible = _characters.is_empty()
	item_list.visible = not _characters.is_empty()
	if not _characters.is_empty():
		item_list.select(0)
		item_list.grab_focus()
	_update_buttons()


func _selected() -> Dictionary:
	var picked := item_list.get_selected_items()
	return _characters[picked[0]] if not picked.is_empty() else {}


func _update_buttons() -> void:
	var character := _selected()
	play.disabled = character.is_empty() or not GameData.classes.has(character.class)
	delete.disabled = character.is_empty()


func _on_list_item_selected(_index: int) -> void:
	_update_buttons()


func _on_list_item_activated(_index: int) -> void:
	if not play.disabled:
		_on_play_pressed()


func _on_play_pressed() -> void:
	Characters.current = _selected()
	get_tree().change_scene_to_file("res://scenes/area.tscn")


func _on_new_pressed() -> void:
	get_tree().change_scene_to_file("res://scenes/character_create.tscn")


func _on_delete_pressed() -> void:
	confirm.dialog_text = "Delete %s? This cannot be undone." % _selected().name
	confirm.popup_centered()
	confirm.get_cancel_button().grab_focus()


func _on_confirm_delete_confirmed() -> void:
	Characters.delete(_selected().id)
	_refresh()


func _on_back_pressed() -> void:
	get_tree().change_scene_to_file("res://scenes/main_menu.tscn")
