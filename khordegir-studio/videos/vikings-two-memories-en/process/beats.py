# -*- coding: utf-8 -*-
"""Raiders or Settlers? How Britain and Scandinavia Remember the Vikings
(Mazda Podcast · One Past, Two Memories, Ep 7) — SOURCE OF THE NARRATION.

Series bible: playlists/one-past-two-memories.md. Documentary voice, ~145 wpm. Every claim → a C-number in
../FACT-AUDIT.md. Never "the British remember" / "the Scandinavians believe": each memory is named by its source group
(Anglo-Saxon churchmen and chroniclers: Alcuin, the Anglo-Saxon Chronicle, the cult of St Edmund; Victorian translators,
novelists and antiquarians; 19th-century Scandinavian poets, archaeologists and nation-builders in Sweden, Denmark, Norway
and Iceland; an opera costume designer; the SS and the Norwegian Nasjonal Samling party; post-war Norwegians at Stiklestad;
York archaeologists and heritage-makers; Irish annalists, saga-writers, nationalists and historians; geneticists; Shetland
festival-makers; television and heavy-metal musicians).

Formula: I a terror from the sea + question 0:00–1:15 · II what the record shows 1:15–3:00 ·
III heathen men (the Anglo-Saxon churchmen's memory) 3:00–5:00 · IV sons of the North (19th-century Scandinavian
nation-builders) 5:00–7:00 · V horns, banners and time cars (how the memories were made: Victorians, Wagner's costumes,
the Nazi appropriation and post-war unease, Jorvik) 7:00–9:30 · VI what fits neither (Ireland, the coins, the cross, the DNA,
the festival) 9:30–11:30 · VII raiders and settlers 11:30–13:00.

Open loops and where they are paid:
  "why a scholar blamed his own people's haircuts" (b3)      → b12–b13 (Alcuin: "you have wished to resemble the pagans")
  "a stone that is still buried in a Norwegian field" (b3)   → b29–b30 (the Stiklestad monolith, 1944 / 1945)
  "a festival that is younger than the railway" (b3)         → b39 (Up Helly Aa: name c. 1870, galley late 1880s, Jarl 1906)
  "the word Danelaw came later — that matters later" (b7)    → b38 (the DNA: no clear signal in 2015, a Danish influx in 2020)
  "who paid for the coins that honoured him?" (b15)          → b37 (the St Edmund memorial pennies, c. 895–910)
  "Irish memory tells a third story" (b9)                    → b33–b36 (Dublin, Clontarf, Wood Quay)
  "helmets with horns" (b26)                                 → b27 (none found; Gjermundbu 1943), b32 (Coppergate), b42

Pronunciation: Lindisfarne (LIN-dis-farn) · Alcuin (AL-kwin) · Æthelred (ATH-el-red) · mycel hæþen here
(MI-chel HAY-then HEH-reh, not narrated) · Guthrum (GOOTH-rum) · Danelaw (DAYN-law) · Jórvík (YOR-veek) · Duiblinn (DIV-lin) ·
Sigtrygg Silkbeard (SIG-trig) · Esaias Tegnér (eh-SAI-as teng-NAIR) · Erik Gustaf Geijer (YAY-er) · Frithiof (FREET-yof) ·
Adam Oehlenschläger (UR-len-shlay-ger) · Gokstad (GOOK-stah) · Oseberg (OO-seh-berg) · Flateyjarbók (FLAH-tay-yar-bohk) ·
Codex Regius (KOH-dex REH-gee-us) · Vædderen (VEH-the-ren) · Jóhann Hafstein (YOH-han HAF-stain) · Carl Emil Doepler
(DUP-ler) · Bayreuth (bye-ROYT) · Gjermundbu (YER-mund-boo) · Wiking (VEE-king) · Nasjonal Samling (nah-shoo-NAHL
SAHM-ling) · Vidkun Quisling (VID-koon KVIS-ling) · Stiklestad (STIK-leh-stah) · Coppergate (KOP-er-gate) · Clontarf
(klon-TARF) · Brian Boru (BREE-an boh-ROO) · Leinster (LEN-ster) · Munster (MUN-ster) · Wood Quay (KEE) · Eadmund (AY-ad-mund)
· Gosforth (GOZ-forth) · Up Helly Aa (UP-hel-ee-AH) · Lerwick (LER-ik) · guizers (GY-zers) · Jarl (yarl) · Bathory
(BAH-toh-ree).
"""

CHAPTERS = [
    {"title": "A TERROR FROM THE SEA", "short": "A terror from the sea", "image": "img/v-lindisfarne.jpg"},
    {"title": "WHAT THE RECORD SHOWS", "short": "What the record shows", "image": "img/v-chronicle.jpg"},
    {"title": "HEATHEN MEN", "short": "Heathen men", "image": "img/v-alcuin.jpg"},
    {"title": "SONS OF THE NORTH", "short": "Sons of the North", "image": "img/v-oseberg.jpg"},
    {"title": "HORNS, BANNERS AND TIME CARS", "short": "Horns, banners and time cars", "image": "img/v-valkyrie.jpg"},
    {"title": "WHAT FITS NEITHER", "short": "What fits neither story", "image": "img/v-harp.jpg"},
    {"title": "RAIDERS AND SETTLERS", "short": "Raiders and settlers", "image": "img/v-gosforth.jpg"},
]

B = []


def beat(act, say, source, **f):
    tpl = "viral_podcast" if len(B) % 2 == 0 else "photo_beat"
    f["source"] = source
    B.append((act, tpl, say, f))


# ======================================================================= I · A TERROR FROM THE SEA
beat(1, "\"Never before has such terror appeared in Britain as we have now suffered from a pagan race.\" [pause 1s] "
        "A Northumbrian scholar named Alcuin wrote those words in 793, after raiders from the sea attacked the monastery of Lindisfarne. "
        "Today, every January, in Lerwick in Shetland, hundreds of people carry torches through the streets behind a Viking longship, "
        "and then set it on fire, singing.",
     "C1 (Alcuin to King Æthelred, 793, tr. Whitelock, EHD I); C3 (Up Helly Aa: last Tuesday in January, up to a thousand guizers, galley burned)",
     writer_note="Cold open on the source quote, then the contradiction. No greeting.")
beat(1, "I'm Dariush, and this is Mazda Podcast. [pause 1s] "
        "For the monks of Northumbria, the Vikings were a punishment from God. "
        "For poets and nation-builders in Scandinavia a thousand years later, they were founding ancestors. "
        "And for a festival in Shetland, they are a reason to dress up and sing.",
     "C1, C12–C14, C3",
     writer_note="Sign-on, first name only, calm.")
beat(1, "So how did the same people become raiders in one memory and heroes, settlers or ancestors in another? "
        "To answer that, we will follow a scholar who blamed his own people's haircuts, "
        "a stone that is still buried in a Norwegian field, and a festival that is younger than the railway.",
     "series question; payoff promise (C1, C17, C3)")

# ======================================================================= II · WHAT THE RECORD SHOWS
beat(2, "Start with what happened. In 793, raiders struck Lindisfarne, a holy island off the coast of Northumbria. "
        "Monks were killed or carried off, and the church was stripped of its treasures. "
        "Historians often take it as the beginning of the Viking Age.",
     "C2 (Sack of Lindisfarne; ASC 793); C20 (conventional start of the Viking Age)")
beat(2, "For seventy years, the attacks were mostly hit-and-run raids. Then, in 865, something larger arrived. "
        "The Anglo-Saxon Chronicle called it a great heathen army. "
        "In November 866 it took York. Three years later it killed Edmund, king of East Anglia.",
     "C4 (Great Heathen Army: mycel hæþen here; York Nov 866; Edmund d. 20 Nov 869)")
beat(2, "Only Wessex held out. In 878, its king, Alfred, defeated the Viking leader Guthrum at Edington, "
        "and Guthrum accepted baptism. A treaty divided England. "
        "Much of the north and east stayed under Scandinavian control.",
     "C4 (Edington, May 878; Guthrum baptised as Æthelstan; Treaty of Alfred and Guthrum)")
beat(2, "And here the record shifts. Two years earlier, the Chronicle had noted that one Viking leader, Halfdan, "
        "shared out the land of the Northumbrians, and that his men began to plough and to support themselves. "
        "That region later got a name of its own: the Danelaw, the land where Danish law applied. "
        "The word itself appears only in the eleventh century. That detail matters later.",
     "C5 (ASC 876, as quoted in Danelaw; Ingram's 1823 translation: 'their harrowers and plowers'); C4 (Danelaw: term not used for an area until the 11th century)")
beat(2, "The settlers left their mark on the map. Many English place names end in -by, a village, or -thorpe, a hamlet. "
        "And they left it in the language: words like law, sky and window, and even they, them and their, came from Old Norse.",
     "C6 (Danelaw: place-names -by, -thorp; loanwords law, sky, window, they/them/their)")
beat(2, "Across the Irish Sea, the annals record a Viking naval camp at Dublin in 841. It grew into a trading town. "
        "In 1016, a Danish king, Cnut, took the throne of England itself. "
        "Irish memory, as we will see, tells a third story.",
     "C7 (Annals of Ulster U841.4: 'a naval camp at Duiblinn'; Kingdom of Dublin); C20 (Cnut, 1016)")

# ======================================================================= III · HEATHEN MEN
beat(3, "The first memory we will follow belongs to Anglo-Saxon churchmen. "
        "They were not neutral witnesses. Monasteries were the targets, and monks were also the people who wrote the records.",
     "C2, C4; interpretation (who wrote the sources)")
beat(3, "The Chronicle's entry for 793 opens with omens: immense sheets of light rushing through the air, whirlwinds, "
        "and fiery dragons flying across the sky. Then famine. Then, it says, the harrowing inroads of heathen men "
        "made lamentable havoc in the church of God on Holy Island.",
     "C2 (ASC 793, Ingram's translation, Project Gutenberg)")
beat(3, "Alcuin went further. He was writing from the court of Charlemagne, and he did not mainly blame the raiders. "
        "He blamed his own people: their greed, their luxury, their sins. "
        "And their fashion. \"Look at your trimming of beard and hair,\" he told the king, \"in which you have wished to resemble the pagans.\"",
     "C1 (Alcuin to Æthelred, 793, Whitelock's translation)")
beat(3, "Think about what that sentence gives away. [pause 1s] If I'm honest, I find it the most revealing line he wrote. "
        "Before the raid, Northumbrians already knew these northerners well enough to copy their hair.",
     "C1; host judgement (interpretation)")
beat(3, "In the churchmen's memory, the Vikings were heathens, and the English were a Christian people being punished. "
        "After Edmund of East Anglia was killed by the great army, he was soon venerated as a martyr, "
        "and a French monk later wrote his life as a saint's story.",
     "C4 (Edmund the Martyr: cult; Abbo of Fleury c. 986)")
beat(3, "That memory lasted for centuries: Edmund was one of England's patron saints before Saint George. "
        "But it hides one awkward question. Who paid for the coins that honoured him? We will come back to that.",
     "C10 (Edmund: patron saint until replaced by St George; memorial coinage)")

# ======================================================================= IV · SONS OF THE NORTH
beat(4, "But there is another side to this story. In Scandinavia, the Viking past had to be rediscovered. "
        "And in the nineteenth century, poets and scholars there began to tell it as a story of origins.",
     "C12, C13 (national romanticism); interpretation")
beat(4, "In Stockholm in 1811, a group of young writers founded the Gothic League, to raise the moral tone of the nation "
        "by contemplating its Norse past. Its members included Erik Gustaf Geijer, who wrote a poem called The Viking, "
        "and Esaias Tegnér.",
     "C12 (Geatish Society 1811; Iduna; Geijer, 'Vikingen'; Tegnér)")
beat(4, "In 1825, Tegnér published Frithiof's Saga, a romantic retelling of an Icelandic legend. "
        "It was translated again and again: Victorian Britain alone produced more than a dozen English versions. In Copenhagen, the Danish poet Adam Oehlenschläger "
        "had already argued that the Norse myths were the North's own, and finer than the Greek.",
     "C12 (Tegnér, Frithiof 1825; translations; Oehlenschläger and the 1800 Copenhagen debate)")
beat(4, "In Norway, the past came out of the ground. In 1880, the sons of a farmer at Gokstad dug into a mound and found a ship. "
        "In 1893, a full-size copy, named Viking, sailed from Bergen across the Atlantic to the world's fair in Chicago.",
     "C13 (Gokstad 1880; replica 'Viking' 1893)")
beat(4, "Then, in 1904, archaeologists excavated the Oseberg ship, one of the finest objects to survive from the Viking Age. "
        "The next year, Norway ended its union with Sweden. "
        "The historian Jon Røyrvik Kyllingstad notes that the ships came to be associated with the birth of the Norwegian nation.",
     "C13 (Oseberg 1904–05; dissolution 1905; Kyllingstad, Measuring the Master Race, ch. 2, citing Haavardsholm)")
beat(4, "Iceland had the words. Its medieval sagas and poems had been sent to Copenhagen centuries before. "
        "On the twenty-first of April 1971, a Danish naval ship brought the first two manuscripts home, "
        "and about fifteen thousand people waited at Reykjavík harbour.",
     "C14 (Codex Regius 1662 gift; return 21 Apr 1971 on Vædderen; ~15,000 per Morgunblaðið, via the Government of Iceland)")
beat(4, "The prime minister, Jóhann Hafstein, said that crowds had once gathered on the shore to greet chieftains bringing gold. "
        "\"But what is it that you now bring us?\" he asked. \"It is two books.\"",
     "C14 (Hafstein's address, 21 Apr 1971, quoted by the Government of Iceland; our translation from Icelandic)")
beat(4, "In this memory, the Vikings were not heathen raiders. They were explorers, shipbuilders, poets and free farmers. "
        "They were the proof that small northern nations had once been great. "
        "And that was not the only memory of the Vikings that the nineteenth century built.",
     "C12–C14 (interpretation of national-romantic memory)")

# ======================================================================= V · HORNS, BANNERS AND TIME CARS
beat(5, "In Britain, the word Viking was hardly used before the nineteenth century. "
        "The Oxford English Dictionary's first example dates from 1807. "
        "Then Victorian translators, novelists and scholars took the Vikings up with enthusiasm.",
     "C15 (Wawn, BBC History: OED 1807; Victorian revival)")
beat(5, "In 1861, the translator George Dasent compared them with his own country: "
        "\"They were like England in the nineteenth century.\" "
        "A boys' novel of 1869 told its readers there was perhaps more Norse blood in their veins than they knew.",
     "C15 (Dasent, Burnt Njal, 1861; Ballantyne, Erling the Bold, 1869 — both quoted by Wawn)")
beat(5, "So the raiders became ancestors of a seafaring empire. The look came from Germany. "
        "For the first Bayreuth performances of Wagner's Ring cycle in 1876, the designer Carl Emil Doepler "
        "gave the heroes and Valkyries helmets with wings, and some with horns.",
     "C16 (Doepler, Bayreuth 1876; horned and winged helmets)")
beat(5, "No horned helmet has ever been found from the Viking Age. "
        "The best-preserved real one, found at Gjermundbu in Norway in 1943, is a rounded iron cap with a guard around the eyes. "
        "The horns that are found in Scandinavia belong to the Bronze Age, nearly two thousand years earlier.",
     "C16 (Horned helmet; Gjermundbu helmet; Veksø helmets)")
beat(5, "The romantic Viking was also open to darker uses. "
        "In Nazi Germany, Scandinavian Vikings were presented as a pure Germanic type, "
        "and an SS division that took in volunteers from Scandinavia was named Wiking.",
     "C17 (Vikings § 20th-century politics; 5th SS Panzer Division Wiking: Nordic volunteers, over 90% German at times)")
beat(5, "In Norway, Vidkun Quisling's collaborationist party used the cross it attributed to Saint Olaf, the Viking-age king. "
        "In 1944, it raised a stone monolith at Stiklestad, the battlefield where Olaf fell, "
        "and held its open-air rallies there.",
     "C17 (Nasjonal Samling: sun cross 'of St Olaf'; Stiklestad monolith unveiled 29 July 1944 — Sørensen 2022)")
beat(5, "In May 1945, after liberation, the monolith was pulled down and buried where it fell. "
        "It is still in the ground. Some have proposed digging it up as a warning. "
        "Others fear it would become a beacon for right-wing extremists.",
     "C17 (Sørensen, European Review 2022: torn down and buried, May 1945; debate on unearthing)")
beat(5, "In York, memory took a friendlier turn. From 1976 to 1981, archaeologists at Coppergate uncovered the houses, "
        "workshops and backyards of the Viking town of Jórvík. "
        "In 1984, a museum opened on the site, with time cars that carried visitors through reconstructed streets, sounds and smells.",
     "C18 (Jorvik: Coppergate dig 1976–81, opened April 1984, time capsule cars, sounds and smells)")
beat(5, "There is a twist. The most famous helmet from the dig was found in 1982, in a pit beside the site. "
        "It is not Viking at all. It is Anglo-Saxon, made in the eighth century, before the great army reached York.",
     "C18 (Coppergate Helmet: 8th-century Anglo-Saxon, found May 1982)")

# ======================================================================= VI · WHAT FITS NEITHER
beat(6, "The historical record is more complicated than either memory. Take Ireland. "
        "The Viking camp at Dublin became the most important Viking town in Ireland. "
        "Its Norse king, Sigtrygg Silkbeard, went on pilgrimage to Rome, and Christ Church Cathedral was founded under his rule.",
     "C7 (Kingdom of Dublin; History Ireland; Christ Church Cathedral founded under Sitric, early 11th century)")
beat(6, "On Good Friday 1014, at Clontarf, Brian Boru's army defeated the men of Leinster, the Dublin Norse and their allies from overseas. "
        "Brian was killed. Later nationalists remembered it as Ireland against the foreigners, "
        "and in 1843 Daniel O'Connell planned a mass meeting there.",
     "C8 (Clontarf 23 Apr 1014; Downham, History Ireland 2005; O'Connell 1843)")
beat(6, "In 1938, the historian John Ryan argued that it was really a Leinster rebellion with Dublin allies, "
        "and that there were probably Vikings on both sides. Seán Duffy has since pushed back: the medieval sources agree it was a victory, "
        "won against a great Scandinavian fleet. The debate goes on.",
     "C8 (Ryan 1938; Duffy, Irish Times 2014; Downham)")
beat(6, "And in 1978, when Dublin's council planned offices on the Viking town at Wood Quay, "
        "about twenty thousand people marched to save it. Dubliners were marching for the town of the invaders.",
     "C9 (Wood Quay: 'Save Wood Quay' march, 23 Sept 1978, ~20,000)")
beat(6, "Now, the coins. Around the year 900, within a generation of Edmund's death, "
        "moneyers in the Viking-ruled east of England struck silver pennies in his honour. They read: O Saint Edmund the king. "
        "The army's heirs were honouring the king it had killed. To me, that is the most surprising object in this story.",
     "C10 (St Edmund memorial coinage c. 895–910, 'SCE EADMVND REX'; PAS records)")
beat(6, "At Gosforth in Cumbria, a tenth-century stone cross carries the Crucifixion and scenes from Norse myth on the same shaft. "
        "And the genes? A large study in 2015 found no obvious genetic signature of the Danish settlers. "
        "Ancient DNA published in 2020 found a major influx of Danish ancestry into England. The scientists are still arguing.",
     "C21 (Gosforth Cross); C11 (Leslie 2015 via Wellcome; Kershaw & Røyrvik 2016; Margaryan 2020)")
beat(6, "Even the Shetland festival has a shorter history than it looks. Its organisers' own history says the name dates from around 1870. "
        "The first Viking galley appeared in the late 1880s, and the chief guizer, the Jarl, only in 1906. "
        "Since 2023, women can march in the squads too.",
     "C3 (Up Helly Aa official history, Brian Smith: name c. 1870, galley late 1880s, Guizer Jarl 1906, no gender restrictions from 2023; wiki: first galley 1889)")
beat(6, "And the newest memory? Heavy metal bands took up Viking themes in the late 1980s. "
        "In 2013, a television drama made Vikings famous all over again. It was filmed in Ireland.",
     "C19 (Viking metal: Bathory, Blood Fire Death, 1988; Vikings, History, 3 March 2013, filmed in County Wicklow)")

# ======================================================================= VII · RAIDERS AND SETTLERS
beat(7, "So were the Vikings raiders or settlers? [pause 1s] The evidence says both, often the same people in the same lifetime. "
        "They burned monasteries and they ploughed fields. They took slaves and they minted coins for a Christian saint.",
     "C1, C2, C5, C10; interpretation")
beat(7, "Each memory took from them what it needed. Churchmen needed a punishment for sin. Small nations needed founders. "
        "A Victorian empire needed seafaring ancestors, a dictatorship needed a race, and a modern city needed visitors. "
        "I think the helmet with horns says it best: everyone added something the Vikings never wore.",
     "interpretation (series bible §2); host reflection; C16")
beat(7, "Think of Alcuin, blaming his own people's haircuts, and of the torches in Lerwick, singing a longship into flames. "
        "[pause 1s] The past happened once. Its meaning did not.",
     "C1, C3; series tagline", writer_note="Slow down for the tagline.")
beat(7, "Next time: Genghis Khan, and why Mongolia and China remember him so differently. "
        "Tell me in the comments: when you first heard about the Vikings, were they raiders, explorers or ancestors?",
     "series plan Ep 8")
