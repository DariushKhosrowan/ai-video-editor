# -*- coding: utf-8 -*-
"""The Vietnam War (Mazda Podcast · One Past, Two Memories, Ep 5): build ../video.yaml, ../script.md, ../prompter/,
../PLAN.md, ../RECORDING-CHECKLIST.md and ../img/LICENSES.md with the shared series kit. Title, slot, position and the series
name, subtitle and tagline come from playlists/one-past-two-memories.yaml.

    cd khordegir-studio/videos/vietnam-war-two-memories-en && python3 process/gen_en.py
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
    "v-wall": "The Vietnam Veterans Memorial (Maya Lin, 1982), Washington, D.C., with the Washington Monument beyond (photo, 2009).",
    "v-wall2": "The two walls of the Vietnam Veterans Memorial meeting at the apex, in snow (public-domain photo, Victoria Stauffenberg).",
    "v-rubbings": "Visitors take pencil rubbings of names at the Vietnam Veterans Memorial (U.S. Navy photo, 16 June 2003).",
    "v-dedication": "A joint-services colour guard at the dedication of the Vietnam Veterans Memorial, 13 November 1982 (DoD photo).",
    "v-name-1982": "Visitors photograph a name on the Wall the day before its dedication, 12 November 1982 (DoD photo).",
    "v-tracing": "A Marine traces his uncle's name at the Wall, 29 March 2025 (U.S. Army photo).",
    "v-hueys": "U.S. Army UH-1D helicopters lift troops of the 2nd Battalion, 14th Infantry, 16 May 1966 (U.S. Army photo).",
    "v-ranchhand": "A UH-1D helicopter sprays a defoliation agent on farmland in the Mekong Delta, 26 July 1969 (U.S. Army photo).",
    "v-arvn": "A South Vietnamese (ARVN) soldier at a position on the My Chanh River, north of Huế, 2 May 1972 (U.S. Army photo, NARA).",
    "v-protest": "Protesters at the March on the Pentagon, Arlington, Virginia, 21 October 1967 (Frank Wolfe, White House photographer).",
    "v-trail": "A stretch of the Ho Chi Minh Trail in mountain country, c. 1960s; a captured photograph, public domain per Commons.",
    "v-overboard": "Crew of USS Blue Ridge push a South Vietnamese air force UH-1 overboard during the evacuation of Saigon, 28 April 1975 (U.S. Navy photo).",
    "v-boats1975": "Boatloads of Vietnamese refugees approach the U.S. fleet, 30 April 1975 (U.S. Navy photo).",
    "v-boatpeople": "Thirty-five Vietnamese refugees await rescue from their fishing boat by USS Blue Ridge, South China Sea, 15 May 1984 (U.S. Navy photo).",
    "v-palace": "Independence Palace (Reunification Palace), Ho Chi Minh City, where the tanks entered on 30 April 1975 (photo, 2019).",
    "v-mausoleum": "The Ho Chi Minh Mausoleum, Ba Đình Square, Hanoi (photo, 2012).",
    "v-truongson": "Trường Sơn National Martyrs' Cemetery, Quảng Trị province (photo, 2010).",
    "v-museum": "The War Remnants Museum, Ho Chi Minh City, with aircraft on display (photo, 2013).",
    "v-longtieng": "Landing view of the Long Tieng airfield (Lima Site 20A), Laos, c. 1970 (U.S. Air Force photo).",
    "v-plain": "The Plain of Jars, Xiangkhouang province, Laos (photo, 2014).",
    "v-laos-memorial": "A ceremony for Hmong and Lao veterans at the Laos Memorial tree and plaque, Arlington National Cemetery, 15 May 2015 (ANC photo).",
}
NOTES = ("**Honest notes:** wartime pictures are U.S. government record photographs (public domain), each described as what it "
         "shows; none shows the dead or the wounded. No picture of the Westminster memorial or of the Bình An cemetery was found "
         "under a free licence, so those beats use other real pictures (a South Vietnamese soldier in 1972; refugees at sea) and "
         "the narration does not claim to show them. The Vietnam Veterans Memorial and the Laos Memorial are photographed as public "
         "places; the photographs are PD/CC0 (see the owner note in FACT-AUDIT.md on the Wall's design). `v-trail` is a captured "
         "photograph whose author is unknown; Commons marks it public domain. No circles or callouts are used on any picture; no AI.")

SOURCES = [
    "V. T. Nguyen, Nothing Ever Dies: Vietnam and the Memory of War (Harvard University Press, 2016): https://www.hup.harvard.edu/books/9780674979840",
    "Vietnam War (names; course of the war; casualties; aftermath, re-education camps): https://en.wikipedia.org/wiki/Vietnam_War",
    "Vietnam War casualties (1995 demographic study; Vietnamese government 1995 estimate): https://en.wikipedia.org/wiki/Vietnam_War_casualties",
    "Reunification Day (official name; 2025 parade): https://en.wikipedia.org/wiki/Reunification_Day",
    "Black April (diaspora commemoration; Westminster half-staff week): https://en.wikipedia.org/wiki/Black_April",
    "Fall of Saigon (30 April 1975; Operation Frequent Wind): https://en.wikipedia.org/wiki/Fall_of_Saigon",
    "Vietnam Veterans Memorial (Maya Lin; names; controversy; Three Servicemen; Women's Memorial; visitors): https://en.wikipedia.org/wiki/Vietnam_Veterans_Memorial",
    "Maya Lin (aged 21; 1,422 entries): https://en.wikipedia.org/wiki/Maya_Lin",
    "Opposition to United States involvement in the Vietnam War (Pentagon 1967; veterans' medals 1971): https://en.wikipedia.org/wiki/Opposition_to_United_States_involvement_in_the_Vietnam_War",
    "Kent State shootings: https://en.wikipedia.org/wiki/Kent_State_shootings",
    "My Lai massacre: https://en.wikipedia.org/wiki/My_Lai_massacre",
    "Vietnam syndrome (Reagan; Bush 1991): https://en.wikipedia.org/wiki/Vietnam_syndrome",
    "War Remnants Museum (names 1975, 1990, 1995): https://en.wikipedia.org/wiki/War_Remnants_Museum",
    "Trường Sơn Cemetery: https://en.wikipedia.org/wiki/Tr%C6%B0%E1%BB%9Dng_S%C6%A1n_Cemetery",
    "The Sorrow of War (Bảo Ninh): https://en.wikipedia.org/wiki/The_Sorrow_of_War",
    "United States–Vietnam relations (1994 embargo; 1995; McCain and Kerry; 2016; 2023): https://en.wikipedia.org/wiki/United_States%E2%80%93Vietnam_relations",
    "Army of the Republic of Vietnam: https://en.wikipedia.org/wiki/Army_of_the_Republic_of_Vietnam",
    "Re-education camp (Vietnam): https://en.wikipedia.org/wiki/Re-education_camp_(Vietnam)",
    "Bình An Cemetery (former ARVN military cemetery): https://en.wikipedia.org/wiki/B%C3%ACnh_An_Cemetery",
    "Vietnamese boat people: https://en.wikipedia.org/wiki/Vietnamese_boat_people",
    "Flag of South Vietnam: https://en.wikipedia.org/wiki/Flag_of_South_Vietnam",
    "D. Reyes, 'Vietnam War Memorial Stirs Memories', Los Angeles Times, 28 April 2003: https://www.latimes.com/archives/la-xpm-2003-apr-28-me-statue28-story.html",
    "Laotian Civil War (the Secret War; bombing of Laos; remains found 1994–2012): https://en.wikipedia.org/wiki/Laotian_Civil_War",
    "Long Tieng: https://en.wikipedia.org/wiki/Long_Tieng",
    "Hmong Americans (1975 exodus; 1997 acknowledgement; Laos Memorial): https://en.wikipedia.org/wiki/Hmong_Americans",
    "Laos Memorial (Arlington, May 1997): https://en.wikipedia.org/wiki/Laos_Memorial",
    "Huế massacre: https://en.wikipedia.org/wiki/Hu%E1%BA%BF_massacre",
    "Agent Orange: https://en.wikipedia.org/wiki/Agent_Orange",
]
TAGS = ["vietnam war", "american war", "fall of saigon", "30 april 1975", "black april", "reunification day",
        "vietnam veterans memorial", "boat people", "hmong", "secret war laos", "how history is remembered",
        "historical memory", "one past two memories", "history documentary", "history explained", "mazda podcast"]

EP = {
    "alt_titles": [
        "Why Do America and Vietnam Remember the Vietnam War So Differently?",
        "The Vietnam War or the American War? One Conflict, Many Memories",
        "30 April 1975: Reunification Day or Black April?",
        "A Black Wall, a Palace Gate, a Boat: The Memories of the Vietnam War",
    ],
    "title_notes": ("Why the pick: three words that name the three main memories (the Vietnamese state's victory, American loss and "
                    "doubt, the South's exile) without saying any nation 'remembers' one thing; it breaks the series' 'Why do X and Y' "
                    "pattern. Alt 1 is the playlist's original planned title and the safest search title — the strongest A/B challenger."),
    "hook": ("Every year on the thirtieth of April, Ho Chi Minh City celebrates. Flags fill the streets of the city that was once "
             "Saigon, and in anniversary years soldiers parade through them. On the same day, in a park in Westminster, California, "
             "a yellow flag with three red stripes flies at half-staff. For the families gathered there, this is Black April."),
    "hook_notes": ("Open loops: victory, defeat, exile (paid at b11–b19 and b29–b32, gathered at b37); whose names each memory "
                   "leaves off (b12, b20, b28–b29, b35, b39); the yellow flag at half-staff (b31–b32); even the name (b18, b38). "
                   "No greeting."),
    "summary": ("On 30 April, Ho Chi Minh City celebrates the Liberation of the South and National Reunification; in Little Saigon, "
                "California, the same day is Black April, and a South Vietnamese flag flies at half-staff. In English it is the "
                "Vietnam War; in Vietnam's official histories, the Resistance War against America. How did one war become a victory, "
                "a defeat and an exile?\n\n"
                "We follow the evidence from the division of 1954 to the fall of Saigon, then the memories: American veterans and the "
                "Wall, the antiwar movement and My Lai, the Vietnamese state's martyrs, museum and missing, and a novel that was "
                "restricted for years; how both governments turned old enemies into partners; and the people neither official story "
                "holds: South Vietnamese soldiers, re-education camps and the boat people, the Hmong of Laos and the secret war, and the "
                "massacres each memory names or leaves aside. A note on numbers: deaths are given as the ranges historians and "
                "governments publish."),
    "sources": SOURCES, "tags": TAGS, "political": True,
    "hashtags": ["#history", "#historydocumentary", "#vietnamwar", "#blackapril", "#mazdapodcast"],
    "series_hook": "Every episode compares how different societies remember the same past.",
    "thumb_text": "WHOSE WAR?",
    "thumb_concept": ("A (recommended): left, the black granite of the Vietnam Veterans Memorial; right, the Ho Chi Minh "
                      "Mausoleum in Hanoi; 'WHOSE WAR?'. B: refugees on a fishing boat at sea, 1984, 'BLACK APRIL'. "
                      "C: the Wall in reflection, 'WHO IS MISSING?'."),
    "thumb_options": [
        {"label": "A · WHOSE WAR?", "file": "thumb-A-whose-war.jpg",
         "why": "Two monuments of two official memories — the Wall in Washington and Ho Chi Minh's mausoleum in Hanoi — face to face; complements the title without repeating it. (Independence Palace was tried first and dropped: a flag flies on its roof.)"},
        {"label": "B · BLACK APRIL", "file": "thumb-B-black-april.jpg",
         "why": "A real 1984 photograph of boat people; human and immediate; names the memory most viewers have never heard of."},
        {"label": "C · WHO IS MISSING?", "file": "thumb-C-who-is-missing.jpg",
         "why": "The Wall alone, calm and premium; the question points to the names no wall carries."},
    ],
    "thumb_recommended": "thumb-A-whose-war.jpg",
    "pinned_question": ("Where you grew up, was it called the Vietnam War, the American War, or something else, and what did your "
                        "family or your school tell you about it? 📜"),
    "plan_intro": ("One war, many memories: American veterans and the Wall, the antiwar movement and My Lai, presidents arguing over "
                   "a 'noble cause' and a 'syndrome'; the Vietnamese state's Resistance War against America, its martyrs, missing "
                   "and museum; Bảo Ninh's restricted novel; reconciliation between the governments; and what fits neither: South "
                   "Vietnamese soldiers and graves, re-education camps, the boat people and Black April, the Hmong and the secret war in "
                   "Laos, and the massacres each memory names or leaves aside."),
    "slot_note": "Owner's choice (Sun 10 Jan 2027); matches the playlist slot.",
    "shorts": [
        {"beats": [1, 2], "seconds": 40, "hook_caption": "ONE DAY, TWO CALENDARS", "title": "Why 30 April 1975 is a holiday and a day of mourning"},
        {"beats": [11, 12], "seconds": 45, "hook_caption": "THE BLACK WALL", "title": "The memorial they called a black gash of shame"},
        {"beats": [33, 35], "seconds": 45, "hook_caption": "THE SECRET WAR", "title": "The war in Laos the US denied for twenty years"},
    ],
}

if __name__ == "__main__":
    EP["image_credit"] = K.write_licenses(VDIR, K.episode_entry(VDIR.name)["title"], ORIGINS, NOTES)
    r = K.generate(VDIR, BT, VS, EP)
    plan = VDIR / "PLAN.md"  # this episode numbers its claims C1…C19 (the kit's PLAN template says F-numbers)
    plan.write_text(plan.read_text(encoding="utf-8").replace("(F-numbers → FACT-AUDIT", "(C-numbers → FACT-AUDIT"), encoding="utf-8")
    print(f"beats={r['beats']} words={r['words']} est={r['length']}")
    print("chapters:", r["chapters"])
    for w in r["warnings"]:
        print("  !", w)
