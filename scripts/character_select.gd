extends Control
## The saved characters, in a grid. The campfire burns behind it.

const COLUMNS := 2
## At least this many places are shown, empty ones too.
const PLACES := 8

var _cells: Array[CharacterCell] = []
var _chosen: CharacterCell

@onready var grid: GridContainer = $Center/Panel/Box/Scroll/Grid
@onready var play: Button = $Buttons/Play
@onready var delete: Button = $Buttons/Delete
@onready var confirm: ConfirmationDialog = $ConfirmDelete


func _ready() -> void:
	_refresh()


func _refresh() -> void:
	for cell: Node in grid.get_children():
		grid.remove_child(cell)
		cell.queue_free()
	_cells.clear()
	_chosen = null
	var group := ButtonGroup.new()
	for character: Dictionary in Characters.list():
		var cell := CharacterCell.new(character)
		cell.button_group = group
		cell.pressed.connect(_choose.bind(cell))
		cell.gui_input.connect(_on_cell_input.bind(cell))
		cell.focus_entered.connect(_choose.bind(cell))
		grid.add_child(cell)
		_cells.append(cell)
	var places := maxi(PLACES, ceili(_cells.size() / float(COLUMNS)) * COLUMNS)
	for i: int in places - _cells.size():
		grid.add_child(CharacterCell.new({}))
	$Center/Panel/Box/Empty.text = "" if not _cells.is_empty() else "You have no characters yet."
	if not _cells.is_empty():
		_cells[0].grab_focus()
		_choose(_cells[0])
	else:
		$Buttons/New.grab_focus()
	_update_buttons()


func _choose(cell: CharacterCell) -> void:
	_chosen = cell
	cell.button_pressed = true
	for other: CharacterCell in _cells:
		other.queue_redraw()
	_update_buttons()


func _update_buttons() -> void:
	play.disabled = _chosen == null or not _chosen.playable
	delete.disabled = _chosen == null


## A double click or Enter plays the character at once.
func _on_cell_input(event: InputEvent, cell: CharacterCell) -> void:
	var twice: bool = event is InputEventMouseButton and event.double_click and event.button_index == MOUSE_BUTTON_LEFT
	if twice or event.is_action_pressed("ui_accept") and not event is InputEventMouseButton:
		cell.accept_event()
		_choose(cell)
		if not play.disabled:
			_on_play_pressed()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		_on_back_pressed()


func _on_play_pressed() -> void:
	Characters.current = _chosen.character
	get_tree().change_scene_to_file("res://scenes/area.tscn")


func _on_new_pressed() -> void:
	get_tree().change_scene_to_file("res://scenes/character_create.tscn")


func _on_delete_pressed() -> void:
	confirm.dialog_text = "Delete %s? This cannot be undone." % _chosen.character.name
	confirm.popup_centered()
	confirm.get_cancel_button().grab_focus()


func _on_confirm_delete_confirmed() -> void:
	Characters.delete(_chosen.character.id)
	_refresh()


func _on_back_pressed() -> void:
	get_tree().change_scene_to_file("res://scenes/main_menu.tscn")
