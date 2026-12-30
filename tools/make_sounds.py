#!/usr/bin/env python3
"""Makes assets/sounds and docs/sounds.md from free recordings on OpenGameArt.
All of them are CC0 (public domain): they may be used in a game that is sold, and shared in a public repository.
Run: python3 tools/make_sounds.py <folder for the downloads>    (needs ffmpeg, and py7zr for two packs)
"""
import pathlib
import re
import subprocess
import sys
import urllib.request
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "sounds"
FILES = "https://opengameart.org/sites/default/files/"
PAGE = "https://opengameart.org/content/"

# Source: page, author, file.
SOURCES = {
    "eternal": ("eternal-sleep", "The Oracle", "10_eternal_sleep.flac"),
    "small": ("small-things", "3xBlast", "small%20things.ogg"),
    "waste": ("horror-atmosphere", "SubspaceAudio", "Juhani%20Junkala%20-%20Post%20Apocalyptic%20Wastelands%20%5BLoop%20Ready%5D.ogg"),
    "fire": ("fireplace-sound-loop", "PagDev", "fire.wav"),
    "wind": ("wind1", "Luke.RUSTLTD", "wind1.wav"),
    "rpg": ("rpg-sound-pack", "artisticdude", "rpg_sound_pack.zip"),
    "rpg80": ("80-cc0-rpg-sfx", "rubberduck", "80-CC0-RPG-SFX_0.zip"),
    "creature": ("80-cc0-creature-sfx", "rubberduck", "80-CC0-creature-SFX_0.zip"),
    "hits": ("37-hitspunches", "qubodup", "independent_nu_ljudbank-hits_and_punches.7z"),
    "bones": ("bones-rattle", "congusbongus", "bones_rattle.zip"),
    "bottle": ("liquid-bottle-drink-set", "qubodup", "qubodup-bottle-and-drink-sounds.7z"),
    "teleport": ("teleport-spell", "Ogrebane", "teleport.wav"),
    "ui": ("51-ui-sound-effects-buttons-switches-and-clicks", "Kenney", "UI_SFX_Set.zip"),
}

PACK = "RPG Sound Pack/"
BOTTLE = "qubodup-bottle-and-drink-sounds/"
# Name of the game's file: (source, file inside it).
EFFECTS = {
    "click": ("ui", "click1.wav"),
    "swing_1": ("rpg", PACK + "battle/swing.wav"),
    "swing_2": ("rpg", PACK + "battle/swing2.wav"),
    "swing_3": ("rpg", PACK + "battle/swing3.wav"),
    "hit_1": ("hits", "hits/hit09.mp3.flac"),
    "hit_2": ("hits", "hits/hit12.mp3.flac"),
    "hit_3": ("hits", "hits/hit25.mp3.flac"),
    "hit_4": ("hits", "hits/hit32.mp3.flac"),
    "wood_1": ("rpg80", "item_wood_01.ogg"),
    "wood_2": ("rpg80", "item_wood_03.ogg"),
    "hurt_1": ("creature", "grunt_02.ogg"),
    "hurt_2": ("creature", "grunt_04.ogg"),
    "death": ("creature", "scream_02.ogg"),
    "corpse_wake": ("rpg", PACK + "NPC/gutteral beast/mnstr1.wav"),
    "corpse_hurt": ("rpg", PACK + "NPC/gutteral beast/mnstr15.wav"),
    "corpse_die": ("rpg", PACK + "NPC/gutteral beast/mnstr5.wav"),
    "bones_1": ("bones", "0.ogg"),
    "bones_2": ("bones", "2.ogg"),
    "bones_3": ("bones", "5.ogg"),
    "bones_die": ("rpg80", "stones_02.ogg"),
    "ghost_wake": ("rpg", PACK + "NPC/shade/shade12.wav"),
    "ghost_hurt": ("rpg", PACK + "NPC/shade/shade2.wav"),
    "ghost_die": ("rpg", PACK + "NPC/shade/shade8.wav"),
    "monster_die": ("rpg80", "creature_die_01.ogg"),
    "drop_1": ("rpg", PACK + "inventory/metal-small1.wav"),
    "drop_2": ("rpg80", "item_misc_01.ogg"),
    "drop_gem": ("rpg80", "item_gem_01.ogg"),
    "drop_rare": ("rpg", PACK + "inventory/metal-ringing.wav"),
    "gold_drop": ("rpg80", "item_coins_01.ogg"),
    "gold_1": ("rpg", PACK + "inventory/coin2.wav"),
    "gold_2": ("rpg", PACK + "inventory/coin3.wav"),
    "pickup": ("rpg", PACK + "inventory/cloth-heavy.wav"),
    "potion_1": ("bottle", BOTTLE + "swallow-02.flac"),
    "potion_2": ("bottle", BOTTLE + "swallow-05.flac"),
    "portal": ("teleport", None),
    "waypoint": ("rpg80", "spell_01.ogg"),
    "level_up": ("rpg", PACK + "battle/magic1.wav"),
    "quest": ("rpg", PACK + "interface/interface3.wav"),
}
# Name: (source, loudness, channels, most seconds).
LOOPS = {
    "music_menu": ("eternal", -20, 2, 240),
    "music_camp": ("small", -22, 2, None),
    "music_wild": ("waste", -22, 2, None),
    "ambience_fire": ("fire", -30, 1, None),
    "ambience_wind": ("wind", -32, 1, None),
}


def fetch(folder, name):
    page, _, file = SOURCES[name]
    path = folder / name / urllib.request.unquote(file)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        request = urllib.request.Request(FILES + file, headers={"User-Agent": "asset-fetch"})
        path.write_bytes(urllib.request.urlopen(request, timeout=600).read())
        if path.suffix == ".zip":
            zipfile.ZipFile(path).extractall(path.parent)
        elif path.suffix == ".7z":
            import py7zr
            py7zr.SevenZipFile(path).extractall(path.parent)
    return path


def ffmpeg(*args):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-y", *map(str, args)],
                          check=True, capture_output=True, text=True).stderr


def save(source, name, filters, channels, quality, before=()):
    ffmpeg(*before, "-i", source, "-af", filters, "-ac", channels, "-ar", 44100, "-map_metadata", -1,
           "-c:a", "libvorbis", "-q:a", quality, "-fflags", "+bitexact", OUT / (name + ".ogg"))


def main():
    folder = pathlib.Path(sys.argv[1])
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (source, inside) in EFFECTS.items():
        path = fetch(folder, source)
        if inside:
            path = path.parent / inside
        trim = "silenceremove=start_periods=1:start_threshold=-50dB"
        report = ffmpeg("-i", path, "-af", trim + ",volumedetect", "-f", "null", "-")
        peak = float(re.search(r"max_volume: (-?[\d.]+)", report).group(1))
        save(path, name, "%s,volume=%.1fdB" % (trim, -3.0 - peak), 1, 4)
    for name, (source, loudness, channels, seconds) in LOOPS.items():
        filters = "loudnorm=I=%d:TP=-3:LRA=20" % loudness
        before = []
        if seconds:
            before = ["-t", seconds]
            filters += ",afade=t=in:d=2,afade=t=out:st=%d:d=6" % (seconds - 6)
        save(fetch(folder, source), name, filters, channels, 2, before)
    lines = ["# Sounds and music", "",
             "Every recording is from [OpenGameArt](https://opengameart.org) and is "
             "[CC0](https://creativecommons.org/publicdomain/zero/1.0/) (public domain): it may be used in a game "
             "that is sold and shared in this public repository, and nobody has to be credited. "
             "The licence was read on each page below on 30 December 2026.", "",
             "The files in `assets/sounds` are trimmed and made equally loud by `tools/make_sounds.py`. "
             "What plays when is in `data/sounds.json`.", "",
             "| Source | Author | Licence | Files made from it |", "|---|---|---|---|"]
    for key, (page, author, _) in SOURCES.items():
        made = [n for n, v in {**EFFECTS, **LOOPS}.items() if v[0] == key]
        lines.append("| [%s](%s%s) | %s | CC0 | %s |" % (page, PAGE, page, author, ", ".join("`%s.ogg`" % n for n in made)))
    (ROOT / "docs" / "sounds.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
