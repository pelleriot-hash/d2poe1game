extends RefCounted
## Checks of rarities, modifiers and drops. Run by run_tests.gd.

const WEIGHTED := 20000

var check: Callable
var items: Dictionary
var rules: Dictionary
var modifiers: ItemModifiers


func run(tests: SceneTree, data: Node) -> void:
	check = tests.check
	rules = data.modifiers
	items = data.items
	modifiers = ItemModifiers.new(rules, data.uniques)
	check_files(data)
	check_rolls(data)
	check_numbers(data)
	check_saving(data)


func check_files(data: Node) -> void:
	check.call(data.validate_modifiers(rules, data.uniques, items).is_empty(), "the modifier files have no problems")
	check.call(not data.validate_modifiers({}, {}, {}).is_empty(), "an empty modifier file is reported, not a crash")
	var odd: Dictionary = rules.duplicate(true)
	odd.modifiers.physical.tiers.reverse()
	check.call(not data.validate_modifiers(odd, {}, items).is_empty(), "tiers in the wrong order are reported")
	odd = rules.duplicate(true)
	odd.modifiers.added_fire.tiers[0].rolls = [[1.0, 2.0]]
	odd.modifiers.strength.gives = ["strenght"]
	check.call(data.validate_modifiers(odd, {}, items).size() == 1 + rules.modifiers.strength.tiers.size(), "wrong rolls and effects are reported")
	odd = data.uniques.duplicate(true)
	odd.test_unique.item = "nothing"
	check.call(data.validate_modifiers(rules, odd, items).size() == 1, "a unique version of an unknown item is reported")
	for id: String in rules.modifiers:
		var tiers: Array = rules.modifiers[id].tiers
		for i: int in range(1, tiers.size()):
			var worse := range(tiers[i].rolls.size()).all(func(n: int) -> bool:
				return tiers[i].rolls[n][1] <= tiers[i - 1].rolls[n][1])
			if tiers[i].weight <= tiers[i - 1].weight or not worse or tiers[i].rolls == tiers[i - 1].rolls:
				check.call(false, "%s: tier %d is stronger and rarer than tier %d" % [id, i, i + 1])


func check_rolls(data: Node) -> void:
	var roller := ItemRoller.new(items, rules, data.uniques)
	roller.random.seed = 7
	var counts := { "magic": {}, "rare": {} }
	var problems: Array = []
	for rarity: String in counts:
		for i: int in 3000:
			var level := roller.random.randi_range(1, 90)
			var item := roller.roll("two_handed_axe", level, rarity)
			counts[rarity][item.mods.size()] = counts[rarity].get(item.mods.size(), 0) + 1
			var kinds := { "prefix": 0, "suffix": 0 }
			var seen := {}
			for mod: Dictionary in item.mods:
				var about: Dictionary = rules.modifiers[mod.id]
				var tier: Dictionary = about.tiers[mod.tier - 1]
				kinds[about.kind] += 1
				seen[mod.id] = true
				var in_range := range(mod.values.size()).all(func(n: int) -> bool:
					return mod.values[n] >= tier.rolls[n][0] and mod.values[n] <= tier.rolls[n][1])
				if tier.level > level or not in_range:
					problems.append(item)
			if kinds.values().max() > rules.rarities[rarity].most_of_a_kind or seen.size() != item.mods.size():
				problems.append(item)
	check.call(problems.is_empty(), "no roll is above its item level, outside its tier or double %s" % [problems.slice(0, 1)])
	check.call(counts.magic.size() == 2 and counts.magic.has(1) and counts.magic.has(2), "magic items have 1 or 2 modifiers %s" % counts.magic)
	check.call(counts.rare.keys().max() == 6 and counts.rare.keys().min() >= 3, "rare items have up to 6 modifiers %s" % counts.rare)
	check.call(roller.roll("short_sword", 50, "normal") == { "id": "short_sword" }, "normal items have no modifiers")

	var tiers := {}
	for i: int in WEIGHTED:
		var mod := roller._roll_modifier("physical", 90)
		tiers[mod.tier] = tiers.get(mod.tier, 0) + 1
	var ladder := range(1, 10).all(func(tier: int) -> bool: return tiers.get(tier, 0) < tiers[tier + 1])
	check.call(tiers.size() == 10 and ladder, "each better tier of physical damage is rarer %s" % tiers)

	var rarities := {}
	var lucky := {}
	for i: int in WEIGHTED:
		var one := roller.roll_rarity()
		var two := roller.roll_rarity(100.0)
		rarities[one] = rarities.get(one, 0) + 1
		lucky[two] = lucky.get(two, 0) + 1
	check.call(rarities.normal > rarities.magic and rarities.magic > rarities.rare and rarities.rare > rarities.unique and not rarities.has("legendary"),
			"better rarities are rarer, and legendary items don't drop yet %s" % rarities)
	check.call(lucky.normal < rarities.normal and lucky.unique > rarities.unique, "magic find helps %s" % lucky)
	var fine := true
	for i: int in 2000:
		var level := roller.random.randi_range(1, 80)
		var item := roller.drop(level, 300.0)
		fine = fine and items[item.id].get("requires", {}).get("level", 1) <= level and modifiers.title(item, "x") != ""
	check.call(fine, "dropped items fit their level")

	var kinds := ItemRoller.kinds_of({ "type": "weapon", "can_roll": ["attack", "spell"], "two_handed": true })
	check.call(kinds == ["attack", "attack_two_handed", "spell", "spell_two_handed"], "a staff can roll attack and spell modifiers")
	var tunic := roller.possible_modifiers("peasant_tunic", 90)
	check.call("armour" in tunic and "life" in tunic and not "evasion" in tunic and not "physical" in tunic, "the tunic rolls armour, but no evasion or weapon damage")
	check.call(not "spell_damage" in roller.possible_modifiers("short_sword", 90), "swords don't roll spell damage")


func check_numbers(data: Node) -> void:
	var about := { "name": "Axe", "type": "weapon", "weapon_class": "axe", "damage": [10.0, 20.0], "attack_speed": "normal" }
	var doubled := { "id": "axe", "rarity": "rare", "level": 80, "mods": [{ "id": "physical", "tier": 5, "values": [100] }] }
	check.call(modifiers.weapon(doubled, about).damage == [20, 40], "WB's example: 100% increased physical damage makes 10-20 into 20-40")
	doubled.mods.append({ "id": "added_physical", "tier": 9, "values": [2, 5] })
	doubled.mods.append({ "id": "physical_speed", "tier": 9, "values": [50, 10] })
	doubled.mods.append({ "id": "attack_speed", "tier": 9, "values": [15] })
	doubled.mods.append({ "id": "added_fire", "tier": 9, "values": [3, 7] })
	var numbers := modifiers.weapon(doubled, about)
	check.call(numbers.damage == [30, 63], "added damage counts before the percentages, which add up %s" % [numbers.damage])
	check.call(is_equal_approx(numbers.speed, 1.25) and numbers.elements == { "fire": [3, 7] }, "attack speed and fire damage are on the weapon")
	check.call(modifiers.for_character(doubled).is_empty(), "local modifiers don't count twice")
	var tunic := { "id": "peasant_tunic", "rarity": "rare", "mods": [{ "id": "armour", "tier": 9, "values": [5] },
			{ "id": "armour_percent", "tier": 1, "values": [100] }, { "id": "life", "tier": 1, "values": [30] }] }
	check.call(modifiers.adds(tunic, items.peasant_tunic) == { "armour": 20, "life": 30 }, "armour modifiers improve the armour of the item")
	var ring := { "id": "x", "mods": [{ "id": "all_attributes", "tier": 5, "values": [2] }, { "id": "elemental_resistances", "tier": 5, "values": [3] }] }
	var gives := modifiers.for_character(ring)
	check.call(gives.size() == 10 and gives.wisdom == 2 and gives.cold_resistance == 3, "one modifier can raise several stats")
	check.call(modifiers.level_needed({ "mods": [{ "id": "physical", "tier": 1, "values": [180] }] }) == int(rules.modifiers.physical.tiers[0].level * 0.8),
			"strong modifiers ask for a higher level")
	var magic := { "id": "x", "rarity": "magic", "mods": [{ "id": "physical", "tier": 1, "values": [180] }, { "id": "attack_speed", "tier": 7, "values": [5] }] }
	check.call(modifiers.title(magic, "Great Axe") == "%s Great Axe %s" % [rules.modifiers.physical.names[-1], rules.modifiers.attack_speed.names[0]],
			"magic items are named after their modifiers: %s" % modifiers.title(magic, "Great Axe"))
	check.call(modifiers.lines(doubled)[1].text == "Adds 2 to 5 physical damage", "modifiers are written out")


func check_saving(data: Node) -> void:
	var roller := ItemRoller.new(items, rules, data.uniques)
	roller.random.seed = 3
	for item: Dictionary in [roller.roll("two_handed_axe", 80, "rare"), roller.roll_unique("test_unique", 5), { "id": "short_sword" }]:
		var saved: Dictionary = JSON.parse_string(JSON.stringify(item))
		var again := modifiers.clean(saved)
		check.call(modifiers.lines(again) == modifiers.lines(item) and modifiers.title(again, "x") == modifiers.title(item, "x"),
				"%s survives saving" % modifiers.title(item, items[item.id].name))
	var broken := modifiers.clean({ "id": "short_sword", "rarity": "rare", "name": 5.0, "mods": [{ "id": "gone", "tier": 1.0, "values": [1.0] },
			{ "id": "physical", "tier": 1.0, "values": [] }, "x", { "id": "accuracy", "tier": 2.0, "values": [40.0] }] })
	check.call(broken.mods.size() == 1 and not broken.has("name"), "modifiers that no longer exist are left out, not a crash")
	check.call(modifiers.clean({ "id": "short_sword", "rarity": "unique", "unique": "gone" }) == { "id": "short_sword" }, "a unique item that was removed becomes a normal one")
	check.call(modifiers.clean({ "id": "short_sword", "rarity": "unique", "unique": "test_unique" }).mods.size() == 6, "a unique item always has all its modifiers")


## Dropping, picking up and wearing, in the area that is being played.
func check_in_area(tests: SceneTree, area: Node) -> void:
	area.set_process(true)
	var inventory: Inventory = area.inventory
	var before := inventory.to_save().duplicate(true)
	var player: Player = area.player
	inventory.grids.bag.clear()
	for i: int in 12:
		area.drop_item({ "id": "short_sword" }, player.grid_position)
	var names: Array = area.on_ground.map(func(dropped: GroundItem) -> Rect2: return dropped.name_rect())
	var apart := true
	for i: int in names.size():
		for j: int in i:
			apart = apart and not names[i].intersects(names[j])
	check.call(apart and names.size() == 12, "names on the ground don't cover each other")
	check.call(area.on_ground.all(func(dropped: GroundItem) -> bool: return area.map.fits(dropped.grid_position)), "items land where the character can walk")
	while not area.on_ground.is_empty():
		area._remove_from_ground(area.on_ground[0])

	var ring := { "id": "peasant_tunic", "rarity": "magic", "level": 50, "mods": [{ "id": "life", "tier": 5, "values": [50] }] }
	area.drop_item(ring, player.grid_position)
	area._picking_up = area.on_ground[0]
	player.walk_to(area.on_ground[0].grid_position)
	for i: int in 300:
		if area.on_ground.is_empty():
			break
		await tests.process_frame
	check.call(area.on_ground.is_empty() and inventory.grids.bag[0].item == ring, "the character walks to an item and picks it up")

	inventory.grids.bag.clear()
	for i: int in 12:
		inventory.add({ "id": "two_handed_axe" }, 0)
	area.drop_item({ "id": "short_sword" }, player.grid_position)
	area._picking_up = area.on_ground[0]
	player.walk_to(area.on_ground[0].grid_position)
	for i: int in 300:
		if area._picking_up == null:
			break
		await tests.process_frame
	check.call(area.on_ground.size() == 1 and area._picking_up == null, "with a full bag the item stays on the ground")
	area._remove_from_ground(area.on_ground[0])

	var stats: CharacterStats = area.stats
	inventory.equipped = {}
	inventory.changed.emit()
	var life := stats.max_life()
	var rating := stats.accuracy()
	inventory.equipped = { "chest": ring, "weapon": { "id": "short_sword", "rarity": "rare", "level": 1, "mods": [
			{ "id": "physical", "tier": 5, "values": [100] }, { "id": "added_fire", "tier": 8, "values": [3, 3] },
			{ "id": "accuracy", "tier": 9, "values": [20] }, { "id": "critical_chance", "tier": 6, "values": [100] },
			{ "id": "life_on_hit", "tier": 5, "values": [4] }] } }
	inventory.changed.emit()
	check.call(stats.max_life() == life + 50 and stats.accuracy() == rating + 20, "life and attack rating on items reach the character")
	var strength := stats.multiplier("physical_damage")
	check.call(stats.damage().is_equal_approx(Vector2(4, 10) * strength + Vector2(3, 3)), "strength raises the weapon's own damage, not its fire damage")
	check.call(is_equal_approx(stats.critical_chance(), 10.0), "100% increased critical hit chance doubles 5%")
	stats.life = 10
	stats.gain_on_hit()
	check.call(stats.life == 14, "hits can give life")
	var total := 0.0
	for i: int in 5000:
		total += stats.roll_damage(true)
	var expected := (7.0 * strength + 3.0) * 1.5
	check.call(absf(total / 5000.0 - expected) < 0.3, "critical hits do 150%% damage (%.1f, expected %.1f)" % [total / 5000.0, expected])
	stats.life = stats.max_life()
	inventory.restore(JSON.parse_string(JSON.stringify(before)))
	inventory.changed.emit()
