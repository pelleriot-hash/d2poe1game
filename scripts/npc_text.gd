class_name NpcText
extends PanelContainer
## What someone says. The text rolls slowly upwards until all of it has been shown.

signal closed

## In pixels per second.
const SPEED := 24.0
const WHEEL_STEP := 24.0

var _top := 0.0

@onready var box: Control = $Box
@onready var label: Label = $Box/Text


func open(text: String) -> void:
	label.text = text
	_top = box.custom_minimum_size.y * 0.6
	show()
	_roll(0.0)


func _process(delta: float) -> void:
	if visible:
		_roll(SPEED * delta)


## Moves the text up. It stops at the top of the box, or for a longer text once its end is in view.
func _roll(distance: float) -> void:
	label.size = Vector2(box.size.x, 0)
	var last := minf(0.0, box.size.y - label.get_minimum_size().y)
	_top = clampf(_top - distance, last, box.size.y * 0.6)
	label.position = Vector2(0, roundf(_top))


func _gui_input(event: InputEvent) -> void:
	if not event is InputEventMouseButton:
		return
	accept_event()
	if not event.pressed:
		return
	match event.button_index:
		MOUSE_BUTTON_LEFT: closed.emit()
		MOUSE_BUTTON_WHEEL_DOWN: _roll(WHEEL_STEP)
		MOUSE_BUTTON_WHEEL_UP: _roll(-WHEEL_STEP)
