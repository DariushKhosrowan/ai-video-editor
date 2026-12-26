# -*- coding: utf-8 -*-
"""What Was a Day Like at Persepolis? (Mazda Podcast · A Day in the Ancient World, Ep 3) — SOURCE OF THE NARRATION.

Calm format (PRINCIPLES.md → "Mazda Podcast channel theme" + "Series: A Day in the Ancient World", hook rules §4b of the
series plan): ~110 wpm, short even sentences, marked pauses, no gore, never mentions sleep.
Owner direction (2026-12-24): story craft of the history videos that broke out (Johnny Harris, Fall of Civilizations,
Kurzgesagt, OverSimplified, top "a day in the life" videos): a vivid true human moment first, a burning question inside 15 s,
a payoff promise, open loops that are PAID OFF later (never left hanging), named people with stakes, escalation (the ration
→ the man who signs for everything → the road → the women of the tablets and the meaning of the birth payments as the
climax), surprising verified numbers, a gentle question or reveal every 60–90 s, and a resonant last line. Told in the calm
voice: questions asked softly, no hype words, no shock.
Shape (distinct from Eps 1, 2, 6): opens on a single clay pay slip (PF 1224, the Ionian mothers), then reads the empire
"from the bottom up" through its paperwork; the guide is not one person but the clerk's ledger, with Parnakka (the director)
as the named power and Irdabama / Irtashduna as the women at the top.
Open loops and where they are paid:  "why would a clerk count a birth?" + "that difference" (b2) → b26–b28 ·
"hold on to that name, Irdabama" (b9) → b24 · "who decided all of this?" (b12) → b13–b17 · "who were they?" (b23) → b24–b28.

Anchor source: the Persepolis Fortification Archive (Elamite tablets, 509–493 BC), read in R. T. Hallock's edition
(OIP 92, 1969): PF 1224 (Ionian mothers), PF 849 (Irdabama's workers, via Brosius), PF 2067 (Parnakka's new seal),
PF 1318 (Abbatema from India), PF 1550 (a woman escorted to Kandahar), PF 1795 (wine for Irtashduna), Fort. 1383
(Parnakka's daily flour). Every fact is logged in ../FACT-AUDIT.md (F-numbers below point there).

One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "TWENTY-THREE MOTHERS", "short": "Twenty-three mothers", "image": "img/pp-tablet-oi.jpg"},
    {"title": "THE TERRACE AT FIRST LIGHT", "short": "The terrace at first light", "image": "img/pp-terrace.jpg"},
    {"title": "THE MAN WITH THE SEAL", "short": "The man with the seal", "image": "img/pp-tablet-seal.jpg"},
    {"title": "ON THE KING'S ROAD", "short": "On the king's road", "image": "img/pp-horse.jpg"},
    {"title": "THE WOMEN OF THE TABLETS", "short": "The women of the tablets", "image": "img/pp-columns.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, say, photo, **f):
    tpl = "viral_podcast" if len(B) % 2 == 0 else "photo_beat"
    f.setdefault("photo", photo)
    B.append((act, tpl, say, f))


PF = "Persepolis Fortification tablets, ed. Hallock, OIP 92 (1969)"

# ======================================================================= I · TWENTY-THREE MOTHERS
beat(1, "About two thousand five hundred years ago, in the last month of the year, twenty-three women at Persepolis had just given birth. [pause 1s] "
        "They were from Ionia, in the far west of the empire, and a clerk gave each of them an extra ration of grain. [pause 1s] "
        "How can we possibly know that? Because he pressed it into a tablet of clay. And that tablet still exists.",
     "img/pp-tablet-oi.jpg", writer_note="Cold open. Quiet, warm, a little wondering; let the pause sit before 'How can we possibly know that?'",
     source="F1 · PF 1224, " + PF)
beat(1, "Nine had sons, and each was given about twenty quarts of grain. "
        "Fourteen had daughters, and each was given half as much. [pause 1s] "
        "By the end of tonight, you'll know what everyone around them was paid, who signed for it, "
        "and why a clerk would write down a birth at all. And we'll come back to that difference.",
     "img/pp-tablet-2.jpg", writer_note="The payoff promise. Even and unhurried.", source="F1, F12")
beat(1, "Welcome to Mazda Podcast. Pour yourself something warm, and settle in. [pause 1s] "
        "Tonight we spend a day at Persepolis, in the south of modern Iran, in the reign of Darius the Great. Its own people called it Parsa. [pause 1s] "
        "Not through the eyes of kings, this time, but through their paperwork.",
     "img/pp-terrace.jpg", source="F2")
beat(1, "In March 1933, archaeologists from the University of Chicago were clearing a path at the north-east corner of the terrace. "
        "Inside the old fortification wall, they found two small rooms, their doorways bricked up in antiquity. [pause 1s] "
        "They were full of clay tablets.",
     "img/pp-schwarzenbach.jpg", source="F3")
beat(1, "Tens of thousands of them. They were packed in cotton into two thousand three hundred and fifty-three numbered boxes. [pause 1s] "
        "Most are written in Elamite, an old language of south-west Iran, and they date from 509 to 493 BC. [pause 1s] "
        "Almost all are about one thing. Food. Who received it, how much, and why.",
     "img/pp-tablet-box.jpg", source="F3")
beat(1, "That sounds dull. It isn't. [pause 1s] "
        "Because every ration has a name beside it, a place, a month, and often a reason. "
        "Put enough of them together, and a whole working day comes back.",
     "img/pp-tablet-marq.jpg", source="F3")

# ======================================================================= II · THE TERRACE AT FIRST LIGHT
beat(2, "So let's begin at first light, on the plain of Marvdasht. The great terrace rises against the mountain, "
        "and on it the halls of Darius are still going up. [pause 1s] "
        "Building began around 515 BC and went on under his son Xerxes and the kings after him.",
     "img/pp-veduta-met.jpg", source="F2")
beat(2, "Who builds a place like this? [pause 1s] The tablets call them kurtash: workers. "
        "They came from all over the empire: the tablets name Egyptians, Carians, Ionians, blacksmiths from Sardis. [pause 1s] "
        "On the stairs of the great hall, the peoples of the empire walk in stone. In the clay, we meet them month by month.",
     "img/pp-bearers.jpg", source="F4")
beat(2, "A real pay slip, from year twenty-two of Darius: grain for forty-three workers who belong to a woman called Irdabama. [pause 1s] "
        "Ten men, thirty quarts each a month. Eighteen women, twenty each. Children, from twenty-five quarts down to five. [pause 1s] "
        "Every person, counted. Hold on to that name, Irdabama.",
     "img/pp-tablet-seal.jpg", source="F5 · PF 849 (Brosius 2006)")
beat(2, "Thirty quarts a month comes to about one quart of grain a day, roughly a litre. [pause 1s] "
        "Sometimes there was wine or beer too, and now and then an extra day's ration, perhaps as a reward. "
        "Pay, here, was something you could eat.",
     "img/pp-hadish.jpg", source="F5, F6")
beat(2, "For unskilled work, women usually received about a third less than men. "
        "For skilled work, the historian Maria Brosius found, they could be paid the same. [pause 1s] "
        "And some work groups were led by a woman. She drew the highest ration on the list: "
        "fifty quarts of grain a month, thirty of wine, and a third of a sheep.",
     "img/pp-procession-met.jpg", source="F6")
beat(2, "A woman at the top of the pay list, two and a half thousand years ago. [pause 1s] "
        "But who decided all of this? Every ration needed an order, and every order needed a seal. "
        "And near the top of the whole system sat one man.",
     "img/pp-guards.jpg", writer_note="A soft question, not a cliffhanger; answered at once in the next beat.", source="F6")

# ======================================================================= III · THE MAN WITH THE SEAL
beat(3, "His name was Parnakka. [pause 1s] In the tablets he is the great director. "
        "Travellers carry his sealed papers, storehouses obey his letters, and his letters all begin the same way: "
        "Tell so-and-so. Parnakka speaks as follows.",
     "img/pp-face.jpg", source="F7")
beat(3, "He was paid in food too, but on another scale. [pause 1s] His allowance was about one hundred and eighty quarts of flour a day, "
        "and usually, it seems, two sheep a day. [pause 1s] He wasn't eating it all, of course. "
        "One tablet adds flour for three hundred of his boys, his staff.",
     "img/pp-tachara.jpg", source="F7")
beat(3, "Seals mattered more than signatures. Each official rolled his own small picture across the wet clay. [pause 1s] "
        "And one day, in the third month of year twenty-two, Parnakka sent a letter about wine, and added a note: "
        "The seal that formerly was mine has been replaced. Now this seal, applied to this tablet, is mine.",
     "img/pp-tablet-seal.jpg", writer_note="Parnakka's own words: plain, a touch slower.", source="F8 · PF 2067")
beat(3, "The wine, thirty marris of it, was for priests at Kemarukkas, for an offering to the gods. [pause 1s] "
        "The same storehouses paid for offerings to Ahuramazda, the god of Darius's inscriptions, "
        "and to Humban, an old Elamite god, side by side.",
     "img/pp-griffin.jpg", source="F8, F9")
beat(3, "Even the clerks have names: that letter, it says, was written by a man called Shakshabanush, who was given the message by another man, Pilidan. [pause 1s] "
        "So the king and his officials spoke Persian, but their clerks kept the books mostly in Elamite: "
        "an empire that talked in one language, and wrote in another.",
     "img/pp-tablet-marq.jpg", source="F8, F10")
beat(3, "One letter, one seal, one jar of wine for the gods. [pause 1s] "
        "But the tablets don't stay on the terrace. Some of the most moving of them are about people on the road.",
     "img/pp-xerxes-palace.jpg", source="F3")

# ======================================================================= IV · ON THE KING'S ROAD
beat(4, "From Persepolis, roads ran out to Susa, to Sardis, to Kandahar and to India. And along them, at way stations, food was waiting. [pause 1s] "
        "A traveller showed a sealed travel document, and the storekeeper handed over the day's ration, and wrote it down.",
     "img/pp-plain.jpg", source="F11")
beat(4, "Here is one, from the spring of year twenty-three. A man named Abbatema received flour for himself and twenty men. [pause 1s] "
        "He carried a sealed document of the king. They went forth from India. They went to Susa. [pause 1s] "
        "And with them went an elite guide, Ishbaramishtima, who pressed his own seal into the clay.",
     "img/pp-horse.jpg", writer_note="Read the tablet's short sentences plainly, with space between them.", source="F11 · PF 1318")
beat(4, "Another guide, Bakabadush, collected wine for five hundred and forty-seven Egyptian workers on the move. [pause 1s] "
        "And another, Zisandush, escorted a woman travelling from Susa all the way to Kandahar. "
        "We don't know her name, or why she went. Only that she was fed along the way.",
     "img/pp-delegates.jpg", source="F11")
beat(4, "Herodotus wrote that the king's messengers, man and horse, waited a day's journey apart. [pause 1s] "
        "They are stopped, he said, neither by snow nor rain nor heat nor darkness.",
     "img/pp-gate-met.jpg", source="F13 · Herodotus 8.98")
beat(4, "Almost two and a half thousand years later, a version of those words was carved above New York's main post office. [pause 1s] "
        "And the same storehouses that fed those riders fed the mothers we met at the start. "
        "So who were the women of the tablets?",
     "img/pp-gate.jpg", source="F13")

# ======================================================================= V · THE WOMEN OF THE TABLETS
beat(5, "Remember Irdabama, whose workers we met at dawn? [pause 1s] The Greek historians never mention her. "
        "But in the tablets she is everywhere: a royal woman at the court of Darius, with her own estates near Shiraz, "
        "a workforce of up to four hundred and eighty people, and her own seal.",
     "img/pp-columns.jpg", source="F14")
beat(5, "And there is Irtashduna, whom the Greeks called Artystone, Cyrus's daughter and Darius's wife. "
        "Herodotus says Darius loved her best of all his wives, and had an image of her made of hammered gold. [pause 1s] "
        "In the tablets, in year nineteen, she is sent two hundred marris of wine. It was ordered by the king.",
     "img/pp-daric.jpg", source="F14, F15 · PF 1795; Herodotus 7.69")
beat(5, "Which brings us back to the twenty-three Ionian mothers, and that difference. [pause 1s] "
        "The birth payments follow one rule. The mother of a boy received twice as much as the mother of a girl. [pause 1s] "
        "Richard Hallock, who first published them, concluded they were a reward, not pay for time off. The state wanted more workers.",
     "img/pp-tablet-oi.jpg", writer_note="The heart of the episode: plain, no judgement in the voice.", source="F1, F12")
beat(5, "It isn't a comfortable rule. But look closer. [pause 1s] "
        "These mothers were workers, recorded in the books of an empire, and fed while they recovered. "
        "And boys and girls appear in almost equal numbers, a sign, Brosius argues, that baby girls were kept and raised.",
     "img/pp-tree.jpg", source="F12, F6")
beat(5, "Their tablet is dated to the twelfth month of year twenty-two, around 499 BC. [pause 1s] "
        "At about that time, far to the west, the Ionian cities rose in revolt against Darius. "
        "And here, at the heart of his empire, Ionian women were being handed grain for their newborns.",
     "img/pp-apadana-view14.jpg", source="F1, F16 (softened: 'at about that time')")
beat(5, "In 330 BC, Alexander the Great took the city, and the palaces burned. [pause 1s] "
        "But the fire may have done one gentle thing. It probably helped bring down the top of that wall, "
        "and kept the archive rooms sealed and safe, until 1933.",
     "img/pp-ruins-sepia.jpg", source="F3, F17 (softened: 'may', 'probably')")
beat(5, "People often say Persepolis was built for Nowruz, the Persian new year. It's a lovely idea, first argued by Ernst Herzfeld, "
        "but it isn't proven. [pause 1s] Every spring, thousands still gather there at Nowruz. "
        "What the tablets prove is quieter: ordinary people built this place, and were fed, month by month.",
     "img/pp-hall.jpg", source="F2 (Nowruz: theory, said so)")
beat(5, "The light goes gold on the columns, as it did for them. [pause 2s] "
        "Kings carved their names in stone, in three languages, so the world would remember them. [pause 1s] "
        "But it is the clay that remembers the rest: the guide on the road from India, the woman at the head of the list, "
        "and twenty-three mothers from Ionia, in the last month of the year.",
     "img/pp-flandin-5.jpg", writer_note="The resonant last line: slow, warm, let it land.", source="F1, F2, F6, F11")
beat(5, "Thank you for spending the day with us. [pause 1s] "
        "Next time, we go north, to a Viking longhouse in deep winter, where an old poem says how to welcome "
        "a guest who comes in from the cold. Until then, goodnight.",
     "img/pp-chipiez.jpg", source="series plan Ep 4")
