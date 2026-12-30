class_name StashView
extends InventoryView
## The stash's half of the stash window: its items, its gold, and the buttons to move gold.
## Moving items works as in the inventory, which stands beside it.

signal close_pressed
## Something should only happen once an amount of gold is chosen, up to `most`.
signal amount_wanted(text: String, most: int, on_chosen: Callable)

const TITLE_HEIGHT := 28.0
const GOLD_HEIGHT := 28.0
const BUTTON_HEIGHT := 34.0
const BUTTON_GAP := 4.0
const BUTTONS: Array[String] = ["Put in", "Take out", "Close"]
const HINT := "Ctrl and click moves an item at once."

var gold_per_level := 0


func setup(new_inventory: Inventory) -> void:
	inventory = new_inventory
	inventory.changed.connect(queue_redraw)
	inventory.reading_changed.connect(queue_redraw)
	visibility_changed.connect(func() -> void: inventory.read({}))
	inventory.stats.progressed.connect(queue_redraw)
	_cell = inventory.rules.cell_pixels
	quick_to = "bag"
	carved = false
	var grid := grid_rect("stash")
	custom_minimum_size = Vector2(grid.size.x, grid.end.y + GOLD_HEIGHT + BUTTON_HEIGHT)
	mouse_exited.connect(queue_redraw)
	queue_redraw()


func shown_grids() -> Array[String]:
	return ["stash"]


func shown_slots() -> Array:
	return []


func grid_rect(grid: String) -> Rect2:
	return Rect2(Vector2(0, TITLE_HEIGHT), Vector2(inventory.size(grid)) * _cell)


func button_rect(index: int) -> Rect2:
	var grid := grid_rect("stash")
	var width := (grid.size.x + BUTTON_GAP) / BUTTONS.size()
	return Rect2(index * width, grid.end.y + GOLD_HEIGHT, width - BUTTON_GAP, BUTTON_HEIGHT)


func _button_under(at: Vector2) -> int:
	for i: int in BUTTONS.size():
		if button_rect(i).has_point(at):
			return i
	return -1


## Whether a button would do anything now.
func _is_usable(button: int) -> bool:
	match button:
		0: return inventory.most_to_stash() > 0
		1: return inventory.most_from_stash(_most_carried()) > 0
	return true


func _most_carried() -> int:
	return inventory.stats.level * gold_per_level


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		queue_redraw()
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
		var button := _button_under(event.position)
		if button != -1:
			accept_event()
			if _is_usable(button):
				_press(button)
			return
	super(event)


func _press(button: int) -> void:
	match button:
		0: amount_wanted.emit("How much gold do you want to put in?", inventory.most_to_stash(), inventory.stash_away)
		1: amount_wanted.emit("How much gold do you want to take out?", inventory.most_from_stash(_most_carried()),
				func(amount: int) -> void: inventory.stash_away(-amount))
		2: close_pressed.emit()


func _get_tooltip(at: Vector2) -> String:
	_pointed = {}
	if not inventory.held.is_empty():
		return ""
	match _button_under(at):
		0: return "The stash is full of gold." if inventory.gold > 0 and not _is_usable(0) else "Put gold in the stash."
		1: return "You can't carry more gold than %d." % _most_carried() if inventory.stash_gold > 0 and not _is_usable(1) else "Take gold out of the stash."
	var text := super(at)
	return text if text != "" or not grid_rect("stash").has_point(at) else HINT


func _draw() -> void:
	if inventory == null:
		return
	var font := get_theme_default_font()
	var mouse := get_local_mouse_position()
	draw_string(font, Vector2(0, 17), "Stash", HORIZONTAL_ALIGNMENT_CENTER, size.x, 18, SkillView.TITLE_COLOR)
	_draw_grid("stash")
	draw_string(font, Vector2(0, grid_rect("stash").end.y + 19), "Gold in the stash: %d" % inventory.stash_gold,
			HORIZONTAL_ALIGNMENT_CENTER, size.x, 15, GOLD_COLOR)
	for i: int in BUTTONS.size():
		var rect := button_rect(i)
		var usable := _is_usable(i)
		draw_rect(rect, SkillView.TREE_COLOR)
		if usable and rect.has_point(mouse):
			draw_rect(rect, SkillView.HOVER_COLOR)
		draw_rect(rect, SkillView.EDGE_COLOR.darkened(0.0 if usable else 0.5), false, 1.0)
		draw_string(font, Vector2(rect.position.x, rect.get_center().y + 5), BUTTONS[i], HORIZONTAL_ALIGNMENT_CENTER,
				rect.size.x, 15, SkillView.TITLE_COLOR if usable else SkillView.QUIET_COLOR.darkened(0.45))
	# The item on the cursor itself is drawn by the inventory, which lies on top.
	if not inventory.held.is_empty():
		_draw_target(mouse)
