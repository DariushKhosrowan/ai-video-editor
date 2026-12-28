# -*- coding: utf-8 -*-
"""Inside the Scroll: One Day in Song Dynasty Kaifeng (Mazda Media · A Day in the Ancient World, Ep 8): build ../video.yaml,
../script.md, ../metadata.json, ../package.md and ../prompter/* from beats.py (narration) and visuals.py (camera).
Adapted from videos/medieval-monastery-day-en/process/gen_en.py (calm cinema) plus the authenticity/youtube blocks.

    cd khordegir-studio/videos/day-song-kaifeng-en && python3 process/gen_en.py
Then:  cd ../.. && python3 -m khordegir lint videos/day-song-kaifeng-en
"""
from __future__ import annotations

import json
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

SUFFIX = " | Calm History for Bedtime"
STORY = "Inside the Scroll: One Day in Song Dynasty Kaifeng"
TITLE = STORY + SUFFIX
WPM = 110.0
FADE = 0.4
PAUSE_RE = re.compile(r"\[pause\s*(\d+(?:\.\d+)?)\s*s\]", re.I)
SHOT_MIN, SHOT_MAX = 8.0, 14.0

ALT_STORIES = [
    "What Was a Day Like in Kaifeng, 900 Years Ago?",
    "814 People on One Scroll: A Day in Song Kaifeng",
    "The City That Worked Through the Night: Song Kaifeng",
]

SOURCES = [
    "Wikipedia, Along the River During the Qingming Festival (scroll size, 814 figures, the 1186 inscription, the bridge scene, Puyi, copies). https://en.wikipedia.org/wiki/Along_the_River_During_the_Qingming_Festival",
    "Meng Yuanlao, Dongjing Meng Hua Lu (preface 1147; printed 1187), Chinese text with translation, vol. 2-3 (dawn markets, night markets, watch posts and fire towers, Xiangguo Temple, trades at the door). https://deltoi.com/zh/meng-yuanlao/dongjing-menghua-lu/chapter-3",
    "Wikipedia, Dongjing Meng Hua Lu (Meng's life, preface, restaurants, performers, Qingming passage; S. West and Wu Pei-yi). https://en.wikipedia.org/wiki/Dongjing_Meng_Hua_Lu",
    "Wikipedia, Kaifeng (Dongjing under the Song, night markets, Iron Pagoda 1049, Su Song's clock tower, fall of 1127). https://en.wikipedia.org/wiki/Kaifeng",
    "Z. Qin, J. Cao et al., Urban archaeology in Kaifeng, a capital city of dynastic China (UCL Discovery, 2023): the Zhouqiao excavation and its stone reliefs. https://discovery.ucl.ac.uk/id/eprint/10183429/1/Manuscript_with_author_details_revised.pdf",
    "China Daily / chinaculture.org, Gate from past opens new path to studies (Song city buried 8-11 m; Qin Dashu on Meng's distances and gates), 2024. https://en.chinaculture.org/a/202407/18/WS669857fda31095c51c50e9df_4.html",
    "Archaeology magazine, Bridge to the Past (Kaifeng, Meng Yuanlao and the Zhouqiao), May/June 2026. https://archaeology.org/issues/may-june-2026/features/bridge-to-the-past/",
    "Henan Provincial Government, Dongjing: an international metropolitan city during the Middle Ages (ruins 2-8 m underground). https://english.henan.gov.cn/2023/01-12/2672629.html",
]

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
    "credit": "Music: \"Too Brief A Time To Be Anything\" by HoliznaCC0 (Free Music Archive), CC0 1.0 public domain.",
}

TAGS = ["calm history", "history for bedtime", "history stories", "relaxing history", "song dynasty", "kaifeng",
        "along the river during the qingming festival", "ancient china", "medieval china", "a day in the life",
        "daily life in history", "meng yuanlao", "zhang zeduan", "chinese history", "history documentary"]

THUMBS = [
    {"label": "A · ABOUT TO CRASH", "file": "thumb-A-about-to-crash.jpg",
     "why": "The cold open's moment: the boat with its mast still up at the Rainbow Bridge, drawn about 900 years ago; a scene, not a portrait or object (Ep 7 was an object, Ep 6 a portrait split)."},
    {"label": "B · 814 PEOPLE", "file": "thumb-B-814-people.jpg",
     "why": "The crowded street from the same scroll with the number scholars count in it: a curiosity gap the episode pays off."},
    {"label": "C · STILL STANDING", "file": "thumb-C-still-standing.jpg",
     "why": "The Iron Pagoda (1049), the one building of the city above ground: architecture, a quiet answer to 'what is left?'."},
]

ANGLE = ("Three witnesses read one lost city: a painter who drew it (the scroll), a refugee who remembered it (Meng Yuanlao, "
         "who sometimes remembered wrongly) and the archaeologists who dug eight to eleven metres down and found the bridge "
         "and stone reliefs he described. The day is told hour by hour from the dawn market to the night market, and the "
         "episode asks what a memory, a picture and a spade each preserve.")

HEADER = """# Inside the Scroll: One Day in Song Dynasty Kaifeng — Mazda Media (calm history) — GENERATED by process/gen_en.py
# from process/beats.py (narration) and process/visuals.py (camera). Edit those and re-run; never hand-edit `say` here.
# Calm cinema (edit_style: calm, PRINCIPLES.md → "Calm cinema"): theme mazda-media (English, LTR) · presenter hidden ·
# 2–4 cross-dissolving shots per beat with slow eased moves · gentle rotating transitions · ambient life · chapter cards.
# Check: python3 -m khordegir lint .   Review: python3 -m khordegir stills .   Record: python3 -m khordegir live .
"""


def words_of(say):
    return len(PAUSE_RE.sub(" ", say).split())


def pause_s(say):
    return sum(float(x) for x in PAUSE_RE.findall(say))


def secs(say):
    return words_of(say) / WPM * 60.0 + pause_s(say) + FADE


def mmss(t):
    return f"{int(t // 60):02d}:{int(t % 60):02d}"


def build_slides():
    slides, last_move = [], None
    for i, (act, tpl, say, f) in enumerate(BT.B, start=1):
        s = {"template": tpl, "act": act, "chapter_title": BT.CHAPTERS[act - 1]["title"], "say": say}
        f = dict(f)
        note = f.pop("note", None)
        src = f.pop("source", None)
        if note:
            s["writer_note"] = note
        if src:
            s["source"] = src
        s.update(f)
        s["duration"] = round(secs(say), 1)
        v = VS.V[i]
        shots = [dict(x) for x in v["shots"]]
        s["photo"] = shots[0]["photo"]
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
            print(f"  beat {i:02d}: picture changes every {seg:.1f} s (aim {SHOT_MIN:.0f}-{SHOT_MAX:.0f} s)")
        moves = [x["move"] for x in shots]
        if last_move in moves[:1] or any(a == b for a, b in zip(moves, moves[1:])):
            print(f"  beat {i:02d}: repeated camera move {moves} (previous beat ended on {last_move})")
        last_move = moves[-1]
        slides.append(s)
    return slides


def timeline(slides):
    t, out = 0.0, []
    for s in slides:
        out.append(t)
        t += secs(s["say"])
    return out, t


def credits():
    """Pull the CC BY-SA photographers out of img/LICENSES.md (if generated) for the description."""
    p = VDIR / "img" / "LICENSES.md"
    if not p.exists():
        return ""
    names = set()
    for line in p.read_text(encoding="utf-8").splitlines():
        if "BY-SA" in line or "CC BY" in line:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) > 4:
                names.add(re.sub(r"<[^>]+>", "", cells[3])[:60])
    return ", ".join(sorted(n for n in names if n and n not in ("-", "—")))


def youtube_block(slides, starts, total):
    chap_lines = []
    first = {}
    for s, st in zip(slides, starts):
        first.setdefault(s["act"], st)
    for a, ch in enumerate(BT.CHAPTERS, start=1):
        chap_lines.append(f"{int(first[a] // 60)}:{int(first[a] % 60):02d} {ch['short']}")
    hook = slides[0]["say"].replace("[pause 1s]", "").replace("  ", " ")
    summary = ("A boat is about to hit a bridge. Its mast is still up, the crew are shouting, and a man is lowering a rope. "
               "It is a spring day in the Song capital, about nine hundred years ago, and a painter caught it on silk.\n\n"
               "We spend one day in Kaifeng, then called Dongjing, with three witnesses: the scroll Along the River During the "
               "Qingming Festival, the memoir of a refugee named Meng Yuanlao, and the archaeologists who have dug eight to eleven "
               "metres down to the old river. From the fifth watch before dawn, through the Rainbow Bridge, the restaurants and "
               "temple fairs, to the night market and the fire watchtowers, and to the day the city fell, we follow what a picture, "
               "a memory and a spade each preserve.")
    desc = ("Welcome to Mazda Media. Settle in, get comfortable, and join me for a calm story from history.\n\n" + summary +
            "\n\nChapters\n\n" + "\n".join(chap_lines) + "\n\nSources\n\n" + "\n".join("- " + x for x in SOURCES) +
            "\n\nMusic\n\n" + MUSIC["credit"] + "\n\nImages\n\n"
            "The scroll Along the River During the Qingming Festival (Song dynasty, Palace Museum, Beijing; public domain; CC0 "
            "stitched photographs from Wikimedia Commons), paintings attributed to Emperor Huizong, Liu Songnian and Li Song (public "
            "domain), Su Song's book of 1092 (public domain), and museum and site photographs of Song artefacts and the Iron Pagoda "
            "(CC0 / CC BY-SA, Wikimedia Commons" + (": " + credits() if credits() else "") + "). Full credits in the video's licence list.\n\n"
            "If you enjoyed this quiet walk through the past, you are warmly welcome to subscribe for the next story.\n\n"
            "#history #calmhistory #historystories")
    return {
        "title": TITLE,
        "alternate_titles": [x + SUFFIX for x in ALT_STORIES],
        "ab_test": {"A": TITLE, "B": ALT_STORIES[1] + SUFFIX},
        "thumbnail": {
            "file": "thumbnail.jpg", "text": "ABOUT TO CRASH",
            "concept": ("A (recommended): the boat with its mast still up at the Rainbow Bridge, 'ABOUT TO CRASH'. B: the crowded "
                        "street, '814 PEOPLE'. C: the Iron Pagoda, 'STILL STANDING'."),
            "options": THUMBS, "recommended": "thumb-A-about-to-crash.jpg", "composition": "scene"},
        "hook_15s": hook,
        "description": desc, "tags": TAGS, "playlist": "a-day-in-the-ancient-world", "playlist_position": 8,
        "synthetic_media": False, "political": False,
        "chapters": chap_lines,
        "pinned_comment": "Thank you for spending a day in Kaifeng with me. If you could step into one place in the scroll, a teahouse, the bridge or the night market, where would you go? 🏮",
        "shorts": [
            {"beats": [1, 2], "seconds": 40, "hook_caption": "ABOUT TO CRASH", "title": "A 900-year-old painting froze this boat before it hit the bridge"},
            {"beats": [21, 22], "seconds": 45, "hook_caption": "NIGHT WATCH", "title": "How a Song-dynasty city guarded itself against fire at night"},
            {"beats": [24, 25], "seconds": 45, "hook_caption": "BURIED 8 METRES DOWN", "title": "The bridge from a famous painting has been dug up"},
        ],
    }


def write_yaml(slides, starts, total):
    doc = {"title": TITLE, "theme": "mazda-media", "presenter": "hidden", "format": "16:9", "edit_style": "calm",
           "transition": "auto", "film_grain": True, "hide_captions": True,
           "chapters": BT.CHAPTERS, "podcast": {"show": "Mazda Media", "host": "Dariush"},
           "copy": ["mp4", "png", "prompter"], "music": MUSIC, "sources": SOURCES,
           "youtube": youtube_block(slides, starts, total),
           "authenticity": {"opening": "vivid-moment", "angle": ANGLE},
           "slides": slides}
    txt = yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=4096, default_flow_style=False)
    (VDIR / "video.yaml").write_text(HEADER + txt, encoding="utf-8")
    return doc


def write_script(slides):
    starts, total = timeline(slides)
    words = sum(words_of(s["say"]) for s in slides)
    L = [f"# {TITLE}", "",
         "**Mazda Media · calm history · full narration script (native English, ~110 wpm, soft and low)**", "",
         "> Generated from `process/beats.py`: the same text the teleprompter shows (one paragraph = one beat).",
         "> `[pause 1s]` = a deliberate silence of that length. Times are estimates at 110 wpm incl. pauses and a 0.4 s fade per beat.", "",
         f"- Beats: {len(slides)} · words: {words} · estimated length: **{mmss(total)}** at 110 wpm (incl. pauses)", ""]
    cur, holds = None, []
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


def write_meta(doc, words, total, nbeats):
    y = doc["youtube"]
    meta = {"slug": VDIR.name, "style": "calm", "theme": "mazda-media", "beats": nbeats, "title": y["title"],
            "alternate_titles": y["alternate_titles"], "ab_test": y["ab_test"], "thumbnail": y["thumbnail"],
            "hook_15s": y["hook_15s"], "description": y["description"], "chapters": y["chapters"], "tags": y["tags"],
            "pinned_comment": y["pinned_comment"], "shorts": y["shorts"], "sources": SOURCES,
            "estimated_runtime": mmss(total), "narration_words": words, "political": False,
            "authenticity": doc["authenticity"], "playlist": y["playlist"], "playlist_position": y["playlist_position"]}
    (VDIR / "metadata.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_prompter():
    from khordegir.outputs import export_obs_bundle
    from khordegir.project import load_project
    proj = load_project(str(VDIR))
    return export_obs_bundle(proj, VDIR / "prompter")


if __name__ == "__main__":
    sl = build_slides()
    starts, total = timeline(sl)
    doc = write_yaml(sl, starts, total)
    w, t, holds, starts = write_script(sl)
    write_meta(doc, w, t, len(sl))
    files = write_prompter()
    print(f"beats={len(sl)} words={w} est={mmss(t)} hold_min={min(holds):.1f}s hold_max={max(holds):.1f}s")
    acts = {}
    for s, st in zip(sl, starts):
        acts.setdefault(s["act"], st)
    print("chapters:", {k: mmss(v) for k, v in acts.items()})
    print("\n".join(files))
