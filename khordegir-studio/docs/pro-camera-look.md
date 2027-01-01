# Pro camera look

Make a phone camera over Iriun Webcam look like a real, experienced camera operator and colourist were behind it.
Your room stays real: there is **no background removal and no segmentation** anywhere in this feature. Every step is
full-frame, cheap and deterministic, and the live preview (the Smart look shader, `live_ui/presenter/smart-look.js`)
and the export (`khordegir/pro_camera.py` via `smart_look.py` and `presenter_composite.py`) use the same maths.

It works on the natural camera (Camera panel → *Background removal* off, the default).

## On by default

Every recording uses the full Pro camera look automatically, with no setup: a new project, a new take, and any
existing project that never set it all start with **🎬 Pro camera: On** at strength 0.7, every part on (corner shadow,
grade, cleanup, operator, room polish) and the Smart camera on *Calm*. The default grade is **Natural**; you can pick
*Cinematic warm* or *Moody* at any time and it is kept. Wall wash and film grain stay off. Auto framing stays on.
**Background removal is never switched on by default.**

- A badge **🎬 Pro camera: On ✕** sits at the bottom left while the natural camera is on. One click turns the whole
  look off (it then reads *Pro camera: Off*; click again to turn it back on). The Camera panel button does the same.
- Off is explicit (`params.look.pro = 0`) and sticks across reloads and new takes. Smart camera off
  (`smartCam.on = false`) sticks too. A setting you changed yourself (e.g. the corner shadow) is kept.
- The default is written into the take's settings when the Studio starts (`proDefault` in `smart-look.js`, the same as
  `pro_camera.pro_default` in Python), so the live preview and the export read the same values. Takes recorded before
  this change keep the look they were recorded with. *Reset* brings the defaults back (Pro camera on).

## One click

Camera panel → Smart camera → **🎬 Pro camera**. One **Strength** slider (default 0.7) scales the whole look. The
preset turns on:

| Part | What it does | At strength 0.7 |
|---|---|---|
| Corner shadow | darker corners with a smooth falloff and a soft inner shadow along the edges; the centre never darkens | `vignette` 0.425 (the plain default is 0.4) |
| 1 · Grade | gentle S-curve, lifted blacks, warmth, saturation; skin keeps its own tone | `grade` "cinematic-warm", `gradeAmt` 0.7 |
| 2 · Cleanup | light motion-adaptive temporal denoise, mild luma-only sharpening (cored, so noise is not sharpened), banding and compression softening | `tdn` 0.42 · `sharpen` 0.245 · `deband` 0.35 |
| 3 · Operator | follows your face smoothly (critically damped, with a dead-zone, so no jitter), eyes on the upper third, a little zoom to leave room to move, zoom kept sharp for your camera's resolution; the Smart camera on *Calm* adds gentle ×1.12 punch-ins and cuts only in the pause after a sentence, never mid-word | `follow` on · `followZoom` 1.07 · `zoomCap` on · Smart camera Calm |
| 4 · Room polish | a soft light around your face, darker and calmer edges, highlight roll-off so a white wall is not blown out or flat, a subtle warm/cool split tone | `subject` 0.49 · `edge` 0.42 · `roll` 0.42 · `split` 0.28 |
| Wall wash (optional) | a low coloured glow on the wall off to one side, like a practical lamp: warm amber, teal or purple, left or right | off (`washAmt` 0.35 when picked) |
| Film grain (optional) | a light grain that hides phone compression | off (0.0105 when switched on) |

Each part has its own switch, and the grade and the wall wash have pickers. They are all settings in the take's
`params.look`: `vignette`, `grade`, `gradeAmt`, `tdn`, `sharpen`, `deband`, `follow`, `followZoom`, `zoomCap`,
`subject`, `edge`, `roll`, `split`, `wash`, `washAmt`, `washSide` and `grain`. Setting one to 0 / `"off"` / `false`
turns it off. Without the preset, all the Pro camera parts are off, and the only change from before is the stronger
corner shadow.

**Grade presets.** *Natural* is a touch of contrast and warmth. *Cinematic warm* (the manual preset's original pick) has more contrast,
lifted blacks and warmth. *Moody* has the most contrast and lower saturation.

**Resolution budget.** Iriun often sends 720p or 1080p. With `zoomCap` on, zoom is kept to about 1.15 source pixels per
output pixel and never goes below the Calm punch-in (×1.12). The panel warns you when the camera sends 1080p or less.

**Export cost.** The live preview runs on the GPU, so it costs close to nothing. The export processes only the part of
the picture that shows. For a full-screen 1080p camera, the Pro camera look took about 0.68 s per frame against
0.35 s for the plain Smart look on the build machine, so about 1.9×. A corner bubble costs much less.

## Iriun capture tips

- Use the phone's **rear main camera**, not the selfie camera.
- Connect by **USB**, not Wi-Fi: it gives a steadier frame rate and fewer compression blocks.
- Set Iriun to **1080p or more**.
- **Lock exposure, focus and white balance**. On Android, use a Pro / manual camera app, so the picture doesn't pump as
  you move.
- Put the phone **at or slightly above eye level**.
- Use **soft light in front** of you, with **no window behind** you.

## Make the real room look better

- **Angle the camera so a corner of the room shows**: the two walls give depth, where a flat wall gives none.
- **Sit 1–2 m from the wall**. You separate from it, and it falls darker and softer.
- **Hide the radiator by framing**: crop or angle so it sits outside the picture.
- **Swap the patterned throw for a solid dark one**. Busy patterns pull the eye and compress badly.
- **Add a lamp, a plant or a shelf behind you, off to one side**. It's a real practical that the wall wash can echo.
- Put a **key light at 45° in front** of you, a little above your eyes.
- A cheap **LED strip or bulb** on the wall behind you gives a real wall wash. Pick its colour to match the *Wall wash*
  preset.
