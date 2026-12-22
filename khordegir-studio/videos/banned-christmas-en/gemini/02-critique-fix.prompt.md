You are a ruthless YouTube retention editor and a fact-checker, reviewing the narration of an English history + psychology explainer: "Why governments banned Christmas, and why it often backfired". Voice-only narration over a fast motion-graphics deck. Audience: general international English speakers. Target 10–12 min, 1,550–1,700 words at ~145 wpm.

Below is DRAFT v1 (78 beats, 1,502 words). Beats 1–7 are the cold open (before the roadmap beat 8). The studio linter times narration at 150 wpm (words/2.5 s + 0.45 s per beat, min 3 s) and requires the cold open (beats 1–7) to be ≤ 40 s → i.e. ≤ about 85 words total for beats 1–7, while keeping the football moment and a truthful payoff promise ("by the end…").

# Your job (ONE JSON object)
1. "critique": score 1–10 and list concrete problems for: "hook", "retention" (open loops, re-hooks every 60–90 s, chapter-end loops, drop-off risks), "pacing" (beats that drag, beats over ~28 words, repetitive structures), "payoff" (does the 1966 promise pay off clearly? is the ending satisfying? does the football callback land?), "fact_risk" (any sentence that goes beyond the VERIFIED FACTS list, overclaims, or could be called misleading — quote it and say why), "tone" (anything that sounds like translated English or like an AI script).
2. "beats": the FULL revised narration with your fixes applied: array of {"n","act","template","say"}. Keep acts 1–7 and order; you may split/merge/add beats (72–86 beats), but total words must be 1,550–1,700, beats 1–7 ≤ 85 words, every beat 6–30 words. Use only facts from the list. Keep the Iran beats neutral and factual exactly as they are (you may only polish wording). Keep "(pause)" at most twice. Don't use the word "always" about bans. Each chapter's last beat must contain a question or open loop. Make the ending chapter (act 7) feel earned: a short "what this tells us about banning anything today" reflection framed as questions/observations (NO new facts or statistics), the 1652 woodcut payoff, the Canterbury football callback, a strong final line, then the CTA (comment question + subscribe + related video "Why a calm 'No' makes a room freeze").
3. "changes": a short list of what you changed and why.
4. "titles": 5 YouTube titles (≤ 60 chars, honest, Christmas near the front; avoid absolute claims like "always"/"failed" — Brunei's ban stands), plus "title_pick" with a reason.
5. "thumbnails": 3 concepts that use ONLY these available images: lit Christmas tree in a square; Oliver Cromwell portrait; 1652 Vindication of Christmas woodcut (Father Christmas being told "Keep out"); mob football crowd; holly in snow; mince pies; Bezbozhnik 1931 Soviet anti-religious cover; Postyshev photo. Each: image(s), ≤ 4 words of big text, emotion, layout. Plus "thumbnail_pick".

# VERIFIED FACTS (the only facts allowed)
# VERIFIED FACTS — the ONLY facts the script may state (each was opened and checked on 2026-12-14)

England / Scotland
- F1. Scotland outlawed Christmas ("Yule vacance") in 1640; the legal ban stayed until 1712; Christmas Day became a public holiday in Scotland only in 1958 (Boxing Day 1974). [Historia Magazine 2021; Wikipedia Christmas in Scotland]
- F2. 1645 Directory of Public Worship: Christmas, Easter etc. no longer observed with special services. June 1647: Parliament's ordinance abolished Christmas, Easter and Whitsun festivities and services, with fines. [Historia 2021; British History Online]
- F3. Christmas Day 1647, London: streets decked with holly and ivy, shops closed; the Lord Mayor was verbally abused as he tried to rip down the decorations with the help of the city's veteran regiments. [The Conversation, M. Bennett, 2020]
- F4. Canterbury: on 22 Dec 1647 the town crier proclaimed a market on Christmas Day (shops to open). Crowds threw shopkeepers' wares "up and down" until shops shut, knocked down the mayor (who had a cudgel); the traditional Christmas football game was played; holly bushes were set at doors; the partying spread over Kent and armed force was used. [Univ. of Portsmouth, F. McCall 2023; The Conversation 2020]
- F5. The Kent Christmas rioting fed the Kent rising of 1648 / Second Civil War. [The Conversation 2020]
- F6. A story (recalled by a royalist's son) of parliamentary soldiers attacking a chest of mince pies with swords, crying "monstrous superstition". [McCall 2023] — present as "a story / روایت".
- F7. Norwich mayor 1647 could not allow celebration publicly but ignored the illegal celebrations. [The Conversation 2020]
- F8. 1655: General Sir Thomas Fairfax was fined five shillings for allowing interludes (plays) in his Yorkshire house at Christmas. [McCall 2023]
- F9. 1652 Parliament reinforced the ban, shops to stay open on Christmas Day; pamphlet *The Vindication of Christmas* (John Taylor, 1652) with an early Father Christmas woodcut — the woodcut's speech bubbles: "Keep out, you come not here" / "O Sir, I bring good cheere" / "Old Christmas welcome; Do not fear". [Historia 2021; the image itself]
- F10. 1656: Parliament complained many ignored the ban; even in London shops shut and festivities continued; MPs kept awake by Christmas parties next to their lodgings. [Historia 2021]
- F11. Christmas returned with the Restoration in 1660. [Historia 2021]

Massachusetts
- F12. Massachusetts Bay Colony, 11 May 1659, "Penalty for Keeping Christmas": anyone observing Christmas "by forbearing of labor, feasting, or any other way" pays five shillings per offence; ≈ $48 in 2014 money (Mass. Trial Court Law Libraries); repealed 1681 under pressure from London. [Mass.gov 2014; Mass Moments]
- F13. Dec 2026: Harwich Elementary (Cape Cod, Monomoy district) told teachers to keep classrooms "holiday-free" (no trees, wreaths, Elf on the Shelf, Santa, menorahs, dreidels); parents protested by singing carols outside the school-committee meeting; district says policy dates from 2013. [KVAL/TNND 10 Dec 2026]

USSR / Central Asia
- F14. Anti-religious campaign from mid-1920s; 1928–29 tree and Ded Moroz denounced as religious/bourgeois relics; Christmas a normal working day (Sovnarkom resolution 24 Sep 1929, TASS). 1930: six-day week, religious holidays eliminated; on some former religious holidays activists were sent to apartments to check nobody celebrated. [TASS 2026; Library of Congress 2016]
- F15. 28 Dec 1935: Pavel Postyshev (second in command in Ukraine) published a short eight-sentence piece on page 3 of Pravda, "Let's organize a New Year's party under a fir tree for our children"; trees returned as New Year trees, decorations as "fir-tree decorations", parties in kindergartens, schools, children's clubs. 1 Jan made a day off by a 1947 decree (from 1948). New Year became the big winter holiday. [LOC 2016]
- F16. Tajikistan: Dec 2015 and again 2017 the education ministry banned trees, fireworks, festive meals and gifts in schools and universities (a Soviet-legacy New Year tree). [Asia-Plus 2015; Terrible Maps 2026]

Today
- F17. Somalia: 23 Dec 2015 a religious-affairs ministry director-general announced a ban on Christmas/New Year events; next day the minister told VOA there was no ban. "Banned since 2009" is a myth. [VOA; Terrible Maps]
- F18. Brunei: public Christmas celebrations banned since Dec 2014 (Syariah Penal Code Order 2013); Muslims taking part in other religions' ceremonies can get up to 5 years' prison; Christians (~9%) celebrate in church and at home; 25 Dec is still a public holiday. [Terrible Maps 2026; ICJ copy of the Order]
- F19. North Korea: no written Christmas law; religion effectively banned; 24 Dec is the birthday of Kim Jong-suk (born 24 Dec 1917), Kim Jong-un's grandmother. [Yonhap 2022]
- F20. China: no national ban; local campaigns: 2017 Hengyang told Party members not to celebrate ("spiritual opium"); Dec 2018 Langfang ordered trees, Santa figures, decorations cleared from streets (Guardian headline: "China cracks down on Christmas celebrations"); schools issue "reject foreign festivals" pledges (Dec 2025); big-city malls fully decorated. [RFA 2017; Guardian 2018; RFI 2025]
- F21. Saudi Arabia: Christmas goods long sold secretly from back rooms; since about 2020 trees and decorations sold openly in Riyadh malls; public religious displays still restricted. [Guardian 2022]
- F22. Maldives: 6–7 Dec 2026, Fulidhoo island council said it will not permit any Christmas celebrations in public places (Protection of Religious Unity Act). [Byline.mv, Edition.mv 7 Dec 2026]
- F23. Iran (ONLY these, neutral): recognised Armenian and Assyrian Christians worship and celebrate in their own churches; Iranian Armenians celebrate the birth of Christ on 6 January; each December Mirza-ye Shirazi Street in Tehran, near St Sarkis Cathedral, fills with Christmas trees, Santa figures and baubles for sale (Hamshahri Online calls it a Christmas market). [Hamshahri Online 27 Dec 2024; IFP News 27 Dec 2025]
  FORBIDDEN: the Nov-2026 "leaked Intelligence Ministry directive" (unverified), arrests, converts, house churches, any political claim about Iran.

Psychology
- F24. Reactance theory, Jack W. Brehm, 1966: when a freedom is threatened or lost, people feel motivated to restore it, often showing increased preference for the restrained behaviour. [APA Dictionary]
- F25. Brehm, Stires, Sensenig & Shaban (1966, Duke University): college students rated four music records to choose one as a gift; the third-ranked record became MORE attractive when told it was unavailable (only when they expected free choice). [J Exp Soc Psych 2:301–313]
- F26. Bushman & Stack (1996): three experiments; warning labels increased interest in violent TV programmes, especially when the label source was authoritative; high-reactance people most; warning labels raised interest more than information labels — "forbidden fruit" vs "tainted fruit". [JEP: Applied 2(3)]
- F27. Streisand effect: 2003 Barbra Streisand sued to remove an aerial photo (Image 3850) of her Malibu home from the California Coastal Records Project; it had been downloaded only 6 times before (2 by her lawyers); more than 420,000 people visited the site the following month; term coined by Mike Masnick (Techdirt) 2005. [Wikipedia]

NOT allowed: anything not above (no invented quotes, numbers, studies, Stalin anecdotes, "every ban fails").

Added in the final self-check (opened 2026-12-14):
- F9b. Cromwell had little or no part in the initial legislation; crucially he was absent from Parliament when the ban was passed in 1647; as Lord Protector (1653–58) he took no action to repeal it. [Historia Magazine, S. Orme, curator of the Cromwell Museum, 23 Dec 2021]


# DRAFT v1
1 [act 1 · viral_podcast] London, Christmas 1647. The Lord Mayor is tearing holly and ivy off the streets, with the city's veteran soldiers behind him.
2 [act 1 · kinetic_words] Because Christmas is now officially banned. No feast, no special church service, not even a green branch on your door.
3 [act 1 · viral_podcast] In Canterbury, the town crier announces a market on Christmas Day. Shops must open, like any other day.
4 [act 1 · viral_podcast] The crowd has other ideas. They throw the shopkeepers' goods into the street and knock the mayor to the ground.
5 [act 1 · viral_podcast] And then somebody brings out a football.
6 [act 1 · kinetic_words] The ban? It backfired. (pause)
7 [act 1 · question_hook] Why does a banned celebration so often come back stronger? By the end of this video, a simple experiment from 1966 will show you.
8 [act 1 · chapter_overview] Puritan England, colonial Massachusetts, Soviet Moscow, today's map, and finally, your own brain.
9 [act 2 · chapter_title] England in the 1640s. A country tearing itself apart in a civil war, and a Parliament dominated by Puritans.
10 [act 2 · parallax_photo] These were strict Protestants. Christmas, they said, wasn't in the Bible. It was an excuse for drinking and excess.
11 [act 2 · timeline_track] Scotland scrapped Christmas in 1640. England dropped the special church services in 1645. And in June 1647, Parliament banned Christmas, Easter and Whitsun outright.
12 [act 2 · stat_counter] Here's a wild detail. In Scotland, Christmas Day didn't become a public holiday until 1958. That's three hundred and eighteen years later.
13 [act 2 · true_false] True or false? Oliver Cromwell banned Christmas. Three, two, one... False!
14 [act 2 · kinetic_words] Cromwell wasn't even in Parliament when the 1647 ban passed. He just never bothered to repeal it.
15 [act 2 · viral_podcast] But a law is only as strong as the people willing to obey it. And the people were not willing.
16 [act 2 · viral_podcast] One story tells of Parliament's soldiers attacking a chest of mince pies with their swords, shouting, monstrous superstition!
17 [act 2 · map_pin] In Norwich, the mayor couldn't allow Christmas in public. So he did the next best thing: he looked the other way.
18 [act 2 · question_hook] Even Parliament's own famous general got caught. Sir Thomas Fairfax, fined for allowing Christmas plays at his house. Guess how much?
19 [act 2 · stat_counter] Five shillings. That was the price of a little Christmas cheer in 1655. Remember that number.
20 [act 2 · viral_podcast] By 1656, Parliament was complaining that people were ignoring the ban. Even MPs were kept awake by the Christmas parties next door.
21 [act 2 · viral_podcast] Remember that football in Canterbury? The rioting spread across Kent, and fed into the Kent rising of 1648 and the Second Civil War.
22 [act 2 · kinetic_words] A ban on a holiday helped light the fuse of a rebellion. That's what backfiring looks like.
23 [act 2 · stat_counter] In 1660 the monarchy was restored, and Christmas came back with it. The great English ban lasted just thirteen years.
24 [act 2 · but_wait] But here's the twist. The Puritans had crossed the ocean too. And in America, their ban came with a price tag.
25 [act 3 · chapter_title] Massachusetts Bay Colony, May 11th, 1659. A new law with a very blunt name: Penalty for Keeping Christmas.
26 [act 3 · annotate_text] Anyone caught keeping Christmas, by not working, by feasting, or any other way, paid five shillings. Every single time.
27 [act 3 · stat_counter] Yes, the same five shillings as Fairfax. The state's court law libraries put that at around forty-eight dollars in today's money.
28 [act 3 · map_pin] That law stayed on the books for twenty-two years, until London pressured the colony to repeal it in 1681.
29 [act 3 · viral_podcast] Now jump to this month. December 2026. Massachusetts, again.
30 [act 3 · viral_podcast] Harwich Elementary, on Cape Cod, told teachers to keep classrooms holiday-free. No trees, no Santa, no menorahs.
31 [act 3 · viral_podcast] The district says the policy actually dates back to 2013. But this year, parents noticed.
32 [act 3 · kinetic_words] And they didn't just send emails. They gathered outside the school committee meeting and sang Christmas carols in protest.
33 [act 3 · viral_podcast] Three and a half centuries apart, and the reaction looks familiar. But the strangest fight of all? A superpower against a tree.
34 [act 4 · chapter_title] The Soviet Union wanted religion gone from everyday life. From the mid-1920s, it waged a campaign against it.
35 [act 4 · parallax_photo] By 1928 and 1929, the Christmas tree and Grandfather Frost were denounced as religious, bourgeois relics.
36 [act 4 · timeline_track] In 1929, Christmas became an ordinary working day. In 1930 came a six-day week, and religious holidays were wiped out. Then, in 1935, everything flipped.
37 [act 4 · viral_podcast] On some former religious holidays, activists were sent to people's apartments to check that nobody was celebrating.
38 [act 4 · kinetic_words] Think about that. A knock on the door, to make sure there's no party behind it.
39 [act 4 · name_tag] Then, December 28th, 1935. Pavel Postyshev, the party's second in command in Ukraine, published a short piece in Pravda.
40 [act 4 · quote_cinematic] Just eight sentences, on page three. The headline: Let's organize a New Year's party under a fir tree for our children!
41 [act 4 · kinetic_words] The trees came back, with one small change. They weren't Christmas trees anymore. They were New Year trees.
42 [act 4 · versus_split] The 1929 ban versus the 1935 tree. And the winner? The tree.
43 [act 4 · viral_podcast] That's why, across the former Soviet world, New Year became the big winter holiday. Think that's all history? This month, an island banned public Christmas.
44 [act 5 · chapter_title] So where does Christmas stand today? First, a riddle: in one country, a Christmas ban lasted about a day in the news. Where?
45 [act 5 · true_false] True or false? Somalia has banned Christmas since 2009. Three, two, one... False.
46 [act 5 · kinetic_words] In 2015, a religious affairs official announced a ban. The next day, the minister himself said there was no ban at all.
47 [act 5 · map_pin] Brunei is different. Public Christmas celebrations have been banned since 2014. A Muslim who joins another religion's ceremony can face up to five years in prison.
48 [act 5 · true_false] Now here's the twist. True or false? In Brunei, December 25th is still a public holiday. True! Christians celebrate in church and at home.
49 [act 5 · map_pin] North Korea has no written law against Christmas. It doesn't need one: religion is effectively banned. And Christmas Eve? It's the birthday of Kim Jong-un's grandmother.
50 [act 5 · split_screen] China has no national ban, just local campaigns. In 2018, the city of Langfang ordered trees and Santas cleared from its streets. Meanwhile, big-city malls glowed.
51 [act 5 · kinetic_words] The Guardian's headline that year: China cracks down on Christmas. And schools still ask students to reject foreign festivals.
52 [act 5 · map_pin] Tajikistan banned trees, fireworks, festive meals and gifts in schools and universities, in 2015 and again in 2017. Which tree? The old Soviet New Year tree.
53 [act 5 · viral_podcast] Saudi Arabia went the other way. For years, decorations were sold secretly from back rooms. Since around 2020, trees are on open sale in Riyadh malls.
54 [act 5 · map_pin] And the newest one: on December 7th, 2026, the council of Fulidhoo, a small island in the Maldives, said it won't permit any Christmas celebrations in public places.
55 [act 5 · viral_podcast] In Iran, Armenian and Assyrian Christians celebrate in their own churches. Iranian Armenians mark the birth of Christ on January 6th.
56 [act 5 · viral_podcast] And every December, Mirza-ye Shirazi Street in Tehran, near St. Sarkis Cathedral, fills with trees and Santas. A local news site calls it a Christmas market.
57 [act 5 · chapter_progress] 1647. 1659. 1929. 2026. Four bans, one pattern.
58 [act 5 · question_hook] So why does banning something so often make people want it more? The answer is in an experiment.
59 [act 6 · chapter_title] Duke University, 1966. Let's find the root of that stubborn streak in your brain.
60 [act 6 · name_tag] Psychologist Jack Brehm had a theory: when your freedom is threatened, you feel a push to take it back.
61 [act 6 · viral_podcast] The experiment was simple. Students rated four music records, expecting to choose one as a gift.
62 [act 6 · question_hook] Then they were told the record they'd ranked third wasn't available. Guess: did its rating go up, or down?
63 [act 6 · kinetic_words] Up. It suddenly looked more attractive, just because they couldn't have it anymore. (pause)
64 [act 6 · viral_podcast] Brehm called it reactance. Feel your freedom slipping away, and you want the forbidden option more, not less.
65 [act 6 · evidence_doc] Thirty years later, in 1996, Bushman and Stack put warning labels on violent TV shows. The warnings made people more interested in watching.
66 [act 6 · viral_podcast] They called it forbidden fruit, versus tainted fruit. A warning can work like an invitation.
67 [act 6 · viral_podcast] Then there's the internet version. In 2003, Barbra Streisand sued to get an aerial photo of her home taken off a coastline website.
68 [act 6 · stat_counter] Before the lawsuit, that photo had been downloaded six times. Two of those were her own lawyers. The next month? More than four hundred and twenty thousand visitors.
69 [act 6 · bad_vs_good] So does every ban fail? No. Brunei's ban is still standing. But a ban very often changes one thing: what the forbidden thing means.
70 [act 7 · chapter_title] And that's the part worth remembering, long after Christmas.
71 [act 7 · viral_podcast] Think of a book pulled from a library shelf, a song taken off the radio, an app that gets blocked, or a post that gets deleted.
72 [act 7 · kinetic_words] Before the ban, it's just a thing. After the ban, it can become a symbol.
73 [act 7 · question_hook] So next time you see something banned, ask one question: what will this ban make it mean?
74 [act 7 · zoom_to_detail] Back in 1652, five years after the ban, a pamphlet called The Vindication of Christmas showed a man at the door telling Father Christmas: Keep out, you come not here.
75 [act 7 · zoom_to_detail] And Father Christmas answers: O Sir, I bring good cheer.
76 [act 7 · kinetic_words] Remember Canterbury? The ban didn't stop Christmas. It just brought out a football. You can close the door. Joy tends to find another way in.
77 [act 7 · chapter_overview] London, Boston, Moscow, the Maldives. Four centuries, one stubborn pattern.
78 [act 7 · end_screen] Now your turn: what's something you wanted more, just because someone banned it? Tell me in the comments. And if you liked this, watch why a calm No makes a room freeze.

Return ONLY the JSON object.