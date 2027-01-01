extends Control
## A new character: the classes stand around a campfire, and the chosen one steps into the light.

const HINT := "Choose your class"

var _class_id := ""
var _starting: Array[String] = GameData.starting_classes(GameData.classes)

@onready var campfire: Campfire = $Campfire
@onready var heading: Label = $Heading
@onready var description: Label = $Description
@onready var name_box: LineEdit = $Naming/Name
@onready var problem: Label = $Naming/Problem
@onready var create: Button = $Create


func _init() -> void:
	tree_entered.connect(func() -> void: $Campfire.class_ids = _starting)


func _ready() -> void:
	name_box.max_length = Characters.NAME_MAX
	campfire.picked.connect(_choose)
	# A class without pictures can still be chosen, by its name.
	for id: String in _starting:
		if not Campfire.has_figure(id):
			var button := Button.new()
			button.text = GameData.classes[id].name.to_upper()
			button.custom_minimum_size = Vector2(260, 63)
			button.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
			button.pressed.connect(_choose.bind(id))
			$Others.add_child(button)
	_choose("")


func _choose(id: String) -> void:
	_class_id = id
	campfire.select(id)
	heading.text = GameData.classes[id].name if id != "" else HINT
	description.text = GameData.classes[id].description if id != "" else ""
	$Naming.visible = id != ""
	if id != "":
		name_box.grab_focus()
	for text: Label in [heading, description]:
		text.modulate.a = 0.0
		create_tween().tween_property(text, "modulate:a", 1.0, 0.5)
	_update()


func _update() -> void:
	var wrong := Characters.name_problem(name_box.text)
	create.disabled = wrong != "" or _class_id == ""
	problem.text = wrong if name_box.text != "" else ""


func _input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		_on_back_pressed()
	elif name_box.text == "" and (event.is_action_pressed("ui_left") or event.is_action_pressed("ui_right")):
		# The arrow keys walk along the classes, until a name is being written.
		get_viewport().set_input_as_handled()
		var order := _starting.duplicate()
		order.sort_custom(func(a: String, b: String) -> bool: return _place(a) < _place(b))
		var way := 1 if event.is_action_pressed("ui_right") else -1
		var next := order.find(_class_id) + way if _class_id != "" else (0 if way == 1 else -1)
		_choose(order[posmod(next, order.size())])


func _place(id: String) -> float:
	return GameData.menu.figures[id].idle.at[0] if Campfire.has_figure(id) else INF


func _on_name_text_changed(_text: String) -> void:
	_update()


func _on_name_text_submitted(_text: String) -> void:
	if not create.disabled:
		_on_create_pressed()


func _on_create_pressed() -> void:
	var character := Characters.create(name_box.text, _class_id)
	if character.is_empty():
		problem.text = "The character could not be saved."
		return
	Characters.current = character
	Loading.enter("res://scenes/area.tscn")


func _on_back_pressed() -> void:
	get_tree().change_scene_to_file("res://scenes/character_select.tscn")
