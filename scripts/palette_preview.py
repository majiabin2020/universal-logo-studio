#!/usr/bin/env python3
"""Step 6 (0 AI Credits!): Render a crisp 1x3 Color Plan Preview Board on the finalized logo!

Inspired by BBKT-logo Step 6 ("色彩计划"): shows 3 complete real-color renditions side-by-side
(light OR dark canvas) with HEX / CMYK swatches and palette names so non-designers pick visually.

Supports TWO input modes:
  1. Composed vector mode: `--brand ... --mark/--mark-svg ... --font ... --layout ...`
  2. Standalone SVG mode: `--svg path/to/final_logo.svg` (recolors foreground while keeping white cutouts)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (
    contrast_ratio,
    get_font_pairings,
    get_palettes,
    hex_to_cmyk,
    normalize_hex,
    resolve_palette,
)
from _font_outline import layout_text_to_paths
from _raster_render import render_svg_to_png
from compose_logo import compose_logo_svg

try:
    from PIL import Image, ImageDraw
except Exception as exc:  # pragma: no cover
    raise RuntimeError("palette_preview.py 需要 pillow") from exc


def _parse_custom_palette(spec: str, idx: int) -> dict[str, Any]:
    """Parse 'Name:#primary:#secondary[:#accent[:#bg]]'."""
    parts = [p.strip() for p in spec.split(":")]
    if len(parts) < 3:
        raise ValueError(f"自定义配色格式应为 '名称:#主色:#辅色[:#点缀[:#底色]]'，收到: {spec}")
    name = parts[0] or f"Scheme {idx + 1}"
    primary = normalize_hex(parts[1])
    secondary = normalize_hex(parts[2])
    accent = normalize_hex(parts[3]) if len(parts) >= 4 and parts[3] else secondary
    bg = normalize_hex(parts[4]) if len(parts) >= 5 and parts[4] else "#FFFFFF"
    is_dark = contrast_ratio("#FFFFFF", bg) >= contrast_ratio("#111111", bg)
    return {
        "id": f"custom_{idx + 1}",
        "name_zh": name,
        "primary": primary,
        "secondary": secondary,
        "accent": accent,
        "bg_light": "#FFFFFF" if not is_dark else "#F8F7F4",
        "bg_dark": bg if is_dark else "#141418",
        "text_dark": primary if not is_dark else "#F4F4F6",
        "text_muted": "#5C5A55" if not is_dark else "#C5C3CC",
        "reverse_fg": "#F5F5F7",
        "cmyk_primary": list(hex_to_cmyk(primary)),
        "cmyk_secondary": list(hex_to_cmyk(secondary)),
        "_card_bg": bg,
        "_is_dark": is_dark,
    }


def _recolor_standalone_svg(svg_text: str, pal: dict[str, Any], bg_mode: str) -> str:
    """Recolor a flat single/two-tone standalone SVG cleanly onto card bg without destroying white cutouts."""
    card_bg = pal.get("_card_bg") or (pal["bg_dark"] if bg_mode == "dark" else pal["bg_light"])
    is_dark = pal.get("_is_dark", bg_mode == "dark")
    fg_main = pal["primary"] if not is_dark else (pal["primary"] if contrast_ratio(pal["primary"], card_bg) >= 3.0 else pal["reverse_fg"])
    fg_sec = pal["secondary"] if contrast_ratio(pal["secondary"], card_bg) >= 2.6 else pal["accent"]

    # Collect unique non-white/non-none hex fills/strokes ordered by frequency
    found = re.findall(r'(?:fill|stroke)="(#[0-9a-fA-F]{3,6})"', svg_text)
    freq: dict[str, int] = {}
    for hx in found:
        nh = normalize_hex(hx)
        if nh in ("#FFFFFF", "#FEFEFE", "#FDFDFD"):
            continue
        freq[nh] = freq.get(nh, 0) + 1
    ordered = [k for k, _ in sorted(freq.items(), key=lambda kv: -kv[1])]

    color_map: dict[str, str] = {}
    for i, hx in enumerate(ordered):
        if i == 0:
            color_map[hx] = fg_main
        elif i == 1:
            color_map[hx] = fg_sec
        else:
            color_map[hx] = pal["accent"]

    def _sub(m: re.Match[str]) -> str:
        attr, val = m.group(1), m.group(2)
        nh = normalize_hex(val)
        if nh in ("#FFFFFF", "#FEFEFE", "#FDFDFD"):
            return f'{attr}="{card_bg}"'
        return f'{attr}="{color_map.get(nh, fg_main)}"'

    out = re.sub(r'(fill|stroke)="(#[0-9a-fA-F]{3,6})"', _sub, svg_text)
    # Strip any existing full-bleed background rect fill mismatch by placing card_bg behind
    out = re.sub(r'(<rect[^>]*x="0"[^>]*y="0"[^>]*width="[^"]+"[^>]*height="[^"]+"[^>]*fill=")[^"]+(")', rf'\1{card_bg}\2', out, count=1)
    return out


def build_palette_preview(
    out_png: Path,
    palette_list: list[dict[str, Any]],
    bg_mode: str = "light",
    brand: str = "",
    en_name: str = "",
    subtitle: str = "",
    style_id: str = "minimal_negative_space",
    font_id: str | None = None,
    layout_id: str = "stacked",
    mark_id: str | None = None,
    mark_svg: str | None = None,
    standalone_svg: str | None = None,
    seal: str = "",
    year: str = "",
) -> dict[str, Any]:
    n = len(palette_list)
    cw, ch = 560, 560
    gap = 28
    pad_x = 52
    top_h = 168
    footer_h = 152
    total_w = pad_x * 2 + n * cw + (n - 1) * gap
    total_h = top_h + ch + footer_h

    board = Image.new("RGB", (total_w, total_h), (244, 241, 236))
    draw = ImageDraw.Draw(board)
    draw.rectangle((pad_x, 42, total_w - pad_x, 46), fill=(26, 25, 23))

    ui_pairing = get_font_pairings()["editorial_cn"]
    spec_pairing = get_font_pairings()["modern_sans"]
    title_label = f"{brand}  —  色彩计划提案（{n} 选 1）" if brand else f"色彩计划提案（{n} 选 1）"
    hdr_svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_w} 118" width="{total_w}" height="118">'
        + "".join(layout_text_to_paths("STEP 06  ·  COLOR SYSTEM PREVIEW  ·  ZERO CREDIT VECTOR RECOLOR", 16, pad_x, 30, "#A8844F", spec_pairing, role="en", align="start", tracking_em=0.14)["paths"])
        + "".join(layout_text_to_paths(title_label, 40, pad_x, 86, "#1A1917", ui_pairing, role="title", align="start", max_width=total_w - 260)["paths"])
        + "".join(layout_text_to_paths("深底模式" if bg_mode == "dark" else "浅底模式", 18, total_w - pad_x, 82, "#6D6A63", ui_pairing, role="sub", align="end")["paths"])
        + "</svg>"
    )
    t_s = out_png.with_suffix(".phdr.svg")
    t_p = out_png.with_suffix(".phdr.png")
    t_s.write_text(hdr_svg, encoding="utf-8")
    render_svg_to_png(t_s, t_p, width=total_w)
    hdr_im = Image.open(t_p).convert("RGBA")
    board.paste(hdr_im, (0, 50), hdr_im)
    t_s.unlink(missing_ok=True)
    t_p.unlink(missing_ok=True)

    raw_standalone = Path(standalone_svg).read_text(encoding="utf-8") if standalone_svg else ""

    for idx, pal in enumerate(palette_list):
        x = pad_x + idx * (cw + gap)
        y = top_h
        is_dark = pal.get("_is_dark", bg_mode == "dark")
        card_bg_hex = pal.get("_card_bg") or (pal["bg_dark"] if is_dark else pal["bg_light"])
        card_bg_rgb = tuple(int(card_bg_hex.lstrip("#")[i : i + 2], 16) for i in (0, 2, 4))

        if standalone_svg:
            svg_txt = _recolor_standalone_svg(raw_standalone, pal, "dark" if is_dark else "light")
        else:
            svg_txt = compose_logo_svg(
                brand=brand, en_name=en_name, subtitle=subtitle, style_id=style_id,
                palette_id=pal["id"] if not pal["id"].startswith("custom_") else None,
                primary_override=pal["primary"], secondary_override=pal["secondary"],
                font_pairing_id=font_id, layout_id=layout_id, mark_id=mark_id,
                mark_svg_path=mark_svg, mode="dark" if is_dark else "light",
                outlined=True, seal_text=seal, year=year,
                auto_palette=pal if pal["id"].startswith("custom_") else None,
            )
            # BBKT Step 6 dark-theme showcase: pop the Icon in vivid primary color if contrast >= 3.0!
            if is_dark and contrast_ratio(pal["primary"], card_bg_hex) >= 3.0:
                def _pop_icon(m: re.Match[str]) -> str:
                    grp = m.group(0)
                    return re.sub(
                        rf'(fill|stroke)="{re.escape(pal["reverse_fg"])}"',
                        rf'\1="{pal["primary"]}"',
                        grp,
                        flags=re.IGNORECASE,
                    )
                svg_txt = re.sub(r'<g id="Icon"[^>]*>.*?</g>', _pop_icon, svg_txt, count=1, flags=re.S)

        c_svg = out_png.with_suffix(f".c{idx}.svg")
        c_png = out_png.with_suffix(f".c{idx}.png")
        c_svg.write_text(svg_txt, encoding="utf-8")
        render_svg_to_png(c_svg, c_png, width=cw - 24)

        draw.rounded_rectangle((x, y, x + cw, y + ch), radius=18, fill=card_bg_rgb, outline=(220, 216, 208), width=2)
        im = Image.open(c_png).convert("RGBA")
        im.thumbnail((cw - 32, ch - 32), Image.Resampling.LANCZOS)
        board.paste(im, (x + (cw - im.width) // 2, y + (ch - im.height) // 2), im)
        c_svg.unlink(missing_ok=True)
        c_png.unlink(missing_ok=True)

        # Bottom swatch strip + HEX / CMYK spec
        sy = y + ch + 18
        sw_colors = [
            ("主", pal["primary"]),
            ("辅", pal["secondary"]),
            ("点", pal["accent"]),
        ]
        # Scheme title badge (use modern_sans lining figures for crisp HEX/CMYK!)
        badge_svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cw} 118" width="{cw}" height="118">'
            + "".join(layout_text_to_paths(f"0{idx + 1}", 22, 0, 28, "#A8844F", spec_pairing, role="en", align="start")["paths"])
            + "".join(layout_text_to_paths(pal["name_zh"], 24, 42, 28, "#1A1917", ui_pairing, role="title", align="start", max_width=cw - 44)["paths"])
        )
        cx_sw = 0
        for lbl, hx in sw_colors:
            cmyk = hex_to_cmyk(hx)
            badge_svg += f'<rect x="{cx_sw}" y="46" width="38" height="38" rx="8" fill="{hx}" stroke="#D8D4CC" stroke-width="1"/>'
            badge_svg += "".join(layout_text_to_paths(lbl, 13, cx_sw + 46, 62, "#6D6A63", ui_pairing, role="sub", align="start")["paths"])
            badge_svg += "".join(layout_text_to_paths(hx, 13, cx_sw + 66, 62, "#1A1917", spec_pairing, role="en", align="start", max_width=112)["paths"])
            badge_svg += "".join(layout_text_to_paths(f"C{int(cmyk[0])} M{int(cmyk[1])} Y{int(cmyk[2])} K{int(cmyk[3])}", 10.5, cx_sw + 46, 82, "#75716A", spec_pairing, role="en", align="start", max_width=136)["paths"])
            cx_sw += 186
        badge_svg += "</svg>"

        b_s = out_png.with_suffix(f".b{idx}.svg")
        b_p = out_png.with_suffix(f".b{idx}.png")
        b_s.write_text(badge_svg, encoding="utf-8")
        render_svg_to_png(b_s, b_p, width=cw)
        bim = Image.open(b_p).convert("RGBA")
        board.paste(bim, (x, sy), bim)
        b_s.unlink(missing_ok=True)
        b_p.unlink(missing_ok=True)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    board.save(out_png)
    return {
        "out_png": str(out_png),
        "bg_mode": bg_mode,
        "palettes": [{"id": p["id"], "name": p["name_zh"], "primary": p["primary"], "secondary": p["secondary"]} for p in palette_list],
        "size": [total_w, total_h],
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="0-credit Step 6 Color System 3-up preview board.")
    ap.add_argument("--svg", default="", help="已有定稿矢量 SVG（独立重着色模式）")
    ap.add_argument("--brand", default="", help="组合模式：品牌名")
    ap.add_argument("--en", default="")
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--style", default="minimal_negative_space")
    ap.add_argument("--font", default="")
    ap.add_argument("--layout", default="stacked")
    ap.add_argument("--mark", default="")
    ap.add_argument("--mark-svg", default="")
    ap.add_argument("--seal", default="")
    ap.add_argument("--year", default="")
    ap.add_argument("--palettes", default="", help="逗号分隔的内置配色 ID（如 ink_vermilion,forest_gold,cobalt_pulse）")
    ap.add_argument("--custom", action="append", default=[], help="自定义配色：'名称:#主色:#辅色[:#点缀[:#底色]]'（可重复 1-3 次）")
    ap.add_argument("--bg-mode", choices=["light", "dark"], default="light")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    if not args.svg and not args.brand:
        ap.error("请至少提供 --svg 或 --brand")

    pals_db = get_palettes()
    chosen: list[dict[str, Any]] = []
    if args.custom:
        for i, spec in enumerate(args.custom[:3]):
            chosen.append(_parse_custom_palette(spec, i))
    elif args.palettes:
        for pid in [x.strip() for x in args.palettes.split(",") if x.strip()][:3]:
            chosen.append(resolve_palette(pid))
    else:
        default_ids = ["ink_vermilion", "emerald_brass", "cobalt_pulse"] if args.bg_mode == "light" else ["obsidian_gold", "cobalt_pulse", "emerald_brass"]
        for pid in default_ids:
            if pid in pals_db:
                chosen.append(resolve_palette(pid))

    res = build_palette_preview(
        out_png=Path(args.out),
        palette_list=chosen,
        bg_mode=args.bg_mode,
        brand=args.brand,
        en_name=args.en,
        subtitle=args.subtitle,
        style_id=args.style,
        font_id=args.font or None,
        layout_id=args.layout,
        mark_id=args.mark or None,
        mark_svg=args.mark_svg or None,
        standalone_svg=args.svg or None,
        seal=args.seal,
        year=args.year,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
