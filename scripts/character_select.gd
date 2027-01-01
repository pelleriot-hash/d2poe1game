extends Control
## The saved characters, in a grid in a stone frame, before the main menu's castle.
## Everything in front is laid out at the size of Stage and scaled to fit the screen.

const COLUMNS := 2
## At least this many places are shown, empty ones too.
const PLACES := 8
## The part of the stage's width that must be on screen: the frame and the buttons.
const NEEDED_WIDTH := 1180.0

var _cells: Array[CharacterCell] = []
var _chosen: CharacterCell

@onready var grid: GridContainer = $Stage/Scroll/Grid
@onready var stage: Control = $Stage
@onready var play: Button = $Stage/Play
@onready var delete: Button = $Stage/Delete
@onready var confirm: ConfirmationDialog = $ConfirmDelete


func _ready() -> void:
	resized.connect(_fit)
	_fit()
	_refresh()


func _fit() -> void:
	var zoom := minf(size.y / stage.size.y, size.x / NEEDED_WIDTH)
	stage.scale = Vector2.ONE * zoom
	stage.position = (size - stage.size * zoom) / 2.0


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
	$Stage/Empty.text = "" if not _cells.is_empty() else "You have no characters yet."
	if not _cells.is_empty():
		_cells[0].grab_focus()
		_choose(_cells[0])
	else:
		$Stage/New.grab_focus()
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
	Loading.enter("res://scenes/area.tscn")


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
