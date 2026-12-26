# -*- coding: utf-8 -*-
"""What Was Winter Like in a Viking Longhouse? (Mazda Podcast · A Day in the Ancient World, Ep 4): build
../video.yaml, ../script.md and ../prompter/* from beats.py. Adapted from videos/day-deir-el-medina-en/process/gen_en.py (calm format).

    cd khordegir-studio/videos/day-viking-longhouse-en && python3 process/gen_en.py
Then:  cd ../.. && python3 -m khordegir lint videos/day-viking-longhouse-en

Calm cinema (PRINCIPLES.md → "Calm cinema", 2026-12-21): `edit_style: calm` (stage/calm.js). The narration comes from
beats.py, the picture from visuals.py: 2–3 shots per beat (photos, high-res details and traverses from img/hd/, muted
PD/CC clips from img/clips/), each with one slow eased camera move, cross-dissolving so the picture changes about every
8–14 s; gentle transitions in rotation (dip to warm black at chapters); ambient life per scene (snow, dust, hearth and
candle glow, mist) over a breathing vignette and film grain; animated chapter title cards. Still forbidden: whooshes,
hits, flashes, kinetic text, fast cuts. The pictures are pre-graded warm and dim (img/, process/hd_images.py).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
VDIR = HERE.parent
STUDIO = VDIR.parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(STUDIO))

import beats as BT  # noqa: E402
import visuals as VS  # noqa: E402

TITLE = "What Was Winter Like in a Viking Longhouse? | Calm History"
WPM = 110.0          # target narration pace
FADE = 0.4           # soft fade between beats (studio soft-fade ≈ 0.3 s + breath)
PAUSE_RE = re.compile(r"\[pause\s*(\d+(?:\.\d+)?)\s*s\]", re.I)

SOURCES = [
    "Wikipedia, Ohthere of Hålogaland (his account in the Old English Orosius, after Thorpe 1900: reindeer, cattle, Sami tax, walrus teeth, the voyage north, manuscripts). https://en.wikipedia.org/wiki/Ohthere_of_H%C3%A5logaland",
    "Hávamál, tr. H. A. Bellows, The Poetic Edda (1936), at sacred-texts. https://sacred-texts.com/neu/poe/poe04.htm",
    "Wikipedia, Hávamál (date estimate 900-1000, Codex Regius, guest's section). https://en.wikipedia.org/wiki/H%C3%A1vam%C3%A1l",
    "Wikipedia, Codex Regius (1270s, 45 vellum leaves, 1662 gift to Frederick III, return 21 April 1971). https://en.wikipedia.org/wiki/Codex_Regius",
    "National Museum of Denmark, Viking homes (long fireplace, plank beds, animals at one end, no chimneys or windows). https://en.natmus.dk/historical-knowledge/denmark/prehistoric-period-until-1050-ad/the-viking-age/the-people/viking-homes/",
    "Hurstwic, Longhouses in the Viking Age (benches, smoke holes, box-beds). https://www.hurstwic.com/history/articles/daily_living/text/longhouse.htm",
    "Hurstwic, Turf Houses in the Viking Age (Stöng, Hekla 1104, skyr vats). https://www.hurstwic.com/history/articles/daily_living/text/Turf_Houses.htm",
    "Swedish History Museum, The Viking World: Dark - but warm and colourful (lamps, torches, benches, warp-weighted loom). https://vikingar.historiska.se/objects.php?e=no&l=en&showcase=89746b11-7de6-4711-8288-c096ef1b36ff",
    "Wikipedia, Lofotr Viking Museum (the chieftain's house at Borg, 83 m). https://en.wikipedia.org/wiki/Lofotr_Viking_Museum",
    "Wikipedia, Þjóðveldisbærinn Stöng (reconstruction, Hekla 1104). https://en.wikipedia.org/wiki/%C3%9Ej%C3%B3%C3%B0veldisb%C3%A6rinn_St%C3%B6ng",
    "Wikipedia, Polar night (Tromsø, about 1 December to 10 January). https://en.wikipedia.org/wiki/Polar_night",
    "Wikipedia, Tafl games (hnefatafl; pieces from Birka). https://en.wikipedia.org/wiki/Tafl_games",
    "Wikipedia, Yule (Hákonar saga góða: midwinter night, three days). https://en.wikipedia.org/wiki/Yule",
    "Wikipedia, Ahmad ibn Fadlan (922, the Rus on the Volga). https://en.wikipedia.org/wiki/Ahmad_ibn_Fadlan",
]

# Background bed (PRINCIPLES: "Sleep Stories" profile, beatless, ~-30 LUFS under the voice, credit in the description).
# Same settings as the bundled `sleep` preset (khordegir/music.py PRESETS) with the drift bed instead of the piano.
# Finish:  python3 -m khordegir finish <take> --music sleep-ambient-drift-cc0 --music-level -14 --music-duck 0 \
#          --music-fade-in 5 --music-fade-out 10      (or Studio → Export profile "Sleep Stories", track "Too Brief A Time …")
MUSIC = {
    "profile": "sleep",
    "tracks": ["sleep-ambient-drift-cc0"],
    "level": -14.0, "duck": 0.0, "fade_in": 5.0, "fade_out": 10.0, "xfade": 8.0,
    "title": "Too Brief A Time To Be Anything",
    "artist": "HoliznaCC0",
    "album": "Space, Sleep, Meditation",
    "license": "CC0 1.0 (public domain dedication) - no credit required; credited anyway",
    "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
    "source": "https://freemusicarchive.org/music/holiznacc0/space-sleep-meditation/too-brief-a-time-to-be-anything/",
    "original": "FMA download 2026-12-21: 45:00, 256 kbps MP3, sha256 161daca3df08017953dbe013bcdf5e59025900a055591b6d1e0a49c71703cd4f",
    "bundled_file": "khordegir/assets/music/sleep-ambient-drift-cc0.mp3 = original 0:20-15:20 (matched to the download, correlation 1.0), 3 s fade-in, 10 s fade-out, -18 LUFS",
    "credit": "Music: \"Too Brief A Time To Be Anything\" by HoliznaCC0 (Free Music Archive), CC0 1.0 public domain.",
}
# The `youtube:` block (khordegir/youtube.py BLOCK_KEYS; validated by validate_block). Chapters are computed from the 110 wpm
# estimate in write_yaml(); RE-TIME THEM FROM THE REAL TAKE before publishing (PLAN.md §3).
ALT_TITLES = [
    "The Viking Who Told a King About His Reindeer | Calm History",
    "Fire for Frozen Knees: A Winter Day in a Viking Longhouse | Calm History",
    "How Did the Vikings Survive Winter? | Calm History",
    "A Day in the Viking North, Where the Sun Never Rose | Calm History",
]
SUMMARY = (
    "Around the year 890, a Norwegian named Ohthere told Alfred, king of the English, that he lived further north than any other Norseman. "
    "He owned 600 tame reindeer but only 20 cattle, 20 sheep and 20 pigs, and the king's scholars wrote his words down in Old English.\n\n"
    "Tonight we spend a winter day in the Viking north, where around midwinter the sun does not rise for weeks: the longhouse with its long fire, "
    "benches and cattle under the same roof, the chieftain's hall at Borg in Lofoten, the skyr vats of Stöng in Iceland, the loom, the game of "
    "hnefatafl, the midwinter feast, the Hávamál's rules for a guest who comes in with frozen knees, Ibn Fadlan's outsider's eye, and what Ohthere "
    "carried all the way to the king.\n\n"
    "A note on pictures: the longhouses shown are modern reconstructions built on excavated sites (Borg, Stöng, Hedeby); the illustration of the "
    "stranger at the door is W. G. Collingwood's (1908)."
)
TAGS = ["calm history", "history for bedtime", "relaxing history", "history stories", "history to fall asleep to", "a day in the life",
        "vikings", "viking longhouse", "viking winter", "viking daily life", "norse history", "havamal", "ohthere", "ottar of halogaland",
        "king alfred", "polar night", "lofotr", "viking age documentary", "norse mythology poems", "mazda podcast"]
IMAGE_CREDITS = (
    "Images via Wikimedia Commons: British Library, Cotton Tiberius B i (public domain); B. Thorpe's edition (1900); Codex Regius (public domain); "
    "W. G. Collingwood, The Stranger at the Door (1908, public domain); Ibn Fadlan manuscript, Mashhad (public domain); silver penny of Alfred, CNG "
    "(CC BY-SA 2.5); Tromsø by Osopolar (CC BY-SA 3.0); polar night by Algkalv (CC BY 3.0); J. C. Dahl, Megalith Grave in Winter (public domain); "
    "Sami photographs, National Library of Norway (CC BY 2.0) and Granbergs (public domain); walrus by Nixette (CC BY-SA 4.0); walrus skull by Mike Peel "
    "(CC BY-SA 2.0 UK); Lofotr Viking Museum by Gerd Eichmann (CC BY-SA 4.0), Brage Aronsen (CC BY-SA 4.0), Jon Olav Eikenes (CC BY 2.0) and "
    "Finn Bjørklid (CC BY-SA 4.0); Stöng reconstruction by Thomas Ormston (CC BY-SA 3.0) and Gernot Keller (CC BY 3.0); loom at Hedeby by Kai-Erik Ballak "
    "(CC BY-SA 3.0); loom drawing, Alfred Barlow 1878 (public domain); Birka game pieces, picture stones and clothing, Swedish History Museum, by Berig "
    "(CC BY-SA 4.0) and the museum (CC BY 2.5). Video: Candle by Bautsch (CC0); Valley Forge Yule Log, National Park Service (public domain)."
)


def youtube_block(chapter_lines):
    srcs = "\n".join("- " + s.split(" https://")[0].rstrip(".") + ": https://" + s.split(" https://", 1)[1] for s in SOURCES)
    desc = ("Welcome to Mazda Podcast. Settle in, get comfortable, and join me for a calm story from history.\n\n" + SUMMARY + "\n\n"
            "Chapters\n" + "\n".join(chapter_lines) + "\n\nSources\n" + srcs + "\n\n" + MUSIC["credit"] + "\n\n" + IMAGE_CREDITS + "\n\n"
            "A Day in the Ancient World: one ordinary day in one real place in history, told calmly. Next: Edo, the city that became Tokyo.\n\n"
            "If you enjoyed this quiet walk through the past, you are warmly welcome to subscribe for the next story.\n\n"
            "#history #calmhistory #historystories #vikings #norsehistory")
    return {
        "title": TITLE, "alternate_titles": ALT_TITLES,
        "ab_test": {"A": TITLE, "B": ALT_TITLES[0]},
        "thumbnail": {"file": "thumbnail.jpg", "text": "FIRE FOR FROZEN KNEES",
                      "concept": "Thumbnail A: the reconstructed longhouse at Borg (Lofotr) in warm dim grade on the right; gold kicker 'VIKING WINTER' and cream/gold 'Fire for / frozen knees' on charcoal at the left; Mazda Podcast crest (1280x720). B: '600 REINDEER' over the polar twilight at Tromsø."},
        "hook_15s": "Around the year 890, a Norwegian named Ohthere told the king of the English that he lived further north than any other Norseman. He owned six hundred reindeer, and twenty pigs.",
        "description": desc, "tags": TAGS,
        "playlist": "a-day-in-the-ancient-world", "playlist_position": 4,
        "publish_at": "2027-01-18T20:00:00Z", "synthetic_media": False, "political": False,
        "chapters": chapter_lines,
        "pinned_comment": ("Thank you for spending a winter night in the longhouse with us. 🔥 'Fire he needs who with frozen knees has come from the cold without.' "
                           "Ohthere brought a king walrus ivory. What would you bring to show someone where you live?"),
        "shorts": [
            {"beats": [1, 2], "seconds": 58, "hook_caption": "600 REINDEER, 20 PIGS", "title": "The Viking who told a king about his reindeer"},
            {"beats": [19, 20], "seconds": 55, "hook_caption": "FIRE FOR FROZEN KNEES", "title": "The Viking rules for a guest"},
        ],
    }


HEADER = """# What Was Winter Like in a Viking Longhouse? — Mazda Podcast · A Day in the Ancient World, Ep 4 — GENERATED by process/gen_en.py
# from process/beats.py. Edit the narration in process/beats.py and re-run the generator; never hand-edit `say` here.
# Calm cinema (edit_style: calm, PRINCIPLES.md → "Calm cinema"): theme mazda-media (English, LTR) · presenter hidden ·
# 1–3 cross-dissolving shots per beat with slow eased moves · gentle rotating transitions · ambient life · chapter cards.
# Pictures: process/images.py + process/visuals.py (img/, img/hd, img/clips) · narration: process/beats.py.
# Check: python3 -m khordegir lint .   Review: python3 -m khordegir stills .   Record: python3 -m khordegir live .
"""


def words_of(say: str) -> int:
    return len(PAUSE_RE.sub(" ", say).split())


def pause_s(say: str) -> float:
    return sum(float(x) for x in PAUSE_RE.findall(say))


def secs(say: str) -> float:
    return words_of(say) / WPM * 60.0 + pause_s(say) + FADE


def mmss(t: float) -> str:
    return f"{int(t // 60):02d}:{int(t % 60):02d}"


SHOT_MIN, SHOT_MAX = 8.0, 14.0   # calm cinema: the picture changes about every 8–14 s


def build_slides():
    slides = []
    last_move = None
    for i, (act, tpl, say, f) in enumerate(BT.B, start=1):
        s = {"template": tpl, "act": act, "chapter_title": BT.CHAPTERS[act - 1]["title"], "say": say}
        f = dict(f)
        f.pop("motion", None)      # the camera now lives in the shots (visuals.py)
        f.pop("text", None)        # the chapter label is a chapter card now
        s.update(f)
        s["duration"] = round(secs(say), 1)
        v = VS.V[i]
        shots = [dict(x) for x in v["shots"]]
        first_photo = next((x["photo"] for x in shots if "photo" in x), f.get("photo"))
        s["photo"] = first_photo   # template field + thumbnails / stills fallback
        s["shots"] = shots
        s["ambient"] = v["ambient"]
        if v.get("card"):
            num, title = v["card"]
            s["chapter_card"] = {"number": num, "title": title}
            s["transition"] = "dip-warm"
        else:
            s["transition"] = v.get("transition", "auto")
        if tpl == "viral_podcast":
            s.setdefault("visual_look", "warm-essay")
        s["fx"] = {"leak": False, "dust": False}
        # the calm cinema checks (also WARNs in `khordegir lint`)
        seg = s["duration"] / len(shots)
        if not (SHOT_MIN - 1 <= seg <= SHOT_MAX + 1):
            print(f"  beat {i:02d}: picture changes every {seg:.1f} s (aim {SHOT_MIN:.0f}–{SHOT_MAX:.0f} s)")
        moves = [x["move"] for x in shots]
        if last_move in moves[:1] or any(a == b for a, b in zip(moves, moves[1:])):
            print(f"  beat {i:02d}: repeated camera move {moves} (previous beat ended on {last_move})")
        last_move = moves[-1]
        slides.append(s)
    return slides


def chapter_lines(slides):
    starts, _ = timeline(slides)
    out, seen = [], set()
    for s, st in zip(slides, starts):
        if s["act"] not in seen:
            seen.add(s["act"])
            out.append(f"{int(st // 60)}:{int(st % 60):02d} {BT.CHAPTERS[s['act'] - 1]['short']}")
    return out


def write_yaml(slides):
    doc = {"title": TITLE, "theme": "mazda-media", "presenter": "hidden", "format": "16:9", "edit_style": "calm",
           "transition": "auto", "film_grain": True, "hide_captions": True,
           "chapters": BT.CHAPTERS, "podcast": {"show": "Mazda Podcast", "host": "Dariush Khosrowan"},
           "copy": ["mp4", "png", "prompter"], "music": MUSIC, "sources": SOURCES,
           "youtube": youtube_block(chapter_lines(slides)), "slides": slides}
    txt = yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=4096, default_flow_style=False)
    (VDIR / "video.yaml").write_text(HEADER + txt, encoding="utf-8")


def timeline(slides):
    t, out = 0.0, []
    for s in slides:
        out.append(t)
        t += secs(s["say"])
    return out, t


def write_script(slides):
    starts, total = timeline(slides)
    words = sum(words_of(s["say"]) for s in slides)
    L = [f"# {TITLE}", "",
         "**Mazda Podcast · calm history · full narration script (native English, ~110 wpm, soft and low)**", "",
         "> Generated from `process/beats.py`: the same text the teleprompter shows (one paragraph = one picture / beat).",
         "> `[pause 2s]` = a deliberate silence of that length. Times are estimates at 110 wpm incl. pauses and a 0.4 s fade per beat.", "",
         f"- Beats: {len(slides)} · words: {words} · estimated length: **{mmss(total)}** at 110 wpm (incl. pauses)", ""]
    cur = None
    holds = []
    for i, s in enumerate(slides, start=1):
        if s["act"] != cur:
            cur = s["act"]
            L += ["", f"## {cur}. {BT.CHAPTERS[cur - 1]['short']}  `{mmss(starts[i - 1])}`", ""]
        d = secs(s["say"])
        holds.append(d)
        L.append(f"**[{i:02d} · {mmss(starts[i - 1])} · {d:.0f} s · {' + '.join(Path(x.get('photo') or x.get('video')).name for x in s['shots'])}]** {s['say']}")
        L.append("")
    L += ["", "---", "", "## Sources", ""] + [f"- {x}" for x in SOURCES]
    (VDIR / "script.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return words, total, holds, starts


def write_prompter():
    from khordegir.outputs import export_obs_bundle
    from khordegir.project import load_project
    proj = load_project(str(VDIR))
    return export_obs_bundle(proj, VDIR / "prompter")


if __name__ == "__main__":
    sl = build_slides()
    write_yaml(sl)
    w, t, holds, starts = write_script(sl)
    files = write_prompter()
    print(f"beats={len(sl)} words={w} est={mmss(t)} hold_min={min(holds):.1f}s hold_max={max(holds):.1f}s")
    acts = {}
    for s, st in zip(sl, starts):
        acts.setdefault(s["act"], st)
    print("chapters:", {k: mmss(v) for k, v in acts.items()})
    print("\n".join(files))
