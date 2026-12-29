# Banned & Backfired: Tobacco (English channel): recording checklist

Presenter is **hidden** (voice-only): you record **narration only**, the deck plays the visuals.
Open: `cd khordegir-studio && python3 -m khordegir live videos/banned-tobacco-en`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a 2nd screen or phone. **One key = next beat** (Right / Space / PageDown). `F` = flag a slip, then re-record that beat from the take menu.
Paper copy: `script.md` (same text, with timestamps).

## Before you hit Record
- [ ] Re-run `python3 process/gen_en.py` if you edited `process/beats.py`, then `python3 -m khordegir lint videos/banned-tobacco-en` (must stay 0 errors / 0 warnings).
- [ ] **Publish-day check (do this on the day you record):** open https://www.legislation.gov.uk/ukpga/2026/18 and the LGA FAQ; confirm the 1 January 2027 date and the "born on or after 1 January 2009" cutoff have not changed.
- [ ] Mic 15–20 cm, pop filter, quiet room; 10 s of room tone at the start.
- [ ] Studio → Record → Podcast voice ON, or record dry and run `enhance-voice` after.
- [ ] Read the hook (beats 1–5) out loud twice as a warm-up.
- [ ] Prompter: font large, mirror OFF, **LTR** (theme `english-convey`).

## Pace and delivery
- Target **~145 wpm** (~1,490 words ≈ 10:15). Beats 1–5 should take 35–40 s; the roadmap (6) ends by ~0:50.
- Want it shorter? Drop beats **33** (disguise legend), **47** (tobacco as currency), **36** (Japan): ≈ 28 s.
- Press Next on the **last word** of each beat.
- `(pause)` = a full 1.5 s silence (beat 4, after "surprising way."). Don't fill it.
- Tone: curious storyteller, serious about the subject, a little wry about the rulers. **Beat 48 (slavery): slow, plain, no wryness.** No moralising about smokers: the video is about history and policy.
- Dates: "sixteen oh four", "sixteen twenty-four", "sixteen thirty-three", "sixteen thirty-four", "sixteen twelve", "sixteen seventeen", "sixteen thirty-eight", "sixteen eighty-two", "eighteen eighty-one", "nineteen fifty", "two thousand and four", "two thousand and seven", "the first of January twenty twenty-seven", "twenty twenty-four".
- Names: Bartolomé de las **Casas** (LAH-sahs) · Jean **Nicot** (nee-KOH) · Nicolás **Monardes** (mo-NAR-des) · **Barnabe Rych** (rich) · **Murad** (moo-RAHD) the Fourth · **Ibrahim** · Tsar **Michael** (Mikhail) · **Jahangir** (juh-HAHN-geer) · **Hispaniola** · Pope **Urban** the Eighth · James **Bonsack** · Richard **Doll** · al-**Nabulsi** (nah-BOOL-see) · **Malé** (MAH-lay) · **Chesapeake** (CHESS-uh-peek) · **Muscovy**.
- Quotes (beat 18 James; beat 42 al-Nabulsi): read slightly slower, a touch formal.
- Hedges are part of the script, lean on them: "reportedly" (14, 31), "claimed" (11, 23, 41), "Later accounts say" (32), "I couldn't find that in a reliable early source, so treat it as legend" (33), "Foreign visitors reported" (35), "a writer of the time says" (40), "Historians link" (48), "Honestly, nobody knows yet" (76).

## Energy map
| Beats | Section | Energy |
|---|---|---|
| 1–5 | Hook | **8/10**, close to the mic; drop for the pause at 4 |
| 6 | Roadmap | 6/10, light |
| 7–16 | The herb | 6/10, storytelling; quiz at 15 is playful |
| 17–28 | King James | 7/10, wry; the 40× tax and the monopoly twist (25) land with a smile |
| 29–39 | Sultan, tsar, emperor | 7/10, darker; beat 33 (legend) a raised eyebrow; beat 34 irony |
| 40–50 | Backfire | 7/10; beat 45 "Banned. Then taxed." crisp; 48 serious |
| 51–58 | The machine | 6/10, brisk |
| 59–69 | Evidence | 6/10, clear and neutral |
| 70–80 | Birthday rule | 7–8/10; 71 (the U-turn) is the payoff; 74 quiz; 77 the thoughtful conclusion; 79–80 warm close |

## After recording
- [ ] Re-time chapters from the real take and paste them in the description (PLAN.md §5).
- [ ] Paste the image credit block from `img/LICENSES.md`.
- [ ] Add the on-screen note "UK law as of December 2026" if you publish after any change to the Act.
- [ ] Pinned comment from PLAN.md §7. Don't merge the branch; the user decides when.
