extends Control
## The inside of the skill list. What it shows and does is in skill_picker.gd.

var picker: SkillPicker
var _mouse := Vector2.INF


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_mouse = event.position
		queue_redraw()
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
		var what: Variant = picker.choice_under(event.position)
		if what != null:
			picker.choose(what)
	if event is InputEventMouse:
		accept_event()


func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT:
		_mouse = Vector2.INF
		queue_redraw()


func _get_tooltip(at: Vector2) -> String:
	return picker.tooltip(at)


func _draw() -> void:
	if picker != null:
		picker.draw_on(self, _mouse)


func _make_custom_tooltip(for_text: String) -> Object:
	return SkillTooltip.new(for_text)
