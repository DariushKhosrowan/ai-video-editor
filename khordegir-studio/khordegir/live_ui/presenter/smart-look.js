/* Smart look — the natural camera made to look like a good camera, live (natural-cam.js) and on Export
   (presenter/smart_look.py mirrors every step):

     · exposure and white balance from the FACE (skin-weighted, in the crop's head area), gently, never pumping
     · even lighting: a shadow side / dark corner lifted toward its surroundings, a hot spot (window, lamp) tamed,
       highlights roll off instead of clipping
     · natural skin: a touch less redness / saturation on skin only (never a beauty filter)
     · low-light denoise: an edge-preserving 3×3 when the picture is dark
     · optional warm "history channel" grade
     · light stabilization: a little shake taken out (global shift, smoothed), the picture 3 % tighter so no edge shows
     · corner + edge vignette in the window (darker corners, a soft inner edge shadow; a slider, 0.4 default) + a subtle drop shadow under a corner bubble or
       side window

   API: new KhSmartLookCam(canvas) — a KhNaturalCam with .setLook({on, even, skin, warm, denoise, vignette, shadow}),
   .setStats(stats) · KhSmartLook.faceStats(rgba, w, h, region) → {gain:[r,g,b], denoise, faceLuma, meanLuma, skin}
   · KhSmartLook.Meter (stats from a video, every 250 ms, smoothed) · KhSmartLook.Stabilizer
   Browser: window.KhSmartLook / window.KhSmartLookCam · Node: module.exports. */
(function (root) {
  "use strict";
  const LOOK_DEFAULTS = { on: true, even: 0.45, skin: 0.5, warm: 0, denoise: -1, vignette: 0.4, shadow: 0.6, stabilize: true,
    // Pro camera look (khordegir/pro_camera.py) — every step off by default; the Pro camera preset turns them on
    grade: "off", gradeAmt: 1, tdn: 0, sharpen: 0, deband: 0, follow: false, followZoom: 1.08, zoomCap: false,
    subject: 0, edge: 0, roll: 0, split: 0, wash: "off", washAmt: 0.35, washSide: "right", grain: 0, pro: 0 };
  // Pro camera 4 — room polish (pro_camera.py WASH_*)
  const WASH_COLOURS = { amber: [1.0, 0.62, 0.3], teal: [0.3, 0.75, 0.8], purple: [0.62, 0.4, 1.0] }, WASH_POS = { left: [0.14, 0.3], right: [0.86, 0.3] };
  const faceInWindow = (f, rect, win) => [(rect.x + f[0] * rect.w - win[0]) / win[2], (rect.y + f[1] * rect.h - win[1]) / win[3], f[2] * rect.w / win[2], f[3] * rect.h / win[3]];
  // Pro camera 1 — the cinematic grade presets (pro_camera.GRADES): S-curve, lifted blacks, warmth, saturation
  const GRADES = {
    natural: { contrast: 0.12, lift: 0.015, warmth: 0.015, sat: 1.03 },
    "cinematic-warm": { contrast: 0.32, lift: 0.035, warmth: 0.08, sat: 0.95 },
    moody: { contrast: 0.45, lift: 0.06, warmth: -0.01, sat: 0.78 },
  };
  function gradeParams(name, amount) {
    const g = GRADES[String(name || "off")], a = Math.max(0, Math.min(1, amount == null ? 1 : +amount || 0));
    if (!g || a <= 0) return [0, 0, 0, 1];
    return [g.contrast * a, g.lift * a, g.warmth * a, 1 + (g.sat - 1) * a];
  }
  const FS = `#version 300 es
  precision highp float;
  in vec2 p; out vec4 o;
  uniform sampler2D u_cam; uniform vec4 u_rect, u_win; uniform float u_radius, u_opacity; uniform int u_mirror, u_on; uniform vec2 u_out, u_texel;
  uniform vec3 u_gain; uniform float u_even, u_skin, u_warm, u_denoise, u_vig, u_shadow, u_lod; uniform vec4 u_grade;
  uniform sampler2D u_prev; uniform float u_tdn, u_sharpen, u_deband;
  uniform float u_subject, u_edge, u_roll, u_split, u_washAmt, u_grain; uniform vec4 u_face; uniform vec3 u_washCol; uniform vec2 u_washPos; uniform int u_frameI;
  const vec3 LW = vec3(0.2126, 0.7152, 0.0722);
  vec2 g_q;                                                        // this output pixel (1920×1080, y down)
  float sdWin(vec2 q) {
    vec2 c = u_win.xy + u_win.zw * 0.5, h = u_win.zw * 0.5 - vec2(u_radius);
    vec2 d = abs(q - c) - h;
    return length(max(d, 0.0)) + min(max(d.x, d.y), 0.0) - u_radius;
  }
  // the camera window's vignette (smart_look.vignette_in_window): darker corners with a smooth falloff (nothing
  // inside 0.55 of the half-window, where the face is) × a soft inner shadow along the rounded edges
  float vig(vec2 q, float sd) {
    vec2 d = (q - (u_win.xy + u_win.zw * 0.5)) / (u_win.zw * 0.5);
    float corner = smoothstep(0.55, 1.40, length(d * vec2(1.0, 0.9)));
    float e = 1.0 - smoothstep(0.0, 1.0, -sd / max(8.0, 0.07 * min(u_win.z, u_win.w)));
    return (1.0 - u_vig * corner) * (1.0 - 0.5 * u_vig * e * e);
  }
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
  vec3 sampleDn(vec2 s) {
    vec3 c = texture(u_cam, s).rgb;
    if (u_tdn > 0.0) {                       // Pro camera 2: temporal denoise — blend with the last frame where it agrees
      vec3 pv = texture(u_prev, s).rgb, dd = c - pv;
      c = mix(c, pv, u_tdn * 0.5 * exp(-dot(dd, dd) * 120.0));
    }
    if (u_denoise <= 0.001) return c;
    vec3 acc = c; float ws = 1.0;
    for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) {
      if (i == 0 && j == 0) continue;
      vec3 n = texture(u_cam, s + vec2(float(i), float(j)) * u_texel * 1.5).rgb;
      vec3 e = n - c; float w = exp(-dot(e, e) * 90.0);
      acc += n * w; ws += w;
    }
    return mix(c, acc / ws, u_denoise);
  }
  // Pro camera 2 (pro_camera.sharpen_deband): 4 raw neighbours → flat areas softened (banding, compression blocks),
  // detail sharpened on luma only, halos clamped
  vec3 cleanC(vec3 c, vec2 s) {
    if (u_sharpen <= 0.0 && u_deband <= 0.0) return c;
    vec3 r0 = texture(u_cam, s).rgb;
    vec3 nl = texture(u_cam, s - vec2(u_texel.x, 0.0)).rgb, nr = texture(u_cam, s + vec2(u_texel.x, 0.0)).rgb;
    vec3 nu = texture(u_cam, s - vec2(0.0, u_texel.y)).rgb, nd = texture(u_cam, s + vec2(0.0, u_texel.y)).rgb;
    vec3 m4 = (nl + nr + nu + nd) * 0.25; float y0 = dot(r0, LW);
    float g = max(max(abs(dot(nl, LW) - y0), abs(dot(nr, LW) - y0)), max(abs(dot(nu, LW) - y0), abs(dot(nd, LW) - y0)));
    float fl = 1.0 - smoothstep(0.008, 0.04, g);
    if (u_deband > 0.0) c = mix(c, (c + 4.0 * m4) / 5.0, u_deband * fl);
    if (u_sharpen > 0.0) { float dt = dot(c, LW) - dot(m4, LW); dt -= clamp(dt, -0.01, 0.01); c += vec3(u_sharpen * 1.2 * clamp(dt, -0.06, 0.06) * (1.0 - fl)); }
    return c;
  }
  float skinOf(vec3 c) { return smoothstep(0.02, 0.08, c.r - c.g) * smoothstep(0.0, 0.05, c.g - c.b) * (1.0 - smoothstep(0.25, 0.4, c.r - c.b)); }
  // Pro camera 1: the cinematic grade (pro_camera.grade) — S-curve, lifted blacks, warmth + saturation with skin protected
  vec3 gradeC(vec3 c, float sk) {
    c = clamp(c, 0.0, 1.0);
    c = mix(c, c * c * (3.0 - 2.0 * c), u_grade.x);
    c = u_grade.y + c * (1.0 - u_grade.y);
    float we = u_grade.z * (1.0 - 0.8 * sk), y0 = dot(c, LW);
    vec3 c2 = c * vec3(1.0 + we, 1.0, 1.0 - we);
    c = c2 * (y0 / max(dot(c2, LW), 1e-4));
    float se = u_grade.w + (1.0 - u_grade.w) * 0.8 * sk, y = dot(c, LW);
    return clamp(vec3(y) + (c - vec3(y)) * se, 0.0, 1.0);
  }
  // Pro camera 4: room polish (pro_camera.polish) — wn: the window fractions of this pixel
  vec3 polishC(vec3 c, float sk, vec2 wn) {
    if (u_roll > 0.0) {                                             // highlight roll-off: a white wall keeps texture
      float Y = dot(c, LW), e = max(Y - 0.62, 0.0), yn = 0.62 + e / (1.0 + e / 0.38 * 0.9);
      float yr = Y > 0.62 ? Y + (yn - Y) * (u_roll * (1.0 - 0.7 * sk)) : Y;
      c *= yr / max(Y, 1e-4);
    }
    if (u_subject > 0.0) {                                          // a soft light around the face box
      vec2 ee = (wn - u_face.xy) / max(u_face.zw * vec2(1.6, 1.5), vec2(1e-3));
      c *= 1.0 + u_subject * 0.16 * (1.0 - smoothstep(0.5, 1.5, length(ee)));
    }
    if (u_edge > 0.0) {                                             // darker, less saturated toward the edges
      vec2 r = (wn - 0.5) * 2.0 * vec2(1.0, 0.9);
      float f = u_edge * smoothstep(0.35, 1.3, length(r)), Y = dot(c, LW);
      c = mix(c, vec3(Y), 0.3 * f) * (1.0 - 0.28 * f);
    }
    if (u_washAmt > 0.0) {                                          // a coloured wall-wash off to one side
      vec2 dd = (wn - u_washPos) / vec2(0.38, 0.6);
      float g = u_washAmt * 0.6 * (1.0 - smoothstep(0.0, 1.0, length(dd))) * (1.0 - 0.85 * sk);
      vec3 tint = u_washCol / max(max(u_washCol.r, u_washCol.g), u_washCol.b);
      c = mix(c, c * tint, g) + u_washCol * g * 0.2;
    }
    return c;
  }
  vec3 splitC(vec3 c, float sk) {
    float Y = dot(c, LW), sh = 1.0 - smoothstep(0.0, 0.45, Y), hi = smoothstep(0.55, 1.0, Y);
    return c + u_split * (sh * vec3(-0.015, 0.004, 0.025) + hi * vec3(0.025, 0.008, -0.02)) * (1.0 - 0.7 * sk);
  }
  uint wang(uint v) { v = (v ^ 61u) ^ (v >> 16u); v *= 9u; v ^= v >> 4u; v *= 0x27d4eb2du; v ^= v >> 15u; return v; }
  vec3 look(vec3 c, vec2 s) {
    c *= u_gain;                                                   // exposure + white balance from the face
    float Lm = dot(textureLod(u_cam, s, u_lod).rgb * u_gain, LW);  // the neighbourhood's brightness
    float lift = u_even * clamp((0.42 - Lm) / 0.42, 0.0, 1.0);
    float tame = u_even * clamp((Lm - 0.70) / 0.30, 0.0, 1.0);
    c *= (1.0 + 0.9 * lift) / (1.0 + 0.6 * tame);                  // even lighting
    vec3 hi = max(c - 0.8, 0.0); c = c - hi + 0.2 * (1.0 - exp(-hi * 5.0)); // highlights roll off (never reach 1)
    float Y = dot(c, LW);
    float skinL = smoothstep(0.02, 0.08, c.r - c.g) * smoothstep(0.0, 0.05, c.g - c.b) * (1.0 - smoothstep(0.25, 0.4, c.r - c.b));
    c = mix(c, mix(vec3(Y), c, 0.88), u_skin * skinL);           // natural skin
    if (u_warm > 0.0) {                                             // warm history grade
      vec3 w = pow(max(c, 0.0), vec3(0.97, 1.0, 1.06)) * vec3(1.06, 1.0, 0.88);
      w = mix(vec3(dot(w, LW)), w, 0.9) + (1.0 - Y) * vec3(0.02, 0.012, 0.0);
      c = mix(c, w, u_warm);
    }
    float sk = skinOf(c);
    if (u_roll > 0.0 || u_subject > 0.0 || u_edge > 0.0 || u_washAmt > 0.0) c = polishC(c, sk, (g_q - u_win.xy) / u_win.zw);
    if (u_grade != vec4(0.0, 0.0, 0.0, 1.0) || u_split > 0.0) { c = gradeC(c, sk); if (u_split > 0.0) c = splitC(c, sk); }
    return clamp(c, 0.0, 1.0);
  }
  void main() {
    vec2 q = vec2(p.x, 1.0 - p.y) * u_out; g_q = q;
    float sd = sdWin(q), cov = clamp(0.5 - sd, 0.0, 1.0);
    // the drop shadow under a corner bubble / side window: outside the window only, a little lower than it
    float sh = u_shadow > 0.0 ? u_shadow * 0.55 * (1.0 - smoothstep(-6.0, 30.0, sdWin(q - vec2(0.0, 10.0)))) * (1.0 - cov) : 0.0;
    vec2 uv = (q - u_rect.xy) / u_rect.zw;
    bool inside = cov > 0.0 && all(greaterThanEqual(uv, vec2(0.0))) && all(lessThanEqual(uv, vec2(1.0)));
    if (!inside) { float a = sh * u_opacity; o = vec4(0.0, 0.0, 0.0, a); return; }
    vec2 s = u_mirror == 1 ? vec2(1.0 - uv.x, uv.y) : uv;
    vec3 c = u_on == 1 ? look(camSw(cleanC(sampleDn(s), s), s), s) : camSw(texture(u_cam, s).rgb, s);
    if (u_vig > 0.0) c *= vig(q, sd);                               // corner + edge vignette in the window
    if (u_grain > 0.0) {                                            // Pro camera 4: light film grain (pro_camera.grain_noise)
      uint h = wang(uint(floor(q.x)) + uint(floor(q.y)) * 1931u + uint(u_frameI % 65536) * 7919u);
      c += vec3(u_grain * 2.0 * (float(h & 65535u) / 65535.0 - 0.5));
    }
    float a = cov * u_opacity, b = sh * u_opacity * (1.0 - cov);
    o = vec4(c * a, a + b * (1.0 - a));
  }`;

  // ------------------------------------------------------------------ face stats (same maths as smart_look.face_stats)
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  function faceStats(d, w, h, region) {
    region = region || [0.3, 0.1, 0.7, 0.6];
    const x0 = Math.floor(region[0] * w), x1 = Math.ceil(region[2] * w), y0 = Math.floor(region[1] * h), y1 = Math.ceil(region[3] * h);
    let fr = 0, fg = 0, fb = 0, fw = 0, nSkin = 0, nReg = 0, mr = 0, mg = 0, mb = 0, mn = 0, ysum = 0, yn = 0;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const k = (y * w + x) * 4, r = d[k], g = d[k + 1], b = d[k + 2];
      const Y = 0.299 * r + 0.587 * g + 0.114 * b;
      ysum += Y; yn++;
      if (r < 246 && g < 246 && b < 246 && Y > 16) { mr += r; mg += g; mb += b; mn++; }
      if (x >= x0 && x < x1 && y >= y0 && y < y1) {
        const cb = 128 - 0.168736 * r - 0.331264 * g + 0.5 * b, cr = 128 + 0.5 * r - 0.418688 * g - 0.081312 * b;
        const skin = cb >= 77 && cb <= 127 && cr >= 133 && cr <= 173 && Y > 40;
        const wt = skin ? 1 : 0.15;
        fr += r * wt; fg += g * wt; fb += b * wt; fw += wt; nReg++; if (skin) nSkin++;
      }
    }
    const meanLuma = yn ? ysum / yn / 255 : 0.5;
    const face = fw ? [fr / fw, fg / fw, fb / fw] : [128, 128, 128];
    const faceLuma = (0.299 * face[0] + 0.587 * face[1] + 0.114 * face[2]) / 255;
    const exp = clamp(Math.pow(0.47 / Math.max(faceLuma, 0.03), 0.8), 0.75, 2.2);
    const m = mn ? [mr / mn, mg / mn, mb / mn] : [128, 128, 128], my = (m[0] + m[1] + m[2]) / 3;
    let wb = m.map((c) => 1 + (clamp(my / Math.max(c, 1), 0.8, 1.25) - 1) * 0.5);
    const wy = 0.299 * wb[0] + 0.587 * wb[1] + 0.114 * wb[2];
    wb = wb.map((v) => v / wy);
    return { gain: wb.map((v) => +(v * exp).toFixed(4)), exposure: +exp.toFixed(4), wb: wb.map((v) => +v.toFixed(4)), faceLuma: +faceLuma.toFixed(4),
      meanLuma: +meanLuma.toFixed(4), denoise: +clamp((0.28 - meanLuma) / 0.18, 0, 1).toFixed(3), skin: nReg ? +(nSkin / nReg).toFixed(3) : 0 };
  }
  // the head area of the crop (where a face sits in a talking-head crop), as fractions of the camera picture
  function faceRegion(src, camW, camH) {
    if (!src) return [0.3, 0.1, 0.7, 0.6];
    return [(src.x + 0.3 * src.w) / camW, (src.y + 0.08 * src.h) / camH, (src.x + 0.7 * src.w) / camW, (src.y + 0.6 * src.h) / camH];
  }

  // Pro camera 3 — the virtual operator (pro_camera.py face_box / FaceFollow / zoom_budget, same maths)
  const FACE_DEFAULT = [0.5, 0.38, 0.2, 0.36], HEADROOM = 0.42, FOLLOW_OMEGA = 2.5, FOLLOW_DEADZONE = 0.03;
  function faceBox(d, w, h) {
    const xs = [], ys = [];
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const k = (y * w + x) * 4, r = d[k], g = d[k + 1], b = d[k + 2];
      const Y = 0.299 * r + 0.587 * g + 0.114 * b, cb = 128 - 0.168736 * r - 0.331264 * g + 0.5 * b, cr = 128 + 0.5 * r - 0.418688 * g - 0.081312 * b;
      const fx = (x + 0.5) / w, fy = (y + 0.5) / h;
      if (cb >= 77 && cb <= 127 && cr >= 140 && cr <= 173 && Y > 40 && fx > 0.12 && fx < 0.88 && fy < 0.8) { xs.push(fx); ys.push(fy); }
    }
    if (xs.length < 8) return null;
    const sx = xs.slice().sort((a, b) => a - b), mx = sx[Math.floor((sx.length - 1) / 2)];
    const nx = [], ny = [];
    for (let i = 0; i < xs.length; i++) if (Math.abs(xs[i] - mx) < 0.15) { nx.push(xs[i]); ny.push(ys[i]); }
    ny.sort((a, b) => a - b);
    const top = ny[Math.floor(0.1 * (ny.length - 1))];
    let sp = 0; for (const x of nx) sp += Math.abs(x - mx);
    const fw = clamp(2.5 * sp / nx.length, 0.08, 0.45), fh = Math.min(0.6, fw * (w / h) * 1.25);
    return [mx, top + fh * 0.5, fw, fh];
  }
  const zoomBudget = (vw, rectW) => Math.max(1.12, 1.15 * (+vw || 0) / Math.max(1, +rectW || 0));
  const lowResWarning = (vh) => (+vh || 0) > 0 && +vh <= 1080;
  class FaceFollow {
    constructor() { this.o = [0, 0]; this.v = [0, 0]; this.goal = null; }
    // face: [cx, cy, w, h] camera fractions (view orientation); rz: the zoomed placement without the pan → pan [dx, dy]
    update(face, rz, win, dt) {
      const err = [(win[0] + win[2] / 2) - (rz.x + face[0] * rz.w), (win[1] + HEADROOM * win[3]) - (rz.y + face[1] * rz.h)];
      const lo = [win[0] + win[2] - rz.w - rz.x, win[1] + win[3] - rz.h - rz.y], hi = [win[0] - rz.x, win[1] - rz.y];
      if (!this.goal) { this.goal = [0, 1].map((i) => Math.min(hi[i], Math.max(lo[i], err[i]))); this.o = this.goal.slice(); }
      const dz = [FOLLOW_DEADZONE * win[2], FOLLOW_DEADZONE * win[3]];
      for (let i = 0; i < 2; i++) { if (Math.abs(err[i] - this.goal[i]) > dz[i]) this.goal[i] = err[i]; this.goal[i] = Math.min(hi[i], Math.max(lo[i], this.goal[i])); }
      const T = Math.max(0, +dt || 0), n = Math.max(1, Math.ceil(T / (1 / 60))), hh = T / n, w = FOLLOW_OMEGA;
      for (let s = 0; s < n; s++) for (let i = 0; i < 2; i++) { const a = w * w * (this.goal[i] - this.o[i]) - 2 * w * this.v[i]; this.v[i] += a * hh; this.o[i] += this.v[i] * hh; }
      for (let i = 0; i < 2; i++) if (this.o[i] < lo[i] || this.o[i] > hi[i]) { this.o[i] = Math.min(hi[i], Math.max(lo[i], this.o[i])); this.v[i] = 0; }
      return [this.o[0], this.o[1]];
    }
  }

  // Pro camera 5 — the one-click preset (pro_camera.pro_look): everything scaled by one strength
  const PRO_STRENGTH = 0.7;
  function proLook(strength, wash, grain, washSide) {
    const s = Math.max(0, Math.min(1, strength == null ? PRO_STRENGTH : +strength || 0)), r = (v) => Math.round(v * 1000) / 1000;
    return { look: { on: true, even: 0.45, skin: 0.5, denoise: -1, stabilize: true, pro: r(s),
      vignette: r(0.25 + 0.25 * s),
      grade: "cinematic-warm", gradeAmt: r(s),
      tdn: r(0.6 * s), sharpen: r(0.35 * s), deband: r(0.5 * s),
      follow: true, followZoom: r(1 + 0.1 * s), zoomCap: true,
      subject: r(0.7 * s), edge: r(0.6 * s), roll: r(0.6 * s), split: r(0.4 * s),
      wash: WASH_COLOURS[wash] ? wash : "off", washAmt: r(0.5 * s), washSide: WASH_POS[washSide] ? washSide : "right", grain: grain ? r(0.015 * s) : 0 },
      smartCam: { on: true, intensity: "calm" } };
  }

  // Pro camera ON by default (pro_camera.pro_default): a project / take whose look never set `pro` gets the whole
  // preset at PRO_STRENGTH with the Natural grade; the user's own look keys win; `pro: 0` is an explicit off and is kept.
  // The Smart camera is on (Calm) unless smartCam.on was set. Background removal is never switched on here.
  const PRO_DEFAULT_GRADE = "natural";
  const PRO_OFF = { pro: 0, vignette: 0.4, grade: "off", tdn: 0, sharpen: 0, deband: 0, follow: false, zoomCap: false,
    subject: 0, edge: 0, roll: 0, split: 0, wash: "off", grain: 0 };
  function proDefault(params) {
    const p = Object.assign({}, params || {}), lk = Object.assign({}, p.look || {});
    if (lk.pro == null) {
      const pr = proLook(PRO_STRENGTH, lk.wash, +lk.grain > 0, lk.washSide).look; pr.grade = PRO_DEFAULT_GRADE;
      p.look = Object.assign(pr, lk, { pro: pr.pro });
    }
    const sc = p.smartCam && typeof p.smartCam === "object" ? p.smartCam : {};
    if (typeof sc.on !== "boolean") p.smartCam = Object.assign({ intensity: "calm" }, sc, { on: true });
    p.cutout = p.cutout === true;
    return p;
  }
  const proOn = (look) => +((look || {}).pro) > 0;

  // live: stats from the video every 250 ms (96×54 read), smoothed over ~1 s so exposure never pumps
  class Meter {
    constructor() { this.c = null; this.stats = null; this.last = 0; }
    update(video, now, src, camW, camH) {
      if (now - this.last < 250 && this.stats) return this.stats;
      const dtS = this.last ? Math.min(2, (now - this.last) / 1000) : 1; this.last = now;
      if (!this.c) { this.c = document.createElement("canvas"); this.c.width = 96; this.c.height = 54; this.g = this.c.getContext("2d", { willReadFrequently: true }); }
      try { this.g.drawImage(video, 0, 0, 96, 54); } catch (_) { return this.stats; }
      const px = this.g.getImageData(0, 0, 96, 54).data;
      const s = faceStats(px, 96, 54, faceRegion(src, camW, camH)), fb = faceBox(px, 96, 54);   // + where the face is (Pro camera 3)
      if (!this.stats) { this.stats = Object.assign(s, { face: fb || FACE_DEFAULT.slice() }); return this.stats; }
      const a = 1 - Math.exp(-dtS / 1.0), af = 1 - Math.exp(-dtS / 0.35), o = this.stats;
      this.stats = Object.assign({}, s, { gain: o.gain.map((v, i) => v + (s.gain[i] - v) * a), denoise: o.denoise + (s.denoise - o.denoise) * a,
        face: fb ? o.face.map((v, i) => v + (fb[i] - v) * af) : o.face });
      return this.stats;
    }
  }

  // light stabilization (same algorithm as smart_look.Stabilizer): 80×45 luma, the best global shift (±4 px) between
  // frames on the inner area, the path smoothed (0.5 s), the correction clamped to ±2 % — in camera pixels
  const SW = 80, SH = 45, R = 4;
  function lumaSmall(d) { const y = new Float32Array(SW * SH); for (let i = 0, k = 0; i < y.length; i++, k += 4) y[i] = 0.299 * d[k] + 0.587 * d[k + 1] + 0.114 * d[k + 2]; return y; }
  function bestShift(a, b) {
    let best = [0, 0], bs = Infinity;
    for (let dy = -R; dy <= R; dy++) for (let dx = -R; dx <= R; dx++) {
      let s = 0;
      for (let y = R + 4; y < SH - R - 4; y++) for (let x = R + 4; x < SW - R - 4; x++) s += Math.abs(b[(y + dy) * SW + x + dx] - a[y * SW + x]);
      if (s < bs - 1e-6 || (Math.abs(s - bs) < 1e-6 && Math.abs(dx) + Math.abs(dy) < Math.abs(best[0]) + Math.abs(best[1]))) { bs = s; best = [dx, dy]; }
    }
    return best;
  }
  class Stabilizer {
    constructor() { this.prev = null; this.raw = [0, 0]; this.smooth = [0, 0]; this.c = null; }
    reset() { this.prev = null; this.raw = [0, 0]; this.smooth = [0, 0]; }
    // y: a luma array (SW×SH); dt seconds → correction [dx, dy] in SMALL pixels
    step(y, dt) {
      if (this.prev) { const [dx, dy] = bestShift(this.prev, y); this.raw[0] += dx; this.raw[1] += dy; }
      this.prev = y;
      const a = 1 - Math.exp(-(dt || 1 / 30) / 0.5);
      for (let i = 0; i < 2; i++) this.smooth[i] += (this.raw[i] - this.smooth[i]) * a;
      const lim = [SW * 0.02, SH * 0.02];
      return [0, 1].map((i) => { const c = clamp(this.smooth[i] - this.raw[i], -lim[i], lim[i]); if (Math.abs(this.smooth[i] - this.raw[i]) > lim[i] * 3) this.smooth[i] = this.raw[i]; return c; });
    }
    update(video, dt) {
      if (!this.c) { this.c = document.createElement("canvas"); this.c.width = SW; this.c.height = SH; this.g = this.c.getContext("2d", { willReadFrequently: true }); }
      try { this.g.drawImage(video, 0, 0, SW, SH); } catch (_) { return [0, 0]; }
      return this.step(lumaSmall(this.g.getImageData(0, 0, SW, SH).data), dt);
    }
  }
  Stabilizer.SW = SW; Stabilizer.SH = SH; Stabilizer.ZOOM = 1.03;

  const API = { FS, LOOK_DEFAULTS, GRADES, gradeParams, PRO_STRENGTH, proLook, proDefault, proOn, PRO_OFF, PRO_DEFAULT_GRADE, WASH_COLOURS, WASH_POS, faceInWindow, faceBox, FaceFollow, zoomBudget, lowResWarning, FACE_DEFAULT, faceStats, faceRegion, Meter, Stabilizer, bestShift, lumaSmall };
  // the camera with the look (a KhNaturalCam with this shader)
  function makeCam() {
    const Base = root.KhNaturalCam;
    if (!Base) return null;
    return class KhSmartLookCam extends Base {
      constructor(canvas, opts) {
        super(canvas, Object.assign({ fs: FS }, opts || {}));
        this.look = Object.assign({}, LOOK_DEFAULTS); this.stats = null; this.mip = false;
      }
      setLook(l) { this.look = Object.assign({}, LOOK_DEFAULTS, l || {}); }
      // the temporal denoise keeps the last camera frame: two textures swapped every frame (the upload goes into the
      // older one), so the last frame costs no copy
      render() {
        const gl = this.gl, L = this.look;
        this._tdnOn = !!(gl && L.on && +L.tdn > 0);
        if (this._tdnOn) {
          if (!this.prevTex) {
            this.prevTex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, this.prevTex);
            gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
            gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
            this.hasPrev = false;
          } else if (this._drew) { const t = this.tex; this.tex = this.prevTex; this.prevTex = t; this.hasPrev = true; }
        } else this.hasPrev = false;
        const ok = super.render();
        this._drew = !!(ok && this.opacity > 0);
        this.frame = ((this.frame | 0) + 1) % 65536;                  // the grain's frame index
        return ok;
      }
      setStats(s) { this.stats = s; }
      // the face box in window fractions (pro_camera.face_in_window) for the subject light; null = the default head area
      setFace(f) { this.faceWin = f ? f.slice(0, 4) : null; }
      _uniforms(gl, u) {
        const L = this.look, st = this.stats || { gain: [1, 1, 1], denoise: 0 };
        const [sw, sh] = this.srcSize();
        // mipmaps only when Even lighting reads them; a mipmap filter without them leaves the texture incomplete (black
        // picture with Smart look off — fixed with the corner-shadow work). Set on every frame: the temporal denoise
        // swaps two camera textures.
        const needMip = !!(L.on && L.even > 0);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, needMip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
        if (needMip) gl.generateMipmap(gl.TEXTURE_2D);
        const on = L.on ? 1 : 0;
        // Pro camera 2: the last frame on unit 1 (temporal denoise), the 4-tap sharpen / deband
        const tdn = on && this._tdnOn && this.hasPrev ? +L.tdn || 0 : 0;
        gl.uniform1f(u.u_tdn, tdn); gl.uniform1f(u.u_sharpen, on ? +L.sharpen || 0 : 0); gl.uniform1f(u.u_deband, on ? +L.deband || 0 : 0);
        gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, tdn > 0 ? this.prevTex : this.tex); gl.uniform1i(u.u_prev, 1);
        gl.activeTexture(gl.TEXTURE0);
        gl.uniform1i(u.u_on, on); gl.uniform2f(u.u_texel, 1 / sw, 1 / sh);
        gl.uniform3fv(u.u_gain, on ? st.gain : [1, 1, 1]);
        gl.uniform1f(u.u_even, on ? +L.even : 0); gl.uniform1f(u.u_skin, on ? +L.skin : 0); gl.uniform1f(u.u_warm, on ? +L.warm : 0);
        gl.uniform1f(u.u_denoise, on ? (L.denoise >= 0 ? +L.denoise : st.denoise) : 0);
        gl.uniform1f(u.u_lod, Math.max(0, Math.log2(Math.max(sw, sh) / 24)));
        gl.uniform4fv(u.u_grade, on ? gradeParams(L.grade, L.gradeAmt) : [0, 0, 0, 1]);
        // Pro camera 4: room polish + grain
        const wc = WASH_COLOURS[L.wash], f = this.faceWin || faceInWindow(FACE_DEFAULT, this.rect, this.win);
        gl.uniform1f(u.u_subject, on ? +L.subject || 0 : 0); gl.uniform1f(u.u_edge, on ? +L.edge || 0 : 0); gl.uniform1f(u.u_roll, on ? +L.roll || 0 : 0);
        gl.uniform1f(u.u_split, on ? +L.split || 0 : 0); gl.uniform1f(u.u_grain, on ? +L.grain || 0 : 0);
        gl.uniform1f(u.u_washAmt, on && wc ? +L.washAmt || 0 : 0); gl.uniform3fv(u.u_washCol, wc || [1, 1, 1]);
        gl.uniform2fv(u.u_washPos, WASH_POS[L.washSide] || WASH_POS.right); gl.uniform4fv(u.u_face, f); gl.uniform1i(u.u_frameI, (this.frame | 0) % 65536);
        gl.uniform1f(u.u_vig, +L.vignette || 0); gl.uniform1f(u.u_shadow, this.radius > 0 || this.win[2] < 1919 ? +L.shadow || 0 : 0);
      }
    };
  }
  API.makeCam = makeCam;
  if (typeof module !== "undefined" && module.exports) module.exports = API;
  else { root.KhSmartLook = API; const C = makeCam(); if (C) root.KhSmartLookCam = C; }
})(typeof window !== "undefined" ? window : globalThis);
