#!/usr/bin/env python3
"""Lộ trình 2 cho doc-bao.html: ÍT bài nhất mà đọc hết thì gặp đủ (nhiều nhất) 1000 từ tiếng Nhật thông dụng.

1. Danh sách bài = mọi bài Qiita + Hatena đã quét (tools/data/*_kanji.jsonl).
2. Tải chữ của bài (chậm 1,5 s/bài, dừng nếu bị chặn 403/429, bỏ bài noai/noindex) vào
   private/doc_bao_texts.jsonl — chỉ lưu trên máy, không push.
3. Dò 1000 từ đầu của docs/jp2000-full (xếp theo tần suất), khớp cả dạng chia động từ / tính từ -i.
4. Set cover (min_cover như playlist TOEIC) -> docs/kanji-viewer/doc-bao-1000.js (chỉ tiêu đề, link, danh sách từ).

    python3 tools/doc_bao_words1k.py            # tải tiếp + tính
    python3 tools/doc_bao_words1k.py --no-fetch # chỉ tính với chữ đã có
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import qiita_kanji_cover as Q  # noqa: E402
import doc_bao_vocab as V  # noqa: E402
from toeic_songs_optimize import min_cover  # noqa: E402

OUT = os.path.join(ROOT, "docs", "kanji-viewer", "doc-bao-1000.js")
HIRA = re.compile(r"^[ぁ-ゖー]+$")
# cách viết khác hay gặp (kana / okurigana / số Ả Rập) — cùng một từ
ALIAS = {"気付く": ["気づく"], "見付ける": ["見つける"], "隣り": ["隣"], "表わす": ["表す"], "取り敢えず": ["とりあえず"],
         "幾つ": ["いくつ"], "えーと": ["えっと", "ええと"], "んー": ["うーん", "んーと"], "自分達": ["自分たち"],
         "ておる": ["ております", "ておら", "ており"], "二十一世紀": ["21世紀"]}
NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}


def kanji_num(w):
    """三月 -> 3月, 十月 -> 10月, 三十分 -> 30分 (bài trên mạng hay viết số Ả Rập)."""
    m = re.match(r"^([一二三四五六七八九十]+)(月|人|分|日|時|年|歳|回|つ)$", w)
    if not m:
        return None
    d = m.group(1)
    if d == "十":
        n = 10
    elif "十" in d:
        a, b = d.split("十")
        n = (NUM[a] if a else 1) * 10 + (NUM[b] if b else 0)
    elif len(d) == 1:
        n = NUM[d]
    else:
        return None
    return "(?<![0-9０-９])" + str(n) + re.escape(m.group(2))


def common_words(n=1000):
    s = open(os.path.join(ROOT, "docs", "jp2000-full", "data.js"), encoding="utf-8").read()
    rows = json.loads(s[s.index("["):s.rindex("]") + 1])[:n]
    out = []
    for r in rows:
        alts = []
        for w in re.split(r"[、,（）()]\s*", r[1].replace("(する)", "").replace("（する）", "")):
            w = w.strip()
            if not w:
                continue
            if r[3] == "v" and w.endswith("する") and len(w) > 2:
                a = re.escape(w[:-2]) + "(?:する|し|さ|せ)"
            elif r[3] == "v" and len(w) >= 2:
                a = re.escape(w[:-1]) + "[ぁ-ゖ]"
            elif r[3] == "i-adj" and len(w) >= 2:
                a = re.escape(w[:-1]) + "[いくかけさそ]"
            else:
                a = re.escape(w)
            if HIRA.match(w) and len(w) <= 2:
                # từ kana ngắn: không đứng giữa chuỗi kana khác quá dễ khớp nhầm -> vẫn giữ (trợ từ), chấp nhận
                pass
            alts.append(a)
            alts += [re.escape(x[:-1]) + "[ぁ-ゖ]" if r[3] == "v" and len(x) >= 2 else re.escape(x)
                     for x in ALIAS.get(w, [])]
            kn = kanji_num(w)
            if kn:
                alts.append(kn)
        out.append(dict(w=r[1], r=r[2], p=r[3], m=r[4], rx=re.compile("|".join(alts)) if alts else None))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-fetch", action="store_true")
    a = ap.parse_args()
    arts = Q.load_arts()
    order = V.routes()  # lộ trình Kanji: để gắn link bai.html?n=
    knum = {x["u"]: k for k, x in enumerate(order, 1)}
    # bài trong lộ trình Kanji tải trước (đã có), rồi đến các bài còn lại
    arts.sort(key=lambda x: knum.get(x["u"], 10 ** 6))
    if a.no_fetch:
        texts = {}
        if os.path.exists(V.CACHE):
            for l in open(V.CACHE, encoding="utf-8"):
                try:
                    x = json.loads(l)
                except ValueError:
                    continue
                texts[x["u"]] = x
    else:
        texts = V.fetch_all([dict(u=x["u"]) for x in arts])
    cw = common_words()
    have = [x for x in arts if (texts.get(x["u"]) or {}).get("ok")]
    print("bai co chu:", len(have), "/", len(arts), flush=True)
    hits = []
    for x in have:
        t = texts[x["u"]]["text"]
        hits.append({i for i, c in enumerate(cw) if c["rx"] and c["rx"].search(t)})
    reach = set().union(*hits) if hits else set()
    items = [dict(hits={i: 1 for i in h}, es=-len(texts[x["u"]]["text"])) for x, h in zip(have, hits)]
    sel = list(min_cover(items, reach))
    # thứ tự: bài có nhiều từ mới, từ hay gặp (hạng thấp) nặng hơn
    w = lambda i: 1 + (1000 - i) / 250
    route, cov, left = [], set(), list(sel)
    while left:
        j = max(left, key=lambda j: (sum(w(i) for i in hits[j] - cov), -len(texts[have[j]["u"]]["text"])))
        left.remove(j)
        new = sorted(hits[j] - cov)
        cov |= set(new)
        route.append((j, new))
    marks = [m for m in (5, 10, 20, 30, 50) if m < len(route)] + [len(route)]
    levels, cum, prev = [], set(), 0
    for k, (j, new) in enumerate(route, 1):
        cum |= set(new)
        if k in marks:
            top = sum(1 for i in cum if i < 300)
            levels.append(dict(n=k, a=prev + 1, seen=len(cum), pct=round(100 * len(cum) / len(cw), 1),
                               top=top))
            prev = k
    data = dict(
        total=len(cw), scanned=len(have), levels=levels,
        words=[[c["w"], c["r"], c["m"]] for c in cw],
        arts=[dict(s=have[j]["src"], t=have[j]["t"], u=have[j]["u"], kn=knum.get(have[j]["u"]), w=new)
              for j, new in route],
        miss=[i for i in range(len(cw)) if i not in reach])
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("// Lộ trình đọc ít bài nhất gặp đủ 1000 từ thông dụng (sinh bởi tools/doc_bao_words1k.py)\n"
                "window.DOCBAO_1K = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print("lo trinh 1000 tu: %d bai phu %d/%d, khong gap %d" % (len(route), len(cov), len(cw), len(data["miss"])))
    for L in levels:
        print("  ", L)


if __name__ == "__main__":
    sys.exit(main())
