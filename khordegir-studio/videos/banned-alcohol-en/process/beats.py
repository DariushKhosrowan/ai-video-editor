# -*- coding: utf-8 -*-
"""Alcohol Was Banned (English channel, Banned & Backfired ep. 3) — SOURCE OF THE NARRATION.

Native English script. Facts: only A1–A20 of ../FACT-AUDIT.md (every source re-opened on 2026-12-14).
Narration: written by hand on the ep. 2 (coffee) structure → self-critique against MASTER-PROMPT.md retention rules
(see ../gemini/self-critique.md; no Gemini call this round).

One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "COLD OPEN · NEW YORK 1926", "short": "Cold open", "image": "img/wm-bellevue.jpg"},
    {"title": "THE NOBLE EXPERIMENT", "short": "1920", "image": "img/wm-saloon-1906.jpg"},
    {"title": "SPEAKEASY NATION", "short": "Speakeasies", "image": "img/wm-speakeasy-dubois.jpg"},
    {"title": "THE BOSS", "short": "Capone", "image": "img/wm-capone-mugshot.jpg"},
    {"title": "THE CHEMIST'S WAR", "short": "The poison", "image": "img/wm-rumrunner-cargo.jpg"},
    {"title": "THE BILL", "short": "Repeal", "image": "img/wm-fdr-beer-bill.jpg"},
    {"title": "WHY BANS BACKFIRE", "short": "Your brain", "image": "img/wm-vinyl-records.jpg"},
    {"title": "BANNED & BACKFIRED", "short": "The pattern", "image": "img/wm-leach-sewer.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, template, say, **f):
    B.append((act, template, say, f))


SLATE = "Blum, D. (2010). The Chemist's War. Slate"
CA18 = "Constitution Annotated, Amdt18.4 (Congress.gov)"
CA_REP = "Constitution Annotated, Amdt18.9 (Congress.gov)"
PBS = "PBS, Prohibition (Ken Burns): Unintended Consequences (M. Lerner)"
MOB_SP = "Mob Museum: The Speakeasies of the 1920s"
MOB_CR = "Mob Museum: Prohibition Profits Transformed the Mob"
FBI = "FBI History: Al Capone"
MCNY = "Museum of the City of New York blog (Whalen 1930 estimate)"
MIRON = "Miron & Zwiebel (1991), NBER WP 3675 / AER 81(2)"
MAZIS = "Mazis, Settle & Leslie (1973), J. Marketing Research 10(4)"
STAT = "48 Stat. 16 (Cullen–Harrison Act, 22 Mar 1933), govinfo.gov"
HOUSE = "US House History: Ratification of the Twenty-first Amendment"
NARA = "National Archives: 21st Amendment"

# =============================================================== 1 · COLD OPEN (≤ 40 s) ========================
beat(1, "viral_podcast",
     "Christmas Eve, 1926. A man stumbles into Bellevue Hospital in New York, telling the nurses Santa Claus is right behind him, with a baseball bat.",
     photo="img/wm-bellevue.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Christmas Eve *1926*", text_position="upper-side",
     shot={"from": {"x": 50, "y": 40, "z": 1.8}, "to": {"x": 50, "y": 50, "z": 1.05}},
     cine_slam=[{"word": "Santa", "text": "SANTA?", "size": 160, "color": "white", "hold": 0.5}],
     retention="hook-consequence", sfx=[{"type": "riser-cinematic", "t": 0}],
     source=SLATE)
beat(1, "stat_counter",
     "He dies. By Christmas night, eight people are dead from what they drank.",
     value="8", label="dead from alcohol at Bellevue by Christmas night, 1926", eyebrow="ONE HOSPITAL · ONE NIGHT",
     count_at="eight", color="danger", image="img/wm-bellevue.jpg", source=SLATE)
beat(1, "kinetic_words",
     "This is Prohibition. Alcohol is banned. And Washington has ordered industrial alcohol made more poisonous, to scare people off it.",
     text="Alcohol: *banned* / Industrial alcohol: *more poison*", image="img/wm-leach-sewer.jpg", style="replace",
     cine_transition="flash", sfx=[{"type": "vine-boom", "word": "poisonous"}], source=SLATE)
beat(1, "viral_podcast",
     "People drank it anyway. (pause)",
     photo="img/wm-speakeasy-dubois.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="People drank it *anyway*.", text_position="lower", retention="silence",
     sfx=[{"type": "vinyl-stop", "word": "anyway"}], source=SLATE)
beat(1, "question_hook",
     "America banned alcohol to fix the country. It backfired. And at the end, I'll show you the one word that says the quiet part out loud.",
     question="The *one word* that ended Prohibition?", cta="Stay for the answer ↓", guess_seconds=0,
     image="img/wm-fdr-beer-bill.jpg", retention="payoff-promise", cine_tease="the quiet part")
beat(1, "chapter_overview",
     "This is Banned and Backfired, episode three. The law, the speakeasies, the gangster, the poison, the bill, and your own brain.",
     mode="overview", title="The *route*", eyebrow="BANNED & BACKFIRED · EP. 3",
     reveal_words=["law", "speakeasies", "gangster", "poison", "bill", "brain"])

# =============================================================== 2 · THE NOBLE EXPERIMENT ======================
beat(2, "chapter_title",
     "Rewind six years. January 17th, 1920. Prohibition takes effect, written into the Constitution itself.",
     number=2, total=8, title="The noble *experiment*", kicker="USA · 17 JANUARY 1920",
     subtitle="The Eighteenth Amendment takes effect", image="img/wm-asl-white-house.jpg", source=CA18)
beat(2, "viral_podcast",
     "The Eighteenth Amendment bans the manufacture, sale and transportation of intoxicating liquor. The saloon is finished.",
     photo="img/wm-saloon-1906.jpg", visual_look="warm-essay", motion="pan-right", font_style="documentary-clean",
     text="Make it. Sell it. Move it. *Banned.*", text_position="lower",
     cine_slam=[{"word": "finished", "text": "CLOSED.", "size": 150, "hold": 0.5}], source=CA18)
beat(2, "true_false",
     "Quick one. True or false? Under Prohibition, drinking alcohol was a crime. Three, two, one... False.",
     statement="Under Prohibition, *drinking* was a crime", verdict="false", verdict_at="False.",
     guess_seconds=3, explanation="Making, selling and moving it were banned. *Drinking it* was not.",
     image="img/wm-saloon-1906.jpg", retention="re-hook", source=f"{CA18}; {PBS}")
beat(2, "kinetic_words",
     "The law went after the supply. Owning a bottle, or drinking it, wasn't banned. Keep that loophole in mind.",
     text="Drinking it: *not banned* / Keep that in mind", image="img/wm-saloon-1906.jpg", style="replace",
     retention="open-loop", source=PBS)
beat(2, "name_tag",
     "The enforcement law, named after Congressman Andrew Volstead, covered beer and wine too. Stricter than many expected.",
     name="Andrew Volstead", role="Congressman · the Volstead Act (1919)", badge="Minnesota",
     image="img/wm-volstead.jpg", at="Volstead", source=PBS)
beat(2, "stat_counter",
     "But here's the strange part. By 1910, taxes on alcohol were more than thirty percent of all federal tax revenue.",
     value="30", prefix="+", suffix="%", label="of US federal tax revenue came from alcohol taxes (1910)",
     eyebrow="THE CASH MACHINE", count_at="thirty", color="accent", image="img/wm-saloon-1906.jpg",
     retention="re-hook", source=f"{CA18} (citing Okrent, Last Call)")
beat(2, "kinetic_words",
     "So how do you give that up? With a new tax. The income tax, allowed by the Constitution from 1913, could replace the alcohol money.",
     text="Lost: *alcohol tax* / Replacement: *income tax*", image="img/wm-asl-white-house.jpg",
     cine_transition="punch", source=CA18)
beat(2, "name_tag",
     "Back in 1917, Senator Henry Cabot Lodge had warned the ban would be impossible to enforce, and widely disobeyed.",
     name="Henry Cabot Lodge", role="US Senator · warned in 1917", badge="1917", image="img/wm-lodge.jpg",
     at="Lodge", source=CA18)
beat(2, "kinetic_words",
     "He was right. And the loopholes showed up almost immediately.",
     text="He was *right*.", image="img/wm-lodge.jpg", size=140, cine_transition="cut")
beat(2, "viral_podcast",
     "Doctors could still prescribe whiskey, as medicine. In New York State, the number of registered pharmacists tripled.",
     photo="img/wm-whiskey-prescription.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="Whiskey, *by prescription*", text_position="upper-side",
     cine_slam=[{"word": "tripled", "text": "×3 PHARMACISTS", "size": 110, "hold": 0.6}], source=PBS)
beat(2, "question_hook",
     "So if the saloons were closed, where did everyone go to drink? Somewhere you had to whisper.",
     question="Saloons closed. So where did *everyone go*?", cta="Whisper it ↓", guess_seconds=0,
     image="img/wm-speakeasy-dubois.jpg", retention="open-loop", cine_tease="you had to whisper")

# =============================================================== 3 · SPEAKEASY NATION ==========================
beat(3, "chapter_title",
     "Welcome to the speakeasy. The most popular place in America that officially didn't exist.",
     number=3, total=8, title="Speakeasy *nation*", kicker="NEW YORK · 1920s",
     subtitle="Painting: Guy Pène du Bois, Speakeasy (1925)", image="img/wm-speakeasy-dubois.jpg")
beat(3, "define_term",
     "The nickname came from how quietly you said the password at the door, so the police wouldn't overhear. Speak easy.",
     term="speakeasy", phonetic="/ˈspiːkˌiːzi/", pos="noun",
     definition="an illegal bar, named for how *quietly* you spoke the password",
     example="New York, 1920s: password at the door, peephole, bribed cop outside", eyebrow="THE KEY WORD",
     highlight_at="quietly", image="img/wm-speakeasy-dubois.jpg", source=MOB_SP)
beat(3, "stat_counter",
     "How many? In 1930, New York's police commissioner estimated thirty-two thousand in the city alone. About twice its legal saloons before the ban.",
     value="32000", label="speakeasies in New York City (police commissioner's estimate, 1930)", eyebrow="ONE CITY",
     context="about twice New York's legal saloons before Prohibition", count_at="thousand", color="danger",
     image="img/wm-speakeasy-dubois.jpg", source=MCNY)
beat(3, "kinetic_words",
     "Other estimates went as high as a hundred thousand. Nobody really knows. That's the point of a secret bar.",
     text="Estimates: *32,000 to 100,000* / Nobody really knows", image="img/wm-speakeasy-dubois.jpg",
     style="replace", retention="honesty", source=MCNY)
beat(3, "viral_podcast",
     "And something else changed. The old saloon had catered to men. In the speakeasy, men and women drank together.",
     photo="img/wm-speakeasy-dubois.jpg", visual_look="vibrant-hook", motion="pan-left", font_style="editorial-essay",
     text="Men *and women*, same bar", text_position="lower", source=MOB_SP)
beat(3, "kinetic_words",
     "The liquor was often awful, so bars hid it with ginger ale, juice and sugar. That helped make the cocktail a lasting habit.",
     text="Bad liquor → / *the cocktail*", image="img/wm-speakeasy-dubois.jpg", cine_transition="punch",
     source=f"{MOB_SP}; MCNY")
beat(3, "bad_vs_good",
     "What the law wanted: fewer places to drink. What it got: tens of thousands of hidden ones. No licence, no inspection, no tax.",
     bad="Fewer places *to drink*", good="Thousands of *hidden* bars",
     bad_label="WHAT THE LAW WANTED", good_label="WHAT IT GOT", bad_at="wanted", good_at="got",
     title="Ban the saloon…", source=MCNY)
beat(3, "viral_podcast",
     "And every one of those bars needed a supplier. Someone had to brew it, smuggle it, and protect it.",
     photo="img/wm-detroit-brewery.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Brew it. Smuggle it. *Protect it.*", text_position="upper-side",
     cine_slam=[{"word": "protect", "text": "PROTECT.", "size": 150, "hold": 0.5}], source=MOB_CR)
beat(3, "question_hook",
     "Which is how a kid from Brooklyn, who quit school after sixth grade, ended up running Chicago.",
     question="How did a 6th-grade dropout *run Chicago*?", cta="Next ↓", guess_seconds=0,
     image="img/wm-chicago-gangland-map.jpg", retention="open-loop", cine_tease="running Chicago", source=FBI)

# =============================================================== 4 · THE BOSS ==================================
beat(4, "chapter_title",
     "Chicago, 1925. Al Capone takes over the Outfit. He's twenty-six. And if you're enjoying this, now's a great moment to subscribe.",
     number=4, total=8, title="The *boss*", kicker="CHICAGO · 1925 TO 1931", image="img/wm-capone-mugshot.jpg",
     cine_subscribe={"word": "subscribe", "text": "SUBSCRIBE"}, source=f"{FBI}; {MOB_CR}")
beat(4, "name_tag",
     "Alphonse Capone. Born in Brooklyn in 1899. Soon, one of the most famous gangsters in America.",
     name="Al Capone", role="Boss of the Chicago Outfit from 1925", badge="b. 1899, Brooklyn",
     image="img/wm-capone-mugshot.jpg", at="Capone", source=FBI)
beat(4, "stat_counter",
     "At its height, his operation brought in an estimated one hundred million dollars a year. Beer, liquor, gambling, and other rackets.",
     value="100", prefix="$", suffix="M", label="estimated yearly revenue of Capone's operation (late 1920s)",
     eyebrow="PER YEAR", count_at="hundred", color="accent", image="img/wm-chicago-gangland-map.jpg", source=MOB_CR)
beat(4, "viral_podcast",
     "At one point, he reportedly paid police half a million dollars a month to look the other way.",
     photo="img/wm-chicago-gangland-map.jpg", visual_look="noir-doc", motion="pan-right", font_style="cinema-impact",
     text="$500,000 *a month* to police", text_position="upper-side",
     cine_slam=[{"word": "month", "text": "$500,000 / MONTH", "size": 110, "hold": 0.6}], source=MOB_CR)
beat(4, "kinetic_words",
     "Before Prohibition, the phrase organized crime wasn't even in popular use. Prohibition gave the gangs a business plan.",
     text="'Organized crime': / a *Prohibition* word", image="img/wm-chicago-gangland-map.jpg", style="replace",
     source=MOB_CR)
beat(4, "viral_podcast",
     "Then, February 14th, 1929. Seven men from a rival gang are machine-gunned against a garage wall in Chicago.",
     photo="img/wm-chicago-gangland-map.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="St. Valentine's Day, *1929*", text_position="upper-side",
     cine_slam=[{"word": "Seven", "text": "7", "size": 220, "color": "danger", "hold": 0.5}], source=FBI)
beat(4, "kinetic_words",
     "It's blamed on Capone's mob. Capone himself is in Florida. And the country is horrified.",
     text="Blamed on Capone. / He's in *Florida*.", image="img/wm-capone-mugshot.jpg", style="replace",
     source=f"{FBI}; {MOB_CR}")
beat(4, "question_hook",
     "So how do you take down a man the law can't seem to touch? Not for murder. Not for bootlegging. Any guesses?",
     question="What finally *took Capone down*?", options=["Murder", "Bootlegging", "Taxes"], guess_seconds=3,
     image="img/wm-capone-mugshot.jpg", retention="re-hook")
beat(4, "viral_podcast",
     "Taxes. In 1931, Capone is convicted of tax evasion and sentenced to eleven years. Part of it, he serves on Alcatraz.",
     photo="img/wm-alcatraz.jpg", visual_look="noir-doc", motion="zoom-out", font_style="cinema-impact",
     text="Tax evasion. *11 years.*", text_position="upper-side",
     cine_slam=[{"word": "Taxes.", "text": "TAXES.", "size": 170, "hold": 0.6}], retention="payoff", source=FBI)
beat(4, "kinetic_words",
     "But Washington's strangest weapon in this war wasn't a tax inspector. It was a chemist.",
     text="Washington's weapon: / *a chemist*", image="img/wm-rumrunner-cargo.jpg", cine_transition="ink",
     retention="open-loop", cine_tease="a chemist")

# =============================================================== 5 · THE CHEMIST'S WAR =========================
beat(5, "chapter_title",
     "Remember the man at Bellevue, running from Santa Claus? Here's the story behind his glass.",
     number=5, total=8, title="The chemist's *war*", kicker="WASHINGTON · 1926 TO 1933",
     subtitle="The story behind the glass", image="img/wm-bellevue.jpg", retention="callback", source=SLATE)
beat(5, "viral_podcast",
     "With smuggling from Canada slowed, the gangs turned to industrial alcohol, the kind made for paints and fuels.",
     photo="img/wm-rumrunner-cargo.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="Smuggling slows. *Industrial alcohol* it is.", text_position="lower", source=SLATE)
beat(5, "define_term",
     "Industrial alcohol is denatured: chemicals are added to make it undrinkable. So the gangs hired their own chemists, to take the chemicals back out.",
     term="denatured alcohol", phonetic="/diːˈneɪtʃəd/", pos="noun",
     definition="alcohol with chemicals added to make it *undrinkable*",
     example="Bootleggers' chemists 'renatured' it and sold it as liquor", eyebrow="THE KEY WORD",
     highlight_at="denatured", image="img/wm-rumrunner-cargo.jpg", source=SLATE)
beat(5, "stat_counter",
     "The Treasury estimated that sixty million gallons of it were being stolen every year.",
     value="60", suffix="M", label="gallons of industrial alcohol stolen a year (Treasury, mid-1920s)",
     eyebrow="STOLEN · PER YEAR", count_at="sixty", color="danger", image="img/wm-detroit-brewery.jpg", source=SLATE)
beat(5, "kinetic_words",
     "So the government made the recipe deadlier. By 1927, up to ten percent methyl alcohol. Wood alcohol. It can blind you, or kill you.",
     text="Methyl alcohol: / *up to 10%*", image="img/wm-detroit-brewery.jpg",
     cine_freeze={"word": "deadlier", "text": "DEADLIER.", "hold": 1.0}, source=SLATE)
beat(5, "quote_cinematic",
     "New York's chief medical examiner, Charles Norris, was furious. The government knows, he said, it is not stopping drinking by putting poison in alcohol.",
     quote="The government knows it is *not stopping drinking* by putting poison in alcohol.", author="Charles Norris",
     role="Chief medical examiner, New York City", year="1926–27", image="img/wm-bellevue.jpg", source=SLATE)
beat(5, "timeline_track",
     "In New York City alone, about four hundred people died from poisoned alcohol in 1926. The next year, seven hundred.",
     eyebrow="NEW YORK CITY", title="Deaths from *poisoned alcohol*", current=2,
     events=[{"date": "1926", "title": "≈ 400 dead", "text": "1,200 sickened", "at": "hundred"},
             {"date": "1927", "title": "≈ 700 dead", "text": "the next year", "at": "seven"}],
     source=SLATE)
beat(5, "viral_podcast",
     "And it hit the poor hardest. The rich could buy good whiskey. Norris pointed out that most of the dead could only afford the cheap stuff.",
     photo="img/wm-leach-sewer.jpg", visual_look="noir-doc", motion="drift-up", font_style="documentary-clean",
     text="The rich: good whiskey. *The poor: the cheap stuff.*", text_position="lower", source=SLATE)
beat(5, "kinetic_words",
     "Nationwide? One estimate says the poisoning program killed at least ten thousand people. Estimates vary, so hold that number loosely.",
     text="At least *10,000*? / (one estimate)", image="img/wm-bellevue.jpg", style="replace",
     retention="honesty", source=SLATE)
beat(5, "but_wait",
     "But wait. Did any of this at least stop the drinking? Hold that thought. The answer surprises most people.",
     sub="Did it at least *stop the drinking*?", at="wait", image="img/wm-leach-sewer.jpg",
     retention="open-loop")

# =============================================================== 6 · THE BILL ==================================
beat(6, "chapter_title",
     "First, the bill. October 1929, the stock market crashes. The Depression arrives. And the government needs money. Badly.",
     number=6, total=8, title="The *bill*", kicker="WASHINGTON · 1929 TO 1933", image="img/wm-fdr-beer-bill.jpg",
     source=CA_REP)
beat(6, "stat_counter",
     "Remember that thirty percent? Prohibition had switched it off. A PBS essay puts the cost at eleven billion dollars in lost federal tax revenue.",
     value="11", prefix="$", suffix="B", label="lost federal tax revenue over Prohibition (PBS estimate)", eyebrow="THE BILL",
     count_at="eleven", color="danger", image="img/wm-leach-sewer.jpg", retention="callback", source=PBS)
beat(6, "kinetic_words",
     "Plus more than three hundred million dollars to enforce it. Paying, to lose money.",
     text="+$300M to enforce it. / Paying *to lose money*.", image="img/wm-leach-sewer.jpg", style="replace",
     source=PBS)
beat(6, "viral_podcast",
     "Picture it from Washington. Every barrel poured into a sewer is a barrel nobody will ever pay tax on.",
     photo="img/wm-leach-sewer.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Down the drain: *the tax*", text_position="upper-side",
     cine_slam=[{"word": "sewer", "text": "DOWN THE DRAIN.", "size": 110, "hold": 0.5}])
beat(6, "viral_podcast",
     "March 22nd, 1933. President Franklin Roosevelt signs a bill to bring back beer. Weak beer, three point two percent.",
     photo="img/wm-fdr-beer-bill.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="22 March 1933: *beer is back*", text_position="lower", source=f"{STAT}; US Senate: Beer by Christmas")
beat(6, "kinetic_words",
     "To get around the Constitution, Congress simply declared that beer non-intoxicating.",
     text="3.2% beer = / *'non-intoxicating'*", image="img/wm-beer-label-1933.jpg", cine_transition="punch",
     source=STAT)
beat(6, "annotate_text",
     "And here's the word I promised you. Read the law's official title. An Act to provide revenue, by the taxation of certain nonintoxicating liquor.",
     eyebrow="48 STAT. 16 · 22 MARCH 1933", paper="light",
     text="AN ACT To provide revenue by the taxation of certain nonintoxicating liquor, and for other purposes.",
     marks=[{"phrase": "provide revenue", "kind": "circle", "at": "revenue,"},
            {"phrase": "nonintoxicating liquor", "kind": "underline", "at": "nonintoxicating"}],
     retention="payoff", source=STAT)
beat(6, "kinetic_words",
     "Revenue. Not morals. Not crime. Money.",
     text="Not morals. / *Revenue.*", image="img/wm-fdr-beer-bill.jpg", size=150, cine_transition="cut",
     sfx=[{"type": "vine-boom", "word": "Money."}], retention="payoff")
beat(6, "viral_podcast",
     "It took effect on April 7th, 1933. Roosevelt reportedly said: I think this would be a good time for a beer.",
     photo="img/wm-beer-label-1933.jpg", visual_look="vibrant-hook", motion="zoom-out", font_style="viral-sans",
     text="'A good time *for a beer*' (reportedly)", text_position="lower",
     source="Constitution Annotated, Amdt21.S1.2.4; US Senate: Beer by Christmas")
beat(6, "map_pin",
     "Then, December 5th, 1933. In Salt Lake City, Utah becomes the thirty-sixth state to ratify the Twenty-First Amendment.",
     place="Salt Lake City", region="Utah, USA", lat=40.777, lon=-111.888, zoom=3.2,
     fact="5 Dec 1933: Utah is the *36th state* to ratify repeal", pin_at="Utah", eyebrow="5 DECEMBER 1933",
     image="img/wm-repeal-proclamation.jpg", source=f"{HOUSE}; Utah Division of Archives")
beat(6, "timeline_track",
     "Prohibition is over. It lasted almost fourteen years.",
     eyebrow="ALMOST 14 YEARS", title="Banned → *backfired*", current=3,
     events=[{"date": "17 Jan 1920", "title": "Ban", "text": "18th Amendment in force", "at": "Prohibition"},
             {"date": "7 Apr 1933", "title": "Beer", "text": "3.2% beer legal again", "at": "over."},
             {"date": "5 Dec 1933", "title": "Repeal", "text": "21st Amendment ratified", "at": "fourteen"}],
     source=f"{CA18}; {STAT}; {HOUSE}")
beat(6, "kinetic_words",
     "To this day, the Twenty-First is the only amendment in American history that repeals another one.",
     text="The only amendment / that *repeals another*", image="img/wm-repeal-proclamation.jpg",
     cine_transition="flash", sfx=[{"type": "sparkle-magic", "word": "repeals"}], source=NARA)
beat(6, "question_hook",
     "So it cost lives, money and a crime wave. But did it at least reduce drinking?",
     question="Did Prohibition *reduce drinking*?", options=["Yes", "No", "It's complicated"], guess_seconds=3,
     image="img/wm-speakeasy-dubois.jpg", retention="open-loop")

# =============================================================== 7 · WHY BANS BACKFIRE =========================
beat(7, "chapter_title",
     "Here's the honest answer. Two economists, Jeffrey Miron and Jeffrey Zwiebel, estimated drinking from death, hospital and arrest records.",
     number=7, total=8, title="Why bans *backfire*", kicker="THE NUMBERS · THE PSYCHOLOGY",
     subtitle="Miron & Zwiebel (1991)", image="img/wm-vinyl-records.jpg", source=MIRON)
beat(7, "stat_counter",
     "At first, drinking fell hard, to about thirty percent of its old level.",
     value="30", suffix="%", label="of pre-Prohibition drinking, at the start (estimate)", eyebrow="AT FIRST",
     count_at="thirty", color="accent", image="img/wm-speakeasy-dubois.jpg", source=MIRON)
beat(7, "kinetic_words",
     "Then, within a few years, it climbed back to about sixty to seventy percent.",
     text="First: *≈30%* / Then: *60–70%*", image="img/wm-speakeasy-dubois.jpg", style="replace",
     cine_transition="punch", source=MIRON)
beat(7, "viral_podcast",
     "So yes, the ban reduced drinking. But millions kept going, and for many, a drink became a small act of defiance.",
     photo="img/wm-speakeasy-dubois.jpg", visual_look="warm-essay", motion="pan-right", font_style="editorial-essay",
     text="Less drinking. *More defiance.*", text_position="lower", retention="honesty", source=f"{MIRON}; {PBS}")
beat(7, "name_tag",
     "Psychology has a name for that feeling. You've met Jack Brehm in our last two episodes.",
     name="Jack W. Brehm", role="Social psychologist · Duke University", badge="1966",
     image="img/wm-vinyl-records.jpg", at="Brehm", retention="callback", source="Brehm et al. (1966)")
beat(7, "kinetic_words",
     "In 1966, his students rated music records. When one was suddenly unavailable, they liked it more, not less.",
     text="Unavailable = / *more attractive*", image="img/wm-vinyl-records.jpg",
     cine_freeze={"word": "more,", "text": "MORE.", "hold": 1.0}, source="Brehm et al. (1966)")
beat(7, "define_term",
     "Reactance. When a freedom is threatened, you feel a push to win it back. And the forbidden option can start to look better.",
     term="reactance", phonetic="/riˈæktəns/", pos="psychology",
     definition="the urge to *win back a threatened freedom*", example="Brehm, A Theory of Psychological Reactance (1966)",
     eyebrow="THE KEY WORD", highlight_at="freedom", image="assets/psychology-lab.jpg", source="APA Dictionary")
beat(7, "viral_podcast",
     "Here's a strange test of it. In the early 1970s, Miami banned laundry detergents containing phosphates.",
     photo="img/wm-detergent-powder.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="viral-sans",
     text="Miami bans *phosphate detergent*", text_position="upper-side",
     cine_slam=[{"word": "banned", "text": "BANNED.", "size": 150, "hold": 0.5}], source=MAZIS)
beat(7, "kinetic_words",
     "Researchers compared Miami with Tampa, where it was still on sale. Women in Miami rated the banned detergent as more effective.",
     text="Banned in Miami → / rated *more effective*", image="img/wm-detergent-powder.jpg", style="replace",
     source=MAZIS)
beat(7, "kinetic_words",
     "Same soap. Now banned. Suddenly better. Some people even smuggled it in from neighbouring counties.",
     text="Same soap. Banned. / *Suddenly better.*", image="img/wm-detergent-powder.jpg", size=130,
     cine_transition="cut", source=MAZIS)
beat(7, "viral_podcast",
     "It was a small study, so don't over-read it. But it's the speakeasy pattern, in a laundry room.",
     photo="img/wm-detergent-powder.jpg", visual_look="warm-essay", motion="zoom-out", font_style="documentary-clean",
     text="Small study. *Same pattern.*", text_position="lower", retention="honesty", source=MAZIS)
beat(7, "question_hook",
     "Quick test. Imagine your go-to drink becomes illegal from tomorrow. Be honest: how much do you want one tonight?",
     question="Illegal from tomorrow. Want one *tonight*?", options=["Not really", "A bit", "Desperately"],
     guess_seconds=3, image="img/wm-coffee-beans.jpg", retention="you-moment")
beat(7, "viral_podcast",
     "Now picture a New Yorker in 1920. The law says: no more bar. Then a friend leans in and whispers a password.",
     photo="img/wm-speakeasy-dubois.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="'Psst. *The password is…*'", text_position="lower", retention="you-moment")
beat(7, "kinetic_words",
     "That's not just a drink anymore. That's a secret.",
     text="Not a drink. / *A secret.*", image="img/wm-speakeasy-dubois.jpg", size=140, cine_transition="cut",
     retention="callback")
beat(7, "bad_vs_good",
     "So does every ban fail? No. Prohibition did cut drinking. But it pushed the rest underground, where nobody checked what was in the glass.",
     bad="Ban it = *it's gone*", good="It goes *underground*, unchecked",
     bad_label="WHAT BANS PROMISE", good_label="WHAT OFTEN HAPPENS", bad_at="fail", good_at="underground",
     title="Does every ban fail?", retention="re-hook", source=f"{MIRON}; {SLATE}")
beat(7, "question_hook",
     "So next time something gets banned, ask two questions. Who supplies it now? And who checks what's in it?",
     question="Who supplies it now? *Who checks it?*", cta="Ask it every time", guess_seconds=0,
     image="img/wm-leach-sewer.jpg", retention="question")

# =============================================================== 8 · ENDING ====================================
beat(8, "chapter_overview",
     "The law, the speakeasies, the gangster, the poison, the bill. Almost fourteen years. And the law that brought beer back opened with the words: to provide revenue.",
     mode="complete", title="Journey *complete*", eyebrow="BANNED & BACKFIRED · EP. 3",
     reveal_words=["law", "speakeasies", "gangster", "poison", "bill"], retention="callback")
beat(8, "versus_split",
     "Last episode, coffee was banned, and it came back with an insurance market. This time, alcohol was banned, and it came back with a tax bill.",
     a_title="EP. 2: COFFEE", a_sub="came back with Lloyd's", b_title="EP. 3: ALCOHOL", b_sub="came back with a tax bill",
     a_image="img/wm-garraways.jpg", b_image="img/wm-fdr-beer-bill.jpg", winner="b", winner_at="tax",
     winner_label="BACKFIRED", retention="callback")
beat(8, "viral_podcast",
     "And the man at Bellevue, running from Santa Claus? He's the real cost of a ban that pushed drinking somewhere nobody could check the glass.",
     photo="img/wm-bellevue.jpg", visual_look="noir-doc", motion="zoom-out", font_style="documentary-clean",
     text="Nobody *checked the glass*.", text_position="lower", retention="callback", source=SLATE)
beat(8, "question_hook",
     "Your turn. What's something that got more popular the moment someone tried to ban it? Tell me in the comments.",
     question="What got *more popular* after a ban?", cta="Tell me in the comments", guess_seconds=0,
     image="img/wm-speakeasy-dubois.jpg", retention="comment-question")
beat(8, "end_screen",
     "Next time on Banned and Backfired: another ban, and another backfire. Subscribe so you don't miss it.",
     question="Next: *another ban*, another backfire", eyebrow="BANNED & BACKFIRED · EP. 4", subscribe="SUBSCRIBE",
     videos=[{"title": "Coffee Was Banned. Here's Why It Backfired.", "image": "img/wm-garraways.jpg"},
             {"title": "Christmas Was Banned. Here's Why It Backfired", "image": "img/wm-holly-snow.jpg"}],
     image="img/wm-leach-sewer.jpg", retention="tease")
