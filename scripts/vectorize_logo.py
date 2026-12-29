#!/usr/bin/env python3
"""High-fidelity vectorizer for FULL integrated AI logos (wordmark + graphic + sticker border).

Fixes the #1 flaw of naive color tracing:
  - In `spot` / 2-color ink+vermilion logos (e.g. calligraphy "山外" + red seal), separates ink & spot
    color cleanly by chroma/hue BEFORE tracing -> ZERO red/color fringe artifacts along ink edges!
  - In `sticker` / multi-color IP logos (e.g. "喵呜一口" die-cut sticker), runs high-res vtracer
    `color-cluster` (`max_dim=1400`, `hierarchical="stacked"`) and strips ONLY the outer pure-white
    canvas background while preserving internal white sticker borders & specular highlights!
  - Always generates companion `*_dark.svg` (smart dark reverse!) & `*_mono.svg` (clean B&W print!)
    & `*.palette.json` (extracted real colors for Brand Spec Sheet swatches!).
"""

from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import contrast_ratio, hex_to_cmyk, hex_to_rgb, relative_luminance, rgb_to_hex

try:
    import numpy as np
    from PIL import Image

    HAS_PIL_NP = True
except Exception:
    HAS_PIL_NP = False

try:
    import vtracer

    HAS_VTRACER = True
except Exception:
    HAS_VTRACER = False


def _trace_mask_svg_paths(mask: "np.ndarray", fill_hex: str, tmp_dir: Path, tag: str) -> list[str]:
    if not np.any(mask):
        return []
    bin_rgb = np.full((*mask.shape, 3), 255, dtype=np.uint8)
    bin_rgb[mask] = (0, 0, 0)
    bp = tmp_dir / f"_{tag}.png"
    sp = tmp_dir / f"_{tag}.svg"
    Image.fromarray(bin_rgb, mode="RGB").save(bp)
    cfg = vtracer.Config(
        clustering="binary",
        hierarchical="cutout",
        mode="spline",
        filter_speckle=4,
        corner_threshold=50,
        length_threshold=3.0,
        splice_threshold=45,
        path_precision=2,
        binary_threshold=128,
    )
    vtracer.convert_file(str(bp), str(sp), config=cfg)
    tree = ET.parse(str(sp))
    root = tree.getroot()
    paths = []
    for e in root.iter():
        if e.tag.split("}", 1)[-1] != "path":
            continue
        f = (e.get("fill") or "").strip().lower()
        d = (e.get("d") or "").strip()
        if not d or f in ("none", "transparent", "#fff", "#ffffff", "white"):
            continue
        tf = e.get("transform", "")
        tf_attr = f' transform="{tf}"' if tf else ""
        paths.append(f'<path d="{d}" fill="{fill_hex}"{tf_attr}/>')
    bp.unlink(missing_ok=True)
    sp.unlink(missing_ok=True)
    return paths


def _detect_is_ink_spot(rgb: "np.ndarray") -> tuple[bool, tuple[int, int, int] | None, tuple[int, int, int] | None]:
    """Detect clean minimalist logos consisting of neutral dark ink + at most 1 vivid spot color."""
    r, g, b = rgb[:, :, 0].astype(np.int16), rgb[:, :, 1].astype(np.int16), rgb[:, :, 2].astype(np.int16)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    chroma = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
    fg = (lum < 215) | (chroma > 35)
    n_fg = int(np.sum(fg))
    if n_fg < 50:
        return False, None, None

    # Strong colored pixels vs low-chroma neutral dark ink pixels
    vivid = fg & (chroma > 48)
    neutral_dark = fg & (chroma <= 42) & (lum < 155)
    vivid_ratio = float(np.sum(vivid)) / n_fg
    neutral_ratio = float(np.sum(neutral_dark)) / n_fg

    if neutral_ratio >= 0.45 and vivid_ratio <= 0.40:
        ink_rgb = tuple(int(v) for v in np.median(rgb[neutral_dark], axis=0))
        spot_rgb = None
        if np.sum(vivid) >= max(30, int(n_fg * 0.008)):
            # Check hue spread: must be ONE cohesive spot color (not multi-color orange+mint!)
            vpx = rgb[vivid].astype(np.float32)
            # Dominant RGB channel consistency
            med = np.median(vpx, axis=0)
            dist = np.linalg.norm(vpx - med, axis=1)
            if float(np.mean(dist < 65)) >= 0.78:
                spot_rgb = tuple(int(v) for v in med)
            else:
                return False, None, None
        return True, ink_rgb, spot_rgb
    return False, None, None


def _is_near_white_hex(hx: str, thr: int = 246) -> bool:
    s = hx.strip().lstrip("#").upper()
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6:
        return False
    try:
        r, g, b = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
        return r >= thr and g >= thr and b >= thr
    except ValueError:
        return False


def vectorize_integrated_logo(
    src_path: Path,
    out_svg: Path,
    max_dim: int = 1400,
    max_colors: int = 8,
    filter_speckle: int = 5,
    mode: str = "auto",
) -> dict:
    if not HAS_PIL_NP or not HAS_VTRACER:
        raise RuntimeError("需要 pillow, numpy, vtracer")

    img = Image.open(src_path).convert("RGB")
    if max(img.size) > max_dim:
        sc = max_dim / max(img.size)
        img = img.resize((int(img.width * sc), int(img.height * sc)), Image.Resampling.LANCZOS)

    rgb = np.array(img)
    h, w = rgb.shape[:2]
    out_svg.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = out_svg.parent

    # Auto-detect 2-color ink+spot calligraphy vs multi-color sticker/IP logo
    is_spot, ink_rgb, spot_rgb = _detect_is_ink_spot(rgb)
    chosen_mode = ("spot" if is_spot else "multicolor") if mode == "auto" else mode

    # Crop tightly around non-white artwork with generous balanced breathing margin!
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    non_white = lum < 248
    if np.any(non_white):
        ys, xs = np.where(non_white)
        span = max(int(ys.max() - ys.min()), int(xs.max() - xs.min()))
        pad = max(24, int(span * 0.14))
        y0, y1 = max(0, int(ys.min()) - pad), min(h, int(ys.max()) + pad + 1)
        x0, x1 = max(0, int(xs.min()) - pad), min(w, int(xs.max()) + pad + 1)
        # Pad into crisp square canvas
        crop = rgb[y0:y1, x0:x1]
        ch, cw = crop.shape[:2]
        sq = max(ch, cw)
        canvas = np.full((sq, sq, 3), 255, dtype=np.uint8)
        canvas[(sq - ch) // 2 : (sq - ch) // 2 + ch, (sq - cw) // 2 : (sq - cw) // 2 + cw] = crop
        rgb = canvas
        h, w = sq, sq

    dark_paths: list[str] = []
    mono_paths: list[str] = []

    if chosen_mode == "spot" and ink_rgb is not None:
        # Clean channel-separated vectorization -> ZERO red/color fringe along brush strokes!
        r, g, b = rgb[:, :, 0].astype(np.int16), rgb[:, :, 1].astype(np.int16), rgb[:, :, 2].astype(np.int16)
        lum_c = 0.299 * r + 0.587 * g + 0.114 * b
        chroma = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)

        ink_hex = rgb_to_hex(*ink_rgb)
        if spot_rgb is not None:
            spot_hex = rgb_to_hex(*spot_rgb)
            # Pixel is spot if closer to spot_rgb than ink_rgb AND has meaningful chroma
            d_spot = np.linalg.norm(rgb.astype(np.float32) - np.array(spot_rgb, dtype=np.float32), axis=2)
            d_ink = np.linalg.norm(rgb.astype(np.float32) - np.array(ink_rgb, dtype=np.float32), axis=2)
            spot_mask = (chroma > 45) & (d_spot < d_ink) & (lum_c < 225)
            ink_mask = (lum_c < 175) & (~spot_mask)
        else:
            spot_hex = ink_hex
            spot_mask = np.zeros((h, w), dtype=bool)
            ink_mask = lum_c < 175

        ink_p = _trace_mask_svg_paths(ink_mask, ink_hex, tmp_dir, "vink")
        spot_p = _trace_mask_svg_paths(spot_mask, spot_hex, tmp_dir, "vspot") if np.any(spot_mask) else []
        color_paths = ink_p + spot_p

        # Dark reverse: ivory ink + preserved vivid spot color!
        rev_ink = "#F5F0E6"
        dark_paths = _trace_mask_svg_paths(ink_mask, rev_ink, tmp_dir, "vink_r") + spot_p
        # Mono B&W: both ink & spot in crisp #111111
        mono_paths = _trace_mask_svg_paths(ink_mask | spot_mask, "#111111", tmp_dir, "vmono")

        primary_hex, secondary_hex = ink_hex, spot_hex
        accent_hex = "#B8A99A"
        bg_light, bg_dark, rev_fg = "#FAF8F4", "#171817", "#F5F0E6"
        detected = [ink_hex] + ([spot_hex] if spot_rgb else [])
    else:
        # High-resolution multi-color sticker/IP logo tracing (preserves die-cut white border!)
        work_png = tmp_dir / "_v_work.png"
        raw_svg = tmp_dir / "_v_raw.svg"
        Image.fromarray(rgb, mode="RGB").save(work_png)
        cfg = vtracer.Config(
            clustering="color-cluster",
            hierarchical="stacked",
            mode="spline",
            filter_speckle=filter_speckle,
            color_precision=6,
            layer_difference=14,
            corner_threshold=55,
            length_threshold=3.2,
            splice_threshold=45,
            path_precision=2,
            max_colors=max_colors,
        )
        vtracer.convert_file(str(work_png), str(raw_svg), config=cfg)
        tree = ET.parse(str(raw_svg))
        root = tree.getroot()
        color_paths = []
        color_freq: dict[str, int] = {}
        skipped_bg = False
        for elem in root.iter():
            if elem.tag.split("}", 1)[-1] != "path":
                continue
            fill = (elem.get("fill") or "").strip().upper()
            d = (elem.get("d") or "").strip()
            if not d or fill.lower() in ("none", "transparent"):
                continue
            if not skipped_bg and _is_near_white_hex(fill, thr=248):
                skipped_bg = True
                continue
            tf = elem.get("transform", "")
            tf_attr = f' transform="{tf}"' if tf else ""
            color_paths.append(f'<path d="{d}" fill="{fill}"{tf_attr}/>')
            if fill.startswith("#") and len(fill) == 7 and not _is_near_white_hex(fill, thr=235):
                color_freq[fill] = color_freq.get(fill, 0) + len(d)

        work_png.unlink(missing_ok=True)
        raw_svg.unlink(missing_ok=True)

        # Rank real dominant colors for palette card
        ranked = [c for c, _ in sorted(color_freq.items(), key=lambda kv: kv[1], reverse=True)]
        by_lum = sorted(ranked[:6], key=relative_luminance)
        primary_hex = by_lum[0] if by_lum else "#2A1E17"
        # Pick a vivid/distinct secondary
        secondary_hex = ranked[0] if (ranked and ranked[0] != primary_hex) else (by_lum[1] if len(by_lum) > 1 else "#D9822B")
        accent_hex = ranked[1] if (len(ranked) > 1 and ranked[1] not in (primary_hex, secondary_hex)) else (by_lum[-1] if by_lum else "#F4D39E")
        bg_light, bg_dark, rev_fg = "#FAF8F4", "#1B1714", "#F7F2EA"
        detected = ranked[:4]

        # Smart dark reverse:
        # - Rich multi-color die-cut stickers (white/cream backing layer OR >= 4 distinct vivid hues)
        #   keep full original sticker outlines so cartoon eyes/whiskers never invert eerily!
        # - Minimalist flat marks (<= 3 colors, no sticker border) auto-lighten dark paths to warm ivory.
        import re as _re
        white_path_area_hint = sum(
            len(p) for p in color_paths
            if (m := _re.search(r'fill="([^"]+)"', p)) and _is_near_white_hex(m.group(1), thr=228)
        )
        total_path_len = max(1, sum(len(p) for p in color_paths))
        has_sticker_backing = (white_path_area_hint / total_path_len) >= 0.04 or len(color_paths) >= 140
        if has_sticker_backing:
            dark_paths = list(color_paths)
        else:
            dark_paths = []
            for p in color_paths:
                m = _re.search(r'fill="([^"]+)"', p)
                if m:
                    hx = m.group(1).upper()
                    if hx.startswith("#") and len(hx) == 7 and contrast_ratio(hx, bg_dark) < 3.0:
                        p = p.replace(f'fill="{m.group(1)}"', f'fill="{rev_fg}"', 1)
                dark_paths.append(p)
        # Smart mono B&W: keep dark ink/outline pixels only so cartoon faces stay readable lineart!
        r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
        lum_c = 0.299 * r + 0.587 * g + 0.114 * b
        mono_mask = lum_c < 118
        if np.sum(mono_mask) < h * w * 0.01:
            mono_mask = lum_c < 165
        mono_paths = _trace_mask_svg_paths(mono_mask, "#111111", tmp_dir, "vmono_mc")

    def _wrap(plist: list[str], bg: str | None = None) -> str:
        bg_rect = f'<rect x="0" y="0" width="{w}" height="{h}" fill="{bg}"/>\n' if bg else ""
        return (
            f'<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">\n'
            f'{bg_rect}'
            + "\n".join(plist)
            + "\n</svg>\n"
        )

    out_light = out_svg.with_name(f"{out_svg.stem}_light.svg")
    out_dark = out_svg.with_name(f"{out_svg.stem}_dark.svg")
    out_mono = out_svg.with_name(f"{out_svg.stem}_mono.svg")
    out_pal = out_svg.with_suffix(".palette.json")

    out_svg.write_text(_wrap(color_paths), encoding="utf-8")  # transparent master!
    out_light.write_text(_wrap(color_paths, bg=bg_light), encoding="utf-8")
    out_dark.write_text(_wrap(dark_paths, bg=bg_dark), encoding="utf-8")
    out_mono.write_text(_wrap(mono_paths, bg="#FFFFFF"), encoding="utf-8")

    # Ensure palette contrast for spec sheet labels
    text_dark = primary_hex if contrast_ratio(primary_hex, bg_light) >= 4.5 else "#1E1A16"
    palette = {
        "id": "integrated_extracted",
        "name_zh": "原稿提取品牌色",
        "mood": "自动从图文一体主稿提取",
        "primary": primary_hex,
        "secondary": secondary_hex,
        "accent": accent_hex,
        "text_dark": text_dark,
        "text_muted": "#6D6A63",
        "bg_light": bg_light,
        "bg_dark": bg_dark,
        "reverse_fg": rev_fg,
        "cmyk_primary": list(hex_to_cmyk(primary_hex)),
        "cmyk_secondary": list(hex_to_cmyk(secondary_hex)),
    }
    out_pal.write_text(json.dumps(palette, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "mode_used": chosen_mode,
        "canvas": [w, h],
        "path_count": len(color_paths),
        "transparent_svg": str(out_svg),
        "light_svg": str(out_light),
        "dark_svg": str(out_dark),
        "mono_svg": str(out_mono),
        "palette_json": str(out_pal),
        "detected_colors": detected,
        "svg_kb": round(out_svg.stat().st_size / 1024.0, 1),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="High-fidelity vectorizer for full integrated AI logo images.")
    ap.add_argument("--input", required=True, help="图文一体 AI Logo 原图（纯白底）")
    ap.add_argument("--out-svg", required=True, help="输出透明底无损母版 SVG")
    ap.add_argument("--mode", choices=["auto", "spot", "multicolor"], default="auto")
    ap.add_argument("--max-dim", type=int, default=1400)
    ap.add_argument("--max-colors", type=int, default=8)
    ap.add_argument("--filter-speckle", type=int, default=5)
    args = ap.parse_args()

    res = vectorize_integrated_logo(
        Path(args.input),
        Path(args.out_svg),
        max_dim=args.max_dim,
        max_colors=args.max_colors,
        filter_speckle=args.filter_speckle,
        mode=args.mode,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
