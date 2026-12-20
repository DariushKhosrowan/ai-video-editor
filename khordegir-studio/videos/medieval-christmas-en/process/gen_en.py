# -*- coding: utf-8 -*-
"""What Christmas Was Really Like for Medieval Peasants (Mazda Media, calm history): build ../video.yaml,
../script.md and ../prompter/* from beats.py. Adapted from videos/banned-coffee-en/process/gen_en.py for the CALM format.

    cd khordegir-studio/videos/medieval-christmas-en && python3 process/gen_en.py
Then:  cd ../.. && python3 -m khordegir lint videos/medieval-christmas-en

Calm edit (PRINCIPLES.md, 2026-12-21): one full-bleed picture per beat held 15-40 s, the photo's own slow drift
(viral_podcast motion, period set from the beat length so it reads as one slow Ken Burns move), soft fades only,
no cinematic layer (no kinetic words, no whooshes, no camera shake), no light leaks / dust, film grain on,
pictures pre-graded warm and dim (img/ files), on-screen text = chapter titles only.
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

TITLE = "What Christmas Was Really Like for Medieval Peasants | Calm History for Bedtime"
WPM = 110.0          # target narration pace
FADE = 0.4           # soft fade between beats (studio soft-fade ≈ 0.3 s + breath)
PAUSE_RE = re.compile(r"\[pause\s*(\d+(?:\.\d+)?)\s*s\]", re.I)

SOURCES = [
    "Nicholas Orme, 'Christmas in Medieval England' (extract from Going to Church in Medieval England, Yale UP), 2025. https://yalebooks.co.uk/blog/christmas-in-medieval-england/",
    "London Museum (M. Jeater), How did medieval Londoners celebrate Christmas? https://www.londonmuseum.org.uk/collections/london-stories/how-did-medieval-londoners-celebrate-christmas",
    "English Heritage, A Short History of Christmas Greenery. https://www.english-heritage.org.uk/learn/histories/christmas-greenery-history/",
    "English Heritage, Christmas Food: The Medieval Way. https://www.english-heritage.org.uk/christmas/medieval-christmas-food",
    "English Heritage (M. Carter), The Lord of Misrule. https://www.english-heritage.org.uk/members-area/members-magazine/2021/the-lord-of-misrule",
    "English Heritage, 'Be Merry All': The Battle Abbey Carol. https://www.english-heritage.org.uk/visit/places/1066-battle-of-hastings-abbey-and-battlefield/history-and-stories/battle-abbey-carol/",
    "J. Birrell, 'Peasants eating and drinking', Agricultural History Review 63:1 (2015), 1-18. https://www.bahs.org.uk/AGHR/PDFS/ARTICLES/63_1_Birrell.pdf",
    "C. Dyer, 'The material world of English peasants, 1200-1540', Agricultural History Review 62:1 (2014). https://bahs.org.uk/AGHR/PDFS/ARTICLES/62_1_Dyer.pdf",
    "C. J. Elton (ed.), Rentalia et Custumaria ... Glastoniae (Somerset Record Society 5, 1891). https://archive.org/details/somersetpub05someuoft",
    "E. P. Cheyney (ed.), English Manorial Documents (Translations and Reprints, Univ. of Pennsylvania). https://archive.org/details/englishmanoriald00chey",
    "The Laws of King Alfred, c. 43 (Medieval Sourcebook, Fordham University). https://sourcebooks.fordham.edu/source/560-975dooms.asp",
    "Records of Early English Drama North-East, Epiphanytide in Medieval Durham (1413 plough drawing). https://reed-ne.webspace.durham.ac.uk/?p=3494",
    "Museum of English Rural Life, Plough Monday. https://merl.reading.ac.uk/news-and-views/plough-monday",
    "Traditional Drama Research Group, About the Mummers' Play. https://folkplay.info/about/mummers-play",
    "P. Millington, The Origins and Development of English Folk Plays (PhD thesis, Sheffield, 2002). https://etheses.whiterose.ac.uk/13/1/MillingtonP_Thesis_with_hyperlinks.pdf",
    "Metropolitan Museum of Art, The Medieval Garden Enclosed: The Holly and the Ivy. https://www.metmuseum.org/articles/medieval-garden-enclosed-holly-and-ivy",
    "Wikipedia, Yule log (Herrick 1648; Aubrey; Hutton). https://en.wikipedia.org/wiki/Yule_log",
    "S. Peverley (Univ. of Liverpool), Medieval Christmas (BBC Radio 3 feature transcript). https://sarahpeverley.com/2013/12/16/medieval-christmas/",
    "University of Liverpool, The History of Christmas Traditions (2023). https://news.liverpool.ac.uk/2023/12/21/the-history-of-christmas-traditions",
    "Reading Museum (A. Lawrence-Mathers), A very medieval Christmas. https://www.readingmuseum.org.uk/very-medieval-christmas-what-was-christmas-like-medieval-reading",
    "Wikipedia, Plough Monday (plough lights; name first recorded 1529). https://en.wikipedia.org/wiki/Plough_Monday",
    "Early Theatre 10.1 (2007), The Reasons of Misrule Revisited (Henry VII's Lords of Misrule, after E. K. Chambers). https://doi.org/10.12745/et.10.1.744",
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

HEADER = """# What Christmas Was Really Like for Medieval Peasants — Mazda Media (calm history) — GENERATED by process/gen_en.py
# from process/beats.py. Edit the narration in process/beats.py and re-run the generator; never hand-edit `say` here.
# Calm edit: theme mazda-media (English, LTR) · presenter hidden · no style kit / no cinematic layer · soft fades only.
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


def build_slides():
    slides = []
    for act, tpl, say, f in BT.B:
        s = {"template": tpl, "act": act, "chapter_title": BT.CHAPTERS[act - 1]["title"], "say": say}
        s.update(f)
        s["duration"] = round(secs(say), 1)            # one slow move across the whole hold
        if tpl == "viral_podcast":
            s.setdefault("visual_look", "warm-essay")
        if s.get("text"):
            s.setdefault("font_style", "editorial-essay")
            s.setdefault("text_position", "lower")
        s["transition"] = "soft-fade"
        s["fx"] = {"leak": False, "dust": False}
        slides.append(s)
    return slides


def write_yaml(slides):
    doc = {"title": TITLE, "theme": "mazda-media", "presenter": "hidden", "format": "16:9",
           "transition": "soft-fade", "film_grain": True, "hide_captions": True,
           "chapters": BT.CHAPTERS, "podcast": {"show": "Mazda Media", "host": "Dariush Khosrowan"},
           "copy": ["mp4", "png", "prompter"], "music": MUSIC, "sources": SOURCES, "slides": slides}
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
        L.append(f"**[{i:02d} · {mmss(starts[i - 1])} · {d:.0f} s · {Path(s['photo']).name}]** {s['say']}")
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
