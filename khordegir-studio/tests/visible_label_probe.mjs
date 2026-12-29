import fs from "fs";
const src = fs.readFileSync(process.argv[2], "utf8");
const a = src.indexOf("  /* Internal production labels"), b = src.indexOf("  S.scrubInternalLabels = ");
const c = src.indexOf("\n  };\n", b) + 5;
const S = {}; new Function("S", src.slice(a, c))(S);
const cases = JSON.parse(process.argv[3]);
console.log(JSON.stringify(cases.map((t) => S.visibleLabel(t))));
const sl = S.scrubInternalLabels({ eyebrow: "00:00 HOOK · YOUR EVERYDAY MOMENT", kicker: "HOOK", chapter_title: "THE HOOK", _chapters: [{ title: "THE HOOK", short: "The hook" }, { title: "FORCE 1 · FEAR IN YOUR HEAD" }] });
console.log(JSON.stringify(sl));
