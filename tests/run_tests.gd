extends SceneTree
## Run with: godot --headless --path . -s res://tests/run_tests.gd

var failed := 0


func _initialize() -> void:
	await process_frame
	var data: Node = root.get_node("GameData")
	var characters: Node = root.get_node("Characters")

	check(data.errors.is_empty(), "shipped data has no problems: %s" % data.errors)

	var broken: Dictionary = data.areas.duplicate(true)
	broken.test_area.start = [0.0, 0.0]
	check(data.validate(data.game, data.classes, broken).size() == 1, "a blocked start is reported")
	broken = data.areas.duplicate(true)
	broken.test_area.map[3] = "#..#"
	check(data.validate(data.game, data.classes, broken).size() == 1, "an uneven map is reported")
	broken = data.areas.duplicate(true)
	broken.test_area.map[3] = "#?...............#"
	check(data.validate(data.game, data.classes, broken).size() == 1, "an unknown map symbol is reported")
	var no_classes: PackedStringArray = data.validate(data.game, { "x": {} }, data.areas)
	check(no_classes.size() == 5, "an empty class is reported, not a crash")

	check(data.starting_classes(data.classes) == ["northborn"], "Northborn is the only class offered for a new character")
	check(data.classes.northborn.subclasses.size() == 3, "Northborn has its three subclasses")
	var odd: Dictionary = data.classes.duplicate(true)
	odd.northborn.subclasses.viking.erase("name")
	check(data.validate(data.game, odd, data.areas).size() == 1, "a subclass without a name is reported")
	odd = data.classes.duplicate(true)
	odd.northborn.hidden = true
	check(data.validate(data.game, odd, data.areas).size() == 1, "hiding every class is reported")

	var map: RefCounted = load("res://scripts/area_map.gd").new(data.areas.test_area)
	var point := Vector2(3.2, 7.9)
	check(map.to_grid(map.to_screen(point)).is_equal_approx(point), "screen and tile positions convert both ways")
	seed(7)
	var open: Array[Vector2] = []
	while open.size() < 60:
		var p := Vector2(randf() * map.size.x, randf() * map.size.y)
		if map.fits(p):
			open.append(p)
	var clean := true
	var arrived := true
	for i: int in range(0, 60, 2):
		var here := open[i]
		for next: Vector2 in map.route(here, open[i + 1]):
			clean = clean and map.can_walk_straight(here, next)
			here = next
		arrived = arrived and here.is_equal_approx(open[i + 1])
	check(clean, "routes never pass through walls")
	check(arrived, "routes reach every open spot")
	var outside: PackedVector2Array = map.route(Vector2(4.5, 13.5), Vector2(-30, 50))
	check(outside.size() > 0 and map.fits(outside[-1]), "clicking outside walks to the nearest open spot")

	# The pillar at tile (3, 2) is 0.54 tiles wide.
	var pillar := Vector2(3.5, 2.5)
	var beside: PackedVector2Array = map.route(Vector2(5.5, 2.5), pillar)
	var gap: float = beside[-1].x - pillar.x - 0.27 - map.BODY
	check(gap >= 0.0 and gap < 0.01, "a character can stand right against a pillar (gap %.3f)" % gap)
	var below: Vector2 = map.route(Vector2(3.5, 4.5), pillar)[-1]
	check(below.y > pillar.y and absf(below.x - pillar.x) < 0.01, "clicking a pillar walks to its near side %s" % below)
	var wall: PackedVector2Array = map.route(Vector2(5.5, 2.5), Vector2(5.5, 0.5))
	gap = wall[-1].y - 1.0 - map.BODY
	check(gap >= 0.0 and gap < 0.01, "a character can stand right against a wall (gap %.3f)" % gap)
	var began := Time.get_ticks_usec()
	for i: int in 30:
		map.route(open[i], open[59 - i])
	var each := (Time.get_ticks_usec() - began) / 30000.0
	check(each < 8.0, "finding a route is quick (%.2f ms)" % each)

	var past_wall: Vector2 = map.route(Vector2(6.3, 9.0), Vector2(-3.7, -1.0))[-1]
	check(absf((past_wall.x - past_wall.y) - (6.3 - 9.0)) < 0.01, "running at a wall keeps a straight line %s" % past_wall)
	var along: Vector2 = map.route(Vector2(4.0, 1.0 + map.BODY), Vector2(9.0, -4.0))[-1]
	check(along.x > 8.5 and along.y < 1.3, "running into a wall slides along it %s" % along)

	var player: GDScript = load("res://scripts/player.gd")
	var up := Vector2(-1, -1)
	var right := Vector2(1, -1)
	var seen := func(way: Vector2, even: float) -> float:
		return map.to_screen(way.normalized()).length() * player.pace_factor(way, even)
	check(is_equal_approx(seen.call(up, 1.0), seen.call(right, 1.0)), "even_speed 1 looks equally fast up and sideways")
	check(is_equal_approx(seen.call(up, 0.0) * 2.0, seen.call(right, 0.0)), "even_speed 0 keeps the true ground speed")
	check(player.distance_from_body(Vector2(0, -60)) == 0.0, "a cursor on the body counts as close")
	check(player.distance_from_body(Vector2(120, 0)) > player.NEAR_STANDING, "a cursor well to the side does not")

	characters.folder = "user://test_characters"
	for old: Dictionary in characters.list():
		characters.delete(old.id)
	check(characters.name_problem("a") != "", "a too short name is refused")
	var made: Dictionary = characters.create("  Tester ", "northborn")
	check(characters.list() == [{ "id": made.id, "name": "Tester", "class": "northborn" }], "a character is saved and found again")
	check(characters.name_problem("tester") != "", "a duplicate name is refused")
	characters.delete(made.id)
	check(characters.list().is_empty(), "a deleted character is gone")

	print("%d failed" % failed)
	quit(1 if failed else 0)


func check(passed: bool, what: String) -> void:
	print(("ok    " if passed else "FAIL  ") + what)
	if not passed:
		failed += 1
