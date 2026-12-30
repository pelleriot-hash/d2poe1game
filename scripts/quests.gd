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
## The quests that were taken, by id: { "count": int, "done": bool }.
var _taken: Dictionary[String, Dictionary] = {}


func _init(quests: Dictionary) -> void:
	data = quests


func state(id: String) -> int:
	if not id in _taken:
		return NEW
	if _taken[id].done:
		return DONE
	return READY if count(id) >= goal(id) else ACTIVE


func count(id: String) -> int:
	return _taken[id].count if id in _taken else 0


func goal(id: String) -> int:
	return int(data[id].goal.kill)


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
			_taken[id] = { "count": 0, "done": false }
			changed.emit()
			return texts.offer
		READY:
			_taken[id].done = true
			changed.emit()
			completed.emit(id)
			return texts.reward
	return texts.progress


## Call this for every monster that dies.
func killed(monster_id: String, area_id: String) -> void:
	for id: String in _taken:
		var wanted: Dictionary = data[id].goal
		if state(id) != ACTIVE or wanted.get("area", area_id) != area_id or wanted.get("monster", monster_id) != monster_id:
			continue
		_taken[id].count += 1
		changed.emit()
		progressed.emit(id)


func to_save() -> Dictionary:
	return { "taken": _taken }


## Loads what `to_save` made. Quests that no longer exist, and anything that makes no sense, are left out.
func restore(saved: Dictionary) -> void:
	_taken.clear()
	var from: Variant = saved.get("taken")
	if not from is Dictionary:
		return
	for id: Variant in from:
		var entry: Variant = from[id]
		if not data.has(id) or not entry is Dictionary:
			continue
		var number: Variant = entry.get("count")
		_taken[id] = { "count": clampi(int(number) if number is float or number is int else 0, 0, goal(id)), "done": entry.get("done") == true }


static func validate(quests: Dictionary, npcs: Dictionary, areas: Dictionary, monsters: Dictionary) -> PackedStringArray:
	var found: PackedStringArray = []
	for id: String in quests:
		var where := "quests.json: " + id
		var quest: Variant = quests[id]
		if not quest is Dictionary or not quest.get("name") is String or not npcs.has(quest.get("giver")):
			found.append("%s needs a \"name\", and a \"giver\" from npcs.json." % where)
			continue
		var wanted: Variant = quest.get("goal")
		if not wanted is Dictionary or not wanted.get("kill") is float or wanted.kill < 1 or not wanted.get("text") is String:
			found.append("%s: \"goal\" needs \"kill\", a number of at least 1, and a \"text\"." % where)
		else:
			if wanted.has("area") and not areas.has(wanted.area):
				found.append("%s: \"area\" does not match any area in areas.json." % where)
			if wanted.has("monster") and not monsters.has(wanted.monster):
				found.append("%s: \"monster\" does not match any monster in monsters.json." % where)
		var texts: Variant = quest.get("texts")
		if not texts is Dictionary or not ["offer", "progress", "reward"].all(func(key: String) -> bool: return texts.get(key) is String):
			found.append("%s: \"texts\" needs \"offer\", \"progress\" and \"reward\"." % where)
		var rewards: Variant = quest.get("rewards")
		if not rewards is Dictionary or not rewards.keys().all(func(key: String) -> bool: return key in ["xp", "gold"] and rewards[key] is float and rewards[key] >= 0):
			found.append("%s: \"rewards\" can have \"xp\" and \"gold\", as numbers." % where)
		for other: Variant in quest.get("after", []):
			if not quests.has(other):
				found.append("%s: \"after\" names a quest that doesn't exist." % where)
	return found
