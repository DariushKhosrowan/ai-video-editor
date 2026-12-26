# -*- coding: utf-8 -*-
"""What Was a Normal Day Like in Edo, the City That Became Tokyo? (Mazda Podcast · A Day in the Ancient World, Ep 5): build
../video.yaml, ../script.md and ../prompter/* from beats.py. Adapted from videos/day-deir-el-medina-en/process/gen_en.py (calm format).

    cd khordegir-studio/videos/day-edo-en && python3 process/gen_en.py
Then:  cd ../.. && python3 -m khordegir lint videos/day-edo-en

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

TITLE = "What Was a Normal Day Like in Edo, the City That Became Tokyo? | Calm History"
WPM = 110.0          # target narration pace
FADE = 0.4           # soft fade between beats (studio soft-fade ≈ 0.3 s + breath)
PAUSE_RE = re.compile(r"\[pause\s*(\d+(?:\.\d+)?)\s*s\]", re.I)

SOURCES = [
    "E. Kaempfer, The History of Japan (1727), ed. J. G. Scheuchzer, Glasgow 1906, vol. 3 (the 1691 journey, Nihonbashi, the firemen, the houses, the audience). https://archive.org/details/historyofjapanto03kaem",
    "Wikipedia, Engelbert Kaempfer (life, Dejima, two visits to Edo, Imamura Genemon, History of Japan 1727). https://en.wikipedia.org/wiki/Engelbert_Kaempfer",
    "Wikipedia, Tokugawa Tsunayoshi (1680-1709; Noh; the Dutch embassy of 1691; edicts on compassion; the Nakano kennels). https://en.wikipedia.org/wiki/Tokugawa_Tsunayoshi",
    "Wikipedia, Dejima (the only Japanese territory open to Westerners, 1641-1858). https://en.wikipedia.org/wiki/Dejima",
    "Wikipedia, Edo (population over 1 million by the early 18th century; renamed Tokyo 1868). https://en.wikipedia.org/wiki/Edo",
    "Wikipedia, Great fire of Meireki (1657; 60-70% of Edo; three days; the castle keep). https://en.wikipedia.org/wiki/Great_fire_of_Meireki",
    "Wikipedia, Hikeshi (machi-bikeshi official in 1718; 47 brigades named by the iroha). https://en.wikipedia.org/wiki/Hikeshi",
    "Wikipedia, Sento (yuya, the hot-water shops of Edo). https://en.wikipedia.org/wiki/Sent%C5%8D",
    "Wikipedia, Japanese clock (temporal hours; wadokei). https://en.wikipedia.org/wiki/Japanese_clock",
    "Wikipedia, Sakoku (the word coined by Shizuki Tadao in 1801 translating Kaempfer). https://en.wikipedia.org/wiki/Sakoku",
    "Wikipedia, One Hundred Famous Views of Edo (Hiroshige, 1856-58). https://en.wikipedia.org/wiki/One_Hundred_Famous_Views_of_Edo",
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
    "The Day the Shogun Made a European Doctor Dance | Calm History",
    "Edo in 1691: A Foreigner's Day in the City That Became Tokyo | Calm History",
    "Fire, Bells and the Dog Shogun: A Day in Old Tokyo | Calm History",
    "What Did a European See in Edo, Japan's Closed Capital? | Calm History",
]
SUMMARY = (
    "In 1691, in the audience hall in Edo, the shogun Tokugawa Tsunayoshi asked a German doctor to take off his cloak, walk, jump, pretend to be drunk, "
    "speak broken Japanese, dance and sing. Engelbert Kaempfer sang a love song in German, and wrote it all down in his History of Japan (1727).\n\n"
    "Tonight we follow him into Edo, the city that became Tokyo: the road from Dejima, the Bridge of Japan from which every distance was measured, "
    "streets fifty paces wide and shops of silk and medicine, houses of wood and paper with water tubs on the roofs, firemen in leather coats, the Great "
    "Fire of 1657, the bathhouses, hours that stretched and shrank with the seasons, the 'Dog Shogun' and his kennels, and why the ruler of Japan wanted "
    "to watch a European dance.\n\n"
    "Pictures: Kaempfer's own plates and maps (1727) and Hiroshige's One Hundred Famous Views of Edo (1856-58), which show the same city about 165 years later."
)
TAGS = ["calm history", "history for bedtime", "relaxing history", "history stories", "history to fall asleep to", "a day in the life",
        "edo", "edo period", "old tokyo", "tokugawa japan", "engelbert kaempfer", "tokugawa tsunayoshi", "dog shogun", "dejima",
        "nihonbashi", "hiroshige", "japanese history", "edo period daily life", "sakoku", "mazda podcast"]
IMAGE_CREDITS = (
    "Images via Wikimedia Commons: Engelbert Kaempfer's plates and maps from The History of Japan (1727/1729, public domain; book photo CC BY-SA 4.0; "
    "frontispiece and Kaempfer with Imamura, CC0 via Wolfgang Michel); Kaempfer's manuscript (public domain); Dejima in Nagasaki Bay (public domain); "
    "Kuwagata Keisai, Famous Places of Edo (1803, public domain); the Great Fire of Meireki handscroll (1814, public domain); Map of Edo 1844-48 "
    "(University of Texas scan, public domain); Utagawa Hiroshige, One Hundred Famous Views of Edo and Nihonbashi at dawn (public domain); wadokei, "
    "Musée Paul Dupuy, by Didier Descouens (CC BY-SA 4.0); fireman's helmet, The Metropolitan Museum of Art (CC0); firefighters' equipment, "
    "attr. Raimund von Stillfried (public domain); Nakano dog shelters plan (public domain); Fukagawa Edo Museum by DryPot (CC BY 2.5); "
    "Kodakara-yu bathhouse by Wiiii (CC BY-SA 3.0). Video: Candle by Bautsch (CC0)."
)


def youtube_block(chapter_lines):
    srcs = "\n".join("- " + s.split(" https://")[0].rstrip(".") + ": https://" + s.split(" https://", 1)[1] for s in SOURCES)
    desc = ("Welcome to Mazda Podcast. Settle in, get comfortable, and join me for a calm story from history.\n\n" + SUMMARY + "\n\n"
            "Chapters\n" + "\n".join(chapter_lines) + "\n\nSources\n" + srcs + "\n\n" + MUSIC["credit"] + "\n\n" + IMAGE_CREDITS + "\n\n"
            "A Day in the Ancient World: one ordinary day in one real place in history, told calmly. Next: medieval London.\n\n"
            "If you enjoyed this quiet walk through the past, you are warmly welcome to subscribe for the next story.\n\n"
            "#history #calmhistory #historystories #edo #japanesehistory")
    return {
        "title": TITLE, "alternate_titles": ALT_TITLES,
        "ab_test": {"A": TITLE, "B": ALT_TITLES[0]},
        "thumbnail": {"file": "thumbnail.jpg", "text": "DANCE FOR THE SHOGUN",
                      "concept": "Thumbnail A: Kaempfer's 1727 plate of the audience hall (book photo, warm grade) on the right; gold kicker 'EDO, 1691' and cream/gold 'Dance for / the shogun' on charcoal at the left; Mazda Podcast crest (1280x720). B: 'A DAY IN EDO' over Kuwagata Keisai's panorama of Edo (1803)."},
        "hook_15s": "In 1691, in a great hall in Edo, the city we now call Tokyo, a German doctor was asked by the ruler of Japan to dance. So he did. He sang a love song, in German.",
        "description": desc, "tags": TAGS,
        "playlist": "a-day-in-the-ancient-world", "playlist_position": 5,
        "publish_at": "2027-01-25T20:00:00Z", "synthetic_media": False, "political": False,
        "chapters": chapter_lines,
        "pinned_comment": ("Thank you for spending a day in Edo with us. 🏮 Kaempfer was asked to dance, jump and sing for the shogun, and chose a German love song. "
                           "What song would you have sung?"),
        "shorts": [
            {"beats": [1, 2], "seconds": 58, "hook_caption": "DANCE FOR THE SHOGUN", "title": "The shogun who made a European doctor dance"},
            {"beats": [23, 24], "seconds": 50, "hook_caption": "THE DOG SHOGUN", "title": "The shogun who built kennels for Edo's dogs"},
        ],
    }


HEADER = """# What Was a Normal Day Like in Edo, the City That Became Tokyo? — Mazda Podcast · A Day in the Ancient World, Ep 5 — GENERATED by process/gen_en.py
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
