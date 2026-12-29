# -*- coding: utf-8 -*-
"""British Empire (Mazda Podcast · One Past, Two Memories, Ep 2): build ../video.yaml, ../script.md, ../prompter/, ../PLAN.md,
../RECORDING-CHECKLIST.md and ../img/LICENSES.md with the shared series kit. Title, slot, position and the series name,
subtitle and tagline come from playlists/one-past-two-memories.yaml.

    cd khordegir-studio/videos/british-empire-two-memories-en && python3 process/gen_en.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VDIR = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(VDIR.parent.parent / "playlists" / "one-past-two-memories-kit"))

import beats as BT  # noqa: E402
import visuals as VS  # noqa: E402
import series_kit as K  # noqa: E402

ORIGINS = {
    "i-gate": "India Gate, New Delhi (unveiled 1931), war memorial to soldiers of the Indian Armies (photo).",
    "i-gate-detail": "The 'INDIA' inscription on India Gate, New Delhi (photo).",
    "i-canopy-1952": "The India Gate canopy in 1952 with the marble statue of George V still in place (Municipal Archives of Trondheim, CC BY 2.0).",
    "i-coronation-park": "The statue of George V at Coronation Park, Delhi, where it was moved in the 1960s (photo).",
    "i-bose-canopy": "The statue of Subhas Chandra Bose under the India Gate canopy, New Delhi (installed 2022; photo).",
    "i-east-india-house": "A view of East India House, Leadenhall Street, London (print, Yale Center for British Art, CC0).",
    "i-plassey": "Francis Hayman, 'Robert Clive and Mir Jafar after the Battle of Plassey, 1757' (c. 1760), public domain.",
    "i-secundra": "Felice Beato, exterior of the Secundra Bagh, Lucknow (1858): the building only.",
    "i-rani": "Indian painting of the Rani of Jhansi leading her troops in the siege of Jhansi (19th century), public domain.",
    "i-rani-equestrian": "Equestrian painting of Lakshmibai, the Rani of Jhansi, Central India, c. 1860, public domain.",
    "i-victoria": "Queen Victoria, photograph by Alexander Bassano (1882), public domain.",
    "i-durbar-1911": "The Delhi Durbar of 1911 (photograph), public domain.",
    "i-george-durbar": "George V and Queen Mary in robes for the Delhi Durbar, 1911 (photograph), public domain.",
    "i-macaulay": "Sir Francis Grant, portrait of Thomas Babington Macaulay, public domain.",
    "i-hastings-trial": "The trial of Warren Hastings in Westminster Hall, 1788 (print), public domain.",
    "i-csmt": "Chhatrapati Shivaji Maharaj Terminus (formerly Victoria Terminus), Mumbai (photo).",
    "i-naoroji": "Dadabhai Naoroji, 1892 (photograph), public domain.",
    "i-jallianwala": "Entrance to Jallianwala Bagh, Amritsar, today (photo).",
    "i-jallianwala-memorial": "The Martyrs' Memorial at Jallianwala Bagh, Amritsar (photo).",
    "i-red-fort": "Lahori Gate of the Red Fort, Delhi (photo).",
    "i-cavalry": "Indian lancers near Vraignes, Western Front, 1917 (official photograph, public domain).",
    "i-troops-burma": "Indian Army troops in the Burma campaign, 1941–45 (Army Film & Photographic Unit, public domain).",
    "i-troops-burma2": "Indian troops in Burma, 1944 (Army Film & Photographic Unit, public domain).",
    "i-victoria-memorial": "The Victoria Memorial, Kolkata, west facade (photo).",
    "i-vm-night": "The Victoria Memorial, Kolkata, at night (photo).",
}
NOTES = ("**Honest notes:** no photograph of famine victims, of the dead at Jallianwala Bagh or of the 1857 dead is used; the "
         "Beato photograph shows the building only. Paintings of the Rani of Jhansi are 19th-century Indian popular art, not "
         "eyewitness records. No circles or callouts are used on any picture.")

# Description sources, trimmed to keep the description under YouTube's 5,000-byte limit; the full list with every
# link is in FACT-AUDIT.md ("Full source list").
SOURCES = [
    "T. B. Macaulay, Minute on Education (2 Feb 1835), full text (Sharp, Selections from Educational Records, 1920): http://www.columbia.edu/itc/mealac/pritchett/00generallinks/macaulay/txt_minute_education_1835.html",
    "Proclamation by the Queen in Council to the Princes, Chiefs and People of India (1 Nov 1858): https://en.wikisource.org/wiki/Proclamation_by_the_Queen_in_Council,_to_the_princes,_chiefs,_and_people_of_India",
    "R. C. Majumdar, The Sepoy Mutiny and the Revolt of 1857 (1957): https://archive.org/stream/in.gov.ignca.6048/6048_djvu.txt",
    "R. C. Majumdar, History of the Freedom Movement in India, vol. 1 (preface: 'neither first, nor national, nor a war of independence'): https://archive.org/stream/in.ernet.dli.2015.98688/2015.98688.History-Of-The-Freedom-Movement-In-India-Vol-1_djvu.txt",
    "YouGov, GB adults, 24-25 July 2014 (proud 59 / ashamed 19 / don't know 23): https://ygo-assets-websites-editorial-emea.yougov.net/documents/Internal_Results_140725_Commonwealth_Empire-W_8srPbfo.pdf",
    "YouGov, GB adults, 10-11 June 2019 (proud 32 / neither 37 / ashamed 19): https://d3nkl3psvxxpe9.cloudfront.net/documents/YouGov_-_British_empire_attitudes.pdf",
    "YouGov, 'British attitudes to the British Empire' (29 Jan 2025; neither 39%, the largest group): https://yougov.com/en-gb/articles/51483-british-attitudes-to-the-british-empire",
    "Wikipedia: India Gate, Statue of Subhas Chandra Bose, Coronation Park, Delhi, Rajpath, East India Company, Battle of Plassey, Indian Rebellion of 1857, Impeachment of Warren Hastings, Niall Ferguson, Porter–MacKenzie debate, Dadabhai Naoroji, Jallianwala Bagh massacre, Bengal famine of 1943, Inglorious Empire, Indian Army during World War I, British Indian Army, Victoria Memorial, Kolkata (full list with links in FACT-AUDIT.md)",
]
TAGS = ["british empire", "british raj", "india history", "1857", "indian rebellion of 1857", "jallianwala bagh",
        "bengal famine 1943", "east india company", "colonialism", "british india", "how history is remembered",
        "historical memory", "one past two memories", "history documentary", "history explained", "mazda podcast"]

EP = {
    "alt_titles": [
        "Progress or Plunder? How the British Empire Is Remembered in Britain and India",
        "The Empty Canopy: Why the British Raj Has Two Memories",
        "Why the British Empire Looks So Different From London and From Delhi",
        "1857: The Year Britain and India Still Name Differently",
    ],
    "title_notes": ("Why the pick: it opens on a real, concrete disagreement (the name of 1857), names both sides of the memory, "
                    "and promises the why. Varied from Ep 1's wording, as the bible asks."),
    "hook": ("In the centre of New Delhi stands a stone canopy, built for a king. For years, a marble statue of George the Fifth stood "
             "beneath it. Then the king was taken away, and for decades, the canopy stood empty."),
    "hook_notes": ("Open loops: who stands under the canopy (paid at beat 26 and the closing image), the name of 1857 (beats 22–23, 28), "
                   "the poll that changed with its question (beat 25), the soldiers under the arch (beats 29–30). No greeting."),
    "summary": ("In New Delhi, a canopy built for a statue of King-Emperor George V now holds a statue of Subhas Chandra Bose, who sought "
                "help from Germany and Japan to end British rule. Was 1857 a mutiny or a war of independence? Was the empire progress, or a long extraction?\n\n"
                "We follow the evidence from the East India Company's charter and Plassey to 1857, the Crown, and 1947; the imperial memory "
                "of Macaulay and its modern defenders and critics; the nationalist memory of Naoroji, Jallianwala Bagh and the Bengal famine; "
                "how words, polls, statues and street names shaped both; and the soldiers, partners and buildings that fit neither story. "
                "A note on numbers: casualty and famine figures are given as the ranges historians use."),
    "sources": SOURCES, "tags": TAGS, "political": True,
    "hashtags": ["#history", "#historydocumentary", "#britishempire", "#india", "#mazdapodcast"],
    "series_hook": "Every episode compares how different societies remember the same past.",
    "thumb_text": "WHO STANDS HERE?",
    "thumb_concept": ("A (recommended): left, the India Gate canopy in 1952 with George V's statue; right, the same canopy today with "
                      "Bose's statue; 'WHO STANDS HERE?' across the base. B: the Victoria Memorial at dusk, 'TWO VERDICTS'. "
                      "C: a 19th-century painting of the Rani of Jhansi, 'TWO NAMES · 1857'."),
    "thumb_options": [
        {"label": "A · WHO STANDS HERE?", "file": "thumb-A-who-stands-here.jpg",
         "why": "Two authentic photographs of the same place, decades apart: the episode's cold open in one glance; complements the title."},
        {"label": "B · TWO VERDICTS", "file": "thumb-B-two-verdicts.jpg",
         "why": "One imperial building, still standing and still visited: calm, premium, readable."},
        {"label": "C · 1857", "file": "thumb-C-1857.jpg",
         "why": "A single year as the whole argument; vivid real painting; works for viewers searching the rebellion."},
    ],
    "thumb_recommended": "thumb-A-who-stands-here.jpg",
    "pinned_question": ("Was 1857 called a mutiny or a war of independence in your school books? Tell us where you studied, and what "
                        "you were taught about the British Empire. 📜"),
    "plan_intro": ("Two memories of two hundred years: the imperial story of improvement (Macaulay, the Crown's proclamation, Ferguson) "
                   "and its British critics (Burke, Porter); the nationalist story of drain, massacre and famine (Naoroji, Jallianwala "
                   "Bagh, Bengal 1943, Savarkar, Tharoor); how words, polls, statues and street names shape both; and the soldiers and "
                   "partners who fit neither. Partition is left for its own episode (Season 1, #9)."),
    "slot_note": "Owner's choice (Sun 3 Jan 2027); checked against master and the open series PRs: free.",
    "shorts": [
        {"beats": [1, 2], "seconds": 40, "hook_caption": "THE EMPTY CANOPY", "title": "The canopy in Delhi that changed its statue"},
        {"beats": [22, 23], "seconds": 40, "hook_caption": "MUTINY OR WAR?", "title": "Why 1857 has two names"},
        {"beats": [14, 25], "seconds": 45, "hook_caption": "59% → 32%", "title": "How one poll question changed British pride in empire"},
    ],
}

if __name__ == "__main__":
    EP["image_credit"] = K.write_licenses(VDIR, K.episode_entry(VDIR.name)["title"], ORIGINS, NOTES)
    r = K.generate(VDIR, BT, VS, EP)
    plan = VDIR / "PLAN.md"  # this episode numbers its claims E1…E16 (the kit's PLAN template says F-numbers)
    plan.write_text(plan.read_text(encoding="utf-8").replace("(F-numbers → FACT-AUDIT", "(E-numbers → FACT-AUDIT"), encoding="utf-8")
    print(f"beats={r['beats']} words={r['words']} est={r['length']}")
    print("chapters:", r["chapters"])
    for w in r["warnings"]:
        print("  !", w)
