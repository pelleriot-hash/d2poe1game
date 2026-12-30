class_name GambleShop
extends Shop
## Gambling, as in Diablo 2: goods of which only the kind is known. What is paid for them is magic,
## sometimes rare and seldom unique. The odds and prices are under "gamble" in data/trade.json.

var _items: Dictionary
var _roller: ItemRoller


func _init(trade_rules: Dictionary, items: Dictionary, character_inventory: Inventory, stats: CharacterStats, roller: ItemRoller) -> void:
	super(trade_rules, [], character_inventory, stats)
	shows_sold = false
	_items = items
	_roller = roller


## New goods: a ring, an amulet, and after them one of as many other kinds as there is room for.
func restock() -> void:
	for tab: Array in tabs:
		tab.clear()
	var kinds := {}
	var jewellery := {}
	for id: String in _items:
		var about: Dictionary = _items[id]
		if not about.type in rules.gamble.types or about.has("use"):
			continue
		if about.type in ["amulet", "ring"]:
			jewellery.get_or_add(about.type, []).append(id)
		if about.get("requires", {}).get("level", 1) <= _stats.level:
			kinds.get_or_add(about.get("type_name", about.type), []).append(id)
	# There is always a ring and an amulet to try for, even before the character can wear one.
	for type: String in jewellery:
		if not type in kinds:
			jewellery[type].sort_custom(func(a: String, b: String) -> bool:
					return _items[a].get("requires", {}).get("level", 1) < _items[b].get("requires", {}).get("level", 1))
			kinds[type] = [jewellery[type][0]]
	var order: Array = kinds.keys()
	for i: int in range(order.size() - 1, 0, -1):
		var other := _roller.random.randi_range(0, i)
		var kept: Variant = order[i]
		order[i] = order[other]
		order[other] = kept
	for first: String in ["amulet", "ring"]:
		if first in order:
			order.erase(first)
			order.push_front(first)
	for kind: String in order:
		var ids: Array = kinds[kind]
		_put_on_display({ "id": ids[_roller.random.randi() % ids.size()] })
	changed.emit()


func price(item: Dictionary) -> int:
	var about: Dictionary = rules.gamble
	var base: float = about.price + about.price_per_level * (_stats.level - 1)
	return int(base * about.price_factor.get(inventory.data(item).type, 1.0))


## Returns what to tell the player: what went wrong, or what they got.
func buy(tab: int, index: int) -> String:
	var goods: Dictionary = tabs[tab][index].item
	var problem := buying_problem(goods)
	if problem != "":
		return problem
	var item := roll(goods.id)
	if not inventory.add(item, -price(goods)):
		return "You don't have enough room."
	changed.emit()
	return "Got: %s" % inventory.title(item)


## What a gamble on these goods turns out to be. Without a unique version for this level, it is rare instead.
func roll(id: String) -> Dictionary:
	var rarity: String = _roller.pick(rules.gamble.odds)
	if rarity == "unique":
		var chances := {}
		for unique: String in _roller.uniques_of(id):
			if _roller.level_of(unique) <= _stats.level and not _roller.is_boss_only(unique):
				chances[unique] = 1
		if not chances.is_empty():
			return _roller.roll_unique(_roller.pick(chances), _stats.level)
		rarity = "rare"
	return _roller.roll(id, _stats.level, rarity)


func selling_problem(_item: Dictionary) -> String:
	return "Nothing is bought here. Use Trade to sell."


func offer(_item: Dictionary) -> String:
	return "Choose Trade to sell"


func _put_on_display(item: Dictionary) -> void:
	# Only goods as they come from the item files, never a sold one.
	if item.size() == 1:
		super(item)
