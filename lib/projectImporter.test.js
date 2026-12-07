import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  BUNDLE_FORMAT_ID,
  buildProjectExportBundle,
  detectImportFormat,
  generateBaseProjectTemplate,
  parsePreparedScriptMarkdown,
  sanitizeBundleAssetName,
  slugifyProjectName,
  validateAndNormalizeProjectImport,
} from "./projectImporter.js";
import { Project, listThemeNames, loadTemplateRegistry } from "./project.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, "..");
const PKG_ROOT = path.join(ROOT, "khordegir-studio", "khordegir");
const VIDEOS_ROOT = path.join(ROOT, "khordegir-studio", "videos");

const registry = loadTemplateRegistry(PKG_ROOT);
const themes = listThemeNames(PKG_ROOT);

test("generateBaseProjectTemplate produces valid re-importable English and Persian YAML templates", () => {
  for (const lang of ["en", "fa"]) {
    const tplYaml = generateBaseProjectTemplate({ lang });
    const res = validateAndNormalizeProjectImport(
      { filename: "video.yaml", content: tplYaml },
      { registry, availableThemes: themes }
    );
    assert.equal(res.ok, true, `Base template (${lang}) should validate cleanly: ${res.error || ""}`);
    assert.equal(res.report.unknownTemplates.length, 0, `No unknown templates in ${lang} base template`);
    assert.ok(res.report.slidesCount >= 4);
    assert.equal(res.report.sayCoverage.percent, 100);
  }
});

test("english-convey-video1 prepared project loads with all 23 enhanced script slides, 4 podcast_reel scenes, zero warnings, and 100% teleprompter scripts", () => {
  const projDir = path.join(VIDEOS_ROOT, "english-convey-video1");
  const yamlText = fs.readFileSync(path.join(projDir, "video.yaml"), "utf8");

  const imported = validateAndNormalizeProjectImport(
    { name: "english-convey-video1", filename: "video.yaml", content: yamlText },
    { registry, availableThemes: themes }
  );
  assert.equal(imported.ok, true, imported.error || "");
  assert.equal(imported.report.slidesCount, 23);
  assert.equal(imported.report.unknownTemplates.length, 0);
  assert.equal(imported.report.sayCoverage.withSay, 23);
  assert.equal(imported.report.sayCoverage.percent, 100);
  assert.equal(imported.report.theme, "english-convey");
  assert.equal(imported.report.warnings.length, 0);

  const proj = new Project(projDir, PKG_ROOT);
  assert.equal(proj.slides.length, 23);
  assert.equal(proj.theme, "english-convey");
  assert.equal(proj.motionPersonality, "cinema-podcast");
  assert.equal(proj.reading_bar, true);
  assert.equal(proj.slides.filter((s) => s.template === "podcast_reel").length, 4);
  const podcastTemplates = new Set(["podcast_video", "podcast_topic", "podcast_reel", "podcast_question", "audiogram", "podcast_end"]);
  assert.equal(proj.slides.filter((s) => podcastTemplates.has(s.template)).length, 23);
  assert.ok(proj.slides[0].duration <= 18, "Opening hook slide should connect within the first 15-18s");
  assert.ok(!/^01\s*[·.]/.test(String(proj.slides[2].points?.[0] || "")), "Slide 3 points must not duplicate 01. prefix");
  assert.deepEqual(proj.warnings, []);
  const steps = proj.steps();
  assert.equal(steps.length, 23);
  assert.ok(steps.every((st) => st.text.length > 20));
});

test("portable .khordegir.json export bundle roundtrips YAML and base64 image assets safely", () => {
  const tplYaml = generateBaseProjectTemplate({ lang: "en", title: "Bundle Roundtrip Test" });
  const fakePng = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0x00, 0x01]);
  const bundle = buildProjectExportBundle({
    name: "bundle-demo",
    yamlText: tplYaml,
    data: { title: "Bundle Roundtrip Test", theme: "english-convey" },
    images: [{ filename: "cover.png", buffer: fakePng }],
  });

  assert.equal(bundle.format, BUNDLE_FORMAT_ID);
  assert.equal(bundle.assets.length, 1);

  const reimported = validateAndNormalizeProjectImport(
    { filename: "bundle-demo.khordegir.json", content: JSON.stringify(bundle) },
    { registry, availableThemes: themes }
  );
  assert.equal(reimported.ok, true, reimported.error || "");
  assert.equal(reimported.format, "bundle");
  assert.equal(reimported.suggestedName, "bundle-demo");
  assert.equal(reimported.sanitizedAssets.length, 1);
  assert.equal(reimported.sanitizedAssets[0].filename, "cover.png");
  assert.deepEqual(reimported.sanitizedAssets[0].buffer, fakePng);
});

test("parsePreparedScriptMarkdown converts YouTube [SLIDE n] cue scripts with teleprompter say text", () => {
  const sampleMd = [
    "# Why Saying No Works",
    "",
    "## Part 1: Hook",
    "[SLIDE 1: kinetic_text | Four friends at a cafe table]",
    "Picture four friends at a table. One quietly says no. [PAUSE] The room freezes.",
    "",
    "## Part 2: Evidence",
    "[SLIDE 2: Expect vs Report]",
    "Decliners expect anger, while inviters report understanding.",
    "",
    "[SLIDE 3: quote_card | A boundary tells people what you won't do]",
    "That distinction changes every conversation.",
  ].join("\n");

  assert.equal(detectImportFormat({ filename: "script-final.md", content: sampleMd }), "markdown");
  const parsed = parsePreparedScriptMarkdown(sampleMd);
  assert.equal(parsed.title, "Why Saying No Works");
  assert.equal(parsed.theme, "english-convey");
  assert.equal(parsed.slides.length, 3);
  assert.equal(parsed.slides[0].template, "kinetic_text");
  assert.equal(parsed.slides[0].act, 1);
  assert.match(parsed.slides[0].say, /\(pause\)/);
  assert.equal(parsed.slides[1].template, "split_compare");
  assert.equal(parsed.slides[1].act, 2);
  assert.equal(parsed.slides[2].template, "quote_card");
});

test("security validation blocks path traversal, disallowed extensions, and malformed payloads", () => {
  assert.equal(sanitizeBundleAssetName("../secret.png"), null);
  assert.equal(sanitizeBundleAssetName("nested/dir/photo.png"), null);
  assert.equal(sanitizeBundleAssetName("shell.sh"), null);
  assert.equal(sanitizeBundleAssetName("payload.js"), null);
  assert.equal(sanitizeBundleAssetName("img/valid-photo.webp"), "valid-photo.webp");

  const badAssetImport = validateAndNormalizeProjectImport(
    {
      filename: "video.yaml",
      content: generateBaseProjectTemplate({ lang: "en" }),
      assets: [{ filename: "../../etc/passwd.png", data: Buffer.from("abc").toString("base64") }],
    },
    { registry, availableThemes: themes }
  );
  assert.equal(badAssetImport.ok, false);
  assert.equal(badAssetImport.status, 400);

  const badExtImport = validateAndNormalizeProjectImport(
    {
      filename: "video.yaml",
      content: generateBaseProjectTemplate({ lang: "en" }),
      assets: [{ filename: "script.html", data: Buffer.from("<b>x</b>").toString("base64") }],
    },
    { registry, availableThemes: themes }
  );
  assert.equal(badExtImport.ok, false);

  const missingSlides = validateAndNormalizeProjectImport(
    { filename: "video.yaml", content: "title: Empty\ntheme: english-convey\n" },
    { registry, availableThemes: themes }
  );
  assert.equal(missingSlides.ok, false);

  assert.equal(slugifyProjectName("../bad/path"), "bad-path");
  assert.equal(slugifyProjectName("..."), "imported-project");
});
