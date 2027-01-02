extends RefCounted
## Checks of the quest: taking it, clearing the cellar, the rewards and the journal. Run by run_tests.gd.


func run(tests: SceneTree, data: Node, characters: Node) -> void:
	check_rules(tests, data)
	var before_folder: String = characters.folder
	var before_character: Dictionary = characters.current
	characters.folder = "user://quest_test"
	characters.current = characters.create("Quester%d" % (randi() % 100000), "northborn")
	await check_game(tests, data, characters)
	characters.delete(characters.current.id)
	characters.folder = before_folder
	characters.current = before_character


func check_rules(tests: SceneTree, data: Node) -> void:
	var quests := Quests.new(data.quests)
	tests.check(quests.wants_player("merchant_2") and not quests.wants_player("merchant_1"), "only the giver of a new quest is marked")
	tests.check(quests.speak("defiled_cellar") == data.quests.defiled_cellar.texts.offer and quests.state("defiled_cellar") == Quests.ACTIVE, "a quest is taken")
	quests.count_left("cathedral_cellar", 3)
	tests.check(quests.remaining("defiled_cellar") == 3 and quests.state("defiled_cellar") == Quests.ACTIVE, "it counts what is left")
	quests.count_left("cathedral_cellar", 0)
	tests.check(quests.state("defiled_cellar") == Quests.READY, "a cleared cellar completes it")
	tests.check(quests.reward_total("skill_points") == 0, "no reward before it is handed in")
	quests.speak("defiled_cellar")
	tests.check(quests.reward_total("skill_points") == 1 and quests.resets_left() == 1, "handing in gives a skill point and a reset")
	quests.use_reset()
	var again := Quests.new(data.quests)
	again.restore(JSON.parse_string(JSON.stringify(quests.to_save())))
	tests.check(again.state("defiled_cellar") == Quests.DONE and again.resets_left() == 0, "a used reset stays used after saving")
	again.restore({ "taken": { "restless_dead": { "count": 3 }, "defiled_cellar": 3 }, "resets_used": "x" })
	tests.check(again.taken().is_empty() and again.resets_used == 0, "a damaged save is not a crash")
	var early := Quests.new(data.quests)
	early.count_left("cathedral_cellar", 0)
	early.speak("defiled_cellar")
	tests.check(early.state("defiled_cellar") == Quests.READY, "a cellar cleared before the quest was taken counts")


func check_game(tests: SceneTree, data: Node, characters: Node) -> void:
	var before_start: String = data.game.starting_area
	data.game.starting_area = "camp"
	var area: Node = load("res://scenes/area.tscn").instantiate()
	tests.root.add_child(area)
	await tests.process_frame
	var hud: Control = area.get_node("Interface/Hud")
	var lucy: Npc = area._npcs.filter(func(npc: Npc) -> bool: return npc.id == "merchant_2")[0]
	tests.check(lucy._mark.visible, "Lucy has a ! over her head")
	hud.talk_to(lucy)
	hud.npc_menu.quest_chosen.emit("defiled_cellar")
	tests.check(hud.npc_text.visible and not lucy._mark.visible, "choosing the quest takes it")

	area.travel("grave_fields")
	var down: Array = area._area.exits.filter(func(exit: Dictionary) -> bool: return exit.to == "cathedral_nave")
	tests.check(down.size() == 1, "the Grave Fields have the door of the cathedral")
	area._take_road("cathedral_nave")
	var inside: Vector2 = area.player.grid_position
	var stairs_down: Array = area._area.exits[1].box
	var hole := Vector2((stairs_down[0] + stairs_down[2]) / 2.0, (stairs_down[1] + stairs_down[3]) / 2.0)
	tests.check(area.area_id == "cathedral_nave" and area.map.route(inside, hole)[-1].distance_to(hole) < 0.3, "the stairs down can be reached through the nave")
	check_rooms(tests, area, "Main Hall")
	area._take_road("cathedral_cellar")
	check_rooms(tests, area, "Cellar")
	var boss: Array = area.monsters.filter(func(monster: Monster) -> bool: return monster.rank == "boss")
	tests.check(area.area_id == "cathedral_cellar" and boss.size() == 1 and boss[0].title == "The Corrupted Priest", "the cellar has its mini boss")
	var lamps: Array = area.objects.find_children("*", "PointLight2D", true, false)
	tests.check(lamps.size() > 1 and lamps.all(func(lamp: PointLight2D) -> bool: return not lamp.enabled and lamp.is_in_group("lamps")),
			"every light is left to the light layer, which costs far less")
	tests.check(area._light_layer.darkness == Color(GameData.areas.cathedral_cellar.darkness), "which has the cellar's darkness")
	var from: Vector2 = area.player.grid_position
	var unreached: Array = area.monsters.filter(func(monster: Monster) -> bool:
		var way: PackedVector2Array = area.map.route(from, monster.grid_position)
		return way.is_empty() or way[-1].distance_to(monster.grid_position) > 0.5)
	tests.check(unreached.is_empty(), "every monster in the cellar can be reached")
	var up: Array = area._area.exits[0].box
	var stairs := Vector2((up[0] + up[2]) / 2.0, (up[1] + up[3]) / 2.0)
	tests.check(area.map.route(from, stairs)[-1].distance_to(stairs) < 0.3, "and so can the stairs back up")
	tests.check(not area.map.fits(Vector2(2.5, 30.5)), "the rock around the cellar is solid")
	for monster: Monster in area.monsters.duplicate():
		monster.take_hit(100000, monster.grid_position + Vector2(1, 0), false)
	await tests.process_frame
	tests.check(area.quests.state("defiled_cellar") == Quests.READY, "slaying them all completes the quest")

	area.travel("camp")
	lucy = area._npcs.filter(func(npc: Npc) -> bool: return npc.id == "merchant_2")[0]
	tests.check(lucy._mark.visible, "the ! is back when the quest can be handed in")
	var points: int = area.skills.unspent_points()
	hud.talk_to(lucy)
	hud.npc_menu.quest_chosen.emit("defiled_cellar")
	tests.check(area.skills.unspent_points() == points + 1, "handing in gives a free skill point")
	tests.check(characters.load_quests(characters.current.id).taken.defiled_cellar.done, "the finished quest is saved")
	area.stats.level = 5
	area.stats.spend("vitality")
	area.skills.restore({ "tab_1_skill_1": 2 })
	hud._close_text()
	tests.check(hud.npc_menu.box.get_children().any(func(child: Node) -> bool: return child is Button and child.text == "Reset character"), "Lucy offers the reset")
	hud.npc_menu.full_reset_chosen.emit()
	hud.question.answer(true)
	tests.check(area.stats.spent.vitality == 0 and area.skills.spent_points() == 0 and area.quests.resets_left() == 0, "it takes back stat and skill points, once")
	hud.stop_talking()
	await press(tests, "quest_journal")
	tests.check(hud.quest_window.visible and hud.quest_log._rows[0].visible and hud.quest_log._progress.text == "Completed", "the journal opens with the quest")
	await press(tests, "stat_window")
	tests.check(hud.stat_window.visible and not hud.quest_window.visible, "the stat window takes the place of the journal")
	area.queue_free()
	await tests.process_frame
	data.game.starting_area = before_start


func press(tests: SceneTree, action: String) -> void:
	for down: bool in [true, false]:
		var event := InputEventAction.new()
		event.action = action
		event.pressed = down
		tests.root.push_input(event)
	await tests.process_frame


## Everything in a room of the cathedral that can be walked to, and things that stand askew.
func check_rooms(tests: SceneTree, area: Node, name: String) -> void:
	var from: Vector2 = area.player.grid_position
	tests.check(area.map.fits(from), "the character arrives on open floor in the %s" % name)
	var stuck: Array = area.monsters.filter(func(monster: Monster) -> bool: return not area.map.fits(monster.grid_position))
	tests.check(stuck.is_empty(), "no monster in the %s stands inside something" % name)
	var unreached: Array = area.monsters.filter(func(monster: Monster) -> bool:
		var way: PackedVector2Array = area.map.route(from, monster.grid_position)
		return way.is_empty() or way[-1].distance_to(monster.grid_position) > 0.5)
	tests.check(unreached.is_empty(), "every monster in the %s can be reached" % name)
	for exit: Dictionary in area._area.exits:
		var door: Vector2 = area._box_of(exit).get_center()
		var way: PackedVector2Array = area.map.route(from, door)
		tests.check(not way.is_empty() and area._box_of(exit).has_point(way[-1]), "the way from the %s to %s is open" % [name, exit.to])
		tests.check(not area._box_of(exit).has_point(Vector2(exit.arrive[0], exit.arrive[1])), "and whoever comes from there doesn't go straight back")
	tests.check(Scenery.ground_line(Rect2(-1, -1, 2, 2), 0.0, "middle", [-1, -0.5, 1, 0.5]) == 0.0, "a thing that stands askew is sorted by the line it stands on")
