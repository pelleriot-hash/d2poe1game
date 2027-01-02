class_name Scenery
extends Node2D
## One thing standing or lying in an area, such as a tent. What there is comes from data/objects.json.
##
## Characters have to be drawn behind the far side of a thing and in front of its near side, also when
## it is long or wide. So its picture is cut into upright strips, and each strip is sorted by where the
## thing stands on the ground in that strip.

const STRIP := 32
## Fades while it hides the player.
const FADED := 0.35
const FADE_SECONDS := 0.2
## How much is left of a roof while the player is under it.
const INDOORS := 0.12
## The points of the player, above the feet, that should stay visible.
const WATCHED: Array[Vector2] = [Vector2(0, -20), Vector2(0, -50), Vector2(0, -78)]
const ORIGINS := "res://assets/camp/origins.json"
## The sharper look: towns with "sharp": true in areas.json use the pictures in here,
## which have this many pixels for each of the game's. Made by tools/make_sharp_art.py.
const SHARP_FOLDER := "res://assets/camp/sharp/"
const SHARP_DETAIL := 2

static var _origins: Dictionary = {}
static var _sharp_origins: Dictionary = {}
## A forest has hundreds of the same few trees, which can share these.
static var _images: Dictionary[Texture2D, Image] = {}

var _pieces: Array[Dictionary] = []
## For a roof: the tiles it covers. Empty for everything else.
var _indoors := Rect2()


## For every picture, the pixel that stands on the spot where the thing is placed.
static func origins() -> Dictionary:
	if _origins.is_empty():
		_origins = JSON.parse_string(FileAccess.get_file_as_string(ORIGINS))
	return _origins


static func sharp_origins() -> Dictionary:
	if _sharp_origins.is_empty():
		_sharp_origins = JSON.parse_string(FileAccess.get_file_as_string(SHARP_FOLDER + "origins.json"))
	return _sharp_origins


## Whether a picture was made for the sharper look only, and lies with the sharp pictures itself.
static func is_only_sharp(image: String) -> bool:
	return image.begins_with(SHARP_FOLDER)


## Whether all pictures of a thing exist in the sharper look.
static func has_sharp(thing: Dictionary) -> bool:
	return parts_of(thing).all(func(part: Dictionary) -> bool: return sharp_origins().has(part.image.get_file().get_basename()))


## The space, in tiles, that the objects of an area really take up. With `only_high`, without
## the "low" ones that shots and long weapons reach over.
static func solids_of(area: Dictionary, catalogue: Dictionary, only_high := false) -> Array[Rect2]:
	var found: Array[Rect2] = []
	for placed: Dictionary in area.get("objects", []):
		if only_high and catalogue[placed.id].get("low", false):
			continue
		for box: Array in catalogue[placed.id].get("solid", []):
			found.append(Rect2(placed.at[0] + box[0], placed.at[1] + box[1], box[2] - box[0], box[3] - box[1]))
	return found


static func parts_of(thing: Dictionary) -> Array:
	return thing.get("parts", [thing])


## Lays light in the air, such as moonlight through a window, over everything. Its picture is half the game's size.
func _shine(texture: Texture2D, pixel: Array, spot: Vector2) -> void:
	var sprite := Sprite2D.new()
	sprite.texture = texture
	sprite.centered = false
	sprite.position = spot - Vector2(pixel[0], pixel[1])
	sprite.scale = Vector2.ONE * 2.0
	sprite.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	var look := CanvasItemMaterial.new()
	look.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	sprite.material = look
	sprite.z_index = LightLayer.Z + 1
	add_child(sprite)


## Puts a thing in the area: flat things in `ground`, shadows in `shadows`, the rest in this node.
func setup(thing: Dictionary, at: Vector2, ground: Node2D, shadows: Node2D, sharp := false) -> void:
	y_sort_enabled = true
	var spot := AreaMap.to_screen(at).round()
	if thing.has("indoors"):
		var box: Array = thing.indoors
		_indoors = Rect2(at.x + box[0], at.y + box[1], box[2] - box[0], box[3] - box[1])
	for part: Dictionary in parts_of(thing):
		if thing.get("shine", false):
			_shine(load(part.image), sharp_origins()[part.image.get_file().get_basename()], spot)
			continue
		var id: String = part.image.get_file().get_basename()
		var shadow: String = part.image.get_basename() + "_shadow.png"
		# A part may stand on less ground than the whole, like the side curtain of a tent.
		var ground_box: Array = part.get("space", thing.space)
		var space := Rect2(ground_box[0], ground_box[1], ground_box[2] - ground_box[0], ground_box[3] - ground_box[1])
		var picture: String = part.image
		if is_only_sharp(part.image):
			sharp = true
		elif sharp:
			picture = SHARP_FOLDER + id + ".png"
		if sharp:
			shadow = SHARP_FOLDER + id + "_shadow.png"
		var known := sharp_origins() if sharp else origins()
		if known.has(id + "_shadow"):
			# Shadows are soft, so they are never larger.
			_lay(shadows, load(shadow), known[id + "_shadow"], spot)
		if thing.get("flat", false):
			_lay(ground, load(picture), known[id], spot, SHARP_DETAIL if sharp else 1)
		else:
			_stand(load(picture), known[id], spot, space, part.get("sort", "middle"), SHARP_DETAIL if sharp else 1, part.get("foot", thing.get("foot", [])))


static func _lay(layer: Node2D, texture: Texture2D, pixel: Array, spot: Vector2, detail := 1) -> void:
	var sprite := Sprite2D.new()
	sprite.texture = texture
	sprite.centered = false
	sprite.position = spot - Vector2(pixel[0], pixel[1])
	_shrink(sprite, detail)
	layer.add_child(sprite)


## Shows a picture with more than one pixel for each of the game's at its right size.
static func _shrink(sprite: Sprite2D, detail: int) -> void:
	if detail > 1:
		sprite.scale = Vector2.ONE / detail
		sprite.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


## All sizes here are in the game's pixels, of which each may be several in the picture.
func _stand(texture: Texture2D, pixel: Array, spot: Vector2, space: Rect2, sort: String, detail := 1, foot := []) -> void:
	var origin := Vector2(pixel[0], pixel[1])
	var size := texture.get_size() / detail
	var piece := Node2D.new()
	piece.y_sort_enabled = true
	add_child(piece)
	var left := -origin.x
	while left < size.x - origin.x:
		var right := minf((floorf(left / STRIP) + 1.0) * STRIP, size.x - origin.x)
		var base := roundf(ground_line(space, (left + right) / 2.0, sort, foot))
		var strip := Sprite2D.new()
		strip.texture = texture
		strip.centered = false
		strip.region_enabled = true
		strip.region_rect = Rect2((left + origin.x) * detail, 0, (right - left) * detail, texture.get_height())
		strip.position = spot + Vector2(left, base)
		strip.offset.y = (-origin.y - base) * detail
		_shrink(strip, detail)
		piece.add_child(strip)
		left = right
	# Low things never hide enough of a character to matter.
	if origin.y > 90:
		_pieces.append({ "node": piece, "image": _image_of(texture), "corner": spot - origin, "reach": Rect2(spot - origin, size), "detail": detail, "spot": spot, "space": space, "sort": sort, "foot": foot })


static func _image_of(texture: Texture2D) -> Image:
	if not _images.has(texture):
		_images[texture] = texture.get_image()
	return _images[texture]


## How far down the screen a thing meets the ground, `x` pixels to the right of where it is placed.
## `foot` is for a thing that stands askew: the line [from x, from y, to x, to y] it stands on, in tiles.
static func ground_line(space: Rect2, x: float, sort: String, foot := []) -> float:
	if not foot.is_empty():
		var a := AreaMap.to_screen(Vector2(foot[0], foot[1]))
		var b := AreaMap.to_screen(Vector2(foot[2], foot[3]))
		if absf(a.x - b.x) < 1.0:
			return (a.y + b.y) / 2.0
		return lerpf(a.y, b.y, clampf((x - a.x) / (b.x - a.x), 0.0, 1.0))
	var across := clampf(x / (AreaMap.TILE.x / 2.0), space.position.x - space.end.y, space.end.x - space.position.y)
	var near := 2.0 * minf(space.end.x, across + space.end.y) - across
	var far := 2.0 * maxf(space.position.x, across + space.position.y) - across
	var line := { "front": near, "back": far, "middle": (near + far) / 2.0 }
	return line[sort] * AreaMap.TILE.y / 2.0


## Fades the parts that hide the player, who stands at `feet` on the screen. A roof all but
## goes away while the player is under it.
func uncover(feet: Vector2, delta: float) -> void:
	var inside := _indoors.has_area() and _indoors.has_point(AreaMap.to_grid(feet))
	for piece: Dictionary in _pieces:
		var node: Node2D = piece.node
		# Almost everything is nowhere near the player, and there is a forest of it.
		if node.modulate.a == 1.0 and not inside and not piece.reach.has_point(feet):
			continue
		var goal := INDOORS if inside else FADED if _hides(piece, feet) else 1.0
		if node.modulate.a != goal:
			node.modulate.a = move_toward(node.modulate.a, goal, delta * (1.0 - INDOORS) / FADE_SECONDS)


static func _hides(piece: Dictionary, feet: Vector2) -> bool:
	var image: Image = piece.image
	var at: Vector2 = feet - piece.corner
	if at.x < 0 or at.y < 0 or at.x >= piece.reach.size.x or at.y + WATCHED[-1].y >= piece.reach.size.y:
		return false
	if feet.y > piece.spot.y + ground_line(piece.space, feet.x - piece.spot.x, piece.sort, piece.foot):
		return false
	var hidden := 0
	for point: Vector2 in WATCHED:
		var pixel := Vector2i((at + point) * piece.detail)
		if Rect2i(Vector2i.ZERO, image.get_size()).has_point(pixel) and image.get_pixelv(pixel).a > 0.5:
			hidden += 1
	return hidden >= 2
