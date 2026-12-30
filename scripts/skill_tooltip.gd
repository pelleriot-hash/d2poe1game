class_name SkillTooltip
extends RichTextLabel
## What appears when the cursor is on a skill, from the plain text of its tooltip: the name,
## then every number and kind of damage in a colour of its own.

const TITLE_SIZE := 16
const TEXT_SIZE := 13
const TITLE_COLOR := "f2e6c4"
const TEXT_COLOR := "c4c0b6"
const NUMBER_COLOR := "a9c4ff"
const NEEDS_COLOR := "e8685a"
## What can be done, and how many points there are.
const HINT_COLOR := "8f8f94"
const WORD_COLORS := {
	"cold": "7fb2ff", "chill": "7fb2ff", "frost": "7fb2ff",
	"fire": "f08c55", "burn": "f08c55",
	"lightning": "e8d466", "shock": "e8d466",
	"magic": "c49ae0", "physical": "e6e1d6",
}


func _init(text_of_skill := "") -> void:
	bbcode_enabled = true
	fit_content = true
	autowrap_mode = TextServer.AUTOWRAP_OFF
	horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	add_theme_font_size_override("normal_font_size", TEXT_SIZE)
	text = coloured(text_of_skill)


static func coloured(plain: String) -> String:
	# Numbers with their signs, ranges and percent, or a word that has a colour.
	var find := RegEx.create_from_string("(?i)([+-]?\\d+(\\.\\d+)?(-\\d+(\\.\\d+)?)?%?)|\\b(" + "|".join(WORD_COLORS.keys()) + ")\\w*")
	var lines := plain.split("\n")
	var found: PackedStringArray = []
	for i: int in lines.size():
		var line := lines[i].replace("[", "[lb]")
		if i == 0:
			found.append("[font_size=%d][color=#%s]%s[/color][/font_size]" % [TITLE_SIZE, TITLE_COLOR, line])
		elif line.begins_with("Needs"):
			found.append("[color=#%s]%s[/color]" % [NEEDS_COLOR, line])
		elif line.begins_with("Click") or line.begins_with("Points:") or line.begins_with("Passive"):
			found.append("[color=#%s]%s[/color]" % [HINT_COLOR, line])
		else:
			var done := 0
			var tinted := ""
			for part: RegExMatch in find.search_all(line):
				var color: String = NUMBER_COLOR if part.get_string(1) != "" else WORD_COLORS[part.get_string(5).to_lower()]
				tinted += "%s[color=#%s]%s[/color]" % [line.substr(done, part.get_start() - done), color, part.get_string()]
				done = part.get_end()
			found.append("[color=#%s]%s[/color]" % [TEXT_COLOR, tinted + line.substr(done)])
	return "\n".join(found)
