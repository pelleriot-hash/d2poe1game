class_name AdminShop
extends Shop
## Only for testing: a shop with every item in the game, for free and without end.
## The goods come from the item files by themselves, on pages with one kind of item each.

## What an item from here carries, so that it can be worn whatever it requires.
const ANY_LEVEL := "any_level"
const LAYOUT := "test_shop"

## The pages of each tab: a list of { "name", "goods" }.
var pages: Array[Array] = []
## The open page of each tab.
var open_pages: Array[int] = []


func _init(trade_rules: Dictionary, items: Dictionary, character_inventory: Inventory, stats: CharacterStats) -> void:
	super(trade_rules, [], character_inventory, stats)
	shows_sold = false
	var kinds: Dictionary[String, Array] = {}
	for tab: int in tabs.size():
		pages.append([])
		open_pages.append(0)
	for id: String in items:
		kinds.get_or_add(_kind_of(items[id]), []).append(id)
	for kind: String in kinds:
		_add_pages(kind, kinds[kind])
	for tab: int in tabs.size():
		turn_to(tab, 0)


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
	return "" if inventory.add(item, 0) else "You don't have enough room."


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


func _add_pages(kind: String, ids: Array) -> void:
	var tab := maxi(0, tab_of(rules, inventory.data({ "id": ids[0] }).type))
	var filled: Array[Array] = [[]]
	for id: String in ids:
		var item := { "id": id }
		var at := find_space(filled[-1], item)
		if at == NO_SPACE:
			filled.append([])
			at = find_space(filled[-1], item)
		filled[-1].append({ "item": item, "at": at })
	for i: int in filled.size():
		var title := kind if filled.size() == 1 else "%s %d/%d" % [kind, i + 1, filled.size()]
		pages[tab].append({ "name": title, "goods": filled[i] })
