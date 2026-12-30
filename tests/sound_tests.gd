extends RefCounted
## The sounds and music: everything named in data/sounds.json is there and plays on the right volume.


func run(tests: SceneTree) -> void:
	var sounds: Node = tests.root.get_node("Sounds")
	var about: Dictionary = sounds.about
	var missing := []
	for effect: Dictionary in about.effects.values():
		for file: String in effect.files:
			if not ResourceLoader.exists(sounds.FOLDER + file + ".ogg"):
				missing.append(file)
	for loop: Dictionary in about.loops.values():
		if not ResourceLoader.exists(sounds.FOLDER + loop.file + ".ogg"):
			missing.append(loop.file)
	tests.check(missing.is_empty(), "every sound file is there: %s" % [missing])
	for kind: Dictionary in about.monsters.values():
		for effect: String in kind.values():
			tests.check(about.effects.has(effect), "there is an effect called %s" % effect)
	sounds.place("camp")
	tests.check(sounds.music == "camp" and sounds.ambience == "fire", "the camp has its music and fire")
	sounds.place("wild")
	tests.check(sounds.music == "wild" and sounds.ambience == "wind", "the wild has its music and wind")
	tests.check(sounds._loops.wild.bus == &"Music" and sounds._loops.wind.bus == &"Effects", "music and noise follow their own volumes")
	tests.check(sounds._loops.wild.stream.loop, "music starts over when it ends")
	var button := Button.new()
	tests.root.add_child(button)
	sounds.heard.clear()
	button.pressed.emit()
	tests.check("click" in sounds.heard, "a button clicks")
	button.free()
