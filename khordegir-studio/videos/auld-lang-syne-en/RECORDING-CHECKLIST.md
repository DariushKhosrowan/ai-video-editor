# Auld Lang Syne (English channel): recording checklist

Presenter is **hidden** (voice-only): you record **narration only**, the deck plays the visuals.
Open: `cd khordegir-studio && python3 -m khordegir live videos/auld-lang-syne-en`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a 2nd screen or phone. **One key = next beat** (Right / Space / PageDown). `F` = flag a slip, then re-record that beat from the take menu.
Paper copy: `script.md` (same text, with timestamps).

## Before you hit Record
- [ ] Re-run `python3 process/gen_en.py` if you edited `process/beats.py`, then `python3 -m khordegir lint videos/auld-lang-syne-en` (must stay 0 errors / 0 warnings).
- [ ] Mic 15–20 cm, pop filter, quiet room; 10 s of room tone at the start.
- [ ] Studio → Record → Podcast voice ON, or record dry and run `enhance-voice` after.
- [ ] Read the hook (beats 1–5) out loud twice as a warm-up.
- [ ] Prompter: font large, mirror OFF, **LTR** (theme `english-convey`).

## Pace and delivery
- Target **~145 wpm** (~1,495 words ≈ 10:20). Beats 1–5 should take 35–40 s; the roadmap (6) ends by ~0:50.
- Want it shorter? Drop beats **14** (Ramsay), **38** (the Queen) and **65** (China): ≈ 25 s, no fact or loop lost.
- Press Next on the **last word** of each beat.
- `(pause)` = a full 1.5 s silence (beat 4, after "paid for it."). Don't fill it.
- Tone: curious storyteller, warm, a little wry (the cigar and Malaga beats). Contractions as written.
- Dates: "seventeen eighty-eight", "seventeen eleven", "seventeen ninety-nine", "nineteen twenty-nine", "eighteen ninety", "June thirtieth, nineteen ninety-seven".
- Names and Scots words: Burns · Mrs **Dunlop** (DUN-lup) · Sir Robert **Aytoun** (AY-tun) · Allan Ramsay · George Thomson · Haydn (HY-dn) · Beethoven (BAY-toh-ven) · **Hogmanay** (hog-muh-NAY) · **auld lang syne** (AWLD lang SYNE, with an S) · **strathspey** (strath-SPAY) · Lombardo (lom-BAR-doh) · Sir Edward **Hulse** (hulse) · Chris Patten · Luther Whiting Mason · **Hotaru no Hikari** (ho-TAH-roo no hee-KAH-ree) · **Kōhaku Uta Gassen** (KOH-hah-koo OO-tah GAHS-sen) · **Malaga** (MAL-uh-guh) · "waught" (wawcht).
- Quotes (beats 9, 52, 76) and the Scotsman line (33): read slightly slower, a touch formal. Beat 16 (Malaga) is a twist: small smile, then let it land. Beat 23 ("three years after Burns was dead") is the tune payoff.
- Hedges are part of the script, lean on them: "thought to have written" (12), "Scholars think… they still debate it" (21), "Experts suspect" (26), "Nobody knows" (27), "The story goes" (42), "By his account" (53), "reportedly" (55), "another theory" (47), "some papers" (38).

## Energy map
| Beats | Section | Energy |
|---|---|---|
| 1–5 | Hook | **8/10**, curious and close to the mic; drop for the pause at 4 |
| 6 | Roadmap | 6/10, light |
| 7–18 | An old song, written down | 6→7/10; relish the twist on 16; snap the quiz on "False," (17) |
| 19–29 | The tune that came late | 7/10, "Here's the twist I promised" (19) is a reveal; document voice on 21 |
| 30–39 | Hogmanay to New York | 6–7/10, playful on 35–38 (the arm-crossing) |
| 40–50 | The Canadian who owned midnight | 7/10; wry on 45 (cigars); intrigue on 47–48 |
| 51–59 | The song of truces | 6/10, quieter and respectful on 51–53; steady on 54–56 |
| 60–69 | Conquered the world | 7/10, bright; light humour on 62 ("closing time, Japan-style") |
| 70–80 | What it actually means | warm and reflective; quiz snap on 75; genuine comment ask (79); upbeat tease (80) |

## After the take
- [ ] Studio → Export → Finish last take (`khordegir finish <take>.webm`, or `--rerender` for crisp slides on your timings).
- [ ] Check: hook ≤ 40 s, total 9–11 min.
- [ ] `python3 -m khordegir reel videos/auld-lang-syne-en --cues-only` (cue sheet).
- [ ] Shorts: beats 12–16, 35–37, 40–46 (PLAN §8).
- [ ] Thumbnail A for launch; Test & compare with B, then C.
- [ ] Description: re-time chapters from the real take; paste sources + the **image credit block** from `img/LICENSES.md` (required for the CC photos).
- [ ] Publish **Wed 30 Dec 2026, 16:00 GMT** (PLAN §9); re-promote on Burns Night, Mon 25 Jan 2027.
- [ ] Do **not** merge to master until approved.
