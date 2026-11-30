"""Shortcut to English Collocations (Rachel Mitchell, 2000+ collocations) -> records.

Đọc PDF bằng `pdftotext -layout` (cần poppler). Mỗi mục: «Cụm [Loại] (định nghĩa EN)» + 1-3 câu ví dụ.
Cụm có dấu "=" (do/sit/take an exam) tách thành nhiều bản ghi cùng nghĩa/ví dụ.
"""
import json
import re
import subprocess

SOURCE = {"code": "sc", "name": "Shortcut to English Collocations (Rachel Mitchell)", "url": ""}
PDF = "build/phrase-clips/Shortcut to English Collocations.pdf"
TAG = re.compile(r"\[\s*(?:verb|noun|adjective|adverb|adj|adv|phrase|preposition|prep)[^\]]*\]", re.I)


def extract(root):
    vi_f = root / "tools/phrase_src/sc_vi.json"      # nghĩa tiếng Việt tự dịch cho các cụm mới
    vi = json.loads(vi_f.read_text(encoding="utf-8")) if vi_f.exists() else {}
    txt = subprocess.run(["pdftotext", "-layout", str(root / PDF), "-"], capture_output=True, text=True, check=True).stdout
    lines = [l.strip() for l in txt.splitlines()]
    try:
        i0 = next(i for i, l in enumerate(lines) if l.startswith("COLLOCATIONS/A"))
    except StopIteration:
        return []
    lines = [l for l in lines[i0:] if l and not re.fullmatch(r"COLLOCATIONS/\s*\w+", l, re.I) and not re.fullmatch(r"\d{1,3}", l)]
    # cắt phần kết sách
    for i, l in enumerate(lines):
        if re.fullmatch(r"Conclusion", l):
            lines = lines[:i]; break
    starts = [i for i, l in enumerate(lines) if TAG.search(l) and not re.match(r"^\d+\.", l)]
    out = []
    for a, b in zip(starts, starts[1:] + [len(lines)]):
        head, rest = lines[a].split("[", 1)
        tag, after = rest.split("]", 1)
        head = head.strip()
        body = [after.strip()] + lines[a + 1:b]
        # định nghĩa trong ngoặc, có thể xuống dòng
        defn, k = "", 0
        full = " ".join(body).strip()
        if full.startswith("("):
            depth = 0
            for k, ch in enumerate(full):
                depth += ch == "("; depth -= ch == ")"
                if depth == 0:
                    break
            defn, full = full[1:k].strip(" ."), full[k + 1:].strip()
        # ví dụ: câu kết thúc . ? ! "
        exs = re.findall(r"[^.?!]*[.?!][\"”’']?", full) if full else []
        ex = next((e.strip() for e in exs if len(e.split()) >= 3), full.strip())
        if not head:
            continue
        head = re.sub(r"\s+", " ", head)
        alts = [h.strip() for h in re.split(r"\s=\s", head) if h.strip()]
        for h in alts:
            h = re.sub(r"^To (?=[a-z])", "", h)
            if re.match(r"^[A-Z][a-z]", h) and not h.startswith("I "):
                h = h[0].lower() + h[1:]
            # Chỉ giữ cụm + loại từ; KHÔNG đưa định nghĩa / câu ví dụ nguyên văn của sách lên trang công khai
            out.append({"t": "collocation", "p": h, "m": vi.get(h, ""), "d": "", "e": "", "ev": "", "g": tag.strip().title().replace(" + ", " + "),
                        "x": "Shortcut to English Collocations", "ref": ""})
    return out
