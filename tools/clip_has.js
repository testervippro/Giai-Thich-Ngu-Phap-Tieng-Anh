// Cụm nào trên trang Collocations & Idioms (phrasal-verbs-collocations-in-use.html) bấm 🎬 sẽ ra clip thật
// (cùng cách tra của docs/assets/clip-player.js: nguyên cụm → dạng khác → cụm nhỏ trong câu → phần lõi).
// Ghi docs/tools/colloc/clip-has.js — chạy lại sau mỗi lần `phrase_clips.py index`.
//   node tools/clip_has.js
const fs = require('fs'), vm = require('vm'), path = require('path');
const R = path.resolve(__dirname, '..'), D = p => path.join(R, p);
const stub = { addEventListener() {}, getElementById() { return null; }, createElement() { return { style: {} }; }, head: { appendChild() {} }, body: { appendChild() {} } };
const ctx = { window: {}, document: stub, navigator: {}, location: { href: "" }, setTimeout: () => 0, console, unescape, encodeURIComponent };
ctx.self = ctx.window; vm.createContext(ctx);
vm.runInContext(fs.readFileSync(D('docs/assets/clip-player.js'), 'utf8'), ctx);
vm.runInContext(fs.readFileSync(D('docs/tools/colloc/index.js'), 'utf8'), ctx);
vm.runInContext(fs.readFileSync(D('docs/tools/pv-ciu-data.js'), 'utf8'), ctx);
const CP = ctx.window.ClipPlayer, C = ctx.window.COLLOC, PV = ctx.window.PVCIU;
const sh = []; for (let i = 0; i < 64; i++) sh.push(JSON.parse(fs.readFileSync(D(`docs/assets/clips/${String(i).padStart(2, '0')}.json`), 'utf8')));
const shard = q => { const b = Buffer.from(q, 'utf8'); let h = 0x811c9dc5; for (const c of b) { h ^= c; h = Math.imul(h, 0x01000193) >>> 0; } return h % 64; };
const hit = q => q && (sh[shard(q)][q] || []).length > 0;
const has = raw => [[CP.norm(raw)], CP.variants(raw), CP.parts(raw), CP.cores(raw)].some(t => t.some(hit));
const all = new Set();
C.c45.forEach(r => all.add(CP.clean(r[0])));
PV.forEach(d => { all.add(CP.clean(d.pv)); d.c.forEach(c => all.add(CP.clean(c[0]))); });
const yes = [...all].filter(has).sort();
fs.writeFileSync(D('docs/tools/colloc/clip-has.js'), '// cụm có clip (tools/clip_has.js)\nwindow.CLIPHAS=new Set(' + JSON.stringify(yes) + ');\n');
console.log(`${yes.length}/${all.size} cụm có clip`);
