# Search log (2027-01-01)

## Web searches (web_search tool)
1. "small history YouTube channel video went viral million views few subscribers case study" → Curious Stick, Reece Batts/Pliny, StickOrbit, Ink Explainer, Historia Militum, Crooked Explainer leads.
2. "1of10 outlier small channel documentary history video breakout analysis" → 1of10 outlier pages, Paddy Galloway thread, VidNexus report, Metarch (History at its Finest).
3. "reddit NewTubers history channel my video blew up views subscribers" → r/NewTubers threads (Beghast, history shorts, dormant documentary).
4. "princes in the tower Rouen record Richard III new evidence 2026" (after 2026-06-01) → ITV, BBC, Langley project coverage.
5. "300 series Zack Snyder prequel news 2026" (after 2026-01-01) → Deadline 2026-12-04 *Sparta* order.
6. "Cyrus Cylinder replica United Nations first charter of human rights myth British Museum" → Met, UN, Yale, Asia Society.
7. "Persepolis reliefs originally painted polychromy research colors" → Nature 2026, Iranica, MDPI.

## Pages fetched (web_fetch)
- creatorcampfire.co dodo case; x.com/PaddyG96 thread; 1of10 outlier-method article.

## YouTube search batches (tools/scan.py; queries in raw/queries-batch1..4.txt, results in raw/youtube-scan-batch1..4.json)
- Batch 1 (40 queries): the 10 planned topics + generic myth/debate queries.
- Batch 2 (40): known lead titles + "entire history", "why nobody", "real story behind 300", JFK files.
- Batch 3 (40): "what did X actually look like", hero-or-villain, framed figures, Bible archaeology.
- Batch 4 (40): "you've been lied to", Persia queries, "could you survive", "scientists finally".
Filter printed: channel < 60K subs and views ≥ 8x subs; then hand-picked and verified with tools/verify.py (raw/ids.txt → raw/verified.json).

## Competition scans
- tools/compete.py → raw/competition.json (10 planned episodes + Shroud).
- tools/compete_ideas.py → raw/competition_ideas.json (6 new-idea queries).

## Transcript fetches (analyze_video)
Done: 8FelyazyWKU, R-I-9SKLkoc, _cc_sdKBh14, 10iDJ1hlvo4, 49_Ph2q6uIM, TiBRaiGlqCM, 2lPjnYCDfMg, zYnUaRMSM_4, wQA-jNjJs7M, X9L-vjrQUL0, rME8WGfLryw, hhuQC1bT6Rc.
Blocked (source_blocked): kiqiQzn12rc, BXyq_5Tx80A, RZ_0uI3DGB0, TfEYb9B4ovc, aFq2rs_CJdw, 3iKmAeo5OcU.

## Notes
- The YouTube player response is bot-walled from the sandbox ("Sign in to confirm you're not a bot"), so `yt.video()` returns empty; use `yt.video2()` (ytInitialData), which works.
- Channel-size lookups sometimes fail (shown as subs 0 / None) for auto-generated, brand or collaboration channels.
