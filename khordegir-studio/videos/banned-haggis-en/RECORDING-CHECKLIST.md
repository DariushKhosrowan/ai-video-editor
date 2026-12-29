# Why America Banned Haggis (English Convey): recording checklist

Presenter is **hidden** (voice only): you record **narration only**, and the deck plays the visuals.
Open: `cd khordegir-studio && python3 -m khordegir live videos/banned-haggis-en`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a 2nd screen or phone. **One key = next beat** (Right / Space / PageDown). `F` = flag a beat to retake.
Paper copy: `script.md` (same text, with timestamps).

## Before you hit Record
- [ ] Re-run `python3 process/gen_en.py` if you edited `process/beats.py`, then `python3 -m khordegir lint videos/banned-haggis-en` (must stay 0 errors / 0 warnings).
- [ ] Mic 15–20 cm, pop filter, quiet room; 10 s of room tone at the start.
- [ ] Studio → Record → Podcast voice ON, or record dry and run `enhance-voice` after.
- [ ] Read the hook (beats 1–5, ≈ 38 s) out loud twice as a warm-up. Beat 1 must open on "Boston, June 2026."
- [ ] Prompter: large font, mirror OFF, **LTR** (theme `english-convey`).
- [ ] If Chromium fails to start (missing system libs): `sudo python3 -m playwright install-deps chromium`.
- [ ] Record by **Fri 15 Jan 2027** so the video can be uploaded and scheduled by Mon 18 Jan for **Thu 21 Jan 2027, 17:00 GMT** (four days before Burns Night, Mon 25 Jan).
- [ ] News check the day before publishing: search "haggis ban USDA" / "haggis legal". If the USDA rule or petition status has changed, rewrite beats 67–69 and 78 only (and FACT-AUDIT H47); everything else is history.

## Pace and delivery
- Target **~145 wpm** (1,386 words ≈ 9:36 at 145 wpm; 9:52 on the lint clock).
- Press Next on the **last word** of each beat.
- "(pause)" in beat 4 = a deliberate 1.5 s silence after the promise.
- Tone: amused, curious, never mocking Scotland or the dish. The wild haggis (13–15) and haggis hurling (74–76) are jokes: let the smile into the voice.

## Pronunciation
- haggis **HAG-iss** · neeps and tatties **neeps / TAT-eez** · Burns **Burnz** (Rabbie Burns)
- "Fair fa' your honest, sonsie face" → **fair FAW yer ON-ist, SON-see face** · "puddin-race" **PUD-in race** · "Gie her a haggis" **GEE her a HAG-iss**
- *Liber Cure Cocorum*: not spoken. "For hagese" → **for HAG-eez**
- Gervase Markham **JER-vis MAR-kum** · Clarissa Dickson Wright · Greenock **GREEN-ock** · Dunseath **dun-SEETH**
- Caledonian Mercury **kal-ih-DOH-nee-un** · Larousse Gastronomique **la-ROOSS gas-tro-no-MEEK**
- Maura Healey **MOR-uh HEE-lee** · Perthshire **PERTH-sher**

## Accuracy guard-rails (do not ad-lib these)
- Healey's order was a **joke** (say it); no law changed.
- 357 million is the campaign's **claimed** reach.
- The 1747 date is **Catherine Brown's** claim; Dunbar (early 1500s) comes first in the script on purpose.
- Wild-haggis survey: "according to **one** survey" (commissioned by a haggis maker).
- Haggis hurling: Dunseath **said** he invented it as a joke.

## After recording
- [ ] Export, check audio peaks (-1 dBTP) and loudness (~-14 LUFS).
- [ ] Upload with title 1 + thumbnail A (`thumbnails/thumb-A-banned-since-1971.png`); set up A/B with thumbnail B or C if available.
- [ ] Paste description, chapters, tags and pinned comment from `PLAN.md`; add image credits (img/LICENSES.md).
- [ ] End screen → Banned & Backfired: Coffee.
- [ ] Community posts: Sat 19 Dec 2026 (240 years of the poem) and Mon 25 Jan 2027 (Burns Night).
