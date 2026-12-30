extends RefCounted
## Checks of the life and mana flasks. Run by run_tests.gd.

var check: Callable


func check_data(tests: SceneTree, data: Node) -> void:
	check = tests.check
	check.call(Flasks.validate(data.flasks, {}).is_empty(), "the flask file has no problems")
	check.call(not Flasks.validate({}, {}).is_empty(), "an empty flask file is reported, not a crash")
	var odd: Dictionary = data.flasks.duplicate(true)
	odd.kinds.life.flasks.small_life_flask.per_drink = 50.0
	odd.kinds.mana.flasks.small_mana_flask.erase("seconds")
	odd.starting.flask_1 = "beer"
	check.call(Flasks.validate(odd, {}).size() == 3, "a flask that can't be drunk, one without a time and an unknown first one are reported")
	check_drinking(data)
	check_charges(data)
	check_modifiers(data)


## A Northborn with the first flasks, in or outside a town.
func _make(data: Node, town: bool) -> Flasks:
	var stats := CharacterStats.new(data.classes.northborn, data.stats)
	var inventory := Inventory.new(data.inventory, data.items, ItemModifiers.new(data.modifiers, data.uniques))
	inventory.stats = stats
	return Flasks.new(data.flasks, inventory, stats, town)


func check_drinking(data: Node) -> void:
	var flasks := _make(data, false)
	var stats := flasks._stats
	check.call(flasks.slots().size() == 5 and flasks.at("flask_1").id == "small_life_flask" and flasks.at("flask_2").id == "small_mana_flask",
			"a character has five flask slots and starts with a life and a mana flask")
	check.call(not flasks.drink("flask_1") and flasks.at("flask_1").charges == 21, "nothing is wasted at full life")
	check.call(not flasks.drink("flask_3"), "an empty slot does nothing")
	stats.life = 10
	check.call(flasks.drink("flask_1") and flasks.at("flask_1").charges == 14 and stats.life == 10, "a drink uses its charges, and nothing is recovered at once")
	for i: int in 60:
		flasks.advance(1.0 / 60.0)
	check.call(absi(stats.life - 30) <= 1, "after one of three seconds a third is recovered (%d)" % stats.life)
	for i: int in 140:
		flasks.advance(1.0 / 60.0)
	check.call(stats.life == 70 and flasks.working.is_empty(), "exactly 60 life in the end (%d)" % stats.life)
	stats.life = stats.max_life() - 5
	flasks.drink("flask_1")
	flasks.advance(1.0)
	check.call(stats.life == stats.max_life() and flasks.working.is_empty(), "recovery ends at full life")

	stats.life = 1
	stats.mana = 0
	flasks.refill()
	flasks._inventory.equipped.flask_3 = { "id": "sanctified_life_flask", "charges": 30.0 }
	flasks.drink("flask_1")
	flasks.drink("flask_3")
	flasks.drink("flask_2")
	check.call(flasks.working_now("life").item.id == "sanctified_life_flask", "of two drinks the fastest works first")
	flasks.working = flasks.working.filter(func(drunk: Dictionary) -> bool: return drunk.item.id != "sanctified_life_flask")
	flasks.drink("flask_1")
	flasks.advance(3.0)
	check.call(stats.life == 61 and flasks.working.size() == 1 and stats.mana == 25, "drinks of one kind wait for each other, life and mana don't (%d, %d)" % [stats.life, stats.mana])
	flasks.advance(3.0)
	check.call(stats.life == stats.max_life(), "the second one follows")
	stats.life = 0
	check.call(not flasks.drink("flask_1"), "the dead don't drink")


func check_charges(data: Node) -> void:
	var flasks := _make(data, false)
	var flask := flasks.at("flask_1")
	flask.charges = 0.0
	flasks._stats.life = 1
	check.call(not flasks.drink("flask_1"), "an empty flask gives nothing")
	for i: int in 7:
		check.call(not flasks.drink("flask_1"), "%d charges are not enough" % i)
		flasks.gain_from_kill()
	check.call(flasks.drink("flask_1") and flask.charges == 0, "seven kills are one drink")
	flasks.gain_from_kill("magic")
	check.call(flask.charges == 3.5, "better monsters give more")
	for i: int in 5:
		flasks.gain_from_kill("unique")
	check.call(flask.charges == 21, "a flask doesn't get more than full")
	flask.charges = 0.0
	flasks.advance(10.0)
	check.call(flask.charges == 0, "outside a town flasks don't fill by themselves")

	var bag := flasks._inventory
	flask.charges = 12.0
	bag.click_slot("flask_1")
	bag.click_slot("flask_4")
	flasks.check_worn()
	check.call(flasks.at("flask_4").charges == 12, "a flask keeps its charges in another slot")
	bag.click_slot("flask_4")
	bag.click_grid("bag", Vector2i(0, 0))
	bag.click_grid("bag", Vector2i(0, 0))
	bag.click_slot("flask_1")
	flasks.check_worn()
	check.call(flasks.at("flask_1").charges == 0, "a flask from the bag starts empty outside a town")
	flasks.in_town = true
	flasks.advance(data.flasks.town_refill_seconds / 2.0)
	check.call(is_equal_approx(flasks.at("flask_1").charges, 10.5), "in a town flasks fill up")
	bag.equipped.flask_5 = { "id": "small_life_flask" }
	flasks.check_worn()
	check.call(flasks.at("flask_5").charges == 21, "and new ones are full")
	flasks._stats.life = 1
	flasks.drink("flask_5")
	bag.click_slot("flask_5")
	flasks.check_worn()
	check.call(flasks.working.is_empty(), "a flask that is taken off stops working")

	var saved: Dictionary = JSON.parse_string(JSON.stringify(bag.to_save()))
	bag.equipped.clear()
	bag.restore(saved)
	var again := Flasks.new(data.flasks, bag, flasks._stats, false)
	check.call(again.at("flask_1").charges == 21 and bag.held.id == "small_life_flask", "flasks are saved, and full when the game starts")
	bag.equipped.clear()
	check.call(Flasks.new(data.flasks, bag, flasks._stats, false).at("flask_1").is_empty(), "the first flasks are given only once")
	bag.restore({ "gold": 5.0 })
	check.call(Flasks.new(data.flasks, bag, flasks._stats, false).at("flask_1").id == "small_life_flask", "characters from before there were flasks get them too")


func check_modifiers(data: Node) -> void:
	var roller := ItemRoller.new(data.items, data.modifiers, data.uniques)
	roller.random.seed = 5
	var rarities := {}
	var fine := true
	for i: int in 500:
		var item := roller.roll("grand_mana_flask", 80, ["magic", "rare"][i % 2])
		rarities[item.rarity] = true
		for mod: Dictionary in item.mods:
			fine = fine and (mod.id.begins_with("flask_") or mod.id.begins_with("working_"))
	check.call(rarities.keys() == ["magic"] and fine, "flasks are never rare, and roll only flask modifiers")
	check.call(roller.possible_modifiers("short_sword", 90).all(func(mod: String) -> bool: return not mod.begins_with("flask_") and not mod.begins_with("working_")),
			"other items don't roll them")
	var dropped := {}
	for i: int in 3000:
		var item := roller.drop(20)
		if data.items[item.id].type == "flask":
			dropped[data.items[item.id].flask] = true
	check.call(dropped.size() == 2, "life and mana flasks drop")

	var flasks := _make(data, false)
	var stats := flasks._stats
	var item := { "id": "small_life_flask", "rarity": "magic", "level": 80, "mods": [
			{ "id": "flask_recovers", "tier": 1, "values": [50] }, { "id": "flask_instant", "tier": 1, "values": [50] },
			{ "id": "flask_faster", "tier": 1, "values": [50] }, { "id": "flask_charges", "tier": 1, "values": [9] },
			{ "id": "flask_use", "tier": 1, "values": [28] }, { "id": "flask_gain", "tier": 1, "values": [50] },
			{ "id": "working_move_speed", "tier": 1, "values": [20] }, { "id": "working_elemental_resistances", "tier": 1, "values": [10] }] }
	flasks._inventory.equipped.flask_1 = item
	flasks.refill()
	check.call(flasks.numbers(item) == { "kind": "life", "recovers": 90, "seconds": 2.0, "charges": 30, "use": 5, "instant": 50, "gain": 50 },
			"modifiers change the flask itself %s" % flasks.numbers(item))
	check.call(flasks._inventory.worn_sum().is_empty() and flasks.adds().is_empty(), "a flask that doesn't work gives nothing")
	stats.life = 1
	flasks.drink("flask_1")
	check.call(stats.life == 46, "half at once")
	check.call(flasks.adds() == { "move_speed": 20, "fire_resistance": 10, "cold_resistance": 10, "lightning_resistance": 10 }, "it gives its bonuses while it works")
	flasks.drink("flask_1")
	check.call(flasks.adds().move_speed == 20, "but not twice")
	flasks.stop()
	check.call(flasks.adds().is_empty(), "and nothing after")
	item.charges = 0.0
	flasks.gain_from_kill()
	check.call(item.charges == 1.5, "50% more charges from kills")
	var text := flasks._inventory.describe(item)
	check.call("Recovers 90 life" in text and "A drink uses 5 of 30 charges" in text and "20% increased movement speed while it works" in text, "the tooltip says it all")


## With the real keys and the bar, in the area that is being played.
func check_in_area(tests: SceneTree, area: Node) -> void:
	check = tests.check
	area.set_process(true)
	var before: Dictionary = area.inventory.to_save().duplicate(true)
	var bar: FlaskBar = area.get_node("Interface/Hud/Bar/FlaskBar")
	area.inventory.equipped.flask_1 = { "id": "small_life_flask", "rarity": "magic", "level": 80, "charges": 21.0,
			"mods": [{ "id": "working_move_speed", "tier": 1, "values": [25] }] }
	area.inventory.changed.emit()
	var speed: float = area.player.speed
	area.stats.life = 5
	tests.press_key(KEY_1)
	await tests.process_frame
	check.call(area.flasks.working.size() == 1 and is_equal_approx(area.player.speed, speed * 1.25), "the key 1 drinks, and its bonus makes the character run faster")
	area.flasks.advance(3.1)
	check.call(area.stats.life >= 64 and is_equal_approx(area.player.speed, speed), "it wears off again")
	area.stats.life = 5
	await tests.press_at(bar.global_position + bar.slot_rect("flask_1").get_center())
	check.call(area.flasks.working.size() == 1, "a click on the flask drinks too")
	area.flasks.stop()
	area.stats.life = 100
	tests.press_key(KEY_J)
	await tests.process_frame
	check.call(area.stats.life == 50, "the test key takes half of the life")
	area.stats.life = area.stats.max_life()
	area.stats.mana = area.stats.max_mana()
	area.inventory.restore(JSON.parse_string(JSON.stringify(before)))
	area.inventory.changed.emit()
