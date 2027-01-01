extends RefCounted
## The campfire where characters are created, and the grid where they are chosen.

var _tests: SceneTree


func run(tests: SceneTree, data: Node, characters: Node) -> void:
	_tests = tests
	var own_folder: String = characters.folder
	characters.folder = "user://test_menu_characters"
	_clear(characters)
	_check_pictures(data)
	await _check_creating(data, characters)
	await _check_grid(characters)
	_clear(characters)
	characters.folder = own_folder


func _clear(characters: Node) -> void:
	for character: Dictionary in characters.list():
		characters.delete(character.id)


func _check_pictures(data: Node) -> void:
	for id: String in data.starting_classes(data.classes):
		var figure: Dictionary = data.menu.figures.get(id, {})
		var whole := true
		for pose: String in ["idle", "selected", "hold"]:
			for kind: String in ["", "_shadow"]:
				whole = whole and ResourceLoader.exists("res://assets/menu/%s_%s%s.webp" % [id, pose, kind]) and figure.has(pose)
		_tests.check(whole, "%s has all pictures for the campfire" % id)


func _open(scene: String) -> Control:
	var screen: Control = load("res://scenes/%s.tscn" % scene).instantiate()
	_tests.root.add_child(screen)
	screen.set_anchors_preset(Control.PRESET_TOP_LEFT)
	screen.size = Vector2(1280, 720)
	await _tests.process_frame
	return screen


func _wait_for(figure: Node2D, forward: float) -> void:
	for i: int in 600:
		if figure.forward == forward:
			return
		await _tests.process_frame


func _check_creating(data: Node, characters: Node) -> void:
	Engine.time_scale = 20.0
	var screen := await _open("character_create")
	var fire: Control = screen.campfire
	_tests.check(fire.selected() == "" and screen.create.disabled and not screen.get_node("Naming").visible, "nobody is chosen at first")
	var middles := {}
	for id: String in data.starting_classes(data.classes):
		var body: Rect2 = fire.figure(id).body()
		middles[id] = fire._stage.position + body.get_center() * fire._stage.scale
		_tests.check(fire.class_at(middles[id]) == id, "a click on the %s finds the %s" % [id, id])
	_tests.check(fire.class_at(Vector2(640, 5)) == "", "a click on the sky finds nobody")
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	click.position = middles.mystic
	fire._gui_input(click)
	_tests.check(screen.heading.text == "Mystic" and screen.get_node("Naming").visible, "a click chooses the class and asks for a name")
	var mystic: Node2D = fire.figure("mystic")
	await _wait_for(mystic, 1.0)
	_tests.check(mystic.pose() == "hold", "the chosen class steps forward and holds a pose")
	screen._choose("northborn")
	await _wait_for(mystic, 0.0)
	_tests.check(mystic.pose() == "idle", "it steps back when another is chosen")
	await _wait_for(fire.figure("northborn"), 1.0)
	_tests.check(fire.figure("northborn").forward == 1.0, "and the other one steps forward")
	screen.name_box.text = "x"
	screen._update()
	_tests.check(screen.create.disabled and screen.problem.text != "", "a name that is too short is refused")
	screen.name_box.text = "Tester"
	screen._update()
	_tests.check(not screen.create.disabled, "a class and a name are enough")
	for wide: Vector2 in [Vector2(960, 720), Vector2(1280, 720), Vector2(1720, 720), Vector2(2560, 720)]:
		screen.size = wide
		await _tests.process_frame
		var inside := true
		for id: String in middles:
			var body: Rect2 = fire.figure(id).body()
			var shown := Rect2(fire._stage.position + body.position * fire._stage.scale, body.size * fire._stage.scale)
			inside = inside and shown.position.x >= 0.0 and shown.end.x <= wide.x
		_tests.check(inside, "everyone is in the picture at %d x %d" % [wide.x, wide.y])
	screen.queue_free()
	Engine.time_scale = 1.0
	_tests.check(not characters.create("Tester", "northborn").is_empty(), "the character is saved")


func _check_grid(characters: Node) -> void:
	var file := FileAccess.open(characters.folder.path_join("old.json"), FileAccess.WRITE)
	file.store_string('{ "name": "Ancient", "class": "class_1", "progress": { "level": 4, "xp": 10, "spent": {} } }')
	file.close()
	file = FileAccess.open(characters.folder.path_join("lost.json"), FileAccess.WRITE)
	file.store_string('{ "name": "Zed", "class": "forgotten" }')
	file.close()
	var sounds: Node = _tests.root.get_node("Sounds")
	sounds.place("camp")
	var screen := await _open("character_select")
	_tests.check(sounds.music == sounds.about.places.menu.get("music", "") and sounds.ambience == sounds.about.places.menu.get("ambience", ""),
			"the sounds of the world stop after Save and Exit")
	var names: Array = screen._cells.map(func(cell: Button) -> String: return cell.character.name)
	_tests.check(names == ["Ancient", "Tester", "Zed"], "the grid shows every saved character, old ones too")
	_tests.check(screen.grid.get_child_count() == 8, "the rest of the eight places are empty")
	var lines: Array = screen._cells[0].find_children("*", "Label", true, false).map(func(label: Label) -> String: return label.text)
	_tests.check("Level 4" in lines, "a character's level is shown")
	_tests.check(not screen.play.disabled, "the first character is chosen and can be played")
	screen._cells[2].grab_focus()
	_tests.check(screen.play.disabled and not screen.delete.disabled, "a character without a class can only be deleted")
	var doomed: String = screen._chosen.character.name
	screen._on_delete_pressed()
	_tests.check(screen.confirm.visible and screen.question.text == 'Are you sure you wish to delete this character:\n"%s"?' % doomed, "Delete first asks, naming the character")
	_tests.check(screen.cancel.has_focus(), "Cancel is the safe choice")
	await _tests.press_key(KEY_ESCAPE)
	_tests.check(not screen.confirm.visible and screen._cells.size() == 3, "Esc cancels and keeps the character")
	screen._on_delete_pressed()
	screen.confirmed.pressed.emit()
	_tests.check(not screen.confirm.visible, "the window closes after deleting")
	_tests.check(screen._cells.size() == 2 and screen.grid.get_child_count() == 8, "a deleted character leaves the grid")
	for i: int in 9:
		characters.create("Many" + char(65 + i), "outcast")
	screen._refresh()
	_tests.check(screen._cells.size() == 11 and screen.grid.get_child_count() == 12, "more than eight characters add rows")
	_check_portraits(screen._cells[0])
	_check_worn_armour(characters)
	screen.queue_free()
	await _tests.process_frame


## The character in its box wears what it wears in the game.
func _check_worn_armour(characters: Node) -> void:
	var made: Dictionary = characters.create("Smith", "northborn")
	characters.save_inventory(made.id, { "equipped": { "chest": { "id": "iron_breastplate", "unique": "blacksmiths_pride" } } })
	var cell := CharacterCell.new(made)
	_tests.root.add_child(cell)
	_tests.check(cell._figure.sprite.texture.resource_path.contains("/blacksmiths_pride/") and CharacterCell.PORTRAIT.grow(0.5).encloses(cell.figure_box()),
			"a character shows its armour on the selection screen, inside its box")
	cell.queue_free()
	characters.delete(made.id)


## No weapon, however long, may reach out of the box.
func _check_portraits(cell: Button) -> void:
	var data: Node = _tests.root.get_node("GameData")
	var weapons: Array = data.items.values().filter(func(item: Dictionary) -> bool: return item.has("in_hand"))
	var outside: Array[String] = []
	for id: String in data.starting_classes(data.classes):
		var other := CharacterCell.new({ "id": "none", "name": "Portrait", "class": id })
		_tests.root.add_child(other)
		for item: Dictionary in weapons:
			other._figure.hold_weapon(item, {} if item.get("two_handed", false) else item)
			other.fit_figure()
			var box: Rect2 = other.figure_box()
			if not CharacterCell.PORTRAIT.grow(0.5).encloses(box) or box.size.y < 60.0:
				outside.append("%s with %s: %s" % [id, item.name, box])
		other.queue_free()
	_tests.check(CharacterCell.PORTRAIT.grow(0.5).encloses(cell.figure_box()) and outside.is_empty(),
			"every class stays inside its box with each of %d weapons %s" % [weapons.size(), outside.slice(0, 4)])
