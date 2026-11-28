#!/usr/bin/env python3
"""Thêm nghĩa tiếng Việt cho trang 10.000 từ theo chủ đề (docs/tools/word-families-by-topic.html).

Nguồn nghĩa (theo thứ tự ưu tiên):
  1. tools/data/topic_words_vi.tsv   — nghĩa viết riêng cho trang này (từ<TAB>nghĩa; nghĩa "-" = bỏ trống: tên riêng, viết tắt, rác)
  2. docs/tools/vocab-index-data.js  — TOEIC · IELTS · Oxford
  3. tools/data/en_vi_movie_words.tsv, vocab_vi_extra.tsv, build/glossary-vi.json
  4. dạng biến thể → từ gốc (birds → bird, was → be, includes → include …)

    python3 tools/word_topics_vi.py            # ghi nghĩa vào trang (mảng "vi" song song với "words")
    python3 tools/word_topics_vi.py --missing  # in các từ còn thiếu nghĩa
"""
import json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs/tools/word-families-by-topic.html"
OWN = ROOT / "tools/data/topic_words_vi.tsv"
RE_DATA = re.compile(r'(<script id="data" type="application/json">)([\s\S]*?)(</script>)')

IRR = {"was": "be", "were": "be", "been": "be", "am": "be", "is": "be", "are": "be", "being": "be", "has": "have", "had": "have",
       "having": "have", "does": "do", "did": "do", "done": "do", "went": "go", "gone": "go", "made": "make", "said": "say",
       "got": "get", "took": "take", "taken": "take", "came": "come", "saw": "see", "seen": "see", "knew": "know", "known": "know",
       "gave": "give", "given": "give", "found": "find", "thought": "think", "told": "tell", "became": "become", "left": "leave",
       "felt": "feel", "brought": "bring", "began": "begin", "begun": "begin", "kept": "keep", "held": "hold", "wrote": "write",
       "written": "write", "stood": "stand", "heard": "hear", "meant": "mean", "met": "meet", "ran": "run", "paid": "pay",
       "sat": "sit", "spoke": "speak", "spoken": "speak", "led": "lead", "grew": "grow", "grown": "grow", "lost": "lose",
       "fell": "fall", "fallen": "fall", "sent": "send", "built": "build", "understood": "understand", "drew": "draw",
       "drawn": "draw", "broke": "break", "broken": "break", "spent": "spend", "rose": "rise", "risen": "rise", "drove": "drive",
       "driven": "drive", "bought": "buy", "wore": "wear", "worn": "wear", "chose": "choose", "chosen": "choose", "sold": "sell",
       "taught": "teach", "caught": "catch", "fought": "fight", "threw": "throw", "thrown": "throw", "won": "win", "ate": "eat",
       "eaten": "eat", "flew": "fly", "flown": "fly", "sang": "sing", "sung": "sing", "slept": "sleep", "hid": "hide",
       "hidden": "hide", "shot": "shoot", "fed": "feed", "dealt": "deal", "sought": "seek", "laid": "lay", "lain": "lie",
       "children": "child", "men": "man", "women": "woman", "people": "person", "mice": "mouse", "feet": "foot", "teeth": "tooth",
       "geese": "goose", "data": "datum", "criteria": "criterion", "better": "good", "best": "good", "worse": "bad", "worst": "bad"}


def load_known():
    M = {}
    def put(k, v):
        k = k.strip().lower()
        v = (v or "").strip()
        if len(v) > 1 and v[0].isupper() and v[1].islower():
            v = v[0].lower() + v[1:]          # "Cá" → "cá"
        if k and v and v.strip("-– ") and k not in M:
            M[k] = v
    for f in ("tools/data/en_vi_movie_words.tsv", "tools/data/vocab_vi_extra.tsv"):
        for l in (ROOT / f).read_text(encoding="utf-8").splitlines():
            if l.startswith("#") or "\t" not in l:
                continue
            k, v = l.split("\t", 1)
            if not v.startswith("="):
                put(k, v)
    js = subprocess.run(["node", "-e", """
const fs=require('fs'),vm=require('vm');const c={window:{}};vm.createContext(c);
vm.runInContext(fs.readFileSync(process.argv[1],'utf8'),c);
process.stdout.write(JSON.stringify(c.window.VOCAB_INDEX.rows.filter(r=>r[1]).map(r=>[r[0],r[1]])));""",
                         str(ROOT / "docs/tools/vocab-index-data.js")], capture_output=True, text=True, check=True).stdout
    for k, v in json.loads(js):
        put(k, v)
    g = ROOT / "build/glossary-vi.json"
    if g.exists():
        for k, v in json.loads(g.read_text(encoding="utf-8")).items():
            if k.lower() == k:
                put(k, v)
    return M


def short(v, n=60):
    v = re.sub(r"\s+", " ", v).strip()
    if len(v) <= n:
        return v
    cut = re.split(r"\s*[;]\s*", v)[0]
    return cut if len(cut) <= n else cut[:n].rsplit(" ", 1)[0] + "…"


def bases(w):
    if w in IRR:
        yield IRR[w]
    for suf, rep in (("ies", "y"), ("ied", "y"), ("es", ""), ("s", ""), ("ed", "e"), ("ed", ""), ("d", ""), ("ing", "e"),
                     ("ing", "")):
        if w.endswith(suf) and len(w) - len(suf) + len(rep) >= 3:
            b = w[: -len(suf)] + rep
            yield b
            if suf in ("ed", "ing") and len(b) > 2 and b[-1] == b[-2]:
                yield b[:-1]          # stopped → stop, running → run


def main():
    html = PAGE.read_text(encoding="utf-8")
    m = RE_DATA.search(html)
    T = json.loads(m.group(2))
    own = {}
    if OWN.exists():
        for l in OWN.read_text(encoding="utf-8").splitlines():
            if l and not l.startswith("#") and "\t" in l:
                k, v = l.split("\t", 1)
                own[k.strip().lower()] = v.strip()
    M = load_known()

    def mean(w):
        k = w.lower()
        if k in own:
            return "" if own[k] == "-" else own[k]
        if k in M:
            return short(M[k])
        for b in bases(k):
            if b in own and own[b] != "-":
                return own[b]
            if b in M:
                return short(M[b])
        return None

    miss, n = [], 0
    for t in T:
        vi = []
        for w in t["words"]:
            v = mean(w)
            if v is None:
                miss.append((t["name"], w)); v = ""
            vi.append(v)
            n += bool(v)
        t["vi"] = vi
    if "--missing" in sys.argv:
        for tn, w in miss:
            print(tn + "\t" + w)
        print(len(miss), "từ thiếu nghĩa", file=sys.stderr)
        return
    data = json.dumps(T, ensure_ascii=False)
    html = html[: m.start(2)] + data + html[m.end(2):]
    PAGE.write_text(html, encoding="utf-8")
    print("có nghĩa: %d / %d · thiếu %d" % (n, sum(len(t["words"]) for t in T), len(miss)))


if __name__ == "__main__":
    main()
