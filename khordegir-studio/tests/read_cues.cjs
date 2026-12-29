const fs=require('fs');const s=fs.readFileSync(require('path').join(__dirname,'..','khordegir','live_ui','studio.js'),'utf8');
const esc=(t)=>String(t).replace(/[&<>"]/g,(c)=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const a=s.indexOf('  const CUE = '), b=s.indexOf('  const fmtSay');const b2=s.indexOf('\n',b);
const c=s.indexOf('  function readChunks'); const d=s.indexOf('  const failedVoices');
eval(s.slice(a,b2)+s.slice(c,d)+';globalThis.R=readChunks;globalThis.F=fmtSay;');
const r=R("He woke early. [pause 1s] Later that day [breath] he read. [pause 500ms] End (pause) now [Pause 2 s]");
console.log(JSON.stringify({chunks:r.filter(x=>x.text.trim()).map(x=>[x.text.trim(),x.gap]),html:F('a [pause 2s] b')}));
