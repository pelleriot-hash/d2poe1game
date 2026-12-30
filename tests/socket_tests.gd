extends RefCounted
## Checks of sockets, gems, axioms and manifestations. Run by run_tests.gd.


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
	for id: String in ["vitae_axiom", "mortis_axiom", "ignis_axiom"]:
		bag.held = { "id": id }
		bag.click_grid("bag", bag.grids.bag[0].at)
	check.call(sword.inserts == ["vitae_axiom", "mortis_axiom"] and bag.grids.bag.size() == 1, "Axioms go into empty sockets, and no more than there are")
	check.call(bag.title(sword) == "Revenance", "the right Axioms in the right order make a manifestation")
	var gives := modifiers.for_character(sword)
	check.call(gives.life_on_kill == 10 and gives.vitality == 13 and modifiers.weapon(sword, items.short_sword).damage[1] > items.short_sword.damage[1],
			"Axioms and manifestation count %s" % [gives])
	check.call(modifiers.manifestation({ "id": "short_sword", "sockets": 2, "socket_type": "weapon", "inserts": ["mortis_axiom", "vitae_axiom"] }) == "", "the wrong order makes none")
	check.call(modifiers.manifestation(sword.merged({ "sockets": 3 }, true)) == "", "an empty socket left over makes none")
	check.call(modifiers.manifestation(sword.merged({ "rarity": "magic", "mods": [] })) == "", "an item with modifiers holds none")
	var hunter := CharacterStats.new(data.classes.northborn, data.stats)
	hunter.wear(gives, {})
	hunter.life = 1
	hunter.gain_on_kill()
	check.call(hunter.life == 11, "a kill gives life back")

	var saved := modifiers.clean(JSON.parse_string(JSON.stringify(sword)))
	check.call(modifiers.lines(saved) == modifiers.lines(sword) and bag.title(saved) == "Revenance", "sockets survive saving")
	check.call(modifiers.clean({ "id": "short_sword", "sockets": 2.0, "inserts": ["gone", "vitae_axiom"] }).inserts == ["vitae_axiom"], "an Axiom that no longer exists is left out")

	var tunic := { "id": "peasant_tunic", "sockets": 1 }
	bag.stats.level = 1
	bag.equipped = { "chest": tunic }
	bag.held = { "id": "radiant_ruby" }
	check.call(not bag.click_slot("chest") and not tunic.has("inserts"), "a worn item refuses a gem above the character's level")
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
	check.call(fine and socketed > 100 and inserts > 100, "gems, axioms and sockets drop (%d, %d)" % [inserts, socketed])
