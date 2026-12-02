"""2500 cấu trúc tiếng Anh thông dụng (tienganhabc.net) -> records.

PDF là bảng 3 cột (số | cấu trúc EN | nghĩa VI) nhưng dòng xuống hàng lung tung, kèm phiên âm [..], chú giải {..}, (n)/(adj).
Đọc theo TOẠ ĐỘ chữ (pdftotext -bbox-layout): cột số x<95, EN 95..XVI, VI >= XVI; mỗi hàng = khoảng giữa các số thứ tự.
Cụm làm "p" đã làm sạch để tìm video: bỏ "To ", phiên âm, chú giải, phần trong ngoặc; "a; b" / ", to ..." tách thành nhiều cụm.
Bản gốc đầy đủ lưu ở "x".
"""
import html
import re
import subprocess
from collections import Counter

SOURCE = {"code": "s2500", "name": "2500 cấu trúc tiếng Anh thông dụng (tienganhabc.net)", "url": ""}
PDF = "2500-cau-truc-tieng-anh-tienganhabc.net.pdf"
VI = re.compile(r"[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]", re.I)


def read_rows(root):
    s = subprocess.run(["pdftotext", "-bbox-layout", str(root / PDF), "-"], capture_output=True, text=True, check=True).stdout
    rows = []
    for pi, page in enumerate(s.split("<page ")[1:]):
        lines = []
        for lx, ly, body in re.findall(r'<line xMin="([\d.]+)" yMin="([\d.]+)" xMax="[\d.]+" yMax="[\d.]+">(.*?)</line>', page, re.S):
            t = " ".join(html.unescape(w) for w in re.findall(r"<word [^>]*>(.*?)</word>", body))
            lines.append((float(lx), float(ly), t))
        fixed = []
        for x, y, t in lines:                                          # "118 To be ..." dính cùng một dòng
            m = re.match(r"^(\d{1,4})\s+(\S.*)$", t)
            if m and x < 200:
                fixed += [(x, y, m.group(1)), (x + 25, y, m.group(2))]
            else:
                fixed.append((x, y, t))
        lines = [(x, y, re.sub(r"^[•·\-–]\s*", "", t)) for x, y, t in fixed
                 if not re.fullmatch(r"(TO )?[A-Z]{2,}( [A-Z]+)?", t)]     # bỏ tiêu đề mục "TO EAT", "HAVE"…
        if pi == 0:
            lines = [l for l in lines if l[1] > 75]                    # bỏ tiêu đề sách + "TO BE"
        lines = [l for l in lines if not (l[0] > 400 and re.fullmatch(r"\d{1,3}", l[2]))]      # bỏ số trang
        nums = sorted((y, int(t)) for x, y, t in lines if x < 200 and re.fullmatch(r"\d{1,4}", t))
        if not nums:
            continue
        xs = Counter(round(x) for x, y, t in lines if 300 < x < 420)
        xvi = xs.most_common(1)[0][0] - 3
        bounds = [(nums[i][0] + nums[i + 1][0]) / 2 for i in range(len(nums) - 1)]
        for i, (ny, n) in enumerate(nums):
            lo = bounds[i - 1] if i else 0
            hi = bounds[i] if i < len(bounds) else 1000
            ls = sorted((y, x, t) for x, y, t in lines if lo <= y < hi and x >= 95 and not (x < 200 and re.fullmatch(r"\d{1,4}", t)))
            en = " ".join(t for y, x, t in ls if x < xvi)
            vi = " ".join(t for y, x, t in ls if x >= xvi)
            rows.append((n, en, vi))
    return rows


def clean_head(en):
    """-> list cụm sạch (bỏ 'To ', phiên âm, chú giải, ngoặc)."""
    t = en
    for _ in range(3):
        t = re.sub(r"\{[^{}]*\}?", " ", t)
    t = re.sub(r"\[[^\]]*\]?", " ", t)
    # cắt tại chú giải loại từ hoặc chữ tiếng Việt
    t = re.split(r"\((?:n|v|adj|adv|sn|pl|vt|vi|prep)\b[^)]*\)?|\s[^\W\d_]*[^\x00-\x7f][^\s]*", t)[0] if VI.search(t) or re.search(r"\((?:n|v|adj|adv)\)", t) else t
    t = re.sub(r"\((?:n|v|adj|adv)\).*", " ", t)
    t = re.sub(r"\([^)]*\)?", " ", t)
    t = t.replace("…", " ").replace("...", " ")
    outs = []
    for a in re.split(r";|,\s+(?=to\s)", t):
        a = re.sub(r"\s+", " ", a).strip(" :,.;-")
        a = re.sub(r"^to (?=\S)", "", a, flags=re.I).strip()
        a = re.sub(r"\s*:.*$", "", a).strip()
        if len(re.sub(r"[^A-Za-z]", "", a)) >= 3 and not VI.search(a):
            outs.append(a[0].lower() + a[1:] if re.match(r"[A-Z][a-z]", a) else a)
    return outs


def clean_vi(vi):
    vi = re.sub(r"\{[^{}]*\}?", " ", vi)
    vi = re.sub(r"\[[^\]]*\]?", " ", vi)
    return re.sub(r"\s+", " ", vi).strip(" :;,")


def extract(root):
    out, seen = [], set()
    for n, en, vi in read_rows(root):
        heads = clean_head(en)
        if not heads:
            continue
        m = clean_vi(vi)
        for h in heads:
            out.append({"t": "structure", "p": h, "m": m, "d": "", "e": "", "ev": "", "g": "Cấu trúc thông dụng (2500)",
                        "x": f"#{n} · {re.sub(chr(32)+'+', chr(32), en)[:120]}", "ref": ""})
    return out
