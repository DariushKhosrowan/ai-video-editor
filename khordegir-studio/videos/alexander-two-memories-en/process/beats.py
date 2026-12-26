# -*- coding: utf-8 -*-
"""Why Do Persian and Greek Histories Tell Different Stories About Alexander the Great?
(Mazda Podcast · One Past, Two Memories, Ep 1) — SOURCE OF THE NARRATION.

Series bible: playlists/one-past-two-memories.md. Documentary voice, ~145 wpm, cinematic historical inquiry
(intrigue → discovery → tension → understanding → reflection). No greeting before the contradiction. Every claim → an
F-number in ../FACT-AUDIT.md. Never "the Greeks believe" / "the Iranians believe": each memory is named by its source group
(Greek writers of the Roman era, Zoroastrian priestly texts, Persian epic poets, a 20th-century state, a tour guide's script).

Formula (target times at 145 wpm):  I contradiction + question 0:00–1:15 · II what happened 1:15–3:00 · III the Greek
writers 3:00–5:00 · IV the Zoroastrian priests 5:00–7:00 · V how the memories formed (Iskandar of the poets; modern
states) 7:00–9:30 · VI what complicates both 9:30–11:30 · VII the insight 11:30–13:00.

Open loops and where they are paid:
  "his story begins somewhere very different" (b1)       → b11–b13 (the accursed Alexander of the priests)
  "a statue of Xerxes, lying on the floor" (b4)          → b6 (what he did and did not do) and b27 (the closing image)
  "the same poets would make him a Persian prince" (b13) → b15–b17 (Iskandar, son of Darab)
  "a witness neither side quotes" (b19)                  → b22–b23 (the Babylonian diary)
  "why the fire is the hinge" (b5)                       → b7, b24 (Briant: the fire made legitimacy impossible)

Pronunciation: Arda Wiraz (AR-dah vee-RAHZ) · Istakhr (iss-TAKH-r) · Darab (dah-RAAB) · Nizami (nee-ZAH-mee) ·
Iskandar (iss-kan-DAR) · Esagila (eh-sah-GEE-lah) · Gaugamela (gow-gah-MEE-lah) · Shahnameh (shah-nah-MEH).

One entry per beat: (act, template, say, fields). gen_en.py turns this into ../video.yaml, ../script.md, ../prompter/.
"""

CHAPTERS = [
    {"title": "THE GREAT?", "short": "The Great?", "image": "img/a-bust.jpg"},
    {"title": "FIRE ON THE TERRACE", "short": "Fire on the terrace", "image": "img/pp-terrace.jpg"},
    {"title": "THE GREEK MEMORY", "short": "The Greek memory", "image": "img/g-codex.jpg"},
    {"title": "THE ACCURSED", "short": "The accursed", "image": "img/z-fire.jpg"},
    {"title": "ISKANDAR", "short": "Iskandar, son of Darab", "image": "img/n-enthroned.jpg"},
    {"title": "WHAT THE CLAY SAYS", "short": "What the clay says", "image": "img/b-diary.jpg"},
    {"title": "ONE MAN, MANY MEMORIES", "short": "One man, many memories", "image": "img/c-tomb.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, say, source, **f):
    tpl = "viral_podcast" if len(B) % 2 == 0 else "photo_beat"
    f["source"] = source
    B.append((act, tpl, say, f))


# ======================================================================= I · THE GREAT?  (0:00–1:15)
beat(1, "History has given Alexander one of its most extraordinary titles: the Great. [pause 1s] "
        "But history is not remembered from only one side of a conquest. "
        "For the people whose empire he defeated, his story begins somewhere very different. "
        "And the more closely we examine the sources, the more complicated both memories become.",
     "owner's suggested opening (series brief)", writer_note="Cold open. No greeting. Measured, curious; land 'the Great'.")
beat(1, "Walk through the ruins of Persepolis today, and, as one historian of Iran puts it, a visitor is told three things. "
        "Darius built it. Xerxes embellished it. And that man destroyed it. [pause 1s] "
        "That man is Alexander. Not great. Just: that man.",
     "F1 (Ansari, BBC 2012)")
beat(1, "Older still, in a Zoroastrian priestly book, he has another title altogether: the accursed Alexander. [pause 1s] "
        "So how does one person become a hero in one tradition, and a curse in another? "
        "And what happens when the two memories begin to borrow from each other?",
     "F2, F18 (Arda Wiraz Namag 1)")

# ======================================================================= II · FIRE ON THE TERRACE  (1:15–3:00)
beat(2, "Start with what we can actually establish. In 334 BC, Alexander of Macedon crossed into Asia with a Macedonian and Greek army. "
        "He beat the Persian satraps at the Granicus, and the Great King Darius the Third himself at Issus, in 333. "
        "On the first of October 331, at Gaugamela, he beat Darius again.",
     "F3 (Briant, Iranica)")
beat(2, "Babylon and Susa opened their gates. In the depth of winter he forced the mountain passes into Persis, "
        "the Persian heartland, and reached Persepolis. "
        "Plutarch says the treasure there took ten thousand pairs of mules and five thousand camels to carry away. [pause 1s] "
        "And he records a strange moment. Inside the palace, Alexander came upon a great statue of Xerxes, knocked to the floor.",
     "F3, F4 (Plutarch, Alexander 37)")
beat(2, "He stood over it, Plutarch says, and spoke to it as if it were alive. "
        "Should he leave it lying there, for invading Greece? Or raise it up again, for its greatness in other things? "
        "He stood a long time in silence. Then he walked on. [pause 1s] "
        "Keep that image. It is this whole story in a single gesture.",
     "F4 (Plutarch, Alexander 37.5)")
beat(2, "In the spring of 330, the palaces burned. [pause 1s] "
        "Here the two oldest accounts already disagree. "
        "Arrian, writing in the second century AD from earlier histories, says it was a decision. "
        "His general Parmenion urged him not to destroy what was now his own property. "
        "Alexander answered that this was revenge, for the Persians who had burned Athens and its temples a century and a half before.",
     "F3, F5 (Arrian 3.18)")
beat(2, "Plutarch tells a different story: a drinking party, an Athenian woman named Thaïs, a torch passed from hand to hand. "
        "Even he adds that some writers called it premeditated, and that Alexander soon regretted it and ordered the fire put out. [pause 1s] "
        "Arrian adds his own verdict: he did not think Alexander acted wisely.",
     "F5, F6 (Plutarch 38; Arrian 3.18)")
beat(2, "Then, that summer, Darius was murdered, not by Alexander, but by his own satrap, Bessus. "
        "Alexander covered the dying king's body with his own cloak, Plutarch says, and sent it to be buried among the Persian kings. "
        "From here, two stories begin to grow from the same few months.",
     "F3, F8 (Plutarch 43; Arrian 3.22)")

# ======================================================================= III · THE GREEK MEMORY  (3:00–5:00)
beat(3, "The first memory is the one most of us inherited. [pause 1s] "
        "But it helps to know where it comes from. Almost nothing written in Alexander's own lifetime survives. "
        "The accounts we read were written under the Roman Empire, centuries later, by Greek authors like Arrian and Plutarch, "
        "working from histories that are now lost.",
     "F15 (Livius; Arrian)")
beat(3, "And those writers inherited a much older Greek argument about Persia. "
        "It was never one opinion. Herodotus, a century before Alexander, recorded with evident respect how Persian boys were raised: "
        "to ride, to shoot, and to speak the truth. "
        "Xenophon wrote a whole admiring book about Cyrus the Great as the model of a ruler.",
     "F12, F14 (Herodotus 1.136; Xenophon, Cyropaedia)")
beat(3, "Others went the opposite way. The Athenian orator Isocrates told his audience that most Persians were "
        "a mob without discipline, trained more for servitude than the slaves in Athens. [pause 1s] "
        "Admiration and contempt, side by side. "
        "Alexander's war could be told as the answer to either one: revenge on an old enemy, or the inheritance of a great empire.",
     "F13 (Isocrates, Panegyricus 150)")
beat(3, "Plutarch chose the grandest version. In an essay on Alexander's fortune, he claims Alexander taught the peoples of Asia "
        "to farm, to honour marriage, and even taught the Persians to revere their mothers. [pause 1s] "
        "It is a civilising myth. It tells us far more about Plutarch's world than about Persia.",
     "F15 (Plutarch, On the Fortune of Alexander 328)")
beat(3, "Later Greek tradition kept him alive in other ways. In a folk tale told around the Aegean, "
        "his sister becomes a mermaid who stops ships to ask, Is King Alexander alive? "
        "The only safe answer: he lives, and reigns, and conquers the world. "
        "And in the modern Greek state, his name became part of a national argument, about who may claim Macedonia at all.",
     "F16, F17 (Taietti 2017; Prespa Agreement art. 7)")

# ======================================================================= IV · THE ACCURSED  (5:00–7:00)
beat(4, "But there is another side to this story. [pause 1s] "
        "In the Middle Persian books of the Zoroastrian priests, copied down in the ninth and tenth centuries AD, "
        "Alexander is gizistag: accursed. "
        "He is called Alexander the Roman, as if he came from Byzantium, the enemy those priests actually knew.",
     "F18, F19 (Iranica, Kreyenbroek & Kotwal; Zoroastrianism i)")
beat(4, "The Book of Arda Wiraz begins with him. "
        "The Evil Spirit, it says, sent the accursed Alexander to Iran, with cruelty, war and devastation. "
        "He killed the ruler of Iran. And the whole of the sacred Avesta, written on prepared ox-hides in golden ink "
        "and kept in a fortress of archives at Istakhr, he carried off and burned.",
     "F2, F18 (Arda Wiraz Namag 1.1–7)")
beat(4, "Another priestly text, the Bundahishn, says he quenched many fires, the sacred fires of the temples, "
        "and divided Iran among ninety petty lords. [pause 1s] "
        "In this telling he is not a general at all. He belongs with the great demons of Iranian legend, "
        "a destroyer sent to break a perfect age.",
     "F18 (Bundahishn 33; Iranica)")
beat(4, "Is it true? The historical record is more complicated. "
        "Most scholars doubt that the whole Avesta existed then as one written book of twelve hundred ox-hides. "
        "Much of the tradition was carried in memory, recited, not read. "
        "And these texts were written down more than a thousand years after the fire.",
     "F18 (Iranica: scholarly scepticism)")
beat(4, "Their story also served a purpose. The Sasanian kings, who came to power in the third century AD, "
        "presented themselves as restorers of a faith that Alexander had scattered. "
        "A vanished golden age, a villain who ended it, and a new dynasty to put it right. "
        "The accursed Alexander helped make that case.",
     "F18 (Iranica: Tansar letter, Sasanian legitimacy)")

# ======================================================================= V · ISKANDAR  (7:00–9:30)
beat(5, "And this is where the two accounts begin to diverge, and then, strangely, to merge. "
        "Because the same Sasanian world also told a second Alexander story, a heroic one, "
        "drawn from the Greek Alexander Romance that travelled across Asia in Syriac and other languages.",
     "F21 (Iranica, Eskandar-nama; Kreyenbroek & Kotwal)")
beat(5, "Around the year 1010, the poet Ferdowsi finished the Shahnameh, the Book of Kings. "
        "In it, Iskandar is not a foreigner. He is the son of the Persian king Darab and a Macedonian princess, "
        "which makes him the half-brother of Dara, the last king he defeats.",
     "F20 (Iranica, Eskandar-nama)")
beat(5, "As Dara dies, he asks Iskandar to marry his daughter, Roshanak, and to protect the faith. "
        "Iskandar punishes the assassins and takes the throne, a Persian heir and not a conqueror. [pause 1s] "
        "And one event is simply missing. Ferdowsi says nothing about the burning of Persepolis.",
     "F20 (Iranica, Eskandar-nama)")
beat(5, "Two centuries later, the poet Nizami went further. In his Iskandarnameh, Iskandar is a world conqueror, "
        "then a philosopher who debates the sages of Greece, then a prophet sent to call the world to one God. "
        "Persian tellers usually identified him with Dhu'l-Qarnayn, the Two-Horned one of the Qur'an. [pause 1s] "
        "In Nizami's version, he even destroys the fire temples, as a hero.",
     "F22 (Iranica, Eskandar-nama; Qur'an 18:83)")
beat(5, "So within Persian tradition itself, there are at least two Alexanders: the accursed destroyer of the priests, "
        "and the half-Persian king of the poets. "
        "The modern story of a simple Greek hero and a simple Persian villain leaves out both.",
     "F21 (Iranica)")
beat(5, "The modern memories have their own history. "
        "For centuries, Persepolis was known in Iran as Takht-e Jamshid, the Throne of Jamshid, a legendary king. "
        "The Achaemenid kings who built it had largely faded from Persian historical writing. "
        "They were re-established in the nineteenth century, partly through European travellers reading Greek and biblical texts.",
     "F24 (Wikipedia, Persepolis; Imanpour 2015)")
beat(5, "In the twentieth century, the Pahlavi state put that recovered empire at the centre of national identity, "
        "and in 1971 it staged a celebration of two and a half thousand years of the Persian Empire, at Persepolis. [pause 1s] "
        "In that narrative, the ruins became a monument to a great empire, and to the man who burned it.",
     "F25 (Wikipedia, Persepolis; Iranica, Historiography ix)")

# ======================================================================= VI · WHAT THE CLAY SAYS  (9:30–11:30)
beat(6, "So, two memories, each shaped by later needs. Is there a witness neither side usually quotes? "
        "There is. In Babylon, astronomers of the temple of Esagila kept a diary of the sky, night by night, "
        "and they wrote down the news as well.",
     "F26 (Livius; BM 36761)")
beat(6, "On their clay tablet for 331 BC, the battle of Gaugamela appears in a few broken lines. "
        "They call Alexander the king of the world. "
        "And they say Darius's troops deserted him, the reverse of the Greek story, in which Darius runs.",
     "F26 (Astronomical Diary, Livius)")
beat(6, "Then a message to Babylon, in Alexander's name: Into your houses I shall not enter. [pause 1s] "
        "To these writers, he was neither hero nor demon. He was the next king, to be recorded, managed and survived.",
     "F26 (Livius)")
beat(6, "And Alexander himself was trying to become exactly that. "
        "After Darius died, he took up Persian royal dress and court ceremony, and presented himself as the avenger of the murdered king. "
        "He appointed Persian nobles as governors. "
        "At Susa he married a daughter of Darius, and some eighty of his officers married Persian and Median noblewomen in one ceremony.",
     "F9, F11 (Briant, Iranica; Arrian 7.4)")
beat(6, "At Pasargadae, he found the tomb of Cyrus the Great plundered, and was grieved. "
        "He ordered it restored and sealed. [pause 1s] "
        "The historian Pierre Briant called him, in many ways, the last of the Achaemenids. "
        "But Briant also argues that the fire at Persepolis made that claim almost impossible to sell.",
     "F9, F10 (Arrian 6.29; Briant, Iranica)")

# ======================================================================= VII · ONE MAN, MANY MEMORIES  (11:30–13:00)
beat(7, "So which Alexander is real? [pause 1s] "
        "The evidence says: a ruthless conqueror, who burned the palace of the kings, "
        "and who then tried, very hard, to become one of them. "
        "Each memory kept one half of that and let the other half go.",
     "F5, F9, F10, F11")
beat(7, "Greek writers kept the conqueror and the civiliser. The Zoroastrian priests kept the destroyer. "
        "The Persian poets kept the heir, and quietly left out the fire. "
        "Modern states chose the version that fitted the nation they were building.",
     "F15, F18, F20, F24, F25")
beat(7, "Think back to that statue of Xerxes on the palace floor. "
        "Leave it lying there, or raise it up? [pause 1s] "
        "Every memory of Alexander has been asking his question about him ever since. "
        "The past happened once. Its meaning did not.",
     "F4; series tagline", writer_note="The resonant line. Slow down for the tagline.")
beat(7, "That is the idea behind this series. "
        "Next time: the British Empire, and why it is remembered so differently in Britain and in India. "
        "Tell me in the comments: which Alexander did you learn about at school?",
     "series plan Ep 2")
