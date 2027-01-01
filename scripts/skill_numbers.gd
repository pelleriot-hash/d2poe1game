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


## The numbers at one level, for a tooltip.
static func lines(about: Dictionary, level: int, stats: CharacterStats) -> PackedStringArray:
	var now := strike(about, level, stats)
	return PackedStringArray([
		"+%d%% attack rating" % now.attack_rating,
		"%d%% of %s damage becomes %s" % [now.convert.percent, now.convert.from, now.convert.to],
		"Pulses %s times a minute for %s s after a hit" % [StatWindow._per_minute(1.0 / now.every), StatWindow._whole(now.seconds)],
		"A pulse does %d%% weapon damage" % now.damage,
		"Radius: %.1f tiles" % now.radius,
		"%d%% chance to chill: %s%% slower for %s s" % [now.chill.chance, StatWindow._whole(now.chill.slow), StatWindow._whole(now.chill.seconds)],
	]) + PackedStringArray(_strike_damage(now, stats))


## The damage of one hit by type, as { type: [lowest, highest] }, before any critical hit.
static func damage_ranges(stats: CharacterStats, left := false) -> Dictionary:
	var elements: Dictionary = stats.in_hand(left).get("elements", {})
	var physical := stats.damage(left)
	var found := {}
	for element: String in elements:
		var part := Vector2(elements[element][0], elements[element][1])
		physical -= part
		found[element] = part
	found["physical"] = physical
	return found


## One hit, the hands taking turns: { "types": { type: Vector2 }, "critical": chance in percent,
## "average": the damage of a hit, critical hits counted in }. `convert` as in `converted`.
static func _hit(stats: CharacterStats, convert: Dictionary = {}) -> Dictionary:
	var types := {}
	var average := 0.0
	var critical := 0.0
	for left: bool in [false, true]:
		var ranges := damage_ranges(stats, left)
		if not convert.is_empty():
			# Vector2 holds the lowest and the highest, and both are converted alike.
			var low := {}
			var high := {}
			for type: String in ranges:
				low[type] = ranges[type].x
				high[type] = ranges[type].y
			low = converted(low, convert)
			high = converted(high, convert)
			ranges = {}
			for type: String in low:
				ranges[type] = Vector2(low[type], high[type])
		var chance := stats.critical_chance(left)
		var times := 1.0 + chance / 100.0 * (stats.critical_multiplier() - 1.0)
		for type: String in ranges:
			types[type] = types.get(type, Vector2.ZERO) + ranges[type] / 2.0
			average += (ranges[type].x + ranges[type].y) / 4.0 * times
		critical += chance / 2.0
	return { "types": types, "critical": critical, "average": average }


## "1-3 physical, 2-5 cold", the biggest first, leaving out what does nothing.
static func _by_type(types: Dictionary, times := 1.0) -> String:
	var found: PackedStringArray = []
	var order := types.keys()
	order.sort_custom(func(a: String, b: String) -> bool: return types[a].y > types[b].y)
	for type: String in order:
		if roundi(types[type].y * times) > 0:
			found.append("%s-%s %s" % [StatWindow._whole(types[type].x * times), StatWindow._whole(types[type].y * times), type])
	return "  " + ", ".join(found)


## "Critical hits: 5% chance, 150% damage".
static func _critical_line(stats: CharacterStats, chance: float) -> String:
	return "Critical hits: %s%% chance, %s%% damage" % [StatWindow._whole(chance), StatWindow._whole(stats.critical_multiplier() * 100.0)]


static func _total(types: Dictionary) -> Vector2:
	var sum := Vector2.ZERO
	for type: String in types:
		sum += types[type]
	return sum


## Damage per second of attacks with a hit of this average, against an enemy of the character's level.
static func _per_second(stats: CharacterStats, average: float, raised := 0) -> float:
	return average * stats.attacks_per_second() * Defence.chance_to_hit_equal(stats, raised) / 100.0


## The numbers of a normal attack, for its tooltip.
static func attack_lines(stats: CharacterStats) -> PackedStringArray:
	var hit := _hit(stats)
	var total := _total(hit.types)
	var lines: PackedStringArray = ["DPS: %s" % StatWindow._whole(_per_second(stats, hit.average)),
			"Damage per hit: %s-%s" % [StatWindow._whole(total.x), StatWindow._whole(total.y)]]
	lines.append(_by_type(hit.types))
	lines.append("Attacks per minute: %s" % StatWindow._per_minute(stats.attacks_per_second()))
	lines.append(_critical_line(stats, hit.critical))
	lines.append("Attack rating: %d" % stats.accuracy())
	lines.append("Chance to hit: %d%% (enemy of your level)" % Defence.chance_to_hit_equal(stats))
	return lines


## The damage of a strike and its pulses with the weapons in hand, and what that makes per second.
static func _strike_damage(now: Dictionary, stats: CharacterStats) -> Array:
	if stats.in_hand(false).has("projectile") or stats.in_hand(true).has("projectile"):
		return ["", "Needs a melee weapon"]
	var hit := _hit(stats, now.convert)
	var strike := _total(hit.types)
	var part: float = now.damage / 100.0
	# Every pulse does at least 1.
	var pulse_average := maxf(1.0, hit.average * part)
	var strike_dps := _per_second(stats, hit.average, now.attack_rating)
	# The pulses go on as long as the attacks do, and can't miss.
	var pulse_dps: float = pulse_average / now.every
	var lines := ["", "DPS per enemy: %s (strike %s, pulses %s)" % [StatWindow._whole(strike_dps + pulse_dps), StatWindow._whole(strike_dps), StatWindow._whole(pulse_dps)],
			"Strike damage: %s-%s" % [StatWindow._whole(strike.x), StatWindow._whole(strike.y)]]
	lines.append(_by_type(hit.types))
	lines.append("Pulse damage: %s-%s" % [StatWindow._whole(maxf(1.0, strike.x * part)), StatWindow._whole(maxf(1.0, strike.y * part))])
	lines.append(_by_type(hit.types, part))
	lines.append("Attacks per minute: %s" % StatWindow._per_minute(stats.attacks_per_second()))
	lines.append(_critical_line(stats, hit.critical))
	lines.append("Chance to hit: %d%% (enemy of your level)" % Defence.chance_to_hit_equal(stats, now.attack_rating))
	return lines
