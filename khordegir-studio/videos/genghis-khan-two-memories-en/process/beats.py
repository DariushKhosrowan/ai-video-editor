# -*- coding: utf-8 -*-
"""Why Do Mongolia and China Remember Genghis Khan So Differently?
(Mazda Podcast · One Past, Two Memories, Ep 8) — SOURCE OF THE NARRATION.

Series bible: playlists/one-past-two-memories.md. Documentary voice, ~145 wpm. Every claim → a C-number in
../FACT-AUDIT.md. Never "the Mongolians remember" / "the Chinese believe": each memory is named by its source group (the
anonymous author of the Secret History; Mongol Buddhist princes and the Darkhad shrine-keepers; Mongolia's socialist rulers
and the Soviet party newspaper; post-1990 Mongolian governments, city councils, brewers and members of parliament; Mongolian
historians; the Ming court historians of the History of Yuan; traditional Chinese historiography; Mao Zedong; Nationalist
officials; the PRC state, its Mongolist Han Rulin, Red Guards and the mausoleum's manager; the historian Anran Wang; Persian
chroniclers Juvayni and Rashid al-Din and the Ilkhan Ghazan; the historian David Morgan; Russian historians Karamzin and
Gumilev; the Polish chronicler Długosz; Marco Polo, Chaucer, the Enlightenment, the Washington Post and Jack Weatherford;
geneticists; Chinese heritage officials and the Nantes museum).

Formula: I two birthdays (contradiction + question) 0:00–1:08 · II what the record shows 1:08–2:27 ·
III the wolf's descendants (the Mongolian memory: the Secret History, the cult, Soviet suppression and 1962, the revival
after 1990) 2:27–5:19 · IV Emperor Taizu (the Chinese memory: the History of Yuan, Mao, 1939, the mausoleum, 1962, the
Cultural Revolution, today's official view) 5:19–7:41 · V the punishment of God (how the conquered and the West remembered:
Juvayni, Rashid al-Din, the "Tatar yoke", barbarian to globaliser) 7:41–9:46 · VI what fits neither story (the Secret
History saved by Chinese scribes, the cenotaph, Batu and Długosz, the DNA, Nantes 2020, the 2026 resolution) 9:46–12:11 ·
VII one man, many ancestors 12:11–13:40 (estimates at 145 wpm incl. pauses).

Open loops and where they are paid:
  "a party secretary who lost his post over a birthday" (b1)        → b13–b14 (Tömör-Ochir, Pravda, September 1962)
  "a ceremony across the border for the same man" (b1)               → b22 (Ejin Horo, 1962; Han Rulin)
  "a book that survived only in Chinese characters" (b3)             → b31–b32 (the Ming transcription for interpreters)
  "a grave that no one has ever found" (b3, b7)                      → b32 (the mausoleum is a cenotaph), b40
  "a museum in France that halted a show over three words" (b3) → b35–b36 (Nantes, 2020; opened 2023)
  "Juvayni was not a victim" (b25)                                   → b25–b26 (an official in Mongol service)
  "the empire that had kept Russia under its yoke" (b13)             → b29, b33 (Batu, not Genghis; "yoke" first in Długosz 1479)

Pronunciation: Temüjin (TEM-oo-jin) · Chinggis Khaan (CHING-gis HAAN) · Burkhan Khaldun (BOOR-khan KHAL-dun) · Darkhad
(DAR-khad) · Daramyn Tömör-Ochir (DA-ra-min TUH-mur OH-chir) · Pravda (PRAHV-da) · Tsonjin Boldog (TSON-jin BOL-dog) ·
Sükhbaatar (SOOKH-baa-tar) · Ulaanbaatar (oo-LAHN-baa-tar) · Kublai (KOO-bligh) · Yuan (yoo-AHN) · Taizu (tie-DZOO) · Song
(soong) · Ming (ming) · Han (hahn) · Mao Zedong (MOW dzuh-DOONG) · Yan'an (yen-AHN) · Ejin Horo (EH-jin HOR-oh) · Han Rulin
(hahn roo-LIN) · Hohhot (HOH-hot) · Anran Wang (AHN-rahn WAHNG) · Khwarazm-Shah (khwa-RAZM-shah) · Bukhara (boo-KHAH-ra) ·
Samarkand (SAM-ar-kand) · Merv (merv) · Nishapur (nee-shah-POOR) · Khorasan (kho-ra-SAHN) · Ata-Malik Juvayni (a-TAH ma-LIK
joo-VIGH-nee) · Ghazan (gha-ZAHN) · Rashid al-Din (ra-SHEED al-DEEN) · Nikolay Karamzin (nee-ko-LIGHT ka-ram-ZEEN) · Lev Gumilev
(lyev goo-mee-LYOF) · Ugra (OO-gra) · Kalka (KAL-ka) · Batu (BAH-too) · Rus' (roos) · Jan Długosz (yahn DWOO-gosh) · Nantes
(nahnt) · Bertrand Guillet (ber-TRAHN gee-YAY, not narrated by name).
"""

CHAPTERS = [
    {"title": "TWO BIRTHDAYS", "short": "Two birthdays", "image": "img/g-statue.jpg"},
    {"title": "WHAT THE RECORD SHOWS", "short": "What the record shows", "image": "img/g-enthroned.jpg"},
    {"title": "THE WOLF'S DESCENDANTS", "short": "The wolf's descendants", "image": "img/g-secret.jpg"},
    {"title": "EMPEROR TAIZU", "short": "Emperor Taizu", "image": "img/g-portrait.jpg"},
    {"title": "THE PUNISHMENT OF GOD", "short": "The punishment of God", "image": "img/g-juvayni.jpg"},
    {"title": "WHAT FITS NEITHER", "short": "What fits neither story", "image": "img/g-mausoleum.jpg"},
    {"title": "ONE MAN, MANY ANCESTORS", "short": "One man, many ancestors", "image": "img/g-birthplace.jpg"},
]

B = []


def beat(act, say, source, **f):
    tpl = "viral_podcast" if len(B) % 2 == 0 else "photo_beat"
    f["source"] = source
    B.append((act, tpl, say, f))


# ======================================================================= I · TWO BIRTHDAYS
beat(1, "In 1962, Mongolia printed postage stamps for the eight-hundredth birthday of Genghis Khan. "
        "By September, the party secretary who had organised them was out of the leadership, "
        "accused of trying to inflame nationalist passions. [pause 1s] "
        "That same year, across the border, a mausoleum built by the Chinese state held an especially large ceremony for the same man.",
     "C1 (Tömör-Ochir: stamps printed, celebrations cancelled, dismissed 10 Sept 1962 'to inflame nationalist passions'; Eng, APJJF 2018); "
     "C2 (Ejin Horo mausoleum built 1954–56 by the PRC; 'an especially large celebration was held in 1962')",
     writer_note="Cold open on a startling fact (Ep 6 opened on a contradiction, Ep 7 on a source quote). No greeting.")
beat(1, "I'm Dariush, and this is Mazda Podcast. [pause 1s] "
        "Today his face looks out from Mongolia's banknotes, and a forty-metre steel statue of him rides above the steppe. "
        "Chinese official history gives him a Chinese title, Taizu, founder of a dynasty. "
        "And the chronicles of Iran and Russia remember a catastrophe.",
     "C7 (banknotes), C8 (40 m statue), C5 (temple name Taizu; Yuan as a Chinese dynasty), C16–C19",
     writer_note="Sign-on, first name only, calm.")
beat(1, "So how can one man be a founding father, a Chinese emperor and a punishment from God, all at once? "
        "To answer that, we will follow a book that survived only in Chinese characters, "
        "a grave no one has found, and a museum in France that halted a show over three words.",
     "series question; payoff promise (C4, C2, C15)")

# ======================================================================= II · WHAT THE RECORD SHOWS
beat(2, "He was born Temüjin, sometime between 1155 and 1167, in north-eastern Mongolia. "
        "His father, a minor chieftain, was murdered when the boy was nine, and the family was abandoned by its own people.",
     "C3 (Morgan, Encyclopaedia Iranica 'Čengīz Khan': probably 1167, father murdered when he was nine; Genghis Khan: born between 1155 and 1167)")
beat(2, "Through alliances, loyalty and war, Temüjin united the tribes of Mongolia. "
        "In 1206, an assembly of princes proclaimed him Chinggis Khan. "
        "In English the title is usually spelled Genghis, after a misreading of Persian sources.",
     "C3 (quriltay 1206); C24 (Genghis Khan § Name and title: 'introduced into English during the 18th century based on a misreading of Persian sources')")
beat(2, "Then came the conquests. From 1211, his armies invaded the Jin empire of northern China. "
        "In 1219, after the Khwarazm-Shah, ruler of Central Asia and eastern Iran, executed a Mongol envoy, he turned west. "
        "Bukhara, Samarkand, Merv and Nishapur fell.",
     "C3 (Jin invaded 1211; the envoy executed; Transoxania invaded 1219; Khorasan devastated)")
beat(2, "Genghis Khan died in 1227, during a campaign in north-west China. "
        "His burial place was kept secret, and it has never been found. "
        "His sons and grandsons went on to build the largest contiguous land empire in history.",
     "C3 (death 1227 during the Xi Xia campaign); C2 (burial site undiscovered)")
beat(2, "His grandson Kublai conquered all of China, and in 1271 proclaimed a dynasty in the Chinese style, the Great Yuan. "
        "He gave his grandfather a temple name, Taizu, meaning Supreme Progenitor. "
        "And this is where the accounts begin to diverge.",
     "C5 (Yuan proclaimed 1271; temple name Taizu 'Supreme Progenitor')")

# ======================================================================= III · THE WOLF'S DESCENDANTS
beat(3, "The oldest Mongol account, The Secret History of the Mongols, was written for the royal family after his death, "
        "perhaps in 1228. It opens like an epic: "
        "\"At the beginning there was a blue-grey wolf, born with his destiny ordained by Heaven Above. His wife was a fallow doe.\"",
     "C4 (Secret History: written for the royal family, colophon Year of the Rat, earliest 1228; §1, tr. I. de Rachewiltz, 2015)")
beat(3, "It is not flattery. The Secret History tells how the young Temüjin killed his own half-brother. "
        "It has his father warn, \"My son is afraid of dogs.\" "
        "Hiding from enemies on the sacred mountain Burkhan Khaldun, he prays: "
        "\"My life, a grasshopper's life, was indeed shielded.\"",
     "C4 (de Rachewiltz tr. §§64–66 'my son is afraid of dogs'; §103 'My life, a grasshopper's life, / Was indeed shielded!'; the fratricide, Morgan)")
beat(3, "Over the centuries, this memory became a religion. "
        "After Mongol princes converted to Tibetan Buddhism in the late 1500s, Genghis was worshipped as a deity, "
        "at the Eight White Yurts, a portable shrine kept by hereditary guardians, the Darkhad.",
     "C6 (Genghis Khan § Mongolia: deified after Altan Khan's conversion; sleeping-hero legend; Eight White Yurts); C2 (the Darkhad)")
beat(3, "In the twentieth century, he became a national hero. But Mongolia was a Soviet satellite. "
        "After the Second World War, its rulers condemned him as a feudal and reactionary lord who exploited the people. "
        "His script gave way to Cyrillic.",
     "C6 (Genghis Khan § Mongolia, citing May: 'condemned as a feudal and reactionary lord [who] exploited the people'; Cyrillic)")
beat(3, "That is why 1962 mattered. Mongolia's ruling party ordered celebrations for his eight-hundredth birthday. "
        "The stamps were printed, and a monument at his birthplace was finished. "
        "Then Pravda, the Soviet party newspaper, attacked Genghis Khan and the empire that had kept Russia under its yoke.",
     "C1 (Daramyn Tömör-Ochir: Politburo order Feb 1962 for 31 May; stamps printed; birthplace monument completed; Pravda's attack)")
beat(3, "The celebrations were cancelled. In September, the party's secretary for ideology, Daramyn Tömör-Ochir, "
        "was dismissed for trying to inflame nationalist passions, "
        "although the order for the celebrations had been signed by the leadership itself. "
        "He ended up running a provincial construction office.",
     "C1 (dismissed 10 Sept 1962; resolution signed by Tsedenbal, Sambuu and six others; construction office in Bayankhongor)")
beat(3, "Then, in 1990, Mongolia's one-party system ended. Within two years, Lenin Avenue in the capital had become Chinggis Khan Avenue. "
        "In 2005, the mausoleum of the revolutionary leaders on the central square was demolished. "
        "In its place, by 2006, sat a great statue of Genghis Khan.",
     "C7 (Genghis Khan § Mongolia: Lenin Avenue renamed; Sükhbaatar Square; Sükhbaatar's Mausoleum removed 2005; colonnade monument completed 2006)")
beat(3, "His name went onto the international airport. His face went onto the larger banknotes, and onto brands of vodka and beer. "
        "In 2006, a member of parliament complained that if somebody made toilet paper with his name on it, "
        "no law could stop them.",
     "C7 (airport named 2005, name moved to the new airport 2020–21; high-value banknotes; Al Jazeera/agencies 5 Oct 2006: Bat-Uul; 'more than half a dozen brands of vodka and beer')")
beat(3, "In 2008, a stainless-steel horseman forty metres high was opened at Tsonjin Boldog, where legend says he found a golden whip. "
        "Modern Mongolian memory tends to set the conquests aside as a product of their time, and to keep the lawgiver and founding father. "
        "If I'm honest, I know few rehabilitations as complete as this one.",
     "C8 (Genghis Khan Equestrian Statue: 40 m, stainless steel, golden-whip legend, 2008); C7 (Biran: 'a product of their time'; founding father); host line")

# ======================================================================= IV · EMPEROR TAIZU
beat(4, "But there is another side to this story. Chinese official history gives him another role. "
        "In 1370, two years after the Mongols were driven from China, the new Ming court finished its official History of Yuan. "
        "Its imperial biographies begin with Taizu.",
     "C5 (History of Yuan: commissioned 1369, composed 1370 by the Ming Bureau of History; imperial biographies from Genghis Khan; Ming founded 1368)")
beat(4, "Traditional Chinese historiography counted the Yuan as a legitimate dynasty, between the Song and the Ming. "
        "Mongolian historiography treats the same Yuan as the continuation of the Mongol Empire. "
        "And many Han Chinese, then and later, remembered it as a time of foreign domination.",
     "C5 (Yuan dynasty: legitimacy in traditional Chinese historiography; Mongolian historiography; 'many Han Chinese did not consider the Yuan dynasty as a legitimate dynasty')")
beat(4, "Modern Chinese leaders have swung between those views. "
        "In a poem of 1936, Mao Zedong placed Genghis in a line of great Chinese emperors, and then dismissed him: "
        "\"Genghis Khan, Proud Son of Heaven for a day, knew only shooting eagles, bow outstretched.\"",
     "C10 (Mao, 'Snow', February 1936, Selected Works translation, marxists.org)")
beat(4, "Three years later, war with Japan made him useful. In 1939, Nationalist troops moved the relics of the Eight White Yurts "
        "out of Japanese reach. At Yan'an, the Communists held a public sacrifice, "
        "and Mao wrote the sign for a Genghis Khan memorial hall. "
        "A Nationalist official published a booklet: China's National Hero Genghis Khan.",
     "C11 (Mausoleum of Genghis Khan: 1939 removal; Yan'an 21 June 1939, ~10,000; Mao's calligraphy; Li Yiyan's booklet)")
beat(4, "In the 1950s, the People's Republic built the present mausoleum at Ejin Horo in Inner Mongolia, "
        "and held its large celebration there in 1962. "
        "China's leading Mongolist, Han Rulin, argued that Genghis deserved praise as a national hero of China, for unifying the country. "
        "Moscow accused Beijing of a personality cult.",
     "C2 (built 1954–56; 1962 celebration); C12 (Eng, APJJF 2018: Han Rulin; Soviet 'Chinggis Khan personality cult' charge)")
beat(4, "Then the line changed again. In 1968, Red Guards of the Cultural Revolution destroyed almost everything of value at the shrine, "
        "and for ten years its halls were used to store salt. "
        "In the 1980s, the site was restored with replicas, and approved for patriotic education.",
     "C2 (1968 Red Guards; salt depot for 10 years; restored by 1982, 'patriotic education'; replicas)")
beat(4, "In 2006, the mausoleum's manager put the official view simply: "
        "\"We define him as a great man of the Chinese people, a hero of the Mongolian nationality and a giant in world history.\" "
        "The historian Anran Wang sees a purpose: it binds ethnic Mongols to China, "
        "and makes the conquest a Chinese dynasty, not a foreign regime.",
     "C13 (Guo Wurong, quoted by G. Baker, Telegraph, via SMH 3 Jan 2007); C14 (A. Wang, Studies in Ethnicity and Nationalism 16.3, 2016, abstract)")

# ======================================================================= V · THE PUNISHMENT OF GOD
beat(5, "The peoples he conquered remember him differently. "
        "In Persian, the fullest early account was finished in 1260 by Ata-Malik Juvayni. "
        "And Juvayni was no victim. He served the Mongols as an official.",
     "C16 (Juvayni: Tarikh-i Jahangushay ended 1260; served the Mongols, governor of Baghdad 1259; Genghis Khan § Sources)")
beat(5, "Juvayni has Genghis Khan climb a pulpit in Bukhara and tell the assembled people: "
        "\"I am the punishment of God. If you had not committed great sins, God would not have sent a punishment like me upon you.\" "
        "And he records the words of a man who escaped the city: "
        "\"They came, they sapped, they burnt, they slew, they plundered and they departed.\"",
     "C16 (Juvayni, History of the World-Conqueror, tr. J. A. Boyle, 1958, I, pp. 104–105 (the festival musalla pulpit) and 107 [archive.org])")
beat(5, "Of Merv, Juvayni reports that a pious man spent thirteen days counting the dead, and reached more than one million three hundred thousand. "
        "The historian David Morgan doubts that anyone was really counting. "
        "What cannot be doubted, he adds, is destruction on a scale beyond anything people had known.",
     "C16 (Boyle tr., Merv: 'more than one million three hundred thousand'); C17 (Morgan, Iranica: Heravī's 1,747,000 for Nīšāpūr; 'it may be doubted that anyone was counting'; 'beyond contemporaries' previous knowledge or experience')")
beat(5, "Some forty years later, Ghazan, the Mongol ruler of Iran, commissioned his minister Rashid al-Din to write the history of the Mongols, "
        "so that they would remember their nomadic roots. It grew into what has been called the first world history, "
        "and, as an official chronicle, it left out what was inconvenient.",
     "C18 (Jami' al-tawarikh: commissioned by Ghazan; 'the first world history'; Rashid censored inconvenient or taboo details (Genghis Khan § Sources))")
beat(5, "In Russia, the memory is of the Tatar yoke: two centuries and more of tribute to the Golden Horde, until 1480. "
        "Russian historians have long blamed it for the country's backwardness, "
        "while the Eurasianist Lev Gumilev recast the steppe peoples as Russia's kin.",
     "C19 (Mongol invasion of Kievan Rus'; Golden Horde: the Great Stand on the Ugra, 1480; Genghis Khan § Elsewhere: 'the reason for all of Russia's flaws'; ru.wikipedia: Karamzin; Lev Gumilyov)")
beat(5, "In the West, the swing has been widest. Marco Polo and Chaucer wrote of a just and wise ruler; "
        "the Enlightenment saw an oriental despot, and the twentieth century a barbarian. "
        "In 1995, the Washington Post named him its man of the millennium, "
        "and in 2004 Jack Weatherford's bestseller made him the maker of the modern world.",
     "C20 (Genghis Khan § Elsewhere; Washington Post, J. Achenbach, 31 Dec 1995; Jack Weatherford: 2004 NYT bestseller, Order of the Polar Star 2006)")

# ======================================================================= VI · WHAT FITS NEITHER
beat(6, "The historical record is more complicated than any of these memories. "
        "The Secret History survived in full only because early Ming scribes transcribed its Mongolian sounds into Chinese characters, "
        "to train interpreters. They called it the Secret History of the Yuan Dynasty.",
     "C4 (Secret History: full text survived in the early-Ming transcription 'as a tool to help interpreters', title 元朝秘史)")
beat(6, "So the book Mongolia reveres as its national epic reached us through a Chinese court. To me, that is the strangest fact in this story. "
        "And the shrine at Ejin Horo is the main centre of Genghis Khan worship on both sides of the border. "
        "Yet it is a cenotaph: the coffin holds no body.",
     "C4; C2 (Mausoleum: cenotaph, 'the coffin contains no body'; 'the main centre of the worship of Genghis Khan … in both Inner Mongolia … and Mongolia'); host line")
beat(6, "Genghis Khan never conquered Rus'. His generals defeated the Rus' princes on the Kalka River in 1223, and withdrew. "
        "The great invasion came under his grandson Batu, a decade after his death. "
        "And the word yoke? It first appears not in Rus' but in Polish writing, with the chronicler Jan Długosz in 1479.",
     "C19 (Mongol invasion of Kievan Rus': Kalka 31 May 1223, Batu 1236–40; ru.wikipedia 'Монголо-татарское иго': Długosz 1479 'jugum barbarum')")
beat(6, "Science has added a legend of its own. In 2003, geneticists linked a male lineage, carried by about one man in two hundred, "
        "to Genghis Khan's descendants. In 2018, a larger study traced it to ordinary Mongol ancestors two and a half thousand years ago. "
        "A direct link to him has yet to be found.",
     "C21 (Zerjal et al., AJHG 2003, abstract: ~0.5% of the world total; Wei et al., EJHG 2018, abstract: TMRCA 2,576 years)")
beat(6, "Then, in 2020, the memories collided in a French museum. The history museum in Nantes had planned an exhibition with the Inner Mongolia Museum in Hohhot. "
        "Chinese heritage authorities asked for three words to be removed: Genghis Khan, empire and Mongol. "
        "Then they asked to control the texts, the maps and the brochures.",
     "C15 (AFP via France 24, 13 Oct 2020; The Guardian, 3 Nov 2023)")
beat(6, "The museum refused, and postponed the show. That summer, Inner Mongolia had seen protests and school boycotts "
        "over teaching key subjects in Mandarin instead of Mongolian. "
        "In 2023, the show finally opened, with loans from Mongolia, looking, its director said, beyond the bloody tyrant to a moment of globalisation.",
     "C15 (2020 Inner Mongolia protests; AFP); C22 (Guardian 2023: Mongolian collections; Guillet: 'bloody tyrant', 'a moment of globalisation')")
beat(6, "And in November 2026, Mongolia's parliament asked the government to draft a law banning his portrait on bottles of alcohol and packets of tobacco. "
        "Eight hundred years on, his image is still argued over in Ulaanbaatar itself.",
     "C9 (State Great Khural resolution of 6 Nov 2026, reported by eguur.mn, 9 Nov 2026; our translation from Mongolian)")

# ======================================================================= VII · ONE MAN, MANY ANCESTORS
beat(7, "So why do Mongolia and China remember Genghis Khan so differently? [pause 1s] "
        "Because each needs him for something different. For Mongolia, he is the proof of independence: "
        "the founder of a nation that survived between two giants, and a hero it was once forbidden to celebrate.",
     "interpretation (series bible §2); C14 (Wang: 'a symbol of national independence'); C1, C6")
beat(7, "For the Chinese state, he is Taizu: the founder of a dynasty that united the lands it still governs, and a bridge to its Mongol citizens. "
        "For Persian chroniclers he was a judgement from God; for Russian historians, a yoke; for Western writers, a barbarian, then a globaliser.",
     "interpretation; C5, C14, C16, C19, C20")
beat(7, "I think the most honest picture holds the steppe boy with a grasshopper's life and the ruined cities of Khorasan in the same frame. "
        "Neither memory is complete without the other. "
        "And because his grave has never been found, every nation can build him the monument it needs.",
     "host reflection; C4, C3, C17, C2")
beat(7, "Think of the stamps printed in 1962 for a birthday that could not be celebrated, and the ceremony across the border for the same man. "
        "[pause 1s] The past happened once. Its meaning did not.",
     "C1, C2; series tagline", writer_note="Slow down for the tagline.")
beat(7, "Next time: the Partition of 1947, and why India and Pakistan remember it so differently. "
        "Tell me in the comments: who was Genghis Khan in the history you learned at school?",
     "series plan Ep 9")
