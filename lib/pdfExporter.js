/**
 * Khordegir Studio — Zero-Dependency Multi-Page Slide Deck PDF Exporter
 * Converts rendered JPEG slide frames into a standards-compliant PDF 1.4 document
 * with exact byte-offset xref tables and native /DCTDecode image XObjects.
 */

/**
 * Extracts actual pixel width and height from a JPEG buffer's SOF0/SOF1/SOF2 marker.
 * Falls back to defaultWidth / defaultHeight if not found.
 */
export function parseJpegDimensions(buf, defaultWidth = 1280, defaultHeight = 720) {
  if (!Buffer.isBuffer(buf) || buf.length < 24 || buf[0] !== 0xff || buf[1] !== 0xd8) {
    return { width: defaultWidth, height: defaultHeight };
  }
  let offset = 2;
  while (offset + 9 < buf.length) {
    if (buf[offset] !== 0xff) {
      offset += 1;
      continue;
    }
    const marker = buf[offset + 1];
    if (marker === 0xff) {
      offset += 1;
      continue;
    }
    // Standalone markers without length
    if (marker === 0xd8 || marker === 0xd9 || (marker >= 0xd0 && marker <= 0xd7) || marker === 0x01) {
      offset += 2;
      continue;
    }
    const segLen = buf.readUInt16BE(offset + 2);
    if (segLen < 2 || offset + 2 + segLen > buf.length) break;
    // SOF0 (0xC0), SOF1 (0xC1), SOF2 (0xC2)
    if (marker === 0xc0 || marker === 0xc1 || marker === 0xc2) {
      const height = buf.readUInt16BE(offset + 5);
      const width = buf.readUInt16BE(offset + 7);
      if (width > 0 && height > 0) {
        return { width, height };
      }
    }
    offset += 2 + segLen;
  }
  return { width: defaultWidth, height: defaultHeight };
}

/**
 * Escapes a string for a PDF literal string (...)
 */
function escapePdfString(str) {
  return String(str || "")
    .replace(/\\/g, "\\\\")
    .replace(/\(/g, "\\(")
    .replace(/\)/g, "\\)")
    .replace(/[\r\n]+/g, " ");
}

/**
 * Builds a complete multi-page PDF 1.4 Buffer from an array of JPEG Buffers.
 * @param {Buffer[]} jpegBuffers - Array of JPEG image buffers (one per slide page)
 * @param {object} [opts]
 * @param {number} [opts.widthPx=1280]
 * @param {number} [opts.heightPx=720]
 * @param {string} [opts.title="Khordegir Studio Slides"]
 * @returns {Buffer} Complete PDF 1.4 file buffer
 */
export function buildPdfFromJpegBuffers(jpegBuffers, opts = {}) {
  if (!Array.isArray(jpegBuffers) || jpegBuffers.length === 0) {
    throw new Error("At least one slide image buffer is required to build a PDF");
  }

  const defaultW = Math.max(100, Number(opts.widthPx) || 1280);
  const defaultH = Math.max(100, Number(opts.heightPx) || 720);
  const title = escapePdfString(opts.title || "Khordegir Studio Podcast Slides");

  const chunks = [];
  let byteOffset = 0;
  const pushAscii = (str) => {
    const b = Buffer.from(str, "binary");
    chunks.push(b);
    byteOffset += b.length;
  };
  const pushBuf = (b) => {
    chunks.push(b);
    byteOffset += b.length;
  };

  // PDF 1.4 Header + binary comment marker
  pushAscii("%PDF-1.4\n%\xE2\xE3\xCF\xD3\n");

  const numPages = jpegBuffers.length;
  // Object IDs:
  // 1: Catalog
  // 2: Pages
  // For page i (0..numPages-1):
  //   pageObjId    = 3 + i * 3
  //   contentObjId = 4 + i * 3
  //   imgObjId     = 5 + i * 3
  // infoObjId = 3 + numPages * 3
  const infoObjId = 3 + numPages * 3;
  const totalObjects = infoObjId;
  const offsets = new Array(totalObjects + 1).fill(0);

  // 1 0 obj: Catalog
  offsets[1] = byteOffset;
  pushAscii("1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n");

  // 2 0 obj: Pages root
  const kidsRefs = [];
  for (let i = 0; i < numPages; i += 1) {
    kidsRefs.push(`${3 + i * 3} 0 R`);
  }
  offsets[2] = byteOffset;
  pushAscii(`2 0 obj\n<< /Type /Pages /Kids [ ${kidsRefs.join(" ")} ] /Count ${numPages} >>\nendobj\n`);

  // Each slide page
  for (let i = 0; i < numPages; i += 1) {
    const rawBuf = Buffer.isBuffer(jpegBuffers[i]) ? jpegBuffers[i] : Buffer.from(jpegBuffers[i]);
    const dims = parseJpegDimensions(rawBuf, defaultW, defaultH);
    const widthPt = Math.round(dims.width * 0.75);
    const heightPt = Math.round(dims.height * 0.75);

    const pageObjId = 3 + i * 3;
    const contentObjId = 4 + i * 3;
    const imgObjId = 5 + i * 3;
    const imName = `/Im${i + 1}`;

    // Page object
    offsets[pageObjId] = byteOffset;
    pushAscii(
      `${pageObjId} 0 obj\n` +
      `<< /Type /Page /Parent 2 0 R /MediaBox [ 0 0 ${widthPt} ${heightPt} ] ` +
      `/Resources << /ProcSet [ /PDF /ImageC ] /XObject << ${imName} ${imgObjId} 0 R >> >> ` +
      `/Contents ${contentObjId} 0 R >>\n` +
      `endobj\n`
    );

    // Content stream drawing full-bleed image across the page
    const contentStream = `q\n${widthPt} 0 0 ${heightPt} 0 0 cm\n${imName} Do\nQ\n`;
    const contentBuf = Buffer.from(contentStream, "binary");
    offsets[contentObjId] = byteOffset;
    pushAscii(`${contentObjId} 0 obj\n<< /Length ${contentBuf.length} >>\nstream\n`);
    pushBuf(contentBuf);
    pushAscii("\nendstream\nendobj\n");

    // Image XObject with raw JPEG stream (/DCTDecode)
    offsets[imgObjId] = byteOffset;
    pushAscii(
      `${imgObjId} 0 obj\n` +
      `<< /Type /XObject /Subtype /Image /Width ${dims.width} /Height ${dims.height} ` +
      `/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${rawBuf.length} >>\n` +
      `stream\n`
    );
    pushBuf(rawBuf);
    pushAscii("\nendstream\nendobj\n");
  }

  // Info dictionary object
  offsets[infoObjId] = byteOffset;
  pushAscii(
    `${infoObjId} 0 obj\n` +
    `<< /Title (${title}) /Producer (Khordegir Studio PDF Engine) >>\n` +
    `endobj\n`
  );

  // Cross-reference table
  const xrefStart = byteOffset;
  pushAscii(`xref\n0 ${totalObjects + 1}\n`);
  pushAscii("0000000000 65535 f \n");
  for (let objId = 1; objId <= totalObjects; objId += 1) {
    const offStr = String(offsets[objId]).padStart(10, "0");
    pushAscii(`${offStr} 00000 n \n`);
  }

  // Trailer
  pushAscii(
    `trailer\n` +
    `<< /Size ${totalObjects + 1} /Root 1 0 R /Info ${infoObjId} 0 R >>\n` +
    `startxref\n` +
    `${xrefStart}\n` +
    `%%EOF\n`
  );

  return Buffer.concat(chunks);
}
