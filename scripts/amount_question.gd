class_name AmountQuestion
extends Question
## Asks for an amount of gold, such as how much to put in the stash.

var _most := 0

@onready var amount: LineEdit = $Center/Panel/Box/Amount


func _ready() -> void:
	amount.text_changed.connect(_keep_digits)
	amount.text_submitted.connect(func(_text: String) -> void: answer(true))
	amount.gui_input.connect(_on_amount_input)


## Starts with all of it filled in. `on_yes` is called with the chosen amount.
func ask_amount(text: String, most: int, on_yes: Callable) -> void:
	_most = most
	amount.text = str(most)
	ask(text, func() -> void: on_yes.call(clampi(amount.text.to_int(), 0, _most)))
	amount.grab_focus()
	amount.edit()
	amount.select_all()


## Leaves out anything that isn't a digit, and never goes above what is possible.
func _keep_digits(text: String) -> void:
	var digits := ""
	for letter: String in text:
		if letter >= "0" and letter <= "9":
			digits += letter
	if digits.to_int() > _most:
		digits = str(_most)
	if digits != text:
		amount.text = digits
		amount.caret_column = digits.length()


func _on_amount_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):
		amount.accept_event()
		answer(false)
