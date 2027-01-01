extends Control

const MODE_NAMES := {
	Settings.Mode.WINDOWED: "WINDOWED",
	Settings.Mode.WINDOWED_FULLSCREEN: "WINDOWED FULLSCREEN",
	Settings.Mode.FULLSCREEN: "FULLSCREEN",
}

var _sizes: Array[Vector2i] = []

@onready var mode_box: OptionButton = $Center/Box/Options/Mode
@onready var size_box: OptionButton = $Center/Box/Options/Resolution


func _ready() -> void:
	_center_list(mode_box)
	_center_list(size_box)
	for mode: int in MODE_NAMES:
		mode_box.add_item(MODE_NAMES[mode], mode)
	mode_box.select(mode_box.get_item_index(Settings.mode))
	$Center/Box/Embedded.visible = not Settings.can_apply()
	_show_sizes()
	mode_box.grab_focus()


func _show_sizes() -> void:
	var windowed := Settings.mode == Settings.Mode.WINDOWED
	if windowed:
		_sizes = Settings.available_sizes()
	else:
		_sizes = [Settings.screen_size()]
	size_box.clear()
	for option: Vector2i in _sizes:
		size_box.add_item("%d x %d" % [option.x, option.y])
	size_box.select(maxi(0, _sizes.find(Settings.window_size)) if windowed else 0)
	size_box.disabled = not windowed
	$Center/Box/Note.text = "" if windowed else "Full screen uses your monitor's own resolution."
	$Center/Box/Note.visible = not windowed


## The list that drops down has no setting for centred text, so each line is indented to the middle.
func _center_list(box: OptionButton) -> void:
	var list := box.get_popup()
	list.about_to_popup.connect(func() -> void:
		var font := list.get_theme_font("font")
		var font_size := list.get_theme_font_size("font_size")
		var border := list.get_theme_stylebox("panel").get_margin(SIDE_LEFT)
		for i in list.item_count:
			list.set_item_as_radio_checkable(i, false)
			var width := font.get_string_size(list.get_item_text(i), HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
			list.set_item_indent(i, maxi(0, int((box.size.x - width) / 2.0 - border))))


func _on_mode_item_selected(index: int) -> void:
	Settings.mode = mode_box.get_item_id(index) as Settings.Mode
	_changed()
	_show_sizes()


func _on_resolution_item_selected(index: int) -> void:
	Settings.window_size = _sizes[index]
	_changed()


func _changed() -> void:
	Settings.apply()
	Settings.save_file()


func _on_back_pressed() -> void:
	get_tree().change_scene_to_file("res://scenes/main_menu.tscn")


func _on_keybinds_pressed() -> void:
	$Center.hide()
	$KeybindsMenu.open()


func _on_audio_pressed() -> void:
	$Center.hide()
	$AudioMenu.open()


func _on_interface_pressed() -> void:
	$Center.hide()
	$InterfaceMenu.open()


func _on_submenu_closed() -> void:
	$Center.show()
	$Center/Box/Back.grab_focus()
