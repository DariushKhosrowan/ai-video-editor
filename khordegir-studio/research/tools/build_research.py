"""Build research/breakouts.yaml, research/channels.yaml and research/small-channel-breakouts.md from the curated
case list below + the verified YouTube stats in notes/raw/verified*.json (pulled 2027-01-01 by tools/verify.py).

Run from khordegir-studio/:  python3 research/tools/build_research.py
Edit the CASES / REJECTED lists here (or edit the YAML by hand and stop using this script — say so in HANDOFF.md).
"""
import json, re
from pathlib import Path
import yaml

R = Path(__file__).resolve().parents[1]
RAW = R / "notes" / "raw"
PULLED = "2027-01-01"

def load_verified():
    m = {}
    for f in ("verified.json", "verified_retry.json", "verified_new.json"):
        for x in json.load(open(RAW / f, encoding="utf-8")):
            if x.get("title"):
                m[x["id"]] = x
    return m

def num(s):
    if not s: return None
    s = s.replace(",", "").replace("subscribers", "").strip()
    mm = re.match(r"([\d.]+)\s*(K|M)?", s)
    return int(float(mm.group(1)) * {"K": 1e3, "M": 1e6}.get(mm.group(2), 1)) if mm else None

# ----------------------------------------------------------------------------------------------- included cases
# hook: verbatim from the transcript in notes/transcripts/ where captured; otherwise "not captured" + why.
# subs_at_upload: only stated when a source gives it; otherwise the current count is an UPPER BOUND (subs grow).
CASES = [
 dict(key="curious-stick-sleeping-roman-army", vid="kiqiQzn12rc", length="11:02", niche="ancient military history (stick-figure explainer)",
      subs_at_upload="~42 before it took off; 5.18K seven days after upload (estimate from vidIQ screenshot)",
      subs_sources=["https://embertube.com/results", "https://starbelo.com/use-case/the-curious-stick-stick-figure-history-3m-views-tiny-channel"],
      hook="not captured (transcript tool: source_blocked). Title promise: a paradox — attacking a *sleeping* army is the death trap.",
      thumb="no face; cartoon Gauls creeping over a palisade at night, Roman soldiers waiting; 2 words 'THEY'RE AWAKE' in yellow, top right",
      why="Counter-intuitive 'Why X was a death trap' question (the obvious advantage is the trap); cheap stick-figure visuals; 11 min. The channel then repeated the exact formula 8+ times with steep decay (699K → 82K → 38K → 4.5K), see notes/channel-stats.md.",
      patterns=["paradox-why", "cheap-visuals-ok", "formula-decay"], relevant=["was-300-a-lie-en"]),
 dict(key="pliny-dodo", vid="R-I-9SKLkoc", length="5:06", niche="history / natural history myth-busting",
      subs_at_upload="920 before the pop (Creator Campfire interview)", subs_sources=["https://www.creatorcampfire.co/articles/how-to-get-5-5m-views-with-1-000-subscribers/"],
      hook="“This is a dodo. Most people were taught that these birds disappeared because they were physically and mentally quite slow — and if you believe this, you have been lied to.” (0:00–0:10)",
      thumb="no face; black background, white words 'you've been lied to', one dodo photo right",
      why="Myth-correction of a belief everyone holds; 3-word thumbnail + 'The REAL reason' title = packaging synergy; fast, funny, visual-per-line script; a topic that had already worked for others ('practice' video) plus a news peg (dodo de-extinction project). Channel was 'Reece Batts', now 'Pliny'.",
      patterns=["you-were-lied-to", "the-real-reason", "proven-topic", "news-peg"], relevant=["pyramids-built-by-slaves-en", "nero-monster-or-framed-en"]),
 dict(key="history-at-its-finest-911", vid="BXyq_5Tx80A", length="34:46", niche="modern history explainer",
      hook="not captured (transcript tool: source_blocked).",
      thumb="split faces: bin Laden left, George W. Bush right, both with black 'Why?' bars over the eyes, Twin Towers between; '25 Years Later' in red/white",
      why="Uploaded on the 25th anniversary (Sep 11 2026) — a dated trend; a naive, huge 'Why did X even happen?' question; two-faces-in-opposition thumbnail. 806x its channel's recent median.",
      patterns=["anniversary-peg", "naive-big-why", "two-faces-opposed"], relevant=["oswald-act-alone-en"]),
 dict(key="zone3-911", vid="rME8WGfLryw", length="13:16", niche="modern history explainer",
      hook="Bush address clip “…our very freedom came under attack…”, then: “On the morning of August 6th, 2001, President George W. Bush was on a working vacation at his ranch… One item that day had a headline that is hard to read now: ‘Bin Laden determined to strike in US.’” (0:00–0:29)",
      thumb="bin Laden smiling, burning towers behind, 'THE REAL REASON' yellow/white block text",
      why="Same title as History at its Finest three months later — the title shape transferred to a 1K-sub channel (397x its median). Cold open on a primary document (the Aug 6 PDB).",
      patterns=["naive-big-why", "primary-source-cold-open", "title-shape-transfer"], relevant=["oswald-act-alone-en"]),
 dict(key="accurate-history-spartans-look", vid="8FelyazyWKU", length="17:04", niche="ancient history myth vs film",
      hook="“Everyone knows what a Spartan looks like. A bare chest, a six-pack, a red cape, and almost nothing else. But in 480 BC, a Persian spy rode up to the Spartan camp. He found some of the men exercising, and the others were combing their hair.” (0:00–0:21) → at 0:26 names the film 300 and Frank Miller's admission.",
      thumb="split: the movie Spartan (bare six-pack, cape) left vs armoured long-haired hoplite right; 'THE MOVIE LIED' (orange 'LIED')",
      why="Posted 5 days after Netflix ordered the 300 prequel 'Sparta' (Deadline, 2026-12-04); 'what did X ACTUALLY look like' + film-vs-reality; a Persian eyewitness (Herodotus 7.208) as the hook. 456x its channel median in 3 weeks.",
      extra_sources=["https://deadline.com/2026/12/300-prequel-series-zack-snyder-netflix-1237240767/"],
      patterns=["trend-peg", "actually-look-like", "movie-vs-reality", "primary-source-cold-open", "two-faces-opposed"], relevant=["was-300-a-lie-en"]),
 dict(key="echoes-of-history-iran", vid="_cc_sdKBh14", length="18:46", niche="national history / identity",
      hook="“Few countries in the world are as old as Iran. It is home to one of the earliest civilizations in human history. Despite many foreign invasions from Mongols, Greeks, and Arabs, Iran has preserved its language, poetry, and unbreakable identity.” (0:00–0:13)",
      thumb="no host; Cyrus relief left, Iran flag-map centre, Khamenei right; 'FROM CYRUS TO KHAMENEI' banner",
      why="Identity/pride topic for a large diaspora + news interest in Iran in 2026; 'X years of Y in N minutes' compression; ancient-to-today span in the thumbnail. Only 4 uploads, so the median baseline is weak; 174x subscribers.",
      patterns=["entire-history-of", "identity-pride", "news-adjacent"], relevant=["rumi-persian-turkish-afghan-en"]),
 dict(key="taleon-iran-60", vid="3iKmAeo5OcU", length="1:00:08", niche="national history / identity",
      hook="not captured (transcript tool: source_blocked).",
      thumb="golden cinematic collage (Persepolis, mosque, coin, flag); 'IRAN' + '4000 BC – 2026'",
      why="Same 'entire history of Iran' demand as Echoes of History, a 60-minute version on a 7K channel (112x median) — outlier validated on 4 channels (StickOrbit, Echoes, TALEON, Genius History).",
      patterns=["entire-history-of", "identity-pride", "outlier-validated"], relevant=["rumi-persian-turkish-afghan-en"]),
 dict(key="stickorbit-japan", vid="10iDJ1hlvo4", length="31:51", niche="national history (illustrated)",
      hook="“Imagine a country that lost everything in one of the most devastating wars in history. Whose cities were bombed, whose economy was ruined… But just a few decades later, that same country joined the ranks of the world's greatest economic powers.” (0:00–0:18)",
      thumb="no face; illustrated samurai + castle + Fuji + pagoda; 'HISTORY OF JAPAN 660 BC – 2026'",
      why="'Entire history of a country' format, one country per video; the hook is a fall-and-rise contrast before the name is said. 270x the channel's median. (Its title says 15 minutes; the video runs 31:51.)",
      extra_sources=["https://openaimaster.com/faceless-history-channel-stickorbit-formula/"],
      patterns=["entire-history-of", "contrast-hook"], relevant=[]),
 dict(key="stickorbit-iran", vid="SKlh6sw60aA", length="12:29", niche="national history / identity",
      hook="not captured.",
      thumb="illustrated Persian guard relief + Persepolis; 'HISTORY OF IRAN'",
      why="Same channel, Iran: 1.69M. Watch page on 2027-01-01 returned the title 'History of Iron || …' (apparent typo/A-B title) while search showed 'History of Iran || The 5,000-Year Civilization That Survived Every Empire'. Survival/continuity framing = identity pride.",
      patterns=["entire-history-of", "identity-pride"], relevant=["rumi-persian-turkish-afghan-en"]),
 dict(key="true-happened-300", vid="RZ_0uI3DGB0", length="23:28", niche="ancient battle, myth vs reality",
      hook="not captured.",
      thumb="AI-style Spartan with shield in a pass, Persian mass behind; 'LAST STAND AT THERMOPYLAE' yellow",
      why="'The BRUTAL Truth Behind History's Greatest Last Stand' — famous event + 'truth behind' on a 9.8K channel (1,339x median). Shows Thermopylae demand is huge and evergreen.",
      patterns=["truth-behind", "famous-event"], relevant=["was-300-a-lie-en"]),
 dict(key="tan-media-jfk-evidence", vid="TiBRaiGlqCM", length="35:44", niche="JFK assassination investigation",
      hook="“On a Sunday afternoon in November 1963, 2 days after President Kennedy was shot, an FBI agent in Dallas named James Hosty was called into his boss's office… His boss handed him a note. It had come from Oswald.” (0:00–0:27)",
      thumb="no host; Kennedy's face in grayscale, eyes blacked out, pure black background; no words",
      why="A narrow, documented sub-story (the destroyed Hosty note) instead of the whole 'did Oswald act alone' debate; cold open on a named person, date and object. 99x subscribers; only 3 uploads so the median is unreliable.",
      patterns=["narrow-angle-on-saturated-topic", "primary-source-cold-open", "no-text-thumbnail"], relevant=["oswald-act-alone-en"]),
 dict(key="quency-ancient-humans-all-day", vid="2WAf-9KGvpM", length="35:20", niche="deep-history daily life (cartoon)",
      hook="not captured.",
      thumb="cartoon cavemen fishing, 'ALL DAY?' yellow",
      why="A follower of Ink Explainer's 19.7M format two weeks later: 230x median at 3.4K subs. Shows a proven question transfers; contrast with the exact clone 'The Ink Explainer' (25 views) which copied title AND thumbnail.",
      patterns=["actually-do-all-day", "title-shape-transfer", "outlier-validated"], relevant=[]),
 dict(key="ink-explainer-ancient-humans", vid="49_Ph2q6uIM", length="11:13", niche="deep-history daily life (cartoon)",
      subs_at_upload="unknown — channel launched from zero in 2026; a case study reports 77.8K subs when the video had 3.6M views (estimate: small at upload)",
      subs_sources=["https://www.ytwealthmedia.com/case-studies/ink-explainer"],
      hook="“This morning, a machine screamed at you until you woke up… Now, rewind 50,000 years. A man wakes up in the morning light with no alarm, no schedule, and nowhere he has to be.” (0:00–0:18)",
      thumb="cartoon man lounging on a rock in a savanna, 'NO JOBS' yellow",
      why="Second-person present-day contrast hook ('you') → ancient life; a question anyone (not just history fans) asks; 2-word thumbnail. 63x its channel median even at today's size.",
      patterns=["actually-do-all-day", "second-person-hook", "contrast-hook"], relevant=[]),
 dict(key="every-timeline-presidents-end", vid="aFq2rs_CJdw", length="5:02", niche="US history data/list",
      hook="not captured (source_blocked).",
      thumb="row of president portraits with cause-of-death icons and age numbers (63, 100, 56)",
      why="'How every X met their end' complete-set list; data-card thumbnail; 399x median on a 4K channel. Same concept as Agent Flappy's 7.1M 'Every US President's Death Explained' — outlier validated.",
      extra_sources=["https://falconvid.ai/blog/history-youtube-channels-that-make-money"],
      patterns=["complete-set-list", "outlier-validated"], relevant=[]),
 dict(key="crooked-explainer-nursery-rhymes", vid="TfEYb9B4ovc", length="13:21", niche="dark-history explainer",
      hook="not captured (source_blocked).",
      thumb="three illustrated rhyme characters (Georgie Porgie disfigured, Ring Around the Rosie girl, hooded bell-ringer) with rhyme names as labels",
      why="'Actual dark truth behind every X' — a childhood-familiar object + hidden dark meaning; 23x median, 79x subs.",
      patterns=["dark-truth-behind", "familiar-object"], relevant=[]),
 dict(key="fabulora-historical-lies", vid="wQA-jNjJs7M", length="26:24", niche="history myth-busting list",
      hook="“Warning, your history teacher lied to you. Seriously, from the heroic Titanic legends to the fake ancient traditions invented by ad agencies, we are ripping the mask off 32 massive historical myths that everyone still accepts as absolute fact.” (0:00–0:15)",
      thumb="cartoon dungeon wall, 'BIGGEST HISTORICAL LIES' ('LIES' red), props (helmet, apple)",
      why="Myth-busting list with an accusatory second-person opener; 558x median. Format validated by Blundera (1.24M), Lost American History (1.29M), Dumb History, Easy History Explained.",
      patterns=["you-were-lied-to", "complete-set-list", "outlier-validated"], relevant=["pyramids-built-by-slaves-en", "columbus-hero-or-villain-en"]),
 dict(key="before-us-sacred-relics", vid="hhuQC1bT6Rc", length="1:33:26", niche="religious history / relics",
      hook="“In Rome, deep in the heart of the Vatican, they say there is an amazing object… not a painting or icon, but a true image of Jesus Christ. It is called the veil of Veronica.” (0:00–0:27)",
      thumb="no face; gold reliquary with the Veronica cloth on black; 'VATICAN'S SECRET'",
      why="Faith + mystery + 'dark truth'; long documentary (93 min) still 59x median. Directly adjacent to our Shroud of Turin model episode.",
      patterns=["dark-truth-behind", "faith-mystery", "single-object-thumbnail"], relevant=["shroud-of-turin-en", "exodus-really-happen-en"]),
 dict(key="layers-of-history-japan", vid="jMJWQxDkOTQ", length="2:11:29", niche="long national history documentary",
      hook="not captured.", thumb="cinematic collage (samurai, castle, Fuji, bullet train, red sun); 'HISTORY OF JAPAN'",
      why="2h11 'ENTIRE history' documentary on a 7K channel: 31x median, 42x subs — the long/sleep-adjacent watch-time format.",
      extra_sources=["https://vidnexus.app/blog/history-documentary-niche-report"],
      patterns=["entire-history-of", "long-documentary"], relevant=[]),
 dict(key="layers-of-history-persian-empire", vid="syqg8RGNvq8", length="1:07:06", niche="ancient Persia documentary",
      hook="not captured.", thumb="no face; Persian hall of columns at sunset, 'THE PERSIAN EMPIRE' serif",
      why="Persian Empire long documentary: 18x median, 24x subs — evergreen Persia demand on a tiny channel.",
      patterns=["entire-history-of", "identity-pride", "long-documentary"], relevant=["rumi-persian-turkish-afghan-en", "was-300-a-lie-en"]),
 dict(key="history-snob-sea-peoples", vid="2lPjnYCDfMg", length="12:51", niche="ancient mystery",
      hook="“It was a time of greatness… Mighty empires like Egypt, the Hittites and Mycenae ruled the world… but within just a few decades all that vanished… This is what we now call the Bronze Age collapse… but why?” (0:00–0:36)",
      thumb="facial reconstruction of a woman right; dense text left: 'THE SEA PEOPLES APPEARED SUDDENLY… 3000 YEARS LATER WE MAY FINALLY KNOW WHO THEY WERE'",
      why="Ancient mystery with a 'we may finally know' payoff; 791x median (channel normally ~435 views). Note the hook is slow (36 s to the question) yet it still broke out on the topic.",
      patterns=["mystery-finally-solved", "face-reconstruction"], relevant=[]),
 dict(key="will-docs-worst-day", vid="BIrrngG_lmA", length="12:54", niche="history superlative explainer",
      hook="not captured.", thumb="three panels with years: 1347 plague doctor, 1945 mushroom cloud, 2001 towers",
      why="Superlative question ('the worst day in history?') + a 3-panel ranking thumbnail; 231x subs (only 3 uploads).",
      patterns=["superlative-question", "ranked-panels-thumbnail"], relevant=[]),
 dict(key="history-dude-banned-facts", vid="mQgQ10SmAqU", length="1:02:00", niche="history facts for sleep",
      hook="not captured.", thumb="cartoon character asleep in bed amid history chaos; '1 hour of wtf history facts to sleep…'",
      why="'Banned history facts schools refuse to teach' — forbidden-knowledge framing + sleep-content watch time; 994x median (channel median 281).",
      patterns=["forbidden-knowledge", "long-documentary"], relevant=[]),
 dict(key="pillar-step-evidence-jesus", vid="RwAKlbMhF3M", length="1:19:03", niche="historical-religion debate",
      hook="not captured.", thumb="two real faces (Peter J. Williams, Tom Holland) opposed, 'BIBLE SCHOLAR VS HISTORIAN'",
      why="Two named experts in a 'scholar vs historian' frame on a contested faith question; 184x median. Caveat: star guest (Tom Holland) brings his own audience.",
      patterns=["versus-debate", "two-faces-opposed", "faith-mystery"], relevant=["exodus-really-happen-en", "shroud-of-turin-en"]),
 dict(key="xed-viking-24-hours", vid="X9L-vjrQUL0", length="11:58", niche="immersive daily life",
      hook="“You open your eyes in a warm, smoky bed, and a blonde stranger is smiling down at you with a wooden mug… Welcome to the Viking Age… For the next 14 minutes, you have to survive one full day here.” (0:00–0:13)",
      thumb="cartoon: shocked man in a fur bed, smiling Viking woman with horn cup; 'IN HER BED?'",
      why="'Could you survive 24 hours in X' second-person immersion on a 753-sub channel (1,100x median in 4 weeks).",
      patterns=["second-person-hook", "could-you-survive"], relevant=[]),
 dict(key="easy-history-facts-never-question", vid="QCZLbCW3OMs", length="1:09:14", niche="myth-busting long list",
      hook="not captured.", thumb="cartoon man fleeing a crumbling pyramid stamped 'FALSE'; 'HISTORY'S BIGGEST LIES'",
      why="'The history \"facts\" you were never supposed to question' — myth-busting, with a pyramid as the thumbnail symbol (pyramid myths are click magnets). 137x subs; only 2 uploads so no median.",
      patterns=["you-were-lied-to", "forbidden-knowledge", "long-documentary"], relevant=["pyramids-built-by-slaves-en"]),
 dict(key="forgotten-empires-greatest-empire-died", vid="fY1ZgEW0ooo", length="25:19", niche="Roman history",
      hook="not captured.", thumb="rusted Roman helmet in a burning Colosseum sunset; 'THE FALL OF ROME'",
      why="'This is how the greatest empire in history died' — superlative + ending; 701x median.",
      patterns=["superlative-question", "single-object-thumbnail"], relevant=["nero-monster-or-framed-en"]),
 dict(key="know-thyself-egypt-origins", vid="zYnUaRMSM_4", length="55:47", niche="identity / ancient Egypt ethnicity",
      hook="(transcript 0:29) “We don't have Egyptians of European descent in Egypt…” — an interview clip asserting a side.",
      thumb="golden pharaoh statue in a dark temple; 'THE BLACK AFRICAN ORIGINS OF ANCIENT EGYPT'",
      why="Identity-ownership debate (who ancient Egypt 'belongs' to) = comment wars + sharing; 64x median. Caveat: one-sided and contested scholarship — evidence of demand, not a model of method. Relevant to Cleopatra's identity episode.",
      patterns=["identity-ownership", "one-sided-warning"], relevant=["cleopatra-egyptian-greek-en", "pyramids-built-by-slaves-en"]),
 dict(key="mamayev-kurgan-omaha", vid="pL5-OFpC4lI", length="24:35", niche="WWII archival footage",
      hook="not captured.", thumb="no text; real colorized frame of the beach with hedgehog obstacles",
      why="'REAL FOOTAGE' authenticity promise; 3,851x median (channel median ~800).",
      patterns=["real-footage", "no-text-thumbnail"], relevant=[]),
 dict(key="unlikely-latitudes-russia-far-east", vid="Arq8EOiEYmI", length="15:25", niche="geography/history explainer (adjacent)",
      hook="not captured.", thumb="map of Russia with the Far East in red, 'NOBODY STAYS', '\"EMPTY\"', '8 MILLION LEFT'",
      why="Adjacent niche: 'Why almost nobody lives in X' — a map + one striking number; 103x median, 473x subs. The Johnny-Harris/RealLifeLore question shape works for a 1.7K channel.",
      patterns=["why-nobody", "map-thumbnail"], relevant=[]),
 dict(key="ancient-life-greece-all-day", vid="ffeddpSh9sc", length="11:54", niche="ancient daily life (cartoon)",
      hook="not captured.", thumb="cartoon Greek baker panicking in a market, 'NO JOBS'",
      why="Ink Explainer's title + thumbnail-word shape applied to a new civilisation (Greece): 64x median. Third channel validating the format.",
      patterns=["actually-do-all-day", "title-shape-transfer", "outlier-validated"], relevant=[]),
 dict(key="goshu-discover-iron", vid="0oIi1MgA1yM", length="36:18", niche="deep-history technology",
      hook="not captured.", thumb="cartoon caveman poking a fire, 'DISCOVER IRON?'",
      why="'How did ancient humans discover X?' origin question; 772x median.",
      patterns=["origin-question"], relevant=[]),
 dict(key="hidden-epoch-mayflower", vid="SNPqK1MAUCc", length="52:13", niche="US colonial history documentary",
      hook="not captured.", thumb="cinematic Mayflower in a storm, Pilgrims on shore, 'THE MAYFLOWER 1620'",
      why="Evergreen American-origins topic as a long documentary on a 2K→3.8K channel; 525x median.",
      extra_sources=["https://vidnexus.app/blog/history-documentary-niche-report"],
      patterns=["long-documentary", "origin-question"], relevant=["columbus-hero-or-villain-en"]),
 dict(key="historia-militum-after-battles", vid="Jmg-e5VZgc0", length="13:00", niche="Roman military daily life",
      hook="not captured.", thumb="Roman legionary with bloody sword over a battlefield; 'What Happened After Battles?'",
      why="'Battlefield secrets: how did the Romans clean up after battles?' — the unseen aftermath of a familiar scene. Borderline: 16.7x subs but only 4x its (high) median; the case study reports an earlier video on the same idea passing 2.5M.",
      extra_sources=["https://adloopermarketing.com/case-study-historia-militum-from-niche-content-to-3-million-new-subscribers/"],
      patterns=["unseen-aftermath"], relevant=[]),
 dict(key="lost-american-history-101-dark", vid="DbhONljZsQc", length="2:14:04", niche="US history long list",
      hook="not captured.", thumb="black grid of archival photos/documents, '101 DARKEST FACTS ABOUT US HISTORY'",
      why="'101 dark facts they never taught you' — forbidden-knowledge list + 2h watch time; 92x median, 27x subs (47K channel, near the size limit).",
      patterns=["forbidden-knowledge", "complete-set-list", "long-documentary"], relevant=["columbus-hero-or-villain-en"]),
 dict(key="veritas-badhistory-tier-list", vid="V7qV7QBxmTE", length="1:41:54", niche="meta: critiquing history YouTubers",
      hook="not captured.", thumb="tier list A–F with history-channel logos, 'TIER LIST OF R/BADHISTORY YOUTUBERS'",
      why="Adjacent-to-big-channels topic: rating famous history channels borrows their audiences; 74x median. The same channel's 'Miniminuteman is wrong about pyramids & slavery' (87.6K views) is a debate-reply to a big creator.",
      patterns=["adjacent-to-big-channel", "ranked-panels-thumbnail"], relevant=["pyramids-built-by-slaves-en"]),
 dict(key="dose-of-history-gaugamela", vid="EDGm3821yE8", length="37:41", niche="ancient battle, myth vs film",
      hook="not captured.", thumb="illustrated Macedonian spear hitting a Persian, red arrow",
      why="'The BRUTAL way Alexander's army actually fought (not like the movies)' — movie-vs-reality + Persia; 292x median, 10x subs (46.8K, near limit).",
      patterns=["movie-vs-reality", "truth-behind"], relevant=["was-300-a-lie-en"]),
]

# ----------------------------------------------------------------------------------------------- looked at, rejected
REJECTED = [
 dict(name="Beghast", url="https://www.youtube.com/@Beghast-tv", vid="TKVgmV1FyNM", title="The Sandworm Paradox - Dune", views="4.68M",
      reason="Adjacent niche (film/fiction lore, not history). Kept as a packaging reference only: first video, 0 subs at upload, 'X vs Y' shape-match thumbnail.",
      sources=["https://www.reddit.com/r/NewTubers/comments/17s7bna/800k_views_on_first_video_20k_subs_within_2_weeks"]),
 dict(name="Liam Stevens", url="https://www.youtube.com/@LiamStevens", vid="tdiEglPYItI", title="(Paddy Galloway case: 930 subs → 7.1M views)", views="n/a",
      reason="Off-niche (snowboarding). Lesson kept in patterns.md: a viral hit does not carry the next videos (Core/Casual/New audience framework).",
      sources=["https://x.com/PaddyG96/status/1912937662928789549"]),
 dict(name="FORGOTTEN DOMINIONS", url="https://www.youtube.com/@Forgottendominions", vid="Xf00aGlC8aE", title="Why Attacking a Sleeping Roman Army Was a Death Trap", views="1,091",
      reason="Exact title clone of The Curious Stick's 4.8M video (and a near-copy thumbnail): 1.5x its median. Evidence that copying packaging verbatim fails."),
 dict(name="The Ink Explainer (copycat)", url="https://www.youtube.com/@TheInkExplainer-i8r", vid="HDRIlqwKzjk", title="What Did Ancient Humans Actually Do All Day?", views="25",
      reason="Verbatim title + thumbnail clone of Ink Explainer's 19.7M video: 25 views. Same lesson."),
 dict(name="Gone Medieval (History Hit)", url="https://www.youtube.com/@GoneMedievalPodcast", vid="5yChEV-_HzU", title="10 Medieval myths you probably still believe", views="290K",
      reason="Under 10x subs (9.1x) and backed by the History Hit network — not a small independent channel."),
 dict(name="Not Just the Tudors (History Hit)", url="https://www.youtube.com/@NJTTPodcast", vid="av4YwF4F8Vo", title="When Did The Medieval Era End?", views="173K",
      reason="Big-brand podcast (History Hit / Suzannah Lipscomb) on a small YouTube channel; 1.5x its median — not an outlier."),
 dict(name="Phantom Expedition", url="https://www.youtube.com/@PhantomExpeditionyt", vid="Sxfu8qkdQeE", title="AI Took Another Look at the Pyramids — And Its Findings Stunned Everyone", views="657K",
      reason="Over 50K subs (52.4K) and pseudo-archaeology clickbait; conflicts with PRINCIPLES #36 'no clickbait lie'."),
 dict(name="Blundera", url="https://www.youtube.com/@Blundera33", vid="y_YHuAgSkVg", title="33 Biggest Lies in History That Everyone Just Believed", views="1.24M",
      reason="53.6K subs (just over the 50K limit). Used only as format validation for myth lists."),
 dict(name="Genius History", url="https://www.youtube.com/@genius_history01", vid="XO1-4FH1X1I", title="The ENTIRE History of Iran in 11 Minutes", views="1.15M",
      reason="55.8K subs, 13x its median — over the size limit. Used only as validation for the 'entire history of Iran' demand."),
 dict(name="First Humans", url="https://www.youtube.com/@FirstHumans", vid="cUc3uz9RmCA", title="Scientists Finally Solved The Roanoke Colony Mystery - After 400 Years", views="2.51M",
      reason="51.2K subs and a 'finally solved' claim the video cannot support (clickbait)."),
 dict(name="Dumb History", url="https://www.youtube.com/@DumbHistoryUs", vid="JLcYg-yN38k", title="111 Lies Your Childhood Teachers Confidently Sold You As History", views="423K",
      reason="8.5x subs and 7.7x median — below the 10x bar."),
 dict(name="Frontier Explorers", url="https://www.youtube.com/@FrontierExplorers", vid="LU9nflClrEE", title="King Richard III DNA Reveal Was So Shocking They Tried To Hide It, Now In 2025 The Truth Comes Out", views="904K",
      reason="58.7x subs but a fake-news-style thumbnail ('INSANE UPDATE: FINALLY REVEALED!' over a news ticker) and a cover-up claim — clickbait we must not copy. Kept as a DEMAND signal for Richard III."),
 dict(name="ChristianCookie", url="https://www.youtube.com/@firstjohnoneeight", vid="n_3Ocz2HS2k", title="Archaeology can't stop PROVING the Bible right / Major Discoveries SHAKING the Christian world...", views="363K",
      reason="Uploaded 2026-12-31 (one day before the pull) and at its channel's own median (1.0x); title was changing between fetches (A/B test). Apologetics (one-sided). Revisit later as an Exodus demand signal."),
 dict(name="The Jay Smith Teachings", url="https://www.youtube.com/@TheJaySmithTeachings", vid="6Qoh8LbY-CQ", title="Who Really Wrote Muhammad's Story?", views="161K",
      reason="Religious polemic (one side only); 37x median but not a model for a both-sides debate channel."),
 dict(name="JRE Diary", url="", vid="OQWc-CZq0-o", title="Joe Rogan & Mel Gibson talk about the Shroud of Turin", views="446K",
      reason="Clip channel re-uploading a celebrity podcast — views come from the celebrities, not the channel."),
 dict(name="Micah Shippee / Shell 子皮 / film-scene uploads (Standish, Matías Miranda, TylerBatesOfficial…)", url="", vid="", title="300 movie scenes, music, remixes", views="various",
      reason="Search noise: film clips, music, remixes — not explainers."),
 dict(name="KPop Demon Hunters fan channels (The Alpha Library, BunniBee, Lali Dolls, Aegon)", url="", vid="", title="'Rumi' results", views="various",
      reason="Search noise: 'Rumi' is also a 2025 animated character — a real packaging hazard for the Rumi episode (search results for 'Rumi' are crowded by the cartoon)."),
 dict(name="HowTheyFought / Masticka / Timeline History Shorts", url="", vid="", title="Shorts", views="4–17M",
      reason="Shorts — this research is about long-form breakouts. Logged in sources.md only.",
      sources=["https://virallab.io/en/v/shorts/qYK52PPhRV8", "https://socialcounts.org/youtube-video-analytics/KV6_uW6JMFA"]),
 dict(name="Echoes of Iran-type sleep-history channels (Bedtime Republic)", url="", vid="", title="calm US history for sleep", views="~482K total",
      reason="Not verified on YouTube this run (only in a third-party report). Open question in HANDOFF.md.",
      sources=["https://vidnexus.app/blog/history-documentary-niche-report"]),
 dict(name="Agent Flappy", url="https://youtube.com/@agentflappy", vid="", title="Every US President's Death Explained in 21 Minutes", views="7.1M (reported)",
      reason="Not verified on YouTube this run and now 138K subs; subs at upload unknown. Used only as validation for the 'every president's death' list (see Every Timeline).",
      sources=["https://falconvid.ai/blog/history-youtube-channels-that-make-money"]),
]


REJECTED += [
 dict(name="Arthur Revives the Past (collab with Arthur Revives Legends)", url="", vid="-tvrr0dbBeA", status="watchlist",
      title="What IRAN Looked Like 2,500 Years Ago Before It Burned", views="1.09M",
      reason="Found in the new-idea competition check (notes/raw/competition_ideas.json). Subscriber count could not be read (a two-channel collaboration), so it is not a verified small-channel case yet. Strong DEMAND signal for 'what Persia/Persepolis actually looked like'. Next agent: read both channels' subs and add it if < 50K."),
 dict(name="Cultures Decoded", url="https://www.youtube.com/@CulturesDecoded", vid="Z1HW6Y37_iY", status="watchlist",
      title="Arabs vs Persians: What's Actually the Difference?", views="48,297 (4 days)",
      reason="241 subs, 200x subs after 4 days, but only 3 uploads (median 44K) and too new to judge. Identity 'X vs Y: what's actually the difference' shape. Re-check after 30 days."),
 dict(name="The Ancients (History Hit podcast)", url="https://www.youtube.com/@TheAncientsPodcast", vid="awPMXsjAfoE",
      title="Who Was Xerxes the Great?", views="258K",
      reason="62.8K subs and a History Hit brand; 4.4x median. Shows Xerxes demand, not a small-channel case."),
]


def main():
    ver = load_verified()
    out_cases, chans = [], {}
    for c in CASES:
        v = ver[c["vid"]]
        subs_now = num(v.get("channel_subs_now"))
        med = v.get("recent_median_views")
        n_up = v.get("recent_uploads_n")
        views = v["views"]
        date = (v.get("date") or "").replace("Premiered ", "")
        ch_url = "https://www.youtube.com" + v["channel_url"]
        rec = {
            "key": c["key"], "channel": v["channel"], "channel_url": ch_url, "niche": c["niche"],
            "video_title": v["title"], "video_url": v["url"], "upload_date": date, "upload_year": int(date[-4:]),
            "views": views, "views_as_of": PULLED, "length": c["length"],
            "subs_now": subs_now, "subs_now_as_of": PULLED,
            "subs_at_upload": c.get("subs_at_upload", f"unknown — at most {subs_now:,} (today's count; an upper bound)"),
            "subs_at_upload_is_estimate": True,
            "views_per_sub_now": round(views / subs_now, 1) if subs_now else None,
            "channel_recent_median_views": med, "median_of_last_n_uploads": n_up,
            "outlier_vs_median": round(views / med, 1) if med else None,
            "hook": c["hook"], "thumbnail": c["thumb"], "why_it_broke_out": c["why"],
            "patterns": c["patterns"], "relevant_episodes": c["relevant"],
            "sources": [v["url"], ch_url + "/videos"] + c.get("subs_sources", []) + c.get("extra_sources", []),
        }
        out_cases.append(rec)
        e = chans.setdefault(ch_url, {"name": v["channel"], "url": ch_url, "subs_now": subs_now, "subs_as_of": PULLED,
                                      "niche": c["niche"], "breakout_videos": [], "status": "included",
                                      "reason": "≥10x views-per-subscriber on a channel under ~50K subs (verified on YouTube " + PULLED + ")",
                                      "recent_median_views": med})
        e["breakout_videos"].append({"title": v["title"], "url": v["url"], "views": views, "case_key": c["key"]})
    for r in REJECTED:
        key = r["url"] or r["name"]
        chans[key] = {"name": r["name"], "url": r["url"], "subs_now": None, "niche": None,
                      "breakout_videos": ([{"title": r["title"], "url": f"https://www.youtube.com/watch?v={r['vid']}" if r["vid"] else "", "views": r["views"]}]),
                      "status": r.get("status", "rejected"), "reason": r["reason"], "sources": r.get("sources", [])}
        v = ver.get(r["vid"]) if r["vid"] else None
        if v:
            chans[key]["subs_now"] = num(v.get("channel_subs_now")); chans[key]["subs_as_of"] = PULLED
            chans[key]["recent_median_views"] = v.get("recent_median_views")
    hdr = ("# Machine-readable small-channel breakout cases (see small-channel-breakouts.md for the readable table).\n"
           "# Generated by research/tools/build_research.py from notes/raw/verified*.json (YouTube watch + channel pages,\n"
           f"# pulled {PULLED}). Cite an entry in package.md as  research:<key>  (PRINCIPLES.md #38).\n")
    (R / "breakouts.yaml").write_text(hdr + yaml.safe_dump({"pulled": PULLED, "criteria": {
        "max_subs": 50000, "min_ratio": "views >= 10x subscribers (today's count, which is >= the count at upload) or >= 10x the channel's recent median",
        "format": "long-form only (Shorts excluded)"}, "cases": out_cases}, allow_unicode=True, sort_keys=False, width=140), encoding="utf-8")
    (R / "channels.yaml").write_text(
        "# Every channel looked at in this research — included AND rejected, with the reason. Add new ones here.\n"
        + yaml.safe_dump({"pulled": PULLED, "channels": list(chans.values())}, allow_unicode=True, sort_keys=False, width=140), encoding="utf-8")
    # markdown table
    L = ["# Small-channel breakout cases (history · debate · explainer)", "",
         f"Verified on YouTube {PULLED} (watch page views/date, channel page subscribers and the median of the last ≤15 uploads) by "
         "`tools/verify.py`; raw output in `notes/raw/verified.json`. **Subscribers at upload** are rarely public: unless a "
         "source is given, the figure shown is today's count, which is an *upper bound* — the real ratio at upload was higher. "
         "Machine-readable copy: `breakouts.yaml`. Rejected channels and why: `channels.yaml`.", "",
         f"**{len(out_cases)} cases** · {sum(1 for c in out_cases if c['upload_year'] >= 2025)} from 2025–2026.", "",
         "| # | key | channel (subs now) | video | views | year | length | ×subs | ×median | thumbnail | why |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, c in enumerate(out_cases, 1):
        med = f"{c['outlier_vs_median']}×" + (f" (n={c['median_of_last_n_uploads']})" if (c['median_of_last_n_uploads'] or 0) < 10 else "") if c['outlier_vs_median'] else "—"
        e = lambda t: str(t).replace("|", "\\|")
        L.append(f"| {i} | `{c['key']}` | [{e(c['channel'])}]({c['channel_url']}) ({c['subs_now']:,}) | [{e(c['video_title'])}]({c['video_url']}) | "
                 f"{c['views']:,} | {c['upload_year']} | {c['length']} | {c['views_per_sub_now']}× | {med} | {e(c['thumbnail'])} | {e(c['why_it_broke_out'])} |")
    L += ["", "## Hooks (first 5–15 s)", "",
          "Verbatim from auto-captions where the transcript tool could fetch them (full transcripts in `notes/transcripts/`).", ""]
    for c in out_cases:
        L.append(f"- **`{c['key']}`** — {c['hook']}")
    L += ["", "## Subscribers at upload (where a source states it)", ""]
    for c in out_cases:
        if not c["subs_at_upload"].startswith("unknown — at most"):
            L.append(f"- `{c['key']}`: {c['subs_at_upload']} — " + ", ".join(c["sources"][2:]))
    L += ["", "## Sources per case", ""]
    for c in out_cases:
        L.append(f"- `{c['key']}`: " + " · ".join(c["sources"]))
    (R / "small-channel-breakouts.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(len(out_cases), "cases;", len(chans), "channels")


if __name__ == "__main__":
    main()
