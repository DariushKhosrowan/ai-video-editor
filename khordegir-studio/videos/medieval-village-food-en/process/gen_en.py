# -*- coding: utf-8 -*-
"""What Medieval Villagers Ate Through the Year (Mazda Podcast, calm history): build ../video.yaml,
../script.md and ../prompter/* from beats.py. Adapted from videos/medieval-christmas-en/process/gen_en.py (episode 1 of the playlist), same CALM format; episode 4.

    cd khordegir-studio/videos/medieval-village-food-en && python3 process/gen_en.py
Then:  cd ../.. && python3 -m khordegir lint videos/medieval-village-food-en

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

TITLE = "What Medieval Villagers Ate Through the Year | Calm History for Bedtime"
WPM = 110.0          # target narration pace
FADE = 0.4           # soft fade between beats (studio soft-fade ≈ 0.3 s + breath)
PAUSE_RE = re.compile(r"\[pause\s*(\d+(?:\.\d+)?)\s*s\]", re.I)

SOURCES = [
    "C. Dyer, 'Changes in diet in the late Middle Ages: the case of harvest workers', Agricultural History Review 36:1 (1988). https://www.bahs.org.uk/AGHR/PDFS/ARTICLES/36n1a2.pdf",
    "C. Dyer, 'A simple food with many meanings: bread in late medieval England', Journal of Medieval History 49 (2023). https://www.tandfonline.com/doi/full/10.1080/03044181.2023.2250947",
    "'Peasants and food security in England and Wales c.1300', Journal of Medieval History 49 (2023). https://www.tandfonline.com/doi/full/10.1080/03044181.2023.2250952",
    "H. J. P. La Poutré, 'The contribution of legumes to the diet of English peasants and farm servants, c.1300', Agricultural History Review 63:1 (2015). https://www.bahs.org.uk/AGHR/PDFS/ARTICLES/63_1_LaPoutre.pdf",
    "C. Dyer, 'The material world of English peasants, 1200-1540', Agricultural History Review 62:1 (2014). https://bahs.org.uk/AGHR/PDFS/ARTICLES/62_1_Dyer.pdf",
    "J. Birrell, 'Peasants eating and drinking', Agricultural History Review 63:1 (2015). https://www.bahs.org.uk/AGHR/PDFS/ARTICLES/63_1_Birrell.pdf",
    "G. Müldner and M. P. Richards, 'Fast or feast: reconstructing diet in later medieval England', Journal of Archaeological Science 32 (2005). https://os.pennds.org/archaeobib_filestore/pdf_articles/JAS/2005_32_1_MuklnerRichards.pdf",
    "M. Kowaleski, 'Fishing in medieval England' (2019). https://www.academia.edu/31503234/Fishing_in_Medieval_England",
    "History Today, Fast or Feasten? (1981). https://www.historytoday.com/archive/fast-or-feasten",
    "B. A. Henisch, Fast and Feast: Food in Medieval Society (Penn State UP). https://www.psupress.org/books/titles/0-271-00424-X.html",
    "C. M. Woolgar, The Culture of Food in England, 1200-1500 (Yale UP, 2016). https://ebin.pub/the-culture-of-food-in-england-1200-1500-9780300182361.html",
    "R. Smith, Ale-brewing, Ale-houses and Ale-selling in Medieval Suffolk (Suffolk Heritage). https://heritagecircle.onesuffolk.net/assets/Uploads/20160622Richard-Smith.pdf",
    "JSTOR Daily, A Pint for the Alewives (2023), after J. M. Bennett, Ale, Beer and Brewsters in England (1996). https://daily.jstor.org/a-pint-for-the-alewives/",
    "Fordham Medieval Sourcebook, The Assizes of Bread, Beer, and Lucrum Pistoris. https://sourcebooks.fordham.edu/source/breadbeer.asp",
    "Herefordshire Through Time, Food (hops in the 15th century, after P. W. Hammond). https://htt.herefordshire.gov.uk/herefordshires-past/the-medieval-period/villages/food",
    "Bosworth-Toller Anglo-Saxon Dictionary, leác-tún. https://bosworthtoller.com/21239",
    "Middle English Dictionary, leigh-toun. https://quod.lib.umich.edu/m/middle-english-dictionary/dictionary/MED25047",
    "Society for Name Studies in Britain and Ireland, Tūn: from rustic fence to urban sprawl (2024). https://www.snsbi.org.uk/exploring-names/place-names/tun-from-rustic-fence-to-urban-sprawl",
    "Victoria and Albert Museum, Labours of the Months roundel. https://collections.vam.ac.uk/item/O1241625/labours-of-the-months-roundel",
    "Upper Nidderdale, The Nidderdale farming year in the Middle Ages. http://uppernidderdale.org.uk/wp-content/uploads/2016/08/4-Middle-Ages-Farming-Calendar.pdf",
    "J. Davis, 'Baking for the common good: a reassessment of the assize of bread in medieval England', Economic History Review 57 (2004). https://onlinelibrary.wiley.com/doi/10.1111/j.1468-0289.2004.00285.x",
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

HEADER = """# What Medieval Villagers Ate Through the Year — Mazda Podcast (calm history) — GENERATED by process/gen_en.py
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
