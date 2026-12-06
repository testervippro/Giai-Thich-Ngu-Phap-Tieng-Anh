#!/usr/bin/env python3
"""Áp mục "Nghĩa ít người biết" đã duyệt tay (tools/data/wordfamilies_rare.json) vào docs/WordFamilies.md.

Chỉ đụng tới những từ có trong file JSON:
  - [loại từ, nghĩa, cụm ví dụ]  -> thay dòng cũ (bản WordNet tự động, tiếng Anh) bằng bản tiếng Việt
  - null                           -> xoá dòng cũ (từ này không có nghĩa hiếm đáng học)
Từ chưa duyệt giữ nguyên.

    python3 tools/wordfamilies_rare.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MD = ROOT / "docs/WordFamilies.md"
DATA = ROOT / "tools/data/wordfamilies_rare.json"
LINE = re.compile(r"^- \*\*Nghĩa ít người biết:\*\* .*\n", re.M)


def main() -> None:
    data = {k: v for k, v in json.loads(DATA.read_text(encoding="utf-8")).items() if not k.startswith("_")}
    text = MD.read_text(encoding="utf-8")
    parts = re.split(r"(?=^## \d+\. )", text, flags=re.M)
    done, changed = set(), 0
    for i, part in enumerate(parts):
        m = re.match(r"## \d+\. (\S+)  `", part)
        if not m or m.group(1) not in data:
            continue
        w, v = m.group(1), data[m.group(1)]
        done.add(w)
        new = "" if v is None else f"- **Nghĩa ít người biết:** ({v[0]}) {v[1]} — *{v[2]}*\n"
        if LINE.search(part):
            part2 = LINE.sub(lambda _: new, part, count=1)
        elif new:  # từ chưa có mục: thêm vào cuối khối (trước dòng trống)
            part2 = part.rstrip("\n") + "\n" + new + "\n"
        else:
            part2 = part
        changed += part2 != part
        parts[i] = part2
    missing = set(data) - done
    assert not missing, f"từ không có trong trang: {sorted(missing)}"
    MD.write_text("".join(parts), encoding="utf-8")
    kept = sum(v is not None for v in data.values())
    print(f"{len(data)} từ đã duyệt · {kept} có nghĩa hiếm · {len(data) - kept} bỏ mục · {changed} khối thay đổi")


if __name__ == "__main__":
    main()
