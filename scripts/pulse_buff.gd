class_name PulseBuff
extends RefCounted
## A buff that pulses for a while after a hit. Another hit makes it last its full time again.

## What SkillNumbers.strike gave when it started.
var numbers: Dictionary = {}
## Whether the hit was with the left hand, whose weapon the pulses then use.
var left_hand := false
var _left := 0.0
var _since_pulse := 0.0


func start(new_numbers: Dictionary, with_left_hand: bool) -> void:
	# The next pulse still comes when it would have, or fast attacks would hold them all back.
	if not is_active():
		_since_pulse = 0.0
	numbers = new_numbers
	left_hand = with_left_hand
	_left = numbers.seconds


func stop() -> void:
	_left = 0.0


func is_active() -> bool:
	return _left > 0.0


## Returns how many pulses are due in this time.
func advance(delta: float) -> int:
	if not is_active():
		return 0
	_since_pulse += minf(delta, _left)
	_left -= delta
	var due := int(_since_pulse / numbers.every)
	_since_pulse -= due * numbers.every
	return due
