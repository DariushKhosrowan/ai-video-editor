# -*- coding: utf-8 -*-
"""What Was a Day Like in Tenochtitlan, the City on a Lake? (Mazda Podcast · A Day in the Ancient World, Ep 6): build
../video.yaml, ../script.md and ../prompter/* from beats.py. Adapted from videos/day-ancient-rome-en/process/gen_en.py (calm format).

    cd khordegir-studio/videos/day-tenochtitlan-en && python3 process/gen_en.py
Then:  cd ../.. && python3 -m khordegir lint videos/day-tenochtitlan-en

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

TITLE = "What Was a Day Like in Tenochtitlan, the City on a Lake? | Calm History"
WPM = 110.0          # target narration pace
FADE = 0.4           # soft fade between beats (studio soft-fade ≈ 0.3 s + breath)
PAUSE_RE = re.compile(r"\[pause\s*(\d+(?:\.\d+)?)\s*s\]", re.I)

SOURCES = [
    "Bernal Díaz del Castillo, The True History of the Conquest of New Spain, ch. 87, 91, 92, tr. A. P. Maudslay (Hakluyt Society, 1908–16), vol. 2. https://www.fulcrum.org/concern/monographs/3n203z483",
    "Codex Mendoza (c. 1541), Bodleian Library MS. Arch. Selden. A. 1, ff. 2r, 47r, 57r–61r. https://digital.bodleian.ox.ac.uk/objects/2fea788e-2aa2-4f08-b6d9-648c00486220/",
    "Bodleian catalogue record, Codex Mendoza (date, Spanish glosses, Thevet, Hakluyt, Purchas). https://medieval.bodleian.ox.ac.uk/catalog/manuscript_8834",
    "Codex Mendoza ff. 58r–60r, children's rations and tasks (Spanish commentary, English). https://hearthinteractive.com/library/sources/ea-codex-mendoza ; https://uknowledge.uky.edu/world_mexico_codices/12",
    "Hernán Cortés, Second Letter to Charles V (30 October 1520), the market. https://sourcebooks.fordham.edu/mod/1520cortes.asp",
    "Florentine Codex (Sahagún and Nahua collaborators, 1577), Digital Florentine Codex, Getty Research Institute. https://florentinecodex.getty.edu/",
    "Florentine Codex Book 5 appendix (breathing on maize; spilled maize). https://www.mexicolore.co.uk/aztecs/gif-offerings/florentine-codex-book-5",
    "Tecuitlatl (spirulina) in 16th-century sources (Motolinía, Sahagún, Díaz). https://quod.lib.umich.edu/m/mdia/0522508.0015.104/1:13/--aquatic-component-of-aztec-subsistence-hunters-fishers?rgn=div1;view=fulltext",
    "1545 Tlaxcala price list in cacao beans (Anderson, Berdan & Lockhart, Beyond the Codices). https://exhibits.library.cornell.edu/chocolate-food-of-the-gods/feature/when-money-grew-on-trees ; https://www.mexicolore.co.uk/maya/chocolate/beanz-meanz-money",
    "Wikipedia, Tenochtitlan. https://en.wikipedia.org/wiki/Tenochtitlan",
    "Wikipedia, Chinampa. https://en.wikipedia.org/wiki/Chinampa",
    "Mexicolore, the conch trumpet (temple time signals). https://www.mexicolore.co.uk/aztecs/music/conch-trumpet",
    "INAH, Proyecto Templo Mayor (Coyolxauhqui stone found 21 February 1978). https://templomayor.inah.gob.mx/historia/proyecto-templo-mayor",
    "Wikipedia, Bernal Díaz del Castillo. https://en.wikipedia.org/wiki/Bernal_D%C3%ADaz_del_Castillo",
    "Wikipedia, List of English words from Indigenous languages of the Americas (Nahuatl). https://en.wikipedia.org/wiki/List_of_English_words_from_indigenous_languages_of_the_Americas",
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

HEADER = """# What Was a Day Like in Tenochtitlan, the City on a Lake? — Mazda Podcast · A Day in the Ancient World, Ep 6 — GENERATED by process/gen_en.py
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
