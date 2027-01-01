/* Presenter Studio — live white-wall cutout on the GPU (WebGL2). Same steps as khordegir/matting.py:

     camera ─► KEY (YCbCr vs clean plate, shadow-aware) + FUSE (person mask: fills a white shirt, gates wall junk)
            ─► REFINE (joint-bilateral snap where the alpha came from the mask, choke) ─► FEATHER (separable blur)
            ─► TEMPORAL (motion-adaptive, ping-pong) ─► COMPOSITE at output size: de-halo (un-mix the wall), white
               balance from the wall, exposure / warmth / contrast, relight + rim from the look's key light, light wrap
               from the background, contact / drop shadow, grain → premultiplied RGBA

   All matting runs at a reduced "processing" size (default 640×360, 480×270 in low power); the composite samples the
   camera at full size and the matte with bilinear upsampling. A 32×18 stats pass (every ~10 frames) gives the
   person's box (auto-framing), the person's and the wall's mean colour (auto colour match / white balance).
   Without a calibrated plate the wall is learned from the picture (64×36 cells, every 6 frames — see _autoPlate).

   DARK ROOM (the phone lamp off; params.room "dark", or "auto" on a dim / noisy picture) — mirror of matting.py:
     camera ─► DENOISE (motion-adaptive temporal, ping-pong, half-float) ─► ROOM KEY: the 3×3-averaged difference to
     the plate re-lit with the tracked exposure / white-balance gains, in units of that pixel's noise σ (Calibrate
     room's noise map, else σ0·(0.35+√y) with σ0 measured live), fused with the person mask where the key cannot
     tell (camouflage: his own nearby colour ≈ the room) ─► the same REFINE / FEATHER / TEMPORAL ─► LEARN: surely-room
     pixels keep teaching the plate (alpha = how well each pixel is known; unknown ones are filled from around).
     A 32×18 stats pass every 4 frames gives the gains, σ0 and the auto room decision.

   new KhCutout(canvas, {procW, procH}) · .setSource(video|canvas|img) · .setPlate(source|null) · .setMask(Uint8Array, w, h)
   .setParams({...}) · .setView("cutout"|"before"|"matte") · .setRect({x,y,w,h}) · .setBackground(img|canvas|null, [r,g,b])
   .process() → matte only · .render() → process + composite · .readAlpha() → Uint8Array procW×procH · .stats()
*/
(function (root) {
  "use strict";
  const VS = `#version 300 es
  in vec2 p; out vec2 uv; uniform vec4 u_rect; uniform vec2 u_out; uniform int u_quad;
  void main() {
    uv = p * 0.5 + 0.5;
    if (u_quad == 1) {                       // the camera picture placed at u_rect (output pixels, y down)
      vec2 px = u_rect.xy + vec2(uv.x, 1.0 - uv.y) * u_rect.zw;
      vec2 c = px / u_out * 2.0 - 1.0;
      gl_Position = vec4(c.x, -c.y, 0.0, 1.0);
      uv = vec2(uv.x, 1.0 - uv.y);
    } else { gl_Position = vec4(p, 0.0, 1.0); }
  }`;
  const HEAD = `#version 300 es
  precision highp float; in vec2 uv; out vec4 o;
  float Y(vec3 c) { return dot(c, vec3(0.299, 0.587, 0.114)); }
  float ss(float a, float b, float x) { return smoothstep(a, b, x); }`;
  const FS_KEY = HEAD + `
  uniform sampler2D u_cam, u_plate, u_mask; uniform vec2 u_px, u_mpx; uniform float u_chroma, u_shadow, u_soft, u_luma, u_trust;
  uniform int u_hasMask, u_mirror; uniform float u_gate, u_auto; uniform sampler2D u_gmap;
  vec2 cn(vec3 c, float y) { return vec2((c.b - y) * 0.564, (c.r - y) * 0.713) / max(y, 0.06); }
  void main() {
    vec2 q = u_mirror == 1 ? vec2(1.0 - uv.x, uv.y) : uv;
    vec3 c = texture(u_cam, q).rgb, pl = texture(u_plate, q).rgb;
    float yf = Y(c), yp = max(Y(pl), 0.02);
    float dc = length(cn(c, yf) - cn(pl, yp)) * yp * clamp(yf / 0.25, 0.0, 1.0);
    float r = yf / yp;
    float key = max(max(ss(u_chroma * 0.6, u_chroma * 1.6, dc), 1.0 - ss(u_shadow - u_soft, u_shadow + u_soft, r)),
                    ss(1.0 + u_luma * (0.25 + 1.2 * u_auto), 1.0 + u_luma * (0.6 + 2.0 * u_auto), r));
    float a = key, fm = 0.0;
    if (u_hasMask == 1) {
      // grey dilate (gate) / erode (core) of the low-res mask, radius in processing pixels like matting.py
      float rr = max(1.0, floor(1.0 / (160.0 * u_px.x)));
      float dil = 0.0, ero = 1.0;
      for (int i = 0; i < 8; i++) {
        float an = float(i) * 0.785398;
        vec2 d = vec2(cos(an), sin(an));
        dil = max(dil, texture(u_mask, q + d * u_px * rr * 3.0).r);
        dil = max(dil, texture(u_mask, q + d * u_px * rr * 1.5).r);
        ero = min(ero, texture(u_mask, q + d * u_px * rr).r);
      }
      float m0 = texture(u_mask, q).r;
      dil = max(dil, m0); ero = min(ero, m0);
      // off where the model misses most of a region the key sees (regional: a chair beside him no longer switches it
      // off for the whole frame — _stats → KhCutout.regionalGate → u_gmap, 32×18)
      float gate = mix(1.0, ss(0.04, 0.30, dil), u_gate * texture(u_gmap, uv).r);
      float core = ss(0.92 - 0.40 * u_trust, 1.0 - 0.12 * u_trust, ero);
      float kg = key * gate;
      a = max(kg, core); fm = clamp(core - kg, 0.0, 1.0);
    }
    float strong = (r < 0.45 || dc > u_chroma * 3.0) ? 1.0 : 0.0; // clearly not the wall
    o = vec4(a, fm, yf, strong);
  }`;
  const FS_REFINE = HEAD + `
  uniform sampler2D u_key; uniform vec2 u_px; uniform float u_choke; uniform int u_despeckle;
  void main() {
    vec4 k = texture(u_key, uv); float a = k.r;
    if (u_despeckle == 1) {   // dark room: a pixel brighter than all 8 neighbours is sensor-noise speckle (a 1 px open)
      float nb = 0.0;
      for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) if (i != 0 || j != 0) nb = max(nb, texture(u_key, uv + vec2(i, j) * u_px).r);
      float mn = 1.0;
      for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) if (i != 0 || j != 0) mn = min(mn, texture(u_key, uv + vec2(i, j) * u_px).r);
      a = min(a, nb); a = (a > 0.0 && mn < 0.02 && nb < 0.5) ? a * clamp((nb - 0.1) / 0.4, 0.0, 1.0) : a;   // thin noise clusters fade
    }
    float fmMax = 0.0;
    for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) fmMax = max(fmMax, texture(u_key, uv + vec2(i, j) * u_px * 2.0).g);
    if (fmMax > 0.002) {   // joint bilateral: the mask-made edge follows the picture's own edges
      float s = 0.0, wsum = 0.0;
      for (int j = -3; j <= 3; j++) for (int i = -3; i <= 3; i++) {
        vec4 t = texture(u_key, uv + vec2(i, j) * u_px * 1.5);
        float dy = t.b - k.b;
        float w = exp(-float(i * i + j * j) / 8.0) * exp(-dy * dy / (2.0 * 0.04 * 0.04));
        s += t.r * w; wsum += w;
      }
      a = mix(a, s / max(wsum, 1e-5), clamp(fmMax * 2.0, 0.0, 1.0));
    }
    if (u_choke > 0.0) a = clamp((a - u_choke) / max(1e-3, 1.0 - 2.0 * u_choke), 0.0, 1.0);
    o = vec4(a, k.g, k.b, 1.0);
  }`;
  const FS_BLUR = HEAD + `
  uniform sampler2D u_src; uniform vec2 u_dir; uniform float u_sigma;
  void main() {
    vec4 c = texture(u_src, uv);
    if (u_sigma < 0.05) { o = c; return; }
    float s = c.r, wsum = 1.0;
    for (int i = 1; i <= 4; i++) {
      float x = float(i) * max(0.5, u_sigma * 0.75);
      float w = exp(-x * x / (2.0 * u_sigma * u_sigma));
      s += (texture(u_src, uv + u_dir * x).r + texture(u_src, uv - u_dir * x).r) * w; wsum += 2.0 * w;
    }
    o = vec4(s / wsum, c.g, c.b, 1.0);
  }`;
  const FS_TEMPORAL = HEAD + `
  uniform sampler2D u_cur, u_prev; uniform vec2 u_px; uniform float u_temporal, u_mscale; uniform int u_hasPrev;
  void main() {
    vec4 c = texture(u_cur, uv); float a = c.r, y = c.b;
    a = a < 0.015 ? 0.0 : (a > 0.985 ? 1.0 : a);
    if (u_hasPrev == 1 && u_temporal > 0.0) {
      vec4 p = texture(u_prev, uv);
      float d = 0.0;
      for (int i = 0; i < 4; i++) { vec2 o2 = vec2(i == 0 ? 1.0 : i == 1 ? -1.0 : 0.0, i == 2 ? 1.0 : i == 3 ? -1.0 : 0.0) * u_px * 1.5;
        d += abs(texture(u_cur, uv + o2).b - texture(u_prev, uv + o2).g); }
      d = (d + abs(y - p.g)) / 5.0;
      float k = (1.0 - u_temporal) + u_temporal * ss(0.015 * u_mscale, 0.06 * u_mscale, d);
      a = p.r + k * (a - p.r);
    }
    o = vec4(a, y, 0.0, 1.0);
  }`;
  const FS_COMP = HEAD + `
  uniform sampler2D u_cam, u_alpha, u_plate, u_bg, u_dnc; uniform vec2 u_px, u_out; uniform vec4 u_rect; uniform float u_dnMix;
  uniform int u_view, u_mirror, u_hasBg; uniform float u_despill, u_exposure, u_warmth, u_tint, u_contrast, u_sat;
  uniform vec3 u_wb, u_lightColor, u_rimColor, u_bgColor, u_ambient, u_plateGain; uniform vec2 u_lightDir, u_shadowOff; uniform vec4 u_box;
  uniform float u_lightStrength, u_rim, u_wrap, u_shadow, u_grain, u_frame, u_opacity, u_gamma;
  uniform float u_extend, u_soften, u_falloff, u_ambientK, u_frameGrain, u_vignette;
  uniform sampler2D u_coef, u_roomBg; uniform int u_ml, u_room, u_gfc; uniform float u_decon, u_hairRim; uniform float u_whole, u_edgeLo, u_edgeHi, u_bgDim, u_bgDesat, u_polish; uniform vec2 u_cpx; uniform vec3 u_face; uniform vec4 u_faceOv; uniform sampler2D u_fmask; uniform float u_fLag;
  float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233)) + u_frame * 0.618) * 43758.5453); }
  float vig(vec2 fc) { vec2 s = vec2(fc.x / u_out.x, 1.0 - fc.y / u_out.y);
    float d = length(vec2((s.x - 0.5) / 0.72, (s.y - 0.46) / 0.72 * (u_out.y / u_out.x) * 1.6));
    return 1.0 - u_vignette * pow(clamp(d, 0.0, 1.25), 2.2) / pow(1.25, 2.2); }
  // camera software settings (Camera panel → Camera settings → Picture; camera_sw.py mirrors it for Export):
  // u_sw1 = (exposure EV, warmth, tint, brightness), u_sw2 = (contrast, saturation, sharpness, on)
  uniform vec4 u_sw1, u_sw2;
  vec3 camSw(vec3 c, vec2 s) {
    if (u_sw2.w < 0.5) return c;
    if (u_sw2.z != 0.0) {
      vec2 tx = 1.0 / vec2(textureSize(u_cam, 0));
      vec3 nb = 0.25 * (texture(u_cam, s + vec2(tx.x, 0.0)).rgb + texture(u_cam, s - vec2(tx.x, 0.0)).rgb +
                        texture(u_cam, s + vec2(0.0, tx.y)).rgb + texture(u_cam, s - vec2(0.0, tx.y)).rgb);
      c += u_sw2.z * (c - nb);
    }
    c *= exp2(u_sw1.x);
    c *= vec3(1.0 + 0.25 * u_sw1.y, 1.0 - 0.15 * u_sw1.z, 1.0 - 0.25 * u_sw1.y);
    c += 0.25 * u_sw1.w;
    c = (c - 0.5) * (1.0 + u_sw2.x) + 0.5;
    float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
    c = vec3(l) + (c - vec3(l)) * (1.0 + u_sw2.y);
    return clamp(c, 0.0, 1.0);
  }
  vec2 camOff(vec2 d) { return u_mirror == 1 ? vec2(-d.x, d.y) : d; }   // a uv-space offset in camera (q) space
  void main() {
    vec2 q = u_mirror == 1 ? vec2(1.0 - uv.x, uv.y) : uv;
    vec3 c = texture(u_cam, q).rgb;
    float a = texture(u_alpha, uv).r;
    if (u_view == 1) { o = vec4(c, 1.0) * u_opacity; return; }
    // person-model matte: the guided filter's coefficients applied to THIS pixel's luma (full camera resolution)
    if (u_ml == 1) { vec4 cf = texture(u_coef, uv); a = ss(u_edgeLo, u_edgeHi, clamp(u_gfc == 1 ? dot(cf.rgb, c - 0.5) + cf.a : cf.r * (Y(c) - 0.5) + cf.g, 0.0, 1.0)); }
    // no person found (the model still loading, a test pattern, he stepped out or turned away): the plain camera
    // picture fades in instead of an empty / broken frame
    a = mix(a, 1.0, u_whole);
    // P12: inside his face oval (the face detector's, camera uv) where the model's (guarded) mask says him, he is always
    // there: alpha 1 and no edge colour step
    // (the owner's eyes went see-through / dark in a dim room) — soft from 0.92 to 1.05 of its radius
    float fo = 0.0;
    if (u_faceOv.z > 0.0) { vec2 fe = (q - u_faceOv.xy) / u_faceOv.zw; fo = (1.0 - ss(0.92, 1.05, length(fe))) * ss(0.6, 0.9, texture(u_fmask, q).r);
      // lag mode (the mask is older than the picture): only where the matte, motion-choked, still has him — else the
      // floor kept his head where it was a frame ago (fast-move ghost)
      fo *= mix(1.0, ss(0.2, 0.5, a), u_fLag); a = max(a, fo); }
    vec3 rb = vec3(0.0), rbRaw = vec3(0.0);
    if (u_room > 0) {   // the real room, blurred (Blur background) · + darkened and desaturated (Dim & blur)
      rb = texture(u_roomBg, uv).rgb; rbRaw = rb;
      if (u_room == 2) { rb = mix(vec3(Y(rb)), rb, 1.0 - u_bgDesat); rb *= 1.0 - u_bgDim; }
      vec2 vc = uv - 0.5; rb *= 1.0 - (0.10 + (u_room == 2 ? 0.25 : 0.0)) * u_polish * ss(0.35, 0.95, length(vc * vec2(1.0, 0.75)) * 1.4);
      rb *= mix(vec3(1.0), vec3(0.985, 1.0, 1.02), u_polish);   // a touch cooler than him: warm separation
    }
    // dark room: the person, too, from the temporally denoised picture (still parts lose the ISO noise); the fine
    // detail the processing size cannot hold comes back from the camera, its noise clipped away
    if (u_dnMix > 0.0) {
      vec3 dn = texture(u_dnc, q).rgb;
      vec3 lp = (texture(u_cam, q + vec2(u_px.x, 0.0)).rgb + texture(u_cam, q - vec2(u_px.x, 0.0)).rgb +
                 texture(u_cam, q + vec2(0.0, u_px.y)).rgb + texture(u_cam, q - vec2(0.0, u_px.y)).rgb) * 0.25;
      vec3 det = clamp(c - lp, -0.02, 0.02);
      c = mix(c, dn + det * 0.6, u_dnMix);
    }
    // the matte edge as soft as the camera picture (a webcam image is never razor sharp); the inside stays solid
    if (u_soften > 0.0 && a < 0.999 && u_ml == 0) {
      vec2 s = u_px * u_soften;
      float b = (texture(u_alpha, uv + vec2(s.x, 0.0)).r + texture(u_alpha, uv - vec2(s.x, 0.0)).r +
                 texture(u_alpha, uv + vec2(0.0, s.y)).r + texture(u_alpha, uv - vec2(0.0, s.y)).r) * 0.25;
      a = mix(a, b, 0.6);
    }
    // edge measure + outward normal from the matte; the person's own colour just inside, the wall's just outside
    float inner = 1.0; vec2 g = vec2(0.0);
    for (int i = 0; i < 8; i++) {
      float an = float(i) * 0.785398; vec2 d = vec2(cos(an), sin(an));
      float s = texture(u_alpha, uv + d * u_px * 3.0).r;
      inner = min(inner, s); g += d * s;
    }
    vec2 nout = length(g) > 1e-4 ? -normalize(g) : vec2(0.0);
    vec3 ci = vec3(0.0), wo = vec3(0.0), cl = vec3(0.0), cs = vec3(0.0); float wi = 0.0, ww = 0.0, wl = 0.0, wsr = 0.0, wsure = 0.0;
    vec3 c0 = c;
    bool nearEdge = a > 0.003 && (a < 0.999 || inner < 0.985) && length(g) > 1e-4 && fo < 0.99;  // the edge + a thin band inside it
    if (nearEdge) {
      for (int k = 2; k <= 6; k += 2) {
        vec2 d = nout * u_px * float(k);
        float ai = texture(u_alpha, uv - d * 1.5).r, ao = texture(u_alpha, uv + d * 1.5).r;
        float w1 = smoothstep(0.93, 0.99, ai), w2 = 1.0 - smoothstep(0.01, 0.04, ao);
        vec3 cin = texture(u_cam, q - camOff(d * 1.5)).rgb;
        ci += cin * w1; wi += w1;
        // the "loose" inside colour: on a thin finger nothing is at alpha 0.93 within 9 px — its most opaque neighbours count
        float w3 = smoothstep(0.5, 0.9, ai) * ai; cl += cin * w3; wl += w3;
        wo += texture(u_cam, q + camOff(d * 1.5)).rgb * w2; ww += w2;
      }
      ci /= max(wi, 1e-4); wo /= max(ww, 1e-4); cl = wl > 0.05 ? cl / wl : c;
      // P13 colour decontamination: his sure colours all round this pixel (8 directions × 3 radii, alpha ≥ 0.93), each
      // weighted by how much it looks like this pixel with the wall taken out — the finger's own colour, never a mix
      if (u_decon > 0.0 && a < 0.985) {
        vec3 pw0 = ww > 0.2 ? wo : texture(u_plate, q).rgb * u_plateGain;
        vec3 f0 = clamp((c - (1.0 - a) * pw0) / max(a, 0.15), 0.0, 1.0);
        for (int i = 0; i < 8; i++) {
          float an = float(i) * 0.785398 + 0.39; vec2 d = vec2(cos(an), sin(an));
          for (int k = 1; k <= 3; k++) {
            vec2 dd = d * u_px * (float(k * k) + 1.0);
            float as = texture(u_alpha, uv + dd).r; float sw = smoothstep(0.9, 0.97, as);
            if (sw <= 0.0) continue;
            vec3 sc = texture(u_cam, q + camOff(dd)).rgb, e = sc - f0;
            float w = sw * (exp(-dot(e, e) / (2.0 * 0.09 * 0.09)) + 0.02);
            cs += sc * w; wsr += w; wsure += sw;
          }
        }
        cs = wsr > 1e-4 ? cs / wsr : c;
      }
      // wall choke: a soft tail on pixels that look just like the wall beside them is wall light, not him (a glow /
      // pale halo on a dark set). Hair over the wall is darker than the wall, so it keeps its alpha.
      if (u_extend > 0.0 && ww > 0.2 && a < 0.999) {
        vec3 dd = c - wo;
        float like = max(exp(-dot(dd, dd) / (2.0 * 0.05 * 0.05)), clamp((Y(c) - 0.94 * Y(wo)) / 0.04, 0.0, 1.0) * step(0.45, Y(wo)));
        float keep = clamp((a - 0.6) / 0.35, 0.0, 1.0);
        a *= 1.0 - like * (1.0 - keep) * u_extend;
      }
    }
    // his own room behind him (P9): the matte's soft tail on pixels that look just like the room there IS the room —
    // drawn at alpha 0.1–0.3 it was the undimmed wall glowing as a light band round him in Dim & blur
    if (u_room > 0 && a < 0.999) {
      vec3 dd = c0 - rbRaw, d2 = c0 - wo;
      float like = max(exp(-dot(dd, dd) / (2.0 * 0.045 * 0.045)), ww > 0.2 ? exp(-dot(d2, d2) / (2.0 * 0.045 * 0.045)) : 0.0);
      a *= 1.0 - like * (1.0 - clamp((a - 0.5) / 0.4, 0.0, 1.0));
    }
    a = max(a, fo);
    a = pow(a, u_gamma); // > 1 on dark backdrops: the thin semi-transparent rim (where white-wall residue lives) gets thinner
    if (u_view == 2) { o = vec4(vec3(a), 1.0) * u_opacity; return; }
    // his own room behind him (Blur background / Dim & blur): an edge pixel already holds the real room mixed in, and
    // the blurred room behind it is that same room → no un-mix and no inner-colour guard (they turned a slightly wide
    // soft matte into a dark ring of his jacket colour on the wall)
    bool unmix = u_room == 0;
    // the un-mix may never make a pixel much darker than the person's own colour here (P9): where the matte is too soft
    // on his real skin (a thin finger, the knuckles), "skin minus most of a bright wall" clipped to black — the dark
    // bites / specks along the top of the hand. Dark hair over a bright wall still un-mixes (its own colour is dark).
    float fl = 0.6 * min(Y(c0), Y(cl));
    // de-halo: take the wall's colour out of the semi-transparent edge pixels
    if (unmix && a > 0.002 && a < 0.985) {
      vec3 pl = texture(u_plate, q).rgb * u_plateGain;
      if (ww > 0.2) pl = wo;   // the wall right beside this pixel beats a global plate guess
      vec3 f = clamp((c - (1.0 - a) * pl) / max(a, 0.08), 0.0, 1.0);
      if (Y(f) < fl) f = mix(cl, f, clamp(Y(f) / max(fl, 1e-3), 0.0, 1.0));
      // P13: the softer the pixel, the more its colour comes from his sure colour beside it (the un-mix divides by
      // alpha: at 0.3 a small error in the wall guess became a dark speck / a bitten finger edge or a grey fringe)
      if (u_decon > 0.0 && wsure > 0.5) f = mix(f, cs, u_decon * clamp((0.95 - a) / 0.6, 0.0, 1.0));
      c = mix(c, f, u_despill);
    }
    // his own room behind him (Blur / Dim & blur, P9): an edge pixel holds his colour AND the sharp room behind it; the
    // room drawn there is blurred, darkened and desaturated (Dim) — so the room is taken out of the edge pixel and the
    // drawn room goes in (else a light band of undimmed wall glowed round him in Dim & blur)
    if (u_room > 0 && a > 0.002 && a < 0.985) {
      vec3 f = clamp((c - (1.0 - a) * rbRaw) / max(a, 0.05), 0.0, 1.0);
      if (Y(f) < fl) f = mix(cl, f, clamp(Y(f) / max(fl, 1e-3), 0.0, 1.0));
      if (u_decon > 0.0 && wsure > 0.5) f = mix(f, cs, u_decon * clamp((0.95 - a) / 0.6, 0.0, 1.0));
      c = f;
    }
    // guard on the un-mix, every look: brighter than the person just inside = wall residue (the pale fringe at the ear),
    // much darker at low alpha = the un-mix clip (the faint dark line on dark hair) → the inner colour
    if (unmix && wi > 0.2 && nearEdge) {   // on the hard live key the wall-mixed camera pixels often sit at alpha 1, just inside
      float yc = Y(c), yi = Y(ci);
      // on the person-model matte a pixel it is sure of is him: a white cuff beside his dark wrist is brighter than the
      // "inside" too, and was painted with the wrist (the dark sliver beside the fast hand) → soft tail only
      float bri = clamp((yc - yi - 0.01) / 0.02, 0.0, 1.0) * (u_ml == 1 ? 1.0 - ss(0.5, 0.8, a) : 1.0);
      float wgt = max(bri, clamp((yi * 0.6 - yc) / max(yi * 0.1, 0.005), 0.0, 1.0) * step(a, 0.7));
      wgt = max(wgt, clamp((0.6 - a) / 0.5, 0.0, 1.0) * u_extend);
      c = mix(c, ci, clamp(wgt, 0.0, 1.0));
    }
    // dark hair's faint LIGHTER rim (A17): the camera's own softness mixes the bright wall into the outermost hair
    // pixels, and the person model calls them sure (alpha ≥ 0.6), so neither the un-mix (alpha < 0.985) nor the guard
    // (soft tail only on the model's matte) touches them. A pixel that lies on the line from his colour just inside to
    // the wall just outside — part of the way, and much darker inside than outside — is that mix: the wall part is
    // taken out (t = how far along the line). A white cuff beside a dark wrist sits at the far end (t ≈ 1): untouched.
    if (unmix && u_hairRim > 0.0 && nearEdge && wi > 0.2 && ww > 0.2 && a >= 0.5) {
      vec3 dw = wo - ci; float L2 = dot(dw, dw);
      if (Y(wo) - Y(ci) > 0.2 && L2 > 1e-4) {
        float t = clamp(dot(c - ci, dw) / L2, 0.0, 1.0);
        float res = length(c - (ci + t * dw)) / sqrt(L2);
        float w = u_hairRim * ss(0.02, 0.08, t) * (1.0 - ss(0.62, 0.8, t)) * (1.0 - ss(0.08, 0.2, res));
        c = mix(c, clamp((c - t * wo) / max(1.0 - t, 0.25), 0.0, 1.0), w);
      }
    }
    // Presenter polish (natural, not a beauty filter): a light 3×3 bilateral on the skin's sensor noise that keeps its
    // texture, and the 2-px detail (eyes, lashes, beard) lifted a little — a sharp face, never sharpened noise
    if (u_polish > 0.0 && a > 0.01) {
      vec3 sb = vec3(0.0); float ws = 0.0;
      for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { vec3 t = texture(u_cam, q + vec2(i, j) * u_cpx).rgb; vec3 dd = t - c;
        float w = exp(-dot(dd, dd) / (2.0 * 0.03 * 0.03)); sb += t * w; ws += w; }
      vec3 dn = sb / ws;
      vec3 ring = 0.25 * (texture(u_cam, q + vec2(2.0 * u_cpx.x, 0.0)).rgb + texture(u_cam, q - vec2(2.0 * u_cpx.x, 0.0)).rgb +
                          texture(u_cam, q + vec2(0.0, 2.0 * u_cpx.y)).rgb + texture(u_cam, q - vec2(0.0, 2.0 * u_cpx.y)).rgb);
      c = mix(c, dn, 0.45 * u_polish) + clamp(dn - ring, -0.06, 0.06) * 0.35 * u_polish;
    }
    c = camSw(c, q);   // the camera's software settings first (what a better camera would have given)
    // grade: the wall is the white reference, then the look's exposure / warmth / tint / contrast / saturation
    c *= u_wb;
    c *= exp2(u_exposure);
    c *= vec3(1.0 + u_warmth * 0.5, 1.0 + u_tint * 0.5, 1.0 - u_warmth * 0.5);
    c = (c - 0.5) * u_contrast + 0.5;
    c = mix(vec3(Y(c)), c, u_sat);
    if (u_polish > 0.0) {   // gentle contrast, a little warmth, a soft key-light falloff toward the face
      vec3 cc = clamp(c, 0.0, 1.0); c = mix(c, cc * cc * (3.0 - 2.0 * cc), 0.14 * u_polish);
      c *= mix(vec3(1.0), vec3(1.025, 1.004, 0.975), u_polish);
      float fd = length((uv - u_face.xy) * vec2(1.7778, 1.0)) / max(u_face.z, 0.05);
      c *= 1.0 + 0.05 * u_polish * (1.0 - ss(0.4, 1.8, fd)) - 0.05 * u_polish * ss(1.6, 3.4, fd);
    }
    float edge = clamp(a * (1.0 - inner) * 1.6, 0.0, 1.0) * (1.0 - u_whole);
    // relight across the person's box toward the key light, rim on the edges that face it
    vec2 pc = (uv - (u_box.xy + u_box.zw * 0.5)) / max(u_box.zw, vec2(0.05));
    float dl = clamp(dot(pc, u_lightDir) * 1.4, -1.0, 1.0);
    if (u_falloff > 0.0 || u_ambientK > 0.0) {  // integrated looks: lamp side tinted, the far side falls off into the room
      float lit = max(dl, 0.0), away = max(-dl, 0.0);
      c *= 1.0 + (u_lightColor - 1.0) * clamp(u_lightStrength * 2.0, 0.0, 1.0) * (0.5 + 0.5 * lit);
      c *= clamp(1.0 + u_lightStrength * lit - (u_lightStrength * 0.6 + u_falloff) * away * (2.0 - away) * 0.5, 0.3, 2.0);
      vec3 amb = u_ambient / max(1e-3, (u_ambient.r + u_ambient.g + u_ambient.b) / 3.0);
      c *= 1.0 + (amb - 1.0) * u_ambientK * (0.4 + 0.6 * away);
    } else {
      float lf = 1.0 + u_lightStrength * dl;
      c *= mix(vec3(1.0), u_lightColor, clamp(u_lightStrength * 2.0, 0.0, 1.0)) * lf;
    }
    c += u_rimColor * u_rim * edge * clamp(dot(nout, u_lightDir) * 1.2 + 0.15, 0.0, 1.0);
    // light wrap: the background's light bleeds onto the edges (a heavily mipped = blurred sample of the background)
    vec2 so = (u_rect.xy + uv * u_rect.zw) / u_out;
    vec3 bgc = u_room > 0 ? rb : u_hasBg == 1 ? textureLod(u_bg, so, 5.0).rgb : u_bgColor;
    c = mix(c, bgc, u_wrap * edge * 0.6);
    c += (hash(gl_FragCoord.xy) - 0.5) * u_grain * (0.3 + 0.7 * c);
    if (u_vignette > 0.0) c *= vig(gl_FragCoord.xy);
    if (u_frameGrain > 0.0) { float yy = Y(clamp(c, 0.0, 1.0)); c += (hash(gl_FragCoord.xy) - 0.5) * 3.4 * u_frameGrain * (0.35 + 0.65 * sqrt(yy)) * (1.15 - 0.5 * yy); }
    c = clamp(c, 0.0, 1.0);
    if (u_room > 0) {   // his own room behind him: an opaque picture
      if (u_frameGrain > 0.0) rb += (hash(gl_FragCoord.xy + 7.0) - 0.5) * 3.4 * u_frameGrain * 0.5;
      o = vec4(mix(clamp(rb, 0.0, 1.0), c, a), 1.0) * u_opacity; return;
    }
    float sh = u_shadow > 0.0 ? textureLod(u_alpha, uv - u_shadowOff, 3.0).r * u_shadow * (1.0 - u_whole) : 0.0;
    float oa = a + sh * (1.0 - a);
    o = vec4(c * a, oa) * u_opacity;
  }`;
  // the room behind him, drawn by the engine itself for integrated looks: its occlusion near his body, the slow
  // breathing, one vignette and the same grain as on him (one sensor, one noise) — mirror of presenter_composite.py
  const FS_BG = HEAD + `
  uniform sampler2D u_bg, u_alpha; uniform vec2 u_out, u_shadowOff, u_lightDir; uniform vec4 u_rect, u_box;
  uniform float u_ao, u_contact, u_breathe, u_time, u_breathePeriod, u_frameGrain, u_vignette, u_frame, u_opacity;
  float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233)) + u_frame * 0.618) * 43758.5453); }
  float vig(vec2 fc) { vec2 s = vec2(fc.x / u_out.x, 1.0 - fc.y / u_out.y);
    float d = length(vec2((s.x - 0.5) / 0.72, (s.y - 0.46) / 0.72 * (u_out.y / u_out.x) * 1.6));
    return 1.0 - u_vignette * pow(clamp(d, 0.0, 1.25), 2.2) / pow(1.25, 2.2); }
  void main() {
    vec2 s = vec2(uv.x, 1.0 - uv.y);                       // output 0..1, top-down
    float ph = 6.2831853 * u_time / max(4.0, u_breathePeriod);
    float sc = 1.0 + u_breathe * (0.5 + 0.5 * sin(ph));
    vec2 bs = 0.5 + (s - 0.5) / sc + vec2(u_breathe * 0.25 * sin(ph / 1.7), 0.0);
    vec3 col = texture(u_bg, bs).rgb;
    vec2 cuv = (s * u_out - u_rect.xy) / u_rect.zw;      // this pixel in the camera picture
    if (cuv.x > -0.2 && cuv.x < 1.2 && cuv.y > -0.2 && cuv.y < 1.2) {
      float top = u_box.y, hgt = max(u_box.w, 0.1);
      float gate = clamp((cuv.y - (top + 0.42 * hgt)) / (0.4 * hgt), 0.0, 1.0);   // low on the body only, never a head aura
      float occ = textureLod(u_alpha, clamp(cuv, 0.0, 1.0), 5.0).r * u_ao * gate;
      occ += textureLod(u_alpha, clamp(cuv - u_shadowOff, 0.0, 1.0), 3.0).r * u_contact;
      col *= 1.0 - clamp(occ, 0.0, 0.85);
    }
    if (u_vignette > 0.0) col *= vig(gl_FragCoord.xy);
    if (u_frameGrain > 0.0) { float yy = Y(col); col += (hash(gl_FragCoord.xy) - 0.5) * 3.4 * u_frameGrain * (0.35 + 0.65 * sqrt(yy)) * (1.15 - 0.5 * yy); }
    o = vec4(clamp(col, 0.0, 1.0), 1.0) * u_opacity;
  }`;
  const FS_STATS = HEAD + `
  uniform sampler2D u_cam, u_alpha, u_key, u_mask; uniform int u_mirror, u_part;
  void main() { vec2 q = u_mirror == 1 ? vec2(1.0 - uv.x, uv.y) : uv;
    vec3 c = vec3(0.0); float a = 0.0, k = 0.0, m = 0.0;
    for (int j = 0; j < 4; j++) for (int i = 0; i < 4; i++) { vec2 d = (vec2(i, j) - 1.5) / vec2(128.0, 72.0);
      c += texture(u_cam, q + d).rgb; a += texture(u_alpha, uv + d).r; k += texture(u_key, uv + d).a; m += texture(u_mask, q + d).r; }
    o = u_part == 0 ? vec4(c / 16.0, a / 16.0) : vec4(k / 16.0, m / 16.0, 0.0, 1.0); }`;

  // the wall estimate (no calibrated plate): 64×36 cells of the camera (camera orientation) — part 0: mean colour;
  // part 1: the person mask (dilated) and the matte at that cell (the matte is stored mirrored when u_mirror)
  const FS_AUTOPLATE = HEAD + `
  uniform sampler2D u_cam, u_alpha, u_mask, u_key; uniform int u_mirror, u_part, u_hasMask;
  void main() { vec2 qa = u_mirror == 1 ? vec2(1.0 - uv.x, uv.y) : uv;
    vec3 c = vec3(0.0); float a = 0.0, m = 0.0, st = 0.0;
    for (int j = 0; j < 4; j++) for (int i = 0; i < 4; i++) { vec2 d = (vec2(i, j) - 1.5) / vec2(256.0, 144.0);
      c += texture(u_cam, uv + d).rgb; a = max(a, texture(u_alpha, qa + d).r); st += texture(u_key, qa + d).a; }
    if (u_hasMask == 1) for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) m = max(m, texture(u_mask, uv + vec2(i, j) / vec2(64.0, 36.0)).r);
    o = u_part == 0 ? vec4(c / 16.0, 1.0) : vec4(m, a, st / 16.0, 1.0); }`;
  const AP_W = 64, AP_H = 36;

  // ---- dark room passes (camera orientation unless noted) ---------------------------------------------------------
  const SIG = `
  float sig(sampler2D tn, vec2 q, float y, int hasNoise, float s0) {
    return hasNoise == 1 ? max(texture(tn, q).r * 0.25, 0.004) : max(s0 * (0.35 + sqrt(max(y, 0.0))), 0.004);
  }`;
  const FS_DENOISE = HEAD + SIG + `
  uniform sampler2D u_cam, u_prev, u_noise; uniform vec2 u_px; uniform float u_str, u_s0; uniform int u_hasPrev, u_hasNoise;
  void main() {
    vec3 c = texture(u_cam, uv).rgb;
    if (u_hasPrev == 0 || u_str <= 0.0) { o = vec4(c, 1.0); return; }
    vec3 p = texture(u_prev, uv).rgb;
    float d = 0.0;
    for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
      vec2 o2 = vec2(i, j) * u_px; d += Y(texture(u_cam, uv + o2).rgb) - Y(texture(u_prev, uv + o2).rgb); }
    d = abs(d / 9.0) / (sig(u_noise, uv, Y(c), u_hasNoise, u_s0) / 2.4 + 1e-4);   // |3×3 mean of Δ| in noise units
    float k = (1.0 - u_str) + u_str * ss(1.0, 2.5, d);
    o = vec4(p + (c - p) * k, 1.0);
  }`;
  // the person's colour, premultiplied by the last matte (view orientation, mipmapped): camouflage test
  const FS_PREMUL = HEAD + `
  uniform sampler2D u_dn, u_alpha; uniform int u_mirror;
  void main() { vec2 q = u_mirror == 1 ? vec2(1.0 - uv.x, uv.y) : uv;
    float a = texture(u_alpha, uv).r; a = a > 0.9 ? a : 0.0; o = vec4(texture(u_dn, q).rgb * a, a); }`;
  // the plate premultiplied by how well each pixel is known (mipmapped): unknown pixels are filled from around
  const FS_FILL = HEAD + `
  uniform sampler2D u_plate; void main() { vec4 p = texture(u_plate, uv); o = vec4(p.rgb * p.a, p.a); }`;
  const FS_COPYPLATE = HEAD + `
  uniform sampler2D u_src; void main() { o = vec4(texture(u_src, uv).rgb, 1.0); }`;
  const FS_LEARN = HEAD + `
  uniform sampler2D u_plate, u_dn, u_alpha, u_mask; uniform vec3 u_gains; uniform float u_learn;
  uniform int u_calib, u_init, u_hasMask, u_mirror, u_hasPrev;
  float tapsMax(sampler2D t, vec2 q, float r) { float m = texture(t, q).r;
    for (int i = 0; i < 8; i++) { float an = float(i) * 0.785398; vec2 d = vec2(cos(an), sin(an));
      m = max(m, texture(t, q + d * r).r); m = max(m, texture(t, q + d * r * 0.5).r); } return m; }
  void main() {
    vec2 qa = u_mirror == 1 ? vec2(1.0 - uv.x, uv.y) : uv;          // the matte is stored in view orientation
    vec4 pl = texture(u_plate, uv);
    vec3 c = texture(u_dn, uv).rgb / max(u_gains, vec3(1e-3));
    float aFar = u_hasPrev == 1 ? tapsMax(u_alpha, qa, 1.0 / 60.0) : 0.0, aNear = u_hasPrev == 1 ? tapsMax(u_alpha, qa, 1.0 / 200.0) : 0.0;
    float mFar = u_hasMask == 1 ? tapsMax(u_mask, uv, 1.0 / 60.0) : 0.0, mNear = u_hasMask == 1 ? tapsMax(u_mask, uv, 1.0 / 160.0) : 0.0;
    bool far = aFar < 0.1 && mFar < 0.05;          // a faint matte haze (an unsure key) is not him
    bool near = u_hasPrev == 1 && aNear < 0.06 && mNear < 0.04;
    bool info = u_hasMask == 1 || u_hasPrev == 1;
    if (u_init == 1) { o = vec4(c, far && info ? 1.0 : 0.0); return; }
    if (u_calib == 1) { o = vec4(far && u_hasPrev == 1 ? mix(pl.rgb, c, u_learn) : pl.rgb, 1.0); return; }
    bool teach = info && (far || near);
    float k = pl.a > 0.5 ? 0.12 : 0.6;
    o = teach ? vec4(mix(pl.rgb, c, k), min(1.0, pl.a + 0.25)) : pl;
  }`;
  // view orientation, writes the same layout as FS_KEY: (alpha, from-mask, guide, strong)
  const FS_ROOMKEY = HEAD + SIG + `
  uniform sampler2D u_dn, u_plate, u_fill, u_noise, u_mask, u_pm; uniform vec2 u_px; uniform vec3 u_gains;
  uniform sampler2D u_gmap; uniform float u_s0, u_klo, u_khi, u_sens, u_trust, u_gate, u_denoised; uniform int u_hasMask, u_hasNoise, u_mirror, u_calib, u_hasPrev;
  float lg(float y) { return (log(clamp(y, 0.0, 1.0) + 0.02) - log(0.02)) / (log(1.02) - log(0.02)); }
  void main() {
    vec2 q = u_mirror == 1 ? vec2(1.0 - uv.x, uv.y) : uv;
    vec3 c = texture(u_dn, q).rgb;
    vec4 fl = textureLod(u_fill, q, 4.5);
    vec3 fillc = fl.a > 1e-3 ? fl.rgb / fl.a : texture(u_plate, q).rgb;
    vec4 pl = texture(u_plate, q);
    float known = u_calib == 1 ? 1.0 : max(pl.a, 0.92 * ss(0.03, 0.25, fl.a));
    vec3 P = (u_calib == 1 || pl.a > 0.5 ? pl.rgb : fillc) * u_gains;
    vec3 d = vec3(0.0);
    for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
      vec2 o2 = vec2(i, j) * u_px; vec4 pi = texture(u_plate, q + o2);
      d += texture(u_dn, q + o2).rgb - (u_calib == 1 || pi.a > 0.5 ? pi.rgb : fillc) * u_gains; }
    d /= 9.0;
    float dy = Y(d); vec3 dch = d - dy;
    float light = clamp(Y(P) / 0.12, 0.0, 1.0);                 // colour means little where there is no light
    float dist = sqrt(dy * dy + 0.6 * light * dot(dch, dch));
    // an uncalibrated plate is itself an estimate from a few noisy frames: its own noise adds to the difference
    float se = max(sig(u_noise, q, Y(P), u_hasNoise, u_s0) / sqrt(1.0 + 4.0 * u_denoised) / 2.4 * (u_calib == 1 ? 1.0 : 1.25), 0.003);
    float dn = dist / se;
    float sens = max(0.2, u_sens);
    float key = ss(u_klo / sens, u_khi / sens, dn);
    float a = key * (u_calib == 1 ? 1.0 : clamp(known * 1.5, 0.0, 1.0)), fm = 0.0;
    if (u_hasMask == 1) {
      float rr = max(1.0, floor(1.0 / (160.0 * u_px.x)));
      float dil = 0.0, ero = 1.0;
      for (int i = 0; i < 8; i++) {
        float an = float(i) * 0.785398; vec2 dd = vec2(cos(an), sin(an));
        dil = max(dil, texture(u_mask, q + dd * u_px * rr * 3.0).r);
        dil = max(dil, texture(u_mask, q + dd * u_px * rr * 1.5).r);
        ero = min(ero, texture(u_mask, q + dd * u_px * rr).r);
      }
      float m0 = texture(u_mask, q).r; dil = max(dil, m0); ero = min(ero, m0);
      float gate = mix(1.0, ss(0.03, 0.25, dil), u_gate * texture(u_gmap, uv).r);
      float core = ss(0.80 - 0.30 * u_trust, 0.98 - 0.10 * u_trust, ero);
      // camouflage: would he look like the room here? (his colour just inside the last matte vs the room)
      vec4 pm = textureLod(u_pm, uv, 4.5);
      vec3 est = (u_hasPrev == 1 && pm.a > 0.02) ? pm.rgb / pm.a : c;
      vec3 de = est - P; float dey = Y(de);
      float camo = (abs(dey) + 0.5 * length(de - dey)) / se;
      float unsure = (1.0 - ss(u_klo * 0.8, u_khi * 0.9, dn)) * (1.0 - ss(u_klo, u_khi * 1.2, camo));
      float conf = (1.0 - unsure) * known;
      float kg = key * gate;
      float soft = ss(0.35, 0.75, m0) * gate;
      a = conf * max(kg, core) + (1.0 - conf) * max(soft, core);
      fm = clamp(max(core, (1.0 - conf) * soft) - kg, 0.0, 1.0);
    }
    o = vec4(clamp(a, 0.0, 1.0), fm, lg(Y(c)), dn > u_khi * 2.0 ? 1.0 : 0.0);
  }`;
  // 32×18 cells (camera orientation): part 0 room colour of the frame (×4), weight · part 1 room colour of the plate
  // (×4), RMS 3×3-mean raw-vs-plate difference (×4) · part 2 the raw frame's mean luma, the plate's mean luma
  const FS_GSTAT = HEAD + `
  uniform sampler2D u_cam, u_dn, u_plate, u_alpha, u_mask; uniform int u_mirror, u_part, u_hasMask, u_hasPrev, u_calib; uniform vec2 u_px;
  uniform vec3 u_gains;
  // the 3×3-mean difference of the RAW frame to the (re-lit) plate on the room: the sensor noise exactly as the key
  // sees it (a webcam's correlated noise included). Never against the denoised frame: a too-small σ makes the denoiser
  // take noise for motion, which shrinks raw − denoised, which shrinks σ… (it collapsed to a third in the test)
  float e3(vec2 q) { float e = 0.0;
    for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { vec2 o2 = vec2(i, j) * u_px; e += Y(texture(u_cam, q + o2).rgb) - Y(texture(u_plate, q + o2).rgb * u_gains); }
    return e / 9.0; }
  void main() {
    vec3 cs = vec3(0.0), ps = vec3(0.0); float w = 0.0, dq = 0.0, yr = 0.0, yp = 0.0;
    for (int j = 0; j < 4; j++) for (int i = 0; i < 4; i++) {
      vec2 q = uv + (vec2(i, j) - 1.5) / vec2(128.0, 72.0);
      vec2 qa = u_mirror == 1 ? vec2(1.0 - q.x, q.y) : q;
      vec3 raw = texture(u_cam, q).rgb, dn = texture(u_dn, q).rgb; vec4 pl = texture(u_plate, q);
      float am = u_hasPrev == 1 ? textureLod(u_alpha, qa, 3.0).r : 0.0, mm = u_hasMask == 1 ? textureLod(u_mask, q, 1.0).r : 0.0;
      float wi = (am < 0.12 && mm < 0.05 && (u_calib == 1 || pl.a > 0.5)) ? 1.0 : 0.0;
      cs += dn * wi; ps += pl.rgb * wi; w += wi;
      float e = u_part == 1 && wi > 0.0 ? e3(q) : 0.0; dq += e * e * wi; yr += Y(raw); yp += Y(pl.rgb);
    }
    if (u_part == 0) o = vec4(clamp(cs / 16.0 * 4.0, 0.0, 1.0), w / 16.0);
    else if (u_part == 1) o = vec4(clamp(ps / 16.0 * 4.0, 0.0, 1.0), clamp(sqrt(dq / max(w, 1.0)) * 4.0, 0.0, 1.0));
    else o = vec4(yr / 16.0, yp / 16.0, 0.0, 1.0);
  }`;

  // ---- person-model matte ("ml", the default since 2026-12-30; docs/camera-cutout.md) --------------------------------
  // The model DECIDES; a background scan (the plate) may only sharpen its uncertain band and remove static room it
  // took for him. Edges come from a guided filter on the camera's own luma (fast guided filter: coefficients at the
  // processing size, applied per output pixel at the full camera resolution) → no stair-steps, hair follows the picture.
  // Temporal smoothing is on the model's mask only, and off wherever the picture moves → a fast hand never ghosts.
  const FS_MLFUSE = HEAD + SIG + `
  uniform sampler2D u_cam, u_mask, u_plate, u_noise, u_prev; uniform vec2 u_px, u_mpx; uniform vec3 u_gains;
  uniform int u_mirror, u_hasMask, u_hasPlate, u_hasNoise, u_hasPrev; uniform float u_plateW, u_s0, u_temporal, u_mlo, u_mhi, u_sens;
  uniform float u_bandT, u_bs, u_colorT, u_plateAgree, u_lag, u_keyT, u_mfl;
  uniform float u_lamp, u_roomY;   // Dark room + lamp capture (phase 4b): how much, and the dark room's brightness
  uniform sampler2D u_mask2; uniform vec4 u_roi; uniform int u_hasRoi;
  uniform sampler2D u_flow; uniform int u_hasFlow;
  // the hair-aware band's 16 taps: 8 directions × 2 radii, processing pixels at 640 wide (presenter_ml.BAND_TAPS)
  const vec2 BT[16] = vec2[16](vec2(5, 0), vec2(4, 4), vec2(0, 5), vec2(-4, 4), vec2(-5, 0), vec2(-4, -4), vec2(0, -5), vec2(4, -4),
    vec2(11, 0), vec2(8, 8), vec2(0, 11), vec2(-8, 8), vec2(-11, 0), vec2(-8, -8), vec2(0, -11), vec2(8, -8));
  // the colour choke's 32 taps: 8 directions × 4 radii (processing pixels at 640 wide; presenter_ml.COLOR_TAPS)
  const vec2 CT[32] = vec2[32](vec2(8, 0), vec2(6, 6), vec2(0, 8), vec2(-6, 6), vec2(-8, 0), vec2(-6, -6), vec2(0, -8), vec2(6, -6),
    vec2(18, 0), vec2(13, 13), vec2(0, 18), vec2(-13, 13), vec2(-18, 0), vec2(-13, -13), vec2(0, -18), vec2(13, -13),
    vec2(34, 0), vec2(24, 24), vec2(0, 34), vec2(-24, 24), vec2(-34, 0), vec2(-24, -24), vec2(0, -34), vec2(24, -24),
    vec2(60, 0), vec2(42, 42), vec2(0, 60), vec2(-42, 42), vec2(-60, 0), vec2(-42, -42), vec2(0, -60), vec2(42, -42));
  vec3 col2(vec2 q) { return texture(u_cam, q).rgb; }   // bilinear: a 2×2 mean of the camera at the processing size
  float lum(vec2 q) { // the camera's luma at this processing pixel (4 taps: no aliasing from a 1080p camera)
    vec2 h = u_px * 0.25; return 0.25 * (Y(texture(u_cam, q + vec2(h.x, h.y)).rgb) + Y(texture(u_cam, q + vec2(-h.x, h.y)).rgb) +
      Y(texture(u_cam, q + vec2(h.x, -h.y)).rgb) + Y(texture(u_cam, q - h).rgb)); }
  // P9 hand detail pass: inside the crop round his raised hand (u_roi, camera uv) the model's second run (u_mask2,
  // 256×256 of the crop: ≈1.3 camera px a texel) replaces the full-frame mask, faded in over the crop's outer 8 %; it may
  // open gaps but never reach further out than the full-frame mask did (+1.5 of its texels): a crop the model misread
  // cannot add a slab of wall
  float roiW(vec2 q, out vec2 r) { r = (q - u_roi.xy) / u_roi.zw; vec2 e = min(r, 1.0 - r); return u_hasRoi == 1 ? ss(0.0, 0.08, min(e.x, e.y)) : 0.0; }
  float capR(vec2 q, float m2) { vec2 h = u_mpx * 1.5;
    float d = max(max(texture(u_mask, q).r, max(texture(u_mask, q + vec2(h.x, 0.0)).r, texture(u_mask, q - vec2(h.x, 0.0)).r)),
                  max(texture(u_mask, q + vec2(0.0, h.y)).r, texture(u_mask, q - vec2(0.0, h.y)).r));
    // P10: nor cut a hole where the full-frame mask is sure for 2.5 of its texels all round (the crop model misread a
    // dark watch / sleeve as room: holes in his forearm, grey-room IoU 0.981); finger gaps sit nearer its edge
    float e = texture(u_mask, q).r; vec2 h3 = u_mpx * 2.5;
    for (int i = 0; i < 8; i++) { float an = float(i) * 0.785398; e = min(e, texture(u_mask, q + vec2(cos(an), sin(an)) * h3).r); }
    return max(min(m2, max(d, 0.0)), e * ss(0.8, 0.95, e)); }
  float mk(vec2 q) { float m = texture(u_mask, q).r; vec2 r; float w = roiW(q, r); return w > 0.0 ? mix(m, capR(q, texture(u_mask2, r).r), w) : m; }
  float msk(vec2 q) { // the low-res mask, tent-filtered (bilinear alone shows the model's texel grid)
    vec2 h = u_mpx * 0.5; float m = 0.25 * (texture(u_mask, q + h).r + texture(u_mask, q - h).r + texture(u_mask, q + vec2(h.x, -h.y)).r + texture(u_mask, q + vec2(-h.x, h.y)).r);
    vec2 r; float w = roiW(q, r);
    if (w > 0.0) { vec2 h2 = vec2(0.5 / 256.0);
      float m2 = 0.25 * (texture(u_mask2, r + h2).r + texture(u_mask2, r - h2).r + texture(u_mask2, r + vec2(h2.x, -h2.y)).r + texture(u_mask2, r + vec2(-h2.x, h2.y)).r);
      m = mix(m, capR(q, m2), w); }
    return m; }
  void main() {
    vec2 q = u_mirror == 1 ? vec2(1.0 - uv.x, uv.y) : uv;
    float y = lum(q);
    // lag mode: the stale mask is read where this pixel was in the last frame (FS_FLOW), not where it is now
    vec2 fl = u_hasFlow == 1 ? texture(u_flow, uv).rg : vec2(0.0);
    vec2 qm = q + vec2(u_mirror == 1 ? -fl.x : fl.x, fl.y);
    float m = u_hasMask == 1 ? msk(qm) : 0.0;
    // the model's confidence → a firmer logit (its soft 256×144 ramp would otherwise be a wide grey band)
    float mm = clamp((m - u_mlo) / max(1e-3, u_mhi - u_mlo), 0.002, 0.998);
    float L = log(mm / (1.0 - mm));
    // camera motion here (frame difference, 4 neighbours, 3× on dark pixels): where he moves the matte may only
    // SHRINK — no dilated band, no temporal hold that keeps the wall where he just was
    vec4 pv = texture(u_prev, uv);
    float mo = 0.0;
    if (u_hasPrev == 1) {
      mo = abs(y - pv.g);
      for (int i = 0; i < 4; i++) { vec2 o2 = vec2(i == 0 ? 1.0 : i == 1 ? -1.0 : 0.0, i == 2 ? 1.0 : i == 3 ? -1.0 : 0.0) * u_px * 2.0;
        vec2 q2 = u_mirror == 1 ? vec2(1.0 - (uv.x + o2.x), uv.y + o2.y) : uv + o2;
        mo = max(mo, abs(lum(q2) - texture(u_prev, uv + o2).g)); }
      mo *= 1.0 + 2.0 * (1.0 - ss(0.05, 0.3, max(y, pv.g)));
    }
    float moving = ss(0.012, 0.03, mo);
    if (u_hasPlate == 1 && u_plateW > 0.0) {
      // background scan: the 3×3-mean colour difference to the plate re-lit with the tracked exposure / white balance,
      // in units of the camera's noise; chroma counts as much as luma (a grey wall vs a beige face at equal brightness)
      vec3 d = vec3(0.0), cm = vec3(0.0), pm = vec3(0.0);
      for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { vec2 o2 = vec2(i, j) * u_px;
        vec3 cc = texture(u_cam, q + o2).rgb, pp = texture(u_plate, q + o2).rgb * u_gains; cm += cc; pm += pp; d += cc - pp; }
      d /= 9.0; cm /= 9.0; pm /= 9.0;
      // his cast shadow on the wall differs from the empty room too, but only by getting darker in the same colour:
      // such a pixel is no evidence FOR him (it was the band of shadow kept beside his shoulder) — the model decides
      float rt = Y(cm) / max(Y(pm), 0.02);
      vec3 cn = cm / max(cm.r + cm.g + cm.b, 1e-3), pn = pm / max(pm.r + pm.g + pm.b, 1e-3);
      float shade = ss(0.22, 0.38, rt) * (1.0 - ss(0.93, 0.985, rt)) * (1.0 - ss(0.012, 0.03, length(cn - pn)));
      vec3 pc = texture(u_plate, q).rgb * u_gains;
      float s = sig(u_noise, q, Y(pc), u_hasNoise, u_s0) / 2.2 + 0.012;
      float z = length(d) / s * u_sens;
      float fg = ss(2.5, 6.0, z);                      // 1 = differs from the empty room
      float band = 0.0;                                // where the model allows him to be: its mask, dilated
      for (int i = 0; i < 8; i++) { float an = float(i) * 0.785398; band = max(band, mk(q + vec2(cos(an), sin(an)) * u_mpx * 3.0)); }
      band = ss(0.03, 0.3, mix(max(band, m), m, moving));   // moving: the model's own extent, never dilated
      // the model is sure only deep inside him (≈1.0): there a grey shirt matching a grey wall stays; anywhere it is
      // less sure, a pixel that matches the empty room IS the room (the owner's kept wall patches)
      float core = ss(0.93, 0.99, m);
      // the scan may ADD only where it still describes the room here: the taps around this pixel that the model is
      // sure are room must match the scan (an old scan, another camera, the light changed: the scan "differs" from
      // the wall everywhere, and adding there kept the wall between his hand and head). No sure room in reach: the
      // scan's agreement on the whole frame (_plateStats).
      float nb = 0.0, ok = 0.0;
      for (int i = 0; i < 8; i++) { vec2 qt = q + floor(CT[i + 8] * u_bs + 0.5) * u_px;
        float sb = 1.0 - ss(0.03, 0.08, mk(qt));
        vec3 dd = texture(u_cam, qt).rgb - texture(u_plate, qt).rgb * u_gains;
        nb += sb; ok += sb * (1.0 - ss(3.0, 5.0, length(dd) / (s * 1.6))); }
      float agree = nb > 0.5 ? ok / nb : u_plateAgree;
      L += u_plateW * (5.0 * fg * band * (1.0 - shade) * ss(0.6, 0.9, agree) - 9.0 * (1.0 - fg) * (1.0 - 0.85 * core));
    }
    if (u_bandT > 0.0 && u_hasMask == 1) {
      // hair-aware band: the model's weaker guesses (≤ 0.7) far from anything it is fairly sure of are not him — a dark
      // mural curl it half-took for hair (the grey blob at his hairline). Real hair sits a few pixels from its sure
      // head; a sleeve the model gives 0.7 counts as sure for its neighbours. (A colour test against the model's sure
      // room / person nearby was tried and dropped: it thinned every edge by a pixel, IoU −0.0008 on the test clip.)
      float u = ss(0.04, 0.12, m) * (1.0 - ss(0.6, 0.75, m));
      if (u > 0.0) {
        float nf = 0.0;
        for (int i = 0; i < 16; i++) nf += ss(0.65, 0.85, mk(q + floor(BT[i] * u_bs + 0.5) * u_px));
        L -= u_bandT * u * 3.0 * (1.0 - ss(0.5, 3.0, nf));
      }
    }
    if (u_colorT > 0.0 && u_hasMask == 1) {
      // colour choke: where the model is unsure (its 256×144 blob between the raised hand and the head, the band
      // round a moving hand) a FLAT pixel whose colour matches the room the model is sure of nearby, and none of the
      // person it is sure of nearby, is the room. Flat only (an edge pixel is a mix: the guided filter places it),
      // so real edges are not thinned (a plain nearest-colour test cost 0.0008 IoU in P7).
      float u = ss(u_mfl + 0.03, u_mfl + 0.1, m) * (1.0 - ss(0.985, 0.998, m));
      if (u > 0.0) {
        vec2 h2 = u_px * 2.0;
        float gr = max(max(abs(lum(q + vec2(h2.x, 0.0)) - lum(q - vec2(h2.x, 0.0))), abs(lum(q + vec2(0.0, h2.y)) - lum(q - vec2(0.0, h2.y)))),
                       max(abs(lum(q + h2) - lum(q - h2)), abs(lum(q + vec2(h2.x, -h2.y)) - lum(q + vec2(-h2.x, h2.y)))));
        float flt = 1.0 - ss(0.025, 0.06, gr);
        if (flt > 0.0) {
          vec3 c = col2(q);
          float dB = 9.0, dF = 9.0, nB = 0.0, nF = 0.0;
          for (int i = 0; i < 32; i++) { vec2 qt = q + floor(CT[i] * u_bs + 0.5) * u_px; float mt = mk(qt);
            vec3 ct = col2(qt);
            if (mt < u_mfl + 0.04) { dB = min(dB, length(c - ct)); nB += 1.0; }
            else if (mt > 0.96) { dF = min(dF, length(c - ct)); nF += 1.0; } }
          float push = nB > 0.5 && nF > 0.5 ? (1.0 - ss(0.05, 0.1, dB)) * ss(0.14, 0.26, dF) : 0.0;
          L -= u_colorT * 7.0 * u * flt * push;
        }
      }
    }
    if (u_keyT > 0.0 && u_hasMask == 1) {
      // P10 colour key in the model's unsure band (its blurred fingers / the wall between the hand, the arm and the head
      // in a dim room, where the 256-texel mask cannot follow): a pixel whose colour is clearly nearer the colours of the
      // room the model is sure of nearby than any part of him it is sure of nearby is the room, and the other way round.
      // Only when the two answers differ clearly (a dark shirt on a dark wall: no say); a mixed edge pixel sits between
      // them (no say: the guided filter places it).
      float u2 = ss(u_mfl + 0.02, u_mfl + 0.1, m) * (1.0 - ss(0.9, 0.99, m));
      if (u2 > 0.0) {
        vec3 c = 0.2 * (col2(q) + col2(q + vec2(u_px.x, 0.0)) + col2(q - vec2(u_px.x, 0.0)) + col2(q + vec2(0.0, u_px.y)) + col2(q - vec2(0.0, u_px.y)));
        float dB = 9.0, dF = 9.0;
        for (int i = 0; i < 32; i++) { vec2 qt = q + floor(CT[i] * u_bs + 0.5) * u_px; float mt = mk(qt);
          if (mt < u_mfl + 0.04 || mt > 0.96) { vec3 ct = col2(qt); if (mt < u_mfl + 0.04) dB = min(dB, length(c - ct)); else dF = min(dF, length(c - ct)); } }
        if (dB < 8.0 && dF < 8.0) {
          float key = dB / max(dB + dF, 1e-3);
          float conf = ss(0.05, 0.12, max(dB, dF)) * ss(0.45, 0.75, abs(dB - dF) / max(dB + dF, 1e-3));
          L = mix(L, 7.0 * (2.0 * key - 1.0), u_keyT * u2 * conf);
        }
      }
    }
    // P9: the mask is older than the picture (a slow computer: the newest camera frame shown with the last mask) —
    // where the picture moves the matte is choked so no wall band rides along with a moving hand
    // P10: only along the old mask's edge (deep inside him the stale mask is still right, so the choke no longer eats
    // his moving body — P9 lost 78 % of him), and only on pixels whose colour matches the room the stale mask is sure of
    // nearby more than the person it is sure of (a pixel his hand just left looks like the wall; his own skin does not)
    if (u_lag > 0.0 && moving > 0.0 && u_hasMask == 1) {
      float ero = 1.0, dil = 0.0;
      for (int i = 0; i < 16; i++) { float mt = mk(qm + floor(CT[i] * u_bs + 0.5) * u_px); ero = min(ero, mt); dil = max(dil, mt); }
      float edge = 1.0 - ss(0.85, 0.97, ero);
      if (edge > 0.0) {
        vec3 c = col2(q); float dB = 9.0, dF = 9.0;
        for (int i = 0; i < 32; i++) { vec2 o3 = floor(CT[i] * u_bs + 0.5) * u_px, qt = q + o3; float mt = mk(qm + o3); vec3 ct = col2(qt);
          // a tap counts only where the picture did not change there (the stale mask still describes it): a tap the
          // mask calls "him" that is wall now (he left) would otherwise make the wall look like him
          vec2 ut = u_mirror == 1 ? vec2(1.0 - qt.x, qt.y) : qt;
          if (abs(Y(ct) - texture(u_prev, ut).g) > 0.035) continue;
          if (mt < u_mfl + 0.04) dB = min(dB, length(c - ct)); else if (mt > 0.96) dF = min(dF, length(c - ct)); }
        // nearer the room's colours than his; no sure room in reach (60 px): unlike every sure part of him
        float room = dB < 8.0 ? (dF < 8.0 ? ss(-0.03, 0.05, dF - dB) : 1.0) : (dF < 8.0 ? ss(0.1, 0.2, dF) : 0.0);
        L -= u_lag * moving * edge * 14.0 * room;
        //GROW
      }
    }
    // Dark room + lamp (phase 4b; presenter_ml.lamp_logit mirrors it): only he is lit. A low-light temporal denoise of
    // the luma first (still pixels average with the last frame), then a luminance cue: lit pixels right next to the
    // person model are him (lamp-lit hair, shoulders); far from him everything is room — even a bright lamp or window;
    // dark AND unsure near him is room; and the person model's confidence beats darkness — dark hair / a black sweater
    // the model is sure of are kept however dark they are.
    float yl = y;
    if (u_lamp > 0.0) {
      if (u_hasPrev == 1) { float dv = y - pv.g; yl = mix(y, pv.g, 0.6 * exp(-dv * dv / (0.03 * 0.03))); }
      float mq = mk(qm), dl = mq;
      for (int i = 0; i < 8; i++) dl = max(dl, mk(qm + floor(BT[i] * u_bs + 0.5) * u_px));
      float lit = ss(u_roomY * 1.6 + 0.02, u_roomY * 2.6 + 0.07, yl);
      float near = ss(0.03, 0.3, dl), conf = ss(0.5, 0.8, mq);
      float Ll = 4.0 * lit * near * (1.0 - conf) - 6.0 * (1.0 - near) - 3.0 * (1.0 - lit) * (1.0 - ss(0.2, 0.5, mq)) * near;
      L = mix(L, max(L + Ll, 6.0 * conf - 3.0), u_lamp);
    }
    float a = 1.0 / (1.0 + exp(-L));
    if (u_hasMask == 0 && u_hasPlate == 0) a = 0.0;
    if (u_hasPrev == 1 && u_temporal > 0.0) {
      // motion-adaptive: anything moving takes the new value; and where the picture moves the hold may only shrink
      // the matte, never keep the wall where he just was (min with the new value)
      float k = mix(1.0 - u_temporal, 1.0, ss(0.012, 0.045, mo));
      float held = pv.r + (a - pv.r) * k;
      a = mix(held, min(held, a), moving);
    }
    o = vec4(a, u_lamp > 0.0 ? yl : y, 0.0, 1.0);
  }`;
  // P10 lag mode (slow computer: the mask is older than the picture): where did each part of the picture come from?
  // Block matching at a quarter of the processing size (160×90 at 640): a 3×3 block of camera luma (3 px apart) against
  // the last frame's luma (u_prev.g, output space), searched ±15 px in 3-px steps, with a small bias for staying put.
  // A flat block (the wall) or a match no clearly better than "no move" stays at zero. FS_MLFUSE reads the old mask
  // where this pixel was in that frame (motion-compensated), so a fast hand carries its own mask with it.
  const FS_FLOW = HEAD + `
  uniform sampler2D u_cam, u_prev; uniform vec2 u_px; uniform int u_mirror; uniform float u_bs;
  float cy(vec2 u) { vec2 q = u_mirror == 1 ? vec2(1.0 - u.x, u.y) : u; return Y(texture(u_cam, q).rgb); }
  vec2 tap(int k) { return vec2(float(k % 5 - 2), float(k / 5 - 2)); }
  void main() {
    vec2 st = u_px * 3.0 * u_bs; float c[25]; float mx = -1.0, lo = 2.0;
    for (int k = 0; k < 25; k++) { c[k] = cy(uv + tap(k) * st); mx = max(mx, c[k]); lo = min(lo, c[k]); }
    if (mx - lo < 0.03) { o = vec4(0.0, 0.0, 0.0, 1.0); return; }
    float best = 1e9, s0 = 0.0; vec2 bd = vec2(0.0);
    for (int dy = -5; dy <= 5; dy++) for (int dx = -5; dx <= 5; dx++) {
      vec2 d = vec2(float(dx), float(dy)) * st; float s = 0.0;
      for (int k = 0; k < 25; k++) s += abs(c[k] - texture(u_prev, uv + d + tap(k) * st).g);
      s /= 25.0;
      if (dx == 0 && dy == 0) s0 = s;
      s += 0.0007 * length(vec2(float(dx), float(dy)));
      if (s < best) { best = s; bd = d; } }
    if (s0 - best < 0.005) bd = vec2(0.0);
    o = vec4(bd, 0.0, 1.0);
  }`;
  // (I, p, I·p, I·I) for the guided filter
  const FS_GFPACK = HEAD + `
  uniform sampler2D u_src; void main() { vec4 s = texture(u_src, uv); float I = s.g - 0.5, p = s.r; o = vec4(I, p, I * p, I * I); }`;   // I centred: half-float variance stays exact
  // separable box mean, radius u_r processing pixels
  const FS_BOX = HEAD + `
  uniform sampler2D u_src; uniform vec2 u_dir; uniform int u_r;
  void main() { vec4 s = vec4(0.0); for (int i = -8; i <= 8; i++) { if (i < -u_r || i > u_r) continue; s += texture(u_src, uv + u_dir * float(i)); }
    o = s / float(2 * u_r + 1); }`;
  // a = cov(I,p) / (var(I) + ε), b = p̄ − a·Ī
  const FS_GFCOEF = HEAD + `
  uniform sampler2D u_src; uniform float u_eps;
  void main() { vec4 m = texture(u_src, uv); float va = max(m.a - m.r * m.r, 0.0), cv = m.b - m.r * m.g;
    float a = cv / (va + u_eps); o = vec4(a, m.g - a * m.r, 0.0, 1.0); }`;
  // the matte at the processing size (stats, auto-framing, readAlpha, shadows, the room blur): q = Ā·I + B̄
  // P13 — the colour guided filter (He et al. 2010, §3.5 colour guide): the luma guide could not tell an orange shirt or
  // skin from a grey wall of the same brightness (the jagged wall slivers along his shoulder, between fingers and beside
  // the beard came from the blocky 256-texel mask showing through there). Guide = the camera's RGB at the processing
  // size; 13 running means in 4 half-float targets (MRT), a 3×3 solve per pixel, the coefficients (a_r, a_g, a_b, b)
  // smoothed and applied per output pixel to the full-resolution colour. Mirror: presenter_ml (gfColor).
  const HEADM = `#version 300 es
  precision highp float; in vec2 uv; layout(location = 0) out vec4 o0; layout(location = 1) out vec4 o1; layout(location = 2) out vec4 o2; layout(location = 3) out vec4 o3;`;
  const FS_GFPACK3 = HEADM + `
  uniform sampler2D u_src, u_cam; uniform int u_mirror;
  void main() { vec2 q = u_mirror == 1 ? vec2(1.0 - uv.x, uv.y) : uv; vec3 I = texture(u_cam, q).rgb - 0.5; float p = texture(u_src, uv).r;
    o0 = vec4(I, p); o1 = vec4(I.r * I.r, I.r * I.g, I.r * I.b, I.g * I.g); o2 = vec4(I.g * I.b, I.b * I.b, I.r * p, I.g * p); o3 = vec4(I.b * p, 0.0, 0.0, 1.0); }`;
  const FS_BOX4 = HEADM + `
  uniform sampler2D u_s0, u_s1, u_s2, u_s3; uniform vec2 u_dir; uniform int u_r;
  void main() { vec4 a = vec4(0.0), b = vec4(0.0), c = vec4(0.0), d = vec4(0.0);
    for (int i = -8; i <= 8; i++) { if (i < -u_r || i > u_r) continue; vec2 t = uv + u_dir * float(i);
      a += texture(u_s0, t); b += texture(u_s1, t); c += texture(u_s2, t); d += texture(u_s3, t); }
    float n = float(2 * u_r + 1); o0 = a / n; o1 = b / n; o2 = c / n; o3 = d / n; }`;
  const FS_GFCOEF3 = HEAD + `
  uniform sampler2D u_s0, u_s1, u_s2, u_s3; uniform float u_eps;
  void main() { vec4 m0 = texture(u_s0, uv), m1 = texture(u_s1, uv), m2 = texture(u_s2, uv), m3 = texture(u_s3, uv);
    vec3 mi = m0.rgb; float mp = m0.a;
    float vrr = max(m1.r - mi.r * mi.r, 0.0) + u_eps, vrg = m1.g - mi.r * mi.g, vrb = m1.b - mi.r * mi.b;
    float vgg = max(m1.a - mi.g * mi.g, 0.0) + u_eps, vgb = m2.r - mi.g * mi.b, vbb = max(m2.g - mi.b * mi.b, 0.0) + u_eps;
    vec3 cv = vec3(m2.b - mi.r * mp, m2.a - mi.g * mp, m3.r - mi.b * mp);
    vec3 a = inverse(mat3(vrr, vrg, vrb, vrg, vgg, vgb, vrb, vgb, vbb)) * cv;
    o = vec4(a, mp - dot(a, mi)); }`;
  const FS_GFAPPLY3 = HEAD + `
  uniform sampler2D u_coef, u_src, u_cam; uniform int u_mirror; void main() { vec4 c = texture(u_coef, uv); vec4 s = texture(u_src, uv);
    vec2 q = u_mirror == 1 ? vec2(1.0 - uv.x, uv.y) : uv;
    o = vec4(clamp(dot(c.rgb, texture(u_cam, q).rgb - 0.5) + c.a, 0.0, 1.0), s.g, 0.0, 1.0); }`;
  const FS_GFAPPLY = HEAD + `
  uniform sampler2D u_coef, u_src; void main() { vec4 c = texture(u_coef, uv); vec4 s = texture(u_src, uv);
    o = vec4(clamp(c.r * (s.g - 0.5) + c.g, 0.0, 1.0), s.g, 0.0, 1.0); }`;
  // ---- the real room behind him, blurred (Blur background / Dim & blur) ------------------------------------------------
  // normalised convolution: the room weighted by (1 − his matte, slightly grown) so his colour never bleeds into the
  // blur (no halo), then divided by the blurred weight; a strong temporal average keeps the room still and noise-free
  const FS_RBPREP = HEAD + `
  uniform sampler2D u_cam, u_alpha; uniform int u_mirror; uniform vec2 u_apx;
  void main() { vec2 q = u_mirror == 1 ? vec2(1.0 - uv.x, uv.y) : uv;
    float a = texture(u_alpha, uv).r;
    for (int i = 0; i < 8; i++) { float an = float(i) * 0.785398; a = max(a, texture(u_alpha, uv + vec2(cos(an), sin(an)) * u_apx * 3.0).r); }
    float w = (1.0 - a) * (1.0 - a);
    vec3 c = 0.25 * (texture(u_cam, q + u_apx * 0.5).rgb + texture(u_cam, q - u_apx * 0.5).rgb + texture(u_cam, q + vec2(u_apx.x, -u_apx.y) * 0.5).rgb + texture(u_cam, q + vec2(-u_apx.x, u_apx.y) * 0.5).rgb);
    o = vec4(c * w, w); }`;
  const FS_GBLUR = HEAD + `
  uniform sampler2D u_src; uniform vec2 u_dir; uniform float u_sigma;
  void main() { vec4 s = texture(u_src, uv); float wsum = 1.0;
    if (u_sigma < 0.3) { o = s; return; }
    for (int i = 1; i <= 10; i++) { float x = float(i) * u_sigma * 0.32; float w = exp(-x * x / (2.0 * u_sigma * u_sigma));
      s += (texture(u_src, uv + u_dir * x) + texture(u_src, uv - u_dir * x)) * w; wsum += 2.0 * w; }
    o = s / wsum; }`;
  const FS_RBNORM = HEAD + `
  uniform sampler2D u_src, u_wide, u_prev; uniform int u_hasPrev; uniform float u_k;
  void main() { vec4 s = texture(u_src, uv), wd = textureLod(u_wide, uv, 3.0);
    vec3 c = s.a > 0.02 ? s.rgb / s.a : (wd.a > 0.002 ? wd.rgb / wd.a : vec3(0.3));
    if (s.a > 0.002 && s.a <= 0.02) c = mix(wd.a > 0.002 ? wd.rgb / wd.a : c, s.rgb / s.a, s.a / 0.02);
    if (u_hasPrev == 1) { vec3 p = texture(u_prev, uv).rgb; float d = length(c - p);
      float k = mix(u_k, 0.6, ss(0.08, 0.25, d));    // a lamp switched on: follow faster; noise and small changes: still
      c = p + (c - p) * k; }
    o = vec4(c, 1.0); }`;
  // 32×18 cells: part 0 = the camera (rgb) + "surely room" (a = 255 when far from him), part 1 = the plate
  const FS_PLSTAT = HEAD + `
  uniform sampler2D u_cam, u_plate, u_mask, u_alpha; uniform int u_mirror, u_part, u_hasMask;
  void main() { vec2 qa = u_mirror == 1 ? vec2(1.0 - uv.x, uv.y) : uv;
    vec3 c = vec3(0.0); float m = 0.0;
    for (int j = 0; j < 4; j++) for (int i = 0; i < 4; i++) { vec2 d = (vec2(i, j) - 1.5) / vec2(128.0, 72.0);
      c += (u_part == 0 ? texture(u_cam, uv + d).rgb : texture(u_plate, uv + d).rgb); m = max(m, textureLod(u_alpha, qa + d, 2.0).r);
      if (u_hasMask == 1) m = max(m, texture(u_mask, uv + d * 2.5).r); }
    o = vec4(c / 16.0, m < 0.06 ? 1.0 : 0.0); }`;

  const DEF = { chroma: 0.05, luma: 0.30, shadow: 0.62, softness: 0.06, choke: 0.04, feather: 1.2, temporal: 0.55, despill: 0.85,
    segTrust: 0.85, exposure: 0, warmth: 0, tint: 0, contrast: 1, saturation: 1, autoMatch: 0.7, lightDir: [-0.6, -0.3],
    lightColor: [1, 0.95, 0.88], lightStrength: 0.1, rim: 0.1, rimColor: [1, 0.92, 0.8], wrap: 0.35, shadowAmt: 0.3,
    shadowOff: [0.012, 0.018], grain: 0.02, mirror: false, subjectLuma: 0.46, alphaGamma: 1,
    extend: 0, soften: 0, falloff: 0, ambientK: 0, ambient: [0.5, 0.5, 0.5], ao: 0, contact: 0, frameGrain: 0, vignette: 0,
    breathe: 0, breathePeriod: 26, drawBg: false,
    room: "auto", sensitivity: 1, kLo: 2.5, kHi: 5, denoise: 0.8, learn: 0.03, personDenoise: 0.7,
    matte: "ml", plateFuse: 1, mlTemporal: 0.5, gfRadius: 4, gfEps: 0.0012, edgeLo: 0.03, edgeHi: 0.97, mlLo: 0.2, mlHi: 0.8, bandTight: 1, colorChoke: 1,
    bgMode: "none", bgBlur: 0.6, bgDim: 0.45, bgDesat: 0.55, bgStill: 0.2, polishOn: true, polish: 0.6 };

  class KhCutout {
    constructor(canvas, opts) {
      opts = opts || {};
      this.canvas = canvas;
      const gl = canvas.getContext("webgl2", { premultipliedAlpha: true, alpha: true, antialias: false, preserveDrawingBuffer: !!opts.preserve });
      if (!gl) throw new Error("WebGL2 is not available");
      this.gl = gl;
      this.pw = opts.procW || 640; this.ph = opts.procH || 360;
      this.p = Object.assign({}, DEF);
      this.view = 0; this.frame = 0; this.rect = null; this.opacity = 1;
      this.box = [0.3, 0.1, 0.4, 0.9];
      this.autoExp = 0; this.wb = [1, 1, 1]; this.lastStats = null;
      this._buildPrograms(); this._buildTargets();
      this.tCam = this._tex(true); this.tPlate = this._tex(true); this.tMask = this._tex(true); this.tBg = this._tex(true, true);
      this._fill(this.tPlate, [236, 233, 226, 255]); this._fill(this.tMask, [0, 0, 0, 255]);
      this.hasMask = false; this.hasPlate = false; this.hasBg = false; this.bgColor = [0.5, 0.5, 0.5];
      this.hasPrev = false; this.src = null; this.gate = 0; this.whole = 0; this.noPerson = false; this.lostVotes = 0; // the model earns the right to gate (see _stats)
      // no calibrated wall: the wall is learned from the picture itself (_autoPlate) — opts.autoPlate === false keeps
      // the fixed off-white plate of old
      this.autoOn = opts.autoPlate !== false; this.ap = null;
      // dark room: the active mode (wall | dark), tracked gains, measured noise, calibrated noise map
      this.dark = false; this.gains = [1, 1, 1]; this.s0 = 0.02; this.dk = { init: false, n: 0, plateDirty: true, hasPrev: false, s0n: 0 };
      this.tNoise = this._tex(true); this._fill(this.tNoise, [8, 8, 8, 255]); this.hasNoise = false;
      this.tGate = this._tex(true); this._fill(this.tGate, [255, 255, 255, 255]); this.gmap = null;   // regional mask gate (_stats)
      this.roomInfo = { mode: "wall", reason: "", luma: null, noise: null, gains: [1, 1, 1] };
      this._modeVotes = 0;
    }
    _sh(type, src) { const gl = this.gl, s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; }
    _prog(fs) { const gl = this.gl, p = gl.createProgram(); gl.attachShader(p, this._sh(gl.VERTEX_SHADER, VS)); gl.attachShader(p, this._sh(gl.FRAGMENT_SHADER, fs));
      gl.bindAttribLocation(p, 0, "p"); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
      const u = {}; const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
      for (let i = 0; i < n; i++) { const nm = gl.getActiveUniform(p, i).name; u[nm] = gl.getUniformLocation(p, nm); }
      return { p, u }; }
    _buildPrograms() {
      const gl = this.gl;
      this.P = { key: this._prog(FS_KEY), refine: this._prog(FS_REFINE), blur: this._prog(FS_BLUR), temporal: this._prog(FS_TEMPORAL), comp: this._prog(FS_COMP), bg: this._prog(FS_BG), stats: this._prog(FS_STATS), ap: this._prog(FS_AUTOPLATE),
        dn: this._prog(FS_DENOISE), rk: this._prog(FS_ROOMKEY), pm: this._prog(FS_PREMUL), fill: this._prog(FS_FILL), cp: this._prog(FS_COPYPLATE),
        learn: this._prog(FS_LEARN), gst: this._prog(FS_GSTAT),
        mlfuse: this._prog(FS_MLFUSE), gfpack: this._prog(FS_GFPACK), box: this._prog(FS_BOX), gfcoef: this._prog(FS_GFCOEF), gfapply: this._prog(FS_GFAPPLY), gfpack3: this._prog(FS_GFPACK3), box4: this._prog(FS_BOX4), gfcoef3: this._prog(FS_GFCOEF3), gfapply3: this._prog(FS_GFAPPLY3), flow: this._prog(FS_FLOW),
        rbprep: this._prog(FS_RBPREP), gblur: this._prog(FS_GBLUR), rbnorm: this._prog(FS_RBNORM), plstat: this._prog(FS_PLSTAT) };
      this.vbo = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, this.vbo);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1]), gl.STATIC_DRAW);
      this.vao = gl.createVertexArray(); gl.bindVertexArray(this.vao); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    }
    _tex(linear, mip) { const gl = this.gl, t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : linear ? gl.LINEAR : gl.NEAREST);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, linear ? gl.LINEAR : gl.NEAREST);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); return t; }
    _fill(t, rgba) { const gl = this.gl; gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(rgba)); }
    _target(w, h, mip, hf) { const gl = this.gl, t = this._tex(true, mip);
      if (hf && this._hf()) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, w, h, 0, gl.RGBA, gl.HALF_FLOAT, null);
      else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
      const fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
      return { t, fb, w, h }; }
    // P13: four half-float colour attachments on one framebuffer (the colour guided filter's running means)
    _mrt(w, h) { const gl = this.gl, fb = gl.createFramebuffer(), ts = [];
      gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
      for (let i = 0; i < 4; i++) { const t = this._tex(true, false); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, w, h, 0, gl.RGBA, gl.HALF_FLOAT, null);
        gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, t, 0); ts.push(t); }
      gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1, gl.COLOR_ATTACHMENT2, gl.COLOR_ATTACHMENT3]);
      const ok = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE;
      return ok ? { fb, ts, w, h } : null; }
    // half-float render targets (the denoised dark room needs more than 8 bits: a black wall is ~10 code values)
    _hf() { if (this._hfOk === undefined) this._hfOk = !!this.gl.getExtension("EXT_color_buffer_float"); return this._hfOk; }
    _buildTargets() {
      const { pw, ph } = this;
      this.T = { key: this._target(pw, ph), ref: this._target(pw, ph), bh: this._target(pw, ph), bv: this._target(pw, ph),
        tA: this._target(pw, ph, true), tB: this._target(pw, ph, true), stats: this._target(32, 18), ap: this._target(AP_W, AP_H),
        dnA: this._target(pw, ph, false, true), dnB: this._target(pw, ph, false, true), plA: this._target(pw, ph, false, true), plB: this._target(pw, ph, false, true),
        fill: this._target(pw, ph, true, true), pm: this._target(pw, ph, true), gst: this._target(32, 18) };
      this.dnCur = this.T.dnA; this.plCur = this.T.plA;
      if (this.dk) { this.dk.init = false; this.dk.hasPrev = false; this.dk.plateDirty = true; }
      this.cur = this.T.tA; this.prev = this.T.tB;
    }
    resizeProc(pw, ph) { if (pw === this.pw && ph === this.ph) return; this.pw = pw; this.ph = ph; this._buildTargets(); this.hasPrev = false; }
    setSource(src) { this.src = src; }
    setParams(o) { Object.assign(this.p, o || {}); }
    setView(v) { this.view = v === "before" ? 1 : v === "matte" ? 2 : 0; }
    setRect(r) { this.rect = r; }
    setOpacity(a) { this.opacity = Math.max(0, Math.min(1, +a)); }
    _upload(t, src) { const gl = this.gl; gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src); }
    // the scan was made with another camera / at another size (presenter-layer.js compares plate.json with the
    // camera): it is ignored at once, the Camera panel says "Background scan out of date — re-scan"
    setPlateStale(reason) { this.plateForced = reason || ""; if (reason) { this.plateStale = true; this.plateAgree = 0; if (this.roomInfo) this.roomInfo.scan = Object.assign({}, this.roomInfo.scan || {}, { stale: true, reason }); } else if (this.plateStale) { this.plateStale = false; this.plateStaleVotes = 0; } }
    setPlate(src) { this.ap = null; this.mlGains = [1, 1, 1]; this.plateStale = !!this.plateForced; this.plateOff = 0; this.plateStaleVotes = 0; this.plateAgree = 0.5; if (this.roomInfo) delete this.roomInfo.scan; if (this.dk) { this.dk.plateDirty = true; this.dk.init = false; this._modeVotes = 0; this.roomInfo.decided = false; }
      if (!src) { this.hasPlate = false; this._fill(this.tPlate, [236, 233, 226, 255]); return; } this._upload(this.tPlate, src); this.hasPlate = true; this.hasPrev = false; }
    // Calibrate room's noise map: a grey picture, R = σ × 4 (σ 0..0.25); null = measure the noise live
    setNoise(src) { if (!src) { this.hasNoise = false; this._fill(this.tNoise, [8, 8, 8, 255]); return; } this._upload(this.tNoise, src); this.hasNoise = true; }
    room() { return Object.assign({}, this.roomInfo, { active: this.dark ? "dark" : "wall", gains: this.gains.slice(), s0: +this.s0.toFixed(4) }); }
    // extra (P9): {data2: Uint8Array 256×256, roi: [x, y, w, h] camera 0..1} — the hand detail pass (segmenter.js)
    setMask(data, w, h, extra) {
      const gl = this.gl;
      if (!data) { this.hasMask = false; this.hasRoi = false; return; }
      KhCutout.maskFloor(data, this);   // this.maskFloorV: the dim room's wall level (FS_MLFUSE u_mfl)
      gl.bindTexture(gl.TEXTURE_2D, this.tMask); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, w, h, 0, gl.RED, gl.UNSIGNED_BYTE, data); this.hasMask = true; this.maskW = w; this.maskH = h;
      const x = extra || {};
      this.faceOv = x.face && x.face.length === 4 ? x.face.slice(0, 4) : null;   // P12: his face oval (camera uv: cx, cy, rx, ry)
      this.maskModel = x.model || "";   // P11: "multiclass" (Best) is cut at 0.4 (FS_MLFUSE u_mlo / u_mhi)
      if (x.data2 && x.roi) {
        if (!this.tMask2) this.tMask2 = this._tex(true);
        gl.bindTexture(gl.TEXTURE_2D, this.tMask2); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, 256, 256, 0, gl.RED, gl.UNSIGNED_BYTE, x.data2); this.hasRoi = true; this.roi = x.roi.slice(0, 4);
      } else this.hasRoi = false;
    }
    setBackground(src, color) {
      if (color) this.bgColor = color.slice(0, 3);
      if (!src) { this.hasBg = false; return; }
      const gl = this.gl; this._upload(this.tBg, src); gl.generateMipmap(gl.TEXTURE_2D); this.hasBg = true;
    }
    _draw(prog, target, quad) {
      const gl = this.gl;
      gl.bindFramebuffer(gl.FRAMEBUFFER, target ? target.fb : null);
      if (target) gl.viewport(0, 0, target.w, target.h); else gl.viewport(0, 0, this.canvas.width, this.canvas.height);
      gl.uniform1i(prog.u.u_quad, quad ? 1 : 0);
      gl.bindVertexArray(this.vao); gl.drawArrays(gl.TRIANGLES, 0, 6);
    }
    _bind(prog, name, tex, unit) { const gl = this.gl; gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, tex); gl.uniform1i(prog.u[name], unit); }
    process() {
      const gl = this.gl, p = this.p, px = [1 / this.pw, 1 / this.ph];
      if (!this.src) return false;
      if (this.src.readyState !== undefined && this.src.readyState < 2) return false;
      this._upload(this.tCam, this.src);
      gl.disable(gl.BLEND);
      if (p.matte !== "key") {   // the person-model matte (default): model + background scan + guided filter
        this._mlMatte(px);
        this.frame += 1;
        const asy = p.asyncRead !== false && typeof gl.fenceSync === "function";
        if (asy) this._rbPoll();
        if (this.frame % 10 === 1) { if (asy && this.frame > 1) this._rbStart("st", [() => this._statsDraw(1), () => this._statsDraw(0)], (r) => this._stats(r)); else this._stats(); }
        if (this.frame % 8 === 3 && this.hasPlate) { if (asy) this._rbStart("pl", [() => this._plateDraw(0), () => this._plateDraw(1)], (r) => { if (this.hasPlate) this._plateStats(r); }); else this._plateStats(); }
        if (p.bgMode === "blur" || p.bgMode === "dim") this._roomBlur();
        return true;
      }
      const wantDark = p.room === "dark" || (p.room === "auto" && this.roomInfo.mode === "dark");
      if (wantDark !== this.dark) { this.dark = wantDark; this.hasPrev = false; this.dk.init = false; this.dk.hasPrev = false; }
      let P;
      if (this.dark) { this._darkKey(px); }
      else {
      P = this.P.key; gl.useProgram(P.p);
      this._bind(P, "u_cam", this.tCam, 0); this._bind(P, "u_plate", this.tPlate, 1); this._bind(P, "u_mask", this.tMask, 2); this._bind(P, "u_gmap", this.tGate, 3);
      gl.uniform2fv(P.u.u_px, px); gl.uniform1f(P.u.u_chroma, p.chroma); gl.uniform1f(P.u.u_shadow, p.shadow); gl.uniform1f(P.u.u_soft, p.softness);
      gl.uniform1f(P.u.u_luma, p.luma); gl.uniform1f(P.u.u_trust, p.segTrust); gl.uniform1f(P.u.u_gate, this.gate); gl.uniform1f(P.u.u_auto, this.autoPlateActive() ? 1 : 0); gl.uniform1i(P.u.u_hasMask, this.hasMask ? 1 : 0); gl.uniform1i(P.u.u_mirror, p.mirror ? 1 : 0);
      this._draw(P, this.T.key);
      }
      P = this.P.refine; gl.useProgram(P.p); this._bind(P, "u_key", this.T.key.t, 0); gl.uniform2fv(P.u.u_px, px); gl.uniform1f(P.u.u_choke, p.choke); gl.uniform1i(P.u.u_despeckle, this.dark ? 1 : 0);
      this._draw(P, this.T.ref);
      const sig = p.feather * this.pw / 1280;
      P = this.P.blur; gl.useProgram(P.p); gl.uniform1f(P.u.u_sigma, sig);
      this._bind(P, "u_src", this.T.ref.t, 0); gl.uniform2fv(P.u.u_dir, [px[0], 0]); this._draw(P, this.T.bh);
      this._bind(P, "u_src", this.T.bh.t, 0); gl.uniform2fv(P.u.u_dir, [0, px[1]]); this._draw(P, this.T.bv);
      // temporal into the ping-pong target
      const out = this.cur === this.T.tA ? this.T.tB : this.T.tA, prev = this.cur;
      P = this.P.temporal; gl.useProgram(P.p); this._bind(P, "u_cur", this.T.bv.t, 0); this._bind(P, "u_prev", prev.t, 1);
      gl.uniform2fv(P.u.u_px, px); gl.uniform1f(P.u.u_temporal, p.temporal); gl.uniform1f(P.u.u_mscale, this.dark ? 3.0 : 1.0); gl.uniform1i(P.u.u_hasPrev, this.hasPrev ? 1 : 0);
      this._draw(P, out);
      gl.bindTexture(gl.TEXTURE_2D, out.t); gl.generateMipmap(gl.TEXTURE_2D);
      this.prev = prev; this.cur = out; this.hasPrev = true; this.frame += 1;
      if (this.frame % 10 === 1) this._stats();
      if (this.dark) {
        if (this.frame % 2 === 0) this._learn(px);
        if (this.frame % 4 === 1 || this.frame < 6) this._darkStats();
      } else {
        if (this.autoOn && !this.hasPlate && this.frame % 6 === 2) this._autoPlate();
        if (p.room === "auto" && (this.frame < 40 ? this.frame % 5 === 3 : this.frame % 30 === 3)) this._roomProbe();
      }
      return true;
    }
    // ---- dark room ----------------------------------------------------------------------------------------------
    _darkKey(px) {
      const gl = this.gl, p = this.p, dk = this.dk;
      // 1) the plate: a calibrated plate is copied into the learnable target once (alpha = known = 1)
      if (dk.plateDirty || !dk.init) {
        if (this.hasPlate) {
          const C = this.P.cp; gl.useProgram(C.p); this._bind(C, "u_src", this.tPlate, 0);
          this._draw(C, this.T.plA); this._draw(C, this.T.plB); this.plCur = this.T.plA; dk.calib = true;
        } else dk.calib = false;
        dk.plateDirty = false;
      }
      // 2) temporal denoise (camera orientation)
      let P = this.P.dn; gl.useProgram(P.p);
      const dnOut = this.dnCur === this.T.dnA ? this.T.dnB : this.T.dnA;
      this._bind(P, "u_cam", this.tCam, 0); this._bind(P, "u_prev", this.dnCur.t, 1); this._bind(P, "u_noise", this.tNoise, 2);
      gl.uniform2fv(P.u.u_px, px); gl.uniform1f(P.u.u_str, p.denoise); gl.uniform1f(P.u.u_s0, this.s0);
      gl.uniform1i(P.u.u_hasPrev, dk.init ? 1 : 0); gl.uniform1i(P.u.u_hasNoise, this.hasNoise ? 1 : 0);
      this._draw(P, dnOut); this.dnCur = dnOut;
      // 3) an uncalibrated room starts from this picture, knowing only what the person mask says is surely room
      if (!dk.init) {
        if (!dk.calib) this._learn(px, true);
        dk.init = true; dk.n = 0; this.gains = [1, 1, 1];
        if (this.hasMask) this.gate = 1;   // the mask gates from the first frame; _stats still withdraws it if it disagrees
        this._darkStats(true);
      }
      dk.n += 1;
      // 4) the plate premultiplied by known (filled from around) and his colour premultiplied by the last matte
      P = this.P.fill; gl.useProgram(P.p); this._bind(P, "u_plate", this.plCur.t, 0); this._draw(P, this.T.fill);
      gl.bindTexture(gl.TEXTURE_2D, this.T.fill.t); gl.generateMipmap(gl.TEXTURE_2D);
      P = this.P.pm; gl.useProgram(P.p); this._bind(P, "u_dn", this.dnCur.t, 0); this._bind(P, "u_alpha", this.cur.t, 1);
      gl.uniform1i(P.u.u_mirror, p.mirror ? 1 : 0); this._draw(P, this.T.pm);
      gl.bindTexture(gl.TEXTURE_2D, this.T.pm.t); gl.generateMipmap(gl.TEXTURE_2D);
      // 5) the room key + dark fusion → T.key (same layout as the white-wall key)
      P = this.P.rk; gl.useProgram(P.p);
      this._bind(P, "u_dn", this.dnCur.t, 0); this._bind(P, "u_plate", this.plCur.t, 1); this._bind(P, "u_fill", this.T.fill.t, 2);
      this._bind(P, "u_noise", this.tNoise, 3); this._bind(P, "u_mask", this.tMask, 4); this._bind(P, "u_pm", this.T.pm.t, 5); this._bind(P, "u_gmap", this.tGate, 6);
      gl.uniform2fv(P.u.u_px, px); gl.uniform3fv(P.u.u_gains, this.gains); gl.uniform1f(P.u.u_s0, this.s0);
      gl.uniform1f(P.u.u_klo, p.kLo); gl.uniform1f(P.u.u_khi, p.kHi); gl.uniform1f(P.u.u_sens, p.sensitivity); gl.uniform1f(P.u.u_trust, p.segTrust);
      gl.uniform1f(P.u.u_gate, this.gate); gl.uniform1f(P.u.u_denoised, dk.n > 2 ? p.denoise : 0);
      gl.uniform1i(P.u.u_hasMask, this.hasMask ? 1 : 0); gl.uniform1i(P.u.u_hasNoise, this.hasNoise ? 1 : 0);
      gl.uniform1i(P.u.u_mirror, p.mirror ? 1 : 0); gl.uniform1i(P.u.u_calib, dk.calib ? 1 : 0); gl.uniform1i(P.u.u_hasPrev, this.hasPrev ? 1 : 0);
      this._draw(P, this.T.key);
    }
    _learn(px, init) {
      const gl = this.gl, p = this.p, dk = this.dk, P = this.P.learn;
      const out = this.plCur === this.T.plA ? this.T.plB : this.T.plA;
      gl.useProgram(P.p);
      this._bind(P, "u_plate", this.plCur.t, 0); this._bind(P, "u_dn", this.dnCur.t, 1); this._bind(P, "u_alpha", this.cur.t, 2); this._bind(P, "u_mask", this.tMask, 3);
      gl.uniform3fv(P.u.u_gains, this.gains); gl.uniform1f(P.u.u_learn, p.learn);
      gl.uniform1i(P.u.u_calib, dk.calib ? 1 : 0); gl.uniform1i(P.u.u_init, init ? 1 : 0); gl.uniform1i(P.u.u_hasMask, this.hasMask ? 1 : 0);
      gl.uniform1i(P.u.u_mirror, p.mirror ? 1 : 0); gl.uniform1i(P.u.u_hasPrev, (!init && this.hasPrev) ? 1 : 0);
      this._draw(P, out); this.plCur = out;
    }
    _gstat(part) {
      const gl = this.gl, P = this.P.gst; gl.useProgram(P.p);
      this._bind(P, "u_cam", this.tCam, 0); this._bind(P, "u_dn", this.dnCur.t, 1); this._bind(P, "u_plate", this.dark ? this.plCur.t : this.tPlate, 2);
      this._bind(P, "u_alpha", this.cur.t, 3); this._bind(P, "u_mask", this.tMask, 4);
      gl.uniform1i(P.u.u_mirror, this.p.mirror ? 1 : 0); gl.uniform1i(P.u.u_hasMask, this.hasMask ? 1 : 0);
      gl.uniform1i(P.u.u_hasPrev, this.hasPrev ? 1 : 0); gl.uniform1i(P.u.u_calib, (!this.dark || this.dk.calib) ? 1 : 0);
      gl.uniform2fv(P.u.u_px, [1 / this.pw, 1 / this.ph]); gl.uniform3fv(P.u.u_gains, this.gains);
      gl.uniform1i(P.u.u_part, part); this._draw(P, this.T.gst);
      const px = new Uint8Array(32 * 18 * 4); gl.readPixels(0, 0, 32, 18, gl.RGBA, gl.UNSIGNED_BYTE, px); return px;
    }
    // gains (auto exposure / white balance since the plate), the live noise σ0, and the auto room decision
    _darkStats(boot) {
      const a = this._gstat(0), b = this._gstat(1), c = this._gstat(2), n = 32 * 18;
      const r = [[], [], []]; let wq = 0, sq = 0, yr = 0, yp = 0;
      for (let i = 0; i < n; i++) {
        const k = i * 4; yr += c[k] / 255; yp += c[k + 1] / 255;
        const w = a[k + 3] / 255; if (w < 0.6 && !boot) continue;
        for (let ch = 0; ch < 3; ch++) { const f = a[k + ch], pl = b[k + ch]; if (pl >= 3 && f < 250 && pl < 250) r[ch].push(f / pl); }
        if (w >= 0.6) { const e = b[k + 3] / 255 / 4; sq += e * e; wq += 1; }
      }
      yr /= n; yp /= n;
      const med = (v) => { if (v.length < 12) return null; v.sort((x, y) => x - y); return v[v.length >> 1]; };
      const g = r.map(med);
      if (g.every((v) => v != null)) {
        const gc = g.map((v) => Math.max(0.35, Math.min(3, v)));
        const k = boot ? 1 : 0.35;
        this.gains = this.gains.map((v, i) => v + (gc[i] - v) * k);
      }
      if (wq > 10 && this.dk.n > 3) {
        // raw − plate: the plate's own leftover noise adds a little (calibrated: a 24-frame mean; learned: ~a 6-frame one)
        const sd = 3 * Math.sqrt(sq / wq) / (this.dk.calib ? 1.02 : 1.08);   // σ-equivalent (× 3)
        const s0 = sd / (0.35 + Math.sqrt(Math.max(1e-4, yr)));
        if (isFinite(s0) && s0 > 0) this.s0 += (Math.max(0.004, Math.min(0.2, s0)) - this.s0) * (this.dk.s0n++ < 3 ? 0.6 : 0.3);
      }
      this.roomInfo.cells = wq;
      this.roomInfo.luma = +yr.toFixed(3); this.roomInfo.noise = +this.s0.toFixed(4); this.roomInfo.gains = this.gains.map((v) => +v.toFixed(3));
      if (this.p.room === "auto") this._decide(this.hasPlate ? yp : yr);
    }
    // auto room in white-wall mode: is this picture dim enough to be a dark room? (cheap: one 32×18 readback)
    _roomProbe() { const c = this._gstat(2); let yr = 0, yp = 0; for (let i = 0; i < 32 * 18; i++) { yr += c[i * 4] / 255; yp += c[i * 4 + 1] / 255; }
      yr /= 32 * 18; yp /= 32 * 18; this.roomInfo.luma = +yr.toFixed(3); this._decide(this.hasPlate ? yp : yr); }
    _decide(y) {   // hysteresis: dark below 0.20, back to the white-wall key above 0.27, three votes in a row
      const ri = this.roomInfo, want = ri.mode === "dark" ? (y > 0.27 ? "wall" : "dark") : (y < 0.20 ? "dark" : "wall");
      this._modeVotes = want !== ri.mode ? this._modeVotes + 1 : 0;
      if (this._modeVotes >= (ri.decided ? 3 : 1)) { ri.mode = want; this._modeVotes = 0; ri.reason = want === "dark" ? `dim picture (mean ${y.toFixed(2)})` : `bright wall (mean ${y.toFixed(2)})`; }
      ri.decided = true;
    }
    _statsDraw(part) {
      const gl = this.gl, P = this.P.stats; gl.useProgram(P.p);
      this._bind(P, "u_cam", this.tCam, 0); this._bind(P, "u_alpha", this.cur.t, 1); this._bind(P, "u_key", this.T.key.t, 2); this._bind(P, "u_mask", this.tMask, 3);
      gl.uniform1i(P.u.u_mirror, this.p.mirror ? 1 : 0);
      gl.uniform1i(P.u.u_part, part); this._draw(P, this.T.stats);
    }
    // P13 — the 32×18 read-outs (stats, scan check) without a GPU stall: readPixels into a pixel-pack buffer + a fence,
    // the data is picked up on a later frame once the fence has passed (a sync readPixels on this thread waited for the
    // whole frame's GPU work, every 8th / 10th frame). params.asyncRead === false → the old synchronous read.
    _rbStart(name, parts, done) {
      const gl = this.gl, J = this.rbJobs || (this.rbJobs = []);
      if (J.some((j) => j.name === name)) return;
      const bufs = parts.map((draw, i) => {
        draw();
        const key = name + i, B = this.rbBufs || (this.rbBufs = {});
        if (!B[key]) { B[key] = gl.createBuffer(); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, B[key]); gl.bufferData(gl.PIXEL_PACK_BUFFER, 32 * 18 * 4, gl.STREAM_READ); }
        gl.bindBuffer(gl.PIXEL_PACK_BUFFER, B[key]); gl.readPixels(0, 0, 32, 18, gl.RGBA, gl.UNSIGNED_BYTE, 0);
        gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
        return B[key];
      });
      const f = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush();
      J.push({ name, f, bufs, done, age: 0 });
    }
    _rbPoll(all) {
      const gl = this.gl, J = this.rbJobs; if (!J || !J.length) return;
      for (let i = 0; i < J.length;) {
        const j = J[i]; j.age += 1;
        const st = gl.clientWaitSync(j.f, 0, 0);
        // not passed yet: wait (a frame or two); after 4 frames take it anyway (a stall then, rather than stale stats)
        if (st === gl.TIMEOUT_EXPIRED && !all && j.age < 4) { i++; continue; }
        const arr = j.bufs.map((b) => { const a = new Uint8Array(32 * 18 * 4); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, b); gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, 0, a); return a; });
        gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); gl.deleteSync(j.f); J.splice(i, 1);
        j.done(arr);
      }
    }
    _stats(pre) {
      const gl = this.gl;
      let km;
      if (pre) km = pre[0];
      else { this._statsDraw(1); km = new Uint8Array(32 * 18 * 4); gl.readPixels(0, 0, 32, 18, gl.RGBA, gl.UNSIGNED_BYTE, km); }
      // the person model gates the key only when it covers most of what is clearly not the wall: a model that finds
      // just a head (a cartoon, a turned back) must not cut the rest away — then the mask only fills holes
      if (this.hasMask) {
        let kc = 0, mc = 0, both = 0;
        for (let i = 0; i < km.length; i += 4) { const k = km[i] > 127, m = km[i + 1] > 90; kc += k; mc += m; both += k && m; }
        const agree = kc > 8 ? both / kc : 1;
        // regional (A17): the agreement per connected region of the key → a 32×18 gate map; the scalar gate is now
        // "the mask is in use" and the map says where it may cut
        this.lastKm = km.slice(0, 32 * 18 * 4);   // segTrust auto-tune reads it (KhCutout.tuneTrust)
        const rg = KhCutout.regionalGate(km, 32, 18);
        const gm = this.gmap || (this.gmap = new Float32Array(32 * 18).fill(1));
        const up = new Uint8Array(32 * 18 * 4);
        for (let i = 0; i < 32 * 18; i++) { gm[i] += (rg.w[i] - gm[i]) * 0.5; const v = Math.round(gm[i] * 255); up[i * 4] = up[i * 4 + 1] = up[i * 4 + 2] = v; up[i * 4 + 3] = 255; }
        gl.bindTexture(gl.TEXTURE_2D, this.tGate); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 32, 18, 0, gl.RGBA, gl.UNSIGNED_BYTE, up);
        this.gateInfo = { agree: +agree.toFixed(3), good: rg.good, regions: rg.comps.length, off: +(1 - gm.reduce((a, b) => a + b, 0) / gm.length).toFixed(3) };
        this.gate += (1 - this.gate) * 0.5;
      } else this.gate = 0;
      let px;
      if (pre) px = pre[1];
      else { this._statsDraw(0); px = new Uint8Array(32 * 18 * 4); gl.readPixels(0, 0, 32, 18, gl.RGBA, gl.UNSIGNED_BYTE, px); }
      let x0 = 1, y0 = 1, x1 = 0, y1 = 0, sa = 0, sw = 0; const fg = [0, 0, 0], wall = [0, 0, 0];
      for (let j = 0; j < 18; j++) for (let i = 0; i < 32; i++) {
        const k = (j * 32 + i) * 4, a = px[k + 3] / 255;
        for (let c = 0; c < 3; c++) { fg[c] += px[k + c] / 255 * a; wall[c] += px[k + c] / 255 * (1 - a); }
        sa += a; sw += 1 - a;
        if (a > 0.5) { x0 = Math.min(x0, i / 32); x1 = Math.max(x1, (i + 1) / 32); y0 = Math.min(y0, j / 18); y1 = Math.max(y1, (j + 1) / 18); }
      }
      const st = { bbox: x1 > x0 ? [x0, y0, x1, y1] : null, coverage: sa / (32 * 18), fg: fg.map((v) => v / Math.max(sa, 1e-3)), wall: wall.map((v) => v / Math.max(sw, 1e-3)) };
      if (st.bbox) this.box = [st.bbox[0], st.bbox[1], st.bbox[2] - st.bbox[0], st.bbox[3] - st.bbox[1]];
      // Dark room + lamp: the room's brightness (outside him) and his, for the luminance cue and Auto-detect
      // (KhCutout.lampLevels = presenter_ml.lamp_levels: his LIT level is his brightest 15 % of cells — the lamp-lit face
      // — not his average, which a dark sweater drags down to the room's level)
      { const lv = KhCutout.lampLevels(px), ry = lv.room, py = lv.lit;
        this.roomY = this.roomY == null ? ry : this.roomY * 0.7 + ry * 0.3;
        this.lampAuto = KhCutout.lampAuto(this.roomY, py, lv.coverage, !!this.lampAuto);
        st.roomY = +this.roomY.toFixed(3); st.personY = +py.toFixed(3); st.lamp = this.lampOn(); this.litY = py; }
      // auto colour match: the wall is white → per-channel gains; the person's brightness → the set's subject level
      const m = this.p.autoMatch;
      if (this.p.matte !== "key") {
        // person-model matte: the room is not a white reference. Presenter polish keeps exposure and white balance
        // safe for skin: a partial grey-world (whole picture, at most ±6 %) and the face toward a natural level
        // (at most −0.35 / +0.5 stop); with polish off, nothing moves
        const pol = this.p.polishOn === false ? 0 : Math.max(0, Math.min(1, this.p.polish == null ? 0.6 : +this.p.polish));
        const all = [0, 1, 2].map((c) => (fg[c] + wall[c]) / Math.max(1e-3, sa + sw)), gy = (all[0] + all[1] + all[2]) / 3;
        this.sceneY = 0.299 * all[0] + 0.587 * all[1] + 0.114 * all[2];   // P13: the guided filter's eps follows it
        const g = all.map((v) => 1 + Math.max(-0.06, Math.min(0.06, gy / Math.max(1e-3, v) - 1)) * 0.6 * pol);
        this.wb = this.wb.map((v, i) => v + (g[i] - v) * 0.3);
        if (sa > 4) {
          const yl = 0.299 * st.fg[0] + 0.587 * st.fg[1] + 0.114 * st.fg[2];
          const want = Math.max(-0.35, Math.min(0.5, Math.log2(Math.max(0.02, this.p.subjectLuma || 0.42) / Math.max(0.02, yl)))) * pol;
          this.autoExp += (want - this.autoExp) * 0.2;
        }
        // nobody in the picture for ~1 s (3 read-outs) → the plain camera (see u_whole); someone back → at once
        const nobody = !this.hasMask && !this.hasPlate ? true : sa < 6;
        this.lostVotes = nobody ? this.lostVotes + 1 : 0;
        this.noPerson = nobody && (this.lostVotes >= 3 || !this.hasMask);
        st.noPerson = this.noPerson;
        this.lastStats = st;
        return st;
      }
      if (sw > 20) {
        const wl = (wall[0] + wall[1] + wall[2]) / 3 / sw;
        const g = wall.map((v) => Math.max(0.7, Math.min(1.4, wl / Math.max(1e-3, v / sw))));
        this.wb = this.wb.map((v, i) => v + (1 + (g[i] - 1) * m - v) * 0.3);
      }
      if (sa > 4) {
        const yl = 0.299 * st.fg[0] + 0.587 * st.fg[1] + 0.114 * st.fg[2];
        const want = Math.max(-1, Math.min(1, Math.log2(Math.max(0.02, this.p.subjectLuma) / Math.max(0.02, yl)))) * m;
        this.autoExp += (want - this.autoExp) * 0.25;
      }
      this.lastStats = st;
      return st;
    }
    autoPlateActive() { return !!(this.autoOn && !this.hasPlate && this.ap && this.ap.known > 0); }
    // The wall without Calibrate wall: a dim room, a lamp, a grey wall are nothing like the fixed off-white plate, so
    // the key kept half the room. Cells that are surely the wall — away from the person mask, or (no mask) already
    // keyed out — are learned (running average, follows auto-exposure); the cells behind the person are filled from
    // their neighbours. The key then compares each pixel with ITS wall: shadow-aware ratio + colour, as with a plate.
    _autoPlate() {
      const gl = this.gl, P = this.P.ap, n = AP_W * AP_H;
      gl.useProgram(P.p);
      this._bind(P, "u_cam", this.tCam, 0); this._bind(P, "u_alpha", this.cur.t, 1); this._bind(P, "u_mask", this.tMask, 2); this._bind(P, "u_key", this.T.key.t, 3);
      gl.uniform1i(P.u.u_mirror, this.p.mirror ? 1 : 0); gl.uniform1i(P.u.u_hasMask, this.hasMask ? 1 : 0);
      gl.uniform1i(P.u.u_part, 0); this._draw(P, this.T.ap);
      const cam = new Uint8Array(n * 4); gl.readPixels(0, 0, AP_W, AP_H, gl.RGBA, gl.UNSIGNED_BYTE, cam);
      gl.uniform1i(P.u.u_part, 1); this._draw(P, this.T.ap);
      const ma = new Uint8Array(n * 4); gl.readPixels(0, 0, AP_W, AP_H, gl.RGBA, gl.UNSIGNED_BYTE, ma);
      const ap = this.ap || (this.ap = { wall: new Float32Array(n * 3), conf: new Float32Array(n), known: 0, out: new Uint8Array(n * 4) });
      const useMask = this.hasMask; // a mask that has arrived is the surest guide
      let known = 0;
      for (let i = 0; i < n; i++) {
        const m = ma[i * 4] / 255, a = ma[i * 4 + 1] / 255, strong = ma[i * 4 + 2] / 255;
        // never learn what is clearly not a wall (much darker than the wall estimate, or another colour): a person
        // the model misses (turned away, a cartoon) must not fade into the plate
        const wallCell = strong < 0.3 && (useMask ? m < 0.12 : a < 0.25);
        if (wallCell) {
          const k = ap.conf[i] > 0 ? 0.3 : 1;
          for (let c = 0; c < 3; c++) ap.wall[i * 3 + c] += (cam[i * 4 + c] / 255 - ap.wall[i * 3 + c]) * k;
          ap.conf[i] = 1;
        }
        if (ap.conf[i] > 0) known += 1;
      }
      ap.known = known;
      if (known < n * 0.04) return; // too little wall seen yet: keep the plate as it is
      // fill the unknown cells (behind the person) from the known ones: a few rounds of neighbour averaging
      const fill = Float32Array.from(ap.wall), have = Uint8Array.from(ap.conf, (v) => (v > 0 ? 1 : 0));
      for (let it = 0; it < 64; it++) {
        let missing = 0;
        const nf = Float32Array.from(fill), nh = Uint8Array.from(have);
        for (let y = 0; y < AP_H; y++) for (let x = 0; x < AP_W; x++) {
          const i = y * AP_W + x; if (have[i]) continue;
          let s0 = 0, s1 = 0, s2 = 0, cnt = 0;
          for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
            const xx = x + dx, yy = y + dy; if (xx < 0 || yy < 0 || xx >= AP_W || yy >= AP_H) continue;
            const j = yy * AP_W + xx; if (!have[j]) continue;
            s0 += fill[j * 3]; s1 += fill[j * 3 + 1]; s2 += fill[j * 3 + 2]; cnt += 1;
          }
          if (cnt) { nf[i * 3] = s0 / cnt; nf[i * 3 + 1] = s1 / cnt; nf[i * 3 + 2] = s2 / cnt; nh[i] = 1; } else missing += 1;
        }
        fill.set(nf); have.set(nh);
        if (!missing) break;
      }
      for (let i = 0; i < n; i++) for (let c = 0; c < 4; c++) ap.out[i * 4 + c] = c === 3 ? 255 : Math.round(Math.min(1, fill[i * 3 + c]) * 255);
      gl.bindTexture(gl.TEXTURE_2D, this.tPlate); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, AP_W, AP_H, 0, gl.RGBA, gl.UNSIGNED_BYTE, ap.out);
    }
    // ---------------------------------------------------------------- person-model matte (see FS_MLFUSE)
    _mlTargets() {
      if (this.M && this.M.pw === this.pw && this.M.ph === this.ph) return this.M;
      const hf = this._hf(), pw = this.pw, ph = this.ph, rw = 320, rh = 180;
      this.M = { pw, ph, hf, a: this._target(pw, ph), b: this._target(pw, ph), pack: this._target(pw, ph, false, true), h: this._target(pw, ph, false, true),
        v: this._target(pw, ph, false, true), coef: this._target(pw, ph, false, true), cm: this._target(pw, ph, false, true),
        rb: this._target(rw, rh, false, true), rbh: this._target(rw, rh, false, true), rbv: this._target(rw, rh, true, true),
        rbA: this._target(rw, rh), rbB: this._target(rw, rh), flow: this._target(Math.round(pw / 4), Math.round(ph / 4), false, true), rw, rh, cur: null, prev: null, hasPrev: false, rbPrev: null, rbHas: false };
      this.M.cur = this.M.a; this.M.prev = this.M.b;
      if (hf) { this.M.g4a = this._mrt(pw, ph); this.M.g4b = this._mrt(pw, ph); }
      return this.M;
    }
    _mlMatte(px) {
      const gl = this.gl, p = this.p, M = this._mlTargets();
      const useFlow = !!(p.maskLag && M.hasPrev && M.hf && this.hasMask && p.lagFlow !== 0);
      let P;
      if (useFlow) { P = this.P.flow; gl.useProgram(P.p); this._bind(P, "u_cam", this.tCam, 0); this._bind(P, "u_prev", M.cur.t, 1);
        gl.uniform2fv(P.u.u_px, px); gl.uniform1i(P.u.u_mirror, p.mirror ? 1 : 0); gl.uniform1f(P.u.u_bs, this.pw / 640); this._draw(P, M.flow); }
      P = this.P.mlfuse; gl.useProgram(P.p);
      this._bind(P, "u_cam", this.tCam, 0); this._bind(P, "u_mask", this.tMask, 1); this._bind(P, "u_plate", this.tPlate, 2);
      this._bind(P, "u_noise", this.tNoise, 3); this._bind(P, "u_prev", M.cur.t, 4);
      this._bind(P, "u_mask2", this.hasRoi ? this.tMask2 : this.tMask, 5);
      this._bind(P, "u_flow", M.flow.t, 6); gl.uniform1i(P.u.u_hasFlow, useFlow ? 1 : 0); gl.uniform1i(P.u.u_hasRoi, this.hasRoi ? 1 : 0);
      gl.uniform4fv(P.u.u_roi, this.hasRoi ? this.roi : [0, 0, 1, 1]); gl.uniform1f(P.u.u_lag, p.maskLag ? 1 : 0);
      gl.uniform2fv(P.u.u_px, px); gl.uniform2fv(P.u.u_mpx, [1 / (this.maskW || 256), 1 / (this.maskH || 144)]); gl.uniform3fv(P.u.u_gains, this.mlGains || [1, 1, 1]);
      gl.uniform1i(P.u.u_mirror, p.mirror ? 1 : 0); gl.uniform1i(P.u.u_hasMask, this.hasMask ? 1 : 0); gl.uniform1i(P.u.u_hasPlate, this.hasPlate && !this.plateStale ? 1 : 0);
      gl.uniform1i(P.u.u_hasNoise, this.hasNoise ? 1 : 0); gl.uniform1i(P.u.u_hasPrev, M.hasPrev ? 1 : 0);
      gl.uniform1f(P.u.u_plateW, p.plateFuse == null ? 1 : +p.plateFuse); gl.uniform1f(P.u.u_s0, this.mlS0 || 0.02);
      gl.uniform1f(P.u.u_temporal, Math.max(0, Math.min(0.9, p.mlTemporal == null ? 0.5 : +p.mlTemporal)));
      // P11: Best's (multiclass) mask is cut at 0.4, not 0.5 — its soft curly-hair edge sat at 0.4…0.5 (grey-room IoU
      // 0.9834 → 0.9852); a look's own mlLo / mlHi still apply, moved the same way (presenter_ml.MODEL_CUT)
      const mco = this.maskModel === "multiclass" ? 0.1 : 0;
      gl.uniform1f(P.u.u_mlo, (p.mlLo == null ? 0.2 : +p.mlLo) - mco); gl.uniform1f(P.u.u_mhi, (p.mlHi == null ? 0.8 : +p.mlHi) - mco);
      gl.uniform1f(P.u.u_sens, p.sensitivity || 1);
      gl.uniform1f(P.u.u_lamp, this.lampOn()); gl.uniform1f(P.u.u_roomY, Math.max(0.005, Math.min(0.25, this.roomY == null ? 0.06 : this.roomY)));
      gl.uniform1f(P.u.u_bandT, p.bandTight == null ? 1 : +p.bandTight); gl.uniform1f(P.u.u_bs, this.pw / 640);
      gl.uniform1f(P.u.u_colorT, p.colorChoke == null ? 1 : +p.colorChoke); gl.uniform1f(P.u.u_keyT, p.colorKey == null ? 1 : +p.colorKey); gl.uniform1f(P.u.u_mfl, p.maskFloor === 0 ? 0 : (this.maskFloorV || 0)); gl.uniform1f(P.u.u_plateAgree, this.plateAgree == null ? 0.5 : this.plateAgree);
      const nxt = M.cur === M.a ? M.b : M.a;
      this._draw(P, nxt); M.prev = M.cur; M.cur = nxt; M.hasPrev = true;
      const out = this.cur === this.T.tA ? this.T.tB : this.T.tA;
      // P13: eps follows the scene's brightness — an edge's contrast scales with the exposure, so a dim room's
      // edges (contrast² below a fixed eps) fell back to the blocky mask (soft, notched fingers in the dark); the floor
      // (0.35×: 0.15× let the very dark room's sensor noise widen the halo) keeps noise out (gfAdapt 0 = the fixed eps). Mirror: presenter_ml (gf_eps).
      const eps0 = p.gfEps == null ? 0.0012 : +p.gfEps;
      const eps = p.gfAdapt === 0 ? eps0 : eps0 * Math.max(p.gfFloor == null ? 0.35 : +p.gfFloor, Math.min(1, Math.pow((this.sceneY || 0.42) / 0.42, 2)));
      this.gfEpsV = eps;
      const col = M.hf && p.gfColor !== 0 && M.g4a && M.g4b;
      this.gfCol = !!col;
      if (col) {    // colour guided filter (FS_GFPACK3 …)
        const r = Math.max(1, Math.min(8, Math.round((p.gfRadius == null ? 4 : +p.gfRadius) * this.pw / 640)));
        const drawM = (P, T) => { gl.bindFramebuffer(gl.FRAMEBUFFER, T.fb); gl.viewport(0, 0, T.w, T.h); gl.uniform1i(P.u.u_quad, 0); gl.bindVertexArray(this.vao); gl.drawArrays(gl.TRIANGLES, 0, 6); };
        P = this.P.gfpack3; gl.useProgram(P.p); this._bind(P, "u_src", M.cur.t, 0); this._bind(P, "u_cam", this.tCam, 1); gl.uniform1i(P.u.u_mirror, p.mirror ? 1 : 0); drawM(P, M.g4a);
        P = this.P.box4; gl.useProgram(P.p); gl.uniform1i(P.u.u_r, r);
        for (let i = 0; i < 4; i++) this._bind(P, "u_s" + i, M.g4a.ts[i], i); gl.uniform2fv(P.u.u_dir, [px[0], 0]); drawM(P, M.g4b);
        for (let i = 0; i < 4; i++) this._bind(P, "u_s" + i, M.g4b.ts[i], i); gl.uniform2fv(P.u.u_dir, [0, px[1]]); drawM(P, M.g4a);
        P = this.P.gfcoef3; gl.useProgram(P.p); for (let i = 0; i < 4; i++) this._bind(P, "u_s" + i, M.g4a.ts[i], i); gl.uniform1f(P.u.u_eps, eps); this._draw(P, M.coef);
        P = this.P.box; gl.useProgram(P.p); gl.uniform1i(P.u.u_r, r);
        this._bind(P, "u_src", M.coef.t, 0); gl.uniform2fv(P.u.u_dir, [px[0], 0]); this._draw(P, M.h);
        this._bind(P, "u_src", M.h.t, 0); gl.uniform2fv(P.u.u_dir, [0, px[1]]); this._draw(P, M.cm);
        P = this.P.gfapply3; gl.useProgram(P.p); this._bind(P, "u_coef", M.cm.t, 0); this._bind(P, "u_src", M.cur.t, 1); this._bind(P, "u_cam", this.tCam, 2); gl.uniform1i(P.u.u_mirror, p.mirror ? 1 : 0); this._draw(P, out);
      } else if (M.hf) {   // guided filter (He et al. 2010) on the camera luma, coefficients smoothed again (fast guided filter)
        const r = Math.max(1, Math.min(8, Math.round((p.gfRadius == null ? 4 : +p.gfRadius) * this.pw / 640)));
        P = this.P.gfpack; gl.useProgram(P.p); this._bind(P, "u_src", M.cur.t, 0); this._draw(P, M.pack);
        P = this.P.box; gl.useProgram(P.p); gl.uniform1i(P.u.u_r, r);
        this._bind(P, "u_src", M.pack.t, 0); gl.uniform2fv(P.u.u_dir, [px[0], 0]); this._draw(P, M.h);
        this._bind(P, "u_src", M.h.t, 0); gl.uniform2fv(P.u.u_dir, [0, px[1]]); this._draw(P, M.v);
        P = this.P.gfcoef; gl.useProgram(P.p); this._bind(P, "u_src", M.v.t, 0); gl.uniform1f(P.u.u_eps, eps); this._draw(P, M.coef);
        P = this.P.box; gl.useProgram(P.p); gl.uniform1i(P.u.u_r, r);
        this._bind(P, "u_src", M.coef.t, 0); gl.uniform2fv(P.u.u_dir, [px[0], 0]); this._draw(P, M.h);
        this._bind(P, "u_src", M.h.t, 0); gl.uniform2fv(P.u.u_dir, [0, px[1]]); this._draw(P, M.cm);
        P = this.P.gfapply; gl.useProgram(P.p); this._bind(P, "u_coef", M.cm.t, 0); this._bind(P, "u_src", M.cur.t, 1); this._draw(P, out);
      } else {      // no float render targets: the fused mask itself, lightly feathered
        P = this.P.blur; gl.useProgram(P.p); gl.uniform1f(P.u.u_sigma, 1.0);
        this._bind(P, "u_src", M.cur.t, 0); gl.uniform2fv(P.u.u_dir, [px[0], 0]); this._draw(P, this.T.bh);
        this._bind(P, "u_src", this.T.bh.t, 0); gl.uniform2fv(P.u.u_dir, [0, px[1]]); this._draw(P, out);
      }
      gl.bindTexture(gl.TEXTURE_2D, out.t); gl.generateMipmap(gl.TEXTURE_2D);
      this.prev = this.cur; this.cur = out; this.hasPrev = true;
    }
    // the real room, blurred behind him (bgMode blur | dim): 320×180, normalised convolution, temporal average
    _roomBlur() {
      const gl = this.gl, p = this.p, M = this._mlTargets();
      let P = this.P.rbprep; gl.useProgram(P.p);
      this._bind(P, "u_cam", this.tCam, 0); this._bind(P, "u_alpha", this.cur.t, 1);
      gl.uniform1i(P.u.u_mirror, p.mirror ? 1 : 0); gl.uniform2fv(P.u.u_apx, [1 / M.rw, 1 / M.rh]); this._draw(P, M.rb);
      const strength = Math.max(0, Math.min(1, p.bgBlur == null ? 0.6 : +p.bgBlur));
      const sig = 1.5 + strength * 13;   // in 320-px units: 0.5 % … 4.5 % of the width (Meet-like ≈ 0.6)
      P = this.P.gblur; gl.useProgram(P.p); gl.uniform1f(P.u.u_sigma, sig);
      this._bind(P, "u_src", M.rb.t, 0); gl.uniform2fv(P.u.u_dir, [1 / M.rw, 0]); this._draw(P, M.rbh);
      this._bind(P, "u_src", M.rbh.t, 0); gl.uniform2fv(P.u.u_dir, [0, 1 / M.rh]); this._draw(P, M.rbv);
      gl.bindTexture(gl.TEXTURE_2D, M.rbv.t); gl.generateMipmap(gl.TEXTURE_2D);
      const nxt = M.rbPrev === M.rbA ? M.rbB : M.rbA;
      P = this.P.rbnorm; gl.useProgram(P.p);
      this._bind(P, "u_src", M.rbv.t, 0); this._bind(P, "u_wide", M.rbv.t, 1); this._bind(P, "u_prev", (M.rbPrev || M.rbA).t, 2);
      gl.uniform1i(P.u.u_hasPrev, M.rbHas ? 1 : 0); gl.uniform1f(P.u.u_k, Math.max(0.05, Math.min(1, p.bgStill == null ? 0.2 : +p.bgStill)));
      this._draw(P, nxt); M.rbPrev = nxt; M.rbHas = true;
    }
    // exposure / white balance since the background scan (per-channel gains on surely-room cells) + "the camera moved
    // or the light changed" (what is left after the gains stays large for ~2 s)
    _plateDraw(part) {
      const gl = this.gl, P = this.P.plstat; gl.useProgram(P.p);
      this._bind(P, "u_cam", this.tCam, 0); this._bind(P, "u_plate", this.tPlate, 1); this._bind(P, "u_mask", this.tMask, 2); this._bind(P, "u_alpha", this.cur.t, 3);
      gl.uniform1i(P.u.u_mirror, this.p.mirror ? 1 : 0); gl.uniform1i(P.u.u_hasMask, this.hasMask ? 1 : 0);
      gl.uniform1i(P.u.u_part, part); this._draw(P, this.T.stats);
    }
    _plateStats(pre) {
      if (!this.hasPlate) return;
      const gl = this.gl;
      let a, b;
      if (pre) { a = pre[0]; b = pre[1]; }
      else { this._plateDraw(0); a = new Uint8Array(32 * 18 * 4); gl.readPixels(0, 0, 32, 18, gl.RGBA, gl.UNSIGNED_BYTE, a);
        this._plateDraw(1); b = new Uint8Array(32 * 18 * 4); gl.readPixels(0, 0, 32, 18, gl.RGBA, gl.UNSIGNED_BYTE, b); }
      const r = [[], [], []], cells = [];
      for (let i = 0; i < 32 * 18; i++) {
        const k = i * 4; if (a[k + 3] < 200) continue;   // a cell near him
        cells.push(k);
        for (let c = 0; c < 3; c++) if (b[k + c] > 6 && b[k + c] < 250 && a[k + c] < 250) r[c].push(a[k + c] / b[k + c]);
      }
      const med = (v) => { if (v.length < 20) return null; v.sort((x, y) => x - y); return v[v.length >> 1]; };
      const g = r.map(med), cur = this.mlGains || [1, 1, 1];
      if (g.every((v) => v != null)) this.mlGains = cur.map((v, i) => v + (Math.max(0.4, Math.min(2.5, g[i])) - v) * 0.4);
      // residual after the gains: the share of room cells that still differ clearly from the scan
      let off = 0;
      for (const k of cells) { let d = 0; for (let c = 0; c < 3; c++) d += Math.abs(a[k + c] - b[k + c] * this.mlGains[c]) / 255; if (d / 3 > 0.09) off += 1; }
      // (he sits close to the camera: few room cells — 12 are enough to judge; fewer: no verdict this round)
      if (cells.length >= 12) {
        const frac = off / cells.length;
        this.plateOff = (this.plateOff || 0) * 0.7 + frac * 0.3;
        this.plateAgree = 1 - this.plateOff;
        if (!this.plateStale && this.plateOff > 0.35) this.plateStaleVotes = (this.plateStaleVotes || 0) + 1; else if (this.plateOff < 0.2) this.plateStaleVotes = 0;
      }
      const gm = (this.mlGains[0] + this.mlGains[1] + this.mlGains[2]) / 3;
      // the exposure / white balance moved far from the scan's (another camera, a lamp on or off): re-lighting a scan
      // that far is a guess, so it no longer counts
      const drift = Math.max(Math.abs(Math.log2(gm)), Math.abs(Math.log2(this.mlGains[0] / this.mlGains[2])) * 2);
      this.plateStale = !!this.plateForced || (this.plateStaleVotes || 0) >= 6 || (this.plateStale && this.plateOff > 0.2) || drift > 0.7;
      if (this.plateStale) this.plateAgree = 0;
      this.roomInfo.scan = { gains: this.mlGains.map((v) => +v.toFixed(3)), off: +(this.plateOff || 0).toFixed(3), stale: !!this.plateStale,
        reason: !this.plateStale ? "" : this.plateForced ? this.plateForced : drift > 0.7 || Math.abs(Math.log2(gm)) > 0.8 ? "the light changed a lot" : "the camera moved or the room changed" };
    }
    stats() { return this.lastStats; }
    /** Dark room + lamp capture: 1 = on (params.capture "dark-room"), auto = when the room is dim and he is lit. */
    lampOn() { const c = this.p.capture; return c === "dark-room" ? 1 : c === "auto" && this.lampAuto ? 1 : 0; }
    composite() {
      const gl = this.gl, p = this.p, P = this.P.comp, cw = this.canvas.width, ch = this.canvas.height;
      gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, cw, ch);
      gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
      if (this.opacity <= 0.001) return;
      gl.useProgram(P.p);
      this._bind(P, "u_cam", this.tCam, 0); this._bind(P, "u_alpha", this.cur.t, 1); this._bind(P, "u_plate", this.dark ? this.plCur.t : this.tPlate, 2); this._bind(P, "u_bg", this.tBg, 3);
      gl.uniform3fv(P.u.u_plateGain, this.dark ? this.gains : [1, 1, 1]);
      this._bind(P, "u_dnc", this.dnCur.t, 4); gl.uniform1f(P.u.u_dnMix, this.dark && this.dk.init ? Math.max(0, Math.min(1, p.personDenoise != null ? p.personDenoise : 0.7)) : 0);
      const sc = cw / 1920, r = this.rect || { x: 0, y: 0, w: 1920, h: 1080 };
      gl.uniform4fv(P.u.u_rect, [r.x * sc, r.y * sc, r.w * sc, r.h * sc]); gl.uniform2fv(P.u.u_out, [cw, ch]);
      gl.uniform2fv(P.u.u_px, [1 / this.pw, 1 / this.ph]);
      gl.uniform1i(P.u.u_view, this.view); gl.uniform1i(P.u.u_mirror, p.mirror ? 1 : 0); gl.uniform1i(P.u.u_hasBg, this.hasBg ? 1 : 0);
      { const sw = Array.isArray(p.camSw) ? p.camSw : null; if (P.u.u_sw1) { gl.uniform4f(P.u.u_sw1, sw ? sw[0] : 0, sw ? sw[1] : 0, sw ? sw[2] : 0, sw ? sw[3] : 0); gl.uniform4f(P.u.u_sw2, sw ? sw[4] : 0, sw ? sw[5] : 0, sw ? sw[6] : 0, sw ? 1 : 0); } }
      gl.uniform1f(P.u.u_despill, p.despill); gl.uniform1f(P.u.u_exposure, p.exposure + this.autoExp); gl.uniform1f(P.u.u_warmth, p.warmth);
      gl.uniform1f(P.u.u_tint, p.tint); gl.uniform1f(P.u.u_contrast, p.contrast); gl.uniform1f(P.u.u_sat, p.saturation);
      gl.uniform3fv(P.u.u_wb, this.wb); gl.uniform3fv(P.u.u_lightColor, p.lightColor); gl.uniform3fv(P.u.u_rimColor, p.rimColor); gl.uniform3fv(P.u.u_bgColor, this.bgColor);
      gl.uniform2fv(P.u.u_lightDir, p.lightDir); gl.uniform2fv(P.u.u_shadowOff, p.shadowOff); gl.uniform4fv(P.u.u_box, this.box);
      gl.uniform1f(P.u.u_lightStrength, p.lightStrength); gl.uniform1f(P.u.u_rim, p.rim); gl.uniform1f(P.u.u_wrap, p.wrap);
      gl.uniform1f(P.u.u_shadow, p.shadowAmt); gl.uniform1f(P.u.u_grain, p.grain); gl.uniform1f(P.u.u_frame, this.frame % 997); gl.uniform1f(P.u.u_opacity, this.opacity); gl.uniform1f(P.u.u_gamma, p.alphaGamma || 1);
      gl.uniform1f(P.u.u_extend, p.extend || 0); gl.uniform1f(P.u.u_soften, p.soften || 0); gl.uniform1f(P.u.u_falloff, p.falloff || 0);
      gl.uniform1f(P.u.u_ambientK, p.ambientK || 0); gl.uniform3fv(P.u.u_ambient, p.ambient || [0.5, 0.5, 0.5]);
      const ml = p.matte !== "key" && this.M, rmode = this.view === 0 && ml && (p.bgMode === "blur" || p.bgMode === "dim") && this.M.rbHas ? (p.bgMode === "dim" ? 2 : 1) : 0;
      // no-person fallback: ease toward the plain camera picture (≈0.4 s) when the person model finds nobody
      // (no model mask at all: there is no cut-out to fade from → at once)
      this.whole = ml && this.noPerson && !this.hasMask ? 1 : this.whole + ((ml && this.noPerson ? 1 : 0) - this.whole) * 0.12; if (this.whole < 0.003) this.whole = 0;
      gl.uniform1f(P.u.u_whole, this.view === 0 || this.view === 2 ? this.whole : 0);
      gl.uniform1i(P.u.u_ml, ml && this.M.hf ? 1 : 0); gl.uniform1i(P.u.u_gfc, ml && this.gfCol ? 1 : 0); gl.uniform1f(P.u.u_decon, ml ? (p.decon == null ? 1 : +p.decon) : 0); gl.uniform1f(P.u.u_hairRim, p.hairRim == null ? 1 : +p.hairRim); this._bind(P, "u_coef", ml ? this.M.cm.t : this.tMask, 5);
      gl.uniform1i(P.u.u_room, rmode); this._bind(P, "u_roomBg", ml && this.M.rbPrev ? this.M.rbPrev.t : this.tMask, 6);
      gl.uniform1f(P.u.u_edgeLo, p.edgeLo == null ? 0.03 : +p.edgeLo); gl.uniform1f(P.u.u_edgeHi, p.edgeHi == null ? 0.97 : +p.edgeHi);
      gl.uniform1f(P.u.u_bgDim, Math.max(0, Math.min(0.9, p.bgDim == null ? 0.45 : +p.bgDim))); gl.uniform1f(P.u.u_bgDesat, Math.max(0, Math.min(1, p.bgDesat == null ? 0.55 : +p.bgDesat)));
      const pol = p.polishOn === false ? 0 : Math.max(0, Math.min(1, p.polish == null ? 0.6 : +p.polish));
      gl.uniform1f(P.u.u_polish, this.view === 0 ? pol : 0);
      const sw = (this.src && (this.src.videoWidth || this.src.naturalWidth || this.src.width)) || 1280, shh = (this.src && (this.src.videoHeight || this.src.naturalHeight || this.src.height)) || 720;
      gl.uniform2fv(P.u.u_cpx, [1 / sw, 1 / shh]);
      gl.uniform4fv(P.u.u_faceOv, ml && this.faceOv && p.faceGuard !== 0 && this.hasMask ? this.faceOv : [0, 0, 0, 0]); this._bind(P, "u_fmask", this.tMask, 7); gl.uniform1f(P.u.u_fLag, p.maskLag ? 1 : 0);
      const bx = this.box; gl.uniform3fv(P.u.u_face, [bx[0] + bx[2] / 2, bx[1] + Math.min(bx[2] * 1.7778, bx[3]) * 0.3, Math.max(0.08, bx[2] * 0.45)]);
      if (rmode) { gl.uniform1f(P.u.u_despill, 0); gl.uniform1f(P.u.u_extend, 0); gl.uniform1f(P.u.u_shadow, 0); gl.uniform1f(P.u.u_frameGrain, 0); gl.uniform1f(P.u.u_vignette, 0); }
      const room = !rmode && !!(p.drawBg && this.hasBg && this.view === 0);
      gl.uniform1f(P.u.u_frameGrain, room ? p.frameGrain || 0 : 0); gl.uniform1f(P.u.u_vignette, room ? p.vignette || 0 : 0);
      if (room) this._room(r, sc, cw, ch);
      gl.useProgram(P.p);
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      this._draw(P, null, true);
      gl.disable(gl.BLEND);
    }
    _room(r, sc, cw, ch) {   // the set itself, full frame, under the person (integrated looks)
      const gl = this.gl, p = this.p, B = this.P.bg; gl.useProgram(B.p);
      this._bind(B, "u_bg", this.tBg, 3); this._bind(B, "u_alpha", this.cur.t, 1);
      gl.uniform2fv(B.u.u_out, [cw, ch]); gl.uniform4fv(B.u.u_rect, [r.x * sc, r.y * sc, r.w * sc, r.h * sc]); gl.uniform4fv(B.u.u_box, this.box);
      gl.uniform2fv(B.u.u_shadowOff, p.shadowOff); if (B.u.u_lightDir) gl.uniform2fv(B.u.u_lightDir, p.lightDir);
      gl.uniform1f(B.u.u_ao, p.ao || 0); gl.uniform1f(B.u.u_contact, p.contact || 0); gl.uniform1f(B.u.u_breathe, p.breathe || 0);
      gl.uniform1f(B.u.u_time, (typeof performance !== "undefined" ? performance.now() : Date.now()) / 1000); gl.uniform1f(B.u.u_breathePeriod, p.breathePeriod || 26);
      gl.uniform1f(B.u.u_frameGrain, p.frameGrain || 0); gl.uniform1f(B.u.u_vignette, p.vignette || 0); gl.uniform1f(B.u.u_frame, this.frame % 997); gl.uniform1f(B.u.u_opacity, this.opacity);
      this._draw(B, null, false);
    }
    render() { const ok = this.process(); if (ok) this.composite(); return ok; }
    readAlpha() {
      const gl = this.gl, P = this.P.blur; // copy the matte's R into a readable target via the blur pass (sigma 0)
      gl.useProgram(P.p); gl.uniform1f(P.u.u_sigma, 0); this._bind(P, "u_src", this.cur.t, 0); this._draw(P, this.T.bh);
      const px = new Uint8Array(this.pw * this.ph * 4); gl.readPixels(0, 0, this.pw, this.ph, gl.RGBA, gl.UNSIGNED_BYTE, px);
      const a = new Uint8Array(this.pw * this.ph);
      for (let i = 0; i < a.length; i++) a[i] = px[i * 4]; // processing targets are stored top row first
      return a;
    }
    reset() { this.mlGains = [1, 1, 1]; this.plateStale = !!this.plateForced; this.plateOff = 0; this.plateAgree = 0.5; this.plateStaleVotes = 0; if (this.M) { this.M.hasPrev = false; this.M.rbHas = false; }
      if (this.roomInfo) delete this.roomInfo.scan;
      this.hasPrev = false; this.autoExp = 0; this.wb = [1, 1, 1]; this.dk.init = false; this.dk.hasPrev = false; this.gains = [1, 1, 1]; if (!this.hasPlate) { this.ap = null; this._fill(this.tPlate, [236, 233, 226, 255]); } }
  }
  KhCutout.DEFAULTS = DEF;
  // look (presets.json, resolved by PresenterCore.resolveLook) → engine params
  // P10: in a dim room the multiclass model gives the whole wall 0.04…0.15 "person" — never the < 0.04 its sure-room
  // tests look for, so the colour choke, the hair band and the colour key had no room to compare with and the wall
  // between his fingers, hand and head stayed. The mask's floor (its 15th percentile, when above 0.02; at most 0.2)
  // is taken off and the rest stretched back to 0…1. A normally lit room (floor ≈ 0) is untouched.
  // Mirror: presenter_ml.mask_floor. Returns the same array or a new one; o.maskFloorV keeps the floor found.
  // P10: in a dim room the multiclass model gives the whole wall 0.04…0.15 "person" — never the < 0.04 its sure-room
  // tests look for, so the colour choke and the colour key had no room to compare with and the wall between his
  // fingers, hand and head stayed. The mask's floor (its 15th percentile, at most 0.2; ≈ 0 in a normally lit room)
  // is kept in o.maskFloorV and FS_MLFUSE counts "sure room" from it (u_mfl). The mask itself is not changed
  // (stretching it tightened every finger edge: more notches). Mirror: presenter_ml.mask_floor.
  KhCutout.maskFloor = function (d, o) {
    const n = d.length, h = new Uint32Array(256);
    for (let i = 0; i < n; i++) h[d[i]] += 1;
    let acc = 0, f = 0; const want = 0.15 * n;
    for (let i = 0; i < 256; i++) { acc += h[i]; if (acc >= want) { f = i; break; } }
    f = Math.min(f, 51) / 255;
    if (o) o.maskFloorV = f;
    return f;
  };
  /** Regional mask gate (docs/CAMERA-SETTINGS-PLAN.md A17; matting.gate_cells mirrors it). km: the 32×18 stats read-out
      (R > 127 = the key is clearly not the wall, G > 90 = the person model). Per connected region of the key: mostly
      covered by the mask (≥ 60 %), or spanned by it top to bottom (him + a chair back against his shoulder) → the mask
      gates it; touched only at its top (the model found just a head) → kept;
      not touched (a chair back, a lamp) → cut when the model agreed with some region, else nothing is cut (the old
      global fallback). → {w: Float32Array (0/1 per cell, row 0 = the texture's bottom row, as read), good, comps} */
  // Dark room + lamp Auto-detect (presenter_ml.lamp_levels / lamp_auto): px = the 32×18 RGBA stats grid (matte in A).
  // The room = the matte-weighted mean outside him; his LIT level = the mean of his brightest 15 % of cells (his
  // lamp-lit face and hair) — his average is useless: a dark sweater fills most of him and sits at the room's level.
  KhCutout.lampLevels = function (px) {
    const me = []; let sr = 0, sw = 0, sa = 0; const n = px.length / 4;
    for (let i = 0; i < n; i++) {
      const k = i * 4, a = px[k + 3] / 255, y = (0.299 * px[k] + 0.587 * px[k + 1] + 0.114 * px[k + 2]) / 255;
      sr += y * (1 - a); sw += 1 - a; sa += a; if (a > 0.5) me.push(y);
    }
    me.sort((a, b) => b - a);
    const top = Math.max(3, Math.ceil(0.15 * me.length));
    const lit = me.length >= 4 ? me.slice(0, top).reduce((s, v) => s + v, 0) / Math.min(top, me.length) : 0;
    return { room: sr / Math.max(sw, 1e-3), lit, coverage: sa / Math.max(n, 1) };
  };
  // on: room < 0.12 and his lit cells > max(0.15, 3 × room); off: room > 0.18 or lit < max(0.10, 2 × room)
  KhCutout.lampAuto = function (roomY, litY, coverage, on) {
    if (coverage <= 0.03) return on;
    if (!on && roomY < 0.12 && litY > Math.max(0.15, 3 * roomY)) return true;
    if (on && (roomY > 0.18 || litY < Math.max(0.1, 2 * roomY))) return false;
    return on;
  };
  KhCutout.regionalGate = function (km, W, H) {
    W = W || 32; H = H || 18;
    const n = W * H, k = new Uint8Array(n), m = new Uint8Array(n), lab = new Int32Array(n).fill(-1), w = new Float32Array(n);
    let kc = 0;
    for (let i = 0; i < n; i++) { k[i] = km[i * 4] > 127 ? 1 : 0; m[i] = km[i * 4 + 1] > 90 ? 1 : 0; kc += k[i]; }
    if (kc <= 8) return { w: w.fill(1), good: true, comps: [] };
    const comps = [];
    for (let s = 0; s < n; s++) {
      if (!k[s] || lab[s] >= 0) continue;
      const id = comps.length, st = [s]; lab[s] = id; let size = 0, both = 0, y0 = H, y1 = -1, my0 = H, my1 = -1;
      while (st.length) {
        const c = st.pop(), y = (c / W) | 0, x = c - y * W; size += 1; both += m[c];
        y0 = Math.min(y0, y); y1 = Math.max(y1, y); if (m[c]) { my0 = Math.min(my0, y); my1 = Math.max(my1, y); }
        const nb = [y > 0 ? c - W : -1, y < H - 1 ? c + W : -1, x > 0 ? c - 1 : -1, x < W - 1 ? c + 1 : -1];
        for (const q of nb) if (q >= 0 && k[q] && lab[q] < 0) { lab[q] = id; st.push(q); }
      }
      // the mask spans most of the region's height → it has the whole person, the rest is attached to him (a chair
      // back against the shoulder) → cut; only its top → the model found just a head → kept
      const span = my1 >= 0 ? (my1 - my0 + 1) / (y1 - y0 + 1) : 0;
      comps.push({ size, agree: both / size, span, ok: both / size >= 0.6 || (both > 0 && span >= 0.6) });
    }
    const good = comps.some((c) => c.size >= 3 && c.ok);
    for (let i = 0; i < n; i++) {
      const c = lab[i] >= 0 ? comps[lab[i]] : null;
      w[i] = !c ? (good ? 1 : 0) : c.ok ? 1 : c.agree > 0 ? 0 : good ? 1 : 0;
    }
    return { w, good, comps };
  };
  /** segTrust auto-tune from the calibrate shot (matting.tune_seg_trust mirrors it): with the room scanned and him
      back in the picture, the 32×18 stats say where the person model and the key disagree INSIDE him (well inside
      the mask, one cell in: a white shirt on a white wall the key calls wall → trust the model more, it fills those
      holes) and on his outline (the model spilling onto the wall → trust it less). base = the look's own segTrust.
      → {trust, holes, spill, n} (null when the mask covers too little to judge). */
  KhCutout.tuneTrust = function (km, base, W, H) {
    W = W || 32; H = H || 18; base = base == null ? 0.85 : +base;
    const n = W * H, k = new Uint8Array(n), m = new Uint8Array(n);
    for (let i = 0; i < n; i++) { k[i] = km[i * 4] > 127 ? 1 : 0; m[i] = km[i * 4 + 1] > 90 ? 1 : 0; }
    const erode = (a) => { const e = new Uint8Array(n); for (let y = 1; y < H - 1; y++) for (let x = 1; x < W - 1; x++) { const i = y * W + x; e[i] = a[i] & a[i - 1] & a[i + 1] & a[i - W] & a[i + W]; } return e; };
    const e1 = erode(m), inner = erode(e1);   // two cells in: well inside him · the outline: m minus one erosion
    let ni = 0, hi = 0, nb = 0, sb = 0;
    for (let i = 0; i < n; i++) {
      if (inner[i]) { ni += 1; hi += k[i] ? 0 : 1; }
      if (m[i] && !e1[i]) { nb += 1; sb += k[i] ? 0 : 1; }
    }
    if (ni < 4) return null;
    const holes = hi / ni, spill = nb ? sb / nb : 0;
    const trust = Math.max(0.1, Math.min(0.95, base + 1.5 * holes - 0.6 * Math.max(0, spill - 0.4)));
    return { trust: Math.round(trust * 100) / 100, holes: Math.round(holes * 1000) / 1000, spill: Math.round(spill * 1000) / 1000, n: ni };
  };
  KhCutout.paramsFromLook = function (look, setMeta) {
    const k = look.key || {}, g = look.grade || {}, l = look.light || {}, s = look.shadow || {}, it = look.integrate || {};
    const dir = l.dir || [-0.6, -0.3], n = Math.hypot(dir[0], dir[1]) || 1;
    const meanY = setMeta && setMeta.mean ? 0.299 * setMeta.mean[0] + 0.587 * setMeta.mean[1] + 0.114 * setMeta.mean[2] : 0.32;
    return { chroma: k.chroma, luma: k.luma, shadow: k.shadow, softness: k.softness, choke: k.choke, feather: k.feather, temporal: k.temporal,
      despill: k.despill, segTrust: k.segTrust, alphaGamma: k.alphaGamma || 1,
      room: k.room || "auto", sensitivity: k.sensitivity || 1, kLo: k.kLo || 2.5, kHi: k.kHi || 5, denoise: k.denoise != null ? k.denoise : 0.8, learn: k.learn != null ? k.learn : 0.03, exposure: g.exposure || 0, warmth: g.warmth || 0, tint: g.tint || 0, contrast: g.contrast || 1,
      saturation: g.saturation || 1, autoMatch: g.autoMatch != null ? g.autoMatch : 0.7, lightDir: [dir[0] / n, dir[1] / n], lightColor: l.color || [1, 1, 1],
      lightStrength: l.strength || 0, rim: l.rim || 0, rimColor: l.rimColor || [1, 1, 1], wrap: l.wrap || 0,
      shadowAmt: (s.contact || 0) + (s.drop || 0), shadowOff: [-(dir[0] / n) * 0.02, Math.abs(dir[1] / n) * 0.02 + 0.01], grain: look.grain || 0,
      // the subject sits a little brighter than the room's average, never as bright as a white wall
      subjectLuma: look.subjectLuma || Math.max(0.34, Math.min(0.52, 0.30 + meanY * 0.55)),
      // "into the room" integration (Dark studio looks) — same names as presenter_integrate.py
      extend: it.edgeExtend || 0, soften: (it.edgeSoften || 0) * 1.5, falloff: it.falloff || 0, ambientK: it.ambient || 0,
      ambient: setMeta && setMeta.mean ? setMeta.mean : [0.5, 0.5, 0.5], ao: it.ao || 0, contact: it.contact || 0,
      frameGrain: it.frameGrain || 0, vignette: it.vignette || 0, breathe: it.breathe || 0, breathePeriod: it.breathePeriod || 26,
      drawBg: !!look.integrate,
      // person-model matte, the real-room backgrounds and Presenter polish (presets.json defaults.matte / room / polish)
      matte: (look.matte || {}).mode || "ml", plateFuse: num((look.matte || {}).plateFuse, 1), mlTemporal: num((look.matte || {}).temporal, 0.5),
      gfRadius: num((look.matte || {}).gfRadius, 4), gfEps: num((look.matte || {}).gfEps, 0.0012), edgeLo: num((look.matte || {}).edgeLo, 0.03),
      edgeHi: num((look.matte || {}).edgeHi, 0.97), mlLo: num((look.matte || {}).mlLo, 0.2), mlHi: num((look.matte || {}).mlHi, 0.8),
      bgMode: "none", bgBlur: num((look.room || {}).blur, 0.6), bgDim: num((look.room || {}).dim, 0.45), bgDesat: num((look.room || {}).desat, 0.55),
      bgStill: num((look.room || {}).still, 0.2), polishOn: (look.polish || {}).on !== false, polish: num((look.polish || {}).strength, 0.6) };
  };
  const num = (v, d) => (v == null || !isFinite(+v) ? d : +v);
  if (typeof module !== "undefined" && module.exports) module.exports = KhCutout;
  else root.KhCutout = KhCutout;
})(typeof window !== "undefined" ? window : globalThis);
