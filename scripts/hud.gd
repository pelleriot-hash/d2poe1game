extends Control
## What is always on screen while playing: the bottom bar, and the windows when they are open.
## The skill bar and the list to choose skills from look after themselves, except for Esc.

## An item was dragged out of every window and let go.
signal dropped_to_ground

var stats: CharacterStats
var skills: SkillTree

@onready var stat_window: StatWindow = $StatWindow
@onready var inventory_window: Control = $InventoryWindow
@onready var skill_window: Control = $SkillWindow
@onready var skill_bar: SkillBar = $Bar/SkillBarPlace/SkillBar
@onready var skill_picker: SkillPicker = $SkillPicker
@onready var trade_window: Control = $TradeWindow
@onready var trade_view: TradeView = $TradeWindow/View
@onready var inventory_view: InventoryView = $InventoryWindow/View
@onready var npc_menu: NpcMenu = $NpcMenu
@onready var npc_text: NpcText = $NpcText
@onready var question: Question = $Question
@onready var stash_window: Control = $StashWindow
@onready var stash_view: StashView = $StashWindow/View
@onready var amount_question: AmountQuestion = $AmountQuestion
## Only there while "test_keys" is on.
var test_weapons: TestWeapons
## Made in setup_waypoints.
var waypoint_window: PanelContainer
var waypoint_view := WaypointView.new()
## Made in setup_quests.
var quest_window: PanelContainer
var quest_log := QuestLog.new()
## More about the character, beside the stat window.
var details_window := DetailsWindow.new()


func _ready() -> void:
	# Item pictures are larger than they are shown, so they are shrunk without flicker.
	texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	npc_menu.topic_chosen.connect(_show_text)
	npc_menu.trade_chosen.connect(_open_trade)
	npc_menu.gamble_chosen.connect(_open_gamble)
	npc_menu.closed.connect(stop_talking)
	npc_menu.subclass_chosen.connect(_ask_subclass)
	npc_menu.subclass_refused.connect(func() -> void: _show_text("You are not ready to choose your path. Return to me at level %d." % skills.subclass_level()))
	npc_text.closed.connect(_close_text)
	trade_view.close_pressed.connect(stop_talking)
	trade_view.question.connect(question.ask)
	inventory_view.sell_clicked.connect(trade_view.sell)
	inventory_view.dropped_outside.connect(_on_dropped_outside)
	stash_view.dropped_outside.connect(_on_dropped_outside)
	stash_view.close_pressed.connect(stop_talking)
	stash_view.amount_wanted.connect(amount_question.ask_amount)


func setup(character_name: String, character_class: String, new_stats: CharacterStats, inventory: Inventory) -> void:
	stats = new_stats
	stat_window.setup(character_name, character_class, stats)
	_setup_details()
	$InventoryWindow/View.setup(inventory)
	# Something was on the cursor when the game closed, and there is no room for it.
	inventory_window.visible = not inventory.put_away()
	$Bar.setup(stats)


func _setup_details() -> void:
	details_window.name = "DetailsWindow"
	details_window.add_theme_stylebox_override("panel", preload("res://scenes/stone_panel.tres"))
	details_window.hide()
	# Above the other windows, so that all of it can be read.
	add_child(details_window)
	move_child(details_window, skill_window.get_index() + 1)
	details_window.setup(stats)
	stat_window.details_pressed.connect(func() -> void:
		details_window.visible = not details_window.visible
		_place_details())
	stat_window.visibility_changed.connect(func() -> void:
		if not stat_window.visible:
			details_window.hide())


func _place_details() -> void:
	details_window.position = stat_window.position + Vector2(stat_window.size.x + 4.0, 0)
	details_window.size = Vector2(0, stat_window.size.y)


func setup_stash(inventory: Inventory, gold_per_level: int) -> void:
	stash_view.setup(inventory)
	stash_view.gold_per_level = gold_per_level


## The map lies under everything else here, so open windows cover it.
func setup_map(area: Node) -> void:
	var map := Minimap.new()
	map.name = "Map"
	add_child(map)
	move_child(map, 0)
	map.setup(area)


## The window of the waypoints, at the left like the stat window.
func setup_waypoints(waypoints: Waypoints) -> void:
	waypoint_window = PanelContainer.new()
	waypoint_window.name = "WaypointWindow"
	waypoint_window.add_theme_stylebox_override("panel", inventory_window.get_theme_stylebox("panel"))
	waypoint_window.anchor_left = 0.5
	waypoint_window.anchor_right = 0.5
	waypoint_window.offset_left = stat_window.offset_left
	waypoint_window.offset_right = stat_window.offset_left
	waypoint_window.offset_top = stat_window.offset_top
	waypoint_window.hide()
	add_child(waypoint_window)
	waypoint_window.add_child(waypoint_view)
	waypoint_view.setup(waypoints)
	waypoint_view.close_pressed.connect(stop_talking)


## `here` is the area of the waypoint the character stands on.
func open_waypoints(here: String) -> void:
	stop_talking()
	stat_window.hide()
	quest_window.hide()
	_hide_test_weapons()
	waypoint_view.open(here)
	waypoint_window.show()


## The quest log takes the place of the stat window.
func setup_quests(quests: Quests) -> void:
	quest_window = PanelContainer.new()
	quest_window.name = "QuestWindow"
	quest_window.add_theme_stylebox_override("panel", inventory_window.get_theme_stylebox("panel"))
	quest_window.anchor_left = 0.5
	quest_window.anchor_right = 0.5
	quest_window.offset_left = stat_window.offset_left
	quest_window.offset_right = stat_window.offset_left
	quest_window.offset_top = stat_window.offset_top
	quest_window.hide()
	add_child(quest_window)
	quest_window.add_child(quest_log)
	quest_log.setup(quests)
	npc_menu.quests = quests
	npc_menu.full_reset_chosen.connect(_ask_full_reset.bind(quests))
	npc_menu.quest_chosen.connect(func(id: String) -> void: _show_text(quests.speak(id)))


func _toggle_quest_log() -> void:
	if _beside_inventory() != null or waypoint_window.visible:
		stop_talking()
	quest_window.visible = not quest_window.visible
	if quest_window.visible:
		quest_log.open()
		stat_window.hide()
		_hide_test_weapons()


## Only for testing: the window with every item.
func setup_test_weapons(types: Dictionary) -> void:
	test_weapons = TestWeapons.new()
	test_weapons.add_theme_stylebox_override("panel", inventory_window.get_theme_stylebox("panel"))
	test_weapons.position = Vector2(8, 8)
	test_weapons.hide()
	add_child(test_weapons)
	test_weapons.setup(types, inventory_view.inventory)


## Shows the skills of a character, and what is bound.
func setup_skills(tree: SkillTree, binds: SkillBinds, class_data: Dictionary) -> void:
	skills = tree
	npc_menu.skills = tree
	npc_menu.subclasses = class_data.get("subclasses", {})
	skill_bar.setup(binds)
	skill_picker.setup(binds, skill_bar)
	$SkillWindow/View.setup(tree, class_data.name)
	$SkillWindow/View.page_changed.connect(_dress_skill_window)
	var refresh := func() -> void:
		$SkillWindow/View.queue_redraw()
		_dress_skill_window()
		$Bar.point_out("Skills", tree.can_learn_any())
	tree.changed.connect(refresh)
	stats.progressed.connect(refresh)
	refresh.call()


## The page of a subclass can have a window of its own look.
func _dress_skill_window() -> void:
	var own: bool = $SkillWindow/View.page == 1 and skills.subclass_look.has("panel")
	var panel: StyleBox = load(skills.subclass_look.panel) if own else inventory_window.get_theme_stylebox("panel")
	if skill_window.get_theme_stylebox("panel") != panel:
		skill_window.add_theme_stylebox_override("panel", panel)


func _ask_subclass(id: String) -> void:
	var about: Dictionary = npc_menu.subclasses[id]
	question.ask("Become %s? %s This choice is permanent." % [_with_article(about.name), about.description], func() -> void:
		skills.choose_subclass(id, about.name)
		npc_menu.reopen())


static func _with_article(title: String) -> String:
	return ("an " if title.left(1).to_lower() in ["a", "e", "i", "o", "u"] else "a ") + title


func _process(_delta: float) -> void:
	$Bar.show_amounts()
	if details_window.visible:
		_place_details()
	# While someone is being talked to, the keys are for that.
	skill_bar.set_process_unhandled_input(not (npc_menu.visible or npc_text.visible or question.visible or _beside_inventory() != null or amount_question.visible))
	var beside := _beside_inventory()
	if beside != null:
		# The two windows stand side by side.
		beside.position = inventory_window.position - Vector2(beside.size.x + 4.0, 0)
	if trade_window.visible:
		inventory_view.selling = trade_view.mode == TradeView.Mode.SELL


## The window that is open together with the inventory, for trading or the stash, or null.
func _beside_inventory() -> Control:
	if trade_window.visible:
		return trade_window
	return stash_window if stash_window.visible else null


## Opens the stash beside the inventory.
func open_stash() -> void:
	stop_talking()
	stat_window.hide()
	quest_window.hide()
	_hide_test_weapons()
	skill_window.hide()
	inventory_view.quick_to = "stash"
	stash_window.show()
	inventory_window.show()


## Opens the menu above someone's head.
func talk_to(npc: Npc) -> void:
	stop_talking()
	npc_menu.open(npc)


## Closes everything that has to do with the person being talked to, and the stash.
func stop_talking() -> void:
	npc_menu.hide()
	npc_text.hide()
	question.hide()
	if waypoint_window != null:
		waypoint_window.hide()
	if trade_window.visible:
		trade_window.hide()
		inventory_view.shop = null
		inventory_view.selling = false
		_close_inventory()
	amount_question.hide()
	if stash_window.visible:
		stash_window.hide()
		inventory_view.quick_to = ""
		_close_inventory()


func _show_text(text: String) -> void:
	npc_menu.hide()
	npc_text.open(text)


func _close_text() -> void:
	npc_text.hide()
	npc_menu.reopen()


## The reward of a quest: skill points and stat points all come back, once.
func _ask_full_reset(quests: Quests) -> void:
	question.ask("Take back all skill points and stat points? This uses up your character reset.", func() -> void:
		skills.reset()
		stats.take_points_back()
		quests.use_reset()
		npc_menu.reopen())


func _open_trade() -> void:
	_open_shop(npc_menu.npc.shop, npc_menu.npc.data.name)


## The goods to gamble on are new each time.
func _open_gamble() -> void:
	npc_menu.npc.gamble_shop.restock()
	_open_shop(npc_menu.npc.gamble_shop, npc_menu.npc.data.name + ": Gamble")


func _open_shop(shop: Shop, title: String) -> void:
	npc_menu.hide()
	stat_window.hide()
	quest_window.hide()
	_hide_test_weapons()
	skill_window.hide()
	inventory_view.shop = shop
	trade_view.open(title, shop)
	trade_window.show()
	inventory_window.show()


## An item that is dragged onto the merchant's window is sold. Between the inventory and the stash it moves.
## Let go outside every window, it drops to the ground.
func _on_dropped_outside(at: Vector2) -> void:
	if trade_window.visible and trade_window.get_global_rect().has_point(at):
		trade_view.sell_held()
	elif stash_window.visible and (inventory_view.get_global_rect().has_point(at) or stash_view.get_global_rect().has_point(at)):
		for view: InventoryView in [inventory_view, stash_view]:
			if view.get_global_rect().has_point(at):
				view.drop(at)
	elif not _over_window(self, at):
		dropped_to_ground.emit()


## Whether anything that takes clicks is at a point of the screen.
func _over_window(parent: Node, at: Vector2) -> bool:
	for child: Node in parent.get_children():
		if child is Control:
			if not child.visible:
				continue
			if child.mouse_filter == Control.MOUSE_FILTER_STOP and child.get_global_rect().has_point(at):
				return true
		if _over_window(child, at):
			return true
	return false


## Handles a key while someone is being talked to. Returns false if it was for something else.
func _talk_key(event: InputEvent) -> bool:
	var is_key: bool = event is InputEventKey and event.pressed and not event.echo
	var back: bool = event.is_action_pressed("ui_cancel") or (is_key and event.keycode == KEY_SPACE)
	if question.visible:
		if back:
			question.answer(false)
		elif is_key and event.keycode in [KEY_ENTER, KEY_KP_ENTER]:
			question.answer(true)
		return event is InputEventKey
	if amount_question.visible:
		if back:
			amount_question.answer(false)
		return event is InputEventKey
	if back and npc_text.visible:
		_close_text()
		return true
	if back and (npc_menu.visible or waypoint_window.visible or _beside_inventory() != null):
		stop_talking()
		return true
	return false


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") and skill_picker.visible:
		skill_picker.close()
		get_viewport().set_input_as_handled()
	elif _talk_key(event):
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("test_weapons") and test_weapons != null:
		stop_talking()
		stat_window.hide()
		quest_window.hide()
		test_weapons.visible = not test_weapons.visible
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("ui_cancel") and test_weapons != null and test_weapons.visible:
		test_weapons.hide()
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("stat_window"):
		if _beside_inventory() != null or waypoint_window.visible:
			stop_talking()
		stat_window.visible = not stat_window.visible
		quest_window.hide()
		_hide_test_weapons()
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("quest_journal"):
		_toggle_quest_log()
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("inventory"):
		if _beside_inventory() != null:
			stop_talking()
		elif inventory_window.visible:
			_close_inventory()
		else:
			skill_window.hide()
			inventory_window.show()
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("skill_window"):
		if _beside_inventory() != null:
			stop_talking()
		# It takes the place of the inventory, so that one has to close first.
		_close_inventory()
		skill_window.visible = not skill_window.visible and not inventory_window.visible
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("ui_cancel") and (stat_window.visible or quest_window.visible or inventory_window.visible or skill_window.visible):
		stat_window.hide()
		quest_window.hide()
		skill_window.hide()
		_close_inventory()
		get_viewport().set_input_as_handled()


func _hide_test_weapons() -> void:
	if test_weapons != null:
		test_weapons.hide()


## Stays open while an item is on the cursor and there is no room to put it back.
func _close_inventory() -> void:
	inventory_window.visible = not $InventoryWindow/View.inventory.put_away()
