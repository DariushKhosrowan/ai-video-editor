import test from "node:test";
import assert from "node:assert/strict";
import { parseJpegDimensions, buildPdfFromJpegBuffers } from "./pdfExporter.js";

function createMinimalFakeJpeg(width = 1920, height = 1080) {
  // Minimal valid JPEG SOI + SOF0 header + EOI so parseJpegDimensions can read width/height
  const buf = Buffer.alloc(24);
  buf[0] = 0xff;
  buf[1] = 0xd8; // SOI
  buf[2] = 0xff;
  buf[3] = 0xc0; // SOF0
  buf.writeUInt16BE(17, 4); // length
  buf[6] = 8; // 8-bit precision
  buf.writeUInt16BE(height, 7);
  buf.writeUInt16BE(width, 9);
  buf[11] = 3; // 3 components (YCbCr)
  buf[22] = 0xff;
  buf[23] = 0xd9; // EOI
  return buf;
}

test("parseJpegDimensions extracts width and height from JPEG SOF0 marker", () => {
  const jpeg = createMinimalFakeJpeg(1280, 720);
  const dims = parseJpegDimensions(jpeg);
  assert.deepEqual(dims, { width: 1280, height: 720 });
});

test("buildPdfFromJpegBuffers builds a valid multi-page PDF 1.4 buffer with embedded DCTDecode images", () => {
  const frame1 = createMinimalFakeJpeg(1920, 1080);
  const frame2 = createMinimalFakeJpeg(1920, 1080);
  const frame3 = createMinimalFakeJpeg(1920, 1080);

  const pdfBuf = buildPdfFromJpegBuffers([frame1, frame2, frame3], {
    title: "Khordegir Minimal Podcast Deck",
  });

  assert.ok(Buffer.isBuffer(pdfBuf));
  const pdfLatin1 = pdfBuf.toString("latin1");

  assert.ok(pdfLatin1.startsWith("%PDF-1.4\n"), "Should start with PDF 1.4 header");
  assert.ok(pdfLatin1.includes("/Type /Catalog"), "Should include PDF Catalog");
  assert.ok(pdfLatin1.includes("/Type /Pages") && pdfLatin1.includes("/Count 3"), "Should include 3 pages in Pages tree");
  assert.ok(pdfLatin1.includes("/Filter /DCTDecode"), "Should embed JPEG frames with DCTDecode");
  assert.ok(pdfLatin1.includes("/Width 1920 /Height 1080"), "Should record 1920x1080 image dimensions");
  assert.ok(pdfLatin1.includes("xref\n"), "Should include xref table");
  assert.ok(pdfLatin1.trimEnd().endsWith("%%EOF"), "Should end with %%EOF");
});

test("buildPdfFromJpegBuffers throws when no valid JPEG frames are provided", () => {
  assert.throws(() => buildPdfFromJpegBuffers([]), /At least one slide image buffer is required/);
});
