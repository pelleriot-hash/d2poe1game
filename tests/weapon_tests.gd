extends RefCounted
## The weapon types and grades, and attacking with them. Called by run_tests.gd.

const SPEEDS: Array[String] = ["very_slow", "slow", "normal", "fast", "very_fast"]
## What WB said about each type: the slowest and fastest attack speed.
const TYPE_SPEEDS := {
	"bow": ["normal", "very_fast"],
	"crossbow": ["very_slow", "normal"],
	"throwing_knife": ["fast", "very_fast"],
	"throwing_axe": ["fast", "fast"],
	"one_handed_sword": ["fast", "fast"],
	"two_handed_sword": ["normal", "fast"],
	"one_handed_axe": ["normal", "normal"],
	"two_handed_axe": ["normal", "fast"],
	"one_handed_mace": ["slow", "fast"],
	"two_handed_mace": ["very_slow", "normal"],
	"polearm": ["slow", "fast"],
	"spear": ["normal", "fast"],
	"sceptre": ["normal", "fast"],
	"staff": ["normal", "normal"],
	"wand": ["slow", "fast"],
}

var _tests: SceneTree


func check_data(tests: SceneTree, data: Node) -> void:
	_tests = tests
	var types: Dictionary = data.weapons.types
	_check(types.keys() == TYPE_SPEEDS.keys(), "there are 15 weapon types")
	var multipliers: Dictionary = data.inventory.attack_speeds
	var names := {}
	var damage := {}
	var per_second := {}
	var spread := {}
	var reach := {}
	for type: String in types:
		var last_dps := 0.0
		var last_level := 0
		var fine := true
		damage[type] = 0.0
		per_second[type] = 0.0
		spread[type] = 0.0
		reach[type] = 0.0
		for id: String in types[type].weapons:
			var item: Dictionary = data.items[id]
			names[item.name] = true
			var middle: float = (item.damage[0] + item.damage[1]) / 2.0
			var dps: float = middle * multipliers[item.attack_speed].multiplier
			var level: int = item.get("requires", {}).get("level", 1)
			var speed := SPEEDS.find(item.attack_speed)
			if dps <= last_dps or level <= last_level or speed < SPEEDS.find(TYPE_SPEEDS[type][0]) or speed > SPEEDS.find(TYPE_SPEEDS[type][1]):
				fine = false
				print("      %s: %s" % [id, item])
			last_dps = dps
			last_level = level
			damage[type] += middle
			per_second[type] += dps
			spread[type] += (item.damage[1] - item.damage[0]) / middle / 2.0
			reach[type] += item.reach
		_check(types[type].weapons.size() == (3 if type in ["one_handed_sword", "one_handed_axe"] else 1) and fine, "%s: one base, or a series in three grades, with the speeds of the type" % type)
	_check(names.size() == 19, "no two weapons have the same name")
	_check(data.items.two_handed_axe.damage == [6.0, 11.0], "the Great Axe keeps WB's damage")
	_check_series(data)

	_check(damage.bow < damage.crossbow and per_second.bow < per_second.two_handed_axe, "bows do less damage than crossbows")
	_check(damage.throwing_knife < damage.throwing_axe, "throwing axes do more damage than throwing knives")
	_check(reach.bow > reach.throwing_knife and reach.throwing_knife > reach.throwing_axe, "bows reach furthest, then throwing knives, then throwing axes")
	_check(spread.one_handed_mace < spread.one_handed_axe, "maces vary less in damage than axes")
	_check(damage.two_handed_mace > damage.two_handed_axe and damage.two_handed_mace > damage.two_handed_sword, "two-handed maces hit hardest")
	_check(spread.polearm > spread.two_handed_axe and spread.spear < spread.two_handed_axe and minf(reach.polearm, reach.spear) > reach.two_handed_axe,
			"polearms and spears reach far, polearms with a wide and spears with a tight damage range")
	var strength := func(type: String, grade: int) -> float:
		var item: Dictionary = types[type].weapons.values()[grade]
		return (item.damage[0] + item.damage[1]) / 2.0 * multipliers[item.attack_speed].multiplier
	for kind: String in ["axe", "mace"]:
		var share: float = strength.call("one_handed_" + kind, 0) / strength.call("two_handed_" + kind, 0)
		_check(share < 0.5, "a one-handed %s starts at less than half of a two-handed one (%.2f)" % [kind, share])
	_check(damage.sceptre < damage.one_handed_mace and types.sceptre.weapon_class == "mace", "sceptres are maces with lower damage")
	for type: String in ["sceptre", "staff", "wand"]:
		_check(types[type].can_roll.size() > 1 and types.one_handed_mace.can_roll == ["attack"], "%s can get bonuses that maces can't" % type)

	var odd: Dictionary = data.weapons.duplicate(true)
	odd.types.bow.weapons.iron_sword = {}
	odd.types.staff.can_roll = ["luck"]
	_check(Weapons.validate(odd, {}).size() == 2, "a weapon that is listed twice and an unknown kind of bonus are reported")
	var unfinished: Dictionary = data.weapons.duplicate(true)
	unfinished.types.one_handed_sword.weapons.erase("steel_sword")
	_check(Weapons.validate(unfinished, {}).size() == 1, "a series that misses a grade is reported")
	_check(not Weapons.validate({}, {}).is_empty() and Weapons.validate({ "bonus_kinds": {}, "types": { "x": {} } }, {}).size() == 1, "empty weapon files are reported, not a crash")
	var items: Dictionary = data.items.duplicate(true)
	items.hunting_bow.projectile = "cow"
	items.hunting_bow.reach = 0.0
	items.spear.requires = { "levle": 3.0 }
	_check(data.validate_inventory(data.inventory, items).size() == 3, "a wrong projectile, reach or requirement is reported")

	var stats := CharacterStats.new(data.classes.northborn, data.stats)
	var later: Dictionary = data.items.duplicate(true)
	later.iron_sword.requires = { "level": 4 }
	var young := Inventory.new(data.inventory, later)
	young.stats = stats
	var bag := Inventory.new(data.inventory, data.items)
	bag.stats = stats
	var sword := { "id": "iron_sword" }
	_check(not young.can_wear("weapon", sword), "a weapon of level 4 can't be worn at level 1")
	stats.level = 4
	_check(young.can_wear("weapon", sword), "at level 4 it can")
	_check(bag.describe({ "id": "hunting_bow" }).contains("Bow, two-handed\n") and bag.describe({ "id": "hunting_bow" }).contains("Range: 8.0\nRequires 14 dexterity"), "a bow shows its range and what it requires")
	_check(bag.describe({ "id": "sceptre" }).contains("Sceptre (mace class)\n"), "a sceptre shows that it is a mace")
	stats.wear({}, { "damage": [10.0, 10.0], "damage_from": "spell_damage" })
	_check(is_equal_approx(stats.damage().x, 10.0 * stats.spell_damage_multiplier()), "a wand gets stronger with spell damage, not physical damage")

	bag.start_with(data.classes.northborn)
	stats.level = 1
	_check(bag.try_out("great_club") and bag.equipped.weapon.id == "great_club" and bag.grids.bag.size() == 2, "the test window ignores requirements and puts the worn weapon in the bag")
	_check(bag.try_out("two_handed_sword") and bag.grids.bag.size() == 2, "trying the next weapon removes the one tried before")


## The series in three grades, with the numbers Pelle gave.
func _check_series(data: Node) -> void:
	var wanted := {
		"iron_sword": ["Iron Sword", "sword", "fast", [3.0, 7.0], 1, 12, 10],
		"steel_sword": ["Steel Sword", "sword", "fast", [23.0, 31.0], 14, 30, 22],
		"knights_sword": ["Knight's Sword", "sword", "fast", [40.0, 48.0], 30, 65, 40],
		"iron_hatchet": ["Iron Hatchet", "axe", "normal", [4.0, 9.0], 1, 16, 8],
		"steel_axe": ["Steel Axe", "axe", "normal", [27.0, 36.0], 13, 38, 16],
		"battle_axe": ["Battle Axe", "axe", "normal", [46.0, 55.0], 31, 75, 30],
	}
	for id: String in wanted:
		var item: Dictionary = data.items[id]
		var needs: Dictionary = item.requires
		_check([item.name, item.weapon_class, item.attack_speed, item.damage, int(needs.level), int(needs.strength), int(needs.dexterity)] == wanted[id]
				and item.size == [1.0, 3.0] and not item.two_handed and not item.has("stand_in"),
				"the %s is as Pelle designed it, with its own picture" % item.name)
		for class_id: String in GameData.starting_classes(data.classes):
			var folder: String = data.classes[class_id].sprite.get_base_dir()
			_check(ResourceLoader.exists("%s/%s_walk.png" % [folder, id]) and ResourceLoader.exists("%s/%s_attack.png" % [folder, id]), "the %s has pictures of the %s in the hand" % [class_id, item.name])
	var bag := Inventory.new(data.inventory, data.items)
	bag.stats = CharacterStats.new(data.classes.northborn, data.stats)
	bag.restore({ "equipped": { "weapon": { "id": "rapier" } }, "bag": [{ "item": { "id": "long_sword" }, "at": [0.0, 0.0] }, { "item": { "id": "hand_axe" }, "at": [1.0, 0.0] }] })
	_check(bag.equipped.weapon.id == "iron_sword" and bag.grids.bag.map(func(entry: Dictionary) -> String: return entry.item.id) == ["iron_sword", "iron_hatchet"], "a saved character has the lowest grade for each old weapon that was taken out")


## A weapon in each hand: what goes together, and what it does to the numbers.
func check_two_weapons(tests: SceneTree, data: Node) -> void:
	_tests = tests
	var stats := CharacterStats.new(data.classes.northborn, data.stats)
	var bag := Inventory.new(data.inventory, data.items)
	bag.stats = stats
	stats.level = 99
	for id: String in stats.spent:
		stats.spent[id] = 200
	var wear := func(slot: String, id: String) -> bool:
		bag.held = { "id": id }
		var worn := bag.click_slot(slot)
		return worn and bag.equipped[slot].id == id
	_check(wear.call("weapon", "iron_sword") and wear.call("shield", "club"), "a one-handed weapon goes in the shield slot")
	_check(bag.equipped.weapon.id == "iron_sword" and bag.worn_weapon().class == "sword" and bag.worn_weapon(true).class == "mace", "each hand has its own weapon")
	_check(not wear.call("shield", "two_handed_axe"), "a two-handed weapon doesn't go in the shield slot")
	_check(wear.call("weapon", "two_handed_axe") and not bag.equipped.has("shield"), "a two-handed weapon takes both hands")
	_check(wear.call("shield", "club") and bag.held.id == "two_handed_axe" and not bag.equipped.has("weapon"), "a weapon in the left hand takes the place of a two-handed one")
	_check(bag.worn_weapon().is_empty() and bag.worn_weapon(true).class == "mace", "one weapon can be worn in the left hand alone")
	bag.held = {}
	_check(wear.call("weapon", "yew_wand") and not bag.equipped.has("shield"), "a wand and a club don't go together")
	_check(wear.call("shield", "yew_wand") and wear.call("weapon", "throwing_knife") and bag.equipped.shield.id == "yew_wand", "two weapons that shoot or are thrown do")
	var again := Inventory.new(data.inventory, data.items)
	again.restore(JSON.parse_string(JSON.stringify(bag.to_save())))
	_check(again.equipped.shield.id == "yew_wand" and again.equipped.weapon.id == "throwing_knife", "both are saved")

	for id: String in stats.spent:
		stats.spent[id] = 0
	var fast := { "damage": [10.0, 20.0], "speed": 1.2, "critical": 100 }
	var slow := { "damage": [40.0, 50.0], "speed": 0.8 }
	stats.wear({}, fast)
	var alone := stats.attacks_per_second()
	_check(is_zero_approx(stats.total("block")), "one weapon can't block")
	stats.wear({}, {}, fast)
	_check(is_equal_approx(stats.attacks_per_second(), alone) and stats.damage() == stats.damage(true) and is_zero_approx(stats.total("block")), "a single weapon works the same in the left hand")
	stats.wear({}, fast, slow)
	_check(is_equal_approx(stats.attacks_per_second(), alone / 1.2 * 1.1), "two weapons have their average speed, and 10% more")
	_check(is_equal_approx(stats.total("block"), 15.0 + stats.effect("block")), "two weapons can block")
	_check(is_equal_approx(stats.damage(true).x, stats.damage().x * 4.0) and is_equal_approx(stats.average_damage().x, stats.damage().x * 2.5), "each hand has its own damage")
	_check(is_equal_approx(stats.critical_chance(), stats.critical_chance(true) * 2.0), "and its own critical chance")
	var low := INF
	for i: int in 200:
		low = minf(low, stats.roll_damage(false, true))
	_check(low >= 40.0, "a hit with the left hand does the damage of its weapon")
	var outcast := CharacterStats.new(data.classes.outcast, data.stats)
	outcast.wear({}, fast, slow)
	_check(outcast.dual_wield("attack_speed") == 15 and outcast.dual_wield("damage") == 5, "the Outcast is a little better with two weapons")
	var odd: Dictionary = data.classes.duplicate(true)
	odd.outcast.dual_wield.damage = "much"
	_check(data.validate(data.game, odd, data.areas).size() == 1, "a wrong bonus for two weapons is reported")


## Attacks with a weapon in each hand, which take turns.
func check_turns(tests: SceneTree, area: Node) -> void:
	_tests = tests
	var player: Player = area.player
	var target: Target = area.targets[0]
	var worn: Dictionary = area.inventory.equipped.duplicate(true)
	player.set_process(false)
	area.inventory.equipped["weapon"] = { "id": "iron_sword" }
	area.inventory.equipped["shield"] = { "id": "steel_sword" }
	area.inventory.changed.emit()
	player.stop()
	player.grid_position = Vector2(4.5, 14.0)
	_check(is_equal_approx(player.reach, 0.5) and player.weapon.visible and player.left_weapon.visible, "both weapons are seen, and the character goes near enough for both")
	var hands: Array[bool] = []
	var fine := [true]
	var note := func(_target: Target) -> void:
		hands.append(player.left_swing)
		var swinging := player.left_weapon if player.left_swing else player.weapon
		var resting := player.weapon if player.left_swing else player.left_weapon
		# The Northborn's arms don't mirror each other, so the resting hand has pictures of the whole swing.
		fine[0] = fine[0] and swinging.texture.resource_path.ends_with("/steel_sword_attack.png" if player.left_swing else "/iron_sword_attack.png") and resting.texture.resource_path.ends_with("_left_attack.png") \
				and swinging.hframes == player.sprite.hframes and resting.hframes == player.sprite.hframes and player.sprite.flip_h == player.left_swing
	player.struck.connect(note)
	player.attack(target)
	while hands.size() < 4 and player._target != null:
		player._process(1.0 / 60.0)
	_check(hands == [false, true, false, true], "the hands take turns, starting with the right one: %s" % [hands])
	_check(fine[0], "the hand that swings is the one that moves")
	player.cancel_attack()
	player.struck.disconnect(note)
	player.face(Vector2(1, -1))
	_check(player.sprite.frame_coords.y == 6 and player.left_weapon.frame_coords.y == 6 and not player.left_weapon.flip_h and player.left_weapon.texture.resource_path.ends_with("_left_idle.png"), "the Northborn has pictures of what its left hand holds")
	var northborn: Dictionary = player._class
	player._class = tests.root.get_node("GameData").classes.nobleman
	var gait := player._gait
	player._gait = "walk"
	player._show_sheets(false)
	player.face(Vector2(1, -1))
	_check(player.sprite.frame_coords.y == 6 and player.weapon.frame_coords.y == 6 and player.left_weapon.frame_coords.y == 2 and player.left_weapon.flip_h and not player.sprite.flip_h, "facing right, the left hand shows the mirrored picture of facing left")
	player._class = northborn
	player._gait = gait
	player._show_sheets(false)
	_clear(area)
	area.inventory.equipped.clear()
	area.inventory.equipped.merge(worn)
	area.inventory.changed.emit()
	player.set_process(true)


## Attacks the dummy in the test area with one weapon of every type.
func check_attacks(tests: SceneTree, area: Node, data: Node) -> void:
	_tests = tests
	var player: Player = area.player
	var target: Target = area.targets[0]
	var worn: Dictionary = area.inventory.equipped.duplicate(true)
	player.set_process(false)
	for type: String in data.weapons.types:
		var id: String = data.weapons.types[type].weapons.keys()[-1]
		area.inventory.equipped["weapon"] = { "id": id }
		area.inventory.equipped.erase("shield")
		# Bows and crossbows shoot only with their quiver.
		if data.items[id].get("projectile", "") in Inventory.AMMUNITION:
			area.inventory.equipped["shield"] = { "id": "quiver_of_arrows" if data.items[id].projectile == "arrow" else "bolt_case" }
		area.stats.wear({}, area.inventory.worn_weapon())
		area._on_stats_changed()
		_clear(area)
		player.stop()
		player.grid_position = Vector2(4.5, 14.0)
		player.attack(target)
		player.release_attack()
		var hit_after := INF
		var left_at := INF
		for i: int in 400:
			player._process(1.0 / 60.0)
			for shot: Projectile in _shots(area):
				left_at = minf(left_at, i / 60.0)
				if not shot.is_queued_for_deletion():
					shot._process(1.0 / 60.0)
			if hit_after == INF and _numbers(target) > 0:
				hit_after = i / 60.0
		var reach: float = data.items[id].reach
		var distance := target.distance_from(player.grid_position)
		var shoots: bool = data.items[id].has("projectile")
		_check(_numbers(target) == 1 and distance <= reach and (distance > reach - 0.1 or reach > 2.0), "%s hits the dummy once, from %.2f tiles away" % [id, distance])
		_check(shoots == (left_at < hit_after), "%s %s" % [id, "hits when the shot arrives" if shoots else "hits without a shot"])
		await _tests.process_frame
	player.cancel_attack()
	_clear(area)
	check_ammunition(tests, area, data)
	area.inventory.equipped.clear()
	area.inventory.equipped.merge(worn)
	area.inventory.changed.emit()
	player.set_process(true)

	var map: AreaMap = area.map
	_check(not map.can_hit_across(Vector2(6.5, 6.5), Vector2(9.5, 6.5)) and map.can_hit_across(Vector2(4.5, 13.5), Vector2(9.5, 13.5)), "nothing hits through a wall")
	var camp := AreaMap.new({ "map": ["......", "......"], "tiles": { ".": {} }, "solids": [Rect2(1, 0, 0.5, 2), Rect2(4, 0, 0.5, 2)], "walls": [Rect2(4, 0, 0.5, 2)] })
	_check(camp.can_hit_across(Vector2(0.5, 1), Vector2(3, 1)) and not camp.can_walk_straight(Vector2(0.5, 1), Vector2(3, 1)), "shots fly over low things that block the way")
	_check(not camp.can_hit_across(Vector2(3, 1), Vector2(5.5, 1)), "shots don't fly through high things")


## The test window, with real clicks.
func check_window(tests: SceneTree, area: Node, data: Node) -> void:
	_tests = tests
	var hud: Control = area.get_node("Interface/Hud")
	var window: TestWeapons = hud.test_weapons
	var bag: Inventory = area.inventory
	var before := bag.to_save().duplicate(true)
	# The window takes the place of the stat window. The tests after this one want that back.
	var had_stats: bool = hud.stat_window.visible
	tests.press_key(KEY_G)
	await tests.process_frame
	await tests.process_frame
	_check(window.visible and tests.root.get_visible_rect().encloses(window.get_global_rect()), "G opens every weapon, and the window fits on the screen: %s" % window.get_global_rect())
	for type: String in data.weapons.types:
		window._tabs[type].pressed.emit()
		_check(window._cards.get_child_count() == data.weapons.types[type].weapons.size(), "%s shows all its weapons" % type)
	window.show_type("spear")
	await tests.process_frame
	await tests.process_frame
	var spot: Vector2 = window._cards.get_child(0).get_global_rect().get_center()
	await tests.mouse(spot, true)
	await tests.mouse(spot, false)
	_check(bag.equipped.weapon.id == "spear" and area.player.reach == data.items.spear.reach and not area._holding, "a click takes a weapon in hand, with its reach")
	# Arrows and bolts stay with the bow or crossbow they are for, although it takes both hands.
	bag.try_out("hunting_bow")
	window.show_page(TestWeapons.OTHER)
	window.show_type("quiver")
	_check(window._cards.get_child_count() == 2, "the second page has the quiver of arrows and the case of bolts")
	bag.try_out("quiver_of_arrows")
	_check(bag.equipped.weapon.id == "hunting_bow" and bag.equipped.shield.id == "quiver_of_arrows", "a quiver goes beside a bow")
	bag.try_out("light_crossbow")
	_check(bag.equipped.weapon.id == "light_crossbow" and not bag.equipped.has("shield"), "a crossbow takes no arrows")
	bag.try_out("bolt_case")
	_check(bag.equipped.shield.id == "bolt_case", "but it takes bolts")
	bag.try_out("iron_sword")
	bag.try_out("quiver_of_arrows")
	_check(bag.equipped.shield.id == "quiver_of_arrows", "a quiver can be worn with a one-handed weapon")
	for category: String in window._tabs.keys().filter(func(id: String) -> bool: return TestWeapons.CATEGORIES.has(id)):
		window.show_type(category)
		await tests.process_frame
		_check(window._cards.get_child_count() > 0 and tests.root.get_visible_rect().encloses(window.get_global_rect()),
				"%s fit on the screen: %s" % [category, window.get_global_rect()])
	tests.press_key(KEY_ESCAPE)
	await tests.process_frame
	_check(not window.visible and not tests.paused, "Esc closes the window")
	await check_dropping(tests, area)
	hud.stat_window.visible = had_stats
	bag.restore(JSON.parse_string(JSON.stringify(before)))
	bag.changed.emit()


## Items on the cursor are dropped by a click, or a drag, outside the windows.
func check_dropping(tests: SceneTree, area: Node) -> void:
	var hud: Control = area.get_node("Interface/Hud")
	var view: InventoryView = hud.inventory_view
	var bag: Inventory = area.inventory
	hud.stat_window.hide()
	hud.inventory_window.show()
	bag.grids.bag.clear()
	bag.held = {}
	bag.add({ "id": "iron_sword" }, 0)
	await tests.process_frame
	await tests.process_frame
	var sword: Vector2 = view.global_position + view.grid_rect("bag").position + Vector2(10, 10)
	var ground := Vector2(300, 260)
	var lying: int = area.on_ground.size()
	await tests.mouse(sword, true)
	await tests.mouse(sword, false)
	await tests.mouse(hud.inventory_window.get_global_rect().position + Vector2(3, 3), true)
	await tests.mouse(hud.inventory_window.get_global_rect().position + Vector2(3, 3), false)
	_check(bag.held.get("id") == "iron_sword" and area.on_ground.size() == lying, "a click on the window's edge keeps the item on the cursor")
	await tests.mouse(ground, true)
	await tests.mouse(ground, false)
	_check(bag.held.is_empty() and area.on_ground.size() == lying + 1 and area.on_ground.back().item.id == "iron_sword",
			"a click outside the windows drops it on the ground")
	_check(not area.player.is_walking() and not area._holding, "and that click doesn't move the character")
	bag.add({ "id": "iron_sword" }, 0)
	await tests.process_frame
	await tests.mouse(sword, true)
	await tests.mouse(ground, false)
	_check(bag.held.is_empty() and area.on_ground.size() == lying + 2, "dragging it out of the window drops it too")
	while area.on_ground.size() > lying:
		area._remove_from_ground(area.on_ground.back())
	hud.inventory_window.hide()


func _shots(area: Node) -> Array:
	return area.objects.get_children().filter(func(child: Node) -> bool: return child is Projectile and not child.is_queued_for_deletion())


func _numbers(target: Target) -> int:
	return target.get_children().filter(func(child: Node) -> bool: return child is DamageNumber).size()


func _clear(area: Node) -> void:
	for shot: Projectile in _shots(area):
		shot.free()
	for child: Node in area.targets[0].get_children():
		if child is DamageNumber:
			child.free()


func _check(passed: bool, what: String) -> void:
	_tests.check(passed, what)


## Bows and crossbows need their quiver, which adds to the damage.
func check_ammunition(tests: SceneTree, area: Node, data: Node) -> void:
	_tests = tests
	var bag: Inventory = area.inventory
	var target: Target = area.targets[0]
	bag.equipped.clear()
	bag.equipped["weapon"] = { "id": "hunting_bow" }
	var bare: Array = bag.worn_weapon().damage
	_check(bag.needs_ammunition() and not area.use_skill_on(target, ""), "a bow without arrows does not shoot")
	bag.equipped["shield"] = { "id": "bolt_case" }
	_check(bag.needs_ammunition(), "bolts are no use to a bow")
	bag.equipped["shield"] = { "id": "quiver_of_arrows" }
	_check(not bag.needs_ammunition() and int(bag.worn_weapon().damage[0]) == int(bare[0]) + 1 and int(bag.worn_weapon().damage[1]) == int(bare[1]) + 2, "flint arrows add their damage")
	# No arrows in the game burn for now, so a burning quiver is made up for this.
	data.items["burning_quiver"] = data.items.quiver_of_arrows.merged({ "tip": { "physical": [1, 2], "fire": [5, 11] } }, true)
	bag.equipped["shield"] = { "id": "burning_quiver" }
	_check(bag.worn_weapon().elements.fire == [5, 11], "arrows can burn")
	data.items.erase("burning_quiver")
	bag.equipped["weapon"] = { "id": "iron_sword" }
	bag.equipped.erase("shield")
	_check(not bag.needs_ammunition(), "a sword needs no arrows")

	var roller := ItemRoller.new(data.items, data.modifiers, data.uniques, data.sockets)
	var stats: Array = roller.possible_modifiers("quiver_of_arrows", 80)
	for id: String in ["quiver_extra_projectiles", "quiver_pierce", "quiver_split", "quiver_chain", "quiver_speed"]:
		_check(stats.has(id) and not roller.possible_modifiers("hunting_bow", 80).has(id), "%s is found on quivers only" % id)

	check_flights(area, data)
	area.inventory.changed.emit()


## Arrows that pierce, jump and split, in an open room with three in a row and one to the side.
func check_flights(area: Node, data: Node) -> void:
	var map := AreaMap.new({ "map": ["..........", "..........", "..........", "..........", ".........."], "tiles": { ".": {} } })
	var row: Array[Target] = []
	for at: Vector2 in [Vector2(3, 1.5), Vector2(4.5, 1.5), Vector2(6, 1.5), Vector2(4, 3.5)]:
		row.append(Target.new(data.targets.values()[0], at))
	var shot := { "projectile": "arrow", "projectile_speed": 10.0 }
	var expected := [[{}, [0]], [{ "pierce": 1 }, [0, 1]], [{ "pierce": 2 }, [0, 1, 2]], [{ "chain": 2 }, [0, 1, 2]]]
	for case: Array in expected:
		var hit := _fly(area, map, row, shot, case[0])
		_check(hit == case[1], "an arrow with %s hits %s" % [case[0], hit])
	var split := _fly(area, map, row, shot, { "split": 3 })
	_check(split.size() > 1 and split[0] == 0 and split.count(0) == 1, "a split arrow goes on to hit others %s" % [split])
	for target: Target in row:
		target.free()


## Shoots at the first of the row and returns which were hit, in order.
func _fly(area: Node, map: AreaMap, row: Array[Target], shot: Dictionary, worn: Dictionary) -> Array:
	var hit := []
	var holder := Node2D.new()
	area.add_child(holder)
	var others := func() -> Array[Target]: return row
	var strike := func(other: Target, _origin: Vector2) -> void: hit.append(row.find(other))
	var arrow := Projectile.new(shot, Vector2(1, 1.5), row[0], -1)
	arrow._damage = -1
	arrow.goes_on(worn, others, strike, map)
	holder.add_child(arrow)
	for i: int in 200:
		for flying: Node in holder.get_children():
			if not flying.is_queued_for_deletion():
				flying._process(1.0 / 60.0)
	holder.free()
	return hit


## A picture is cut into the same number of columns whenever it is shown, also in the hand that doesn't swing.
func check_sheets(tests: SceneTree, data: Node) -> void:
	var seen := {}
	for item: Dictionary in data.items.values():
		if item.has("in_hand") and not item.get("two_handed", false):
			seen[item.in_hand] = item
	var columns := {}
	var wrong: Array[String] = []
	for id: String in GameData.starting_classes(data.classes):
		var player := Player.new()
		for part: String in ["Sprite", "Weapon", "LeftWeapon"]:
			var layer := Sprite2D.new()
			layer.name = part
			player.add_child(layer)
		player.process_mode = Node.PROCESS_MODE_DISABLED
		tests.root.add_child(player)
		player.setup(null, Vector2.ZERO, data.classes[id], data.game)
		for item: Dictionary in seen.values():
			player.hold_weapon(item, item)
			for state: Array in [[false, false], [true, false], [true, true]]:
				player.left_swing = state[1]
				player._show_sheets(state[0])
				for layer: Sprite2D in [player.sprite, player.weapon, player.left_weapon]:
					var path := layer.texture.resource_path
					if columns.get_or_add(path, layer.hframes) != layer.hframes:
						wrong.append("%s: %s in %d and %d" % [id, path.get_file(), columns[path], layer.hframes])
		player.free()
	tests.check(not seen.is_empty() and wrong.is_empty(), "the hand that doesn't swing shows whole pictures of its weapon %s" % [wrong.slice(0, 4)])
