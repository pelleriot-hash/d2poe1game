class_name Question
extends Control
## Asks for a yes or no. Everything else waits until it is answered.

var _on_yes: Callable

@onready var label: Label = $Center/Panel/Box/Text


func ask(text: String, on_yes: Callable) -> void:
	label.text = text
	_on_yes = on_yes
	show()


func answer(yes: bool) -> void:
	hide()
	if yes:
		_on_yes.call()


func _on_yes_pressed() -> void:
	answer(true)


func _on_no_pressed() -> void:
	answer(false)
