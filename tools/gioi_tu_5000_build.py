#!/usr/bin/env python3
"""Build docs/tools/gioi-tu-5000-data.js — giới từ đi kèm + to V / V-ing cho Oxford 3000/5000.

Nguồn:
  tools/data/oxford_3000_5000.json      danh sách từ + cấp độ CEFR
  tools/data/gioi_tu_5000_ocd.json      mục PREP. trích từ Oxford Collocations (docs/tools/colloc/ox-*.js)
  tools/data/gioi_tu_5000_colloc.json   top 5 collocations (node tools/gioi_tu_5000_colloc.js)
  tools/data/gioi_tu_5000_ai.jsonl      mẫu giới từ / dạng động từ / nghĩa VN (biên soạn bằng AI, cần soát)
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "tools", "data")
OUT = os.path.join(ROOT, "docs", "tools", "gioi-tu-5000-data.js")

ox = json.load(open(os.path.join(DATA, "oxford_3000_5000.json"), encoding="utf-8"))
ocd = {b["i"]: b["ocd"] for b in json.load(open(os.path.join(DATA, "gioi_tu_5000_ocd.json"), encoding="utf-8"))}
co = {b["i"]: b["co"] for b in json.load(open(os.path.join(DATA, "gioi_tu_5000_colloc.json"), encoding="utf-8"))}
ai = {}
for line in open(os.path.join(DATA, "gioi_tu_5000_ai.jsonl"), encoding="utf-8"):
    if line.strip():
        r = json.loads(line)
        ai[r["i"]] = r

rows = []
for i, o in enumerate(ox):
    a = ai.get(i, {})
    # Ví dụ Oxford Collocations: gộp theo mẫu, bỏ trùng
    oc, seen = [], set()
    for p in ocd.get(i, []):
        pat = re.sub(r"\s+", " ", p["p"]).strip()
        key = (pat, p["ex"])
        if not pat or key in seen:
            continue
        seen.add(key)
        oc.append([pat, p["ex"]])
    if not (a.get("pr") or a.get("vf") or oc or co.get(i)):
        continue
    r = {"w": o["w"], "pos": o["pos"], "lv": o["lv"]}
    for k in ("pr", "vf", "d", "ex"):
        if a.get(k):
            r[k] = a[k]
    if oc:
        r["oc"] = oc
    if co.get(i):
        r["co"] = co[i]
    rows.append(r)

with open(OUT, "w", encoding="utf-8") as f:
    f.write("window.GT5000=")
    json.dump(rows, f, ensure_ascii=False, separators=(",", ":"))
    f.write(";\n")
print(f"{len(rows)} / {len(ox)} từ có dữ liệu → {os.path.relpath(OUT, ROOT)}")
