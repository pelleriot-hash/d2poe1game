extends RefCounted
## Checks of the subclasses: choosing one, their part of the skill window, and the Jökul Warden's Frozen Heartbeat.
## Run by run_tests.gd.

const SKILL := "frozen_heartbeat"
var tests: SceneTree
var data: Node


func run(new_tests: SceneTree, new_data: Node, characters: Node) -> void:
	tests = new_tests
	data = new_data
	check_wrong_data()
	check_tree()
	check_numbers()
	check_damage()
	check_buff()
	check_chill()
	check_saving(characters)
	await check_in_area(characters)


func _check(passed: bool, what: String) -> void:
	tests.check(passed, what)


func _stats(level: int) -> CharacterStats:
	var stats := CharacterStats.new(data.classes.northborn, data.stats)
	stats.level = level
	return stats


func _tree(level: int) -> SkillTree:
	return SkillTree.new(data.skills, "northborn", _stats(level))


func check_wrong_data() -> void:
	var problems := func(change: Callable) -> int:
		var odd: Dictionary = data.skills.duplicate(true)
		change.call(odd)
		return data.validate_skills(odd, data.classes).size()
	_check(problems.call(func(odd: Dictionary) -> void: odd.subclasses["nobody"] = { "skills": {} }) == 1, "skills of an unknown subclass are reported")
	_check(problems.call(func(odd: Dictionary) -> void: odd.subclasses.jokul_warden.skills[SKILL].at = [9.0, 0.0]) == 1, "a subclass skill outside the window is reported")
	_check(problems.call(func(odd: Dictionary) -> void: odd.subclasses.jokul_warden.skills[SKILL].strike.erase("pulse")) == 1, "a strike without its pulse is reported")
	_check(problems.call(func(odd: Dictionary) -> void: odd.subclasses.jokul_warden.look.edge = "blue-ish") == 1, "a wrong colour is reported")
	var alone: Dictionary = data.areas.duplicate(true)
	alone.camp.npcs = alone.camp.npcs.filter(func(npc: Dictionary) -> bool: return npc.id != "lorekeeper")
	_check(data.validate_npcs(data.npcs, alone).size() == 1, "a town without The Lorekeeper is reported")


func check_tree() -> void:
	var tree := _tree(40)
	_check(not tree.skills.has(SKILL) and tree.subclass == "", "a character starts without a subclass")
	tree.choose_subclass("jokul_warden", "Jökul Warden")
	_check(tree.skills.has(SKILL) and tree.tabs.size() == 5, "the subclass adds its skills and leaves the five tabs alone")
	_check(tree.learn(SKILL) and tree.rank(SKILL) == 1 and tree.unspent_points() == 38, "its skills take the same skill points")
	_check(tree.can_bind(SKILL), "Frozen Heartbeat can go on the skill bar")
	tree = _tree(29)
	tree.choose_subclass("jokul_warden", "Jökul Warden")
	_check(not tree.learn(SKILL) and tree.missing(SKILL) == PackedStringArray(["Needs level 30"]), "Frozen Heartbeat needs level 30")
	tree = _tree(49)
	tree.choose_subclass("jokul_warden", "Jökul Warden")
	while tree.learn(SKILL):
		pass
	_check(tree.rank(SKILL) == 20, "at level 49 it can have all 20 points (%d)" % tree.rank(SKILL))
	tree._stats.worn = { "skill_levels": 3 }
	_check(tree.level_of(SKILL) == 23 and tree.level_of("tab_1_skill_1") == 0, "items raise it above 20, but don't teach skills")
	tree.choose_subclass("viking", "Viking")
	_check(tree.subclass == "jokul_warden", "the choice is permanent")
	var other := _tree(40)
	other.choose_subclass("viking", "Viking")
	_check(other.subclass == "viking" and not other.skills.has(SKILL), "another subclass doesn't get it")


func check_numbers() -> void:
	var about: Dictionary = data.skills.subclasses.jokul_warden.skills[SKILL].strike
	var stats := _stats(30)
	stats.spent.wisdom = -stats.attributes.wisdom
	var at := func(level: int) -> Dictionary: return SkillNumbers.strike(about, level, stats)
	var first: Dictionary = at.call(1)
	var last: Dictionary = at.call(20)
	_check(first.attack_rating == 7, "the attack rating bonus starts at 7%")
	var gains: Array = range(1, 40).map(func(level: int) -> int: return at.call(level + 1).attack_rating - at.call(level).attack_rating)
	var growing := true
	for i: int in range(1, gains.size()):
		growing = growing and gains[i] >= gains[i - 1]
	_check(growing and gains[18] > gains[0] * 3, "and every level gives at least as much as the one before (%s)" % str(gains))
	_check(is_equal_approx(first.every, 0.76) and is_equal_approx(last.every, 0.43), "it pulses every 0.76 s at level 1 and every 0.43 s at level 20")
	_check(first.damage == 31 and last.damage == 50 and at.call(2).damage == 32, "a pulse does 31% weapon damage, 1% more each level, 50% at 20")
	_check(at.call(25).damage == 55 and at.call(25).every < last.every and at.call(200).every > 0.0, "it keeps getting better above 20, and never pulses without a pause")
	_check(first.seconds == 5.0 and first.convert.percent == 50 and first.chill.chance == 25 and is_equal_approx(first.chill.slow, 10.0), "5 seconds, 50% to cold, 25% chance to chill by 10%")
	var radius: float = first.radius
	stats.worn = { "area_of_effect": 44 }
	_check(is_equal_approx(at.call(1).radius, radius * 1.2), "44% more area makes the circle 20% wider")
	_check(data.modifiers.modifiers.values().any(func(mod: Dictionary) -> bool: return "area_of_effect" in mod.gives), "items can have area of effect")
	var text := "\n".join(SkillNumbers.lines(about, 1, stats))
	_check("31% weapon damage" in text and "for 5 s" in text, "the tooltip has the numbers, without needless zeros")


func check_damage() -> void:
	var stats := _stats(1)
	stats.wear({}, { "class": "sword", "damage": [10, 10], "speed": 1.0, "elements": { "fire": [4, 4], "cold": [2, 2] } })
	stats.attributes.strength = 0
	var damages := stats.roll_damages()
	_check(damages == { "physical": 10.0, "fire": 4.0, "cold": 2.0 }, "a hit knows its types of damage")
	damages = SkillNumbers.converted(damages, { "from": "physical", "to": "cold", "percent": 50 })
	_check(damages == { "physical": 5.0, "fire": 4.0, "cold": 7.0 }, "half of the physical damage becomes cold, and nothing is lost")
	_check(stats.accuracy() == 100 and stats.accuracy(7) == 107, "a skill can raise the attack rating")
	var about: Dictionary = data.monsters.skeleton.duplicate(true)
	about.resistances = { "cold": 50.0 }
	var monster := Monster.new(about, Vector2.ZERO)
	_check(is_equal_approx(monster.damage_from(damages), 12.5), "a monster can resist the cold part")
	monster.free()


func check_buff() -> void:
	var numbers := { "seconds": 5.0, "every": 0.76 }
	for fps: int in [30, 144]:
		var buff := PulseBuff.new()
		_check(buff.advance(1.0) == 0, "nothing pulses before a hit")
		buff.start(numbers, false)
		var pulses := 0
		for i: int in fps * 8:
			pulses += buff.advance(1.0 / fps)
		_check(pulses == 6 and not buff.is_active(), "one hit gives 6 pulses in 5 seconds at %d fps (%d)" % [fps, pulses])
	var held := PulseBuff.new()
	var count := 0
	for i: int in 600:
		if i % 30 == 0:
			held.start(numbers, false)
		count += held.advance(1.0 / 60.0)
	_check(count == 13, "hitting again and again keeps it going without holding back the pulses (%d in 10 s)" % count)
	held.stop()
	_check(held.advance(5.0) == 0, "it can be stopped")


func check_chill() -> void:
	var monster := Monster.new(data.monsters.skeleton, Vector2.ZERO)
	_check(is_equal_approx(monster.pace(), 1.0), "a monster has its normal pace")
	monster.chill(10.0, 2.0)
	_check(is_equal_approx(monster.pace(), 0.9), "a chilled one moves and attacks 10% slower")
	monster.chill(5.0, 1.0)
	_check(is_equal_approx(monster.pace(), 0.9), "a weaker chill doesn't replace a stronger one")
	monster._warm_up(2.1)
	_check(is_equal_approx(monster.pace(), 1.0), "and it wears off")
	monster.free()


func check_saving(characters: Node) -> void:
	var folder: String = characters.folder
	characters.folder = "user://test_subclass"
	var made: Dictionary = characters.create("Warden", "northborn")
	_check(characters.load_subclass(made.id) == "", "a new character has no subclass")
	characters.save_subclass(made.id, "jokul_warden")
	_check(characters.load_subclass(made.id) == "jokul_warden" and characters.list()[0].name == "Warden", "the subclass is saved with the character")
	characters.delete(made.id)
	characters.folder = folder


func check_in_area(characters: Node) -> void:
	characters.current = { "id": "test", "name": "Tester", "class": "northborn" }
	var start: String = data.game.starting_area
	data.game.starting_area = "camp"
	var area: Node = load("res://scenes/area.tscn").instantiate()
	tests.root.add_child(area)
	await tests.process_frame
	await _check_lorekeeper(area)
	await _check_window(area)
	area.travel("test_area")
	_check_fight(area)
	area.queue_free()
	await tests.process_frame
	data.game.starting_area = start


func _check_lorekeeper(area: Node) -> void:
	var hud: Control = area.get_node("Interface/Hud")
	var menu: Control = hud.npc_menu
	var found: Array = area._npcs.filter(func(npc: Npc) -> bool: return npc.data.name == "The Lorekeeper")
	_check(found.size() == 1, "The Lorekeeper is in the camp")
	var keeper: Npc = found[0]
	_check(area.map.route(area.player.grid_position, keeper.grid_position)[-1].distance_to(keeper.grid_position) < area.TALK_DISTANCE, "and can be reached")
	area.stats.level = 29
	area._mark_givers()
	_check(not keeper._mark.visible, "The Lorekeeper has no ! before level 30")
	hud.talk_to(keeper)
	await tests.choose(menu, "Choose your subclass")
	_check(hud.npc_text.visible and "30" in hud.npc_text.label.text and area.skills.subclass == "", "before level 30 The Lorekeeper sends you away")
	area.stats.level = 30
	area.stats.progressed.emit()
	_check(keeper._mark.visible, "at level 30 there is a !")
	hud.stop_talking()
	hud.talk_to(keeper)
	await tests.choose(menu, "Choose your subclass")
	_check(tests.choices(menu) == ["Jökul Warden", "Viking", "Runebound", "Back"], "at level 30 there are three to choose from")
	await tests.choose(menu, "Jökul Warden")
	_check(hud.question.visible and "permanent" in hud.question.label.text, "the choice is asked again, as it is permanent")
	hud.question.answer(false)
	_check(area.skills.subclass == "", "No chooses nothing")
	await tests.choose(menu, "Jökul Warden")
	hud.question.answer(true)
	_check(area.skills.subclass == "jokul_warden" and "Jökul Warden" in area.get_node("Interface/CharacterName").text, "Yes makes the character a Jökul Warden")
	_check(not keeper._mark.visible and not "Choose your subclass" in tests.choices(menu), "after that it isn't offered again")
	hud.stop_talking()


func _check_window(area: Node) -> void:
	var window: Control = area.get_node("Interface/Hud/SkillWindow")
	var view: SkillView = window.get_node("View")
	var plain: StyleBox = window.get_theme_stylebox("panel")
	window.show()
	await tests.process_frame
	await tests.press_at(view.global_position + view.page_rect(1).get_center())
	_check(view.page == 1 and window.get_theme_stylebox("panel") != plain, "the tab at the top turns the window into the icy one of the Jökul Warden")
	await tests.press_at(view.global_position + view.skill_rect(SKILL).get_center())
	_check(area.skills.rank(SKILL) == 1, "a click there learns Frozen Heartbeat")
	_check("31% weapon damage" in view._get_tooltip(view.skill_rect(SKILL).get_center()), "pointing at it shows its numbers")
	await tests.press_at(view.global_position + view.page_rect(0).get_center())
	_check(view.page == 0 and window.get_theme_stylebox("panel") == plain, "the other tab goes back to the Northborn")
	window.hide()


func _check_fight(area: Node) -> void:
	var player: Player = area.player
	player.set_process(false)
	area.set_process(false)
	area.stats.level = 60
	area.inventory.equipped["weapon"] = { "id": "short_sword" }
	area.inventory.equipped.erase("shield")
	area.inventory.changed.emit()
	area.binds.bind("q", SKILL)
	area._add_monster("skeleton", Vector2(8.5, 12.5))
	area._add_monster("skeleton", Vector2(10.0, 12.5))
	area._add_monster("skeleton", Vector2(14.5, 12.5))
	for monster: Monster in area.monsters:
		monster.set_process(false)
		monster.max_life = 100000
		monster.life = 100000
		monster.about = monster.about.duplicate(true)
		monster.about.evasion = 0
	var near: Monster = area.monsters[0]
	var beside: Monster = area.monsters[1]
	var far: Monster = area.monsters[2]
	player.arrive(Vector2(7.9, 12.5))
	var swing := func() -> void:
		for i: int in 60:
			player._process(1.0 / 60.0)
	for i: int in 20:
		if near.life < 100000:
			break
		player.attack(near)
		player.release_attack()
		swing.call()
	_check(near.life < 100000 and not area.heartbeat.is_active(), "a normal attack doesn't start the pulses")
	for i: int in 20:
		if area.heartbeat.is_active():
			break
		player.attack(near, SKILL)
		player.release_attack()
		swing.call()
	_check(area.heartbeat.is_active() and beside.life == 100000, "a hit with Frozen Heartbeat starts them")
	var before := near.life
	var chilled := false
	for i: int in 60 * 40:
		if i % 240 == 0:
			area.heartbeat.start(area.strike_numbers(SKILL), false)
		area._advance_heartbeat(1.0 / 60.0)
		chilled = chilled or beside.pace() < 1.0
	_check(near.life < before and beside.life < 100000 and far.life == 100000, "the pulses hurt everyone in the circle and nobody outside")
	_check(chilled, "some of them are chilled")
	area.heartbeat.stop()
	area.inventory.equipped["weapon"] = { "id": "yew_wand" }
	area.inventory.changed.emit()
	_check(area.use_skill_on(near, SKILL) and area.player._skill == "", "it needs a melee weapon, and a normal attack is made without one")
	player.cancel_attack()
	area.inventory.equipped["weapon"] = { "id": "short_sword" }
	area.inventory.changed.emit()
	_check(area.use_skill_on(near, SKILL), "and works with one again")
	player.cancel_attack()
	area.heartbeat.start(area.strike_numbers(SKILL), false)
	area._die()
	_check(not area.heartbeat.is_active(), "dying ends the pulses")
