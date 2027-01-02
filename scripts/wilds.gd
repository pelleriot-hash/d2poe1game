class_name Wilds
## Builds a wild area from the "field" block of an area in data/areas.json: a rectangle of open land with
## forest around it. Everything in it is put where that block and data/places.json say, so it is the same
## every time. The result has the same layout as an area drawn by hand, so the rest of the game sees no difference.
##
## The rectangle ends at the stream on its right, which is crossed by a bridge. Only which monsters
## are magic, rare or unique changes from time to time.

## How wide the road is from its middle.
const ROAD := 0.85
const STREAM := "stream"
## How far the forest is from the edge of the map.
const MARGIN := 3


## `chosen` only says which monsters are stronger than the others.
static func make(area: Dictionary, places: Dictionary, objects: Dictionary, chosen := randi(), ranks: Dictionary = {}) -> Dictionary:
	var made := _lay(area, places, objects)
	if not ranks.is_empty():
		_rank(made, ranks, chosen)
	return made


## One map out of a hand-made town and the wild area beyond its bridge, so that there is nothing to load
## between them. The town stands to the right of the wild, which gets the stream and the bridge of its own.
static func join(town: Dictionary, town_id: String, wild: Dictionary, wild_id: String, places: Dictionary, objects: Dictionary,
		chosen := randi(), ranks: Dictionary = {}) -> Dictionary:
	# The town's bridge is where its road out leaves.
	var bridge := Vector2.ZERO
	for placed: Dictionary in town.objects:
		if placed.id == "bridge_deck":
			bridge = Vector2(placed.at[0], placed.at[1])
	var made := _lay(wild, places, objects, town, bridge)
	if not ranks.is_empty():
		_rank(made, ranks, chosen)
	var zones: Dictionary = made.zones
	zones[town_id] = zones.town
	zones[wild_id] = zones.wild
	zones.erase("town")
	zones.erase("wild")
	for id: String in zones:
		var about: Dictionary = town if id == town_id else wild
		zones[id].name = about.name
		zones[id].subtitle = about.get("subtitle", "")
		zones[id].town = about.get("town", false)
	made.merge(zones[town_id], true)
	return made


static func _shifted(at: Array, by: Vector2) -> Array:
	return [at[0] + by.x, at[1] + by.y]


## Makes some packs magic or gives them a rare leader, and one monster of the last place unique.
## There is always at least one of each.
static func _rank(made: Dictionary, ranks: Dictionary, chosen: int) -> void:
	var random := RandomNumberGenerator.new()
	random.seed = chosen
	var packs := {}
	for monster: Dictionary in made.monsters:
		if monster.has("pack"):
			packs.get_or_add(monster.pack, []).append(monster)
	var number := 0
	for pack: Array in packs.values():
		var roll := random.randf() * 100.0
		if number == 1 or number > 1 and roll < ranks.rare_pack_chance:
			pack[0].rank = "rare"
			pack[0].powers = _powers(ranks, "rare", random)
		elif number == 0 or number > 1 and roll < ranks.rare_pack_chance + ranks.magic_pack_chance:
			var shared := _powers(ranks, "magic", random)
			for monster: Dictionary in pack:
				monster.rank = "magic"
				monster.powers = shared
		number += 1
	var named: Array = ranks.uniques.keys()
	var unique: String = named[random.randi_range(0, named.size() - 1)]
	for i: int in range(made.monsters.size() - 1, -1, -1):
		var monster: Dictionary = made.monsters[i]
		# The last of the monsters that stand in places is in the last place.
		if not monster.has("pack"):
			monster.id = ranks.uniques[unique].monster
			monster.rank = "unique"
			monster.unique = unique
			break


static func _powers(ranks: Dictionary, rank: String, random: RandomNumberGenerator) -> Array:
	var left: Array = ranks.powers.keys()
	var found := []
	for i: int in int(ranks.ranks[rank].powers):
		found.append(left.pop_at(random.randi_range(0, left.size() - 1)))
	return found


static func _lay(area: Dictionary, places: Dictionary, objects: Dictionary, town: Dictionary = {}, bridge := Vector2.ZERO) -> Dictionary:
	var rules: Dictionary = area.field
	# The same number every time, so the forest and the mud never change.
	var random := RandomNumberGenerator.new()
	random.seed = int(rules.seed)
	var size := Vector2i(int(rules.size[0]), int(rules.size[1]))
	var gate := Vector2(size.x - 5.0, rules.gate)
	var arrive := gate - Vector2(4.4, 0)
	# With a town joined on, the map is big enough for both, and the town's bridge takes the place of the gate.
	var by := gate - bridge
	var town_ground := Rect2()
	var full := size
	if not town.is_empty():
		var town_size := Vector2(town.map[0].length(), town.map.size())
		town_ground = Rect2(Vector2(gate.x, by.y), Vector2(by.x + town_size.x - gate.x, town_size.y))
		full = Vector2i(ceili(town_ground.end.x), maxi(size.y, ceili(town_ground.end.y)))
	var made := area.duplicate(true)
	made.erase("field")
	made.objects = _bridge(gate, full.y)
	made.monsters = []
	made.start = [arrive.x - 0.5, arrive.y - 0.5]
	made.exits = [{ "to": rules.back_to, "box": [gate.x - 1.2, gate.y - 1.6, gate.x + 3.0, gate.y + 1.6], "arrive": [arrive.x, arrive.y] }]
	made.waypoint = rules.waypoint.duplicate()

	var taken: Array[Rect2] = []
	var order: Array = []
	for placed: Dictionary in rules.places:
		var place: Dictionary = places[placed.id]
		var ground := Rect2(Vector2(placed.at[0], placed.at[1]), Vector2(place.size[0], place.size[1]))
		order.append(placed.id)
		taken.append(ground)
		for thing: Dictionary in place.objects:
			made.objects.append({ "id": thing.id, "at": _shifted(thing.at, ground.position) })
		for exit: Dictionary in place.get("exits", []):
			var box: Array = exit.box
			made.exits.append({ "to": exit.to, "box": _shifted(box.slice(0, 2), ground.position) + _shifted(box.slice(2), ground.position),
					"arrive": _shifted(exit.arrive, ground.position) })
		for monster: Dictionary in place.get("monsters", []):
			made.monsters.append({ "id": monster.id, "at": _shifted(monster.at, ground.position) })
	# Each pack stands in a loose ring around its spot.
	for i: int in rules.get("packs", []).size():
		var pack: Dictionary = rules.packs[i]
		for j: int in pack.monsters.size():
			var spot := Vector2(pack.at[0], pack.at[1]) + Vector2.from_angle(j * 2.4) * (0.5 + j * 0.25)
			made.monsters.append({ "id": pack.monsters[j], "at": [spot.x, spot.y], "pack": i + 1 })

	var points: PackedVector2Array = []
	for point: Array in rules.road:
		points.append(Vector2(point[0], point[1]))
	var way := _curve(points)
	var noise := FastNoiseLite.new()
	noise.seed = int(rules.seed)
	noise.frequency = 0.11
	var from_road := {}
	var open := {}
	var field := Rect2i(MARGIN, MARGIN, int(gate.x) - MARGIN, size.y - MARGIN * 2)
	for y: int in size.y:
		for x: int in size.x:
			var tile := Vector2i(x, y)
			var middle := Vector2(tile) + Vector2(0.5, 0.5)
			var away := INF
			for point: Vector2 in way:
				away = minf(away, middle.distance_squared_to(point))
			from_road[tile] = sqrt(away)
			# The land by the bridge reaches over the stream, which has its own sides.
			if field.has_point(tile) or absf(middle.y - gate.y) < 3.0 and x >= field.end.x and x < gate.x + 3.0:
				open[tile] = true

	made.map = _paint(area, places, order, taken, full, from_road, noise)
	var walkable := open.duplicate()
	var bare := taken.duplicate()
	bare.append(Rect2(Vector2(made.waypoint[0], made.waypoint[1]), Vector2.ZERO).grow(1.2))
	if not town.is_empty():
		for y: int in range(int(town_ground.position.y), int(town_ground.end.y)):
			for x: int in range(int(town_ground.position.x), int(town_ground.end.x)):
				walkable[Vector2i(x, y)] = true
		bare.append(town_ground)
	made.solids = _closed(walkable, full)
	_plant(made, rules, random, walkable, bare, gate, full)
	if not town.is_empty():
		_add_town(made, town, by, town_ground, Vector2(made.waypoint[0], made.waypoint[1]))
		if town.get("sharp", false):
			made.sharp_from = gate.x - 3.0 # The stream and the bridge belong to the town's look.
	made.solids.append_array(Scenery.solids_of(made, objects))
	made.walls = Scenery.solids_of(made, objects, true)
	return made


## Puts the town into the wild map, `by` this far from where it was drawn.
static func _add_town(made: Dictionary, town: Dictionary, by: Vector2, ground: Rect2, waypoint: Vector2) -> void:
	# The town's ground may name kinds that the wild doesn't have.
	var symbols := {}
	made.tiles = made.tiles.duplicate()
	for symbol: String in town.tiles:
		var kind: String = town.tiles[symbol].get("ground", "grass")
		var found := ""
		for other: String in made.tiles:
			if made.tiles[other].get("ground") == kind:
				found = other
		if found == "":
			found = symbol
			made.tiles[found] = town.tiles[symbol]
		symbols[symbol] = found
	for y: int in town.map.size():
		var row: String = made.map[int(by.y) + y]
		for x: int in town.map[y].length():
			# West of the stream is the wild's.
			var at := int(by.x) + x
			if at >= ground.position.x:
				row[at] = symbols[town.map[y][x]]
		made.map[int(by.y) + y] = row
	for placed: Dictionary in town.objects:
		var at := Vector2(placed.at[0], placed.at[1]) + by
		if at.x < ground.position.x + 0.5 or placed.id.begins_with("stream") or placed.id.begins_with("bridge"):
			continue
		made.objects.append({ "id": placed.id, "at": [at.x, at.y] })
	for list: String in ["npcs", "targets"]:
		made[list] = town.get(list, []).map(func(entry: Dictionary) -> Dictionary:
			return { "id": entry.id, "at": _shifted(entry.at, by) })
	for key: String in ["darkness", "rain", "act"]:
		if town.has(key):
			made[key] = town[key]
	made.exits = made.exits.slice(1)
	var home := { "box": [ground.position.x, ground.position.y, ground.end.x, ground.end.y], "start": _shifted(town.start, by) }
	for key: String in ["waypoint", "portal"]:
		if town.has(key):
			home[key] = _shifted(town[key], by)
	made.zones = { "town": home, "wild": { "start": made.start, "waypoint": [waypoint.x, waypoint.y] } }


static func _reaches(map: AreaMap, from: Vector2, to: Vector2) -> bool:
	if not map.fits(to):
		return false
	var way := map.route(from, to)
	return not way.is_empty() and way[-1].is_equal_approx(to)


## The stream with its bridge, as at the camp.
static func _bridge(gate: Vector2, height: int) -> Array:
	var found := []
	var y := gate.y - 8.0 * ceilf((gate.y + 20.0) / 8.0)
	while y < height + 24.0:
		found.append({ "id": "stream_bridged" if is_equal_approx(y, gate.y) else STREAM, "at": [gate.x, y] })
		y += 8.0
	found.append({ "id": "bridge_deck", "at": [gate.x, gate.y] })
	found.append({ "id": "bridge_far", "at": [gate.x, gate.y - 1.6] })
	found.append({ "id": "bridge_near", "at": [gate.x, gate.y + 1.6] })
	found.append({ "id": "brazier", "at": [gate.x - 2.75, gate.y - 2.15] })
	found.append({ "id": "brazier", "at": [gate.x - 2.75, gate.y + 2.15] })
	found.append({ "id": "bank_rocks1", "at": [gate.x - 1.45, gate.y + 2.8] })
	found.append({ "id": "bank_rocks2", "at": [gate.x + 1.4, gate.y - 2.9] })
	return found


## A smooth line through the points, as many points close together.
static func _curve(points: PackedVector2Array) -> PackedVector2Array:
	var found: PackedVector2Array = []
	for i: int in points.size() - 1:
		var before := points[maxi(i - 1, 0)]
		var after := points[mini(i + 2, points.size() - 1)]
		var steps := maxi(2, ceili(points[i].distance_to(points[i + 1]) / 0.7))
		for step: int in steps:
			found.append(points[i].cubic_interpolate(points[i + 1], before, after, float(step) / steps))
	found.append(points[-1])
	return found


static func _paint(area: Dictionary, places: Dictionary, order: Array, taken: Array[Rect2], size: Vector2i, from_road: Dictionary, noise: Noise) -> Array:
	var rows := []
	for y: int in size.y:
		var row := ""
		for x: int in size.x:
			var middle := Vector2(x + 0.5, y + 0.5)
			var is_dirt: bool = from_road.get(Vector2i(x, y), INF) < ROAD + noise.get_noise_2d(x * 3.0, y * 3.0) * 0.7
			for i: int in taken.size():
				for box: Array in places[order[i]].get("dirt", []):
					is_dirt = is_dirt or Rect2(box[0], box[1], box[2] - box[0], box[3] - box[1]).has_point(middle - taken[i].position)
			var is_mud: bool = noise.get_noise_2d(x * 2.0 + 500.0, y * 2.0) > (0.28 if is_dirt else 0.42)
			row += _symbol(area, "mud" if is_mud else ("dirt" if is_dirt else "grass"))
		rows.append(row)
	return rows


static func _symbol(area: Dictionary, kind: String) -> String:
	for symbol: String in area.tiles:
		if area.tiles[symbol].get("ground") == kind:
			return symbol
	return area.tiles.keys()[0]


## The forest, as few long boxes instead of one for each tile.
static func _closed(open: Dictionary, size: Vector2i) -> Array[Rect2]:
	var found: Array[Rect2] = []
	for y: int in size.y:
		var from := -1
		for x: int in size.x + 1:
			var closed := x < size.x and not open.has(Vector2i(x, y))
			if closed and from < 0:
				from = x
			elif not closed and from >= 0:
				found.append(Rect2(from, y, x - from, 1))
				from = -1
	return found


## The forest around the open land.
static func _plant(made: Dictionary, rules: Dictionary, random: RandomNumberGenerator, open: Dictionary,
		taken: Array[Rect2], gate: Vector2, size: Vector2i) -> void:
	var beyond := 9
	for y: int in range(-beyond, size.y + beyond):
		for x: int in range(-beyond, size.x + beyond):
			var tile := Vector2i(x, y)
			var at := Vector2(tile) + Vector2(random.randf_range(0.1, 0.9), random.randf_range(0.1, 0.9))
			if open.has(tile) or absf(at.x - gate.x) < 1.7 or absf(at.x - gate.x) < 6.0 and absf(at.y - gate.y) < 3.2 \
					or taken.any(func(ground: Rect2) -> bool: return ground.has_point(at)):
				continue
			# Thick at the edge, thinner where hardly anything can be seen.
			var near := _steps_to_open(tile, open, 6)
			if near > 6 or random.randf() > (0.55 if near <= 2 else 0.26):
				continue
			made.objects.append({ "id": _pick(rules.edge, random), "at": [at.x, at.y] })


static func _steps_to_open(tile: Vector2i, open: Dictionary, most: int) -> int:
	for ring: int in range(1, most + 1):
		for i: int in range(-ring, ring + 1):
			if open.has(tile + Vector2i(i, -ring)) or open.has(tile + Vector2i(i, ring)) \
					or open.has(tile + Vector2i(-ring, i)) or open.has(tile + Vector2i(ring, i)):
				return ring
	return most + 1


## One of the keys. The values say how likely each is.
static func _pick(chances: Dictionary, random: RandomNumberGenerator) -> String:
	var sum := 0.0
	for chance: float in chances.values():
		sum += chance
	var left := random.randf() * sum
	for id: String in chances:
		left -= chances[id]
		if left < 0.0:
			return id
	return chances.keys()[-1]
