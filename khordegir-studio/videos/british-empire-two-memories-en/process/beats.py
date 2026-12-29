# -*- coding: utf-8 -*-
"""Mutiny or War of Independence? Why Britain and India Remember the Empire So Differently
(Mazda Podcast · One Past, Two Memories, Ep 2) — SOURCE OF THE NARRATION.

Series bible: playlists/one-past-two-memories.md. Documentary voice, ~145 wpm. Every claim → an E-number in
../FACT-AUDIT.md. Never "the British believe" / "Indians remember": each memory is named by its source group (Victorian
officials, historians, opinion polls, nationalist writers, a government, a prime minister).

Formula: I the empty canopy + question 0:00–1:15 · II what happened 1:15–3:00 · III the imperial memory 3:00–5:00 ·
IV the nationalist memory 5:00–7:00 · V how the memories formed 7:00–9:30 · VI what complicates both 9:30–11:30 ·
VII the insight 11:30–13:00.

Open loops and where they are paid:
  "who stands under the canopy" (b1–b2)           → b26 (George V to Coronation Park), b27 (Bose) and b37 (closing image)
  "even the name of one year is contested" (b3)    → b22–b23 (Mutiny vs Savarkar's war of independence), b28 (Majumdar)
  "a poll that changed with the question" (b14)    → b25 (the 2014 vs 2019 wording)
  "the soldiers under the arch" (b2)               → b29–b30 (WWI dead; 2.5 million volunteers in WWII)

Pronunciation: Jallianwala Bagh (jah-lee-AHN-wah-lah BAHG) · Naoroji (now-ROH-jee) · Savarkar (sah-VAR-kar) ·
Kartavya (kar-TAV-yah) · Malaviya (mah-LAH-vee-yah) · Mir Jafar (meer JAH-far).
"""

CHAPTERS = [
    {"title": "THE EMPTY CANOPY", "short": "The empty canopy", "image": "img/i-gate.jpg"},
    {"title": "FROM COMPANY TO CROWN", "short": "From Company to Crown", "image": "img/i-plassey.jpg"},
    {"title": "THE IMPERIAL MEMORY", "short": "The imperial memory", "image": "img/i-macaulay.jpg"},
    {"title": "THE NATIONALIST MEMORY", "short": "The nationalist memory", "image": "img/i-naoroji.jpg"},
    {"title": "MAKING MEMORY", "short": "How the memories were made", "image": "img/i-coronation-park.jpg"},
    {"title": "WHAT FITS NEITHER", "short": "What fits neither story", "image": "img/i-troops-burma.jpg"},
    {"title": "ONE EMPIRE, MANY ENDINGS", "short": "One empire, many endings", "image": "img/i-victoria-memorial.jpg"},
]

B = []


def beat(act, say, source, **f):
    tpl = "viral_podcast" if len(B) % 2 == 0 else "photo_beat"
    f["source"] = source
    B.append((act, tpl, say, f))


# ======================================================================= I · THE EMPTY CANOPY
beat(1, "In the centre of New Delhi stands a stone canopy, built for a king. [pause 1s] "
        "For years, a marble statue of George the Fifth, King-Emperor of India, stood beneath it. "
        "Then the king was taken away, and for decades, the canopy stood empty.",
     "E1 (India Gate; Coronation Park)", writer_note="Cold open. No greeting. Let 'stood empty' hang.")
beat(1, "In 2022 a new figure was placed there: Subhas Chandra Bose, who sought help from Germany and Japan to end British rule. "
        "Behind him rises India Gate, raised by the empire to remember Indian soldiers who died in its wars. [pause 1s] "
        "One small piece of ground, holding two completely different memories of the same two hundred years.",
     "E1, E1a (India Gate; Bose statue)")
beat(1, "Even the name of a single year is contested. Was 1857 a mutiny, or a war of independence? "
        "Was the empire a great modernising project, or a long extraction? "
        "And why do the answers depend so much on who is doing the remembering?",
     "E10, E6, E9 (names of 1857; Ferguson; Naoroji)")

# ======================================================================= II · FROM COMPANY TO CROWN
beat(2, "Start with what happened. It began as a business. "
        "On the last day of 1600, Queen Elizabeth the First chartered the East India Company, a trading venture in spices and cloth. "
        "For a century and a half it was one trader among many, at the edge of the Mughal world.",
     "E2 (East India Company)")
beat(2, "Then, on the twenty-third of June 1757, at Plassey in Bengal, the Company's army under Robert Clive defeated the Nawab of Bengal, "
        "helped by the defection of his commander, Mir Jafar. "
        "Mir Jafar was made Nawab, and the Company became the real power in one of the richest provinces in Asia.",
     "E2 (Battle of Plassey)")
beat(2, "A company now ruled. Over the next century it expanded across much of the subcontinent. "
        "In 1857, a rebellion that began among the Company's own Indian soldiers spread across northern India. "
        "It was crushed, with great violence on both sides.",
     "E2, E3 (Indian Rebellion of 1857)")
beat(2, "Its aftermath reshaped everything. By the Government of India Act of 1858, the Company's power passed to the British Crown. "
        "In 1877, Queen Victoria was proclaimed Empress of India at a great durbar in Delhi. "
        "In 1947, nearly ninety years after the Crown took over, the Raj ended in independence, and in Partition, which is a story for another episode.",
     "E3, E3a (Govt of India Act 1858; 1877 durbar)")

beat(2, "On the first of November 1858, Queen Victoria issued a proclamation to the people of India, promising religious toleration "
        "and equal protection of the law. [pause 1s] "
        "In one telling, a new and gentler era began that day. In another, the same document simply announced who the new masters were.",
     "E3 (Queen Victoria's proclamation, 1858)")
# ======================================================================= III · THE IMPERIAL MEMORY
beat(3, "The first memory was written by the empire's own officials, and it told a story of improvement. "
        "In 1835, Thomas Babington Macaulay wrote a famous minute on education. "
        "He wrote that he had never met an expert on Eastern learning who could deny that a single shelf of a good European library was worth the whole native literature of India and Arabia.",
     "E4 (Macaulay, Minute on Education 1835)")
beat(3, "His aim, he wrote, was to form a class of persons, Indian in blood and colour, but English in tastes, in opinions, in morals and in intellect. [pause 1s] "
        "Railways, telegraphs, courts, universities and the English language became the proof that rule was progress.",
     "E4 (Macaulay)")
beat(3, "That story still has serious defenders. In 2003 the historian Niall Ferguson cast the empire as one of the world's great modernising forces, "
        "spreading steam power, telegraphs and global trade. "
        "Even he wrote that its record was far from unblemished, and that it often failed its own ideal of liberty.",
     "E6 (Ferguson, Empire 2003)")
beat(3, "Other historians answered sharply. Bernard Porter, reviewing the book, called it a panegyric to British colonialism. [pause 1s] "
        "The argument over whether the empire did more good than harm is not a quarrel between two countries. "
        "It runs straight through British universities themselves.",
     "E6 (Porter on Ferguson)")
beat(3, "But the imperial memory was never one voice. In 1788, Edmund Burke opened the impeachment of Warren Hastings, "
        "the first governor-general of Bengal, in Westminster Hall. "
        "For seven years, Britain argued with itself about how India was being ruled. Hastings was acquitted.",
     "E5 (Impeachment of Warren Hastings)")
beat(3, "And modern memory is not fixed either. In a 2014 YouGov poll, fifty-nine per cent of British adults said the empire was more something to be proud of than ashamed of. "
        "When the question was asked again in 2019, with a third option, neither, the figure for pride fell to thirty-two per cent.",
     "E7 (YouGov 2014; 2019)")

# ======================================================================= IV · THE NATIONALIST MEMORY
beat(4, "But there is another side to this story. [pause 1s] "
        "In 1901, Dadabhai Naoroji, a Parsi merchant and scholar who had already sat in the British Parliament, published Poverty and Un-British Rule in India. "
        "His argument became known as the drain: that wealth was flowing steadily out of India, to Britain.",
     "E9 (Naoroji)")
beat(4, "Naoroji's title is the key. He was not rejecting British ideals. He was saying British rule in India betrayed them. "
        "For the nationalist writers who followed him, the railways and courts were not the point. "
        "The point was who paid for them, and who decided.",
     "E9 (Naoroji)")
beat(4, "Their memory has its own dates. On the thirteenth of April 1919, at Jallianwala Bagh in Amritsar, "
        "troops under General Dyer fired on an unarmed crowd in a walled garden. "
        "The official count of the dead was three hundred and seventy-nine. "
        "The Indian leader Madan Mohan Malaviya estimated about a thousand.",
     "E11 (Jallianwala Bagh)")
beat(4, "Historians have kept working on that number. After going through municipal and police records, "
        "the Indian historian V. N. Datta concluded that about seven hundred people died that day. [pause 1s] "
        "Even in 1919, a statement in the Viceroy's Council expressed the deep regret of the Government of India, "
        "and called the force used excessive.",
     "E11 (Datta; Vincent's statement)")
beat(4, "And in 1943, in the middle of the Second World War, famine struck Bengal. "
        "Estimates of the dead run from about eight hundred thousand to three point eight million. "
        "Historians still argue about the weight of war, of natural disaster, and of decisions in Delhi and London.",
     "E12 (Bengal famine of 1943)")
beat(4, "Aid from Churchill's war cabinet was limited, officially because of a wartime shortage of shipping. "
        "For many writers in India, that choice sits at the centre of the story. "
        "Others give more weight to the cyclone, the crop disease and the war with Japan. The evidence still supports a debate, not a slogan.",
     "E12 (Bengal famine of 1943)")
beat(4, "In this memory, the empire was not a school. It was a long night that ended in 1947. "
        "When the politician and writer Shashi Tharoor argued at the Oxford Union in 2015 that Britain owed reparations, "
        "the speech travelled around the world, and became a book: Inglorious Empire.",
     "E14 (Tharoor)")

# ======================================================================= V · HOW THE MEMORIES WERE MADE
beat(5, "So how did two such different memories form? Start with the words. "
        "In British histories it was long called the Indian Mutiny: a military disobedience, a crime against order. "
        "In 1909, the young nationalist V. D. Savarkar called his book about it The Indian War of Independence.",
     "E10 (names of 1857; Savarkar 1909)")
beat(5, "Mutiny, or war of independence. Choose the word, and you have already chosen the story. [pause 1s] "
        "One makes the rebels soldiers who broke their oath. The other makes them the first generation of a nation.",
     "E10")
beat(5, "In Britain, a long-running argument among historians asks how much the empire even touched ordinary people at home. "
        "Bernard Porter called them absent-minded imperialists. John MacKenzie argued that empire dominated popular culture. "
        "The debate itself shows how unsettled that memory is.",
     "E8 (Porter–MacKenzie debate)")
beat(5, "Polls are part of memory too, and they depend on the question. "
        "The drop from fifty-nine to thirty-two per cent came partly from a new answer on the menu: neither proud nor ashamed. "
        "The largest group of British adults now choose it.",
     "E7 (YouGov 2014; 2019; 2024)")
beat(5, "In India, independence turned memory into public space. "
        "In the 1960s, the statue of George the Fifth was moved from the canopy to Coronation Park, "
        "the old durbar ground on the edge of Delhi, where other imperial statues now stand in a quiet field.",
     "E1, E16 (Coronation Park)")
beat(5, "In 2022 the ceremonial avenue once called Kingsway, and then Rajpath, was renamed Kartavya Path, the path of duty, "
        "a change presented as leaving the colonial past behind. "
        "And the statue of Bose was installed under the empty canopy.",
     "E1, E1b (Kartavya Path; India Gate)")
beat(5, "Even within India, the names are argued over. "
        "Around the centenary of the revolt, the Indian historian R. C. Majumdar argued that it was neither the first, "
        "nor national, nor a war of independence, but many risings with different aims. "
        "There is no single Indian memory, any more than a single British one.",
     "E10 (Majumdar)")

# ======================================================================= VI · WHAT FITS NEITHER
beat(6, "The historical record is more complicated than either story. [pause 1s] "
        "Look again at India Gate. It honours Indian soldiers who died fighting in the empire's wars. "
        "In the First World War, more than a million Indian troops served overseas, and more than sixty thousand died.",
     "E13 (Indian Army in WWI; India Gate)")
beat(6, "In the Second World War, some two and a half million served, the largest volunteer army in history to that point. "
        "They fought in Burma, North Africa and Italy, while at home the independence movement was demanding that the British leave. [pause 1s] "
        "Both things were true at the same time.",
     "E13 (British Indian Army)")
beat(6, "The empire also relied on Indian partners: princes, bankers, clerks and soldiers. "
        "The statue of George the Fifth itself was paid for by an appeal among India's princely rulers, organised by the Maharaja of Kapurthala. "
        "Collaboration and resistance lived side by side.",
     "E1 (India Gate canopy statue)")
beat(6, "And the British memory has never been only pride. "
        "In 2013, David Cameron, on the first visit by a serving British prime minister to Jallianwala Bagh, called it a deeply shameful event in British history. "
        "In 2019, Theresa May called it a shameful scar. Neither offered a formal apology.",
     "E11 (Cameron 2013; May 2019)")
beat(6, "In Kolkata, the Victoria Memorial, built to honour the queen-empress and opened in 1921, is today a museum run by the Indian government, "
        "with millions of visitors a year. [pause 1s] "
        "The building is imperial. What it means now is decided by the people who walk through it.",
     "E15 (Victoria Memorial)")

# ======================================================================= VII · ONE EMPIRE, MANY ENDINGS
beat(7, "So which empire is real? [pause 1s] "
        "The evidence holds both: railways, and famine. Universities, and Amritsar. "
        "Soldiers who volunteered for the empire, and leaders who spent their lives ending it.",
     "E4, E11, E12, E13")
beat(7, "Imperial officials remembered the part that made rule look like progress. "
        "Nationalist writers remembered the part that made independence look inevitable. "
        "Each memory was built for a purpose, and each leaves something out.",
     "E4, E9, E10")
beat(7, "That is why the same railway station can be a symbol of engineering for one family, and of who paid for it for another. "
        "Memory is not a mistake to be corrected. It is history chosen, carried and handed on, "
        "and it says as much about the people remembering as about the past itself.",
     "interpretation (series bible §2)")
beat(7, "Think of that canopy in Delhi. The stone is the same. The figure beneath it changed. [pause 1s] "
        "The past happened once. Its meaning did not.",
     "E1; series tagline", writer_note="Slow down for the tagline.")
beat(7, "Next time: the Second World War, and why almost every country tells a different story about it. "
        "Tell me in the comments: how was the British Empire taught where you went to school?",
     "series plan Ep 3")
