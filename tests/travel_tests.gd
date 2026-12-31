extends RefCounted
## Checks of waypoints, town portals and moving between areas. Run by run_tests.gd.


func run(tests: SceneTree, data: Node, characters: Node) -> void:
	check_waypoints(tests)
	var before_areas: Dictionary = data.areas
	var before_start: String = data.game.starting_area
	data.areas = before_areas.duplicate(true)
	# The plain test area plays the wild area.
	data.areas.test_area.waypoint = [3.0, 5.5]
	data.areas.test_area.erase("town")
	data.game.starting_area = "camp"
	var before_folder: String = characters.folder
	var before_character: Dictionary = characters.current
	characters.folder = "user://travel_test"
	characters.current = characters.create("Traveller%d" % (randi() % 100000), "northborn")
	var area: Node = load("res://scenes/area.tscn").instantiate()
	tests.root.add_child(area)
	await tests.process_frame
	await check_travel(tests, area, characters)
	await check_portal(tests, area)
	characters.delete(characters.current.id)
	area.queue_free()
	await tests.process_frame
	characters.folder = before_folder
	characters.current = before_character
	data.areas = before_areas
	data.game.starting_area = before_start


func check_waypoints(tests: SceneTree) -> void:
	var areas := {
		"town": { "name": "Town", "town": true, "waypoint": [1.0, 1.0] },
		"cave": { "name": "Cave" },
		"moor": { "name": "Moor", "waypoint": true },
		"desert": { "name": "Desert", "act": 2.0, "waypoint": true },
	}
	var one := Waypoints.new(areas)
	tests.check(one.is_found("town") and not one.is_found("moor"), "only the waypoint of a town is known from the start")
	tests.check(one.by_act() == { 1: ["town", "moor"], 2: ["desert"] }, "waypoints are listed by act, in order")
	tests.check(not one.find("cave") and one.find("moor") and not one.find("moor"), "a waypoint is found once")
	var again := Waypoints.new(areas)
	again.restore(JSON.parse_string(JSON.stringify(one.to_save())))
	tests.check(again.is_found("moor") and not again.is_found("desert"), "found waypoints are back after saving")
	again.restore({ "found": [3, {}, "gone"] })
	tests.check(not again.is_found("gone") and not again.is_found("moor"), "a damaged save is not a crash")


func check_travel(tests: SceneTree, area: Node, characters: Node) -> void:
	var hud: Control = area.get_node("Interface/Hud")
	var player: Player = area.player
	var camp_map: AreaMap = area.map
	tests.check(area._waypoint.lit, "the camp's waypoint burns from the start")
	player.arrive(area._waypoint.grid_position + Vector2(1.6, 1.2))
	await tests.process_frame
	await click(tests, area, area._waypoint.position)
	await tests.wait_for(hud.waypoint_window)
	var list: Node = hud.waypoint_view._list
	tests.check(hud.waypoint_window.visible and list.get_child_count() == 3, "clicking the waypoint walks there and opens the window")
	tests.check(list.get_node("camp").disabled and list.get_node("test_area").disabled, "here, and where no waypoint was found, can't be chosen")
	area._on_waypoint_chosen("test_area")
	tests.check(area.area_id == "camp", "nobody travels to a waypoint that wasn't found")
	await tests.press_key(KEY_ESCAPE)
	tests.check(not hud.waypoint_window.visible and not tests.paused, "Esc closes the window")

	area.drop_item({ "id": "short_sword" }, player.grid_position)
	var npc: Node2D = area._npcs[0]
	area.travel("test_area")
	await tests.process_frame
	tests.check(area.area_id == "test_area" and area.map != camp_map and player.map == area.map and player.get_parent() == area.objects, "the character goes to another area")
	tests.check(area.on_ground.is_empty() and not npc.is_inside_tree() and area.targets.size() == 1, "what was in the first one stays there")
	tests.check(area.get_node("Interface/AreaName").text == "Test Area" and player.speed > 0.0, "the name of the area is shown")
	tests.check(area.get_children().filter(func(child: Node) -> bool: return child is Node2D and not child is LightLayer).size() == 4, "only one area is in the scene")
	tests.check(not area._waypoint.lit, "a new waypoint is dark")
	player.arrive(area._waypoint.grid_position + Vector2(0.0, 1.6))
	await tests.process_frame
	await click(tests, area, area._waypoint.position)
	await tests.wait_for(hud.waypoint_window)
	tests.check(area._waypoint.lit and characters.load_waypoints(characters.current.id).found == ["test_area"], "touching it lights it and saves it")
	await tests.press_at(hud.waypoint_view._list.get_node("camp").get_global_rect().get_center())
	await tests.process_frame
	tests.check(area.area_id == "camp" and area.map == camp_map and not hud.waypoint_window.visible, "choosing the camp goes there")
	tests.check(player.grid_position.distance_to(area._waypoint.grid_position) < 0.1 and not player.is_walking() and not area._holding, "on its waypoint")
	tests.check(area.on_ground.size() == 1 and npc.is_inside_tree() and npc in area._npcs, "and everything is as it was left")


func check_portal(tests: SceneTree, area: Node) -> void:
	var player: Player = area.player
	var bag: Inventory = area.inventory
	bag.grids.bag.clear()
	bag.add({ "id": "town_portal_scroll", "count": 3 }, 0)
	var left := func() -> int: return bag.count(bag.find_usable("town_portal")) if not bag.find_usable("town_portal").is_empty() else 0
	await tests.press_key(KEY_B)
	tests.check(area._portal_end == null and left.call() == 3, "a scroll does nothing in town, and isn't used up")
	area.travel("test_area")
	player.arrive(Vector2(8.5, 12.5))
	await tests.process_frame
	await tests.press_key(KEY_B)
	var first: TownPortal = area._portal_end
	tests.check(first != null and left.call() == 2, "a scroll opens a portal")
	tests.check(first != null and area.map.can_walk_straight(player.grid_position, first.grid_position), "where the character can walk to")
	player.arrive(Vector2(12.5, 12.5))
	area._on_use_asked("town_portal", bag.find_usable("town_portal"))
	await tests.process_frame
	tests.check(area._portal_end != first and not is_instance_valid(first) and left.call() == 1, "a new one closes the old one")
	var at: Vector2 = area._portal_end.grid_position
	await tests.create_timer(TownPortal.OPEN_SECONDS).timeout
	await click(tests, area, area._portal_end.position - Vector2(0, 60))
	for i: int in 120:
		if area.area_id == "camp":
			break
		await tests.process_frame
	tests.check(area.area_id == "camp" and area._portal_end != null, "clicking it goes to the camp, where the other end stands")
	tests.check(player.grid_position.distance_to(area._portal_end.grid_position) < 0.5, "next to the character")
	area._go_through_portal()
	await tests.process_frame
	tests.check(area.area_id == "test_area" and player.grid_position.distance_to(at) < 0.5, "going back leads to where it was opened")
	tests.check(area._portal_end == null and area._portal.is_empty(), "and closes it")
	await tests.press_key(KEY_B)
	tests.check(left.call() == 0 and area._portal_end != null, "the last scroll works")
	area._on_waypoint_chosen("camp")
	tests.check(area._portal_end != null, "the end in the camp is also there for whoever arrives by waypoint")
	area.travel("test_area")
	await tests.press_key(KEY_B)
	tests.check(area._portal_end != null, "without a scroll, the open portal stays")


func click(tests: SceneTree, area: Node, spot: Vector2) -> void:
	await tests.press_at(area.get_viewport().get_canvas_transform() * spot)
