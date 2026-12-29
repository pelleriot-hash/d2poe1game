extends Control

const TURN_SECONDS := 0.35

var _class_id := ""
var _turning := 0.0

@onready var class_buttons: HBoxContainer = $Center/Box/Classes
@onready var preview: Sprite2D = $Center/Box/PreviewSpace/Preview
@onready var name_box: LineEdit = $Center/Box/Name
@onready var create: Button = $Center/Box/Buttons/Create


func _ready() -> void:
	name_box.max_length = Characters.NAME_MAX
	var group := ButtonGroup.new()
	var starting: Array[String] = GameData.starting_classes(GameData.classes)
	for id: String in starting:
		var button := Button.new()
		button.text = GameData.classes[id].name
		button.toggle_mode = true
		button.button_group = group
		button.custom_minimum_size = Vector2(170, 48)
		button.pressed.connect(_choose.bind(id))
		class_buttons.add_child(button)
	class_buttons.get_child(0).button_pressed = true
	_choose(starting[0])
	name_box.grab_focus()
	_update()


func _process(delta: float) -> void:
	_turning += delta
	preview.frame_coords = Vector2i(0, int(_turning / TURN_SECONDS) % Player.ROWS)


func _choose(id: String) -> void:
	_class_id = id
	var data: Dictionary = GameData.classes[id]
	$Center/Box/Description.text = data.description
	preview.texture = load(data.sprite)
	preview.hframes = Player.COLUMNS
	preview.vframes = Player.ROWS
	preview.modulate = Color.from_string(data.tint, Color.WHITE)


func _update() -> void:
	var problem := Characters.name_problem(name_box.text)
	create.disabled = problem != ""
	$Center/Box/Problem.text = problem if name_box.text != "" else ""


func _on_name_text_changed(_text: String) -> void:
	_update()


func _on_name_text_submitted(_text: String) -> void:
	if not create.disabled:
		_on_create_pressed()


func _on_create_pressed() -> void:
	var character := Characters.create(name_box.text, _class_id)
	if character.is_empty():
		$Center/Box/Problem.text = "The character could not be saved."
		return
	Characters.current = character
	get_tree().change_scene_to_file("res://scenes/area.tscn")


func _on_back_pressed() -> void:
	get_tree().change_scene_to_file("res://scenes/character_select.tscn")
