# Victory, Defeat, Exile: Why the Vietnam War Has So Many Memories — Mazda Podcast publish plan

**One Past, Two Memories · Episode 5** — A Mazda Podcast history series. *The past happened once. Its meaning did not.*
Series bible: `playlists/one-past-two-memories.md` · format: documentary series type (PRINCIPLES.md → "Series: One Past, Two Memories").

One war, many memories: American veterans and the Wall, the antiwar movement and My Lai, presidents arguing over a 'noble cause' and a 'syndrome'; the Vietnamese state's Resistance War against America, its martyrs, missing and museum; Bảo Ninh's restricted novel; reconciliation between the governments; and what fits neither: South Vietnamese soldiers and graves, re-education camps, the boat people and Black April, the Hmong and the secret war in Laos, and the massacres each memory names or leaves aside.

Status: script fact-checked (`FACT-AUDIT.md`), 41 beats / 1868 words, est. **13:19** at ~145 wpm incl. pauses; `video.yaml` lint 0 errors; prompter; real pictures only (`img/LICENSES.md`); 3 JPG thumbnails. **Next: record the narration** (`RECORDING-CHECKLIST.md`), re-time the chapters from the take, publish.

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (C-numbers → FACT-AUDIT; open loops and their payoffs in the docstring) |
| `process/visuals.py` · `process/images.py` | The camera (2–3 shots per beat) · the Commons pictures |
| `process/gen_en.py` | Titles, summary, sources, tags → `video.yaml`, `script.md`, `prompter/`, this PLAN (series name from the playlist YAML) |
| `FACT-AUDIT.md` · `img/LICENSES.md` | Every claim → source · every picture → author, licence, origin |
| `thumbnails/` · `thumbnail.jpg` | 3 JPG covers + preview strip · the recommended one |

## 1. Hook

> Every year on the thirtieth of April, Ho Chi Minh City celebrates. Flags fill the streets of the city that was once Saigon, and in anniversary years soldiers parade through them. On the same day, in a park in Westminster, California, a yellow flag with three red stripes flies at half-staff. For the families gathered there, this is Black April.

Open loops: victory, defeat, exile (paid at b11–b19 and b29–b32, gathered at b37); whose names each memory leaves off (b12, b20, b28–b29, b35, b39); the yellow flag at half-staff (b31–b32); even the name (b18, b38). No greeting.

## 2. Title

**Pick: Victory, Defeat, Exile: Why the Vietnam War Has So Many Memories** (64 chars).

Alternatives (all in `youtube.alternate_titles`):
1. Why Do America and Vietnam Remember the Vietnam War So Differently? (67 chars)
2. The Vietnam War or the American War? One Conflict, Many Memories (64 chars)
3. 30 April 1975: Reunification Day or Black April? (48 chars)
4. A Black Wall, a Palace Gate, a Boat: The Memories of the Vietnam War (68 chars)

Why the pick: three words that name the three main memories (the Vietnamese state's victory, American loss and doubt, the South's exile) without saying any nation 'remembers' one thing; it breaks the series' 'Why do X and Y' pattern. Alt 1 is the playlist's original planned title and the safest search title — the strongest A/B challenger.

## 3. Thumbnails (1280×720 JPG, 0–4 words, text never repeats the title)

- **A · WHOSE WAR?** `thumbnails/thumb-A-whose-war.jpg` ← **RECOMMENDED** (= `thumbnail.jpg`): Two monuments of two official memories — the Wall in Washington and Ho Chi Minh's mausoleum in Hanoi — face to face; complements the title without repeating it. (Independence Palace was tried first and dropped: a flag flies on its roof.)
- **B · BLACK APRIL** `thumbnails/thumb-B-black-april.jpg`: A real 1984 photograph of boat people; human and immediate; names the memory most viewers have never heard of.
- **C · WHO IS MISSING?** `thumbnails/thumb-C-who-is-missing.jpg`: The Wall alone, calm and premium; the question points to the names no wall carries.

## 4. Description

```
On 30 April, Ho Chi Minh City celebrates the Liberation of the South and National Reunification; in Little Saigon, California, the same day is Black April, and a South Vietnamese flag flies at half-staff. In English it is the Vietnam War; in Vietnam's official histories, the Resistance War against America. How did one war become a victory, a defeat and an exile?

We follow the evidence from the division of 1954 to the fall of Saigon, then the memories: American veterans and the Wall, the antiwar movement and My Lai, the Vietnamese state's martyrs, museum and missing, and a novel that was restricted for years; how both governments turned old enemies into partners; and the people neither official story holds: South Vietnamese soldiers, re-education camps and the boat people, the Hmong of Laos and the secret war, and the massacres each memory names or leaves aside. A note on numbers: deaths are given as the ranges historians and governments publish.

Chapters
0:00 One day, two calendars
1:11 Twenty years
2:56 The Wall
5:30 The Resistance War against America
7:32 Old enemies, new partners
8:27 What fits neither story
11:50 The war fought twice

Sources
- V. T. Nguyen, Nothing Ever Dies: Vietnam and the Memory of War (Harvard University Press, 2016): https://www.hup.harvard.edu/books/9780674979840
- Vietnam War (names; course of the war; casualties; aftermath, re-education camps): https://en.wikipedia.org/wiki/Vietnam_War
- Vietnam War casualties (1995 demographic study; Vietnamese government 1995 estimate): https://en.wikipedia.org/wiki/Vietnam_War_casualties
- Reunification Day (official name; 2025 parade): https://en.wikipedia.org/wiki/Reunification_Day
- Black April (diaspora commemoration; Westminster half-staff week): https://en.wikipedia.org/wiki/Black_April
- Fall of Saigon (30 April 1975; Operation Frequent Wind): https://en.wikipedia.org/wiki/Fall_of_Saigon
- Vietnam Veterans Memorial (Maya Lin; names; controversy; Three Servicemen; Women's Memorial; visitors): https://en.wikipedia.org/wiki/Vietnam_Veterans_Memorial
- Maya Lin (aged 21; 1,422 entries): https://en.wikipedia.org/wiki/Maya_Lin
- Opposition to United States involvement in the Vietnam War (Pentagon 1967; veterans' medals 1971): https://en.wikipedia.org/wiki/Opposition_to_United_States_involvement_in_the_Vietnam_War
- Kent State shootings: https://en.wikipedia.org/wiki/Kent_State_shootings
- My Lai massacre: https://en.wikipedia.org/wiki/My_Lai_massacre
- Vietnam syndrome (Reagan; Bush 1991): https://en.wikipedia.org/wiki/Vietnam_syndrome
- War Remnants Museum (names 1975, 1990, 1995): https://en.wikipedia.org/wiki/War_Remnants_Museum
- Trường Sơn Cemetery: https://en.wikipedia.org/wiki/Tr%C6%B0%E1%BB%9Dng_S%C6%A1n_Cemetery
- The Sorrow of War (Bảo Ninh): https://en.wikipedia.org/wiki/The_Sorrow_of_War
- United States–Vietnam relations (1994 embargo; 1995; McCain and Kerry; 2016; 2023): https://en.wikipedia.org/wiki/United_States%E2%80%93Vietnam_relations
- Army of the Republic of Vietnam: https://en.wikipedia.org/wiki/Army_of_the_Republic_of_Vietnam
- Re-education camp (Vietnam): https://en.wikipedia.org/wiki/Re-education_camp_(Vietnam)
- Bình An Cemetery (former ARVN military cemetery): https://en.wikipedia.org/wiki/B%C3%ACnh_An_Cemetery
- Vietnamese boat people: https://en.wikipedia.org/wiki/Vietnamese_boat_people
- Flag of South Vietnam: https://en.wikipedia.org/wiki/Flag_of_South_Vietnam
- D. Reyes, 'Vietnam War Memorial Stirs Memories', Los Angeles Times, 28 April 2003: https://www.latimes.com/archives/la-xpm-2003-apr-28-me-statue28-story.html
- Laotian Civil War (the Secret War; bombing of Laos; remains found 1994–2012): https://en.wikipedia.org/wiki/Laotian_Civil_War
- Long Tieng: https://en.wikipedia.org/wiki/Long_Tieng
- Hmong Americans (1975 exodus; 1997 acknowledgement; Laos Memorial): https://en.wikipedia.org/wiki/Hmong_Americans
- Laos Memorial (Arlington, May 1997): https://en.wikipedia.org/wiki/Laos_Memorial
- Huế massacre: https://en.wikipedia.org/wiki/Hu%E1%BA%BF_massacre
- Agent Orange: https://en.wikipedia.org/wiki/Agent_Orange

Music: "Echoes of Time v2" by Kevin MacLeod (incompetech.com); "Desert City" by Kevin MacLeod (incompetech.com); "Lost Frontier" by Kevin MacLeod (incompetech.com) — licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/

Images via Wikimedia Commons: 17 public-domain / CC0 pictures; photos and scans by Gonzo Gooner, trungydang (CC BY 3.0); François Bianco (CC BY-SA 2.0); Kontrollstellekundl (CC BY-SA 3.0). Full list: img/LICENSES.md in the project.

One Past, Two Memories — A Mazda Podcast history series. The past happened once. Its meaning did not. Every episode compares how different societies remember the same past.
Next in One Past, Two Memories: Why Do Ethiopia and Italy Remember the Battle of Adwa So Differently?

Subscribe to Mazda Podcast for the next episode of the series.

#history #historydocumentary #vietnamwar #blackapril #mazdapodcast
```
Chapters are estimates at 145 wpm: **re-time them from the real take** (0:00 first, ≥ 10 s each).

## 5. Tags

vietnam war, american war, fall of saigon, 30 april 1975, black april, reunification day, vietnam veterans memorial, boat people, hmong, secret war laos, how history is remembered, historical memory, one past two memories, history documentary, history explained, mazda podcast

## 6. Pinned comment

Where you grew up, was it called the Vietnam War, the American War, or something else, and what did your family or your school tell you about it? 📜

This is episode 5 of One Past, Two Memories, a mazda podcast history series: how different societies remember the same past. Next: Why Do Ethiopia and Italy Remember the Battle of Adwa So Differently?

## 7. End screen (last 20 s)

Next in One Past, Two Memories: Why Do Ethiopia and Italy Remember the Battle of Adwa So Differently? · the full One Past, Two Memories playlist — elements: next episode + the playlist.

## 8. Music

Music: "Echoes of Time v2" by Kevin MacLeod (incompetech.com); "Desert City" by Kevin MacLeod (incompetech.com); "Lost Frontier" by Kevin MacLeod (incompetech.com) — licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/

Finish: `python3 -m khordegir finish <take> --music documentary` (bed ducks under the voice; credit goes in the description).

## 9. Publish slot

**2027-01-10T20:00:00Z** (20:00 UTC; 23:30 Tehran). Owner's choice (Sun 10 Jan 2027); matches the playlist slot.

## 10. Shorts (optional)

- Why 30 April 1975 is a holiday and a day of mourning — beats [1, 2], ~40 s, caption "ONE DAY, TWO CALENDARS"
- The memorial they called a black gash of shame — beats [11, 12], ~45 s, caption "THE BLACK WALL"
- The war in Laos the US denied for twenty years — beats [33, 35], ~45 s, caption "THE SECRET WAR"
