class_name SkillBinds
extends RefCounted
## Which skill each mouse button and key uses, for one character.

signal changed

## The mouse buttons and keys that can be bound, in the order of the bar. A key slot is named
## after its first key and keeps that name when the player picks another key in the settings.
const SLOTS: Array[String] = ["left", "q", "w", "e", "r", "right", "a", "s", "d", "f"]
const MOUSE_SLOTS := { "left": "Left click", "right": "Right click" }
const EMPTY := ""
## Attack with the weapon. The left button walks when there is nothing to attack.
const ATTACK := "attack"
## Only for the left button: walk, and never attack or use a skill.
const MOVE := "move"
## In saved binds. Without it, an empty right button is from when it started empty, not from the player.
const CHOSEN := "right_chosen"

## Every skill of the class by id.
var skills: Dictionary = {}
var tree: SkillTree
var _bound: Dictionary[String, String] = {}


func _init(new_tree: SkillTree) -> void:
	tree = new_tree
	skills = tree.skills
	for slot: String in SLOTS:
		_bound[slot] = _start(slot)
	tree.changed.connect(_let_go)


## The id of the skill in a slot, or EMPTY, ATTACK or MOVE.
func at(slot: String) -> String:
	return _bound[slot]


## Returns false if that can't go there. A skill has to be learned, and not passive.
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
	var saved: Dictionary = {}
	saved.assign(_bound)
	saved[CHOSEN] = true
	return saved


## Skills that no longer exist, are not learned or are passive, are left out.
func restore(saved: Dictionary) -> void:
	for slot: String in SLOTS:
		var what: Variant = saved.get(slot)
		# The right button starts with Attack, also for a character saved when it started empty.
		if slot == "right" and what is String and what == EMPTY and not saved.has(CHOSEN):
			what = null
		_bound[slot] = what if what is String and _can_bind(slot, what) else _start(slot)
	changed.emit()


## Takes skills off the bar that are no longer learned.
func _let_go() -> void:
	if _bound.keys().any(func(slot: String) -> bool: return not _can_bind(slot, _bound[slot])):
		restore(to_save())


func _can_bind(slot: String, what: String) -> bool:
	return SLOTS.has(slot) and (tree.can_bind(what) or what in basics(slot))


static func _start(slot: String) -> String:
	return ATTACK if slot in MOUSE_SLOTS else EMPTY
