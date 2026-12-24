# -*- coding: utf-8 -*-
"""A Day Inside a Medieval Monastery (Mazda Media, calm history): build ../video.yaml,
../script.md and ../prompter/* from beats.py. Adapted from videos/medieval-christmas-en/process/gen_en.py (calm format).

    cd khordegir-studio/videos/medieval-monastery-day-en && python3 process/gen_en.py
Then:  cd ../.. && python3 -m khordegir lint videos/medieval-monastery-day-en

Calm cinema (PRINCIPLES.md → "Calm cinema", 2026-12-21): `edit_style: calm` (stage/calm.js). The narration comes from
beats.py, the picture from visuals.py: 2–3 shots per beat (img/ and the 2880 px img/hd/ versions, all made by
`khordegir generate` from generate.yaml), each with one slow eased camera move, cross-dissolving so the picture changes
about every 8–14 s; gentle transitions in rotation (dip to warm black at chapters); ambient life per scene (mist, frost,
dust, candle and hearth glow); animated chapter title cards. Still forbidden: whooshes, hits, flashes, kinetic text.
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

TITLE = "A Day Inside a Medieval Monastery | Calm History for Bedtime"
WPM = 110.0          # target narration pace
FADE = 0.4           # soft fade between beats (studio soft-fade ≈ 0.3 s + breath)
PAUSE_RE = re.compile(r"\[pause\s*(\d+(?:\.\d+)?)\s*s\]", re.I)

SOURCES = [
    "Rule of St Benedict, tr. Leonard J. Doyle (Project Gutenberg #50040), ch. 8, 16, 18, 22, 38-42, 48. https://www.gutenberg.org/ebooks/50040",
    "English Heritage, Rievaulx Abbey Teachers' Kit (history, site tour). https://www.english-heritage.org.uk/siteassets/home/visit/places-to-visit/rievaulx-abbey/schools/accordion-items/rievaulx_abbey_teachers_kit.pdf",
    "Cistercians in Yorkshire (Univ. of Sheffield / DHI), Fountains Abbey: Warming House. https://www.dhi.ac.uk/blogs/cistercians/fountains-abbey/buildings/warming-house",
    "Cistercians in Yorkshire (Univ. of Sheffield / DHI), The Cistercian Order. https://www.dhi.ac.uk/cistercians/cistercian_life/the_cistercians/index.php",
    "Hexham Abbey, The Night Stair. https://hexhamabbey.org.uk/night-stair",
    "A. Hamilton Thompson, English Monasteries (1913), Project Gutenberg #49832, sections on the night-stair and chapter-house. https://www.gutenberg.org/cache/epub/49832/pg49832-images.html",
    "Monasteriales Indicia (BL Cotton Tiberius A iii), 127 signs; translation at Signa (Czech Academy). https://signa.kub.cz/rukopisy/21",
    "The Cambridge Old English Reader, practice text: Sign-language in the monastery. https://www.cambridge.org/highereducation/books/the-cambridge-old-english-reader/F2667FCAEC8089571DD43E533B2273E5/practice-texts/7333460B14343FA254A471B661471262",
    "Wikipedia, Matins (Benedict's eighth hour of the night, about 2 a.m.). https://en.wikipedia.org/wiki/Matins",
    "Westminster Abbey, The Benedictine monastery (washing trough, chapter). https://www.westminster-abbey.org/history/explore-our-history/benedictine-monastery",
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


CHAPTER_STAMPS = ["00:00 The valley", "02:10 Before the dawn", "04:53 Morning in the cloister", "08:57 Fire and bread", "11:48 The quiet hours"]

DESCRIPTION = """Welcome to Mazda Media. Settle in, get comfortable, and join me for a calm story from history.

Tonight we spend one winter day at Rievaulx Abbey, in a quiet Yorkshire valley, in the 1160s: the bell in the small hours, the night stair down into the dark church, psalms in the choir, the daily chapter meeting, slow reading in the cloister, a fire in the warming house from November to Good Friday, one late meal eaten in silence with a reader at the pulpit and a sign language for bread and fish, and the deep quiet after Compline.

Every detail comes from the Rule of Saint Benedict and from the records of English Cistercian abbeys. Where a detail belongs to another abbey (the night stair at Hexham, the fireplaces at Fountains, the sign list from Canterbury), the story says so.

Chapters
""" + "\n".join(CHAPTER_STAMPS) + """

Sources
- The Rule of St Benedict, tr. L. J. Doyle: https://www.gutenberg.org/ebooks/50040
- English Heritage, Rievaulx Abbey Teachers' Kit: https://www.english-heritage.org.uk/siteassets/home/visit/places-to-visit/rievaulx-abbey/schools/accordion-items/rievaulx_abbey_teachers_kit.pdf
- Cistercians in Yorkshire, Fountains Abbey warming house: https://www.dhi.ac.uk/blogs/cistercians/fountains-abbey/buildings/warming-house
- Cistercians in Yorkshire, The Cistercian Order: https://www.dhi.ac.uk/cistercians/cistercian_life/the_cistercians/index.php
- Hexham Abbey, The Night Stair: https://hexhamabbey.org.uk/night-stair
- A. Hamilton Thompson, English Monasteries (1913): https://www.gutenberg.org/cache/epub/49832/pg49832-images.html
- Monasteriales Indicia (the Old English monastic sign list): https://signa.kub.cz/rukopisy/21
- Westminster Abbey, The Benedictine monastery: https://www.westminster-abbey.org/history/explore-our-history/benedictine-monastery

If you enjoyed this quiet walk through the past, you are warmly welcome to subscribe for the next story.

#history #calmhistory #historystories"""

YOUTUBE = {
    "title": TITLE,
    "alternate_titles": [
        "How Medieval Monks Lived | Calm History for Bedtime",
        "A Winter Day in a Medieval Abbey | Calm History for Bedtime",
        "Silence, Bells and Candlelight | Calm History for Bedtime",
    ],
    "description": DESCRIPTION,
    "tags": ["calm history", "history for bedtime", "history stories", "relaxing history", "medieval monastery",
             "medieval monks", "monastic life", "rievaulx abbey", "cistercian monks", "rule of saint benedict",
             "middle ages", "medieval history", "monk daily life", "medieval england", "mazda media"],
    "thumbnail": {"file": "thumbnail.jpg", "text": "A Monk's Winter Day",
                  "concept": "The 13th-century night stair at Hexham Abbey rising into the dark (real photo), calm gold title."},
    "playlist": "calm-medieval-life",
    "playlist_position": 2,
    "publish_at": "2026-12-25T20:00:00Z",
    "synthetic_media": False,
    "chapters": CHAPTER_STAMPS,
}

HEADER = """# A Day Inside a Medieval Monastery — Mazda Media (calm history) — GENERATED by process/gen_en.py
# from process/beats.py. Edit the narration in process/beats.py and re-run the generator; never hand-edit `say` here.
# Calm cinema (edit_style: calm, PRINCIPLES.md → "Calm cinema"): theme mazda-media (English, LTR) · presenter hidden ·
# 2–3 cross-dissolving shots per beat with slow eased moves · gentle rotating transitions · ambient life · chapter cards.
# Pictures: process/visuals.py (+ img/hd) · narration: process/beats.py.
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
        s["photo"] = shots[0]["photo"]   # template field + thumbnails / stills fallback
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
        seg = s["duration"] / len(shots)
        if not (SHOT_MIN - 1 <= seg <= SHOT_MAX + 1):
            print(f"  beat {i:02d}: picture changes every {seg:.1f} s (aim {SHOT_MIN:.0f}–{SHOT_MAX:.0f} s)")
        moves = [x["move"] for x in shots]
        if last_move in moves[:1] or any(a == b for a, b in zip(moves, moves[1:])):
            print(f"  beat {i:02d}: repeated camera move {moves} (previous beat ended on {last_move})")
        last_move = moves[-1]
        slides.append(s)
    return slides


def write_yaml(slides):
    doc = {"title": TITLE, "theme": "mazda-media", "presenter": "hidden", "format": "16:9", "edit_style": "calm",
           "transition": "auto", "film_grain": True, "hide_captions": True,
           "chapters": BT.CHAPTERS, "podcast": {"show": "Mazda Media", "host": "Dariush Khosrowan"},
           "copy": ["mp4", "png", "prompter"], "music": MUSIC, "youtube": YOUTUBE, "sources": SOURCES, "slides": slides}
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
         "**Mazda Media · calm history · full narration script (native English, ~110 wpm, soft and low)**", "",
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
        L.append(f"**[{i:02d} · {mmss(starts[i - 1])} · {d:.0f} s · {' + '.join(Path(x['photo']).name for x in s['shots'])}]** {s['say']}")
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
