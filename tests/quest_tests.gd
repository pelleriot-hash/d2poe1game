extends RefCounted
## Checks of quests: taking them, counting kills, handing them in and the log. Run by run_tests.gd.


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
	tests.check(quests.wants_player("merchant_1") and not quests.wants_player("merchant_2"), "only the giver of a new quest is marked")
	quests.killed("skeleton", "grave_fields")
	tests.check(quests.count("restless_dead") == 0, "kills before a quest is taken don't count")
	tests.check(quests.speak("restless_dead") == data.quests.restless_dead.texts.offer and quests.state("restless_dead") == Quests.ACTIVE, "a quest is taken")
	quests.killed("skeleton", "test_area")
	for i: int in 12:
		quests.killed("skeleton", "grave_fields")
	tests.check(quests.count("restless_dead") == 10 and quests.state("restless_dead") == Quests.READY, "kills in its area count, up to the goal")
	var again := Quests.new(data.quests)
	again.restore(JSON.parse_string(JSON.stringify(quests.to_save())))
	tests.check(again.state("restless_dead") == Quests.READY, "a quest is back after saving")
	again.restore({ "taken": { "gone": {}, "restless_dead": 3 } })
	tests.check(again.taken().is_empty(), "a damaged save is not a crash")


func check_game(tests: SceneTree, data: Node, characters: Node) -> void:
	var before_start: String = data.game.starting_area
	data.game.starting_area = "camp"
	var area: Node = load("res://scenes/area.tscn").instantiate()
	tests.root.add_child(area)
	await tests.process_frame
	var hud: Control = area.get_node("Interface/Hud")
	var smith: Npc = area._npcs.filter(func(npc: Npc) -> bool: return npc.id == "merchant_1")[0]
	tests.check(smith._mark.visible, "Nicklas has a ! over his head")
	hud.talk_to(smith)
	hud.npc_menu.quest_chosen.emit("restless_dead")
	tests.check(hud.npc_text.visible and not smith._mark.visible, "choosing the quest takes it")
	for i: int in 10:
		area.quests.killed("skeleton", "grave_fields")
	tests.check(smith._mark.visible, "the ! is back when the quest can be handed in")
	var gold: int = area.inventory.gold
	var level: int = area.stats.level
	hud.npc_menu.quest_chosen.emit("restless_dead")
	tests.check(area.inventory.gold > gold and area.stats.level > level, "handing in gives gold and XP")
	tests.check(characters.load_quests(characters.current.id).taken.restless_dead.done, "the finished quest is saved")
	hud.stop_talking()
	await press(tests, "quest_log")
	tests.check(hud.quest_window.visible and hud.quest_log._rows[0].visible and hud.quest_log._progress.text == "Completed", "the quest log opens with the quest")
	await press(tests, "stat_window")
	tests.check(hud.stat_window.visible and not hud.quest_window.visible, "the stat window takes the place of the log")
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
