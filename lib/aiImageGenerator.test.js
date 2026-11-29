import { describe, it } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import yaml from "js-yaml";
import {
  DOCUMENTARY_THEMES,
  extractVisualConcepts,
  buildDocumentarySvgString,
  generateLocalAiImageBuffer,
  generateSlideAiImages,
  expandDeckWithAiImages,
} from "./aiImageGenerator.js";

describe("AI Image Generator & Local Picture Model", () => {
  it("extracts thematic concepts and multi-shot progressions from Persian and English teleprompter text", () => {
    const persianSlide = {
      title: "چرا نه گفتن در کافه سخت است؟",
      say: "به آخرین باری فکر کنید که در کافه با دوستی نشسته بودید و برای فنجان قهوه یا شام تعارف می‌کردید...",
    };
    const extractedFa = extractVisualConcepts(persianSlide, 4);
    assert.equal(extractedFa.concepts.length, 4);
    assert.equal(extractedFa.primaryTheme.id, "cafe_table");
    assert.ok(extractedFa.concepts[0].prompt.includes("documentary"));

    const englishSlide = {
      title: "The Asch Conformity Lab",
      say: "In 1955, Solomon Asch placed research participants in a room with five actors testing line card lengths...",
    };
    const extractedEn = extractVisualConcepts(englishSlide, 3);
    assert.equal(extractedEn.concepts.length, 3);
    assert.ok(["psychology_lab", "social_conformity", "archive_history"].includes(extractedEn.primaryTheme.id));
  });

  it("buildDocumentarySvgString produces valid 16:9 1920x1080 SVG with film grain and vignette", () => {
    const concept = {
      themeId: "podcast_studio",
      icon: "studio",
      palette: { bg1: "#0e1117", bg2: "#1e2430", accent: "#f59e0b", light: "#fbbf24", shadow: "#06080b" },
    };
    const svg = buildDocumentarySvgString(concept, 101);
    assert.ok(svg.includes('viewBox="0 0 1920 1080"'));
    assert.ok(svg.includes("vignetteGrad"));
    assert.ok(svg.includes("bokehBlur"));
    assert.ok(svg.includes("sceneSubjects"));
  });

  it("generateLocalAiImageBuffer generates authentic, non-empty JPEG image with SOI marker", () => {
    const concept = {
      themeId: "office_boundary",
      icon: "office",
      palette: { bg1: "#0b1320", bg2: "#1c2541", accent: "#5bc0be", light: "#6fffe9", shadow: "#070b12" },
    };
    const buf = generateLocalAiImageBuffer(concept, 77);
    assert.ok(Buffer.isBuffer(buf));
    assert.ok(buf.length > 5000, `Expected buffer > 5000 bytes, got ${buf.length}`);
    // Check JPEG SOI marker (0xFF, 0xD8)
    assert.equal(buf[0], 0xff);
    assert.equal(buf[1], 0xd8);
  });

  it("generateSlideAiImages saves images to img/ and attaches them to slide sequence in video.yaml", async () => {
    const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "khordegir-test-ai-proj-"));
    try {
      const initialDeck = {
        title: "Test Deck",
        slides: [
          {
            template: "podcast_video",
            title: "مرزبندی در محل کار",
            say: "وقتی همکار شما در اداره از شما درخواستی دارد که خارج از وظیفه است...",
          },
        ],
      };
      fs.writeFileSync(path.join(tmpDir, "video.yaml"), yaml.dump(initialDeck), "utf-8");

      const res = await generateSlideAiImages({
        projectDir: tmpDir,
        slideIndex: 0,
        count: 3,
        modelChoice: "local",
      });

      assert.equal(res.ok, true);
      assert.equal(res.generatedImages.length, 3);

      // Verify files created on disk
      const imgDir = path.join(tmpDir, "img");
      assert.ok(fs.existsSync(imgDir));
      for (const g of res.generatedImages) {
        const full = path.join(imgDir, g.filename);
        assert.ok(fs.existsSync(full));
        const stat = fs.statSync(full);
        assert.ok(stat.size > 5000);
      }

      // Verify video.yaml updated
      const updated = yaml.load(fs.readFileSync(path.join(tmpDir, "video.yaml"), "utf-8"));
      assert.ok(updated.slides[0].image);
      assert.ok(updated.slides[0].secondary_photo);
      assert.ok(updated.slides[0].photo3);
      assert.equal(updated.slides[0].broll_images.length, 3);
      assert.equal(updated.slides[0].hide_captions, true);
    } finally {
      try { fs.rmSync(tmpDir, { recursive: true, force: true }); } catch {}
    }
  });
});
