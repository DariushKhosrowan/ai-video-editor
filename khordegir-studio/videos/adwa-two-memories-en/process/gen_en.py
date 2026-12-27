# -*- coding: utf-8 -*-
"""The Battle of Adwa (Mazda Podcast · One Past, Two Memories, Ep 6): build ../video.yaml, ../script.md, ../prompter/,
../PLAN.md, ../RECORDING-CHECKLIST.md and ../img/LICENSES.md with the shared series kit. Title, slot, position and the series
name, subtitle and tagline come from playlists/one-past-two-memories.yaml.

    cd khordegir-studio/videos/adwa-two-memories-en && python3 process/gen_en.py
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
    "a-cross": "The small Italian memorial cross at Adwa: 'AI CADUTI / ADUA / 1896 / NON DOBBIAMO DIMENTICARTI' (to the fallen, Adwa 1896, we must not forget you); photo 2007 (A. Davey, Flickr). The date the cross was set up is not given by the source.",
    "a-mountains": "The mountains around Adwa, Tigray, where the battle was fought (photo 2018, Sailko).",
    "a-cannon": "A cannon used by Menelik II's army at Adwa, displayed at the National Museum of Ethiopia, Addis Ababa (photo 2014, Ji-Elle).",
    "a-painting": "The Battle of Adwa in the Ethiopian painting tradition: St George above the battle, Menelik and Taytu on the left, Italian lines on the right; oil on canvas, 75 x 176 cm, Galerie Ferrero, Nice (later painting, not a contemporary record).",
    "a-painting-detail": "Detail of an Ethiopian painting of the Battle of Adwa: Ethiopian riflemen, cannon and banners (photo 2007, A. Davey). A later painting in the traditional style, not a contemporary record.",
    "a-petitjournal": "'Le Négus Ménélik à la bataille d'Adoua': cover of the French Le Petit Journal, 28 August 1898 (engraving, F. Méaulle) — a European press image, not an eyewitness picture.",
    "a-prisoners": "'En Abyssinie: mise en liberté des prisonniers italiens' — the release of Italian prisoners, Le Petit Journal, 29 November 1896 (F. Méaulle).",
    "a-menelik": "Emperor Menelik II on the throne in coronation dress (photograph, late 19th or early 20th century; author unknown).",
    "a-taytu": "'S. M. Taïtou, impératrice d'Éthiopie': Empress Taytu Betul on the cover of Le Petit Journal, 29 March 1896 (H. Meyer).",
    "a-crispi": "Francesco Crispi, Prime Minister of Italy (engraved portrait by G. Cavallotti, 1888).",
    "a-baratieri": "General Oreste Baratieri, commander of the Italian forces at Adwa (photograph, c. 1880).",
    "a-alula": "Ras Alula Engida, the Tigrayan general, 'shown in Arab costume' (photograph, 1887; scan from Bahru Zewde, A History of Modern Ethiopia).",
    "a-mengesha": "'Al campo di Borumieda (1899)': an Italian illustrated paper shows Ras Mengesha Yohannes submitting to Menelik with a stone on his neck, 1899 (Zanetti). An Italian press image of a later event, used only for Tigray's lords.",
    "a-mussolini": "The head of Mussolini, about 4.8 m high, carved into a boulder near Adwa by Italian soldiers in October 1935 (photograph, February 1936; author unknown).",
    "a-cavalry": "'Cavalleria indigena italiana verso Addis Abeba': colonial cavalry of the Italian army on the way to Addis Ababa, 1936 (Istituto Luce postcard series).",
    "a-obelisk-truck": "A section of the Aksum stele on a Gondrand truck during its transport to the coast, 1937 (historic photograph uploaded by Issala, 2020).",
    "a-obelisk-rome": "The Aksum stele in Piazza di Porta Capena, Rome, in front of the former Ministry of Italian Africa (FAO building), 1960s (photo, Bair175).",
    "a-obelisk-axum": "The Aksum stele back in the Northern Stelae Park at Aksum after its return and re-erection (photo 2016, O. Mustafin).",
    "a-garvey": "Marcus Garvey at his desk, 5 August 1924 (George Grantham Bain Collection, Library of Congress).",
    "a-unia": "UNIA parade in Harlem, 2 August 1920, at 135th Street and Lenox Avenue, during the convention that adopted the Universal Ethiopian Anthem (James Van Der Zee).",
    "a-celebration": "Adwa Victory Day in Hosanna, southern Ethiopia, 2 March 2025: fukera and qererto, the traditional boasting and war cry (photo, Samuel-girm).",
    "a-statue": "The equestrian statue of Menelik II, Menelik Square, Addis Ababa (sculptor Karl Haertel; photo 2007, VBzi).",
}
NOTES = ("**Honest notes:** the battle is shown through later Ethiopian paintings and 19th-century French press engravings, each "
         "described as what it is (none is an eyewitness picture of the battle). Combat illustrations that show the dead or "
         "wounded (e.g. the siege of Mekelle, the Graphic's 'last rally') were rejected, and no photograph of the 1937 massacre or "
         "of gas victims is used. No freely licensed photograph of the 2024 Adwa Victory Memorial, of the Treaty of Wuchale or of "
         "askari in 1896 without casualties was found (the Commons search was rate-limited; categories were browsed instead), and "
         "St George's Cathedral is named but not shown, so those beats use other real pictures and the narration does not claim "
         "to show them. `a-cavalry` shows colonial troops in 1936, not at Adwa. `a-mengesha` is an Italian "
         "press illustration of 1899. `a-obelisk-truck` is a historic photograph whose 2020 uploader licenses it CC BY-SA 4.0 "
         "(authorship unverified — see FACT-AUDIT owner notes). No circles or callouts are used on any picture; no AI.")

SOURCES = [
    "R. Pankhurst, The Ethiopians: A History (Blackwell, 1998), quoted in: Battle of Adwa (forces, casualties, aftermath, significance, present-day celebrations): https://en.wikipedia.org/wiki/Battle_of_Adwa",
    "Proclamation No. 1334/2024 to Determine Public Holidays (art. 4 and 10: 2 March, Adwa Victory Day; cannon at 6 a.m.): https://www.metaappz.com/References/ethiopian_laws/federal/pr_1334_2024/en/txt",
    "U. Chelati Dirar, 'Le diverse memorie di Adua', Africa (Rivista), 24 March 2024: https://www.africarivista.it/le-diverse-memorie-di-adua/227867",
    "S. Palma, 'Il colonialismo italiano tra riabilitazioni e rimozioni', ISPI, 16 Sept 2019: https://www.ispionline.it/it/pubblicazione/il-colonialismo-italiano-tra-riabilitazioni-e-rimozioni-23929",
    "Treaty of Wuchale (Article 17): https://en.wikipedia.org/wiki/Treaty_of_Wuchale ; Trattato di Uccialli: https://it.wikipedia.org/wiki/Trattato_di_Uccialli",
    "Treaty of Addis Ababa (26 October 1896): https://en.wikipedia.org/wiki/Treaty_of_Addis_Ababa",
    "Siege of Mekelle: https://en.wikipedia.org/wiki/Siege_of_Mekelle",
    "Francesco Crispi (telegram of 25 Feb 1896; fall): https://en.wikipedia.org/wiki/Francesco_Crispi",
    "Taytu Betul (Wuchale; Adwa; 'Queen Taitù' in Italy): https://en.wikipedia.org/wiki/Taytu_Betul",
    "Adwa Victory Day (celebrations; controversies): https://en.wikipedia.org/wiki/Adwa_Victory_Day",
    "Ethiopian News Agency, 'PM Abiy, President Sahlework Inaugurate Adwa Victory Memorial', 11 Feb 2024: https://www.ena.et/web/eng/w/eng_4001475",
    "St. George's Cathedral, Addis Ababa: https://en.wikipedia.org/wiki/St._George%27s_Cathedral,_Addis_Ababa",
    "Second Italo-Ethiopian War (Adwa taken 6 Oct 1935; mustard gas; 1996 acknowledgement): https://en.wikipedia.org/wiki/Second_Italo-Ethiopian_War",
    "A. Alpozzi, 'Adua 1935. Chi realizzò l'enorme effige del Duce?' (L'Illustrazione italiana, 16 Feb 1936), Italia Coloniale, 2020: https://italiacoloniale.com/2020/05/27/adua-1935-chi-scolpi-nella-roccia-lenorme-effige/",
    "Obelisk of Axum (1937 removal; 1947 agreement; 2005 return; 2008 re-erection): https://en.wikipedia.org/wiki/Obelisk_of_Axum",
    "Ethiopian movement (Ethiopianism; Psalm 68:31; Mokone, 1892): https://en.wikipedia.org/wiki/Ethiopian_movement",
    "UNIA, Declaration of Rights of the Negro Peoples of the World (1920), resolution 40 and the Universal Ethiopian Anthem: https://www.unia-acl.org/archive/declare.html",
    "Marcus Garvey (1935–36 criticism of Haile Selassie): https://en.wikipedia.org/wiki/Marcus_Garvey",
    "Rastafari: https://en.wikipedia.org/wiki/Rastafari",
    "Pan-African colours (Ghana, 1957): https://en.wikipedia.org/wiki/Pan-African_colours",
    "Italiani brava gente (and A. Del Boca, Italiani, brava gente?, Neri Pozza): https://en.wikipedia.org/wiki/Italiani_brava_gente",
    "S. Francolini, 'Writing the History of Colonialism in Postwar Italy', Global History Dialogues, 2023 (Del Boca, Montanelli, 1996): https://globalhistorydialogues.org/stories/writing-the-history-of-colonialism-in-postwar-italy",
    "Royal Corps of Eritrean Colonial Troops (askari at Adwa): https://en.wikipedia.org/wiki/Royal_Corps_of_Eritrean_Colonial_Troops",
    "Alula Engida (his role at Adwa; his contested legacy): https://en.wikipedia.org/wiki/Alula_Engida",
    "Mengesha Yohannes: https://en.wikipedia.org/wiki/Mengesha_Yohannes",
]
TAGS = ["battle of adwa", "adwa 1896", "adwa victory day", "menelik ii", "empress taytu", "treaty of wuchale",
        "first italo-ethiopian war", "italian colonialism", "pan-africanism", "obelisk of axum", "ethiopian history",
        "how history is remembered", "historical memory", "one past two memories", "history documentary",
        "history explained", "mazda podcast"]

EP = {
    "alt_titles": [
        "Adwa 1896: A Victory Celebrated, a Defeat Avenged, a Silence Kept",
        "Could or Must? The One Word That Led to the Battle of Adwa",
        "Why Did One Battle in Ethiopia Become a Symbol for All of Africa?",
        "A Cannon in Addis Ababa, a Cross at Adwa: The Memories of 1896",
    ],
    "title_notes": ("Why the pick: it is the playlist's planned title and the clearest search title (subject + contradiction), and "
                    "its question shape differs from Ep 5's 'name: subtitle' title. Alt 1 names the three memories the episode "
                    "actually follows (Ethiopian state, Fascist Italy, post-war Italy) without saying any nation 'remembers' one "
                    "thing — the strongest A/B challenger. The bible asks to vary the 'Why do X and Y' pattern across the season; "
                    "Ep 4 used it too, so the owner may prefer Alt 1 as the pick."),
    "hook": ("Every year on the second of March, at six in the morning, the government of Ethiopia fires a cannon. The law requires "
             "it. It marks a battle fought in 1896, near a town in the northern highlands called Adwa. In that town stands a small "
             "stone cross. Its Italian words read: to the fallen, Adwa, 1896. We must not forget you."),
    "hook_notes": ("Open loops: the cross that asks not to be forgotten (paid at b29–b32 and b42); a single word in a treaty "
                   "(b5–b6, b11); a stone that travelled to Rome and back (b24, b33); the people for whom Adwa was never a victory "
                   "(b34–b38, gathered at b40); 'it kept Eritrea' (b35); 'never only Ethiopia's' (b25–b28, b39). No greeting; "
                   "sign-on at the start of b2."),
    "summary": ("Every 2 March, Ethiopia's government fires a cannon at six in the morning to mark the Battle of Adwa. At Adwa itself, "
                "a small Italian cross reads: 'We must not forget you.' How did one battle of 1896 become a founding victory for a "
                "state, a symbol for a continent, a shame for a kingdom to avenge, and later a silence?\n\n"
                "We follow the evidence from the Treaty of Wuchale and the one word in its Article 17 to the battle itself, then the "
                "memories: the Ethiopian state's victory, with Menelik II, Empress Taytu, the holiday and the 2024 Adwa Victory "
                "Memorial; Italy's 'shame of Adua', Crispi's fall and Fascism's 'revenge' in 1935–36, the mustard gas and the stele "
                "taken from Aksum; the pan-African memory of Ethiopianism, Marcus Garvey's anthem, Rastafari and the colours on "
                "Africa's flags; Italy's post-war silence and the 1996 admission; and the people neither story holds comfortably: "
                "the Eritrean askari, Tigray and Ras Alula, and the peoples of the south. A note on numbers: armies and casualties "
                "are given as the ranges historians publish."),
    "sources": SOURCES, "tags": TAGS, "political": True,
    "hashtags": ["#history", "#historydocumentary", "#adwa", "#ethiopia", "#mazdapodcast"],
    "series_hook": "Every episode compares how different societies remember the same past.",
    "thumb_text": "VICTORY OR SHAME?",
    "thumb_concept": ("A (recommended): left, Emperor Menelik II on his throne; right, General Oreste Baratieri; 'VICTORY OR SHAME?'. "
                      "B: the Italian cross at Adwa, 'WE MUST NOT FORGET'. C: the Aksum stele back at Aksum, 'THE STONE CAME HOME'."),
    "thumb_options": [
        {"label": "A · VICTORY OR SHAME?", "file": "thumb-A-victory-or-shame.jpg",
         "why": "Two real portraits of the two commanders' sides — Menelik and Baratieri — face to face; the two words are the two memories, and they complement the title without repeating it."},
        {"label": "B · WE MUST NOT FORGET", "file": "thumb-B-we-must-not-forget.jpg",
         "why": "The cold open's own object: the Italian cross at Adwa; quiet, human, a real inscription (translated)."},
        {"label": "C · THE STONE CAME HOME", "file": "thumb-C-the-stone-came-home.jpg",
         "why": "The Aksum stele, taken to Rome in 1937 and returned in 2005 — architecture, calm and premium; a curiosity gap the episode pays off."},
    ],
    "thumb_recommended": "thumb-A-victory-or-shame.jpg",
    "thumb_composition": "portrait",
    "authenticity": {
        "opening": "contradiction",
        "angle": ("Adwa is one battle with at least four memories — a state's founding victory, a continent's proof, a kingdom's "
                  "shame that Fascism turned into a debt, and a republic's silence — and the episode asks what each one needed, "
                  "and who each one leaves out (the askari, Tigray, the south)."),
    },
    "pinned_question": ("Did you learn about the Battle of Adwa at school, and what were you told: a victory, a defeat, a symbol, "
                        "or nothing at all? Tell us where you grew up. 📜"),
    "plan_intro": ("One battle, many memories: the Ethiopian state's victory (Menelik II, Empress Taytu, Adwa Victory Day, the cannon "
                   "required by law, the 2024 Adwa Victory Memorial); the Treaty of Wuchale and its Article 17; Italy's 'shame of "
                   "Adua' in 1896 and the Fascist 'revenge' of 1935–36 (the Mussolini head at Adwa, mustard gas, the Aksum stele); "
                   "the pan-African memory (Ethiopianism, Garvey's anthem, Rastafari, Ghana's colours); Italy's post-war silence "
                   "(Italiani brava gente, Del Boca, Montanelli, the 1996 admission, the 2005 return); and what fits neither: the "
                   "Eritrean askari, Tigray and Ras Alula's three memories, and the peoples of the south."),
    "slot_note": "Series cadence after Ep 5 (Sun 10 Jan 2027): Wed 13 Jan 2027; set in the playlist YAML.",
    "shorts": [
        {"beats": [1, 2], "seconds": 45, "hook_caption": "A CANNON AND A CROSS", "title": "Why Ethiopia fires a cannon every 2 March"},
        {"beats": [5, 6], "seconds": 40, "hook_caption": "COULD OR MUST?", "title": "The one word in a treaty that led to a war"},
        {"beats": [24, 33], "seconds": 35, "hook_caption": "THE STONE CAME HOME", "title": "The 1,600-year-old stone that went to Rome and came back"},
    ],
}

if __name__ == "__main__":
    EP["image_credit"] = K.write_licenses(VDIR, K.episode_entry(VDIR.name)["title"], ORIGINS, NOTES)
    r = K.generate(VDIR, BT, VS, EP)
    plan = VDIR / "PLAN.md"  # this episode numbers its claims C1…C25 (the kit's PLAN template says F-numbers)
    plan.write_text(plan.read_text(encoding="utf-8").replace("(F-numbers → FACT-AUDIT", "(C-numbers → FACT-AUDIT"), encoding="utf-8")
    print(f"beats={r['beats']} words={r['words']} est={r['length']}")
    print("chapters:", r["chapters"])
    for w in r["warnings"]:
        print("  !", w)
