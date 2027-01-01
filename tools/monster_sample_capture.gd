extends SceneTree
## Records a new monster next to the one it replaces, in the real cellar at the size the game draws them: standing,
## walking, two blows and the death. The pictures come from make_monster_samples.py (direction 1, density 2).
## Run: godot --path . -s tools/monster_sample_capture.gd --fixed-fps 20 -- <boss|common> <samples> <out dir> [frames]
## Then: ffmpeg -framerate 20 -i <out dir>/%04d.jpg -c:v libx264 -pix_fmt yuv420p clip.mp4
const FPS := 20.0

func _initialize() -> void:
	run()

func pictures(samples: String, who: String, sheet: String, count: int) -> Array:
	var out := []
	for i in count:
		var im := Image.load_from_file("%s/%s_%s_%02d.png" % [samples, who, sheet, i])
		im.fix_alpha_edges()
		im.generate_mipmaps()
		out.append(ImageTexture.create_from_image(im))
	return out

func caption(on: Node2D, words: String) -> void:
	var l := Label.new()
	l.text = words
	l.add_theme_font_size_override("font_size", 17)
	l.add_theme_color_override("font_color", Color("#e8dcc0"))
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, .9))
	l.add_theme_constant_override("outline_size", 6)
	l.z_index = 50
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.size = Vector2(200, 24)
	l.position = Vector2(-100, 14)
	on.add_child(l)

func run() -> void:
	await process_frame
	var args := OS.get_cmdline_user_args()
	var clip: String = args[0]
	var samples: String = args[1]
	var folder: String = args[2]
	var data := root.get_node("GameData")
	var ch := root.get_node("Characters")
	ch.current = {"id": "capture", "name": "Capture", "class": "northborn"}
	data.game.starting_area = "cathedral_cellar"
	# The lantern that would hang right in front of the new one.
	for part: Variant in data.areas.cathedral_cellar.values():
		if part is Array:
			for thing: Variant in part.duplicate():
				if thing is Dictionary and thing.get("id", "") == "crypt_lantern" and int(thing.at[0]) == 37:
					part.erase(thing)
	root.size = Vector2i(2560, 1440)
	change_scene_to_file("res://scenes/area.tscn")
	await create_timer(0.5).timeout
	var area := current_scene
	for m: Node in area.monsters.duplicate():
		m.queue_free()
	area.monsters.clear()
	area.targets.clear()
	area.get_node("Interface").hide()
	var boss := clip == "boss"
	var who := "priest" if boss else "skeleton"
	var AreaMapScript = load("res://scripts/area_map.gd")
	var PlayerScript = load("res://scripts/player.gd")
	# He stands to the side, for size.
	area.player.arrive(Vector2(36.6, 9.6))
	var camera: Camera2D = area.player.get_node("Camera")
	camera.zoom = Vector2.ONE * 0.75
	camera.position_smoothing_enabled = false
	camera.top_level = true
	var middle: Vector2 = AreaMapScript.to_screen(Vector2(32.4, 7.4))
	camera.global_position = middle
	var old: Dictionary = data.monsters.skeleton
	var size := 1.45 if boss else 1.0
	var tint := Color("#ffb46a") if boss else Color.WHITE
	var speed: float = float(old.speed) * PlayerScript.pace_factor(Vector2(0, 1), area.player.even_speed)
	var old_stride: float = old.stride
	var new_stride := 1.20 * 4.0 / 3.0 * 1.45 if boss else 1.45 * 4.0 / 3.0
	var idle_seconds := 3.4 if boss else 2.8
	var feet := {"stand": 40, "walk": 40, "attack": 84, "die": 104}
	var counts := {"stand": 16, "walk": 16, "attack": 16, "die": 14}
	var fresh := {}
	for sheet: String in counts:
		fresh[sheet] = pictures(samples, who, sheet, counts[sheet])
	var start_a := Vector2(32.0, 6.9)
	var start_b := Vector2(34.6, 6.9)
	var a := Node2D.new(); var sa := Sprite2D.new(); a.add_child(sa); area.objects.add_child(a)
	var b := Node2D.new(); var sb := Sprite2D.new(); b.add_child(sb); area.objects.add_child(b)
	caption(a, "Now")
	caption(b, "New")
	caption(area.player, "Northborn")
	for prop: Node in area.objects.get_children():
		if prop is Node2D and prop != a and prop != b and prop != area.player:
			var far: Vector2 = prop.position - AreaMapScript.to_screen(Vector2(34.6, 8.6))
			if absf(far.x) < 190 and absf(far.y) < 110:
				prop.hide()      # the lantern hanging over the boss would cover him
	sa.scale = Vector2.ONE * size
	sa.self_modulate = tint
	sa.vframes = 8
	sb.scale = Vector2.ONE * size * 0.5
	sb.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var walk_way := 3.4
	var walk_time := walk_way / speed
	var hit_time := 1.0 / float(old.attacks_per_second)
	var t0 := idle_seconds
	var t1 := t0 + walk_time
	var t2 := t1 + 2.0 * hit_time + 0.35
	var t3 := t2 + 0.9
	var total := t3 + 1.3
	var frame := 0
	var t := 0.0
	while t < total:
		var sheet := "walk"; var col := 0; var new_sheet := "stand"; var new_col := 0
		var way := clampf((t - t0) * speed, 0.0, walk_way)
		if t < t0:
			new_col = int(t / idle_seconds * 16) % 16
		elif t < t1:
			col = 1 + int(way / old_stride * 10) % 10
			new_sheet = "walk"; new_col = int(way / new_stride * 16) % 16
		elif t < t2:
			var k := (t - t1) / hit_time
			if k < 2.0:
				sheet = "attack"; new_sheet = "attack"
				col = mini(int(fmod(k, 1.0) * 10), 9); new_col = mini(int(fmod(k, 1.0) * 16), 15)
		else:
			var k := clampf((t - t2) / 0.9, 0.0, 0.999)
			sheet = "die"; new_sheet = "die"
			col = mini(int(k * 9), 8); new_col = mini(int(k * 14), 13)
		a.position = AreaMapScript.to_screen(start_a + Vector2(0, way))
		b.position = AreaMapScript.to_screen(start_b + Vector2(0, way))
		var about: Dictionary = old.sheets[sheet]
		sa.frame = 0
		sa.texture = load(about.image)
		sa.hframes = int(about.columns)
		sa.frame_coords = Vector2i(col, 1)
		sa.offset.y = about.feet - sa.texture.get_height() / 8.0 / 2.0
		sb.texture = fresh[new_sheet][new_col]
		sb.offset.y = feet[new_sheet] * 2.0 - sb.texture.get_height() / 2.0
		camera.global_position = middle
		await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().get_region(Rect2i(640, 360, 1280, 720)).save_jpg("%s/%04d.jpg" % [folder, frame], 0.95)
		frame += 1
		t += 1.0 / FPS
		if args.size() > 3 and frame >= int(args[3]):
			break
	print("frames ", frame, " speed ", speed, " anchors ", root.get_canvas_transform() * a.position)
	quit()
