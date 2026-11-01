#!/usr/bin/env node
// Build the local review page for one round of an SVG draft. The owner opens the
// resulting HTML from file:// (no server, no publishing) and sees the rendered PNG,
// the zoomable SVG and the previous version side by side, with one feedback box per
// element id. Copy/download the notes and paste them back to the agent.
//
// Usage: node scripts/draft-review.mjs draft-v02.svg [draft-v01.svg] > review.html
// Put `<name>.svg`, `<name>.png` (from `resvg <name>.svg <name>.png`) and the previous
// round's files in a drafts/ folder outside the build tree. Never overwrite a round.
import { readFileSync, existsSync } from "node:fs";
import { basename, dirname, join } from "node:path";

const [curPath, prevPath] = process.argv.slice(2);
if (!curPath) {
  console.error("usage: node draft-review.mjs draft-vNN.svg [draft-vNN-1.svg] > review.html");
  process.exit(2);
}

const read = (p) => readFileSync(p, "utf8");
const pngOf = (p) => {
  const candidate = p.replace(/\.svg$/i, ".png");
  return existsSync(candidate) ? "data:image/png;base64," + readFileSync(candidate).toString("base64") : null;
};

// A feedback box per discussable part: every id in the draft. The label is the id, and
// the draft's own text gives the reviewer context when it exists.
const elements = (svg) => {
  const seen = new Set();
  const out = [];
  for (const m of svg.matchAll(/<([a-zA-Z][\w:-]*)\b([^>]*?)\bid="([^"]+)"/g)) {
    const id = m[3];
    if (seen.has(id) || id === "bg" || id === "background") continue;
    seen.add(id);
    let text = "";
    const after = svg.slice(m.index);
    const end = after.indexOf("</" + m[1] + ">");
    if (m[1] === "text" && end !== -1) text = after.slice(0, end).replace(/<[^>]+>/g, "").trim();
    out.push({ id, tag: m[1], text });
  }
  return out;
};

const cur = read(curPath);
const prev = prevPath ? read(prevPath) : null;
const curPng = pngOf(curPath);
const prevPng = prevPath ? pngOf(prevPath) : null;
const parts = elements(cur);
const contentKey = "draft-review:" + basename(curPath);

const pane = (title, svg, png) => `
<section class="pane"><h2>${title}</h2>
${png ? `<div class="shot"><img src="${png}" alt="${title} rendered PNG"></div>` : ""}
<div class="zoom"><div class="inner" data-zoom>${svg}</div></div>
<input class="zr" type="range" min="50" max="400" value="100" aria-label="Zoom ${title}">
</section>`;

const cards = parts.map((e) => `
<div class="fb"><label for="fb-${e.id}"><code>${e.id}</code>${e.text ? ` — ${e.text}` : ""} <span class="tag">${e.tag}</span></label>
<textarea id="fb-${e.id}" data-id="${e.id}" placeholder="Feedback on #${e.id}"></textarea></div>`).join("");

process.stdout.write(`<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Draft review — ${basename(curPath)}</title><style>
:root{--bg:#f6f5f2;--fg:#1c1c1c;--muted:#6b6b6b;--line:#d9d6cf;--card:#fff}
@media (prefers-color-scheme:dark){:root{--bg:#161616;--fg:#eee;--muted:#9a9a9a;--line:#333;--card:#1f1f1f}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.45 system-ui,sans-serif}
main{max-width:1200px;margin:0 auto;padding:16px}h1{font-size:18px;margin:4px 0 12px}
.panes{display:grid;grid-template-columns:1fr 1fr;gap:16px}@media(max-width:760px){.panes{grid-template-columns:1fr}}
.pane{background:var(--card);border:1px solid var(--line);padding:12px}.pane h2{font-size:13px;margin:0 0 8px;color:var(--muted)}
.shot img{max-width:100%;display:block;border:1px solid var(--line)}
.zoom{overflow:auto;margin-top:8px;background:var(--bg);border:1px solid var(--line)}
.zoom svg{display:block;width:100%;height:auto;min-width:300px}
.zr{width:100%;margin-top:6px}
.fbs{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:10px;margin-top:16px}
.fb{background:var(--card);border:1px solid var(--line);padding:10px}
.fb label{font-size:12px;display:block;margin-bottom:4px}.tag{color:var(--muted)}
textarea{width:100%;min-height:56px;font:inherit;background:var(--bg);color:var(--fg);border:1px solid var(--line)}
.bar{display:flex;gap:8px;align-items:center;margin:12px 0}
button{font:inherit;padding:6px 12px;border:1px solid var(--line);background:var(--card);color:var(--fg);cursor:pointer}
.meta{color:var(--muted);font-size:12px}
</style></head><body><main>
<h1>Draft review — ${basename(curPath)}${prev ? " vs " + basename(prevPath) : ""}</h1>
<div class="panes">
${pane("Current", cur, curPng)}
${prev ? pane("Previous", prev, prevPng) : ""}
</div>
<div class="bar"><button id="copy">Copy feedback</button><button id="dl">Download feedback.md</button><span id="msg" class="meta"></span></div>
<div class="fbs">${cards || '<p class="meta">This draft has no element ids; add one id per discussable part.</p>'}</div>
</main><script>
const KEY="${contentKey}";
const store={get:k=>{try{return localStorage.getItem(KEY+k)||""}catch{return""}},set:(k,v)=>{try{localStorage.setItem(KEY+k,v)}catch{}}};
document.querySelectorAll("textarea[data-id]").forEach(t=>{t.value=store.get(t.dataset.id);t.oninput=()=>store.set(t.dataset.id,t.value)});
document.querySelectorAll(".pane").forEach(p=>{const z=p.querySelector(".zr"),i=p.querySelector(".inner"),svg=p.querySelector(".inner svg");
if(!z||!svg)return;z.oninput=()=>{svg.style.width=z.value+"%"}});
function feedback(){const rows=[...document.querySelectorAll("textarea[data-id]")].filter(t=>t.value.trim()).map(t=>"- **"+"#"+t.dataset.id+"**: "+t.value.trim());
return "# Draft feedback — ${basename(curPath)}\\n\\n"+(rows.join("\\n")||"- Approved as is.")+"\\n"}
copy.onclick=async()=>{try{await navigator.clipboard.writeText(feedback());msg.textContent="Copied. Paste it back to the agent."}catch{msg.textContent="Copy blocked; use Download."}};
dl.onclick=()=>{const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([feedback()],{type:"text/markdown"}));a.download="feedback.md";a.click()};
</script></body></html>
`);
