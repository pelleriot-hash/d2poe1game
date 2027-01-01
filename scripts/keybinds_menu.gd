extends Control
## Which key does what. Opened from the settings and from the Esc menu.

signal closed

const HINT := "Click a key to change it."

var buttons := {}
## The action that gets the next key pressed, or "".
var _waiting := ""

@onready var note: Label = $Center/Box/Note


func _ready() -> void:
	for action: String in Settings.KEY_ACTIONS:
		if not action.begins_with("test_") or GameData.game.get("test_keys", false):
			_add_row(action)
	note.text = HINT
	Settings.keys_changed.connect(_show_keys)
	_show_keys()


func open() -> void:
	note.text = HINT
	show()
	buttons.values()[0].grab_focus()


func close() -> void:
	_stop_waiting()
	hide()
	closed.emit()


func _add_row(action: String) -> void:
	var title := Label.new()
	title.text = Settings.KEY_ACTIONS[action]
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var button := Button.new()
	button.custom_minimum_size = Vector2(160, 40)
	button.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	button.pressed.connect(_wait_for_key.bind(action))
	buttons[action] = button
	var grid: Control = $Center/Box/Columns/Others
	if action.begins_with("skill_") and action != "skill_window":
		grid = $Center/Box/Columns/Slots
	elif action.begins_with("flask_"):
		grid = $Center/Box/Columns/Flasks
	grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	grid.add_child(title)
	grid.add_child(button)


func _show_keys() -> void:
	for action: String in buttons:
		buttons[action].text = Settings.key_name(action).to_upper()


func _wait_for_key(action: String) -> void:
	_waiting = action
	buttons[action].text = "..."
	note.text = "Press a key for %s, or Esc to cancel." % Settings.KEY_ACTIONS[action]


func _stop_waiting() -> void:
	_waiting = ""
	_show_keys()


## Comes before everything else, so that the new key does nothing but get chosen.
func _input(event: InputEvent) -> void:
	if _waiting == "" or not (event is InputEventKey or event is InputEventMouseButton):
		return
	get_viewport().set_input_as_handled()
	if not event.is_pressed() or event.is_echo():
		return
	var code := Settings.code_of(event)
	if code == KEY_ESCAPE:
		note.text = HINT
		_stop_waiting()
	elif Settings.can_use(code):
		_choose(code)
	else:
		note.text = "That one can't be used. Press another key, or Esc to cancel."


func _choose(code: int) -> void:
	var action := _waiting
	_waiting = ""
	var other := Settings.set_key(action, code)
	Settings.save_file()
	_show_keys()
	note.text = "%s is now %s." % [Settings.KEY_ACTIONS[action], Settings.key_name(action)]
	if other in buttons:
		note.text += " %s had that key and is now %s." % [Settings.KEY_ACTIONS[other], Settings.key_name(other)]


func _unhandled_input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		close()


func _on_reset_pressed() -> void:
	Settings.reset_keys()
	Settings.save_file()
	note.text = "All keys are back to how they started."
