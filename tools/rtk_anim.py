#!/usr/bin/env python3
"""Thẻ câu chuyện Heisig RTK dạng ảnh động (animated WebP): tranh phóng nhẹ vào → câu chuyện hiện từng cụm
→ chữ Kanji to hiện lên, dừng vài giây rồi lặp lại.

Đầu vào: tranh đã chọn trong build/rtk-img/cand2 (tools/rtk_images.py), câu chuyện trong rtk-data.js.
Đầu ra: docs/kanji-viewer/rtk_anim/FFFF.webp + docs/kanji-viewer/rtk-anim.js (danh sách frame có ảnh động).

    .venv/bin/python tools/rtk_anim.py              # mọi frame chưa có (chạy song song theo số nhân CPU)
    .venv/bin/python tools/rtk_anim.py --only 1,18 --force
"""
import argparse
import json
import re
import sys
from multiprocessing import Pool
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rtk_images as RI  # noqa: E402

ROOT = RI.ROOT
OUT = ROOT / "docs/kanji-viewer/rtk_anim"
LIST = ROOT / "docs/kanji-viewer/rtk-anim.js"
S = 0.75                                  # thu nhỏ so với thẻ tĩnh 1440px -> 1080px
W, PIC = int(RI.W * S), int(RI.PIC * S)
H0, MIN_FONT, MAX_FONT = int(RI.H * S), 20, 36
INTRO, STEP, HOLD_TXT, KANJI_IN, HOLD_END = 4, 550, 700, 4, 3200   # số khung / mili-giây
FAINT = (225, 225, 225)


def chunks(words):
    """Nhóm từ thành cụm hiện cùng lúc: hết cụm ở dấu câu hoặc sau ~6 từ."""
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        txt = "".join(t for t, _ in w)
        if re.search(r"[.,;:!?)—…]$", txt) or len(cur) >= 6:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def layout(words, box_w, box_h):
    d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    for size in range(MAX_FONT, MIN_FONT - 1, -1):
        fl, fj = ImageFont.truetype(RI.FONT_LAT, size), ImageFont.truetype(RI.FONT_JP, size)
        f = lambda t: fj if re.search(r"[　-鿿\U00020000-\U0002ffff]", t) else fl
        sp = d.textlength(" ", font=fl)
        lines, cur, cw = [], [], 0
        for i, w in enumerate(words):
            ww = sum(d.textlength(t, font=f(t)) for t, _ in w)
            if cur and cw + sp + ww > box_w:
                lines.append((cur, cw)); cur, cw = [], 0
            cw += (sp if cur else 0) + ww; cur.append((i, ww))
        if cur:
            lines.append((cur, cw))
        lh = int(size * 1.4)
        if len(lines) * lh <= box_h:
            break
    return lines, lh, f, sp


def render(f, r, pic_path):
    words = RI.words_of(RI.segments(r))
    box_w, x0 = W - PIC - int(50 * S), PIC + int(30 * S)
    lines, lh, font, sp = layout(words, box_w, H0 - 30)
    h = max(H0, len(lines) * lh + 30)
    pic = Image.open(pic_path).convert("RGB").resize((PIC - 18, PIC - 18), Image.LANCZOS)
    py = (h - PIC) // 2 + 9
    pos = {}                                  # vị trí từng từ
    y = (h - len(lines) * lh) // 2
    for ln, lw in lines:
        x = x0 + (box_w - lw) / 2 if h == H0 else x0
        for i, ww in ln:
            pos[i] = (x, y); x += ww + sp
        y += lh

    def base(scale=1.0, alpha=1.0):
        im = Image.new("RGB", (W, h), "white")
        if alpha > 0:
            s = max(1, int((PIC - 18) * scale))
            p = pic.resize((s, s), Image.LANCZOS)
            if alpha < 1:
                p = Image.blend(Image.new("RGB", p.size, "white"), p, alpha)
            im.paste(p, (9 + (PIC - 18 - s) // 2, py + (PIC - 18 - s) // 2))
        return im

    def text(im, shown, ghost=True):
        d = ImageDraw.Draw(im)
        for i, w in enumerate(words):
            if i not in shown and not ghost:
                continue
            x, y = pos[i]
            for t, c in w:
                d.text((x, y), t, font=font(t), fill=c if i in shown else FAINT)
                x += d.textlength(t, font=font(t))
        return im

    frames, durs = [], []
    for k in range(INTRO):                    # tranh hiện + phóng nhẹ, câu chuyện mờ làm nền
        t = (k + 1) / INTRO
        frames.append(text(base(0.85 + 0.15 * t, t), set())); durs.append(70)
    shown = set()
    for ch in chunks(words):
        shown |= set(ch)
        frames.append(text(base(), shown)); durs.append(STEP + 60 * len(ch))
    durs[-1] = HOLD_TXT + STEP
    full = text(base(), shown)
    fk = ImageFont.truetype(RI.FONT_JP, int(PIC * 0.62))
    for k in range(KANJI_IN):                 # chữ Kanji to hiện đè lên tranh
        a = (k + 1) / KANJI_IN
        im = full.copy()
        veil = Image.new("RGB", (PIC - 18, PIC - 18), "white")
        im.paste(Image.blend(im.crop((9, py, PIC - 9, py + PIC - 18)), veil, 0.72 * a), (9, py))
        d = ImageDraw.Draw(im)
        col = tuple(int(255 + (c - 255) * a) for c in RI.RED)
        d.text((PIC // 2, py + (PIC - 18) // 2), r[0], font=fk, fill=col, anchor="mm")
        frames.append(im); durs.append(90)
    durs[-1] = HOLD_END
    OUT.mkdir(parents=True, exist_ok=True)
    frames[0].save(OUT / f"{f:04d}.webp", "WEBP", save_all=True, append_images=frames[1:], duration=durs,
                   loop=0, quality=60, method=6, minimize_size=True, allow_mixed=False)
    return f


def job(a):
    f, r, p = a
    try:
        return render(f, r, p)
    except Exception as e:                    # noqa: BLE001
        print("lỗi", f, e, flush=True)
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--jobs", type=int, default=6)
    args = ap.parse_args()
    R = RI.load_rtk()
    picks = json.loads(RI.PICKS.read_text()) if RI.PICKS.exists() else {}
    want = {int(x) for x in args.only.split(",")} if args.only else None
    todo = []
    for f in sorted(R):
        p = RI.CAND / f"{f:04d}-{picks.get(str(f), 0)}.png"
        if p.exists() and (want is None or f in want) and (args.force or not (OUT / f"{f:04d}.webp").exists()):
            todo.append((f, R[f], p))
    print(len(todo), "ảnh động cần làm", flush=True)
    with Pool(args.jobs) as pool:
        for i, _ in enumerate(pool.imap_unordered(job, todo, chunksize=4), 1):
            if i % 100 == 0:
                print(f"  {i}/{len(todo)}", flush=True)
    done = sorted(int(p.stem) for p in OUT.glob("*.webp"))
    LIST.write_text("// frame Heisig có ảnh động câu chuyện (tools/rtk_anim.py)\nwindow.RTK_ANIM=new Set(%s);\n"
                    % json.dumps(done), encoding="utf-8")
    mb = sum(p.stat().st_size for p in OUT.glob("*.webp")) / 1e6
    print(f"{len(done)} ảnh động → {OUT.relative_to(ROOT)} ({mb:.1f} MB)")


if __name__ == "__main__":
    main()
