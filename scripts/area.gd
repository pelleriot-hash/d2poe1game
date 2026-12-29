extends Node2D
## Builds the current area from data/areas.json and handles the controls.

## A press shorter than this is a click on one spot. Longer, and the character follows the cursor.
const CLICK_SECONDS := 0.12

var map: AreaMap
var stats: CharacterStats
var inventory: Inventory
var targets: Array[Target] = []
var _holding := false
var _held_for := 0.0

@onready var floor_layer: Node2D = $Floor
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
			_place(floor_layer, tile.floor, middle)
			if tile.has("object"):
				_place(objects, tile.object, middle)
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
	$Interface/Hud/SkillWindow/View.setup(GameData.skills, character.class)
	# These two windows reach down to where the help text is.
	var windows: Array[Control] = [$Interface/Hud/InventoryWindow, $Interface/Hud/SkillWindow]
	for window: Control in windows:
		window.visibility_changed.connect(func() -> void: $Interface/Help.visible = not (windows[0].visible or windows[1].visible))
	if GameData.game.get("test_keys", false):
		$Interface/Help.text += "\nTest only: L gives you a level."
		$Interface/Help.offset_top -= 24.0
	pause_menu.hide()


## Images stand on their tile: the bottom of the image is the tile's front corner.
func _place(parent: Node2D, image: String, middle: Vector2) -> void:
	var sprite := Sprite2D.new()
	sprite.texture = load(image)
	sprite.position = middle
	sprite.offset.y = (AreaMap.TILE.y - sprite.texture.get_height()) / 2.0
	parent.add_child(sprite)


func _process(delta: float) -> void:
	var pointed_at := target_under_cursor()
	for target: Target in targets:
		target.show_pointed_at(target == pointed_at)
	if not _holding:
		return
	_held_for += delta
	if _held_for >= CLICK_SECONDS or not player.is_far_from_done():
		player.follow(get_global_mouse_position(), delta)


## The attackable thing under the cursor, or null. Of things behind each other, the front one.
func target_under_cursor() -> Target:
	if get_viewport().gui_get_hovered_control() != null or get_tree().paused:
		return null
	var found: Target = null
	for target: Target in targets:
		if target.is_under(get_global_mouse_position()) and (found == null or target.position.y > found.position.y):
			found = target
	return found


## Attacks what the cursor is on. Returns false, and does nothing, when that is nothing.
func attack_under_cursor() -> bool:
	var target := target_under_cursor()
	if target == null:
		return false
	_holding = false
	player.attack(target)
	return true


## Call this when the button or key that attacks goes up.
func release_attack() -> void:
	player.release_attack()


func _on_player_struck(target: Target) -> void:
	target.take_hit(stats.roll_damage(), player.grid_position)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if not event.pressed:
			_holding = false
			release_attack()
		elif not attack_under_cursor():
			_holding = true
			_held_for = 0.0
			player.go_to(get_global_mouse_position())
	elif event.is_action_pressed("test_level_up") and GameData.game.get("test_keys", false):
		stats.add_xp(stats.xp_to_next_level())
	elif event.is_action_pressed("ui_cancel"):
		_set_paused(not get_tree().paused)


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
	player.hold_weapon(stats.weapon.get("class", ""))


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		_holding = false
		if player != null:
			release_attack()


func _set_paused(paused: bool) -> void:
	_holding = false
	release_attack()
	get_tree().paused = paused
	pause_menu.visible = paused
	if paused:
		$Interface/PauseMenu/Center/Box/Resume.grab_focus()


func _on_resume_pressed() -> void:
	_set_paused(false)


func _on_leave_pressed() -> void:
	get_tree().paused = false
	get_tree().change_scene_to_file("res://scenes/character_select.tscn")
