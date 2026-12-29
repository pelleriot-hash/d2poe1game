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
	check(no_classes.size() == 6, "an empty class is reported, not a crash")

	check(data.starting_classes(data.classes) == ["northborn"], "Northborn is the only class offered for a new character")
	check(data.classes.northborn.subclasses.size() == 3, "Northborn has its three subclasses")
	var odd: Dictionary = data.classes.duplicate(true)
	odd.northborn.subclasses.viking.erase("name")
	check(data.validate(data.game, odd, data.areas).size() == 1, "a subclass without a name is reported")
	odd = data.classes.duplicate(true)
	odd.northborn.hidden = true
	check(data.validate(data.game, odd, data.areas).size() == 1, "hiding every class is reported")

	odd = data.classes.duplicate(true)
	odd.northborn.attributes.erase("charisma")
	check(data.validate(data.game, odd, data.areas).size() == 1, "a class without one of the attributes is reported")
	check(data.validate_stats(data.stats).is_empty(), "the stat rules have no problems")
	check(not data.validate_stats({}).is_empty(), "missing stat rules are reported, not a crash")

	var stats: RefCounted = load("res://scripts/character_stats.gd").new(data.classes.northborn, data.stats)
	check(stats.attributes == { "strength": 20, "dexterity": 18, "vitality": 20, "energy": 10, "charisma": 12, "intelligence": 12 },
			"Northborn starts with WB's attributes")
	check(stats.level == 1 and stats.xp == 0 and stats.xp_to_next_level() > 0, "a new character is level 1 with no XP")
	check(stats.life == stats.max_life() and stats.mana == stats.max_mana(), "a character starts with full life and mana")
	var life: int = stats.max_life()
	var mana: int = stats.max_mana()
	stats.attributes.vitality += 1
	check(stats.max_life() == life + int(data.stats.life_per_vitality) and stats.max_mana() == mana, "vitality raises life only")
	stats.attributes.energy += 1
	check(stats.max_mana() == mana + int(data.stats.mana_per_energy), "energy raises mana")
	stats.wear({ "armour": 5, "vitality": 2 })
	check(stats.total("armour") == int(data.stats.starting_bonuses.armour) + 5, "worn items add to bonuses")
	check(stats.max_life() == life + 3 * int(data.stats.life_per_vitality), "worn items add to attributes")
	stats.life = stats.max_life()
	stats.wear({})
	check(stats.life == stats.max_life(), "life drops to the new maximum when an item comes off")
	await check_interface(data, characters)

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


## Opens the test area and presses real keys and buttons in it.
func check_interface(data: Node, characters: Node) -> void:
	characters.current = { "id": "test", "name": "Tester", "class": "northborn" }
	var area: Node = load("res://scenes/area.tscn").instantiate()
	root.add_child(area)
	await process_frame
	var window: Control = area.get_node("Interface/Hud/StatWindow")
	var life: Control = area.get_node("Interface/Hud/LifeGlobe")
	var mana: Control = area.get_node("Interface/Hud/ManaGlobe")
	check(life.maximum == area.stats.max_life() and mana.maximum == area.stats.max_mana(), "the globes show the character's life and mana")
	check(life.get_global_rect().end.x < mana.get_global_rect().position.x, "life is on the left and mana on the right")
	area.stats.life -= 10
	await process_frame
	check(life.amount == area.stats.life, "the life globe follows the character's life")
	check(not window.visible, "the stat window starts closed")
	await press_key(KEY_C)
	check(window.visible, "C opens the stat window")
	area.stats.wear({ "armour": 5 })
	await process_frame
	await process_frame
	check(window._values["Armour"].text == "5" and window._values["Block"].text == "0%", "the stat window shows armour from worn items")
	check(window.get_global_rect().end.x < root.get_visible_rect().get_center().x - 30.0, "the stat window leaves the character in view")
	check(await click_reaches_ground(area, Vector2(900, 300)), "clicking the ground walks")
	check(not await click_reaches_ground(area, window.get_global_rect().get_center()), "clicking the stat window does not walk")
	check(not await click_reaches_ground(area, life.global_position + life.middle), "clicking a globe does not walk")
	check(not life._has_point(Vector2(4, 4)) and life._has_point(Vector2(113, 60)), "a globe's statue catches clicks, the space around it does not")
	check_following(area.player)
	await press_key(KEY_ESCAPE)
	check(not window.visible and not paused, "Esc closes the stat window first")
	await press_key(KEY_C)
	await press_key(KEY_C)
	check(not window.visible, "C closes the stat window again")
	await press_key(KEY_ESCAPE)
	await press_key(KEY_C)
	check(paused and not window.visible, "C does nothing while the menu is open")
	paused = false
	area.queue_free()
	await process_frame


## Plays held-mouse movement frame by frame. The camera follows the character, so
## a cursor that stays still on the screen keeps the same offset from it.
func check_following(player: Node2D) -> void:
	player.set_process(false)
	for fps: int in [30, 60, 144]:
		var stops := 0
		for degrees: int in range(0, 360, 15):
			for tiles: float in [0.25, 0.4, 0.7, 1.5]:
				player.stop()
				player.grid_position = Vector2(9.0, 12.4)
				stops += hold(player, Vector2.from_angle(deg_to_rad(degrees)) * tiles, 0.25, fps)
		check(stops == 0, "holding the mouse close runs without stopping at %d fps (%d stops)" % [fps, stops])

		# The cursor sweeps from one side of the character, over it, to the other.
		player.stop()
		player.grid_position = Vector2(8.0, 12.4)
		stops = hold(player, Vector2(1, 0), 0.3, fps)
		for i: int in int(0.3 * fps):
			stops += hold(player, Vector2(1.0 - 2.0 * i / (0.3 * fps), 0.0), 1.0 / fps, fps)
		stops += hold(player, Vector2(-1, 0), 0.3, fps)
		check(stops == 0, "reversing over the character has no stop at %d fps (%d stops)" % [fps, stops])

	hold(player, Vector2(0.05, 0.05), 0.5, 60)
	check(not player.is_walking(), "a cursor resting on the feet stops the character")
	player.go_to(AreaMap.to_screen(player.grid_position + Vector2(0.3, 0.0)))
	var goal: Vector2 = player.grid_position + Vector2(0.3, 0.0)
	for i: int in 30:
		player._process(1.0 / 60.0)
	check(player.grid_position.distance_to(goal) < 0.001, "a click close by makes a small, exact move")

	# From all over the map, following must always end up as close as a route does.
	seed(3)
	var stuck := 0
	for i: int in 60:
		var from := Vector2(randf_range(1, 17), randf_range(1, 15))
		var to := Vector2(randf_range(1, 17), randf_range(1, 15))
		if not player.map.fits(from) or not player.map.fits(to):
			continue
		player.stop()
		player.grid_position = from
		for frame: int in 60 * 12:
			player.follow(AreaMap.to_screen(to), 1.0 / 60.0)
			player._process(1.0 / 60.0)
		if player.grid_position.distance_to(to) > player.ON_FEET * 2.0:
			stuck += 1
	check(stuck == 0, "following a spot never gets stuck on the way (%d stuck)" % stuck)
	player.stop()
	player.set_process(true)


## Holds the cursor at an offset in tiles. Returns the frames without movement.
func hold(player: Node2D, offset: Vector2, seconds: float, fps: int) -> int:
	var still := 0
	for i: int in maxi(1, roundi(seconds * fps)):
		var before: Vector2 = player.grid_position
		player.follow(AreaMap.to_screen(before + offset), 1.0 / fps)
		player._process(1.0 / fps)
		if player.grid_position.distance_to(before) < 0.001 or player.sprite.frame_coords.x == 0:
			still += 1
	return still


func press_key(key: Key) -> void:
	for down: bool in [true, false]:
		var event := InputEventKey.new()
		event.keycode = key
		event.physical_keycode = key
		event.pressed = down
		root.push_input(event)
	await process_frame


func click_reaches_ground(area: Node, at: Vector2) -> bool:
	var reached := false
	for down: bool in [true, false]:
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_LEFT
		event.position = at
		event.global_position = at
		event.pressed = down
		root.push_input(event, true)
		reached = reached or area._holding
	area.player.stop()
	await process_frame
	return reached


func check(passed: bool, what: String) -> void:
	print(("ok    " if passed else "FAIL  ") + what)
	if not passed:
		failed += 1
