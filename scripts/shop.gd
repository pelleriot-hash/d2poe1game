class_name Shop
extends RefCounted
## What one merchant has for sale, and the rules for buying and selling.
## The rules are in data/trade.json, what a merchant starts with in data/npcs.json, and prices in data/items.json.

signal changed

const NO_SPACE := Vector2i(-1, -1)

## The goods on each tab: a list of { "item", "at" }, where "at" is the top left space.
var tabs: Array[Array] = []
var rules: Dictionary
var inventory: Inventory
## Whether a sold item can be seen among the goods.
var shows_sold := true
var _stats: CharacterStats
var _endless: Array[String] = []


func _init(trade_rules: Dictionary, stock: Array, character_inventory: Inventory, stats: CharacterStats) -> void:
	rules = trade_rules
	inventory = character_inventory
	_stats = stats
	for tab: Dictionary in rules.tabs:
		tabs.append([])
	for id: String in stock:
		_put_on_display({ "id": id })
		# Scrolls and books never sell out.
		if inventory.data({ "id": id }).has("use"):
			_endless.append(id)


func size() -> Vector2i:
	return Vector2i(rules.grid[0], rules.grid[1])


func cell_pixels() -> float:
	return inventory.rules.cell_pixels


## The pages of a tab, if there is more to show than fits. Most merchants have none.
func page_names(_tab: int) -> PackedStringArray:
	return []


func page(_tab: int) -> int:
	return 0


func turn_to(_tab: int, _new_page: int) -> void:
	pass


## What can be chosen in a row above the goods: a list of { "text", "color", "on" }. Most merchants have none.
func choices() -> Array[Dictionary]:
	return []


func choose(_tab: int, _choice: int) -> void:
	pass


## Puts one more thing among the goods, such as an item with modifiers, if there is room.
func display(item: Dictionary) -> void:
	_put_on_display(item)


## The number of the goods in a space of a tab, or Inventory.EMPTY.
func item_at(tab: int, space: Vector2i) -> int:
	for i: int in tabs[tab].size():
		var entry: Dictionary = tabs[tab][i]
		if Rect2i(entry.at, inventory.item_size(entry.item)).has_point(space):
			return i
	return Inventory.EMPTY


func price(item: Dictionary) -> int:
	var amount := inventory.count(item) if inventory.data(item).type == "scroll" else 1
	return int(inventory.data(item).get("price", 0) * inventory.modifiers.rarity(item).get("price", 1) * amount)


## What a merchant pays for an item, or 0 if it can't be sold.
func sell_price(item: Dictionary) -> int:
	# Free goods from the test shop are worth nothing, or they would make gold worthless.
	if price(item) == 0 or item.has(AdminShop.ANY_LEVEL):
		return 0
	return clampi(int(price(item) * rules.sell_fraction), 1, int(rules.highest_sell_price))


## What an item is worth here, for its tooltip.
func offer(item: Dictionary) -> String:
	return "Sells for: %d gold" % sell_price(item) if sell_price(item) > 0 else "Can't be sold"


func most_gold() -> int:
	return _stats.level * int(rules.gold_per_level)


## Why these goods can't be bought, or "" if they can.
func buying_problem(item: Dictionary) -> String:
	return "You don't have enough gold." if price(item) > inventory.gold + inventory.stash_gold else ""


## How much of the price comes out of the stash, because carried gold goes first.
func paid_from_stash(item: Dictionary) -> int:
	return maxi(0, price(item) - inventory.gold)


## Buys goods. Returns what went wrong, or "".
func buy(tab: int, index: int) -> String:
	var item: Dictionary = tabs[tab][index].item
	var problem := buying_problem(item)
	if problem != "":
		return problem
	var endless: bool = item.id in _endless
	if not inventory.add(item.duplicate() if endless else item, -price(item)):
		return "You don't have enough room."
	if not endless:
		tabs[tab].remove_at(index)
	changed.emit()
	return ""


## Why an item can't be sold, or "" if it can.
func selling_problem(item: Dictionary) -> String:
	if sell_price(item) == 0:
		return "This can't be sold."
	if inventory.gold + sell_price(item) > most_gold():
		return "You can't carry more gold than %d." % most_gold()
	return ""


## Sells an item out of the bag or charm inventory. Returns what went wrong, or "".
func sell(grid: String, index: int) -> String:
	var item: Dictionary = inventory.grids[grid][index].item
	var problem := selling_problem(item)
	if problem == "":
		inventory.take(grid, index, sell_price(item))
		_put_on_display(item)
		changed.emit()
	return problem


## Sells the item on the cursor. Returns what went wrong, or "".
func sell_held() -> String:
	var item := inventory.held
	var problem := selling_problem(item)
	if problem == "":
		inventory.take_held(sell_price(item))
		_put_on_display(item)
		changed.emit()
	return problem


## The tab an item is shown on, or -1.
static func tab_of(trade_rules: Dictionary, type: String) -> int:
	for i: int in trade_rules.tabs.size():
		if type in trade_rules.tabs[i].types:
			return i
	return -1


## A sold item can be bought back, unless its tab is full. Then it is gone.
func _put_on_display(item: Dictionary) -> void:
	var tab := tab_of(rules, inventory.data(item).type)
	if tab == -1 or item.id in _endless:
		return
	var at := find_space(tabs[tab], item)
	if at != NO_SPACE:
		tabs[tab].append({ "item": item, "at": at })


## The first free place for an item among goods, or NO_SPACE.
func find_space(goods: Array, item: Dictionary) -> Vector2i:
	var spaces := inventory.item_size(item)
	for y: int in size().y - spaces.y + 1:
		for x: int in size().x - spaces.x + 1:
			var rect := Rect2i(Vector2i(x, y), spaces)
			if not goods.any(func(entry: Dictionary) -> bool:
					return rect.intersects(Rect2i(entry.at, inventory.item_size(entry.item)))):
				return rect.position
	return NO_SPACE
