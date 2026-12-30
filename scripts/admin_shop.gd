class_name AdminShop
extends Shop
## Only for testing: a shop with every item in the game, for free and without end.
## The goods come from the item files by themselves, on pages with one kind of item each.

## What an item from here carries, so that it can be worn whatever it requires.
const ANY_LEVEL := "any_level"
const LAYOUT := "test_shop"
const RARITIES: Array[String] = ["normal", "magic", "rare", "unique"]
const ROLL_AGAIN := "Reroll"
## High enough for the best modifiers.
const ITEM_LEVEL := 80

## The pages of each tab: a list of { "name", "goods" }.
var pages: Array[Array] = []
## The open page of each tab.
var open_pages: Array[int] = []
var rarity := RARITIES[0]
var _roller: ItemRoller
## The ids of all items, by kind.
var _kinds: Dictionary[String, Array] = {}


func _init(trade_rules: Dictionary, items: Dictionary, character_inventory: Inventory, stats: CharacterStats, roller: ItemRoller) -> void:
	super(trade_rules, [], character_inventory, stats)
	shows_sold = false
	_roller = roller
	for tab: int in tabs.size():
		pages.append([])
		open_pages.append(0)
	for id: String in items:
		_kinds.get_or_add(_kind_of(items[id]), []).append(id)
	_fill()


## Makes all pages for the chosen rarity, and stays on the open ones if they are still there.
func _fill() -> void:
	var open_names: Array[String] = []
	for tab: int in tabs.size():
		open_names.append(pages[tab][open_pages[tab]].name if not pages[tab].is_empty() else "")
		pages[tab] = []
		tabs[tab] = []
	for kind: String in _kinds:
		var goods: Array[Dictionary] = []
		for id: String in _kinds[kind]:
			goods.append_array(_versions_of(id))
		if not goods.is_empty():
			_add_pages(kind, goods)
	for tab: int in tabs.size():
		open_pages[tab] = 0
		turn_to(tab, maxi(0, page_names(tab).find(open_names[tab])))
	changed.emit()


## An item in the chosen rarity. There can be no unique version, or several. Flasks and charms are never rare.
func _versions_of(id: String) -> Array[Dictionary]:
	if rarity == "rare" and inventory.data({ "id": id }).type in ["flask", "charm"]:
		return []
	var found: Array[Dictionary] = []
	if rarity == "unique":
		for unique: String in _roller.uniques_of(id):
			found.append(_roller.roll_unique(unique, ITEM_LEVEL))
	else:
		found.append(_socketed(_roller.roll(id, ITEM_LEVEL, rarity)))
	return found


## The same item with new modifiers.
func _rolled_again(item: Dictionary) -> Dictionary:
	return _roller.roll_unique(item.unique, ITEM_LEVEL) if item.has("unique") else _socketed(_roller.roll(item.id, ITEM_LEVEL, rarity))


## Normal items from here have sockets to try things in. Reroll changes how many.
func _socketed(item: Dictionary) -> Dictionary:
	if rarity == ItemModifiers.NORMAL:
		_roller.add_sockets(item)
	return item


func choices() -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	for id: String in RARITIES:
		var about: Dictionary = inventory.modifiers.rarity({ "id": "", "rarity": id })
		found.append({ "text": about.name, "color": Color(about.color), "on": id == rarity })
	found.append({ "text": ROLL_AGAIN, "color": Color.WHITE, "on": false })
	return found


## Shows another rarity, or gives everything on the open page new modifiers.
func choose(tab: int, choice: int) -> void:
	if choice < RARITIES.size():
		rarity = RARITIES[choice]
		_fill()
		return
	for entry: Dictionary in tabs[tab]:
		entry.item = _rolled_again(entry.item)
	changed.emit()


func size() -> Vector2i:
	return Vector2i(rules[LAYOUT].grid[0], rules[LAYOUT].grid[1])


func cell_pixels() -> float:
	return rules[LAYOUT].cell_pixels


func page_names(tab: int) -> PackedStringArray:
	return PackedStringArray(pages[tab].map(func(page: Dictionary) -> String: return page.name))


func page(tab: int) -> int:
	return open_pages[tab]


## Going past the last page comes back to the first.
func turn_to(tab: int, new_page: int) -> void:
	if pages[tab].is_empty():
		return
	open_pages[tab] = posmod(new_page, pages[tab].size())
	tabs[tab] = pages[tab][open_pages[tab]].goods
	changed.emit()


func price(_item: Dictionary) -> int:
	return 0


func buy(tab: int, index: int) -> String:
	var item: Dictionary = tabs[tab][index].item.duplicate(true)
	item[ANY_LEVEL] = true
	if not inventory.add(item, 0):
		return "You don't have enough room."
	# The next one has other modifiers.
	tabs[tab][index].item = _rolled_again(item)
	changed.emit()
	return ""


## Takes anything, so that the bag can be emptied.
func selling_problem(_item: Dictionary) -> String:
	return ""


func offer(_item: Dictionary) -> String:
	return "Given back, it is gone"


func _put_on_display(_item: Dictionary) -> void:
	pass


## The kind an item is grouped by, such as "Two-handed axe" or "Helmet".
func _kind_of(about: Dictionary) -> String:
	if about.has("type_name"):
		return about.type_name
	for slot: Dictionary in inventory.rules.slots.values():
		if slot.accepts == about.type:
			return slot.name
	return about.type.capitalize()


func _add_pages(kind: String, goods: Array[Dictionary]) -> void:
	var tab := maxi(0, tab_of(rules, inventory.data(goods[0]).type))
	var filled: Array[Array] = [[]]
	for item: Dictionary in goods:
		var at := find_space(filled[-1], item)
		if at == NO_SPACE:
			filled.append([])
			at = find_space(filled[-1], item)
		filled[-1].append({ "item": item, "at": at })
	for i: int in filled.size():
		var title := kind if filled.size() == 1 else "%s %d/%d" % [kind, i + 1, filled.size()]
		pages[tab].append({ "name": title, "goods": filled[i] })
