class_name DeathScreen
extends ColorRect
## Shown when the character has died: what that cost, and the way back to the camp.

signal left

const FADE_SECONDS := 1.4

var _text := Label.new()
var _button := Button.new()


func _init() -> void:
	color = Color(0.05, 0.0, 0.0, 0.62)
	set_anchors_preset(PRESET_FULL_RECT)
	var center := CenterContainer.new()
	center.set_anchors_preset(PRESET_FULL_RECT)
	add_child(center)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 18)
	center.add_child(box)
	var title := Label.new()
	title.text = "You have died"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 47)
	title.add_theme_color_override("font_color", Color("a8281c"))
	box.add_child(title)
	_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(_text)
	_button.text = "Return to camp"
	_button.custom_minimum_size = Vector2(220, 48)
	_button.size_flags_horizontal = SIZE_SHRINK_CENTER
	_button.pressed.connect(left.emit)
	box.add_child(_button)
	hide()


func open(gold: int, xp: int) -> void:
	var lost: PackedStringArray = []
	if gold > 0:
		lost.append("%d gold" % gold)
	if xp > 0:
		lost.append("%d XP" % xp)
	_text.text = "You lost %s." % " and ".join(lost)
	_text.visible = not lost.is_empty()
	modulate.a = 0.0
	show()
	create_tween().tween_property(self, "modulate:a", 1.0, FADE_SECONDS)
	_button.grab_focus()
