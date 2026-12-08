"use strict";
/* Pure helpers that build the ffmpeg command lines for the native recorder (unit-tested, no Electron needed).

   Video  : the stage, rendered off-screen by Electron at 1920x1080, arrives as raw BGRA frames on stdin.
            NVENC takes BGRA directly and converts on the GPU, so the CPU never touches a pixel.
   Audio  : the microphone straight from PulseAudio / PipeWire — no browser echo cancel, noise suppression or AGC,
            so the voice is exactly what the mic hears (48 kHz, mono, AAC 256k).
   Sync   : both inputs are stamped with the wall clock, then the output is forced to constant 30 fps.
   Safety : each segment is Matroska (survives a crash or power cut); Stop remuxes the segments into one MP4. */

const ENCODERS = ["h264_nvenc", "h264_vaapi", "libx264"];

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
 *         cam: { device, pos, size } | null, vaapiDevice }
 */
function buildRecordArgs(opts) {
  const fps = Number(opts.fps) || 30;
  const enc = ENCODERS.includes(opts.encoder) ? opts.encoder : "libx264";
  const a = ["-hide_banner", "-loglevel", "warning", "-stats", "-y"];
  if (enc === "h264_vaapi") a.push("-vaapi_device", opts.vaapiDevice || "/dev/dri/renderD128");
  const inputs = [];
  if (opts.frame) {
    a.push("-thread_queue_size", "16", "-use_wallclock_as_timestamps", "1", "-f", "rawvideo", "-pix_fmt", "bgra",
      "-s", `${opts.frame.w}x${opts.frame.h}`, "-framerate", String(fps), "-i", "pipe:0");
    inputs.push("stage");
  }
  if (opts.cam && opts.cam.device) {
    a.push("-thread_queue_size", "64", "-use_wallclock_as_timestamps", "1", "-f", "v4l2", "-input_format", "mjpeg",
      "-video_size", "1280x720", "-framerate", "30", "-i", opts.cam.device);
    inputs.push("cam");
  }
  a.push("-thread_queue_size", "4096", "-f", "pulse", "-sample_rate", "48000", "-channels", "1",
    "-fragment_size", "1920", "-i", opts.mic || "default");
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
  a.push("-map", `${audioIdx}:a`, "-af", "aresample=async=1000:first_pts=0", "-c:a", "aac", "-b:a", "256k", "-ar", "48000");
  a.push("-f", "matroska", opts.out);
  return a;
}

/** Remux the recorded segments into the final file (no re-encode). */
function buildFinalizeArgs(parts, listFile, out, isAudioOnly) {
  const tail = ["-c", "copy", "-movflags", "+faststart", "-f", "mp4", out];
  if (parts.length === 1) return ["-hide_banner", "-loglevel", "error", "-y", "-i", parts[0], ...tail];
  void isAudioOnly;
  return ["-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", listFile, ...tail];
}

function concatList(parts) {
  return parts.map((p) => `file '${String(p).replace(/'/g, "'\\''")}'`).join("\n") + "\n";
}

function encoderProbeArgs(encoder) {
  const a = ["-hide_banner", "-loglevel", "error"];
  if (encoder === "h264_vaapi") a.push("-vaapi_device", "/dev/dri/renderD128");
  a.push("-f", "lavfi", "-i", "color=c=black:s=640x360:r=30", "-frames:v", "10");
  if (encoder === "h264_vaapi") a.push("-vf", "format=nv12,hwupload");
  a.push("-c:v", encoder, "-f", "null", "-");
  return a;
}

module.exports = { ENCODERS, buildRecordArgs, buildFinalizeArgs, concatList, encoderProbeArgs, videoEncoderArgs, camRect };
