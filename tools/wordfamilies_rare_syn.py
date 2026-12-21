#!/usr/bin/env python3
"""Thêm dòng "Đồng nghĩa ít gặp" (từ đồng nghĩa trông lạ / trang trọng / văn chương + nghĩa VI ngắn)
vào docs/WordFamilies.md, lấy từ tools/data/wordfamilies_rare_syn.json.

JSON: { "abandon": [["relinquish", "từ bỏ (trang trọng)"], ...], "a": [] }
  - danh sách rỗng -> không có dòng
Dòng mới nằm ngay sau dòng "Đồng nghĩa" (hoặc sau "Nghĩa" nếu từ chưa có đồng nghĩa).
Chạy lại nhiều lần được: dòng cũ bị thay.

    python3 tools/wordfamilies_rare_syn.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MD = ROOT / "docs/WordFamilies.md"
DATA = ROOT / "tools/data/wordfamilies_rare_syn.json"
LABEL = "Đồng nghĩa ít gặp"
OLD = re.compile(r"^- \*\*" + LABEL + r":\*\* .*\n", re.M)
AFTER = [re.compile(r"^- \*\*Đồng nghĩa:\*\* .*\n", re.M), re.compile(r"^- \*\*Nghĩa:\*\* .*\n", re.M),
         re.compile(r"^- \*\*Phát âm:\*\* .*\n", re.M)]


def line(items):
    return f"- **{LABEL}:** " + ", ".join(f"**{w}** ({g})" for w, g in items) + "\n"


def main() -> None:
    data = {k: v for k, v in json.loads(DATA.read_text(encoding="utf-8")).items() if not k.startswith("_")}
    parts = re.split(r"(?=^## \d+\. )", MD.read_text(encoding="utf-8"), flags=re.M)
    n_line = n_items = 0
    for i, part in enumerate(parts):
        m = re.match(r"## \d+\. (\S+)  `", part)
        if not m:
            continue
        part = OLD.sub("", part)
        items = data.get(m.group(1)) or []
        if items:
            new = line(items)
            for rx in AFTER:
                hit = rx.search(part)
                if hit:
                    part = part[:hit.end()] + new + part[hit.end():]
                    break
            else:
                part = part.rstrip("\n") + "\n" + new + "\n"
            n_line += 1
            n_items += len(items)
        parts[i] = part
    MD.write_text("".join(parts), encoding="utf-8")
    print(f"{n_line} từ có dòng '{LABEL}' · {n_items} từ đồng nghĩa ít gặp")


if __name__ == "__main__":
    main()
