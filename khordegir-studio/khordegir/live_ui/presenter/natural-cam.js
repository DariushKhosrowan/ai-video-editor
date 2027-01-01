/* Natural camera — the presenter's real camera picture, no background removal (Camera panel → Background removal off,
   the default). Draws the camera into its window of the 1920×1080 frame (full screen, the side panel or the corner
   bubble) through the crop (PresenterCore.cropPlacement: the whole camera picture is placed so the crop's source
   rectangle fills the window; whatever falls outside the window is clipped). Same maths as the export
   (presenter_composite.Renderer, natural mode), which crops the full-resolution raw camera, so it stays sharp and
   matches this preview.

   WebGL2 when available (rounded window corners, one pass, the look hook used by Smart look); a Canvas 2D fallback
   (clip + drawImage) otherwise — never an empty frame.

   API: new KhNaturalCam(canvas) · .setSource(video|image|canvas) · .setPlacement(rect, win, radius) (output px, 1920×1080
   space) · .setParams({mirror}) · .setOpacity(a) · .opacity · .render() · .readPixels() (tests) · .kind ("webgl2"|"2d")
   Browser: window.KhNaturalCam · Node: module.exports (placement maths only, for tests). */
(function (root) {
  "use strict";
  const W = 1920, H = 1080;
  const VS = `#version 300 es
  in vec2 a; out vec2 p;
  void main() { p = a; gl_Position = vec4(a * 2.0 - 1.0, 0.0, 1.0); }`;
  const FS = `#version 300 es
  precision highp float;
  in vec2 p; out vec4 o;
  uniform sampler2D u_cam; uniform vec4 u_rect, u_win; uniform float u_radius, u_opacity; uniform int u_mirror; uniform vec2 u_out;
  // rounded-rectangle coverage of the window (1 inside, 0 outside, 1 px anti-aliased edge)
  float winCover(vec2 q) {
    vec2 c = u_win.xy + u_win.zw * 0.5, h = u_win.zw * 0.5 - vec2(u_radius);
    vec2 d = abs(q - c) - h;
    float sd = length(max(d, 0.0)) + min(max(d.x, d.y), 0.0) - u_radius;
    return clamp(0.5 - sd, 0.0, 1.0);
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
  vec3 look(vec3 c, vec2 uv) { return c; }   // Smart look hooks in here
  void main() {
    vec2 q = vec2(p.x, 1.0 - p.y) * u_out;             // output pixel, 1920×1080 space, y down
    float cov = winCover(q);
    if (cov <= 0.0) { o = vec4(0.0); return; }
    vec2 uv = (q - u_rect.xy) / u_rect.zw;
    if (any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0)))) { o = vec4(0.0); return; }
    vec2 s = u_mirror == 1 ? vec2(1.0 - uv.x, uv.y) : uv;
    vec3 c = look(camSw(texture(u_cam, s).rgb, s), uv);
    float a = cov * u_opacity;
    o = vec4(c * a, a);                                // premultiplied
  }`;

  class KhNaturalCam {
    constructor(canvas, opts) {
      this.canvas = canvas; this.opts = opts || {};
      this.src = null; this.rect = { x: 0, y: 0, w: W, h: H }; this.win = [0, 0, W, H]; this.radius = 0;
      this.p = { mirror: false }; this.opacity = 0;
      this.gl = this.opts.force2d ? null : canvas.getContext("webgl2", { premultipliedAlpha: true, alpha: true, preserveDrawingBuffer: true, antialias: false });
      if (this.gl) { try { this._initGl(); this.kind = "webgl2"; } catch (e) { this.gl = null; } }
      if (!this.gl) { this.g = canvas.getContext("2d"); this.kind = "2d"; }
    }
    _initGl() {
      const gl = this.gl;
      const sh = (t, s) => { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(x)); return x; };
      const pr = gl.createProgram();
      gl.attachShader(pr, sh(gl.VERTEX_SHADER, this.opts.vs || VS)); gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, this.opts.fs || FS)); gl.linkProgram(pr);
      if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(pr));
      this.prog = pr; this.u = {};
      const n = gl.getProgramParameter(pr, gl.ACTIVE_UNIFORMS);
      for (let i = 0; i < n; i++) { const info = gl.getActiveUniform(pr, i); this.u[info.name] = gl.getUniformLocation(pr, info.name); }
      const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW);
      this.vao = gl.createVertexArray(); gl.bindVertexArray(this.vao);
      const loc = gl.getAttribLocation(pr, "a"); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
      this.tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, this.tex);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    }
    setSource(s) { this.src = s; }
    setParams(p) { Object.assign(this.p, p || {}); }
    setOpacity(a) { this.opacity = Math.max(0, Math.min(1, +a || 0)); }
    setPlacement(rect, win, radius) { if (rect) this.rect = Object.assign({}, rect); if (win) this.win = win.slice(0, 4); this.radius = Math.max(0, +radius || 0); }
    srcSize() { const s = this.src; return s ? [s.videoWidth || s.naturalWidth || s.width || 0, s.videoHeight || s.naturalHeight || s.height || 0] : [0, 0]; }
    // extra uniforms (Smart look, vignette, shadow) are set by a subclass / hook before the draw
    _uniforms() {}
    render() {
      const [sw, sh] = this.srcSize();
      if (!this.src || !sw || !sh) return false;
      if (this.gl) {
        const gl = this.gl, u = this.u, c = this.canvas;
        gl.viewport(0, 0, c.width, c.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
        if (this.opacity <= 0) return true;
        gl.useProgram(this.prog); gl.bindVertexArray(this.vao);
        gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.tex);
        try { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, this.src); } catch (_) { return false; }
        gl.uniform1i(u.u_cam, 0);
        gl.uniform4f(u.u_rect, this.rect.x, this.rect.y, this.rect.w, this.rect.h);
        gl.uniform4f(u.u_win, this.win[0], this.win[1], this.win[2], this.win[3]);
        gl.uniform1f(u.u_radius, this.radius); gl.uniform1f(u.u_opacity, this.opacity);
        gl.uniform1i(u.u_mirror, this.p.mirror ? 1 : 0); gl.uniform2f(u.u_out, W, H);
        const sw = this.p.sw;   // [ev, warmth, tint, brightness, contrast, saturation, sharpness] or null
        if (u.u_sw1) { gl.uniform4f(u.u_sw1, sw ? sw[0] : 0, sw ? sw[1] : 0, sw ? sw[2] : 0, sw ? sw[3] : 0); gl.uniform4f(u.u_sw2, sw ? sw[4] : 0, sw ? sw[5] : 0, sw ? sw[6] : 0, sw ? 1 : 0); }
        this._uniforms(gl, u);
        gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
        return true;
      }
      const g = this.g, c = this.canvas, k = c.width / W;
      g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, c.width, c.height);
      if (this.opacity <= 0) return true;
      g.save(); g.scale(k, k); g.globalAlpha = this.opacity;
      const [x, y, w, h] = this.win, r = Math.min(this.radius, w / 2, h / 2);
      g.beginPath();
      if (g.roundRect) g.roundRect(x, y, w, h, r); else g.rect(x, y, w, h);
      g.clip();
      const R = this.rect;
      if (this.p.mirror) { g.translate(R.x + R.w, R.y); g.scale(-1, 1); g.drawImage(this.src, 0, 0, R.w, R.h); }
      else g.drawImage(this.src, R.x, R.y, R.w, R.h);
      g.restore();
      return true;
    }
    readPixels() {
      const c = this.canvas;
      if (this.gl) { const gl = this.gl, out = new Uint8Array(c.width * c.height * 4); gl.readPixels(0, 0, c.width, c.height, gl.RGBA, gl.UNSIGNED_BYTE, out); return { data: out, w: c.width, h: c.height, flipY: true }; }
      return { data: this.g.getImageData(0, 0, c.width, c.height).data, w: c.width, h: c.height, flipY: false };
    }
  }
  KhNaturalCam.W = W; KhNaturalCam.H = H; KhNaturalCam.FS = FS; KhNaturalCam.SW_GLSL = `  // camera software settings (Camera panel → Camera settings → Picture; camera_sw.py mirrors it for Export):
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
`; KhNaturalCam.VS = VS;
  if (typeof module !== "undefined" && module.exports) module.exports = KhNaturalCam;
  else root.KhNaturalCam = KhNaturalCam;
})(typeof window !== "undefined" ? window : globalThis);
