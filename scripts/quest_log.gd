class_name QuestLog
extends Control
## The quest journal, in the carved boxes of the stat window: the quests that were taken at the top,
## and below them the one that is picked. Click a quest to pick it.

const SIZE := Pane.SIZE
const ROW := 30.0
## A tab holds one act, which has about this many quests.
const ROWS := 6
const DONE_COLOR := Color(0.52, 0.52, 0.52)
const ACTS := ["I", "II", "III", "IV", "V"]

var _quests: Quests
var _picked := ""
var _title: Label
var _rows: Array[Button] = []
var _name: Label
var _text: Label
var _progress: Label
var _reward: Label


func setup(quests: Quests) -> void:
	_quests = quests
	custom_minimum_size = SIZE
	_title = _label(_box(Rect2(0, 0, SIZE.x, 34)), Rect2(0, 0, SIZE.x, 34), 16, StatWindow.TITLE_COLOR)
	for i: int in ROWS:
		var row := Button.new()
		row.position = Vector2(0, 42 + i * (ROW + 3))
		row.size = Vector2(SIZE.x, ROW)
		row.focus_mode = Control.FOCUS_NONE
		row.clip_text = true
		row.add_theme_font_size_override("font_size", 15)
		for state: String in ["normal", "hover", "pressed", "disabled"]:
			row.add_theme_stylebox_override(state, StatWindow.BOX)
		row.add_theme_color_override("font_hover_color", NpcMenu.HOVER_COLOR)
		row.pressed.connect(_pick.bind(i))
		add_child(row)
		_rows.append(row)
	var details := _box(Rect2(0, 244, SIZE.x, SIZE.y - 244))
	_name = _label(details, Rect2(14, 12, SIZE.x - 28, 28), 18, InventoryView.GOLD_COLOR)
	_text = _label(details, Rect2(14, 48, SIZE.x - 28, 190), 14, StatWindow.VALUE_COLOR)
	_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_text.vertical_alignment = VERTICAL_ALIGNMENT_TOP
	_progress = _label(details, Rect2(10, 246, SIZE.x - 20, 24), 14, StatWindow.POINTS_COLOR)
	_reward = _label(details, Rect2(10, 272, SIZE.x - 20, 40), 13, StatWindow.TITLE_COLOR)
	_progress.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_reward.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	quests.changed.connect(refresh)
	refresh()


## Picks the first quest that isn't done, when the picked one is done or none is picked.
func open() -> void:
	if _picked == "" or _quests.state(_picked) == Quests.DONE:
		_picked = ""
		for id: String in _quests.taken():
			if _quests.state(id) != Quests.DONE:
				_picked = id
				break
	refresh()


func refresh() -> void:
	var taken := _quests.taken()
	if not _picked in taken:
		_picked = "" if taken.is_empty() else taken[0]
	var act := 1 if _picked == "" else int(_quests.data[_picked].get("act", 1))
	_title.text = "Quest Journal, Act %s" % ACTS[clampi(act - 1, 0, ACTS.size() - 1)]
	for i: int in ROWS:
		var row := _rows[i]
		row.visible = i < taken.size()
		if not row.visible:
			continue
		var id := taken[i]
		row.text = _quests.data[id].name + ("  (done)" if _quests.state(id) == Quests.DONE else "")
		var color := InventoryView.GOLD_COLOR if id == _picked else StatWindow.VALUE_COLOR
		row.add_theme_color_override("font_color", DONE_COLOR if _quests.state(id) == Quests.DONE and id != _picked else color)
	if _picked == "":
		_name.text = "No quests yet"
		_text.text = "Talk to the people in camp. Someone with a ! above their head has something for you."
		_progress.text = ""
		_reward.text = ""
		return
	var quest: Dictionary = _quests.data[_picked]
	var giver: String = GameData.npcs[quest.giver].name
	_name.text = quest.name
	_text.text = quest.texts.offer
	match _quests.state(_picked):
		Quests.ACTIVE:
			var left := _quests.remaining(_picked)
			_progress.text = quest.goal.text if left < 0 else "%s: %d left" % [quest.goal.text, left]
		Quests.READY: _progress.text = "Return to %s" % giver
		Quests.DONE: _progress.text = "Completed"
	var rewards: PackedStringArray = []
	for part: String in quest.rewards:
		var amount := int(quest.rewards[part])
		var word: String = { "xp": "XP", "gold": "gold", "skill_points": "skill point", "resets": "character reset" }[part]
		rewards.append("%d %s%s" % [amount, word, "s" if amount > 1 and part in ["skill_points", "resets"] else ""])
	_reward.text = "Given by %s.  Reward: %s" % [giver, ", ".join(rewards)]


func _pick(row: int) -> void:
	_picked = _quests.taken()[row]
	refresh()


func _box(place: Rect2) -> Panel:
	var panel := Panel.new()
	panel.position = place.position
	panel.size = place.size
	panel.mouse_filter = Control.MOUSE_FILTER_PASS
	panel.add_theme_stylebox_override("panel", StatWindow.BOX)
	add_child(panel)
	return panel


func _label(parent: Control, place: Rect2, font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.clip_text = true
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	label.position = place.position
	label.size = place.size
	parent.add_child(label)
	return label
