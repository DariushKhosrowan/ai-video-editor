# Editing on the timeline (trim, split, cut, crop)

The Studio's **Timeline** (Record → Timeline, **T**, or double-click a flag chip) edits the video of the open
recording session before you export it. Nothing is ever deleted from your takes: the edits are stored next to them
in the session file, every edit can be undone, and **Export → Finish** writes exactly what the timeline plays.

## Editing on the timeline

The **Edit** row sits under the preview; the **Clips** lane is the strip of blue blocks under the ruler.

| To do this | Do this | Key |
|---|---|---|
| **Cut off the end of the video** | put the playhead where the video should end, press **Trim end** (on the last clip) | **W** |
| Cut off the start of a clip / of the video | put the playhead where it should start, press **Trim start** | **Q** |
| Trim by dragging | drag the start or end edge of a clip in the Clips lane (the first clip's start and the last clip's end are the whole video's). What follows moves with it | — |
| Split a clip | put the playhead on the spot, press **✂ Split** (the piece after the playhead is selected) | **S** |
| Delete a clip | click it in the Clips lane (or split first), press **🗑 Delete** — the gap closes | **Delete** / **Backspace** |
| Cut a range out of the middle | **[ In** at its start, **Out ]** at its end, then **✂ Cut In–Out** — the gap closes | **I**, **O**, then **X** (or Delete); **Shift+X** clears the marks |
| Crop the picture | **⛶ Crop**: drag the frame or its corners, or type Left / Top / Right / Bottom in pixels of the 1920×1080 frame; Shape: Free, 16:9 (full frame), 9:16 (Shorts / Reels), 1:1, 4:5 | **C** (Esc or Done closes the crop tools) |
| Undo / redo | **↶ Undo** / **↷ Redo** | **Ctrl+Z** (⌘Z) / **Ctrl+Shift+Z** (⌘⇧Z) or **Ctrl+Y** |
| Start over | **Reset edits** (undoable) | — |
| Snapping on / off | the Snap checkboxes; hold **Shift** while dragging for a free position | **N** |

Moving around: click or drag to scrub, **Space** / **K** play-pause, **J** back 2 s and play, **L** play, **← →** one
frame (**Shift** one second), **↑ ↓** beat starts, **, .** pauses in your voice, **Home / End**, **+ / −** or
Ctrl+wheel zoom, **0** fit. Dragged edges and the playhead snap to beat starts, pauses, cuts, marks, flags and the
playhead.

The preview plays the edited video (cut parts are skipped, the crop is shown as it will be exported). The line at the
right of the Edit row says how long the edited video is and whether it is cropped.

### Cut the last part of a video, step by step

1. Record as usual (with **Flags** on, the default — every recording is a session).
2. Press **T** (or ⏱ Timeline) to open the timeline. The playhead starts at the end.
3. Press **Play** (Space) and pause (Space) where the video should end — or drag the playhead there; **← / →** fine-tune
   it by one frame.
4. Press **W** (or **✂⇥ Trim end**). Everything after the playhead is gone; the total time at the top updates.
   Changed your mind? **Ctrl+Z**.
5. Press **Esc** to close the timeline, then **Export → Finish** (or Export… → Export). The finished MP4 ends where
   you cut, with picture and sound in sync.

Dragging the right edge of the last clip to the left in the Clips lane does the same.

### Good to know

- The takes on disk are never changed; only the session file's `edits` entry is. **Reset edits** brings everything back.
- **Record from here** / retakes still work on an edited session: the part you record over is cut at the flag as
  always, clips of dropped parts disappear, and the new take is added whole at the end of the timeline.
- A session edited on the timeline is always exported as the session (also when the Export source says "last take"),
  so the edits are never skipped. Timeline edits take precedence over **Best takes** picks for that session.
- The crop is one rectangle for the whole video. The finished MP4 is exactly the crop's size (even pixels); e.g. the
  9:16 preset gives 606×1080, 1:1 gives 1080×1080. It applies to "as recorded" and "slides re-rendered crisp" exports
  alike; the logo, music, room & echo and channel branding steps work on the cropped picture.
- Undo history lasts while the timeline is open; the edits themselves are saved with every change.

## The session file contract (`edits`, schema v1)

A session is `recordings/<name>.session.json` (see `khordegir/finish.py`): its `segments` are the parts (takes), each
cut at `keep` (the flag the next part was recorded from) or whole. Timeline edits add one optional key:

```json
"edits": {
  "v": 1,
  "clips": [{"part": "s-p1.webm", "in": 0.0, "out": 41.2}, {"part": "s-p2.webm", "in": 3.5, "out": 20.0}],
  "known": ["s-p1.webm", "s-p2.webm"],
  "crop": {"x": 656, "y": 0, "w": 606, "h": 1080, "aspect": "9:16"}
}
```

- `clips`: the program, in order, back to back (no gaps). A clip is a piece of one part, `in`..`out` in seconds on
  that part's own clock (milliseconds, rounded half up). A part may appear in several clips, or in none. `out: null`
  = to the part's end (hand-written files only; the Studio always writes numbers).
- `known`: the parts the clips were made from. A part that is not in it (recorded after the edit) is appended whole
  at the end; a clip of a part that is no longer in `segments` is dropped; a clip is clamped to its part's cut; a clip
  shorter than 0.04 s is dropped.
- `crop`: a rectangle on the normalised **1920×1080** frame Finish works on (the take scaled to fit, padded), even
  integers, at least 64 px a side, inside the frame; `null` = no crop. The full frame is stored as `null`. `aspect`
  only records which preset made it.

**Migration.** Schema **v0** = no `edits` key (every session made before this feature) and means "no edits": such a
session opens, plays and exports byte-for-byte as before, and the Studio never adds the key until you edit. When the
edits change nothing (every part whole, no crop) the Studio removes the key again. `edits` without `v` is read as
v1. A `v` newer than the code knows is refused with a clear error ("update the Studio") instead of half-applied.
`timeline_edits.migrate(session)` (Python) and `KhTimelineEdits.migrate(session)` (JS) implement this; the Studio
server normalises `edits` on every save (`live.Recorder.save_session`).

**Where it is applied.** `finish.session_plan` returns the edited program (`timeline_edits.stitch_plan`: one entry
`{name, start, keep, offset}` per clip) and `finish.stitch_session` cuts every input with `-ss start -t keep` and joins
them with one concat filter, video and audio together (so they stay in sync); the merged beat sidecar is on the edited
clock (a clip that starts mid-beat opens on that beat), which is what the crisp re-render times the slides by. The crop
is applied in the stitch (as-recorded exports) and in `finish.mux_visuals` (crisp exports), before the logo. The Finish
step options carry the plan and the crop, so a changed edit re-runs the affected steps. Every export path goes through
this: the Studio's in-process Finish (`live.py`), the background exporter (`export_worker.py` on `bg_worker.py`,
which runs `python -m khordegir finish <session>`), the CLI and `take_length` (the publish-length check). Slide renders
(`khordegir render`, MP4 / WebM / ProRes / png-seq) do not use recordings and are not affected.

**Code.** `khordegir/timeline_edits.py` and its JS twin `khordegir/live_ui/timeline-edits.js` (same functions, same
rounding; `tests/fixtures/timeline_edits_cases.json` is run through both by `tests/test_timeline_edits.py`, which also
compares them). The UI is `live_ui/timeline.js`. Tests: `tests/test_timeline_edits.py` (model, migration, parity),
`tests/test_timeline_edits_export.py` (ffprobe: duration, A/V sync, crop size), `tests/test_timeline_editing_ui.py`
(the real page, then Finish), `lib/timelineEdits.test.js` (JS model + undo/redo).
