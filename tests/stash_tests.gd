extends RefCounted
## Checks of the stash in the camp: items, gold and the window. Run by run_tests.gd.


func check_rules(tests: SceneTree, data: Node) -> void:
	var stats: RefCounted = load("res://scripts/character_stats.gd").new(data.classes.northborn, data.stats)
	var make := func() -> RefCounted:
		var made: RefCounted = load("res://scripts/inventory.gd").new(data.inventory, data.items, ItemModifiers.new(data.modifiers, data.uniques))
		made.stats = stats
		return made
	var bag: RefCounted = make.call()
	seed(3)
	var rolled: Dictionary = load("res://scripts/item_roller.gd").new(data.items, data.modifiers, data.uniques).roll("short_sword", 20, "rare")
	bag.add(rolled, 1000)
	tests.check(bag.move("bag", 0, "stash") and bag.grids.bag.is_empty() and bag.grids.stash.size() == 1, "an item moves to the stash")
	tests.check(bag.worn_sum().is_empty(), "items in the stash give no bonuses")
	bag.stash_away(600)
	tests.check(bag.gold == 400 and bag.stash_gold == 600, "gold goes in the stash")
	bag.stash_away(-100)
	tests.check(bag.gold == 500 and bag.stash_gold == 500, "and comes out again")
	bag.stash_away(9999)
	tests.check(bag.gold == 0 and bag.stash_gold == 1000, "no more goes in than the character has")
	tests.check(bag.most_from_stash(300) == 300 and bag.most_from_stash(99999) == 1000, "no more comes out than can be carried")
	bag.gold = 5000
	bag.stash_gold = int(data.inventory.stash_gold) - 10
	tests.check(bag.most_to_stash() == 10, "the stash holds a limited amount of gold")
	bag.stash_gold = 700

	var saved: Dictionary = JSON.parse_string(JSON.stringify(bag.to_save()))
	var again: RefCounted = make.call()
	again.restore(saved)
	tests.check(again.gold == 5000 and again.stash_gold == 700, "both amounts of gold are saved")
	tests.check(again.grids.stash.size() == 1 and not rolled.mods.is_empty() \
			and again.describe(again.grids.stash[0].item) == bag.describe(rolled),
			"a stashed item keeps its bonuses when saved")
	saved.erase("stash")
	saved.erase("stash_gold")
	again = make.call()
	again.restore(saved)
	tests.check(again.stash_gold == 0 and again.grids.stash.is_empty(), "characters from before the stash start with an empty one")
	while bag.add({ "id": "two_handed_axe" }, 0):
		pass
	var full: int = bag.grids.bag.size()
	tests.check(not bag.move("stash", 0, "bag") and bag.grids.stash.size() == 1 and bag.grids.bag.size() == full, "nothing is lost when there is no room")

	var odd: Dictionary = data.objects.duplicate(true)
	odd.stash.erase("open_image")
	tests.check(data.validate_objects(odd, data.areas).size() == 1, "a stash without a picture of it open is reported")


## Opens the stash in the camp with real clicks.
func check_window(tests: SceneTree, data: Node, characters: Node) -> void:
	var before: String = data.game.starting_area
	data.game.starting_area = "camp"
	characters.current = { "id": "test", "name": "Tester", "class": "northborn" }
	var area: Node = load("res://scenes/area.tscn").instantiate()
	tests.root.add_child(area)
	await tests.process_frame
	var hud: Control = area.get_node("Interface/Hud")
	var view: Control = hud.stash_view
	var bag: RefCounted = area.inventory
	tests.check(area._stashes.size() == 1, "the camp has one stash")
	var chest: Node2D = area._stashes[0]
	seed(5)
	# The camp is part of one map with the wild, so it stands somewhere else than areas.json draws it.
	var by: Vector2 = area.town_offset()
	var in_camp := func(spot: Vector2) -> bool:
		var out: PackedVector2Array = area.map.route(spot, by + Vector2(16.5, 14.5))
		return not out.is_empty() and out[-1].is_equal_approx(by + Vector2(16.5, 14.5))
	var stuck: Array[Vector2] = []
	for i: int in 300:
		var from: Vector2 = by + Vector2(randf_range(10.5, 37.5), randf_range(4.5, 25.5)) if i < 150 \
				else chest.grid_position + Vector2(randf_range(-3.0, 3.0), randf_range(-3.0, 3.0))
		if not area.map.fits(from) or not in_camp.call(from):
			continue
		var way: PackedVector2Array = area.map.route(from, chest.spot_beside(area.map, from))
		if way.is_empty() or chest.distance_from(way[-1]) > area.STASH_DISTANCE:
			stuck.append(from)
	tests.check(stuck.is_empty(), "the stash can be reached from everywhere in the camp %s" % [stuck])
	area.player.grid_position = by + Vector2(23.0, 16.5)
	await tests.process_frame
	await tests.process_frame
	await click_chest(tests, area, chest)
	tests.check(area._going_to == chest and not hud.stash_window.visible, "clicking the stash walks to it first")
	await tests.wait_for(hud.stash_window)
	await tests.process_frame
	tests.check(hud.stash_window.visible and hud.inventory_window.visible and chest.is_open(), "it opens beside the inventory, with its lid up")
	await tests.press_key(KEY_C)
	tests.check(not hud.stash_window.visible and hud.stat_window.visible, "another window closes it")
	await click_chest(tests, area, chest)
	await tests.wait_for(hud.stash_window)
	tests.check(not hud.stat_window.visible, "the stat window makes room for it")

	var normal: Vector2i = tests.root.size
	for size: Vector2i in tests.root.get_node("Settings").SIZES:
		tests.root.size = size
		for i: int in 3:
			await tests.process_frame
		var rect: Rect2 = hud.stash_window.get_global_rect()
		var clear: bool = tests.root.get_visible_rect().encloses(rect)
		for other: String in ["InventoryWindow", "Bar/LifeGlobe", "Bar/ManaGlobe"]:
			clear = clear and not rect.intersects(hud.get_node(other).get_global_rect())
		tests.check(clear, "the stash window fits next to everything at %d x %d" % [size.x, size.y])
	tests.root.size = normal
	for i: int in 3:
		await tests.process_frame

	bag.add({ "id": "short_sword" }, 0)
	var carried: int = bag.grids.bag.size()
	var place := func(from: Control, grid: String) -> Vector2:
		var entry: Dictionary = bag.grids[grid][-1]
		return from.global_position + from._spaces_rect(grid, entry.at, entry.item).get_center()
	await tests.press_at(place.call(hud.inventory_view, "bag"), MOUSE_BUTTON_LEFT, true)
	tests.check(bag.grids.stash.size() == 1 and bag.grids.bag.size() == carried - 1, "Ctrl and click puts an item in the stash")
	await tests.press_at(place.call(view, "stash"), MOUSE_BUTTON_LEFT, true)
	tests.check(bag.grids.stash.is_empty() and bag.grids.bag.size() == carried, "and takes it out")
	var middle: Vector2 = view.global_position + view.grid_rect("stash").get_center()
	await tests.mouse(place.call(hud.inventory_view, "bag"), true)
	await tests.mouse(middle, false)
	tests.check(bag.held.is_empty() and bag.grids.stash.size() == 1, "an item can be dragged into the stash")
	await tests.mouse(place.call(view, "stash"), true)
	await tests.mouse(hud.inventory_view.global_position + hud.inventory_view.grid_rect("bag").end - Vector2(20, 60), false)
	tests.check(bag.held.is_empty() and bag.grids.stash.is_empty(), "and out of it")
	await tests.press_at(place.call(hud.inventory_view, "bag"))
	await tests.press_at(middle)
	tests.check(bag.held.is_empty() and bag.grids.stash.size() == 1, "or moved with two clicks")
	await tests.press_at(place.call(view, "stash"))
	await tests.press_key(KEY_ESCAPE)
	tests.check(not hud.stash_window.visible and bag.held.is_empty() and bag.grids.stash.size() == 1 and not tests.paused,
			"Esc closes the stash, and an item on the cursor goes back into it")

	await click_chest(tests, area, chest)
	await tests.wait_for(hud.stash_window)
	var ask: Control = hud.amount_question
	bag.gold = 500
	bag.stash_gold = 0
	await tests.press_at(view.global_position + view.button_rect(1).get_center())
	tests.check(not ask.visible, "no gold comes out of an empty stash")
	await tests.press_at(view.global_position + view.button_rect(0).get_center())
	tests.check(ask.visible and ask.amount.text == "500", "putting in gold starts with all of it")
	await type(tests, "12i0")
	tests.check(ask.amount.text == "120" and hud.inventory_window.visible, "only digits count, and letters don't close windows")
	await tests.press_key(KEY_ENTER)
	tests.check(not ask.visible and bag.gold == 380 and bag.stash_gold == 120, "Enter puts the gold in")
	await tests.press_at(view.global_position + view.button_rect(1).get_center())
	await type(tests, "9999")
	tests.check(ask.amount.text == "120", "not more than there is")
	await tests.press_key(KEY_ESCAPE)
	tests.check(not ask.visible and hud.stash_window.visible and bag.stash_gold == 120, "Esc only closes the question")
	await tests.press_at(view.global_position + view.button_rect(1).get_center())
	await tests.press_at(ask.find_child("Yes").get_global_rect().get_center())
	tests.check(bag.gold == 500 and bag.stash_gold == 0, "OK takes all of it out")
	await tests.press_at(view.global_position + view.button_rect(2).get_center())
	tests.check(not hud.stash_window.visible and not hud.inventory_window.visible, "Close closes everything")
	await tests.create_timer(StashChest.LID_SECONDS + 0.1).timeout
	tests.check(not chest.is_open(), "and the lid falls shut a moment later")
	await tests.press_key(KEY_I)
	tests.check(hud.inventory_view.quick_to == "", "Ctrl and click does nothing without the stash")
	area.queue_free()
	await tests.process_frame
	data.game.starting_area = before


func click_chest(tests: SceneTree, area: Node, chest: Node2D) -> void:
	await tests.press_at(area.get_viewport().get_canvas_transform() * chest._picture.get_center())


func type(tests: SceneTree, text: String) -> void:
	for letter: String in text:
		var event := InputEventKey.new()
		event.unicode = letter.unicode_at(0)
		event.keycode = OS.find_keycode_from_string(letter)
		event.pressed = true
		tests.root.push_input(event)
		await tests.process_frame
