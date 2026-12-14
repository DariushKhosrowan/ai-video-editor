# The Emu War (English Convey): recording checklist

Presenter is **hidden** (voice only): you record **narration only**, and the deck plays the visuals.
Open: `cd khordegir-studio && python3 -m khordegir live videos/emu-war-en`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a 2nd screen or phone. **One key = next beat** (Right / Space / PageDown). `F` = flag a beat to retake.
Paper copy: `script.md` (same text, with timestamps).

## Before you hit Record
- [ ] Re-run `python3 process/gen_en.py` if you edited `process/beats.py`, then `python3 -m khordegir lint videos/emu-war-en` (must stay 0 errors / 0 warnings).
- [ ] Mic 15–20 cm, pop filter, quiet room; 10 s of room tone at the start.
- [ ] Studio → Record → Podcast voice ON, or record dry and run `enhance-voice` after.
- [ ] Read the hook (beats 1–5, ≈ 37 s) out loud twice as a warm-up. Beat 1 must open on "Western Australia, November 2nd, 1932."
- [ ] Prompter: large font, mirror OFF, **LTR** (theme `english-convey`).
- [ ] If Chromium fails to start (missing system libs): `sudo python3 -m playwright install-deps chromium`.
- [ ] Record by **Mon 18 Jan 2027**, upload and schedule by Wed 20 Jan for **Sun 24 Jan 2027, 17:00 GMT** (Australia Day week; Australia Day is Tue 26 Jan).
- [ ] News check the day before publishing: search "Great Emu War film" (the Cleese film was reported as "filming in 2027"; if it has started, update beat 73 and FACT-AUDIT E40).

## Pace and delivery
- Target **~145 wpm** (1,339 words ≈ 9:15 at 145 wpm; 9:36 on the lint clock).
- Press Next on the **last word** of each beat.
- "(pause)" in beat 4 = a deliberate 1.5 s silence after the promise.
- Tone: amused and curious in chapters 1–6, steadier in 7–8 (real farmers, real birds). Never mock Australia or the veterans.

## Pronunciation
- emu **EE-myoo** · Campion **KAM-pee-un** · Merredin **MERR-uh-din** · Walgoolan **wal-GOO-lun**
- Meredith **MERR-uh-dith** · O'Halloran **oh-HAL-uh-run** · Serventy **ser-VEN-tee** · Coolgardie **kool-GAR-dee**
- Pearce **PEERSS** · Joseph Lyons **LY-unz** · Lewis gun **LOO-iss**

## Accuracy guard-rails (do not ad-lib these)
- It was **not formally declared**: the press called it a war. Don't say "Australia declared war".
- Kill counts are **estimates/claims**: "Nobody agrees", "claimed", "likely very inflated" (Beyer).
- The "medals for the emus" line is attributed **"as Australian Geographic tells it"**.
- Tax-in-emus story: "two local farmers **tried**" (ABC / Merredin library archive). Don't add that it worked.
- The secession link is **"some believe"** (interpretation, ABC + Wikipedia/Johnson).

## After recording
- [ ] Export, check audio peaks (-1 dBTP) and loudness (~-14 LUFS).
- [ ] Re-time the chapters in PLAN.md from the real take.
- [ ] Upload thumbnail A; set up Test & compare with B and C.
