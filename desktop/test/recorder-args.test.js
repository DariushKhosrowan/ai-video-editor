"use strict";
const test = require("node:test");
const assert = require("node:assert");
const { buildRecordArgs, buildFinalizeArgs, concatList, camRect, videoEncoderArgs } = require("../lib/ffargs");
const { parsePactlSources, matchSource, resolveCam, norm } = require("../lib/devices");

const after = (a, flag) => a[a.indexOf(flag) + 1];

test("stage + mic with NVENC: BGRA straight into the GPU encoder, no CPU filters", () => {
  const a = buildRecordArgs({ out: "/tmp/p.mkv", encoder: "h264_nvenc", fps: 30, mbps: 12, frame: { w: 1920, h: 1080 }, mic: "alsa_input.usb-mic" });
  assert.equal(after(a, "-pix_fmt"), "bgra");
  assert.equal(after(a, "-s"), "1920x1080");
  assert.ok(!a.includes("-filter_complex"), "no filter graph when the frame is already 1920x1080");
  assert.ok(!a.includes("-vf"));
  assert.equal(after(a, "-c:v"), "h264_nvenc");
  assert.equal(after(a, "-map"), "0:v");
  assert.ok(a.includes("1:a"));
  assert.ok(a.includes("alsa_input.usb-mic"));
  assert.equal(after(a, "-fps_mode"), "cfr");
  assert.equal(a.filter((x) => x === "-use_wallclock_as_timestamps").length, 1);
  assert.equal(a[a.length - 1], "/tmp/p.mkv");
  assert.equal(a[a.length - 2], "matroska");
});

test("mic is never processed: no highpass / denoise / compressor filters on the voice", () => {
  const a = buildRecordArgs({ out: "o.mkv", encoder: "libx264", frame: null, mic: "default" });
  const af = after(a, "-af");
  assert.match(af, /^aresample=async=1000:first_pts=0$/);
  assert.equal(after(a, "-b:a"), "256k");
  assert.equal(after(a, "-ar"), "48000");
  assert.ok(!a.includes("-c:v"), "voice-only has no video encoder");
});

test("HiDPI frame gets scaled, webcam is overlaid in the chosen corner", () => {
  const a = buildRecordArgs({ out: "o.mkv", encoder: "h264_nvenc", frame: { w: 3840, h: 2160 }, mic: "m", cam: { device: "/dev/video0", pos: "tl", size: 25 } });
  const fc = after(a, "-filter_complex");
  assert.match(fc, /\[0:v\]scale=1920:1080,setsar=1\[st\]/);
  assert.match(fc, /\[1:v\]scale=480:270/);
  assert.match(fc, /overlay=36:36/);
  assert.ok(a.includes("2:a"));
  assert.equal(after(a, "-input_format"), "mjpeg");
});

test("VAAPI fallback uploads to the GPU", () => {
  const a = buildRecordArgs({ out: "o.mkv", encoder: "h264_vaapi", frame: { w: 1920, h: 1080 }, mic: "m" });
  assert.match(after(a, "-filter_complex"), /format=nv12,hwupload\[vh\]/);
  assert.equal(after(a, "-vaapi_device"), "/dev/dri/renderD128");
});

test("unknown encoder falls back to libx264", () => {
  assert.equal(after(buildRecordArgs({ out: "o", encoder: "nope", frame: { w: 1920, h: 1080 } }), "-c:v"), "libx264");
  assert.equal(after(videoEncoderArgs("h264_nvenc", 999), "-b:v"), "80M");
});

test("finalize: one part is a remux, several are concatenated, both faststart MP4", () => {
  const one = buildFinalizeArgs(["/a/part-001.mkv"], "/a/list.txt", "/r/t.mp4");
  assert.equal(after(one, "-i"), "/a/part-001.mkv");
  assert.ok(one.includes("+faststart"));
  const many = buildFinalizeArgs(["a", "b"], "/a/list.txt", "/r/t.mp4");
  assert.equal(after(many, "-f"), "concat");
  assert.equal(after(many, "-i"), "/a/list.txt");
  assert.equal(concatList(["/x/it's.mkv"]), "file '/x/it'\\''s.mkv'\n");
});

test("cam rectangle stays inside the frame", () => {
  const r = camRect("br", 22);
  assert.ok(r.x + r.w <= 1920 && r.y + r.h <= 1080 && r.w % 2 === 0 && r.h % 2 === 0);
});

const PACTL = `Source #55
	State: SUSPENDED
	Name: alsa_output.pci-0000_00_1f.3.analog-stereo.monitor
	Description: Monitor of Built-in Audio Analog Stereo
	Properties:
		device.class = "monitor"
Source #56
	State: RUNNING
	Name: alsa_input.usb-Blue_Microphones_Yeti_Stereo_Microphone-00.analog-stereo
	Description: Yeti Stereo Microphone Analog Stereo
	Properties:
		device.class = "sound"
Source #57
	Name: alsa_input.pci-0000_00_1f.3.analog-stereo
	Description: Built-in Audio Analog Stereo
`;

test("pactl sources: monitors dropped, browser label matched to the source", () => {
  const s = parsePactlSources(PACTL);
  assert.deepEqual(s.map((x) => x.name), ["alsa_input.usb-Blue_Microphones_Yeti_Stereo_Microphone-00.analog-stereo", "alsa_input.pci-0000_00_1f.3.analog-stereo"]);
  assert.equal(matchSource(s, "Yeti Stereo Microphone Analog Stereo").name, s[0].name);
  assert.equal(matchSource(s, "Default - Built-in Audio Analog Stereo").name, s[1].name);
  assert.equal(matchSource(s, ""), null);
  assert.equal(norm("HD Webcam (0c45:6366)"), "hd webcam");
});

test("webcam label -> /dev/videoN (first capture node; default when no match)", () => {
  const cams = [{ device: "/dev/video0", label: "Integrated Camera: Integrated C", num: 0 }, { device: "/dev/video2", label: "HD Pro Webcam C920", num: 2 }];
  assert.equal(resolveCam("HD Pro Webcam C920 (046d:082d)", cams), "/dev/video2");
  assert.equal(resolveCam("something else", cams), "/dev/video0");
  assert.equal(resolveCam("x", []), null);
});

test("raw takes stay clean: the logo watermark is burned in at Finish → MP4, never by the recorder", () => {
  const a = buildRecordArgs({ out: "o.mkv", encoder: "h264_nvenc", frame: { w: 3840, h: 2160 }, mic: "m", cam: { device: "/dev/video0", pos: "br", size: 22 } });
  assert.ok(!a.join(" ").includes("colorchannelmixer"));
  assert.ok(!a.some((x) => /\.png$/i.test(x)));
});
