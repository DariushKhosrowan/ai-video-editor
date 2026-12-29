# Diabetes Was a Death Sentence. Then Came the $1 Patent (English Convey): recording checklist

Presenter is **hidden** (voice only): you record **narration only**, and the deck plays the visuals.
Open: `cd khordegir-studio && python3 -m khordegir live videos/insulin-en`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a 2nd screen or phone. **One key = next beat** (Right / Space / PageDown). `F` = flag a beat to retake.
Paper copy: `script.md` (same text, with timestamps).

## Before you hit Record
- [ ] Re-run `python3 process/gen_en.py` if you edited `process/beats.py`, then `python3 -m khordegir lint videos/insulin-en` (must stay 0 errors / 0 warnings).
- [ ] Mic 15–20 cm, pop filter, quiet room; 10 s of room tone at the start.
- [ ] Studio → Record → Podcast voice ON, or record dry and run `enhance-voice` after.
- [ ] Read the hook (beats 1–6) out loud twice as a warm-up.
- [ ] Prompter: large font, mirror OFF, **LTR** (theme `english-convey`).
- [ ] If Chromium fails to start (missing system libs): `sudo python3 -m playwright install-deps chromium`.
- [ ] Record by **Wed 6 Jan 2027** so the video can be uploaded and scheduled by Fri 8 Jan for **Mon 11 Jan 2027, 15:00 UTC** (the 105th anniversary).
- [ ] Quick news check the day before publishing (WHO / insulin price / supply headlines). If a big new insulin story breaks, consider one updated line in beats 77–79 only; everything else is history.

## Pace and delivery
- Target **~145 wpm** (1,439 words ≈ 9:58 at 145 wpm; 10:17 on the lint clock). Beats 1–6 should take ≤ 40 s.
- Press Next on the **last word** of each beat.
- `(pause)` = a full 1.5 s silence (beat 5, after "no evidence behind it."). Don't fill it.
- Tone: a medical detective story, warm and a little wry; respectful about the patients (children who were starving). Never jokey about diabetes itself.
- Beat 11 "Yes. He tasted it." — deadpan, small smile.
- Beat 24 (the note): read it slowly like a scribbled note, and stress the misspelling: "DIE-uh-BEE-tus". Beat 25 lands the joke.
- Beat 35 (true or false): genuine quiz voice, 3-second count, then "False."
- Beats 46–47 (the lab fight / cartoon): fun, but say "goes for him" and "has to hold him back" — no ad-libbed punches.
- Beat 48 is the emotional peak: slow down on "brighter, more active… felt stronger". Beat 49 quiet, firm.
- Beat 56: read Teddy's letter with a smile ("I am a fat boy now and I feel fine").
- Beats 66–69 (the quote): calm, fair. Say "no evidence he said it" / "likeliest origin" — never "it's fake" or "he never said it".
- Beats 64, 70–72: it's the **patent**, one dollar **each**. Don't say "they sold insulin for a dollar".
- Beats 75–79: neutral, factual tone on prices and access; no political ad-libs.
- Numbers: "sixty-five pounds"; "fifteen hundred BC"; "sixteen seventy-five"; "eighteen eighty-nine"; "dog four-ten"; "dog thirty-three"; "dog four-oh-eight" (on screen); "forty-two thousand"; "five thousand seven hundred dollars"; "nineteen fifty-nine".
- Names: Banting (BAN-ting) · Macleod (muh-CLOWD) · Collip (KOL-ip) · Leonard Thompson · Moses Barron · acini (AS-ih-nye) · islets (EYE-lets) · mellitus (muh-LYE-tus) · Thomas Willis · Elizabeth Hughes · Teddy Ryder · Michael Bliss.

## Energy map
| Beats | Section | Energy |
|---|---|---|
| 1–4 | Hook: Toronto, the dying boy, the muck, the dollar | **7/10**, tight, urgent |
| 5–6 | Promise + question | lift on "no evidence behind it", SILENCE, then direct |
| 7 | Roadmap | 6/10, light |
| 8–18 | The death sentence | 6/10; wry on 10–11; sombre 12–15; build to "unlikely man" (18) |
| 19–29 | The 2 a.m. idea | 7/10; subscribe line (19) warm, not salesy; note + joke 24–25 |
| 30–39 | The dogs | 7/10; win on 33; quiz 35; tension 37–39 |
| 40–50 | The first needle | 6→9/10; failure (43), fight (46–47), triumph (48–49) |
| 51–62 | The miracle year | 7/10, joyful 53–58; edge on the Nobel row 60–61 |
| 63–73 | The one-dollar patent | 7→8/10, the twist; careful on 66–69 |
| 74–81 | 105 years later | 6/10, steady; warm on the Flame of Hope (81) |
| 82–84 | Wrap | 7→8/10; comment ask (83); upbeat sign-off (84) |

## After the take
- [ ] Studio → Export → Finish last take (`khordegir finish <take>.webm`, or `--rerender` for crisp slides on your timings).
- [ ] Check: hook ≤ 40 s, total 9–10 min (if long, cut beats 11, 57, 67 first: ≈ 15 s).
- [ ] `python3 -m khordegir reel videos/insulin-en --cues-only` (cue sheet).
- [ ] Shorts: beats 23–25, 35–36, 66–69 (PLAN §7).
- [ ] Thumbnail A for launch; Test & compare with B (+ title #3), then C (+ title #4).
- [ ] Description: re-time chapters from the real take; paste sources + the credit block from `img/LICENSES.md` (CC BY / BY-SA images need attribution).
- [ ] End-screen element → Banned & Backfired: Coffee.
- [ ] Publish **Mon 11 Jan 2027, 15:00 UTC** (18:30 Tehran).
- [ ] Do **not** merge to master until approved.
