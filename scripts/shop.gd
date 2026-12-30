class_name Shop
extends RefCounted
## What one merchant has for sale, and the rules for buying and selling.
## The rules are in data/trade.json, what a merchant starts with in data/npcs.json, and prices in data/items.json.

signal changed

## The goods on each tab: a list of { "item", "at" }, where "at" is the top left space.
var tabs: Array[Array] = []
var rules: Dictionary
var inventory: Inventory
var _stats: CharacterStats


func _init(trade_rules: Dictionary, stock: Array, character_inventory: Inventory, stats: CharacterStats) -> void:
	rules = trade_rules
	inventory = character_inventory
	_stats = stats
	for tab: Dictionary in rules.tabs:
		tabs.append([])
	for id: String in stock:
		_put_on_display({ "id": id })


func size() -> Vector2i:
	return Vector2i(rules.grid[0], rules.grid[1])


## The number of the goods in a space of a tab, or Inventory.EMPTY.
func item_at(tab: int, space: Vector2i) -> int:
	for i: int in tabs[tab].size():
		var entry: Dictionary = tabs[tab][i]
		if Rect2i(entry.at, inventory.item_size(entry.item)).has_point(space):
			return i
	return Inventory.EMPTY


func price(item: Dictionary) -> int:
	return int(inventory.data(item).get("price", 0) * inventory.modifiers.rarity(item).get("price", 1))


## What a merchant pays for an item, or 0 if it can't be sold.
func sell_price(item: Dictionary) -> int:
	if price(item) == 0:
		return 0
	return clampi(int(price(item) * rules.sell_fraction), 1, int(rules.highest_sell_price))


func most_gold() -> int:
	return _stats.level * int(rules.gold_per_level)


## Why these goods can't be bought, or "" if they can.
func buying_problem(item: Dictionary) -> String:
	return "You don't have enough gold." if price(item) > inventory.gold else ""


## Buys goods. Returns what went wrong, or "".
func buy(tab: int, index: int) -> String:
	var item: Dictionary = tabs[tab][index].item
	var problem := buying_problem(item)
	if problem != "":
		return problem
	if not inventory.add(item, -price(item)):
		return "You don't have enough room."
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
	if tab == -1:
		return
	var spaces := inventory.item_size(item)
	for x: int in size().x - spaces.x + 1:
		for y: int in size().y - spaces.y + 1:
			var rect := Rect2i(Vector2i(x, y), spaces)
			if not tabs[tab].any(func(entry: Dictionary) -> bool:
					return rect.intersects(Rect2i(entry.at, inventory.item_size(entry.item)))):
				tabs[tab].append({ "item": item, "at": Vector2i(x, y) })
				return
