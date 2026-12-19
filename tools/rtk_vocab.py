#!/usr/bin/env python3
"""Từ vựng khó trong câu chuyện Heisig RTK (rtk-data.js): từ ngoài Oxford 3000 (A1–B1), kèm nghĩa tiếng Việt.

    .venv/bin/python tools/rtk_vocab.py     # -> docs/kanji-viewer/rtk-vocab.js

window.RTK_VOCAB = {w: [[từ gốc, nghĩa Việt, số câu chuyện, mức Oxford ("B2"/"C1"/""), [frame, ...]], ...],  # hay gặp trước
                    f: {frame: [chỉ số từ trong w, ...]}}                                                    # theo thứ tự xuất hiện
Nghĩa: tools/data/rtk_story_vocab_vi.tsv (soạn cho Heisig) > kanji_story_vocab_vi.tsv > en_vi_movie_words.tsv.
"""
import html
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import movie_phrases as MP  # noqa: E402

EASY = {"A1", "A2", "B1"}


def tsv(name):
    out = {}
    for line in (ROOT / "tools/data" / name).read_text(encoding="utf-8").splitlines():
        if not line.startswith("#") and "\t" in line:
            w, m = line.split("\t", 1)
            out.setdefault(w.strip(), m.strip())
    return out


def text(r):
    t = html.unescape(re.sub(r"<[^>]+>", " ", (r[5] or "") + " " + (r[6] or ""))).replace("’", "'")
    return re.sub(r"(\w)- (\w)", r"\1\2", t)          # gạch nối ngắt dòng của bản scan


def main():
    js = "global.window={};require(process.argv[1]);process.stdout.write(JSON.stringify(window.RTK))"
    R = [r for r in json.loads(subprocess.check_output(["node", "-e", js, str(ROOT / "docs/kanji-viewer/rtk-data.js")])) if r[1]]
    ox = {}
    for e in json.loads((ROOT / "tools/data/oxford_3000_5000.json").read_text()):
        for w in re.split(r",\s*", e["w"]):
            ox.setdefault(w.strip().lower(), e["lv"])
    mine, ks, mv = tsv("rtk_story_vocab_vi.tsv"), tsv("kanji_story_vocab_vi.tsv"), tsv("en_vi_movie_words.tsv")
    full_vi, _ = MP.load_vi()

    cap, low = Counter(), Counter()                      # tên riêng: chỉ gặp viết hoa giữa câu
    for r in R:
        for i, w in enumerate(re.findall(r"[A-Za-z]+", text(r))):
            (cap if w[0].isupper() and i > 0 else low)[w.lower()] += 1

    words, per_f, missing = {}, {}, Counter()
    for r in R:
        seq = []
        for w in re.findall(r"[A-Za-z]+", text(r)):
            w = w.lower()
            if len(w) < 3 or not low[w]:
                continue
            lem = MP.lemma(w, full_vi)
            if lem in seq or ox.get(lem) in EASY or ox.get(w) in EASY:
                continue
            mean = next((d[k] for d in (mine, ks, mv) for k in (lem, w) if k in d), None)
            if mean is None:
                missing[lem] += 1
                continue
            if mean.startswith("="):
                continue
            seq.append(lem)
            e = words.setdefault(lem, [lem, mean, 0, ox.get(lem, ""), []])
            e[2] += 1
            e[4].append(r[1])
        per_f[r[1]] = seq
    W = sorted(words.values(), key=lambda e: (-e[2], e[0]))
    ix = {e[0]: i for i, e in enumerate(W)}
    out = {"w": W, "f": {f: [ix[w] for w in seq] for f, seq in per_f.items() if seq}}
    dest = ROOT / "docs/kanji-viewer/rtk-vocab.js"
    dest.write_text("// tạo bởi tools/rtk_vocab.py — từ vựng khó (ngoài Oxford 3000) trong câu chuyện Heisig RTK\n"
                    "window.RTK_VOCAB=" + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(f"{dest.relative_to(ROOT)}: {len(W)} từ, {len(out['f'])} câu chuyện, {dest.stat().st_size // 1024} KB")
    if missing:
        print(f"chưa có nghĩa ({len(missing)}):", " ".join(w for w, _ in missing.most_common()))


if __name__ == "__main__":
    main()
