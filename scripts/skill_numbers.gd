class_name SkillNumbers
extends RefCounted
## What a skill does at each level, from its "strike" block in data/skills.json. Levels above 20 keep improving it.

## The level that the second number of a range in the file is for. The first is for level 1.
const FULL_LEVEL := 20


## A blow that leaves a pulsing buff behind, at one level:
## - "attack_rating": how many percent it is raised by
## - "convert": as in the file, see `converted`
## - "seconds", how long the pulses go on, and "every", the seconds between them
## - "damage": the percentage of the weapon's damage that a pulse does
## - "radius": of the circle, in tiles
## - "chill": { "chance", "slow", "seconds" }, the first two in percent
static func strike(about: Dictionary, level: int, stats: CharacterStats) -> Dictionary:
	var pulse: Dictionary = about.pulse
	var chill: Dictionary = about.chill.duplicate()
	chill.slow *= stats.debuff_multiplier()
	return {
		"attack_rating": _growing(about.attack_rating, level),
		"convert": about.convert,
		"seconds": pulse.seconds,
		# The pulses for each second grow evenly. If the pause shrank evenly, it would be gone at level 45.
		"every": 1.0 / _between([1.0 / pulse.every[0], 1.0 / pulse.every[1]], level),
		"damage": roundi(_between(pulse.damage, level)),
		# As in Path of Exile, the modifier counts for the area and not for its width.
		"radius": pulse.radius * sqrt(stats.multiplier("area_of_effect")),
		"chill": chill,
	}


static func _between(ends: Array, level: int) -> float:
	return ends[0] + (ends[1] - ends[0]) * (level - 1) / float(FULL_LEVEL - 1)


## Starts at "first". The next level adds "step", and each one after that "growth" more than the one before.
static func _growing(rule: Dictionary, level: int) -> int:
	var steps := level - 1
	return roundi(rule.first + rule.step * steps + rule.growth * steps * (steps - 1) / 2.0)


## Turns a part of one type of damage into another. `damages` is damage by type.
static func converted(damages: Dictionary, rule: Dictionary) -> Dictionary:
	var found := damages.duplicate()
	var part: float = damages.get(rule.from, 0.0) * rule.percent / 100.0
	found[rule.from] = damages.get(rule.from, 0.0) - part
	found[rule.to] = damages.get(rule.to, 0.0) + part
	return found


## 5.0 is "5" and 10.75 is "10.8".
static func _short(number: float) -> String:
	return ("%.1f" % number).trim_suffix(".0")


## The numbers at one level, for a tooltip.
static func lines(about: Dictionary, level: int, stats: CharacterStats) -> PackedStringArray:
	var now := strike(about, level, stats)
	return [
		"+%d%% attack rating" % now.attack_rating,
		"%d%% of %s damage becomes %s" % [now.convert.percent, now.convert.from, now.convert.to],
		"Pulses every %.2f s for %s s after a hit" % [now.every, _short(now.seconds)],
		"A pulse does %d%% weapon damage" % now.damage,
		"Radius: %.1f tiles" % now.radius,
		"%d%% chance to chill: %s%% slower for %s s" % [now.chill.chance, _short(now.chill.slow), _short(now.chill.seconds)],
	]
