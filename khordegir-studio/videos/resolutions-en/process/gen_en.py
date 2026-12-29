# -*- coding: utf-8 -*-
"""The 4,000-Year-Old Promise You'll Break in January (English Convey, history): build ../video.yaml, ../script.md and ../prompter/* from beats.py.

    cd khordegir-studio/videos/resolutions-en && python3 process/gen_en.py
Then:  cd ../.. && python3 -m khordegir lint videos/resolutions-en
"""
from __future__ import annotations

import re
import string
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
VDIR = HERE.parent
STUDIO = VDIR.parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(STUDIO))

import beats as BT  # noqa: E402

TITLE = "The 4,000-Year-Old Promise You'll Break in January"
SOURCES = [
    "Mirelman, S. (2022). The Babylonian Akitu Festival and the Ritual Humiliation of the King. The Ancient Near East Today 10.9. https://anetoday.org/mirelamn-ritual-humiliation-king/",
    "Mirelman, S. (2021). Lament and Ritual Weeping in the 'Negative Confession' of the Babylonian Akitu Festival. JANER 21(1). https://brill.com/view/journals/jane/21/1/article-p42_2.xml",
    "Database of Religious History: The Akitu festival. https://religiondatabase.org/browse/2598",
    "HISTORY.com: The History of New Year's Resolutions. https://www.history.com/articles/the-history-of-new-years-resolutions",
    "Sky HISTORY: The history of new year's resolutions. https://www.history.co.uk/articles/the-history-of-new-years-resolutions",
    "National Geographic (2024): New Year's resolutions have a longer history than you think. https://www.nationalgeographic.com/history/article/history-of-new-years-resolutions",
    "NPR (2025): Where New Year's resolutions come from. https://www.npr.org/2025/12/31/nx-s1-5649767/new-years-resolutions-history",
    "HISTORY.com: New Year's (Janus, Julius Caesar, medieval dates, Gregory XIII). https://www.history.com/articles/new-years",
    "Encyclopaedia Romana (Univ. of Chicago): The Consular Year. https://penelope.uchicago.edu/encyclopaedia_romana/calendar/consuls.html",
    "American Astronomical Society (2017): This Month in Astronomical History, Calendar Reform. https://aas.org/posts/news/2017/03/month-astronomical-history-calendar-reform",
    "Britannica: Julian calendar. https://www.britannica.com/science/Julian-calendar",
    "BBC Future (2024): Why Julius Caesar's Year of Confusion was the longest year in history. https://www.bbc.com/future/article/20240227-how-julius-caesar-made-the-longest-year-in-history-and-brought-us-leap-years",
    "Ovid, Fasti I (trans. J. G. Frazer). https://www.theoi.com/Text/OvidFasti1.html",
    "Wikipedia: Feast of the Pheasant (Olivier de la Marche, Mathieu d'Escouchy). https://en.wikipedia.org/wiki/Feast_of_the_Pheasant",
    "BnF Essentiels: Le banquet des Voeux du Paon / Voeux du Faisan. https://essentiels.bnf.fr/fr/image/e44f7227-2cc2-430e-b9f4-fea6f863c27d-fol-55v-porus-tue-paon-banquet-voeux-paon",
    "Fordham, French of Italy: The Voeux du paon by Jacques de Longuyon. https://frenchofitaly.ace.fordham.edu/sources/index-of-sources/the-voex-du-paon-by-jacques-de-longuyon",
    "Slate (2014): the peacock vow (sourcing dubious). https://slate.com/human-interest/2014/01/new-years-resolutions-are-lame-the-peacock-vow-is-awesome.html",
    "Calendar (New Style) Act 1750. https://www.legislation.gov.uk/apgb/Geo2/24/23",
    "University of Nottingham: Historical Year and the Civil Year. https://www.nottingham.ac.uk/manuscriptsandspecialcollections/researchguidance/datingdocuments/historicalandcivil.aspx",
    "National Records of Scotland: Change in Calendar. https://www.nrscotland.gov.uk/learning-and-events/research-guides/change-in-calendar-dates-in-the-old-parish-registers",
    "Mass.gov Trial Court Law Libraries: Happy New Year? https://www.mass.gov/news/happy-new-year",
    "Merriam-Webster: New Year's Resolutions, A Pretty Old Practice. https://www.merriam-webster.com/wordplay/when-did-new-years-resolutions-start",
    "Dictionary of Methodism in Britain and Ireland: Covenant Service. https://dmbi.online/entry/720",
    "Hahn, Hardy & Lewis (2011). Wesley's Covenant Service. Didache 10:2. https://nmi.whdl.org/sites/default/files/resource/12733768/Didache_v10n2_07_Covenant_Renewal_Service_Hahn_Hardy_Lewis.pdf",
    "Skeptics Stack Exchange (2017): Is the '8% achieve their resolutions' statistic based on facts? https://skeptics.stackexchange.com/questions/36549",
    "Norcross & Vangarelli (1988). The resolution solution. J Subst Abuse. https://pubmed.ncbi.nlm.nih.gov/2980864/",
    "Norcross, Mrykalo & Blagys (2002). Auld lang syne. J Clin Psychol 58(4). https://pubmed.ncbi.nlm.nih.gov/11920693/",
    "Cycling Weekly (12 Jan 2018): Strava 'Quitter's Day' methodology. https://www.cyclingweekly.com/news/strava-says-new-years-resolutions-going-waver-now-unless-take-action-365223",
    "Dai, Milkman & Riis (2014). The Fresh Start Effect. Management Science 60(10). https://doi.org/10.1287/mnsc.2014.1901",
]

HEADER = """# The 4,000-Year-Old Promise You'll Break in January — ENGLISH Convey (history) — GENERATED by process/gen_en.py from process/beats.py.
# Edit the narration in process/beats.py and re-run the generator; never hand-edit `say` here.
# Style kit: viral-v2 · theme english-convey (English, LTR) · presenter hidden.
# Check: python3 -m khordegir lint .   Review: python3 -m khordegir stills .   Record: python3 -m khordegir live .
"""


def secs(say: str) -> float:  # same clock as khordegir.catalog._secs (150 wpm)
    return max(3.0, len(say.replace("(pause)", " ").split()) / 2.5 + 0.45 + 1.4 * say.count("(pause)"))


def mmss(t: float) -> str:
    return f"{int(t // 60):02d}:{int(t % 60):02d}"


def build_slides():
    slides = []
    for act, tpl, say, f in BT.B:
        s = {"template": tpl, "act": act, "chapter_title": BT.CHAPTERS[act - 1]["title"], "say": say}
        s.update(f)
        if tpl == "viral_podcast" and "shot" not in s:
            # house camera: a slow push alternating left/right so no photo beat is static (viral pacing)
            k = len(slides) % 4
            fx = [44, 56, 50, 50][k]; fy = [46, 46, 42, 54][k]
            s["shot"] = {"from": {"x": fx, "y": fy, "z": 1.0}, "to": {"x": 50, "y": 50, "z": 1.14}} if k % 2 == 0 else \
                        {"from": {"x": 50, "y": 50, "z": 1.16}, "to": {"x": fx, "y": fy, "z": 1.02}}
        slides.append(s)
    return slides


def write_yaml(slides):
    doc = {"title": TITLE, "style": "viral-v2", "theme": "english-convey", "presenter": "hidden",
           "chapters": BT.CHAPTERS, "podcast": {"show": "English Convey", "host": "Dariush Khosrowan"},
           "copy": ["mp4", "png", "prompter"], "sources": SOURCES, "slides": slides}
    txt = yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=4096, default_flow_style=False)
    (VDIR / "video.yaml").write_text(HEADER + txt, encoding="utf-8")


def write_script(slides):
    L = [f"# {TITLE}", "",
         "**English channel version · full narration script (native English, ~145 wpm)**", "",
         "> Generated from `process/beats.py`: the same text the teleprompter shows (one paragraph = one beat).",
         "> Times are estimates on the studio lint clock (150 wpm). \"(pause)\" = a deliberate 1.5 s silence.", ""]
    words = sum(len(re.sub(r"\(pause\)", " ", s["say"]).split()) for s in slides)
    total = sum(secs(s["say"]) for s in slides)
    L += [f"- Beats: {len(slides)} · words: {words} · estimated length: {mmss(total)} at 150 wpm (≈ {mmss(words / 145 * 60 + 1.4 * 2)} read at 145 wpm)", ""]
    t, cur = 0.0, None
    for i, s in enumerate(slides, start=1):
        if s["act"] != cur:
            cur = s["act"]
            L += ["", f"## {cur}. {string.capwords(BT.CHAPTERS[cur - 1]['title'].lower())}  `{mmss(t)}`", ""]
        L.append(f"**[{i:02d} · {mmss(t)}]** {s['say']}")
        L.append("")
        t += secs(s["say"])
    L += ["", "---", "", "## Sources", ""] + [f"- {x}" for x in SOURCES]
    (VDIR / "script.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return words, total


def write_prompter():
    from khordegir.outputs import export_obs_bundle
    from khordegir.project import load_project
    proj = load_project(str(VDIR))
    return export_obs_bundle(proj, VDIR / "prompter")


if __name__ == "__main__":
    sl = build_slides()
    write_yaml(sl)
    w, t = write_script(sl)
    files = write_prompter()
    print(f"beats={len(sl)} words={w} est={mmss(t)}")
    print("\n".join(files))
