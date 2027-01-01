# Sources — small-channel breakout research (pulled 2027-01-01)

Every URL used, grouped by how it was used. "Fetched" = page opened and read; "search excerpt" = seen only in a search result (lower trust,
used for leads, never as the only basis for a number in the case table).

## Primary: YouTube itself (the basis of every number in breakouts.yaml)
- Watch pages `https://www.youtube.com/watch?v=<id>` → title, upload date, exact view count (`ytInitialData`), channel, channel subscribers now.
- Channel pages `https://www.youtube.com/@<handle>/videos` → subscriber count, video count, the newest ≤ 15 uploads with views (median baseline).
- Search pages `https://www.youtube.com/results?search_query=<q>` → candidate discovery and the competition scans.
- Thumbnails `https://i.ytimg.com/vi/<id>/hqdefault.jpg` → viewed as contact sheets (`notes/thumbnails/`).
- Auto-caption transcripts via Hark's video-transcript tool → `notes/transcripts/` (12 fetched; blocked for kiqiQzn12rc, BXyq_5Tx80A, RZ_0uI3DGB0, TfEYb9B4ovc, aFq2rs_CJdw, 3iKmAeo5OcU).
- Scripts: `tools/yt.py`, `tools/scan.py`, `tools/verify.py`, `tools/compete.py`, `tools/compete_ideas.py`, `tools/build_research.py`.

## Strategy / case-study sources (fetched)
- Creator Campfire, "How to Get 5.5M Views with 1,000 Subscribers" (Reece Batts / Pliny dodo; 920 subs before the pop; thumbnail, storytelling, proven-topic lessons) — https://www.creatorcampfire.co/articles/how-to-get-5-5m-views-with-1-000-subscribers/
- Paddy Galloway thread, 930-sub channel → 7.1M, then 3.5K; CCN (Core/Casual/New) and adjacent-niche ideation — https://x.com/PaddyG96/status/1912937662928789549
- 1of10, "How to Find Viral Video Ideas With the Outlier Method" (outlier ratio; 49% of 10x outliers in 2026 from channels < 100K; 2–3 outliers before filming; keep the reason to click, change the subject; stop after two flat follow-ups; write title + thumbnail first) — https://1of10.com/blog/viral-youtube-video-ideas-outlier-method

## Trend / fact sources used in the scoring (fetched or from reputable search results)
- Deadline, Netflix orders *300* prequel *Sparta* (2026-12-04) — https://deadline.com/2026/12/300-prequel-series-zack-snyder-netflix-1237240767/ (search excerpt; corroborated by Polygon, Empire, What's on Netflix in the same search)
- ITV, "Princes in Jersey?" (2026-11-09) — https://www.itv.com/watch/news/princes-in-jersey-expert-asks-for-help-to-rewrite-history/yy71qpz (search excerpt)
- BBC, Tower of London skeletons (2026-12-11) — http://www.bbc.co.uk/news/articles/cm752x02zy57o (search excerpt)
- Cyrus Cylinder: Met Museum https://www.metmuseum.org/perspectives/cyrus-the-great · UN Gifts https://www.un.org/ungifts/replica-edict-cyrus · Yale Peabody (Finkel) https://peabody.yale.edu/news/finkel_talk · Asia Society https://asiasociety.org/northern-california/10-facts-about-cyrus-cylinder (search excerpts — fetch before using in a script)
- Persepolis polychromy: Nature npj Heritage Science 2026 https://www.nature.com/articles/s40494-026-02839-3 · Encyclopaedia Iranica https://www.iranicaonline.org/articles/persepolis · MDPI Heritage 2023 https://www.mdpi.com/2571-9408/7/1/1 (search excerpts)

## Leads from third-party sites (search excerpts only; each lead was checked on YouTube before use)
- EmberTube, The Curious Stick case (42 → 12.6K subs) — https://embertube.com/results
- Starbelo, The Curious Stick (5.18K subs at 7 days per vidIQ screenshot) — https://starbelo.com/use-case/the-curious-stick-stick-figure-history-3m-views-tiny-channel
- OpenAIMaster, StickOrbit formula checked — https://openaimaster.com/faceless-history-channel-stickorbit-formula/
- YT Wealth Media, Ink Explainer (77.8K subs at 3.6M views) — https://www.ytwealthmedia.com/case-studies/ink-explainer
- VidNexus history-documentary niche report (Layers of History, Hidden Epoch, Mamayev Kurgan, Bedtime Republic) — https://vidnexus.app/blog/history-documentary-niche-report
- Falconvid (Agent Flappy, The Crooked Explainer) — https://falconvid.ai/blog/history-youtube-channels-that-make-money
- Metarch, History at its Finest 9/11 outlier — https://metarch.io/library/how-to-spot-a-youtube-outlier
- Adlooper, Historia Militum case — https://adloopermarketing.com/case-study-historia-militum-from-niche-content-to-3-million-new-subscribers/
- Entervi (new history channels) — https://entervi.com/community/niche-animated-wwii-soldier-stories-history
- Reddit r/NewTubers: Beghast case https://www.reddit.com/r/NewTubers/comments/17s7bna/800k_views_on_first_video_20k_subs_within_2_weeks · history shorts case https://www.reddit.com/r/NewTubers/comments/1d1zoj0 · "one niche gets 50x" https://www.reddit.com/r/NewTubers/comments/1r0u2tp/one_niche_on_my_history_channel_gets_50x_more
- 1of10 / CreatorSide quotes (small channels break out more often) — https://creatorside.io/answers/documentary-17m-17.5m-2 · https://1of10.com/blog/how-to-find-youtube-outliers-the-hard-way-vs-the-fast-way/
- Shorts (excluded): VIRALLAB HowTheyFought https://virallab.io/en/v/shorts/qYK52PPhRV8 · Socialcounts Timeline History https://socialcounts.org/youtube-video-analytics/KV6_uW6JMFA

## Caution on sources
Many "case study" pages in this niche are marketing for AI video tools (EmberTube, Starbelo, YT Wealth, Falconvid, Entervi). Their numbers were
used only as leads; every case in `breakouts.yaml` rests on the YouTube pages themselves.
