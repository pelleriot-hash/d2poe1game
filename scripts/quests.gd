class_name Quests
extends RefCounted
## Which quests a character has taken, how far each one is, and which are done.
## The quests themselves are in data/quests.json. A new quest is offered until it is taken.

enum { NEW, ACTIVE, READY, DONE }

## Something about a quest changed: it was taken, got further or was handed in.
signal changed
signal progressed(id: String)
## The reward is due now.
signal completed(id: String)

var data: Dictionary
## The quests that were taken, by id: { "cleared": bool, "done": bool }.
var _taken: Dictionary[String, Dictionary] = {}
## How many character resets have been used up.
var resets_used := 0
## How many monsters live in each area visited since the game was entered. Not saved: they are back next time.
var _left: Dictionary[String, int] = {}


func _init(quests: Dictionary) -> void:
	data = quests


func state(id: String) -> int:
	if not id in _taken:
		return NEW
	if _taken[id].done:
		return DONE
	return READY if _taken[id].cleared else ACTIVE


## The monsters still to be slain for a quest, or -1 when its area hasn't been visited.
func remaining(id: String) -> int:
	return _left.get(data[id].goal.clear, -1)


## Everything that finished quests have given of one kind, such as "skill_points".
func reward_total(kind: String) -> int:
	var sum := 0
	for id: String in _taken:
		if _taken[id].done:
			sum += int(data[id].rewards.get(kind, 0))
	return sum


func resets_left() -> int:
	return maxi(0, reward_total("resets") - resets_used)


func use_reset() -> void:
	resets_used += 1
	changed.emit()


## Whether the quest is there to be had. "after" lists the quests that have to be done first.
func is_open(id: String) -> bool:
	return data[id].get("after", []).all(func(other: String) -> bool: return state(other) == DONE)


## The quests someone has something to say about, in the order of the file.
func of_giver(npc_id: String) -> Array[String]:
	var found: Array[String] = []
	for id: String in data:
		if data[id].giver == npc_id and state(id) != DONE and is_open(id):
			found.append(id)
	return found


## Whether someone has a new quest, or one to hand in.
func wants_player(npc_id: String) -> bool:
	return of_giver(npc_id).any(func(id: String) -> bool: return state(id) in [NEW, READY])


## The quests that were taken, in the order of the file.
func taken() -> Array[String]:
	var found: Array[String] = []
	for id: String in data:
		if id in _taken:
			found.append(id)
	return found


## Chooses a quest with its giver: takes a new one, or hands in one that is ready.
## Returns what the giver says to that.
func speak(id: String) -> String:
	var texts: Dictionary = data[id].texts
	match state(id):
		NEW:
			# Cleared before it was asked for counts too.
			_taken[id] = { "cleared": remaining(id) == 0, "done": false }
			changed.emit()
			return texts.offer
		READY:
			_taken[id].done = true
			changed.emit()
			completed.emit(id)
			return texts.reward
	return texts.progress


## Call this with the number of living monsters, when an area is entered and whenever one dies.
func count_left(area_id: String, living: int) -> void:
	if _left.get(area_id, -1) == living:
		return
	_left[area_id] = living
	for id: String in _taken:
		if data[id].goal.clear != area_id or state(id) != ACTIVE:
			continue
		if living == 0:
			_taken[id].cleared = true
		changed.emit()
		progressed.emit(id)


func to_save() -> Dictionary:
	return { "taken": _taken, "resets_used": resets_used }


## Loads what `to_save` made. Quests that no longer exist, and anything that makes no sense, are left out.
func restore(saved: Dictionary) -> void:
	_taken.clear()
	var used: Variant = saved.get("resets_used")
	resets_used = maxi(0, int(used)) if used is float or used is int else 0
	var from: Variant = saved.get("taken")
	if not from is Dictionary:
		return
	for id: Variant in from:
		var entry: Variant = from[id]
		if not data.has(id) or not entry is Dictionary:
			continue
		_taken[id] = { "cleared": entry.get("cleared") == true, "done": entry.get("done") == true }


static func validate(quests: Dictionary, npcs: Dictionary, areas: Dictionary) -> PackedStringArray:
	var found: PackedStringArray = []
	for id: String in quests:
		var where := "quests.json: " + id
		var quest: Variant = quests[id]
		if not quest is Dictionary or not quest.get("name") is String or not npcs.has(quest.get("giver")):
			found.append("%s needs a \"name\", and a \"giver\" from npcs.json." % where)
			continue
		var wanted: Variant = quest.get("goal")
		if not wanted is Dictionary or not areas.has(wanted.get("clear")) or not wanted.get("text") is String:
			found.append("%s: \"goal\" needs \"clear\", an area from areas.json, and a \"text\"." % where)
		var texts: Variant = quest.get("texts")
		if not texts is Dictionary or not ["offer", "progress", "reward"].all(func(key: String) -> bool: return texts.get(key) is String):
			found.append("%s: \"texts\" needs \"offer\", \"progress\" and \"reward\"." % where)
		var rewards: Variant = quest.get("rewards")
		if not rewards is Dictionary or not rewards.keys().all(func(key: String) -> bool: return key in ["xp", "gold", "skill_points", "resets"] and rewards[key] is float and rewards[key] >= 0):
			found.append("%s: \"rewards\" can have \"xp\", \"gold\", \"skill_points\" and \"resets\", as numbers." % where)
		for other: Variant in quest.get("after", []):
			if not quests.has(other):
				found.append("%s: \"after\" names a quest that doesn't exist." % where)
	return found
