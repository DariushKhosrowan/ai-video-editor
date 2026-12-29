# -*- coding: utf-8 -*-
"""The Vikings (Mazda Podcast · One Past, Two Memories, Ep 7): build ../video.yaml, ../script.md, ../prompter/,
../PLAN.md, ../RECORDING-CHECKLIST.md and ../img/LICENSES.md with the shared series kit. Title, slot, position and the series
name, subtitle and tagline come from playlists/one-past-two-memories.yaml.

    cd khordegir-studio/videos/vikings-two-memories-en && python3 process/gen_en.py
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
    "v-lindisfarne": "The nave of Lindisfarne Priory, Holy Island, Northumberland (photo 2025, M. Garlick). The standing ruins are of the later medieval priory (12th century onwards), not the monastery raided in 793.",
    "v-alcuin": "Alcuin (centre) presents his pupil Hrabanus Maurus to Archbishop Otgar of Mainz: dedication miniature from a 9th-century Fulda manuscript of Hrabanus's poems in praise of the Holy Cross. A Carolingian picture, not a portrait from life.",
    "v-chronicle": "A page from the first section of the Parker manuscript (MS A) of the Anglo-Saxon Chronicle, with the genealogical preface (late 9th century; Cambridge, Corpus Christi College MS 173). Not the 793 entry itself.",
    "v-penny": "St Eadmund memorial penny, silver, c. 895–910, struck in Viking-ruled East Anglia by the moneyer Ansinger; legend SC(E) EADMVND REX (Portable Antiquities Scheme record 930623, Salisbury Museum).",
    "v-gosforth": "The Gosforth Cross, St Mary's churchyard, Gosforth, Cumbria: a tall stone cross of the first half of the 10th century carrying Christian and Norse scenes (photo 2026, Dougsim).",
    "v-gokstad-dig": "The excavation of the Gokstad ship in its burial mound, Sandefjord, Norway, 1880 (photograph, Museum of Cultural History, University of Oslo). Only the ship and the trench are shown.",
    "v-gokstad": "The Gokstad ship (late 9th century) in the Viking Ship Museum, Bygdøy, Oslo (photo 2017, R. Mortel).",
    "v-oseberg-dig": "The excavation of the Oseberg ship, near Tønsberg, Norway, 1904: the excavators pose by the prow in the trench (historic photograph). Only the ship and the trench are shown.",
    "v-oseberg": "The Oseberg ship (built c. 820, buried 834) in the Viking Ship Museum, Oslo (photo 2010, Yair Haklai).",
    "v-oseberg-head": "The carved spiral prow of the Oseberg ship, Viking Ship Museum, Oslo (photo 2017, R. Mortel).",
    "v-tegner": "Esaias Tegnér (1782–1846), Swedish poet and bishop, author of Frithiof's Saga (lithograph portrait, probably 1838).",
    "v-flatey": "A page of the Flateyjarbók (Flatey Book), the late-14th-century Icelandic manuscript returned from Copenhagen in 1971: part of the Orkneyinga saga, from a reproduction published before 1887. Not the 1971 ceremony.",
    "v-valkyrie": "Costume design by Carl Emil Doepler for a Valkyrie (Waltraute) in Die Walküre, for the first Bayreuth Ring of 1876 (Archivio Storico Ricordi). A 19th-century stage design, not a Viking-age image.",
    "v-gjermundbu": "The Gjermundbu helmet, iron, second half of the 10th century, found in 1943 at Gjermundbu, Ringerike, Norway; Museum of Cultural History, Oslo (photo 2016, P. Ulleland). No horns.",
    "v-jorvik": "An animatronic tableau of fishermen in the reconstructed Viking-age street at the Jorvik Viking Centre, York (photo 2017). A modern reconstruction.",
    "v-timeride": "A ride car in the reconstructed Jórvík street at the Jorvik Viking Centre, York (photo 2022). A modern reconstruction.",
    "v-coppergate": "The Coppergate (York) Helmet, an 8th-century Anglo-Saxon helmet found in 1982 during the Jorvik excavations; Yorkshire Museum (photo 2017, York Museums Trust).",
    "v-christchurch": "Christ Church Cathedral, Dublin, from the south-east: an engraving by T. Medland after A. M. Bigari (late 18th or early 19th century). The cathedral was founded under the Norse king Sigtrygg Silkbeard; the building shown is the later medieval one.",
    "v-harp": "The Trinity College harp ('Brian Boru harp'), Long Room, Trinity College Dublin (photo 2017). It dates from the 14th–15th century, long after Brian Boru; the emblem of Ireland is modelled on it.",
    "v-uha-torches": "Guizers carrying torches in the Lerwick Up Helly Aa procession, Shetland, 30 January 2018 (photo, Griceylipper).",
    "v-uha-galley": "Up Helly Aa, Lerwick, Shetland: torchbearers form a circle round the Viking-style galley before it is burned (photo 27 January 2026, C. Cooijmans).",
}
NOTES = ("**Honest notes:** the raids are shown through the places, manuscripts, coins and artefacts of the period, never through "
         "battle pictures. The Gokstad and Oseberg finds were burials (with human remains): only the ships and the excavation "
         "trenches are shown. Rejected: Hugh Frazer's 1826 *Battle of Clontarf* (it shows the dying Brian and the fallen) and the "
         "Flateyjarbók page with the miniature of St Olaf's death. No freely licensed photograph of the Stiklestad monolith, of the "
         "1971 manuscript ceremony, of Wood Quay or of the 1893 *Viking* replica was used (Commons full-text search was "
         "rate-limited — 'cirrussearch-too-busy' — so categories were browsed instead); those beats use other real pictures and the "
         "narration does not claim to show them. `v-valkyrie` is an 1876 stage design; `v-jorvik` and `v-timeride` are modern "
         "reconstructions; `v-harp` is a 14th–15th-century harp named after Brian Boru; `v-lindisfarne` shows the later priory. "
         "No Nazi or Nasjonal Samling symbol is shown. No circles or callouts are used on any picture; no AI.")

SOURCES = [
    "Alcuin to King Æthelred, 793, tr. D. Whitelock (EHD I): https://danmarkshistorien.lex.dk/Alcuins_brev_til_%C3%86thelred,_konge_af_Northumbria,_793",
    "Anglo-Saxon Chronicle, tr. J. Ingram (1823): https://www.gutenberg.org/cache/epub/657/pg657.txt",
    "Annals of Ulster U841.4 (CELT): https://celt.ucc.ie/published/T100001A/text411.html",
    "A. Wawn, 'The Viking Revival', BBC History: https://www.bbc.co.uk/history/ancient/vikings/revival_01.shtml",
    "J. R. Kyllingstad, Measuring the Master Race (OBP, 2014), ch. 2: https://books.openedition.org/obp/2380",
    "Árni Magnússon Institute, history of the collection: https://arnastofnun.is/en/history-arni-magnusson-collection",
    "Government of Iceland, 'Einsdæmi í mannkynssögunni' (2020): http://www.stjornarradid.is/efst-a-baugi/eldri-frettir/stok-frett/2020-08-25-Einsdaemi-i-mannkynssogunni",
    "T. H. Sørensen, European Review 30 (2022), on Stiklestad: https://doi.org/10.1017/S1062798722000400",
    "JORVIK Viking Centre, 'JORVIK Story': https://www.jorvikvikingcentre.co.uk/about/jorvik-story/",
    "C. Downham, History Ireland 13.5 (2005), on Clontarf: https://historyireland.com/the-battle-of-clontarf-in-irish-history-and-legend",
    "S. Duffy, The Irish Times, 25 Jan 2014: https://www.irishtimes.com/culture/heritage/brian-boru-at-the-battle-of-clontarf-a-medieval-version-of-1916-1.1667155",
    "Wellcome Trust on Leslie et al., Nature 2015: https://wellcome.org/press-release/who-do-you-think-you-really-are-first-fine-scale-genetic-map-british-isles",
    "J. Kershaw & E. C. Røyrvik, Antiquity 90 (2016): https://www.cambridge.org/core/journals/antiquity/article/people-of-the-british-isles-project-and-viking-settlement-in-england/54E19CAFF9AC2BEB39EAEC826BEDBC63",
    "A. Margaryan et al., Nature 585 (2020): https://www.nature.com/articles/s41586-020-2688-8",
    "Up Helly Aa Committee (B. Smith), History: https://www.uphellyaa.org/about-up-helly-aa/history",
    "Wikipedia: Great Heathen Army, Danelaw, Edmund the Martyr, Gosforth Cross, Horned helmet, Gjermundbu helmet, Gokstad ship, Oseberg ship, Geatish Society, Esaias Tegnér, Vikings, Coppergate Helmet, Battle of Clontarf, Wood Quay (full list in FACT-AUDIT.md)",
]
TAGS = ["vikings", "viking history", "lindisfarne 793", "great heathen army", "danelaw", "alfred the great",
        "anglo-saxon chronicle", "viking age", "horned helmets myth", "oseberg ship", "gokstad ship", "jorvik",
        "up helly aa", "battle of clontarf", "viking dublin", "how history is remembered", "historical memory",
        "one past two memories", "history documentary", "history explained", "mazda podcast"]

EP = {
    "alt_titles": [
        "From Heathen Raiders to National Heroes: How the Vikings Were Remembered",
        "Why Do We Picture Vikings in Horned Helmets? The Memories Behind the Myth",
        "Monks, Poets and a Burning Ship: The Many Memories of the Vikings",
        "Lindisfarne to Lerwick: How Britain, Ireland and Scandinavia Remember the Vikings",
    ],
    "title_notes": ("Why the pick: it is the playlist's planned title; it opens on the episode's own two-word contradiction "
                    "('Raiders or Settlers?') and then names the subject, so its shape differs from Ep 6's 'Why do X and Y…' "
                    "question. It is 69 characters, so nothing is cut on mobile. Alt 1 names the arc the episode actually "
                    "follows (churchmen's heathens → nation-builders' heroes) and is the strongest A/B challenger; Alt 2 is the "
                    "search-friendly myth angle. The title says 'Britain and Scandinavia'; the episode also gives Ireland its own "
                    "chapter (Alt 4 names it)."),
    "hook": ("\"Never before has such terror appeared in Britain as we have now suffered from a pagan race.\" A Northumbrian "
             "scholar named Alcuin wrote those words in 793, after raiders from the sea attacked the monastery of Lindisfarne. "
             "Today, every January, in Lerwick in Shetland, hundreds of people carry torches through the streets behind a "
             "Viking longship, and then set it on fire, singing."),
    "hook_notes": ("Open loops: a scholar who blamed his own people's haircuts (paid at b12–b13); a stone still buried in a "
                   "Norwegian field (b29–b30); a festival younger than the railway (b39); 'the word Danelaw came later' (b7 → b38, "
                   "the DNA); who paid for coins in Edmund's name (b15 → b37); Ireland's third story (b9 → b33–b36). No greeting; "
                   "sign-on at the start of b2."),
    "summary": ("In 793, after the raid on Lindisfarne, the scholar Alcuin wrote that never before had such terror appeared in "
                "Britain. Today, in Lerwick in Shetland, hundreds of people carry torches behind a Viking longship every January "
                "and then burn it, singing. How did the same people become heathen raiders in one memory and founders, "
                "ancestors and heroes in another?\n\n"
                "We follow the evidence from Lindisfarne and the 'great heathen army' to Alfred, the Danelaw and Viking Dublin, then "
                "the memories: the Anglo-Saxon churchmen who wrote the record (Alcuin, the Chronicle, the cult of St Edmund); the "
                "19th-century Scandinavian poets, archaeologists and nation-builders (Tegnér's Frithiof, the Gokstad and Oseberg "
                "ships, Iceland's manuscripts coming home in 1971); the Victorians who adopted the Vikings as ancestors and the "
                "1876 Bayreuth costumes behind the horned helmet; the Nazi appropriation and the monolith buried at Stiklestad in "
                "1945; York's Jorvik; and what fits neither story: Clontarf and Wood Quay in Ireland, memorial coins for a king the "
                "army killed, a cross that mixes Christ and Norse myth, the DNA debate, and a festival that only took its Viking form "
                "in the 1880s."),
    "sources": SOURCES, "tags": TAGS, "political": True,
    "hashtags": ["#history", "#historydocumentary", "#vikings", "#vikinghistory", "#mazdapodcast"],
    "series_hook": "Every episode compares how different societies remember the same past.",
    "thumb_text": "NO HORNS",
    "thumb_concept": ("A (recommended): the Gjermundbu helmet, the best-preserved real Viking helmet, alone in the dark, 'NO HORNS'. "
                      "B: the Oseberg ship's spiral prow, 'SONS OF THE NORTH'. C: the Up Helly Aa galley burning in Lerwick, "
                      "'RAIDERS?'."),
    "thumb_options": [
        {"label": "A · NO HORNS", "file": "thumb-A-no-horns.jpg",
         "why": "One real object, the 10th-century Gjermundbu helmet, quietly contradicting the picture everyone carries; a curiosity gap the episode pays off (Doepler 1876) without repeating the title."},
        {"label": "B · SONS OF THE NORTH", "file": "thumb-B-sons-of-the-north.jpg",
         "why": "The Oseberg prow: architecture-like, premium, and the national-romantic memory's own icon."},
        {"label": "C · RAIDERS?", "file": "thumb-C-raiders.jpg",
         "why": "The cold open's modern half: the galley at Up Helly Aa among the torches; human and dramatic, no gore."},
    ],
    "thumb_recommended": "thumb-A-no-horns.jpg",
    "thumb_composition": "object",
    "authenticity": {
        "opening": "source-quote",
        "angle": ("The Vikings are remembered by whoever needed them: churchmen needed a punishment for sin, small northern "
                  "nations needed founders, a Victorian empire needed ancestors, a dictatorship needed a race and a modern city "
                  "needed visitors — while the evidence (ploughs, coins for a Christian saint, a cross that mixes Christ and "
                  "Norse myth) says raiders and settlers were often the same people."),
    },
    "pinned_question": ("When you first heard about the Vikings, at school, in a book, on TV or in a song, were they raiders, "
                        "explorers or ancestors? Tell us where you grew up. ⚓"),
    "plan_intro": ("One people, many memories: the Anglo-Saxon churchmen's heathens (Alcuin's letter of 793, the Chronicle's "
                   "omens and 'great heathen army', St Edmund); the 19th-century Scandinavian nation-builders' founders (the "
                   "Gothic League, Tegnér's Frithiof, Oehlenschläger, the Gokstad and Oseberg ships and 1905, Iceland's manuscripts "
                   "in 1971); how the memories were made (the Victorians' ancestors, Doepler's 1876 helmets, the Nazi and Nasjonal "
                   "Samling appropriation and the Stiklestad monolith buried in 1945, Jorvik in York); and what fits neither "
                   "(Viking Dublin, Clontarf and its rival readings, Wood Quay, the St Edmund memorial pennies, the Gosforth Cross, "
                   "the DNA debate, Up Helly Aa's 1880s galley, metal and television)."),
    "slot_note": "Series cadence after Ep 6 (Wed 13 Jan 2027): Fri 15 Jan 2027; set in the playlist YAML.",
    "shorts": [
        {"beats": [12, 13], "seconds": 40, "hook_caption": "BLAMED THE HAIRCUTS", "title": "In 793, a scholar blamed the Viking raids on haircuts"},
        {"beats": [26, 27], "seconds": 40, "hook_caption": "NO HORNS", "title": "Vikings never wore horned helmets. So who invented them?"},
        {"beats": [21, 22], "seconds": 35, "hook_caption": "IT IS TWO BOOKS", "title": "15,000 people waited at a harbour for two books"},
    ],
}

if __name__ == "__main__":
    EP["image_credit"] = K.write_licenses(VDIR, K.episode_entry(VDIR.name)["title"], ORIGINS, NOTES)
    r = K.generate(VDIR, BT, VS, EP)
    plan = VDIR / "PLAN.md"  # this episode numbers its claims C1…C21 (the kit's PLAN template says F-numbers)
    plan.write_text(plan.read_text(encoding="utf-8").replace("(F-numbers → FACT-AUDIT", "(C-numbers → FACT-AUDIT"), encoding="utf-8")
    print(f"beats={r['beats']} words={r['words']} est={r['length']}")
    print("chapters:", r["chapters"])
    for w in r["warnings"]:
        print("  !", w)
