#!/usr/bin/env python3
"""Build a sleek agency-grade Creative Proposal Board (1x3 or 2x2) comparing divergent AI concepts!"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import get_font_pairings, xml_escape
from _font_outline import layout_text_to_paths
from _raster_render import render_svg_to_png

try:
    from PIL import Image, ImageDraw, ImageOps

    HAS_PIL = True
except Exception:
    HAS_PIL = False


def build_proposal_board(
    brand: str,
    subtitle: str,
    items: list[dict],
    out_png: Path,
) -> dict:
    """Create a polished 1920x960 dark-header agency comparison board from 2-4 concept PNGs."""
    if not HAS_PIL:
        raise RuntimeError("需要 pillow")

    n = max(1, min(4, len(items)))
    cw = 580 if n <= 3 else 430
    gap = 36
    pad_x = 56
    total_w = pad_x * 2 + n * cw + (n - 1) * gap
    total_h = 980

    board = Image.new("RGB", (total_w, total_h), (244, 241, 235))
    draw = ImageDraw.Draw(board)

    # Top refined header bar
    draw.rectangle((pad_x, 52, total_w - pad_x, 56), fill=(26, 25, 23))

    # Render crisp Chinese header via SVG + resvg_py (zero blurry PIL default bitmap font!)
    pairing = get_font_pairings()["editorial_cn"]
    sub_res = layout_text_to_paths(subtitle or "概念发散对比板", 20, total_w - pad_x, 96, "#6D6A63", pairing, role="sub", align="end", max_width=int(total_w * 0.38))
    title_max_w = max(240.0, (total_w - 2 * pad_x) - sub_res["width"] - 48.0)
    hdr_svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_w} 150" width="{total_w}" height="150">'
        + "".join(layout_text_to_paths("CREATIVE DIRECTION  ·  THREE DIVERGENT CONCEPTS", 18, pad_x, 42, "#A8844F", pairing, role="en", align="start", tracking_em=0.20)["paths"])
        + "".join(layout_text_to_paths(f"{brand}  —  品牌标志概念提案", 46, pad_x, 102, "#1A1917", pairing, role="title", align="start", max_width=title_max_w)["paths"])
        + "".join(sub_res["paths"])
        + "</svg>"
    )
    tmp_hdr_svg = out_png.with_suffix(".hdr.svg")
    tmp_hdr_png = out_png.with_suffix(".hdr.png")
    tmp_hdr_svg.write_text(hdr_svg, encoding="utf-8")
    render_svg_to_png(tmp_hdr_svg, tmp_hdr_png, width=total_w)
    hdr_im = Image.open(tmp_hdr_png).convert("RGBA")
    board.paste(hdr_im, (0, 62), hdr_im)
    tmp_hdr_svg.unlink(missing_ok=True)
    tmp_hdr_png.unlink(missing_ok=True)

    # Concept cards
    for idx, item in enumerate(items[:n]):
        x = pad_x + idx * (cw + gap)
        y = 228
        img_p = Path(item["path"])
        label = item.get("label", f"CONCEPT 0{idx+1}")
        rhetoric = item.get("rhetoric", "")
        note = item.get("note", "")

        # Crisp white card hosting the main concept artwork
        card_h = cw
        draw.rounded_rectangle((x, y, x + cw, y + card_h), radius=20, fill=(255, 255, 255), outline=(224, 220, 212), width=2)
        if img_p.exists():
            im = Image.open(img_p).convert("RGB")
            im.thumbnail((cw - 28, card_h - 28), Image.Resampling.LANCZOS)
            board.paste(im, (x + (cw - im.width) // 2, y + (card_h - im.height) // 2))

            # Miniature B&W thumbnail check + 48px avatar check underneath!
            mono = ImageOps.grayscale(im).point(lambda p: 0 if p < 165 else 255).convert("RGB")
            mono.thumbnail((92, 92), Image.Resampling.LANCZOS)
            draw.rounded_rectangle((x, y + card_h + 18, x + 108, y + card_h + 126), radius=12, fill=(255, 255, 255), outline=(220, 216, 208), width=1)
            board.paste(mono, (x + (108 - mono.width) // 2, y + card_h + 18 + (108 - mono.height) // 2))

        # Crisp Chinese label strip beside mono thumbnail
        lbl_w = cw - 124
        lbl_svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {lbl_w} 112" width="{lbl_w}" height="112">'
            + "".join(layout_text_to_paths(f"0{idx+1}  /  {label}", 22, 0, 28, "#1A1917", pairing, role="title", align="start", max_width=lbl_w)["paths"])
            + "".join(layout_text_to_paths(rhetoric, 17, 0, 62, "#A8844F", pairing, role="sub", align="start", max_width=lbl_w)["paths"])
            + "".join(layout_text_to_paths(note or "下方左侧为黑白单色缩放测试", 14, 0, 92, "#7A766E", pairing, role="sub", align="start", max_width=lbl_w)["paths"])
            + "</svg>"
        )
        t_s = out_png.with_suffix(f".l{idx}.svg")
        t_p = out_png.with_suffix(f".l{idx}.png")
        t_s.write_text(lbl_svg, encoding="utf-8")
        render_svg_to_png(t_s, t_p, width=lbl_w)
        lim = Image.open(t_p).convert("RGBA")
        board.paste(lim, (x + 124, y + card_h + 22), lim)
        t_s.unlink(missing_ok=True)
        t_p.unlink(missing_ok=True)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    board.save(out_png)
    return {"out_png": str(out_png), "mode": "strip", "count": n, "size": [total_w, total_h]}


def build_grid2x2_board(
    brand: str,
    subtitle: str,
    items: list[dict],
    out_png: Path,
) -> dict:
    """BBKT-logo Step 3 style: crisp 2x2 client board with orange A/B/C/D badges + cream caption pills.

    Supports effortless single-slot re-roll: replace just item A's path and re-run in <0.5s!
    """
    if not HAS_PIL:
        raise RuntimeError("需要 pillow")

    cw, ch = 560, 560
    gap_x, gap_y = 32, 32
    pad_x = 56
    hdr_h = 152 if brand else 48
    total_w = pad_x * 2 + 2 * cw + gap_x
    total_h = hdr_h + 2 * ch + gap_y + 56

    board = Image.new("RGB", (total_w, total_h), (238, 236, 232))
    draw = ImageDraw.Draw(board)
    pairing = get_font_pairings()["editorial_cn"]

    if brand:
        draw.rectangle((pad_x, 38, total_w - pad_x, 42), fill=(26, 25, 23))
        sub_res = layout_text_to_paths(subtitle or "支持单格定标重绘", 18, total_w - pad_x, 74, "#6D6A63", pairing, role="sub", align="end", max_width=int(total_w * 0.40))
        title_max_w = max(260.0, (total_w - 2 * pad_x) - sub_res["width"] - 44.0)
        hdr_svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_w} 104" width="{total_w}" height="104">'
            + "".join(layout_text_to_paths("STEP 03  ·  GRAPHIC PROPOSALS  ·  PICK OR RE-ROLL ANY SINGLE SLOT", 15, pad_x, 26, "#E86A17", pairing, role="en", align="start", tracking_em=0.16)["paths"])
            + "".join(layout_text_to_paths(f"{brand}  —  四选一图形提案板", 38, pad_x, 78, "#1A1917", pairing, role="title", align="start", max_width=title_max_w)["paths"])
            + "".join(sub_res["paths"])
            + "</svg>"
        )
        t_s, t_p = out_png.with_suffix(".ghdr.svg"), out_png.with_suffix(".ghdr.png")
        t_s.write_text(hdr_svg, encoding="utf-8")
        render_svg_to_png(t_s, t_p, width=total_w)
        him = Image.open(t_p).convert("RGBA")
        board.paste(him, (0, 46), him)
        t_s.unlink(missing_ok=True)
        t_p.unlink(missing_ok=True)

    letters = ["A", "B", "C", "D"]
    for idx, item in enumerate(items[:4]):
        row, col = divmod(idx, 2)
        x = pad_x + col * (cw + gap_x)
        y = hdr_h + row * (ch + gap_y)
        img_p = Path(item["path"])
        label = (item.get("label") or "").strip()
        rhetoric = (item.get("rhetoric") or "").strip()
        caption = f"{label}  |  {rhetoric}" if (label and rhetoric) else (label or rhetoric or f"方案 {letters[idx]}")

        # White card frame
        draw.rounded_rectangle((x, y, x + cw, y + ch), radius=22, fill=(255, 255, 255), outline=(222, 219, 212), width=2)

        # Artwork centered inside upper area
        art_top, art_h = y + 30, ch - 110
        if img_p.exists():
            im = Image.open(img_p).convert("RGBA")
            im.thumbnail((cw - 88, art_h), Image.Resampling.LANCZOS)
            board.paste(im, (x + (cw - im.width) // 2, art_top + (art_h - im.height) // 2), im)

        # Bright orange circular A/B/C/D corner badge
        bx, by, br = x + 36, y + 36, 20
        draw.ellipse((bx - br, by - br, bx + br, by + br), fill=(238, 102, 22))
        b_svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40" width="40" height="40">'
            + "".join(layout_text_to_paths(letters[idx], 22, 20, 28, "#FFFFFF", pairing, role="en", align="middle")["paths"])
            + "</svg>"
        )
        bs, bp = out_png.with_suffix(f".ab{idx}.svg"), out_png.with_suffix(f".ab{idx}.png")
        bs.write_text(b_svg, encoding="utf-8")
        render_svg_to_png(bs, bp, width=40)
        bim = Image.open(bp).convert("RGBA")
        board.paste(bim, (bx - br, by - br), bim)
        bs.unlink(missing_ok=True)
        bp.unlink(missing_ok=True)

        # Cream bottom caption pill
        px1, py1, px2, py2 = x + 28, y + ch - 62, x + cw - 28, y + ch - 20
        draw.rounded_rectangle((px1, py1, px2, py2), radius=10, fill=(252, 241, 229), outline=(242, 214, 186), width=1)
        cap_w = px2 - px1 - 24
        cap_svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cap_w} 40" width="{cap_w}" height="40">'
            + "".join(layout_text_to_paths(caption, 16, cap_w / 2, 26, "#8F4A18", pairing, role="sub", align="middle", max_width=cap_w)["paths"])
            + "</svg>"
        )
        cs, cp = out_png.with_suffix(f".cap{idx}.svg"), out_png.with_suffix(f".cap{idx}.png")
        cs.write_text(cap_svg, encoding="utf-8")
        render_svg_to_png(cs, cp, width=cap_w)
        cim = Image.open(cp).convert("RGBA")
        board.paste(cim, (px1 + 12, py1 + 1), cim)
        cs.unlink(missing_ok=True)
        cp.unlink(missing_ok=True)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    board.save(out_png)
    return {"out_png": str(out_png), "mode": "grid2x2", "count": min(4, len(items)), "size": [total_w, total_h]}


def main() -> None:
    ap = argparse.ArgumentParser(description="Build 1x3 editorial strip or BBKT-style 2x2 A/B/C/D Proposal Board.")
    ap.add_argument("--brand", required=True)
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--item", action="append", required=True, help="格式: path|label|rhetoric|note")
    ap.add_argument("--grid2x2", action="store_true", help="输出 BBKT 风格 2×2 橙标 A/B/C/D 四宫格提案板（支持单格重绘替换）")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    parsed = []
    for raw in args.item:
        parts = raw.split("|")
        parsed.append({
            "path": parts[0],
            "label": parts[1] if len(parts) > 1 else "",
            "rhetoric": parts[2] if len(parts) > 2 else "",
            "note": parts[3] if len(parts) > 3 else "",
        })
    if args.grid2x2:
        res = build_grid2x2_board(args.brand, args.subtitle, parsed, Path(args.out))
    else:
        res = build_proposal_board(args.brand, args.subtitle, parsed, Path(args.out))
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
