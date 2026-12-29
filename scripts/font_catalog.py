#!/usr/bin/env python3
"""Browse all bundled SIL OFL 1.1 commercial-free font pairings & render a visual specimen sheet."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import FONTS_DIR, get_font_pairings
from _font_outline import layout_text_to_paths
from _raster_render import render_svg_to_png


def render_specimen_sheet(out_png: Path, sample_zh: str = "山海有灵 · 品牌工坊", sample_en: str = "STUDIO CRAFT 2026") -> dict:
    pairings = list(get_font_pairings().values())
    cols = 2
    rows = (len(pairings) + cols - 1) // cols
    cw, ch = 780, 162
    gap_x, gap_y = 32, 22
    pad_x, top_h = 56, 152
    total_w = pad_x * 2 + cols * cw + (cols - 1) * gap_x
    total_h = top_h + rows * ch + (rows - 1) * gap_y + 72

    hdr_fp = pairings[0]
    parts = [
        f'<rect width="{total_w}" height="{total_h}" fill="#F5F3EE"/>',
        f'<rect x="{pad_x}" y="44" width="{total_w - 2*pad_x}" height="4" fill="#1A1917"/>',
        "".join(layout_text_to_paths("SIL OFL 1.1  ·  FREE COMMERCIAL FONT LIBRARY", 16, pad_x, 82, "#A8844F", hdr_fp, role="en", align="start", tracking_em=0.20)["paths"]),
        "".join(layout_text_to_paths(f"免费可商用字体搭配图鉴（共 {len(pairings)} 组）", 38, pad_x, 128, "#1A1917", hdr_fp, role="title", align="start")["paths"]),
    ]

    for idx, fp in enumerate(pairings):
        r, c = divmod(idx, cols)
        x = pad_x + c * (cw + gap_x)
        y = top_h + r * (ch + gap_y)
        stroke_em = float(fp.get("title_stroke_em", 0.0))
        parts.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="14" fill="#FFFFFF" stroke="#E2DFD9" stroke-width="1.5"/>')
        # Badge index
        parts.append(f'<rect x="{x+22}" y="{y+20}" width="44" height="24" rx="6" fill="#1E2925"/>')
        parts.append("".join(layout_text_to_paths(f"{idx+1:02d}", 13, x + 44, y + 37, "#FFFFFF", hdr_fp, role="en", align="middle")["paths"]))
        parts.append("".join(layout_text_to_paths(f"{fp['id']}  ·  {fp['name_zh']}", 16, x + 78, y + 38, "#1A1917", hdr_fp, role="title", align="start", max_width=360)["paths"]))
        parts.append("".join(layout_text_to_paths(fp["mood"], 13, x + cw - 22, y + 37, "#7A766E", hdr_fp, role="sub", align="end", max_width=300)["paths"]))
        # Actual rendered Chinese sample in THIS pairing!
        parts.append("".join(layout_text_to_paths(sample_zh, 40, x + 24, y + 102, "#1A1917", fp, role="title", align="start", max_width=cw - 48, stroke_boost_em=stroke_em)["paths"]))
        # Actual rendered English sample in THIS pairing!
        parts.append("".join(layout_text_to_paths(sample_en, 19, x + 24, y + 140, "#9A7440", fp, role="en", align="start", max_width=cw - 320)["paths"]))
        parts.append("".join(layout_text_to_paths(f"{fp['zh_file']} + {fp['en_file']}", 11, x + cw - 22, y + 139, "#908C84", hdr_fp, role="en", align="end", max_width=330)["paths"]))

    svg = f'<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_w} {total_h}" width="{total_w}" height="{total_h}">\n' + "\n".join(parts) + "\n</svg>\n"
    out_svg = out_png.with_suffix(".svg")
    out_png.parent.mkdir(parents=True, exist_ok=True)
    out_svg.write_text(svg, encoding="utf-8")
    render_svg_to_png(out_svg, out_png, width=total_w)
    out_svg.unlink(missing_ok=True)
    return {"out_png": str(out_png), "pairings_count": len(pairings), "bundled_font_files": len(list(FONTS_DIR.glob("*.[to]tf")))}


def main() -> None:
    ap = argparse.ArgumentParser(description="List bundled SIL OFL 1.1 fonts or render visual specimen sheet.")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--specimen", default="", help="输出字体搭配图鉴 PNG 路径")
    ap.add_argument("--zh", default="山海有灵 · 品牌工坊")
    ap.add_argument("--en", default="STUDIO CRAFT 2026")
    args = ap.parse_args()

    if args.specimen:
        print(json.dumps(render_specimen_sheet(Path(args.specimen), args.zh, args.en), ensure_ascii=False, indent=2))
    else:
        pairings = list(get_font_pairings().values())
        print(json.dumps({
            "bundled_font_files": sorted(p.name for p in FONTS_DIR.glob("*.[to]tf")),
            "pairings": [{"id": p["id"], "name_zh": p["name_zh"], "mood": p["mood"], "zh": p["zh_file"], "en": p["en_file"]} for p in pairings],
        }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
