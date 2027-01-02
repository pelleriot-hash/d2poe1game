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
	check_scrolls(data)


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


## The Second Toll: saves from one killing blow, then has to rest. Only the boss it belongs to drops it.
func check_second_toll(tests: SceneTree, area: Node) -> void:
	var inventory: Inventory = area.inventory
	var stats: CharacterStats = area.stats
	var before := inventory.to_save().duplicate(true)
	var item: Dictionary = area.roller.roll_unique("second_toll", 5)
	check.call(inventory.data(item).icon.ends_with("second_toll.png") and ResourceLoader.exists(inventory.data(item).icon), "it has a picture of its own")
	for i: int in 2000:
		var found: Dictionary = area.roller.drop(80, 100000.0)
		if found.get("unique", "") == "second_toll":
			check.call(false, "The Second Toll is not found outside its boss")
			break
	var unknown: Array = []
	for monster: Dictionary in area.get_node("/root/GameData").areas.cathedral_cellar.monsters:
		unknown.append_array(monster.get("drops", {}).keys())
	check.call(unknown == ["second_toll"], "the cellar boss drops it")
	var bosses: Array = area.get_node("/root/GameData").areas.cathedral_cellar.monsters.filter(
			func(monster: Dictionary) -> bool: return monster.get("rank", "") == "boss")
	check.call(bosses.size() == 1 and bosses[0].get("always_drops", []) == ["town_portal_scroll"], "the cellar boss always leaves a town portal scroll")

	inventory.equipped = { "amulet": item }
	inventory.changed.emit()
	stats.death_save_left = 0.0
	stats.death_save_grace = 0.0
	stats.life = 5
	area.hurt_player(100000.0, "physical")
	var rest := stats.death_save_left
	check.call(stats.life == 1 and not area.player.is_dead() and rest >= 180 and rest <= 240, "a killing blow leaves 1 life")
	area.hurt_player(100000.0, "fire")
	check.call(stats.life == 1, "the rest of the same blow does nothing")
	var saved: Dictionary = JSON.parse_string(JSON.stringify(stats.to_save()))
	stats.death_save_left = 0.0
	stats.restore(saved)
	check.call(is_equal_approx(stats.death_save_left, rest), "leaving the game doesn't ready it again")
	stats.advance_death_save(1.5)
	check.call(not stats.save_from_death() and inventory.describe(item).contains("Ready again in"), "it has to rest before it saves again")
	stats.advance_death_save(rest)
	check.call(stats.save_from_death(), "and then it saves again")
	stats.death_save_left = 0.0
	stats.death_save_grace = 0.0
	stats.life = stats.max_life()
	inventory.restore(JSON.parse_string(JSON.stringify(before)))
	inventory.changed.emit()


## Blacksmith's Pride: each physical hit adds a stack of Temper, which takes off physical damage for a short while.
func check_blacksmiths_pride(area: Node) -> void:
	var inventory: Inventory = area.inventory
	var stats: CharacterStats = area.stats
	var before := inventory.to_save().duplicate(true)
	var item: Dictionary = area.roller.roll_unique("blacksmiths_pride", 6)
	check.call(inventory.data(item).icon.ends_with("blacksmiths_pride.png") and ResourceLoader.exists(inventory.data(item).icon), "it has a picture of its own")
	check.call(inventory.requirements(item).level == 6 and inventory.data(item).armour_class == "heavy", "it is heavy chest armour for level 6")
	_check_worn_look(area, item)
	inventory.equipped = { "chest": item }
	inventory.changed.emit()
	stats.temper = 0
	check.call(stats.total("strength") >= 5 and stats.temper_reduction() == 0.0, "no Temper before being hit")
	var whole: float = area.defence.reduce(1000.0, "physical")
	stats.life = stats.max_life()
	area.hurt_player(3.0, "fire")
	check.call(stats.temper == 0, "fire damage gives no Temper")
	for i: int in 7:
		stats.life = stats.max_life()
		area.hurt_player(40.0, "physical")
	check.call(stats.temper == 5 and is_equal_approx(area.defence.reduce(1000.0, "physical"), whole * 0.75), "five stacks take off a quarter")
	check.call(inventory.describe(item).contains("Temper: 5 of 5"), "the tooltip counts them")
	stats.advance_temper(2.9)
	check.call(stats.temper == 5, "they last 3 seconds")
	stats.advance_temper(0.2)
	check.call(stats.temper == 0, "and then they are gone")
	var tooltip := ItemTooltip.of(inventory, item, inventory.describe(item))
	check.call(tooltip.get_child_count() == inventory.describe_lines(item).size(), "the tooltip has a row for every line")
	tooltip.free()
	stats.life = stats.max_life()
	inventory.restore(JSON.parse_string(JSON.stringify(before)))
	inventory.changed.emit()


## Worn armour shows on the body in every movement, with one-handed and two-handed weapons, and comes off again.
func _check_worn_look(area: Node, item: Dictionary) -> void:
	var player: Player = area.player
	var inventory: Inventory = area.inventory
	var classes: Dictionary = area.get_node("/root/GameData").classes
	var own := player._class
	player._class = classes.northborn
	var folder: String = player._class.sprite.get_base_dir()
	inventory.equipped = {}
	inventory.changed.emit()
	check.call(player.sprite.texture.resource_path.get_base_dir() == folder, "without armour the body has its own clothes")
	for worn: Dictionary in [item, { "id": "chain_shirt" }]:
		inventory.equipped = { "chest": worn }
		inventory.changed.emit()
		var look: String = worn.get("unique", worn.id)
		var missing: Array[String] = []
		for style: String in ["", "two_handed_"]:
			for body: String in ["sprite", "attack_sprite", "stroll_sprite", "idle_sprite"]:
				var plain: String = player._class[style + body]
				var sheet := player._body_sheet(style + body)
				if sheet != folder.path_join(look).path_join(plain.get_file()) or load(sheet).get_size() != load(plain).get_size():
					missing.append(style + body)
		check.call(missing.is_empty(), "%s shows in every movement %s" % [look, missing])
		check.call(player.sprite.texture.resource_path.get_base_dir() == folder.path_join(look), "and the character wears it at once")
	_check_hidden_weapons(player)
	player._class = classes.nobleman
	player.wear("blacksmiths_pride")
	player._show_sheets(false)
	check.call(player.sprite.texture.resource_path == classes.nobleman.sprite and not player.weapon.material.get_shader_parameter("has_depth"),
			"a class that the armour isn't drawn on keeps its own clothes, and its weapons that are already cut out")
	player._class = own
	player.wear("")


## The body, or the armour on it, hides what is behind it of a weapon, in every movement.
func _check_hidden_weapons(player: Player) -> void:
	var wrong: Array[String] = []
	for look: String in ["", "chain_shirt", "blacksmiths_pride"]:
		player.wear(look)
		for held: Array in [[items.short_sword, items.short_sword], [items.two_handed_axe, {}]]:
			player.hold_weapon(held[0], held[1])
			for gait: String in ["walk", "stroll", "idle", "attack"]:
				player._gait = "walk" if gait == "attack" else gait
				player._show_sheets(gait == "attack")
				var body := player.sprite.texture.resource_path
				for layer: Sprite2D in [player.weapon, player.left_weapon]:
					if not layer.visible:
						continue
					var hides: Texture2D = layer.material.get_shader_parameter("body_depth")
					var own: Texture2D = layer.material.get_shader_parameter("own_depth")
					if hides == null or own == null or hides.resource_path != body.replace(".png", "_depth.png") \
							or hides.get_size() != layer.texture.get_size() or own.get_size() != layer.texture.get_size():
						wrong.append("%s %s %s" % [look, gait, layer.texture.resource_path.get_file()])
	check.call(wrong.is_empty(), "the body and its armour hide what is behind them of a weapon %s" % [wrong])
	player.hold_weapon({})


## Unidentified items, scrolls and books.
func check_scrolls(data: Node) -> void:
	var roller := ItemRoller.new(items, rules, data.uniques)
	roller.random.seed = 5
	var hidden := true
	var found := {}
	for i: int in 6000:
		var item := roller.drop(60)
		found[item.id] = true
		hidden = hidden and item.has("unidentified") == item.has("rarity")
	check.call(hidden, "everything better than normal drops unidentified")
	for id: String in ["identification_scroll", "identification_book", "town_portal_scroll", "town_portal_book"]:
		check.call(found.has(id), "%s can drop" % items[id].name)
	check.call(roller.roll("town_portal_book", 80, "rare") == { "id": "town_portal_book" }, "books have no modifiers")

	var stats := CharacterStats.new(data.classes.northborn, data.stats)
	var bag := Inventory.new(data.inventory, items, modifiers)
	bag.stats = stats
	var sword := { "id": "short_sword", "rarity": "rare", "name": "Doom Edge", "level": 1, "unidentified": true,
			"mods": [{ "id": "physical", "tier": 10, "values": [25] }] }
	bag.add(sword, 0)
	var text := bag.describe(sword)
	check.call(bag.title(sword) == "Short Sword" and "Unidentified" in text and not "increased" in text and not "Doom" in text, "an unidentified item keeps its secret")
	check.call(not bag.can_wear("weapon", sword), "an unidentified item can't be worn")
	check.call(not bag.identify(sword), "nothing is identified without a scroll")

	bag.add({ "id": "identification_scroll" }, 0)
	bag.add({ "id": "identification_scroll", "count": 2 }, 0)
	check.call(bag.grids.bag.size() == 2 and bag.count(bag.grids.bag[1].item) == 3, "scrolls stack")
	var scrolls: Dictionary = bag.find_usable("identify")
	bag.read(scrolls)
	check.call(not bag.identify({ "id": "short_sword" }) and bag.count(scrolls) == 3 and bag.reading.is_empty(), "a scroll isn't wasted on a normal item")
	bag.read(scrolls)
	check.call(bag.identify(sword) and bag.count(scrolls) == 2, "a scroll identifies an item and is used up")
	check.call(bag.title(sword) == "Doom Edge" and "25% increased physical damage" in bag.describe(sword) and bag.can_wear("weapon", sword), "an identified item shows everything and can be worn")
	bag.use_up(scrolls)
	bag.use_up(scrolls)
	check.call(bag.grids.bag.size() == 1 and bag.find_usable("identify").is_empty(), "a stack that is used up is gone")

	bag.add({ "id": "identification_book" }, 0)
	var book: Dictionary = bag.grids.bag[1].item
	bag.add({ "id": "town_portal_scroll", "count": 4 }, 0)
	check.call(bag.count(book) == 5, "a new book has 5 scrolls, and other scrolls don't go in it")
	bag.add({ "id": "identification_scroll", "count": 18 }, 0)
	check.call(bag.count(book) == 20 and bag.count(bag.grids.bag[-1].item) == 3, "scrolls go in their book first, and it holds 20")
	for i: int in 20:
		bag.use_up(book)
	check.call(bag.count(book) == 0 and bag.grids.bag.any(func(entry: Dictionary) -> bool: return is_same(entry.item, book)), "an empty book stays")
	bag.click_grid("bag", bag.grids.bag[-1].at)
	var spot: Vector2i = bag.grids.bag[1].at
	check.call(bag.held.id == "identification_scroll" and bag.click_grid("bag", spot) and bag.held.is_empty() and bag.count(book) == 3, "scrolls on the cursor fill a book")
	var again := Inventory.new(data.inventory, items, modifiers)
	again.restore(JSON.parse_string(JSON.stringify(bag.to_save())))
	check.call(again.count(again.find_usable("identify")) == 3 and again.count(again.find_usable("town_portal")) == 4, "scrolls and books survive saving")

	bag.gold = 100
	var shop := Shop.new(data.trade, ["identification_scroll"], bag, stats)
	var tab := Shop.tab_of(data.trade, "scroll")
	check.call(shop.buy(tab, 0) == "" and shop.buy(tab, 0) == "" and shop.tabs[tab].size() == 1 and bag.gold == 60 and bag.count(book) == 5, "merchants never run out of scrolls")
	check.call(shop.sell_price({ "id": "town_portal_scroll", "count": 4 }) == 25, "a stack is worth as much as its scrolls together")
	var odd := items.duplicate(true)
	odd.identification_scroll.use = "sing"
	check.call(data.validate_inventory(data.inventory, odd).size() == 1, "a scroll with an unknown use is reported")


## Identifies an item with real clicks in the open inventory window.
func check_reading(tests: SceneTree, area: Node) -> void:
	var view: InventoryView = area.get_node("Interface/Hud/InventoryWindow/View")
	var bag: Inventory = area.inventory
	var before := bag.to_save().duplicate(true)
	bag.grids.bag.clear()
	bag.add({ "id": "short_sword", "rarity": "magic", "level": 1, "unidentified": true, "mods": [{ "id": "accuracy", "tier": 9, "values": [12] }] }, 0)
	bag.add({ "id": "identification_scroll", "count": 2 }, 0)
	var middle := func(index: int) -> Vector2:
		var entry: Dictionary = bag.grids.bag[index]
		return view.global_position + view._spaces_rect("bag", entry.at, entry.item).position + Vector2(8, 8)
	for i: int in 2:
		await tests.press_at(middle.call(1), MOUSE_BUTTON_RIGHT)
	check.call(bag.reading.is_empty(), "a second right-click puts the scroll away")
	await tests.press_at(middle.call(1), MOUSE_BUTTON_RIGHT)
	check.call(not bag.reading.is_empty(), "right-clicking a scroll starts reading it")
	await tests.press_at(middle.call(0), MOUSE_BUTTON_LEFT)
	check.call(not bag.grids.bag[0].item.has("unidentified") and bag.held.is_empty() and bag.count(bag.grids.bag[1].item) == 1, "then a click identifies the item")
	var hud: Control = area.get_node("Interface/Hud")
	var saved: Dictionary = area.skills.to_save()
	bag.grids.bag.clear()
	bag.add({ "id": "skill_reset_scroll" }, 0)
	area.skills.restore({})
	await tests.press_at(middle.call(0), MOUSE_BUTTON_RIGHT)
	check.call(not hud.question.visible and bag.grids.bag.size() == 1, "a reset scroll isn't wasted without spent points")
	area.skills.restore({ "tab_1_skill_1": 2 })
	await tests.press_at(middle.call(0), MOUSE_BUTTON_RIGHT)
	check.call(hud.question.visible and area.skills.spent_points() == 2, "a reset scroll asks first")
	await tests.press_key(KEY_ENTER)
	check.call(area.skills.spent_points() == 0 and bag.grids.bag.is_empty(), "then it takes the points back and is used up")
	area.skills.restore(saved)
	bag.grids.bag.clear()
	bag.add({ "id": "short_sword", "rarity": "magic", "level": 1, "mods": [{ "id": "accuracy", "tier": 9, "values": [12] }] }, 0)
	bag.add({ "id": "identification_scroll" }, 0)
	bag.grids.stash.clear()
	var in_stash := { "id": "identification_scroll", "count": 19 }
	bag.grids.stash.append({ "item": in_stash, "at": Vector2i.ZERO })
	bag.move("bag", 1, "stash")
	check.call(bag.grids.bag.size() == 1 and bag.grids.stash.size() == 1 and bag.count(in_stash) == 20, "scrolls moved to the stash join the stack there")
	in_stash.count = 1
	bag.grids.bag[0].item.unidentified = true
	bag.read(in_stash)
	check.call(bag.identify(bag.grids.bag[0].item) and bag.grids.stash.is_empty(), "a scroll in the stash works too, and the last one is gone after")
	bag.restore(JSON.parse_string(JSON.stringify(before)))
	bag.changed.emit()
