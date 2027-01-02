extends SceneTree
## Run with: godot --headless --path . -s res://tests/run_tests.gd

var failed := 0
## Loaded once the game runs: the scripts it pulls in name the autoloads, such as Sounds.
var item_tests: RefCounted


func _initialize() -> void:
	await process_frame
	item_tests = load("res://tests/item_tests.gd").new()
	var data: Node = root.get_node("GameData")
	var characters: Node = root.get_node("Characters")

	# The tests must not use or change the settings of whoever runs them.
	var settings: Node = root.get_node("Settings")
	settings.file = "user://test_settings.cfg"
	settings.reset_keys()

	check(data.errors.is_empty(), "shipped data has no problems: %s" % data.errors)
	item_tests.run(self, data)
	load("res://tests/socket_tests.gd").new().run(self, data)
	load("res://tests/sound_tests.gd").new().run(self)
	load("res://tests/gamble_tests.gd").new().run(self, data)
	await load("res://tests/camp_tests.gd").new().run(self, data, characters)
	await load("res://tests/menu_tests.gd").new().run(self, data, characters)
	await load("res://tests/wild_tests.gd").new().run(self, data, characters)
	await load("res://tests/subclass_tests.gd").new().run(self, data, characters)
	# The other tests walk around in the plain test area.
	data.game.starting_area = "test_area"
	# Many checks count hits by their numbers, so they are switched on here.
	check(not data.game.damage_numbers, "no damage numbers are shown")
	data.game.damage_numbers = true

	var broken: Dictionary = data.areas.duplicate(true)
	broken.test_area.start = [0.0, 0.0]
	check(data.validate(data.game, data.classes, broken).size() == 1, "a blocked start is reported")
	broken = data.areas.duplicate(true)
	broken.test_area.targets[0].id = "nobody"
	check(data.validate_targets(data.targets, broken).size() == 1, "an unknown target is reported")
	check(data.validate_targets({ "x": {} }, {}).size() == 1, "an empty target is reported, not a crash")
	broken = data.areas.duplicate(true)
	broken.test_area.map[3] = "#..#"
	check(data.validate(data.game, data.classes, broken).size() == 1, "an uneven map is reported")
	broken = data.areas.duplicate(true)
	broken.test_area.map[3] = "#?...............#"
	check(data.validate(data.game, data.classes, broken).size() == 1, "an unknown map symbol is reported")
	var no_classes: PackedStringArray = data.validate(data.game, { "x": {} }, data.areas)
	check(no_classes.size() == 11, "an empty class is reported, not a crash")

	var bodies := []
	for id: String in data.starting_classes(data.classes):
		var about: Dictionary = data.classes[id]
		check(not about.sprite in bodies and not about.sprite.contains("placeholder"), "%s has a body of its own" % id)
		bodies.append(about.sprite)
		for item: String in data.items:
			if data.items[item].type != "weapon":
				continue
			var body: String = "two_handed_" if data.items[item].get("two_handed", false) else ""
			var folder: String = about.sprite.get_base_dir()
			var fits := true
			for sheets: Array in [["sprite", "walk"], ["attack_sprite", "attack"]]:
				var own: String = folder.path_join(data.items[item].in_hand[sheets[1]].get_file())
				if not ResourceLoader.exists(own):
					fits = fits and not item in ["iron_sword", "two_handed_axe"]
					continue
				fits = fits and load(own).get_size() == load(about[body + sheets[0]]).get_size()
			check(fits, "%s and %s in the hand have the same frames" % [id, item])
	check(data.starting_classes(data.classes) == ["northborn", "nobleman", "acolyte", "mystic", "outcast"], "Northborn, Nobleman, Acolyte, Mystic and Outcast are offered for a new character")
	check(data.classes.nobleman.subclasses.keys() == ["aristocrat", "duelist"], "Nobleman has his two subclasses")
	check(data.classes.acolyte.subclasses.keys() == ["ascetic", "crusader", "priest"], "Acolyte has its three subclasses")
	check(data.classes.mystic.subclasses.keys() == ["sorceress", "necromancer"], "Mystic has its two subclasses")
	check(data.classes.outcast.subclasses.keys() == ["assassin", "gambler", "saboteur"], "Outcast has its three subclasses")
	check(data.classes.northborn.subclasses.size() == 3, "Northborn has its three subclasses")
	var odd: Dictionary = data.classes.duplicate(true)
	odd.northborn.subclasses.viking.erase("name")
	check(data.validate(data.game, odd, data.areas).size() == 1, "a subclass without a name is reported")
	odd = data.classes.duplicate(true)
	for id: String in odd:
		odd[id].hidden = true
	check(data.validate(data.game, odd, data.areas).size() == 1, "hiding every class is reported")

	odd = data.classes.duplicate(true)
	odd.northborn.attributes.erase("charisma")
	check(data.validate(data.game, odd, data.areas).size() == 1, "a class without one of the attributes is reported")
	check(data.validate_stats(data.stats).is_empty(), "the stat rules have no problems")
	check(not data.validate_stats({}).is_empty(), "missing stat rules are reported, not a crash")

	var stats: RefCounted = load("res://scripts/character_stats.gd").new(data.classes.northborn, data.stats)
	check(stats.attributes == { "strength": 20, "dexterity": 18, "vitality": 20, "energy": 10, "charisma": 12, "intelligence": 12, "wisdom": 15 },
			"Northborn starts with WB's attributes")
	check(stats.level == 1 and stats.xp == 0 and stats.xp_to_next_level() > 0, "a new character is level 1 with no XP")
	check(stats.life == stats.max_life() and stats.mana == stats.max_mana(), "a character starts with full life and mana")
	check(stats.max_life() == 100 and stats.max_mana() == 30, "Northborn has 5 life per vitality and 3 mana per energy")
	var life: int = stats.max_life()
	var mana: int = stats.max_mana()
	stats.attributes.vitality += 1
	check(stats.max_life() == life + 5 and stats.max_mana() == mana, "vitality raises life only")
	stats.attributes.energy += 1
	check(stats.max_mana() == mana + 3, "energy raises mana")
	stats.wear({ "armour": 5, "vitality": 2 })
	check(stats.total("armour") == int(data.stats.starting_bonuses.armour) + 5, "worn items add to bonuses")
	check(stats.max_life() == life + 3 * 5, "worn items add to attributes")
	stats.life = stats.max_life()
	stats.wear({})
	check(stats.life == stats.max_life(), "life drops to the new maximum when an item comes off")
	var mystic: RefCounted = load("res://scripts/character_stats.gd").new(data.classes.mystic, data.stats)
	check(mystic.life == 50 and mystic.max_life() == 50, "Mystic starts with 50 life")
	mystic.attributes.vitality += 1
	check(mystic.max_life() == 52, "Mystic still gets 2 life per vitality")
	odd = data.classes.duplicate(true)
	odd.mystic.base_life = "many"
	check(data.validate(data.game, odd, data.areas).size() == 1, "a wrong base life is reported")
	check_levels(data)
	check_stat_effects(data)
	check_defence(data)
	check_inventory(data)
	var weapon_tests: RefCounted = load("res://tests/weapon_tests.gd").new()
	weapon_tests.check_data(self, data)
	weapon_tests.check_two_weapons(self, data)
	weapon_tests.check_sheets(self, data)
	load("res://tests/armour_tests.gd").new().check_data(self, data)
	load("res://tests/flask_tests.gd").new().check_data(self, data)
	check_trade(data)
	var stash_tests: RefCounted = load("res://tests/stash_tests.gd").new()
	stash_tests.check_rules(self, data)
	check_skills(data)
	check_skill_points(data)
	check_binds(data)
	check_settings(settings)
	await check_interface(data, characters)
	await stash_tests.check_window(self, data, characters)
	await load("res://tests/travel_tests.gd").new().run(self, data, characters)
	await load("res://tests/quest_tests.gd").new().run(self, data, characters)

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
	check(characters.load_inventory(made.id).is_empty(), "a new character has no saved inventory yet")
	characters.save_inventory(made.id, { "bag": [] })
	check(characters.load_inventory(made.id) == { "bag": [] }, "an inventory is saved with its character")
	check(characters.list() == [{ "id": made.id, "name": "Tester", "class": "northborn" }], "saving an inventory keeps the character")
	characters.save_binds(made.id, { "q": "tab_1_skill_1" })
	check(characters.load_binds(made.id) == { "q": "tab_1_skill_1" } and characters.load_inventory(made.id) == { "bag": [] },
			"binds are saved next to the inventory")
	check(characters.load_progress(made.id).is_empty(), "a new character has no saved progress yet")
	characters.save_progress(made.id, { "level": 3 })
	check(characters.load_progress(made.id) == { "level": 3.0 } and characters.load_inventory(made.id) == { "bag": [] },
			"progress is saved next to the inventory")
	characters.delete(made.id)
	characters.save_inventory(made.id, { "bag": [] })
	check(characters.list().is_empty(), "a deleted character is gone")

	print("%d failed" % failed)
	quit(1 if failed else 0)


func northborn(data: Node) -> RefCounted:
	return load("res://scripts/character_stats.gd").new(data.classes.northborn, data.stats)


func check_levels(data: Node) -> void:
	var stats := northborn(data)
	var changes := [0]
	stats.progressed.connect(func() -> void: changes[0] += 1)
	check(stats.unspent_points() == 0 and not stats.spend("strength"), "a new character has no points to spend")
	stats.add_xp(99)
	check(stats.level == 1 and stats.xp_to_next_level() == 1, "99 XP is not enough for level 2")
	stats.add_xp(1)
	check(stats.level == 2 and stats.xp == 0 and stats.unspent_points() == 5, "level 2 gives 5 stat points")
	stats.add_xp(200 + 300 + 7)
	check(stats.level == 4 and stats.xp == 7 and stats.unspent_points() == 15, "a lot of XP can give several levels")
	check(stats.spend("strength") and stats.total("strength") == 21 and stats.unspent_points() == 14, "a point raises an attribute by 1")
	stats.life = 50
	stats.spend("vitality")
	check(stats.max_life() == 105 and stats.life == 55, "a point in vitality adds 5 life right away")
	check(not stats.spend("armour") and stats.unspent_points() == 13, "points only go into attributes")
	check(changes[0] == 5, "every change is announced, so it can be saved (%d)" % changes[0])

	var saved: Dictionary = JSON.parse_string(JSON.stringify(stats.to_save()))
	var again := northborn(data)
	again.restore(saved)
	check(again.level == 4 and again.xp == 7 and again.unspent_points() == 13 and again.total("strength") == 21, "levels and points survive saving")
	again = northborn(data)
	again.restore({ "level": "x", "xp": -5.0, "spent": { "strength": -3.0, "luck": 2.0, "wisdom": [] } })
	check(again.level == 1 and again.xp == 0 and again.unspent_points() == 0 and again.total("strength") == 20, "damaged progress is not a crash")


func check_stat_effects(data: Node) -> void:
	var odd: Dictionary = data.stats.duplicate(true)
	odd.per_point.strength = { "phisical_damage": 1.0 }
	check(data.validate_stats(odd).size() == 1, "an unknown effect is reported")
	odd = data.stats.duplicate(true)
	odd.per_point.strength.physical_damage = "a lot"
	check(data.validate_stats(odd).size() == 1, "an effect that is not a number is reported")
	odd = data.stats.duplicate(true)
	odd.per_point.erase("wisdom")
	check(data.validate_stats(odd).is_empty(), "an attribute may have no effects")

	# Round numbers, so balancing the real ones doesn't break these checks.
	var rules: Dictionary = data.stats.duplicate(true)
	rules.per_point = {
		"strength": { "physical_damage": 1.0, "less_move_penalty": 2.0 },
		"dexterity": { "attack_speed": 1.0, "block": 1.0, "dodge": 0.5, "evasion": 1.0 },
		"intelligence": { "spell_damage": 1.0 },
		"charisma": { "xp_gain": 1.0, "quest_rewards": 2.0 },
		"wisdom": { "buff_effect": 1.0, "debuff_effect": 2.0 },
	}
	var hero: Dictionary = data.classes.northborn.duplicate(true)
	hero.attributes = { "strength": 20.0, "dexterity": 10.0, "vitality": 10.0, "energy": 10.0, "charisma": 25.0, "intelligence": 30.0, "wisdom": 10.0 }
	var stats: RefCounted = load("res://scripts/character_stats.gd").new(hero, rules)
	var near := func(a: float, b: float) -> bool: return absf(a - b) < 0.0001

	check(stats.damage().is_equal_approx(Vector2(rules.bare_hands_damage[0], rules.bare_hands_damage[1]) * 1.2), "without a weapon, bare hands do a little damage")
	stats.wear({}, { "damage": [10.0, 20.0], "speed": 1.15 })
	check(stats.damage().is_equal_approx(Vector2(12, 24)), "strength raises physical damage")
	var total := 0.0
	var fits := true
	for i: int in 20000:
		var hit: int = stats.roll_damage()
		fits = fits and hit >= 12 and hit <= 24
		total += hit
	check(fits and absf(total / 20000.0 - 18.0) < 0.15, "hits stay in the damage range and average out exactly (%.2f)" % (total / 20000.0))
	check(near.call(stats.attacks_per_second(), 1.15 * 1.1), "dexterity and the weapon raise attack speed")
	check(near.call(stats.spell_damage_multiplier(), 1.3), "intelligence raises spell damage")
	check(near.call(stats.buff_multiplier(), 1.1) and near.call(stats.debuff_multiplier(), 1.2), "wisdom strengthens buffs and debuffs")
	check(stats.quest_reward(100) == 150, "charisma raises quest rewards")
	check(stats.meets({ "charisma": 25.0 }) and not stats.meets({ "charisma": 26.0 }), "something can require charisma")

	check(near.call(stats.move_multiplier(), 1.0), "nothing slows a character without heavy armour")
	stats.wear({ "move_penalty": 10 })
	check(near.call(stats.move_multiplier(), 0.94), "strength takes away part of the slowdown from heavy armour")
	stats.wear({ "move_penalty": 10, "strength": 100 })
	check(near.call(stats.move_multiplier(), 1.0), "a lot of strength never makes heavy armour faster than none")

	stats.wear({})
	check(near.call(stats.total("dodge"), 5.0), "dexterity adds to dodge")
	check(stats.total("evasion") == 0 and stats.total("block") == 0, "evasion and block need gear that gives them")
	stats.wear({ "evasion": 100, "block": 20 })
	check(near.call(stats.total("evasion"), 110.0) and near.call(stats.total("block"), 30.0), "dexterity improves evasion and block from gear")
	stats.wear({ "dodge": 100, "block": 100, "spell_block": 100 })
	check(stats.total("dodge") == 75 and stats.total("block") == 75 and stats.total("spell_block") == 75, "dodge and block stop at 75%")

	stats.gain_xp(40)
	check(stats.xp == 50, "charisma adds to earned XP")
	stats.gain_xp(1)
	stats.gain_xp(1)
	stats.gain_xp(1)
	stats.gain_xp(1)
	check(stats.xp == 55, "small XP rewards add up to their full bonus")


func check_defence(data: Node) -> void:
	var script: GDScript = load("res://scripts/defence.gd")
	check(script.chance_to_hit(100, 0) == 95, "even without evasion an attack can miss, as in Diablo 2")
	check(script.chance_to_hit(100, 0, 1, 5) == 42 and script.chance_to_hit(100, 0, 3, 5) == 94, "a lower level hits less often")
	check(script.chance_to_hit(200, 2000, 10, 10) == 60 and script.chance_to_hit(200, 2000, 15, 10) == 71,
			"a higher level gets through evasion more often")
	# 200 x 1.25 / (200 + (2000 / 5) ^ 0.9) = 250 / 419.7 = 0.596
	check(script.chance_to_hit(200, 2000) == 60, "the chance to hit follows Path of Exile 1's formula")
	check(script.chance_to_hit(1, 1000000) == 5, "there is always a 5% chance to be hit")
	check(script.chance_to_hit(0, 0) == 95, "an attacker without accuracy is not a crash")

	var stats := northborn(data)
	var count := func(gear: Dictionary, result: int, spell := false) -> int:
		stats.wear(gear)
		stats.attributes.dexterity = 0
		var defence: RefCounted = script.new(stats)
		defence.random.seed = 5
		var found := 0
		for i: int in 1000:
			var got: int = defence.receive_spell() if spell else defence.receive_attack(200, i * 0.1)
			found += int(got == result)
		return found
	check(absi(count.call({}, script.HIT) - 950) <= 1, "with no defences nearly everything hits")
	var evaded: int = count.call({ "evasion": 2000 }, script.EVADED)
	check(absi(evaded - 400) <= 1, "evading is spread evenly instead of random streaks (%d of 1000)" % evaded)
	check(absi(count.call({ "dodge": 40 }, script.DODGED) - 400) < 50, "dodge is a flat chance")
	check(absi(count.call({ "block": 40 }, script.BLOCKED) - 400) < 50, "block is a flat chance")
	var after: int = count.call({ "evasion": 2000, "dodge": 40 }, script.DODGED)
	check(absi(after - 240) < 45, "dodge only gets a chance after evading failed (%d of 1000)" % after)
	var gear := { "evasion": 100000, "dodge": 75, "block": 75 }
	check(count.call(gear, script.HIT, true) == 1000, "spells ignore evasion, dodge and normal block")
	check(absi(count.call({ "spell_block": 40 }, script.BLOCKED, true) - 400) < 50, "spell block stops spells")

	stats.wear({ "evasion": 2000 })
	var first := {}
	for i: int in 50:
		var defence: RefCounted = script.new(stats)
		defence.random.seed = i
		first[defence.receive_attack(200, 0.0)] = true
	check(first.size() == 2, "the first attack of a fight is not always the same")
	var streaks := {}
	var defence: RefCounted = script.new(stats)
	defence.random.seed = 1
	for i: int in 50:
		streaks[defence.receive_attack(200, i * 4.0)] = true
	check(streaks.size() == 2, "a pause between attacks starts over")


	var resting := northborn(data)
	resting.life = 1
	resting.mana = 0
	for i: int in 600:
		resting.regenerate(1.0 / 60.0)
	check(absf(resting.life - 1 - resting.max_life() * data.stats.regeneration.life / 10.0) <= 1.0 and absf(resting.mana - resting.max_mana() * data.stats.regeneration.mana / 10.0) <= 1.0,
			"life and mana slowly come back by themselves")
	resting.life = resting.max_life()
	resting.regenerate(100.0)
	check(resting.life == resting.max_life(), "but never beyond the most")


## Made-up items, so the rules can be checked before the real items exist.
func test_items() -> Dictionary:
	var items := {
		"axe": { "type": "weapon", "two_handed": true, "size": [2.0, 6.0] },
		"sword": { "type": "weapon", "size": [1.0, 3.0] },
		"shield": { "type": "shield", "size": [2.0, 3.0] },
		"charm": { "type": "charm", "size": [1.0, 1.0] },
		"long_charm": { "type": "charm", "size": [1.0, 3.0] },
		"ring": { "type": "ring", "size": [1.0, 1.0] },
		"trinket": { "type": "trinket", "size": [1.0, 1.0] },
	}
	for id: String in items:
		items[id].name = id
		if items[id].type == "weapon":
			items[id].weapon_class = "sword"
			items[id].in_hand = { "walk": "res://assets/weapons/iron_sword_walk.png", "attack": "res://assets/weapons/iron_sword_attack.png" }
		items[id].icon = "res://assets/weapons/iron_sword.png"
	return items


func check_inventory(data: Node) -> void:
	var problems := func(rules: Dictionary, items: Dictionary) -> int: return data.validate_inventory(rules, items).size()
	check(problems.call(data.inventory, data.items) == 0, "the item files have no problems")
	check(problems.call({}, {}) > 0 and problems.call(data.inventory, { "x": {} }) > 0, "empty item files are reported, not a crash")
	var odd: Dictionary = data.items.duplicate(true)
	odd.two_handed_axe.type = "wepon"
	check(problems.call(data.inventory, odd) == 1, "an item type that fits nowhere is reported")
	odd = data.items.duplicate(true)
	odd.two_handed_axe.erase("in_hand")
	check(problems.call(data.inventory, odd) == 1, "a weapon that can't be seen in the hand is reported")
	odd = data.items.duplicate(true)
	odd.two_handed_axe.size = [2.0, 9.0]
	check(problems.call(data.inventory, odd) == 1, "an item too big for the bag is reported")
	odd = data.items.duplicate(true)
	odd.iron_sword.attack_speed = "quick"
	odd.peasant_tunic.adds = { "armor": 5.0 }
	check(problems.call(data.inventory, odd) == 2, "an unknown attack speed or bonus is reported")
	odd = data.classes.duplicate(true)
	odd.northborn.starting_equipment = { "weapon": "peasant_tunic", "chest": "nothing" }
	odd.northborn.starting_bag = ["nothing"]
	check(data.validate_starting_items(odd, data.inventory, data.items).size() == 3, "wrong starting items are reported")
	check(data.validate_starting_items(data.classes, data.inventory, data.items).is_empty(), "the starting items have no problems")
	var speeds: Array = data.inventory.attack_speeds.values().map(func(speed: Dictionary) -> float: return speed.multiplier)
	check(speeds == [0.7, 0.85, 1.0, 1.15, 1.3], "there are five attack speeds, from very slow to very fast")

	var script: GDScript = load("res://scripts/inventory.gd")
	var start: RefCounted = script.new(data.inventory, data.items)
	start.start_with(data.classes.northborn)
	check(start.size("bag") == Vector2i(12, 7) and start.size("charms") == Vector2i(3, 3), "the bag is 12 x 7 and the charm inventory 3 x 3")
	check(start.grids.bag == [{ "item": { "id": "two_handed_axe" }, "at": Vector2i.ZERO }], "a new character has the axe in the bag")
	check(start.equipped == { "chest": { "id": "peasant_tunic" }, "weapon": { "id": "iron_sword" } }, "Northborn starts wearing the tunic and the sword")
	check(start.worn_sum() == { "armour": 5 }, "the tunic adds 5 armour")
	check(start.describe({ "id": "iron_sword" }) == "Iron Sword\nOne-handed sword\nDamage: 3-7\nAttack speed: Fast (+15%)\nReach: 0.5\nRequires level 1\nRequires 12 strength\nRequires 10 dexterity", "the sword shows its damage and speed")
	check(start.describe({ "id": "peasant_tunic" }) == "Peasant Tunic\nLight chest armour\nArmour: 5", "the tunic shows its armour")
	check(start.describe({ "id": "two_handed_axe" }) == "Great Axe\nTwo-handed axe\nDamage: 6-11\nAttack speed: Fast (+15%)\nReach: 0.7\nRequires 20 strength", "the axe shows its damage, speed and what it requires")
	check(start.worn_weapon() == { "class": "sword", "damage": [2.0, 5.0], "speed": 1.15 }, "the sword's damage and speed reach the character")
	start.click_slot("weapon")
	check(start.worn_weapon().is_empty(), "empty hands have no weapon")
	start.put_away()
	odd = data.items.duplicate(true)
	odd.peasant_tunic.adds = { "armour": 50.0, "move_penalty": 10.0 }
	check(problems.call(data.inventory, odd) == 0, "armour can slow the character down")
	check(script.new(data.inventory, odd).describe({ "id": "peasant_tunic" }) == "Peasant Tunic\nLight chest armour\nArmour: 50\nMovement speed: -10%", "heavy armour shows its slowdown")
	start.click_slot("chest")
	check(start.worn_sum().is_empty(), "a tunic that is taken off adds nothing")

	var items := test_items()
	var bag := func() -> RefCounted:
		var made: RefCounted = script.new(data.inventory, items)
		made.restore({ "bag": [] })
		return made
	# A save from when the bag had a row more: what no longer fits moves, to the stash if the bag is full.
	var full: Array = []
	for x: int in 12:
		for y: int in 7:
			full.append({ "item": { "id": "ring" }, "at": [float(x), float(y)] })
	var older: RefCounted = bag.call()
	older.restore({ "bag": full + [{ "item": { "id": "trinket" }, "at": [0.0, 7.0] }] })
	check(older.grids.bag.size() == 84 and older.grids.stash.size() == 1 and older.lost.is_empty(), "nothing is lost from a bag that got smaller")
	var one: RefCounted = bag.call()
	one.held = { "id": "axe" }
	check(not one.click_grid("bag", Vector2i(11, 0)) and not one.held.is_empty(), "an item can't stick out of the bag")
	check(one.click_grid("bag", Vector2i(10, 0)) and one.held.is_empty(), "an item can be put in the bag")
	check(one.item_at("bag", Vector2i(11, 5)) == 0 and one.item_at("bag", Vector2i(9, 5)) == -1, "the axe covers 2 x 6 spaces")
	one.held = { "id": "ring" }
	check(one.click_grid("bag", Vector2i(10, 4)) and one.held.id == "axe", "putting an item on another one swaps them")
	one.click_grid("bag", Vector2i(0, 0))
	one.held = { "id": "ring" }
	one.click_grid("bag", Vector2i(3, 0))
	one.held = { "id": "sword" }
	one.click_grid("bag", Vector2i(4, 0))
	one.held = { "id": "shield" }
	check(not one.click_grid("bag", Vector2i(3, 0)) and one.held.id == "shield", "an item can't replace two at once")

	one = bag.call()
	one.held = { "id": "ring" }
	check(not one.click_grid("charms", Vector2i(0, 0)), "the charm inventory refuses other items")
	one.held = { "id": "long_charm" }
	check(one.click_grid("charms", Vector2i(2, 0)) and one.held.is_empty(), "the charm inventory takes charms")
	one.held = { "id": "charm" }
	check(one.click_grid("bag", Vector2i(5, 5)), "charms can be carried in the bag")

	check(not one.click_slot("weapon"), "clicking an empty slot with nothing does nothing")
	one.held = { "id": "ring" }
	check(not one.click_slot("weapon") and not one.click_slot("trinket_1"), "equipment slots refuse the wrong items")
	check(one.click_slot("ring_right") and one.equipped.ring_right.id == "ring", "a ring goes in either ring slot")
	check(one.click_slot("ring_right") and one.held.id == "ring" and one.equipped.is_empty(), "clicking an equipped item picks it up")
	one.held = { "id": "trinket" }
	check(one.click_slot("trinket_3"), "a trinket goes in a trinket slot")

	one = bag.call()
	one.held = { "id": "sword" }
	one.click_slot("weapon")
	one.held = { "id": "shield" }
	check(one.click_slot("shield") and one.equipped.size() == 2, "a one-handed weapon goes with a shield")
	one.held = { "id": "axe" }
	check(one.click_slot("weapon") and one.equipped.keys() == ["weapon"] and one.held.id == "sword" \
			and one.grids.bag[0].item.id == "shield", "a two-handed weapon sends the shield to the bag")
	one.held = { "id": "shield" }
	check(one.click_slot("shield") and one.held.id == "axe" and one.equipped.keys() == ["shield"], "a shield takes the place of a two-handed weapon")
	check(one.click_slot("weapon") and one.held.id == "shield" and one.equipped.keys() == ["weapon"], "and the other way round")
	one = bag.call()
	one.held = { "id": "sword" }
	one.click_slot("weapon")
	one.held = { "id": "shield" }
	one.click_slot("shield")
	for x: int in range(0, 12, 2):
		one.held = { "id": "axe" }
		one.click_grid("bag", Vector2i(x, 0))
	one.held = { "id": "axe" }
	check(not one.click_slot("weapon") and one.held.id == "axe" and one.equipped.size() == 2, "with no room for the shield, nothing changes")
	check(not one.put_away() and one.held.id == "axe", "with no room, a held item stays held")

	var saved: Dictionary = JSON.parse_string(JSON.stringify(one.to_save()))
	var picky: Dictionary = items.duplicate(true)
	picky.axe.requires = { "strength": 20.0 }
	picky.ring.adds = { "strength": 1.0 }
	var worn: RefCounted = script.new(data.inventory, picky)
	worn.stats = load("res://scripts/character_stats.gd").new(data.classes.northborn, data.stats)
	worn.stats.attributes.strength = 19
	worn.held = { "id": "axe" }
	check(not worn.click_slot("weapon") and worn.held.id == "axe", "19 strength is not enough for the axe")
	worn.equipped = { "ring_left": { "id": "ring" } } as Dictionary[String, Dictionary]
	check(worn.click_slot("weapon"), "strength from other worn items counts")
	worn = script.new(data.inventory, picky)
	worn.stats = load("res://scripts/character_stats.gd").new(data.classes.northborn, data.stats)
	worn.held = { "id": "axe" }
	check(worn.click_slot("weapon"), "Northborn's 20 strength is enough for the axe")
	worn.click_slot("weapon")
	worn.stats.attributes.strength = 19
	check(not worn.click_slot("weapon"), "one strength less is not")
	worn.stats.spent.strength = 1
	check(worn.click_slot("weapon"), "a stat point spent on strength counts")
	picky.axe.requires = { "strenght": 20.0 }
	check(problems.call(data.inventory, picky) == 1, "an unknown requirement is reported")
	var again: RefCounted = script.new(data.inventory, items)
	again.restore(saved)
	check(again.grids == one.grids and again.equipped == one.equipped and again.held == one.held, "everything is back after saving and loading")

	var changed: Dictionary = items.duplicate(true)
	changed.erase("sword")
	changed.shield.type = "belt"
	again = script.new(data.inventory, changed)
	again.restore(saved)
	check(again.lost.size() == 1 and again.grids.stash.size() == 1 and again.equipped.is_empty(), "items that no longer fit are set aside")
	var back: RefCounted = script.new(data.inventory, items)
	saved = JSON.parse_string(JSON.stringify(again.to_save()))
	saved.bag.clear()
	back.restore(saved)
	check(back.lost.is_empty() and back.grids.bag.size() == 1 and back.grids.stash.size() == 1, "and come back once there is room")
	again.restore({ "bag": [3, { "item": "x" }], "equipped": [], "charms": "no", "held": 5, "lost": {} })
	check(again.grids.bag.is_empty() and again.held.is_empty(), "a damaged save is not a crash")


## Opens the test area and presses real keys and buttons in it.
func check_interface(data: Node, characters: Node) -> void:
	characters.current = { "id": "test", "name": "Tester", "class": "northborn" }
	var area: Node = load("res://scenes/area.tscn").instantiate()
	root.add_child(area)
	await process_frame
	var window: Control = area.get_node("Interface/Hud/StatWindow")
	var life: Control = area.get_node("Interface/Hud/Bar/LifeGlobe")
	var mana: Control = area.get_node("Interface/Hud/Bar/ManaGlobe")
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
	check_stat_boxes(window)
	var hover: String = window._boxes["Damage"].tooltip_text
	check(hover.contains("Attacks per minute") and hover.contains("Attack rating") and not window._values.has("Attack rating"),
			"attack speed and rating show on hover over damage")
	await check_spending(area, window)
	check(window.get_global_rect().end.x < root.get_visible_rect().get_center().x - 30.0, "the stat window leaves the character in view")
	check(await click_reaches_ground(area, Vector2(900, 300)), "clicking the ground walks")
	check(not await click_reaches_ground(area, window.get_global_rect().get_center()), "clicking the stat window does not walk")
	check(not await click_reaches_ground(area, life.get_global_rect().get_center()), "clicking a globe does not walk")
	check_map(area)
	await check_bar(area)
	check_following(area.player)
	check_attack_rules(area)
	# Critical hits would now and then do more than the damage range.
	var critical: float = data.stats.critical_chance
	data.stats.critical_chance = 0.0
	await check_attack_clicks(area)
	await check_walk_or_run(area)
	var weapon_tests: RefCounted = load("res://tests/weapon_tests.gd").new()
	await weapon_tests.check_attacks(self, area, data)
	weapon_tests.check_turns(self, area)
	await weapon_tests.check_window(self, area, data)
	data.stats.critical_chance = critical
	await item_tests.check_in_area(self, area)
	item_tests.check_second_toll(self, area)
	item_tests.check_blacksmiths_pride(area)
	await load("res://tests/flask_tests.gd").new().check_in_area(self, area)
	await press_key(KEY_ESCAPE)
	check(not window.visible and not paused, "Esc closes the stat window first")
	await press_key(KEY_C)
	await press_key(KEY_C)
	check(not window.visible, "C closes the stat window again")
	await check_inventory_window(area)
	await check_skill_window(area)
	await check_skill_bar(area)
	await check_talking(area)
	await check_admin_vendor(area, data)
	await check_pause_menu(area, window)
	area.queue_free()
	await process_frame


func check_settings(settings: Node) -> void:
	for bus: String in settings.BUSES:
		check(AudioServer.get_bus_index(bus) >= 0, "there is a %s volume" % bus)
	for bus: String in ["Effects", "Speech", "Music"]:
		check(AudioServer.get_bus_send(AudioServer.get_bus_index(bus)) == "Master", "the master volume also controls %s" % bus)
	settings.set_volume("Music", 0.5)
	settings.set_volume("Speech", 0.0)
	var music := AudioServer.get_bus_index("Music")
	check(absf(db_to_linear(AudioServer.get_bus_volume_db(music)) - 0.5) < 0.001, "half volume is half as strong")
	check(AudioServer.is_bus_mute(AudioServer.get_bus_index("Speech")) and not AudioServer.is_bus_mute(music), "volume 0 is silent")

	check(settings.set_key("inventory", KEY_P) == "" and settings.key_name("inventory") == "P", "a free key can be chosen")
	check(settings.set_key("skill_q", KEY_T) == "skill_window" and settings.key_name("skill_window") == "Q", "a key in use swaps the two actions")
	check(settings.set_key("skill_w", -MOUSE_BUTTON_XBUTTON1) == "" and settings.key_name("skill_w") == "Mouse 4", "extra mouse buttons can be used")
	settings.set_key("skill_e", KEY_ESCAPE)
	settings.set_key("skill_e", -MOUSE_BUTTON_LEFT)
	check(settings.key_name("skill_e") == "E", "Esc and the left mouse button can't be taken")
	settings.save_file()
	var chosen: Dictionary = settings.keys.duplicate()
	settings.reset_keys()
	check(settings.key_name("skill_q") == "Q" and settings.key_name("inventory") == "I", "all keys can be reset")
	settings.set_volume("Music", 1.0)
	settings.load_file()
	check(settings.keys == chosen and settings.volumes.Music == 0.5 and settings.volumes.Speech == 0.0, "keys and volumes are saved")

	var config := ConfigFile.new()
	config.set_value("audio", "Master", "loud")
	config.set_value("audio", "Music", 7)
	config.set_value("keys", "skill_q", KEY_C)
	config.set_value("keys", "skill_w", KEY_C)
	config.set_value("keys", "skill_e", "x")
	config.save(settings.file)
	settings.volumes.Master = 1.0
	settings.load_file()
	check(settings.volumes.Master == 1.0 and settings.volumes.Music == 1.0, "damaged volumes are not a crash")
	check(settings.keys.skill_q == KEY_C and settings.keys.skill_w == KEY_W and settings.keys.skill_e == KEY_E and settings.key_name("stat_window") == "Not set",
			"one key never does two things, even in a damaged file")
	for bus: String in settings.BUSES:
		settings.set_volume(bus, 1.0)
	settings.reset_keys()
	settings.save_file()


## The Esc menu, with its keybinds and audio pages.
func check_pause_menu(area: Node, window: Control) -> void:
	var settings: Node = root.get_node("Settings")
	var menu: Control = area.get_node("Interface/PauseMenu")
	var keybinds: Control = menu.get_node("KeybindsMenu")
	var audio: Control = menu.get_node("AudioMenu")
	var player: Node2D = area.player
	player.walk_to(player.grid_position + Vector2(3, 0))
	if not player.is_walking():
		player.walk_to(player.grid_position - Vector2(3, 0))
	await process_frame
	await press_key(KEY_ESCAPE)
	var stood: Vector2 = player.grid_position
	for i: int in 5:
		await process_frame
	check(paused and menu.visible and player.is_walking() and player.grid_position == stood, "Esc pauses the game, even in the middle of a walk")
	await press_key(KEY_C)
	check(not window.visible, "C does nothing while the menu is open")
	await check_time_stands_still(area)

	await click(menu.get_node("Center/Box/Keybinds"))
	check(keybinds.visible and not menu.get_node("Center").visible, "the Esc menu opens the keybinds")
	check(root.get_visible_rect().encloses(keybinds.get_node("Center/Box").get_global_rect()), "the keybinds fit on the screen")
	await click(keybinds.buttons.inventory)
	await press_key(KEY_C)
	check(settings.key_name("inventory") == "C" and keybinds.buttons.stat_window.text == "I" and keybinds.note.text.contains("Stat window had that key"),
			"choosing a used key swaps them and says so")
	await click(keybinds.buttons.skill_q)
	await press_key(KEY_ESCAPE)
	check(keybinds.visible and keybinds.buttons.skill_q.text == "Q", "Esc cancels choosing a key and stays in the keybinds")
	await click(keybinds.buttons.skill_q)
	await press_key(KEY_SPACE)
	check(keybinds.buttons.skill_q.text == "SPACE" and keybinds._waiting == "", "Space can be chosen without pressing the button again")
	await press_key(KEY_ESCAPE)
	check(not keybinds.visible and menu.get_node("Center").visible and paused, "Esc goes back from the keybinds to the menu")

	await click(menu.get_node("Center/Box/Audio"))
	check(audio.visible and audio.sliders.size() == 4, "the Esc menu opens the four volumes")
	audio.sliders.Effects.value = 30.0
	check(is_equal_approx(settings.volumes.Effects, 0.3), "moving a slider changes the volume")
	await press_key(KEY_ESCAPE)
	await click(menu.get_node("Center/Box/Interface"))
	var interface: Control = menu.get_node("InterfaceMenu")
	check(interface.visible and interface.opacity.slider.is_visible_in_tree(), "the Esc menu opens the map opacity under User Interface")
	await press_key(KEY_ESCAPE)
	check(not interface.visible and menu.get_node("Center").visible and paused, "Esc goes back from User Interface to the menu")
	await press_key(KEY_ESCAPE)
	check(not paused and not menu.visible, "Esc in the menu goes on with the game")
	check(area.get_node("Interface/Help").visible, "the help text is back after the menu")
	var bar_buttons: Node = area.get_node("Interface/Hud/Bar/Buttons")
	check(bar_buttons.get_node("Character").text == "Character (I)" and bar_buttons.get_node("Inventory").text == "Inventory (C)", "the bar's buttons show the new keys")
	await press_key(KEY_C)
	check(area.get_node("Interface/Hud/InventoryWindow").visible and not window.visible, "the new key works in the game")
	await press_key(KEY_C)
	settings.set_volume("Effects", 1.0)
	settings.reset_keys()
	settings.save_file()

	# The character of this test has no file, so one is made to save into.
	var characters: Node = root.get_node("Characters")
	var playing: Dictionary = characters.current
	characters.current = characters.create("Saver", "northborn")
	var waited: float = area.stats.death_save_left
	area.stats.death_save_left = 12.0
	area._save_all()
	check(characters.load_progress(characters.current.id).get("death_save_left") == 12.0, "Save and Exit writes what hasn't been saved yet")
	area.stats.death_save_left = waited
	characters.delete(characters.current.id)
	characters.current = playing
	area.menu_pauses = false
	await press_key(KEY_ESCAPE)
	check(menu.visible and not paused, "the pause can be turned off for multiplayer")
	await press_key(KEY_ESCAPE)
	area.menu_pauses = true


## With the Esc menu open, nothing happens to the character and only Esc does something.
func check_time_stands_still(area: Node) -> void:
	var life: int = area.stats.life
	area.stats.life = 1
	area._process(60.0)
	check(area.stats.life == 1, "no life comes back while the game is paused")
	area.stats.life = life
	var level: int = area.stats.level
	var lying: int = area.on_ground.size()
	await press_key(KEY_L)
	await press_key(KEY_H)
	check(area.stats.level == level and area.on_ground.size() == lying, "no other key does anything in the game while the menu is open")
	check(not area.get_node("Interface/Help").visible, "the help text doesn't show through the menu")


func click(button: Control) -> void:
	await process_frame
	await mouse(button.get_global_rect().get_center(), true)
	await mouse(button.get_global_rect().get_center(), false)


## Every text has to fit in its box, also with the largest numbers, and no boxes may overlap.
func check_stat_boxes(window: Control) -> void:
	var tight: Array[String] = []
	for title: String in window._values:
		for label: Label in [window._values[title], window._titles.get(title)]:
			if label != null and label.get_theme_font("font").get_string_size(label.text, HORIZONTAL_ALIGNMENT_LEFT, -1, label.get_theme_font_size("font_size")).x > label.size.x:
				tight.append(title)
	var wide := { "Life": "1234 / 1234", "Damage": "1234.5-2345.5", "Name": "Wwwwwwwwwwwwwww", "Strength": "9999", "Fire resistance": "100%" }
	for title: String in wide:
		var label: Label = window._values[title]
		var before := label.text
		window._show(title, wide[title])
		if label.get_theme_font("font").get_string_size(label.text, HORIZONTAL_ALIGNMENT_LEFT, -1, label.get_theme_font_size("font_size")).x > label.size.x:
			tight.append(title + " with large numbers")
		window._show(title, before)
	check(tight.is_empty(), "every text fits its box in the stat window %s" % [tight])
	# A label that is taller than its box draws its text too low.
	var off: Array[String] = []
	for title: String in window._values:
		for label: Label in [window._values[title], window._titles.get(title)]:
			if label != null and label.get_parent() is Panel and label.position.y + label.size.y > (label.get_parent() as Panel).size.y + 1.0:
				off.append(title)
	check(off.is_empty(), "no text hangs out under its box in the stat window %s" % [off])
	var boxes: Array = window.board.get_children().filter(func(child: Node) -> bool: return child is Panel)
	var apart := true
	for i: int in boxes.size():
		apart = apart and Rect2(Vector2.ZERO, window.board.size).encloses(boxes[i].get_rect())
		for j: int in i:
			apart = apart and not boxes[i].get_rect().intersects(boxes[j].get_rect())
	check(apart and boxes.size() >= 26, "the boxes stay inside the window and apart from each other")


## Gains a level with the test key and spends its points with the mouse.
func check_spending(area: Node, window: Control) -> void:
	var stats: RefCounted = area.stats
	var button: Button = window._buttons["strength"]
	var at := button.get_global_rect().get_center()
	var height := window.size.y
	await mouse(at, true)
	await mouse(at, false)
	check(stats.total("strength") == 20 and button.modulate.a == 0.0, "there is no + button without points")
	await press_key(KEY_L)
	await process_frame
	check(stats.level == 2 and window._values["Points to spend"].text == "5", "the test key gives a level and 5 points")
	check(button.modulate.a == 1.0 and window.size.y == height, "the + buttons appear without moving anything")
	for i: int in 5:
		await mouse(at, true)
		await mouse(at, false)
	await process_frame
	check(stats.total("strength") == 25 and window._values["Strength"].text == "25" and stats.unspent_points() == 0, "clicking + spends the points")
	check(button.modulate.a == 0.0, "the + buttons go away when all points are spent")
	for points: Array in [[3, 10, 2], [1, 7, 0]]:
		for i: int in points[0]:
			await press_key(KEY_L)
		await process_frame
		var total: int = stats.total("strength")
		var unspent: int = stats.unspent_points()
		var shift := InputEventKey.new()
		shift.keycode = KEY_SHIFT
		shift.physical_keycode = KEY_SHIFT
		shift.pressed = true
		Input.parse_input_event(shift)
		Input.flush_buffered_events()
		await mouse(at, true)
		await mouse(at, false)
		shift.pressed = false
		Input.parse_input_event(shift)
		Input.flush_buffered_events()
		var spent := mini(10, unspent)
		check(stats.total("strength") == total + spent and stats.unspent_points() == unspent - spent,
				"Shift and + spends ten points, or what is left")
	stats.wear({ "move_penalty": 10 })
	area._on_stats_changed()
	check(area.player.speed < root.get_node("GameData").game.walk_speed, "heavy armour slows the character down")
	stats.wear({ "armour": 5 })
	area._on_stats_changed()
	check(not area._holding, "spending points does not walk")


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


## Plays attacks frame by frame.
func check_attack_rules(area: Node) -> void:
	var player: Node2D = area.player
	var target: Node2D = area.targets[0]
	var pace: float = player.attacks_per_second
	var hits := [0]
	var count := func(_target: Node2D) -> void: hits[0] += 1
	var play := func(seconds: float, fps: int) -> void:
		for i: int in roundi(seconds * fps):
			player._process(1.0 / fps)
	player.struck.connect(count)
	player.set_process(false)
	check(not area.map.fits(target.grid_position), "the dummy blocks the way")

	player.stop()
	player.grid_position = Vector2(10.5, 12.5)
	player.attack(target)
	player.release_attack()
	play.call(4.0, 60)
	check(hits[0] == 1, "one click walks up and swings once (%d hits)" % hits[0])
	check(target.distance_from(player.grid_position) <= player.reach and area.map.fits(player.grid_position), "the swing is made from within reach, not inside the dummy")
	check(not player.is_swinging() and player.sprite.hframes == player._class.idle_columns, "after the swing the character just stands")

	for fps: int in [30, 60, 144]:
		for speed: float in [1.0, 1.15, 3.7]:
			player.attacks_per_second = speed
			hits[0] = 0
			player.attack(target)
			play.call(20.0, fps)
			check(absf(hits[0] - 20.0 * speed) <= 1.0, "holding makes %.2f attacks a second at %d fps (%d in 20 s)" % [speed, fps, hits[0]])
			player.cancel_attack()
			play.call(2.0, fps)
	player.attacks_per_second = 1.0

	# Walking away works at once, before and after the hit.
	for moment: float in [0.2, 0.7]:
		player.stop()
		player.grid_position = target.grid_position + Vector2(0.6, 0.0)
		hits[0] = 0
		player.attack(target)
		play.call(moment, 60)
		var before: Vector2 = player.grid_position
		player.go_to(AreaMap.to_screen(before + Vector2(1.5, 0.0)))
		player._process(1.0 / 60.0)
		check(player.grid_position != before and not player.is_swinging() and player.sprite.frame_coords.x > 0, "a click on the ground breaks off a swing without a pause")
		check(hits[0] == (0 if moment < player.HIT_AT else 1), "a swing broken off before the hit does nothing")
		play.call(2.0, 60)

	# Breaking off right after each hit must not attack faster.
	hits[0] = 0
	for i: int in 600:
		if hits[0] > 0 and player.is_swinging() and player._swing >= player.HIT_AT:
			player.cancel_attack()
		player.attack(target)
		player._process(1.0 / 60.0)
	check(hits[0] <= 11, "breaking off swings never makes attacks faster (%d in 10 s)" % hits[0])
	player.cancel_attack()
	play.call(2.0, 60)

	var equipped: Dictionary = area.inventory.equipped
	var worn: Dictionary = equipped.duplicate(true)
	for id: String in ["", "iron_sword", "two_handed_axe"]:
		equipped.erase("weapon")
		if id != "":
			equipped["weapon"] = { "id": id }
		area.stats.wear({}, area.inventory.worn_weapon())
		area._on_stats_changed()
		hits[0] = 0
		player.attack(target)
		player.release_attack()
		play.call(2.0, 60)
		check(hits[0] == 1 and player.weapon.visible == (id != ""), "attacking works with %s" % ("bare hands" if id == "" else id))
		for attacking: bool in [false, true]:
			player._show_sheets(attacking)
			check(id == "" or player.weapon.texture.get_size() == player.sprite.texture.get_size(), "the frames of the weapon and the character match")
			check(id == "" or player.weapon.hframes == player.sprite.hframes, "the weapon and the character have as many columns")
		player._show_sheets(false)
	equipped["weapon"] = worn.weapon
	player.attacks_per_second = pace
	area.inventory.changed.emit()
	player.struck.disconnect(count)
	player.set_process(true)


## Z changes between running and walking, for a class that has pictures of walking.
func check_walk_or_run(area: Node) -> void:
	var player: Node2D = area.player
	var settings: Node = root.get_node("Settings")
	var run: Texture2D = player.sprite.texture
	var covered := func() -> float:
		player.stop()
		player.grid_position = Vector2(10.5, 12.5)
		player.walk_to(Vector2(14.5, 12.5))
		player._process(0.5)
		return player.grid_position.distance_to(Vector2(10.5, 12.5))
	player.set_process(false)
	var running: float = covered.call()
	await press_key(KEY_Z)
	var walking: float = covered.call()
	check(settings.strolling and is_equal_approx(walking, running * player.stroll_pace), "Z makes the character walk instead of run (%.2f against %.2f tiles)" % [walking, running])
	check(player.sprite.texture != run and player.sprite.hframes == player._class.stroll_columns, "walking has pictures of its own")
	check(player.weapon.hframes == player.sprite.hframes and player.weapon.texture.get_size() == player.sprite.texture.get_size(), "what is held walks along")
	await press_key(KEY_Z)
	check(is_equal_approx(covered.call(), running) and player.sprite.texture == run, "Z again makes the character run")
	player.stop()
	player._process(0.0)
	var seen := {}
	for i: int in 240:
		player._process(1.0 / 60.0)
		seen[player.sprite.frame_coords.x] = true
		if player.weapon.frame_coords.x != player.sprite.frame_coords.x:
			seen.clear()
			break
	check(seen.size() == player._class.idle_columns, "standing still, the character breathes, and what is held with it (%d pictures)" % seen.size())
	player.set_process(true)


## Clicks on the dummy with the mouse, through everything a real click goes through.
func check_attack_clicks(area: Node) -> void:
	var player: Node2D = area.player
	var target: Node2D = area.targets[0]
	player.stop()
	player.grid_position = target.grid_position + Vector2(2.0, -1.0)
	for child: Node in target.get_children():
		if child is DamageNumber:
			child.free()
	await process_frame
	await process_frame
	var chest: Vector2 = area.get_canvas_transform() * (target.position + Vector2(0, -50))
	# The character window is left open by the checks before, and can lie over the dummy.
	var stat_window: Control = area.get_node("Interface/Hud/StatWindow")
	var was_open := stat_window.visible
	stat_window.hide()
	await mouse(chest, true)
	check(player._target == target and not area._holding, "pressing on the dummy attacks it instead of walking")
	await mouse(chest, false)
	check(player._target == target and not player._attack_held, "letting go keeps the one swing that was asked for")
	var numbers := func() -> int: return target.get_children().filter(func(child: Node) -> bool: return child is DamageNumber).size()
	var until := Time.get_ticks_msec() + 5000
	while numbers.call() == 0 and Time.get_ticks_msec() < until:
		await process_frame
	check(numbers.call() == 1, "the hit shows its damage")
	await mouse(Vector2(900, 200), true)
	await mouse(Vector2(900, 200), false)
	check(player._target == null and player.is_walking(), "clicking the ground walks away")
	player.stop()
	stat_window.visible = was_open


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


## Tab lays the map over the screen and takes it back, and how see-through it is, is remembered.
func check_map(area: Node) -> void:
	var map: Control = area.get_node("Interface/Hud/Map")
	var tab := InputEventAction.new()
	tab.action = "map_overlay"
	tab.pressed = true
	var overlay: bool = map.overlay
	map._input(tab)
	check(map.overlay != overlay, "Tab changes between the corner map and the big one")
	map._input(tab)
	check(map.overlay == overlay, "and back")
	map._process(0.0)
	var here: Vector2 = area.player.grid_position
	check(map.has_seen(here), "the map shows where the character is")
	var far := Vector2(area.map.size) - Vector2.ONE if here.x < area.map.size.x / 2.0 else Vector2.ONE
	if here.distance_to(far) > map.SIGHT + 1.0:
		check(not map.has_seen(far), "and not what they haven't been near")
		map.reveal(far)
		check(map.has_seen(far) and map.has_seen(here), "which is added when they get there, and the rest stays")
	var camera: Camera2D = area.player.get_node("Camera")
	var was: Vector2 = camera.zoom
	var wheel := InputEventMouseButton.new()
	wheel.button_index = MOUSE_BUTTON_WHEEL_DOWN
	wheel.pressed = true
	# An earlier click may have left the mouse on a window, which keeps the wheel for itself.
	var away := InputEventMouseMotion.new()
	away.position = root.get_visible_rect().get_center()
	root.push_input(away, true)
	area._unhandled_input(wheel)
	check(camera.zoom.x < was.x, "the wheel zooms out")
	wheel.button_index = MOUSE_BUTTON_WHEEL_UP
	area._unhandled_input(wheel)
	check(camera.zoom.is_equal_approx(was), "and back in")
	area.zoom_by(100)
	check(is_equal_approx(camera.zoom.x, area.ZOOM_IN_LIMIT), "the camera zooms in no further than it can")
	area.zoom_by(-100)
	check(is_equal_approx(camera.zoom.x, area.ZOOM_OUT_LIMIT), "and out no further either")
	# The light picture must line up with the screen on a window larger than the game's own size too.
	var window_size := root.size
	root.size = Vector2i(2560, 1440)
	area._light_layer._follow()
	var lamp: PointLight2D = area.player.get_node("Light")
	var copy: Sprite2D = area._light_layer._copies[lamp.get_instance_id()]
	var in_picture: Vector2 = copy.get_global_transform_with_canvas().origin / Vector2(area._light_layer._picture.size)
	var on_screen: Vector2 = lamp.get_global_transform_with_canvas().origin / root.get_visible_rect().size
	check(in_picture.distance_to(on_screen) < 0.01, "a light falls where its lamp is on a large window")
	root.size = window_size
	camera.zoom = was
	var zoom: int = map.zoom
	map.zoom_by(100)
	check(map.zoom == map.ZOOMS.size() - 1, "the map zooms in no further than it can")
	map.zoom_by(-100)
	check(map.zoom == 0, "and out no further either")
	map.zoom = zoom
	check(map._buttons.zoom_in.visible and map._frame.visible != map.overlay, "the frame and its buttons are there")
	var settings: Node = root.get_node("Settings")
	var opacity: float = settings.map_opacity
	settings.map_opacity = 0.8
	settings.save_file()
	settings.map_opacity = 0.2
	settings.load_file()
	check(is_equal_approx(settings.map_opacity, 0.8), "the map's opacity is saved")
	settings.map_opacity = opacity
	settings.save_file()


## The bar has to hold together and stay clear of every window at every resolution.
func check_bar(area: Node) -> void:
	var hud: Control = area.get_node("Interface/Hud")
	var bar: Control = hud.get_node("Bar")
	check(bar._has_point(Vector2(100, 80)) and bar._has_point(Vector2(1180, 80)) and bar._has_point(Vector2(640, 200)), "the statues and the bar catch clicks")
	check(not bar._has_point(Vector2(640, 40)) and not bar._has_point(Vector2(3, 3)), "the space above the bar does not")
	check(area.get_node("Interface/Help").get_global_rect().end.y <= bar.get_global_rect().end.y - bar.HEIGHT, "the help text ends above the bar")
	check(area.get_node("Interface/Help").get_minimum_size().x <= 800.0, "the help text fits between the demon and the angel")
	check(ProjectSettings.get_setting("rendering/textures/canvas_textures/default_texture_filter") == Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_LINEAR, "letters keep their thin lines at every resolution")
	check(area.get_node("Interface/Help").get_theme_font("font") == preload("res://assets/fonts/cinzel.woff2"), "text has the carved lettering")
	for button: Button in bar.get_node("Buttons").get_children():
		var letters := button.get_theme_font("font").get_string_size(button.text, HORIZONTAL_ALIGNMENT_LEFT, -1, button.get_theme_font_size("font_size"))
		check(letters.x <= button.size.x - 4.0, "%s fits on its button" % button.text)
	check(not await click_reaches_ground(area, bar.global_position + Vector2(640, 170)), "clicking the bar does not walk")
	var windows: Array[Control] = [hud.get_node("StatWindow"), hud.get_node("InventoryWindow"), hud.get_node("SkillWindow")]
	var before: Array = windows.map(func(window: Control) -> bool: return window.visible)
	var normal := root.size
	for window: Control in windows:
		window.show()
	for size: Vector2i in root.get_node("Settings").SIZES:
		root.size = size
		await process_frame
		await process_frame
		var screen := root.get_visible_rect()
		var rect := bar.get_global_rect()
		check(rect.size.x == 1280.0 and absf(rect.get_center().x - screen.get_center().x) < 1.0 and is_equal_approx(rect.end.y, screen.end.y),
				"the bar keeps its width, in the middle at the bottom, at %d x %d" % [size.x, size.y])
		var clear := true
		for window: Control in windows:
			clear = clear and screen.encloses(window.get_global_rect())
		check(clear, "every window is on the screen at %d x %d" % [size.x, size.y])
	root.size = normal
	for i: int in windows.size():
		windows[i].visible = before[i]
	await process_frame
	await process_frame
	for name: String in ["Inventory", "Skills"]:
		var button: Button = bar.get_node("Buttons/" + name)
		for down: bool in [true, false]:
			await mouse(button.get_global_rect().get_center(), down)
		check(hud.get_node(name.trim_suffix("s") + "Window").visible, "the %s button opens its window" % name)
	for i: int in windows.size():
		windows[i].visible = before[i]


func check_inventory_window(area: Node) -> void:
	var hud: Control = area.get_node("Interface/Hud")
	var window: Control = hud.get_node("InventoryWindow")
	var view: Control = window.find_child("View", true, false)
	var bag: RefCounted = area.inventory
	check(not window.visible, "the inventory starts closed")
	check(area.stats.total("armour") == 5, "the C window counts the worn tunic")
	await press_key(KEY_I)
	check(window.visible, "I opens the inventory")
	await press_key(KEY_C)
	var normal := root.size
	var sizes: Array[Vector2i] = root.get_node("Settings").SIZES
	for size: Vector2i in sizes:
		root.size = size
		await process_frame
		await process_frame
		var rect := window.get_global_rect()
		var screen := root.get_visible_rect()
		var other: Rect2 = hud.get_node("StatWindow").get_global_rect()
		check(screen.encloses(rect) and not rect.intersects(other) and is_equal_approx(rect.end.x, screen.end.x) and rect.position.y == 0.0
				and other.position == Vector2.ZERO, "the inventory and the stat window sit in the top corners at %d x %d" % [size.x, size.y])
		check(rect.position.x > root.get_visible_rect().get_center().x + 25.0, "and leaves the character in view")
	root.size = normal
	await process_frame
	await process_frame

	await item_tests.check_reading(self, area)
	var origin := view.global_position
	var axe: Vector2 = origin + view.grid_rect("bag").position + Vector2(20, 60)
	var slot: Vector2 = origin + view.slot_rect("weapon").get_center()
	await mouse(axe, true)
	await mouse(axe, false)
	check(bag.held.get("id") == "two_handed_axe" and not area._holding, "a click picks up the axe without walking")
	await mouse(slot, true)
	await mouse(slot, false)
	check(bag.equipped.weapon.id == "two_handed_axe" and bag.held.id == "iron_sword", "a second click equips it and hands over the sword")
	check(area.stats.weapon == { "class": "axe", "damage": [6.0, 11.0], "speed": 1.15 }, "the worn axe's damage and speed reach the character")
	check(bag.stats == area.stats, "requirements look at the character's own attributes")
	var free: Vector2 = origin + view.grid_rect("bag").position + Vector2(10, 40)
	await mouse(free, true)
	await mouse(free, false)
	check(bag.held.is_empty() and bag.grids.bag[0].item.id == "iron_sword", "the sword goes in the bag")
	var chest: Vector2 = origin + view.slot_rect("chest").get_center()
	await mouse(chest, true)
	await mouse(chest, false)
	check(area.stats.total("armour") == 0, "armour drops when the tunic is taken off")
	await mouse(chest, true)
	await mouse(chest, false)
	check(area.stats.total("armour") == 5, "and returns when it is put back on")
	var to: Vector2 = origin + view.grid_rect("bag").end - Vector2(10, 10)
	await mouse(slot, true)
	await mouse(to, false)
	check(bag.held.is_empty() and bag.grids.bag[1].at == Vector2i(10, 1), "dragging works too, and stays inside the bag")
	await mouse(origin + view.grid_rect("charms").get_center(), true)
	await mouse(origin + view.grid_rect("charms").get_center(), false)
	await mouse(to, true)
	await mouse(to, false)
	await press_key(KEY_ESCAPE)
	check(not window.visible and not hud.get_node("StatWindow").visible and not paused, "Esc closes both windows")
	check(bag.held.is_empty() and bag.grids.bag.size() == 2, "closing puts a held item back in the bag")


func check_skills(data: Node) -> void:
	var problems := func(rules: Dictionary) -> int: return data.validate_skills(rules, data.classes).size()
	check(problems.call(data.skills) == 0, "the skill file has no problems")
	check(data.skills.classes.northborn.map(func(tab: Dictionary) -> String: return tab.name)
			== ["Weapons", "Frost", "Runes", "Offensive passives", "Defensive passives"], "Northborn has five skill tabs")
	check(problems.call({}) > 0, "an empty skill file is reported, not a crash")
	var odd: Dictionary = data.skills.duplicate(true)
	odd.classes.northborn.pop_back()
	check(problems.call(odd) == 1, "a missing tab is reported")
	odd = data.skills.duplicate(true)
	odd.classes.northborn[0].skills.tab_1_skill_1.at = [3.0, 0.0]
	check(problems.call(odd) == 1, "a skill outside its tab is reported")
	odd = data.skills.duplicate(true)
	odd.classes.northborn[0].skills.tab_1_skill_1.at = odd.classes.northborn[0].skills.tab_1_skill_2.at
	check(problems.call(odd) == 1, "two skills in one place are reported")
	odd = data.skills.duplicate(true)
	odd.classes.northborn[0].skills.tab_1_skill_1.after = ["tab_1_skill_4", "nothing"]
	check(problems.call(odd) == 2, "arrows from below or from nowhere are reported")
	odd = data.skills.duplicate(true)
	odd.classes.northborn[1].skills["tab_1_skill_1"] = { "name": "x", "description": "", "at": [2.0, 5.0] }
	check(problems.call(odd) == 1, "the same skill in two tabs is reported")
	var empty: Array = load("res://scripts/skill_tree.gd").tabs_of(data.skills, "class_1")
	check(empty.size() == 5 and empty[4].skills.is_empty(), "a class without skills gets five empty tabs")
	odd = data.skills.duplicate(true)
	odd.tabs[0].erase("passive")
	check(problems.call(odd) == 1, "a tab must say whether it is passive")
	check(data.skills.tabs.map(func(tab: Dictionary) -> bool: return tab.passive) == [false, false, false, true, true], "three tabs are active and two passive")
	odd = data.skills.duplicate(true)
	odd.row_levels.pop_back()
	check(problems.call(odd) == 1, "a row without a level is reported")


func make_tree(data: Node, level: int) -> RefCounted:
	var stats: RefCounted = load("res://scripts/character_stats.gd").new(data.classes.northborn, data.stats)
	stats.level = level
	return load("res://scripts/skill_tree.gd").new(data.skills, "northborn", stats)


func check_skill_points(data: Node) -> void:
	var tree: RefCounted = make_tree(data, 1)
	check(tree.unspent_points() == 0 and not tree.learn("tab_1_skill_1"), "a level 1 character has no skill points")
	tree = make_tree(data, 5)
	check(tree.unspent_points() == 4, "each level after the first gives one skill point")
	check(tree.learn("tab_1_skill_1") and tree.rank("tab_1_skill_1") == 1 and tree.unspent_points() == 3, "a point goes in a skill of the first row")
	check(not tree.learn("tab_1_skill_4") and tree.missing("tab_1_skill_4") == PackedStringArray(["Needs level 6"]), "the second row needs level 6")
	tree = make_tree(data, 6)
	check(tree.missing("tab_1_skill_4") == PackedStringArray(["Needs %s first" % tree.skills.tab_1_skill_1.name]) and not tree.learn("tab_1_skill_4"), "an arrow means the skill above comes first")
	tree.learn("tab_1_skill_1")
	check(tree.learn("tab_1_skill_4"), "and then it can be learned")
	check(not tree.learn("tab_1_skill_4") and tree.level_needed("tab_1_skill_4") == 7, "every next point needs one more level")
	check(not tree.learn("nothing"), "an unknown skill can't be learned")
	var levels: Array = range(6).map(func(row: int) -> int: return int(data.skills.row_levels[row]))
	check(levels == [1, 6, 12, 18, 24, 30], "the rows need the levels of Diablo 2")
	tree = make_tree(data, 90)
	for i: int in 25:
		tree.learn("tab_1_skill_1")
	check(tree.rank("tab_1_skill_1") == 20 and tree.unspent_points() == 69, "a skill takes 20 points at most")
	tree.learn("tab_1_skill_3")
	check(not tree.can_learn("tab_1_skill_10"), "a skill with two arrows needs both skills above")
	var again: RefCounted = make_tree(data, 90)
	again.restore(JSON.parse_string(JSON.stringify(tree.to_save())))
	check(again.to_save() == tree.to_save() and again.unspent_points() == 68, "skill points are back after saving and loading")
	again.restore({ "gone": 5, "tab_1_skill_1": "x", "tab_1_skill_2": 99 })
	check(again.to_save() == { "tab_1_skill_2": 20 }, "a damaged save or removed skill is not a crash")
	check_skill_resets(data)


func check_skill_resets(data: Node) -> void:
	var tree: RefCounted = make_tree(data, 10)
	var binds: RefCounted = load("res://scripts/skill_binds.gd").new(tree)
	check(not tree.reset(), "there is nothing to reset when no points are spent")
	tree.learn("tab_1_skill_1")
	binds.bind("q", "tab_1_skill_1")
	binds.bind("left", "move")
	check(tree.reset() and tree.unspent_points() == 9 and tree.rank("tab_1_skill_1") == 0, "a reset takes all points back")
	check(binds.at("q") == "" and binds.at("left") == "move", "and only the skill leaves the bar")
	tree.restore({ "tab_1_skill_1": 1, "resets_used": 3 })
	check(tree.to_save() == { "tab_1_skill_1": 1 }, "characters from when resets were free can still be loaded")
	check(data.items.values().all(func(item: Dictionary) -> bool: return item.get("use") != "reset_skills" or not item.has("drop_chance")), "the reset scroll doesn't drop, as only the quest gives a reset")


func check_skill_window(area: Node) -> void:
	var hud: Control = area.get_node("Interface/Hud")
	var window: Control = hud.get_node("SkillWindow")
	var view: Control = window.get_node("View")
	var help: Control = area.get_node("Interface/Help")
	check(not window.visible and help.visible, "the skill window starts closed")
	await press_key(KEY_T)
	check(window.visible and not help.visible, "T opens the skill window")
	await press_key(KEY_T)
	check(not window.visible and help.visible, "T closes it again")
	await press_key(KEY_I)
	await press_key(KEY_T)
	check(window.visible and not hud.get_node("InventoryWindow").visible, "the skill window takes the place of the inventory")
	await press_key(KEY_I)
	check(not window.visible and hud.get_node("InventoryWindow").visible, "and the other way round")
	await press_key(KEY_T)
	await press_key(KEY_C)
	var normal := root.size
	for size: Vector2i in root.get_node("Settings").SIZES:
		root.size = size
		await process_frame
		await process_frame
		var rect := window.get_global_rect()
		var screen := root.get_visible_rect()
		check(screen.encloses(rect) and rect.position.x > screen.get_center().x + 25.0 and rect.position.y == 0.0
				and is_equal_approx(rect.end.x, screen.end.x), "the skill window sits in the top right corner at %d x %d" % [size.x, size.y])
	root.size = normal
	await process_frame
	await process_frame
	var opened: Array[int] = []
	for i: int in [4, 3, 2, 1, 0]:
		await mouse(view.global_position + view.tab_rect(i).get_center(), true)
		check(not area._holding, "clicking skill tab %d does not walk" % (i + 1))
		await mouse(view.global_position + view.tab_rect(i).get_center(), false)
		opened.append(view.open_tab)
	check(opened == [4, 3, 2, 1, 0], "each of the five tabs opens with a click")
	check_skill_paths(view)
	var skill: Vector2 = view.skill_rect("tab_1_skill_1").get_center()
	var tree: RefCounted = area.skills
	var level: int = area.stats.level
	area.stats.level = 1
	await press_at(view.global_position + skill)
	check(tree.rank("tab_1_skill_1") == 0, "clicking a skill without points does nothing")
	area.stats.level = 6
	check(view._get_tooltip(skill) == view.describe(tree.skills.tab_1_skill_1) + "\nPoints: 0 / 20\nClick to add a point", "pointing at a skill shows what it is and its points")
	var shown := SkillTooltip.coloured("Ice Blow\nDeals 20 cold damage.\nNeeds level 12")
	check(shown.contains("[color=#a9c4ff]20[/color]") and shown.contains("[color=#7fb2ff]cold[/color]") and shown.contains("[color=#e8685a]Needs level 12"),
			"a skill's numbers, kind of damage and needs stand out in colour")
	await press_at(view.global_position + skill)
	check(tree.rank("tab_1_skill_1") == 1 and tree.unspent_points() == 4 and not area._holding, "clicking a skill puts a point in it")
	check("Needs level 12" in view._get_tooltip(view.skill_rect("tab_1_skill_5").get_center()), "pointing at a later skill shows what it needs")
	area.stats.level = level
	var long := "word ".repeat(30).strip_edges()
	var wrapped: String = view._wrap(long)
	check(wrapped.replace("\n", " ") == long and wrapped.count("\n") == 3, "long descriptions are split over lines")
	await press_key(KEY_ESCAPE)
	check(not window.visible and not paused, "Esc closes the skill window")


func check_skill_paths(view: Control) -> void:
	var crossed: PackedStringArray = []
	for tab: int in view.tree.tabs.size():
		view.open_tab = tab
		var skills: Dictionary = view.tree.tabs[tab].skills
		for id: String in skills:
			for before: String in skills[id].get("after", []):
				var points: PackedVector2Array = view.path(before, id)
				for other: String in skills:
					for i: int in points.size() - 1:
						var line := Rect2(points[i], Vector2.ZERO).expand(points[i + 1]).grow(1.0)
						if other not in [before, id] and view.skill_rect(other).intersects(line):
							crossed.append("%s to %s crosses %s" % [before, id, other])
	view.open_tab = 0
	check(crossed.is_empty(), "no arrow runs through another skill %s" % ", ".join(crossed))


func check_binds(data: Node) -> void:
	var tree: RefCounted = make_tree(data, 30)
	tree.restore({ "tab_3_skill_3": 1, "tab_1_skill_1": 1 })
	var script: GDScript = load("res://scripts/skill_binds.gd")
	var binds: RefCounted = script.new(tree)
	check(not binds.bind("q", "tab_1_skill_2"), "a skill that is not learned can't be bound")
	tree.restore({ "tab_3_skill_3": 1, "tab_1_skill_1": 1, "tab_4_skill_1": 1, "tab_5_skill_1": 1 })
	check(not binds.bind("q", "tab_4_skill_1") and not binds.bind("q", "tab_5_skill_1"), "passives can't be bound")
	check(binds.SLOTS.size() == 10 and binds.at("left") == "attack" and binds.at("q") == "", "left click starts as attack, the rest empty")
	check(binds.bind("q", "tab_3_skill_3") and binds.describe("q") == "%s (Runes)" % tree.skills.tab_3_skill_3.name, "an active skill from any tab can be bound to Q")
	check(binds.bind("left", "tab_1_skill_1") and binds.bind("left", "move"), "left click can hold a skill or be move only")
	check(binds.bind("w", "attack") and binds.describe("w") == "Attack", "the basic attack can go on any key")
	check(not binds.bind("w", "move") and not binds.bind("left", "") and not binds.bind("w", "nothing") and not binds.bind("x", ""),
			"only left click can be move only, and unknown skills are refused")
	var again: RefCounted = script.new(tree)
	again.restore(JSON.parse_string(JSON.stringify(binds.to_save())))
	check(again.to_save() == binds.to_save() and again.at("q") == "tab_3_skill_3", "binds are back after saving and loading")
	again.restore({ "right": "" })
	check(again.at("right") == "attack", "a right button that started empty now attacks")
	again.bind("right", "")
	again.restore(JSON.parse_string(JSON.stringify(again.to_save())))
	check(again.at("right") == "", "but one the player emptied stays empty")
	again.restore({ "left": 5, "q": "gone", "w": "move" })
	check(again.at("left") == "attack" and again.at("q") == "" and again.at("w") == "", "a damaged save or removed skill is not a crash")
	check(SkillIcon.initials("Skill 10") == "S10" and SkillIcon.initials("Frost nova") == "FN", "skills without an icon show initials")


func check_skill_bar(area: Node) -> void:
	var hud: Control = area.get_node("Interface/Hud")
	var bar: Control = hud.skill_bar
	var picker: Control = hud.skill_picker
	var binds: RefCounted = area.binds
	var slot := func(id: String) -> Vector2: return bar.global_position + bar.slot_rect(id).get_center()
	var click := func(at: Vector2) -> void:
		await mouse(at, true)
		await mouse(at, false)
	var normal := root.size
	for size: Vector2i in root.get_node("Settings").SIZES:
		root.size = size
		await process_frame
		await process_frame
		await click.call(slot.call("f"))
		await process_frame
		var clear := root.get_visible_rect().encloses(picker.get_global_rect()) and root.get_visible_rect().encloses(bar.get_global_rect())
		clear = clear and not picker.get_global_rect().intersects(bar.get_global_rect())
		check(picker.visible and clear, "the skill bar and its list fit at %d x %d" % [size.x, size.y])
		picker.close()
	root.size = normal
	await process_frame
	await process_frame

	var used: Array = []
	bar.used.connect(func(id: String, skill: String) -> void: used.append([id, skill]))
	await press_key(KEY_Q)
	check(used.is_empty(), "an empty key does nothing")
	check(not picker.choices().has("tab_2_skill_4"), "skills that are not learned are not listed")
	area.skills.restore({ "tab_1_skill_1": 1, "tab_2_skill_4": 1 })
	area.player.stop()
	await click.call(slot.call("q"))
	check(picker.visible and not area._holding and not area.player.is_walking(), "clicking a slot opens the list without walking")
	await process_frame
	await click.call(picker.view.global_position + picker.choices()["tab_2_skill_4"].get_center())
	check(binds.at("q") == "tab_2_skill_4" and not picker.visible, "clicking a skill binds it and closes the list")
	await press_key(KEY_Q)
	check(used == [["q", "tab_2_skill_4"]], "Q uses its skill")
	var settings: Node = root.get_node("Settings")
	settings.set_key("skill_q", KEY_SPACE)
	await press_key(KEY_Q)
	await press_key(KEY_SPACE)
	check(used.size() == 2 and used[1][0] == "q" and bar.slot_name("q") == "Space", "a slot follows its key when that is changed in the settings")
	settings.set_key("skill_q", KEY_Q)
	used.pop_back()
	binds.bind("right", "tab_1_skill_1")
	var event := InputEventMouseButton.new()
	event.button_index = MOUSE_BUTTON_RIGHT
	event.pressed = true
	event.position = Vector2(640, 250)
	event.global_position = event.position
	root.push_input(event, true)
	check(used.size() == 2 and used[1] == ["right", "tab_1_skill_1"], "right click uses its skill")
	check(not area._holding, "right click does not walk")
	var let_go: Array = []
	bar.released.connect(func(id: String, what: String) -> void: let_go.append([id, what]))
	event.pressed = false
	root.push_input(event, true)
	check(let_go == [["right", "tab_1_skill_1"]], "letting go of the right button is noticed")
	for what: String in ["tab_1_skill_1", "move", "attack"]:
		binds.bind("left", what)
		check(await click_reaches_ground(area, Vector2(640, 250)), "left click walks when bound to %s" % what)
	await click.call(slot.call("w"))
	await click.call(slot.call("w"))
	check(not picker.visible, "clicking the slot again closes the list")
	await click.call(slot.call("w"))
	await press_key(KEY_ESCAPE)
	check(not picker.visible and not paused, "Esc closes the list")
	await click.call(slot.call("w"))
	await click.call(Vector2(640, 100))
	check(not picker.visible, "clicking elsewhere closes the list")
	area.player.stop()


func check_trade(data: Node) -> void:
	check(data.validate_trade(data.trade, data.inventory).is_empty() and data.validate_npcs(data.npcs, data.areas).is_empty() \
			and data.validate_stock(data.npcs, data.trade, data.items).is_empty(), "the NPC and trade files have no problems")
	check(not data.validate_trade({}, data.inventory).is_empty() and not data.validate_npcs({ "x": {}, "y": 3 }, {}).is_empty(),
			"empty NPC and trade files are reported, not a crash")
	var odd: Dictionary = data.areas.duplicate(true)
	odd.test_area.npcs[0].at = [0.5, 0.5]
	odd.test_area.npcs[1].id = "nobody"
	odd.test_area.npcs[2].at = [4.5, 13.5]
	check(data.validate_npcs(data.npcs, odd).size() == 3, "people in a wall, on the start or not in the file are reported")
	odd = { "x": data.npcs.merchant_1.duplicate() }
	odd.x.seconds = 0.0
	check(data.validate_npcs(odd, {}).size() == 1, "a movement that takes no time is reported")
	var sheet: GDScript = load("res://scripts/player.gd")             # by path: its name can't be used before the game runs
	for id: String in data.npcs:
		var pictures: Vector2i = load(data.npcs[id].sprite).get_size()
		check(pictures.x % int(data.npcs[id].get("columns", sheet.COLUMNS)) == 0 and pictures.y % sheet.ROWS == 0, "%s's pictures fit their columns and rows" % id)
	odd = data.npcs.duplicate(true)
	odd.merchant_1.stock = ["nothing", "iron_sword"]
	odd.merchant_2.magic_stock = ["nothing"]
	var unpriced: Dictionary = data.items.duplicate(true)
	unpriced.iron_sword.erase("price")
	check(data.validate_stock(odd, data.trade, unpriced).size() == 3, "goods that don't exist or have no price are reported")

	var stats: RefCounted = load("res://scripts/character_stats.gd").new(data.classes.northborn, data.stats)
	var items := test_items()
	items.sword.price = 100.0
	items.axe.price = 90000.0
	items.ring.price = 1.0
	var bag: RefCounted = load("res://scripts/inventory.gd").new(data.inventory, items)
	bag.gold = 150
	var shop: RefCounted = load("res://scripts/shop.gd").new(data.trade, ["sword", "sword", "axe"], bag, stats)
	check(shop.tabs[1].size() == 3 and shop.tabs[0].is_empty(), "goods go on the tab of their type")
	check(shop.buy(1, 0) == "" and bag.gold == 50 and bag.grids.bag.size() == 1 and shop.tabs[1].size() == 2, "buying moves the item and takes the gold")
	check(shop.buy(1, 0) != "" and bag.gold == 50 and bag.grids.bag.size() == 1, "too little gold buys nothing")
	bag.stash_gold = 49
	check(shop.buy(1, 0) != "" and bag.stash_gold == 49, "nor does too little in the bag and stash together")
	bag.stash_gold = 80
	check(shop.paid_from_stash(shop.tabs[1][0].item) == 50 and shop.buy(1, 0) == "" and bag.gold == 0 and bag.stash_gold == 30,
			"what the character doesn't carry is paid from the stash")
	check(shop.sell("bag", 1) == "" and bag.gold == 25 and bag.stash_gold == 30, "selling pays into the bag, not the stash")
	bag.gold = 50
	bag.stash_gold = 0
	check(shop.sell("bag", 0) == "" and bag.gold == 75 and bag.grids.bag.is_empty() and shop.tabs[1].size() == 3, "selling pays a quarter, and the item can be bought back")
	check(shop.sell_price({ "id": "axe" }) == 5000 and shop.sell_price({ "id": "ring" }) == 1, "an item sells for 1 to 5000 gold")
	bag.held = { "id": "trinket" }
	check(shop.sell_held() != "" and not bag.held.is_empty(), "an item without a price can't be sold")
	bag.held = { "id": "axe" }
	bag.gold = 9000
	check(shop.sell_held() != "" and bag.held.id == "axe" and bag.gold == 9000, "a level 1 character can't go over 10000 gold")
	stats.level = 2
	check(shop.sell_held() == "" and bag.gold == 14000 and bag.held.is_empty(), "a level 2 character can")
	for x: int in range(0, 12, 2):
		bag.held = { "id": "axe" }
		bag.click_grid("bag", Vector2i(x, 0))
	check(shop.buy(1, 0) != "" and bag.gold == 14000 and shop.tabs[1].size() == 4, "a full bag buys nothing")
	var again: RefCounted = load("res://scripts/inventory.gd").new(data.inventory, items)
	again.restore(JSON.parse_string(JSON.stringify(bag.to_save())))
	check(again.gold == 14000, "gold is saved")
	again.gold = 500
	again.restore({ "bag": [] })
	check(again.gold == 500, "a character from before gold gets the starting gold")


## Clicks a person in the test area, then talks and trades with real clicks.
func check_talking(area: Node) -> void:
	var hud: Control = area.get_node("Interface/Hud")
	var menu: Control = hud.npc_menu
	var trade: Control = hud.trade_view
	var bag: RefCounted = area.inventory
	var npc: Node2D = area._npcs[0]
	var body: Sprite2D = npc._sprite
	var shown := {}
	for i: int in body.hframes * 2:
		npc._process(npc._loop / body.hframes / 2.0)
		shown[body.frame_coords.x] = true
	check(body.hframes > 1 and shown.size() == body.hframes, "the blacksmith moves while he waits, through all his pictures (%d)" % shown.size())
	area.player.stop()
	area.player.grid_position = Vector2(4.5, 13.5)
	await process_frame
	await process_frame
	await click_npc(npc)
	check(area._going_to == npc and not menu.visible and not area._holding, "clicking someone far away walks to them first")
	await wait_for(menu)
	check(menu.visible and not area.player.is_walking(), "the menu opens on arrival")
	check(area.player.grid_position.distance_to(npc.grid_position) <= area.TALK_DISTANCE, "next to them")
	await process_frame
	check(choices(menu) == ["Talk", "Trade", "Cancel"], "a merchant can be talked to and traded with")
	await choose(menu, "Talk")
	await choose(menu, "Topic 2")
	check(hud.npc_text.visible and not menu.visible, "a topic opens its text")
	for i: int in 200:
		hud.npc_text._roll(10.0)
	var label: Label = hud.npc_text.label
	check(label.position.y + label.get_minimum_size().y <= hud.npc_text.box.size.y + 1.0, "the end of a long text comes into view")
	await press_key(KEY_ESCAPE)
	check(menu.visible and not hud.npc_text.visible, "Esc goes back from the text to the menu")
	await press_key(KEY_SPACE)
	check(not menu.visible and not paused, "Space closes the menu")

	await click_npc(npc)
	await wait_for(menu)
	await press_key(KEY_C)
	await choose(menu, "Trade")
	await process_frame
	check(hud.trade_window.visible and hud.inventory_window.visible and not hud.stat_window.visible, "Trade opens the goods beside the inventory")
	var normal := root.size
	for size: Vector2i in root.get_node("Settings").SIZES:
		root.size = size
		for i: int in 3:
			await process_frame
		var rect: Rect2 = hud.trade_window.get_global_rect()
		var clear := root.get_visible_rect().encloses(rect)
		for other: String in ["InventoryWindow", "Bar/LifeGlobe", "Bar/ManaGlobe"]:
			clear = clear and not rect.intersects(hud.get_node(other).get_global_rect())
		check(clear, "the trade window fits next to everything at %d x %d" % [size.x, size.y])
	root.size = normal
	for i: int in 3:
		await process_frame

	var origin := trade.global_position
	var before: int = bag.grids.bag.size()
	var worn: Dictionary = bag.equipped.duplicate(true)
	var goods: int = trade.shop.tabs[1].size()
	check(bag.gold == 500 and trade.open_tab == 0, "trading starts with 500 gold, on the first tab with goods")
	await press_at(origin + trade.tab_rect(1).get_center())
	check(trade.open_tab == 1, "Nicklas has weapons on the second tab")
	var sword: Vector2 = origin + trade.goods_rect(trade.shop.tabs[1][0]).get_center()
	await press_at(sword)
	check(hud.question.visible and bag.gold == 500, "clicking goods asks first")
	await press_key(KEY_I)
	check(hud.trade_window.visible, "other keys wait for the answer")
	var pressed: Array = []
	area.binds.bind("q", "attack")
	hud.skill_bar.used.connect(func(id: String, _what: String) -> void: pressed.append(id))
	await press_key(KEY_Q)
	check(pressed.is_empty(), "skill keys do nothing while trading")
	await press_at(hud.question.find_child("No").get_global_rect().get_center())
	check(not hud.question.visible and bag.gold == 500, "No buys nothing")
	await press_at(sword)
	await press_at(hud.question.find_child("Yes").get_global_rect().get_center())
	check(bag.gold == 440 and bag.grids.bag.size() == before + 1, "Yes buys the sword for 60 gold")
	sword = origin + trade.goods_rect(trade.shop.tabs[1][0]).get_center()
	await press_at(sword, MOUSE_BUTTON_RIGHT)
	check(bag.gold == 380 and bag.grids.bag.size() == before + 2 and trade.shop.tabs[1].size() == goods - 2, "a right click buys at once")

	var view: Control = hud.inventory_view
	var last := func() -> Vector2:
		var entry: Dictionary = bag.grids.bag[-1]
		return view.global_position + view._spaces_rect("bag", entry.at, entry.item).get_center()
	await press_at(last.call(), MOUSE_BUTTON_LEFT, true)
	check(bag.gold == 395 and bag.grids.bag.size() == before + 1, "Ctrl and click sells at once, for 15 gold")
	await press_at(origin + trade.button_rect(1).get_center())
	await process_frame
	await press_at(last.call())
	check(hud.question.visible and bag.held.is_empty(), "with the Sell button on, clicking an item asks first")
	await press_key(KEY_ENTER)
	check(bag.gold == 410 and bag.grids.bag.size() == before, "Enter says yes")
	await press_at(origin + trade.button_rect(1).get_center())
	await process_frame
	check(trade.mode == 0, "clicking Sell again turns it off")
	await press_at(origin + trade.goods_rect(trade.shop.tabs[1][-1]).get_center(), MOUSE_BUTTON_RIGHT)
	await mouse(last.call(), true)
	check(not bag.held.is_empty(), "an item can still be picked up")
	await mouse(origin + trade.grid_rect().get_center(), false)
	check(bag.held.is_empty() and bag.gold == 365, "dragging an item onto the goods sells it")
	check(bag.equipped == worn, "worn items stayed on")

	await press_key(KEY_ESCAPE)
	check(not hud.trade_window.visible and not hud.inventory_window.visible and not paused, "Esc closes both windows")
	await press_key(KEY_I)
	check(view.shop == null and not "Sells" in view._describe({ "id": "iron_sword" }), "prices are only shown while trading")
	await press_key(KEY_I)
	await click_npc(npc)
	await wait_for(menu)
	await choose(menu, "Trade")
	await press_at(Vector2(120, 300))
	check(not hud.trade_window.visible and not hud.inventory_window.visible, "walking away closes the trade")
	area.player.stop()

	area.player.grid_position = Vector2(11.5, 13.5)
	await process_frame
	await process_frame
	await click_npc(area._npcs[1])
	await wait_for(menu)
	check(choices(menu) == ["The Defiled Cellar", "Talk", "Trade", "Gamble", "Cancel"], "Lucy has a quest and gambles, but doesn't reset skills for free")
	await choose(menu, "Cancel")
	check(not menu.visible, "Cancel closes the menu")


## The test vendor has every item in the game, for free.
func check_admin_vendor(area: Node, data: Node) -> void:
	var hud: Control = area.get_node("Interface/Hud")
	var trade: Control = hud.trade_view
	var bag: RefCounted = area.inventory
	var npc: Node2D = area._npcs[2]
	area.player.stop()
	area.player.grid_position = Vector2(9.5, 3.6)
	await process_frame
	await process_frame
	await click_npc(npc)
	await wait_for(hud.npc_menu)
	await choose(hud.npc_menu, "Trade")
	for i: int in 3:
		await process_frame
	var shop: RefCounted = trade.shop
	var shown: Array = []
	var tidy := true
	for tab: int in shop.tabs.size():
		for page: Dictionary in shop.pages[tab]:
			for entry: Dictionary in page.goods:
				shown.append(entry.item.id)
				var rect := Rect2i(entry.at, bag.item_size(entry.item))
				tidy = tidy and Rect2i(Vector2i.ZERO, shop.size()).encloses(rect) and page.goods.all(func(other: Dictionary) -> bool:
					return other == entry or not rect.intersects(Rect2i(other.at, bag.item_size(other.item))))
	var wanted: Array = data.items.keys()
	shown.sort()
	wanted.sort()
	check(shown == wanted, "the admin vendor shows every item in the game once (%d)" % shown.size())
	check(tidy, "and nothing on a page overlaps")
	var normal := root.size
	for size: Vector2i in root.get_node("Settings").SIZES:
		root.size = size
		for i: int in 3:
			await process_frame
		var rect: Rect2 = hud.trade_window.get_global_rect()
		var inventory: Rect2 = hud.get_node("InventoryWindow").get_global_rect()
		var clear := root.get_visible_rect().encloses(rect) and not rect.intersects(inventory) and rect.size.is_equal_approx(inventory.size.floor())
		check(clear, "the admin vendor's window is as big as the inventory and fits at %d x %d" % [size.x, size.y])
	root.size = normal
	for i: int in 3:
		await process_frame

	var origin := trade.global_position
	await press_at(origin + trade.tab_rect(1).get_center())
	var first: String = shop.page_names(1)[0]
	await press_at(origin + trade.page_rect(2).get_center())
	check(shop.page(1) == 1 and shop.page_names(1)[1] != first, "the arrow turns to the next page")
	await press_at(origin + trade.page_rect(0).get_center())
	await press_at(origin + trade.page_rect(0).get_center())
	check(shop.page(1) == shop.pages[1].size() - 1, "going back from the first page opens the last")
	await press_at(origin + trade.page_rect(1).get_center())
	check(trade._page_menu.visible and trade._page_menu.item_count == shop.pages[1].size(), "clicking the page's name lists all pages")
	trade._page_menu.hide()
	trade._page_menu.id_pressed.emit(0)
	check(shop.page(1) == 0, "choosing one opens it")

	var gold: int = bag.gold
	var before: int = bag.grids.bag.size()
	var count: int = shop.tabs[1].size()
	var last: Dictionary = shop.tabs[1][-1]
	await press_at(origin + trade.goods_rect(last).get_center())
	check(not hud.question.visible and bag.gold == gold and bag.grids.bag.size() == before + 1, "a click takes an item for free")
	check(shop.tabs[1].size() == count, "and the vendor still has it")
	var got: Dictionary = bag.grids.bag[-1].item
	check(got.id == last.item.id and got.has(AdminShop.ANY_LEVEL) and bag.meets_requirements(got), "it can be worn whatever it requires")
	check(area._npcs[0].shop.sell_price(got) == 0, "it can't be sold for gold")
	var taken: Vector2 = hud.inventory_view.global_position + hud.inventory_view._spaces_rect("bag", bag.grids.bag[-1].at, got).get_center()
	await press_at(taken, MOUSE_BUTTON_LEFT, true)
	check(bag.gold == gold and bag.grids.bag.size() == before, "giving it back makes room")
	await press_at(origin + trade.choice_rect(2).get_center())
	var rares: Array = []
	for tab: int in shop.tabs.size():
		for page: Dictionary in shop.pages[tab]:
			rares.append_array(page.goods)
	check(shop.rarity == "rare" and rares.size() == data.items.values().filter(func(item: Dictionary) -> bool: return not item.type in ["flask", "charm"]).size() and rares.all(func(entry: Dictionary) -> bool:
			return data.items[entry.item.id].has("use") or (Sockets.is_insert(data.items[entry.item.id]) and not entry.item.has("rarity")) \
					or entry.item.get("rarity") == "rare" and entry.item.mods.size() <= 6), "every item except flasks and charms can be had as a rare, and Axioms and gems as they are")
	check(shop.page(1) == 0, "and the page stays the same")
	var rare: Dictionary = shop.tabs[1][0].item.duplicate(true)
	await press_at(origin + trade.goods_rect(shop.tabs[1][0]).get_center())
	got = bag.grids.bag[-1].item.duplicate(true)
	got.erase("any_level")
	check(got == rare and bag.meets_requirements(bag.grids.bag[-1].item), "the rare taken is the one that was shown, and it can be worn")
	check(shop.tabs[1][0].item.id == rare.id and shop.tabs[1][0].item != rare, "the next one has other modifiers")
	bag.take("bag", bag.grids.bag.size() - 1, 0)
	var rolls: String = str(shop.tabs[1])
	await press_at(origin + trade.choice_rect(4).get_center())
	check(str(shop.tabs[1]) != rolls and shop.rarity == "rare", "Reroll changes the modifiers")
	await press_at(origin + trade.choice_rect(3).get_center())
	var uniques: Array = []
	for tab: int in shop.tabs.size():
		for page: Dictionary in shop.pages[tab]:
			for entry: Dictionary in page.goods:
				uniques.append(entry.item.unique)
	uniques.sort()
	var all_uniques: Array = data.uniques.keys()
	all_uniques.sort()
	check(uniques == all_uniques, "every unique is there")
	var began := Time.get_ticks_msec()
	await press_at(origin + trade.choice_rect(0).get_center())
	check(shop.rarity == "normal" and Time.get_ticks_msec() - began < 300, "going back to normal is quick (%d ms)" % (Time.get_ticks_msec() - began))
	await press_key(KEY_ESCAPE)
	hud.inventory_view.shop = area._npcs[0].shop
	trade.open("x", area._npcs[0].shop)
	check(not trade.has_pages(), "other merchants have no pages")
	hud.inventory_view.shop = null


func click_npc(npc: Node2D) -> void:
	await press_at(npc.get_global_transform_with_canvas() * Vector2(0, -50))


## Waits up to ten seconds for a window to open.
func wait_for(window: Control) -> void:
	var began := Time.get_ticks_msec()
	while not window.visible and Time.get_ticks_msec() - began < 10000:
		await process_frame


func choices(menu: Control) -> Array:
	return menu.box.get_children().filter(func(child: Node) -> bool: return child is Button) \
			.map(func(button: Button) -> String: return button.text)


func choose(menu: Control, text: String) -> void:
	await process_frame
	await process_frame
	for button: Node in menu.box.get_children():
		if button is Button and button.text == text:
			await press_at(button.get_global_rect().get_center())
			return
	check(false, "the menu has %s" % text)


func press_at(at: Vector2, button := MOUSE_BUTTON_LEFT, ctrl := false) -> void:
	await mouse(at, true, button, ctrl)
	await mouse(at, false, button, ctrl)


func mouse(at: Vector2, down: bool, button := MOUSE_BUTTON_LEFT, ctrl := false) -> void:
	var move := InputEventMouseMotion.new()
	move.position = at
	move.global_position = at
	root.push_input(move, true)
	var event := InputEventMouseButton.new()
	event.button_index = button
	event.ctrl_pressed = ctrl
	event.position = at
	event.global_position = at
	event.pressed = down
	root.push_input(event, true)
	await process_frame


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
