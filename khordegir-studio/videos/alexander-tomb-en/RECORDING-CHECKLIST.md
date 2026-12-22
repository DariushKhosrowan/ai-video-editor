# Where Is Alexander the Great's Body? (English Convey): recording checklist

Presenter is **hidden** (voice only): you record **narration only**, and the deck plays the visuals.
Open: `cd khordegir-studio && python3 -m khordegir live videos/alexander-tomb-en`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a 2nd screen or phone. **One key = next beat** (Right / Space / PageDown). `F` = flag a slip, then re-record that beat from the take menu.
Paper copy: `script.md` (same text, with timestamps).

## Before you hit Record
- [ ] Re-run `python3 process/gen_en.py` if you edited `process/beats.py`, then `python3 -m khordegir lint videos/alexander-tomb-en` (must stay 0 errors / 0 warnings).
- [ ] Mic 15–20 cm, pop filter, quiet room; 10 s of room tone at the start.
- [ ] Studio → Record → Podcast voice ON, or record dry and run `enhance-voice` after.
- [ ] Read the hook (beats 1–6) out loud twice as a warm-up.
- [ ] Prompter: large font, mirror OFF, **LTR** (theme `english-convey`).
- [ ] If Chromium fails to start (missing system libs): `sudo python3 -m playwright install-deps chromium`.
- [ ] Record by **Wed 30 Dec 2026** so the video can be uploaded and scheduled for Sun 3 Jan 2027, 17:00 GMT (and Short 1 can go out Thu 31 Dec).
- [ ] Quick news check the day before publishing: has Egypt's ministry confirmed or rejected the Shallalat identification? If yes, re-record beats 75–76 (one line each) to match.

## Pace and delivery
- Target **~145–150 wpm** (1,433 words ≈ 9:53 at 145 wpm; 10:11 on the lint clock). Beats 1–7 should take 40–50 s.
- Press Next on the **last word** of each beat.
- `(pause)` = a full 1.5 s silence (beat 5, after "a church in Venice."). Don't fill it.
- Tone: a detective story, curious and a little wry, never mocking the researchers. Sceptical lines (11, 50, 65, 75) are calm and fair, not sneering.
- Quotes (beats 33, 40, 53): plainer "reading the record" voice. 33 "I wished to see a king, not corpses." — dry, imperial. 40 (Chrysostom) — a preacher's rhetorical question, slower. 53 (Cartledge, "His guess? A shark.") — let the joke land with a small beat before "A shark."
- Beat 32: "Then he touches the body." (beat) "And, says the historian Cassius Dio, a piece of the nose breaks off." Keep "says Cassius Dio" — it's reported, not certain.
- Beat 58: "The Venetian legend says…" — the word *legend* matters; don't drop it.
- Beats 59–65: keep "argues", "his idea", "a theory, not a finding". Don't ad-lib "Alexander IS in Venice".
- Beats 70–76: never say "she found the tomb"; it's "she says / her verdict". Beat 75 "No body. No name." — two short punches.
- Numbers: "three twenty-three BC"; "thirty-two"; "sixty-four mules"; "forty-eight BC"; "thirty BC"; "AD two hundred"; "two fifteen" (beat 36: "In two fifteen") ; "the year four hundred"; "a hundred and forty"; "eighteen fifty", "eighteen seventy-nine", "eighteen eighty-eight"; "nineteen ninety-five"; "twenty fourteen"; "eight twenty-eight"; "nineteen sixty"; "two thousand and nine"; "November twenty twenty-six"; "forty-one metres by thirty-seven"; "more than a thousand miles".
- Names: Ptolemy (TOL-uh-mee) · Perdiccas (per-DIK-us) · Roxana (rok-SAH-nuh) · Siwa (SEE-wah) · Ammon (AM-un) · Pausanias (paw-SAY-nee-us) · Sema (SEE-muh) / Soma (SOH-muh) · Strabo (STRAY-boh) · Octavian (ok-TAY-vee-un) · Cassius Dio (KASH-us DEE-oh) · Caligula (kuh-LIG-yoo-luh) · Suetonius (swee-TOH-nee-us) · Septimius Severus (sep-TIM-ee-us seh-VEER-us) · Caracalla (kar-uh-KAL-uh) · John Chrysostom (KRIS-us-tum) · Leo Africanus (af-ri-KAH-nus) · Nabi Daniel (NAH-bee DAN-yel) · Ambroise Schilizzi (ahm-BRWAHZ ski-LEET-see) · Heinrich Schliemann (HINE-rikh SHLEE-mahn) · Liana Souvaltzi (lee-AH-nuh soo-VAHLT-zee) · Amphipolis (am-FIP-uh-lis) · Hephaestion (heh-FEES-tee-on) · Paul Cartledge (KART-lij) · Andrew Chugg (CHUG) · Nectanebo (nek-tuh-NEE-boh) · Shallalat (shah-lah-LAHT) · Calliope Limneos-Papakosta (kuh-LY-uh-pee LIM-nee-os pa-pa-KOS-tuh) · Robert Bianchi (bee-AHN-kee).

## Energy map
| Beats | Section | Energy |
|---|---|---|
| 1–4 | Hook: Babylon, the fight, the nose, the vanishing | **7/10**, tight, intriguing |
| 5–6 | Promise + question | lift on "a church in Venice", SILENCE, then direct |
| 7 | Roadmap | 6/10, light |
| 8–19 | The heist | 6→7/10; wry on 10–11; build to "one man is waiting" (15) |
| 20–27 | The golden coffin | 6/10; subscribe line (20) warm, not salesy; "Even to touch him" (27) leans in |
| 28–37 | The visitors | 7/10, storytelling; fun on 32–34; quiet on 37 |
| 38–44 | The vanishing | 6/10, slower, mysterious |
| 45–54 | The suspects | 7/10, investigative; quiz voice (51); shark joke (53); "the strangest" (54) |
| 55–66 | The Venice theory | 7→8/10, the twist; careful on 59–65 |
| 67–76 | The park | 7/10, news energy, then fair scepticism |
| 77–81 | Wrap | 6→8/10; warm comment ask (80); upbeat sign-off (81) |

## After the take
- [ ] Studio → Export → Finish last take (`khordegir finish <take>.webm`, or `--rerender` for crisp slides on your timings).
- [ ] Check: hook ≤ 40 s, total 9–10 min (if long, cut beats 11, 48, 76 first: ≈ 20 s).
- [ ] `python3 -m khordegir reel videos/alexander-tomb-en --cues-only` (cue sheet).
- [ ] Shorts: beats 30–33, 56–58 + 61–63, and 70–75 (PLAN §7).
- [ ] Thumbnail A for launch; Test & compare with B (+ title #2), then C (+ title #3).
- [ ] Description: re-time chapters from the real take; paste sources + the credit block from `img/LICENSES.md` (7 CC BY / BY-SA photos need attribution).
- [ ] End-screen element → Banned & Backfired: Coffee (published 29 Dec).
- [ ] Publish **Sun 3 Jan 2027, 17:00 GMT** (20:30 Tehran).
- [ ] Do **not** merge to master until approved.
