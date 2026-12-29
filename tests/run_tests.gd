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

	characters.folder = "user://test_characters"
	for old: Dictionary in characters.list():
		characters.delete(old.id)
	check(characters.name_problem("a") != "", "a too short name is refused")
	var made: Dictionary = characters.create("  Tester ", "class_1")
	check(characters.list() == [{ "id": made.id, "name": "Tester", "class": "class_1" }], "a character is saved and found again")
	check(characters.name_problem("tester") != "", "a duplicate name is refused")
	characters.delete(made.id)
	check(characters.list().is_empty(), "a deleted character is gone")

	print("%d failed" % failed)
	quit(1 if failed else 0)


func check(passed: bool, what: String) -> void:
	print(("ok    " if passed else "FAIL  ") + what)
	if not passed:
		failed += 1
