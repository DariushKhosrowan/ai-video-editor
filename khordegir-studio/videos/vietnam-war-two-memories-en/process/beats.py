# -*- coding: utf-8 -*-
"""Victory, Defeat, Exile: Why the Vietnam War Has So Many Memories
(Mazda Podcast · One Past, Two Memories, Ep 5) — SOURCE OF THE NARRATION.

Series bible: playlists/one-past-two-memories.md. Documentary voice, ~145 wpm. Every claim → a C-number in
../FACT-AUDIT.md. Never "the Americans remember" / "the Vietnamese believe": each memory is named by its source group
(veterans and their families, the antiwar movement, presidents, the Vietnamese state and its museums, a Vietnamese novelist,
South Vietnamese veterans and families abroad, a sculptor, Hmong and Lao veterans, a refugee writer).

Formula: I one day, two calendars + question 0:00–1:15 · II twenty years 1:15–3:00 · III the Wall (US memories) 3:00–5:00 ·
IV the Resistance War against America (Vietnamese state memory) 5:00–7:00 · V how the memories were made (governments,
reconciliation) 7:00–9:30 · VI what fits neither (the South, the boat people, the Hmong, the massacres) 9:30–11:30 ·
VII the insight 11:30–13:00.

Open loops and where they are paid:
  "victory, defeat, exile" (b3)                  → b18–b19 (victory: the state's memory), b11–b17 (loss and doubt in the US),
                                                   b29–b32 (exile: Black April), gathered at b37
  "whose names each memory leaves off" (b3)     → b12 (the Vietnamese baby taken out of the women's memorial), b20 (the
                                                   missing on each side), b28–b29 (South Vietnamese dead and graves),
                                                   b35 (the Hmong are not on the Wall), b39 (counting only one's own dead)
  "a yellow flag at half-staff" (b1)            → b31 (Black April, the flag of the South), b32 (Westminster's memorial)
  "even the name" (b3)                          → b18 (Resistance War against America), b38 (all wars are fought twice)

Pronunciation: Bảo Ninh (bow NING) · Trường Sơn (CHUNG suhn) · Huế (hway) · Hmong (MONG) · Vang Pao (vahng POW) ·
Long Tieng (long TYENG) · My Lai (mee LYE) · Ngô Đình Diệm (noh din ZYEM, not used) · Tuan Nguyen (twahn WIN).
"""

CHAPTERS = [
    {"title": "ONE DAY, TWO CALENDARS", "short": "One day, two calendars", "image": "img/v-palace.jpg"},
    {"title": "TWENTY YEARS", "short": "Twenty years", "image": "img/v-hueys.jpg"},
    {"title": "THE WALL", "short": "The Wall", "image": "img/v-wall.jpg"},
    {"title": "THE RESISTANCE WAR AGAINST AMERICA", "short": "The Resistance War against America", "image": "img/v-truongson.jpg"},
    {"title": "OLD ENEMIES, NEW PARTNERS", "short": "Old enemies, new partners", "image": "img/v-museum.jpg"},
    {"title": "WHAT FITS NEITHER", "short": "What fits neither story", "image": "img/v-boatpeople.jpg"},
    {"title": "THE WAR FOUGHT TWICE", "short": "The war fought twice", "image": "img/v-wall2.jpg"},
]

B = []


def beat(act, say, source, **f):
    tpl = "viral_podcast" if len(B) % 2 == 0 else "photo_beat"
    f["source"] = source
    B.append((act, tpl, say, f))


# ======================================================================= I · ONE DAY, TWO CALENDARS
beat(1, "Every year on the thirtieth of April, Ho Chi Minh City celebrates. Flags fill the streets of the city that was once Saigon, "
        "and in anniversary years soldiers parade through them. [pause 1s] "
        "On the same day, in a park in Westminster, California, a yellow flag with three red stripes flies at half-staff. "
        "For the families gathered there, this is Black April.",
     "C1 (Reunification Day; 2025 parade; Black April; Westminster half-staff since 2019)", writer_note="Cold open. No greeting.")
beat(1, "In Vietnam, the official name for that day is the Day of the Liberation of the South and National Reunification. "
        "For many Vietnamese families abroad, it is the day they lost their country. "
        "And in Washington, it marked the end of a war that American combat troops had left two years before.",
     "C1, C4 (official name; US ground units gone more than two years)")
beat(1, "Even the war's name depends on where you stand. In English, it is the Vietnam War. "
        "In the official histories of Vietnam, it is the Resistance War against America. [pause 1s] "
        "How did the same twenty years become a victory, a defeat and an exile? "
        "And whose names did each memory leave off its walls?",
     "C2 (names); series question")

# ======================================================================= II · TWENTY YEARS
beat(2, "Start with what happened. In 1954, after the defeat of France, Vietnam was divided at the seventeenth parallel: "
        "a communist North under Ho Chi Minh, and in the South an anticommunist government that the United States came to back.",
     "C3 (Geneva 1954; division)")
beat(2, "Historians describe what followed as several wars at once: a war of national liberation, a front in the Cold War, "
        "and a civil war between Vietnamese. "
        "The North supplied, and later directed, the insurgency in the South, along trails that ran through Laos and Cambodia.",
     "C3 (lead of the Vietnam War article; Ho Chi Minh trail)")
beat(2, "American combat troops arrived in 1965. By 1969 there were more than half a million of them. "
        "American aircraft bombed the North, and sprayed herbicides, among them Agent Orange, over forests and farmland in the South.",
     "C3, C9 (536,000 by 1969; Ranch Hand; Agent Orange)")
beat(2, "In 1968, the Tet Offensive failed on the battlefield, but it deepened opposition to the war in the United States. "
        "Richard Nixon handed the fighting to the South Vietnamese army, and the last American troops left in 1973.",
     "C3 (Tet; Vietnamization; withdrawal 1973)")
beat(2, "On the thirtieth of April 1975, North Vietnamese tanks drove into the presidential palace in Saigon. "
        "In the last hours before, American helicopters had carried thousands of people out of the city, "
        "in the largest helicopter evacuation in history.",
     "C4 (Fall of Saigon; Operation Frequent Wind)")
beat(2, "And the dead? Even the numbers are part of the argument. More than fifty-eight thousand Americans were killed. "
        "For Vietnamese deaths, soldiers and civilians on both sides, estimates run from under one million to about three million. "
        "Tens of thousands more died in Laos, and hundreds of thousands in Cambodia.",
     "C5 (casualty ranges)")

# ======================================================================= III · THE WALL
beat(3, "The first memory we will follow is in Washington. In 1981, a twenty-one-year-old architecture student named Maya Lin "
        "won the competition to design a memorial to the Americans who died. "
        "Her design was a wall of polished black granite, cut into the ground.",
     "C6 (Maya Lin; 1,422 entries; black granite below ground level)")
beat(3, "It carries the names of the dead and the missing, in the order they fell, beginning in 1959. "
        "No flags, no heroes, no verdict. [pause 1s] "
        "Critics called it a black gash of shame and sorrow. One of its early supporters called it a nihilistic slab of stone.",
     "C6 (chronological names; 'black gash'; James Webb)")
beat(3, "So a bronze statue of three soldiers was added in 1984, and later a memorial to the women who served, most of them nurses. "
        "An early design for that statue showed a nurse holding a Vietnamese baby. "
        "It was judged a political statement, and replaced with a kneeling woman holding an empty helmet.",
     "C6 (Three Servicemen 1984; Women's Memorial 1993; the removed baby)")
beat(3, "Yet it is the Wall that people come to: around three million visitors a year. "
        "Many lay paper over a name, rub it in pencil, and take it home.",
     "C6 (visitors; rubbings photo)")
beat(3, "This is the memory of many veterans and their families: a war remembered through "
        "the names of those who did not come back. [pause 1s] "
        "But there is a second American memory, formed in the streets.",
     "C6; interpretation")
beat(3, "In October 1967, tens of thousands marched on the Pentagon. In May 1970, at Kent State University in Ohio, "
        "the National Guard shot dead four students during protests against the war's expansion into Cambodia. "
        "In 1971, veterans who had turned against the war threw their medals onto the steps of the Capitol.",
     "C7 (Pentagon 1967; Kent State; Vietnam Veterans Against the War)")
beat(3, "And in 1969, the public learned what had happened a year earlier at My Lai, where American soldiers killed between "
        "three hundred and forty-seven and five hundred and four villagers, almost all women, children and old men. "
        "One officer was convicted.",
     "C7 (My Lai)")
beat(3, "These two memories argued for years. President Ronald Reagan called the war a noble cause. "
        "Others spoke of a Vietnam syndrome, a deep reluctance to send American troops abroad again. "
        "After the Gulf War in 1991, President George Bush declared that the ghosts of Vietnam had been laid to rest. "
        "That he needed to say it showed how long they had stayed.",
     "C8 (Reagan; Vietnam syndrome; Bush 1991)")

# ======================================================================= IV · THE RESISTANCE WAR AGAINST AMERICA
beat(4, "But there is another side to this story. [pause 1s] "
        "In the official memory of the Vietnamese state, this was the Resistance War against America to save the nation: "
        "the last chapter of a long struggle for independence, first against France, then against America "
        "and the government it supported in Saigon.",
     "C2, C3 (official name; postcolonial war of liberation)")
beat(4, "Its victory completed the nation. Its dead are martyrs. "
        "At Trường Sơn, near the old dividing line, a national cemetery holds row upon row of identical graves: "
        "soldiers of the People's Army who died along the trail to the South.",
     "C10 (Trường Sơn martyrs' cemetery)")
beat(4, "Its losses are counted on another scale. By official Vietnamese figures, about one point one million soldiers on its side died, "
        "and some three hundred thousand are still missing. Between 1994 and 2012, the remains of more than fourteen thousand were found in Laos alone. "
        "American records list about one thousand six hundred as missing.",
     "C5, C18 (official figures 2015; remains found in Laos; US missing 1,584)")
beat(4, "In Ho Chi Minh City, a museum shows what the war did to Vietnam: the bombing, the napalm, the effects of Agent Orange, and My Lai. "
        "When it opened in 1975, it was called the Exhibition House for US and Puppet Crimes. "
        "The puppets were the South Vietnamese government and its soldiers.",
     "C9 (War Remnants Museum; 'Mỹ-ngụy')")
beat(4, "Its name changed as politics changed. In 1990, it became the Exhibition House for Crimes of War and Aggression. "
        "In 1995, the year Vietnam and the United States restored relations, it became simply the War Remnants Museum.",
     "C9, C12 (renamings)")
beat(4, "Inside Vietnam, too, memory has been argued over. In 1990, the writer Bảo Ninh published The Sorrow of War, "
        "a novel about a young soldier haunted by the dead. It won a national literary prize. "
        "Then, for more than a decade, its publication was restricted. Today, passages from it are read in high school.",
     "C11 (The Sorrow of War)")

# ======================================================================= V · OLD ENEMIES, NEW PARTNERS
beat(5, "And this is where the official memories began to bend. "
        "In the Senate, two decorated veterans of the war, John McCain and John Kerry, pressed for peace with Hanoi.",
     "C12 (McCain and Kerry)")
beat(5, "In 1994, the United States lifted its trade embargo. In 1995, the two countries restored diplomatic relations. "
        "In 2016, President Barack Obama lifted the last ban on selling arms to Vietnam. "
        "And in 2023, the two governments raised their ties to a comprehensive strategic partnership.",
     "C12 (1994; 1995; 2016; 2023)")
beat(5, "Opinion surveys in Vietnam have found broadly favourable views of the United States. "
                "For both governments, the old enemy became a partner, and the war became a past to be managed.",
     "C12 (favourable views); interpretation")
beat(5, "But peace between governments is not the same as peace between memories. [pause 1s] "
        "Some people had no place in either official story.",
     "interpretation (series bible §2)")

# ======================================================================= VI · WHAT FITS NEITHER
beat(6, "The historical record is more complicated than either official memory. "
        "On one side, the war was fought by the army of South Vietnam. At its peak, about one in nine citizens of the South was enlisted. "
        "Around a quarter of a million of its soldiers were killed. "
        "In the American memory, they are often missing. In the official Vietnamese memory, they were puppets.",
     "C13 (ARVN: 1 in 9; ~254,000 killed 1960–74); C9")
beat(6, "After 1975, at least two hundred thousand former officers, officials and supporters of the South were sent to re-education camps, "
        "without trial. Some stayed for more than a decade. [pause 1s] "
        "Outside Saigon, the South's great military cemetery was closed off, and the statue of a grieving soldier at its gate was destroyed. "
        "Only in 2006 were families allowed back to tend the graves.",
     "C13 (re-education camps; Bình An / Biên Hòa cemetery)")
beat(6, "Hundreds of thousands fled by sea. Between 1975 and 1995, almost eight hundred thousand boat people reached other countries. "
        "The UN refugee agency estimates that between two hundred thousand and two hundred and fifty thousand died at sea.",
     "C14 (boat people)")
beat(6, "For their families abroad, the thirtieth of April is Black April. They keep the yellow flag of the South, "
        "a flag whose display is criminalised in Vietnam today. "
        "In 2003, in Westminster, California, they unveiled the first memorial in the country to honour both American and South Vietnamese troops.",
     "C1, C15 (Black April; flag; Westminster 2003)")
beat(6, "Two bronze soldiers stand side by side. The American has his helmet off. The South Vietnamese soldier still wears his. "
        "Its sculptor, Tuan Nguyen, explained: for the American, the war is ending, and he is ready to go. "
        "For the South Vietnamese, the war is still going on. We lost our country.",
     "C15 (Tuan Nguyen, LA Times 2003)")
beat(6, "Then there is Laos. From 1961, the CIA trained and armed a secret army, largely of Hmong highlanders under General Vang Pao, "
        "to fight the North Vietnamese along the trail. "
        "Their base at Long Tieng grew into one of the largest towns in Laos, yet it appeared on no map.",
     "C16 (Secret War; Vang Pao; Long Tieng)")
beat(6, "Between 1965 and 1973, American aircraft dropped more than two and a half million tons of ordnance on Laos, "
        "for its population, the most heavily bombed country in history. "
        "When the war ended in 1975, over half the Hmong of Laos fled, or tried to, and most who reached the camps in Thailand "
        "were resettled in the United States.",
     "C16 (bombing of Laos; Hmong exodus)")
beat(6, "For two decades after the war, the American government said there had been no secret war in Laos. "
        "Only in May 1997 did it acknowledge the campaign, and that day a memorial to the Hmong and Lao veterans was dedicated "
        "at Arlington National Cemetery. [pause 1s] Their names are not on the Wall.",
     "C16 (1997 acknowledgement; Laos Memorial); C6 (the Wall lists US service members only — inference)")
beat(6, "And every memory has atrocities it names, and others it prefers to leave in the shadows. "
        "At My Lai, a memorial lists five hundred and four names. "
        "In Huế, during the Tet Offensive, communist forces executed civilians and prisoners. "
        "Estimates run from about two thousand eight hundred to six thousand, and they are still disputed.",
     "C7, C17 (My Lai memorial; Huế massacre); interpretation")

# ======================================================================= VII · THE WAR FOUGHT TWICE
beat(7, "So which memory is true? [pause 1s] Each holds something real. "
        "A divided country was reunified after decades of war against foreign powers and against itself. "
        "Tens of thousands of American families lost someone in a war their country came to doubt. "
        "And South Vietnamese, Hmong and Lao families lost a country, or a home.",
     "C3, C5, C13, C16")
beat(7, "The writer Viet Thanh Nguyen, born in Vietnam and raised in America, put it this way: "
        "all wars are fought twice, the first time on the battlefield, the second time in memory.",
     "C19 (Nothing Ever Dies, 2016)")
beat(7, "Each of these memories was shaped by who won, who lost, who left and who stayed, and by what each government needed the past to say. "
        "What they often share is a habit of counting their own dead, and leaving the others off the wall.",
     "interpretation (series bible §2)")
beat(7, "Think of the thirtieth of April: a parade in Ho Chi Minh City, a flag at half-staff in California, "
        "and in Washington, a black wall of names. [pause 1s] "
        "The past happened once. Its meaning did not.",
     "C1, C6; series tagline", writer_note="Slow down for the tagline.")
beat(7, "Next time: the Battle of Adwa, and why it is remembered so differently in Ethiopia and in Italy. "
        "Tell me in the comments: what was this war called where you grew up, and what did you learn about it?",
     "series plan Ep 6")
