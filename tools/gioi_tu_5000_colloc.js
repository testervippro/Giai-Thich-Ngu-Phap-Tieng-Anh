#!/usr/bin/env node
// Top 5 collocations cho mỗi từ Oxford 3000/5000, trích từ Oxford Collocations Dictionary
// (docs/tools/colloc/ox-*.js) → tools/data/gioi_tu_5000_colloc.json
// Oxford không có tần suất: xoay vòng các loại collocation quan trọng theo từ loại; trong mỗi
// nhóm chọn từ đi kèm thông dụng nhất (cấp CEFR thấp nhất trong Oxford 3000/5000); ưu tiên nhóm có ví dụ.
const fs = require('fs'), path = require('path');
const ROOT = path.dirname(__dirname);
global.window = global;
const D = path.join(ROOT, 'docs/tools/colloc/');
for (const f of fs.readdirSync(D)) if (/^(index|ox-)/.test(f)) eval(fs.readFileSync(D + f, 'utf8'));

const ox = JSON.parse(fs.readFileSync(path.join(ROOT, 'tools/data/oxford_3000_5000.json'), 'utf8'));
const LV = { A1: 1, A2: 2, B1: 3, B2: 4, C1: 5 };
const rank = {};
for (const o of ox) for (const w of o.w.split(/,\s*/)) {
  const k = w.replace(/\d+$/, '').trim().toLowerCase();
  rank[k] = Math.min(rank[k] || 9, LV[o.lv] || 9);
}
const rk = s => {
  const ws = s.toLowerCase().replace(/\(.*?\)/g, '').split(/\s+/).filter(Boolean);
  if (!ws.length) return 9;
  return Math.max(...ws.map(w => ['sb', 'sth', 'your', 'the', 'a', 'an', 'of', 'to', 'in', 'on', 'be'].includes(w) ? 1 : (rank[w] || 8)));
};
const byWord = {};
for (const r of COLLOC.ox) (byWord[r[0].toLowerCase()] = byWord[r[0].toLowerCase()] || []).push(r);

const verb3 = v => /(s|sh|ch|x|z|o)$/.test(v) ? v + 'es' : /[^aeiou]y$/.test(v) ? v.slice(0, -1) + 'ies' : v + 's';
const clean = s => s.replace(/\s*\(([^()]*)\)/g, (m, g) => /^(for|of|to|on|in|about|with|at|from|up|down|out|into|over|off|by)$/.test(g.trim()) ? ' ' + g.trim() : '').replace(/\s+/g, ' ').trim();

function kind(sec) {
  if (sec === 'ADJ.') return 'adj';
  if (sec === 'ADV.') return 'adv';
  if (sec === 'VERBS') return 'verbs';
  if (sec === 'QUANT.') return 'quant';
  if (sec === 'PHRASES') return 'phr';
  if (/^VERB \+ /.test(sec)) return 'vn';
  if (/ \+ NOUN$/.test(sec)) return 'nn';
  if (/ \+ VERB$/.test(sec)) return 'nv';
  return null;
}

// Dựng cụm từ từ (loại, từ đi kèm, headword)
function build(k, c, head, art, exs, pos) {
  const ex = exs.find(e => e.toLowerCase().includes(c.toLowerCase().split(' ')[0])) || exs[0] || '';
  switch (k) {
    case 'adj': return [`${c} ${head}`, ex];
    case 'vn': {
      if (/verb/.test(pos) && !/noun/.test(pos)) return [`${/\bto$|^(can|cannot|can't|could|couldn't|must|will|would|should|may|might|let|make|help|had better|would rather)$/.test(c) ? c : c + ' to'} ${head}`, ex];
      if (/\b(sb|sth|your|the|a|an)$/.test(c) || / sth /.test(c)) return [`${c} ${head}`, ex];
      // lấy mạo từ thật từ ví dụ nếu có (look like rain / make a decision)
      const reEsc = t => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      const v = reEsc(c.split(' ')[0].replace(/e$/, '').toLowerCase());
      let det = art;
      for (const x of exs) {
        const m = x.toLowerCase().match(new RegExp('\\b' + v + '\\w*(?: \\w+)?? ((?:a|an|the|your|his|her|their|its|our|my|some|this|any|no)\\s+)?(?:\\w+\\s+)??' + reEsc(head.toLowerCase().slice(0, -1))));
        if (m) { det = m[1] ? m[1].trim() : ''; if (det && !['a', 'an'].includes(det) && !['your', 'the'].includes(det)) det = art; break; }
      }
      return [`${c} ${det ? det + ' ' : ''}${head}`, ex];
    }
    case 'nn': return [`${head} ${c}`, ex];
    case 'nv': { const [v0, ...rest] = c.split(' '); return [`${head} ${[verb3(v0), ...rest].join(' ')}`, ex]; }
    case 'verbs': return [`${c} ${head}`, ex];
    case 'quant': return [`${/^[aeiou]/i.test(c) ? 'an' : 'a'} ${c} of ${head}`, ex];
    case 'adv': {
      // đoán vị trí trạng từ từ ví dụ
      const e = ex.toLowerCase(), i = e.indexOf(c.toLowerCase()), j = e.search(new RegExp('\\b' + head.slice(0, Math.max(3, head.length - 2)).toLowerCase()));
      const before = i >= 0 && j >= 0 ? i < j : !/verb/.test(pos);
      return [before ? `${c} ${head}` : `${head} ${c}`, ex];
    }
    case 'phr': return [c, ex];
  }
}

const ORDER = {
  noun: ['vn', 'adj', 'nn', 'phr', 'nv', 'quant'],
  verb: ['adv', 'vn', 'phr'],
  adj: ['adv', 'verbs', 'phr'],
  adv: ['adv', 'phr'],
};
const posKey = p => /noun/.test(p) ? 'noun' : /verb/.test(p) ? 'verb' : /adj/.test(p) ? 'adj' : 'adv';

const out = [];
ox.forEach((o, i) => {
  const cands = {}; // kind -> [{phrase, ex, score}]
  const seen = new Set();
  let order = [];
  for (const w of o.w.split(/,\s*/)) for (const r of (byWord[w.replace(/\d+$/, '').trim().toLowerCase()] || [])) {
    const e = OXC[r[3]] && OXC[r[3]][r[4]];
    if (!e) continue;
    let pos = r[1].split('/')[0];
    const art = /noun/.test(r[1]) ? (r[7] || '') : '';
    const head = r[0];
    let gi = 0;
    for (const s of e) {
      if (s[0] === 'p') pos = s[1];
      if (s[0] !== 'c') continue;
      const k = kind(s[1]);
      if (!k) continue;
      const pk = posKey(pos);
      for (const o2 of ORDER[pk]) if (!order.includes(o2)) order.push(o2);
      for (const [grp, exs] of s[2]) {
        gi++;
        const alts = grp.split(/\s*,\s*/).map(clean).filter(x => x && !/etc\.?$|^\d|%|…|\.\.\./.test(x));
        if (!alts.length) continue;
        if (k === 'verbs' && alts.length > 1) { const nb = alts.filter(x => x !== 'be'); if (nb.length) alts.splice(0, alts.length, ...nb); }
        if (k === 'verbs' && alts.length === 1 && alts[0] === 'be') continue;
        const best = k === 'phr' ? alts[0] : alts.slice().sort((a, b) => rk(a) - rk(b) || a.split(' ').length - b.split(' ').length)[0];
        let [ph, ex] = build(k, best, head, art, exs || [], pos);
        const key = ph.toLowerCase();
        ph = ph.replace(/\b(SB|STH)\b/g, m => m.toLowerCase());
        if (seen.has(key)) continue;
        seen.add(key);
        const score = (k === 'phr' ? 3 : rk(best)) - ((exs && exs.length) ? 1.5 : 0) - (alts.length >= 2 ? 1 : 0) + gi * 0.05;
        (cands[k] = cands[k] || []).push({ ph, ex, score, alt: alts.length > 1 ? alts.filter(x => x !== best).slice(0, 4).join(', ') : '' });
      }
    }
  }
  for (const k in cands) cands[k].sort((a, b) => a.score - b.score);
  const pick = [];
  for (let round = 0; pick.length < 5 && round < 10; round++)
    for (const k of order) {
      if (pick.length >= 5) break;
      const c = cands[k] && cands[k][round];
      if (c) pick.push([c.ph, c.ex, c.alt]);
    }
  if (pick.length) out.push({ i, co: pick });
});
fs.writeFileSync(path.join(ROOT, 'tools/data/gioi_tu_5000_colloc.json'), JSON.stringify(out));
console.log(out.length + ' / ' + ox.length + ' từ có collocations');
