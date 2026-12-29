# -*- coding: utf-8 -*-
"""Why Do Greece and Turkey Remember the Fall of Constantinople So Differently?
(Mazda Podcast · One Past, Two Memories, Ep 4) — SOURCE OF THE NARRATION.

Series bible: playlists/one-past-two-memories.md. Documentary voice, ~145 wpm. Every claim → a C-number in
../FACT-AUDIT.md. Never "the Greeks remember" / "Turks believe": each memory is named by its source group (Ottoman
chroniclers, Greek historians of 1453, folk legend, a prime minister, a party, a municipality, a court, a novelist).

Formula: I one morning, two words + question 0:00–1:15 · II fifty-three days 1:15–3:00 · III the conquest 3:00–5:00 ·
IV the fall 5:00–7:00 · V how the memories were made 7:00–9:30 · VI what fits neither 9:30–11:30 · VII the insight 11:30–13:00.

Open loops and where they are paid:
  "conquest or fall: two words" (b1–b2)           → b11–b12 (Fetih, the prophecy), b16 (Halosis, lament), b37 (closing image)
  "Tuesday" (b2)                                   → b8 (the assault began on Tuesday 29 May), b18 (the day kept the wound open)
  "the emperor nobody saw die" (b3)               → b9 (no surviving eyewitness), b17 (the Marble Emperor)
  "what each memory leaves out" (b3)              → b28–b33 (Christian troops on both sides, Notaras, Critobulus, Gennadios,
                                                   the Romans, 1955), gathered at b36

Pronunciation: Palaiologos (pah-lay-OL-oh-gos) · Mehmed (MEH-med) · Fetih (feh-TEE) · Halosis (AH-lo-sis) ·
Critobulus (kri-TOB-oo-lus) · Gennadios (yen-AH-dee-os) · Mystras (mees-TRAHS) · Kolettis (ko-LET-tees) · Ulubatlı (oo-loo-baht-LUH).
"""

CHAPTERS = [
    {"title": "ONE MORNING, TWO WORDS", "short": "One morning, two words", "image": "img/c-walls.jpg"},
    {"title": "FIFTY-THREE DAYS", "short": "Fifty-three days", "image": "img/c-tavernier.jpg"},
    {"title": "THE CONQUEST", "short": "The conquest", "image": "img/c-mehmed.jpg"},
    {"title": "THE FALL", "short": "The fall", "image": "img/c-constantine.jpg"},
    {"title": "ONE BUILDING, THREE LIVES", "short": "One building, three lives", "image": "img/c-sophia.jpg"},
    {"title": "WHAT FITS NEITHER", "short": "What fits neither story", "image": "img/c-sophia-dome.jpg"},
    {"title": "THE CITY OF TWO NAMES", "short": "The city of two names", "image": "img/c-sophia2.jpg"},
]

B = []


def beat(act, say, source, **f):
    tpl = "viral_podcast" if len(B) % 2 == 0 else "photo_beat"
    f["source"] = source
    B.append((act, tpl, say, f))


# ======================================================================= I · ONE MORNING, TWO WORDS
beat(1, "Every year on the twenty-ninth of May, Istanbul celebrates. Bands in Ottoman dress march along the old land walls, "
        "and actors re-enact the moment the city was taken. [pause 1s] "
        "On the same day, in a ruined Byzantine town in southern Greece, a memorial service is held for the last emperor.",
     "C1 (29 May in Istanbul; Palaiologeia at Mystras)", writer_note="Cold open. No greeting.")
beat(1, "In Turkish, that morning in 1453 is called the Fetih, the conquest. In Greek it is the Halosis, the capture, the fall. "
        "And in Greek folk tradition, Tuesday has been an unlucky day ever since, because the city fell on a Tuesday.",
     "C2 (names; Tuesday)")
beat(1, "One morning, two words, and an emperor nobody saw die. [pause 1s] "
        "How did the same event become a triumph in one memory and a lament in the other? "
        "And what does each memory need to leave out?",
     "series question")

# ======================================================================= II · FIFTY-THREE DAYS
beat(2, "Start with what happened. By 1453, the empire that still called itself Roman was little more than one great city and a few scattered lands, "
        "surrounded by Ottoman territory. Its emperor was Constantine the Eleventh. "
        "Against him came Sultan Mehmed the Second, just twenty-one years old.",
     "C3 (Byzantine Empire; Mehmed born 1432)")
beat(2, "The siege began on the sixth of April. Mehmed brought enormous cannon. One of them was made by a Hungarian founder named Orban, "
        "who had first offered his services to the emperor, and was turned away because the emperor could not afford him.",
     "C4 (siege; Orban)")
beat(2, "A great chain closed the city's harbour, the Golden Horn. So on the twenty-second of April, "
        "Mehmed had a road of greased logs laid over the hill behind Galata, and dragged his ships overland, into the harbour behind the chain. "
        "It threatened the city's supplies from the Genoese colony across the water.",
     "C4 (ships overland, 22 April)")
beat(2, "Inside the walls, perhaps eight thousand defenders, among them Venetians and Genoese under the soldier Giovanni Giustiniani. "
        "Outside, an army many times larger. Modern estimates vary, and some writers of the time gave numbers far beyond belief.",
     "C4 (strengths)")
beat(2, "Shortly after midnight on Tuesday, the twenty-ninth of May, the final assault began. Giustiniani was wounded and carried from the walls. "
        "By morning the Ottoman troops were inside the city.",
     "C4 (final assault)")
beat(2, "Constantine died that day, almost certainly fighting. But no surviving eyewitness saw how. [pause 1s] "
        "The city was plundered for three days. Thousands of its people were enslaved. "
        "Then Mehmed rode to the great church of Hagia Sophia, and it became a mosque.",
     "C4, C5 (Constantine's death; plunder; Hagia Sophia)")
beat(2, "Inside, according to a story told of that day, the sultan saw a soldier hacking at the marble floor, "
        "and struck him down. The buildings of the city, he said, belonged to him. [pause 1s] "
        "Mehmed had not come to destroy a capital. He had come to make it his own.",
     "C5 (Mehmed in Hagia Sophia)")

# ======================================================================= III · THE CONQUEST
beat(3, "The first memory is the one told in Istanbul on the twenty-ninth of May. "
        "Mehmed became Fatih, the Conqueror. To Ottoman writers, this was not an ending. "
        "It was the opening of a capital, and the beginning of an empire that would last for centuries.",
     "C6 (Fatih; Ottoman chroniclers)")
beat(3, "It also had a religious meaning. Some Muslim scholars read a saying attributed to the Prophet, preserved in an early collection, "
        "as a prophecy that Constantinople would be taken, and its conqueror praised. "
        "Mehmed's sheikh, Akshamsaddin, was said to have found the grave of a companion of the Prophet below the walls, where a great mosque now stands.",
     "C6 (hadith in Musnad Ahmad; Abu Ayyub)")
beat(3, "And it had a political meaning. Mehmed took the title Kayser-i Rum: Caesar of Rome. "
        "In his eyes he had not abolished the Roman Empire. He had inherited it.",
     "C7 (Kayser-i Rum)")
beat(3, "Later heroes were added. In Turkish tradition, a soldier named Ulubatlı Hasan was the first to plant the Ottoman banner on the walls, "
        "and fell with twenty-seven arrows in his body. "
        "In 1953, a newspaper columnist compared him to the Turkish soldiers then fighting in Korea. The hero kept being put to new uses.",
     "C8 (Ulubatlı Hasan)")
beat(3, "But the modern Turkish Republic held this memory at arm's length at first. "
        "In 1923 its capital moved to Ankara. Its official national days were drawn from Atatürk's struggle and life. "
        "The twenty-ninth of May was never made a public holiday.",
     "C9 (Ankara 1923; Çınar 2001)")

# ======================================================================= IV · THE FALL
beat(4, "But there is another side to this story. [pause 1s] "
        "For Greek-speaking Christians, the same morning became the Halosis, the fall of the City. "
        "Scholars who fled to Italy wrote laments for it, and for an emperor they compared to the heroes of antiquity.",
     "C10 (Halosis; Andronikos Kallistos' Monodia)")
beat(4, "Folk legend refused to let it end. One story says two priests, saying the liturgy in Hagia Sophia as the soldiers broke in, "
        "vanished into its walls, and will appear again on the day the City returns to Christian hands. "
        "Another says an angel turned the emperor to marble, and hid him in a cave near the Golden Gate, where he waits.",
     "C11 (legends: the priests; the Marble Emperor)")
beat(4, "Historians note that most of these legends grew up later, with little support in the accounts of the siege. "
        "But they show what the memory was for: a loss that was never accepted as final. "
        "Even the day of the week kept the wound open.",
     "C11, C2")
beat(4, "In the nineteenth century, after Greek independence, that hope became politics. "
        "In 1844, Prime Minister Ioannis Kolettis told the National Assembly: "
        "Athens is the capital of the kingdom. Constantinople is the great capital, the dream and hope of all Greeks.",
     "C12 (Megali Idea; Kolettis 1844)")
beat(4, "That Great Idea shaped Greek politics for decades. It ended in defeat in Anatolia in 1922, "
        "and the exchange of populations between Greece and Turkey a year later. [pause 1s] "
        "What remains is commemoration. At Mystras, where Constantine ruled before he became emperor, an annual service has been held since at least 1966. "
        "In 2021, the President of Greece laid a wreath at his statue.",
     "C12, C13 (Megali Idea's end; Palaiologeia; 2021 wreath)")

# ======================================================================= V · ONE BUILDING, THREE LIVES
beat(5, "And this is where the two accounts collide: in one building. "
        "Hagia Sophia was a church for nine hundred years, and a mosque for almost five hundred. "
        "In 1934, the government of the new Republic decided to make it a museum, and it opened as one the next year.",
     "C14 (Hagia Sophia: 1453 mosque; 1934 decision; 1935 museum)")
beat(5, "For decades, it was the most visited monument in Turkey, and a symbol of a secular state. "
        "Then in July 2020, Turkey's highest administrative court annulled the 1934 decision, "
        "and two weeks later Friday prayers were held there for the first time in eighty-six years.",
     "C14 (2020)")
beat(5, "Greece's government condemned the decision. The Ecumenical Patriarch said it would disappoint millions of Christians. "
        "But the argument also ran through Turkey itself. The Nobel-prize-winning novelist Orhan Pamuk denounced it. "
        "A leading opposition politician supported it, as a matter of national sovereignty.",
     "C14 (reactions: Greece; Patriarch Bartholomew; Pamuk; İnce)")
beat(5, "The meaning of the twenty-ninth of May has moved with Turkish politics. "
        "In 1953, on the five hundredth anniversary, Turkey had just joined NATO beside Greece. "
        "The government played the celebrations down, and the defeated enemy was called the Byzantines, never the Greeks.",
     "C15 (1953; Danforth)")
beat(5, "The opposition attacked the government for being too timid. [pause 1s] "
        "Decades later, under a mayor of Istanbul named Recep Tayyip Erdoğan, the celebrations grew larger every year. "
        "In 2009 a museum opened with a vast panorama of the siege.",
     "C15, C16 (1994 municipality; Panorama 1453)")
beat(5, "In 2022, Turkey's Defence Ministry marked the anniversary with a message aimed across the Aegean: "
        "to look at Istanbul and dream of Rome or Byzantium, it said, is a delusion. [pause 1s] "
        "Five and a half centuries on, the conquest was still being used as an argument.",
     "C15 (2022 tweet)")
beat(5, "In Greece, the anniversary is lamented rather than celebrated, and quietly. "
        "The national day is the twenty-fifth of March, the start of the War of Independence. "
        "And for many, the loss of 1453 is now remembered alongside a later one: Asia Minor, in 1922.",
     "C12, C20 (25 March; 1922 — interpretation)")

# ======================================================================= VI · WHAT FITS NEITHER
beat(6, "The historical record is more complicated than either memory. [pause 1s] "
        "When the final assault began, the first troops to attack the walls were the Christian soldiers of the Ottoman army. "
        "And among the defenders were Catholic Italians, whom many Orthodox in the city distrusted.",
     "C4 (Christian troops attacked first; Italians)")
beat(6, "The City was divided over a union with the Roman Catholic Church, agreed at Florence in 1439. "
        "A Greek historian later put a famous line in the mouth of the minister Loukas Notaras: "
        "better the Turkish turban in the City than the Latin mitre. Historians doubt he ever said it.",
     "C17 (Notaras; Doukas)")
beat(6, "A history of Mehmed's reign was written in Greek by Michael Critobulus, an island notable who served the sultan. "
        "He dedicated it to Mehmed, mourned the fall, and called the change of power the will of God.",
     "C18 (Critobulus)")
beat(6, "Months after the conquest, Mehmed chose a new Orthodox patriarch, the monk Gennadios, and the Church survived under Ottoman rule. "
        "Another Greek scholar, George of Trebizond, wrote: No one can doubt that he is emperor of the Romans.",
     "C7, C19 (Gennadios; George of Trebizond)")
beat(6, "Even the word Byzantine is a later invention. The people of the City called themselves Romans. "
        "Under Ottoman rule, Orthodox Christians were still called Rum, Romans. [pause 1s] "
        "Both memories turned a story about Romans into a story about Greeks and Turks.",
     "C3, C7 (the name 'Byzantine'; Rum)")
beat(6, "And the ideal of the tolerant conqueror has been tested in the modern city. In September 1955, a pogrom struck Istanbul's Greek "
        "and other non-Muslim residents, destroying shops and churches. "
        "The young journalist Bülent Ecevit, later prime minister, wrote a column titled: Fatih, forgive us.",
     "C15 (1955 pogrom; Ecevit)")

# ======================================================================= VII · THE CITY OF TWO NAMES
beat(7, "So which memory is true? Both events are real. A great city was conquered by a young sultan who meant to rule it as an emperor. "
        "And a thousand-year-old Christian capital fell, its people enslaved, its emperor killed.",
     "C4, C5, C7")
beat(7, "The Ottoman and Turkish memory kept the opening, and the new beginning. "
        "The Greek memory kept the wound, and the hope of return. "
        "Each was shaped later, by empire, nation, faith and politics, into a story that says who we are.",
     "interpretation (series bible §2)")
beat(7, "What both leave out is the in-between: the Christians in the sultan's army, the Greek who wrote for Mehmed, "
        "the Church that carried on, and the Romans who were neither yet Greeks nor Turks in the modern sense.",
     "C4, C18, C19, C3")
beat(7, "Think of the twenty-ninth of May: fireworks over the walls in Istanbul, a quiet service in Mystras. [pause 1s] "
        "The past happened once. Its meaning did not.",
     "C1; series tagline", writer_note="Slow down for the tagline.")
beat(7, "Next time: the Vietnam War, and why it is remembered so differently in America and in Vietnam. "
        "Tell me in the comments: in your school, was 1453 a conquest, or a fall?",
     "series plan Ep 5")
