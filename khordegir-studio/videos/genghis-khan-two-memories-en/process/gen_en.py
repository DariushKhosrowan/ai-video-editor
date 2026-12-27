# -*- coding: utf-8 -*-
"""Genghis Khan (Mazda Podcast · One Past, Two Memories, Ep 8): build ../video.yaml, ../script.md, ../prompter/,
../PLAN.md, ../RECORDING-CHECKLIST.md and ../img/LICENSES.md with the shared series kit. Title, slot, position and the series
name, subtitle and tagline come from playlists/one-past-two-memories.yaml.

    cd khordegir-studio/videos/genghis-khan-two-memories-en && python3 process/gen_en.py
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
    "g-portrait": "Portrait of Genghis Khan (Taizu) from the album of Yuan emperors' portraits, ink and colour on silk, 14th century; National Palace Museum, Taipei. A Yuan court portrait made after his death, not from life.",
    "g-kublai": "Portrait of Kublai Khan (Shizu) from the same Yuan album, attributed to Araniko, c. 1294; National Palace Museum, Taipei.",
    "g-enthroned": "Temüjin proclaimed Chinggis Khan in 1206: a painting from a Jami' al-tawarikh manuscript copied in Herat, c. 1430 (attributed on Commons to Sayf al-Vâhidî). A Timurid-era picture, two centuries after the event.",
    "g-secret": "A page of the 1908 Chinese re-edition (Ye Dehui) of the Secret History of the Mongols: the Mongolian text transcribed in Chinese characters, with a Chinese gloss in smaller characters; the episode of Yesügei taking Hö'elün. Not a 13th-century manuscript.",
    "g-birthplace": "Memorial stone with an ovoo at Delüün Boldog, Dadal, Khentii — one of several places named as Temüjin's birthplace (photo 2007, Chinneeb). Its date is not given by the source; it is not claimed to be the 1962 monument.",
    "g-statue": "The 40-metre stainless-steel Genghis Khan Equestrian Statue at Tsonjin Boldog, opened 2008 (photo 2018, Martin Vorel, CC0).",
    "g-steppe": "The steppe beside the statue complex at Tsonjin Boldog under a summer storm (photo 2017, Jasmine Halki; cropped from a panorama that includes the statue).",
    "g-palace": "The seated bronze Genghis Khan of the colonnade monument in front of the Government Palace, Sükhbaatar Square, Ulaanbaatar, completed 2006 (photo 2023, Bernard Gagnon, CC0).",
    "g-airport": "Chinggis Khaan International Airport (opened 2021), Khöshig Valley, south of Ulaanbaatar (photo 2023, Chinneeb).",
    "g-museum-ub": "The Chinggis Khaan National Museum, Ulaanbaatar (photo 2023). Shown as a modern place named after him; no claim about the museum is narrated.",
    "g-mausoleum": "The Mausoleum of Genghis Khan, Ejin Horo Banner, Ordos, Inner Mongolia, China — built 1954–56, restored in the 1980s and 2005–06 (photo 2021). A cenotaph: no body lies there.",
    "g-mausoleum-hall": "The main halls of the Ejin Horo mausoleum and the approach (photo 2024, Liuxingy).",
    "g-hohhot": "The Inner Mongolia Museum, Hohhot, China (photo 2017, BabelStone) — the museum that was to co-organise the Nantes exhibition.",
    "g-paiza": "Safe-conduct pass (paiza) with an inscription in 'Phags-pa script, iron inlaid with silver, Yuan dynasty, late 13th century; The Metropolitan Museum of Art (Open Access, CC0).",
    "g-juvayni": "Frontispiece of the Tarikh-i Jahangushay, 1290 (BnF, Supplément persan 205): a seated writer identified by its inscription as the author, 'Ala al-Din 'Ata Malik Juvayni. A 13th-century picture, not a portrait from life.",
    "g-bukhara": "Chingiz Khan in the pulpit of the mosque at Bukhara, addressing the people assembled there: a miniature from a collection of epic poems copied in 1397–98 (British Library, Or. 2780). Shows the sermon only.",
    "g-merchants": "Genghis Khan receiving Persian merchants: a painting of 1423 (BnF, Supplément persan 1443, f. 76v).",
    "g-merv": "The ruins of Sultan Kala, ancient Merv (Turkmenistan), with the 12th-century Mausoleum of Sultan Sanjar, which outlasted the city's sack in 1221 (photo 2018, John Pavelka).",
    "g-rashid-book": "A presentation scene from a copy of Rashid al-Din's Jami' al-tawarikh made in Herat, 1420–30 (BnF, Supplément persan 1113, f. 6). Not a portrait of Rashid al-Din.",
    "g-quriltay": "The quriltay of Mongol princes before the Russian campaign of 1236: a late-14th-century painting from a Jami' al-tawarikh manuscript (black-and-white reproduction). No battle is shown.",
    "g-karamzin": "Nikolay Karamzin (1766–1826), historian of the Russian state: oil portrait by Vasily Tropinin, 1818; State Tretyakov Gallery, Moscow.",
    "g-nantes": "The Château des ducs de Bretagne, home of the Nantes History Museum, under snow (photo January 2026, Caugris).",
}
NOTES = ("**Honest notes:** the conquests are shown through manuscripts, a sermon, a ruined city and a mausoleum that survived, "
         "never through battle or massacre pictures; no picture of the dead or wounded is used. Rejected: the Jami' al-tawarikh "
         "miniatures of sieges and executions (including the cauldron scene), the 16th-century Russian chronicle miniature of the "
         "Ugra stand-off (it shows the armies in combat) and Mongolian banknote scans (not used; a banknote's design is not ours to "
         "show). No freely licensed photograph of the 1962 stamps, of the 1962 birthplace monument or of the Nantes exhibition was "
         "used (Commons full-text search is rate-limited, so categories were browsed); those beats use other real pictures and the "
         "narration does not claim to show them. `g-portrait` and `g-kublai` are Yuan court portraits; `g-enthroned`, `g-bukhara`, "
         "`g-merchants`, `g-rashid-book` and `g-quriltay` are 14th–15th-century Persian paintings, made long after the events; "
         "`g-secret` is a 1908 printed edition; `g-birthplace` is a modern memorial stone. `g-statue-face` (Genghis Khan Statue "
         "Detail.JPG) was dropped because the kit does not apply its EXIF rotation. No circles or callouts are used on any picture; "
         "no AI.")

SOURCES = [
    "The Secret History of the Mongols, tr. I. de Rachewiltz (shorter version, ed. J. C. Street, 2015): https://cedar.wwu.edu/cedarbooks/4",
    "Juvayni, The History of the World-Conqueror, tr. J. A. Boyle (1958), vol. I: https://archive.org/details/historyoftheworl011691mbp",
    "D. O. Morgan, 'Čengīz Khan', Encyclopaedia Iranica: https://www.iranicaonline.org/articles/cengiz-khan",
    "R. Y. Eng, 'Chinggis Khan on Film', Asia-Pacific Journal: Japan Focus 16.22 (2018): https://apjjf.org/2018/22/eng",
    "A. Wang, Studies in Ethnicity and Nationalism 16.3 (2016): https://doi.org/10.1111/sena.12207",
    "Mao Zedong, 'Snow' (1936): https://www.marxists.org/reference/archive/mao/selected-works/poems/poems18.htm",
    "AFP, 'French museum halts Genghis Khan show after Chinese pressure', 13 Oct 2020: https://www.france24.com/en/20201013-french-museum-halts-genghis-khan-show-after-chinese-pressure",
    "The Guardian, 3 Nov 2023: https://www.theguardian.com/world/2023/nov/03/blockbuster-show-on-genghis-khan-opens-in-france-after-row-with-china",
    "Al Jazeera, 'Genghis Khan to get respect', 5 Oct 2006: https://www.aljazeera.com/news/2006/10/5/genghis-khan-to-get-respect",
    "G. Baker, 'China's adoption of Genghis Khan infuriates Mongolians', SMH/Telegraph, 3 Jan 2007: https://www.smh.com.au/world/chinas-adoption-of-genghis-khan-infuriates-mongolians-20070103-gdp5vl.html",
    "T. Zerjal et al., AJHG 72 (2003): https://doi.org/10.1086/367774 ; L.-H. Wei et al., EJHG 26 (2018): https://doi.org/10.1038/s41431-017-0012-3",
    "eguur.mn on the State Great Khural resolution of 6 Nov 2026 (Mongolian): https://eguur.mn/701791/",
    "Wikipedia: Genghis Khan, The Secret History of the Mongols, Daramyn Tömör-Ochir, Mausoleum of Genghis Khan, Yuan dynasty, History of Yuan, Sükhbaatar Square, Genghis Khan Equestrian Statue, Ata-Malik Juvayni, Jami' al-tawarikh, Mongol invasion of Kievan Rus', 2020 Inner Mongolia protests, Jack Weatherford (full list in FACT-AUDIT.md)",
]
TAGS = ["genghis khan", "chinggis khaan", "mongol empire", "mongolia", "inner mongolia", "yuan dynasty", "kublai khan",
        "secret history of the mongols", "juvayni", "rashid al-din", "tatar yoke", "mongol conquests", "chinese history",
        "mongolian history", "how history is remembered", "historical memory", "one past two memories",
        "history documentary", "history explained", "mazda podcast"]

EP = {
    "alt_titles": [
        "Founding Father or Emperor Taizu? The Two Memories of Genghis Khan",
        "Why Was Genghis Khan's 800th Birthday Cancelled in 1962?",
        "The Punishment of God: How Iran, Russia and the West Remember Genghis Khan",
        "Mongolia's Founder, China's Emperor, Persia's Catastrophe: Who Was Genghis Khan?",
    ],
    "title_notes": ("Why the pick: it is the playlist's planned title and the clearest search title (subject + the two named "
                    "memories), 63 characters, so nothing is cut on mobile. Its 'Why do X and Y…' shape differs from Ep 7's "
                    "'Raiders or Settlers? How…'. Alt 1 is the A/B challenger (the two names the episode turns on); Alt 2 is the "
                    "curiosity title built on the cold open; Alt 3 names the third and fourth memories (Iran, Russia, the West)."),
    "hook": ("In 1962, Mongolia printed postage stamps for the eight-hundredth birthday of Genghis Khan. By September, the party "
             "secretary who had organised them was out of the leadership, accused of trying to inflame nationalist passions. "
             "That same year, across the border, a mausoleum built by the Chinese state held an especially large ceremony for the "
             "same man."),
    "hook_notes": ("Open loops: the party secretary and the birthday (paid at b13–b14); the ceremony across the border (b22); "
                   "a book that survived only in Chinese characters (b31–b32); a grave no one has found (b7 → b32, b40); a museum in "
                   "France that halted a show over three words (b35–b36); 'Juvayni was no victim' (b25–b26); 'the empire that had kept Russia under its "
                   "yoke' (b13 → b29, b33). No greeting; sign-on at the start of b2."),
    "summary": ("In 1962, Mongolia printed stamps for Genghis Khan's 800th birthday, and the party secretary who organised the "
                "celebrations lost his post for 'inflaming nationalist passions'. That same year, a mausoleum built by the Chinese "
                "state in Inner Mongolia held a large ceremony for the same man. How can one conqueror be a founding father, a "
                "Chinese emperor and a punishment from God?\n\n"
                "We follow the evidence from Temüjin's childhood and the conquests to Kublai's Yuan dynasty, then the memories: the "
                "Mongols' own Secret History, the Buddhist cult, Soviet-era suppression and the revival after 1990 (the square, the "
                "airport, the vodka, the 40-metre statue); the Chinese memory of 'Taizu' (the History of Yuan, Mao's poem, 1939, the "
                "Ejin Horo mausoleum, the Cultural Revolution, today's official view); the Persian chroniclers Juvayni and Rashid "
                "al-Din, Russia's 'Tatar yoke' and the Western swing from barbarian to globaliser; and what fits neither: a Mongol "
                "epic saved by Chinese scribes, a cenotaph, the DNA claim, and a museum in Nantes asked to remove three words."),
    "sources": SOURCES, "tags": TAGS, "political": True,
    "hashtags": ["#history", "#historydocumentary", "#genghiskhan", "#mongolia", "#mazdapodcast"],
    "series_hook": "Every episode compares how different societies remember the same past.",
    "thumb_text": "WHOSE HERO?",
    "thumb_concept": ("A (recommended): the 40-metre steel horseman at Tsonjin Boldog against a vast sky, full bleed, 'WHOSE HERO?'. "
                      "B: the Ejin Horo mausoleum in Inner Mongolia, 'EMPEROR TAIZU'. C: the 1290 frontispiece of Juvayni at his "
                      "writing, 'PUNISHMENT OF GOD'."),
    "thumb_options": [
        {"label": "A · WHOSE HERO?", "file": "thumb-A-whose-hero.jpg",
         "why": "A landscape cover (Ep 6 was a portrait split, Ep 7 a single object): the statue small against the sky, the question the episode answers, without repeating the title."},
        {"label": "B · EMPEROR TAIZU", "file": "thumb-B-emperor-taizu.jpg",
         "why": "Architecture: the Chinese state's mausoleum, with the Chinese temple name most viewers have never heard — a curiosity gap."},
        {"label": "C · PUNISHMENT OF GOD", "file": "thumb-C-punishment-of-god.jpg",
         "why": "A 1290 Persian manuscript page: the conquered's memory; quiet, premium, a real quotation (Juvayni) paid off in chapter V."},
    ],
    "thumb_recommended": "thumb-A-whose-hero.jpg",
    "thumb_composition": "landscape",
    "authenticity": {
        "opening": "startling-fact",
        "angle": ("Every society that met Genghis Khan kept the version it needed: a Mongolia between two giants needed a founder "
                  "it had once been forbidden to celebrate, a Chinese state needed a dynasty and a bridge to its Mongol citizens, "
                  "Persian and Russian writers needed to explain a catastrophe — while the evidence (a Mongol epic saved by Chinese "
                  "scribes, a chronicler in Mongol service, an empty coffin) belongs to none of them alone."),
    },
    "pinned_question": ("In the history you learned at school, who was Genghis Khan: a founder, an emperor, a conqueror or a "
                        "catastrophe? Tell us where you went to school. 🐎"),
    "plan_intro": ("One conqueror, many memories: the Mongolian memory (the Secret History's wolf and doe, the Buddhist cult and the "
                   "Eight White Yurts, Soviet-era condemnation and the 1962 affair, the post-1990 revival — Chinggis Khan Avenue, the "
                   "Sükhbaatar Square monument, the airport, banknotes, vodka, the Tsonjin Boldog statue, the 2026 resolution); the "
                   "Chinese memory (Taizu and the History of Yuan, the legitimacy debate, Mao's 1936 poem, 1939 at Yan'an, the Ejin "
                   "Horo mausoleum and 1962, the Cultural Revolution, today's official view); the conquered and the West (Juvayni, "
                   "Rashid al-Din, Merv's numbers, the 'Tatar yoke', Weatherford); and what fits neither (the Ming transcription, the "
                   "cenotaph, Batu and Długosz, the DNA claim, Nantes 2020–2023)."),
    "slot_note": "Series cadence after Ep 7 (Fri 15 Jan 2027): Sun 17 Jan 2027; set in the playlist YAML.",
    "shorts": [
        {"beats": [13, 14], "seconds": 40, "hook_caption": "A BANNED BIRTHDAY", "title": "In 1962, a party chief lost his job over Genghis Khan's birthday"},
        {"beats": [31, 32], "seconds": 40, "hook_caption": "SAVED BY CHINESE SCRIBES", "title": "Mongolia's national epic survived only in Chinese characters"},
        {"beats": [35, 36], "seconds": 40, "hook_caption": "THREE WORDS", "title": "Why a French museum cancelled its Genghis Khan show over three words"},
    ],
}

if __name__ == "__main__":
    EP["image_credit"] = K.write_licenses(VDIR, K.episode_entry(VDIR.name)["title"], ORIGINS, NOTES)
    r = K.generate(VDIR, BT, VS, EP)
    plan = VDIR / "PLAN.md"  # this episode numbers its claims C1…C24 (the kit's PLAN template says F-numbers)
    plan.write_text(plan.read_text(encoding="utf-8").replace("(F-numbers → FACT-AUDIT", "(C-numbers → FACT-AUDIT"), encoding="utf-8")
    print(f"beats={r['beats']} words={r['words']} est={r['length']}")
    print("chapters:", r["chapters"])
    for w in r["warnings"]:
        print("  !", w)
