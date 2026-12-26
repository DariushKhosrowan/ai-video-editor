# -*- coding: utf-8 -*-
"""What Was a Day Like at Persepolis? (Mazda Podcast · A Day in the Ancient World, Ep 3): build
../video.yaml, ../script.md and ../prompter/* from beats.py. Adapted from videos/day-deir-el-medina-en/process/gen_en.py (calm format).

    cd khordegir-studio/videos/day-persepolis-en && python3 process/gen_en.py
Then:  cd ../.. && python3 -m khordegir lint videos/day-persepolis-en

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

TITLE = "What Was a Day Like at Persepolis? | Calm History"
WPM = 110.0          # target narration pace
FADE = 0.4           # soft fade between beats (studio soft-fade ≈ 0.3 s + breath)
PAUSE_RE = re.compile(r"\[pause\s*(\d+(?:\.\d+)?)\s*s\]", re.I)

SOURCES = [
    "R. T. Hallock, Persepolis Fortification Tablets, OIP 92 (Chicago 1969): PF 1224, 1318, 1550, 1795, 2067, Fort. 1383, mothers' rations and travel texts. https://isac-assets.s3.amazonaws.com/isac-publications/oip92.pdf",
    "Full text of OIP 92 (archive.org). https://archive.org/stream/oip92/oip92_djvu.txt",
    "Wikipedia, Persepolis Administrative Archives (discovery 1933, 2,353 boxes, 509-493 BC, Elamite/Aramaic). https://en.wikipedia.org/wiki/Persepolis_Administrative_Archives",
    "M. Brosius, Women i. In Pre-Islamic Persia, Encyclopaedia Iranica (Irdabama, Irtashduna, arashshara, mothers' rations). https://www.iranicaonline.org/articles/women-i",
    "M. Brosius, The Persians: An Introduction (2006), PF 849 translated (archive.org). https://archive.org/stream/ThePersians/Brosius2006ThePersiansAnIntroduction_djvu.txt",
    "Wikipedia, Persepolis (Parsa, c. 515 BC, Herzfeld and Nowruz, 330 BC, Nowruz today). https://en.wikipedia.org/wiki/Persepolis",
    "Herodotus 8.98 (the royal couriers), tr. A. D. Godley. https://www.perseus.tufts.edu/hopper/text?doc=Perseus%3Atext%3A1999.01.0126%3Abook%3D8%3Achapter%3D98",
    "Herodotus 7.69 (Artystone, the gold image), tr. A. D. Godley. https://www.perseus.tufts.edu/hopper/text?doc=Perseus%3Atext%3A1999.01.0126%3Abook%3D7%3Achapter%3D69",
    "Wikipedia, James A. Farley Building (the postal inscription). https://en.wikipedia.org/wiki/James_A._Farley_Building",
    "Wikipedia, Ionian Revolt (499-493 BC). https://en.wikipedia.org/wiki/Ionian_Revolt",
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
    "The Pay Slips of the Persian Empire: A Day at Persepolis | Calm History",
    "Twenty-Three Mothers: What Clay Tablets Reveal About Persepolis | Calm History",
    "How Did the Persian Empire Pay Its Workers? | Calm History",
    "A Day at Persepolis, Told by Its Own Paperwork | Calm History",
]
SUMMARY = (
    "About 2,500 years ago, in the last month of the year, twenty-three women from Ionia gave birth at Persepolis, and a clerk pressed "
    "their extra grain into a clay tablet (PF 1224): nine mothers of sons, about twenty quarts each; fourteen mothers of daughters, half as much.\n\n"
    "That tablet is one of tens of thousands found in 1933, bricked up inside the fortification wall of Persepolis: the Persepolis Fortification "
    "Archive, the pay slips of Darius the Great's heartland (509-493 BC). Tonight we spend a day at Persepolis through them: the workers from across "
    "the empire and their monthly grain, the women who led work groups at the top of the pay list, Parnakka the director and his new seal, priests "
    "paid in wine, a guide bringing travellers from India, the royal women Irdabama and Irtashduna, and what the birth payments really tell us.\n\n"
    "A note on pictures: the tablets quoted here have no freely licensed photos, so we show real Persepolis and Achaemenid tablets of the same kind "
    "(credited below). The idea that Persepolis was built for Nowruz is a theory, not a proven fact."
)
TAGS = ["calm history", "history for bedtime", "relaxing history", "history stories", "history to fall asleep to", "a day in the life",
        "persepolis", "ancient persia", "achaemenid empire", "darius the great", "persian empire daily life", "persepolis fortification tablets",
        "persepolis tablets", "ancient iran", "elamite", "royal road", "women in ancient persia", "nowruz history",
        "ancient persia documentary", "mazda podcast"]
IMAGE_CREDITS = (
    "Images via Wikimedia Commons: Persepolis tablets by Pentocelo (public domain), Ardeshir Khosravi (CC BY-SA 4.0), Pfa16 (Persepolis Fortification "
    "Archive tablets at the Oriental Institute, CC BY-SA 4.0) and Dorieo (MARQ, CC BY-SA 4.0); gold daric, Bibliothèque nationale de France (public domain); "
    "Persepolis by Diego Delso (CC BY-SA 4.0), Bernd81 (CC BY-SA 4.0), Taranis-iuppiter (CC BY-SA 3.0), Stefan Krasowski (CC BY 2.0), Laurens R. Krol "
    "(CC BY 4.0), Carole Raddato (CC BY-SA 2.0), 4009dayton (CC BY-SA 4.0), Philipp Bock (CC BY-SA 2.0), Gary Todd (CC0); photographs by Luigi Pesce, "
    "1840s-1850s (The Metropolitan Museum of Art, CC0; BnF, public domain); Annemarie Schwarzenbach, 1933-34 (Swiss National Library, public domain); "
    "drawings by Eugène Flandin (1840) and Charles Chipiez (public domain); painting by Alberto Pasini, 1856 (public domain). "
    "Video: Candle by Bautsch (CC0); Valley Forge Yule Log, National Park Service (public domain)."
)


def youtube_block(chapter_lines):
    srcs = "\n".join("- " + s.split(" https://")[0].rstrip(".") + ": https://" + s.split(" https://", 1)[1] for s in SOURCES)
    desc = ("Welcome to Mazda Podcast. Settle in, get comfortable, and join me for a calm story from history.\n\n" + SUMMARY + "\n\n"
            "Chapters\n" + "\n".join(chapter_lines) + "\n\nSources\n" + srcs + "\n\n" + MUSIC["credit"] + "\n\n" + IMAGE_CREDITS + "\n\n"
            "A Day in the Ancient World: one ordinary day in one real place in history, told calmly. Next: winter in a Viking longhouse.\n\n"
            "If you enjoyed this quiet walk through the past, you are warmly welcome to subscribe for the next story.\n\n"
            "#history #calmhistory #historystories #persepolis #ancientpersia")
    return {
        "title": TITLE, "alternate_titles": ALT_TITLES,
        "ab_test": {"A": TITLE, "B": ALT_TITLES[0]},
        "thumbnail": {"file": "thumbnail.jpg", "text": "TWENTY-THREE MOTHERS",
                      "concept": "Thumbnail A: real Persepolis Fortification tablets (Oriental Institute tray, warm grade) on the right; gold kicker 'PERSEPOLIS' and cream/gold 'Twenty-three mothers' on charcoal at the left; Mazda Podcast crest (1280x720). B: 'PAID IN GRAIN' over the Apadana stair reliefs."},
        "hook_15s": "About two thousand five hundred years ago, twenty-three women at Persepolis had just given birth, and a clerk gave each of them an extra ration of grain. How can we possibly know that?",
        "description": desc, "tags": TAGS,
        "playlist": "a-day-in-the-ancient-world", "playlist_position": 3,
        "publish_at": "2027-01-11T20:00:00Z", "synthetic_media": False, "political": False,
        "chapters": chapter_lines,
        "pinned_comment": ("Thank you for spending a day at Persepolis with us. 🏺 Twenty-three mothers from Ionia, a director who had to announce his new seal, "
                           "a guide on the road from India. If a clerk kept your pay slip for 2,500 years, what would it say?"),
        "shorts": [
            {"beats": [1, 2], "seconds": 58, "hook_caption": "23 MOTHERS, ONE CLAY TABLET", "title": "A 2,500-year-old maternity payment"},
            {"beats": [13, 15], "seconds": 55, "hook_caption": "HE REPLACED HIS SEAL", "title": "The Persian official who changed his seal"},
        ],
    }


HEADER = """# What Was a Day Like at Persepolis? — Mazda Podcast · A Day in the Ancient World, Ep 3 — GENERATED by process/gen_en.py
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
