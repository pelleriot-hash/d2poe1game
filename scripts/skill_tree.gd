class_name SkillTree
extends RefCounted
## The skills of one character's class, and the skill points put in them. The rules are in data/skills.json.

## A point was put in a skill, or all were taken back.
signal changed

## Saved among the skills, so no skill can have this id.
const RESETS_USED := "resets_used"

var tabs: Array = []
## Every skill of the class by id, with the name of its tab added as "tab", and whether it is "passive".
var skills: Dictionary = {}
var columns := 1
var rows := 1
## How many of the free resets this character has used.
var resets_used := 0
## Points from quests, on top of those from levels.
var bonus_points := 0
var _rules: Dictionary
var _stats: CharacterStats
var _ranks: Dictionary[String, int] = {}


func _init(rules: Dictionary, class_id: String, stats: CharacterStats) -> void:
	_rules = rules
	_stats = stats
	columns = int(rules.columns)
	rows = int(rules.rows)
	tabs = tabs_of(rules, class_id)
	for i: int in tabs.size():
		for id: String in tabs[i].skills:
			skills[id] = tabs[i].skills[id].merged({ "tab": tabs[i].name, "passive": rules.tabs[i].passive })


## A class without skills yet gets empty tabs.
static func tabs_of(rules: Dictionary, class_id: String) -> Array:
	if rules.classes.has(class_id):
		return rules.classes[class_id]
	return rules.tabs.map(func(tab: Dictionary) -> Dictionary: return { "name": tab.name, "skills": {} })


## How many points are in a skill. 0 is not learned.
func rank(id: String) -> int:
	return _ranks.get(id, 0)


## Passive skills always work, so only the others can be put on a key.
func can_bind(id: String) -> bool:
	return rank(id) > 0 and not skills[id].passive


func max_rank() -> int:
	return int(_rules.max_points)


func unspent_points() -> int:
	return maxi(0, (_stats.level - 1) * int(_rules.points_per_level) + bonus_points - spent_points())


## The character level the next point in a skill takes: that of its row, and one more for each point in it.
func level_needed(id: String) -> int:
	return int(_rules.row_levels[int(skills[id].at[1])]) + rank(id)


## What is still missing before a point can go in a skill, apart from the point itself.
func missing(id: String) -> PackedStringArray:
	var found: PackedStringArray = []
	if rank(id) >= max_rank():
		return found
	if _stats.level < level_needed(id):
		found.append("Needs level %d" % level_needed(id))
	for before: String in skills[id].get("after", []):
		if rank(before) == 0:
			found.append("Needs %s first" % skills[before].name)
	return found


func can_learn(id: String) -> bool:
	return skills.has(id) and unspent_points() > 0 and rank(id) < max_rank() and missing(id).is_empty()


func can_learn_any() -> bool:
	return unspent_points() > 0 and skills.keys().any(can_learn)


## Puts one point in a skill. Returns whether that was possible.
func learn(id: String) -> bool:
	if not can_learn(id):
		return false
	_ranks[id] = rank(id) + 1
	changed.emit()
	return true


func spent_points() -> int:
	var spent := 0
	for id: String in _ranks:
		spent += _ranks[id]
	return spent


func free_resets_left() -> int:
	return maxi(0, int(_rules.free_resets) - resets_used)


## Takes all points back, as part of a character reset.
func take_all_back() -> void:
	_ranks.clear()
	changed.emit()


## Takes all points back, to spend them again. A free one counts towards the few that each character gets.
## Returns false, and does nothing, if there is nothing to take back or no free one left.
func reset(free: bool) -> bool:
	if spent_points() == 0 or (free and free_resets_left() == 0):
		return false
	_ranks.clear()
	if free:
		resets_used += 1
	changed.emit()
	return true


func to_save() -> Dictionary:
	var saved: Dictionary = {}
	saved.assign(_ranks)
	if resets_used > 0:
		saved[RESETS_USED] = resets_used
	return saved


## Points in skills that no longer exist can be spent again.
func restore(saved: Dictionary) -> void:
	_ranks.clear()
	var used: Variant = saved.get(RESETS_USED)
	resets_used = maxi(0, int(used)) if used is float or used is int else 0
	for id: String in skills:
		var points: Variant = saved.get(id)
		if (points is float or points is int) and points >= 1:
			_ranks[id] = mini(int(points), max_rank())
