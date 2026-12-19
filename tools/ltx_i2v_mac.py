#!/usr/bin/env python3
"""Ảnh câu chuyện Kanji -> clip hoạt hình ngắn, chạy trên Mac (Apple Silicon, MPS) bằng LTX-Video 0.9.1.

Tiết kiệm RAM (16 GB): mã hoá câu mô tả bằng T5 (bf16) trước, giải phóng T5, rồi mới nạp transformer + VAE.

    ~/ltx-venv/bin/python tools/ltx_i2v_mac.py 2095 "mô tả chuyển động (tiếng Anh)" -o OUT_DIR
Tuỳ chọn: --w 640 --h 384 --frames 65 --steps 30 --seed 42
"""
import argparse
import gc
import glob
import io
import json
import os
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT / "docs/kanji-viewer/kanji_story"
STYLE = ("simple hand-drawn cartoon line art, flat colors, clean white background, static camera, "
         "gentle smooth motion, the same drawing style, high quality")
NEG = "worst quality, blurry, distorted, deformed face, extra limbs, jittery, text, watermark, photo realistic"


def hf_path(repo: str) -> str:
    """Thư mục snapshot đã tải (tải một phần repo nên không dùng snapshot_download(local_files_only))."""
    d = Path.home() / ".cache/huggingface/hub" / ("models--" + repo.replace("/", "--")) / "snapshots"
    snaps = sorted(d.glob("*"), key=lambda x: x.stat().st_mtime)
    if not snaps:
        raise SystemExit(f"Chưa tải model {repo}")
    return str(snaps[-1])


def picture_part(im: Image.Image) -> Image.Image:
    """Tranh ở bên trái ảnh câu chuyện: cắt tới khoảng cột trắng đầu tiên (≥ 12 px) sau 25% chiều rộng."""
    a = np.asarray(im.convert("RGB")).astype(int)
    h, w, _ = a.shape
    nonwhite = (a.min(axis=2) < 235).mean(axis=0)
    run = 0
    for x in range(int(w * .25), int(w * .7)):
        run = run + 1 if nonwhite[x] < .01 else 0
        if run >= 12:
            return im.crop((0, 0, x - run + 1, h))
    return im.crop((0, 0, int(w * .42), h))


def load_t5():
    from transformers import T5EncoderModel, T5Config
    p = hf_path("city96/t5-v1_1-xxl-encoder-bf16")
    try:
        return T5EncoderModel.from_pretrained(p, torch_dtype=torch.bfloat16)
    except Exception:
        # repo chỉ có 1 file safetensors + config: nạp tay
        from safetensors.torch import load_file
        cfg = T5Config.from_pretrained(p)
        m = T5EncoderModel(cfg).to(torch.bfloat16)
        sd = {}
        for f in glob.glob(os.path.join(p, "*.safetensors")):
            sd.update(load_file(f))
        missing, unexpected = m.load_state_dict(sd, strict=False)
        print("T5 nạp tay; thiếu", len(missing), "thừa", len(unexpected))
        return m


@torch.no_grad()
def encode(prompts, dev):
    from transformers import T5TokenizerFast
    tok = T5TokenizerFast.from_pretrained(hf_path("a-r-r-o-w/LTX-Video-0.9.1-diffusers"), subfolder="tokenizer")
    t5 = load_t5().to(dev).eval()
    out = []
    for p in prompts:
        t = tok(p, padding="max_length", max_length=128, truncation=True, add_special_tokens=True, return_tensors="pt")
        ids, mask = t.input_ids.to(dev), t.attention_mask.to(dev)
        emb = t5(ids, attention_mask=mask)[0]
        out.append((emb.to(torch.bfloat16), mask.bool()))
    del t5
    gc.collect()
    if dev == "mps":
        torch.mps.empty_cache()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("no", type=int)
    ap.add_argument("motion")
    ap.add_argument("-o", "--out", default=str(ROOT / "build/ltx"))
    ap.add_argument("--w", type=int, default=640)
    ap.add_argument("--h", type=int, default=384)
    ap.add_argument("--frames", type=int, default=65)        # 8k+1, 24 fps -> ~2,7 s
    ap.add_argument("--steps", type=int, default=30)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    dev = "mps" if torch.backends.mps.is_available() else "cpu"

    # ảnh vào: phần tranh, đặt giữa khung nền trắng
    pic = picture_part(Image.open(STORY / f"{a.no:04d}.webp").convert("RGB"))
    s = min(a.w * .92 / pic.width, a.h * .92 / pic.height)
    pic = pic.resize((round(pic.width * s), round(pic.height * s)), Image.LANCZOS)
    img = Image.new("RGB", (a.w, a.h), "white")
    img.paste(pic, ((a.w - pic.width) // 2, (a.h - pic.height) // 2))
    img.save(out / f"{a.no:04d}-in.png")

    t0 = time.time()
    (pe, pm), (ne, nm) = encode([f"{a.motion}. {STYLE}", NEG], dev)
    print(f"mã hoá câu mô tả: {time.time() - t0:.0f} s", flush=True)

    from diffusers import LTXImageToVideoPipeline
    from diffusers.utils import export_to_video
    pipe = LTXImageToVideoPipeline.from_pretrained(
        hf_path("a-r-r-o-w/LTX-Video-0.9.1-diffusers"), text_encoder=None, tokenizer=None, torch_dtype=torch.bfloat16)
    pipe.to(dev)
    pipe.vae.enable_tiling()
    t1 = time.time()
    frames = pipe(image=img, prompt_embeds=pe, prompt_attention_mask=pm,
                  negative_prompt_embeds=ne, negative_prompt_attention_mask=nm,
                  width=a.w, height=a.h, num_frames=a.frames, num_inference_steps=a.steps,
                  generator=torch.Generator(device=dev).manual_seed(a.seed)).frames[0]
    dst = out / f"{a.no:04d}.mp4"
    export_to_video(frames, str(dst), fps=24)
    print(f"{dst}  ({len(frames)} khung, tạo video {time.time() - t1:.0f} s)")


if __name__ == "__main__":
    main()
