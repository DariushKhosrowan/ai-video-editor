// Camera-close prompter: the pure matcher / pacer / fallback (khordegir-studio/khordegir/live_ui/prompter-align.js),
// driven with synthetic transcripts — no audio, no browser.
import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const file = path.join(here, "..", "khordegir-studio", "khordegir", "live_ui", "prompter-align.js");
const mod = { exports: {} };
vm.runInNewContext(fs.readFileSync(file, "utf8"), { module: mod, globalThis: {} });
const A = mod.exports;
const J = (x) => JSON.parse(JSON.stringify(x)); // values from the vm realm → plain values for deepEqual

const SCRIPT = "In 1941 the city of Edo had a million people. The roads were paved with stone and the markets never slept. "
  + "Nobody knew the real reason the empire fell. [pause 1s] But the letters tell a different story.";
const T = A.tokenize(SCRIPT, "en");
const S = T.spoken;
const idx = (w, from = 0) => S.indexOf(w, from);

// feed a transcript word by word (like a recogniser's growing partial) and return the position after each word
function follow(words, start = 0, opts) {
  let pos = start; const heard = []; const trace = [];
  for (const w of words) {
    heard.push(w);
    const r = A.alignStep(S, pos, heard, opts);
    if (r) pos = r.pos;
    trace.push(pos);
  }
  return { pos, trace };
}

test("tokenize: cues are chips, numbers are spoken words, punctuation is dropped", () => {
  assert.deepEqual(J(A.numberWords("1941")), ["nineteen", "forty", "one"]);
  assert.deepEqual(J(A.numberWords("2005")), ["two", "thousand", "five"]);
  assert.deepEqual(J(A.numberWords("250")), ["two", "hundred", "fifty"]);
  assert.deepEqual(J(A.numberWords("1900")), ["nineteen", "hundred"]);
  assert.deepEqual(J(A.numberWords("2026")), ["twenty", "twenty", "six"]);
  assert.deepEqual(J(A.numberWords("12000")), ["twelve", "thousand"]);
  assert.deepEqual(J(A.spokenForms("thirty-four", "en")), ["thirty", "four"]);
  assert.deepEqual(J(A.spokenForms("1990s", "en")), ["nineteen", "ninety"]);
  assert.equal(S[0], "in");
  assert.deepEqual(J(S.slice(1, 4)), ["nineteen", "forty", "one"]);
  const cue = T.tokens.find((t) => t.cue);
  assert.equal(cue.text, "[pause 1s]");
  assert.equal(cue.words.length, 0);
  assert.ok(!S.includes("pause"));
  assert.ok(S.includes("people") && S.includes("slept") && !S.some((w) => /[.,]/.test(w)));
  // every spoken word points back at its display token
  S.forEach((_, k) => assert.ok(T.tokens[T.owner[k]].words.includes(k)));
});

test("Persian is normalised (ي/ی, ك/ک, ZWNJ, digits) and detected", () => {
  assert.equal(A.normWord("مي‌روم"), A.normWord("میروم"));
  assert.equal(A.normWord("كتاب"), "کتاب");
  assert.equal(A.normWord("۱۳۲۰"), "1320");
  assert.equal(A.langOf("چرا روم سقوط کرد؟"), "fa");
  assert.equal(A.langOf("Why did Rome fall?"), "en");
  const fa = A.tokenize("چرا روم سقوط کرد؟ مردم به بازار رفتند.", "fa");
  const r = A.alignStep(fa.spoken, 0, ["چرا", "روم", "سقوط"]);
  assert.equal(r.pos, 3);
});

test("a clean read follows word by word", () => {
  const words = S.slice(0, 20);
  const { trace } = follow(words);
  // after the first two content words the position is exact and then tracks every word
  for (let i = 3; i < words.length; i++) assert.equal(trace[i], i + 1, `after "${words[i]}"`);
});

test("ad-libs (extra words) do not derail it", () => {
  const w = ["in", "nineteen", "forty", "one", "the", "city", "of", "um", "you", "know", "edo", "had", "a", "million", "people"];
  const { pos } = follow(w);
  assert.equal(pos, idx("people") + 1);
});

test("skipped words: it jumps ahead to where he is", () => {
  // skips "had a million people the roads were"
  const w = ["the", "city", "of", "edo", "paved", "with", "stone"];
  const { pos } = follow(w, 0);
  assert.equal(pos, idx("stone") + 1);
});

test("recogniser mistakes (fuzzy words) still land", () => {
  const w = ["the", "rodes", "were", "pave", "with", "stones", "and", "the", "market", "never", "slep"];
  const { pos } = follow(w, idx("the", 12));
  assert.equal(pos, idx("slept") + 1);
});

test("re-reading a line goes back, a single misheard word does not", () => {
  const at = idx("slept") + 1;
  // one stray "roads" (a word from earlier) — stays
  let r = A.alignStep(S, at, ["nobody", "roads"]);
  assert.ok(!r || r.pos >= at, "a lone earlier word must not move it back");
  // he restarts the sentence "The roads were paved with stone" → it goes back to it
  const { pos } = follow(["the", "roads", "were", "paved", "with"], at);
  assert.equal(pos, idx("with") + 1);
});

test("a revised partial that steps back a word is ignored (no jitter)", () => {
  const at = idx("million") + 1;
  const r = A.alignStep(S, at, ["edo", "had", "a"]);
  assert.equal(r.pos, at);
  assert.equal(r.moved, false);
});

test("nothing reliable (silence, unknown words, one stop word) → no move", () => {
  assert.equal(A.alignStep(S, 5, []), null);
  assert.equal(A.alignStep(S, 5, ["[unk]", "unk"]), null);
  assert.equal(A.alignStep(S, 5, ["the"]), null);
  assert.equal(A.alignStep(S, 5, ["banana", "helicopter", "quantum"]), null);
});

test("a far jump ahead needs more than one word", () => {
  const r1 = A.alignStep(S, 0, ["letters"]);
  assert.ok(!r1 || r1.pos < idx("letters"), "one word far ahead is not enough");
  const { pos } = follow(["but", "the", "letters", "tell", "a"], 0);
  assert.equal(pos, idx("a", idx("tell")) + 1);
});

test("similarity: exact, fuzzy, stop words exact only", () => {
  assert.equal(A.similarity("stone", "stone"), 1);
  assert.ok(A.similarity("stones", "stone") >= 0.8);
  assert.ok(A.similarity("markets", "market") >= 0.8);
  assert.equal(A.similarity("the", "then"), 0);
  assert.equal(A.similarity("cat", "car"), 0);
  assert.equal(A.similarity("banana", "stone"), 0);
});

test("pacer: calibrates the noise floor, moves only while speaking, pauses in silence", () => {
  const st = A.createPacer({ wpm: 120 });
  const frame = 0.05;
  for (let t = 0; t < 1.5; t += frame) A.pacerStep(st, -62 + Math.sin(t * 9), frame); // room tone ≈ -62 dB
  assert.ok(st.floor < -58 && st.floor > -66, `floor ${st.floor}`);
  assert.equal(st.pos, 0);
  for (let t = 0; t < 3; t += frame) A.pacerStep(st, -30, frame);                  // 3 s of speech at 120 wpm = 6 words
  assert.ok(Math.abs(st.pos - 6) < 0.3, `pos ${st.pos}`);
  assert.ok(st.speaking);
  const before = st.pos;
  for (let t = 0; t < 2; t += frame) A.pacerStep(st, -63, frame);                  // silence: stops after the hangover
  assert.ok(!st.speaking);
  assert.ok(st.pos - before < 0.8, "only the hangover may move it");
  const held = st.pos;
  for (let t = 0; t < 2; t += frame) A.pacerStep(st, -63, frame);
  assert.equal(st.pos, held);
  // paused (Space): speech does not move it
  st.paused = true;
  for (let t = 0; t < 1; t += frame) A.pacerStep(st, -30, frame);
  assert.equal(st.pos, held);
});

test("pacer: short gaps between words keep it going (hangover), the floor follows a louder room slowly", () => {
  const st = A.createPacer({ wpm: 150 });
  for (let i = 0; i < 30; i++) A.pacerStep(st, -60, 0.05);
  // speech with 0.2 s gaps
  for (let k = 0; k < 10; k++) {
    for (let i = 0; i < 6; i++) A.pacerStep(st, -28, 0.05);
    for (let i = 0; i < 4; i++) { A.pacerStep(st, -61, 0.05); assert.ok(st.speaking, "a 0.2 s gap is still speech"); }
  }
  const f0 = st.floor;
  for (let i = 0; i < 40; i++) A.pacerStep(st, -54, 0.05); // a fan: +6 dB for 2 s
  assert.ok(st.floor > f0 && st.floor - f0 < 3, "rises slowly");
});

test("pacer learns his words per minute", () => {
  const st = A.createPacer({ wpm: 150 });
  A.pacerLearn(st, 50, 15);          // 200 wpm
  assert.ok(st.wpm > 160 && st.wpm < 200);
  const w = st.wpm;
  A.pacerLearn(st, 2, 10);           // too little evidence: unchanged
  assert.equal(st.wpm, w);
  for (let i = 0; i < 20; i++) A.pacerLearn(st, 100, 10);  // 600 wpm → clamped
  assert.equal(st.wpm, 260);
});

test("smooth scrolling approaches without jumps and settles", () => {
  let y = 0; const steps = [];
  for (let i = 0; i < 60; i++) { const n = A.smoothTo(y, 100, 1 / 60, 0.18); steps.push(n - y); y = n; }
  assert.ok(Math.max(...steps) < 12, "no jump bigger than a few px per frame");
  assert.ok(Math.abs(y - 100) < 1.5);
  for (let i = 0; i < 120; i++) y = A.smoothTo(y, 100, 1 / 60, 0.18);
  assert.equal(y, 100);
});

test("lines group by top offset; the token's line is found", () => {
  const lines = A.groupLines([10, 10, 11, 60, 60, 110]);
  assert.deepEqual(J(lines.map((l) => [l.first, l.last])), [[0, 2], [3, 4], [5, 5]]);
  assert.equal(A.lineIndexOf(lines, 0), 0);
  assert.equal(A.lineIndexOf(lines, 4), 1);
  assert.equal(A.lineIndexOf(lines, 5), 2);
});

test("fallback: voice follow needs a model and a mic, else voice pace, else manual", () => {
  assert.equal(A.chooseMode("auto", { engine: "vosk" }, true).mode, "follow");
  const p = A.chooseMode("auto", { engine: null, reason: "vosk not installed" }, true);
  assert.equal(p.mode, "pace");
  assert.match(p.reason, /vosk not installed/);
  assert.equal(A.chooseMode("follow", { engine: null }, true).mode, "pace");
  assert.equal(A.chooseMode("follow", null, true).mode, "pace");
  assert.equal(A.chooseMode("auto", { engine: "vosk" }, false).mode, "manual");
  assert.equal(A.chooseMode("pace", { engine: "vosk" }, true).mode, "pace");
  assert.equal(A.chooseMode("manual", { engine: "vosk" }, true).mode, "manual");
  assert.equal(A.chooseMode("bogus", { engine: "vosk" }, true).mode, "follow");
});

test("a whole synthetic take with ad-libs, a skip and a re-read ends on the last word", () => {
  const take = ("in nineteen forty one the city of edo had uh a million people the roads were paved with stone "
    + "and the markets never slept nobody knew the real reason the empire fell sorry nobody knew the real reason the empire fell "
    + "but the letters tell a different story").split(" ");
  const { pos, trace } = follow(take);
  assert.equal(pos, S.length);
  // never runs backwards except at the re-read
  let backs = 0; for (let i = 1; i < trace.length; i++) if (trace[i] < trace[i - 1]) backs++;
  assert.ok(backs <= 1, `went back ${backs} times`);
});
