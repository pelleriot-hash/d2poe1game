extends Node
## Plays the game's sounds, music and background noise. What is what is in data/sounds.json.
## Effects and background noise go to the "Effects" volume, and music to the "Music" volume.

const DATA := "res://data/sounds.json"
const FOLDER := "res://assets/sounds/"
## How many effects can be heard at once. The oldest makes way.
const VOICES := 16
## The same sound again sooner than this is left out, so that a pack doesn't shout as one.
const AGAIN_MSEC := 60
const FADE_SECONDS := 2.0
const SILENT_DB := -60.0

var about: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DATA))
## The names of the music and background noise that play now, or "".
var music := ""
var ambience := ""
## The last effects asked for, newest last. The tests read it.
var heard: Array[String] = []
var _voices: Array[AudioStreamPlayer] = []
var _next := 0
var _last := {}
var _loops := {}
var _fades := {}


func _ready() -> void:
	# The menu clicks and the music goes on while the game is paused.
	process_mode = Node.PROCESS_MODE_ALWAYS
	for i: int in VOICES:
		_voices.append(_player(&"Effects"))
	get_tree().node_added.connect(_on_node_added)


## Plays one of the effects by its name in sounds.json. An unknown name is silent.
func play(sound: String) -> void:
	if not about.effects.has(sound):
		return
	var now := Time.get_ticks_msec()
	if now - int(_last.get(sound, -AGAIN_MSEC)) < AGAIN_MSEC:
		return
	_last[sound] = now
	heard.append(sound)
	if heard.size() > 20:
		heard.pop_front()
	var effect: Dictionary = about.effects[sound]
	var voice := _voices[_next]
	_next = (_next + 1) % VOICES
	voice.stream = load(FOLDER + effect.files.pick_random() + ".ogg")
	voice.volume_db = effect.get("volume", 0.0)
	var spread: float = effect.get("pitch", 0.0)
	voice.pitch_scale = 1.0 + randf_range(-spread, spread)
	voice.play()


## A monster's cry: `what` is "wake", "hurt" or "die". Monsters not in sounds.json only have the dying sound.
func monster(kind: String, what: String) -> void:
	var own: Dictionary = about.monsters.get(kind, about.monsters.other)
	play(own.get(what, ""))


## Sets the music and background noise of a place in sounds.json, fading over from what played before.
func place(where: String) -> void:
	var here: Dictionary = about.places[where]
	music = _fade_to(&"Music", music, here.get("music", ""))
	ambience = _fade_to(&"Effects", ambience, here.get("ambience", ""))


func _fade_to(bus: StringName, from: String, to: String) -> String:
	if from == to:
		return to
	if _loops.has(from):
		var old: AudioStreamPlayer = _loops[from]
		_fade(from, old, SILENT_DB).tween_callback(old.stop)
	if to != "":
		var loop: Dictionary = about.loops[to]
		if not _loops.has(to):
			var player := _player(bus)
			player.stream = load(FOLDER + loop.file + ".ogg")
			player.stream.loop = true
			player.volume_db = SILENT_DB
			_loops[to] = player
		if not _loops[to].playing:
			_loops[to].play()
		_fade(to, _loops[to], loop.get("volume", 0.0))
	return to


func _fade(id: String, player: AudioStreamPlayer, volume: float) -> Tween:
	if _fades.has(id):
		_fades[id].kill()
	var tween := create_tween()
	tween.tween_property(player, "volume_db", volume, FADE_SECONDS)
	_fades[id] = tween
	return tween


func _player(bus: StringName) -> AudioStreamPlayer:
	var player := AudioStreamPlayer.new()
	player.bus = bus
	add_child(player)
	return player


## Every button in the game clicks, wherever it is made.
func _on_node_added(node: Node) -> void:
	if node is BaseButton:
		node.pressed.connect(play.bind("click"))
