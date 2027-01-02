class_name Inventory
extends RefCounted
## What a character carries and wears, and the rules for moving it around.
## The layout is in data/inventory.json, the items are in data/items.json, the
## weapons in data/weapons.json, the armour in data/armour.json and the flasks in data/flasks.json.
## An item is a Dictionary with the "id" it has in those files.

signal changed
## Started or stopped choosing an item to identify.
signal reading_changed

## The stash is not carried: it stands in town, and what is in it stays there when the character dies.
const GRIDS: Array[String] = ["bag", "charms", "stash"]
const REFUSED := -2
const EMPTY := -1
## What "requires" can ask for besides attributes.
const LEVEL := "level"
const SHIELD := "shield"
## Arrows or bolts, worn in the shield slot. They never run out.
const QUIVER := "quiver"
## The projectiles that need a quiver.
const AMMUNITION: Array[String] = ["arrow", "bolt"]
## What scrolls and books do.
const USES: Array[String] = ["identify", "town_portal", "reset_skills"]
const UNIDENTIFIED_COLOR := Color(0.9, 0.3, 0.24)
const TEXT_COLOR := Color(0.86, 0.83, 0.76)
const MODIFIED_COLOR := Color(0.56, 0.62, 1.0)
const QUIET_COLOR := Color(0.55, 0.52, 0.47)
const FLAVOUR_COLOR := Color(0.8, 0.52, 0.32)
const ELEMENT_COLORS := { "fire": Color(0.95, 0.5, 0.34), "cold": Color(0.55, 0.75, 1.0), "lightning": Color(0.96, 0.88, 0.42) }

## For each grid, a list of { "item", "at" }, where "at" is its top left space.
var grids: Dictionary[String, Array] = { "bag": [], "charms": [], "stash": [] }
## Worn items by slot id.
var equipped: Dictionary[String, Dictionary] = {}
## The item on the cursor, or empty.
var held: Dictionary = {}
## The scroll or book being read while the player chooses what to identify, or empty.
var reading: Dictionary = {}
## The gold the character carries.
var gold := 0
## Whether the character was given its first flasks. See Flasks.
var got_flasks := false
var stash_gold := 0
## Saved items that have no place now, for example because the data files changed. Tried again on every load.
var lost: Array = []
var rules: Dictionary
## What rarities and modifiers mean.
var modifiers: ItemModifiers
## The character wearing it all, for what items require.
var stats: CharacterStats
var _items: Dictionary
## Where the held item was picked up: { "slot" } or { "grid", "at" }.
var _held_from: Dictionary = {}


func _init(inventory_rules: Dictionary, items: Dictionary, item_modifiers := ItemModifiers.new()) -> void:
	rules = inventory_rules
	modifiers = item_modifiers
	_items = items


func size(grid: String) -> Vector2i:
	return Vector2i(rules[grid][0], rules[grid][1])


## What data/items.json says about an item. A unique item can have a picture of its own.
func data(item: Dictionary) -> Dictionary:
	var icon: String = modifiers.uniques.get(item.get("unique", ""), {}).get("icon", "")
	if icon == "":
		return _items[item.id]
	return _items[item.id].merged({ "icon": icon }, true)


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
	return fits_slot(rules.slots[slot], data(item))


## The shield slot also takes a quiver, and a one-handed weapon, for a weapon in each hand.
static func fits_slot(slot_rules: Dictionary, about: Dictionary) -> bool:
	return slot_rules.accepts == about.type \
			or (slot_rules.accepts == SHIELD and about.type == QUIVER) \
			or (slot_rules.accepts == SHIELD and about.type == "weapon" and not about.get("two_handed", false))


## What wearing an item takes, such as { "level": 12, "strength": 20 }. Good modifiers can raise the level.
func requirements(item: Dictionary) -> Dictionary:
	var needs: Dictionary = data(item).get("requires", {})
	var level_needed := modifiers.level_needed(item)
	if level_needed <= needs.get(LEVEL, 1):
		return needs
	return { LEVEL: level_needed }.merged(needs)


## Whether the character has the level and attributes an item requires. What worn items add
## counts too, except for those about to come off.
func meets_requirements(item: Dictionary, ignored_slots: Array[String] = []) -> bool:
	var needs := requirements(item)
	if needs.is_empty() or item.has(AdminShop.ANY_LEVEL):
		return true
	var sum := worn_sum(ignored_slots)
	return needs.keys().all(func(id: String) -> bool:
		if id == LEVEL:
			return stats.level >= needs[id]
		return stats.attributes[id] + stats.spent[id] + sum.get(id, 0) >= needs[id])


## Whether a gem or axiom can go in an item: it needs an empty socket, and to be identified.
func can_socket(item: Dictionary, insert: Dictionary) -> bool:
	return Sockets.is_insert(data(insert)) and not modifiers.is_unidentified(item) \
			and item.get("inserts", []).size() < int(item.get("sockets", 0))


## Puts a gem or axiom in the next socket. It stays there for good.
func _socket(item: Dictionary, insert: Dictionary) -> void:
	var inserts: Array = item.get_or_add("inserts", [])
	inserts.append(insert.id)
	item.socket_type = data(item).type
	if insert.has(AdminShop.ANY_LEVEL):
		item[AdminShop.ANY_LEVEL] = true


## Puts the held gem or axiom in a worn item. Refused when the item would then ask for more than the character has.
func _socket_worn(slot: String) -> bool:
	var after: Dictionary = equipped[slot].duplicate(true)
	_socket(after, held)
	if not meets_requirements(after, [slot]):
		return false
	_socket(equipped[slot], held)
	_hold_swapped({})
	changed.emit()
	return true


func can_wear(slot: String, item: Dictionary) -> bool:
	return slot_accepts(slot, item) and not modifiers.is_unidentified(item) and meets_requirements(item, _leaving(slot, item))


## The worn items that come off when this one goes in a slot, the one in that slot first.
func _leaving(slot: String, item: Dictionary) -> Array[String]:
	var leaving := _conflicts(item, slot)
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
		if swap != EMPTY and can_socket(grids[grid][swap].item, held):
			_socket(grids[grid][swap].item, held)
			_hold_swapped({})
			changed.emit()
			return true
		if swap != EMPTY and _fill(grids[grid][swap].item, held) > 0:
			if count(held) == 0:
				_hold_swapped({})
			changed.emit()
			return true
		var next: Dictionary = {} if swap == EMPTY else grids[grid].pop_at(swap).item
		held.erase("charges") # Only worn flasks have them.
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
	elif equipped.has(slot) and can_socket(equipped[slot], held):
		return _socket_worn(slot)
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
	if _held_from.has("slot") and not equipped.has(_held_from.slot) and _conflicts(held, _held_from.slot).is_empty():
		equipped[_held_from.slot] = held
	elif _held_from.has("grid") and placing(held, _held_from.grid, _held_from.at) == EMPTY:
		grids[_held_from.grid].append({ "item": held, "at": _held_from.at })
	elif not _put_in_bag(held):
		return false
	_hold_swapped({})
	changed.emit()
	return true


## Puts a new item in the bag and changes the gold, or returns false if there is no room.
## Of scrolls, part can still have gone into books and other stacks. The item is what is left then.
## What the character can't pay with carried gold comes out of the stash.
func add(item: Dictionary, gold_change: int) -> bool:
	var before := count(item)
	if not _put_in_bag(item):
		if count(item) != before:
			changed.emit()
		return false
	gold += gold_change
	if gold < 0:
		stash_gold += gold
		gold = 0
	changed.emit()
	return true


## Moves an item to the first free place in another grid. Returns false if there is no room.
## Of scrolls, part can still have gone into books and other stacks there.
func move(from: String, index: int, to: String) -> bool:
	var item: Dictionary = grids[from][index].item
	var before := count(item)
	if not _put_in(to, item):
		if count(item) != before:
			changed.emit()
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
	return try_out_item({ "id": id })


## The same with an item that already has things such as sockets.
func try_out_item(made: Dictionary) -> bool:
	var item := made.duplicate(true)
	item.test = true
	var slots: Array = rules.slots.keys().filter(slot_accepts.bind(item))
	# A second ring or flask goes beside the first. A weapon takes the place of the one in the right hand.
	var free: Array = slots.filter(func(id: String) -> bool: return not equipped.has(id))
	var slot: String = slots[0] if free.is_empty() or data(item).type == "weapon" else free[0]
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


## How many scrolls there are in a stack or a book. Everything else counts as one.
func count(item: Dictionary) -> int:
	return int(item.get("count", data(item).get("starts_with", 1)))


## Moves as many scrolls as fit into a stack of the same ones or their book. Returns how many.
func _fill(into: Dictionary, scrolls: Dictionary) -> int:
	var about := data(into)
	if data(scrolls).type != "scroll" or about.get("filled_with", into.id) != scrolls.id:
		return 0
	var moved := clampi(int(about.holds) - count(into), 0, count(scrolls))
	if moved > 0:
		into.count = count(into) + moved
		scrolls.count = count(scrolls) - moved
	return moved


## A book or stack in the bag for one of the USES with scrolls left, or empty. Books come last, so loose scrolls go first.
func find_usable(use: String) -> Dictionary:
	var found: Dictionary = {}
	for entry: Dictionary in grids.bag:
		if data(entry.item).get("use") == use and count(entry.item) > 0 and (found.is_empty() or data(found).type == "book"):
			found = entry.item
	return found


## Takes one scroll from a stack or book in the bag or stash. An empty book stays.
func use_up(item: Dictionary) -> void:
	item.count = count(item) - 1
	if item.count <= 0 and data(item).type == "scroll":
		for grid: String in GRIDS:
			grids[grid] = grids[grid].filter(func(entry: Dictionary) -> bool: return not is_same(entry.item, item))
	changed.emit()


## Starts choosing what to identify with a scroll or book, or stops with an empty one.
func read(item: Dictionary) -> void:
	reading = item
	reading_changed.emit()


## Identifies an item with the scroll or book being read. Returns whether there was anything to reveal.
func identify(item: Dictionary) -> bool:
	var scroll := reading
	read({})
	if scroll.is_empty() or count(scroll) == 0 or not modifiers.is_unidentified(item):
		return false
	item.erase("unidentified")
	use_up(scroll)
	return true


## What all worn items and the charms add together, such as { "armour": 5 }.
func worn_sum(ignored_slots: Array[String] = []) -> Dictionary:
	var sum := {}
	for slot: String in equipped:
		if slot in ignored_slots:
			continue
		var adds := modifiers.adds(equipped[slot], data(equipped[slot]))
		for id: String in adds:
			sum[id] = sum.get(id, 0) + int(adds[id])
	for entry: Dictionary in grids.charms:
		if not _charm_works(entry.item):
			continue
		var adds := modifiers.adds(entry.item, data(entry.item))
		for id: String in adds:
			sum[id] = sum.get(id, 0) + int(adds[id])
	return sum


## A charm does nothing until it is identified and the character has its level.
func _charm_works(item: Dictionary) -> bool:
	if modifiers.is_unidentified(item):
		return false
	return item.has(AdminShop.ANY_LEVEL) or stats == null or stats.level >= requirements(item).get(LEVEL, 1)


## The class, damage and speed of the worn weapon with its modifiers, as CharacterStats.wear takes them.
## With `left`, of the one in the left hand. Empty without one.
func worn_weapon(left := false) -> Dictionary:
	var item := _item_in_hand(left)
	if item.is_empty():
		return {}
	var about := data(item)
	var numbers := modifiers.weapon(item, about)
	var found := { "class": about.weapon_class }
	if about.has("damage"):
		found["damage"] = numbers.damage
	if not numbers.elements.is_empty():
		found["elements"] = numbers.elements
	if numbers.critical > 0:
		found["critical"] = numbers.critical
	if about.has("damage_from"):
		found["damage_from"] = about.damage_from
	if about.has("projectile"):
		found["projectile"] = about.projectile
	if about.has("attack_speed"):
		found["speed"] = rules.attack_speeds[about.attack_speed].multiplier * numbers.speed
	if not left and about.get("projectile", "") in AMMUNITION:
		_add_ammunition(found)
	return found


## The worn quiver with the arrows or bolts of the weapon in the right hand, or empty.
func ammunition() -> Dictionary:
	var weapon := held_weapon()
	for slot: String in equipped:
		var about := data(equipped[slot])
		if about.type == QUIVER and about.ammo == weapon.get("weapon_type"):
			return equipped[slot]
	return {}


## Whether the weapon in hand shoots, but there is nothing to shoot with.
func needs_ammunition() -> bool:
	return held_weapon().get("projectile", "") in AMMUNITION and ammunition().is_empty()


## The damage of the tips and of the quiver's modifiers goes on top of the weapon's own.
func _add_ammunition(found: Dictionary) -> void:
	var quiver := ammunition()
	if quiver.is_empty():
		return
	var tip: Dictionary = data(quiver).get("tip", {})
	var mods := modifiers.effects(quiver)
	var elements: Dictionary = found.get("elements", {}).duplicate()
	for kind: String in ["physical"] + ItemModifiers.ELEMENTS:
		for more: Array in [tip.get(kind, []), mods.get("added_" + kind, [])]:
			if more.is_empty():
				continue
			var now: Array = found.get("damage", [0, 0]) if kind == "physical" else elements.get(kind, [0, 0])
			var sum := [int(now[0]) + int(more[0]), int(now[1]) + int(more[1])]
			if kind == "physical":
				found["damage"] = sum
			else:
				elements[kind] = sum
	if not elements.is_empty():
		found["elements"] = elements


## What the worn chest armour is called among the pictures of the characters: its unique, or else the kind of item.
func worn_look() -> String:
	var chest: Dictionary = equipped.get("chest", {})
	return chest.get("unique", chest.get("id", ""))


## The data of the worn weapon, for showing it in the hand. With `left`, of the one in the left hand. Empty without one.
func held_weapon(left := false) -> Dictionary:
	var item := _item_in_hand(left)
	return {} if item.is_empty() else data(item)


## The left hand's weapon is in the shield slot.
func _item_in_hand(left: bool) -> Dictionary:
	for slot: String in equipped:
		if data(equipped[slot]).type == "weapon" and (rules.slots[slot].accepts == SHIELD) == left:
			return equipped[slot]
	return {}


## The effect of the weapon in a hand, or empty.
func held_effect(left := false) -> Dictionary:
	var item := _item_in_hand(left)
	return {} if item.is_empty() else modifiers.effect_of(item)


## The slot of a worn two-handed weapon, or "".
func two_handed_slot() -> String:
	for slot: String in equipped:
		if data(equipped[slot]).get("two_handed", false):
			return slot
	return ""


## The name of an item, with what its modifiers make of it.
func title(item: Dictionary) -> String:
	var amount := " (%d)" % count(item) if data(item).type == "scroll" and count(item) > 1 else ""
	return modifiers.title(item, data(item).name) + amount


## The colour of its rarity.
func color(item: Dictionary) -> Color:
	return modifiers.color(item)


## What is shown when the cursor is on an item, as text without colours.
func describe(item: Dictionary) -> String:
	return "\n".join(describe_lines(item).map(func(line: Dictionary) -> String: return line.text))


## The same for an ItemTooltip: lines with a "text", a "color", and a "tier" for modifiers that have one.
func describe_lines(item: Dictionary) -> Array[Dictionary]:
	var about := data(item)
	var lines: Array[Dictionary] = [{ "text": title(item), "color": color(item) }]
	# Numbers that modifiers made better are blue.
	var add := func(text: String, better := false) -> void:
		lines.append({ "text": text, "color": MODIFIED_COLOR if better else TEXT_COLOR })
	var hidden := modifiers.is_unidentified(item)
	var made := modifiers.manifestation(item)
	if not hidden and (item.has("name") or item.has("unique") or made != ""):
		lines.append({ "text": about.name, "color": QUIET_COLOR if made != "" else color(item) })
	if made != "":
		# The Axioms that make it, in the order they sit in.
		lines.append({ "text": "'%s'" % " · ".join(item.inserts.map(modifiers.insert_name)), "color": color(item) })
	if about.has("weapon_class"):
		add.call(_kind_of(about))
	elif about.has("armour_class"):
		add.call(about.type_name)
	if about.type == QUIVER:
		add.call(about.type_name)
		for kind: String in about.get("tip", {}):
			add.call("Adds %d to %d %s damage" % [about.tip[kind][0], about.tip[kind][1], kind])
	if about.has("flask"):
		_describe_flask(item, about, add)
	if about.has("use"):
		add.call(about.about)
		add.call("Right-click it, then click an item" if about.use == "identify" else "Right-click to use it")
		if about.type == "book":
			add.call("Holds %d of %d scrolls" % [count(item), about.holds])
	var weapon := modifiers.weapon(item, about)
	if about.has("damage"):
		add.call("Damage: %d-%d" % weapon.damage, weapon.damage[0] != int(about.damage[0]) or weapon.damage[1] != int(about.damage[1]))
	for element: String in weapon.elements:
		lines.append({ "text": "%s damage: %d-%d" % ([element.capitalize()] + weapon.elements[element]), "color": ELEMENT_COLORS[element] })
	if about.has("attack_speed"):
		var speed: Dictionary = rules.attack_speeds[about.attack_speed]
		var faster := roundi((speed.multiplier * weapon.speed - 1.0) * 100.0)
		add.call("Attack speed: %s%s" % [speed.name, "" if faster == 0 else " (%+d%%)" % faster], weapon.speed > 1.0)
	if about.has("reach"):
		add.call("%s: %s" % ["Range" if about.has("projectile") else "Reach", String.num(about.reach, 2)])
	var adds: Dictionary = about.get("adds", {})
	var given := modifiers.adds(item, about)
	for id: String in adds:
		if id == CharacterStats.MOVE_PENALTY:
			add.call("Movement speed: -%d%%" % adds[id])
			continue
		var percent := id in CharacterStats.BONUSES and not id in CharacterStats.PLAIN_BONUSES
		# What isn't a defence has its own line among the modifiers. An item's own says it the same way.
		if not id in ItemModifiers.DEFENCES and modifiers.rules.get("effects", {}).has(id):
			add.call(modifiers.rules.effects[id].format([int(adds[id])]))
			continue
		var number: int = given[id] if id in ItemModifiers.DEFENCES else int(adds[id])
		add.call("%s: %d%s" % [id.capitalize(), number, "%" if percent else ""], number != int(adds[id]))
	if about.type == "charm":
		add.call(about.about)
	if Sockets.is_insert(about):
		_describe_insert(about, add)
	var needs := requirements(item)
	for id: String in needs:
		var text: String = "Requires level %d" % needs[id] if id == LEVEL else "Requires %d %s" % [needs[id], id]
		lines.append({ "text": text, "color": TEXT_COLOR if _meets(item, id, needs[id]) else UNIDENTIFIED_COLOR })
	if item.has(AdminShop.ANY_LEVEL) and not about.has("use"):
		add.call("Test item: can be worn anyway")
	for line: Dictionary in _modifier_lines(item):
		lines.append(line.merged({ "color": MODIFIED_COLOR }))
	if not hidden and stats != null and stats.temper > 0 and modifiers.effects(item).has("temper"):
		lines.append({ "text": "Temper: %d of %d" % [stats.temper, CharacterStats.TEMPER_MOST], "color": QUIET_COLOR })
	if not hidden and stats != null and stats.death_save_left > 0.0 and modifiers.effects(item).has("death_save"):
		var left := ceili(stats.death_save_left)
		lines.append({ "text": "Ready again in %d:%02d" % [left / 60, left % 60], "color": QUIET_COLOR })
	if hidden:
		lines.append({ "text": "Unidentified", "color": UNIDENTIFIED_COLOR })
	elif item.has("unique") and modifiers.uniques[item.unique].has("about"):
		lines.append({ "text": modifiers.uniques[item.unique].about, "color": FLAVOUR_COLOR, "flavour": true })
	if item.has("sockets"):
		var filled: int = item.get("inserts", []).size()
		var count := int(item.sockets)
		lines.append({ "text": "Socketed (%d)" % count if filled == count else "Socketed (%d of %d filled)" % [filled, count], "color": MODIFIED_COLOR })
	if made != "":
		lines.append({ "text": "Axiomatic Manifestation", "color": QUIET_COLOR })
	if item.has("level"):
		lines.append({ "text": "%s item, level %d" % [modifiers.rarity(item).name, item.level], "color": QUIET_COLOR })
	return lines


## The lines of an item's modifiers. In a normal item with something in its sockets, the same kind
## of bonus from several of them is one line with the sum.
func _modifier_lines(item: Dictionary) -> Array[Dictionary]:
	if item.has("mods") or not item.has("inserts"):
		return modifiers.lines(item)
	var found: Array[Dictionary] = []
	var sums := modifiers.effects(item)
	for effect: String in sums:
		found.append({ "text": modifiers.rules.effects[effect].format(sums[effect].map(func(value: float) -> int: return int(value))), "tier": 0 })
	return found


## Whether the character has enough for one of an item's requirements.
func _meets(item: Dictionary, id: String, needed: int) -> bool:
	if stats == null or item.has(AdminShop.ANY_LEVEL):
		return true
	if id == LEVEL:
		return stats.level >= needed
	return stats.attributes[id] + stats.spent[id] + worn_sum().get(id, 0) >= needed


## What a gem or axiom gives in each kind of item.
func _describe_insert(about: Dictionary, add: Callable) -> void:
	if about.has("concept"):
		add.call("Axiom of %s" % about.concept)
	for place: String in ["weapon", "armour", "shield"]:
		var bonus: Dictionary = about.bonuses[place]
		var values: Array = bonus["values"].map(func(value: float) -> int: return int(value))
		var texts: Array[String] = []
		for effect: String in bonus.gives:
			var count := ItemModifiers.values_in(modifiers.rules.effects[effect])
			texts.append(modifiers.rules.effects[effect].format(values.slice(0, count)))
			values = values.slice(count)
		add.call("In %s: %s" % [{ "weapon": "a weapon", "armour": "armour", "shield": "a shield" }[place], ", ".join(texts)])
	add.call("Requires level %d" % about.level)
	add.call("Click it onto an item with an empty socket")


## What drinking from a flask does.
func _describe_flask(item: Dictionary, about: Dictionary, add: Callable) -> void:
	var flask := modifiers.flask(item, about)
	add.call("Recovers %d %s" % [flask.recovers, flask.kind], flask.recovers != int(about.recovers))
	add.call("Over %d seconds" % roundi(flask.seconds), flask.seconds < about.seconds)
	add.call("A drink uses %d of %d charges" % [flask.use, flask.charges], flask.use != int(about.per_drink) or flask.charges != int(about.charges))
	if item.has("charges"):
		add.call("Has %d charges" % item.charges)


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
	var saved := {
		"equipped": equipped, "held": held, "lost": lost,
		"gold": gold, "stash_gold": stash_gold, "got_flasks": got_flasks,
	}
	for grid: String in GRIDS:
		saved[grid] = grids[grid].map(func(entry: Dictionary) -> Dictionary:
			return { "item": entry.item, "at": [entry.at.x, entry.at.y] })
	return saved


## Loads what `to_save` made. Anything that no longer fits goes to the bag
## or the stash, or else waits in `lost`.
func restore(saved: Dictionary) -> void:
	# Characters from before there was gold keep what the inventory was given.
	if saved.get("gold") is float:
		gold = maxi(0, int(saved.gold))
	got_flasks = is_same(saved.get("got_flasks"), true)
	if saved.get("stash_gold") is float:
		stash_gold = maxi(0, int(saved.stash_gold))
	saved = _cleaned(saved)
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
			if _items.has(item.id) and rules.slots.has(slot) and slot_accepts(slot, item) and _conflicts(item, slot).is_empty():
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
	# Into the bag, or the stash when that is full.
	lost = homeless.filter(func(item: Dictionary) -> bool:
		return not _items.has(item.id) or not (_put_in_bag(item) or _put_in("stash", item)))


## The same with every item in it checked by `ItemModifiers.clean`.
func _cleaned(value: Variant) -> Variant:
	if value is Array:
		return value.map(_cleaned)
	if not value is Dictionary:
		return value
	if _is_item(value):
		if Weapons.REPLACED.has(value.id):
			value = value.merged({ "id": Weapons.REPLACED[value.id] }, true)
		return modifiers.clean(value)
	var good := {}
	for key: Variant in value:
		good[key] = _cleaned(value[key])
	return good


## The worn items that can't stay when this one goes in a slot: a two-handed weapon leaves no
## hand for anything else, and a weapon to strike with doesn't go with one that shoots or is thrown.
func _conflicts(item: Dictionary, slot: String) -> Array[String]:
	var found: Array[String] = []
	var about := data(item)
	if not about.type in ["weapon", SHIELD, QUIVER]:
		return found
	for id: String in equipped:
		var other := data(equipped[id])
		if id == slot or not other.type in ["weapon", SHIELD, QUIVER]:
			continue
		# A bow or crossbow takes both hands, but leaves room for the quiver of its own ammunition.
		if about.type == QUIVER or other.type == QUIVER:
			var quiver: Dictionary = about if about.type == QUIVER else other
			var beside: Dictionary = other if about.type == QUIVER else about
			if beside.get("two_handed", false) and beside.get("weapon_type") != quiver.ammo:
				found.append(id)
			continue
		var both_weapons: bool = about.type == "weapon" and other.type == "weapon"
		if about.get("two_handed", false) or other.get("two_handed", false) \
				or (both_weapons and about.has("projectile") != other.has("projectile")):
			found.append(id)
	return found


func _hold_swapped(next: Dictionary) -> void:
	held = next
	_held_from = {}


func _put_in_bag(item: Dictionary) -> bool:
	return _put_in("bag", item)


func _put_in(grid: String, item: Dictionary) -> bool:
	if data(item).type == "scroll":
		# Books first, then stacks.
		for type: String in ["book", "scroll"]:
			for entry: Dictionary in grids[grid]:
				if data(entry.item).type == type:
					_fill(entry.item, item)
		if count(item) == 0:
			return true
	for x: int in size(grid).x:
		for y: int in size(grid).y:
			if placing(item, grid, Vector2i(x, y)) == EMPTY:
				item.erase("charges")
				grids[grid].append({ "item": item, "at": Vector2i(x, y) })
				return true
	return false


static func _list(value: Variant) -> Array:
	return value if value is Array else []


static func _is_item(value: Variant) -> bool:
	return value is Dictionary and value.get("id") is String
