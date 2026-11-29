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
SRC = ROOT / "tools/data/topic_words_src.json"   # danh sách gốc 10.000 từ (trước khi lọc)
VN = re.compile(r"[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]", re.I)
DROP = set("wv nc sd sf hong sao kong lanka rica puerto los las francisco diego orleans ma dc usc cfr ada dem uc usps irs usgs ncaa dod smithsonian pokemon madonna acm ieee hdtv xerox olympus canon hp amazon newton "
          "cdt tue qty womens hwy powerseller listprice trackback trackbacks phpbb scsi divx mpegs frontpage cdna telecharger filme weblogs smilies blvd verzeichnis issn et en el der und que si von para ja sur das por ou dans qui casa de le je une una sie bon eau notre gratuit italiano deutsch href usr src utils devel obj struct const goto var eval proc lib tmp img asin dir seq len val def nb ur yr incl avg ea misc res exp reg mem rec nat loc ver sig soc intl conf dept hist univ phys chem biol sci comm mil lat nav sys fwd fw dl wx wt acc lang eng cz cn jp nl hk aus gl ty tba ist cet gr cl pt sec cal pp vol ed med tel rd ave".split())   # rác: viết tắt chỉ dùng khi viết, tiếng nước ngoài, từ web/mã nguồn
NAME = re.compile(r"^[A-Z][\w']*(?: [A-Z][\w']*)? \((?:tên|họ)[^)]*\);\s*")   # "Mike (tên nam); micro" → "micro"
COUNTRY = set("hiv dna rna html xml css sql javascript java linux unix http ftp iso bluetooth wikipedia google microsoft shakespeare "
              "norway zealand palestine dominican sri lanka compilation xbox playstation "
              "singapore israel iraq cuba chile peru nepal kenya brunei monaco liechtenstein andorra".split())


def drop(w, v):
    """Bỏ khỏi trang: từ rác / thô tục (nghĩa trống) và tên riêng (người, thương hiệu, thành phố, bang…); giữ tên nước."""
    if not v:
        return True
    if w in DROP:
        return True
    if w in COUNTRY:
        return False
    out = re.sub(r"\([^)]*\)", "", v).strip() or v.strip("() ")
    if re.match(r"bang [A-Z]", out):
        return True
    if VN.search(out) or re.search(r"\w-\w", out) or re.search(r"(^|[;,]\s*)[a-zđ]", out):
        return False
    return True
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
        if v.split(";")[0].isupper():
            v = v.split(";")[0].lower() + (";" + v.split(";", 1)[1] if ";" in v else "")   # "KHẨN CẤP; …" → "khẩn cấp; …"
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
    for suf, rep in (("ies", "y"), ("ied", "y"), ("s", ""), ("es", ""), ("ed", "e"), ("ed", ""), ("d", ""), ("ing", "e"),
                     ("ing", "")):
        if w.endswith(suf) and len(w) - len(suf) + len(rep) >= 3:
            b = w[: -len(suf)] + rep
            yield b
            if suf in ("ed", "ing") and len(b) > 2 and b[-1] == b[-2]:
                yield b[:-1]          # stopped → stop, running → run


def main():
    html = PAGE.read_text(encoding="utf-8")
    m = RE_DATA.search(html)
    if not SRC.exists():
        SRC.write_text(json.dumps([dict(name=t["name"], words=t["words"]) for t in json.loads(m.group(2))], ensure_ascii=False), encoding="utf-8")
    T = json.loads(SRC.read_text(encoding="utf-8"))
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
            return "" if own[k] == "-" else NAME.sub("", own[k])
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
            vi.append(re.sub(r";\s*[A-Z][\w']* \((?:tên|họ)[^)]*\)", "", NAME.sub("", v)))   # bỏ phần "Tên (tên/họ)" trong nghĩa
        keep = [i for i, w in enumerate(t["words"]) if "--missing" in sys.argv or not drop(w.lower(), vi[i])]
        t["words"], t["vi"] = [t["words"][i] for i in keep], [vi[i] for i in keep]
        t["count"] = len(keep)
    if "--missing" in sys.argv:
        for tn, w in miss:
            print(tn + "\t" + w)
        print(len(miss), "từ thiếu nghĩa", file=sys.stderr)
        return
    # chủ đề thêm, không lọc: ẩm thực Việt cho hướng dẫn viên → sau THỰC PHẨM; tiếng Anh chuyên ngành Y → sau CƠ THỂ & SỨC KHỎE
    for fn, after in (("tools/data/food_vn.tsv", "THỰC PHẨM"), ("tools/data/medical_vi.tsv", "CƠ THỂ")):
        extra, cur = [], None
        for l in (ROOT / fn).read_text(encoding="utf-8").splitlines():
            if l.startswith("## "):
                cur = dict(name=l[3:].strip(), words=[], vi=[], wide=True); extra.append(cur)
            elif cur is not None and "\t" in l and not l.startswith("#"):
                en, v = l.split("\t", 1)
                if en.strip() and en.strip() not in cur["words"]:
                    cur["words"].append(en.strip()); cur["vi"].append(v.strip())
        for t in extra:
            t["count"] = len(t["words"])
        at = next((i + 1 for i, t in enumerate(T) if t["name"].startswith(after)), len(T))
        T[at:at] = extra
    # cờ "có clip" cho từng từ (bộ lọc "chỉ từ có clip" trên trang) — chạy lại script này sau mỗi lần `phrase_clips.py index`
    sys.path.insert(0, str(ROOT / "tools"))
    from phrase_clips import norm_words, shard
    clips = ROOT / "docs/assets/clips"
    sh = [json.loads((clips / f"{i:02d}.json").read_text(encoding="utf-8")) if (clips / f"{i:02d}.json").exists() else {} for i in range(64)]
    def has(w):
        for x in (re.sub(r"\([^)]*\)", "", w), w.split("/")[0]):
            q = " ".join(norm_words(x))
            if q and sh[shard(q)].get(q):
                return "1"
        return "0"
    for t in T:
        t["c"] = "".join(has(w) for w in t["words"])
    nc = sum(t["c"].count("1") for t in T)
    data = json.dumps(T, ensure_ascii=False)
    html = html[: m.start(2)] + data + html[m.end(2):]
    PAGE.write_text(html, encoding="utf-8")
    print("giữ %d từ (đã bỏ rác + tên riêng) · thiếu nghĩa %d · có clip %d" % (sum(len(t["words"]) for t in T), len(miss), nc))


if __name__ == "__main__":
    main()
