class_name Wilds
## Makes a new wild area every time, from the "random" block of an area in data/areas.json.
## The result has the same layout as an area drawn by hand, so the rest of the game sees no difference.
##
## A road winds from the bridge through the hand-made places in data/places.json. The open land is
## everything near that road, with side clearings and ragged edges, and the rest is dead forest.

const TRIES := 40
## How far the open land reaches from the middle of the road, and how much noise adds or takes.
const WIDTH := 5.4
const RAGGED := 2.6
const ROAD := 0.85
const STREAM := "stream"
## No monsters this near to where the player arrives.
const SAFE := 13.0


## `chosen` makes the same area again. Without it, or when nothing good comes of it, another one is tried.
static func make(area: Dictionary, places: Dictionary, objects: Dictionary, chosen := randi(), ranks: Dictionary = {}) -> Dictionary:
	for i: int in TRIES:
		var made := _try(area, places, objects, chosen + i)
		if not made.is_empty():
			if not ranks.is_empty():
				_rank(made, ranks, chosen)
			return made
	push_error("No wild area could be made from the \"random\" block of %s." % area.name)
	return {}


## One map out of a hand-made town and the wild area beyond its bridge, so that there is nothing to load
## between them. The town stands to the right of the wild, which gets the stream and the bridge of its own.
static func join(town: Dictionary, town_id: String, wild: Dictionary, wild_id: String, places: Dictionary, objects: Dictionary,
		chosen := randi(), ranks: Dictionary = {}) -> Dictionary:
	# The town's bridge is where its road out leaves.
	var bridge := Vector2.ZERO
	for placed: Dictionary in town.objects:
		if placed.id == "bridge_deck":
			bridge = Vector2(placed.at[0], placed.at[1])
	for i: int in TRIES:
		var made := _try(wild, places, objects, chosen + i, town, bridge)
		if made.is_empty():
			continue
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
	push_error("The town %s could not be joined to its wild area." % town.name)
	return {}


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


static func _try(area: Dictionary, places: Dictionary, objects: Dictionary, chosen: int, town: Dictionary = {}, bridge := Vector2.ZERO) -> Dictionary:
	var rules: Dictionary = area.random
	var random := RandomNumberGenerator.new()
	random.seed = chosen
	var size := Vector2i(int(rules.size[0]), int(rules.size[1]))
	var gate := Vector2(size.x - 5.0, random.randi_range(24, size.y - 12))
	var arrive := gate - Vector2(4.4, 0)
	# With a town joined on, the map is big enough for both, and the town's bridge takes the place of the gate.
	var by := gate - bridge
	var town_ground := Rect2()
	var full := size
	if not town.is_empty():
		var town_size := Vector2(town.map[0].length(), town.map.size())
		if by.y < 0:
			return {}
		town_ground = Rect2(Vector2(gate.x, by.y), Vector2(by.x + town_size.x - gate.x, town_size.y))
		full = Vector2i(ceili(town_ground.end.x), maxi(size.y, ceili(town_ground.end.y)))
	var made := area.duplicate(true)
	made.erase("random")
	made.seed = chosen
	made.objects = _bridge(gate, full.y)
	made.monsters = []
	made.start = [arrive.x - 0.5, arrive.y - 0.5]
	made.exits = [{ "to": rules.back_to, "box": [gate.x - 1.2, gate.y - 1.6, gate.x + 3.0, gate.y + 1.6], "arrive": [arrive.x, arrive.y] }]

	# The places stand along the road from right to left, always on its far side, so that they open towards the viewer.
	var order: Array = rules.places.duplicate()
	for i: int in range(order.size() - 1, 0, -1):
		var j := random.randi_range(0, i)
		var kept: Variant = order[i]
		order[i] = order[j]
		order[j] = kept
	order.append(rules.last_place)
	var road: PackedVector2Array = [arrive + Vector2(3, 0), arrive, arrive - Vector2(3, 0)]
	var taken: Array[Rect2] = []
	var room := (arrive.x - 6.0) / order.size()
	for i: int in order.size():
		var place: Dictionary = places[order[i]]
		var extent := Vector2(place.size[0], place.size[1])
		var middle := arrive.x - 3.0 - room * (i + 0.5) + random.randf_range(-1.0, 1.0)
		var front := Vector2(maxf(middle, extent.x / 2.0 + 4.0), random.randf_range(extent.y + 4.0, size.y - 7.0))
		var ground := Rect2(front - Vector2(extent.x / 2.0, extent.y + 0.6), extent)
		for other: Rect2 in taken:
			if other.grow(2.0).intersects(ground):
				return {}
		taken.append(ground)
		# The road comes along the front and goes on past it, so that it doesn't run through the walls.
		road.append(front + Vector2(minf(extent.x / 2.0 + 1.0, room / 2.0), 1.6))
		road.append(front + Vector2(0, 1.2))
		if i < order.size() - 1:
			road.append(front + Vector2(-minf(extent.x / 2.0 + 1.0, room / 2.0), 1.6))
		for thing: Dictionary in place.objects:
			made.objects.append({ "id": thing.id, "at": [ground.position.x + thing.at[0], ground.position.y + thing.at[1]] })
		for exit: Dictionary in place.get("exits", []):
			var box: Array = exit.box
			made.exits.append({ "to": exit.to, "box": [ground.position.x + box[0], ground.position.y + box[1], ground.position.x + box[2], ground.position.y + box[3]],
					"arrive": [ground.position.x + exit.arrive[0], ground.position.y + exit.arrive[1]] })
		for monster: Dictionary in place.get("monsters", []):
			made.monsters.append({ "id": monster.id, "at": [ground.position.x + monster.at[0], ground.position.y + monster.at[1]] })
	var way := _curve(road)
	for ground: Rect2 in taken:
		for point: Vector2 in way:
			if ground.grow(0.5).has_point(point):
				return {}
	var waypoint := _waypoint(way, taken)
	if waypoint == Vector2.INF:
		return {}
	made.waypoint = [waypoint.x, waypoint.y]
	var clearings: Array[Vector3] = []
	for i: int in 7:
		var from := way[random.randi_range(way.size() / 8, way.size() - 1)]
		var at := from + Vector2.from_angle(random.randf() * TAU) * random.randf_range(4.0, 8.0)
		clearings.append(Vector3(at.x, at.y, random.randf_range(3.0, 5.5)))

	var noise := FastNoiseLite.new()
	noise.seed = chosen
	noise.frequency = 0.11
	var open := {}
	var from_road := {}
	for y: int in size.y:
		for x: int in size.x:
			var tile := Vector2i(x, y)
			var middle := Vector2(tile) + Vector2(0.5, 0.5)
			var away := INF
			for point: Vector2 in way:
				away = minf(away, middle.distance_squared_to(point))
			away = sqrt(away)
			from_road[tile] = away
			var rough := noise.get_noise_2dv(middle) * RAGGED * 2.0
			var is_open := away < WIDTH + rough
			for clearing: Vector3 in clearings:
				is_open = is_open or middle.distance_to(Vector2(clearing.x, clearing.y)) < clearing.z + rough * 0.5
			for ground: Rect2 in taken:
				is_open = is_open or ground.grow(1.6).has_point(middle)
			if (is_open or away < 2.5) and x >= 2 and y >= 2 and y < size.y - 2 and x < gate.x + 3.0:
				open[tile] = true

	made.map = _paint(area, places, order, taken, full, from_road, noise)
	var walkable := open.duplicate()
	var bare := taken.duplicate()
	bare.append(Rect2(waypoint, Vector2.ZERO).grow(1.2))
	if not town.is_empty():
		for y: int in range(int(town_ground.position.y), int(town_ground.end.y)):
			for x: int in range(int(town_ground.position.x), int(town_ground.end.x)):
				walkable[Vector2i(x, y)] = true
		bare.append(town_ground)
	made.solids = _closed(walkable, full)
	_plant(made, rules, objects, random, walkable, from_road, bare, gate, full)
	if not town.is_empty():
		_add_town(made, town, by, town_ground, waypoint)
		if town.get("sharp", false):
			made.sharp_from = gate.x - 3.0 # The stream and the bridge belong to the town's look.
	made.solids.append_array(Scenery.solids_of(made, objects))
	made.walls = Scenery.solids_of(made, objects, true)
	var map := AreaMap.new(made)
	# No monsters wait right beside the waypoint, for whoever arrives by it.
	var quiet := taken.duplicate()
	quiet.append(Rect2(waypoint, Vector2.ZERO).grow(3.0))
	if not _place_packs(made, rules, map, random, open, quiet, arrive):
		return {}
	# Everything that matters must be within reach.
	for ground: Rect2 in taken:
		if not _reaches(map, arrive, Vector2(ground.get_center().x, ground.end.y + 1.0)):
			return {}
	for exit: Dictionary in made.exits.slice(1):
		if not _reaches(map, arrive, Vector2(exit.arrive[0], exit.arrive[1])):
			return {}
	for monster: Dictionary in made.monsters:
		if not _reaches(map, arrive, Vector2(monster.at[0], monster.at[1])):
			return {}
	if not town.is_empty():
		var start: Array = made.zones.town.start
		if not _reaches(map, arrive, Vector2(start[0] + 0.5, start[1] + 0.5)):
			return {}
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


## A spot on the road about halfway, away from the places. Nothing grows on the 3 by 3 tiles around it.
static func _waypoint(way: PackedVector2Array, taken: Array[Rect2]) -> Vector2:
	var half := way.size() / 2
	for off: int in half / 2:
		for i: int in [half + off, half - off]:
			var tile := way[i].floor() + Vector2(0.5, 0.5)
			if taken.all(func(ground: Rect2) -> bool: return not ground.grow(3.0).has_point(tile)):
				return tile
	return Vector2.INF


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


## Trees around the open land, and grass, graves and so on in it.
static func _plant(made: Dictionary, rules: Dictionary, objects: Dictionary, random: RandomNumberGenerator, open: Dictionary, from_road: Dictionary,
		taken: Array[Rect2], gate: Vector2, size: Vector2i) -> void:
	var beyond := 9
	for y: int in range(-beyond, size.y + beyond):
		for x: int in range(-beyond, size.x + beyond):
			var tile := Vector2i(x, y)
			var at := Vector2(tile) + Vector2(random.randf_range(0.1, 0.9), random.randf_range(0.1, 0.9))
			if absf(at.x - gate.x) < 1.7 or absf(at.x - gate.x) < 6.0 and absf(at.y - gate.y) < 3.2:
				continue
			if open.has(tile):
				var in_place := false
				for ground: Rect2 in taken:
					in_place = in_place or ground.grow(0.8).has_point(at)
				if in_place or random.randf() > 0.21:
					continue
				var id := _pick(rules.scatter, random)
				if from_road.get(tile, INF) > 1.9 or not objects[id].has("solid"):
					made.objects.append({ "id": id, "at": [at.x, at.y] })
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


## Groups of monsters, spread over the open land. Each group is mostly of one kind.
static func _place_packs(made: Dictionary, rules: Dictionary, map: AreaMap, random: RandomNumberGenerator, open: Dictionary, taken: Array[Rect2], arrive: Vector2) -> bool:
	var tiles := open.keys()
	var middles: Array[Vector2] = []
	for i: int in 600:
		if middles.size() >= int(rules.packs):
			return true
		var at := Vector2(tiles[random.randi_range(0, tiles.size() - 1)]) + Vector2(0.5, 0.5)
		if at.distance_to(arrive) < SAFE or middles.any(func(other: Vector2) -> bool: return other.distance_to(at) < 7.0) \
				or taken.any(func(ground: Rect2) -> bool: return ground.grow(3.0).has_point(at)) or not _reaches(map, arrive, at):
			continue
		middles.append(at)
		var main := _pick(rules.monsters, random)
		var wanted := random.randi_range(int(rules.pack_size[0]), int(rules.pack_size[1]))
		var found := 0
		for j: int in 60:
			if found == wanted:
				break
			var id := main if random.randf() < 0.75 else _pick(rules.monsters, random)
			var spot := at + Vector2.from_angle(random.randf() * TAU) * random.randf_range(0.5, 2.4)
			if map.can_walk_straight(at, spot):
				found += 1
				made.monsters.append({ "id": id, "at": [spot.x, spot.y], "pack": middles.size() })
	return false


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
