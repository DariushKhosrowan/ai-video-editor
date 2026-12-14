# -*- coding: utf-8 -*-
"""Coffee Was Banned (English channel, Banned & Backfired ep. 2) — SOURCE OF THE NARRATION.

Native English script. Facts: only C1–C11 of ../gemini/verified-facts.md (see ../FACT-AUDIT.md).
Narration: Gemini call 01 (beat draft + hooks) → fact-checked v1 by hand → Gemini call 02 (critique) → fixes
(see ../gemini/applied.md).

One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "COLD OPEN · LONDON 1675", "short": "Cold open", "image": "img/wm-charles-ii.jpg"},
    {"title": "THE INSPECTOR OF MECCA", "short": "Mecca 1511", "image": "img/wm-mecca-tile.jpg"},
    {"title": "THE SULTAN AND THE FIRE", "short": "Istanbul 1633", "image": "img/wm-murad-iv.jpg"},
    {"title": "THE PENNY UNIVERSITIES", "short": "London", "image": "img/wm-london-coffeehouse.jpg"},
    {"title": "FROM COFFEE CUP TO LLOYD'S", "short": "Lloyd's", "image": "img/wm-garraways.jpg"},
    {"title": "THE BEER KING", "short": "Prussia 1777", "image": "img/wm-frederick-graff.jpg"},
    {"title": "WHY RULERS FEAR A COFFEE HOUSE", "short": "Your brain", "image": "img/wm-vinyl-records.jpg"},
    {"title": "BANNED & BACKFIRED", "short": "The pattern", "image": "img/wm-coffee-beans.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, template, say, **f):
    B.append((act, template, say, f))


PROC = "Statutes Project: Proclamation for the Suppression of Coffee-Houses, 29 Dec 1675"
ADD = "Statutes Project: Additional Proclamation concerning Coffee-Houses, 8 Jan 1675/6"
OXF = "University of Oxford, Newton and the Mint: Science in London"
LLOYD = "Lloyd's, 'Edward Lloyd' + 'Coffee and commerce' history pages"

# =============================================================== 1 · COLD OPEN (≤ 40 s) ========================
beat(1, "viral_podcast",
     "London, December 29th, 1675. Charles the Second orders every coffee house in his kingdom shut down.",
     photo="img/wm-charles-ii.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="29 December *1675*", text_position="upper-side",
     shot={"from": {"x": 50, "y": 30, "z": 1.9}, "to": {"x": 50, "y": 45, "z": 1.05}},
     cine_slam=[{"word": "shut", "text": "SHUT DOWN.", "size": 150, "color": "white", "hold": 0.6}],
     retention="hook-consequence", sfx=[{"type": "riser-cinematic", "t": 0}, {"type": "paper-tear", "word": "shut"}],
     source=PROC)
beat(1, "kinetic_words",
     "No coffee. No tea. No chocolate. Not even sherbet.",
     text="~Coffee~ ~Tea~ / ~Chocolate~ ~Sherbet~", image="img/wm-london-coffeehouse.jpg", cine_transition="punch",
     source=PROC)
beat(1, "annotate_text",
     "His reason? These places spread False, Malitious and Scandalous Reports, to the defamation of his government.",
     eyebrow="THE PROCLAMATION · 1675", paper="light",
     text="divers False, Malitious and Scandalous Reports are devised and spread abroad, to the Defamation of His Majesties Government",
     marks=[{"phrase": "False, Malitious and Scandalous Reports", "kind": "highlight", "at": "Scandalous"},
            {"phrase": "Defamation of His Majesties Government", "kind": "underline", "at": "defamation"}],
     retention="hook-evidence", source=PROC)
beat(1, "kinetic_words",
     "The ban starts January 10th. But on January 8th, the king backs down.",
     text="Ban: *10 January* / U-turn: *8 January*", image="img/wm-charles-ii.jpg", style="replace",
     cine_transition="flash", source=ADD)
beat(1, "stat_counter",
     "Ten days. That's how long England's coffee ban survived, and it never even started. (pause)",
     value="10", label="days from the ban (29 Dec 1675) to the U-turn (8 Jan 1676)", eyebrow="THE BACKFIRE",
     count_at="Ten", color="danger", image="img/wm-london-coffeehouse.jpg", retention="silence",
     sfx=[{"type": "vinyl-stop", "word": "started"}], source=f"{PROC}; {ADD}")
beat(1, "question_hook",
     "Kings and sultans kept trying this. It kept backfiring. And one coffee house grew into a name you still see today.",
     question="Which coffee house became *a household name*?", cta="Stay for the answer ↓", guess_seconds=0,
     image="img/wm-garraways.jpg", retention="payoff-promise", cine_tease="a name you still see today")
beat(1, "chapter_overview",
     "This is Banned and Backfired, episode two. The route: Mecca, Istanbul, London, Prussia, and finally, your own brain.",
     mode="overview", title="The *route*", eyebrow="BANNED & BACKFIRED · EP. 2",
     reveal_words=["Mecca", "Istanbul", "London", "Prussia", "brain"])

# =============================================================== 2 · MECCA 1511 ================================
beat(2, "chapter_title",
     "Our story starts more than a century and a half earlier, in Islam's holiest city. Mecca, June 1511.",
     number=2, total=8, title="The inspector of *Mecca*", kicker="MECCA · JUNE 1511",
     subtitle="The first recorded coffee ban", image="img/wm-mecca-tile.jpg",
     source="Brill/Darah; Hattox, Coffee and Coffeehouses")
beat(2, "name_tag",
     "Meet Khair Beg. He's the city's market inspector, and its governor.",
     name="Khāʾir Beg", role="Market inspector (muhtasib) and governor of Mecca", badge="1511",
     image="img/wm-mecca-tile.jpg", at="Khair", source="Brill/Darah; Hattox")
beat(2, "viral_podcast",
     "And there's a new drink in town. Coffee.",
     photo="img/wm-mocha-1692.jpg", visual_look="warm-essay", motion="pan-right", font_style="viral-sans",
     text="A new drink: *coffee*", text_position="lower",
     cine_slam=[{"word": "Coffee", "text": "COFFEE.", "size": 150, "hold": 0.5}])
beat(2, "viral_podcast",
     "So he calls a meeting. Jurists, experts in religious law. And two physicians.",
     photo="img/wm-cairo-coffeehouse.jpg", visual_look="noir-doc", motion="zoom-in", font_style="documentary-clean",
     text="Jurists + *two physicians*", text_position="upper-side", source="Brill/Darah; Hattox")
beat(2, "kinetic_words",
     "Their verdict? Coffee is harmful. And Khair Beg bans it, in public.",
     text="Verdict: *harmful* / Coffee: *BANNED*", image="img/wm-mecca-tile.jpg", cine_transition="punch",
     sfx=[{"type": "vine-boom", "word": "bans"}], source="Brill/Darah; Hattox")
beat(2, "viral_podcast",
     "Why so strict? According to one popular account, people in coffee houses had been reciting satirical verses about him.",
     photo="img/wm-meddah-coffeehouse.jpg", visual_look="warm-essay", motion="drift-up", font_style="editorial-essay",
     text="Satirical verses? *(one account)*", text_position="lower", retention="open-loop",
     source="Pendergrast, Uncommon Grounds (popular secondary account)")
beat(2, "true_false",
     "True or false? Khair Beg was executed for banning coffee. Three, two, one... False. There's no scholarly source for that story.",
     statement="Khair Beg was *executed* for banning coffee", verdict="false", verdict_at="False.",
     guess_seconds=3, explanation="No scholarly source. He was simply *replaced*.", image="img/wm-mecca-tile.jpg",
     retention="re-hook", source="Trend report §4A.2 (execution story: no scholarly source)")
beat(2, "viral_podcast",
     "What really happened is less dramatic. By 1512 he'd been replaced, and Mecca was drinking coffee again.",
     photo="img/wm-cairo-coffeehouse.jpg", visual_look="warm-essay", motion="zoom-out", font_style="viral-sans",
     text="By *1512*: coffee is back", text_position="lower", source="OpenEdition/IREMAM")
beat(2, "kinetic_words",
     "An old 1842 encyclopedia says the Mamluk sultan in Cairo lifted the ban soon after. Ban number one: about a year.",
     text="Ban #1 · Mecca / lasted *about a year*", image="img/wm-cairo-coffeehouse.jpg", style="replace",
     source="Encyclopaedia Britannica (1842), via fubsypoly.com")

# =============================================================== 3 · ISTANBUL 1633 =============================
beat(2, "viral_podcast",
     "But coffee kept travelling. And the next ban came with a fire, a sultan, and some very dark legends.",
     photo="img/wm-meddah-coffeehouse.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Next: a fire, a sultan, *dark legends*", text_position="upper-side", retention="open-loop",
     cine_tease="some very dark legends")
beat(3, "chapter_title",
     "Fast forward to the capital of the Ottoman Empire. Istanbul, 1633.",
     number=3, total=8, title="The sultan and *the fire*", kicker="ISTANBUL · 1633",
     image="img/wm-murad-iv.jpg")
beat(3, "viral_podcast",
     "That year, the great Cibali fire tears through the city.",
     photo="img/wm-meddah-coffeehouse.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="The great *Cibali fire*", text_position="upper-side",
     cine_slam=[{"word": "fire", "text": "FIRE.", "size": 170, "color": "danger", "hold": 0.5}],
     source="padisahlaratlasi.com; Wellesley thesis (2024)")
beat(3, "name_tag",
     "And Sultan Murad the Fourth answers with a crackdown. He bans smoking. And he bans coffee houses.",
     name="Murad IV", role="Ottoman sultan", badge="1633", image="img/wm-murad-iv.jpg", at="Murad",
     source="padisahlaratlasi.com; Wellesley thesis (2024)")
beat(3, "define_term",
     "To back it up, he obtains a fatwa, a formal religious ruling. Coffee houses are closed in every Ottoman city.",
     term="fatwa", phonetic="/ˈfætwɑː/", pos="noun",
     definition="a *formal ruling* on a point of Islamic law", example="1633: coffee houses closed in all Ottoman cities",
     eyebrow="THE KEY WORD", highlight_at="fatwa", image="img/wm-murad-iv.jpg",
     source="padisahlaratlasi.com; Wellesley thesis (2024)")
beat(3, "stat_counter",
     "Around the Eyüp district alone, one hundred and twenty coffee houses are torn down.",
     value="120", label="coffee houses demolished around Eyüp alone (1633)", eyebrow="ISTANBUL",
     count_at="twenty", color="danger", image="img/wm-meddah-coffeehouse.jpg", source="padisahlaratlasi.com")
beat(3, "true_false",
     "Now, you may have heard the famous version. True or false? Murad prowled the streets in disguise, beheading anyone caught with coffee. Three, two, one...",
     statement="Murad *beheaded* coffee drinkers in disguise", verdict="false", verdict_at="one",
     guess_seconds=3, explanation="A *later legend*, probably from hostile accounts.", image="img/wm-murad-iv.jpg",
     retention="re-hook", source="Tasting History; padisahlaratlasi.com (legend flag)")
beat(3, "viral_podcast",
     "Legend. That story, and tales of coffee drinkers being drowned, come from later accounts, probably hostile to him.",
     photo="img/wm-murad-iv.jpg", visual_look="noir-doc", motion="zoom-in", font_style="documentary-clean",
     text="Beheadings, drownings = *later legends*", text_position="lower",
     cine_slam=[{"word": "Legend", "text": "LEGEND.", "size": 160, "hold": 0.5}],
     source="Trend report §4A.4; Tasting History")
beat(3, "kinetic_words",
     "Treat them like a movie trailer. Dramatic, memorable, and not evidence.",
     text="A trailer, / *not evidence*", image="img/wm-murad-iv.jpg", style="replace")
beat(3, "timeline_track",
     "Here's what the sources do support: how it ended. Early in the reign of Mehmed the Fourth, who took the throne in 1648, the ban was lifted.",
     eyebrow="TWO BANS, TWO U-TURNS", title="Mecca to *Istanbul*", current=3,
     events=[{"date": "1511", "title": "Mecca", "text": "banned, back by 1512", "at": "sources"},
             {"date": "1633", "title": "Istanbul", "text": "all coffee houses closed", "at": "ended"},
             {"date": "1648+", "title": "Lifted", "text": "early in Mehmed IV's reign", "at": "Mehmed"}],
     source="padisahlaratlasi.com; Wellesley thesis (2024)")
beat(3, "but_wait",
     "But the most revealing coffee ban of all happened in a country that liked to call itself free. Back to London.",
     sub="The most revealing ban: *London*", at="revealing", image="img/wm-london-coffeehouse.jpg",
     retention="open-loop")

# =============================================================== 4 · LONDON ====================================
beat(4, "chapter_title",
     "Coffee arrives in England in 1652. And London falls for it, fast.",
     number=4, total=8, title="The penny *universities*", kicker="LONDON · 1652 TO 1676",
     subtitle="Handbill: The Vertue of the Coffee Drink (1652)", image="img/wm-vertue-coffee-1652.jpg", source=LLOYD)
beat(4, "stat_counter",
     "By 1663, there are more than eighty coffee houses inside the old walls of the City of London.",
     value="80", prefix="+", label="coffee houses inside the City of London's old walls by 1663", eyebrow="ELEVEN YEARS LATER",
     count_at="eighty", color="accent", image="img/wm-london-coffeehouse.jpg", source=LLOYD)
beat(4, "viral_podcast",
     "Lloyd's own history puts it nicely. Inside, entrepreneurs, writers and poets would drink, think and talk into the night.",
     photo="img/wm-london-coffeehouse.jpg", visual_look="warm-essay", motion="pan-left", font_style="editorial-essay",
     text="Drink, think and *talk into the night*", text_position="lower", source=LLOYD)
beat(4, "define_term",
     "People called them penny universities, because of the education you could get for the price of a dish of coffee.",
     term="penny university", phonetic="/ˈpɛni ˌjuːnɪˈvɜːsɪti/", pos="nickname",
     definition="a coffee house: an *education* for the price of a dish of coffee",
     example="17th-century London", eyebrow="THE NICKNAME", highlight_at="education",
     image="img/wm-rules-orders-coffeehouse.jpg", source=OXF)
beat(4, "quote_cinematic",
     "A French writer went further. Truly, he wrote, the coffee houses are the seats of English liberty.",
     quote="Truly the coffee houses… are the *seats of English liberty*.", author="L'Abbé Prévost",
     role="French writer", year="18th c.", image="img/wm-london-coffeehouse.jpg", source=OXF)
beat(4, "viral_podcast",
     "He was amazed to see a lord, a baronet, a shoemaker and a tailor poring over the same newspapers. A social network, with real tables.",
     photo="img/wm-london-coffeehouse.jpg", visual_look="vibrant-hook", motion="pan-right", font_style="viral-sans",
     text="Lord + shoemaker, *same newspaper*", text_position="lower",
     cine_slam=[{"word": "network", "text": "SOCIAL NETWORK.", "size": 110, "hold": 0.6}], source=OXF)
beat(4, "kinetic_words",
     "But they weren't open to everyone. Women weren't allowed in, unless they were serving.",
     text="Open to everyone? / Women: *only serving*", image="img/wm-rules-orders-coffeehouse.jpg", style="replace",
     retention="honesty", source=OXF)
beat(4, "viral_podcast",
     "And they weren't private. What you said at your table could end up with the authorities.",
     photo="img/wm-london-coffeehouse.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Someone is *listening*", text_position="lower",
     cine_slam=[{"word": "authorities", "text": "REPORTED.", "size": 140, "hold": 0.5}], source=OXF)
beat(4, "question_hook",
     "So if the authorities could already listen in, why shut them all down? Back to that proclamation.",
     question="Why shut them *all* down?", cta="Read the small print ↓", guess_seconds=0,
     image="img/wm-charles-ii.jpg", retention="callback")
beat(4, "annotate_text",
     "Read it closely. Tradesmen mis-spend much of their time there. And reports are devised and spread abroad.",
     eyebrow="THE PROCLAMATION · 29 DEC 1675", paper="light",
     text="many Tradesmen and others, do therein mis-spend much of their time… divers False, Malitious and Scandalous Reports are devised and spread abroad",
     marks=[{"phrase": "mis-spend much of their time", "kind": "underline", "at": "mis-spend"},
            {"phrase": "devised and spread abroad", "kind": "highlight", "at": "devised"}],
     source=PROC)
beat(4, "kinetic_words",
     "Translation: people are wasting time, and they're talking about me.",
     text="Wasting time… / and *talking about me*", image="img/wm-charles-ii.jpg", style="replace",
     cine_transition="punch")
beat(4, "viral_podcast",
     "Then the coffee sellers petition the king. They're holding great quantities of coffee and tea, and they've already paid the duties on it.",
     photo="img/wm-coffee-beans.jpg", visual_look="warm-essay", motion="zoom-out", font_style="viral-sans",
     text="Stock in hand. *Duties paid.*", text_position="lower", source=ADD)
beat(4, "kinetic_words",
     "In other words: Your Majesty, you've already taxed this. Now you want it thrown away?",
     text="You *taxed* it. / Now you *ban* it?", image="img/wm-coffee-beans.jpg", style="replace")
beat(4, "timeline_track",
     "December 29th: the ban. January 8th: a second proclamation. They can keep selling until June 24th.",
     eyebrow="TEN DAYS", title="The *U-turn*", current=2,
     events=[{"date": "29 Dec 1675", "title": "Ban", "text": "coffee houses to close", "at": "December"},
             {"date": "8 Jan 1676", "title": "U-turn", "text": "selling allowed", "at": "January"},
             {"date": "24 Jun 1676", "title": "New deadline", "text": "…that never really bit", "at": "June"}],
     source=ADD)
beat(4, "annotate_text",
     "But read the small print. Every seller takes two oaths of loyalty, and puts up a bond of five hundred pounds.",
     eyebrow="THE ADDITIONAL PROCLAMATION · 8 JAN 1676", paper="light",
     text="they would not onely take the Oaths of Allegiance and Supremacy, but also enter into a Recognizance of the Penalty of Five hundred pounds",
     marks=[{"phrase": "Oaths of Allegiance and Supremacy", "kind": "underline", "at": "oaths"},
            {"phrase": "Five hundred pounds", "kind": "circle", "at": "hundred"}],
     source=ADD)
beat(4, "annotate_text",
     "And if anyone reads a scandalous paper or spreads a false report in their house, the owner must inform the government within two days.",
     eyebrow="THE CONDITION", paper="light",
     text="if any such False or Scandalous Reports shall be there openly declared… give Information thereof to one of His Majesties Principal Secretaries of State… within Two days",
     marks=[{"phrase": "False or Scandalous Reports", "kind": "highlight", "at": "false"},
            {"phrase": "within Two days", "kind": "circle", "at": "two"}],
     cine_slam=[{"word": "inform", "text": "INFORM.", "size": 140, "hold": 0.5}], source=ADD)
beat(4, "kinetic_words",
     "The king couldn't close the coffee house. So he tried to turn the owner into his informer.",
     text="Can't close it? / Make the owner *an informer*.", image="img/wm-london-coffeehouse.jpg",
     cine_transition="ink", retention="payoff")
beat(4, "bad_vs_good",
     "And after June? The ban never really came back. What the king wanted: fewer places to talk. What he got: the same coffee houses, still talking.",
     bad="Fewer places *to talk*", good="Same coffee houses, *still talking*",
     bad_label="WHAT HE WANTED", good_label="WHAT HE GOT", bad_at="wanted", good_at="got",
     title="The ban never *came back*", source="University of Oregon thesis (trend report §4A.6)")

# =============================================================== 5 · LLOYD'S ===================================
beat(5, "chapter_title",
     "And now, the backfire nobody in 1675 could have seen coming. Remember that name I promised you?",
     number=5, total=8, title="From coffee cup to *Lloyd's*", kicker="LONDON · 1688", image="img/wm-garraways.jpg",
     retention="callback")
beat(5, "name_tag",
     "Edward Lloyd runs a coffee house on Tower Street, near the Thames.",
     name="Edward Lloyd", role="Coffee-house keeper · Tower Street", badge="c. 1688", image="img/wm-garraways.jpg",
     at="Lloyd", source=LLOYD)
beat(5, "viral_podcast",
     "Its first appearance in history? Not a menu. A notice in the London Gazette, in 1688, offering a reward for five stolen watches.",
     photo="img/wm-garraways.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="1688: *five stolen watches*", text_position="upper-side",
     cine_slam=[{"word": "watches", "text": "5 STOLEN WATCHES", "size": 110, "hold": 0.6}], source=LLOYD)
beat(5, "viral_podcast",
     "Lloyd's becomes the place for shipping news. Ship owners and captains back from overseas meet there to swap information.",
     photo="img/wm-mocha-1692.jpg", visual_look="warm-essay", motion="pan-right", font_style="viral-sans",
     text="The place for *shipping news*", text_position="lower", source=LLOYD)
beat(5, "kinetic_words",
     "Lloyd understood that information was the real product. He published a regular sheet of news on ships, cargo and foreign events, with correspondents in ports across Europe.",
     text="The real product: / *information*", image="img/wm-mocha-1692.jpg", style="replace",
     cine_transition="punch", source=LLOYD)
beat(5, "kinetic_words",
     "And when you know a lot about ships, a question follows. What if mine doesn't come back?",
     text="What if my ship / *doesn't come back*?", image="img/wm-mocha-1692.jpg", style="replace",
     retention="open-loop")
beat(5, "viral_podcast",
     "So, right there at the tables, people start selling insurance to ship owners.",
     photo="img/wm-london-coffeehouse.jpg", visual_look="warm-essay", motion="drift-up", font_style="viral-sans",
     text="Insurance, *sold over coffee*", text_position="lower", source=LLOYD)
beat(5, "map_pin",
     "By 1691, business is booming, and Lloyd moves to 16 Lombard Street, in the heart of the City.",
     place="16 Lombard Street", region="City of London", lat=51.5128, lon=-0.0865, zoom=3.4,
     fact="1691: Lloyd's moves to *Lombard Street*", pin_at="Lombard", eyebrow="1691", image="img/wm-garraways.jpg",
     source=LLOYD)
beat(5, "kinetic_words",
     "That coffee house grew into Lloyd's of London. Its own history says it founded the modern insurance industry.",
     text="A coffee house → / *Lloyd's of London*", image="img/wm-garraways.jpg", cine_transition="flash",
     retention="payoff", sfx=[{"type": "sparkle-magic", "word": "London"}], source=LLOYD)
beat(5, "viral_podcast",
     "Think about that. The kind of room a king called dangerous became a pillar of the economy.",
     photo="img/wm-london-coffeehouse.jpg", visual_look="warm-essay", motion="zoom-out", font_style="editorial-essay",
     text="'Dangerous' room → *pillar of the economy*", text_position="lower", retention="callback")

# =============================================================== 6 · PRUSSIA ===================================
beat(5, "question_hook",
     "But one king still thought he could beat coffee. And he had a very specific drink in mind instead. Any guesses?",
     question="Which drink did he *want instead*?", options=["Tea", "Beer", "Milk"], guess_seconds=3,
     image="img/wm-frederick-graff.jpg", retention="open-loop")
beat(6, "chapter_title",
     "A century later, the fight moves to Germany. Prussia, 1777. And if you're enjoying this series, now's a great moment to subscribe.",
     number=6, total=8, title="The *beer* king", kicker="PRUSSIA · 1777 TO 1781", image="img/wm-frederick-graff.jpg",
     cine_subscribe={"word": "subscribe", "text": "SUBSCRIBE"})
beat(6, "name_tag",
     "Meet Frederick the Great, King of Prussia.",
     name="Frederick the Great", role="King of Prussia", badge="Portrait: Anton Graff, 1781",
     image="img/wm-frederick-graff.jpg", at="Frederick")
beat(6, "quote_cinematic",
     "On September 13th, 1777, he puts out an anti-coffee manifesto. The line people remember: My people must drink beer.",
     quote="My people must drink *beer*.", author="Frederick the Great", role="anti-coffee manifesto",
     year="1777", image="img/wm-frederick-graff.jpg", source="HISTORY (as cited in trend report §4A.9)")
beat(6, "viral_podcast",
     "Then, in 1781, he goes further: a royal monopoly on roasting coffee.",
     photo="img/wm-coffee-beans.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="1781: a *royal roasting monopoly*", text_position="upper-side",
     cine_slam=[{"word": "monopoly", "text": "MONOPOLY.", "size": 150, "hold": 0.5}], source="GuildSomm")
beat(6, "kinetic_words",
     "In other words, roasting coffee becomes the king's business. Not yours.",
     text="Roasting coffee = / *the king's business*", image="img/wm-zimmermann-leipzig.jpg", style="replace",
     source="GuildSomm")
beat(6, "viral_podcast",
     "And the most famous detail? Reportedly, about four hundred disabled veterans were hired as coffee sniffers, to follow the smell of illegal roasting.",
     photo="img/wm-zimmermann-leipzig.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="'Coffee sniffers' *(reportedly)*", text_position="upper-side",
     cine_slam=[{"word": "sniffers", "text": "SNIFF.", "size": 160, "hold": 0.5}],
     source="Trend report §4A.9 (secondary/popular sources only)")
beat(6, "kinetic_words",
     "Reportedly. The evidence for the sniffers is thin, so hold that one loosely.",
     text="Evidence: *thin* / Hold it *loosely*", image="img/wm-zimmermann-leipzig.jpg", style="replace",
     retention="honesty")
beat(6, "question_hook",
     "So did Germany give up coffee? You already know the answer.",
     question="Did Germany *give up coffee*?", cta="You know the answer", guess_seconds=0,
     image="img/wm-coffee-beans.jpg", retention="you-moment")

# =============================================================== 7 · PSYCHOLOGY ================================
beat(7, "chapter_title",
     "So why do coffee bans keep backfiring? Two reasons. One is in your head. The other is in the room.",
     number=7, total=8, title="Why rulers fear *a coffee house*", kicker="THE PSYCHOLOGY", image="img/wm-vinyl-records.jpg")
beat(7, "name_tag",
     "If you watched our Christmas episode, you've met Jack Brehm. In 1966, at Duke University, students rated four music records.",
     name="Jack W. Brehm", role="Social psychologist · Duke University", badge="1966",
     image="img/wm-vinyl-records.jpg", at="Brehm", retention="callback", source="Brehm et al. (1966)")
beat(7, "kinetic_words",
     "When the record they'd ranked third was suddenly unavailable, they liked it more, not less.",
     text="Unavailable = / *more attractive*", image="img/wm-vinyl-records.jpg",
     cine_freeze={"word": "more", "text": "MORE.", "hold": 1.2}, source="Brehm et al. (1966)")
beat(7, "define_term",
     "Brehm called it reactance. When a freedom is threatened, you feel a push to win it back.",
     term="reactance", phonetic="/riˈæktəns/", pos="psychology",
     definition="the urge to *win back a threatened freedom*", example="Brehm, A Theory of Psychological Reactance (1966)",
     eyebrow="THE KEY WORD", highlight_at="freedom", image="assets/psychology-lab.jpg", source="APA Dictionary")
beat(7, "question_hook",
     "Quick test. Imagine I told you that from tomorrow, coffee is illegal for you. Be honest: how much do you want a cup right now?",
     question="Coffee is *illegal* from tomorrow. Want one now?", options=["Not really", "A bit", "Desperately"],
     guess_seconds=3, image="img/wm-coffee-beans.jpg", retention="you-moment")
beat(7, "viral_podcast",
     "Now picture a Londoner in 1675. The king says: no more coffee house. What does that little voice in your head say?",
     photo="img/wm-london-coffeehouse.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="'No more coffee house.'", text_position="lower", retention="you-moment")
beat(7, "kinetic_words",
     "Now I really want to go.",
     text="Now I *really* / want to go.", image="img/wm-london-coffeehouse.jpg", size=140, cine_transition="cut",
     retention="callback")
beat(7, "viral_podcast",
     "The second reason is in the room. Read the king's words again. Not coffee is bad for you. False and scandalous reports.",
     photo="img/wm-charles-ii.jpg", visual_look="noir-doc", motion="zoom-in", font_style="documentary-clean",
     text="Not the drink. *The reports.*", text_position="upper-side", source=PROC)
beat(7, "kinetic_words",
     "The target was never really the drink. It was the conversation.",
     text="Not the *drink*. / The *conversation*.", image="img/wm-london-coffeehouse.jpg", style="replace",
     cine_transition="flash", retention="payoff")
beat(7, "viral_podcast",
     "Mecca: a governor, by one account, mocked in verse. London: a king worried about reports. Both fears sound less like caffeine and more like people talking.",
     photo="img/wm-meddah-coffeehouse.jpg", visual_look="warm-essay", motion="drift-up", font_style="editorial-essay",
     text="Less *caffeine*, more *talking*", text_position="lower", source="C3 (one account); C5")
beat(7, "bad_vs_good",
     "So does every ban fail? No. But banning a place where people talk has a problem. The talking rarely stops. It just finds another table.",
     bad="Ban the room = *silence*", good="The talk *finds another table*",
     bad_label="WHAT RULERS EXPECT", good_label="WHAT OFTEN HAPPENS", bad_at="fail", good_at="table",
     title="Does every ban fail?", retention="re-hook")
beat(7, "question_hook",
     "So next time something gets banned, ask one question. Is this about the thing, or about what people say around it?",
     question="The thing, or *what people say around it*?", cta="Ask it every time", guess_seconds=0,
     image="img/wm-keep-out.jpg", retention="question")

# =============================================================== 8 · ENDING ====================================
beat(8, "chapter_overview",
     "Mecca, Istanbul, London, Prussia. Four bans, almost three centuries, and every time, the coffee outlasted the ban.",
     mode="complete", title="Journey *complete*", eyebrow="BANNED & BACKFIRED · EP. 2",
     reveal_words=["Mecca", "Istanbul", "London", "Prussia"])
beat(8, "versus_split",
     "Last episode, Christmas was banned, and it came back with a football. This time, coffee was banned, and it came back with an insurance market.",
     a_title="EP. 1: CHRISTMAS", a_sub="came back with a football", b_title="EP. 2: COFFEE", b_sub="came back with Lloyd's",
     a_image="img/wm-holly-snow.jpg", b_image="img/wm-garraways.jpg", winner="b", winner_at="market",
     winner_label="BACKFIRED", retention="callback")
beat(8, "question_hook",
     "Your turn. What's something that got more popular the moment someone tried to ban it? Tell me in the comments.",
     question="What got *more popular* after a ban?", cta="Tell me in the comments", guess_seconds=0,
     image="img/wm-coffee-beans.jpg", retention="comment-question")
beat(8, "end_screen",
     "And next time, the biggest ban in the series. America bans alcohol. Banned and Backfired, episode three.",
     question="Next: *Alcohol* was banned", eyebrow="BANNED & BACKFIRED · EP. 3", subscribe="SUBSCRIBE",
     videos=[{"title": "Christmas Was Banned. Here's Why It Backfired", "image": "img/wm-holly-snow.jpg"}],
     image="img/wm-coffee-beans.jpg", retention="tease")
