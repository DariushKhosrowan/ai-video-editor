# -*- coding: utf-8 -*-
"""What Was Life Like for the Workers Who Built Egypt's Royal Tombs? (Mazda Podcast · A Day in the Ancient World, Ep 2): build
../video.yaml, ../script.md and ../prompter/* from beats.py. Adapted from videos/day-ancient-rome-en/process/gen_en.py (calm format).

    cd khordegir-studio/videos/day-deir-el-medina-en && python3 process/gen_en.py
Then:  cd ../.. && python3 -m khordegir lint videos/day-deir-el-medina-en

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

TITLE = "What Was Life Like for the Workers Who Built Egypt's Royal Tombs? | Calm History"
WPM = 110.0          # target narration pace
FADE = 0.4           # soft fade between beats (studio soft-fade ≈ 0.3 s + breath)
PAUSE_RE = re.compile(r"\[pause\s*(\d+(?:\.\d+)?)\s*s\]", re.I)

SOURCES = [
    "British Museum EA 5634, ostracon with a register of workmen's absences, year 40 of Ramesses II (c. 1250 BC). https://www.britishmuseum.org/collection/object/Y_EA5634",
    "N. Gräßler, 'Stung by a scorpion', CSMC Manuscript of the Month 2016.06 (EA 5634). https://www.csmc.uni-hamburg.de/publications/aom/mom/54-en.html",
    "J. J. Janssen, 'Absence from Work by the Necropolis Workmen of Thebes', SAK 8 (1980), 127-152. https://teachtorah.org/shemot/Janssen%20Article.pdf",
    "Museo Egizio, the Turin Strike Papyrus (Cat. 1880). https://collezionepapiri.museoegizio.it/en-GB/section/Papyrus-Collection/History-and-content/Highlights-Turin-Strike-Papyrus",
    "Turin Strike Papyrus, tr. P. J. Frandsen, 'Editing Reality: The Turin Strike Papyrus' (1990), reproduced at libcom. https://libcom.org/article/records-strike-egypt-under-ramses-iii-c1157bce",
    "A. H. Gardiner, Hieratic Papyri in the British Museum, Third Series (1935), Papyrus III, the Dream-book. https://sacred-texts.com/book/hieratic-papyri-in-the-british-museum-third-series-volume-i/papyrus-iii",
    "British Museum EA 10683,3 (Papyrus Chester Beatty III, dream book; verso by Qenherkhepshef). https://www.britishmuseum.org/collection/object/Y_EA10683-3",
    "Theban Mapping Project, Tomb Builders (village, week, shifts, huts, Qenherkhepeshef, library found 1928). https://thebanmappingproject.com/index.php/articles/tomb-builders",
    "UCLA Encyclopedia of Egyptology, Ration System (4 sacks emmer + 1.5 barley). https://escholarship.org/uc/item/8g74r617",
    "Wikipedia, Deir el-Medina. https://en.wikipedia.org/wiki/Deir_el-Medina",
    "Wikipedia, Meretseger (the stela of Neferabu). https://en.wikipedia.org/wiki/Meretseger",
    "Wikipedia, Deir el-Medina strikes. https://en.wikipedia.org/wiki/Deir_el-Medina_strikes",
    "J. Roos, Construction management in the Valley of the Kings (lamps and wicks, red and black drafts). https://egyptoblogie.wordpress.com/wp-content/uploads/2021/04/construction-management-in-the-valley-of-the-kings-2.pdf",
    "Wikipedia, TT1 (Sennedjem) and TT359 (Inherkhau). https://en.wikipedia.org/wiki/TT1 ; https://en.wikipedia.org/wiki/TT359",
    "Wikipedia, Ramesseum (granaries). https://en.wikipedia.org/wiki/Ramesseum",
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
    "The Tomb Builders Behind History's First Recorded Strike | Calm History",
    "Ancient Egypt's Sick Notes: A Day with the Pharaoh's Tomb Builders | Calm History",
    "'Brewing Beer': Excuses from Egypt's Royal Tomb Builders | Calm History",
    "A Day in Deir el-Medina, the Village of the Tomb Builders | Calm History",
]
SUMMARY = (
    "More than 3,200 years ago, a man named Seba missed a day of work, and a scribe wrote down why: \"the scorpion stung him\". "
    "His name is on a limestone register in the British Museum (EA 5634), with forty workmen and almost a year of excuses: ill, bad eyes, "
    "brewing beer, carrying stones for the scribe.\n\n"
    "These were the men who carved and painted the tombs in the Valley of the Kings. Tonight we spend a day in their village, Deir el-Medina, "
    "the Place of Truth: the walk over the cliffs, the ten-day week, work by counted lamplight, the cobra goddess of the Peak, the scribe "
    "Kenherkhepeshef with his famously messy handwriting and his ancient dream book, wages paid in bread and beer, and the day, in year 29 "
    "of Ramesses III, when the rations did not come and the crew sat down and said: \"We are hungry.\" It is the earliest strike we know of in history.\n\n"
    "A note on pictures: the register, the dream book and the Strike Papyrus have no freely licensed photos, so we show real ostraca and "
    "papyri of the same kind from the same village (credited below)."
)
TAGS = ["calm history", "history for bedtime", "relaxing history", "history stories", "history to fall asleep to", "a day in the life",
        "ancient egypt", "deir el-medina", "valley of the kings", "tomb builders", "ancient egypt daily life", "first strike in history",
        "turin strike papyrus", "ramesses ii", "ramesses iii", "ostracon", "ancient egyptian sick notes", "egyptian dream book",
        "ancient egypt documentary", "mazda podcast"]
IMAGE_CREDITS = (
    "Images via Wikimedia Commons: Museo Egizio, Turin (ostracon S 9619, cat ostracon S 9564, stela C 1521, Amenhotep I C 1372, archive photo of the "
    "workmen's huts; CC0); Ashmolean Museum ostraca by SpeakingArch (CC BY-SA 4.0); HO 118 by Zunkir (CC BY-SA 4.0); Papyrus Kiseleff 2 by Daderot (public domain); "
    "Leiden ostracon by Rob Koopman (CC BY-SA 2.0); Louvre N 4193 by Marie-Lan Nguyen (public domain); stela of Neferabu, British Museum (CC BY-SA 3.0); "
    "The Metropolitan Museum of Art (Wilkinson's facsimile of TT1; Francis Frith, Valley of the Kings; CC0); tombs of Sennedjem and Inherkhau (public domain); "
    "TT3 and TT359 by R Prazeres (CC BY-SA 4.0); Deir el-Medina by Djehouty (CC BY-SA 4.0), Diego Delso (CC BY-SA 4.0), Andrew (CC BY 2.0), Roland Unger (CC BY-SA 3.0), "
    "the great pit (public domain); el-Qurn by M. T. Hébert & J. R. Thibault (CC BY-SA 2.0) and Vyacheslav Argenberg (CC BY 4.0); Ramesseum granaries by Flemming Ubbesen (CC BY 3.0) "
    "and Ramesseum overview (CC BY-SA 2.5). Video: Candle by Bautsch (CC0); Valley Forge Yule Log, National Park Service (public domain)."
)


def youtube_block(chapter_lines):
    srcs = "\n".join("- " + s.split(" https://")[0].rstrip(".") + ": https://" + s.split(" https://", 1)[1] for s in SOURCES)
    desc = ("Welcome to Mazda Podcast. Settle in, get comfortable, and join me for a calm story from history.\n\n" + SUMMARY + "\n\n"
            "Chapters\n" + "\n".join(chapter_lines) + "\n\nSources\n" + srcs + "\n\n" + MUSIC["credit"] + "\n\n" + IMAGE_CREDITS + "\n\n"
            "A Day in the Ancient World: one ordinary day in one real place in history, told calmly. Next: Persepolis.\n\n"
            "If you enjoyed this quiet walk through the past, you are warmly welcome to subscribe for the next story.\n\n"
            "#history #calmhistory #historystories #ancientegypt")
    return {
        "title": TITLE, "alternate_titles": ALT_TITLES,
        "ab_test": {"A": TITLE, "B": ALT_TITLES[0]},
        "thumbnail": {"file": "thumbnail.jpg", "text": "THE SCORPION STUNG HIM",
                      "concept": "Thumbnail A: a real hieratic absence ostracon from Deir el-Medina (Turin S 9619, warm grade) on the right; gold kicker 'THE SCORPION' and cream/gold 'stung him' on charcoal at the left; Mazda Podcast crest (1280x720). B: 'WE ARE HUNGRY' over the Ramesseum's grain stores."},
        "hook_15s": "More than three thousand two hundred years ago, a man named Seba missed a day of work, and we know exactly why. The scorpion stung him. How can we possibly know that?",
        "description": desc, "tags": TAGS,
        "playlist": "a-day-in-the-ancient-world", "playlist_position": 2,
        "publish_at": "2026-12-28T20:00:00Z", "synthetic_media": False, "political": False,
        "chapters": chapter_lines,
        "pinned_comment": ("Thank you for spending a day in the Place of Truth with us. 🏺 Seba's excuse was \"the scorpion stung him\"; others wrote "
                           "\"brewing beer\". If a scribe kept your attendance list, what would your excuse be?"),
        "shorts": [
            {"beats": [1, 2], "seconds": 55, "hook_caption": "THE SCORPION STUNG HIM", "title": "A 3,200-year-old sick note"},
            {"beats": [25, 27], "seconds": 58, "hook_caption": "WE ARE HUNGRY", "title": "The first strike in recorded history"},
        ],
    }


HEADER = """# What Was Life Like for the Workers Who Built Egypt's Royal Tombs? — Mazda Podcast · A Day in the Ancient World, Ep 2 — GENERATED by process/gen_en.py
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
