class_name Target
extends Node2D
## Something in an area that can be attacked. What it is comes from data/targets.json.
## It shows every hit and stays standing. Monsters build on it, see monster.gd.

const SHAKE_SECONDS := 0.3
const SHAKE_DEGREES := 5.0
## How far around the picture a click still counts, in pixels.
const CLICK_MARGIN := 6.0

var grid_position: Vector2
var size: float
var title: String
var _seconds_since_hit := INF
var _push := 1.0
var _sprite := Sprite2D.new()
var _name := Label.new()
## Where in the picture something is drawn. Found once, because reading a picture back is slow.
var _used := Rect2()


func _init(about: Dictionary, at: Vector2) -> void:
	grid_position = at
	size = about.size
	title = about.name
	position = AreaMap.to_screen(at)
	_dress(about)
	add_child(_sprite)
	_name.text = title
	_name.z_index = 1
	_name.visible = false
	_name.add_theme_constant_override("outline_size", 6)
	_name.add_theme_color_override("font_outline_color", Color.BLACK)
	add_child(_name)
	_name.reset_size()
	_name.position = Vector2(-_name.size.x / 2.0, top() - _name.size.y - 4.0)


func _dress(about: Dictionary) -> void:
	_stand(_sprite, load(about.image))


func is_dead() -> bool:
	return false


## How much of a hit gets through, before rounding. `damages` is damage by type, such as { "physical": 5.0, "cold": 5.0 }.
func damage_from(damages: Dictionary) -> float:
	var sum := 0.0
	for type: String in damages:
		sum += damages[type]
	return sum


## Its shadow, to put in a layer below everything that stands, or null without one.
static func make_shadow(about: Dictionary, at: Vector2) -> Sprite2D:
	if not about.has("shadow"):
		return null
	var shadow := Sprite2D.new()
	_stand(shadow, load(about.shadow))
	shadow.position = AreaMap.to_screen(at)
	return shadow


## The middle of the ground tile is 32 pixels above the bottom of the image, as for all objects.
## The sprite turns around that point.
static func _stand(sprite: Sprite2D, texture: Texture2D) -> void:
	sprite.texture = texture
	sprite.offset.y = (AreaMap.TILE.y - texture.get_height()) / 2.0


## The ground it takes up, in tiles.
func footprint() -> Rect2:
	return Rect2(grid_position - Vector2(size, size) / 2.0, Vector2(size, size))


## How far a point is from its edge, in tiles.
func distance_from(point: Vector2) -> float:
	var ground := footprint()
	return point.distance_to(point.clamp(ground.position, ground.end))


## The highest point of the picture, above where it stands.
func top() -> float:
	return _picture().position.y


func is_under(screen_point: Vector2) -> bool:
	return _picture().grow(CLICK_MARGIN).has_point(screen_point - position)


func _picture() -> Rect2:
	if not _used.has_area():
		_used = Rect2(_sprite.texture.get_image().get_used_rect())
	var used := _used
	used.position += _sprite.get_rect().position
	return used


func highlight(pointed_at: bool) -> void:
	_name.visible = pointed_at
	_sprite.modulate = Color(1.3, 1.3, 1.3) if pointed_at else Color.WHITE
	HoverOutline.show_on(_sprite, pointed_at, HoverOutline.ENEMY)


## No damage means that the attack missed. `from` is where the attacker stands, in tiles. It is pushed away from there.
func take_hit(damage: int, from: Vector2, critical := false) -> void:
	# A miss is only the swing.
	if damage > 0:
		Sounds.play("hit" if self is Monster else "hit_wood")
	_seconds_since_hit = 0.0
	var away := AreaMap.to_screen(grid_position - from).x
	_push = -1.0 if away < 0.0 else 1.0
	# A miss is a word, not a number, so it always shows.
	if damage <= 0 or DamageNumber.numbers:
		add_child(DamageNumber.new(damage, top(), critical))


func _process(delta: float) -> void:
	_seconds_since_hit += delta
	var left := maxf(0.0, 1.0 - _seconds_since_hit / SHAKE_SECONDS)
	_sprite.rotation_degrees = SHAKE_DEGREES * left * cos(_seconds_since_hit * 30.0) * _push if left > 0.0 else 0.0
