"use strict";
/* Pure helpers that build the ffmpeg command lines for the native recorder (unit-tested, no Electron needed).

   Video  : the stage, rendered off-screen by Electron at 1920x1080, arrives as raw BGRA frames on stdin.
            NVENC takes BGRA directly and converts on the GPU, so the CPU never touches a pixel.
   Audio  : the microphone straight from PulseAudio / PipeWire — no browser echo cancel, noise suppression or AGC,
            so the voice is exactly what the mic hears: 48 kHz, 24-bit, mono, stored LOSSLESS (FLAC) — the podcast
            voice chain (voice_enhance.py) then works on the untouched signal, not on an AAC copy. A stereo interface
            that carries the mic on one side is read on that side only (micChannel "left" / "right"): no -6 dB
            downmix and no noise from the empty input.
   Sync   : both inputs are stamped with the wall clock (Pulse timestamps every 20 ms fragment), aresample async
            follows any drift between the audio clock and the wall clock (sample-accurate soft compensation, never
            a resample of the whole take), then the output is forced to constant 30 fps. FLAC has no encoder delay
            or priming (AAC has 1024 samples), so the voice starts exactly where it was captured.
   Safety : each segment is Matroska (survives a crash or power cut); Stop remuxes the segments into one MP4. */

const ENCODERS = ["h264_nvenc", "h264_vaapi", "libx264"];
const AUDIO_RATE = 48000;
// capture sample formats Pulse can hand ffmpeg (forced with -c:a before -i): 24-bit by default, 16-bit as the fallback
const MIC_FORMATS = { s24: { codec: "pcm_s24le", bytes: 3, enc: ["-sample_fmt", "s32", "-bits_per_raw_sample", "24"] },
  s16: { codec: "pcm_s16le", bytes: 2, enc: ["-sample_fmt", "s16"] } };
const MIC_CHANNELS = ["auto", "left", "right"];
/* Input TUNING options: they make a take better (deeper queues, wall-clock stamps, small Pulse fragments) but no take
   needs them. ffmpeg builds differ on which of them an input accepts (one build reads -thread_queue_size as a muxer-only
   option and refuses the whole command: "cannot be applied to input url … Error parsing options"), so every one is
   optional: the recorder probes this ffmpeg once, leaves out what it refuses, and a start that still fails on option
   parsing is retried without any of them. Required options (format, rate, channels, the input itself) are never dropped. */
const TUNING_OPTIONS = ["thread_queue_size", "use_wallclock_as_timestamps", "fragment_size"];
// an ffmpeg exit that means "this build does not take one of the options", not "the device or file failed"
const OPTION_ERROR = /Error parsing options|cannot be applied to input|Unrecognized option|Option not found|Option \S+ not found|is not a valid option|Invalid option/i;

const dropSet = (opts) => new Set(Array.isArray(opts && opts.drop) ? opts.drop : opts && opts.drop instanceof Set ? [...opts.drop] : []);
/** ["-name", value] unless this ffmpeg refuses the option (opts.drop), then nothing. */
function tune(drop, name, value) { return drop.has(name) ? [] : [`-${name}`, String(value)]; }

/** The microphone input + its filter: 48 kHz, 20 ms Pulse fragments, one channel (picked side or Pulse's mono mix). */
function micInputArgs(opts) {
  const side = MIC_CHANNELS.includes(opts.micChannel) ? opts.micChannel : "auto";
  const fmt = MIC_FORMATS[opts.micFormat] || MIC_FORMATS.s24;
  const ch = side === "auto" ? 1 : 2;
  const frag = Math.round(AUDIO_RATE * 0.02) * fmt.bytes * ch; // 20 ms: small enough for tight timestamps, no xruns
  const drop = dropSet(opts);
  const input = [...tune(drop, "thread_queue_size", 4096), "-c:a", fmt.codec, "-f", "pulse", "-sample_rate", String(AUDIO_RATE), "-channels", String(ch),
    ...tune(drop, "fragment_size", frag), "-i", opts.mic || "default"];
  const pick = side === "left" ? "pan=mono|c0=c0," : side === "right" ? "pan=mono|c0=c1," : "";
  return { input, filter: `${pick}aresample=async=1000:first_pts=0` };
}

/** Lossless voice in the crash-safe Matroska segments (FLAC at the capture's bit depth, level 5: ~1 % of a core). */
function audioEncoderArgs(micFormat) {
  const fmt = MIC_FORMATS[micFormat] || MIC_FORMATS.s24;
  return ["-c:a", "flac", "-compression_level", "5", ...fmt.enc, "-ar", String(AUDIO_RATE), "-ac", "1"];
}

function videoEncoderArgs(encoder, mbps) {
  const b = Math.max(2, Math.min(80, Number(mbps) || 12));
  if (encoder === "h264_nvenc") {
    return ["-c:v", "h264_nvenc", "-preset", "p5", "-tune", "hq", "-profile:v", "high", "-rc", "vbr", "-cq", "19",
      "-b:v", `${b}M`, "-maxrate", `${Math.round(b * 1.6)}M`, "-bufsize", `${b * 2}M`, "-g", "60", "-bf", "2",
      "-spatial-aq", "1", "-temporal-aq", "1"];
  }
  if (encoder === "h264_vaapi") {
    return ["-c:v", "h264_vaapi", "-rc_mode", "VBR", "-b:v", `${b}M`, "-maxrate", `${Math.round(b * 1.6)}M`, "-g", "60"];
  }
  return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-maxrate", `${Math.round(b * 1.6)}M`,
    "-bufsize", `${b * 2}M`, "-g", "60", "-pix_fmt", "yuv420p"];
}

function camRect(pos, sizePct, W = 1920, H = 1080) {
  const w = Math.round((W * Math.max(8, Math.min(60, Number(sizePct) || 22))) / 100 / 2) * 2;
  const h = Math.round((w * 9) / 16 / 2) * 2;
  const m = 36;
  const p = String(pos || "br");
  return { w, h, x: p.includes("r") ? W - w - m : m, y: p.includes("b") ? H - h - m : m };
}

/**
 * opts: { out, encoder, fps, mbps, frame: {w,h} | null (no stage video), mic: pulse source name,
 *         micChannel: "auto" | "left" | "right", micFormat: "s24" (default) | "s16",
 *         cam: { device, pos, size } | null, vaapiDevice }
 */
function buildRecordArgs(opts) {
  const fps = Number(opts.fps) || 30;
  const enc = ENCODERS.includes(opts.encoder) ? opts.encoder : "libx264";
  const a = ["-hide_banner", "-loglevel", "warning", "-stats", "-y"];
  if (enc === "h264_vaapi") a.push("-vaapi_device", opts.vaapiDevice || "/dev/dri/renderD128");
  const inputs = [], drop = dropSet(opts);
  if (opts.frame) {
    a.push(...tune(drop, "thread_queue_size", 16), ...tune(drop, "use_wallclock_as_timestamps", 1), "-f", "rawvideo", "-pix_fmt", "bgra",
      "-s", `${opts.frame.w}x${opts.frame.h}`, "-framerate", String(fps), "-i", "pipe:0");
    inputs.push("stage");
  }
  if (opts.cam && opts.cam.device) {
    a.push(...tune(drop, "thread_queue_size", 64), ...tune(drop, "use_wallclock_as_timestamps", 1), "-f", "v4l2", "-input_format", "mjpeg",
      "-video_size", "1280x720", "-framerate", "30", "-i", opts.cam.device);
    inputs.push("cam");
  }
  const mic = micInputArgs(opts);
  a.push(...mic.input);
  const audioIdx = inputs.length;
  const stageIdx = inputs.indexOf("stage"), camIdx = inputs.indexOf("cam");
  const hasVideo = stageIdx >= 0 || camIdx >= 0;

  if (hasVideo) {
    const chain = [];
    let vlabel;
    const needScale = stageIdx >= 0 && (opts.frame.w !== 1920 || opts.frame.h !== 1080);
    if (stageIdx >= 0 && camIdx >= 0) {
      const r = camRect(opts.cam.pos, opts.cam.size);
      chain.push(`[${stageIdx}:v]${needScale ? "scale=1920:1080," : ""}setsar=1[st]`);
      chain.push(`[${camIdx}:v]scale=${r.w}:${r.h}:force_original_aspect_ratio=increase,crop=${r.w}:${r.h},setsar=1[cm]`);
      chain.push(`[st][cm]overlay=${r.x}:${r.y}:format=auto[vo]`);
      vlabel = "[vo]";
    } else if (camIdx >= 0) {
      chain.push(`[${camIdx}:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1[vo]`);
      vlabel = "[vo]";
    } else if (needScale) {
      chain.push(`[${stageIdx}:v]scale=1920:1080,setsar=1[vo]`);
      vlabel = "[vo]";
    }
    if (enc === "h264_vaapi") {
      const src = vlabel || `[${stageIdx}:v]`;
      chain.push(`${src}format=nv12,hwupload[vh]`);
      vlabel = "[vh]";
    }
    if (chain.length) a.push("-filter_complex", chain.join(";"), "-map", vlabel);
    else a.push("-map", `${stageIdx}:v`);
    a.push("-fps_mode", "cfr", "-r", String(fps), ...videoEncoderArgs(enc, opts.mbps));
  }
  a.push("-map", `${audioIdx}:a`, "-af", mic.filter, ...audioEncoderArgs(opts.micFormat));
  a.push("-f", "matroska", opts.out);
  return a;
}

/** Remux the recorded segments into the final file (no re-encode). FLAC in MP4 is standard (ISO/IEC 14496-12
 *  "fLaC" entry; Chromium/Electron, Firefox, VLC, mpv play it); ffmpeg < 6 still calls the muxing experimental,
 *  hence -strict experimental (a no-op on newer ffmpeg). */
function buildFinalizeArgs(parts, listFile, out, isAudioOnly) {
  const tail = ["-c", "copy", "-strict", "experimental", "-movflags", "+faststart", "-f", "mp4", out];
  if (parts.length === 1) return ["-hide_banner", "-loglevel", "error", "-y", "-i", parts[0], ...tail];
  void isAudioOnly;
  return ["-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", listFile, ...tail];
}

function concatList(parts) {
  return parts.map((p) => `file '${String(p).replace(/'/g, "'\\''")}'`).join("\n") + "\n";
}

/** Does this ffmpeg take `-name value` as an INPUT option? A 50 ms silent lavfi input with the option in front of it. */
function inputOptionProbeArgs(name, value) {
  return ["-hide_banner", "-loglevel", "error", `-${name}`, String(value), "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
    "-t", "0.05", "-f", "null", "-"];
}
const isOptionError = (stderr) => OPTION_ERROR.test(String(stderr || ""));

/** The order a take tries its capture settings in: what this ffmpeg is known to take first, then without any tuning
 *  option (an option error), then 16-bit samples (a sound server that refuses 24-bit). Each is a complete, valid take. */
function startLadder(micFormat, drop) {
  const known = [...dropSet({ drop })];
  const all = [...new Set([...known, ...TUNING_OPTIONS])];
  const out = [{ micFormat: micFormat || "s24", drop: known }];
  if (known.length < TUNING_OPTIONS.length) out.push({ micFormat: micFormat || "s24", drop: all, why: "option" });
  if ((micFormat || "s24") !== "s16") out.push({ micFormat: "s16", drop: all, why: "format" });
  return out;
}

function encoderProbeArgs(encoder) {
  const a = ["-hide_banner", "-loglevel", "error"];
  if (encoder === "h264_vaapi") a.push("-vaapi_device", "/dev/dri/renderD128");
  a.push("-f", "lavfi", "-i", "color=c=black:s=640x360:r=30", "-frames:v", "10");
  if (encoder === "h264_vaapi") a.push("-vf", "format=nv12,hwupload");
  a.push("-c:v", encoder, "-f", "null", "-");
  return a;
}

module.exports = { TUNING_OPTIONS, inputOptionProbeArgs, isOptionError, startLadder, ENCODERS, MIC_CHANNELS, MIC_FORMATS, micInputArgs, audioEncoderArgs, buildRecordArgs, buildFinalizeArgs, concatList, encoderProbeArgs, videoEncoderArgs, camRect };
