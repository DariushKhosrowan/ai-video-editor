# -*- coding: utf-8 -*-
"""How Medieval Peasants Got Through the Long Winter Nights (Mazda Podcast, calm history): build ../video.yaml,
../script.md and ../prompter/* from beats.py. Adapted from videos/medieval-christmas-en/process/gen_en.py (episode 1 of the playlist), same CALM format.

    cd khordegir-studio/videos/medieval-winter-nights-en && python3 process/gen_en.py
Then:  cd ../.. && python3 -m khordegir lint videos/medieval-winter-nights-en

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

TITLE = "How Medieval Peasants Got Through the Long Winter Nights | Calm History for Bedtime"
WPM = 110.0          # target narration pace
FADE = 0.4           # soft fade between beats (studio soft-fade ≈ 0.3 s + breath)
PAUSE_RE = re.compile(r"\[pause\s*(\d+(?:\.\d+)?)\s*s\]", re.I)

SOURCES = [
    "timeanddate.com, London: sunrise, sunset and day length, December 2026 and February 2027. https://www.timeanddate.com/sun/uk/london?month=12&year=2026",
    "C. Dyer, 'The material world of English peasants, 1200-1540', Agricultural History Review 62:1 (2014). https://bahs.org.uk/AGHR/PDFS/ARTICLES/62_1_Dyer.pdf",
    "English Heritage, History of Hound Tor Deserted Medieval Village. https://www.english-heritage.org.uk/visit/places/hound-tor-deserted-medieval-village/history",
    "Historic England, Heritage Gateway: Building 1, Houndtor (MDV70771). https://historicengland.org.uk/listing/heritage-gateway/results/record/c39bc47e-3b72-4a06-9863-681629e456a2/MDV70771",
    "Dartmoor National Park, Moor medieval: medieval longhouses. https://www.dartmoor.gov.uk/wildlife-and-heritage/dartmoor-story/dartmoor-story-pages/shaped/moor-medieval",
    "History Today, Custom, Crime and Conflict in the English Woodland. https://www.historytoday.com/archive/custom-crime-and-conflict-english-woodland",
    "Wordorigins.org, by hook or by crook. https://www.wordorigins.org/big-list-entries/hook-or-by-crook",
    "English Heritage, The illuminating history of lighting (2025). https://www.english-heritage.org.uk/visit/inspire-me/blog/blog-posts/history-of-lighting",
    "Ebrary (after J. Caspall), Artificial lighting in late medieval households. https://ebrary.net/303692/history/artificial_lighting",
    "Encyclopaedia Britannica, Spinning wheel. https://www.britannica.com/technology/spinning-wheel",
    "PLY Magazine, A woman's work was never done: spinning in medieval art (2020). https://plymagazine.com/2020/07/a-womans-work-was-never-done-spinning-in-medieval-art",
    "British Library, Medieval manuscripts blog: Women at work (2024) (Luttrell Psalter, Add MS 42130 f. 193r). https://blogs.bl.uk/digitisedmanuscripts/2024/11/women-at-work.html",
    "P. Baines, Spinning Wheels, Spinners and Spinning (Smithfield Decretals, Luttrell Psalter). https://w.rexresearch1.com/TextilesLibrary/SpinningWheelsSpinnersSpinningBaines.pdf",
    "D. A. Hinton, 'Barns, granaries and security', Journal of Medieval History 49:5 (2023). https://www.tandfonline.com/doi/abs/10.1080/03044181.2023.2253677",
    "Avoncroft Museum, Animation and Soundscape in the Threshing Barn (2024). https://avoncroft.org.uk/archives/59725",
    "J. Birrell, 'Peasants eating and drinking', Agricultural History Review 63:1 (2015). https://www.bahs.org.uk/AGHR/PDFS/ARTICLES/63_1_Birrell.pdf",
    "English Heritage, Christmas Food: The Medieval Way. https://www.english-heritage.org.uk/christmas/medieval-christmas-food",
    "International Robin Hood Bibliography, 1377 - Langland, William - Piers Plowman. https://www.irhb.org/w/index.php/1377_-_Langland,_William_-_Piers_Plowman",
    "Harvard's Geoffrey Chaucer Website, Piers Plowman, Passus V (translation). https://chaucer.fas.harvard.edu/pages/piers-plowman-passus-v",
    "The Cambridge Old English Reader: A Riddle (Exeter Book, Riddle 69). https://www.cambridge.org/highereducation/books/the-cambridge-old-english-reader/F2667FCAEC8089571DD43E533B2273E5/beginning-poetry/4EDF6C864E18CD9E6784721C2716B2FC",
    "The Riddle Ages (University of Birmingham), Exeter Riddles 68 and 69. https://theriddleages.bham.ac.uk/riddles/post/exeter-riddles-68-and-69/",
    "English Heritage, 2,000 Years of Board Games. https://www.english-heritage.org.uk/learn/histories/board-games",
    "Ryedale Folk Museum, Merrills at the Museum: An Ancient Game (2023). https://www.ryedalefolkmuseum.co.uk/merrills-at-the-museum-an-ancient-game",
    "Digital Medievalist, The Labors of January / The Labors of February. https://www.digitalmedievalist.com/things/manuscripts/books-of-hours/labors-of-the-months/the-labors-of-january/",
    "British Library, Medieval manuscripts blog: Surviving the Winter, Medieval-Style (2015). https://britishlibrary.typepad.co.uk/digitisedmanuscripts/medieval/page/91/",
    "Metropolitan Museum of Art, The Medieval Garden Enclosed: Getting Warm (2010). https://blog.metmuseum.org/cloistersgardens/2010/02/19/getting-warm",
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

HEADER = """# How Medieval Peasants Got Through the Long Winter Nights — Mazda Podcast (calm history) — GENERATED by process/gen_en.py
# from process/beats.py. Edit the narration in process/beats.py and re-run the generator; never hand-edit `say` here.
# Calm cinema (edit_style: calm, PRINCIPLES.md → "Calm cinema"): theme mazda-media (English, LTR) · presenter hidden ·
# 2–3 cross-dissolving shots per beat with slow eased moves · gentle rotating transitions · ambient life · chapter cards.
# Pictures: process/visuals.py (+ img/hd, img/clips) · narration: process/beats.py.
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


def write_yaml(slides):
    doc = {"title": TITLE, "theme": "mazda-media", "presenter": "hidden", "format": "16:9", "edit_style": "calm",
           "transition": "auto", "film_grain": True, "hide_captions": True,
           "chapters": BT.CHAPTERS, "podcast": {"show": "Mazda Podcast", "host": "Dariush Khosrowan"},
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
