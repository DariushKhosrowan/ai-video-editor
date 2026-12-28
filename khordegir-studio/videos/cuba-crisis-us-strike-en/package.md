# What's Happening in Cuba? The Crisis Behind the U.S. Strike — Mazda Podcast package

> **TODO (breaking news — refresh right before recording AND again before publishing):** this is a news-framed episode about events of Mon 28 Dec 2026. Re-check and, if needed, rewrite ONE line each in `video.yaml` (via `/workspace/work/cuba/ep1/build.py` → `assemble.py`, or directly):
> - beats 14–21: any official casualty/damage figures, new US strikes, new evidence on the drone claim (beat 18 keeps "it wasn't clear"), the deadline for US diplomats to leave (beat 21);
> - beats 24–25: whether flights to Cuba have resumed;
> - beats 60–61: Maykel Castillo / Otero Alcántara still jailed; Prisoners Defenders' December count (published ~mid-January);
> - beat 33: egg price (moves weekly; say "around");
> - beats 91–97: Navy activity, CARICOM/Mexico mediation, talks or no talks, what Congress does after it sits on 3 Jan 2027.
> Also update the description's first paragraph. Publish within 24–48 h of the news if possible.

> **TODO (voice):** Dariush records the narration himself (`python3 -m khordegir live .`; teleprompter = `say`). No TTS on the published cut. Re-time the chapter list in the description after the voice-over is cut (current times are estimates at 150 wpm).

## 0. POINT OF VIEW (owner's editorial decision)
This episode is **not neutral**, by the owner's instruction (overriding the channel's default neutrality and the calm-engine rule "no opinions on modern politics"):
- It sides with the Cuban people, is critical of the communist dictatorship, and supports the US strike and pressure **as aimed at the government, not the people**.
- The stance is stated as the host's opinion ("Where I stand…", "I think…") near the start (beats 8–9) and at the end (beats 100–101), and the host speaks directly to Cubans (beats 7, 38, 101).
- Facts stay facts: every claim is in `FACT-AUDIT.md`; contested claims are attributed (Trump's drone claim and AP's caveat; Havana's denial; the Miami Herald oil-resale claim; civilian harm only as officials state it).
- Guard rails kept: no claim that most Cubans on the island support the strike (we show Miami celebrating, CNN on fear of reprisals, and AFP's account of panic and defiance in Havana); no invented uprising; the history the US is criticised for is not hidden (Bay of Pigs, the embargo, Guantánamo; Platt, the occupations and US support for Batista are the core of episode 2, teased at the end); no gloating, slurs or dehumanising language (interviewees' slurs not repeated); "regime" replaced by "government"/"dictatorship" (loaded-word lint).

## 1. ANGLE
On 28 Dec 2026 US jets struck a naval shipyard in Havana, and Cuba cut diplomatic ties. Most viewers in the US/UK/Canada/Australia know the headline, not the country. The episode starts from one kitchen in a blackout, then explains the strike, daily life (20-hour blackouts, a $9 monthly wage, a month's pay for a carton of eggs), the economy's 12% collapse and the oil cut-off, the 2021 protests and a record 1,360 political prisoners, the biggest exodus in Cuban history, why Little Havana celebrated and why many there were afraid to speak, the 65-year roots of US–Cuban mistrust, and what could happen next.

## 2. TITLES
1. What's Happening in Cuba? The Crisis Behind the U.S. Strike — **main**
2. Cuba Is in Crisis. How Did It Get This Bad? — **A/B test B**
3. Inside Cuba's Crisis: Blackouts, Prisoners, a U.S. Strike — spare
"Why Cuba Is Facing Its Biggest Crisis in Decades" was not used: CEPAL's −11.5% (2026, worse than 2020) and CFR's "unprecedented" exodus support parts of it, but not "biggest crisis" as a whole.

## 3. HOOK (variants and playbook checks)
| | Variant | Concrete first sentence/frame | Hook in 3 s | Strike lands in 15 s (title promise) | Honest payoff promise | Not generic | Verdict |
|---|---|---|---|---|---|---|---|
| A | Human image → strike → open loop: "A kitchen in Havana. Twelve hours without power. A family cooks rice by phone light. Then, before dawn, the windows shake. US jets have hit a naval shipyard in the port. But this crisis didn't start with a bomb. So how did Cuba get this bad?" | ✔ | ✔ | ✔ (~10 s) | ✔ paid in Parts 2–4 | ✔ | **Chosen** |
| B | News-first: "Before dawn on Monday, US jets bombed a shipyard in Havana. Hours later, Cuba threw out America's diplomats…" | ✔ | ✔ | ✔ | ✔ | ✘ every news channel opens this way | strong, generic |
| C | Number-first: "Nine dollars. That's a month's state wage in Cuba…" | ✔ | ✔ | ✘ (strike after ~20 s) | ✔ | ✔ | title's promise lands late |
Viewer sees (A): AI kitchen by phone light (labelled illustration) → AI dark street → channel map pinning the Havana shipyard → re-hook "So how did Cuba get this bad?" → "If you're watching from Havana tonight, this is for you" → host stance → payoff promise (why Miami was afraid to speak) → chapter map.
Hook type: vivid-moment. Note: "twelve hours" is illustrative, within HRW's documented "up to 20 hours".

## 4. VIDEO.YAML
`video.yaml` is the source of truth (generated by `/workspace/work/cuba/ep1/build.py` + `assemble.py`): 105 beats, 1,734 words, ~12:36 at 150 wpm, style viral-v2, theme mazda-media, `youtube.political: true`. Lint: 0 errors, 0 warnings, 13 info (pacing notes).

## 4b. RETENTION MAP
See `retention-map.txt` (open loop at 0:18, direct address 0:22, payoff promise 0:35 → paid 8:34, re-hooks at each chapter end, subscribe nudge beat 53 ≈ 5:50 = 46%, kitchen callback 11:47, comment question 12:16, next-episode loop 12:21).
Known gap: no re-hook card between 0:35 and 2:26 — Part 1 is a fast news run (timeline, map reveals, the drone claim vs AP's caveat, the 94-mile map) that carries itself.

## 5. IMAGES
78 distinct files: 65 real public-domain / CC photos (Wikimedia Commons, US government, NARA/LOC), 1 public-domain document render (Proclamation 3447), 4 channel-drawn Natural Earth maps, 2 channel cards (next-episode card; the Congress episode thumbnail), 6 AI illustrations for symbolic beats only (kitchen, dark street, phone, cell, envelopes, apple) — never presented as photos of real events, no AI image of the strike or of real people. Credits: `img/LICENSES.md`; prompts: `image-prompts.txt`.

## 6. THUMBNAIL
- CONCEPT: real CC photo of El Capitolio over Havana (Nigel Pacquette, CC BY-SA 3.0), graded dark navy; a large Cuba outline in muted red from Natural Earth data; big white/red text. No faces, no explosions. Composition: architecture.
- TEXT: CUBA IN CRISIS
- FILE: thumbnail.jpg (1280×720), checked visually.

## 7. DESCRIPTION / TAGS / PINNED COMMENT / SHORTS
In `video.yaml` → `youtube` and `metadata.json` (description with chapters, sources, the point-of-view line and the AI-image disclosure; 15 tags; pinned comment "What do you think comes next for Cuba: talks, more pressure, or more strikes? And if you have family on the island, how are they?"; three Shorts: beats 1–5, 32–34, 50–52).

## 8. END SCREEN
Beat 103 comment question → beat 104 next-episode teaser (Adams's 1823 "apple" letter) → beat 105 `end_screen` "Subscribe so you don't miss it" with the next-title card ("Why Cuba Has Mattered to America's Security for 200 Years") and "Can Congress Stop Trump's War?". Until episode 2 is published, link the Congress episode in both slots.

## 9. AUTHENTICITY NOTES (conscious choices)
- No "I'm Dariush, and this is Mazda Podcast" sign-on: the viral-v2 template episodes (galileo, can-congress) don't use one; add it after beat 6 if the owner wants it.
- Host opinion on modern politics: owner's explicit instruction for this episode (see §0).
- Originality: `ORIGINALITY-AUDIT.md`. No checklist guarantees monetisation.
