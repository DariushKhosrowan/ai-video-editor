# WIP — Why Cuba Has Mattered to America's Security for 200 Years (evergreen, episode 2 of the Cuba pair)

**Status:** research notes (kept for reference). The episode is built: `video.yaml` (source of truth), `FACT-AUDIT.md`, `package.md`, `img/LICENSES.md`; lint passes.
Plan: [docs/plans/2026-12-cuba-two-episode-plan.md](../../docs/plans/2026-12-cuba-two-episode-plan.md) (episode 2).

## What is here (sources for `generate.yaml`; the finished 1920×1080 pictures are in `img/`)
- `raw/map-*.jpg` — 1920×1080 maps drawn by the channel from Natural Earth (public domain) data, Mercator:
  Florida Straits (plain / with the 94-mile Key West–Cuba line), Gulf & Caribbean, Cuba island, 1962 missile-range
  rings (as stated by Kennedy, 22 Oct 1962: MRBM "more than 1,000 nautical miles", IRBM "more than twice as far"),
  and a 3-step territory change of Cuba (1897 Spanish colony · 1899 US military government · 1903 republic under
  Platt + Guantánamo lease). `raw/map-pins.json` = exact x/y % of key places on each map (for `map_pin` / `map_dots`).
- `raw/doc-*.jpg` — page renders of public-domain US government documents: H. Doc. 121 (1852) p.7 with Adams's
  1823 "political gravitation / apple" passage (govinfo SERIALSET-00648); Church Committee draft p.26 "at least eight
  plots" (NARA JFK release 157-10014-10151); Proclamation 3447 (embargo, 1962); Public Law 104-114 p.1 (Helms-Burton).
- `raw/ai-*.jpg` — AI illustrations for symbolic beats only (apple in a storm, unopened envelopes, a stone column,
  a night boat, a blackout street ×2, an empty cell, scales with gold, a hand over a telephone). Never evidence.

## Verified so far (sources opened 2026-12-28)
- Jefferson to Madison, 27 Apr 1809: "I would immediately erect a column on the Southernmost limit of Cuba & inscribe on it a Ne plus ultra" — https://founders.archives.gov/documents/Jefferson/03-01-02-0140 (the "agents sent in 1805" claim is NOT verified; do not use).
- J. Q. Adams to Hugh Nelson, 28 Apr 1823 ("laws of political as well as of physical gravitation … apple") — govinfo H. Doc. 121 p.7; https://archive.org/stream/fordsjohnadams07adamrich/fordsjohnadams07adamrich_djvu.txt
- Monroe Doctrine, 2 Dec 1823 — https://history.state.gov/milestones/1801-1829/monroe
- Polk offered $100M (1848); Pierce authorised up to $130M (1854); Ostend Manifesto text ("by every law, human and divine, we shall be justified in wresting it from Spain, if we possess the power") — https://teachingamericanhistory.org/document/the-ostend-manifesto/ ; https://daily.jstor.org/cuba-annexation-nation ; https://millercenter.org/president/pierce/foreign-affairs
- Soulé wounded the French ambassador in a duel; López expeditions, executed in Havana 1851 — https://history.state.gov/milestones/1830-1860/territorial-expansion
- Ten Years' War 1868–78; slavery ended 1886; Martí killed 19 May 1895; Martí's last letter to Mercado — https://guides.loc.gov/world-of-1898/cuba-overview ; https://guides.loc.gov/world-of-1898/jose-marti ; http://www.historyofcuba.com/history/marti/mercado.htm
- USS Maine, 15 Feb 1898, 266 dead; 1898 court: mine; Rickover 1976: most likely internal coal-bunker fire; NHHC: cause still debated — https://www.history.navy.mil/browse-by-topic/ships/ships-of-steam/uss-maine.html ; https://www.history.navy.mil/about-us/leadership/director/director-speech-125th-maine.html
- Teller Amendment (Apr 1898) vs Platt Amendment (1901; Art. III right to intervene; Art. VII naval stations; in the 1903 treaty; interventions 1906, 1912, 1917, 1920; repealed 1934) — https://www.archives.gov/milestone-documents/platt-amendment
- Guantánamo lease 1903: $2,000 a year in US gold coin; now $4,085; Cuba has refused to cash the checks since the revolution (Fidel Castro said one was cashed by mistake) — https://history.state.gov/historicaldocuments/frus1903/d332 ; https://cnrse.cnic.navy.mil/Installations/NS-Guantanamo-Bay/About/ ; https://www.reuters.com/article/economy/castro-cuba-not-cashing-us-guantanamo-rent-checks-idUSN17200921 (uncertain: date the payment became $4,085 — Navy says 1934, OPIL says 1974)
- 1906–09 US provisional government (Taft, then Magoon) — https://www.archives.gov/research/guide-fed-records/groups/199.html
- Batista coup 10 Mar 1952; mob casinos in 1950s Havana (Lansky) — https://history.state.gov/historicaldocuments/frus1952-54v04/d327 ; https://www.smithsonianmag.com/travel/mob-havana-cuba-culture-music-book-tj-english-cultural-travel-180960610
- 1960 seizures/sugar quota/export ban; US broke relations 3 Jan 1961; full embargo Proclamation 3447 (3 Feb 1962, effective 7 Feb) — https://www.congress.gov/crs_external_products/RL/PDF/RL30386/RL30386.3.pdf ; https://history.state.gov/countries/cuba ; https://www.presidency.ucsb.edu/documents/proclamation-3447-embargo-all-trade-with-cuba
- Bay of Pigs (1,400-man force; ~1,200 surrendered; Orange Bowl "free Havana" promise) — https://www.jfklibrary.org/learn/about-jfk/jfk-in-history/the-bay-of-pigs
- Church Committee: "at least eight plots … 1960 to 1965" — https://www.intelligence.senate.gov/wp-content/uploads/2024/08/sites-default-files-94465.pdf
- Missile Crisis, 13 days; ranges per JFK speech — https://www.presidency.ucsb.edu/documents/radio-and-television-report-the-american-people-the-soviet-arms-buildup-cuba ; https://www.jfklibrary.org/learn/about-jfk/jfk-in-history/cuban-missile-crisis
- Mariel ~125,000 (1980); Helms-Burton 12 Mar 1996 after the 24 Feb 1996 shootdown — https://text-message.blogs.archives.gov/2021/08/03/the-causes-and-effects-of-the-mariel-boatlift ; https://1997-2001.state.gov/regions/wha/cuba/helms.html
- Obama thaw (17 Dec 2014; embassies 20 Jul 2015; visit Mar 2016, first since Coolidge 1928); Trump June 2017 reversal — https://cu.usembassy.gov/embassy/policy-history
- Key West southernmost point to the nearest Cuban coast: 151 km / 94 statute miles (computed on Natural Earth 1:10m; "90 miles" is the popular round figure).
- Repression record (13 de Marzo tugboat 1994, Black Spring 2003, 11J 2021, political prisoners) — see FACT-AUDIT of `cuba-crisis-us-strike-en`.

## Done
Script (owner-approved, `script.md`), `video.yaml`, `generate.yaml`, `img/LICENSES.md`, FACT-AUDIT, metadata, retention map, quest, thumbnail, lint, stills. Next: record the voice.
