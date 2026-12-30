class_name BottomBar
extends Control
## The bar at the bottom of the screen. It keeps its width and stays in the middle, so the globes
## never drift apart. On wider screens a plain piece repeats out to the edges.
## The image has holes where the globes show through, so the globes are drawn first.

## What each button does.
const ACTIONS := { "Character": "stat_window", "Inventory": "inventory", "Skills": "skill_window", "Menu": "ui_cancel" }
const HEIGHT := 84.0
## The images are this much larger than they are drawn, to stay sharp on big screens.
const LARGER := 2.0
const XP_COLOR := Color(0.72, 0.5, 0.16)

@export var side: Texture2D

var _stats: CharacterStats
var _solid := BitMap.new()

@onready var life: Globe = $LifeGlobe
@onready var mana: Globe = $ManaGlobe


func _ready() -> void:
	_solid.create_from_image_alpha($Frame.texture.get_image())
	for button: Button in $Buttons.get_children():
		button.pressed.connect(_press.bind(ACTIONS[String(button.name)]))
	Settings.keys_changed.connect(_show_keys)
	_show_keys()
	resized.connect(queue_redraw)
	get_viewport().size_changed.connect(queue_redraw)


func setup(stats: CharacterStats) -> void:
	_stats = stats
	show_amounts()


func show_amounts() -> void:
	life.show_amount(_stats.life, _stats.max_life())
	mana.show_amount(_stats.mana, _stats.max_mana())
	var needed := _stats.xp + _stats.xp_to_next_level()
	$Xp.max_value = maxi(1, needed)
	$Xp.value = 1 if _stats.at_max_level() else _stats.xp
	$Xp.tooltip_text = "Level %d\nXP: %d / %d" % [_stats.level, _stats.xp, needed]
	if _stats.at_max_level():
		$Xp.tooltip_text = "Level %d, the highest" % _stats.level


func _show_keys() -> void:
	for button: Button in $Buttons.get_children():
		var action: String = ACTIONS[String(button.name)]
		button.text = "%s (%s)" % [button.name, Settings.key_name(action) if action != "ui_cancel" else "Esc"]


## Makes the text of a button golden, because there is something to do there.
func point_out(button: String, on: bool) -> void:
	if on:
		for state: String in ["font_color", "font_hover_color"]:
			$Buttons.get_node(button).add_theme_color_override(state, Color(0.75, 0.85, 1.0))
	else:
		$Buttons.get_node(button).add_theme_color_override("font_color", Color(0.78, 0.77, 0.74))
		$Buttons.get_node(button).remove_theme_color_override("font_hover_color")


## The buttons do the same as the keys.
func _press(action: String) -> void:
	for down: bool in [true, false]:
		var event := InputEventAction.new()
		event.action = action
		event.pressed = down
		get_viewport().push_input(event)


## Catches clicks on everything that is drawn, including the globes and the pieces at the sides.
func _has_point(point: Vector2) -> bool:
	if point.y >= size.y - HEIGHT:
		return true
	for globe: Globe in [life, mana]:
		if point.distance_to(globe.position + globe.size / 2.0) <= globe.size.x / 2.0:
			return true
	return Rect2(Vector2.ZERO, size).has_point(point) and _solid.get_bitv(Vector2i(point * LARGER))


func _draw() -> void:
	var edge := global_position.x
	var piece := side.get_size() / LARGER
	var x := 0.0
	while x < edge:
		draw_texture_rect(side, Rect2(Vector2(-x - piece.x, size.y - piece.y), piece), false)
		draw_texture_rect(side, Rect2(Vector2(size.x + x, size.y - piece.y), piece), false)
		x += piece.x
