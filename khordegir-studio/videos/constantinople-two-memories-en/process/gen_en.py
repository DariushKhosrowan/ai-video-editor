# -*- coding: utf-8 -*-
"""Constantinople 1453 (Mazda Podcast · One Past, Two Memories, Ep 4): build ../video.yaml, ../script.md, ../prompter/,
../PLAN.md, ../RECORDING-CHECKLIST.md and ../img/LICENSES.md with the shared series kit. Title, slot, position and the series
name, subtitle and tagline come from playlists/one-past-two-memories.yaml.

    cd khordegir-studio/videos/constantinople-two-memories-en && python3 process/gen_en.py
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
    "c-walls": "The Theodosian land walls of Constantinople, Istanbul (photo, 1991).",
    "c-walls2": "The Theodosian land walls, Istanbul (photo).",
    "c-tavernier": "Jean Le Tavernier, miniature of the siege of Constantinople (after 1455), a French imagining, public domain.",
    "c-mehmed": "Gentile Bellini (attributed), portrait of Mehmed II, 1480, National Gallery, London, public domain.",
    "c-mehmed-rose": "Portrait of Mehmed II with a rose, Ottoman album painting, c. 1478–81 (Topkapı Palace Library), public domain.",
    "c-constantine": "Constantine XI Palaiologos, miniature from a 15th-century manuscript, public domain.",
    "c-constantine-statue": "A modern statue of Constantine XI Palaiologos (photo).",
    "c-zonaro": "Fausto Zonaro, 'Mehmed II enters Constantinople' (c. 1903), an Ottoman court painter's imagining, public domain.",
    "c-theophilos": "Theophilos Hatzimihail, 'Constantine Palaiologos' (1929), Greek folk painting of the last stand, public domain.",
    "c-sophia": "Hagia Sophia, Istanbul (photo, 2013).",
    "c-sophia2": "Hagia Sophia, Istanbul (photo, 2013).",
    "c-sophia-dome": "The interior of Hagia Sophia beneath the dome (photo).",
    "c-sophia-mosque": "Hagia Sophia interior with its Ottoman roundels (photo).",
    "c-mystras": "Mystras, Laconia, the modern village below the Byzantine town, with the statue of Constantine XI (photo, 2019).",
}
NOTES = ("**Honest notes:** there is no picture of the siege made by an eyewitness. The French miniature (after 1455), Zonaro's "
         "painting (c. 1903) and Theophilos's folk painting (1929) are later imaginings and are shown as such, each from a "
         "different memory. No picture of the dead is used. No circles or callouts are used on any picture.")

SOURCES = [
    "N. Danforth, 'A Contested Conquest: The Many Meanings of 1453 in Turkish Political Rhetoric', ELIAMEP Policy Paper (2022): https://www.eliamep.gr/en/mia-amfilegomeni-alosi-to-1453-stin-tourkiki-politiki-ritoriki-nicholas-danforth/",
    "A. Çınar, 'National History as a Contested Site: The Conquest of Istanbul and Islamist Negotiations of the Nation', Comparative Studies in Society and History 43 (2001): https://repository.bilkent.edu.tr/server/api/core/bitstreams/a4becb6b-83a3-4014-b0e5-c498d743cff7/content",
    "Fall of Constantinople (siege 6 April - 29 May 1453; strengths; ships overland; final assault; legends; Tuesday): https://en.wikipedia.org/wiki/Fall_of_Constantinople",
    "Constantine XI Palaiologos (death; Critobulus; laments; the Palaiologeia at Mystras): https://en.wikipedia.org/wiki/Constantine_XI_Palaiologos",
    "Mehmed II (born 1432; the hadith in Musnad Ahmad; Abu Ayyub): https://en.wikipedia.org/wiki/Mehmed_II",
    "Ottoman claim to Roman succession (Kayser-i Rum; George of Trebizond): https://en.wikipedia.org/wiki/Ottoman_claim_to_Roman_succession",
    "Michael Critobulus: https://en.wikipedia.org/wiki/Michael_Critobulus",
    "Loukas Notaras (the 'turban and mitre' line attributed by Doukas): https://en.wikipedia.org/wiki/Loukas_Notaras",
    "Gennadius Scholarius (Patriarch from 6 January 1454): https://en.wikipedia.org/wiki/Gennadius_Scholarius",
    "Megali Idea (Kolettis, 1844): https://en.wikipedia.org/wiki/Megali_Idea",
    "Hagia Sophia (mosque 1453; museum 1934/35; mosque again 2020; reactions): https://en.wikipedia.org/wiki/Hagia_Sophia",
    "Byzantine Empire (the name; 'Romans'): https://en.wikipedia.org/wiki/Byzantine_Empire",
    "Ulubatlı Hasan: https://en.wikipedia.org/wiki/Ulubatl%C4%B1_Hasan",
    "Panorama 1453 History Museum (opened 2009): https://en.wikipedia.org/wiki/Panorama_1453_History_Museum",
    "Ankara (capital from 13 October 1923): https://en.wikipedia.org/wiki/Ankara",
    "Greek Independence Day (25 March): https://en.wikipedia.org/wiki/Greek_Independence_Day",
]
TAGS = ["fall of constantinople", "1453", "constantinople", "istanbul", "mehmed the conqueror", "constantine xi",
        "hagia sophia", "byzantine empire", "ottoman empire", "greece and turkey", "how history is remembered",
        "historical memory", "one past two memories", "history documentary", "history explained", "mazda podcast"]

EP = {
    "alt_titles": [
        "Conquest or Fall? How Greece and Turkey Remember 29 May 1453",
        "Fetih or Halosis: The Two Memories of Constantinople",
        "The Emperor Nobody Saw Die: Why 1453 Has Two Memories",
        "One Building, Three Lives: Hagia Sophia and the Memory of 1453",
    ],
    "title_notes": ("Why the pick: it is the playlist's planned title and names both memories; Alt 1 (conquest or fall?) is the "
                    "strongest A/B challenger, and echoes Ep 2's naming question without repeating its wording."),
    "hook": ("Every year on the twenty-ninth of May, Istanbul celebrates. Bands in Ottoman dress march along the old land walls, and "
             "actors re-enact the moment the city was taken. On the same day, in a ruined Byzantine town in southern Greece, a "
             "memorial service is held for the last emperor."),
    "hook_notes": ("Open loops: conquest or fall (paid at beats 11–12, 16 and the closing image 37); Tuesday (beats 8, 18); the "
                   "emperor nobody saw die (beats 9, 17); what each memory leaves out (beats 28–33, 36). No greeting."),
    "summary": ("On 29 May, Istanbul celebrates the Fetih, the conquest; in Greece, the same morning in 1453 is the Halosis, the fall, "
                "and Tuesday is still an unlucky day. How did one event become a triumph in one memory and a lament in the other?\n\n"
                "We follow the evidence from the fifty-three-day siege, the ships dragged overland and the emperor nobody saw die, "
                "to the Ottoman memory of the Conqueror and 'Caesar of Rome', the Greek laments and legends and the Great Idea, and "
                "the modern politics of the anniversary and of Hagia Sophia, from 1934 to 2020. Then what fits neither memory: "
                "Christian soldiers on both sides, a Greek historian who wrote for Mehmed, the Church that carried on, and a people "
                "who called themselves Romans. A note on numbers: army sizes are given as the ranges historians use."),
    "sources": SOURCES, "tags": TAGS, "political": True,
    "hashtags": ["#history", "#historydocumentary", "#constantinople", "#1453", "#mazdapodcast"],
    "series_hook": "Every episode compares how different societies remember the same past.",
    "thumb_text": "CONQUEST OR FALL?",
    "thumb_concept": ("A (recommended): left, Bellini's portrait of Mehmed II; right, the 15th-century miniature of Constantine XI; "
                      "'CONQUEST OR FALL?'. B: Hagia Sophia, 'THREE LIVES'. C: Theophilos's folk painting of the last stand, '29 MAY'."),
    "thumb_options": [
        {"label": "A · CONQUEST OR FALL?", "file": "thumb-A-conquest-or-fall.jpg",
         "why": "The two rulers, both authentic 15th-century portraits, face to face; the two words of the episode; complements the title."},
        {"label": "B · THREE LIVES", "file": "thumb-B-three-lives.jpg",
         "why": "The building where the memories collide; instantly recognisable; calm and premium."},
        {"label": "C · 29 MAY", "file": "thumb-C-29-may.jpg",
         "why": "A vivid real Greek folk painting and one date; strong colour; the A/B challenger."},
    ],
    "thumb_recommended": "thumb-A-conquest-or-fall.jpg",
    "pinned_question": ("In your school, was 1453 taught as a conquest or as a fall? Tell us where you studied, and what you learned "
                        "about it. 📜"),
    "plan_intro": ("One morning, two words: the Ottoman and Turkish memory of the Fetih (Fatih, the prophecy, Kayser-i Rum, Ulubatlı "
                   "Hasan, the Republic's distance and the anniversary's return) and the Greek memory of the Halosis (laments, the "
                   "Marble Emperor, the Great Idea, Mystras); Hagia Sophia from 1453 to 2020; and what fits neither: Christian troops "
                   "on both sides, the Union quarrel, Critobulus, Gennadios, the Romans, and the 1955 pogrom."),
    "slot_note": "Owner's choice (Fri 8 Jan 2027); matches the playlist slot.",
    "shorts": [
        {"beats": [1, 2], "seconds": 40, "hook_caption": "CONQUEST OR FALL?", "title": "Why 29 May 1453 has two names"},
        {"beats": [16, 17], "seconds": 40, "hook_caption": "THE MARBLE EMPEROR", "title": "The legend of the emperor turned to marble"},
        {"beats": [21, 22], "seconds": 45, "hook_caption": "ONE BUILDING, THREE LIVES", "title": "Church, mosque, museum, mosque: Hagia Sophia"},
    ],
}

if __name__ == "__main__":
    EP["image_credit"] = K.write_licenses(VDIR, K.episode_entry(VDIR.name)["title"], ORIGINS, NOTES)
    r = K.generate(VDIR, BT, VS, EP)
    plan = VDIR / "PLAN.md"  # this episode numbers its claims C1…C20 (the kit's PLAN template says F-numbers)
    plan.write_text(plan.read_text(encoding="utf-8").replace("(F-numbers → FACT-AUDIT", "(C-numbers → FACT-AUDIT"), encoding="utf-8")
    print(f"beats={r['beats']} words={r['words']} est={r['length']}")
    print("chapters:", r["chapters"])
    for w in r["warnings"]:
        print("  !", w)
