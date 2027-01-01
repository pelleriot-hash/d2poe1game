extends Control
## How the screen looks. Opened from the settings and from the Esc menu.

signal closed

var opacity := MapOpacityRow.new()


func _ready() -> void:
	$Center/Box/Panel.add_child(opacity)


func open() -> void:
	show()
	opacity.slider.grab_focus()


func close() -> void:
	hide()
	closed.emit()


func _unhandled_input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		close()
