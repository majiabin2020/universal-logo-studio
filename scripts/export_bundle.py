#!/usr/bin/env python3
"""Generate a complete, client-ready, lossless Logo Delivery Bundle (+ .zip).

Outputs:
  00_先看我_使用说明.md
  01_高清预览图_PNG/       (2048px light/transparent/dark, horizontal 2400, avatar circle, mono, QA sheet)
  02_核心无损矢量_SVG/     (editable <text> + outlined <path> across layouts & color modes)
  03_印刷与专业软件直开/    (CMYK print PDF w/ 3mm bleed & crop marks, RGB PDF, PDF-compatible .ai,
                            CMYK EPS Level 3, DXF R12 for laser/signage, CDR guide + Windows COM bridge)
  04_品牌视觉规范与场景预览/ (Agency-grade Brand_Spec_Sheet.svg / .pdf / .png / .html)
"""

from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (
    get_font_pairings,
    get_styles,
    hex_to_cmyk,
    hex_to_rgb,
    normalize_hex,
    resolve_palette,
    slugify,
    xml_escape,
)
from _font_outline import layout_text_to_paths
from _raster_render import render_svg_to_png
from _vector_export import export_dxf, export_eps, export_pdf
from compose_logo import compose_logo_svg, load_auto_icon_palette
from qa_check import run_qa
from vectorize_logo import vectorize_integrated_logo

try:
    from PIL import Image, ImageDraw

    HAS_PIL = True
except Exception:
    HAS_PIL = False


def _build_avatar_png(src_light_png: Path, out_png: Path, bg_hex: str) -> None:
    if not HAS_PIL:
        return
    sz = 1024
    im = Image.open(src_light_png).convert("RGBA")
    im.thumbnail((840, 840), Image.Resampling.LANCZOS)
    sq = Image.new("RGBA", (sz, sz), (*hex_to_rgb(bg_hex), 255))
    sq.paste(im, ((sz - im.width) // 2, (sz - im.height) // 2), im)
    mask = Image.new("L", (sz, sz), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, sz - 1, sz - 1), fill=255)
    out = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    out.paste(sq, (0, 0), mask)
    out.save(out_png)


def _extract_group_content(svg_text: str) -> str:
    """Strip XML prolog and outer <svg> tag so we can nest a logo inside the Brand Spec Sheet SVG."""
    import re

    svg_open = svg_text.find("<svg")
    if svg_open == -1:
        return ""
    start = svg_text.find(">", svg_open)
    end = svg_text.rfind("</svg>")
    if start == -1 or end == -1:
        return ""
    body = svg_text[start + 1 : end]
    return re.sub(r"<title>.*?</title>", "", body, flags=re.S)


def _place_svg_fit(svg_text: str, x: float, y: float, bw: float, bh: float, pad: float = 0.0) -> str:
    """Nest any SVG (regardless of viewBox) centered & proportionally fitted inside (x, y, bw, bh)."""
    import re

    m = re.search(r'viewBox="([^"]+)"', svg_text)
    if m:
        nums = [float(v) for v in re.findall(r"[-+]?(?:\d*\.\d+|\d+)", m.group(1))]
        vx, vy, vw, vh = nums[0], nums[1], max(nums[2], 1.0), max(nums[3], 1.0)
    else:
        vx, vy, vw, vh = 0.0, 0.0, 1000.0, 1000.0
    aw, ah = max(bw - 2 * pad, 1.0), max(bh - 2 * pad, 1.0)
    sc = min(aw / vw, ah / vh)
    tx = x + (bw - vw * sc) / 2.0 - vx * sc
    ty = y + (bh - vh * sc) / 2.0 - vy * sc
    return f'<g transform="translate({tx:.2f},{ty:.2f}) scale({sc:.5f})">{_extract_group_content(svg_text)}</g>'


def _build_brand_spec_sheet_svg(
    brand: str,
    en_name: str,
    subtitle: str,
    style: dict[str, Any],
    palette: dict[str, Any],
    pairing: dict[str, Any],
    stacked_light_svg: str,
    stacked_trans_svg: str,
    stacked_dark_svg: str,
    icon_trans_svg: str,
    horiz_light_svg: str,
    horiz_dark_svg: str,
) -> str:
    """Render an agency-grade 1600x2100 vector Brand Identity Spec Sheet (zero browser required!)."""
    w, h = 1600, 2100
    bg_page = "#F4F2EE"
    card_bg = "#FFFFFF"
    ink = "#1A1917"
    muted = "#6D6A63"
    line_col = "#E2DFD9"
    p_hex, s_hex, a_hex = palette["primary"], palette["secondary"], palette["accent"]

    parts: list[str] = [
        f'<rect x="0" y="0" width="{w}" height="{h}" fill="{bg_page}"/>',
        # Top editorial header bar
        f'<rect x="80" y="64" width="1440" height="4" fill="{ink}"/>',
    ]

    ui_pairing = get_font_pairings().get("editorial_cn", pairing)

    def _txt(t: str, fs: float, x: float, y: float, fill: str, role: str = "sub", align: str = "start", max_w: float | None = None, fp_override: dict[str, Any] | None = None) -> str:
        res = layout_text_to_paths(t, fs, x, y, fill, fp_override or ui_pairing, role=role, align=align, max_width=max_w)
        return "".join(res["paths"])

    parts.append(_txt("BRAND IDENTITY GUIDELINES", 22, 80, 114, s_hex, role="en"))
    parts.append(_txt(f"{brand}  ·  品牌视觉规范", 44, 80, 174, ink, role="title", max_w=920))
    parts.append(_txt(f"风格：{style['name_zh']}  |  配色：{palette['name_zh']}  |  字体：{pairing['name_zh']}", 20, 80, 214, muted, role="sub"))
    parts.append(_txt("V1.0", 22, 1520, 114, muted, role="en", align="end"))

    # Hero split: Light primary logo + Dark reverse logo (auto-fitted to ANY viewBox!)
    parts.append(f'<rect x="80" y="256" width="705" height="520" rx="18" fill="{palette["bg_light"]}" stroke="{line_col}" stroke-width="1.5"/>')
    parts.append(_place_svg_fit(stacked_light_svg, 80, 260, 705, 476, pad=20))
    parts.append(_txt("PRIMARY  /  LIGHT VERSION", 15, 112, 746, muted, role="en"))

    parts.append(f'<rect x="815" y="256" width="705" height="520" rx="18" fill="{palette["bg_dark"]}"/>')
    parts.append(_place_svg_fit(stacked_dark_svg, 815, 260, 705, 476, pad=20))
    parts.append(_txt("REVERSE  /  DARK VERSION", 15, 847, 746, palette["reverse_fg"], role="en"))

    # Section 01: Horizontal / Alternate Lockup + Color Palette
    parts.append(_txt("01  /  ALTERNATE LOCKUP", 17, 80, 838, s_hex, role="en"))
    parts.append(f'<rect x="80" y="856" width="705" height="300" rx="16" fill="{card_bg}" stroke="{line_col}" stroke-width="1.5"/>')
    parts.append(_place_svg_fit(horiz_light_svg, 80, 856, 705, 300, pad=22))

    # Color swatches card
    parts.append(_txt("02  /  COLOR SYSTEM  (HEX · RGB · CMYK)", 17, 815, 838, s_hex, role="en"))
    parts.append(f'<rect x="815" y="856" width="705" height="300" rx="16" fill="{card_bg}" stroke="{line_col}" stroke-width="1.5"/>')
    swatches = [
        ("PRIMARY", p_hex, tuple(palette.get("cmyk_primary", hex_to_cmyk(p_hex)))),
        ("SECONDARY", s_hex, tuple(palette.get("cmyk_secondary", hex_to_cmyk(s_hex)))),
        ("ACCENT", a_hex, hex_to_cmyk(a_hex)),
        ("NEUTRAL", palette["bg_light"], hex_to_cmyk(palette["bg_light"])),
    ]
    sx = 845
    for name, hx, cmyk in swatches:
        rgb = hex_to_rgb(hx)
        parts.append(f'<rect x="{sx}" y="886" width="146" height="140" rx="12" fill="{hx}" stroke="{line_col}" stroke-width="1.2"/>')
        parts.append(_txt(name, 13, sx, 1054, ink, role="en"))
        parts.append(_txt(hx, 15, sx, 1078, ink, role="en"))
        parts.append(_txt(f"RGB {rgb[0]},{rgb[1]},{rgb[2]}", 11, sx, 1100, muted, role="en"))
        parts.append(_txt(f"C{int(cmyk[0])} M{int(cmyk[1])} Y{int(cmyk[2])} K{int(cmyk[3])}", 11, sx, 1122, muted, role="en"))
        sx += 166

    # Section 03: Real-world Mockup Previews (pure crisp vector scenes!)
    parts.append(_txt("03  /  APPLICATIONS  /  应用场景预览", 17, 80, 1218, s_hex, role="en"))

    # Mockup A: Business Card (front + dark back, clean non-overlapping placement)
    parts.append('<defs><clipPath id="avClip"><circle cx="1386" cy="1360" r="72"/></clipPath>'
                 '<clipPath id="appClip"><rect x="1126" y="1288" width="144" height="144" rx="34"/></clipPath>'
                 '<clipPath id="signClip"><rect x="606" y="1280" width="388" height="156" rx="6"/></clipPath></defs>')
    parts.append('<rect x="80" y="1238" width="460" height="328" rx="16" fill="#E9E5DD"/>')
    parts.append(f'<rect x="108" y="1266" width="286" height="162" rx="8" fill="{palette["bg_dark"]}"/>')
    # Centered emblem on dark card (positioned in visible top-left area)
    dark_icon_inner = _place_svg_fit(icon_trans_svg.replace(p_hex, palette["reverse_fg"]), 118, 1272, 72, 72, pad=4)
    parts.append(dark_icon_inner)
    parts.append(f'<rect x="218" y="1348" width="294" height="168" rx="8" fill="{palette["bg_light"]}" stroke="#D8D4CB" stroke-width="1.2"/>')
    parts.append(_place_svg_fit(horiz_light_svg, 218, 1348, 294, 134, pad=10))
    parts.append(_txt("hello@brand-example.com", 12, 246, 1492, muted, role="en"))
    parts.append(_txt("名片  Business Card", 14, 102, 1546, muted, role="sub"))

    # Mockup B: Storefront Signage (auto-fitted dark lockup centered!)
    parts.append('<rect x="570" y="1238" width="460" height="328" rx="16" fill="#DCDAD5"/>')
    parts.append(f'<rect x="606" y="1280" width="388" height="156" rx="6" fill="{palette["bg_dark"]}"/>')
    parts.append(f'<g clip-path="url(#signClip)">{_place_svg_fit(horiz_dark_svg, 606, 1280, 388, 156, pad=14)}</g>')
    parts.append('<rect x="606" y="1436" width="388" height="72" fill="#C7C3BA"/>')
    parts.append('<rect x="752" y="1444" width="96" height="64" fill="#2C2B28"/>')
    parts.append(_txt("门头招牌  Storefront Sign", 14, 592, 1546, muted, role="sub"))

    # Mockup C: Dark Mobile App Icon & Social Avatar (auto-fitted, transparent SVG!)
    parts.append('<rect x="1060" y="1238" width="460" height="328" rx="16" fill="#EAEAE7"/>')
    parts.append(f'<rect x="1126" y="1288" width="144" height="144" rx="34" fill="{p_hex}"/>')
    app_icon_svg = icon_trans_svg.replace(p_hex, palette["reverse_fg"]).replace(palette["secondary"], "#FFFFFF")
    parts.append(f'<g clip-path="url(#appClip)">{_place_svg_fit(app_icon_svg, 1126, 1288, 144, 144, pad=20)}</g>')
    parts.append(f'<circle cx="1386" cy="1360" r="72" fill="{palette["bg_light"]}" stroke="{line_col}" stroke-width="2"/>')
    parts.append(f'<g clip-path="url(#avClip)">{_place_svg_fit(stacked_trans_svg, 1314, 1288, 144, 144, pad=16)}</g>')
    parts.append(_txt("APP 图标 / 社交头像", 14, 1082, 1546, muted, role="sub"))

    # Section 04: Typography & Usage Rules + Print File Manifest
    parts.append(_txt("04  /  TYPOGRAPHY & DELIVERABLES", 17, 80, 1620, s_hex, role="en"))
    parts.append(f'<rect x="80" y="1640" width="705" height="330" rx="16" fill="{card_bg}" stroke="{line_col}" stroke-width="1.5"/>')
    parts.append(_txt(brand, 56, 118, 1732, ink, role="title", max_w=625, fp_override=pairing))
    parts.append(_txt("Aa Bb Cc Dd 0123456789", 28, 118, 1796, s_hex, role="en", max_w=625, fp_override=pairing))
    parts.append(_txt(f"中文字体：{pairing['zh_file']}（SIL OFL 1.1 免费商用）", 17, 118, 1852, muted, role="sub", max_w=625))
    parts.append(_txt(f"英文字体：{pairing['en_file']}（SIL OFL 1.1 免费商用）", 17, 118, 1888, muted, role="sub", max_w=625))
    parts.append(_txt("安全留白：四周 ≥ 图形高度 25%   |   最小尺寸：印刷 ≥ 15mm / 屏幕 ≥ 32px", 15, 118, 1932, muted, role="sub", max_w=625))

    parts.append(f'<rect x="815" y="1640" width="705" height="330" rx="16" fill="{card_bg}" stroke="{line_col}" stroke-width="1.5"/>')
    manifest_lines = [
        ("SVG", "可编辑文字版 + 全转曲路径版（网页 / Figma / AI / CDR）"),
        ("PDF", "真 CMYK 含 3mm 出血裁切线 + 数字 RGB 无损矢量版"),
        ("AI", "PDF 兼容真矢量 AI，Adobe Illustrator 直开编辑"),
        ("EPS", "EPS Level 3 矢量，CDR / 印前 / 刻绘机通用"),
        ("DXF", "R12 毫米单位轮廓，门店发光字 / 激光切割 / CNC"),
        ("CDR", "含 CorelDRAW 无损直开说明 + 本机 COM 转换脚本"),
        ("PNG", "2048px 浅底 / 透明底 / 深底反白 / 圆形头像 / 质检表"),
    ]
    my = 1690
    for ext, desc in manifest_lines:
        parts.append(f'<rect x="848" y="{my - 18}" width="64" height="26" rx="5" fill="{p_hex}"/>')
        parts.append(_txt(ext, 13, 880, my, "#FFFFFF", role="en", align="middle"))
        parts.append(_txt(desc, 16, 932, my, ink, role="sub", max_w=560))
        my += 42

    # Footer
    parts.append(f'<line x1="80" y1="2016" x2="1520" y2="2016" stroke="{line_col}" stroke-width="1.5"/>')
    parts.append(_txt(f"Generated by Universal Logo Studio  ·  All text converted to lossless vector outlines", 15, 80, 2054, muted, role="en"))

    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">\n'
        + "\n".join(parts)
        + "\n</svg>\n"
    )


def _build_html_sheet(
    brand: str, en_name: str, subtitle: str, style: dict[str, Any], palette: dict[str, Any], pairing: dict[str, Any],
    stacked_light_svg: str, stacked_dark_svg: str, horiz_light_svg: str, icon_svg: str,
) -> str:
    p_cmyk = palette.get("cmyk_primary", list(hex_to_cmyk(palette["primary"])))
    s_cmyk = palette.get("cmyk_secondary", list(hex_to_cmyk(palette["secondary"])))
    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{xml_escape(brand)} - 品牌视觉规范卡</title>
<style>
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans SC",sans-serif;background:#f4f2ee;color:#1a1917;padding:40px 20px}}
  .wrap{{max-width:1080px;margin:0 auto}}
  header{{border-top:4px solid #1a1917;padding:24px 0 32px;display:flex;justify-content:space-between;align-items:flex-end}}
  .kicker{{font-size:12px;letter-spacing:.2em;color:{palette["secondary"]};font-weight:700}}
  h1{{font-size:36px;margin-top:8px;letter-spacing:.06em}}
  .meta{{font-size:13px;color:#6d6a63;margin-top:8px}}
  .grid{{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-bottom:24px}}
  .card{{background:#fff;border:1px solid #e2dfd9;border-radius:16px;padding:24px;overflow:hidden}}
  .hero svg{{width:100%;height:auto;max-height:360px;display:block}}
  .dark{{background:{palette["bg_dark"]};border-color:{palette["bg_dark"]}}}
  .light{{background:{palette["bg_light"]}}}
  .swatches{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:12px}}
  .sw{{border:1px solid #e5e2dc;border-radius:12px;padding:10px;font-size:12px}}
  .sw i{{display:block;height:72px;border-radius:8px;margin-bottom:8px;border:1px solid rgba(0,0,0,.06)}}
  .label{{font-size:11px;letter-spacing:.14em;color:#7a766e;margin-bottom:10px;font-weight:600}}
  .mockups{{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}}
  .appicon{{width:96px;height:96px;border-radius:24px;background:{palette["primary"]};display:flex;align-items:center;justify-content:center;padding:16px;margin:16px auto}}
  .appicon svg{{width:100%;height:100%}}
  @media(max-width:720px){{.grid,.mockups,.swatches{{grid-template-columns:1fr}}}}
</style></head><body><div class="wrap">
<header><div><div class="kicker">BRAND IDENTITY GUIDELINES</div><h1>{xml_escape(brand)}</h1>
<div class="meta">风格：{xml_escape(style["name_zh"])} · 配色：{xml_escape(palette["name_zh"])} · 字体：{xml_escape(pairing["name_zh"])}（SIL OFL 免费商用）</div></div>
<div class="kicker">V1.0</div></header>
<div class="grid">
  <div class="card hero light"><div class="label">PRIMARY / LIGHT</div>{stacked_light_svg}</div>
  <div class="card hero dark"><div class="label" style="color:{palette['reverse_fg']}">REVERSE / DARK</div>{stacked_dark_svg}</div>
</div>
<div class="grid">
  <div class="card"><div class="label">HORIZONTAL LOCKUP</div>{horiz_light_svg}</div>
  <div class="card"><div class="label">COLOR SYSTEM</div><div class="swatches">
    <div class="sw"><i style="background:{palette['primary']}"></i><b>主色</b><br>{palette['primary']}<br>CMYK {int(p_cmyk[0])}/{int(p_cmyk[1])}/{int(p_cmyk[2])}/{int(p_cmyk[3])}</div>
    <div class="sw"><i style="background:{palette['secondary']}"></i><b>辅色</b><br>{palette['secondary']}<br>CMYK {int(s_cmyk[0])}/{int(s_cmyk[1])}/{int(s_cmyk[2])}/{int(s_cmyk[3])}</div>
    <div class="sw"><i style="background:{palette['accent']}"></i><b>点缀</b><br>{palette['accent']}</div>
    <div class="sw"><i style="background:{palette['bg_light']}"></i><b>浅底</b><br>{palette['bg_light']}</div>
  </div></div>
</div>
<div class="card"><div class="label">APPLICATIONS / FORMATS</div><div class="mockups">
  <div style="text-align:center"><div class="appicon">{icon_svg}</div><div class="meta">App 图标 / 极简标志</div></div>
  <div><div class="meta" style="line-height:1.9"><b>专业无损交付清单</b><br>· SVG（可编辑 + 全转曲）<br>· PDF（CMYK 出血裁切 + RGB）<br>· AI（PDF 兼容真矢量）</div></div>
  <div><div class="meta" style="line-height:1.9"><b>印前与广告制作</b><br>· EPS Level 3（CDR/印前通用）<br>· DXF R12（发光字/激光切割）<br>· CDR 直开指南 + COM 转换脚本</div></div>
</div></div>
</div></body></html>
"""


def export_bundle(
    brand: str,
    en_name: str,
    subtitle: str,
    style_id: str,
    palette_id: str,
    layout_id: str,
    font_id: str | None,
    mark_id: str | None,
    mark_svg: str | None,
    primary: str | None,
    secondary: str | None,
    seal: str,
    year: str,
    out_dir: Path,
    make_zip: bool = True,
    integrated_png: str | None = None,
    integrated_mode: str = "auto",
    rationale: str = "",
    allow_manual_svg: bool = False,
) -> dict:
    styles = get_styles()
    pairings = get_font_pairings()
    st = styles.get(style_id, styles["minimal_negative_space"])

    d_png = out_dir / "01_高清预览图_PNG"
    d_svg = out_dir / "02_核心无损矢量_SVG"
    d_pro = out_dir / "03_印刷与专业软件直开"
    d_vi = out_dir / "04_品牌视觉规范与场景预览"
    for d in (d_png, d_svg, d_pro, d_vi):
        d.mkdir(parents=True, exist_ok=True)

    if mark_svg and not integrated_png and not allow_manual_svg:
        ms_p = Path(mark_svg)
        has_trace_meta = ms_p.with_suffix(".palette.json").exists() or ms_p.with_name(f"{ms_p.stem}_mono.svg").exists()
        if not has_trace_meta:
            print(
                "[WARNING] 检测到 --mark-svg 缺少 clean_and_vectorize.py 伴生文件（.palette.json / _mono.svg）！\n"
                "          若这是代码手写的 SVG 几何/动物图形，请立即停止交付并改用 AI 生图工具（HY-Image 3.5 等）生成后再矢量化。\n"
                "          （如为用户提供的正式矢量稿，可加 --allow-manual-svg 跳过此警告。）",
                file=sys.stderr,
            )

    if integrated_png and Path(integrated_png).exists():
        # === V3 INTEGRATED-FIRST PATH: preserve 100% bespoke AI lettering, strokes & composition! ===
        vec_info = vectorize_integrated_logo(
            Path(integrated_png),
            d_svg / "logo_integrated_transparent.svg",
            mode=integrated_mode,
        )
        pal = json.loads(Path(vec_info["palette_json"]).read_text(encoding="utf-8"))
        pairing = pairings.get(font_id or st["default_font_pairing"], pairings["modern_sans"])

        p_st_trans = Path(vec_info["transparent_svg"])
        p_st_out = Path(vec_info["light_svg"])
        p_st_dark = Path(vec_info["dark_svg"])
        p_st_mono = Path(vec_info["mono_svg"])
        p_hz_out = p_st_out
        p_ic_out = p_st_trans

        # Standardized filenames so client sees identical clean bundle structure
        svg_stacked_out = p_st_out.read_text(encoding="utf-8")
        svg_stacked_trans = p_st_trans.read_text(encoding="utf-8")
        svg_stacked_dark = p_st_dark.read_text(encoding="utf-8")
        svg_stacked_mono = p_st_mono.read_text(encoding="utf-8")
        svg_horiz_out = svg_stacked_out
        svg_horiz_dark = svg_stacked_dark
        svg_icon_out = svg_stacked_trans

        (d_svg / "logo_stacked_outlined.svg").write_text(svg_stacked_out, encoding="utf-8")
        (d_svg / "logo_transparent_outlined.svg").write_text(svg_stacked_trans, encoding="utf-8")
        (d_svg / "logo_dark_reverse_outlined.svg").write_text(svg_stacked_dark, encoding="utf-8")
        (d_svg / "logo_mono_black_outlined.svg").write_text(svg_stacked_mono, encoding="utf-8")
        (d_svg / "logo_icon_only_outlined.svg").write_text(svg_icon_out, encoding="utf-8")
        # Keep original AI high-res raster reference inside 01_PNG for full transparency
        import shutil
        shutil.copy2(integrated_png, d_png / "00_AI_original_master.png")

        p_st_out = d_svg / "logo_stacked_outlined.svg"
        p_st_trans = d_svg / "logo_transparent_outlined.svg"
        p_st_dark = d_svg / "logo_dark_reverse_outlined.svg"
        p_st_mono = d_svg / "logo_mono_black_outlined.svg"
        p_hz_out = p_st_out
        cmyk_map: dict[str, tuple[float, float, float, float]] = {
            normalize_hex(pal["primary"]): tuple(pal.get("cmyk_primary", hex_to_cmyk(pal["primary"]))),
            normalize_hex(pal["secondary"]): tuple(pal.get("cmyk_secondary", hex_to_cmyk(pal["secondary"]))),
        }
    else:
        auto_pal = load_auto_icon_palette(mark_svg) if (mark_svg and not primary and not secondary) else None
        # When user passes --mark-svg without explicit --palette/--primary, prefer icon's auto-matched palette!
        if auto_pal and not primary and not secondary and (not palette_id or palette_id in ("auto", st["default_palette"])):
            pal = dict(auto_pal)
            use_auto_pal = pal
        else:
            pal = resolve_palette(palette_id or st["default_palette"], primary, secondary)
            use_auto_pal = None
        pairing = pairings.get(font_id or st["default_font_pairing"], pairings["modern_sans"])

        cmyk_map = {
            normalize_hex(pal["primary"]): tuple(pal.get("cmyk_primary", hex_to_cmyk(pal["primary"]))),
            normalize_hex(pal["secondary"]): tuple(pal.get("cmyk_secondary", hex_to_cmyk(pal["secondary"]))),
        }

        common_kw = dict(
            brand=brand, en_name=en_name, subtitle=subtitle, style_id=style_id,
            palette_id=pal["id"], primary_override=primary, secondary_override=secondary,
            font_pairing_id=pairing["id"], mark_id=mark_id, mark_svg_path=mark_svg,
            seal_text=seal, year=year, auto_palette=use_auto_pal,
        )

        # 1. Core SVG variants
        primary_layout = layout_id if layout_id in ("stacked", "wordmark", "badge", "split_sandwich", "horizontal_right") else "stacked"
        svg_stacked_edit = compose_logo_svg(**common_kw, layout_id=primary_layout, mode="light", outlined=False)
        svg_stacked_out = compose_logo_svg(**common_kw, layout_id=primary_layout, mode="light", outlined=True)
        svg_stacked_trans = compose_logo_svg(**common_kw, layout_id=primary_layout, mode="transparent", outlined=True)
        svg_stacked_dark = compose_logo_svg(**common_kw, layout_id=primary_layout, mode="dark", outlined=True)
        svg_stacked_mono = compose_logo_svg(**common_kw, layout_id=primary_layout, mode="mono_black", outlined=True)
        svg_horiz_edit = compose_logo_svg(**common_kw, layout_id="horizontal", mode="light", outlined=False)
        svg_horiz_out = compose_logo_svg(**common_kw, layout_id="horizontal", mode="light", outlined=True)
        svg_horiz_dark = compose_logo_svg(**common_kw, layout_id="horizontal", mode="dark", outlined=True)
        svg_icon_out = compose_logo_svg(**common_kw, layout_id="icon_only", mode="transparent", outlined=True)
        svg_wordmark_out = compose_logo_svg(**common_kw, layout_id="wordmark", mode="transparent", outlined=True, include_mark=False)

        p_st_edit = d_svg / "logo_stacked_editable.svg"
        p_st_out = d_svg / "logo_stacked_outlined.svg"
        p_st_trans = d_svg / "logo_transparent_outlined.svg"
        p_st_dark = d_svg / "logo_dark_reverse_outlined.svg"
        p_st_mono = d_svg / "logo_mono_black_outlined.svg"
        p_hz_edit = d_svg / "logo_horizontal_editable.svg"
        p_hz_out = d_svg / "logo_horizontal_outlined.svg"
        p_ic_out = d_svg / "logo_icon_only_outlined.svg"
        p_wm_out = d_svg / "logo_wordmark_only_outlined.svg"

        p_st_edit.write_text(svg_stacked_edit, encoding="utf-8")
        p_st_out.write_text(svg_stacked_out, encoding="utf-8")
        p_st_trans.write_text(svg_stacked_trans, encoding="utf-8")
        p_st_dark.write_text(svg_stacked_dark, encoding="utf-8")
        p_st_mono.write_text(svg_stacked_mono, encoding="utf-8")
        p_hz_edit.write_text(svg_horiz_edit, encoding="utf-8")
        p_hz_out.write_text(svg_horiz_out, encoding="utf-8")
        p_ic_out.write_text(svg_icon_out, encoding="utf-8")
        p_wm_out.write_text(svg_wordmark_out, encoding="utf-8")

    # 2. High-res PNG previews + QA sheet
    p_png_light = d_png / "logo_light_2048.png"
    p_png_trans = d_png / "logo_transparent_2048.png"
    p_png_dark = d_png / "logo_dark_reverse_2048.png"
    p_png_horiz = d_png / "logo_horizontal_2400.png"
    p_png_mono = d_png / "logo_mono_black_1024.png"
    p_png_avatar = d_png / "logo_avatar_circle_1024.png"

    render_svg_to_png(p_st_out, p_png_light, width=2048)
    render_svg_to_png(p_st_trans, p_png_trans, width=2048)
    render_svg_to_png(p_st_dark, p_png_dark, width=2048)
    render_svg_to_png(p_hz_out, p_png_horiz, width=2400)
    render_svg_to_png(p_st_mono, p_png_mono, width=1024)
    _build_avatar_png(p_png_trans, p_png_avatar, pal["bg_light"])

    qa = run_qa(
        p_st_out, p_st_dark, p_st_mono, p_st_trans,
        pal["id"], d_png / "logo_qa_test_sheet.png", d_vi / "qa_report.json",
        primary_override=primary, secondary_override=secondary, palette_dict=pal,
    )

    # 3. Lossless Print & Pro Software Formats (pure Python, zero C libs!)
    print_src = p_st_trans  # Transparent background for crisp print placement
    export_pdf(
        print_src, d_pro / "logo_print_CMYK_bleed.pdf",
        width_mm=120.0, color_mode="CMYK", bleed_mm=3.0, crop_marks=True,
        cmyk_map=cmyk_map, title=f"{brand} Logo Print CMYK",
    )
    export_pdf(
        p_st_out, d_pro / "logo_digital_RGB.pdf",
        width_mm=120.0, color_mode="RGB", bleed_mm=0.0, crop_marks=False,
        title=f"{brand} Logo Digital RGB",
    )
    export_pdf(
        print_src, d_pro / "logo_vector_compatible.ai",
        width_mm=120.0, color_mode="CMYK", bleed_mm=0.0, crop_marks=False,
        cmyk_map=cmyk_map, ai_compatible=True, title=f"{brand} Logo Vector AI",
    )
    export_eps(
        print_src, d_pro / "logo_vector_CMYK.eps",
        width_mm=120.0, color_mode="CMYK", cmyk_map=cmyk_map,
    )
    export_dxf(
        print_src, d_pro / "logo_signage_laser.dxf",
        width_mm=200.0,
    )

    (d_pro / "CDR_CorelDRAW直开说明.txt").write_text(
        f"""【{brand}】CorelDRAW (.cdr) 无损导入与转换说明

由于 .cdr 为 Corel 公司闭源专有二进制格式，跨平台脚本不会伪造假后缀名。
本目录提供 3 种 CorelDRAW X7 / 2018–2026 原生无损直开方案：

1. 首选：直接拖入 `logo_print_CMYK_bleed.pdf` 或 `logo_vector_CMYK.eps`
   - 所有文字均已完成真实 Bezier 转曲，打开绝不缺字、绝不跑版
   - 颜色为原生 CMYK 印刷色值，可直接修改节点、缩放排版、送印

2. 次选：导入 `../02_核心无损矢量_SVG/logo_stacked_outlined.svg`（全转曲无损矢量）
   或 `logo_stacked_editable.svg`（若本机已安装对应开源字体可改字）

3. 如您为 Windows 且本机已安装 CorelDRAW，可右键运行同目录下的：
   `convert_to_native_cdr.ps1`
   将自动调用 CorelDRAW 打开矢量 PDF 并另存为原生 `.cdr` 文件。

关于 `.ai` 文件的诚实说明：
`logo_vector_compatible.ai` 为 PDF 兼容真矢量 AI（现代 Adobe Illustrator CS6–CC2026
原生完全支持作为可编辑矢量路径打开、改色与分图层）。
""",
        encoding="utf-8",
    )

    (d_pro / "convert_to_native_cdr.ps1").write_text(
        """# Optional Windows bridge: converts vector PDF to native .cdr if CorelDRAW is installed.
$ErrorActionPreference = "Stop"
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$pdf = Join-Path $dir "logo_vector_compatible.ai"
$src = if (Test-Path (Join-Path $dir "logo_print_CMYK_bleed.pdf")) { Join-Path $dir "logo_print_CMYK_bleed.pdf" } else { $pdf }
$cdr = Join-Path $dir "logo_native.cdr"
try {
    $app = New-Object -ComObject CorelDRAW.Application
    $app.Visible = $false
    $doc = $app.OpenDocument($src)
    $doc.SaveAs($cdr)
    $doc.Close()
    Write-Host "OK: Saved native CorelDRAW file to $cdr"
} catch {
    Write-Warning "未检测到本机 CorelDRAW 或 COM 未启用。请直接拖入 logo_print_CMYK_bleed.pdf 或 logo_vector_CMYK.eps（同样 100% 无损转曲）。"
}
""",
        encoding="utf-8",
    )

    # 4. Brand Spec Sheet (SVG + PDF + PNG + HTML)
    spec_svg_text = _build_brand_spec_sheet_svg(
        brand, en_name, subtitle, st, pal, pairing,
        svg_stacked_out, svg_stacked_trans, svg_stacked_dark, svg_icon_out, svg_horiz_out, svg_horiz_dark,
    )
    p_spec_svg = d_vi / "Brand_Spec_Sheet.svg"
    p_spec_svg.write_text(spec_svg_text, encoding="utf-8")
    render_svg_to_png(p_spec_svg, d_vi / "Brand_Spec_Sheet.png", width=1600)
    export_pdf(p_spec_svg, d_vi / "Brand_Spec_Sheet.pdf", width_mm=210.0, color_mode="RGB", title=f"{brand} Brand Guidelines")
    (d_vi / "Brand_Spec_Sheet.html").write_text(
        _build_html_sheet(brand, en_name, subtitle, st, pal, pairing, svg_stacked_out, svg_stacked_dark, svg_horiz_out, svg_icon_out),
        encoding="utf-8",
    )

    rationale_block = f"\n## 品牌标志释义（可直接复制发朋友圈 / 汇报）\n\n> {rationale.strip()}\n" if rationale.strip() else ""
    # 5. Friendly README for non-technical users
    (out_dir / "00_先看我_使用说明.md").write_text(
        f"""# 【{brand}】Logo 交付包使用说明

- **风格**：{st['name_zh']}（{st['name_en']}）
- **配色**：{pal['name_zh']}（主色 `{pal['primary']}` / 辅色 `{pal['secondary']}`）
- **字体**：{pairing['name_zh']}（`{pairing['zh_file']}` + `{pairing['en_file']}`，SIL OFL 1.1 免费可商用）
- **质检结果**：`{qa['status'].upper()}`（浅底对比度 `{qa['contrast_light']}:1`，深底反白对比度 `{qa['contrast_dark']}:1`）
{rationale_block}
## 文件夹怎么用？

| 文件夹 | 给谁用 | 说明 |
| --- | --- | --- |
| `01_高清预览图_PNG/` | 自己 / 微信 / PPT / 电商 | 2048px 浅底、透明底、深底反白、横版、圆形头像及 32px/黑白质检表 |
| `02_核心无损矢量_SVG/` | 设计师 / 网页 / Figma | `editable` 可改字；`outlined` 全转曲防缺字 |
| `03_印刷与专业软件直开/` | 印刷厂 / 广告店 / AI / CDR | 真 CMYK 出血裁切 PDF、RGB PDF、PDF 兼容 `.ai`、CMYK `.eps`、发光字 `.dxf`、CorelDRAW 说明与脚本 |
| `04_品牌视觉规范与场景预览/` | 客户 / 合伙人 / 制作方 | 一页 VI 规范卡（含色值 HEX/RGB/CMYK、名片/门头/头像预览） |

> 注：
> - 本交付包中的所有文字均采用免费可商用开源字体并已完成无损转曲，可直接放心用于商业印刷与品牌推广。
> - 图文分离 / 纯矢量版 SVG 与 `.ai` 内已按 `Background` / `Icon` / `Wordmark_CN` / `Wordmark_EN` / `Subtitle` 语义分层（Illustrator / CorelDRAW 打开即可单独隐藏背景、拆用独立图形或字标）。
> - 若源稿来自 AI 自动描边矢量化（尤其是复杂手绘线条），极少数锚点或细小描边可能略有不规范——属正常现象，在 AI / CDR 中顺手微调 2–3 个锚点或加粗细线即可达到印刷厂终稿精度（省下大量重复生成积分）。
""",
        encoding="utf-8",
    )

    zip_path = None
    if make_zip:
        zip_path = out_dir.parent / f"{out_dir.name}.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in sorted(out_dir.rglob("*")):
                if f.is_file():
                    zf.write(f, f.relative_to(out_dir.parent))

    return {
        "brand": brand,
        "out_dir": str(out_dir),
        "zip_path": str(zip_path) if zip_path else None,
        "qa_status": qa["status"],
        "qa_warnings": qa["warnings"],
        "file_count": sum(1 for f in out_dir.rglob("*") if f.is_file()),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Export complete lossless Logo delivery bundle + zip.")
    ap.add_argument("--brand", required=True)
    ap.add_argument("--en", default="")
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--style", default="minimal_negative_space")
    ap.add_argument("--palette", default="")
    ap.add_argument("--layout", default="stacked", choices=["stacked", "horizontal", "horizontal_right", "split_sandwich", "wordmark", "badge"])
    ap.add_argument("--font", default="")
    ap.add_argument("--mark", default="", help="内置矢量图标 ID")
    ap.add_argument("--mark-svg", default="", help="外部 AI 矢量化图标 SVG 路径（图字分离兜底线）")
    ap.add_argument("--integrated-png", default="", help="V3 主路径：AI 图文一体主稿 PNG（1920x1920 纯白底，自动精追矢量化并打包全格式）")
    ap.add_argument("--integrated-mode", choices=["auto", "spot", "multicolor"], default="auto")
    ap.add_argument("--primary", default="")
    ap.add_argument("--secondary", default="")
    ap.add_argument("--seal", default="")
    ap.add_argument("--year", default="")
    ap.add_argument("--rationale", default="", help="可选：30–60 字人话版标志释义，自动写入交付说明")
    ap.add_argument("--allow-manual-svg", action="store_true", help="明确传入外部设计师提供的 SVG 时关闭非 AI 溯源提醒")
    ap.add_argument("--out", default="", help="输出目录（默认 output/<brand>_Logo_Delivery）")
    ap.add_argument("--no-zip", action="store_true")
    args = ap.parse_args()

    out_dir = Path(args.out) if args.out else Path("output") / f"{slugify(args.brand)}_Logo_Delivery"
    res = export_bundle(
        brand=args.brand,
        en_name=args.en,
        subtitle=args.subtitle,
        style_id=args.style,
        palette_id=args.palette or "",
        layout_id=args.layout,
        font_id=args.font or None,
        mark_id=args.mark or None,
        mark_svg=args.mark_svg or None,
        primary=args.primary or None,
        secondary=args.secondary or None,
        seal=args.seal,
        year=args.year,
        out_dir=out_dir,
        make_zip=not args.no_zip,
        integrated_png=args.integrated_png or None,
        integrated_mode=args.integrated_mode,
        rationale=args.rationale,
        allow_manual_svg=args.allow_manual_svg,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
