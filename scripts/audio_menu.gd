extends Control
## The volume sliders. Opened from the settings and from the Esc menu.

signal closed

const NAMES := {
	"Master": "Master volume",
	"Effects": "Effects volume",
	"Speech": "Speech volume",
	"Music": "Music volume",
}

var sliders := {}


func _ready() -> void:
	for bus: String in Settings.BUSES:
		_add_row(bus)


func open() -> void:
	show()
	sliders["Master"].grab_focus()


func close() -> void:
	hide()
	closed.emit()


func _unhandled_input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		close()


func _add_row(bus: String) -> void:
	var title := Label.new()
	title.text = NAMES[bus]
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var slider := HSlider.new()
	slider.custom_minimum_size = Vector2(300, 48)
	slider.step = 5.0
	slider.value = Settings.volumes[bus] * 100.0
	var amount := Label.new()
	amount.custom_minimum_size.x = 64.0
	amount.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	amount.text = "%d%%" % slider.value
	slider.value_changed.connect(func(value: float) -> void:
		amount.text = "%d%%" % value
		Settings.set_volume(bus, value / 100.0)
		Settings.save_file())
	sliders[bus] = slider
	for part: Control in [title, slider, amount]:
		$Center/Box/Options.add_child(part)
