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
  uniform int u_hasMask, u_mirror; uniform float u_gate, u_auto;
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
      float gate = mix(1.0, ss(0.04, 0.30, dil), u_gate); // off when the model misses most of what the key sees
      float core = ss(0.92 - 0.40 * u_trust, 1.0 - 0.12 * u_trust, ero);
      float kg = key * gate;
      a = max(kg, core); fm = clamp(core - kg, 0.0, 1.0);
    }
    float strong = (r < 0.45 || dc > u_chroma * 3.0) ? 1.0 : 0.0; // clearly not the wall
    o = vec4(a, fm, yf, strong);
  }`;
  const FS_REFINE = HEAD + `
  uniform sampler2D u_key; uniform vec2 u_px; uniform float u_choke;
  void main() {
    vec4 k = texture(u_key, uv); float a = k.r;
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
  uniform sampler2D u_cur, u_prev; uniform vec2 u_px; uniform float u_temporal; uniform int u_hasPrev;
  void main() {
    vec4 c = texture(u_cur, uv); float a = c.r, y = c.b;
    a = a < 0.015 ? 0.0 : (a > 0.985 ? 1.0 : a);
    if (u_hasPrev == 1 && u_temporal > 0.0) {
      vec4 p = texture(u_prev, uv);
      float d = 0.0;
      for (int i = 0; i < 4; i++) { vec2 o2 = vec2(i == 0 ? 1.0 : i == 1 ? -1.0 : 0.0, i == 2 ? 1.0 : i == 3 ? -1.0 : 0.0) * u_px * 1.5;
        d += abs(texture(u_cur, uv + o2).b - texture(u_prev, uv + o2).g); }
      d = (d + abs(y - p.g)) / 5.0;
      float k = (1.0 - u_temporal) + u_temporal * ss(0.015, 0.06, d);
      a = p.r + k * (a - p.r);
    }
    o = vec4(a, y, 0.0, 1.0);
  }`;
  const FS_COMP = HEAD + `
  uniform sampler2D u_cam, u_alpha, u_plate, u_bg; uniform vec2 u_px, u_out; uniform vec4 u_rect;
  uniform int u_view, u_mirror, u_hasBg; uniform float u_despill, u_exposure, u_warmth, u_tint, u_contrast, u_sat;
  uniform vec3 u_wb, u_lightColor, u_rimColor, u_bgColor, u_ambient; uniform vec2 u_lightDir, u_shadowOff; uniform vec4 u_box;
  uniform float u_lightStrength, u_rim, u_wrap, u_shadow, u_grain, u_frame, u_opacity, u_gamma;
  uniform float u_extend, u_soften, u_falloff, u_ambientK, u_frameGrain, u_vignette;
  float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233)) + u_frame * 0.618) * 43758.5453); }
  float vig(vec2 fc) { vec2 s = vec2(fc.x / u_out.x, 1.0 - fc.y / u_out.y);
    float d = length(vec2((s.x - 0.5) / 0.72, (s.y - 0.46) / 0.72 * (u_out.y / u_out.x) * 1.6));
    return 1.0 - u_vignette * pow(clamp(d, 0.0, 1.25), 2.2) / pow(1.25, 2.2); }
  vec2 camOff(vec2 d) { return u_mirror == 1 ? vec2(-d.x, d.y) : d; }   // a uv-space offset in camera (q) space
  void main() {
    vec2 q = u_mirror == 1 ? vec2(1.0 - uv.x, uv.y) : uv;
    vec3 c = texture(u_cam, q).rgb;
    float a = texture(u_alpha, uv).r;
    if (u_view == 1) { o = vec4(c, 1.0) * u_opacity; return; }
    // the matte edge as soft as the camera picture (a webcam image is never razor sharp); the inside stays solid
    if (u_soften > 0.0 && a < 0.999) {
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
    vec3 ci = vec3(0.0), wo = vec3(0.0); float wi = 0.0, ww = 0.0;
    bool nearEdge = a > 0.003 && (a < 0.999 || inner < 0.985) && length(g) > 1e-4;  // the edge + a thin band inside it
    if (nearEdge) {
      for (int k = 2; k <= 6; k += 2) {
        vec2 d = nout * u_px * float(k);
        float ai = texture(u_alpha, uv - d * 1.5).r, ao = texture(u_alpha, uv + d * 1.5).r;
        float w1 = smoothstep(0.93, 0.99, ai), w2 = 1.0 - smoothstep(0.01, 0.04, ao);
        ci += texture(u_cam, q - camOff(d * 1.5)).rgb * w1; wi += w1;
        wo += texture(u_cam, q + camOff(d * 1.5)).rgb * w2; ww += w2;
      }
      ci /= max(wi, 1e-4); wo /= max(ww, 1e-4);
      // wall choke: a soft tail on pixels that look just like the wall beside them is wall light, not him (a glow /
      // pale halo on a dark set). Hair over the wall is darker than the wall, so it keeps its alpha.
      if (u_extend > 0.0 && ww > 0.2 && a < 0.999) {
        vec3 dd = c - wo;
        float like = max(exp(-dot(dd, dd) / (2.0 * 0.05 * 0.05)), clamp((Y(c) - 0.94 * Y(wo)) / 0.04, 0.0, 1.0) * step(0.45, Y(wo)));
        float keep = clamp((a - 0.6) / 0.35, 0.0, 1.0);
        a *= 1.0 - like * (1.0 - keep) * u_extend;
      }
    }
    a = pow(a, u_gamma); // > 1 on dark backdrops: the thin semi-transparent rim (where white-wall residue lives) gets thinner
    if (u_view == 2) { o = vec4(vec3(a), 1.0) * u_opacity; return; }
    // de-halo: take the wall's colour out of the semi-transparent edge pixels
    if (a > 0.002 && a < 0.985) {
      vec3 pl = texture(u_plate, q).rgb;
      if (ww > 0.2) pl = wo;   // the wall right beside this pixel beats a global plate guess
      vec3 f = clamp((c - (1.0 - a) * pl) / max(a, 0.08), 0.0, 1.0);
      c = mix(c, f, u_despill);
    }
    // guard on the un-mix, every look: brighter than the person just inside = wall residue (the pale fringe at the ear),
    // much darker at low alpha = the un-mix clip (the faint dark line on dark hair) → the inner colour
    if (wi > 0.2 && nearEdge) {   // on the hard live key the wall-mixed camera pixels often sit at alpha 1, just inside
      float yc = Y(c), yi = Y(ci);
      float wgt = max(clamp((yc - yi - 0.01) / 0.02, 0.0, 1.0), clamp((yi * 0.6 - yc) / max(yi * 0.1, 0.005), 0.0, 1.0) * step(a, 0.7));
      wgt = max(wgt, clamp((0.6 - a) / 0.5, 0.0, 1.0) * u_extend);
      c = mix(c, ci, clamp(wgt, 0.0, 1.0));
    }
    // grade: the wall is the white reference, then the look's exposure / warmth / tint / contrast / saturation
    c *= u_wb;
    c *= exp2(u_exposure);
    c *= vec3(1.0 + u_warmth * 0.5, 1.0 + u_tint * 0.5, 1.0 - u_warmth * 0.5);
    c = (c - 0.5) * u_contrast + 0.5;
    c = mix(vec3(Y(c)), c, u_sat);
    float edge = clamp(a * (1.0 - inner) * 1.6, 0.0, 1.0);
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
    vec3 bgc = u_hasBg == 1 ? textureLod(u_bg, so, 5.0).rgb : u_bgColor;
    c = mix(c, bgc, u_wrap * edge * 0.6);
    c += (hash(gl_FragCoord.xy) - 0.5) * u_grain * (0.3 + 0.7 * c);
    if (u_vignette > 0.0) c *= vig(gl_FragCoord.xy);
    if (u_frameGrain > 0.0) { float yy = Y(clamp(c, 0.0, 1.0)); c += (hash(gl_FragCoord.xy) - 0.5) * 3.4 * u_frameGrain * (0.35 + 0.65 * sqrt(yy)) * (1.15 - 0.5 * yy); }
    c = clamp(c, 0.0, 1.0);
    float sh = u_shadow > 0.0 ? textureLod(u_alpha, uv - u_shadowOff, 3.0).r * u_shadow : 0.0;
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

  const DEF = { chroma: 0.05, luma: 0.30, shadow: 0.62, softness: 0.06, choke: 0.04, feather: 1.2, temporal: 0.55, despill: 0.85,
    segTrust: 0.85, exposure: 0, warmth: 0, tint: 0, contrast: 1, saturation: 1, autoMatch: 0.7, lightDir: [-0.6, -0.3],
    lightColor: [1, 0.95, 0.88], lightStrength: 0.1, rim: 0.1, rimColor: [1, 0.92, 0.8], wrap: 0.35, shadowAmt: 0.3,
    shadowOff: [0.012, 0.018], grain: 0.02, mirror: false, subjectLuma: 0.46, alphaGamma: 1,
    extend: 0, soften: 0, falloff: 0, ambientK: 0, ambient: [0.5, 0.5, 0.5], ao: 0, contact: 0, frameGrain: 0, vignette: 0,
    breathe: 0, breathePeriod: 26, drawBg: false };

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
      this.hasPrev = false; this.src = null; this.gate = 0; // the model earns the right to gate (see _stats)
      // no calibrated wall: the wall is learned from the picture itself (_autoPlate) — opts.autoPlate === false keeps
      // the fixed off-white plate of old
      this.autoOn = opts.autoPlate !== false; this.ap = null;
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
      this.P = { key: this._prog(FS_KEY), refine: this._prog(FS_REFINE), blur: this._prog(FS_BLUR), temporal: this._prog(FS_TEMPORAL), comp: this._prog(FS_COMP), bg: this._prog(FS_BG), stats: this._prog(FS_STATS), ap: this._prog(FS_AUTOPLATE) };
      this.vbo = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, this.vbo);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1]), gl.STATIC_DRAW);
      this.vao = gl.createVertexArray(); gl.bindVertexArray(this.vao); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    }
    _tex(linear, mip) { const gl = this.gl, t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : linear ? gl.LINEAR : gl.NEAREST);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, linear ? gl.LINEAR : gl.NEAREST);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); return t; }
    _fill(t, rgba) { const gl = this.gl; gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(rgba)); }
    _target(w, h, mip) { const gl = this.gl, t = this._tex(true, mip); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
      const fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
      return { t, fb, w, h }; }
    _buildTargets() {
      const { pw, ph } = this;
      this.T = { key: this._target(pw, ph), ref: this._target(pw, ph), bh: this._target(pw, ph), bv: this._target(pw, ph),
        tA: this._target(pw, ph, true), tB: this._target(pw, ph, true), stats: this._target(32, 18), ap: this._target(AP_W, AP_H) };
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
    setPlate(src) { this.ap = null; if (!src) { this.hasPlate = false; this._fill(this.tPlate, [236, 233, 226, 255]); return; } this._upload(this.tPlate, src); this.hasPlate = true; this.hasPrev = false; }
    setMask(data, w, h) {
      const gl = this.gl;
      if (!data) { this.hasMask = false; return; }
      gl.bindTexture(gl.TEXTURE_2D, this.tMask); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, w, h, 0, gl.RED, gl.UNSIGNED_BYTE, data); this.hasMask = true;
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
      let P = this.P.key; gl.useProgram(P.p);
      this._bind(P, "u_cam", this.tCam, 0); this._bind(P, "u_plate", this.tPlate, 1); this._bind(P, "u_mask", this.tMask, 2);
      gl.uniform2fv(P.u.u_px, px); gl.uniform1f(P.u.u_chroma, p.chroma); gl.uniform1f(P.u.u_shadow, p.shadow); gl.uniform1f(P.u.u_soft, p.softness);
      gl.uniform1f(P.u.u_luma, p.luma); gl.uniform1f(P.u.u_trust, p.segTrust); gl.uniform1f(P.u.u_gate, this.gate); gl.uniform1f(P.u.u_auto, this.autoPlateActive() ? 1 : 0); gl.uniform1i(P.u.u_hasMask, this.hasMask ? 1 : 0); gl.uniform1i(P.u.u_mirror, p.mirror ? 1 : 0);
      this._draw(P, this.T.key);
      P = this.P.refine; gl.useProgram(P.p); this._bind(P, "u_key", this.T.key.t, 0); gl.uniform2fv(P.u.u_px, px); gl.uniform1f(P.u.u_choke, p.choke);
      this._draw(P, this.T.ref);
      const sig = p.feather * this.pw / 1280;
      P = this.P.blur; gl.useProgram(P.p); gl.uniform1f(P.u.u_sigma, sig);
      this._bind(P, "u_src", this.T.ref.t, 0); gl.uniform2fv(P.u.u_dir, [px[0], 0]); this._draw(P, this.T.bh);
      this._bind(P, "u_src", this.T.bh.t, 0); gl.uniform2fv(P.u.u_dir, [0, px[1]]); this._draw(P, this.T.bv);
      // temporal into the ping-pong target
      const out = this.cur === this.T.tA ? this.T.tB : this.T.tA, prev = this.cur;
      P = this.P.temporal; gl.useProgram(P.p); this._bind(P, "u_cur", this.T.bv.t, 0); this._bind(P, "u_prev", prev.t, 1);
      gl.uniform2fv(P.u.u_px, px); gl.uniform1f(P.u.u_temporal, p.temporal); gl.uniform1i(P.u.u_hasPrev, this.hasPrev ? 1 : 0);
      this._draw(P, out);
      gl.bindTexture(gl.TEXTURE_2D, out.t); gl.generateMipmap(gl.TEXTURE_2D);
      this.prev = prev; this.cur = out; this.hasPrev = true; this.frame += 1;
      if (this.frame % 10 === 1) this._stats();
      if (this.autoOn && !this.hasPlate && this.frame % 6 === 2) this._autoPlate();
      return true;
    }
    _stats() {
      const gl = this.gl, P = this.P.stats; gl.useProgram(P.p);
      this._bind(P, "u_cam", this.tCam, 0); this._bind(P, "u_alpha", this.cur.t, 1); this._bind(P, "u_key", this.T.key.t, 2); this._bind(P, "u_mask", this.tMask, 3);
      gl.uniform1i(P.u.u_mirror, this.p.mirror ? 1 : 0);
      gl.uniform1i(P.u.u_part, 1); this._draw(P, this.T.stats);
      const km = new Uint8Array(32 * 18 * 4); gl.readPixels(0, 0, 32, 18, gl.RGBA, gl.UNSIGNED_BYTE, km);
      // the person model gates the key only when it covers most of what is clearly not the wall: a model that finds
      // just a head (a cartoon, a turned back) must not cut the rest away — then the mask only fills holes
      if (this.hasMask) {
        let kc = 0, mc = 0, both = 0;
        for (let i = 0; i < km.length; i += 4) { const k = km[i] > 127, m = km[i + 1] > 90; kc += k; mc += m; both += k && m; }
        const agree = kc > 8 ? both / kc : 1;
        this.gate += ((agree > 0.6 ? 1 : 0) - this.gate) * 0.5;
      } else this.gate = 0;
      gl.uniform1i(P.u.u_part, 0); this._draw(P, this.T.stats);
      const px = new Uint8Array(32 * 18 * 4); gl.readPixels(0, 0, 32, 18, gl.RGBA, gl.UNSIGNED_BYTE, px);
      let x0 = 1, y0 = 1, x1 = 0, y1 = 0, sa = 0, sw = 0; const fg = [0, 0, 0], wall = [0, 0, 0];
      for (let j = 0; j < 18; j++) for (let i = 0; i < 32; i++) {
        const k = (j * 32 + i) * 4, a = px[k + 3] / 255;
        for (let c = 0; c < 3; c++) { fg[c] += px[k + c] / 255 * a; wall[c] += px[k + c] / 255 * (1 - a); }
        sa += a; sw += 1 - a;
        if (a > 0.5) { x0 = Math.min(x0, i / 32); x1 = Math.max(x1, (i + 1) / 32); y0 = Math.min(y0, j / 18); y1 = Math.max(y1, (j + 1) / 18); }
      }
      const st = { bbox: x1 > x0 ? [x0, y0, x1, y1] : null, coverage: sa / (32 * 18), fg: fg.map((v) => v / Math.max(sa, 1e-3)), wall: wall.map((v) => v / Math.max(sw, 1e-3)) };
      if (st.bbox) this.box = [st.bbox[0], st.bbox[1], st.bbox[2] - st.bbox[0], st.bbox[3] - st.bbox[1]];
      // auto colour match: the wall is white → per-channel gains; the person's brightness → the set's subject level
      const m = this.p.autoMatch;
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
    stats() { return this.lastStats; }
    composite() {
      const gl = this.gl, p = this.p, P = this.P.comp, cw = this.canvas.width, ch = this.canvas.height;
      gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, cw, ch);
      gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
      if (this.opacity <= 0.001) return;
      gl.useProgram(P.p);
      this._bind(P, "u_cam", this.tCam, 0); this._bind(P, "u_alpha", this.cur.t, 1); this._bind(P, "u_plate", this.tPlate, 2); this._bind(P, "u_bg", this.tBg, 3);
      const sc = cw / 1920, r = this.rect || { x: 0, y: 0, w: 1920, h: 1080 };
      gl.uniform4fv(P.u.u_rect, [r.x * sc, r.y * sc, r.w * sc, r.h * sc]); gl.uniform2fv(P.u.u_out, [cw, ch]);
      gl.uniform2fv(P.u.u_px, [1 / this.pw, 1 / this.ph]);
      gl.uniform1i(P.u.u_view, this.view); gl.uniform1i(P.u.u_mirror, p.mirror ? 1 : 0); gl.uniform1i(P.u.u_hasBg, this.hasBg ? 1 : 0);
      gl.uniform1f(P.u.u_despill, p.despill); gl.uniform1f(P.u.u_exposure, p.exposure + this.autoExp); gl.uniform1f(P.u.u_warmth, p.warmth);
      gl.uniform1f(P.u.u_tint, p.tint); gl.uniform1f(P.u.u_contrast, p.contrast); gl.uniform1f(P.u.u_sat, p.saturation);
      gl.uniform3fv(P.u.u_wb, this.wb); gl.uniform3fv(P.u.u_lightColor, p.lightColor); gl.uniform3fv(P.u.u_rimColor, p.rimColor); gl.uniform3fv(P.u.u_bgColor, this.bgColor);
      gl.uniform2fv(P.u.u_lightDir, p.lightDir); gl.uniform2fv(P.u.u_shadowOff, p.shadowOff); gl.uniform4fv(P.u.u_box, this.box);
      gl.uniform1f(P.u.u_lightStrength, p.lightStrength); gl.uniform1f(P.u.u_rim, p.rim); gl.uniform1f(P.u.u_wrap, p.wrap);
      gl.uniform1f(P.u.u_shadow, p.shadowAmt); gl.uniform1f(P.u.u_grain, p.grain); gl.uniform1f(P.u.u_frame, this.frame % 997); gl.uniform1f(P.u.u_opacity, this.opacity); gl.uniform1f(P.u.u_gamma, p.alphaGamma || 1);
      gl.uniform1f(P.u.u_extend, p.extend || 0); gl.uniform1f(P.u.u_soften, p.soften || 0); gl.uniform1f(P.u.u_falloff, p.falloff || 0);
      gl.uniform1f(P.u.u_ambientK, p.ambientK || 0); gl.uniform3fv(P.u.u_ambient, p.ambient || [0.5, 0.5, 0.5]);
      const room = !!(p.drawBg && this.hasBg && this.view === 0);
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
    reset() { this.hasPrev = false; this.autoExp = 0; this.wb = [1, 1, 1]; if (!this.hasPlate) { this.ap = null; this._fill(this.tPlate, [236, 233, 226, 255]); } }
  }
  KhCutout.DEFAULTS = DEF;
  // look (presets.json, resolved by PresenterCore.resolveLook) → engine params
  KhCutout.paramsFromLook = function (look, setMeta) {
    const k = look.key || {}, g = look.grade || {}, l = look.light || {}, s = look.shadow || {}, it = look.integrate || {};
    const dir = l.dir || [-0.6, -0.3], n = Math.hypot(dir[0], dir[1]) || 1;
    const meanY = setMeta && setMeta.mean ? 0.299 * setMeta.mean[0] + 0.587 * setMeta.mean[1] + 0.114 * setMeta.mean[2] : 0.32;
    return { chroma: k.chroma, luma: k.luma, shadow: k.shadow, softness: k.softness, choke: k.choke, feather: k.feather, temporal: k.temporal,
      despill: k.despill, segTrust: k.segTrust, alphaGamma: k.alphaGamma || 1, exposure: g.exposure || 0, warmth: g.warmth || 0, tint: g.tint || 0, contrast: g.contrast || 1,
      saturation: g.saturation || 1, autoMatch: g.autoMatch != null ? g.autoMatch : 0.7, lightDir: [dir[0] / n, dir[1] / n], lightColor: l.color || [1, 1, 1],
      lightStrength: l.strength || 0, rim: l.rim || 0, rimColor: l.rimColor || [1, 1, 1], wrap: l.wrap || 0,
      shadowAmt: (s.contact || 0) + (s.drop || 0), shadowOff: [-(dir[0] / n) * 0.02, Math.abs(dir[1] / n) * 0.02 + 0.01], grain: look.grain || 0,
      // the subject sits a little brighter than the room's average, never as bright as a white wall
      subjectLuma: look.subjectLuma || Math.max(0.34, Math.min(0.52, 0.30 + meanY * 0.55)),
      // "into the room" integration (Dark studio looks) — same names as presenter_integrate.py
      extend: it.edgeExtend || 0, soften: (it.edgeSoften || 0) * 1.5, falloff: it.falloff || 0, ambientK: it.ambient || 0,
      ambient: setMeta && setMeta.mean ? setMeta.mean : [0.5, 0.5, 0.5], ao: it.ao || 0, contact: it.contact || 0,
      frameGrain: it.frameGrain || 0, vignette: it.vignette || 0, breathe: it.breathe || 0, breathePeriod: it.breathePeriod || 26,
      drawBg: !!look.integrate };
  };
  if (typeof module !== "undefined" && module.exports) module.exports = KhCutout;
  else root.KhCutout = KhCutout;
})(typeof window !== "undefined" ? window : globalThis);
