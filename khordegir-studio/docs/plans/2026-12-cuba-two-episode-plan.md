# Cuba, December 2026 — two-episode plan (Mazda Podcast)

_Written 2026-12-28 (Tehran). Kept up to date as each episode ships. Owner: Dariush Khosrowan._

| # | Episode | Folder / branch | Role | Status |
|---|---|---|---|---|
| 1 | **What's Happening in Cuba? The Crisis Behind the U.S. Strike** | `videos/cuba-crisis-us-strike-en` · `video/cuba-crisis-us-strike-en` | Current affairs — ride the 28 Dec strike news now | Script, edit plan, images, thumbnail, fact audit done; lint passes (105 beats, ~12:36). Next: record voice, refresh news lines |
| 2 | **Why Cuba Has Mattered to America's Security for 200 Years** | `videos/why-us-wanted-cuba-en` · `video/why-us-wanted-cuba-en` | Evergreen history — keeps earning after the news fades | Built and merged: approved script verbatim (with evergreen wording), `video.yaml` 127 beats (~10:11 at 150 wpm), 79 real PD/CC Commons pictures + 8 channel maps + 4 document renders + 7 AI symbolic + 1 drawn check, FACT-AUDIT, thumbnail **94 MILES**; lint 0/0. Next: record voice |

## 1. Release order and why

1. **Crisis video first (now).** Search and suggested traffic for "Cuba" peaks in the 24–72 h after the 28 Dec 2026 strike and the break in relations. A news-framed explainer published while the story is live has the best chance of being tested in Browse/Suggested. Its end screen and pinned comment point to episode 2.
2. **Evergreen 200-year video second (after).** It answers the question viewers of episode 1 will ask ("why does the US care this much?") and stays relevant after the news cycle. Publishing it a few days later gives episode 1's viewers a natural next click and lets the two cross-link.

This is a deliberate exception to the channel's calm default (see the playbook §1 "What does not belong by default"): both episodes are historical/evidence-led and declared as a news-framed pair, like `can-congress-stop-the-war`. Re-check how they perform against comparable uploads at 7 and 28 days before planning more current-affairs work.

## 2. Shared editorial point of view (owner's decision, 28 Dec 2026)

- **Stance:** the host sides with the Cuban people and their long struggle for freedom; is openly critical of the Cuban communist government as a dictatorship and never supportive of it; and supports the US strike and pressure *as action aimed at the regime*, not at the people.
- **How it is said:** the stance is the host's opinion, always in his own voice ("I think…", "My view…", "I stand with…"), never stated as fact. It is stated near the start and again at the end.
- **Hard limits (credibility, monetization, shareability):**
  - every fact sourced in `FACT-AUDIT.md` (URL + confidence + uncertainty marker);
  - contested claims attributed: "Trump says the strike targeted a drone and missile program; the US has offered little public evidence"; regime statements presented as regime claims; civilian-harm figures attributed to whoever gave them;
  - no invented uprising — talk about the Cuban people's long struggle, sourced events only (1994 tugboat, Black Spring 2003, 11J 2021, political prisoners, emigration);
  - do not hide inconvenient history (Platt Amendment, the occupations, US support for Batista); use it to make the point that Cubans deserved freedom all along;
  - island opinion only through sourced voices; never claim all/most Cubans on the island welcome the strike;
  - no gloating over casualties, no slurs, no dehumanizing language (do not repeat interviewees' slurs on screen);
  - AI images only for clearly symbolic beats, never as evidence of an event.

## 3. Episode 1 — What's Happening in Cuba? The Crisis Behind the U.S. Strike

- **A/B:** A = *What's Happening in Cuba? The Crisis Behind the U.S. Strike* · B = *Cuba Is in Crisis. How Did It Get This Bad?* · C (*Why Cuba Is Facing Its Biggest Crisis in Decades*) **not used**: "biggest in decades" is not substantiated by a single authoritative source (CEPAL projects a 2026 contraction larger than 2020's; AP says relations are at their lowest point in decades — neither proves the full claim).
- **Promise:** in about 12 minutes, understand what happened on 28 Dec, what daily life in Cuba is like, why the economy collapsed, how the regime treats people who protest, why Washington is pushing, and what could happen next.
- **Audience:** English-speaking (US, UK, Canada, Australia); facts chosen to be concrete and surprising for them (94 miles vs Miami–Orlando, Guantánamo's uncashed rent check, US chicken sold under the embargo, FAA reroutes).
- **Hook (chosen, variant A — human image → strike → open loop):**
  "A kitchen in Havana. The power is out, again. A family cooks rice by phone light. Then, before dawn, the windows shake. US jets have hit a naval shipyard in the port. But this crisis didn't start with a bomb. So how did Cuba get this bad?"
  - Variant B (news-first: "Before dawn on Monday, US jets bombed a shipyard in Havana. Hours later, Cuba threw out America's diplomats…") — strong but generic; every news channel opens this way.
  - Variant C (number-first: "Nine dollars. That's a month's state wage in Cuba…") — surprising, but delays the strike past 15 s, so the title's promise lands late.
  - Playbook checks: concrete first sentence and first frame ✔ (A, B, C); hook in 3 s ✔ (A, C); honest payoff promise ✔ (A pays off in Parts 2–4); title/thumbnail/opening match ✔ (A names both the crisis and the strike). **A wins.** The kitchen is an illustrative scene (AI image, labelled), grounded in documented blackouts and residents' accounts of the explosions.
- **Chapters (target timestamps at ~150 wpm; final values are in `video.yaml`):**

| # | Chapter | ~Start | Closing open question |
|---|---|---|---|
| 0 | The night Havana shook (hook, host stance, roadmap) | 0:00 | "Why were people in Miami afraid to speak?" (payoff in Part 4) |
| 1 | The morning Havana changed | ~1:10 | "But this was not where the crisis began. What is daily life like inside Cuba?" |
| 2 | Life inside Cuba | ~2:55 | "Who broke Cuba's economy?" |
| 3 | How Cuba got here | ~4:25 | "If the shelves are empty, why don't people protest? In 2021 they did — what happened next?" |
| 4 | The people's fight | ~6:15 | "Why is Washington pushing now — and why such deep mistrust?" |
| 5 | Why Washington is pushing (+ 1959, Bay of Pigs, embargo, 1962, Guantánamo) | ~9:05 | "After the strike, the broken ties and the fear, what happens next?" |
| 6 | What happens next | ~10:50 | Comment question: "What do you think comes next for Cuba?" |

- **Retention beats:** direct address to Cubans ("If you're watching this from Havana tonight, in the dark…") at ~0:25 and again at the end; host stance at ~0:30 and ~11:40; payoff promise (the Miami crowd's fear) at ~0:50 → paid ~8:15; a number or map reveal every 20–40 s; re-hook card at every chapter end; subscribe nudge ~45%; callback to the kitchen at the end.
- **Visual modules → repo templates (master only; the `feat/history-*` branches are NOT on master and are not used):**
  - MAP_ZOOM → `map_pin` on channel-drawn Natural Earth maps (Havana shipyard, Guantánamo, 1994 tugboat) with exact x/y; ROUTE_LINE → `viral_podcast` camera `shot` across the Florida Straits map with the drawn 94-mile line; `map_dots` for Venezuela→Cuba oil and the 1962 missile-range map.
  - TIMELINE_EVENT → `timeline_track` (the night of 28 Dec; 1959–1962).
  - DOCUMENT_REVEAL → `evidence_doc` (AP's evidence caveat; the Miami Herald resale claim), `quote_highlight`, `quote_cinematic`.
  - Number reveals → `stat_counter`, `big_number`, `data_reveal` (CBP encounters FY21–FY24).
  - Two sides → `versus_split` (regime's embargo claim vs US food sales), `split_crack` (supporters vs critics).
  - Structure → `chapter_map`, `chapter_title`, `rehook_card`, `chapter_progress`, `subscribe_nudge`, `end_screen`.
- **Thumbnail:** Havana skyline (real CC/PD photo), a big Cuba outline in muted red, dark navy grade, text **CUBA IN CRISIS**; no faces, no explosions.
- **Key sources:** AP (strike, evidence caveat, Little Havana), NPR, Al Jazeera, BBC, Reuters (Little Havana; Venezuelan oil), AFP/France 24, DW, Local 10, CNN; CRS R49526 (12% contraction, drivers, energy curtailment since Jan 2026); HRW World Report 2026 and 11J reports; Amnesty (Black Spring); IACHR report 47/96 (13 de Marzo); Prisoners Defenders (1,360, Nov 2026); ONEI via Miami Herald (1,011,269 emigrated 2022–23); CBP encounters; USDA FAS (US farm exports $476.72M in 2025; poultry); EFE/ONEI (wage 7,354 CUP ≈ $9); UK FCDO travel advice; FAA NOTAM A0059/26; CARICOM statement (AP, CBC Barbados); Sheinbaum (EFE). Full list with confidence: the episode's `FACT-AUDIT.md`.
- **Facts still to verify / refresh before recording:** casualty and damage figures from either government; whether Cuba sets a date for US diplomats to leave; any new US strikes or talks; CARICOM/Mexico follow-ups; Prisoners Defenders' December count (published ~mid-January); egg prices move weekly (quote "around 7,500 pesos in December").
- **Status / TODOs:** script + `video.yaml` + package files in progress on `video/cuba-crisis-us-strike-en`; owner records the voice; refresh the news lines (see the episode's `package.md` TODO) right before recording.

## 4. Episode 2 — Why Cuba Has Mattered to America's Security for 200 Years

- **A/B:** A = *Why Cuba Has Mattered to America's Security for 200 Years* (owner's choice, 28 Dec; teased at the end of episode 1) · B = *America Tried to Buy Cuba. Why Didn't It Become a US State?* ("U.S." → "US" to fit the 60-character title rule) · spare = *Why the US Never Annexed Cuba, Just 94 Miles Away*
- **Promise:** the 200-year story of why Washington keeps reaching for an island 90-odd miles away — and why, despite wanting it, buying at it, invading and occupying it, the US never annexed it.
- **Hook draft:** open on the Florida–Cuba map (94 miles, Key West to the nearest Cuban coast), then this week's strike and the broken ties, then the first open loop ("Why does a superpower care this much about an island this close?") and the central contradiction as the second loop ("America offered to buy it, wrote a memo about seizing it, fought a war there and occupied it — and never annexed it. Why?").
- **Chapters (target, ~11–13 min):**

| # | Chapter | ~Start | Closing open question |
|---|---|---|---|
| 0 | 94 miles (map open, news line, two open loops) | 0:00 | "Why never annex it?" |
| 1 | The ripe apple (Jefferson 1809, Adams 1823, Monroe Doctrine) | ~1:00 | "If waiting wouldn't work, could Cuba simply be bought?" |
| 2 | For sale (Polk $100M 1848, Pierce $130M, Ostend Manifesto 1854, slavery, López) | ~2:40 | "While Washington bargained, what were Cubans doing?" |
| 3 | Cubans fight (Ten Years' War, Martí, 1895) and the Maine (1898; Rickover 1976) | ~4:20 | "Washington promised to leave Cuba to its people. So why did its troops stay?" |
| 4 | **Mid-video reveal: Teller (Apr 1898) vs Platt (1901)** → 1903 Guantánamo lease, rent checks, 1906–09 occupation, sugar, Batista | ~6:00 | "Cuba became independent — but the US had secured the right to intervene. What happened when Cubans rose again?" |
| 5 | Revolution to freeze (1959, nationalizations, 1961 break, embargo, Bay of Pigs, Mongoose/Church, 1962 crisis) | ~8:00 | "Did the freeze ever thaw?" |
| 6 | Exile and the long freeze (Mariel, 1994 tugboat, Helms-Burton, Black Spring, Obama thaw, reversal, 11J) → 2026 and callback | ~10:00 | Comment question |

- **Retention:** two open loops in the first 45 s; a re-hook every 45–75 s; Teller-vs-Platt as the mid-video payoff of the "never annexed" loop; callback to the 94-mile map at the end.
- **Visual modules (sources in `raw/`, finished pictures in `img/`):** MAP_ZOOM/ROUTE_LINE (Straits map with the 94-mile line; Gulf & Caribbean; Cuba island; x/y in `map-pins.json`), TERRITORY_CHANGE (Cuba 1897 Spanish colony → 1899 US military government → 1903 republic under Platt + Guantánamo lease, as a 3-panel `montage`), missile-range rings (1962), DOCUMENT_REVEAL (`zoom_to_detail` on H. Doc. 121 p.7 — Adams's "political gravitation" passage; NARA's Platt Amendment page; Church Committee p.26 "at least eight plots"; Proclamation 3447; PL 104-114), HISTORICAL_PORTRAIT (`name_tag` / `parallax_photo` on PD portraits), TIMELINE_EVENT (`timeline_track` 1809→2026).
- **Thumbnail (built):** channel-drawn Florida Straits map with a gold dotted 94-mile line and text **94 MILES** (one focal idea, no faces).
- **Key sources:** Founders Online (Jefferson 1809), H. Doc. 121 / Writings of JQA (Adams 1823), State Dept Office of the Historian (Monroe; territorial expansion; 1961 break), Teaching American History (Ostend text), JSTOR Daily / Miller Center (Polk, Pierce), LOC World of 1898 (Ten Years' War, Martí), NHHC (Maine), NARA (Platt), FRUS 1903 (lease), Navy (rent), JFK Library, presidency.ucsb.edu (JFK 22 Oct 1962), Senate Church report, CRS chronologies, NARA (Mariel), State (Helms-Burton), US Embassy Havana (thaw/reversal). Details: `videos/why-us-wanted-cuba-en/WIP.md`.
- **Facts still to verify:** do NOT use "Jefferson sent agents to buy Cuba in 1805" (unverified) — use the 1809 letter; the date the Guantánamo rent became $4,085 (Navy: 1934; OPIL: 1974); Spain's "sunk in the ocean" reply (McPherson; find a primary or second scholarly source); exact Ostend meeting dates (9–11 Oct at Ostend, finished 18 Oct at Aix-la-Chapelle).
- **Status / TODOs:** built. Narration = the owner-approved script, verbatim except the evergreen and lint wording changes listed in the episode's `package.md`; `generate.yaml`, `img/LICENSES.md`, FACT-AUDIT, metadata, retention map, quest, thumbnail done; lint 0 errors / 0 warnings; stills reviewed. Next: owner records the voice (`python3 -m khordegir live .`), then re-times the chapter list. Do not copy reference channels' wording, scene order or thumbnails (THE MAP NEVER DRAWN, Borderline History were leads only).
