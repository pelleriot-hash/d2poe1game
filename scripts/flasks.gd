class_name Flasks
extends RefCounted
## Drinking and refilling the worn flasks. The rules and the flasks are in data/flasks.json.
## They work as in Path of Exile 1: a drink uses charges and recovers life or mana over a few seconds, until the
## character is full. Drinks of the same kind wait for each other, the fastest first. Kills give charges, and a town refills.
## The charges are in the item itself, as "charges", but only while it is worn or on the cursor.

## What works has changed, and with it perhaps what `adds` returns.
signal changed

const KINDS: Array[String] = ["life", "mana"]
const PICTURES := "res://assets/flasks/%s.png"

var in_town := false
## Every drink that isn't used up: { "item", "kind", "left", "rate" }, with the rate per second.
var working: Array[Dictionary] = []
var _rules: Dictionary
var _inventory: Inventory
var _stats: CharacterStats
## The parts of a point that were recovered, but were too small to count yet.
var _parts: Dictionary[String, float] = { "life": 0.0, "mana": 0.0 }


func _init(rules: Dictionary, inventory: Inventory, stats: CharacterStats, town: bool) -> void:
	_rules = rules
	_inventory = inventory
	_stats = stats
	in_town = town
	if not inventory.got_flasks:
		_give_first()
	# The game always begins with full flasks.
	refill()


## New characters, and those from before there were flasks, get their first ones.
func _give_first() -> void:
	_inventory.got_flasks = true
	for slot: String in _rules.starting:
		if not _inventory.equipped.has(slot):
			_inventory.equipped[slot] = { "id": _rules.starting[slot] }


## The flask slots, in the order of their keys.
func slots() -> Array[String]:
	var found: Array[String] = []
	for slot: String in _inventory.rules.slots:
		if _inventory.rules.slots[slot].accepts == "flask":
			found.append(slot)
	return found


## The flask in a slot, or empty.
func at(slot: String) -> Dictionary:
	return _inventory.equipped.get(slot, {})


## What a flask does with its modifiers, as ItemModifiers.flask says it.
func numbers(item: Dictionary) -> Dictionary:
	return _inventory.modifiers.flask(item, _inventory.data(item))


## Why nothing can be drunk from a slot, or "" if it can.
func problem(slot: String) -> String:
	var item := at(slot)
	if item.is_empty():
		return "No flask there"
	if _stats.life <= 0:
		return "Too late"
	var about := numbers(item)
	if item.get("charges", 0) < about.use:
		return "Not enough charges"
	if _is_full(about.kind):
		return "%s is full" % about.kind.capitalize()
	return ""


## Drinks from the flask in a slot. Returns whether that was possible.
func drink(slot: String) -> bool:
	if problem(slot) != "":
		return false
	var item := at(slot)
	var about := numbers(item)
	item.charges -= about.use
	var at_once: float = about.recovers * about.instant / 100.0
	_recover(about.kind, at_once)
	var rest: float = about.recovers - at_once
	if rest > 0.0 and not _is_full(about.kind):
		working.append({ "item": item, "kind": about.kind, "left": rest, "rate": about.recovers / about.seconds })
	changed.emit()
	return true


## Call this every frame.
func advance(delta: float) -> void:
	if in_town:
		for slot: String in slots():
			if not at(slot).is_empty():
				_add_charges(at(slot), numbers(at(slot)).charges * delta / _rules.town_refill_seconds)
	if working.is_empty():
		return
	if _stats.life <= 0:
		stop()
		return
	var before := working.size()
	for kind: String in KINDS:
		var time := delta
		while time > 0.0:
			var now := working_now(kind)
			if now.is_empty():
				break
			var amount := minf(now.left, now.rate * time)
			time -= amount / now.rate
			now.left -= amount
			_recover(kind, amount)
			if now.left <= 0.0001:
				_forget(now)
			if _is_full(kind):
				working = working.filter(func(drunk: Dictionary) -> bool: return drunk.kind != kind)
				_parts[kind] = 0.0
			if amount <= 0.0:
				break
	if working.size() != before:
		changed.emit()


## The drink that recovers life or mana at this moment, or empty. The others of its kind wait.
func working_now(kind: String) -> Dictionary:
	var found := {}
	for drunk: Dictionary in working:
		if drunk.kind == kind and (found.is_empty() or drunk.rate > found.rate):
			found = drunk
	return found


func is_working(item: Dictionary) -> bool:
	return working.any(func(drunk: Dictionary) -> bool: return is_same(drunk.item, item))


## Ends everything that was drunk, for when the character dies.
func stop() -> void:
	working.clear()
	for kind: String in KINDS:
		_parts[kind] = 0.0
	changed.emit()


## Call this when the character kills something, with its rarity.
func gain_from_kill(rarity := "normal") -> void:
	for slot: String in slots():
		if not at(slot).is_empty():
			_add_charges(at(slot), _rules.kill_charges.get(rarity, 1.0) * (1.0 + numbers(at(slot)).gain / 100.0))


## Fills all worn flasks.
func refill() -> void:
	for slot: String in slots():
		if not at(slot).is_empty():
			at(slot).charges = float(numbers(at(slot)).charges)


## Call this when the inventory changed. A flask that is put on starts full in a town and empty anywhere else, so that
## carrying many full ones is no use. One that is taken off stops working.
func check_worn() -> void:
	for slot: String in slots():
		var item := at(slot)
		if not item.is_empty() and not item.has("charges"):
			item.charges = float(numbers(item).charges) if in_town else 0.0
	working = working.filter(func(drunk: Dictionary) -> bool:
		return _inventory.equipped.values().any(func(item: Dictionary) -> bool: return is_same(item, drunk.item)))


## What the working flasks add to the character, such as { "move_speed": 10 }. The same bonus from two flasks counts once.
func adds() -> Dictionary:
	var sum := {}
	for drunk: Dictionary in working:
		var gives: Dictionary = _inventory.modifiers.while_working(drunk.item)
		for stat: String in gives:
			sum[stat] = maxi(sum.get(stat, 0), gives[stat])
	return sum


func _add_charges(item: Dictionary, amount: float) -> void:
	item.charges = minf(item.get("charges", 0.0) + amount, numbers(item).charges)


func _is_full(kind: String) -> bool:
	return _stats.life >= _stats.max_life() if kind == "life" else _stats.mana >= _stats.max_mana()


func _recover(kind: String, amount: float) -> void:
	_parts[kind] += amount
	# The tiny extra keeps a sum like 59.9999999 from losing a point.
	var whole := int(_parts[kind] + 0.0001)
	_parts[kind] -= whole
	if kind == "life":
		_stats.life = mini(_stats.life + whole, _stats.max_life())
	else:
		_stats.mana = mini(_stats.mana + whole, _stats.max_mana())


func _forget(drunk: Dictionary) -> void:
	working = working.filter(func(other: Dictionary) -> bool: return not is_same(other, drunk))


## Every flask in data/flasks.json as an item, by id.
static func items_of(rules: Dictionary) -> Dictionary:
	var items := {}
	for kind: String in rules.kinds:
		for id: String in rules.kinds[kind].flasks:
			var item: Dictionary = rules.kinds[kind].flasks[id].duplicate()
			item.merge({ "type": "flask", "type_name": rules.kinds[kind].name, "flask": kind, "size": rules.size, "icon": PICTURES % id })
			items[id] = item
	return items


## Checks what `items_of` needs and the rules. The items themselves are checked with all other items.
static func validate(rules: Dictionary, other_items: Dictionary) -> PackedStringArray:
	var found: PackedStringArray = []
	var above := func(value: Variant) -> bool: return value is float and value > 0
	var kills: Variant = rules.get("kill_charges")
	if not kills is Dictionary or not kills.values().all(above):
		found.append("flasks.json: \"kill_charges\" must say how many charges a kill of each rarity gives, like { \"normal\": 1 }.")
	if not above.call(rules.get("town_refill_seconds")):
		found.append("flasks.json: \"town_refill_seconds\" must be a number above 0.")
	var kinds: Variant = rules.get("kinds")
	if not kinds is Dictionary or not kinds.keys().all(func(kind: String) -> bool: return kind in KINDS) or not rules.get("size") is Array:
		found.append("flasks.json needs a \"size\", and \"kinds\" with only \"life\" and \"mana\".")
		return found
	var ids: Array = []
	for kind: String in kinds:
		if not kinds[kind] is Dictionary or not kinds[kind].get("name") is String or not kinds[kind].get("flasks") is Dictionary:
			found.append("flasks.json: %s needs a \"name\" and a \"flasks\" { } block." % kind)
			continue
		for id: String in kinds[kind].flasks:
			var about: Variant = kinds[kind].flasks[id]
			if not about is Dictionary or not ["recovers", "seconds", "charges", "per_drink"].all(func(key: String) -> bool: return above.call(about.get(key))):
				found.append("flasks.json: %s needs \"recovers\", \"seconds\", \"charges\" and \"per_drink\", all above 0." % id)
			elif about.per_drink > about.charges:
				found.append("flasks.json: %s uses more charges than it holds." % id)
			if id in ids or other_items.has(id):
				found.append("flasks.json: %s: there is already an item with this id." % id)
			ids.append(id)
	var first: Variant = rules.get("starting")
	if not first is Dictionary or not first.values().all(func(id: Variant) -> bool: return id in ids):
		found.append("flasks.json: \"starting\" must name the flask in each slot, like { \"flask_1\": \"small_life_flask\" }.")
	return found
