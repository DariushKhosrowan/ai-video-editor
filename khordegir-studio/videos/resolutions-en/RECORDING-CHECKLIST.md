# The 4,000-Year-Old Promise You'll Break in January (English Convey, history): recording checklist

Presenter is **hidden** (voice-only): you record **narration only**, the deck plays the visuals.
Open: `cd khordegir-studio && python3 -m khordegir live videos/resolutions-en`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a 2nd screen or phone. **One key = next beat** (Right / Space / PageDown). `F` = flag a slip, then re-record that beat from the take menu.
Paper copy: `script.md` (same text, with timestamps).

## Before you hit Record
- [ ] Re-run `python3 process/gen_en.py` if you edited `process/beats.py`, then `python3 -m khordegir lint videos/resolutions-en` (must stay 0 errors / 0 warnings).
- [ ] Mic 15–20 cm, pop filter, quiet room; 10 s of room tone at the start.
- [ ] Studio → Record → Podcast voice ON, or record dry and run `enhance-voice` after.
- [ ] Read the hook (beats 1–5) out loud twice as a warm-up.
- [ ] Prompter: font large, mirror OFF, **LTR** (theme `english-convey`).

## Pace and delivery
- Target **~145 wpm** (1,425 words ≈ 9:50). Beats 1–6 should take 40–50 s.
- Press Next on the **last word** of each beat.
- `(pause)` = a full 1.5 s silence (beat 4, after "an enemy will rise"). Don't fill it.
- Conversational storyteller, not "announcer". Contractions as written.
- Years: "one fifty-three B.C.", "forty-six B.C.", "forty-five B.C.", "thirteen twelve", "fourteen fifty-four", "fifteen eighty-two", "sixteen hundred", "sixteen forty-two / sixteen forty-three", "sixteen seventy-one", "seventeen thirty-one / thirty-two", "seventeen fifty-one / fifty-two", "seventeen fifty-five", "eighteen oh-two", "eighteen thirteen", "nineteen thirty-seven", "twenty twenty-seven". "1699 slash 1700" = "sixteen ninety-nine slash seventeen hundred".
- Names: Akitu (AH-kee-too) · Marduk (MAR-dook) · Nisannu (nee-SAH-noo) · Enuma Elish (eh-NOO-mah EH-lish) · Janus (JAY-nus) · Sosigenes (so-SIJ-ih-neez) · Ovid (OV-id) · Fasti (FAS-tee) · Lille ("leel") · Philip the Good · Constantinople · Gregory the Thirteenth · Spitalfields (SPIT-ul-feelds) · Anne Halkett (HAL-kit) · Walker's Hibernian (hy-BUR-nee-un) · Eckart Frahm ("frahm") · Strava (STRAH-vuh).
- Quotes (beats 4, 27, 55, 62, 63): slightly slower, "reading the document" voice. Beat 62 (the physicians' fees) with a smile.
- The busts (13, 32, 58, 68): set up like gossip, then the verdict flat and firm.

## Energy map
| Beats | Section | Energy |
|---|---|---|
| 1–4 | Hook: the slap | **8/10**, tense, short; drop to near-whisper on "if his tears flow" |
| 5–6 | Promise + route | curious, direct; 6/10 |
| 7–16 | Babylon | 6/10 storyteller; honest and calm on the caveats (13–15); lean in on "two faces" (16) |
| 17–29 | Rome | 7/10; snap on "But here's the twist" (20); amused on "cash is sweeter" (28) |
| 30–40 | Knights | 7→8/10; warm subscribe (30); enjoy "giant pie" (36); dry on "Very relatable" (39) |
| 41–52 | 1582–1752 | 7/10, puzzle-solving; land "282 days" and Washington (47–48) |
| 53–66 | Chapels to newspapers | 6→8/10; "Listen to this" (63) then "sound familiar?" (64) with a grin |
| 67–76 | The numbers | 6/10, brisk and fair; no lecturing |
| 77–80 | Ending | warm; genuine comment ask (79); upbeat end screen (80) |

## After the take
- [ ] Studio → Export → Finish last take (`khordegir finish <take>.webm`, or `--rerender` for crisp slides on your timings).
- [ ] Check: hook ≤ 40 s, total 9–11 min (if long, cut beats 9, 23, 51, 74 first).
- [ ] `python3 -m khordegir reel videos/resolutions-en --cues-only` (cue sheet).
- [ ] Shorts: beats 1–5, 34–39, 43–49 (PLAN §7).
- [ ] Thumbnail A for launch; Test & compare with B, then C.
- [ ] Description: re-time chapters from the real take; paste sources + the image credit block from `img/LICENSES.md` (CC BY / CC BY-SA credits are required).
- [ ] End-screen element → the Christmas episode.
- [ ] Do **not** merge to master until approved.
