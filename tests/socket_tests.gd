extends RefCounted
## Checks of sockets, gems, runes and vows. Run by run_tests.gd.


func run(tests: SceneTree, data: Node) -> void:
	var check: Callable = tests.check
	var items: Dictionary = data.items
	var modifiers := ItemModifiers.new(data.modifiers, data.uniques, data.sockets)
	var bag := Inventory.new(data.inventory, items, modifiers)
	bag.stats = CharacterStats.new(data.classes.northborn, data.stats)
	check.call(Sockets.validate(data.sockets, data.modifiers.effects).is_empty(), "sockets.json has no problems")
	check.call(not Sockets.validate({}, {}).is_empty(), "an empty sockets.json is reported, not a crash")

	var sword := { "id": "short_sword", "sockets": 2 }
	bag.add(sword, 0)
	for id: String in ["hesk_rune", "orun_rune", "vael_rune"]:
		bag.held = { "id": id }
		bag.click_grid("bag", bag.grids.bag[0].at)
	check.call(sword.inserts == ["hesk_rune", "orun_rune"] and bag.grids.bag.size() == 1, "runes go into empty sockets, and no more than there are")
	check.call(bag.title(sword) == "Vow of Embers", "the right runes in the right order make a vow")
	var numbers := modifiers.weapon(sword, items.short_sword)
	check.call(numbers.elements.fire == [11, 24] and numbers.damage[1] > items.short_sword.damage[1], "runes and vow change the weapon %s" % [numbers])
	check.call(modifiers.level_needed(sword) == 9, "an item asks for the level of its best rune")
	check.call(modifiers.vow({ "id": "short_sword", "sockets": 2, "socket_type": "weapon", "inserts": ["orun_rune", "hesk_rune"] }) == "", "the wrong order makes none")
	check.call(modifiers.vow(sword.merged({ "sockets": 3 }, true)) == "", "an empty socket left over makes none")
	check.call(modifiers.vow(sword.merged({ "rarity": "magic", "mods": [] })) == "", "an item with modifiers holds none")

	var saved := modifiers.clean(JSON.parse_string(JSON.stringify(sword)))
	check.call(modifiers.lines(saved) == modifiers.lines(sword) and bag.title(saved) == "Vow of Embers", "sockets survive saving")
	check.call(modifiers.clean({ "id": "short_sword", "sockets": 2.0, "inserts": ["gone", "vael_rune"] }).inserts == ["vael_rune"], "a rune that no longer exists is left out")

	var tunic := { "id": "peasant_tunic", "sockets": 1 }
	bag.stats.level = 1
	bag.equipped = { "chest": tunic }
	bag.held = { "id": "teyn_rune" }
	check.call(not bag.click_slot("chest") and not tunic.has("inserts"), "a worn item refuses a rune above the character's level")
	bag.held = { "id": "rough_ruby" }
	check.call(bag.click_slot("chest") and bag.held.is_empty() and bag.worn_sum().life == 10, "a gem goes into a worn item and counts")

	var roller := ItemRoller.new(items, data.modifiers, data.uniques, data.sockets)
	roller.random.seed = 11
	var socketed := 0
	var inserts := 0
	var fine := true
	for i: int in 3000:
		var item := roller.drop(20)
		if Sockets.is_insert(items[item.id]):
			inserts += 1
			fine = fine and items[item.id].level <= 20
		elif item.has("sockets"):
			socketed += 1
			fine = fine and item.sockets >= 1 and item.sockets <= Sockets.most(data.sockets, items[item.id]) and not item.has("unique")
	check.call(fine and socketed > 100 and inserts > 100, "gems, runes and sockets drop (%d, %d)" % [inserts, socketed])
