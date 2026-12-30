extends RefCounted
## The armour classes, and what armour and magical shield do. Called by run_tests.gd.

const SLOTS: Array[String] = ["helmet", "shoulders", "chest", "gloves", "belt", "boots", "shield", "cloak"]
## The class of each kind, and its main defence.
const KINDS := {
	"light": ["light", "evasion"],
	"magical": ["light", "magical_shield"],
	"medium": ["medium", ""],
	"heavy": ["heavy", "armour"],
}

var _tests: SceneTree


func check_data(tests: SceneTree, data: Node) -> void:
	_tests = tests
	var types: Dictionary = data.armour.types
	_check(types.size() == KINDS.size() * SLOTS.size(), "every kind of armour has a type for each of the 8 slots")
	var names := {}
	for kind: String in KINDS:
		for slot: String in SLOTS:
			_check_type(data, types["%s_%s" % [kind, slot]], kind, slot, names)
	_check(names.size() == types.size() * 5, "no two pieces have the same name")

	var odd: Dictionary = data.armour.duplicate(true)
	odd.types.light_helmet.pieces.iron_helm = {}
	odd.types.light_belt.can_roll = ["luck"]
	odd.types.light_boots.armour_class = "huge"
	_check(Armour.validate(odd, {}).size() == 3, "a piece that is listed twice, an unknown bonus and an unknown class are reported")
	_check(not Armour.validate({}, {}).is_empty() and Armour.validate({ "bonus_kinds": {}, "types": { "x": {} } }, {}).size() == 1, "empty armour files are reported, not a crash")

	var stats := CharacterStats.new(data.classes.northborn, data.stats)
	var bag := Inventory.new(data.inventory, data.items)
	bag.stats = stats
	_check(bag.can_wear("chest", { "id": "iron_breastplate" }) and not bag.can_wear("chest", { "id": "dreadplate" }), "a new Northborn can wear the first heavy chest armour but not the last")
	_check(bag.describe({ "id": "linen_robe" }).begins_with("Linen Robe\nMagical light chest armour\nMagical Shield: 16\n"), "a robe shows its class and magical shield")
	_check(bag.describe({ "id": "peasant_tunic" }).contains("\nLight chest armour\n") and data.items.peasant_tunic.adds.armour == 5, "the tunic is light armour and keeps its 5 armour")
	_check_defence(data)
	_check_jewellery(data)
	_check_rolls(data)


func _check_type(data: Node, type: Dictionary, kind: String, slot: String, names: Dictionary) -> void:
	var last := 0
	var last_level := 0
	var fine: bool = type.armour_class == KINDS[kind][0] and type.type == ("back" if slot == "cloak" else slot) and type.armour_class in type.name.to_lower()
	for id: String in type.pieces:
		var item: Dictionary = data.items[id]
		names[item.name] = true
		var needs: Dictionary = item.requires
		var armour: int = item.adds.get("armour", 0)
		var evasion: int = item.adds.get("evasion", 0)
		var shield: int = item.adds.get("magical_shield", 0)
		var strength: int = needs.get("strength", 0)
		var dexterity: int = needs.get("dexterity", 0)
		var good: bool
		match kind:
			"light":
				good = armour == 0 and shield == 0 and strength == 0 and dexterity > 0
			"magical":
				good = armour < shield and evasion < shield and strength + dexterity == 0 and needs.intelligence > 0
			"medium":
				# WB: more evasion than armour needs more dexterity than strength, and the other way round.
				good = armour > 0 and evasion > 0 and strength > 0 and dexterity > 0 and armour != evasion and (evasion > armour) == (dexterity > strength)
			"heavy":
				good = evasion == 0 and shield == 0 and dexterity == 0 and strength > 0 and item.adds.move_penalty > 0
		var sum := armour + evasion + shield
		var level: int = needs.get("level", 1)
		if not good or sum <= last or level <= last_level:
			fine = false
			print("      %s: %s" % [id, item])
		last = sum
		last_level = level
	_check(type.pieces.size() == 5 and fine, "%s: 5 grades, each better than the one before, with the defences and requirements of the class" % type.name)


func _check_defence(data: Node) -> void:
	var stats := CharacterStats.new(data.classes.northborn, data.stats)
	var defence := Defence.new(stats)
	_check(defence.damage_taken({ "physical": 10, "fire": 10, "magic": 10 }) == 30, "without armour all damage comes through")
	stats.wear({ "armour": 50 })
	_check(is_equal_approx(stats.damage_reduction("armour", 10), 50.0), "50 armour halves a hit of 10")
	_check(stats.damage_reduction("armour", 40) < 50.0 and stats.damage_reduction("armour", 0.1) == 90.0, "bigger hits are weakened less, and never by more than 90%")
	_check(defence.damage_taken({ "physical": 10 }) == 5 and defence.damage_taken({ "fire": 10 }) == 10, "armour only stops physical damage")
	stats.wear({ "magical_shield": 50 })
	for element: String in Defence.ELEMENTS:
		_check(defence.damage_taken({ element: 10 }) == 5, "magical shield stops %s damage" % element)
	_check(defence.damage_taken({ "physical": 10 }) == 10 and defence.damage_taken({ "magic": 10 }) == 10, "magical shield doesn't stop physical or magic damage")
	stats.wear({ "magical_shield": 200, "cold_resistance": 50, "magic_resistance": 30 })
	_check(defence.damage_taken({ "cold": 40 }) == 10 and defence.damage_taken({ "magic": 10 }) == 7, "resistances come on top of magical shield")
	stats.wear({ "fire_resistance": 150 })
	_check(defence.damage_taken({ "fire": 10 }) == 0, "too much resistance never heals")


## Shields, rings, amulets and charms.
func _check_jewellery(data: Node) -> void:
	var rules := ItemModifiers.new(data.modifiers, data.uniques)
	var stats := CharacterStats.new(data.classes.northborn, data.stats)
	var bag := Inventory.new(data.inventory, data.items, rules)
	bag.stats = stats
	_check(bag.can_wear("shield", { "id": "iron_kite_shield" }) and bag.can_wear("back", { "id": "travel_cloak" }), "a new Northborn can wear a first shield and cloak")
	_check(bag.describe({ "id": "bone_ring" }).contains("+15 to life") and bag.describe({ "id": "hide_buckler" }).contains("+16% chance to block"), "rings and shields say what they give")
	var charm := { "id": "knucklebone_charm", "rarity": "magic", "level": 1, "mods": [{ "id": "charm_life", "tier": 4, "values": [3] }] }
	bag.equipped["ring_left"] = { "id": "bone_ring" }
	bag.grids.charms.append({ "item": charm, "at": Vector2i.ZERO })
	_check(bag.worn_sum().get("life", 0) == 18, "a ring and a charm add their life: %s" % bag.worn_sum())
	charm.unidentified = true
	_check(bag.worn_sum().get("life", 0) == 15, "an unidentified charm does nothing")
	var roller := ItemRoller.new(data.items, data.modifiers, data.uniques)
	roller.random.seed = 3
	var fine := true
	var dropped := {}
	for i: int in 4000:
		var item := roller.drop(80)
		var type: String = data.items[item.id].type
		dropped[type] = true
		if type == "charm":
			fine = fine and item.get("rarity") == "magic" and not item.mods.is_empty()
	_check(fine, "charms always drop magic")
	for type: String in ["shield", "back", "ring", "amulet", "charm"]:
		_check(dropped.has(type), "%s items drop" % type)
	for id: String in data.items:
		var type: String = data.items[id].type
		if type in ["shield", "back", "ring", "amulet", "charm"]:
			_check(not roller.possible_modifiers(id, 80).is_empty(), "%s can roll modifiers" % id)


## Every kind only rolls more of the defences it has.
func _check_rolls(data: Node) -> void:
	var roller := ItemRoller.new(data.items, data.modifiers, data.uniques)
	var rolls := func(id: String, modifier: String) -> bool: return modifier in roller.possible_modifiers(id, 80)
	_check(rolls.call("dreadplate", "armour_percent") and not rolls.call("dreadplate", "evasion") and not rolls.call("dreadplate", "magical_shield"), "heavy armour rolls armour only")
	_check(rolls.call("linen_robe", "magical_shield") and rolls.call("linen_robe", "magical_shield_percent"), "robes roll magical shield")
	var rolled := { "id": "linen_robe", "rarity": "magic", "level": 80, "mods": [
			{ "id": "magical_shield", "tier": 9, "values": [4] }, { "id": "magical_shield_percent", "tier": 1, "values": [100] }] }
	var worn := ItemModifiers.new(data.modifiers, data.uniques).adds(rolled, data.items.linen_robe)
	_check(worn.magical_shield == 40, "16 magical shield, 4 more and 100%% increased is 40: %s" % worn)


func _check(passed: bool, what: String) -> void:
	_tests.check(passed, what)
