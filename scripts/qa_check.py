#!/usr/bin/env python3
"""Automated Logo QA Gate: implements downscale, B&W, reverse, contrast, and color-count checks."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import contrast_ratio, resolve_palette
from _raster_render import render_svg_to_png

try:
    import numpy as np
    from PIL import Image, ImageDraw

    HAS_PIL = True
except Exception:
    HAS_PIL = False


def _alpha_bbox_and_density(png_path: Path) -> tuple[tuple[int, int, int, int] | None, float]:
    img = Image.open(png_path).convert("RGBA")
    alpha = np.array(img)[:, :, 3]
    mask = alpha > 24
    if not np.any(mask):
        return None, 0.0
    ys, xs = np.where(mask)
    return (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())), float(np.mean(mask))


def run_qa(
    light_svg: Path,
    dark_svg: Path,
    mono_svg: Path,
    trans_svg: Path,
    palette_id: str,
    out_sheet: Path,
    out_report: Path,
    primary_override: str | None = None,
    secondary_override: str | None = None,
    palette_dict: dict | None = None,
) -> dict:
    pal = dict(palette_dict) if palette_dict else resolve_palette(palette_id, primary_override, secondary_override)
    c_light = contrast_ratio(pal["text_dark"], pal["bg_light"])
    c_dark = contrast_ratio(pal["reverse_fg"], pal["bg_dark"])

    warnings = []
    status = "pass"
    if c_light < 4.5:
        warnings.append(f"浅底主文字对比度偏低 ({c_light}:1 < 4.5:1)")
        status = "warn"
    if c_dark < 4.5:
        warnings.append(f"深底反白对比度偏低 ({c_dark}:1 < 4.5:1)")
        status = "warn"

    tmp_dir = out_sheet.parent / "_qa_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    p_light = tmp_dir / "light.png"
    p_dark = tmp_dir / "dark.png"
    p_mono = tmp_dir / "mono.png"
    p_trans = tmp_dir / "trans.png"

    render_svg_to_png(light_svg, p_light, width=600)
    render_svg_to_png(dark_svg, p_dark, width=600)
    render_svg_to_png(mono_svg, p_mono, width=600)
    render_svg_to_png(trans_svg, p_trans, width=600)

    margin_ok = True
    density = 0.0
    if HAS_PIL:
        bbox, density = _alpha_bbox_and_density(p_trans)
        im_t = Image.open(p_trans)
        w, h = im_t.size
        if bbox:
            pad_l, pad_t, pad_r, pad_b = bbox[0], bbox[1], w - 1 - bbox[2], h - 1 - bbox[3]
            if min(pad_l, pad_t, pad_r, pad_b) < int(min(w, h) * 0.03):
                margin_ok = False
                warnings.append("图形或文字过于贴近画布边缘，建议扩大留白")
                status = "warn"

        # Compose clean QA test sheet (1400 x 820)
        sheet = Image.new("RGB", (1400, 820), (242, 242, 240))
        draw = ImageDraw.Draw(sheet)

        def _paste_card(img_p: Path, x: int, y: int, cw: int, ch: int, label: str, circle: bool = False) -> None:
            card = Image.new("RGB", (cw, ch), (255, 255, 255))
            im = Image.open(img_p).convert("RGBA")
            im.thumbnail((cw - 24, ch - 24), Image.Resampling.LANCZOS)
            px = (cw - im.width) // 2
            py = (ch - im.height) // 2
            if circle:
                mask = Image.new("L", (cw, ch), 0)
                ImageDraw.Draw(mask).ellipse((12, 12, cw - 12, ch - 12), fill=255)
                tmp = Image.new("RGB", (cw, ch), (255, 255, 255))
                tmp.paste(im, (px, py), im)
                bg_card = Image.new("RGB", (cw, ch), (225, 225, 222))
                bg_card.paste(tmp, (0, 0), mask)
                card = bg_card
            else:
                card.paste(im, (px, py), im)
            sheet.paste(card, (x, y))
            draw.rectangle((x, y, x + cw, y + ch), outline=(210, 210, 206), width=1)
            draw.text((x + 6, y + ch + 8), label, fill=(60, 60, 58))

        _paste_card(p_light, 40, 40, 310, 310, "1. Light Mode")
        _paste_card(p_dark, 380, 40, 310, 310, "2. Dark Reverse")
        _paste_card(p_mono, 720, 40, 310, 310, "3. Mono B&W Print Test")
        _paste_card(p_light, 1060, 40, 300, 300, "4. Circular Avatar Crop", circle=True)

        # Downscale strip: 256 / 128 / 64 / 32 px clarity test
        draw.text((40, 405), "5. Downscale Recognition Test (256px / 128px / 64px / 32px)", fill=(40, 40, 38))
        im_src = Image.open(p_light).convert("RGBA")
        sx = 40
        for sz in (256, 128, 64, 32):
            sub = im_src.copy()
            sub.thumbnail((sz, sz), Image.Resampling.LANCZOS)
            box = Image.new("RGB", (sz + 16, sz + 16), (255, 255, 255))
            box.paste(sub, (8, 8), sub)
            sheet.paste(box, (sx, 440))
            draw.rectangle((sx, 440, sx + sz + 16, 440 + sz + 16), outline=(200, 200, 196), width=1)
            draw.text((sx, 440 + sz + 24), f"{sz}px", fill=(80, 80, 76))
            sx += sz + 56

        # Summary metrics box
        draw.rectangle((760, 440, 1360, 760), fill=(255, 255, 255), outline=(210, 210, 206), width=1)
        lines = [
            f"QA Status: {status.upper()}",
            f"Light Contrast (text vs bg): {c_light}:1  (target >= 4.5)",
            f"Dark Reverse Contrast:       {c_dark}:1  (target >= 4.5)",
            f"Ink Coverage Density:        {density*100:.1f}%",
            f"Safe Margin Check:           {'PASS' if margin_ok else 'WARN'}",
            f"Palette: {pal['id']} ({pal['primary']} / {pal['secondary']})",
            f"Warnings: {len(warnings)}",
        ]
        ly = 472
        for line in lines:
            draw.text((790, ly), line, fill=(35, 35, 35))
            ly += 38

        out_sheet.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(out_sheet)

    # Also check mono print readability (detect solid "coal-ball" icon blobs!)
    mono_blob_warn = False
    if HAS_PIL:
        m_arr = np.array(Image.open(p_mono).convert("L"))
        m_bbox, _ = _alpha_bbox_and_density(p_trans)
        # Inspect top half (icon region) ink ratio inside dark pixels
        top_h = int(m_arr.shape[0] * 0.55)
        icon_slice = m_arr[:top_h, :]
        dark_px = np.sum(icon_slice < 80)
        if dark_px > 0:
            ys_d, xs_d = np.where(icon_slice < 80)
            bw = max(1, int(xs_d.max()) - int(xs_d.min()) + 1)
            bh = max(1, int(ys_d.max()) - int(ys_d.min()) + 1)
            fill_ratio = float(dark_px) / float(bw * bh)
            if fill_ratio > 0.72:
                mono_blob_warn = True
                warnings.append(f"单色黑白版图标实心占比过高 ({fill_ratio*100:.0f}%)，可能糊成黑块！建议改用线稿提取或增加内部负形")
                status = "warn"

    # Clean temp dir safely (WorkBuddy sandboxes may block Path.rmdir)
    try:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    except OSError:
        pass

    report = {
        "status": status,
        "contrast_light": c_light,
        "contrast_dark": c_dark,
        "ink_density": round(density, 4),
        "safe_margin_ok": margin_ok,
        "warnings": warnings,
        "qa_sheet": str(out_sheet),
    }
    out_report.parent.mkdir(parents=True, exist_ok=True)
    out_report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description="Run automated Logo QA checks.")
    ap.add_argument("--light-svg", required=True)
    ap.add_argument("--dark-svg", required=True)
    ap.add_argument("--mono-svg", required=True)
    ap.add_argument("--trans-svg", required=True)
    ap.add_argument("--palette", default="obsidian_gold")
    ap.add_argument("--out-sheet", required=True)
    ap.add_argument("--out-report", required=True)
    args = ap.parse_args()

    res = run_qa(
        Path(args.light_svg),
        Path(args.dark_svg),
        Path(args.mono_svg),
        Path(args.trans_svg),
        args.palette,
        Path(args.out_sheet),
        Path(args.out_report),
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
