#!/usr/bin/env python3
"""Ảnh minh hoạ trong sách -> ảnh nét, sạch, cỡ lớn cho video ngắn (giữ nguyên bố cục, nhân vật, đồ vật).

1. Cắt hình minh hoạ khỏi ảnh thẻ (tools/kanji_draw.illustration), bỏ đường kẻ khung sót ở mép.
2. Phóng to + sd-turbo image-to-image rất nhẹ (strength 0.2): làm nét, sạch nhiễu scan, KHÔNG đổi nội dung.
-> build/kanji-book/NNNN.png ; thẻ không cắt được ghi vào build/kanji-book/_fail.txt (video dùng cảnh thư viện).

    .venv/bin/python tools/kanji_book_art.py            # mọi thẻ có câu chuyện, bỏ qua ảnh đã có
    .venv/bin/python tools/kanji_book_art.py 117 600    # vài thẻ
"""
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kanji_video as KV  # noqa: E402
from kanji_draw import illustration  # noqa: E402

ROOT = KV.ROOT
OUT = ROOT / "build/kanji-book"
PROMPT = "cute flat cartoon illustration, children's picture book style, clean bold outlines, soft pastel colors, high quality"


def trim_lines(im: Image.Image) -> Image.Image:
    """Bỏ đường kẻ khung thẻ lọt vào khi cắt: trong 18% mép ảnh, hàng/cột nào gần như toàn mực tối
    thì cắt bỏ nó cùng phần ngoài nó."""
    a = np.asarray(im.convert("L")).astype(np.int16)
    h, w = a.shape
    dr, dc = (a < 150).mean(1), (a < 150).mean(0)
    t = max([y + 1 for y in range(int(h * 0.18)) if dr[y] > 0.55], default=0)
    b = min([y for y in range(int(h * 0.82), h) if dr[y] > 0.55], default=h)
    l_ = max([x + 1 for x in range(int(w * 0.18)) if dc[x] > 0.55], default=0)
    r = min([x for x in range(int(w * 0.82), w) if dc[x] > 0.55], default=w)
    pad = 2
    t, l_ = t + (pad if t else 0), l_ + (pad if l_ else 0)
    b, r = b - (pad if b < h else 0), r - (pad if r < w else 0)
    if b - t < h * 0.5 or r - l_ < w * 0.5:
        return im
    return im.crop((l_, t, r, b))


def main():
    kanji = KV.js_value(KV.KV / "kanji-game-data.js", "KANJI")
    rows = [r for r in kanji if r[5] and r[6]]
    if len(sys.argv) > 1:
        want = {int(x) for x in sys.argv[1:]}
        rows = [r for r in rows if r[0] in want]
    OUT.mkdir(parents=True, exist_ok=True)
    todo = [r for r in rows if not (OUT / f"{r[0]:04d}.png").exists()]
    print(len(todo), "ảnh cần xử lý", flush=True)
    if not todo:
        return
    import torch
    from diffusers import AutoPipelineForImage2Image
    pipe = AutoPipelineForImage2Image.from_pretrained("stabilityai/sd-turbo", torch_dtype=torch.float16,
                                                      variant="fp16").to("mps")
    pipe.set_progress_bar_config(disable=True)
    fails, t0 = [], time.time()
    for i, r in enumerate(todo, 1):
        n = r[0]
        try:
            ill = illustration(KV.KV / r[6])
        except Exception:  # noqa: BLE001
            ill = None
        if ill is None or min(ill.size) < 40:
            fails.append(n)
            continue
        ill = trim_lines(ill.convert("RGB"))
        w, h = ill.size
        sc = 640 / max(w, h)
        W_, H_ = max(256, round(w * sc / 64) * 64), max(256, round(h * sc / 64) * 64)
        src = ill.resize((W_, H_), Image.LANCZOS)
        im = pipe(prompt=PROMPT, image=src, num_inference_steps=10, strength=0.2, guidance_scale=0.0,
                  generator=torch.Generator("cpu").manual_seed(7)).images[0]
        im.resize((round(w * sc), round(h * sc)), Image.LANCZOS).save(OUT / f"{n:04d}.png", optimize=True)
        if i % 50 == 0:
            el = time.time() - t0
            print(f"{i}/{len(todo)} · còn ~{el / i * (len(todo) - i) / 60:.0f} phút", flush=True)
    (OUT / "_fail.txt").write_text("\n".join(map(str, fails)) + "\n")
    print(f"xong · {len(fails)} thẻ không cắt được ảnh", flush=True)


if __name__ == "__main__":
    main()
