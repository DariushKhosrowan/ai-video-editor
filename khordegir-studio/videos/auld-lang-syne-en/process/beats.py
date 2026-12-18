# -*- coding: utf-8 -*-
"""Auld Lang Syne: the real story (English channel, history/facts) — SOURCE OF THE NARRATION.

Native English script for New Year's Eve 2026. Facts: only F1–F32 of ../FACT-AUDIT.md (sources opened 2026-12-18).
Legends and contested claims are said as such ("reportedly", "scholars debate", "one theory").

One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "COLD OPEN · MIDNIGHT", "short": "Cold open", "image": "img/wm-hogmanay.jpg"},
    {"title": "AN OLD SONG, WRITTEN DOWN", "short": "Burns, 1788", "image": "img/wm-burns.jpg"},
    {"title": "THE TUNE THAT CAME LATE", "short": "The tune", "image": "img/wm-thomson.jpg"},
    {"title": "FROM HOGMANAY TO NEW YORK", "short": "Hogmanay", "image": "img/wm-edinburgh.jpg"},
    {"title": "THE CANADIAN WHO OWNED MIDNIGHT", "short": "Lombardo", "image": "img/wm-lombardo.jpg"},
    {"title": "THE SONG OF TRUCES", "short": "War and peace", "image": "img/wm-truce.jpg"},
    {"title": "A SONG THAT CONQUERED THE WORLD", "short": "Worldwide", "image": "img/wm-hotaru.jpg"},
    {"title": "WHAT IT ACTUALLY MEANS", "short": "The meaning", "image": "img/wm-supper.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, template, say, **f):
    B.append((act, template, say, f))


LOOKS = ["noir-doc", "warm-essay"]
FONTS = ["documentary-clean", "editorial-essay"]
MOTIONS = ["zoom-in", "pan-right", "drift-up", "push-drift"]


def vp(act, say, photo, text, pos="lower", look="warm-essay", font="documentary-clean", motion="zoom-in", **f):
    beat(act, "viral_podcast", say, photo=photo, visual_look=look, motion=motion, font_style=font,
         text=text, text_position=pos, **f)


def kw(act, say, text, image, **f):
    f.setdefault("style", "replace")
    beat(act, "kinetic_words", say, text=text, image=image, **f)


LOC = "Library of Congress, Folklife Today (S. Winick, 31 Dec 2013)"
BBC = "BBC News (S. Brocklehurst, 31 Dec 2013)"
SMI = "Smithsonian Sidedoor, 'Auld Lang What?' (20 Dec 2023)"
WIKI = "Wikipedia: Auld Lang Syne"
BRIT = "Britannica: Auld Lang Syne"
ILL = "Illinois Public Media, Clef Notes (11 Dec 2024)"
OBP = "Open Book Publishers: Auld Lang Syne, a Song and its Culture"
YALE = "Yale University Press London blog (30 Dec 2022)"
WLOM = "Wikipedia: Guy Lombardo"

# ============================================================== 1 · COLD OPEN (≤ 40 s) ==========================
beat(1, "viral_podcast",
     "Every New Year's Eve, millions of people link arms and sing a song they don't understand.",
     photo="img/wm-hogmanay.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Midnight. *Millions* singing.", text_position="upper-side",
     shot={"from": {"x": 50, "y": 40, "z": 1.7}, "to": {"x": 50, "y": 50, "z": 1.05}},
     cine_slam=[{"word": "understand.", "text": "WHAT DOES IT MEAN?", "size": 110, "color": "white", "hold": 0.5}],
     retention="hook-consequence", sfx=[{"type": "riser-cinematic", "t": 0}], source=BBC)
kw(1, "The words are in Scots. The tune came after its poet died. And he claimed he only wrote it down.",
   "In Scots. / Tune added *later.* / *'Only wrote it down.'*", "img/wm-burns.jpg", cine_transition="flash",
   sfx=[{"type": "vine-boom", "word": "down."}], source=f"{LOC}; {ILL}")
vp(1, "So who really wrote Auld Lang Syne? And why does the whole world sing it at midnight?",
   "img/wm-ms.jpg", "Who *really* wrote it?", look="noir-doc", font="cinema-impact", source=LOC)
kw(1, "And the man who popularised it in America was Canadian. A cigar company paid for it. (pause)",
   "A Canadian. / *A cigar sponsor.*", "img/wm-lombardo.jpg", size=150, retention="silence",
   sfx=[{"type": "vinyl-stop", "word": "it."}], source=f"{BBC}; {SMI}")
beat(1, "question_hook",
     "Stay to the end. I'll show you the tune that came late, the cigars, and what it really means.",
     question="What does it *really* mean?", cta="Stay for the answer ↓", guess_seconds=0,
     image="img/wm-sheet.jpg", retention="payoff-promise", cine_tease="what it really means")
beat(1, "chapter_overview",
     "Here's the route. A poem from 1788, a late tune, a Canadian bandleader, a few wartime singalongs, and a trip around the world.",
     mode="overview", title="The *route*", eyebrow="NEW YEAR'S EVE 2026",
     reveal_words=["poem", "tune", "bandleader", "wartime", "world"])

# ============================================================== 2 · AN OLD SONG, WRITTEN DOWN ====================
beat(2, "chapter_title",
     "Start in Scotland, in 1788. Robert Burns is twenty-nine, and already famous as a poet.",
     number=2, total=8, title="An old song, *written down*", kicker="SCOTLAND · 1788",
     subtitle="Robert Burns, engraving after Alexander Nasmyth", image="img/wm-burns.jpg", source=f"{BRIT}; {LOC}")
vp(2, "He sends his friend Mrs Dunlop a song. It's an old song, he says, that has often thrilled through his soul.",
   "img/wm-dunlop.jpg", "1788: a letter to *Mrs Dunlop*", look="warm-essay", source=f"{LOC}; {OBP}")
beat(2, "quote_cinematic",
     "He even praises the long-dead poet who wrote it. Light be the turf on the breast of the heaven-inspired poet.",
     quote="Light be the turf on the breast of the *heaven-inspired Poet* who composed this glorious Fragment!",
     author="Robert Burns", role="Letter to Mrs Dunlop", year="c. 1788", image="img/wm-ms.jpg", source=LOC)
vp(2, "Later, he tells a publisher he took the words down from an old man's singing.",
   "img/wm-smm.jpg", "'*Taken down* from an old man'", look="noir-doc", motion="pan-right", source=f"{LOC}; {ILL}")
kw(2, "So did Burns write it? Or just collect it?",
   "Writer, / *or collector?*", "img/wm-burns.jpg", size=150, cine_transition="cut", source=LOC)
beat(2, "name_tag",
     "Here's the evidence. A court poet called Sir Robert Aytoun, who died in 1638, is thought to have written a poem that begins Should auld acquaintance be forgot.",
     name="Sir Robert Aytoun", role="Scots court poet (1570–1638), likely author", badge="THE OLDER POEM",
     image="img/wm-ms.jpg", at="Aytoun", source=f"{LOC}; {ILL}")
vp(2, "It's printed in 1711, in a collection Burns certainly knew. But it's a bitter poem about a lover gone cold, not a warm one about friends.",
   "img/wm-smm.jpg", "1711: *a colder poem*", look="noir-doc", motion="drift-up", source=f"{LOC}; {ILL}")
kw(2, "Other Scots poets, including Allan Ramsay in 1724, reused the same opening line. Burns inherited a whole tradition.",
   "Ramsay, 1724: / *same opening line*", "img/wm-ramsay.jpg", size=130, source=f"{ILL}; {WIKI}")
vp(2, "And the phrase itself? It goes back to at least 1568, in a ballad about fickle friends who only want your money.",
   "img/wm-bannatyne.jpg", "1568: *fickle friends*", look="noir-doc", motion="pan-right", source=ILL)
vp(2, "Here's the surprise. In Burns's earliest surviving manuscript, the toast isn't a cup of kindness. It's a draught of Malaga wine.",
   "img/wm-ms.jpg", "Malaga wine, *not kindness*", look="warm-essay", font="editorial-essay",
   cine_slam=[{"word": "Malaga", "text": "MALAGA WINE", "size": 120, "hold": 0.5}], retention="twist", source=LOC)
beat(2, "true_false",
     "Quick one. True or false? Burns wrote every single word of Auld Lang Syne. Three, two, one... False, almost certainly. He built it on older verses, then rewrote it again and again.",
     statement="Burns wrote *every word*", verdict="false", verdict_at="False,",
     guess_seconds=3, explanation="Most scholars credit him with *at least two verses*. The rest is older.",
     image="img/wm-burns.jpg", retention="re-hook", source=LOC)
beat(2, "question_hook",
     "So the words are a patchwork. But the tune? That's where the story gets stranger.",
     question="Whose *tune* is it?", cta="Next ↓", guess_seconds=0, image="img/wm-thomson.jpg",
     retention="open-loop", cine_tease="stranger")

# ============================================================== 3 · THE WRONG TUNE ===============================
beat(3, "chapter_title",
     "Here's the twist I promised. When the words were first printed, they weren't set to the tune you sing today.",
     number=3, total=8, title="The tune that *came late*", kicker="1796 · 1799",
     image="img/wm-smm.jpg", source=f"{LOC}; {ILL}")
vp(3, "Burns dies in 1796, aged thirty-seven. That year his words appear in the Scots Musical Museum, with a different melody.",
   "img/wm-smm.jpg", "1796: *Burns dies*", look="noir-doc", motion="zoom-in", source=f"{LOC}; {ILL}")
beat(3, "annotate_text",
     "He wrote to another editor that the air was, quote, but mediocre. Scholars think he meant that first tune, though they still debate it.",
     eyebrow="BURNS TO GEORGE THOMSON, 1793", paper="light",
     text="The air is but mediocre; but the following song, the old Song of the olden times, is enough to recommend any air.",
     marks=[{"phrase": "The air is but mediocre", "kind": "underline", "at": "mediocre;"},
            {"phrase": "enough to recommend any air", "kind": "circle", "at": "air."}],
     source=LOC)
beat(3, "name_tag",
     "That editor was George Thomson, in Edinburgh. He chose a different tune.",
     name="George Thomson", role="Edinburgh editor of Select Scottish Airs (1799)", badge="THE EDITOR",
     image="img/wm-thomson.jpg", at="Thomson", source=f"{LOC}; {BRIT}")
beat(3, "stat_counter",
     "In 1799, three years after Burns was dead, Thomson prints the words with the tune we know today.",
     value="99", prefix="17", label="the year the words met today's tune", eyebrow="THE WEDDING",
     count_at="1799,", color="accent", image="img/wm-thomson.jpg", source=f"{LOC}; {BBC}")
kw(3, "So the world's favourite New Year's song was matched after its poet died.",
   "Matched *after* / his death", "img/wm-thomson.jpg", cine_transition="punch", source=f"{LOC}; {WIKI}")
vp(3, "And that tune? Much older than both. A Scots pentatonic melody, probably once a quick, bouncing country dance.",
   "img/wm-sheet.jpg", "Once a *dance*", look="warm-essay", motion="pan-right", source=WIKI)
vp(3, "Experts suspect a dance called The Miller's Wedding. The composer William Shield also used a similar tune in 1782.",
   "img/wm-sheet2.jpg", "1782: *Shield's opera*", look="noir-doc", motion="drift-up", source=f"{WIKI}; {ILL}")
beat(3, "but_wait",
     "But wait. Nobody knows if this is the tune Burns would have picked.",
     sub="Burns's *real* tune?", at="wait", image="img/wm-thomson.jpg", retention="open-loop", source=f"{WIKI}; {LOC}")
vp(3, "Haydn arranged the song in the 1790s. Beethoven did too. And both used the brisk dance rhythm, not the slow, tearful version we sing.",
   "img/wm-haydn.jpg", "Haydn and Beethoven: *brisk*", look="warm-essay", font="editorial-essay", source=WIKI)
beat(3, "question_hook",
     "So how did a slow Scottish song end up as the soundtrack of New Year's Eve?",
     question="Why *New Year's Eve*?", cta="Next ↓", guess_seconds=0, image="img/wm-edinburgh.jpg", retention="open-loop")

# ============================================================== 4 · FROM HOGMANAY TO NEW YORK ===================
beat(4, "chapter_title",
     "It starts with Scots on the move. In the nineteenth century, emigrants carry the song to Canada and the United States.",
     number=4, total=8, title="From Hogmanay to *New York*", kicker="19TH CENTURY", image="img/wm-edinburgh.jpg",
     source=f"{BBC}; {YALE}")
beat(4, "define_term",
     "Back home, it belongs to Hogmanay, the Scots word for New Year's Eve.",
     term="Hogmanay", phonetic="/ˌhɒɡməˈneɪ/", pos="noun",
     definition="the Scots name for *New Year's Eve*, and its celebrations",
     example="Sung at midnight, arms linked", eyebrow="THE KEY WORD", image="img/wm-hogmanay.jpg",
     source=f"{BRIT}; {WIKI}")
vp(4, "But it wasn't a New Year song at first. From about 1818, it's sung at Burns suppers, and it also ends parties and dances.",
   "img/wm-supper.jpg", "From 1818: *Burns suppers*", look="warm-essay", source=YALE)
beat(4, "annotate_text",
     "By 1890, The Scotsman describes Edinburgh's midnight. Bottles everywhere, the crowd swaying, and the steeple bells chiming Auld Lang Syne.",
     eyebrow="THE SCOTSMAN · 1 JANUARY 1890", paper="light",
     text="Bottles were much in evidence, the swaying of the crowd, the New Year was pledged, the steeple bells afterwards chimed 'Auld Lang Syne.'",
     marks=[{"phrase": "Bottles were much in evidence", "kind": "underline", "at": "Bottles"},
            {"phrase": "the steeple bells afterwards chimed 'Auld Lang Syne.'", "kind": "circle", "at": "chiming"}],
     source=SMI)
vp(4, "In 1895, The New York Times lists the bells at Trinity Church. Auld Lang Syne is one of four songs, not yet the song.",
   "img/wm-edinburgh.jpg", "1895: *one of four*", look="noir-doc", motion="pan-right", source=SMI)
beat(4, "but_wait",
     "But wait. What about the famous crossed arms?",
     sub="The *crossed arms*?", at="wait", image="img/wm-supper.jpg", retention="open-loop", source=BBC)
vp(4, "In Scotland, you cross arms only at the last verse, at the line gie's a hand o' thine. Most of the world crosses them from the first note.",
   "img/wm-supper.jpg", "Cross arms at *'gie's a hand'*", look="warm-essay", source=f"{BBC}; {WIKI}")
kw(4, "The linked-arms circle took shape in the mid-nineteenth century, among Freemasons and other fraternal groups.",
   "Mid-1800s: / *Freemasons*", "img/wm-supper.jpg", size=140, source=WIKI)
beat(4, "bad_vs_good",
     "In 2000, some papers scolded the Queen for not crossing her arms properly. Yet she was following Scottish custom.",
     bad="Arms crossed *from the start*", good="Arms crossed *at the last verse*",
     bad_label="Common", good_label="Scottish", bad_at="properly.", good_at="custom.",
     title="The correct way", retention="re-hook", source=f"{WIKI}; {BBC}")
beat(4, "question_hook",
     "But in America, it took one New York ballroom to turn it into the sound of midnight.",
     question="Which *ballroom*?", cta="Next ↓", guess_seconds=0, image="img/wm-roosevelt.jpg", retention="open-loop")

# ============================================================== 5 · THE CANADIAN WHO OWNED MIDNIGHT ============
beat(5, "chapter_title",
     "New Year's Eve, 1929. A Canadian bandleader is playing the Roosevelt Hotel in New York.",
     number=5, total=8, title="The Canadian who *owned midnight*", kicker="NEW YORK · 1929",
     image="img/wm-roosevelt.jpg", source=f"{SMI}; {YALE}")
beat(5, "name_tag",
     "His name is Guy Lombardo. His band is called the Royal Canadians.",
     name="Guy Lombardo", role="Bandleader · born London, Ontario, 1902", badge="1929",
     image="img/wm-lombardo.jpg", at="Lombardo", source=f"{WLOM}; {SMI}")
vp(5, "He grew up in Ontario, near a big Scottish community. The story goes he remembered the song closing their dances.",
   "img/wm-lombardo.jpg", "Ontario: *Scottish dances*", look="warm-essay", source=f"{BBC}; {SMI}")
kw(5, "At the stroke of midnight, his band plays Auld Lang Syne. On live radio.",
   "Midnight. / *Auld Lang Syne.*", "img/wm-roosevelt.jpg", cine_transition="punch", source=f"{SMI}; {YALE}")
beat(5, "stat_counter",
     "He does it for decades, first on radio, then on television. For almost half a century.",
     value="29", prefix="19", label="to the 1970s: his New Year's Eve broadcasts", eyebrow="THE TRADITION",
     count_at="decades,", color="accent", image="img/wm-lombardo.jpg", source=f"{BBC}; {ILL}")
kw(5, "And who sponsored the broadcast? Robert Burns cigars. A cigar named after the poet.",
   "Sponsor: / *Robert Burns cigars*", "img/wm-lombardo.jpg", size=140, cine_transition="cut",
   sfx=[{"type": "vine-boom", "word": "cigars."}], retention="twist", source=BBC)
vp(5, "Even now, Times Square plays the opening of Lombardo's 1947 recording right after the ball drops.",
   "img/wm-timessq.jpg", "Still played *every year*", look="noir-doc", motion="pan-right", source=WIKI)
beat(5, "but_wait",
     "But wait. A Smithsonian curator has another theory. It begins four years earlier, at the cinema.",
     sub="Another *theory*", at="wait", image="img/wm-goldrush.jpg", retention="open-loop", source=SMI)
vp(5, "In 1925, Charlie Chaplin's The Gold Rush has a New Year's Eve scene. His lonely prospector waits, while a dance hall sings Auld Lang Syne without him.",
   "img/wm-goldrush.jpg", "1925: *The Gold Rush*", look="noir-doc", font="cinema-impact", source=f"{SMI}; {BBC}")
beat(5, "bad_vs_good",
     "Two theories: a bandleader, or a film. But the likeliest truth is both, plus church bells, newspapers, records and radio, all working together.",
     bad="One *single cause*", good="Many *small pushes*",
     bad_label="Myth", good_label="Likelier", bad_at="theories:", good_at="together.",
     title="How a tradition forms", retention="re-hook", source=f"{OBP}; {SMI}")
beat(5, "question_hook",
     "And the song was already doing something else too. It kept turning up in moments of peace between enemies.",
     question="A song for *enemies*?", cta="Next ↓", guess_seconds=0, image="img/wm-truce.jpg", retention="open-loop")

# ============================================================== 6 · THE SONG OF TRUCES ==========================
beat(6, "chapter_title",
     "Christmas 1914, the Western Front. A Scots Guards officer, Sir Edward Hulse, writes home about the truce.",
     number=6, total=8, title="The song of *truces*", kicker="1861 TO 1997", image="img/wm-truce.jpg", source=BBC)
beat(6, "quote_cinematic",
     "It was absolutely astounding, he says. If I had seen it on a cinematograph, I should have sworn it was faked.",
     quote="Absolutely astounding, and if I had seen it on a *cinematograph* I should have sworn it was *faked*.",
     author="Sir Edward Hulse", role="Scots Guards, letter, Christmas 1914", year="1914", image="img/wm-truce.jpg", source=BBC)
kw(6, "By his account, British and German soldiers sang together. Good King Wenceslas, then a soldiers' song, and finally Auld Lang Syne.",
   "Wenceslas. / A soldiers' song. / *Auld Lang Syne.*", "img/wm-truce.jpg", cine_transition="ink", source=BBC)
vp(6, "In the American Civil War, a US military historian says the Union tried to restrain it, because it made soldiers long for home.",
   "img/wm-appomattox.jpg", "Civil War: *too homesick?*", look="noir-doc", motion="drift-up", source=BBC)
kw(6, "But after the surrender terms were signed, General Grant reportedly ordered the band to play it. A song for healing.",
   "Grant, reportedly: / *'Play it.'*", "img/wm-appomattox.jpg", size=140, source=BBC)
vp(6, "And on the night of June 30th, 1997, police bands played it as Hong Kong's last British governor, Chris Patten, left Government House.",
   "img/wm-hongkong.jpg", "30 June 1997: *Hong Kong*", look="warm-essay", motion="pan-right", source=WIKI)
beat(6, "stat_counter",
     "The first known recording? 1898, on a wax cylinder, during an expedition to the Torres Strait islands.",
     value="98", prefix="18", label="year of the first known recording, on wax cylinder", eyebrow="FIRST RECORDING",
     count_at="1898,", color="accent", image="img/wm-sheet.jpg", retention="twist", source=WIKI)
kw(6, "It's a song for endings. And it's an ending that always feels like a beginning.",
   "A song for *endings.*", "img/wm-hongkong.jpg", size=150, cine_transition="cut", source=f"{WIKI}")
beat(6, "question_hook",
     "So how did a Scots song end up a Japanese graduation anthem and a Korean national anthem?",
     question="Japan? *Korea?*", cta="Next ↓", guess_seconds=0, image="img/wm-hotaru.jpg", retention="open-loop")

# ============================================================== 7 · A SONG THAT CONQUERED THE WORLD ============
beat(7, "chapter_title",
     "Start in Japan. In the 1890s, an American teacher, Luther Whiting Mason, puts the tune into the school curriculum.",
     number=7, total=8, title="A song that *conquered the world*", kicker="JAPAN · KOREA · THE WORLD",
     image="img/wm-hotaru.jpg", source=BBC)
beat(7, "map_pin",
     "New words are written. The song becomes Hotaru no Hikari, the light of the fireflies.",
     place="Tokyo", region="Japan", lat=35.6762, lon=139.6503, zoom=3,
     fact="*Hotaru no Hikari*: a graduation song", pin_at="Hotaru", eyebrow="JAPAN", image="img/wm-hotaru.jpg",
     source=f"{BBC}; {WIKI}")
vp(7, "Today it plays at graduations. Shops play it to tell customers we're closing. And it ends the big New Year's Eve TV show, Kōhaku Uta Gassen.",
   "img/wm-hotaru.jpg", "Closing time, *Japan-style*", look="warm-essay", motion="pan-right", source=f"{BBC}; {WIKI}")
beat(7, "map_pin",
     "In Korea, the tune served as the anthem of the exile government from 1919, and again for South Korea from 1945 to 1948, with different words.",
     place="Seoul", region="South Korea", lat=37.5665, lon=126.9780, zoom=3,
     fact="Anthem tune, *1919 to 1948*", pin_at="Korea,", eyebrow="KOREA", image="img/wm-korea.jpg",
     source=f"{WIKI}; {BBC}")
kw(7, "The Maldives used it for its national anthem until 1972.",
   "The Maldives, / *until 1972*", "img/wm-korea.jpg", size=140, cine_transition="cut", source=WIKI)
vp(7, "In China, it's so established that many people assume it's a native song.",
   "img/wm-sheet.jpg", "China: *'a native song?'*", look="warm-essay", source=BBC)
kw(7, "So why does it travel so well?",
   "Why does it / *travel so well?*", "img/wm-sheet.jpg", size=140, retention="open-loop", source=WIKI)
vp(7, "Its pentatonic scale, five notes, matches scales used in Japan, Korea, India, China and beyond. It feels familiar almost everywhere.",
   "img/wm-sheet.jpg", "Five notes, *everywhere*", look="noir-doc", motion="drift-up", source=WIKI)
beat(7, "stat_counter",
     "In 1999, Kenny G's instrumental reached number seven on the Billboard Hot 100, then the oldest song ever to chart there.",
     value="7", prefix="#", label="Kenny G, Hot 100, 1999: oldest-written song to chart then", eyebrow="STILL CHARTING",
     count_at="seven", color="accent", image="img/wm-sheet.jpg", retention="re-hook", source=WIKI)
beat(7, "question_hook",
     "So after all of that, what do the words actually say?",
     question="What does it *say*?", cta="The answer ↓", guess_seconds=0, image="img/wm-ms.jpg",
     retention="payoff-setup")

# ============================================================== 8 · WHAT IT ACTUALLY MEANS ======================
beat(8, "chapter_title",
     "Back to those words. Auld lang syne literally means old long since. Times long past.",
     number=8, total=8, title="What it *actually* means", kicker="THE PAYOFF", image="img/wm-hogmanay.jpg",
     source=f"{BRIT}; {BBC}")
beat(8, "define_term",
     "And the S is a proper S. Syne, not zyne. Like sign, without the G.",
     term="auld lang syne", phonetic="/ˌɔːld lɑŋ ˈsaɪn/", pos="phrase",
     definition="*old long since*: times long past; for old times' sake",
     example="'Syne' rhymes with 'mine'", eyebrow="THE KEY PHRASE", image="img/wm-ms.jpg", source=f"{BRIT}; {BBC}")
vp(8, "Should auld acquaintance be forgot? That isn't an order. It's a question, and the answer is no. We won't forget.",
   "img/wm-hogmanay.jpg", "A *question*, not an order", look="warm-essay", source=WIKI)
beat(8, "annotate_text",
     "The chorus says it all. We'll take a cup o' kindness yet, for the sake of old times. A Burns scholar calls it a song of reunion, not parting.",
     eyebrow="BURNS · THE CHORUS", paper="light",
     text="For auld lang syne, my dear, for auld lang syne, we'll tak a cup o' kindness yet, for auld lang syne.",
     marks=[{"phrase": "we'll tak a cup o' kindness yet", "kind": "underline", "at": "kindness"},
            {"phrase": "my dear", "kind": "circle", "at": "reunion,"}],
     source=f"{LOC}; {BBC}")
vp(8, "Most of us only sing the first verse. The rest has two old friends who paddled in the stream as children, and now have seas between them.",
   "img/wm-cottage.jpg", "*Seas between us* braid hae roar'd", look="noir-doc", motion="drift-up", source=f"{LOC}; {WIKI}")
beat(8, "true_false",
     "One last quiz. True or false? The song says for the sake of auld lang syne. Three, two, one... False. Those words aren't in it. People just add them.",
     statement="The song says '*for the sake of* auld lang syne'", verdict="false", verdict_at="False.",
     guess_seconds=3, explanation="Burns just writes 'for auld lang syne'. The *'sake of'* is added.",
     image="img/wm-ms.jpg", retention="re-hook", source=BBC)
beat(8, "quote_cinematic",
     "My favourite take is Harry's, in When Harry Met Sally. My whole life, I don't know what this song means.",
     quote="My whole life, *I don't know what this song means.*",
     author="Harry, When Harry Met Sally", role="1989 film", year="1989", image="img/wm-hogmanay.jpg", source=f"{BBC}; {SMI}")
beat(8, "timeline_track",
     "A 1711 poem. Burns's version in 1788. The tune in 1799. Lombardo's midnight in 1929.",
     eyebrow="THE LONG WAY ROUND", title="A *song* in four steps", current=1,
     events=[{"date": "1711", "title": "Old poem", "text": "printed", "at": "1711"},
             {"date": "1788", "title": "Burns", "text": "writes it down", "at": "1788."},
             {"date": "1799", "title": "The tune", "text": "Thomson", "at": "1799."},
             {"date": "1929", "title": "Midnight", "text": "Lombardo", "at": "1929."}],
     source=f"{LOC}; {BBC}; {SMI}")
vp(8, "So tonight, when you cross your arms, you're singing a patchwork poem, a borrowed tune, and a promise: we won't forget each other.",
   "img/wm-hogmanay.jpg", "A song about *not forgetting*", look="warm-essay", font="editorial-essay",
   retention="callback", source=f"{BBC}; {LOC}")
beat(8, "question_hook",
     "Which fact surprised you most? Tell me in the comments, and Happy New Year.",
     question="Which fact *surprised you*?", options=["The late tune", "The cigars", "Malaga wine"], cta="Tell me in the comments",
     guess_seconds=0, image="img/wm-hogmanay.jpg", retention="comment-question")
beat(8, "end_screen",
     "Next time: another true story that's stranger than fiction. Subscribe so you don't miss it.",
     question="Next: *stranger than fiction*", eyebrow="ENGLISH CONVEY", subscribe="SUBSCRIBE",
     videos=[{"title": "The 4,000-Year-Old Promise You'll Break in January", "image": "img/wm-hogmanay.jpg"},
             {"title": "Coffee Was Banned. Here's Why It Backfired.", "image": "img/wm-lombardo.jpg"}],
     image="img/wm-hogmanay.jpg", retention="tease")
