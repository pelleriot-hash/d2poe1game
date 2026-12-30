class_name Waypoints
extends RefCounted
## The waypoints a character has found. Those of towns are known from the start, as in Diablo 2.

signal changed

var _areas: Dictionary
var _found: Array[String] = []


## `areas` is data/areas.json. An area with "waypoint" has one: where, or true when its layout is random.
func _init(areas: Dictionary) -> void:
	_areas = areas


func is_found(area: String) -> bool:
	return has_waypoint(area) and (_areas[area].get("town", false) or area in _found)


func has_waypoint(area: String) -> bool:
	return _areas.has(area) and _areas[area].has("waypoint")


## Returns whether it is new.
func find(area: String) -> bool:
	if not has_waypoint(area) or is_found(area):
		return false
	_found.append(area)
	changed.emit()
	return true


## The areas with a waypoint of every act, in the order of areas.json.
func by_act() -> Dictionary[int, Array]:
	var acts: Dictionary[int, Array] = {}
	for area: String in _areas:
		if has_waypoint(area):
			acts.get_or_add(act_of(area), []).append(area)
	acts.sort()
	return acts


func act_of(area: String) -> int:
	return int(_areas[area].get("act", 1))


func title(area: String) -> String:
	return _areas[area].name


func to_save() -> Dictionary:
	return { "found": _found }


## Areas that aren't in the game right now are kept, in case they come back.
func restore(saved: Dictionary) -> void:
	_found.clear()
	var found: Variant = saved.get("found")
	if found is Array:
		for area: Variant in found:
			if area is String and not area in _found:
				_found.append(area)
