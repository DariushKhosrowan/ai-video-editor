// node render_frames.mjs <export dir> <frame,frame,…> — bundles <dir>/edit.tsx against the mock and writes
// <dir>/mock-frames/f<N>.html (static markup at that frame) for a browser to screenshot.
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const [dir0, framesArg] = process.argv.slice(2);
const dir = path.resolve(dir0);
const here = path.dirname(new URL(import.meta.url).pathname);
const nm = path.resolve(process.env.RAEA_MOCK_NODE_MODULES || path.join(here, "node_modules"));
const req = createRequire(path.join(nm, "_"));
const { build } = req("esbuild");
const out = path.join(dir, "mock-frames"); fs.mkdirSync(out, { recursive: true });
const entry = path.join(out, "entry.jsx");
fs.writeFileSync(entry, `import KhordegirDeck from ${JSON.stringify(path.resolve(dir, "edit.tsx"))};\nexport { KhordegirDeck };\nexport { renderAt, getRoot } from "raea";\nexport { renderToStaticMarkup } from "react-dom/server";\n`);
await build({ entryPoints: [entry], bundle: true, platform: "node", format: "cjs", outfile: path.join(out, "bundle.cjs"), jsx: "automatic",
  alias: { raea: path.join(here, "raea.jsx") }, nodePaths: [nm], logLevel: "error" });
const m = createRequire(path.join(out, "_"))(path.join(out, "bundle.cjs"));
for (const f of framesArg.split(",").map(Number)) {
  // React escapes <style> text in static markup; RAEA reads it raw — unescape so the browser sees the same CSS
  const html = m.renderToStaticMarkup(m.renderAt(m.KhordegirDeck, f)).replace(/<style>([\s\S]*?)<\/style>/g, (_, c) => `<style>${c.replace(/&quot;/g, '"').replace(/&#x27;/g, "'")}</style>`);
  fs.writeFileSync(path.join(out, `f${f}.html`), `<!doctype html><html><head><meta charset="utf-8"><base href="../"><style>body{margin:0;width:1920px;height:1080px;overflow:hidden;position:relative;background:#000}</style></head><body>${html}</body></html>`);
  console.log(path.join(out, `f${f}.html`));
}
