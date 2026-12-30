extends Node2D
## Builds the current area from data/areas.json and handles the controls.

## A press shorter than this is a click on one spot. Longer, and the character follows the cursor.
const CLICK_SECONDS := 0.12
## How near someone the character has to be to talk, in tiles.
const TALK_DISTANCE := 1.0
## How near the edge of a stash the character has to be to open it, in tiles.
const STASH_DISTANCE := 0.5

var map: AreaMap
var stats: CharacterStats
var inventory: Inventory
var targets: Array[Target] = []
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

@onready var floor_layer: Node2D = $Floor
## Shadows and things lying flat: above the ground, but under everything that stands.
@onready var shadows: Node2D = $Shadows
@onready var objects: Node2D = $Objects
@onready var player: Player = $Objects/Player
@onready var pause_menu: Control = $Interface/PauseMenu


func _ready() -> void:
	var area: Dictionary = GameData.areas[GameData.game.starting_area]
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
	var character := Characters.current
	player.setup(map, start, GameData.classes[character.class], GameData.game)
	player.struck.connect(_on_player_struck)
	$Objects/Player/Camera.zoom = Vector2.ONE * GameData.game.camera_zoom
	$Interface/AreaName.text = area.name
	$Interface/CharacterName.text = "%s, %s" % [character.name, GameData.classes[character.class].name]
	stats = CharacterStats.new(GameData.classes[character.class], GameData.stats)
	inventory = Inventory.new(GameData.inventory, GameData.items)
	inventory.gold = int(GameData.trade.starting_gold)
	inventory.stats = stats
	var saved := Characters.load_inventory(character.id)
	if saved.is_empty():
		inventory.start_with(GameData.classes[character.class])
	else:
		inventory.restore(saved)
	inventory.changed.connect(_on_inventory_changed)
	stats.wear(inventory.worn_sum(), inventory.worn_weapon())
	stats.restore(Characters.load_progress(character.id))
	stats.progressed.connect(_on_progressed)
	_on_stats_changed()
	$Interface/Hud.setup(character.name, GameData.classes[character.class].name, stats, inventory)
	$Interface/Hud.setup_stash(inventory, int(GameData.trade.gold_per_level))
	$Interface/Hud.stash_window.visibility_changed.connect(_on_stash_window_changed)
	if GameData.game.get("test_keys", false):
		$Interface/Hud.setup_test_weapons(GameData.weapons.types)
	binds = SkillBinds.new(SkillView.tabs_of(GameData.skills, character.class))
	binds.restore(Characters.load_binds(character.id))
	binds.changed.connect(func() -> void: Characters.save_binds(Characters.current.id, binds.to_save()))
	$Interface/Hud.setup_skills(GameData.skills, character.class, binds)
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
		$Interface/Help.offset_top -= 34.0
	Settings.keys_changed.connect(_show_help)
	_show_help()
	pause_menu.hide()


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


func _add_npc(data: Dictionary, at: Vector2) -> void:
	var npc := Npc.new()
	npc.setup(data, at)
	npc.face(player.grid_position)
	if data.get("sells_everything", false):
		npc.shop = AdminShop.new(GameData.trade, GameData.items, inventory, stats)
	elif data.has("stock"):
		npc.shop = Shop.new(GameData.trade, data.stock, inventory, stats)
	map.block(Rect2(at, Vector2.ZERO).grow(Npc.BODY))
	objects.add_child(npc)
	_npcs.append(npc)


func _show_help() -> void:
	$Interface/Help.text = "Click or hold the left mouse button to walk. Click the training dummy to attack it."
	if GameData.game.get("test_keys", false):
		$Interface/Help.text += "\nTest only: %s gives you a level. %s shows every weapon." % [Settings.key_name("test_level_up"), Settings.key_name("test_weapons")]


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


func _process(delta: float) -> void:
	for scenery: Scenery in _scenery:
		scenery.uncover(player.position, delta)
	var mouse := get_global_mouse_position()
	var on_ground := get_viewport().gui_get_hovered_control() == null
	var pointed := npc_under(mouse) if on_ground else null
	for npc: Npc in _npcs:
		npc.highlight(npc == pointed)
	var pointed_stash := stash_under(mouse) if on_ground and pointed == null else null
	for chest: StashChest in _stashes:
		chest.highlight(chest == pointed_stash)
	var pointed_target := target_under(mouse) if on_ground and pointed == null and pointed_stash == null else null
	for target: Target in targets:
		target.highlight(target == pointed_target)
	if _going_to != null:
		_approach()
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
	if target == null:
		return false
	_holding = false
	_going_to = null
	player.attack(target)
	return true


## The same for the cursor, unless it is on a window.
func attack_under_cursor() -> bool:
	return get_viewport().gui_get_hovered_control() == null and _attack_at(get_global_mouse_position())


## Call this when the button or key that attacks goes up.
func release_attack() -> void:
	player.release_attack()


func _on_player_struck(target: Target) -> void:
	var weapon := inventory.held_weapon()
	if weapon.has("projectile"):
		objects.add_child(Projectile.new(weapon, player.grid_position, target, stats.roll_damage()))
	else:
		target.take_hit(stats.roll_damage(), player.grid_position)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if not event.pressed:
			release_attack()
		_holding = event.pressed
		if event.pressed:
			$Interface/Hud.stop_talking()
			var point: Vector2 = make_input_local(event).position
			_going_to = npc_under(point)
			if _going_to == null:
				_going_to = stash_under(point)
			if _going_to != null:
				_holding = false
				player.cancel_attack()
				player.walk_to(_going_to.spot_beside(map, player.grid_position) if _going_to is StashChest else _going_to.grid_position)
				return
			if binds.at("left") == SkillBinds.ATTACK and _attack_at(point):
				_holding = false
				return
			_held_for = 0.0
			player.go_to(point)
	elif event.is_action_pressed("test_level_up") and GameData.game.get("test_keys", false):
		stats.add_xp(stats.xp_to_next_level())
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


func _on_inventory_changed() -> void:
	stats.wear(inventory.worn_sum(), inventory.worn_weapon())
	_on_stats_changed()
	Characters.save_inventory(Characters.current.id, inventory.to_save())


func _on_progressed() -> void:
	_on_stats_changed()
	Characters.save_progress(Characters.current.id, stats.to_save())


func _on_stats_changed() -> void:
	player.speed = GameData.game.walk_speed * stats.move_multiplier()
	player.attacks_per_second = stats.attacks_per_second()
	player.hold_weapon(inventory.held_weapon())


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
