extends RefCounted
## Gambling for unknown items.


func run(tests: SceneTree, data: Node) -> void:
	var stats: RefCounted = load("res://scripts/character_stats.gd").new(data.classes.northborn, data.stats)
	var bag := Inventory.new(data.inventory, data.items, ItemModifiers.new(data.modifiers, data.uniques, data.sockets))
	var roller: RefCounted = load("res://scripts/item_roller.gd").new(data.items, data.modifiers, data.uniques, data.sockets)
	roller.random.seed = 7
	var shop: RefCounted = load("res://scripts/gamble_shop.gd").new(data.trade, data.items, bag, stats, roller)
	shop.restock()
	var goods: Array = []
	for tab: Array in shop.tabs:
		goods.append_array(tab)
	var types: Array = goods.map(func(entry: Dictionary) -> String: return data.items[entry.item.id].type)
	tests.check(types.has("ring") and types.has("amulet") and types.has("weapon") and types.has("chest"), "there are things of many kinds to gamble on")
	tests.check(goods.all(func(entry: Dictionary) -> bool:
			return entry.item.size() == 1 and data.items[entry.item.id].type in data.trade.gamble.types \
					and (data.items[entry.item.id].get("requires", {}).get("level", 1) <= 1 or data.items[entry.item.id].type == "amulet")),
			"only plain gear for the character's level, and an amulet in any case")
	var found := {}
	for i: int in 500:
		var item: Dictionary = shop.roll(goods[i % goods.size()].item.id)
		found[item.get("rarity", "normal")] = found.get(item.get("rarity", "normal"), 0) + 1
	tests.check(not found.has("normal") and found.magic > found.rare * 3, "what comes out is mostly magic, never normal: %s" % found)
	var tab := 2
	var ring: int = shop.tabs[tab].find_custom(func(entry: Dictionary) -> bool: return data.items[entry.item.id].type == "ring")
	var id: String = shop.tabs[tab][ring].item.id
	tests.check(shop.price(shop.tabs[tab][ring].item) == 200, "a ring costs 200 gold at level 1")
	stats.level = 11
	tests.check(shop.price(shop.tabs[tab][ring].item) == 600, "and more for a higher level")
	stats.level = 1
	bag.gold = 150
	bag.stash_gold = 0
	tests.check(shop.buy(tab, ring) != "" and bag.gold == 150 and bag.grids.bag.is_empty(), "too little gold gets nothing")
	bag.stash_gold = 100
	var said: String = shop.buy(tab, ring)
	tests.check(said.begins_with("Got: ") and bag.gold == 0 and bag.stash_gold == 50, "gambling takes the gold, the rest from the stash")
	tests.check(bag.grids.bag[0].item.id == id and bag.grids.bag[0].item.has("rarity") and not bag.grids.bag[0].item.has("unidentified"),
			"and gives that kind of thing, identified")
	tests.check(shop.tabs[tab][ring].item == { "id": id }, "the goods stay for another try")
	tests.check(shop.sell("bag", 0) != "" and bag.grids.bag.size() == 1, "nothing is sold while gambling")
