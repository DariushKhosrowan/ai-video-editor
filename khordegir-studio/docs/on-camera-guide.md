# On camera — how to look natural in the Studio (Mazda Podcast and every episode)

The cutout (Record → **Camera & cutout — show me in the video…**, `Alt+0`) is a person model first: it finds *you*,
not "everything that is not the wall". It is good on its own, but the room and the light still decide most of the
quality. Ten minutes on the points below beat any slider.

## 1. Set up the shot

* **Camera at eye level**, about an arm and a half away, lens a little above your eyes. A laptop camera looking up
  shows the ceiling and your chin; put the laptop on a box or books.
* **Key light at 45°**: one soft light (a lamp with a shade, a window, an LED panel through baking paper) in front of
  you and about 45° to one side, slightly above eye level. **Fill** on the other side: a second, weaker lamp, a white
  wall or a white sheet that bounces the key back, so the shadow side of your face is not black. Avoid a bright
  window *behind* you — the camera then darkens your face and the edge of your hair blooms.
* **Clothes: solid, mid-dark colours** (navy, charcoal, bottle green, burgundy). No fine stripes, small checks or
  herringbone (they shimmer / moiré on a webcam), no shirt the same colour as the wall behind you, no very shiny fabric.
* **A calm background**: a plain or tidy wall a metre or more behind you, no moving things (a TV, a fan, people walking
  past), no lamp pointing into the camera. Distance between you and the wall helps every look: the model separates
  you more easily and a blurred room looks like real depth of field.
* **Lock exposure** if the camera allows it (Camera panel → Room → *Lock exposure*, or the camera's own app), so the
  picture does not brighten and darken as you move.

## 2. Which look to choose

| Situation | Look (Camera panel → Look) | Why |
|---|---|---|
| Podcast, a conversation, the **Full** layout | **Blur background** (the default for Full / calm episodes) | Your real room, softly out of focus — the most natural; an edge error is almost invisible against a blurred version of the same room |
| **In front of the slide**, **Corner bubble** | **In front of the slide** / **Corner bubble** (the clean cut) | You stand over the slide or sit in a bubble; nothing of the room is shown, so the cut has to be clean — do the background scan first |
| A busy or messy room, a room you would rather not show | **Dim & blur** | The room is blurred, darkened and less colourful, so it stops pulling the eye but still looks real |
| A designed set | Dark studio (warm / cool), Calm study, Library by window, Modern studio, Black, Neutral | Same clean cut, a photographed or plain set behind you |

`Alt+5` cycles the looks while recording; `Alt+1`…`Alt+4` switch the layout.

## 3. Scan background (for the clean cut)

The person model is enough for Blur background and Dim & blur. For the clean-cut looks a **background scan** makes the
edge noticeably cleaner (no wall halo round the head and shoulders, steadier hands):

1. Sit where you will record, lights exactly as you will record, exposure locked if you can.
2. Camera panel → **Scan background (step out)**.
3. During the big **5…1 countdown, walk out of the picture** (and out of its shadows). The Studio then takes ~3 s of
   frames of the empty room (a per-pixel median plus the camera's noise).
4. Walk back in. A warning appears if you were still in the frame or the exposure changed during the scan —
   *Lock exposure* and **Re-scan background**.

**Re-scan when the light changes** (a lamp switched on or off, daylight going down, the camera or the chair moved)
and **whenever you switch camera** (e.g. the phone via Iriun instead of the webcam): a scan belongs to one camera at
one size. The Studio now notices on its own: a scan made with another camera / at another size, or one the room no
longer matches, is **ignored** and the panel says "⚠ Background scan out of date — re-scan" (the status line under
*Show me* says the same instead of "room calibrated"). Until you re-scan, the person model works alone — fine, just a
little less clean than with a fresh scan.
**Forget scan** goes back to the person model alone — never worse than no scan.

## 4. ↺ Reset

Something looks wrong after playing with sliders? Camera panel header → **↺ Reset** (asks once). Every camera & cutout
setting goes back to the defaults: look, background, sliders, the background scan and the exposure lock, the view.
The camera you picked in *Test camera* is kept. Expert sliders live under **Advanced**; you should not need them.

## 5. Export matte

The take records the raw camera beside the video (`<take>.camera.webm`). When you export with *Re-render slides
crisp*, the matte is redone at full resolution from that raw camera. Camera panel → Advanced → **Export matte**:

| Choice | What it uses |
|---|---|
| **Auto** (default) | Best (RVM) when it is installed on this computer, else the same person model as live (full resolution), else MODNet |
| Person model (as live) | the live engine's model, fused with the scan, guided edge, motion-aware — matches the preview |
| MODNet | the bundled portrait-matting model (vendored, pinned sha256, offline) |
| Best (RVM, installed locally) | Robust Video Matting: the best hair and motion, temporally stable |

**Installing RVM (optional).** RVM is GPL-3.0, so the Studio never bundles or uploads it; it is downloaded to *your*
computer only, checked against a pinned sha256, and used only by your local export:

```bash
python3 -m khordegir.presenter_composite install-rvm      # fp16 model (default)
pip install onnxruntime-gpu                               # NVIDIA GPU (CUDA); plain onnxruntime runs on the CPU, slowly
```

The command prints which onnxruntime providers it found ("no CUDA: …" means it will run on the CPU). Override per
export with `KHORDEGIR_PRESENTER_ENGINE=rvm|mediapipe|modnet|key` or
`python3 -m khordegir.presenter_composite composite <take> --engine rvm`.

## 6. Why being on camera matters for monetization

From YouTube's channel monetization policies (https://support.google.com/youtube/answer/1311392):

* The **July 15, 2025** notice renamed the "repetitious content" policy to **"inauthentic content"**, clarifying that it
  covers content that is repetitive or mass-produced.
* Monetized content should "**Not be mass-produced, generic, repetitive, or manipulative.**"
* Under *Reused content*, the examples allowed to monetize include "**Content that primarily features the uploading
  creator in the video**".

So a real face and a real voice — you, explaining — are a strong signal that the channel is original and authentic.
They help, but they **do not guarantee approval**: reviewers look at the whole channel (main theme, most viewed and
newest videos, titles, thumbnails, descriptions), and each video still has to bring its own substance. See also
`docs/authenticity.md`.

## 7. GPU check (ASUS ROG Strix, RTX 3050 Laptop, Linux, desktop app)

The live cutout runs in WebGL2. On the GPU it costs a few milliseconds a frame; if Chromium falls back to software
(SwiftShader) it is drawn by the CPU — the preview stutters and the fans spin up.

**Is WebGL2 hardware-accelerated?**

1. **The Studio's own read-out**: Camera panel → the status line under the preview:
   `Full · 30 fps · 4.2 ms a frame · person model on 6.1 ms · room calibrated` (example numbers). "ms a frame" is
   the presenter layer's own time per frame (`presenter-layer.js`, smoothed: matte + composite, plus the person model
   when it runs on the page); "person model … ms" is the segmenter. The same numbers are in
   `KhPresenterLayer.status()` (`fps`, `ms`, `segMs`) in the stage page's devtools console. On the GPU expect a few
   ms a frame and the camera's full fps; tens of ms and a falling fps mean software drawing. A red box "Graphics (WebGL2)
   unavailable" means no WebGL2 at all.
2. **App → Diagnostics** (desktop app): "GPU (rendering): …" names the GPU that draws (it should say NVIDIA, "NVIDIA
   offload on"), "GPU compositing: … webgl enabled". **Open GPU report** opens `chrome://gpu`: look for
   *WebGL2: Hardware accelerated* and a GL_RENDERER that names the NVIDIA GeForce RTX 3050 — not "SwiftShader",
   "llvmpipe" or the Intel/AMD onboard GPU.
3. Or View → **Toggle Developer Tools** → Console:
   ```js
   const gl = document.createElement("canvas").getContext("webgl2");
   const d = gl.getExtension("WEBGL_debug_renderer_info");
   gl.getParameter(d.UNMASKED_RENDERER_WEBGL)   // should name the RTX 3050
   ```

**Not on the NVIDIA GPU? (Linux hybrid graphics)**

* Preferences → Performance → **App drawing GPU → NVIDIA GPU always** (Auto uses the NVIDIA card only on AC power;
  on battery it picks the onboard GPU on purpose). It applies the next time the app starts.
* Or start it on the NVIDIA GPU from a terminal:
  ```bash
  prime-run khordegir-studio                       # if your distro ships prime-run
  __NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia khordegir-studio
  KHORDEGIR_GPU=nvidia khordegir-studio            # the app's own override (nvidia | auto | onboard | off)
  ```
  (`khordegir-studio` is the launcher `desktop/install-linux.sh` puts in `~/.local/bin`; or use "Launch using
  Discrete Graphics" from the desktop menu). The app keeps running through X11/XWayland on NVIDIA —
  NVIDIA + native Wayland made Chromium's GPU process crash and fall back to software (see `docs/performance.md`).
* Check `nvidia-smi` shows the driver; if `/proc/driver/nvidia/version` is missing, the NVIDIA driver is not loaded
  and everything draws on the onboard GPU.

**RVM export on the GPU**: `pip install onnxruntime-gpu` (with the CUDA/cuDNN versions that onnxruntime-gpu release
asks for) in the Python the Studio uses, then re-run `install-rvm` — it prints `onnxruntime providers: CUDAExecutionProvider, …`.
Without CUDA, RVM runs on the CPU (correct, slow); the person model and MODNet need no GPU.
