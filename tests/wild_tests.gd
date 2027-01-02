extends RefCounted
## Checks of the wild areas, the monsters, and dying. Run by run_tests.gd.


func run(tests: SceneTree, data: Node, characters: Node) -> void:
	check_wrong_data(tests, data)
	check_areas(tests, data)
	check_ranks(tests, data)
	check_pictures(tests, data)
	check_losing_xp(tests, data)
	await check_travel(tests, data, characters)


func check_wrong_data(tests: SceneTree, data: Node) -> void:
	var odd: Dictionary = data.monsters.duplicate(true)
	odd.skeleton.life = [9.0, 3.0]
	odd.ghost.sheets = "nobody"
	tests.check(data.validate_monsters(odd, data.monster_sheets).size() == 2, "wrong monsters are reported")
	var cut: Dictionary = data.monster_sheets.duplicate(true)
	cut.ghost.erase("die")
	cut.skeleton.walk.cells.pop_back()
	tests.check(data.validate_monsters(data.monsters, cut).size() == 2, "missing pictures of monsters are reported")
	odd = data.areas.duplicate(true)
	odd.camp.exits[0].to = "nowhere"
	odd.grave_fields.field.packs[0].monsters = ["dragon"]
	tests.check(data.validate_wilds(odd, data.places, data.monsters, data.objects).size() == 2, "wrong exits and wrong monsters in an area are reported")
	odd = data.places.duplicate(true)
	odd.cathedral.objects[0].id = "castle"
	tests.check(data.validate_wilds(data.areas, odd, data.monsters, data.objects).size() == 1, "an unknown object in a place is reported")


func check_areas(tests: SceneTree, data: Node) -> void:
	var rules: Dictionary = data.areas.grave_fields.field
	var began := Time.get_ticks_usec()
	var made := Wilds.make(data.areas.grave_fields, data.places, data.objects, 1)
	var took := (Time.get_ticks_usec() - began) / 1000.0
	var map := AreaMap.new(made)
	var arrive := Vector2(made.exits[0].arrive[0], made.exits[0].arrive[1])
	var back := Vector2(made.exits[0].box[0] + 0.3, arrive.y)
	tests.check(map.fits(arrive) and Wilds._reaches(map, arrive, back), "the way back can be reached from the wild area")
	var leaked := false
	for y: int in made.map.size():
		leaked = leaked or map.fits(Vector2(0.5, y + 0.5)) and Wilds._reaches(map, arrive, Vector2(0.5, y + 0.5))
	tests.check(not leaked, "nobody can leave the map")
	# The whole rectangle is open, right into its corners.
	var far: float = rules.gate - 4.0
	tests.check([Vector2(4.5, 4.5), Vector2(4.5, rules.size[1] - 4.5), Vector2(far, rules.size[1] - 4.5)].all(func(corner: Vector2) -> bool: return Wilds._reaches(map, arrive, corner)), "the corners of the wild area can be walked to")
	var waypoint := Vector2(made.waypoint[0], made.waypoint[1])
	tests.check([Vector2.ZERO, Vector2(1, 1), Vector2(-1, 1), Vector2(1, -1), Vector2(-1, -1)].all(func(corner: Vector2) -> bool: return Wilds._reaches(map, arrive, waypoint + corner * 1.2)), "the waypoint has a clear spot")
	var door: Dictionary = made.exits.filter(func(exit: Dictionary) -> bool: return exit.to == "cathedral_nave")[0]
	tests.check(Wilds._reaches(map, arrive, Vector2(door.arrive[0], door.arrive[1])), "the door of the cathedral can be reached")
	tests.check(door.arrive[0] > rules.size[0] * 0.65 and door.arrive[1] < rules.size[1] * 0.4, "the cathedral stands in the upper right corner")
	var stuck: Array = made.monsters.filter(func(monster: Dictionary) -> bool: return not Wilds._reaches(map, arrive, Vector2(monster.at[0], monster.at[1])))
	tests.check(stuck.is_empty(), "every monster can be reached %s" % str(stuck))
	tests.check(made.monsters.size() >= 25, "there are monsters (%d)" % made.monsters.size())
	tests.check(took < 6000.0, "a wild area is made quickly (%.0f ms)" % took)
	var again := Wilds.make(data.areas.grave_fields, data.places, data.objects, 5)
	tests.check(made.map == again.map and made.objects == again.objects and made.monsters == again.monsters, "the wild area is the same every time")


func check_ranks(tests: SceneTree, data: Node) -> void:
	var made := Wilds.make(data.areas.grave_fields, data.places, data.objects, 11, data.monster_ranks)
	var count := { "magic": 0, "rare": 0, "unique": 0 }
	var packs := {}
	for monster: Dictionary in made.monsters:
		if monster.has("rank"):
			count[monster.rank] += 1
		if monster.has("pack"):
			packs[monster.pack] = packs.get(monster.pack, 0) + 1
	tests.check(count.magic >= 3 and count.rare >= 1 and count.unique == 1, "there are magic, rare and one unique monster (%s)" % count)
	tests.check(packs.values().all(func(size: int) -> bool: return size >= 5 and size <= 10), "packs are big (%s)" % str(packs.values()))
	var monster := Monster.new(data.monsters.skeleton, Vector2.ZERO)
	var plain := monster.max_life
	monster.promote("rare", ["strong", "burning"], data.monster_ranks)
	tests.check(monster.max_life == roundi(plain * data.monster_ranks.ranks.rare.life) and monster.extra_damage.size() == 1 and data.monsters.skeleton.damage == [1.0, 2.0], "a rare monster is stronger, and its kind stays as it was")
	monster.free()
	var roller := ItemRoller.new(data.items, data.modifiers, data.uniques)
	var good := true
	for i: int in 50:
		good = good and roller.drop_at_least(1, 0.0, "rare").get("rarity", "normal") != "normal"
	tests.check(good, "stronger monsters drop better items")


func check_pictures(tests: SceneTree, data: Node) -> void:
	var fits := true
	for look: Dictionary in data.monster_sheets.values():
		for id: String in ["stand", "walk", "attack", "die"]:
			var sheet := Rect2(Vector2.ZERO, load(look[id].image).get_size())
			for row: Array in look[id].cells:
				for cell: Array in row:
					fits = fits and sheet.encloses(Rect2(cell[0], cell[1], cell[2], cell[3]))
	tests.check(fits, "every picture of the monsters lies inside its sheet")

	var skeleton := Monster.new(data.monsters.skeleton, Vector2.ZERO)
	var priest := Monster.new(data.monsters.corrupted_priest, Vector2.ZERO)
	for monster: Monster in [skeleton, priest]:
		monster.promote("boss", [], data.monster_ranks, "Boss")
	tests.check(skeleton._sprite.self_modulate != Color.WHITE and priest._sprite.self_modulate == Color.WHITE, "a boss is tinted, but the priest keeps his own colours")
	var same := true
	for number: String in ["level", "life", "damage", "accuracy", "evasion", "attacks_per_second", "reach", "speed", "sight", "size", "xp", "gold_chance", "gold", "item_chance"]:
		same = same and data.monsters.corrupted_priest[number] == data.monsters.skeleton[number]
	tests.check(same, "the priest is as strong as the skeleton who held his place")
	skeleton._show("stand", 0.0)
	var first := skeleton._sprite.region_rect
	skeleton._show("stand", 0.5)
	tests.check(skeleton._sprite.region_rect != first, "a monster moves while it stands")
	skeleton.free()
	priest.free()


func check_losing_xp(tests: SceneTree, data: Node) -> void:
	var stats := CharacterStats.new(data.classes.northborn, data.stats)
	stats.add_xp(105)
	tests.check(stats.lose_xp(10) == 5 and stats.level == 2 and stats.xp == 0, "dying never costs a level")
	stats.add_xp(150)
	tests.check(stats.lose_xp(10) == 20 and stats.xp == 130, "dying costs the given share of the XP the level takes")
	tests.check(data.stats.death.xp_percent == 5, "which is 5% when a character dies")
	stats.level = 98
	stats.xp = 0
	stats.add_xp(1000000)
	tests.check(stats.level == 99 and stats.xp == 0 and stats.xp_to_next_level() == 0, "99 is the highest level")
	stats.restore({ "level": 200.0, "xp": 50.0 })
	tests.check(stats.level == 99 and stats.xp == 0, "also for a saved character")


func enter(tests: SceneTree, characters: Node, where: String, from: String) -> Node:
	var area: Node = load("res://scenes/area.tscn").instantiate()
	tests.root.add_child(area)
	await tests.process_frame
	area.travel(where)
	if from != "":
		area._arrive_by_road(from)
	await tests.process_frame
	return area


func leave(tests: SceneTree, area: Node) -> void:
	area.queue_free()
	await tests.process_frame


func check_travel(tests: SceneTree, data: Node, characters: Node) -> void:
	characters.current = { "id": "test", "name": "Tester", "class": "northborn" }
	seed(3)
	var began := Time.get_ticks_msec()
	var area := await enter(tests, characters, "grave_fields", "camp")
	print("      entering the wild takes %d ms" % (Time.get_ticks_msec() - began))
	var arrive := Vector2(area._area.zones.grave_fields.start[0], area._area.zones.grave_fields.start[1]) + Vector2(0.5, 0.5)
	tests.check(area.area_id == "grave_fields" and area.player.grid_position.distance_to(arrive) < 0.01, "the character arrives in the wild")
	tests.check(area.monsters.all(func(m: Monster) -> bool: return m.state == Monster.WAITING), "no monster has noticed the character yet")
	await check_fight(tests, area)
	var wild: AreaMap = area.map
	var home := Vector2(area._area.zones.camp.start[0], area._area.zones.camp.start[1]) + Vector2(0.5, 0.5)
	var way: PackedVector2Array = area.map.route(arrive, home)
	tests.check(not way.is_empty() and way[-1].is_equal_approx(home), "the camp can be walked to from the wild, on one map")
	area.player.arrive(home)
	area._follow_zone()
	tests.check(area.area_id == "camp" and area.map == wild and area.flasks.in_town, "walking over the bridge is arriving in camp")
	var near: Monster = area.monsters[0]
	near.grid_position = arrive
	area.player.arrive(Vector2(area._area.zones.camp.box[0] + 0.5, arrive.y))
	area._follow_zone()
	go_on(area, 3.0)
	tests.check(area.area_id == "camp" and area.monsters.all(func(m: Monster) -> bool: return not area._area.zones.camp.town or not near.haven.has_point(m.grid_position)) and near.state == Monster.WAITING, "no monster notices or follows anyone into camp")
	var wall := AreaMap.new({ "map": ["..................", "..................", ".................."],
			"tiles": { ".": {} }, "solids": [Rect2(1, 0, 2, 3)] })
	var out := wall.route(Vector2(1.2, 1.5), Vector2(16, 1.5))
	tests.check(not out.is_empty() and wall.fits(out[0]), "whoever got inside something solid walks out of it")
	near.grid_position = arrive
	area.player.arrive(arrive + Vector2(0.6, 0.0))
	area._follow_zone()
	area.player.walk_to(arrive + Vector2(4.0, 0.0))
	area._holding = true
	tests.check(area._attack_on_the_way(near) and not area.player.is_walking() and area.player.attacked_monster() == near and area._holding,
			"running with the button held, a monster under the cursor is attacked at once")
	tests.check(area._attack_on_the_way(null), "also when the camera slides it out from under the cursor")
	area._foe_cursor += Vector2(200, 0)
	tests.check(not area._attack_on_the_way(null), "and walking goes on when the cursor is moved away")
	area.player.cancel_attack()
	area._holding = false
	area.player.arrive(home)
	area._follow_zone()
	near.rest()
	for monster: Monster in area.monsters:
		monster.set_process(false)
	area.player.arrive(arrive)
	area._follow_zone()
	area.player.walk_to(arrive + Vector2(4.0, 0.0))
	area._holding = true
	near.grid_position = arrive + Vector2(20.0, 0.0)
	area.strike_towards(AreaMap.to_screen(arrive + Vector2(0.0, 5.0)), "")
	tests.check(area.player.is_swinging() and not area.player.is_walking() and not area._holding,
			"an attack with nothing under the cursor stops the running and swings")
	area.player.cancel_attack()
	near.grid_position = arrive + Vector2(0.5, 0.0)
	area.strike_towards(AreaMap.to_screen(arrive + Vector2(0.0, 5.0)), "")
	tests.check(area.player.attacked_monster() == near, "and strikes a monster that is in reach")
	area.player.cancel_attack()
	for monster: Monster in area.monsters:
		monster.set_process(true)
	area.player.arrive(home)
	area._follow_zone()
	near.rest()
	var health := near.life
	tests.check(not area.use_skill_on(near, ""), "no monster can be attacked from camp")
	tests.check(area._roll_hit(near, false, {}).damage == 0 and near.life == health, "and no shot from camp hurts one")
	area.heartbeat.numbers = { "radius": 1000.0, "damage": 100.0, "convert": { "from": "physical", "to": "cold", "percent": 0 }, "chill": { "chance": 0.0 } }
	near.grid_position = area.player.grid_position
	area._pulse()
	tests.check(near.life == health, "nor does a pulse from camp")
	near.grid_position = arrive
	area.player.arrive(arrive)
	area._follow_zone()
	tests.check(area.area_id == "grave_fields", "and walking out is being in the wild again")
	await check_dying(tests, area, data)
	area._on_return_from_death()
	await tests.process_frame
	tests.check(area.area_id == "camp" and not area.player.is_dead() and area.stats.life == area.stats.max_life(), "after dying the character gets up in the camp")
	tests.check(not area.death_screen.visible, "and plays on")
	await leave(tests, area)
	characters.current = { "id": "test", "name": "Tester", "class": "northborn" }


## Lets the game go on for some seconds, in steps like those of 30 frames a second.
func go_on(area: Node, seconds: float, until := Callable()) -> void:
	for i: int in int(seconds * 30.0):
		area.player._process(1.0 / 30.0)
		for monster: Monster in area.monsters.duplicate():
			monster._process(1.0 / 30.0)
		if until.is_valid() and until.call():
			return


## A spot some tiles away with open ground all the way, so that walls in the area are not in the way.
func open_spot(area: Node, from: Vector2) -> Vector2:
	for far: float in [5.0, 4.0, 3.0, 2.0]:
		for turn: int in 16:
			var spot := from + Vector2.from_angle(PI + turn * TAU / 16.0) * far
			if area.map.can_walk_straight(spot, from):
				return spot
	return from


func check_fight(tests: SceneTree, area: Node) -> void:
	# The monsters of the area would get in the way of the ones that are tried here.
	for monster: Monster in area.monsters.duplicate():
		if monster.grid_position.distance_to(area.player.grid_position) < 25.0:
			area.monsters.erase(monster)
			area.targets.erase(monster)
			monster.queue_free()
	for id: String in ["shambling_corpse", "skeleton", "ghost"]:
		area.stats.life = area.stats.max_life()
		var here: Vector2 = area.player.grid_position
		area._add_monster(id, open_spot(area, here))
		var monster: Monster = area.monsters[-1]
		var life: int = area.stats.life
		go_on(area, 12.0, func() -> bool: return area.stats.life < life)
		tests.check(area.stats.life < life, "a %s comes after the character and hurts them" % id)
		tests.check(monster.grid_position.distance_to(here) < 1.3, "and stands next to them")
		var xp: int = area.stats.xp + area.stats.level * 1000
		area.player.attack(monster)
		go_on(area, 40.0, func() -> bool:
			area.stats.life = area.stats.max_life()
			return monster.is_dead())
		tests.check(monster.is_dead() and not monster in area.monsters and not monster in area.targets, "it can be killed")
		tests.check(area.stats.xp + area.stats.level * 1000 > xp, "which gives XP")
		area.player.release_attack()
		area.player.cancel_attack()
	area.inventory.gold = 100
	var pile := GoldPile.new(25, area.player.grid_position)
	area.objects.add_child(pile)
	area.gold_piles.append(pile)
	area._pick_up_gold()
	tests.check(area.inventory.gold >= 125, "walking over gold picks it up")
	await tests.process_frame


func check_dying(tests: SceneTree, area: Node, _data: Node) -> void:
	area.inventory.gold = 301
	area.stats.level = 3
	area.stats.xp = 100
	var worn: Dictionary = area.inventory.equipped.duplicate(true)
	area.hurt_player(100000.0, "physical")
	tests.check(area.player.is_dead() and area.stats.life == 0, "without life the character dies")
	tests.check(area.inventory.gold == 151, "dying costs half of the carried gold")
	tests.check(area.stats.level == 3 and area.stats.xp == 85, "and some XP")
	tests.check(area.inventory.equipped == worn, "but no gear")
	tests.check(area.death_screen.visible, "and says so")
	area.hurt_player(5.0, "physical")
	tests.check(area.inventory.gold == 151, "nobody dies twice")
	await tests.process_frame
