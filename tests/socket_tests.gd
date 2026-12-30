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
	for id: String in ["mortis_axiom", "vitae_axiom", "ignis_axiom"]:
		bag.held = { "id": id }
		bag.click_grid("bag", bag.grids.bag[0].at)
	check.call(sword.inserts == ["mortis_axiom", "vitae_axiom"] and bag.grids.bag.size() == 1, "Axioms go into empty sockets, and no more than there are")
	check.call(bag.title(sword) == "Duality", "the right Axioms in the right order make a manifestation")
	var gives := modifiers.for_character(sword)
	check.call(gives.life_steal == 3 and gives.current_life_damage == 2 and gives.no_healing == 5 and gives.life_on_hit == 4 and modifiers.weapon(sword, items.short_sword).damage[1] > items.short_sword.damage[1],
			"Axioms and manifestation count %s" % [gives])
	check.call(modifiers.manifestation({ "id": "short_sword", "sockets": 2, "socket_type": "weapon", "inserts": ["vitae_axiom", "mortis_axiom"] }) == "duality", "Duality takes its Axioms in either order")
	check.call(modifiers.manifestation({ "id": "peasant_tunic", "sockets": 2, "socket_type": "chest", "inserts": ["vinculum_axiom", "ordo_axiom"] }) == "", "others want their order")
	check.call(modifiers.manifestation(sword.merged({ "sockets": 3 }, true)) == "", "an empty socket left over makes none")
	check.call(modifiers.manifestation(sword.merged({ "rarity": "magic", "mods": [] })) == "", "an item with modifiers holds none")
	var hunter := CharacterStats.new(data.classes.northborn, data.stats)
	hunter.wear(gives, {})
	hunter.life = 1
	hunter.steal_life(50)
	hunter.steal_life(50)
	check.call(hunter.life == 4 and hunter.current_life_damage(200) == 4, "life is stolen, and damage grows with the enemy's life")
	var monster := Monster.new(data.monsters.skeleton, Vector2.ZERO)
	monster.life = 1
	monster.stop_healing(5.0)
	monster.heal(5)
	check.call(monster.life == 1, "an enemy under Duality regains no life")
	monster.free()
	check.call(modifiers.effect_of(sword).kind == "embers" and modifiers.effect_of({ "id": "short_sword" }).is_empty(), "only a manifestation has an effect")
	var kinds: Array = data.sockets.manifestations.values().map(func(made: Dictionary) -> String: return made.effect.kind)
	check.call(kinds.size() == 2 and kinds[0] != kinds[1], "each manifestation has an effect of its own")
	var shown := bag.describe_lines(sword).map(func(line: Dictionary) -> String: return line.text)
	check.call("'Mortis · Vitae'" in shown and "Socketed (2)" in shown, "the tooltip names the Axioms %s" % [shown])
	bag.equipped = {}
	var window := TestWeapons.new()
	window.inventory = bag
	check.call(bag.try_out_item(window.sample("duality")) and bag.title(bag.equipped.weapon) == "Duality" and bag.equipped.weapon.id == "two_handed_axe",
			"the test window has a finished Duality axe")
	window.free()

	var saved := modifiers.clean(JSON.parse_string(JSON.stringify(sword)))
	check.call(modifiers.lines(saved) == modifiers.lines(sword) and bag.title(saved) == "Duality", "sockets survive saving")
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
	var vitae := { "id": "vitae_axiom" }
	check.call(roller.roll("vitae_axiom", 80, "rare") == vitae and roller.roll("vitae_axiom", 80, "magic") == vitae, "an Axiom never gets a rarity")
	check.call(modifiers.clean({ "id": "vitae_axiom", "rarity": "rare", "name": "Grim Bite", "mods": [] }) == vitae, "an Axiom saved with a rarity loses it")
	check.call(bag.title(vitae) == "Vitae" and bag.color(vitae) == Color(data.sockets.axiom_color), "an Axiom has its name and a colour of its own")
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
