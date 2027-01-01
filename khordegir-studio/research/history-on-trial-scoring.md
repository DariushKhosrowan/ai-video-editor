# History on Trial — episode scoring against small-channel breakout patterns

**Recommendation only.** The playlist order in `playlists/history-on-trial.yaml` is unchanged; the owner decides.
Evidence: [`patterns.md`](patterns.md), cases in [`breakouts.yaml`](breakouts.yaml), competition scans of the top 10 YouTube search results per
topic in `notes/raw/competition.json` and `notes/raw/competition_ideas.json` (pulled 2027-01-01 with `tools/compete.py`; views and channel sizes
as YouTube showed them that day; "subs 0" in those files means the channel size could not be read).

## Scoring (1–5 each, 25 max)

- **Open field** — 5 = the angle is not owned by 1M+ channels; 1 = the head term is owned by them.
- **Evergreen demand** — search + browse interest that lasts (top-10 result views, breakout cases on the topic).
- **Emotion / identity** — outrage at injustice, pride, faith, "whose is it?" (#37.1).
- **Packaging strength** — can a ≤ 60-char title + 2–4-word thumbnail open a curiosity gap that is *not* already a worn phrase?
- **Small-channel proof** — outliers on this topic or this title shape on channels < 50K in the last ~2 years.
- **Peg** (not scored, decides timing) — a dated trend we can ride (#36.1).

| Rank | Episode (slug) | Open field | Demand | Emotion | Packaging | Proof | **Total** | Peg / timing | Evidence |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `was-300-a-lie-en` | 2 | 5 | 5 | 5 | 5 | **22** | Netflix ordered the *300* prequel *Sparta* on 2026-12-04, production spring 2027 ([Deadline](https://deadline.com/2026/12/300-prequel-series-zack-snyder-netflix-1237240767/)) — do it now, again at casting/trailer news | `research:accurate-history-spartans-look` (1.5K subs → 379K in 3 wks, "THE MOVIE LIED"), `research:true-happened-300`, `research:dose-of-history-gaugamela`; head term owned by History Hit (1.66M), Cracked (2.9M) |
| 2 | `pyramids-built-by-slaves-en` | 3 | 5 | 4 | 5 | 4 | **21** | evergreen | exact-question search is thin (top-10 median 1.5K) → a browse play; `research:easy-history-facts-never-question` (pyramid in the thumbnail), `research:pliny-dodo` ("you've been lied to"), `research:veritas-badhistory-tier-list` (reply to Miniminuteman on pyramids, 87.6K); neighbour to avoid: pseudo "Who REALLY built the pyramids? cover-up" (Uncharted Mysteries, 5.2M) |
| 3 | `cleopatra-egyptian-greek-en` | 2 | 4 | 5 | 5 | 4 | **20** | evergreen | identity-ownership demand `research:know-thyself-egypt-origins`; crowded head term (TED-Ed 7.5M, Invicta 1.9M, OSP 1.8M) → lead with her *face* and ancestry evidence, not her biography |
| 4 | `rumi-persian-turkish-afghan-en` | 5 | 2 | 5 | 4 | 3 | **19** | evergreen; Iran-related (#35 host perspective) | almost nobody made the nationality debate (best result 1.5K views) = open field but thin search; browse/diaspora sharing like `research:echoes-of-history-iran`, `research:taleon-iran-60`, `research:stickorbit-iran`; **hazard:** "Rumi" search is crowded by the *KPop Demon Hunters* character — the title must say "poet" / "Persian" / "Mevlana" |
| 5 | `exodus-really-happen-en` | 2 | 5 | 5 | 4 | 3 | **19** | spring 2027 (Passover/Easter season) | faith channels with 0.46–1.1M subs own it (Matt Fradd 1.2M views, Ear to Hear 1.5M, Holy Koolaid 1.0M); small-channel proof only adjacent: `research:pillar-step-evidence-jesus`, `research:before-us-sacred-relics`; high comment heat — better once the channel has an audience |
| 6 | `richard-iii-child-killer-en` | 3 | 3 | 4 | 4 | 3 | **17** | live news: "Princes in Jersey?" ([ITV, 2026-11-09](https://www.itv.com/watch/news/princes-in-jersey-expert-asks-for-help-to-rewrite-history/yy71qpz)), Tower of London skeletons ([BBC, 2026-12-11](http://www.bbc.co.uk/news/articles/cm752x02zy57o)), Lucy Worsley posted a Richard III video on 2027-01-01 | demand signal: Frontier Explorers' clickbait Richard III DNA video 904K at 15.4K subs (rejected as clickbait, `channels.yaml`); UK-centric audience |
| 7 | `library-of-alexandria-burned-en` | 2 | 4 | 3 | 4 | 2 | **15** | none | owned: TED-Ed 3.0M, toldinstone 3.7M, Luke Reagan 1.6M, Kings and Generals 672K, Sam Bent 309K twelve days ago; only a "4 suspects, 1 verdict" framing is fresh |
| 8 | `nero-monster-or-framed-en` | 2 | 3 | 3 | 4 | 2 | **14** | none | Horses 2.1M, Wendigang 1.2M, Flashback History 439K, Portable Orange "Redeeming Nero" 105K — the "framed" angle is already taken |
| 9 | `columbus-hero-or-villain-en` | 3 | 3 | 4 | 2 | 2 | **14** | Columbus Day week, October 2027 | "Hero or Villain?" is a worn phrase: the top 10 are mostly tiny videos with that exact title (median 3.5K); TED-Ed 5.8M owns the trial frame ("History vs. Christopher Columbus") |
| 10 | `oswald-act-alone-en` | 1 | 4 | 3 | 2 | 2 | **12** | JFK anniversary week (22 Nov 2027) | see below |
| — | `shroud-of-turin-en` (done, reference) | 2 | 4 | 5 | 5 | 3 | 19 | — | Metatron 741K, HISTORY 772K; adjacent small proof `research:before-us-sacred-relics` |

### Is "Did Oswald Really Act Alone?" too saturated for a small channel? — **Yes, as titled.**

- The question is one of the most covered in American history; Sean Munger's two-part "Oswald Acted Alone: JFK Assassination Solved" alone has
  761K + 365K views, and the 2025 release of JFK files produced a wave of documentaries (e.g. World View's "JFK's Hidden Truth: Declassified Files",
  1.0M at 52.5K subs — rejected as over 50K). The exact search ranks tiny uploads and old clips (top-10 median 5.4K).
- What *did* work for a 1.27K-sub channel in December 2026 was a **single narrow piece of evidence**: "JFK: The Evidence They Destroyed" (the destroyed
  Hosty note, `research:tan-media-jfk-evidence`, 126K). Since that angle is now taken, reframe ours around another single exhibit put on trial, e.g.
  *"The Magic Bullet on Trial"* or *"One Bullet, Two Verdicts"*, scheduled for the anniversary week — or drop the episode.

## Recommended order (after the Shroud)

1. `was-300-a-lie-en` — strongest proof + live peg + Iran angle (#35).
2. **New: "What Did the Persians Actually Look Like?"** (idea D) — double down on #1 while the *Sparta* news lasts (Paddy Galloway: build around your outlier).
3. `pyramids-built-by-slaves-en`
4. `cleopatra-egyptian-greek-en`
5. `rumi-persian-turkish-afghan-en`
6. `richard-iii-child-killer-en` (while the 2026 news cycle continues)
7. `exodus-really-happen-en` (spring 2027)
8. **New: "Was Xerxes Really the Villain?"** (idea A) — or earlier if *Sparta* casting news lands
9. `library-of-alexandria-burned-en`
10. `nero-monster-or-framed-en`
11. `columbus-hero-or-villain-en` (October 2027)
12. `oswald-act-alone-en` — reframed as a single-exhibit trial (November 2027) or dropped

### Sharper titles for the planned episodes (candidates for package.md; verify every claim in FACT-AUDIT.md)

| Slug | Current title | Stronger options (≤ 60 chars) | Shape borrowed from |
|---|---|---|---|
| was-300-a-lie-en | Was "300" a Lie? | "The Movie 300 Lied About the Persians"; "What Herodotus Actually Wrote vs. '300'" | `accurate-history-spartans-look`, `true-happened-300` |
| pyramids-built-by-slaves-en | Were the Pyramids Built by Slaves? | "Were the Pyramids Built by Slaves? The Workers' Tombs Say…"; "Hollywood's Pyramid Slaves vs. the Evidence" | `pliny-dodo`, `easy-history-facts-never-question` |
| cleopatra-egyptian-greek-en | Cleopatra: Egyptian, Greek, or Something Else? | "What Was Cleopatra REALLY? Greek, Egyptian, or Both"; "Whose Queen Was Cleopatra?" | `accurate-history-spartans-look`, `know-thyself-egypt-origins` |
| rumi-persian-turkish-afghan-en | Rumi: Persian, Turkish or Afghan? | "Rumi the Poet: Whose Is He — Iran, Turkey or Afghanistan?"; "Three Countries Claim Rumi. Who's Right?" | `echoes-of-history-iran` (identity) |
| richard-iii-child-killer-en | Was Richard III a Child Killer? | "Did Richard III Really Kill the Princes?"; "The Princes in the Tower: The New Evidence" | `tan-media-jfk-evidence` (narrow evidence) |
| exodus-really-happen-en | Did the Exodus Really Happen? | "Did the Exodus Happen? What Archaeology Actually Found"; "Bible vs. Archaeology: The Exodus" | `pillar-step-evidence-jesus` (vs frame) |
| library-of-alexandria-burned-en | Who Really Burned the Library of Alexandria? | "4 Suspects Burned the Library of Alexandria. Which One?"; "The Library of Alexandria Didn't Burn Once" | `will-docs-worst-day` (panels) |
| nero-monster-or-framed-en | Was Nero a Monster, or Framed? | "Did Nero Really Fiddle While Rome Burned?"; "The REAL Reason Rome Blamed Nero" | `pliny-dodo` |
| columbus-hero-or-villain-en | Columbus: Hero or Villain? | "Columbus on Trial: His Own Words as Evidence"; "Why Did Columbus Even Sail West?" | `history-at-its-finest-911` |
| oswald-act-alone-en | Did Oswald Really Act Alone? | "The Magic Bullet on Trial"; "JFK: One Bullet, Two Verdicts" | `tan-media-jfk-evidence` |

## New topic ideas better suited to a small Iran-perspective debate channel

Competition checked on 2027-01-01 (`notes/raw/competition_ideas.json`). Ideas C and B have *thin* search demand: their exact searches are full of
new, near-zero-view uploads (median 64–68 views) — an open field for browse packaging, but no proof of search demand.

| # | Idea | Why it fits (patterns) | Competition seen | Title options |
|---|---|---|---|---|
| D | **What did the ancient Persians actually look like?** — Persepolis reliefs were painted (pigment studies: [Nature npj Heritage Science 2026](https://www.nature.com/articles/s40494-026-02839-3); [Encyclopaedia Iranica, "Persepolis"](https://www.iranicaonline.org/articles/persepolis)) vs the *300* monsters | "ACTUALLY look like" shape proven twice (`accurate-history-spartans-look`, `ink-explainer-ancient-humans`); film-vs-reality; identity pride; rides *Sparta* | Watchlist: "What IRAN Looked Like 2,500 Years Ago Before It Burned" 1.09M (channel size unread, `channels.yaml`); OSP "Ancient Persia" 1.8M; small attempts tiny | "What Did the Persians ACTUALLY Look Like?"; "The Persians '300' Didn't Show You"; "Persepolis Was Painted. Here's What It Looked Like" |
| A | **Was Xerxes really the villain?** | myth with a named villain (the film); two faces in opposition (Xerxes of *300* vs the Persepolis relief) | Biographics 1.5M; The Ancients 258K (62.8K subs); small "tyrant or…" videos get < 2K | "Was Xerxes Really the Villain of '300'?"; "Xerxes: Tyrant or Slandered King?"; "The Xerxes Hollywood Invented" |
| C | **Is the Cyrus Cylinder really the first human-rights charter?** — the Shah's 1971 UN replica and "translation" vs what the 45 lines say ([Met Museum](https://www.metmuseum.org/perspectives/cyrus-the-great); [UN Gifts](http://www.un.org/ungifts/replica-edict-cyrus); [Yale Peabody / Finkel](https://peabody.yale.edu/news/finkel_talk)) | correct a belief the viewer's own side holds (Iranian pride) — honest both-sides verdict, #35; one object on black thumbnail | exact search: tiny uploads only (median 64 views) — open field, demand unproven | "Is This Really the First Human Rights Charter?"; "The Cyrus Cylinder: What It Actually Says"; "The Fake Translation at the UN" |
| B | **Why did Alexander burn Persepolis?** | a single night, a named culprit, a motive debate (revenge for Athens, a drunken dare, policy) | exact search: dozens of near-zero-view uploads (median 68) — demand unproven; package as a trial of Alexander | "Why Did Alexander Burn Persepolis?"; "Alexander on Trial: The Night Persepolis Burned"; "Drunken Dare or Revenge?" |
| E | **Was al-Khwarizmi Persian or Arab?** (the man behind "algorithm") | identity-ownership like Rumi; a familiar word with a hidden owner | TRT World 254K, Al Jazeera 387K own the biography; the ownership debate only by small channels (< 4K views); "Arabs vs Persians: What's Actually the Difference?" 48K at 241 subs in 4 days (watchlist) | "Was the Father of Algebra Persian or Arab?"; "Whose Genius Was al-Khwarizmi?"; "The Man Behind the Word 'Algorithm'" |

## What to do next with this file

- Re-run `tools/compete.py` (and `tools/compete_ideas.py`) before each episode starts; competition changes weekly.
- After each episode is published, add its 7- and 28-day views/subscribers here and in `breakouts.yaml` → a `our_results:` section (see HANDOFF.md).
