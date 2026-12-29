class_name SkillBinds
extends RefCounted
## Which skill each mouse button and key uses, for one character.

signal changed

## The mouse buttons and keys that can be bound, in the order of the bar.
const SLOTS: Dictionary[String, String] = {
	"left": "Left click", "q": "Q", "w": "W", "e": "E", "r": "R",
	"right": "Right click", "a": "A", "s": "S", "d": "D", "f": "F",
}
const KEYS: Dictionary[int, String] = {
	KEY_Q: "q", KEY_W: "w", KEY_E: "e", KEY_R: "r", KEY_A: "a", KEY_S: "s", KEY_D: "d", KEY_F: "f",
}
const EMPTY := ""
## Only for the left button: walk, and never use a skill.
const MOVE := "move"

## Every skill of the class by id, with the name of its tab added as "tab".
var skills: Dictionary = {}
var _bound: Dictionary[String, String] = {}


func _init(tabs: Array) -> void:
	for tab: Dictionary in tabs:
		for id: String in tab.skills:
			skills[id] = tab.skills[id].merged({ "tab": tab.name })
	for slot: String in SLOTS:
		_bound[slot] = nothing(slot)


## The id of the skill in a slot, or EMPTY or MOVE.
func at(slot: String) -> String:
	return _bound[slot]


## Returns false if that can't go there.
func bind(slot: String, what: String) -> bool:
	if not _can_bind(slot, what):
		return false
	if _bound[slot] != what:
		_bound[slot] = what
		changed.emit()
	return true


func describe(slot: String) -> String:
	var what := at(slot)
	if what == MOVE:
		return "Move only"
	return "Empty" if what == EMPTY else "%s (%s)" % [skills[what].name, skills[what].tab]


func to_save() -> Dictionary:
	return _bound.duplicate()


## Skills that no longer exist are left out.
func restore(saved: Dictionary) -> void:
	for slot: String in SLOTS:
		var what: Variant = saved.get(slot)
		_bound[slot] = what if what is String and _can_bind(slot, what) else nothing(slot)
	changed.emit()


func _can_bind(slot: String, what: String) -> bool:
	# The left button always walks, so without a skill it is "move only", never empty.
	return SLOTS.has(slot) and (skills.has(what) or what == nothing(slot))


## What a slot holds without a skill.
static func nothing(slot: String) -> String:
	return MOVE if slot == "left" else EMPTY
