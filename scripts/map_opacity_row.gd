class_name MapOpacityRow
extends VBoxContainer
## The slider for how see-through the map is when it lies over the screen. In the settings and the Esc menu.

var slider := HSlider.new()


func _ready() -> void:
	var title := Label.new()
	slider.min_value = 10.0
	slider.max_value = 100.0
	slider.step = 5.0
	slider.value = Settings.map_opacity * 100.0
	slider.custom_minimum_size.y = 32.0
	var show_amount := func() -> void: title.text = "Map overlay opacity: %d%%" % slider.value
	show_amount.call()
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	slider.value_changed.connect(func(value: float) -> void:
		show_amount.call()
		Settings.map_opacity = value / 100.0
		Settings.save_file())
	add_child(title)
	add_child(slider)
