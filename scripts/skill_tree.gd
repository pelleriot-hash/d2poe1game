class_name SkillTree
extends RefCounted
## The skills of one character's class, and the skill points put in them. The rules are in data/skills.json.

## A point was put in a skill, or all were taken back.
signal changed

var tabs: Array = []
## Every skill of the class by id, with the name of its tab added as "tab", and whether it is "passive".
var skills: Dictionary = {}
## The chosen subclass, or "". It has one page of its own, in the same form as a tab: { "name", "skills" }.
var subclass := ""
var subclass_page: Dictionary = {}
## How that page looks, from skills.json. Empty for the usual look.
var subclass_look: Dictionary = {}
var columns := 1
var rows := 1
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


## Adds the skills of a subclass, once and for good. Call it before `restore`.
func choose_subclass(id: String, title: String) -> void:
	if subclass != "" or id == "":
		return
	subclass = id
	var about: Dictionary = _rules.subclasses.get(id, {})
	subclass_page = { "name": title, "skills": about.get("skills", {}) }
	subclass_look = about.get("look", {})
	for skill: String in subclass_page.skills:
		skills[skill] = subclass_page.skills[skill].merged({ "tab": title, "passive": false, "subclass": true })
	changed.emit()


## The character level at which a subclass can be chosen.
func subclass_level() -> int:
	return int(_rules.subclass_level)


func can_choose_subclass() -> bool:
	return subclass == "" and _stats.level >= subclass_level()


## All pages with skills: the tabs of the class, and that of the subclass.
func pages() -> Array:
	return tabs if subclass == "" else tabs + [subclass_page]


## What a skill works at: its points, and what items add once it is learned. This can be more than `max_rank`.
func level_of(id: String) -> int:
	return rank(id) + int(_stats.worn.get("skill_levels", 0)) if rank(id) > 0 else 0


## The numbers of a skill for its tooltip: at its present level, or the first one before it is learned.
func numbers(id: String) -> PackedStringArray:
	if not skills[id].has("strike"):
		return []
	var level := maxi(1, level_of(id))
	var lines: PackedStringArray = ["", "Level %d:" % level]
	return lines + SkillNumbers.lines(skills[id].strike, level, _stats)


## The numbers of a normal attack for its tooltip.
func attack_numbers() -> PackedStringArray:
	return SkillNumbers.attack_lines(_stats)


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
	var rows_need: Array = _rules.subclass_row_levels if skills[id].get("subclass", false) else _rules.row_levels
	return int(rows_need[int(skills[id].at[1])]) + rank(id)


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


## Takes all points back, to spend them again. Returns false if there is nothing to take back.
func reset() -> bool:
	if spent_points() == 0:
		return false
	_ranks.clear()
	changed.emit()
	return true


func to_save() -> Dictionary:
	var saved: Dictionary = {}
	saved.assign(_ranks)
	return saved


## Points in skills that no longer exist can be spent again.
func restore(saved: Dictionary) -> void:
	_ranks.clear()
	for id: String in skills:
		var points: Variant = saved.get(id)
		if (points is float or points is int) and points >= 1:
			_ranks[id] = mini(int(points), max_rank())
