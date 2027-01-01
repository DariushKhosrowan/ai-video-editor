# Host cam — the host on camera (`host_cam`)

Owner decision 2027-01-01: Asho History is **no longer faceless**. Dariush appears on camera at least for the **hook and
sign-on**, the **key verdicts** and the **closing either/or question** (PRINCIPLES.md #26; channel.yaml `debate.on_camera`).
Thumbnails may use **his own real photo**; **never an AI-generated likeness of him** — not in a thumbnail, a scene or a
reconstruction.

There are two ways to get his face into an episode. Both keep the **microphone recording as the audio**.

| Way | When | How |
|---|---|---|
| **A. Record live in the Studio** (existed before 2027-01-01) | You read the prompter and want the camera in the same take | Record → **Camera & cutout — show me in the video…** (`Alt+0`). Layouts **Corner** / **Side** / **Full** (`Alt+2…4`), looks (Blur background, Dim & blur, In front of the slide…). The take also saves the **raw camera** beside the video (`<take>.camera.webm`). Guide: `docs/on-camera-guide.md`, engine: `docs/camera-cutout.md`. |
| **B. Import a camera clip with `host_cam`** (new engine template) | You filmed yourself separately (phone, webcam, the raw `<take>.camera.webm` of a Studio take) and want the render to place it, beat by beat | Put the file in the video folder (e.g. `videos/<slug>/cam/hook.mp4`) and add a `host_cam` beat (below). The clip is muted and synced to the beat; the render seeks it frame-accurately. |

The Studio's desktop recorder already captures the webcam alongside the mic (`desktop/lib/recorder.js`, `opts.cam`), so
way A needs nothing new. Way B is the reusable template for everything filmed outside the take.

## `host_cam` in video.yaml

```yaml
- template: host_cam
  layout: SLIDE                  # the template fills the frame itself
  clip: cam/hook.mp4             # mp4 / webm / mov, relative to the video folder (or img/, audio/)
  mode: fullframe                # fullframe · pip · split
  position: auto                 # pip: bottom-right | bottom-left | top-right | top-left · split: left | right (the host's side)
  size: 0.3                      # pip: box width as a fraction of the frame (0.15–0.5) · split: the host's share (0.3–0.7)
  start: 0                       # seconds into the clip where this beat begins
  end: 0                         # seconds; the clip holds its frame after this (0 = to the end of the clip)
  crop: {x: 50, y: 40, zoom: 1.2}   # where the face is (%, of the clip) and how tight (1 = no zoom)
  mirror: false
  photo: img/b012-cylinder.jpg   # pip: the picture behind the host · split: the evidence half
  caption: "The Cyrus Cylinder, 539 BC"   # split / pip: a short line on the evidence
  name_tag: Dariush              # first name only (never a surname, city or other personal details)
  say: "So — liberator or conqueror? Tell me which side you're on."
```

| Mode | Looks like | Use it for |
|---|---|---|
| `fullframe` | full-frame talking head | the hook + sign-on, the verdict, the closing question |
| `pip` | the host in a gold-edged 16:9 corner box over the evidence picture | reacting to a document, a map or a relief without leaving it |
| `split` | host on one side, the evidence on the other, a gold rule between ("host vs evidence") | arguing with a source, answering the opposing view |

Timing: a beat starts at `start` seconds into the clip and runs in real time, so lips match the narration when the clip
was filmed while you spoke those words. The clip never loops: after `end` (or the clip's last frame) it holds the frame.
One long clip can feed many beats — give each beat its own `start`.

## Recording or importing the camera

1. **Phone or webcam outside the Studio:** film yourself saying the hook, the verdict and the closing question (landscape,
   eye level, light at 45°, see `docs/on-camera-guide.md`). Copy the files into `videos/<slug>/cam/`. Record the narration
   as usual with the mic; set each `host_cam` beat's `start` so the clip matches the words.
2. **From a Studio take:** record with the camera on (way A). The raw camera is saved as `<take>.camera.webm` next to the
   take; copy it into `cam/` and point `host_cam` beats at it with `start` = the second of the take where the beat begins.
3. Run `python3 -m khordegir lint videos/<slug>` — a missing clip is an ERROR, a debate episode without an on-camera
   segment (or without one at the hook / closing) a WARN.

## Rules the lint checks (khordegir/debate.py, khordegir/lint.py)

* `debate: no on-camera segment` — a debate episode has no `host_cam` beat, CAM / SCAM beat or `on_camera: true` beat.
* `debate: the host is not on camera at the hook / sign-on` (beats 1–2) / `for the closing question` (last beats).
* `debate: youtube.thumbnail.face: …` — anything but `host-photo` (or none): a face in the thumbnail is his own real photo.
* `missing camera clip '…'` (ERROR) — the file named in `clip:` is not in the video folder.

## Files

* Template: `khordegir/templates/host_cam/` (`schema.json`, `template.js`); listed in the viral-v2 catalog
  (`khordegir/styles/viral-v2/style.json` → `components.host_cam`) and in the master prompt's AUTHENTIC HOST example.
* Example project: `examples/host-cam-demo/` (all three modes; `cam/demo-host.webm` is a synthetic stand-in, not a person).
* Tests: `tests/test_host_cam.py`.
