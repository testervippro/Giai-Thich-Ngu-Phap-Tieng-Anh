#!/usr/bin/env python3
"""Gắn nghĩa tiếng Việt (tools/data/word_families_5000_vi.tsv: n<TAB>nghĩa) vào dữ liệu nhúng
trong docs/tools/word-families-5000.html (trường "vi"). Chạy lại được nhiều lần."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(ROOT, "docs", "tools", "word-families-5000.html")
TSV = os.path.join(ROOT, "tools", "data", "word_families_5000_vi.tsv")
vi = {}
for line in open(TSV, encoding="utf-8"):
    if "\t" in line:
        n, m = line.rstrip("\n").split("\t", 1)
        vi[int(n)] = m.strip()
s = open(HTML, encoding="utf-8").read()
A = '<script id="data" type="application/json">'
pre, rest = s.split(A, 1)
data, post = rest.split("</script>", 1)
rows = json.loads(data)
out = []
for r in rows:
    r.pop("vi", None)
    nr = {"n": r["n"], "w": r["w"]}
    if r["n"] in vi:
        nr["vi"] = vi[r["n"]]
    nr.update({k: v for k, v in r.items() if k not in ("n", "w")})
    out.append(nr)
open(HTML, "w", encoding="utf-8").write(pre + A + json.dumps(out, ensure_ascii=False).replace("</", "<\\/") + "</script>" + post)
print(f"{sum(1 for r in out if 'vi' in r)} / {len(out)} từ có nghĩa")
