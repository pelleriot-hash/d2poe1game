extends RefCounted
## Checks of the starting camp: its scenery, collision and drawing order. Run by run_tests.gd.


func run(tests: SceneTree, data: Node, characters: Node) -> void:
	var check: Callable = tests.check
	var camp: Dictionary = data.areas.camp
	var odd: Dictionary = data.areas.duplicate(true)
	odd.camp.objects[0].id = "castle"
	check.call(data.validate_objects(data.objects, odd).size() == 1, "an unknown object in an area is reported")
	odd = data.objects.duplicate(true)
	odd.torch.solid = [[0.2, 0.0, 0.1, 1.0]]
	odd.campfire.fire.erase("light")
	check.call(data.validate_objects(odd, data.areas).size() == 2, "wrong objects are reported")

	check.call(lacking(camp, data.objects).is_empty(), "everything in the camp has its sharper pictures %s" % [lacking(camp, data.objects)])
	var joined: Dictionary = data.make_area(data.host_of("camp"))
	var deck: Dictionary = joined.objects.filter(func(placed: Dictionary) -> bool: return placed.id == "bridge_deck")[0]
	check.call(is_equal_approx(joined.sharp_from, deck.at[0] - 3.0), "the sharper look begins at the bridge")

	var began := Time.get_ticks_usec()
	var map := AreaMap.new(camp)
	var took := (Time.get_ticks_usec() - began) / 1000.0
	check.call(took < 250.0, "the camp's map is built quickly (%.0f ms)" % took)
	var start := Vector2(camp.start[0] + 0.5, camp.start[1] + 0.5)
	for someone: Dictionary in camp.npcs + camp.targets:
		var at := Vector2(someone.at[0], someone.at[1])
		check.call(reaches(map, start, at), "%s can be reached in the camp" % someone.id)
	check.call(reaches(map, start, Vector2(3.5, 14.0)), "the bridge can be walked on")
	# Inside Lucy's tent, at the table's left end, its side curtain is behind the character.
	var curtain: Array = data.objects.mystic_tent.parts.filter(func(part: Dictionary) -> bool: return part.image.ends_with("mystic_left.png"))[0].space
	var side := Rect2(curtain[0], curtain[1], curtain[2] - curtain[0], curtain[3] - curtain[1])
	for inside: Vector2 in [Vector2(-1.25, 0.6), Vector2(-1.2, 1.0), Vector2(-1.4, -0.3)]:
		var seen := AreaMap.to_screen(inside)
		check.call(seen.y > Scenery.ground_line(side, seen.x, "middle"), "the tent's curtain is behind someone at %s" % inside)
	# Beyond this box the camp ends: whoever enters it goes to the wild area.
	var exit: Rect2 = load("res://scripts/area.gd")._box_of(camp.exits[0])
	check.call(reaches(map, start, exit.get_center()), "the wild area can be reached over the bridge")
	map.block(exit.grow(-AreaMap.BODY))
	var escaped: Array[Vector2] = []
	for i: int in range(0, 44, 2):
		for spot: Vector2 in [Vector2(i + 0.5, 0.5), Vector2(i + 0.5, 29.5), Vector2(0.5, i + 0.5), Vector2(43.5, i + 0.5)]:
			if map.fits(spot) and reaches(map, start, spot):
				escaped.append(spot)
	check.call(escaped.is_empty(), "nobody can walk out of the camp %s" % [escaped])

	seed(11)
	var slowest := 0.0
	for i: int in 40:
		var from := Vector2(randf_range(10.5, 37.5), randf_range(4.5, 25.5))
		if map.fits(from):
			began = Time.get_ticks_usec()
			map.route(from, Vector2(randf_range(10.5, 37.5), randf_range(4.5, 25.5)))
			slowest = maxf(slowest, (Time.get_ticks_usec() - began) / 1000.0)
	check.call(slowest < 25.0, "finding a way through the camp is quick (at most %.1f ms)" % slowest)

	var wrong := wrongly_drawn(data.objects)
	check.call(wrong.is_empty(), "characters are drawn on the right side of things %s" % [wrong])
	await check_fading(tests, camp, data, characters)


func reaches(map: AreaMap, from: Vector2, to: Vector2) -> bool:
	var way := map.route(from, to)
	return not way.is_empty() and way[-1].is_equal_approx(to)


## Whoever touches a thing from the far side must be drawn behind it, and from the near side in front.
func wrongly_drawn(objects: Dictionary) -> Array[String]:
	var wrong: Array[String] = []
	for id: String in objects:
		var thing: Dictionary = objects[id]
		if thing.get("flat", false) or thing.has("parts") or thing.has("foot") or thing.get("solid", []).is_empty():
			continue
		var space := Rect2(thing.space[0], thing.space[1], thing.space[2] - thing.space[0], thing.space[3] - thing.space[1])
		var solid := Scenery.solids_of({ "objects": [{ "id": id, "at": [0.0, 0.0] }] }, objects)
		var all := solid[0]
		for box: Rect2 in solid:
			if space.has_point(box.get_center()): # Not the shafts of a cart, which lie too low to matter.
				all = all.merge(box)
		all = all.grow(AreaMap.BODY)
		for along: float in [0.2, 0.5, 0.8]:
			var middle := all.position + all.size * along
			for near: bool in [true, false]:
				var edge := all.end if near else all.position
				for spot: Vector2 in [Vector2(middle.x, edge.y), Vector2(edge.x, middle.y)]:
					var seen := AreaMap.to_screen(spot)
					if (seen.y > Scenery.ground_line(space, seen.x, "middle")) != near and not id in wrong:
						wrong.append(id)
	return wrong


## The pictures of the sharper look that are missing for things in the camp.
static func lacking(camp: Dictionary, objects: Dictionary) -> Array[String]:
	var found: Array[String] = []
	for placed: Dictionary in camp.objects:
		for picture: String in Scenery.parts_of(objects[placed.id]).map(func(part: Dictionary) -> String: return part.image) + [objects[placed.id].get("open_image", "")]:
			if picture == "":
				continue
			var id := picture.get_file().get_basename()
			if not (Scenery.sharp_origins().has(id) and ResourceLoader.exists(Scenery.SHARP_FOLDER + id + ".png")) and not id in found:
				found.append(id)
	return found


func check_fading(tests: SceneTree, camp: Dictionary, data: Node, characters: Node) -> void:
	characters.current = { "id": "test", "name": "Tester", "class": "northborn" }
	data.game.starting_area = "camp"
	var area: Node = load("res://scenes/area.tscn").instantiate()
	tests.root.add_child(area)
	await tests.process_frame
	var stable: Scenery
	for i: int in area._area.objects.size():
		if area._area.objects[i].id == "stable":
			stable = area._scenery[i]
	var roof: Node2D = stable._pieces[-1].node
	for i: int in 60:
		stable.uncover(AreaMap.to_screen(area.town_offset() + Vector2(34.6, 11.8)), 0.05)
	tests.check(roof.modulate.a < 0.5, "the stable's roof fades when the character is under it")
	for i: int in 60:
		stable.uncover(AreaMap.to_screen(area.town_offset() + Vector2(34.4, 13.4)), 0.05)
	tests.check(roof.modulate.a == 1.0, "and is solid again when the character is in front")
	var smithy: Scenery = area._scenery.filter(func(thing: Scenery) -> bool: return thing._indoors.has_area())[0]
	var placed := smithy._indoors.get_center()
	var top: Node2D = smithy._pieces[-1].node
	for i: int in 60:
		smithy.uncover(AreaMap.to_screen(placed), 0.05)
	tests.check(top.modulate.a < 0.2, "the smithy's roof turns see-through when the character walks in")
	for i: int in 60:
		smithy.uncover(AreaMap.to_screen(placed + Vector2(0, 8)), 0.05)
	tests.check(top.modulate.a == 1.0, "and is solid again outside")
	# A picture with more pixels hides the same spots and is shown just as large.
	for i: int in area._area.objects.size():
		if area._area.objects[i].id == "cottage_side":
			var spot: Vector2 = Vector2(area._area.objects[i].at[0], area._area.objects[i].at[1])
			var cottage: Scenery = area._scenery[i]
			var walls: Dictionary = cottage._pieces[0]
			tests.check(walls.reach.size * Scenery.SHARP_DETAIL == Vector2(walls.image.get_size()), "a sharper picture is shown at its right size")
			tests.check(Scenery._hides(walls, AreaMap.to_screen(spot + Vector2(-3.0, -0.6))), "the sharper cottage hides someone behind it")
			tests.check(not Scenery._hides(walls, AreaMap.to_screen(spot + Vector2(0.8, 0.5))), "but nobody in front of it")
	area.queue_free()
	await tests.process_frame
