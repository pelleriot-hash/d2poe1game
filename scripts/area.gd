extends Node2D
## Builds the current area from data/areas.json and handles the controls.

## A press shorter than this is a click on one spot. Longer, and the character follows the cursor.
const CLICK_SECONDS := 0.12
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
const RESULTS: Dictionary[int, String] = { Defence.EVADED: "Evaded", Defence.DODGED: "Dodged", Defence.BLOCKED: "Blocked" }
## How near a monster has to be to hear another one wake up, in tiles.
const HEARING := 4.0

var map: AreaMap
var stats: CharacterStats
var inventory: Inventory
var targets: Array[Target] = []
var skills: SkillTree
var flasks: Flasks
var binds: SkillBinds
## Other players would not wait, so a multiplayer game has to turn this off.
var menu_pauses := true
var _holding := false
var _held_for := 0.0
var _npcs: Array[Npc] = []
var _scenery: Array[Scenery] = []
var _stashes: Array[StashChest] = []
## The person or the stash the character is walking to.
var _going_to: Node2D
## The stash that was opened last.
var _opened: StashChest
var on_ground: Array[GroundItem] = []
var roller := ItemRoller.new(GameData.items, GameData.modifiers, GameData.uniques)
## The item the character is walking to, to pick it up.
var _picking_up: GroundItem
## The living monsters. They are in `targets` too.
var monsters: Array[Monster] = []
var gold_piles: Array[GoldPile] = []
var defence: Defence
var target_bar := TargetBar.new()
var death_screen := DeathScreen.new()
## The area in use: from areas.json, or freshly made for a random one.
var _area: Dictionary
var _is_leaving := false

@onready var floor_layer: Node2D = $Floor
## Shadows and things lying flat: above the ground, but under everything that stands.
@onready var shadows: Node2D = $Shadows
@onready var objects: Node2D = $Objects
@onready var player: Player = $Objects/Player
@onready var pause_menu: Control = $Interface/PauseMenu


func _ready() -> void:
	var area := GameData.make_area(Characters.current.get("area", GameData.game.starting_area))
	_area = area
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
	for entry: Dictionary in area.get("targets", []):
		var target := Target.new(GameData.targets[entry.id], Vector2(entry.at[0], entry.at[1]))
		map.block(target.footprint())
		objects.add_child(target)
		targets.append(target)
		var shadow := Target.make_shadow(GameData.targets[entry.id], target.grid_position)
		if shadow != null:
			$Shadows.add_child(shadow)
	var start := Vector2(area.start[0], area.start[1]) + Vector2(0.5, 0.5)
	for exit: Dictionary in area.get("exits", []):
		if exit.to == Characters.current.get("came_from"):
			start = Vector2(exit.arrive[0], exit.arrive[1])
		_name_exit(exit)
	var character := Characters.current
	player.setup(map, start, GameData.classes[character.class], GameData.game)
	player.struck.connect(_on_player_struck)
	$Objects/Player/Camera.zoom = Vector2.ONE * GameData.game.camera_zoom
	$Interface/AreaName.text = area.name
	$Interface/CharacterName.text = "%s, %s" % [character.name, GameData.classes[character.class].name]
	stats = CharacterStats.new(GameData.classes[character.class], GameData.stats)
	inventory = Inventory.new(GameData.inventory, GameData.items, ItemModifiers.new(GameData.modifiers, GameData.uniques))
	inventory.gold = int(GameData.trade.starting_gold)
	inventory.stats = stats
	var saved := Characters.load_inventory(character.id)
	if saved.is_empty():
		inventory.start_with(GameData.classes[character.class])
	else:
		inventory.restore(saved)
	flasks = Flasks.new(GameData.flasks, inventory, stats, area.get("town", false))
	flasks.changed.connect(_wear)
	inventory.changed.connect(_on_inventory_changed)
	stats.wear(inventory.worn_sum(), inventory.worn_weapon(), inventory.worn_weapon(true))
	stats.restore(Characters.load_progress(character.id))
	stats.progressed.connect(_on_progressed)
	_on_stats_changed()
	$Interface/Hud/InventoryWindow/View.use_asked.connect(_on_use_asked)
	$Interface/Hud.setup(character.name, GameData.classes[character.class].name, stats, inventory)
	$Interface/Hud/Bar/FlaskBar.setup(flasks, inventory)
	$Interface/Hud.setup_stash(inventory, int(GameData.trade.gold_per_level))
	$Interface/Hud.stash_window.visibility_changed.connect(_on_stash_window_changed)
	if GameData.game.get("test_keys", false):
		$Interface/Hud.setup_test_weapons(GameData.weapons.types)
	skills = SkillTree.new(GameData.skills, character.class, stats)
	skills.restore(Characters.load_skills(character.id))
	skills.changed.connect(func() -> void: Characters.save_skills(Characters.current.id, skills.to_save()))
	binds = SkillBinds.new(skills)
	binds.restore(Characters.load_binds(character.id))
	binds.changed.connect(func() -> void: Characters.save_binds(Characters.current.id, binds.to_save()))
	$Interface/Hud.setup_skills(skills, binds)
	$Interface/Hud.skill_bar.used.connect(_on_slot_used)
	$Interface/Hud.skill_bar.released.connect(_on_slot_released)
	# These two windows reach down to where the help text is.
	var windows: Array[Control] = [$Interface/Hud/InventoryWindow, $Interface/Hud/SkillWindow]
	for window: Control in windows:
		window.visibility_changed.connect(func() -> void: $Interface/Help.visible = not (windows[0].visible or windows[1].visible))
	for npc: Dictionary in area.get("npcs", []):
		if GameData.npcs[npc.id].get("sells_everything", false) and not GameData.game.get("test_keys", false):
			continue
		_add_npc(GameData.npcs[npc.id], Vector2(npc.at[0], npc.at[1]))
	if GameData.game.get("test_keys", false):
		$Interface/Help.offset_top -= 54.0
	Settings.keys_changed.connect(_show_help)
	_show_help()
	pause_menu.hide()
	defence = Defence.new(stats)
	for entry: Dictionary in area.get("monsters", []):
		_add_monster(entry.id, Vector2(entry.at[0], entry.at[1]))
	$Interface/Hud.add_child(target_bar)
	death_screen.left.connect(travel.bind(String(GameData.game.starting_area), false))
	$Interface.add_child(death_screen)
	$Interface/Hud.setup_map(self)
	var menu_box: Control = $Interface/PauseMenu/Center/Box
	var opacity := MapOpacityRow.new()
	menu_box.add_child(opacity)
	menu_box.move_child(opacity, $Interface/PauseMenu/Center/Box/Leave.get_index())


func _add_monster(id: String, at: Vector2) -> void:
	var monster := Monster.new(GameData.monsters[id], at)
	monster.setup(map, player, monsters)
	monster.struck.connect(_on_monster_struck)
	monster.died.connect(_on_monster_died)
	monster.woke.connect(_on_monster_woke)
	objects.add_child(monster)
	monsters.append(monster)
	targets.append(monster)


## Writes where an exit leads.
func _name_exit(exit: Dictionary) -> void:
	var label := Label.new()
	label.text = GameData.areas[exit.to].name
	label.z_index = 5
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_font_size_override("font_size", 20)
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


## Goes to another area. A random one is made anew each time, and everything left on the ground is gone.
func travel(to: String, by_road := true) -> void:
	if _is_leaving:
		return
	_is_leaving = true
	$Interface/Hud.stop_talking()
	Characters.current.came_from = Characters.current.get("area", GameData.game.starting_area) if by_road else ""
	Characters.current.area = to
	get_tree().change_scene_to_file.call_deferred("res://scenes/area.tscn")


## Monsters nearby come along when one of them notices the player.
func _on_monster_woke(monster: Monster) -> void:
	for other: Monster in monsters:
		if other.state == Monster.WAITING and other.grid_position.distance_to(monster.grid_position) < HEARING:
			other.wake()


func _on_monster_struck(monster: Monster) -> void:
	if player.is_dead():
		return
	var result := defence.receive_attack(monster.about.accuracy, Time.get_ticks_msec() / 1000.0)
	if result == Defence.HIT:
		hurt_player(monster.roll_damage(), monster.about.damage_kind)
	else:
		player.add_child(FloatingText.new(RESULTS[result], -112.0))


## `kind` is physical, fire, cold, lightning or magic.
func hurt_player(damage: float, kind: String) -> void:
	if player.is_dead():
		return
	var lost := defence.damage_taken({ kind: damage })
	var number := DamageNumber.new(lost, -112.0)
	if lost > 0:
		number.add_theme_color_override("font_color", Color("9fc4e0") if kind == "cold" else Color("d8452e"))
	else:
		number.text = "0"
	player.add_child(number)
	stats.life = maxi(0, stats.life - lost)
	if stats.life == 0:
		_die()


## The cost is paid at once, so leaving the game doesn't avoid it. See "death" in stats.json.
func _die() -> void:
	player.die()
	flasks.stop()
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
	flasks.gain_from_kill("normal")
	# What lies on the ground is under everyone's feet.
	monster.reparent.call_deferred(shadows)
	var about := monster.about
	var level := stats.level
	stats.gain_xp(int(about.xp))
	if stats.level > level:
		stats.life = stats.max_life()
		stats.mana = stats.max_mana()
		player.add_child(FloatingText.new("Level %d" % stats.level, -128.0))
	# A ghost can die inside a wall, where nobody could get at what it leaves.
	var at := monster.grid_position
	if not map.fits(at):
		at = player.grid_position
	if randf() * 100.0 < about.gold_chance:
		var amount := randf_range(about.gold[0], about.gold[1]) * (1.0 + stats.total("gold_find") / 100.0)
		var pile := GoldPile.new(maxi(1, roundi(amount)), at)
		objects.add_child(pile)
		gold_piles.append(pile)
	if randf() * 100.0 < about.item_chance:
		drop_item(roller.drop(int(about.level), stats.total("magic_find")), at)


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
		scenery.setup(thing, at, floor_layer, shadows)
		if thing.get("stash", false):
			var chest := StashChest.new()
			chest.setup(thing, at, scenery)
			objects.add_child(chest)
			_stashes.append(chest)
		else:
			objects.add_child(scenery)
		_scenery.append(scenery)
		if thing.has("fire"):
			var fire := Fire.new()
			fire.setup(thing.fire, AreaMap.to_screen(at), 2.0)
			objects.add_child(fire)
	if area.has("darkness"):
		var darkness := CanvasModulate.new()
		darkness.color = Color(area.darkness)
		add_child(darkness)
		$Objects/Player/Light.show()
	if area.get("rain", 0) > 0:
		var rain := Rain.new()
		rain.setup(int(area.rain))
		add_child(rain)
	if area.get("mist", 0) > 0:
		var mist := Mist.new()
		mist.setup(area.mist)
		add_child(mist)


func _add_npc(data: Dictionary, at: Vector2) -> void:
	var npc := Npc.new()
	npc.setup(data, at)
	npc.face(player.grid_position)
	if data.get("sells_everything", false):
		npc.shop = AdminShop.new(GameData.trade, GameData.items, inventory, stats, roller)
	elif data.has("stock"):
		npc.shop = Shop.new(GameData.trade, data.stock, inventory, stats)
	map.block(Rect2(at, Vector2.ZERO).grow(Npc.BODY))
	objects.add_child(npc)
	_npcs.append(npc)


func _show_help() -> void:
	$Interface/Help.text = "Click or hold the left mouse button to walk. Click an enemy to attack it. %s: big map." % Settings.key_name("map_overlay")
	if GameData.game.get("test_keys", false):
		$Interface/Help.text += "\nTest only: %s gives you a level. %s shows every weapon. %s takes half of your life and mana.\n%s drops random items of your level, with Shift of level %d." % [
				Settings.key_name("test_level_up"), Settings.key_name("test_weapons"), Settings.key_name("test_hurt"), Settings.key_name("test_drop_items"), TEST_TOP_LEVEL]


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


## Starts talking, or opens the stash, once the character is near enough.
func _approach() -> void:
	if _going_to is StashChest:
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
	if on_ground.size() > MOST_ON_GROUND:
		_remove_from_ground(on_ground[0])
	GroundItem.spread_names(on_ground)


## A scroll or book that does something in the world was right-clicked.
func _on_use_asked(use: String, item: Dictionary) -> void:
	if use == "town_portal":
		player.add_child(FloatingText.new("Portals don't work yet", -112.0))
	elif use == "reset_skills":
		if skills.spent_points() == 0:
			player.add_child(FloatingText.new("No skill points to take back", -112.0))
			return
		$Interface/Hud.question.ask("Take back all %d spent skill points? This uses up the scroll." % skills.spent_points(), func() -> void:
			if skills.reset(false):
				inventory.use_up(item))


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
		else:
			player.add_child(FloatingText.new("No room in the bag", -112.0))
		_picking_up = null
	elif not player.is_walking():
		_picking_up = null


func _process(delta: float) -> void:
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
	var watched := pointed_target as Monster if pointed_target is Monster else player.attacked_monster()
	target_bar.show_monster(watched)
	if player.is_dead():
		return
	_pick_up_gold()
	for exit: Dictionary in _area.get("exits", []):
		if _box_of(exit).has_point(player.grid_position):
			travel(exit.to)
			return
	if _going_to != null:
		_approach()
	if _picking_up != null:
		_reach_for_item()
	if not _holding:
		return
	_held_for += delta
	if _held_for >= CLICK_SECONDS or not player.is_far_from_done():
		player.follow(get_global_mouse_position(), delta)


## The attackable thing at a point, or null. Of things behind each other, the front one.
func target_under(point: Vector2) -> Target:
	var found: Target = null
	for target: Target in targets:
		if target.is_under(point) and (found == null or target.position.y > found.position.y):
			found = target
	return found


## Walks up to what is at a point and attacks it. Returns false, and does nothing, when nothing is there.
func _attack_at(point: Vector2) -> bool:
	var target := target_under(point)
	if target == null or player.is_dead():
		return false
	_holding = false
	_going_to = null
	_picking_up = null
	player.attack(target)
	return true


## The same for the cursor, unless it is on a window.
func attack_under_cursor() -> bool:
	return get_viewport().gui_get_hovered_control() == null and _attack_at(get_global_mouse_position())


## Call this when the button or key that attacks goes up.
func release_attack() -> void:
	player.release_attack()


func _on_player_struck(target: Target) -> void:
	var left := player.left_swing
	var weapon := inventory.held_weapon(left)
	var critical := false
	var damage := 0
	# Without damage it shows as a miss.
	if not target is Monster or randf() * 100.0 < Defence.chance_to_hit(stats.accuracy(), target.about.evasion):
		critical = stats.roll_critical(left)
		damage = stats.roll_damage(critical, left)
		stats.gain_on_hit()
	if weapon.has("projectile"):
		objects.add_child(Projectile.new(weapon, player.grid_position, target, damage, critical))
	else:
		target.take_hit(damage, player.grid_position, critical)


func _unhandled_input(event: InputEvent) -> void:
	if player.is_dead():
		return
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if not event.pressed:
			release_attack()
		_holding = event.pressed
		if event.pressed:
			$Interface/Hud.stop_talking()
			var point: Vector2 = make_input_local(event).position
			_going_to = npc_under(point)
			if _going_to == null and ground_item_under(point) == null:
				_going_to = stash_under(point)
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
			if binds.at("left") == SkillBinds.ATTACK and _attack_at(point):
				_holding = false
				return
			_held_for = 0.0
			player.go_to(point)
	elif event.is_action_pressed("test_level_up") and GameData.game.get("test_keys", false):
		stats.add_xp(stats.xp_to_next_level())
	elif event.is_action_pressed("test_drop_items") and GameData.game.get("test_keys", false):
		var level := TEST_TOP_LEVEL if event is InputEventWithModifiers and event.shift_pressed else stats.level
		for i: int in TEST_DROPS:
			drop_item(roller.drop(level, stats.total("magic_find")), player.grid_position)
		drop_item({ "id": "identification_scroll", "count": TEST_DROPS }, player.grid_position)
	elif event.is_action_pressed("test_hurt") and GameData.game.get("test_keys", false):
		stats.life = maxi(1, stats.life / 2)
		stats.mana /= 2
	elif event.is_action_pressed("ui_cancel"):
		_set_menu_open(not pause_menu.visible)


func _on_slot_used(_slot: String, what: String) -> void:
	if what == SkillBinds.ATTACK:
		attack_under_cursor()


func _on_slot_released(_slot: String, what: String) -> void:
	if what == SkillBinds.ATTACK:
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
	flasks.check_worn()
	_wear()
	Characters.save_inventory(Characters.current.id, inventory.to_save())


func _on_progressed() -> void:
	_on_stats_changed()
	Characters.save_progress(Characters.current.id, stats.to_save())


func _on_stats_changed() -> void:
	player.speed = GameData.game.walk_speed * stats.move_multiplier()
	player.attacks_per_second = stats.attacks_per_second()
	player.hold_weapon(inventory.held_weapon(), inventory.held_weapon(true))


func _notification(what: int) -> void:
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


func _on_submenu_closed() -> void:
	$Interface/PauseMenu/Center.show()
	$Interface/PauseMenu/Center/Box/Resume.grab_focus()


func _on_leave_pressed() -> void:
	get_tree().paused = false
	get_tree().change_scene_to_file("res://scenes/character_select.tscn")
