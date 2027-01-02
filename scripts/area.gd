extends Node2D
## Builds the current area from data/areas.json and handles the controls.

## A press shorter than this is a click on one spot. Longer, and the character follows the cursor.
const CLICK_SECONDS := 0.12
## How far the cursor moves, in pixels, before the character lets a monster be and walks on.
const CURSOR_LEFT := 48.0
## How near someone the character has to be to talk, in tiles.
const TALK_DISTANCE := 1.0
## How near the edge of a stash the character has to be to open it, in tiles.
const STASH_DISTANCE := 0.5
## How near an item on the ground has to be to pick it up, in tiles.
const PICK_UP_DISTANCE := 0.7
## When more items than this lie on the ground, the oldest ones disappear.
const MOST_ON_GROUND := 40
## What one press of the test key drops, and the item level with Shift, which allows every tier.
const TEST_DROPS := 6
const TEST_TOP_LEVEL := 80
## CHANGE BEFORE RELEASE: how far the scroll wheel zooms. Lower shows more, and the game starts at
## `camera_zoom` in game.json. Very wide on purpose, for development.
const ZOOM_OUT_LIMIT := 0.15
const ZOOM_IN_LIMIT := 4.0
## How much one notch of the wheel zooms.
const ZOOM_STEP := 1.15
## The variables that belong to one area. travel() puts them away, and takes out those of the other area.
## Whatever is added here has to start empty in _forget_place().
const PLACE: Array[String] = ["floor_layer", "shadows", "objects", "_weather", "map", "targets", "on_ground",
		"_npcs", "_scenery", "_stashes", "_waypoints", "_portal_ends", "_area", "monsters", "gold_piles"]
const RESULTS: Dictionary[int, String] = { Defence.EVADED: "Evaded", Defence.DODGED: "Dodged", Defence.BLOCKED: "Blocked" }
## How near a monster has to be to hear another one wake up, in tiles.
const HEARING := 4.0

## A quiver gives no more extra arrows or bolts than this, each this far to the side of the one before.
const MOST_EXTRA_PROJECTILES := 6
const FAN_DEGREES := 11.0

var map: AreaMap
var stats: CharacterStats
var inventory: Inventory
var targets: Array[Target] = []
var skills: SkillTree
var quests := Quests.new(GameData.quests)
var flasks: Flasks
var binds: SkillBinds
## The pulses of Frozen Heartbeat around the character.
var heartbeat := PulseBuff.new()
## Other players would not wait, so a multiplayer game has to turn this off.
var menu_pauses := true
var _holding := false
var _held_for := 0.0
## The monster that came under the cursor while running with the button held, and where on the screen
## the cursor was then.
var _foe: Monster
var _foe_cursor := Vector2.ZERO
var _npcs: Array[Npc] = []
var _scenery: Array[Scenery] = []
## The area the character is in: an id from areas.json.
var area_id := ""
## The areas that were visited since the game was entered, by id. Each holds what PLACE lists, so that
## everything in it is as it was left when the character comes back.
var _places: Dictionary[String, Dictionary] = {}
var waypoints := Waypoints.new(GameData.areas)
## The waypoints of what is built, by the id of the area each is in.
var _waypoints: Dictionary = {}
## The ends of the town portal in what is built, by the id of the area each is in.
var _portal_ends: Dictionary = {}
## The waypoint and the portal's end where the character is, or null.
var _waypoint: Waypoint:
	get:
		return _waypoints.get(area_id)
var _portal_end: TownPortal:
	get:
		return _portal_ends.get(area_id)
## The id that what is built is kept under. It holds one area, or a town and the wild around it.
var _place_id := ""
## The open town portal: "from", the area it was opened in, "at", where, and "town". Empty without one.
var _portal: Dictionary = {}
var _stashes: Array[StashChest] = []
## The person or the stash the character is walking to.
var _going_to: Node2D
## The stash that was opened last.
var _opened: StashChest
var on_ground: Array[GroundItem] = []
var roller := ItemRoller.new(GameData.items, GameData.modifiers, GameData.uniques, GameData.sockets)
## The item the character is walking to, to pick it up.
var _picking_up: GroundItem
## The living monsters. They are in `targets` too.
var monsters: Array[Monster] = []
var gold_piles: Array[GoldPile] = []
var defence: Defence
var target_bar := TargetBar.new()
var death_screen := DeathScreen.new()
## The area in use: from areas.json, or made when first entered for a random one.
var _area: Dictionary

## Holds the darkness and the rain.
var _weather: Node2D
var _light_layer := LightLayer.new()
@onready var floor_layer: Node2D = $Floor
## Shadows and things lying flat: above the ground, but under everything that stands.
@onready var shadows: Node2D = $Shadows
@onready var objects: Node2D = $Objects
@onready var player: Player = $Objects/Player
@onready var pause_menu: Control = $Interface/PauseMenu
var _gold_heard := 0


func _ready() -> void:
	DamageNumber.numbers = GameData.game.get("damage_numbers", false)
	add_child(_light_layer)
	waypoints.restore(Characters.load_waypoints(Characters.current.id))
	var character := Characters.current
	quests.restore(Characters.load_quests(character.id))
	player.struck.connect(_on_player_struck)
	player.get_node("Camera").zoom = Vector2.ONE * GameData.game.camera_zoom
	stats = CharacterStats.new(GameData.classes[character.class], GameData.stats)
	inventory = Inventory.new(GameData.inventory, GameData.items, ItemModifiers.new(GameData.modifiers, GameData.uniques, GameData.sockets))
	inventory.gold = int(GameData.trade.starting_gold)
	inventory.stats = stats
	var saved := Characters.load_inventory(character.id)
	if saved.is_empty():
		inventory.start_with(GameData.classes[character.class])
	else:
		inventory.restore(saved)
	flasks = Flasks.new(GameData.flasks, inventory, stats, false)
	flasks.changed.connect(_wear)
	_gold_heard = inventory.gold
	inventory.changed.connect(_on_inventory_changed)
	defence = Defence.new(stats)
	_enter(GameData.game.starting_area)
	player.setup(map, player.grid_position, GameData.classes[character.class], GameData.game)
	stats.wear(inventory.worn_sum(), inventory.worn_weapon(), inventory.worn_weapon(true))
	stats.restore(Characters.load_progress(character.id))
	stats.progressed.connect(_on_progressed)
	_on_stats_changed()
	$Interface/Hud/InventoryWindow/View.use_asked.connect(_on_use_asked)
	$Interface/Hud.dropped_to_ground.connect(drop_held)
	$Interface/Hud.setup(character.name, GameData.classes[character.class].name, stats, inventory)
	$Interface/Hud/Bar/FlaskBar.setup(flasks, inventory)
	$Interface/Hud.setup_stash(inventory, int(GameData.trade.gold_per_level))
	$Interface/Hud.stash_window.visibility_changed.connect(_on_stash_window_changed)
	if GameData.game.get("test_keys", false):
		$Interface/Hud.setup_test_weapons(GameData.weapons.types)
	$Interface/Hud.setup_waypoints(waypoints)
	$Interface/Hud.setup_quests(quests)
	quests.changed.connect(func() -> void:
		Characters.save_quests(Characters.current.id, quests.to_save())
		_mark_givers())
	quests.progressed.connect(_on_quest_progressed)
	quests.completed.connect(_on_quest_completed)
	$Interface/Hud.waypoint_view.chosen.connect(_on_waypoint_chosen)
	waypoints.changed.connect(func() -> void: Characters.save_waypoints(Characters.current.id, waypoints.to_save()))
	skills = SkillTree.new(GameData.skills, character.class, stats)
	var subclass := Characters.load_subclass(character.id)
	if GameData.classes[character.class].get("subclasses", {}).has(subclass):
		skills.choose_subclass(subclass, GameData.classes[character.class].subclasses[subclass].name)
	skills.restore(Characters.load_skills(character.id))
	skills.bonus_points = quests.reward_total("skill_points")
	skills.changed.connect(_on_skills_changed)
	_show_class()
	binds = SkillBinds.new(skills)
	binds.restore(Characters.load_binds(character.id))
	binds.changed.connect(func() -> void: Characters.save_binds(Characters.current.id, binds.to_save()))
	$Interface/Hud.setup_skills(skills, binds, GameData.classes[character.class])
	$Interface/Hud.skill_bar.used.connect(_on_slot_used)
	$Interface/Hud.skill_bar.released.connect(_on_slot_released)
	# These windows reach down to where the help text is, and it would show through the pages of the Esc menu.
	var windows: Array[Control] = [$Interface/Hud/InventoryWindow, $Interface/Hud/SkillWindow, pause_menu]
	for window: Control in windows:
		window.visibility_changed.connect(func() -> void:
			$Interface/Help.visible = not windows.any(func(other: Control) -> bool: return other.visible))
	if GameData.game.get("test_keys", false):
		$Interface/Help.offset_top -= 54.0
	Settings.keys_changed.connect(_show_help)
	_show_help()
	pause_menu.hide()
	$Interface/Hud.add_child(target_bar)
	death_screen.left.connect(_on_return_from_death)
	$Interface.add_child(death_screen)
	$Interface/Hud.setup_map(self)


func _add_monster(id: String, at: Vector2, entry: Dictionary = {}) -> void:
	var monster := Monster.new(GameData.monsters[id], at)
	monster.kind = id
	monster.scale_to(int(_area.get("monster_level", 1)), GameData.monster_ranks)
	monster.setup(map, player, monsters)
	for zone: Dictionary in _area.get("zones", {}).values():
		if zone.town:
			monster.haven = Rect2(zone.box[0], zone.box[1], zone.box[2] - zone.box[0], zone.box[3] - zone.box[1])
	monster.struck.connect(_on_monster_struck)
	monster.died.connect(_on_monster_died)
	monster.woke.connect(_on_monster_woke)
	if entry.has("rank"):
		var named: Dictionary = GameData.monster_ranks.uniques.get(entry.get("unique", ""), {})
		monster.promote(entry.rank, named.get("powers", entry.get("powers", [])), GameData.monster_ranks, named.get("name", entry.get("name", "")))
	monster.drops = entry.get("drops", {})
	monster.always_drops = entry.get("always_drops", [])
	objects.add_child(monster)
	monsters.append(monster)
	targets.append(monster)


func _level_up() -> void:
	stats.life = stats.max_life()
	stats.mana = stats.max_mana()
	Sounds.play("level_up")
	player.add_child(FloatingText.new("Level %d" % stats.level, -128.0))


func _on_quest_progressed(id: String) -> void:
	var text: String = "%s: %d left" % [quests.data[id].name, quests.remaining(id)]
	if quests.state(id) == Quests.READY:
		text = "Return to %s" % GameData.npcs[quests.data[id].giver].name
	Sounds.play("quest")
	player.add_child(FloatingText.new(text, -148.0))


func _on_quest_completed(_id: String) -> void:
	skills.bonus_points = quests.reward_total("skill_points")
	skills.changed.emit()


## Whether someone has a quest to give or hand in, or a subclass to choose.
func _has_something_for_player(npc: Npc) -> bool:
	return quests.wants_player(npc.id) or (npc.data.get("chooses_subclass", false) and skills != null and skills.can_choose_subclass())


func _on_skills_changed() -> void:
	Characters.save_skills(Characters.current.id, skills.to_save())
	if skills.subclass != Characters.load_subclass(Characters.current.id):
		Characters.save_subclass(Characters.current.id, skills.subclass)
		_show_class()
		_mark_givers()


## The name of the character with that of the subclass, or else the class.
func _show_class() -> void:
	var character := Characters.current
	var title: String = GameData.classes[character.class].name if skills.subclass == "" else skills.subclass_page.name
	$Interface/CharacterName.text = "%s, %s" % [character.name, title]
	$Interface/Hud/StatWindow.rename_class(title)


func _mark_givers() -> void:
	for npc: Npc in _npcs:
		npc.mark(_has_something_for_player(npc))


## Writes where an exit leads.
func _name_exit(exit: Dictionary) -> void:
	var label := Label.new()
	label.text = GameData.areas[exit.to].name
	label.z_index = LightLayer.Z + 5
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_font_size_override("font_size", 19)
	label.add_theme_constant_override("outline_size", 6)
	label.add_theme_color_override("font_outline_color", Color.BLACK)
	var bright := CanvasItemMaterial.new()
	bright.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	label.material = bright
	objects.add_child(label)
	label.reset_size()
	label.position = AreaMap.to_screen(_box_of(exit).get_center()) - label.size / 2.0


static func _box_of(exit: Dictionary) -> Rect2:
	return Rect2(exit.box[0], exit.box[1], exit.box[2] - exit.box[0], exit.box[3] - exit.box[1])


## Monsters nearby come along when one of them notices the player.
func _on_monster_woke(monster: Monster) -> void:
	for other: Monster in monsters:
		if other.state == Monster.WAITING and other.grid_position.distance_to(monster.grid_position) < HEARING:
			other.wake()


func _on_monster_struck(monster: Monster) -> void:
	if player.is_dead():
		return
	var result := defence.receive_attack(monster.about.accuracy, Time.get_ticks_msec() / 1000.0,
			int(monster.about.level))
	if result == Defence.HIT:
		var before := stats.life
		var damage := monster.roll_damage()
		hurt_player(damage, monster.about.damage_kind)
		for element: String in monster.extra_damage:
			hurt_player(damage * 0.5, element)
		monster.heal(roundi((before - stats.life) * monster.leech))
	else:
		player.add_child(FloatingText.new(RESULTS[result], -112.0))


## `kind` is physical, fire, cold, lightning or magic.
func hurt_player(damage: float, kind: String) -> void:
	if player.is_dead():
		return
	# Nothing gets through just after The Second Toll, so the rest of the same blow can't undo it.
	if stats.death_save_grace > 0.0:
		return
	var lost := defence.damage_taken({ kind: damage })
	if DamageNumber.numbers:
		var number := DamageNumber.new(lost, -112.0)
		if lost > 0:
			number.add_theme_color_override("font_color", Color("9fc4e0") if kind == "cold" else Color("d8452e"))
		else:
			number.text = "0"
		player.add_child(number)
	stats.life = maxi(0, stats.life - lost)
	# The stack counts from the next hit on.
	if kind == "physical" and lost > 0 and stats.gain_temper():
		player.add_child(FloatingText.new("Temper %d" % stats.temper, -132.0))
	if stats.life == 0 and stats.save_from_death():
		Sounds.play("quest")
		player.add_child(FloatingText.new("The Second Toll", -148.0))
		Characters.save_progress(Characters.current.id, stats.to_save())
	if lost > 0 and stats.life > 0:
		Sounds.play("hurt")
	if stats.life == 0:
		_die()


## The cost is paid at once, so leaving the game doesn't avoid it. See "death" in stats.json.
func _die() -> void:
	player.die()
	stats.temper = 0
	Sounds.play("death")
	flasks.stop()
	heartbeat.stop()
	_holding = false
	_going_to = null
	_picking_up = null
	$Interface/Hud.stop_talking()
	var gold := int(inventory.gold * GameData.stats.death.gold_percent / 100.0)
	inventory.gold -= gold
	inventory.changed.emit()
	death_screen.open(gold, stats.lose_xp(GameData.stats.death.xp_percent))


func _on_monster_died(monster: Monster) -> void:
	monsters.erase(monster)
	targets.erase(monster)
	flasks.gain_from_kill(monster.rank)
	stats.gain_on_kill()
	quests.count_left(area_id, monsters.size())
	# What lies on the ground is under everyone's feet.
	monster.reparent.call_deferred(shadows)
	var about := monster.about
	var level := stats.level
	var bonus := monster.bonus
	stats.gain_xp(roundi(about.xp * bonus.get("xp", 1.0)))
	if stats.level > level:
		_level_up()
	# A ghost can die inside a wall, where nobody could get at what it leaves.
	var at := monster.grid_position
	if not map.fits(at):
		at = player.grid_position
	if not bonus.is_empty() or randf() * 100.0 < about.gold_chance:
		var amount: float = randf_range(about.gold[0], about.gold[1]) * bonus.get("gold", 1.0) * (1.0 + stats.total("gold_find") / 100.0)
		var pile := GoldPile.new(maxi(1, roundi(amount)), at)
		objects.add_child(pile)
		gold_piles.append(pile)
		Sounds.play("gold_drop")
	var magic_find: float = stats.total("magic_find") + bonus.get("magic_find", 0.0)
	for i: int in int(bonus.get("items", 0)):
		if i == 0:
			drop_item(roller.drop_at_least(int(about.level), magic_find, bonus.first_item), at)
		else:
			drop_item(roller.drop(int(about.level), magic_find), at)
	if randf() * 100.0 < about.item_chance * bonus.get("item_chance", 1.0):
		drop_item(roller.drop(int(about.level), magic_find), at)
	for id: String in monster.always_drops:
		drop_item({ "id": id }, at)
	# Magic find does not change these chances.
	for unique: String in monster.drops:
		if randf() * 100.0 < monster.drops[unique]:
			var item := roller.roll_unique(unique, roller.level_of(unique))
			item.unidentified = true
			drop_item(item, at)


func _pick_up_gold() -> void:
	for pile: GoldPile in gold_piles.duplicate():
		if pile.grid_position.distance_to(player.grid_position) > GoldPile.PICK_UP_DISTANCE:
			continue
		var room := stats.level * int(GameData.trade.gold_per_level) - inventory.gold
		if room <= 0:
			continue
		var taken := mini(room, pile.amount)
		inventory.gold += taken
		pile.amount -= taken
		player.add_child(FloatingText.new("+%d gold" % taken, -112.0))
		if pile.amount == 0:
			gold_piles.erase(pile)
			pile.queue_free()
		inventory.changed.emit()


## Goes to another area. `arrive_at` is in tiles. Without it, the character arrives at the area's start.
func travel(to: String, arrive_at := Vector2.INF) -> void:
	$Interface/Hud.stop_talking()
	_holding = false
	_going_to = null
	_picking_up = null
	_opened = null
	player.cancel_attack()
	player.stop()
	if GameData.host_of(to) != _place_id:
		player.get_parent().remove_child(player)
		_leave()
	elif to != area_id:
		for monster: Monster in monsters:
			monster.rest()
	_enter(to, arrive_at)


## Walks over to the area a road leads to, and arrives where the road from here comes in.
func _take_road(to: String) -> void:
	var from := area_id
	travel(to)
	_arrive_by_road(from)


func _arrive_by_road(from: String) -> void:
	for exit: Dictionary in _area.get("exits", []):
		if exit.to == from:
			player.arrive(Vector2(exit.arrive[0], exit.arrive[1]))


## Back to town after dying. The area stays as it was, with what still lives in it.
func _on_return_from_death() -> void:
	death_screen.hide()
	player.revive()
	travel(_nearest_town())
	stats.life = stats.max_life()
	stats.mana = stats.max_mana()


## Puts the current area away. Outside the scene, time stands still in it.
func _leave() -> void:
	for monster: Monster in monsters:
		monster.rest()
	var place := {}
	for part: String in PLACE:
		place[part] = get(part)
	for layer: Node in [floor_layer, shadows, objects, _weather]:
		remove_child(layer)
	_places[_place_id] = place


## Shows an area, which is built when the character gets there for the first time.
func _enter(id: String, arrive_at := Vector2.INF) -> void:
	var host: String = GameData.host_of(id)
	if host != _place_id:
		_place_id = host
		area_id = id
		if _places.has(host):
			for part: String in PLACE:
				set(part, _places[host][part])
			for layer: Node in [floor_layer, shadows, objects, _weather]:
				add_child(layer)
			_places.erase(host)
		else:
			_forget_place()
			# A copy, because the name and so on change as the character walks around in it.
			_area = GameData.make_area(host).duplicate()
			_set_zone(id)
			_build(_area)
		if player.get_parent() == null:
			objects.add_child(player)
	_set_zone(id)
	if arrive_at == Vector2.INF:
		arrive_at = Vector2(_area.start[0], _area.start[1]) + Vector2(0.5, 0.5)
	player.map = map
	player.arrive(arrive_at)
	player.get_node("Light").visible = _area.has("darkness")
	player.get_node("Camera").reset_smoothing()
	_fade_weather(INF)
	_light_layer.darkness = _weather.get_meta("darkness")
	_arrive_in_zone()


## How far a town that is joined to the wild stands from where areas.json draws it.
func town_offset() -> Vector2:
	for id: String in _area.get("zones", {}):
		if _area.zones[id].town:
			var drawn: Array = GameData.areas[id].start
			return Vector2(_area.zones[id].start[0] - drawn[0], _area.zones[id].start[1] - drawn[1])
	return Vector2.ZERO


## Where the character is in a map that holds more than one area.
func _set_zone(id: String) -> void:
	area_id = id
	if _area.has("zones"):
		_area.merge(_area.zones[id], true)


## What happens on getting into an area, whether by walking or all at once.
func _arrive_in_zone() -> void:
	$Interface/AreaName.text = _area.name
	Sounds.place("camp" if _area.get("town", false) else "wild")
	flasks.in_town = _area.get("town", false)
	# A town is safe: whoever gets there is whole again, with full flasks.
	if flasks.in_town:
		flasks.refill()
		stats.life = stats.max_life()
		stats.mana = stats.max_mana()
	_show_portal_end()
	quests.count_left(area_id, monsters.size())
	# A place that was visited before may hold people whose ! is out of date.
	_mark_givers()


## Notices when the character walks from the town into the wild or back.
func _follow_zone() -> void:
	for id: String in _area.get("zones", {}):
		var zone: Dictionary = _area.zones[id]
		if zone.town:
			var inside := Rect2(zone.box[0], zone.box[1], zone.box[2] - zone.box[0], zone.box[3] - zone.box[1]).has_point(player.grid_position)
			var goal := id if inside else _other_zone(id)
			if goal != area_id:
				_set_zone(goal)
				_arrive_in_zone()


func _other_zone(than: String) -> String:
	for id: String in _area.zones:
		if id != than:
			return id
	return than


## Mist lies over the wild only, and it doesn't rain on it. `step` is how much of the change happens now.
func _fade_weather(step: float) -> void:
	if not _area.has("zones"):
		return
	for thing: Node in _weather.get_children():
		if thing is Mist or thing is Rain:
			var wanted: bool = _area.get("town", false) == (thing is Rain)
			thing.modulate.a = move_toward(thing.modulate.a, 1.0 if wanted else 0.0, step)
			thing.visible = thing.modulate.a > 0.0


## Empty layers and lists, for an area that is about to be built.
func _forget_place() -> void:
	# The scene already has the layers for the first area.
	if not _places.is_empty():
		floor_layer = Node2D.new()
		shadows = Node2D.new()
		objects = Node2D.new()
		objects.process_mode = Node.PROCESS_MODE_PAUSABLE
		objects.y_sort_enabled = true
		for layer: Node2D in [floor_layer, shadows, objects]:
			add_child(layer)
	_weather = Node2D.new()
	add_child(_weather)
	targets = []
	on_ground = []
	_npcs = []
	_scenery = []
	_stashes = []
	_waypoints = {}
	_portal_ends = {}
	monsters = []
	gold_piles = []


func _build(area: Dictionary) -> void:
	map = AreaMap.new(area)
	for y: int in map.size.y:
		for x: int in map.size.x:
			var tile: Dictionary = area.tiles[area.map[y][x]]
			var middle := AreaMap.to_screen(Vector2(x + 0.5, y + 0.5))
			if tile.has("floor"):
				_place(floor_layer, tile.floor, middle)
			if tile.has("object"):
				_place(objects, tile.object, middle)
	_add_surroundings(area)
	var zones: Dictionary = area.get("zones", { area_id: area })
	for id: String in zones:
		if zones[id].has("waypoint"):
			_add_waypoint(id, Vector2(zones[id].waypoint[0], zones[id].waypoint[1]))
	for entry: Dictionary in area.get("targets", []):
		var target := Target.new(GameData.targets[entry.id], Vector2(entry.at[0], entry.at[1]))
		map.block(target.footprint())
		objects.add_child(target)
		targets.append(target)
		var shadow := Target.make_shadow(GameData.targets[entry.id], target.grid_position)
		if shadow != null:
			shadows.add_child(shadow)
	for npc: Dictionary in area.get("npcs", []):
		if GameData.npcs[npc.id].get("sells_everything", false) and not GameData.game.get("test_keys", false):
			continue
		_add_npc(npc.id, Vector2(npc.at[0], npc.at[1]))
	for entry: Dictionary in area.get("monsters", []):
		_add_monster(entry.id, Vector2(entry.at[0], entry.at[1]), entry)
	for exit: Dictionary in area.get("exits", []):
		_name_exit(exit)


## The painted ground, the scenery with its fires, the light and the rain.
func _add_surroundings(area: Dictionary) -> void:
	if area.tiles.values().any(func(tile: Dictionary) -> bool: return tile.has("ground")):
		var ground := Ground.new()
		ground.setup(area)
		floor_layer.add_child(ground)
	for placed: Dictionary in area.get("objects", []):
		var thing: Dictionary = GameData.objects[placed.id]
		var at := Vector2(placed.at[0], placed.at[1])
		var scenery := Scenery.new()
		var sharp: bool = at.x >= area.get("sharp_from", INF) and Scenery.has_sharp(thing)
		scenery.setup(thing, at, floor_layer, shadows, sharp)
		if thing.get("stash", false):
			var chest := StashChest.new()
			chest.setup(thing, at, scenery, sharp)
			objects.add_child(chest)
			_stashes.append(chest)
		else:
			objects.add_child(scenery)
		_scenery.append(scenery)
		if thing.has("fire"):
			var fire := Fire.new()
			var burning: Dictionary = thing.fire
			if sharp:
				burning = burning.merged(thing.get("sharp_fire", {}), true)
			var beside: Array = burning.get("offset", [0.0, 0.0])
			fire.setup(burning, AreaMap.to_screen(at + Vector2(beside[0], beside[1])), 2.0)
			objects.add_child(fire)
	_weather.set_meta("darkness", Color(area.get("darkness", "#ffffff")))
	if area.get("rain", 0) > 0:
		var rain := Rain.new()
		rain.setup(int(area.rain))
		_weather.add_child(rain)
	# The wild's mist and the town's rain both belong to a joined map.
	if area.get("mist", 0) > 0:
		var mist := Mist.new()
		mist.setup(area.mist)
		_weather.add_child(mist)


func _add_waypoint(id: String, at: Vector2) -> void:
	var waypoint := Waypoint.new()
	waypoint.setup(at, GameData.objects, floor_layer, shadows, at.x >= _area.get("sharp_from", INF))
	for space: Rect2 in Waypoint.solids(at, GameData.objects):
		map.block(space)
	objects.add_child(waypoint)
	_waypoints[id] = waypoint
	if waypoints.is_found(id):
		waypoint.light_up()


func _add_npc(npc_id: String, at: Vector2) -> void:
	var data: Dictionary = GameData.npcs[npc_id]
	var npc := Npc.new()
	npc.id = npc_id
	npc.setup(data, at)
	npc.face(player.grid_position)
	if data.get("sells_everything", false):
		npc.shop = AdminShop.new(GameData.trade, GameData.items, inventory, stats, roller)
	elif data.has("stock"):
		npc.shop = Shop.new(GameData.trade, data.stock, inventory, stats)
		# New modifiers every time the game is entered, to suit the character's level.
		for id: String in data.get("magic_stock", []):
			npc.shop.display(roller.roll(id, stats.level, "magic"))
	if data.get("gambles", false):
		npc.gamble_shop = GambleShop.new(GameData.trade, GameData.items, inventory, stats, roller)
	map.block(Rect2(at, Vector2.ZERO).grow(Npc.BODY))
	objects.add_child(npc)
	npc.mark(_has_something_for_player(npc))
	_npcs.append(npc)


func _show_help() -> void:
	$Interface/Help.text = "Click or hold the left mouse button to walk. Click an enemy to attack it. %s: big map. %s: quests." % [Settings.key_name("map_overlay"), Settings.key_name("quest_journal")]
	if GameData.game.get("test_keys", false):
		$Interface/Help.text += "
Test only: %s gives a level, with Shift level %d. %s shows every item.
%s drops random items of your level, with Shift of level %d." % [
				Settings.key_name("test_level_up"), skills.subclass_level(), Settings.key_name("test_weapons"), Settings.key_name("test_drop_items"), TEST_TOP_LEVEL]


## Images stand on their tile: the bottom of the image is the tile's front corner.
func _place(parent: Node2D, image: String, middle: Vector2) -> void:
	var sprite := Sprite2D.new()
	sprite.texture = load(image)
	sprite.position = middle
	sprite.offset.y = (AreaMap.TILE.y - sprite.texture.get_height()) / 2.0
	parent.add_child(sprite)


## The person under the cursor, or null. Someone standing in front of another comes first.
func npc_under(point: Vector2) -> Npc:
	var found: Npc = null
	for npc: Npc in _npcs:
		if npc.is_under(point) and (found == null or npc.position.y > found.position.y):
			found = npc
	return found


## The stash under the cursor, or null.
func stash_under(point: Vector2) -> StashChest:
	for chest: StashChest in _stashes:
		if chest.is_under(point):
			return chest
	return null


## The waypoint or portal under the cursor, or null.
func travel_spot_under(point: Vector2) -> TravelSpot:
	for spot: TravelSpot in _portal_ends.values() + _waypoints.values():
		if spot.is_under(point):
			return spot
	return null


func _use(spot: TravelSpot) -> void:
	if spot is Waypoint:
		if waypoints.find(area_id):
			spot.light_up(true)
			Sounds.play("waypoint")
		$Interface/Hud.open_waypoints(area_id)
	elif spot is TownPortal:
		_go_through_portal()


func _on_waypoint_chosen(to: String) -> void:
	if to == area_id or not waypoints.is_found(to):
		return
	Sounds.play("portal")
	travel(to)
	if _waypoint != null:
		player.arrive(_waypoint.grid_position)


## The town a portal from this area leads to: that of the same act, or else the first area of the game.
func _nearest_town() -> String:
	for id: String in GameData.areas:
		if GameData.areas[id].get("town", false) and waypoints.act_of(id) == waypoints.act_of(area_id):
			return id
	return GameData.game.starting_area


## Opens a portal to the town beside the character. An older one closes, because there is only one at a time.
## Returns false, with a word about why, where that can't be done.
func open_portal() -> bool:
	if GameData.areas[area_id].get("town", false):
		player.add_child(FloatingText.new("You are already in town", -112.0))
		return false
	_close_portal()
	_portal = { "from": area_id, "at": TownPortal.spot_near(map, player.grid_position), "town": _nearest_town() }
	_show_portal_end()
	_portal_end.open_slowly()
	Sounds.play("portal_open")
	return true


## Puts the portal's ends into what is built, where they aren't yet.
func _show_portal_end() -> void:
	if _portal.is_empty():
		return
	for id: String in [_portal.from, _portal.town]:
		if _portal_ends.has(id) or GameData.host_of(id) != _place_id:
			continue
		var here: bool = id == _portal.from
		var end := TownPortal.new()
		end.setup(_portal.at if here else _portal_in_town(), GameData.areas[_portal.town if here else _portal.from].name)
		objects.add_child(end)
		_portal_ends[id] = end


func _portal_in_town() -> Vector2:
	var town: Dictionary = GameData.areas[_portal.town]
	if GameData.host_of(_portal.town) == _place_id and _area.has("zones"):
		town = _area.zones[_portal.town]
	elif _places.has(GameData.host_of(_portal.town)):
		var built: Dictionary = _places[GameData.host_of(_portal.town)]._area
		town = built.zones[_portal.town] if built.has("zones") else town
	var at: Array = town.get("portal", town.start)
	return Vector2(at[0], at[1])


## To town and back. Whoever comes back closes the portal behind them.
func _go_through_portal() -> void:
	Sounds.play("portal")
	if area_id == _portal.from:
		travel(_portal.town)
		player.arrive(_portal_end.grid_position)
	else:
		var back: Vector2 = _portal.at
		travel(_portal.from)
		player.arrive(back)
		_close_portal()


## Closes both ends.
func _close_portal() -> void:
	_portal = {}
	for end: TownPortal in _portal_ends.values():
		end.queue_free()
	_portal_ends.clear()
	for place: Dictionary in _places.values():
		for end: TownPortal in place._portal_ends.values():
			end.free()
		place._portal_ends.clear()


## Starts talking, or opens the stash, once the character is near enough.
func _approach() -> void:
	if _going_to is TravelSpot:
		if player.grid_position.distance_to(_going_to.grid_position) <= _going_to.use_distance():
			player.stop()
			var spot: TravelSpot = _going_to
			_going_to = null
			_use(spot)
		elif not player.is_walking():
			_going_to = null
	elif _going_to is StashChest:
		if _going_to.distance_from(player.grid_position) <= STASH_DISTANCE:
			player.stop()
			player.face(_going_to.grid_position - player.grid_position)
			_opened = _going_to
			$Interface/Hud.open_stash()
			_going_to = null
		elif not player.is_walking():
			_going_to = null
	elif player.grid_position.distance_to(_going_to.grid_position) <= TALK_DISTANCE:
		player.stop()
		player.face(_going_to.grid_position - player.grid_position)
		_going_to.face(player.grid_position)
		$Interface/Hud.talk_to(_going_to)
		_going_to = null
	elif not player.is_walking():
		_going_to = null


## Lays the item on the cursor on the ground by the character, where it can be picked up again.
func drop_held() -> void:
	if inventory.held.is_empty() or player.is_dead():
		return
	var item := inventory.held
	item.erase("charges") # Only worn flasks have them.
	inventory.take_held(0)
	drop_item(item, player.grid_position)


## Puts an item on the ground near a point, where the character can walk to.
func drop_item(item: Dictionary, near: Vector2) -> void:
	var at := near
	for i: int in 30:
		var spot := near + Vector2.from_angle(randf() * TAU) * randf_range(0.7, 1.3 + i * 0.05)
		if map.can_walk_straight(near, spot):
			at = spot
			if on_ground.all(func(other: GroundItem) -> bool: return other.grid_position.distance_to(spot) > 0.55):
				break
	var dropped := GroundItem.new(item, at, inventory.title(item), inventory.color(item), load(inventory.data(item).icon))
	objects.add_child(dropped)
	on_ground.append(dropped)
	if inventory.data(item).type in ["gem", "axiom"]:
		Sounds.play("drop_gem")
	else:
		Sounds.play("drop_rare" if item.get("rarity") in ["rare", "unique"] else "drop")
	if on_ground.size() > MOST_ON_GROUND:
		_remove_from_ground(on_ground[0])
	GroundItem.spread_names(on_ground)


## A scroll or book that does something in the world was right-clicked.
func _on_use_asked(use: String, item: Dictionary) -> void:
	if use == "town_portal":
		if open_portal():
			inventory.use_up(item)
	elif use == "reset_skills":
		if skills.spent_points() == 0:
			player.add_child(FloatingText.new("No skill points to take back", -112.0))
			return
		$Interface/Hud.question.ask("Take back all %d spent skill points? This uses up the scroll." % skills.spent_points(), func() -> void:
			if skills.reset():
				inventory.use_up(item))


## The key for it uses a scroll, or else the book.
func _use_portal_scroll() -> void:
	var item := inventory.find_usable("town_portal")
	if item.is_empty():
		player.add_child(FloatingText.new("No scroll of town portal", -112.0))
	else:
		_on_use_asked("town_portal", item)


func _remove_from_ground(dropped: GroundItem) -> void:
	on_ground.erase(dropped)
	if _picking_up == dropped:
		_picking_up = null
	dropped.queue_free()
	GroundItem.spread_names(on_ground)


## The item on the ground at a point, or null. The nearest name in front comes first.
func ground_item_under(point: Vector2) -> GroundItem:
	var found: GroundItem = null
	for dropped: GroundItem in on_ground:
		if dropped.is_under(point) and (found == null or dropped.name_rect().has_point(point) and not found.name_rect().has_point(point)):
			found = dropped
	return found


## Picks the item up once the character is near enough. It stays there when the bag is full.
func _reach_for_item() -> void:
	if player.grid_position.distance_to(_picking_up.grid_position) <= PICK_UP_DISTANCE:
		player.stop()
		if inventory.add(_picking_up.item, 0):
			_remove_from_ground(_picking_up)
			Sounds.play("pickup")
		else:
			player.add_child(FloatingText.new("No room in the bag", -112.0))
		_picking_up = null
	elif not player.is_walking():
		_picking_up = null


func _process(delta: float) -> void:
	# This script also runs while the game is paused, for the menu and the controls.
	var paused := get_tree().paused
	if not paused:
		flasks.advance(delta)
	for scenery: Scenery in _scenery:
		scenery.uncover(player.position, delta)
	var mouse := get_global_mouse_position()
	var in_world := get_viewport().gui_get_hovered_control() == null
	var pointed := npc_under(mouse) if in_world else null
	for npc: Npc in _npcs:
		npc.highlight(npc == pointed)
	var pointed_item := ground_item_under(mouse) if in_world and pointed == null else null
	for dropped: GroundItem in on_ground:
		dropped.highlight(dropped == pointed_item)
	var pointed_stash := stash_under(mouse) if in_world and pointed == null and pointed_item == null else null
	for chest: StashChest in _stashes:
		chest.highlight(chest == pointed_stash)
	var pointed_target := target_under(mouse) if in_world and pointed == null and pointed_item == null and pointed_stash == null else null
	for target: Target in targets:
		target.highlight(target == pointed_target)
	var pointed_spot := travel_spot_under(mouse) if in_world and pointed == null and pointed_item == null and pointed_stash == null and pointed_target == null else null
	for spot: TravelSpot in _portal_ends.values() + _waypoints.values():
		if spot != null:
			spot.highlight(spot == pointed_spot)
	var watched := pointed_target as Monster if pointed_target is Monster else player.attacked_monster()
	target_bar.show_monster(watched)
	if player.is_dead() or paused:
		return
	_advance_heartbeat(delta)
	if not player.is_dead():
		stats.regenerate(delta)
	var resting := stats.death_save_left > 0.0
	stats.advance_death_save(delta)
	stats.advance_temper(delta)
	if resting and stats.death_save_left == 0.0:
		Characters.save_progress(Characters.current.id, stats.to_save())
	_follow_zone()
	_fade_weather(delta)
	_pick_up_gold()
	for exit: Dictionary in _area.get("exits", []):
		if _box_of(exit).has_point(player.grid_position):
			_take_road(exit.to)
			return
	if _going_to != null:
		_approach()
	if _picking_up != null:
		_reach_for_item()
	if not _holding:
		return
	if _attack_on_the_way(pointed_target):
		return
	_held_for += delta
	if _held_for >= CLICK_SECONDS or not player.is_far_from_done():
		player.follow(get_global_mouse_position(), delta)


## Running with the button held, the cursor comes onto a monster: the character stops and attacks it at
## once. The camera moves with the character, so the monster slides out from under a cursor that is held
## still. It is still attacked, until it dies or the cursor is moved away. Returns whether it is.
func _attack_on_the_way(target: Target) -> bool:
	var cursor := get_viewport().get_mouse_position()
	if target is Monster:
		_foe = target
		_foe_cursor = cursor
	elif cursor.distance_to(_foe_cursor) > CURSOR_LEFT:
		_foe = null
	var what := binds.at("left")
	if not is_instance_valid(_foe) or _foe.is_dead() or not _is_attack(what) or _out_of_bounds(_foe) \
			or inventory.needs_ammunition() or (_skill_of(what) != "" and not _has_melee_weapon()):
		return false
	if player.attacked_monster() != _foe:
		player.stop()
		use_skill_on(_foe, _skill_of(what))
		_holding = true
	return true


## The attackable thing at a point, or null. Of things behind each other, the front one.
func target_under(point: Vector2) -> Target:
	var found: Target = null
	for target: Target in targets:
		if target.is_under(point) and (found == null or target.position.y > found.position.y):
			found = target
	return found


## Walks up to what is at a point and attacks it, with a skill if one is given.
## Returns false, and does nothing, when nothing is there.
func _attack_at(point: Vector2, skill := "") -> bool:
	var target := target_under(point)
	return target != null and use_skill_on(target, skill)


## The same for something the character already knows of. "" is a normal attack.
func use_skill_on(target: Target, skill: String) -> bool:
	if player.is_dead() or _out_of_bounds(target):
		return false
	if inventory.needs_ammunition():
		var missing: String = "arrows" if inventory.held_weapon().projectile == "arrow" else "bolts"
		player.add_child(FloatingText.new("No %s: wear a quiver" % missing, -112.0))
		return false
	# A skill that can't be used with what is in hand doesn't stop the attack.
	if skill != "" and not _has_melee_weapon():
		player.add_child(FloatingText.new("Needs a melee weapon", -112.0))
		skill = ""
	_holding = false
	_going_to = null
	_picking_up = null
	player.attack(target, skill)
	return true


## As in Diablo 2, there is no fighting from town: nothing done there reaches a monster.
func _out_of_bounds(target: Target) -> bool:
	return target is Monster and flasks.in_town


## Bare hands count too, but nothing that shoots or is thrown.
func _has_melee_weapon() -> bool:
	return not inventory.held_weapon().has("projectile") and not inventory.held_weapon(true).has("projectile")


## Whether something can be done with what is bound to a button: the attack, or a skill that already works.
func _is_attack(what: String) -> bool:
	return what == SkillBinds.ATTACK or skills.skills.get(what, {}).has("strike")


static func _skill_of(what: String) -> String:
	return "" if what == SkillBinds.ATTACK else what


## The numbers of a skill at its present level.
func strike_numbers(skill: String) -> Dictionary:
	return SkillNumbers.strike(skills.skills[skill].strike, maxi(1, skills.level_of(skill)), stats)


func _advance_heartbeat(delta: float) -> void:
	for i: int in heartbeat.advance(delta):
		_pulse()


## Everything in the circle is hurt by a part of the weapon's damage. A pulse can't miss, but doesn't go through walls.
func _pulse() -> void:
	var numbers := heartbeat.numbers
	var at := player.grid_position
	shadows.add_child(FrostPulse.new(at, numbers.radius))
	# Those that die leave the list.
	for target: Target in targets.duplicate():
		if _out_of_bounds(target) or target.is_dead() or target.distance_from(at) > numbers.radius or not map.can_hit_across(at, target.grid_position):
			continue
		var critical := stats.roll_critical(heartbeat.left_hand)
		var damages := SkillNumbers.converted(stats.roll_damages(critical, heartbeat.left_hand), numbers.convert)
		var damage := CharacterStats.round_by_chance(target.damage_from(damages) * numbers.damage / 100.0)
		target.take_hit(maxi(1, damage), at, critical)
		_maybe_chill(target, numbers.chill)


func _maybe_chill(target: Target, chill: Dictionary) -> void:
	if target is Monster and randf() * 100.0 < chill.chance:
		target.chill(chill.slow, chill.seconds)


## The same for the cursor, unless it is on a window.
func attack_under_cursor(skill := "") -> bool:
	return get_viewport().gui_get_hovered_control() == null and _attack_at(get_global_mouse_position(), skill)


## Call this when the button or key that attacks goes up.
func release_attack() -> void:
	player.release_attack()


func _on_player_struck(target: Target) -> void:
	var left := player.left_swing
	var weapon := inventory.held_weapon(left)
	# The quiver may have been taken off during the swing.
	if inventory.needs_ammunition():
		return
	# The weapon may have been changed during the swing.
	var strike := strike_numbers(player.swing_skill) if player.swing_skill != "" and _has_melee_weapon() else {}
	Sounds.play("swing")
	var hit := _roll_hit(target, left, strike)
	if weapon.has("projectile"):
		_shoot(weapon, target, hit, left)
	else:
		target.take_hit(hit.damage, player.grid_position, hit.critical)
		if hit.damage > 0 and not strike.is_empty():
			_maybe_chill(target, strike.chill)


## Rolls one attack on a target: its "damage", 0 for a miss, and whether it is "critical".
func _roll_hit(target: Target, left: bool, strike: Dictionary) -> Dictionary:
	# Without damage it shows as a miss.
	if _out_of_bounds(target):
		return { "damage": 0, "critical": false }
	if target is Monster and randf() * 100.0 >= Defence.chance_to_hit(stats.accuracy(strike.get("attack_rating", 0)),
			target.about.evasion, stats.level, int(target.about.level)):
		return { "damage": 0, "critical": false }
	var critical := stats.roll_critical(left)
	var damages := stats.roll_damages(critical, left)
	if not strike.is_empty():
		damages = SkillNumbers.converted(damages, strike.convert)
		heartbeat.start(strike, left)
	var damage := CharacterStats.round_by_chance(target.damage_from(damages))
	stats.gain_on_hit()
	if target is Monster:
		damage += stats.current_life_damage(target.life)
		stats.steal_life(mini(damage, target.life))
		if stats.no_healing_seconds() > 0:
			target.stop_healing(stats.no_healing_seconds())
	return { "damage": damage, "critical": critical }


## Sends off what the weapon shoots or throws. A quiver can make arrows and bolts many, or go on after a hit.
func _shoot(weapon: Dictionary, target: Target, hit: Dictionary, left: bool) -> void:
	var from := player.grid_position
	if not weapon.projectile in Inventory.AMMUNITION:
		objects.add_child(Projectile.new(weapon, from, target, hit.damage, hit.critical))
		return
	var faster: float = 1.0 + stats.worn.get("projectile_speed", 0) / 100.0
	var shot := weapon.merged({ "projectile_speed": weapon.projectile_speed * faster }, true)
	var others := func() -> Array[Target]: return targets
	var strike_other := func(other: Target, origin: Vector2) -> void:
		var rolled := _roll_hit(other, left, {})
		other.take_hit(rolled.damage, origin, rolled.critical)
	var first := Projectile.new(shot, from, target, hit.damage, hit.critical)
	first.goes_on(stats.worn, others, strike_other, map)
	objects.add_child(first)
	# The extra ones fan out to both sides of the first.
	var aim := (target.grid_position - from).normalized()
	for i: int in mini(int(stats.worn.get("extra_projectiles", 0)), MOST_EXTRA_PROJECTILES):
		var turned := deg_to_rad(FAN_DEGREES) * (i / 2 + 1) * (1.0 if i % 2 == 0 else -1.0)
		var more := Projectile.new(shot, from, null, 0)
		more.goes_on(stats.worn, others, strike_other, map)
		more.fly(aim.rotated(turned), float(weapon.reach) + 1.0)
		objects.add_child(more)


## The scroll wheel zooms the camera. Wheel over a window is for that window.
func _zoom_input(event: InputEvent) -> void:
	if not (event is InputEventMouseButton and event.pressed):
		return
	var steps: int = { MOUSE_BUTTON_WHEEL_UP: 1, MOUSE_BUTTON_WHEEL_DOWN: -1 }.get(event.button_index, 0)
	if steps == 0 or get_viewport().gui_get_hovered_control() != null:
		return
	zoom_by(steps)
	get_viewport().set_input_as_handled()


## One step in with 1, out with -1.
func zoom_by(steps: int) -> void:
	var camera: Camera2D = player.get_node("Camera")
	camera.zoom = Vector2.ONE * clampf(camera.zoom.x * pow(ZOOM_STEP, steps), ZOOM_OUT_LIMIT, ZOOM_IN_LIMIT)


func _unhandled_input(event: InputEvent) -> void:
	# With the Esc menu open, only the key that closes it does something in the game.
	if pause_menu.visible and not event.is_action_pressed("ui_cancel"):
		return
	_zoom_input(event)
	if player.is_dead():
		return
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		# A click outside the windows with an item on the cursor drops it, and does nothing else.
		if event.pressed and not inventory.held.is_empty():
			_holding = false
			drop_held()
			get_viewport().set_input_as_handled()
			return
		if not event.pressed:
			release_attack()
		_holding = event.pressed
		_foe = null
		if event.pressed:
			$Interface/Hud.stop_talking()
			var point: Vector2 = make_input_local(event).position
			_going_to = npc_under(point)
			if _going_to == null and ground_item_under(point) == null:
				_going_to = stash_under(point)
				if _going_to == null and target_under(point) == null:
					_going_to = travel_spot_under(point)
			if _going_to != null:
				_holding = false
				_picking_up = null
				player.cancel_attack()
				player.walk_to(_going_to.spot_beside(map, player.grid_position) if _going_to is StashChest else _going_to.grid_position)
				return
			_picking_up = ground_item_under(point)
			if _picking_up != null:
				_holding = false
				player.cancel_attack()
				player.walk_to(_picking_up.grid_position)
				return
			if _is_attack(binds.at("left")) and _attack_at(point, _skill_of(binds.at("left"))):
				_holding = false
				return
			_held_for = 0.0
			player.go_to(point)
	elif event.is_action_pressed("test_level_up") and GameData.game.get("test_keys", false):
		stats.add_xp(stats.xp_to_next_level())
		while event is InputEventWithModifiers and event.shift_pressed and stats.level < skills.subclass_level():
			stats.add_xp(stats.xp_to_next_level())
	elif event.is_action_pressed("town_portal"):
		_use_portal_scroll()
	elif event.is_action_pressed("test_drop_items") and GameData.game.get("test_keys", false):
		var level := TEST_TOP_LEVEL if event is InputEventWithModifiers and event.shift_pressed else stats.level
		for i: int in TEST_DROPS:
			drop_item(roller.drop(level, stats.total("magic_find")), player.grid_position)
		drop_item({ "id": "identification_scroll", "count": TEST_DROPS }, player.grid_position)
		# What it takes to try the manifestations, and a gem.
		for item: Dictionary in [{ "id": "short_sword", "sockets": 2 }, { "id": "peasant_tunic", "sockets": 2 }, { "id": "vitae_axiom" },
				{ "id": "mortis_axiom" }, { "id": "ordo_axiom" }, { "id": "vinculum_axiom" }, { "id": "rough_ruby" }]:
			drop_item(item, player.grid_position)
	elif event.is_action_pressed("ui_cancel"):
		_set_menu_open(not pause_menu.visible)


func _on_slot_used(_slot: String, what: String) -> void:
	if _is_attack(what) and not attack_under_cursor(_skill_of(what)) and get_viewport().gui_get_hovered_control() == null:
		strike_towards(get_global_mouse_position(), _skill_of(what))


## For an attack button pressed with nothing under the cursor. As in Diablo 2 it stops the running at once:
## the character strikes what is in reach, the one nearest the cursor, or else swings towards the cursor.
func strike_towards(point: Vector2, skill := "") -> void:
	var pointed := target_under(point)
	# What could be attacked there was, or the player was told why not.
	if player.is_dead() or (pointed != null and not _out_of_bounds(pointed)):
		return
	var at := AreaMap.to_grid(point)
	var near: Monster = null
	for monster: Monster in monsters:
		if not _out_of_bounds(monster) and monster.distance_from(player.grid_position) <= player.reach \
				and map.can_hit_across(player.grid_position, monster.grid_position) \
				and (near == null or monster.grid_position.distance_to(at) < near.grid_position.distance_to(at)):
			near = monster
	if near != null and use_skill_on(near, skill):
		player.release_attack()
		return
	_holding = false
	_going_to = null
	_picking_up = null
	Sounds.play("swing")
	player.swing_at_nothing(at - player.grid_position, skill if _has_melee_weapon() else "")


func _on_slot_released(_slot: String, what: String) -> void:
	if _is_attack(what):
		release_attack()


func _on_stash_window_changed() -> void:
	if _opened != null:
		_opened.set_open($Interface/Hud.stash_window.visible)


## Counts everything that is worn, and what the working flasks add.
func _wear() -> void:
	var sum := inventory.worn_sum()
	var more := flasks.adds()
	for id: String in more:
		sum[id] = sum.get(id, 0) + more[id]
	stats.wear(sum, inventory.worn_weapon(), inventory.worn_weapon(true))
	_on_stats_changed()


func _on_inventory_changed() -> void:
	# Coins are heard whenever the gold carried changes, whether picked up, paid or earned.
	if inventory.gold != _gold_heard and not player.is_dead():
		Sounds.play("gold")
	_gold_heard = inventory.gold
	flasks.check_worn()
	_wear()
	Characters.save_inventory(Characters.current.id, inventory.to_save())


func _on_progressed() -> void:
	# A new level can put a charm to work.
	_wear()
	_mark_givers()
	Characters.save_progress(Characters.current.id, stats.to_save())


func _on_stats_changed() -> void:
	player.speed = GameData.game.walk_speed * stats.move_multiplier()
	player.attacks_per_second = stats.attacks_per_second()
	player.wear(inventory.worn_look())
	player.hold_weapon(inventory.held_weapon(), inventory.held_weapon(true))
	player.glow(inventory.held_effect(), inventory.held_effect(true))


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE:
		# The areas that were put away aren't in the scene, so nothing else frees them.
		for place: Dictionary in _places.values():
			for layer: Node in [place.floor_layer, place.shadows, place.objects, place._weather]:
				layer.free()
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		_holding = false
		if player != null:
			release_attack()


func _set_menu_open(open: bool) -> void:
	_holding = false
	release_attack()
	get_tree().paused = open and menu_pauses
	pause_menu.visible = open
	if open:
		$Interface/PauseMenu/Center/Box/Resume.grab_focus()


func _on_resume_pressed() -> void:
	_set_menu_open(false)


func _on_keybinds_pressed() -> void:
	$Interface/PauseMenu/Center.hide()
	$Interface/PauseMenu/KeybindsMenu.open()


func _on_audio_pressed() -> void:
	$Interface/PauseMenu/Center.hide()
	$Interface/PauseMenu/AudioMenu.open()


func _on_interface_pressed() -> void:
	$Interface/PauseMenu/Center.hide()
	$Interface/PauseMenu/InterfaceMenu.open()


func _on_submenu_closed() -> void:
	$Interface/PauseMenu/Center.show()
	$Interface/PauseMenu/Center/Box/Resume.grab_focus()


## Writes down all of the character. Most of it is saved as it changes, but not the charges that flasks gain.
func _save_all() -> void:
	var id: String = Characters.current.id
	Characters.save_inventory(id, inventory.to_save())
	Characters.save_progress(id, stats.to_save())
	Characters.save_skills(id, skills.to_save())
	Characters.save_binds(id, binds.to_save())
	Characters.save_waypoints(id, waypoints.to_save())
	Characters.save_quests(id, quests.to_save())


func _on_leave_pressed() -> void:
	_save_all()
	get_tree().paused = false
	get_tree().change_scene_to_file("res://scenes/character_select.tscn")
