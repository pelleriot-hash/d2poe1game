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
## Attack with the weapon. The left button walks when there is nothing to attack.
const ATTACK := "attack"
## Only for the left button: walk, and never attack or use a skill.
const MOVE := "move"

## Every skill of the class by id, with the name of its tab added as "tab".
var skills: Dictionary = {}
var _bound: Dictionary[String, String] = {}


func _init(tabs: Array) -> void:
	for tab: Dictionary in tabs:
		for id: String in tab.skills:
			skills[id] = tab.skills[id].merged({ "tab": tab.name })
	for slot: String in SLOTS:
		_bound[slot] = _start(slot)


## The id of the skill in a slot, or EMPTY, ATTACK or MOVE.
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
	return choice_name(what) if not skills.has(what) else "%s (%s)" % [skills[what].name, skills[what].tab]


## What a slot can hold besides skills.
static func basics(slot: String) -> Array[String]:
	return [ATTACK, MOVE if slot == "left" else EMPTY]


static func choice_name(basic: String) -> String:
	return { ATTACK: "Attack", MOVE: "Move only", EMPTY: "Empty" }[basic]


func to_save() -> Dictionary:
	return _bound.duplicate()


## Skills that no longer exist are left out.
func restore(saved: Dictionary) -> void:
	for slot: String in SLOTS:
		var what: Variant = saved.get(slot)
		_bound[slot] = what if what is String and _can_bind(slot, what) else _start(slot)
	changed.emit()


func _can_bind(slot: String, what: String) -> bool:
	return SLOTS.has(slot) and (skills.has(what) or what in basics(slot))


static func _start(slot: String) -> String:
	return ATTACK if slot == "left" else EMPTY
