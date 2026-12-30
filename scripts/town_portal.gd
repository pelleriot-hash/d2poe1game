class_name TownPortal
extends TravelSpot
## A tear in the air that leads to the town, or back from it. There are always two, one at each end.

const PICTURE: Texture2D = preload("res://assets/camp/portal.png")
const FRAMES := 32
const FRAMES_PER_SECOND := 11.0
const OPEN_SECONDS := 0.45
## Its light is weak and cold, so that it doesn't outshine the fires.
const GLOW := { "height": 0.7, "light": 3.6, "color": "#7389ad", "strength": 0.32 }
## The part of the picture that can be clicked, measured from the ground below it.
const CLICK_AREA := Rect2(-38, -138, 76, 134)

var _sprite := Sprite2D.new()
var _glow := Fire.new()
var _time := randf() * 3.0


## `leads_to` is the name of the place at the other end.
func setup(at: Vector2, leads_to: String) -> void:
	_set_up(at, leads_to, 142.0)
	_glow.setup(GLOW, Vector2.ZERO, 0.0)
	add_child(_glow)
	_sprite.texture = PICTURE
	_sprite.hframes = FRAMES
	_sprite.offset.y = -PICTURE.get_height() / 2.0 + 2.0
	_sprite.material = Fire.glowing()
	_sprite.add_to_group("unlit")
	add_child(_sprite)


## It tears open from a thin line.
func open_slowly() -> void:
	_sprite.scale = Vector2(0.04, 0.5)
	_glow.modulate.a = 0.0
	var tween := create_tween().set_parallel()
	tween.tween_property(_sprite, "scale", Vector2.ONE, OPEN_SECONDS).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tween.tween_property(_glow, "modulate:a", 1.0, OPEN_SECONDS)


func _process(delta: float) -> void:
	_time += delta
	_sprite.frame = int(_time * FRAMES_PER_SECOND) % FRAMES


func highlight(on: bool) -> void:
	super(on)
	_sprite.modulate = HOVER_COLOR if on else Color.WHITE


func is_under(screen_point: Vector2) -> bool:
	return CLICK_AREA.has_point(screen_point - position)


## A spot for a new portal near the character: behind them if there is room, so that both can be seen.
static func spot_near(map: AreaMap, from: Vector2) -> Vector2:
	for far: float in [1.1, 0.7]:
		for turn: float in [0.0, 0.25, -0.25, 0.5, -0.5, 0.75, -0.75, 1.0]:
			var spot := from + Vector2(-1, -1).normalized().rotated(turn * PI) * far
			if map.can_walk_straight(from, spot):
				return spot
	return from
