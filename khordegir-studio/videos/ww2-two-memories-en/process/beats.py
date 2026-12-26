# -*- coding: utf-8 -*-
"""Why Does Every Country Tell a Different Story About World War II?
(Mazda Podcast · One Past, Two Memories, Ep 3) — SOURCE OF THE NARRATION.

Series bible: playlists/one-past-two-memories.md. Documentary voice, ~145 wpm. Every claim → a W-number in
../FACT-AUDIT.md. Never "the Russians remember" / "Americans believe": each memory is named by its source group (a state's
official calendar, a party's historiography, presidents and prime ministers, popular historians, polls, families, museums).

Formula: I one war, two last days + question 0:00–1:15 · II what happened 1:15–3:00 · III the Patriotic War 3:00–5:00 ·
IV the Good War 5:00–7:00 · V how the memories formed (Germany, Japan, China, Ukraine) 7:00–9:30 ·
VI what complicates every memory 9:30–11:30 · VII the insight 11:30–13:00.

Open loops and where they are paid:
  "8 May or 9 May" (b1)                          → b4 (why: CET vs Moscow time), b21–b23 (Weizsäcker's 8 May), b29 (Ukraine moves
                                                   to 8 May), b38 (the closing image: two clocks, one night)
  "at least four beginnings" (b2–b3)             → b5 (1931/1937/1939), b8 and b12–b13 (Soviet 1941 vs the 1939 pact), b28 (China's 1931)
  "what each story needs to leave out" (b3)      → b12–b13 (the pact), b30–b34 (Katyn, Vel d'Hiv, Enola Gay, Ienaga, the Indian Army)
  Weizsäcker's "different feelings" (b22)        → closes the episode (b39)

Pronunciation: Weizsäcker (VITES-zeck-er) · Yasukuni (yah-soo-KOO-nee) · Murayama (moo-rah-YAH-mah) ·
Ienaga (ee-eh-NAH-gah) · Westerplatte (VES-ter-plat-teh) · Katyn (KAH-tin) · Genbaku (GEN-bah-koo) · Molotov (MOL-oh-tov).
"""

CHAPTERS = [
    {"title": "ONE WAR, TWO LAST DAYS", "short": "One war, two last days", "image": "img/w-keitel.jpg"},
    {"title": "WHAT HAPPENED", "short": "What happened", "image": "img/w-westerplatte.jpg"},
    {"title": "THE PATRIOTIC WAR", "short": "The Patriotic War", "image": "img/w-motherland.jpg"},
    {"title": "THE GOOD WAR", "short": "The Good War", "image": "img/w-normandy.jpg"},
    {"title": "GUILT, GRIEF AND GLORY", "short": "Guilt, grief and glory", "image": "img/w-pieta.jpg"},
    {"title": "WHAT EVERY MEMORY LEAVES OUT", "short": "What every memory leaves out", "image": "img/w-katyn.jpg"},
    {"title": "DIFFERENT FEELINGS", "short": "Different feelings, one war", "image": "img/w-genbaku.jpg"},
]

B = []


def beat(act, say, source, **f):
    tpl = "viral_podcast" if len(B) % 2 == 0 else "photo_beat"
    f["source"] = source
    B.append((act, tpl, say, f))


# ======================================================================= I · ONE WAR, TWO LAST DAYS
beat(1, "In London and Paris, the Second World War in Europe ended on the eighth of May, 1945. [pause 1s] "
        "In Moscow, it ended on the ninth. Same surrender, same signatures, a different day. "
        "And that is only the last day.",
     "W1 (VE Day; Victory Day)", writer_note="Cold open. No greeting.")
beat(1, "Ask when the war began, and the answers multiply. The first of September 1939, in Polish and British memory. "
        "The twenty-second of June 1941, in the official Soviet and Russian story. "
        "December 1941, for many Americans. And since 2017, China's official history says 1931.",
     "W2, W8, W17 (start dates)")
beat(1, "One war, at least four beginnings. [pause 1s] "
        "So why does almost every country that fought it tell a different story? "
        "And what does each story need to leave out to make sense?",
     "series question")

# ======================================================================= II · WHAT HAPPENED
beat(2, "Start with the record. The German surrender, signed in Berlin, came into force at one minute past eleven at night "
        "on the eighth of May, Central European time. In Moscow it was already one minute past midnight, on the ninth. "
        "The calendar split before anyone argued about it.",
     "W1 (surrender in force 23:01 CET = 00:01 Moscow)")
beat(2, "The war itself had begun long before. In 1931, Japan seized Manchuria; in 1937, full war spread across China. "
        "On the first of September 1939, Germany invaded Poland. Two days later, Britain and France declared war. "
        "On the seventeenth of September, the Soviet Union invaded Poland from the east.",
     "W2 (Manchuria 1931; China 1937; Poland 1939; Soviet invasion 17 Sept)")
beat(2, "In June 1941, Germany turned on the Soviet Union. In December, Japan attacked Pearl Harbor, and the United States entered the war. "
        "Across occupied Europe, around six million Jews were murdered in the Holocaust.",
     "W2 (1941; Holocaust)")
beat(2, "In August 1945, atomic bombs destroyed Hiroshima and Nagasaki, and Japan surrendered. "
        "Historians estimate that sixty to seventy-five million people died in the war, from fighting, murder, famine and disease. "
        "Those are the events. The memories begin with what each country lived through.",
     "W2, W3 (atomic bombs; 60–75 million)")

# ======================================================================= III · THE PATRIOTIC WAR
beat(3, "The first memory is told in Russia, and was told in the Soviet Union before it, as the Great Patriotic War. "
        "The name dates it from the twenty-second of June 1941 to the ninth of May 1945. "
        "It is a war of defence, of the homeland against an invader.",
     "W4 (Great Patriotic War, term)")
beat(3, "And its cost was immense. The Soviet Union lost about twenty-seven million people, soldiers and civilians, "
        "though the exact figure is disputed. In the Soviet era, the official number was twenty million. "
        "Almost every family lost someone.",
     "W5 (Soviet losses)")
beat(3, "Leningrad was besieged for eight hundred and seventy-two days. "
        "Estimates of the dead there alone run to about one and a half million, most of them from hunger. "
        "These are the memories grandparents passed down at kitchen tables, long before any state organised them.",
     "W5a (Siege of Leningrad)")
beat(3, "In 2012, in the Siberian city of Tomsk, families began marching on Victory Day carrying portraits of relatives who had fought. "
        "They called it the Immortal Regiment. By 2015 it had national status, and the president himself joined the march. [pause 1s] "
        "Critics, among them one of its founders, say the state has turned private grief into a political parade.",
     "W6 (Immortal Regiment)")
beat(3, "But there is another side to this story. A war that begins in 1941 leaves out 1939. "
        "In August that year, the Soviet Union and Nazi Germany signed a pact of non-aggression, "
        "with a secret protocol dividing Eastern Europe between them.",
     "W7 (Molotov–Ribbentrop Pact)")
beat(3, "For fifty years, Soviet officials denied the protocol existed. "
        "Only in December 1989 did the Congress of People's Deputies confirm it, and condemn it. [pause 1s] "
        "In Warsaw, Vilnius or Riga, that pact is not a footnote. It is where their war begins.",
     "W7, W2 (pact; Soviet invasion of Poland)")

# ======================================================================= IV · THE GOOD WAR
beat(4, "The second memory is the one many of us grew up with in English. "
        "In 1998 the American broadcaster Tom Brokaw called the generation who fought it the greatest generation. "
        "The phrase stuck.",
     "W9 (The Greatest Generation)")
beat(4, "In this telling, a peaceful democracy was attacked, rose to the challenge, liberated Europe from the beaches of Normandy, "
        "and came home to build the modern world. [pause 1s] "
        "A clear villain, a just cause, and a victory that seemed to prove both.",
     "W9, W10")
beat(4, "Not everyone told it so simply. In 1984 the oral historian Studs Terkel published interviews with people who had lived through it. "
        "He called the book The Good War, and he printed those words inside quotation marks.",
     "W10 (Terkel, \"The Good War\")")
beat(4, "In Britain, the memory has its own shape: standing alone in 1940. "
        "On the eighteenth of June that year, Winston Churchill told the House of Commons that if the empire lasted a thousand years, "
        "men would still say: this was their finest hour.",
     "W11 (Churchill, 18 June 1940)")
beat(4, "That memory has been examined too. In 1991, the historian Angus Calder published The Myth of the Blitz, "
        "questioning the legend of a country perfectly united under the bombs. "
        "It revisited his own earlier, admiring history of what he had called the People's War.",
     "W12 (Calder)")
beat(4, "Memories also travel. In May 1945, the French polling institute IFOP asked which nation had done most to defeat Germany. "
        "Fifty-seven per cent said the Soviet Union; twenty per cent, the United States. "
        "In 2015, the same question gave the opposite answer: fifty-four per cent for the United States, twenty-three for the Soviet Union.",
     "W13 (IFOP 1945–2015)")
beat(4, "Nothing new had been discovered about the Eastern Front. [pause 1s] "
        "What had changed was seventy years of films, schoolbooks and a Cold War, deciding which part of the story people heard.",
     "W13 (interpretation)")

# ======================================================================= V · GUILT, GRIEF AND GLORY
beat(5, "And this is where the accounts diverge most sharply: among the countries that lost. "
        "In West Germany, for decades, the eighth of May was remembered by many as a day of defeat and collapse.",
     "W14 (Weizsäcker; perception before 1985)")
beat(5, "On the eighth of May 1985, President Richard von Weizsäcker began a speech to the Bundestag with a simple observation. "
        "Many nations were commemorating that day, he said, and every nation was doing so with different feelings, depending on its fate.",
     "W14 (Weizsäcker 1985, part I)")
beat(5, "Then he said what many in his audience had avoided. The eighth of May was a day of liberation, "
        "including for Germans, from the inhumanity and tyranny of the National Socialist regime. "
        "There was no reason, he added, to take part in victory celebrations.",
     "W14 (Weizsäcker 1985)")
beat(5, "In Japan, the memory took a different path. In Hiroshima, the ruined dome above the river became a memorial to peace, "
        "and in 1996, a UNESCO World Heritage Site. [pause 1s] "
        "Delegates from China and the United States had reservations, and the United States dissociated itself from the decision.",
     "W15 (Genbaku Dome, UNESCO 1996)")
beat(5, "China's delegates worried the dome could be used to play down the far larger losses of the countries Japan had invaded. "
        "The American delegation said a war site needed its historical context. "
        "One ruin; three governments; three readings.",
     "W15")
beat(5, "In Tokyo, Yasukuni Shrine honours Japan's war dead. In 1978 its head priest secretly enshrined fourteen men convicted, or accused, "
        "of the most serious war crimes at the Tokyo tribunal. "
        "Visits by Japanese politicians have drawn protests from China and South Korea ever since.",
     "W16 (Yasukuni)")
beat(5, "In China, the deepest wound has a name and a date. Between December 1937 and March 1938, after taking Nanjing, then the capital, "
        "Japanese troops killed prisoners and civilians on a massive scale, and raped many thousands of women. [pause 1s] "
        "For decades it was argued over in Japan, and taught very differently on either side of the sea.",
     "W17 (Nanjing Massacre); W22 (textbooks)")
beat(5, "Memory built its own monuments. The Memorial Hall in Nanjing opened in 1985 and commemorates, in its words, more than three hundred thousand victims. "
        "Historians' estimates range more widely, from about forty thousand to over three hundred thousand; many recent studies put it between one and two hundred thousand. "
        "And in 2017, the official start of the war moved back to 1931, giving China the longest war of all.",
     "W17 (Nanjing hall; estimates; 14-year war)")
beat(5, "Memory keeps moving. In 2023, Ukraine moved its day of remembrance and victory from the ninth of May "
        "to the eighth, the date most of Europe keeps. "
        "A date on a calendar became a statement about which story a country belongs to.",
     "W18 (Ukraine 8 May)")

# ======================================================================= VI · WHAT EVERY MEMORY LEAVES OUT
beat(6, "The historical record is more complicated than any of these memories. [pause 1s] "
        "In the spring of 1940, the Soviet secret police shot nearly twenty-two thousand Polish officers, police and intellectuals, at Katyn and elsewhere. "
        "For decades Moscow blamed Germany. In 1990, Mikhail Gorbachev admitted the truth.",
     "W19 (Katyn)")
beat(6, "In July 1942, French police in occupied Paris rounded up more than thirteen thousand Jews for deportation, in the Vel d'Hiv roundup. "
        "For decades French presidents were silent; François Mitterrand said Vichy was not the Republic. "
        "In 1995, Jacques Chirac acknowledged the role of French police and officials.",
     "W20 (Vel d'Hiv; Chirac 1995)")
beat(6, "In Washington, the Smithsonian planned to show the Enola Gay, the bomber that destroyed Hiroshima, for the fiftieth anniversary in 1995. "
        "Veterans' groups said the script dwelt on Japanese casualties. "
        "The planned exhibition was cancelled, and the museum's director resigned.",
     "W21 (Enola Gay exhibit)")
beat(6, "In Japan, the historian Saburo Ienaga spent more than thirty years suing his own government, "
        "after the education ministry cut passages on Japanese war crimes from his school textbook. "
        "And on the fiftieth anniversary, Prime Minister Tomiichi Murayama expressed deep remorse, and a heartfelt apology, for Japan's aggression.",
     "W22 (Ienaga; Murayama 1995)")
beat(6, "And some armies are hardly remembered by anyone. The British Indian Army, some two and a half million strong, "
        "was the largest volunteer army in history to that point. "
        "It fought in Burma, North Africa and Italy, and is still easy to leave out of the stories told in Britain and in India.",
     "W23 (British Indian Army; see Ep 2)")
beat(6, "Every victor's memory has a page it would rather turn quickly. "
        "Every defeated nation has its own victims. [pause 1s] "
        "None of that makes the memories equal. It makes them human.",
     "interpretation (series bible §2, §4)")

# ======================================================================= VII · DIFFERENT FEELINGS
beat(7, "So why does every country tell a different story? Because each remembers the war it lived through. "
        "Invasion and occupation. Siege and hunger. Bombing. Victory far from home. Defeat and guilt.",
     "interpretation")
beat(7, "Each memory is built from real suffering and real courage. "
        "And each is shaped later, by states, schools, films and families, into a story that says who we are. "
        "That is why a calendar date can still start an argument.",
     "W1, W13, W18")
beat(7, "That is the history behind the two last days of the war. [pause 1s] "
        "The eighth of May and the ninth are not a mistake to be corrected. "
        "They are two places, two clocks, and two memories of the same night.",
     "W1")
beat(7, "Forty years later, a German president put it in one sentence: every nation remembers with different feelings, depending on its fate. "
        "[pause 1s] The past happened once. Its meaning did not.",
     "W14; series tagline", writer_note="Slow down for the tagline.")
beat(7, "Next time: the fall of Constantinople in 1453, and why it is remembered so differently in Greece and in Turkey. "
        "Tell me in the comments: on what date does your country remember the end of the war, and what was it called at your school?",
     "series plan Ep 4")
