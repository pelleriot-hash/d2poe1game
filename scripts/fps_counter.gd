class_name FpsCounter
extends CanvasLayer
## The frames drawn each second, in the top left corner. N shows and hides it, in the menus too.

var label := Label.new()


func _init() -> void:
	layer = 100
	process_mode = Node.PROCESS_MODE_ALWAYS
	label.position = Vector2(4, 0)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_font_size_override("font_size", 13)
	label.add_theme_constant_override("outline_size", 5)
	label.add_theme_color_override("font_outline_color", Color.BLACK)
	label.hide()
	add_child(label)


func _process(_delta: float) -> void:
	if label.visible:
		label.text = "%d FPS" % Engine.get_frames_per_second()


func _unhandled_key_input(event: InputEvent) -> void:
	if event.is_action_pressed("fps_counter"):
		label.visible = not label.visible
