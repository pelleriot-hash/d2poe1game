extends Node
## The game's mouse cursor, a pointing gauntlet. Its picture is made by tools/make_cursor_art.py.

const GAUNTLET := preload("res://assets/ui/cursor_gauntlet.png")
## The tip of the finger, which is what points.
const TIP := Vector2.ZERO


func _ready() -> void:
	use_gauntlet()


## Also over things that would show the system's pointing hand.
func use_gauntlet() -> void:
	for shape: Input.CursorShape in [Input.CURSOR_ARROW, Input.CURSOR_POINTING_HAND]:
		Input.set_custom_mouse_cursor(GAUNTLET, shape, TIP)
