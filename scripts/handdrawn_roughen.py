#!/usr/bin/env python3
"""Zero-skill organic hand-drawn SVG/PNG converter ("无敌懒人粗糙描摹技" pure-Python edition!).

Distilled from 胡晓波工作室《不会手绘也能做手绘风格LOGO？》:
  - Hand-drawn 3-char essence: 抖 (wobbly strokes), 歪 (imperfect geometry), 断 (subtle organic breaks)
  - Method 4 automated without Adobe Illustrator:
      1. Tight-crop to foreground bbox & strip off-white SVG background
      2. Apply smooth low-frequency 2D displacement field (organic wobble — never jagged noise!)
      3. Mono mode: downsample -> soft blur -> HIGH threshold re-trace (keeps thin strokes plump!)
         Color mode: trace organic-warped crisp image directly (no blurry gray halos!)
      4. Optional restrained riso/woodcut speckles inside dark foreground only
      5. Re-trace with vtracer into a lossless vector SVG ready for export_bundle.py!
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _raster_render import render_svg_to_png
from clean_and_vectorize import _trace_binary_mask_to_svg, clean_and_vectorize

PRESETS = {
    "gentle": {
        "name_zh": "微抖治愈风（如莓莓妹妹）",
        "work_size": 840,
        "down_size": 380,
        "wobble_amp": 3.4,
        "wobble_sigma": 26.0,
        "blur_radius": 0.7,
        "threshold": 182,
        "speckle_ratio": 0.0,
    },
    "marker": {
        "name_zh": "粗马克笔手搓风（如狗天花财）",
        "work_size": 840,
        "down_size": 320,
        "wobble_amp": 5.2,
        "wobble_sigma": 22.0,
        "blur_radius": 0.9,
        "threshold": 196,
        "speckle_ratio": 0.0025,
    },
    "woodcut": {
        "name_zh": "复古版画斑驳风（如野人咖啡）",
        "work_size": 840,
        "down_size": 290,
        "wobble_amp": 6.4,
        "wobble_sigma": 19.0,
        "blur_radius": 1.0,
        "threshold": 205,
        "speckle_ratio": 0.011,
    },
}


def _smooth_noise_field(h: int, w: int, sigma: float, rng: np.random.Generator) -> np.ndarray:
    """Generate a smooth low-frequency displacement field in [-1, 1] using separable Gaussian PIL blur."""
    scale = max(4, int(sigma / 2))
    gh, gw = max(4, h // scale), max(4, w // scale)
    coarse = rng.uniform(-1.0, 1.0, size=(gh, gw)).astype(np.float32)
    img = Image.fromarray(((coarse * 0.5 + 0.5) * 255.0).clip(0, 255).astype(np.uint8), mode="L")
    img = img.resize((w, h), resample=Image.Resampling.BICUBIC)
    img = img.filter(ImageFilter.GaussianBlur(radius=max(2.0, sigma * 0.55)))
    arr = np.asarray(img, dtype=np.float32) / 255.0 * 2.0 - 1.0
    mx = float(np.max(np.abs(arr))) or 1.0
    return arr / mx


def _warp_array(arr: np.ndarray, dx: np.ndarray, dy: np.ndarray) -> np.ndarray:
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    sx = np.clip(np.rint(xx + dx).astype(np.int32), 0, w - 1)
    sy = np.clip(np.rint(yy + dy).astype(np.int32), 0, h - 1)
    return arr[sy, sx]


def _load_white_bg_image(inp: Path, work_size: int) -> Image.Image:
    if inp.suffix.lower() == ".svg":
        raw_svg = inp.read_text(encoding="utf-8")
        cleaned = re.sub(r'<g id="Background">.*?</g>', "", raw_svg, flags=re.S)
        tmp_svg = inp.with_suffix(".__roughen_src.svg")
        tmp_png = inp.with_suffix(".__roughen_tmp.png")
        tmp_svg.write_text(cleaned, encoding="utf-8")
        render_svg_to_png(tmp_svg, tmp_png, width=work_size)
        im = Image.open(tmp_png).convert("RGBA")
        tmp_svg.unlink(missing_ok=True)
        tmp_png.unlink(missing_ok=True)
    else:
        im = Image.open(inp).convert("RGBA")
    bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
    comp = Image.alpha_composite(bg, im).convert("RGB")
    # Tight-crop to actual non-white foreground bbox first so thin strokes keep full resolution!
    gray = np.asarray(comp.convert("L"))
    ys, xs = np.where(gray < 245)
    if len(xs) > 0:
        x0, x1 = int(xs.min()), int(xs.max())
        y0, y1 = int(ys.min()), int(ys.max())
        pad = int(max(x1 - x0, y1 - y0) * 0.08) + 4
        comp = comp.crop((max(0, x0 - pad), max(0, y0 - pad), min(comp.width, x1 + pad), min(comp.height, y1 + pad)))
    inner = int(work_size * 0.86)
    comp.thumbnail((inner, inner), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (work_size, work_size), (255, 255, 255))
    canvas.paste(comp, ((work_size - comp.width) // 2, (work_size - comp.height) // 2))
    return canvas


def roughen_to_handdrawn_svg(
    input_path: Path,
    out_svg: Path,
    preset: str = "gentle",
    mode: str = "mono",
    ink_hex: str = "#1C1917",
    seed: int = 42,
    speckle_override: float | None = None,
    preview_png: Path | None = None,
) -> dict:
    cfg = dict(PRESETS[preset])
    rng = np.random.default_rng(seed)
    ws = int(cfg["work_size"])
    ds = int(cfg["down_size"])

    im = _load_white_bg_image(input_path, ws)
    arr = np.asarray(im)

    # 1. Smooth low-frequency organic wobble ("抖 + 歪")
    dx = _smooth_noise_field(ws, ws, cfg["wobble_sigma"], rng) * cfg["wobble_amp"]
    dy = _smooth_noise_field(ws, ws, cfg["wobble_sigma"], rng) * cfg["wobble_amp"]
    dx += _smooth_noise_field(ws, ws, max(5.0, cfg["wobble_sigma"] * 0.35), rng) * (cfg["wobble_amp"] * 0.32)
    dy += _smooth_noise_field(ws, ws, max(5.0, cfg["wobble_sigma"] * 0.35), rng) * (cfg["wobble_amp"] * 0.32)
    warped = Image.fromarray(_warp_array(arr, dx, dy), mode="RGB")

    speckle_ratio = cfg["speckle_ratio"] if speckle_override is None else speckle_override
    out_svg.parent.mkdir(parents=True, exist_ok=True)

    if mode == "mono":
        # Shrink -> soft blur -> HIGH threshold re-trace (keeps thin strokes plump like Illustrator threshold 182!)
        small = warped.resize((ds, ds), resample=Image.Resampling.BILINEAR)
        soft = small.filter(ImageFilter.GaussianBlur(radius=cfg["blur_radius"]))
        up = soft.resize((ws, ws), resample=Image.Resampling.BICUBIC)
        gray = np.asarray(up.convert("L"), dtype=np.float32)
        fg_mask = gray < cfg["threshold"]
        if speckle_ratio > 0:
            noise = rng.random((ws // 3, ws // 3))
            fleck = (noise < speckle_ratio).astype(np.uint8) * 255
            fleck_im = Image.fromarray(fleck, mode="L").resize((ws, ws), resample=Image.Resampling.NEAREST)
            fleck_im = fleck_im.filter(ImageFilter.GaussianBlur(radius=0.8))
            fleck_mask = (np.asarray(fleck_im) > 105) & fg_mask
            fg_mask = fg_mask & (~fleck_mask)
        _trace_binary_mask_to_svg(fg_mask, ink_hex, out_svg)
    else:
        # Color mode: trace crisp organic-warped image directly (zero blurry gray halo!)
        out_arr = np.asarray(warped).copy()
        hsv_dark = np.asarray(warped.convert("L")) < 238
        if speckle_ratio > 0:
            noise = rng.random((ws // 3, ws // 3))
            fleck = (noise < speckle_ratio * 0.6).astype(np.uint8) * 255
            fleck_mask = np.asarray(Image.fromarray(fleck, mode="L").resize((ws, ws), resample=Image.Resampling.NEAREST)) > 128
            out_arr[fleck_mask & hsv_dark] = (255, 255, 255)
        tmp_trace_png = out_svg.with_suffix(".__handdrawn_trace.png")
        Image.fromarray(out_arr, mode="RGB").save(tmp_trace_png)
        clean_and_vectorize(tmp_trace_png, out_svg, mode="color", max_colors=3)
        tmp_trace_png.unlink(missing_ok=True)

    if preview_png:
        preview_png.parent.mkdir(parents=True, exist_ok=True)
        render_svg_to_png(out_svg, preview_png, width=1024)

    return {
        "out_svg": str(out_svg),
        "preview_png": str(preview_png) if preview_png else None,
        "preset": preset,
        "preset_name_zh": cfg["name_zh"],
        "mode": mode,
        "ink_hex": ink_hex if mode == "mono" else "color",
        "seed": seed,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Convert crisp SVG/PNG into organic hand-drawn lossless SVG (no AI credits!).")
    ap.add_argument("--input", required=True, help="输入规范 SVG 或白底 PNG")
    ap.add_argument("--out-svg", required=True, help="输出手绘风无损 SVG")
    ap.add_argument("--preset", choices=list(PRESETS.keys()), default="gentle", help="gentle=微抖治愈 / marker=粗马克笔 / woodcut=复古版画斑驳")
    ap.add_argument("--mode", choices=["mono", "color"], default="mono")
    ap.add_argument("--ink", default="#1C1917", help="单色墨水 HEX（mode=mono 时生效）")
    ap.add_argument("--speckles", type=float, default=-1.0, help="可选斑驳比例覆盖（0~0.02，默认随预设）")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--preview", default="", help="可选输出 1024px 预览 PNG")
    args = ap.parse_args()

    res = roughen_to_handdrawn_svg(
        input_path=Path(args.input),
        out_svg=Path(args.out_svg),
        preset=args.preset,
        mode=args.mode,
        ink_hex=args.ink,
        seed=args.seed,
        speckle_override=None if args.speckles < 0 else max(0.0, min(0.03, args.speckles)),
        preview_png=Path(args.preview) if args.preview else None,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
