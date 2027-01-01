class_name LightLayer
extends Node2D
## The darkness of an area and all of its lights, worked out in one small picture and laid over the
## world once. Letting Godot light every thing with every PointLight2D costs far too much with many
## fires on a large screen. The PointLight2Ds stay, switched off, to say where the light is: put each
## in the "lamps" group. Sprites that glow by themselves go in the "unlit" group, to keep their colours.

## The light picture is this many times smaller than the screen. Light is soft, so it doesn't show.
const SHRINK := 4
## Everything below this is darkened and lit. What should keep its own colours is drawn above.
const Z := 39

## The darkness of the area that is shown.
var darkness := Color.WHITE

var _picture := SubViewport.new()
var _dark := ColorRect.new()
var _lamps := Node2D.new()
var _bright := Node2D.new()
## The sprite in the light picture for each lamp and each glowing sprite.
var _copies := {}
var _added := CanvasItemMaterial.new()
var _plain := ShaderMaterial.new()


func _init() -> void:
	z_index = Z
	_added.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_plain.shader = preload("res://scripts/unlit_mask.gdshader")
	_picture.disable_3d = true
	_picture.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	var behind := CanvasLayer.new()
	behind.layer = -1
	behind.add_child(_dark)
	_picture.add_child(behind)
	_picture.add_child(_lamps)
	_picture.add_child(_bright)
	add_child(_picture)
	var look := ShaderMaterial.new()
	look.shader = preload("res://scripts/light_layer.gdshader")
	look.set_shader_parameter("light", _picture.get_texture())
	var behind_all := RenderingServer.get_default_clear_color()
	look.set_shader_parameter("background", Vector3(behind_all.r, behind_all.g, behind_all.b))
	material = look


func _ready() -> void:
	# After everything has moved, the camera too.
	RenderingServer.frame_pre_draw.connect(_follow)


func _follow() -> void:
	if not is_inside_tree():
		return
	var viewport := get_viewport()
	# In the game's own units. The window's texture can't be asked for its size: on a window larger
	# than the game's own 1280 x 720 it answers too large, and the lights land in the wrong places.
	var shown := viewport.get_visible_rect().size
	var size := Vector2i((shown * viewport.get_final_transform().get_scale() / SHRINK).ceil()).max(Vector2i.ONE)
	if _picture.size != size:
		_picture.size = size
		_dark.size = size
	# The light picture holds half the brightness, so it can make things up to twice as bright.
	_dark.color = Color(darkness.r * 0.5, darkness.g * 0.5, darkness.b * 0.5)
	_picture.canvas_transform = Transform2D().scaled(Vector2(size) / shown) * viewport.canvas_transform
	queue_redraw()
	var seen := {}
	for lamp: PointLight2D in get_tree().get_nodes_in_group("lamps"):
		var copy := _copy_of(lamp, _lamps, _added, seen)
		copy.visible = lamp.is_visible_in_tree()
		copy.texture = lamp.texture
		copy.global_transform = lamp.global_transform.scaled_local(Vector2.ONE * lamp.texture_scale)
		var strength := lamp.energy * 0.5
		copy.modulate = Color(lamp.color.r * strength, lamp.color.g * strength, lamp.color.b * strength, lamp.color.a)
	for source: Sprite2D in get_tree().get_nodes_in_group("unlit"):
		var copy := _copy_of(source, _bright, _plain, seen)
		copy.visible = source.is_visible_in_tree()
		copy.texture = source.texture
		copy.hframes = source.hframes
		copy.frame = source.frame
		copy.centered = source.centered
		copy.offset = source.offset
		copy.global_transform = source.global_transform
		copy.modulate.a = _opacity(source)
	for source: Variant in _copies.keys():
		if not seen.has(source):
			_copies[source].free()
			_copies.erase(source)


## Keys are instance ids, so a source that was freed doesn't get in the way.
func _copy_of(source: Node, into: Node2D, look: Material, seen: Dictionary) -> Sprite2D:
	var id := source.get_instance_id()
	seen[id] = true
	if not _copies.has(id):
		var copy := Sprite2D.new()
		copy.material = look
		into.add_child(copy)
		_copies[id] = copy
	return _copies[id]


static func _opacity(item: CanvasItem) -> float:
	var opacity := item.self_modulate.a
	while item != null:
		opacity *= item.modulate.a
		item = item.get_parent() as CanvasItem
	return opacity


func _draw() -> void:
	draw_rect((get_canvas_transform().affine_inverse() * get_viewport_rect()).grow(64.0), Color.WHITE)
