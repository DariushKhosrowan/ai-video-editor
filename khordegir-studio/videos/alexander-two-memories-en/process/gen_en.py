# -*- coding: utf-8 -*-
"""Alexander (Mazda Podcast · One Past, Two Memories, Ep 1): build ../video.yaml, ../script.md, ../prompter/, ../PLAN.md,
../RECORDING-CHECKLIST.md and ../img/LICENSES.md from beats.py + visuals.py, with the shared series kit.

    cd khordegir-studio/videos/alexander-two-memories-en && python3 process/gen_en.py
    cd ../.. && python3 -m khordegir lint videos/alexander-two-memories-en

The title, slot and playlist position come from playlists/one-past-two-memories.yaml, and so do the series name, subtitle
and tagline (never written here: rename the series there and re-run this script).
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VDIR = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(VDIR.parent.parent / "playlists" / "one-past-two-memories-kit"))

import beats as BT  # noqa: E402
import visuals as VS  # noqa: E402
import series_kit as K  # noqa: E402

ORIGINS = {
    "a-bust": "Portrait head of Alexander the Great, Roman copy after a Greek original, Ny Carlsberg Glyptotek, Copenhagen (IN 574).",
    "a-mosaic": "Alexander on Bucephalus, detail of the Alexander Mosaic from the House of the Faun, Pompeii (c. 100 BC), Naples Archaeological Museum.",
    "a-darius-detail": "Darius III in his chariot, detail of the Alexander Mosaic, Naples Archaeological Museum.",
    "a-fire": "Georges-Antoine Rochegrosse, 'L'incendie de Persépolis' (1890): a 19th-century imagining, shown only while the narration says the palaces burned.",
    "pp-terrace": "The Persepolis terrace, Fars, Iran (site photo 2016).",
    "pp-columns": "Columns of the Apadana, Persepolis (site photo 2016).",
    "pp-hall": "The Hall of a Hundred Columns, Persepolis (site photo 2016).",
    "pp-gate": "Gate of All Nations (Xerxes), Persepolis.",
    "pp-xerxes-palace": "The Palace of Xerxes (Hadish), Persepolis.",
    "pp-tachara": "The Tachara (palace of Darius), Persepolis.",
    "pp-apadana": "Luigi Pesce, photograph of the Apadana reliefs (1850s), public domain.",
    "pp-ruins-sepia": "Persepolis ruins, sepia view (photo Gary Todd, CC0).",
    "pp-veduta": "Luigi Pesce, general view of Persepolis from the mountain (1858), Metropolitan Museum of Art (CC0).",
    "pp-flandin": "Eugène Flandin, view of the ruins of Persepolis (1840s), public domain.",
    "pp-pasini": "Alberto Pasini, Persepolis (1856), public domain.",
    "c-tomb": "The tomb of Cyrus the Great, Pasargadae, Fars, Iran (site photo 2016).",
    "g-herodotus": "Bust of Herodotus, Roman copy, Palazzo Massimo, Rome.",
    "g-isocrates": "Engraving of an antique bust of Isocrates, Rijksmuseum (CC0).",
    "g-xenophon": "Portrait head identified as Xenophon (photo Jona Lendering, CC0).",
    "g-romance": "Illuminated Byzantine Greek Alexander Romance (Hellenic Institute, Venice, codex 5), 14th century.",
    "g-codex": "Illuminated Byzantine Greek Alexander Romance (Hellenic Institute, Venice, codex 5), 14th century.",
    "g-thessaloniki": "Equestrian statue of Alexander the Great on the seafront of Thessaloniki, Greece (photo).",
    "z-avesta": "Page of the Avesta (Yasna 28.1), Bodleian Library MS J2: a later Zoroastrian manuscript, not one of the books the tradition says burned.",
    "z-fire": "The Zoroastrian fire temple (Atash Behram) of Yazd, Iran (photo 2016).",
    "s-dara": "'The murder of Dara by his viziers', Shahnameh of Ferdowsi, Shiraz 1494, Aga Khan Museum.",
    "s-brahmins": "'Iskandar in the presence of the Brahmins', Shahnameh folio, Metropolitan Museum of Art (CC0).",
    "s-funeral": "'The funeral of Iskandar', Shahnameh folio, Metropolitan Museum of Art (CC0).",
    "s-wall": "'Iskandar builds a wall against Gog and Magog', Shahnameh, Qazvin 1576–77.",
    "n-enthroned": "'Alexander the Great enthroned at Persepolis', Khamsa of Nizami (Google Art Project scan).",
    "n-hermit": "Behzad, 'Alexander and the hermit', Nizami's Iskandarnameh, 1494–95, British Library Or. 6810 f. 273r.",
    "n-philosophers": "'Alexander the Great and the seven philosophers', Khamsa of Nizami, Walters Art Museum W.610.",
    "f-tomb": "The tomb of Ferdowsi at Tus, near Mashhad, Iran (photo).",
    "b-diary": "Babylonian Astronomical Diary for 331–330 BC (BM 36761), British Museum: the tablet that records Gaugamela.",
}
CLIP_NOTE = ("**Clip:** `clips/clip-hearth-fire.webm` — Valley Forge Yule Log.webm · Gregory Purifoy, National Park Service / Valley Forge "
             "National Historical Park · Public domain (work of the US federal government) · https://commons.wikimedia.org/wiki/File:Valley_Forge_Yule_Log.webm "
             "(muted, slowed atmosphere for the fire beat; not a depiction of Persepolis). "
             "**Honest notes:** the Rochegrosse painting (1890) is an imagining, not evidence; the Avesta page is a later manuscript; "
             "no circles or callouts are used on any picture.")

SOURCES = [
    "Arrian, Anabasis of Alexander 3.18 (Persepolis, Parmenion's advice, the revenge motive), tr. E. J. Chinnock: https://en.wikisource.org/wiki/The_Anabasis_of_Alexander/Book_III/Chapter_XVIII",
    "Arrian, Anabasis 6.29 (the tomb of Cyrus restored): https://en.wikisource.org/wiki/The_Anabasis_of_Alexander/Book_VI/Chapter_XXIX",
    "Arrian, Anabasis 7.4 (the Susa weddings): https://en.wikisource.org/wiki/The_Anabasis_of_Alexander/Book_VII/Chapter_IV",
    "Plutarch, Life of Alexander 34-43 (the treasure, the statue of Xerxes, Thais, the death of Darius), Loeb tr.: https://penelope.uchicago.edu/Thayer/E/Roman/Texts/Plutarch/Lives/Alexander*/5.html",
    "Plutarch, On the Fortune of Alexander I (the 'civilising' claim): https://penelope.uchicago.edu/Thayer/E/Roman/Texts/Plutarch/Moralia/Fortuna_Alexandri*/1.html",
    "Herodotus 1.136 (Persian education), tr. G. C. Macaulay: https://en.wikisource.org/wiki/The_History_of_Herodotus_(Macaulay)/Book_I",
    "Isocrates, Panegyricus 150, tr. G. Norlin: https://www.perseus.tufts.edu/hopper/text?doc=Perseus%3Atext%3A1999.01.0144%3Aspeech%3D4%3Asection%3D150",
    "P. Briant, 'Alexander the Great', Encyclopaedia Iranica: https://www.iranicaonline.org/articles/alexander-the-great",
    "P. G. Kreyenbroek & F. M. P. Kotwal, 'Alexander the Great ii. In Zoroastrian Tradition', Encyclopaedia Iranica: https://www.iranicaonline.org/articles/alexander-the-great-ii",
    "Arda Wiraz Namag 1, tr. M. Haug (1872): https://www.avesta.org/mp/viraf.html",
    "W. L. Hanaway, 'Eskandar-nama', Encyclopaedia Iranica (Ferdowsi, Nizami, the Persian Alexander): https://www.iranicaonline.org/articles/eskandar-nama",
    "Astronomical Diary for 331 BC (BM 36761), tr. after Sachs & Hunger / van der Spek: https://www.livius.org/sources/content/oriental-varia/a-contemporary-account-of-the-battle-of-gaugamela",
    "M.-T. Imanpour, 'Re-establishment of Achaemenid History...', Iranian Studies 48 (2015): https://doi.org/10.1080/00210862.2014.881083",
    "A. Ansari, 'Alexander the not so Great: History through Persian eyes', BBC (2012): https://www.bbc.co.uk/news/magazine-18803290",
    "G. Taietti, The Greek Reception of Alexander the Great (PhD, Liverpool 2017): https://livrepository.liverpool.ac.uk/3007776/",
    "Prespa Agreement (2018), art. 7: https://en.wikipedia.org/wiki/Prespa_Agreement",
    "Persepolis (Takht-e Jamshid; the 1971 celebration): https://en.wikipedia.org/wiki/Persepolis",
]

TAGS = ["alexander the great", "persepolis", "alexander the great persia", "iskandar", "shahnameh", "nizami", "zoroastrian",
        "achaemenid empire", "darius iii", "persian history", "greek history", "ancient persia", "how history is remembered",
        "historical memory", "one past two memories", "history documentary", "history explained", "mazda podcast"]

EP = {
    "alt_titles": [
        "Alexander the Great or Alexander the Accursed? Two Histories of One Conqueror",
        "Hero to Greek Writers, Accursed to Persian Priests: The Two Memories of Alexander",
        "How Persian Poets Turned Alexander the Great Into a Persian Prince",
        "The Burning of Persepolis and the Two Memories of Alexander the Great",
    ],
    "title_notes": ("Why the pick: subject (Alexander) + the contradiction (Persian vs Greek histories) + the promise of an explanation; "
                    "it names *histories* (traditions), not nations. Alt 1 is the strongest A/B challenger (curiosity: 'the Accursed')."),
    "hook": ("History has given Alexander one of its most extraordinary titles: the Great. But history is not remembered from only one "
             "side of a conquest. For the people whose empire he defeated, his story begins somewhere very different."),
    "hook_notes": ("Open loops: 'somewhere very different' (paid at the accursed Alexander, beats 11–13), the statue of Xerxes "
                   "(beat 6 → the closing image, beat 34), 'a witness neither side quotes' (beat 27 → the Babylonian diary). "
                   "Cold open to the question in ~55 s; no greeting."),
    "summary": ("Greek and Roman-era writers remembered Alexander as a conqueror and civiliser. Zoroastrian priestly books called him "
                "\"the accursed\", the man who burned their scriptures. And Persian poets turned him into Iskandar, a Persian prince. "
                "How did one man become all three?\n\n"
                "We follow the evidence: the conquest of the Persian Empire and the burning of Persepolis in 330 BC (and the two ancient "
                "accounts of why it happened), the Greek tradition that ranged from admiration of Persia to contempt, the Zoroastrian "
                "\"accursed Alexander\", Ferdowsi's Shahnameh and Nizami's Iskandarnameh, the modern Greek and Iranian national "
                "narratives, and a Babylonian clay tablet written in the weeks after Gaugamela. A note on evidence: the Zoroastrian "
                "accounts were written down more than a thousand years later, and most scholars doubt their details; the Thais story "
                "of the fire is one ancient version among several."),
    "sources": SOURCES, "tags": TAGS,
    "hashtags": ["#history", "#historydocumentary", "#alexanderthegreat", "#persepolis", "#mazdapodcast"],
    "series_hook": "Every episode compares how different societies remember the same past.",
    "thumb_text": "TWO LEGACIES",
    "thumb_concept": ("A (recommended): Alexander's marble portrait head (Ny Carlsberg Glyptotek) on the left, the columns of Persepolis "
                      "on the right, a thin gold seam between them, 'TWO LEGACIES' in cream across the base. B: the portrait alone, "
                      "dark, 'THAT MAN'. C: Nizami's 'Alexander enthroned at Persepolis', 'ISKANDAR'."),
    "thumb_options": [
        {"label": "A · TWO LEGACIES", "file": "thumb-A-two-legacies.jpg",
         "why": "The brief: bust and the remains of Persepolis side by side, two words; reads on a phone; complements (does not repeat) the title."},
        {"label": "B · THAT MAN", "file": "thumb-B-that-man.jpg",
         "why": "One element (the bust) and the guide's phrase from the cold open; strongest curiosity, slightly less self-explanatory."},
        {"label": "C · ISKANDAR", "file": "thumb-C-iskandar.jpg",
         "why": "A real Persian manuscript painting of Alexander enthroned at Persepolis: surprising for viewers who know only the Greek hero."},
    ],
    "thumb_recommended": "thumb-A-two-legacies.jpg",
    "pinned_question": ("Which Alexander did you learn about first: the Greek conqueror, the accursed destroyer, or Iskandar of the "
                        "Shahnameh? Tell us where you went to school, and what you were taught. 📜"),
    "plan_intro": ("One man, three memories: the conqueror and civiliser of Greek writers under Rome, the accursed destroyer of the "
                   "Zoroastrian priestly books, and Iskandar, the half-Persian king of Ferdowsi and Nizami; then the modern national "
                   "narratives, and a Babylonian tablet that saw him simply as the next king. Owner's brief: Greek views of Persia "
                   "ranged from admiration to contempt; Alexander presented himself as a legitimate Persian ruler after the conquest."),
    "slot_note": "Owner's choice (Fri 1 Jan 2027); checked against master: free.",
    "shorts": [
        {"beats": [2, 3], "seconds": 40, "hook_caption": "NOT 'THE GREAT'", "title": "What Persepolis guides call Alexander"},
        {"beats": [20, 22], "seconds": 58, "hook_caption": "A PERSIAN PRINCE?", "title": "How Persian poets made Alexander a Persian prince"},
        {"beats": [27, 29], "seconds": 52, "hook_caption": "WHAT THE CLAY SAYS", "title": "The Babylonian tablet that recorded Alexander"},
    ],
}

if __name__ == "__main__":
    EP["image_credit"] = K.write_licenses(VDIR, K.episode_entry(VDIR.name)["title"], ORIGINS, CLIP_NOTE)
    r = K.generate(VDIR, BT, VS, EP)
    print(f"beats={r['beats']} words={r['words']} est={r['length']}")
    print("chapters:", r["chapters"])
    for w in r["warnings"]:
        print("  !", w)
