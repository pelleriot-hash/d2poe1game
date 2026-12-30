class_name Inventory
extends RefCounted
## What a character carries and wears, and the rules for moving it around.
## The layout is in data/inventory.json, the items are in data/items.json and
## the weapons in data/weapons.json.
## An item is a Dictionary with the "id" it has in those files.

signal changed

## The stash is not carried: it stands in town, and what is in it stays there when the character dies.
const GRIDS: Array[String] = ["bag", "charms", "stash"]
const REFUSED := -2
const EMPTY := -1
## What "requires" can ask for besides attributes.
const LEVEL := "level"

## For each grid, a list of { "item", "at" }, where "at" is its top left space.
var grids: Dictionary[String, Array] = { "bag": [], "charms": [], "stash": [] }
## Worn items by slot id.
var equipped: Dictionary[String, Dictionary] = {}
## The item on the cursor, or empty.
var held: Dictionary = {}
## The gold the character carries.
var gold := 0
var stash_gold := 0
## Saved items that have no place now, for example because the data files changed. Tried again on every load.
var lost: Array = []
var rules: Dictionary
## The character wearing it all, for what items require.
var stats: CharacterStats
var _items: Dictionary
## Where the held item was picked up: { "slot" } or { "grid", "at" }.
var _held_from: Dictionary = {}


func _init(inventory_rules: Dictionary, items: Dictionary) -> void:
	rules = inventory_rules
	_items = items


func size(grid: String) -> Vector2i:
	return Vector2i(rules[grid][0], rules[grid][1])


func data(item: Dictionary) -> Dictionary:
	return _items[item.id]


func item_size(item: Dictionary) -> Vector2i:
	var spaces: Array = data(item).size
	return Vector2i(spaces[0], spaces[1])


## The number of the item in a space, or EMPTY.
func item_at(grid: String, space: Vector2i) -> int:
	for i: int in grids[grid].size():
		var entry: Dictionary = grids[grid][i]
		if Rect2i(entry.at, item_size(entry.item)).has_point(space):
			return i
	return EMPTY


## What happens to an item put here: EMPTY when it just fits, REFUSED when it
## doesn't, or the number of the one item it would swap with.
func placing(item: Dictionary, grid: String, at: Vector2i) -> int:
	var rect := Rect2i(at, item_size(item))
	if grid == "charms" and data(item).type != "charm":
		return REFUSED
	if not Rect2i(Vector2i.ZERO, size(grid)).encloses(rect):
		return REFUSED
	var found := EMPTY
	for i: int in grids[grid].size():
		var entry: Dictionary = grids[grid][i]
		if rect.intersects(Rect2i(entry.at, item_size(entry.item))):
			if found != EMPTY:
				return REFUSED
			found = i
	return found


func slot_accepts(slot: String, item: Dictionary) -> bool:
	return rules.slots[slot].accepts == data(item).type


## Whether the character has the level and attributes an item requires. What worn items add
## counts too, except for those about to come off.
func meets_requirements(item: Dictionary, ignored_slots: Array[String] = []) -> bool:
	var needs: Dictionary = data(item).get("requires", {})
	if needs.is_empty() or item.has(AdminShop.ANY_LEVEL):
		return true
	var sum := worn_sum(ignored_slots)
	return needs.keys().all(func(id: String) -> bool:
		if id == LEVEL:
			return stats.level >= needs[id]
		return stats.attributes[id] + stats.spent[id] + sum.get(id, 0) >= needs[id])


func can_wear(slot: String, item: Dictionary) -> bool:
	return slot_accepts(slot, item) and meets_requirements(item, _leaving(slot, item))


## The worn items that come off when this one goes in a slot, the one in that slot first.
func _leaving(slot: String, item: Dictionary) -> Array[String]:
	var leaving := _conflicts(item)
	if equipped.has(slot) and not slot in leaving:
		leaving.push_front(slot)
	return leaving


## Picks up the item in a space, or puts the held one down with its top left there.
## Returns whether anything moved.
func click_grid(grid: String, at: Vector2i) -> bool:
	if held.is_empty():
		var index := item_at(grid, at)
		if index == EMPTY:
			return false
		var entry: Dictionary = grids[grid].pop_at(index)
		held = entry.item
		_held_from = { "grid": grid, "at": entry.at }
	else:
		var swap := placing(held, grid, at)
		if swap == REFUSED:
			return false
		var next: Dictionary = {} if swap == EMPTY else grids[grid].pop_at(swap).item
		grids[grid].append({ "item": held, "at": at })
		_hold_swapped(next)
	changed.emit()
	return true


## Picks up a worn item, or wears the held one. Returns whether anything moved.
func click_slot(slot: String) -> bool:
	if held.is_empty():
		if not equipped.has(slot):
			return false
		held = equipped[slot]
		equipped.erase(slot)
		_held_from = { "slot": slot }
	else:
		if not can_wear(slot, held):
			return false
		var leaving := _leaving(slot, held)
		# One item goes to the cursor. A second one needs room in the bag.
		if leaving.size() > 1:
			var second: Dictionary = equipped[leaving[1]]
			if not _put_in_bag(second):
				return false
		var next: Dictionary = {} if leaving.is_empty() else equipped[leaving[0]]
		for id: String in leaving:
			equipped.erase(id)
		equipped[slot] = held
		_hold_swapped(next)
	changed.emit()
	return true


## Puts the held item back where it came from, or else in the bag. Returns false if there is no room.
func put_away() -> bool:
	if held.is_empty():
		return true
	if _held_from.has("slot") and not equipped.has(_held_from.slot) and _conflicts(held).is_empty():
		equipped[_held_from.slot] = held
	elif _held_from.has("grid") and placing(held, _held_from.grid, _held_from.at) == EMPTY:
		grids[_held_from.grid].append({ "item": held, "at": _held_from.at })
	elif not _put_in_bag(held):
		return false
	_hold_swapped({})
	changed.emit()
	return true


## Puts a new item in the bag and changes the gold, or returns false if there is no room.
func add(item: Dictionary, gold_change: int) -> bool:
	if not _put_in_bag(item):
		return false
	gold += gold_change
	changed.emit()
	return true


## Moves an item to the first free place in another grid. Returns false if there is no room.
func move(from: String, index: int, to: String) -> bool:
	if not _put_in(to, grids[from][index].item):
		return false
	grids[from].remove_at(index)
	changed.emit()
	return true


## How much gold can go in the stash now.
func most_to_stash() -> int:
	return clampi(int(rules.stash_gold) - stash_gold, 0, gold)


## How much gold can come out of the stash now, for a character who can carry `most_carried`.
func most_from_stash(most_carried: int) -> int:
	return clampi(most_carried - gold, 0, stash_gold)


## Puts gold in the stash, or takes it out when the amount is below 0.
func stash_away(amount: int) -> void:
	amount = clampi(amount, -stash_gold, gold)
	gold -= amount
	stash_gold += amount
	changed.emit()


## Only for testing: puts a new weapon in the hand, whatever it requires. The one that was tried
## before it is gone, and anything else that was worn goes to the bag. Returns false if there is no room.
func try_out(id: String) -> bool:
	var item := { "id": id, "test": true }
	var slot: String = rules.slots.keys().filter(slot_accepts.bind(item))[0]
	for worn: String in _leaving(slot, item):
		if not equipped[worn].has("test") and not _put_in_bag(equipped[worn]):
			return false
		equipped.erase(worn)
	equipped[slot] = item
	changed.emit()
	return true


## Removes an item from a grid and changes the gold.
func take(grid: String, index: int, gold_change: int) -> void:
	grids[grid].remove_at(index)
	gold += gold_change
	changed.emit()


## Removes the item on the cursor and changes the gold.
func take_held(gold_change: int) -> void:
	_hold_swapped({})
	gold += gold_change
	changed.emit()


## What all worn items add together, such as { "armour": 5 }.
func worn_sum(ignored_slots: Array[String] = []) -> Dictionary:
	var sum := {}
	for slot: String in equipped:
		if slot in ignored_slots:
			continue
		var adds: Dictionary = data(equipped[slot]).get("adds", {})
		for id: String in adds:
			sum[id] = sum.get(id, 0) + int(adds[id])
	return sum


## The class, damage and speed of the worn weapon, as CharacterStats.wear takes them. Empty without one.
func worn_weapon() -> Dictionary:
	var found := {}
	for item: Dictionary in equipped.values():
		var about := data(item)
		if about.type != "weapon":
			continue
		found["class"] = about.weapon_class
		if about.has("damage"):
			found["damage"] = about.damage
		if about.has("damage_from"):
			found["damage_from"] = about.damage_from
		if about.has("attack_speed"):
			found["speed"] = rules.attack_speeds[about.attack_speed].multiplier
	return found


## The data of the worn weapon, for showing it in the hand. Empty without one.
func held_weapon() -> Dictionary:
	for item: Dictionary in equipped.values():
		if data(item).type == "weapon":
			return data(item)
	return {}


## The slot of a worn two-handed weapon, or "".
func two_handed_slot() -> String:
	for slot: String in equipped:
		if data(equipped[slot]).get("two_handed", false):
			return slot
	return ""


## The lines shown when the cursor is on an item.
func describe(item: Dictionary) -> String:
	var about := data(item)
	var lines: PackedStringArray = [about.name]
	if about.has("weapon_class"):
		lines.append(_kind_of(about))
	if about.has("damage"):
		lines.append("Damage: %d-%d" % about.damage)
	if about.has("attack_speed"):
		var speed: Dictionary = rules.attack_speeds[about.attack_speed]
		lines.append("Attack speed: %s (x%.2f)" % [speed.name, speed.multiplier])
	if about.has("reach"):
		lines.append("%s: %s" % ["Range" if about.has("projectile") else "Reach", String.num(about.reach, 2)])
	var adds: Dictionary = about.get("adds", {})
	for id: String in adds:
		if id == CharacterStats.MOVE_PENALTY:
			lines.append("Movement speed: -%d%%" % adds[id])
			continue
		var percent := id in CharacterStats.BONUSES and not id in CharacterStats.PLAIN_BONUSES
		lines.append("%s: %d%s" % [id.capitalize(), adds[id], "%" if percent else ""])
	var needs: Dictionary = about.get("requires", {})
	for id: String in needs:
		lines.append("Requires level %d" % needs[id] if id == LEVEL else "Requires %d %s" % [needs[id], id])
	if item.has(AdminShop.ANY_LEVEL):
		lines.append("Test item: can be worn anyway")
	return "\n".join(lines)


## Such as "Two-handed axe", "Bow, two-handed" or "Sceptre (mace class)".
static func _kind_of(about: Dictionary) -> String:
	var hands := "two-handed" if about.get("two_handed", false) else "one-handed"
	var kind: String = about.get("type_name", "%s %s" % [hands.capitalize(), about.weapon_class])
	if about.get("two_handed", false) and not "-handed" in kind:
		kind += ", " + hands
	return kind if about.weapon_class in kind.to_lower() else "%s (%s class)" % [kind, about.weapon_class]


## What a new character has, from "starting_equipment" and "starting_bag" in classes.json.
func start_with(class_data: Dictionary) -> void:
	var worn: Dictionary = class_data.get("starting_equipment", {})
	for slot: String in worn:
		equipped[slot] = { "id": worn[slot] }
	for id: String in class_data.get("starting_bag", []):
		_put_in_bag({ "id": id })


func to_save() -> Dictionary:
	var saved := { "equipped": equipped, "held": held, "lost": lost, "gold": gold, "stash_gold": stash_gold }
	for grid: String in GRIDS:
		saved[grid] = grids[grid].map(func(entry: Dictionary) -> Dictionary:
			return { "item": entry.item, "at": [entry.at.x, entry.at.y] })
	return saved


## Loads what `to_save` made. Anything that no longer fits goes to the bag, or to `lost`.
func restore(saved: Dictionary) -> void:
	# Characters from before there was gold keep what the inventory was given.
	if saved.get("gold") is float:
		gold = maxi(0, int(saved.gold))
	if saved.get("stash_gold") is float:
		stash_gold = maxi(0, int(saved.stash_gold))
	var homeless: Array = []
	for grid: String in GRIDS:
		grids[grid].clear()
		for entry: Variant in _list(saved.get(grid)):
			if not entry is Dictionary or not _is_item(entry.get("item")):
				continue
			var at: Array = _list(entry.get("at"))
			var known := _items.has(entry.item.id) and at.size() == 2 and at[0] is float and at[1] is float
			if known and placing(entry.item, grid, Vector2i(at[0], at[1])) == EMPTY:
				grids[grid].append({ "item": entry.item, "at": Vector2i(at[0], at[1]) })
			elif grid == "stash" and _items.has(entry.item.id) and _put_in(grid, entry.item):
				pass
			else:
				homeless.append(entry.item)
	equipped.clear()
	var worn: Variant = saved.get("equipped")
	if worn is Dictionary:
		for slot: String in worn:
			var item: Variant = worn[slot]
			if not _is_item(item):
				continue
			if _items.has(item.id) and rules.slots.has(slot) and slot_accepts(slot, item) and _conflicts(item).is_empty():
				equipped[slot] = item
			else:
				homeless.append(item)
	held = {}
	_held_from = {}
	if _is_item(saved.get("held")):
		if _items.has(saved.held.id):
			held = saved.held
		else:
			homeless.append(saved.held)
	homeless.append_array(_list(saved.get("lost")).filter(_is_item))
	lost = homeless.filter(func(item: Dictionary) -> bool: return not _items.has(item.id) or not _put_in_bag(item))


## The worn items that can't stay when this one is worn: a two-handed weapon
## leaves no hand for a shield.
func _conflicts(item: Dictionary) -> Array[String]:
	var found: Array[String] = []
	for slot: String in equipped:
		var other := data(equipped[slot])
		if (data(item).get("two_handed", false) and other.type == "shield") \
				or (data(item).type == "shield" and other.get("two_handed", false)):
			found.append(slot)
	return found


func _hold_swapped(next: Dictionary) -> void:
	held = next
	_held_from = {}


func _put_in_bag(item: Dictionary) -> bool:
	return _put_in("bag", item)


func _put_in(grid: String, item: Dictionary) -> bool:
	for x: int in size(grid).x:
		for y: int in size(grid).y:
			if placing(item, grid, Vector2i(x, y)) == EMPTY:
				grids[grid].append({ "item": item, "at": Vector2i(x, y) })
				return true
	return false


static func _list(value: Variant) -> Array:
	return value if value is Array else []


static func _is_item(value: Variant) -> bool:
	return value is Dictionary and value.get("id") is String
