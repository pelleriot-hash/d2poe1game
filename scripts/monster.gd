class_name Monster
extends Target
## An enemy: it notices the player, comes after them, attacks and dies. What it is comes from data/monsters.json.
## Its pictures come from tools/make_monsters.py. They show it from the same 8 sides as the characters', and lie close
## together in their sheets: data/monster_sheets.json says where.

## Its blow reaches the player now.
signal struck(monster: Monster)
signal died(monster: Monster)
## It noticed the player, or was hurt.
signal woke(monster: Monster)

enum { WAITING, HUNTING, ATTACKING, DEAD }

## How far into an attack the blow lands. It must match the art.
const HIT_AT := 0.4
## Someone who was in reach when the attack began can step back this far, in tiles, and still be hit.
const LEEWAY := 0.35
## It loses interest at this many times the distance at which it notices someone.
const GIVE_UP := 2.4
const REROUTE_SECONDS := 0.4
const DIE_SECONDS := 0.9
const BODY_SECONDS := 30.0
const FADE_SECONDS := 2.0
## A hit that takes at least this part of its life makes it flinch, which breaks off its attack.
const FLINCH_FROM := 0.25
const FLINCH_SECONDS := 0.25
const FLASH_SECONDS := 0.12
const CHILLED := Color(0.62, 0.8, 1.0)
const CLICK_AREA := Rect2(-37, -133, 74, 146)
## Monsters keep this far apart, and this far from the player, in tiles.
const ELBOW_ROOM := 0.85
const PLAYER_ROOM := 0.6

var about: Dictionary
## "normal", "magic", "rare" or "unique", and what that gives it. See data/monster_ranks.json.
var rank := "normal"
var bonus := {}
## Unique items only this one can leave behind: the chance in percent, by id in uniques.json.
var drops := {}
## Items this one leaves behind every time, by id in items.json, on top of everything else.
var always_drops: Array = []
## The names of its powers.
var powers: PackedStringArray = []
## The elements its blows do on top, and how many times the life they take it gets back.
var extra_damage: PackedStringArray = []
var leech := 0.0
var _no_healing_until := 0
var _tint := Color.WHITE
## Its id in monsters.json.
var kind := ""
## Every monster's sheets, kept loaded. One that nothing shows would be read from disk again the next
## time it is wanted, which would stall the game when a monster starts to attack, or dies.
static var _kept: Dictionary[String, Texture2D] = {}
var map: AreaMap
var prey: Player
## Where no monster goes and nobody is noticed: the town, in tiles. Empty where there is none.
var haven := Rect2()
## Every living monster in the area, to keep apart from.
var others: Array[Monster] = []
var max_life: int
var life: int
var state := WAITING
var _home: Vector2
var _route: PackedVector2Array = []
var _since_route := randf() * REROUTE_SECONDS
var _walked := 0.0
var _is_moving := false
## How far the attack is, from 0 to 1.
var _attack := 0.0
var _flinch := 0.0
## How many percent slower the cold makes it, and for how many seconds more.
var _chill := 0.0
var _chill_left := 0.0
var _age := 0.0
var _next_stroll := randf_range(1.0, 7.0)
## Its sheets in monster_sheets.json, the one that is shown, and which way it faces: a row of the sheets.
var _sheets: Dictionary
var _sheet := ""
var _facing := randi_range(0, Player.ROWS - 1)
## How much larger than others of its kind it is drawn.
var _scale := 1.0
## Where it is in its movement while it stands, in seconds. Each one starts somewhere else, so that a group doesn't
## move as one.
var _stood := randf() * 60.0
## The cursor is on it.
var _lit := false


func _init(new_about: Dictionary, at: Vector2) -> void:
	super(new_about, at)
	max_life = randi_range(int(about.life[0]), int(about.life[1]))
	life = max_life
	_home = at


func setup(area_map: AreaMap, player: Player, everyone: Array[Monster]) -> void:
	map = area_map
	prey = player
	others = everyone


## An area can hold stronger monsters than monsters.json describes: each level above the first adds
## what "per_level" in monster_ranks.json says. Call this before `promote`.
func scale_to(level: int, ranks: Dictionary) -> void:
	var above := level - 1
	if above <= 0:
		return
	var per: Dictionary = ranks.per_level
	about = about.duplicate(true)
	max_life = roundi(max_life * (1.0 + per.life * above))
	life = max_life
	var damage_times: float = 1.0 + per.damage * above
	about.damage = [about.damage[0] * damage_times, about.damage[1] * damage_times]
	about.accuracy *= 1.0 + per.accuracy * above
	about.xp *= 1.0 + per.xp * above
	about.level = level


## Makes it stronger than others of its kind. Call this once, before the fight.
func promote(new_rank: String, chosen: Array, ranks: Dictionary, own_name := "") -> void:
	rank = new_rank
	bonus = ranks.ranks[rank]
	about = about.duplicate(true)
	var life_times: float = bonus.life
	var damage_times: float = bonus.damage
	for id: String in chosen:
		var power: Dictionary = ranks.powers[id]
		powers.append(power.name)
		life_times *= power.get("life", 1.0)
		damage_times *= power.get("damage", 1.0)
		about.speed *= power.get("speed", 1.0)
		about.attacks_per_second *= power.get("attacks_per_second", 1.0)
		about.accuracy *= power.get("accuracy", 1.0)
		about.evasion += power.get("evasion_added", 0.0)
		leech += power.get("leech", 0.0)
		if power.has("extra"):
			extra_damage.append(power.extra)
	max_life = roundi(max_life * life_times)
	life = max_life
	about.damage = [about.damage[0] * damage_times, about.damage[1] * damage_times]
	title = own_name if own_name != "" else "%s %s" % [powers[0], about.name]
	_tint = Color(bonus.tint) if about.get("tinted", true) else Color.WHITE
	_scale = bonus.scale
	_sprite.scale = Vector2.ONE * _scale / _sheets.density
	_sprite.self_modulate = _tint


## For this long it can't get any life back.
func stop_healing(seconds: float) -> void:
	_no_healing_until = Time.get_ticks_msec() + int(seconds * 1000.0)


func heal(amount: int) -> void:
	if not is_dead() and Time.get_ticks_msec() >= _no_healing_until:
		life = mini(max_life, life + amount)


func _dress(new_about: Dictionary) -> void:
	about = new_about
	_sheets = GameData.monster_sheets[about.sheets]
	for id: String in ["stand", "walk", "attack", "die"]:
		var image: String = _sheets[id].image
		if not _kept.has(image):
			_kept[image] = load(image)
	_sprite.centered = false
	_sprite.region_enabled = true
	_sprite.scale = Vector2.ONE / _sheets.density
	_show("stand", 0.0)


## Shows a movement at a moment from 0 to 1.
func _show(id: String, moment: float) -> void:
	var sheet: Dictionary = _sheets[id]
	if _sheet != id:
		_sheet = id
		_sprite.texture = _kept[sheet.image]
	var columns: int = sheet.columns
	# Where the picture lies in the sheet, its size, and where its corner is, seen from the feet.
	var cell: Array = sheet.cells[_facing][clampi(int(moment * columns), 0, columns - 1)]
	_sprite.region_rect = Rect2(cell[0], cell[1], cell[2], cell[3])
	_sprite.offset = Vector2(cell[4], cell[5])


## Stronger monsters are drawn larger, and can be clicked over all of that.
func _picture() -> Rect2:
	return Rect2(CLICK_AREA.position * _scale, CLICK_AREA.size * _scale)


func is_dead() -> bool:
	return state == DEAD


func is_under(screen_point: Vector2) -> bool:
	return not is_dead() and super(screen_point)


## Its name and life are shown at the top of the screen instead of above it.
func highlight(pointed_at: bool) -> void:
	_lit = pointed_at and not is_dead()
	HoverOutline.show_on(_sprite, _lit, HoverOutline.ENEMY, _sheets.density)


func roll_damage() -> int:
	# Parts of a point count by chance, so that small numbers can still be tuned finely.
	return maxi(1, CharacterStats.round_by_chance(randf_range(about.damage[0] - 0.5, about.damage[1] + 0.5)))


## Resistances, in percent, take their part off each type of damage.
func damage_from(damages: Dictionary) -> float:
	var left := {}
	for type: String in damages:
		left[type] = damages[type] * (1.0 - about.get("resistances", {}).get(type, 0.0) / 100.0)
	return super(left)


## Makes it move and attack slower for a while. The strongest chill counts.
func chill(percent: float, seconds: float) -> void:
	if percent >= _chill:
		_chill = minf(percent, 90.0)
		_chill_left = seconds


func _warm_up(delta: float) -> void:
	_chill_left -= delta
	if _chill_left <= 0.0:
		_chill = 0.0


## What its speed on foot and with its attacks is multiplied with.
func pace() -> float:
	return 1.0 - _chill / 100.0


func take_hit(damage: int, from: Vector2, critical := false) -> void:
	if is_dead():
		return
	super(damage, from, critical)
	if damage <= 0:
		_seconds_since_hit = INF
	else:
		life = maxi(0, life - damage)
		if life == 0:
			_die(from)
			return
		Sounds.monster(kind, "hurt")
		if damage >= max_life * FLINCH_FROM:
			_flinch = FLINCH_SECONDS
			if state == ATTACKING and _attack < HIT_AT:
				state = HUNTING
	wake()


## Forgets the player, such as when they leave the area.
func rest() -> void:
	if is_dead():
		return
	state = WAITING
	_home = grid_position
	_attack = 0.0
	_route.clear()


## Starts hunting, wherever the player is.
func wake() -> void:
	if state == WAITING and not _out_of_reach():
		state = HUNTING
		_route.clear()
		Sounds.monster(kind, "wake")
		woke.emit(self)


## Whether the player is dead or safe in town.
func _out_of_reach() -> bool:
	return prey.is_dead() or haven.has_point(prey.grid_position)


func _die(from: Vector2) -> void:
	state = DEAD
	highlight(false)
	_age = 0.0
	_face(from - grid_position)
	_show("die", 0.0)
	Sounds.monster(kind, "die")
	died.emit(self)


func _face(direction: Vector2) -> void:
	if direction.length() > 0.001:
		_facing = Player.facing_row(direction)


func _process(delta: float) -> void:
	_seconds_since_hit += delta
	_warm_up(delta)
	_is_moving = false
	match state:
		DEAD:
			_lie(delta)
			return
		WAITING:
			_wait(delta)
		HUNTING:
			_hunt(delta)
			_keep_apart(delta)
		ATTACKING:
			_go_on_attacking(delta)
			_keep_apart(delta)
	_stood += delta * pace()
	if state == ATTACKING:
		_show("attack", _attack)
	elif _is_moving:
		# A larger one takes longer steps.
		_show("walk", fposmod(_walked / (about.stride * _scale), 1.0))
	else:
		_show("stand", fposmod(_stood / _sheets.stand_seconds, 1.0))
	var bright := 1.3 if _lit else 1.0
	if _seconds_since_hit < FLASH_SECONDS:
		bright = 1.7
	_sprite.modulate = Color(bright, bright, bright) * (CHILLED if _chill > 0.0 else Color.WHITE)
	position = AreaMap.to_screen(grid_position)


func _wait(delta: float) -> void:
	if not _out_of_reach() and grid_position.distance_to(prey.grid_position) < about.sight \
			and (_passes_walls() or map.can_hit_across(grid_position, prey.grid_position)):
		wake()
		return
	_next_stroll -= delta
	if _next_stroll <= 0.0:
		_next_stroll = randf_range(3.0, 9.0)
		var goal := _home + Vector2.from_angle(randf() * TAU) * randf_range(0.3, 1.4)
		if map.can_walk_straight(grid_position, goal):
			_route = [goal]
	if not _route.is_empty():
		_follow_route(delta, 0.45)


func _hunt(delta: float) -> void:
	var away := grid_position.distance_to(prey.grid_position)
	if _out_of_reach() or away > about.sight * GIVE_UP:
		state = WAITING
		_home = grid_position
		_route.clear()
		return
	if _flinch > 0.0:
		_flinch -= delta
		return
	if _in_reach(0.0):
		_face(prey.grid_position - grid_position)
		state = ATTACKING
		_attack = 0.0
		return
	_since_route += delta
	if _passes_walls() or map.can_walk_straight(grid_position, prey.grid_position):
		_route = [prey.grid_position]
	elif _since_route >= REROUTE_SECONDS or _route.is_empty():
		_since_route = 0.0
		_route = map.route(grid_position, prey.grid_position)
	_follow_route(delta, 1.0)


func _in_reach(more: float) -> bool:
	return grid_position.distance_to(prey.grid_position) <= size / 2.0 + AreaMap.BODY + about.reach + more \
			and (_passes_walls() or map.can_hit_across(grid_position, prey.grid_position))


func _go_on_attacking(delta: float) -> void:
	var before := _attack
	_attack += delta * about.attacks_per_second * pace()
	if before < HIT_AT and _attack >= HIT_AT and not _out_of_reach() and _in_reach(LEEWAY):
		struck.emit(self)
	if _attack >= 1.0:
		state = HUNTING


func _passes_walls() -> bool:
	return about.get("through_walls", false)


func _follow_route(delta: float, haste: float) -> void:
	if _route.is_empty():
		return
	var step := _route[0] - grid_position
	var way: float = about.speed * haste * pace() * Player.pace_factor(step, prey.even_speed) * delta
	if haven.has_point(grid_position + step.limit_length(way)):
		_route.clear()
		return
	_face(step)
	_is_moving = true
	_walked += minf(way, step.length())
	if step.length() <= way:
		grid_position = _route[0]
		_route.remove_at(0)
	else:
		grid_position += step.normalized() * way


## Pushes it away from others that are too close, so that a group surrounds the player.
func _keep_apart(delta: float) -> void:
	var push := Vector2.ZERO
	for other: Monster in others:
		if other == self:
			continue
		var off := grid_position - other.grid_position
		var far := off.length()
		if far < ELBOW_ROOM:
			push += (off / far if far > 0.01 else Vector2.from_angle(randf() * TAU)) * (1.0 - far / ELBOW_ROOM)
	var from_prey := grid_position - prey.grid_position
	if from_prey.length() < PLAYER_ROOM and not prey.is_dead():
		push += (from_prey.normalized() if from_prey.length() > 0.01 else Vector2.from_angle(randf() * TAU)) * (1.0 - from_prey.length() / PLAYER_ROOM) * 2.0
	if push == Vector2.ZERO:
		return
	var goal: Vector2 = grid_position + push.limit_length() * about.speed * pace() * 1.2 * delta
	if not haven.has_point(goal) and (_passes_walls() or map.fits(goal)):
		grid_position = goal


## Falls, lies there for a while and fades.
func _lie(delta: float) -> void:
	_age += delta
	_sprite.modulate = Color.WHITE
	_show("die", _age / DIE_SECONDS)
	var stays := BODY_SECONDS if about.get("leaves_body", true) else 0.0
	var left := DIE_SECONDS + stays + FADE_SECONDS - _age
	modulate.a = clampf(left / FADE_SECONDS, 0.0, 1.0)
	if left <= 0.0:
		queue_free()
