# -*- coding: utf-8 -*-
"""Why Do Ethiopia and Italy Remember the Battle of Adwa So Differently?
(Mazda Podcast · One Past, Two Memories, Ep 6) — SOURCE OF THE NARRATION.

Series bible: playlists/one-past-two-memories.md. Documentary voice, ~145 wpm. Every claim → a C-number in
../FACT-AUDIT.md. Never "the Ethiopians remember" / "the Italians believe": each memory is named by its source group
(the Ethiopian state and its laws, museums and holidays; the imperial court and its historians; Italian crowds, nationalists
and the Fascist regime; post-war Italian historians, a journalist and a minister; Black churches, Marcus Garvey's movement,
Rastafari and newly independent states; Eritrean askari and their families; Tigrayan lords and later Tigrayan fighters;
Oromo and southern communities).

Formula: I a cannon and a cross + question 0:00–1:15 · II one word in Article 17 (what happened) 1:15–3:00 ·
III the victory of Adwa (Ethiopian state memory) 3:00–5:00 · IV the shame of Adua (Italian memory, 1896 and 1935) 5:00–7:00 ·
V a beacon and a silence (how the memories were made: pan-African memory; Italy's post-war silence) 7:00–9:30 ·
VI what fits neither (askari and Eritrea, Tigray and Ras Alula, the south) 9:30–11:30 · VII what each memory needed 11:30–13:00.

Open loops and where they are paid:
  "a cross: we must not forget you" (b1)          → b29–b32 (what Italy's post-war memory left out), b42 (the cross again)
  "a single word in a treaty" (b3)                → b5–b6 (Article 17: could / must), b11 (Wuchale cancelled)
  "a stone that travelled to Rome and back" (b3)  → b24 (the stele taken to Rome, 1937), b33 (flown home 2005, raised 2008)
  "people for whom Adwa was never a victory" (b3) → b34–b38 (the askari, Eritrea, the south), gathered at b40
  "it kept Eritrea — it matters later" (b11)      → b35 (Adwa confirmed Eritrea as a colony)
  "the memory of Adwa was never only Ethiopia's" (b17) → b25–b28 (the pan-African memory), b39 (Garvey and the emperor)

Pronunciation: Adwa (AHD-wah) · Adua, the Italian name (AH-doo-ah) · Menelik (MEN-eh-lik) · Taytu Betul (TIE-too beh-TOOL) ·
Taitù (tie-TOO) · Wuchale (woo-CHAH-leh) · Pietro Antonelli (PYEH-tro an-toh-NEL-lee) · Tigray (TIG-ray) · Amba Alagi
(AHM-bah ah-LAH-gee) · Mekelle (meh-KEL-leh) · Oreste Baratieri (oh-REST-eh bah-rah-TYEH-ree) · Francesco Crispi (KREE-spee) ·
Umberto (oom-BEHR-toh) · "l'onta di Adua" (LON-tah dee AH-doo-ah) · Uoldelul Chelati Dirar (wol-deh-LOOL keh-LAH-tee dee-RAR) ·
Aksum (AHK-soom) · Mangena Mokone (mahn-GEH-nah moh-KOH-neh) · Rastafari (ras-tah-FAH-ree) · "Italiani brava gente"
(ee-tah-LYAH-nee BRAH-vah JEN-teh) · Angelo Del Boca (AHN-jeh-lo del BOH-kah) · Indro Montanelli (EEN-dro mon-tah-NEL-lee) ·
Domenico Corcione (doh-MEH-nee-ko kor-CHOH-neh) · askari (as-KAH-ree) · Ras Mengesha Yohannes (rahs men-GEH-shah yo-HAH-nes) ·
Ras Alula (rahs ah-LOO-lah) · Shewa (SHEH-wah) · Kaffa (KAF-fah) · Oromo (oh-ROH-moh) · "non dobbiamo dimenticarti"
(non dob-BYAH-mo dee-men-tee-KAR-tee, not narrated in Italian).
"""

CHAPTERS = [
    {"title": "A CANNON AND A CROSS", "short": "A cannon and a cross", "image": "img/a-cross.jpg"},
    {"title": "ONE WORD IN ARTICLE 17", "short": "One word in Article 17", "image": "img/a-painting.jpg"},
    {"title": "THE VICTORY OF ADWA", "short": "The victory of Adwa", "image": "img/a-menelik.jpg"},
    {"title": "THE SHAME OF ADUA", "short": "The shame of Adua", "image": "img/a-crispi.jpg"},
    {"title": "A BEACON AND A SILENCE", "short": "A beacon and a silence", "image": "img/a-garvey.jpg"},
    {"title": "WHAT FITS NEITHER", "short": "What fits neither story", "image": "img/a-alula.jpg"},
    {"title": "WHAT EACH MEMORY NEEDED", "short": "What each memory needed", "image": "img/a-mountains.jpg"},
]

B = []


def beat(act, say, source, **f):
    tpl = "viral_podcast" if len(B) % 2 == 0 else "photo_beat"
    f["source"] = source
    B.append((act, tpl, say, f))


# ======================================================================= I · A CANNON AND A CROSS
beat(1, "Every year on the second of March, at six in the morning, the government of Ethiopia fires a cannon. The law requires it. [pause 1s] "
        "It marks a battle fought in 1896, near a town in the northern highlands called Adwa. "
        "In that town stands a small stone cross. Its Italian words read: to the fallen, Adwa, 1896. We must not forget you.",
     "C1 (Proclamation 1334/2024: 2 March, cannon at 6 a.m.); C24 (the cross, read from the photograph)",
     writer_note="Cold open on the contradiction. No greeting.")
beat(1, "I'm Dariush, and this is Mazda Podcast. [pause 1s] "
        "On that day, in the middle of the scramble for Africa, an African army destroyed a European one. "
        "In Ethiopia, the day is a national holiday. For many across Africa and its diaspora, it became a symbol of freedom. "
        "In Italy, it was first a humiliation, then a debt to be avenged, and later something public life preferred to leave unexamined.",
     "C1, C3, C14, C9, C18 (holiday; decisive victory; pan-African symbol; 'onta'; post-war omission)",
     writer_note="Sign-on, first name only, calm.")
beat(1, "So how did one day of fighting become a founding victory, a continental symbol, a wound and a silence? "
        "To answer that, we will follow a single word in a treaty, a stone that travelled to Rome and back, "
        "and the people for whom Adwa was never a victory at all.",
     "series question; payoff promise (C2, C21, C22–C25)")

# ======================================================================= II · ONE WORD IN ARTICLE 17
beat(2, "Start with what happened. By 1889, Italy held the Red Sea coast that would become its colony of Eritrea. "
        "That May, its envoy, Count Pietro Antonelli, signed a treaty of friendship with Menelik, the new ruler of Ethiopia, "
        "at a place called Wuchale.",
     "C2 (Treaty of Wuchale, 2 May 1889)")
beat(2, "The treaty was written in two languages, Amharic and Italian. Article seventeen was about foreign affairs. "
        "The Amharic text said the emperor could use the Italian government in his dealings with other powers, if he wished. "
        "The Italian text was read to say that he must.",
     "C2 (Article 17: optional in Amharic, compulsory in the Italian reading)")
beat(2, "Within months, Rome told the other European powers that Ethiopia was now an Italian protectorate. Menelik protested, "
        "and in the end he renounced the treaty. [pause 1s] Was it a mistranslation, or a trick? "
        "If I'm honest, I don't think the evidence lets us say. Italian diplomats claimed he knew what he had signed. "
        "To this day, the question has never been settled.",
     "C2 (October 1889 notification; renunciation; never clarified — it.wikipedia); host judgement")
beat(2, "Italy chose force. By late 1895 its army had pushed deep into the northern province of Tigray, and Menelik called the whole empire to arms. "
        "In December, his vanguard wiped out an Italian column at Amba Alagi. In January, the Italian fort at Mekelle surrendered.",
     "C3 (awaj, Sept 1895; Amba Alagi, 7 Dec 1895; Mekelle, 19–20 Jan 1896)")
beat(2, "The Italian commander, General Oreste Baratieri, was short of supplies and under pressure from Rome. "
        "Days earlier, Prime Minister Francesco Crispi had cabled him that this was not so much a war "
        "as, in his words, the military version of consumptive disease.",
     "C8 (Crispi's telegram of 25 Feb 1896, as quoted in the Crispi article)")
beat(2, "Baratieri's columns set out in the night and attacked at first light on the first of March: roughly fifteen to eighteen thousand men, "
        "over mountains his maps got wrong. Menelik's army was far larger: estimates run from about seventy-three thousand "
        "to more than a hundred thousand, most of them carrying modern rifles.",
     "C3 (14,519 effective per Marcus; 17,770 per Lewis; 73,000–100,000+; maps)")
beat(2, "The Italian brigades lost touch with each other and were overwhelmed one by one. By the afternoon, the army had collapsed. "
        "More than six thousand Italian and colonial soldiers were dead, and around three thousand eight hundred were taken prisoner. "
        "Ethiopian dead are estimated at four to seven thousand.",
     "C3 (casualty ranges)")
beat(2, "That October, in the Treaty of Addis Ababa, Italy cancelled the Treaty of Wuchale and recognised Ethiopia as an independent state. "
        "[pause 1s] But it kept Eritrea. That detail matters later.",
     "C4 (Treaty of Addis Ababa, 26 Oct 1896)")

# ======================================================================= III · THE VICTORY OF ADWA
beat(3, "The first memory we will follow belongs to the Ethiopian state. In its official telling, Adwa is the victory that saved the nation: "
        "the moment when armies from every province marched north under one emperor, and kept Ethiopia free.",
     "C5, C7 (state narrative: unity; the Memorial's gates and statues); interpretation")
beat(3, "The historian Richard Pankhurst wrote that the battle, thereafter celebrated annually, left the country with immense pride. "
        "In Addis Ababa, a new cathedral was named for Saint George, because the sacred ark of his church had been carried to the battle. "
        "It was finished in 1911, by an Italian engineer.",
     "C14 (Pankhurst, paraphrased); C6 (St George's Cathedral: tabot at Adwa; Sebastiano Castagna, 1911)")
beat(3, "Two figures stand at the centre of this memory. Emperor Menelik the Second, who brought rival lords to his side before the war. "
        "And Empress Taytu Betul, who opposed the treaty, commanded her own troops at Adwa, "
        "and, by one account, helped persuade her husband to send in his reserve at the decisive moment.",
     "C6 (Taytu: Wuchale, her force at Adwa; Taytu and Ras Mengesha urge Menelik to commit the reserve); C23 (1894 submission of Tigray)")
beat(3, "Today, on Adwa Victory Day, crowds gather at Menelik's statue in Addis Ababa. Women dress as Taytu, some with crowns on their heads. "
        "Men carry shields and curved swords. A law of 2024 confirms the holiday, tells the Ministry of Defence to organise it, "
        "and fixes that cannon at six in the morning.",
     "C5 (celebrations at Menelik Square); C1 (Proclamation 1334/2024, art. 4 and 10)")
beat(3, "And in February 2024, the government opened the Adwa Victory Memorial in the centre of the capital: "
        "a vast museum with statues of twelve commanders, Menelik and Taytu among them, and a monument to pan-Africanism.",
     "C7 (ENA, 11 Feb 2024; gates incl. Pan-Africanism Gate)")
beat(3, "That last detail is a clue. [pause 1s] The memory of Adwa was never only Ethiopia's to keep.",
     "transition; C13–C17")

# ======================================================================= IV · THE SHAME OF ADUA
beat(4, "But there is another side to this story. In Italian, the battle is called Adua, and for a generation it meant disaster. "
        "When the news arrived, there were demonstrations in most major cities. "
        "Crowds shouted: down with Crispi, out of Africa. Some even shouted: long live Menelik.",
     "C8 (street demonstrations — Prouty via Wikipedia; slogans — Chelati Dirar, Africa 2024)")
beat(4, "In Rome, the universities and theatres were closed to stop the protests. Within days, Crispi resigned, "
        "and his long career was over. King Umberto declared his own birthday a day of mourning.",
     "C8 (closures; resignation 9–10 March 1896; 14 March mourning)")
beat(4, "The empress entered Italian speech as well. Italian newspapers painted her as arrogant and domineering, "
        "and Queen Taitù became a byword: who does she think she is, Queen Taitù?",
     "C6 (Taytu in Italian popular expression)")
beat(4, "For Italian nationalists, Adwa was a stain. They called it the shame of Adwa. "
        "Almost forty years later, Benito Mussolini's Fascist regime made avenging that shame one of its justifications for invading Ethiopia.",
     "C9 (\"l'onta di Adua\"; justification of the 1935 invasion)")
beat(4, "The invasion began on the third of October 1935. Three days later, Italian troops entered Adwa. "
        "Near the town, Italian soldiers carved a head of Mussolini, almost five metres high, into a boulder. "
        "And according to the historian Uoldelul Chelati Dirar, a great many Italian families named their daughters Adua.",
     "C10 (3 Oct, 6 Oct 1935; the 4.8 m head, Oct 1935); C11 (daughters named Adua)")
beat(4, "This time, Italy brought aircraft and tanks, and dropped hundreds of tons of mustard gas on soldiers and civilians, "
        "in violation of a treaty it had signed. By May 1936, its troops were in Addis Ababa, "
        "and Fascist propaganda presented the conquest as revenge for 1896.",
     "C12 (300–500 t mustard gas; 1925 Geneva Protocol; 5 May 1936; 'Adua è vendicata')")
beat(4, "In 1937, Italian forces took a sixteen-hundred-year-old stone stele from the ancient city of Aksum, "
        "cut it into three pieces and shipped it to Italy, on a ship named Adwa. "
        "It was raised in front of the Ministry of Italian Africa, for the fifteenth anniversary of Mussolini's march on Rome.",
     "C21 (Obelisk of Axum: 4th century; three pieces; Porta Capena; unveiled 28 Oct 1937)")

# ======================================================================= V · A BEACON AND A SILENCE
beat(5, "And this is where the memories begin to travel. Long before Adwa, Black Christians in the Americas and in southern Africa "
        "had found a promise in the Psalms: Ethiopia shall soon stretch out her hands unto God. "
        "In 1892, in South Africa, a minister named Mangena Mokone founded an Ethiopian Church.",
     "C13 (Psalm 68:31, KJV; Ethiopian movement; Mokone 1892)")
beat(5, "After 1896, that biblical Ethiopia had a living counterpart: an African state that had beaten a European army. "
        "Pankhurst called it \"a beacon of independence in a continent almost entirely enslaved by European colonialism.\"",
     "C14 (Pankhurst, quoted in the Battle of Adwa article)")
beat(5, "In 1920, in New York, Marcus Garvey's movement adopted an anthem that opens: \"Ethiopia, thou land of our fathers.\" "
        "In 1930s Jamaica, the crowning of Ethiopia's emperor Haile Selassie inspired a new faith, Rastafari. "
        "And in 1957, Ghana became the first African state to take green, gold and red for its flag at independence.",
     "C15 (UNIA Declaration, 1920, resolution 40); C16 (Rastafari); C17 (Ghana 1957)")
beat(5, "This is the pan-African memory of Adwa, kept by churches, activists and new nations. "
        "It is less about a battle than about a promise: that colonial rule could be beaten. [pause 1s] "
        "In Italy, after the Second World War, memory went the other way. It went quiet.",
     "C14, C17; C18 (post-war omission); interpretation")
beat(5, "Historians call it the myth of Italiani brava gente, the good Italians: the idea that Italian rule abroad had been kinder than other empires. "
        "The historian Angelo Del Boca traced the idea back to the very start of Italy's expansion in Africa.",
     "C18 (Italiani brava gente; Del Boca: origins in 1885)")
beat(5, "For decades, colonial archives were hard to reach. When Del Boca documented the use of poison gas in Ethiopia, "
        "he was attacked as unpatriotic. Indro Montanelli, one of Italy's most famous journalists, who had served in the war, "
        "insisted that gas had not been used on any scale.",
     "C19 (archives; Del Boca's 1965 book; Montanelli's denials)")
beat(5, "Only in February 1996, sixty years after the war, did the defence minister, Domenico Corcione, confirm to Parliament that the army had used it. "
        "Montanelli conceded. And that year, the hundredth anniversary of Adwa passed without the Italian government sending anyone.",
     "C19 (Corcione, 7 Feb 1996; Montanelli's concession); C20 (no Italian government representatives at the 1996 centenary)")
beat(5, "What strikes me is how the two halves of that story were treated. The defeat of 1896 could be mourned, even on a cross at Adwa. "
        "The conquest of 1936, with its gas, was largely left unspoken for half a century.",
     "C24, C19; host reflection (interpretation)")
beat(5, "The stele came back too. Italy had promised its return in 1947. It was finally flown home in three pieces, in April 2005, "
        "and raised again at Aksum in 2008.",
     "C21 (1947 agreement; 19–25 April 2005; re-erected, unveiled 4 Sept 2008)")

# ======================================================================= VI · WHAT FITS NEITHER
beat(6, "The historical record is more complicated than either official memory. Thousands of the soldiers on the Italian side at Adwa were African: "
        "askari, colonial troops recruited mostly in Eritrea. "
        "After the battle, about eight hundred captured askari were punished as traitors. Each lost his right hand and his left foot.",
     "C22 (Eritrean askari at Adwa; 800 mutilated)", writer_note="Plainly and quietly; no added detail.")
beat(6, "In Eritrea, Chelati Dirar observes, Adwa is not celebrated at all. The battle that became a symbol of African freedom "
        "confirmed Eritrea as an Italian colony, and in popular memory it is tied to what was done to those prisoners.",
     "C11 (Chelati Dirar, Africa 2024); C4")
beat(6, "Adwa itself lies in Tigray, and Tigrayan lords fought there: Ras Mengesha Yohannes, and the general Ras Alula, "
        "whose spies warned the Ethiopian command that the Italians were on the march. "
        "Alula's memory has since been pulled in at least three directions.",
     "C23 (Mengesha and Alula at Adwa; Alula's warning)")
beat(6, "Court histories under Haile Selassie, written from the imperial heartland of Shewa, gave him little room. "
        "The military government that came later built him a monument as a defender of Eritrean soil. "
        "Eritrean rebels, who saw him as an occupier, destroyed it in 1988. "
        "And in 1991, Tigrayan fighters entering Addis Ababa named a division after him.",
     "C23 (Alula's legacy: Shewan historiography; Dogali monument; EPLF 1988; 'Ras Alula Division' 1991)")
beat(6, "Further south, the memory is darker still. The victory secured the northern frontier, and allowed Menelik to complete his expansion into the south, "
        "at the expense of older kingdoms such as Kaffa. "
        "Some Oromo and southern communities see the celebration of Menelik as the celebration of their own conquest.",
     "C11 (Chelati Dirar: Kaffa, Jimma, Limmu-Enarea, Illubabor); C25 (Adwa Victory Day controversies)")
beat(6, "Even abroad, the symbol and the state did not always match. When Haile Selassie went into exile in 1936, "
        "Marcus Garvey turned on him and called him a great coward. Many of his own followers stood by the emperor.",
     "C16 (Garvey's 1936 criticism; most Garveyites rallied to Selassie)")

# ======================================================================= VII · WHAT EACH MEMORY NEEDED
beat(7, "So which memory is true? [pause 1s] Each holds something real. An African empire did defeat a colonial army and keep its independence. "
        "Italian families did lose sons in a war their government had pushed. "
        "And the askari, the Tigrayan provinces and the peoples of the south paid prices the official stories rarely count.",
     "C3, C4, C8, C22, C23, C25")
beat(7, "Each memory took from Adwa what it needed. A state needed a founding victory. A continent needed proof. "
        "A dictatorship needed a debt to collect, and a republic needed a past it could live with. "
        "I find that the silences tell us as much as the celebrations.",
     "interpretation (series bible §2); host reflection")
beat(7, "Think of that cannon at six in the morning in Addis Ababa, and of the stone cross at Adwa, still asking not to be forgotten. "
        "[pause 1s] The past happened once. Its meaning did not.",
     "C1, C24; series tagline", writer_note="Slow down for the tagline.")
beat(7, "Next time: the Vikings, and why Britain and Scandinavia tell their story so differently. "
        "Tell me in the comments: did you learn about Adwa at school, and if you did, what were you told?",
     "series plan Ep 7")
