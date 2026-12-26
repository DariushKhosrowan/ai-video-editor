# -*- coding: utf-8 -*-
"""World War II (Mazda Podcast · One Past, Two Memories, Ep 3): build ../video.yaml, ../script.md, ../prompter/, ../PLAN.md,
../RECORDING-CHECKLIST.md and ../img/LICENSES.md with the shared series kit. Title, slot, position and the series name,
subtitle and tagline come from playlists/one-past-two-memories.yaml.

    cd khordegir-studio/videos/ww2-two-memories-en && python3 process/gen_en.py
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
    "w-keitel": "Field Marshal Wilhelm Keitel signs the German surrender terms in Berlin, 8 May 1945 (US Army photograph, restored), public domain.",
    "w-instrument": "The German Instrument of Surrender, 8 May 1945, page 1 (US National Archives), public domain.",
    "w-westerplatte": "The Westerplatte Monument, Gdańsk, where the German attack on Poland began on 1 September 1939 (photo).",
    "w-marco-polo": "The Marco Polo (Lugou) Bridge near Beijing, site of the July 1937 incident (photo).",
    "w-missouri": "Mamoru Shigemitsu signs the Japanese surrender aboard USS Missouri, 2 September 1945 (US Navy), public domain.",
    "w-motherland": "The Motherland Calls, Mamayev Kurgan memorial complex, Volgograd (photo, 2019).",
    "w-immortal": "The Immortal Regiment march in Moscow, 9 May 2019 (Moscow city government photo, CC BY 4.0).",
    "w-pact": "Molotov signs the German-Soviet non-aggression pact, Moscow, 23 August 1939; Ribbentrop and Stalin behind him (public domain).",
    "w-normandy": "The Normandy American Cemetery, Colleville-sur-Mer (photo).",
    "w-churchill": "Winston Churchill, photograph by Yousuf Karsh, 1941, public domain.",
    "w-pieta": "Käthe Kollwitz, 'Mother with her Dead Son' (enlarged copy), in the Neue Wache, Berlin, the German central memorial to the victims of war and tyranny (photo).",
    "w-weizsacker": "Richard von Weizsäcker, Federal President of Germany 1984–1994 (Bundesarchiv photo).",
    "w-genbaku": "The Hiroshima Peace Memorial (Genbaku Dome), 2024 (photo).",
    "w-yasukuni": "The haiden (worship hall) of Yasukuni Shrine, Tokyo (photo).",
    "w-nanjing": "The Memorial Hall of the Victims in Nanjing Massacre by Japanese Invaders, Nanjing (photo).",
    "w-katyn": "The Katyn war memorial cemetery, Russia (photo).",
    "w-enola": "The Enola Gay at the Smithsonian's Steven F. Udvar-Hazy Center (photo).",
    "w-india-burma": "Indian troops in Burma, 1944 (Army Film & Photographic Unit), public domain.",
}
NOTES = ("**Honest notes:** no photograph of the dead, of atrocity victims or of the Holocaust camps is used; atrocities are "
         "shown through their memorials. The Kollwitz sculpture in the Neue Wache is an enlarged 1993 copy of her 1937–39 work. "
         "No circles or callouts are used on any picture.")

SOURCES = [
    "R. von Weizsäcker, speech in the Bundestag, 8 May 1985 (official English translation): https://www.bundespraesident.de/SharedDocs/Downloads/DE/Reden/2015/02/150202-RvW-Rede-8-Mai-1985-englisch.pdf?__blob=publicationFile",
    "IFOP, 'La nation qui a le plus contribué à la défaite de l'Allemagne' (1945, 1994, 2004, 2014, 2015, 2024 series): https://www.ifop.com/wp-content/uploads/2024/06/120531_23-resultats.pdf",
    "IFOP for Metronews, May 2015: https://www.ifop.com/article/la-nation-qui-a-le-plus-contribue-a-la-defaite-de-lallemagne",
    "Victory in Europe Day (surrender in force 23:01 CET on 8 May = 00:01 on 9 May Moscow time): https://en.wikipedia.org/wiki/Victory_in_Europe_Day",
    "Invasion of Poland (1 Sept 1939; Britain and France declare war 3 Sept): https://en.wikipedia.org/wiki/Invasion_of_Poland",
    "Soviet invasion of Poland (17 Sept 1939): https://en.wikipedia.org/wiki/Soviet_invasion_of_Poland",
    "Second Sino-Japanese War (names; the 'Fourteen Years' War' view since 2017): https://en.wikipedia.org/wiki/Second_Sino-Japanese_War",
    "World War II casualties (60-75 million): https://en.wikipedia.org/wiki/World_War_II_casualties",
    "Great Patriotic War (term; 22 June 1941 - 9 May 1945): https://en.wikipedia.org/wiki/Great_Patriotic_War_(term)",
    "World War II casualties of the Soviet Union (about 27 million; 20 million official in the Soviet era): https://en.wikipedia.org/wiki/World_War_II_casualties_of_the_Soviet_Union",
    "Siege of Leningrad (872 days): https://en.wikipedia.org/wiki/Siege_of_Leningrad",
    "Immortal Regiment (Tomsk 2012; criticism): https://en.wikipedia.org/wiki/Immortal_Regiment",
    "Molotov-Ribbentrop Pact (secret protocol; Soviet denial until December 1989): https://en.wikipedia.org/wiki/Molotov%E2%80%93Ribbentrop_Pact",
    "T. Brokaw, The Greatest Generation (1998): https://en.wikipedia.org/wiki/The_Greatest_Generation",
    "S. Terkel, \"The Good War\": An Oral History of World War II (1984): https://en.wikipedia.org/wiki/The_Good_War",
    "W. Churchill, 'This was their finest hour', House of Commons, 18 June 1940: https://en.wikipedia.org/wiki/This_was_their_finest_hour",
    "A. Calder, The Myth of the Blitz (1991): https://en.wikipedia.org/wiki/Angus_Calder",
    "Hiroshima Peace Memorial (UNESCO 1996; Chinese and US reservations): https://en.wikipedia.org/wiki/Hiroshima_Peace_Memorial",
    "Yasukuni Shrine (1978 enshrinement; protests since 1985): https://en.wikipedia.org/wiki/Yasukuni_Shrine",
    "Nanjing Massacre (death-toll estimates): https://en.wikipedia.org/wiki/Nanjing_Massacre",
    "Memorial Hall of the Victims in Nanjing Massacre (opened 1985): https://en.wikipedia.org/wiki/Nanjing_Massacre_Memorial_Hall",
    "Ukraine, Day of Remembrance and Victory over Nazism (8 May, from 2023): https://en.wikipedia.org/wiki/Day_of_Remembrance_and_Victory_over_Nazism_in_World_War_II_1939%E2%80%931945",
    "Katyn massacre (1940; Soviet admission 1990): https://en.wikipedia.org/wiki/Katyn_massacre",
    "Vel' d'Hiv' Roundup (16-17 July 1942; Chirac 1995): https://en.wikipedia.org/wiki/Vel_d%27Hiv_Roundup",
    "Enola Gay (the cancelled 1995 Smithsonian exhibit): https://en.wikipedia.org/wiki/Enola_Gay",
    "Saburo Ienaga (textbook lawsuits 1965-1997): https://en.wikipedia.org/wiki/Saburo_Ienaga",
    "Murayama Statement (15 August 1995): https://en.wikipedia.org/wiki/Murayama_Statement",
    "British Indian Army (2.5 million in the Second World War): https://en.wikipedia.org/wiki/British_Indian_Army",
]
TAGS = ["world war 2", "ww2", "second world war", "victory day", "9 may", "ve day", "great patriotic war", "hiroshima",
        "nanjing", "weizsacker 1985", "how history is remembered", "historical memory", "one past two memories",
        "history documentary", "history explained", "mazda podcast"]

EP = {
    "alt_titles": [
        "8 May or 9 May? How One War Became Many Different Memories",
        "1931, 1939 or 1941? When Did World War II Really Begin, and Who Decides?",
        "The Good War, the Patriotic War, the War of Resistance: One War, Many Memories",
        "Why Russia, America, Germany, Japan and China Remember World War II Differently",
    ],
    "title_notes": ("Why the pick: it is the playlist's planned title, broad enough to hold five national memories and the "
                    "promise of a 'why'. Alt 1 (the two last days) is the strongest A/B challenger: concrete and surprising."),
    "hook": ("In London and Paris, the Second World War in Europe ended on the eighth of May, 1945. In Moscow, it ended on the ninth. "
             "Same surrender, same signatures, a different day. And that is only the last day."),
    "hook_notes": ("Open loops: 8 May or 9 May (paid at beat 4, at Weizsäcker 21–23, at Ukraine 29 and the closing image 38); four "
                   "beginnings (beats 5, 12–13, 28); what each story leaves out (beats 30–34). No greeting."),
    "summary": ("The Second World War ended in Europe on 8 May 1945, unless you were in Moscow, where it was already 9 May. "
                "It began in 1939, or 1941, or 1937, or 1931, depending on whose history you read. Why does almost every country "
                "that fought it remember a different war?\n\n"
                "We follow the evidence from the first invasions to the surrenders, then the Soviet and Russian memory of the "
                "Great Patriotic War, the American and British memory of the Good War and the finest hour, and the harder memories "
                "of the countries that lost: Weizsäcker's 'day of liberation', Hiroshima's dome, Yasukuni, Nanjing. Then what every "
                "memory leaves out: the 1939 pact, Katyn, the Vel d'Hiv roundup, the Enola Gay exhibit, the Indian Army. "
                "A note on numbers: casualty figures are given as the ranges historians use."),
    "sources": SOURCES, "tags": TAGS, "political": True,
    "hashtags": ["#history", "#historydocumentary", "#ww2", "#secondworldwar", "#mazdapodcast"],
    "series_hook": "Every episode compares how different societies remember the same past.",
    "thumb_text": "8 MAY · 9 MAY",
    "thumb_concept": ("B (recommended): the authentic photograph of Keitel signing the surrender in Berlin, with the two dates "
                      "'8 MAY / 9 MAY' (the cold open in one glance). A: left, the Westerplatte monument (1939); right, the Motherland "
                      "Calls at Volgograd (1941–45); 'WHEN DID IT START?'. C: the Genbaku Dome, 'WHOSE MEMORY?'."),
    "thumb_options": [
        {"label": "A · WHEN DID IT START?", "file": "thumb-A-when-did-it-start.jpg",
         "why": "Two real memorials that date the same war differently; the statue is small at phone size, so it is the A/B challenger."},
        {"label": "B · 8 MAY · 9 MAY", "file": "thumb-B-8-may-9-may.jpg",
         "why": "One authentic photograph of the surrender and the two dates: the cold open in one glance; reads best at phone size."},
        {"label": "C · WHOSE MEMORY?", "file": "thumb-C-whose-memory.jpg",
         "why": "The most recognisable ruin of the war, calm and restrained; strong for search."},
    ],
    "thumb_recommended": "thumb-B-8-may-9-may.jpg",
    "pinned_question": ("On what date does your country remember the end of the Second World War, and what was the war called at your "
                        "school? Tell us where you studied. 📜"),
    "plan_intro": ("One war, many memories: the Soviet and Russian Great Patriotic War (1941–45, the Immortal Regiment) and the "
                   "1939 pact it leaves out; the American and British Good War (Brokaw, Terkel, Churchill, Calder) and the IFOP poll "
                   "that turned upside down; Germany's 'day of liberation' (Weizsäcker 1985); Japan's Hiroshima, Yasukuni, Ienaga and "
                   "Murayama; China's Nanjing and its fourteen-year war; Ukraine's move to 8 May; then Katyn, Vel d'Hiv, the Enola Gay "
                   "exhibit and the Indian Army, which fit no single memory."),
    "slot_note": "Owner's choice (Wed 6 Jan 2027); matches the playlist slot; Mon 4 Jan is taken by A Day in the Ancient World.",
    "shorts": [
        {"beats": [1, 4], "seconds": 40, "hook_caption": "8 MAY OR 9 MAY?", "title": "Why WW2 ended on two different days"},
        {"beats": [19, 20], "seconds": 40, "hook_caption": "57% → 23%", "title": "The French poll that turned upside down"},
        {"beats": [24, 25], "seconds": 45, "hook_caption": "ONE RUIN, THREE READINGS", "title": "Why China and the US hesitated over Hiroshima's dome"},
    ],
}

if __name__ == "__main__":
    EP["image_credit"] = K.write_licenses(VDIR, K.episode_entry(VDIR.name)["title"], ORIGINS, NOTES)
    r = K.generate(VDIR, BT, VS, EP)
    plan = VDIR / "PLAN.md"  # this episode numbers its claims W1…W23 (the kit's PLAN template says F-numbers)
    plan.write_text(plan.read_text(encoding="utf-8").replace("(F-numbers → FACT-AUDIT", "(W-numbers → FACT-AUDIT"), encoding="utf-8")
    print(f"beats={r['beats']} words={r['words']} est={r['length']}")
    print("chapters:", r["chapters"])
    for w in r["warnings"]:
        print("  !", w)
