#!/usr/bin/env python3
"""Compose vector logo SVGs (BOTH editable <text> version AND fully outlined <path> version).

Supports:
  - Procedural geometric/luxury/brand marks (`vector_marks.py`)
  - AI-generated & vectorized icon SVGs (`--mark-svg path/to/icon_clean.svg`)
  - Commercial-free SIL OFL font pairings (`fonts.json`)
  - 5 layouts: stacked, horizontal, wordmark, badge, icon_only
  - 5 color modes: light, dark, mono_black, mono_white, transparent
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (
    contrast_ratio,
    derive_monogram_letters,
    get_font_pairings,
    get_layouts,
    get_styles,
    resolve_palette,
    xml_escape,
)
from _font_outline import layout_text_to_paths
from vector_marks import render_mark


def _extract_svg_fragment(
    svg_path: Path,
    mono_override: str | None = None,
    dark_bg: str | None = None,
    reverse_fg: str = "#F5F5F5",
) -> tuple[str, tuple[float, float, float, float]]:
    """Extract inner markup + viewBox (vx, vy, vw, vh) from an external SVG file."""
    tree = ET.parse(str(svg_path))
    root = tree.getroot()
    vb = root.get("viewBox")
    if vb:
        nums = [float(v) for v in re.findall(r"[-+]?(?:\d*\.\d+|\d+)", vb)]
        vx, vy, vw, vh = nums[0], nums[1], nums[2], nums[3]
    else:
        vx, vy = 0.0, 0.0
        vw = float(re.sub(r"[a-zA-Z%]+", "", root.get("width", "200")) or 200)
        vh = float(re.sub(r"[a-zA-Z%]+", "", root.get("height", "200")) or 200)

    def _remap_color(val: str) -> str:
        low = val.strip().lower()
        if low in ("none", "transparent"):
            return val
        if mono_override:
            if low in ("#fff", "#ffffff", "white"):
                return val
            return mono_override
        if dark_bg and low.startswith("#"):
            hx = low if len(low) == 7 else ("#" + "".join(c * 2 for c in low[1:]))
            if len(hx) == 7 and all(c in "0123456789abcdef" for c in hx[1:]):
                if contrast_ratio(hx.upper(), dark_bg) < 2.6:
                    return reverse_fg
        return val

    # Strip XML namespaces for clean embedding
    for elem in root.iter():
        if "}" in elem.tag:
            elem.tag = elem.tag.split("}", 1)[1]
        if elem.get("fill"):
            elem.set("fill", _remap_color(elem.get("fill", "")))
        if elem.get("stroke"):
            elem.set("stroke", _remap_color(elem.get("stroke", "")))

    inner = "".join(ET.tostring(child, encoding="unicode") for child in root)
    return inner, (vx, vy, vw, vh)


def _compute_colors(palette: dict[str, Any], mode: str) -> dict[str, str]:
    if mode == "dark":
        # Guard against dark secondary colors (e.g. cobalt_pulse #0F172A) disappearing on bg_dark
        sec = palette["secondary"]
        if contrast_ratio(sec, palette["bg_dark"]) < 3.0:
            if contrast_ratio(palette["accent"], palette["bg_dark"]) >= 3.0:
                sec = palette["accent"]
            else:
                sec = palette["reverse_fg"]
        return {
            "bg": palette["bg_dark"],
            "primary": palette["reverse_fg"],
            "secondary": sec,
            "accent": palette["accent"],
            "title": palette["reverse_fg"],
            "sub": sec,
            "muted": "#B8B5AE",
            "divider": sec,
            "mark_cutout": palette["bg_dark"],
        }
    if mode == "mono_black":
        return {
            "bg": "#FFFFFF",
            "primary": "#111111",
            "secondary": "#111111",
            "accent": "#111111",
            "title": "#111111",
            "sub": "#111111",
            "muted": "#444444",
            "divider": "#111111",
            "mark_cutout": "#FFFFFF",
        }
    if mode == "mono_white":
        return {
            "bg": "transparent",
            "primary": "#FFFFFF",
            "secondary": "#FFFFFF",
            "accent": "#FFFFFF",
            "title": "#FFFFFF",
            "sub": "#FFFFFF",
            "muted": "#EAEAEA",
            "divider": "#FFFFFF",
            "mark_cutout": "#111111",
        }
    if mode == "transparent":
        return {
            "bg": "transparent",
            "primary": palette["primary"],
            "secondary": palette["secondary"],
            "accent": palette["accent"],
            "title": palette["text_dark"],
            "sub": palette["text_muted"],
            "muted": palette["text_muted"],
            "divider": palette["secondary"],
            "mark_cutout": "#FFFFFF",
        }
    # default: light
    return {
        "bg": palette["bg_light"],
        "primary": palette["primary"],
        "secondary": palette["secondary"],
        "accent": palette["accent"],
        "title": palette["text_dark"],
        "sub": palette["text_muted"],
        "muted": palette["text_muted"],
        "divider": palette["secondary"],
        "mark_cutout": palette["bg_light"],
    }


def _css_font_family(fallbacks: list[str]) -> str:
    return ", ".join(f"'{f}'" if " " in f else f for f in fallbacks)


CUTE_PLAYFUL_STYLES = {
    "minimal_character",
    "playful_symbol",
    "toy_character",
    "food_mascot_badge",
    "healing_handdrawn",
}


def load_auto_icon_palette(mark_svg_path: str | Path | None) -> dict[str, Any] | None:
    if not mark_svg_path:
        return None
    p = Path(mark_svg_path)
    pal_p = p.with_suffix(".palette.json")
    if pal_p.exists():
        try:
            return json.loads(pal_p.read_text(encoding="utf-8"))
        except Exception:
            return None
    return None


def _resolve_mono_companion(mark_svg_path: str | Path) -> Path:
    p = Path(mark_svg_path)
    mono = p.with_name(f"{p.stem}_mono.svg")
    return mono if mono.exists() else p


def compose_logo_svg(
    brand: str,
    en_name: str = "",
    subtitle: str = "",
    style_id: str = "minimal_negative_space",
    palette_id: str | None = None,
    primary_override: str | None = None,
    secondary_override: str | None = None,
    font_pairing_id: str | None = None,
    layout_id: str = "stacked",
    mark_id: str | None = None,
    mark_svg_path: str | Path | None = None,
    mode: str = "light",
    outlined: bool = True,
    seal_text: str = "",
    year: str = "",
    auto_palette: dict[str, Any] | None = None,
    include_mark: bool = True,
) -> str:
    styles = get_styles()
    layouts = get_layouts()
    pairings = get_font_pairings()

    st = styles.get(style_id, styles["minimal_negative_space"])
    lay = dict(layouts.get(layout_id, layouts["stacked"]))
    if auto_palette:
        palette = dict(auto_palette)
        if primary_override:
            palette["primary"] = primary_override
            palette["text_dark"] = primary_override
        if secondary_override:
            palette["secondary"] = secondary_override
    else:
        palette = resolve_palette(palette_id or st["default_palette"], primary_override, secondary_override)
    pairing = pairings.get(font_pairing_id or st["default_font_pairing"], pairings["modern_sans"])
    col = _compute_colors(palette, mode)
    mono_override = "#111111" if mode == "mono_black" else ("#FFFFFF" if mode == "mono_white" else None)
    is_cute_style = (style_id in CUTE_PLAYFUL_STYLES) and layout_id in ("stacked", "horizontal")
    title_stroke_em = float(pairing.get("title_stroke_em", 0.0)) if is_cute_style else 0.0

    w = float(lay["width"])
    h = float(lay["height"])
    parts: list[str] = []

    # Optional solid background (named layer for Illustrator / CDR)
    if col["bg"] != "transparent":
        parts.append(f'<g id="Background"><rect x="0" y="0" width="{w:.0f}" height="{h:.0f}" fill="{col["bg"]}"/></g>')

    # Optional badge outer double ring frame
    if lay.get("frame") == "double_circle":
        frame_items = [
            f'<circle cx="{w/2:.0f}" cy="{h/2:.0f}" r="{min(w,h)/2 - 46:.0f}" fill="none" stroke="{col["primary"]}" stroke-width="10"/>',
            f'<circle cx="{w/2:.0f}" cy="{h/2:.0f}" r="{min(w,h)/2 - 66:.0f}" fill="none" stroke="{col["secondary"]}" stroke-width="3"/>',
        ]
        if year:
            yr_res = layout_text_to_paths(
                f"EST. {year}", 20, w / 2, 134, col["secondary"], pairing, role="en", align="middle", max_width=240
            )
            frame_items.extend(yr_res["paths"])
        parts.append(f'<g id="Frame">{"".join(frame_items)}</g>')

    # Tune mark proportion for cute/playful styles (big expressive icon, tighter lockup!)
    mbox = dict(lay["mark_box"])
    if is_cute_style and layout_id == "stacked":
        mbox = {"cx": 500, "cy": 330, "size": 450}
    elif is_cute_style and layout_id == "horizontal":
        mbox = {"cx": 248, "cy": 240, "size": 300}

    # Icon mark (external AI-vectorized SVG or crisp procedural mark)
    if include_mark:
        msize = float(mbox["size"])
        mcx, mcy = float(mbox["cx"]), float(mbox["cy"])
        if mark_svg_path and Path(mark_svg_path).exists():
            eff_svg_path = _resolve_mono_companion(mark_svg_path) if mono_override else Path(mark_svg_path)
            frag, (vx, vy, vw, vh) = _extract_svg_fragment(
                eff_svg_path,
                mono_override=mono_override,
                dark_bg=palette["bg_dark"] if mode == "dark" else None,
                reverse_fg=palette["reverse_fg"],
            )
            sc = msize / max(vw, vh, 1.0)
            tx = mcx - (vx + vw / 2.0) * sc
            ty = mcy - (vy + vh / 2.0) * sc
            parts.append(f'<g id="Icon" transform="translate({tx:.2f},{ty:.2f}) scale({sc:.5f})">{frag}</g>')
        else:
            eff_mark = mark_id or st["default_vector_mark"]
            monogram = derive_monogram_letters(brand, en_name)
            frag = render_mark(
                eff_mark,
                primary=col["primary"],
                secondary=col["secondary"],
                accent=col["accent"],
                bg=col["mark_cutout"],
                monogram_letters=monogram,
                pairing=pairing,
            )
            sc = msize / 200.0
            tx = mcx - msize / 2.0
            ty = mcy - msize / 2.0
            parts.append(f'<g id="Icon" transform="translate({tx:.2f},{ty:.2f}) scale({sc:.5f})">{frag}</g>')

    # Wordmark + English + Subtitle (skipped for icon_only)
    if layout_id == "split_sandwich":
        # Flanking half-surrounding layout (e.g. "幻 [MARK] 狼" or "INF [MARK] IBU"!)
        clean_b = brand.strip()
        if len(clean_b) == 1:
            left_t, right_t = clean_b, ""
        elif len(clean_b) % 2 == 0:
            mid = len(clean_b) // 2
            left_t, right_t = clean_b[:mid], clean_b[mid:]
        else:
            mid = (len(clean_b) + 1) // 2
            left_t, right_t = clean_b[:mid], clean_b[mid:]
        la, ra = lay["left_anchor"], lay["right_anchor"]
        ea, sa = lay["en_anchor"], lay["sub_anchor"]
        max_side = 350.0
        if outlined:
            if left_t:
                lt_res = layout_text_to_paths(left_t, la["size"], la["x"], la["y"], col["title"], pairing, role="title", align="end", max_width=max_side, stroke_boost_em=title_stroke_em)
                parts.append(f'<g id="Wordmark_CN_Left">{"".join(lt_res["paths"])}</g>')
            if right_t:
                rt_res = layout_text_to_paths(right_t, ra["size"], ra["x"], ra["y"], col["title"], pairing, role="title", align="start", max_width=max_side, stroke_boost_em=title_stroke_em)
                parts.append(f'<g id="Wordmark_CN_Right">{"".join(rt_res["paths"])}</g>')
            if en_name.strip():
                e_res = layout_text_to_paths(en_name.strip().upper(), ea["size"], ea["x"], ea["y"], col["sub"], pairing, role="en", align="middle", max_width=920, tracking_em=0.22)
                parts.append(f'<g id="Wordmark_EN">{"".join(e_res["paths"])}</g>')
            if subtitle.strip():
                s_res = layout_text_to_paths(subtitle.strip(), sa["size"], sa["x"], sa["y"], col["muted"], pairing, role="sub", align="middle", max_width=920, tracking_em=0.18)
                parts.append(f'<g id="Subtitle">{"".join(s_res["paths"])}</g>')
        else:
            zh_fam = _css_font_family(pairing["os_fallback_zh"])
            en_fam = _css_font_family(pairing["os_fallback_en"])
            if left_t:
                parts.append(f'<text x="{la["x"]}" y="{la["y"]}" text-anchor="end" font-family="{xml_escape(zh_fam)}" font-size="{la["size"]}" font-weight="700" fill="{col["title"]}">{xml_escape(left_t)}</text>')
            if right_t:
                parts.append(f'<text x="{ra["x"]}" y="{ra["y"]}" text-anchor="start" font-family="{xml_escape(zh_fam)}" font-size="{ra["size"]}" font-weight="700" fill="{col["title"]}">{xml_escape(right_t)}</text>')
            if en_name.strip():
                parts.append(f'<text x="{ea["x"]}" y="{ea["y"]}" text-anchor="middle" font-family="{xml_escape(en_fam)}" font-size="{ea["size"]}" font-weight="600" letter-spacing="0.22em" fill="{col["sub"]}">{xml_escape(en_name.strip().upper())}</text>')
            if subtitle.strip():
                parts.append(f'<text x="{sa["x"]}" y="{sa["y"]}" text-anchor="middle" font-family="{xml_escape(zh_fam)}" font-size="{sa["size"]}" fill="{col["muted"]}">{xml_escape(subtitle.strip())}</text>')
    elif layout_id != "icon_only":
        ta = dict(lay["title_anchor"])
        if is_cute_style and layout_id == "stacked":
            ta = {"x": 500, "y": 672, "size": 124, "align": "middle"}
        elif is_cute_style and layout_id == "horizontal":
            ta = {"x": 452, "y": 228, "size": 116, "align": "start"}

        max_tw = (ta["x"] - lay["safe_margin"]) if ta["align"] == "end" else ((w - ta["x"] - lay["safe_margin"]) if ta["align"] == "start" else (w - 2 * lay["safe_margin"]))
        title_text = brand.strip()
        en_text = (en_name or "").strip().upper()
        sub_text = (subtitle or "").strip()

        if outlined:
            t_res = layout_text_to_paths(
                title_text, ta["size"], ta["x"], ta["y"], col["title"], pairing,
                role="title", align=ta["align"], max_width=max_tw, stroke_boost_em=title_stroke_em,
            )
            parts.append(f'<g id="Wordmark_CN">{"".join(t_res["paths"])}</g>')
            title_bbox = t_res["bbox"]

            if is_cute_style:
                # Native retail/packaging cute layout: NO corporate hairline! Use plump pill badge + readable EN!
                pill_fg = palette["bg_dark"] if (mode == "dark" and contrast_ratio("#FFFFFF", col["secondary"]) < 2.8) else ("#FFFFFF" if mode != "mono_white" else palette["bg_dark"])
                if mode == "mono_black":
                    pill_bg, pill_fg = "#111111", "#FFFFFF"
                elif mode == "dark":
                    pill_bg = col["secondary"]
                    pill_fg = "#FFFFFF" if contrast_ratio("#FFFFFF", pill_bg) >= 2.8 else palette["bg_dark"]
                else:
                    pill_bg = col["secondary"]
                    pill_fg = "#FFFFFF" if contrast_ratio("#FFFFFF", pill_bg) >= 2.5 else palette["primary"]

                if layout_id == "stacked":
                    if sub_text:
                        s_measure = layout_text_to_paths(
                            sub_text, 28, 500, 748, pill_fg, pairing, role="sub", align="middle", max_width=max_tw - 60, tracking_em=0.12
                        )
                        pw = max(180.0, s_measure["width"] + 58.0)
                        ph = 50.0
                        px = 500.0 - pw / 2.0
                        py = 712.0
                        parts.append(
                            f'<g id="Subtitle_Pill">'
                            f'<rect x="{px:.1f}" y="{py:.1f}" width="{pw:.1f}" height="{ph:.1f}" rx="{ph/2:.1f}" fill="{pill_bg}"/>'
                            f'<circle cx="{px + 18:.1f}" cy="{py + ph/2:.1f}" r="3.5" fill="{pill_fg}" fill-opacity="0.72"/>'
                            f'<circle cx="{px + pw - 18:.1f}" cy="{py + ph/2:.1f}" r="3.5" fill="{pill_fg}" fill-opacity="0.72"/>'
                            f'{"".join(layout_text_to_paths(sub_text, 28, 500, py + 35.0, pill_fg, pairing, role="sub", align="middle", max_width=max_tw - 60, tracking_em=0.12)["paths"])}'
                            f'</g>'
                        )
                    if en_text:
                        e_y = 812.0 if sub_text else 748.0
                        e_res = layout_text_to_paths(
                            en_text, 30, 500, e_y, col["sub"], pairing, role="en", align="middle", max_width=max_tw, tracking_em=0.16
                        )
                        parts.append(f'<g id="Wordmark_EN">{"".join(e_res["paths"])}</g>')
                else:
                    # Horizontal cute lockup: title + inline pill + clean EN underneath
                    cur_y = 264.0
                    if sub_text:
                        s_tmp = layout_text_to_paths(
                            sub_text, 24, 452, cur_y + 30, pill_fg, pairing, role="sub", align="start", max_width=max_tw - 60, tracking_em=0.10
                        )
                        pw = max(140.0, s_tmp["width"] + 48.0)
                        ph = 44.0
                        parts.append(
                            f'<g id="Subtitle_Pill">'
                            f'<rect x="452" y="{cur_y:.1f}" width="{pw:.1f}" height="{ph:.1f}" rx="{ph/2:.1f}" fill="{pill_bg}"/>'
                            f'{"".join(layout_text_to_paths(sub_text, 24, 452 + pw/2, cur_y + 30.5, pill_fg, pairing, role="sub", align="middle", max_width=pw - 24, tracking_em=0.10)["paths"])}'
                            f'</g>'
                        )
                        if en_text:
                            e_res = layout_text_to_paths(
                                en_text, 26, 452 + pw + 22, cur_y + 31.0, col["sub"], pairing, role="en", align="start",
                                max_width=max(120.0, w - (452 + pw + 22) - lay["safe_margin"]), tracking_em=0.12
                            )
                            parts.append(f'<g id="Wordmark_EN">{"".join(e_res["paths"])}</g>')
                    elif en_text:
                        e_res = layout_text_to_paths(
                            en_text, 28, 452, cur_y + 28, col["sub"], pairing, role="en", align="start", max_width=max_tw, tracking_em=0.14
                        )
                        parts.append(f'<g id="Wordmark_EN">{"".join(e_res["paths"])}</g>')
            else:
                div = lay.get("divider", {})
                if div.get("enabled"):
                    if div.get("vertical"):
                        dx = div["x"]
                        parts.append(
                            f'<line x1="{dx:.1f}" y1="{div["y1"]:.1f}" x2="{dx:.1f}" y2="{div["y2"]:.1f}" '
                            f'stroke="{col["divider"]}" stroke-width="2.5" stroke-opacity="0.72"/>'
                        )
                    else:
                        dy = div["y"]
                        hw = div["half_width"]
                        parts.append(
                            f'<line x1="{w/2 - hw:.1f}" y1="{dy:.1f}" x2="{w/2 + hw:.1f}" y2="{dy:.1f}" '
                            f'stroke="{col["divider"]}" stroke-width="2.2" stroke-opacity="0.75"/>'
                            f'<circle cx="{w/2:.1f}" cy="{dy:.1f}" r="3.5" fill="{col["divider"]}"/>'
                        )

                if en_text:
                    ea = lay["en_anchor"]
                    e_res = layout_text_to_paths(
                        en_text, ea["size"], ea["x"], ea["y"], col["sub"], pairing, role="en", align=ea["align"], max_width=max_tw
                    )
                    parts.append(f'<g id="Wordmark_EN">{"".join(e_res["paths"])}</g>')

                if sub_text:
                    sa = lay["sub_anchor"]
                    s_res = layout_text_to_paths(
                        sub_text, sa["size"], sa["x"], sa["y"], col["muted"], pairing, role="sub", align=sa["align"], max_width=max_tw
                    )
                    parts.append(f'<g id="Subtitle">{"".join(s_res["paths"])}</g>')

            # Optional tiny vermilion seal next to title
            if seal_text:
                sx = title_bbox[2] + 22
                sy = (title_bbox[1] + title_bbox[3]) / 2.0 - 20
                parts.append(
                    f'<g id="Seal">'
                    f'<rect x="{sx:.1f}" y="{sy:.1f}" width="40" height="40" rx="4" fill="{col["secondary"]}"/>'
                    + "".join(
                        layout_text_to_paths(
                            seal_text[:1], 24, sx + 20, sy + 28, "#FFFFFF", pairing, role="sub", align="middle", max_width=32
                        )["paths"]
                    )
                    + "</g>"
                )
        else:
            # Editable <text> version (great for Figma / Illustrator / CorelDRAW text editing)
            zh_fam = _css_font_family(pairing["os_fallback_zh"])
            en_fam = _css_font_family(pairing["os_fallback_en"])
            anc = ta["align"]
            parts.append(
                f'<text id="Wordmark_CN" x="{ta["x"]:.1f}" y="{ta["y"]:.1f}" text-anchor="{anc}" '
                f'font-family="{xml_escape(zh_fam)}" font-size="{ta["size"]}" font-weight="700" '
                f'letter-spacing="{pairing["title_tracking"]}em" fill="{col["title"]}">{xml_escape(title_text)}</text>'
            )
            if not is_cute_style:
                div = lay.get("divider", {})
                if div.get("enabled"):
                    if div.get("vertical"):
                        parts.append(
                            f'<line x1="{div["x"]:.1f}" y1="{div["y1"]:.1f}" x2="{div["x"]:.1f}" y2="{div["y2"]:.1f}" '
                            f'stroke="{col["divider"]}" stroke-width="2.5" stroke-opacity="0.72"/>'
                        )
                    else:
                        parts.append(
                            f'<line x1="{w/2 - div["half_width"]:.1f}" y1="{div["y"]:.1f}" '
                            f'x2="{w/2 + div["half_width"]:.1f}" y2="{div["y"]:.1f}" '
                            f'stroke="{col["divider"]}" stroke-width="2.2" stroke-opacity="0.75"/>'
                            f'<circle cx="{w/2:.1f}" cy="{div["y"]:.1f}" r="3.5" fill="{col["divider"]}"/>'
                        )
            if en_text:
                ea = lay["en_anchor"] if not is_cute_style else {"x": ta["x"], "y": 812 if layout_id == "stacked" else 318, "size": 28, "align": anc}
                parts.append(
                    f'<text id="Wordmark_EN" x="{ea["x"]:.1f}" y="{ea["y"]:.1f}" text-anchor="{ea["align"]}" '
                    f'font-family="{xml_escape(en_fam)}" font-size="{ea["size"]}" font-weight="600" '
                    f'letter-spacing="{pairing["en_tracking"]}em" fill="{col["sub"]}">{xml_escape(en_text)}</text>'
                )
            if sub_text:
                sa = lay["sub_anchor"] if not is_cute_style else {"x": ta["x"], "y": 748 if layout_id == "stacked" else 274, "size": 26, "align": anc}
                parts.append(
                    f'<text id="Subtitle" x="{sa["x"]:.1f}" y="{sa["y"]:.1f}" text-anchor="{sa["align"]}" '
                    f'font-family="{xml_escape(zh_fam)}" font-size="{sa["size"]}" font-weight="500" '
                    f'letter-spacing="{pairing["sub_tracking"]}em" fill="{col["muted"]}">{xml_escape(sub_text)}</text>'
                )

    svg = (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" '
        f'width="{w:.0f}" height="{h:.0f}">\n'
        f'<title>{xml_escape(brand)} Logo</title>\n'
        + "\n".join(parts)
        + "\n</svg>\n"
    )
    return svg


def main() -> None:
    ap = argparse.ArgumentParser(description="Compose editable + outlined vector logo SVGs.")
    ap.add_argument("--brand", required=True)
    ap.add_argument("--en", default="")
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--style", default="minimal_negative_space")
    ap.add_argument("--palette", default="")
    ap.add_argument("--primary", default="")
    ap.add_argument("--secondary", default="")
    ap.add_argument("--font", default="")
    ap.add_argument("--layout", default="stacked", choices=["stacked", "horizontal", "horizontal_right", "split_sandwich", "wordmark", "badge", "icon_only"])
    ap.add_argument("--mark", default="", help="内置矢量图标 ID")
    ap.add_argument("--mark-svg", default="", help="外部 AI 矢量化 SVG 路径")
    ap.add_argument("--mode", default="light", choices=["light", "dark", "mono_black", "mono_white", "transparent"])
    ap.add_argument("--editable", action="store_true", help="输出保留 <text> 的可编辑版本（默认转曲）")
    ap.add_argument("--seal", default="", help="可选单字印章（如 茶/味/印）")
    ap.add_argument("--year", default="", help="可选创立年份（徽章模式）")
    ap.add_argument("--out", required=True, help="输出 SVG 文件路径")
    args = ap.parse_args()

    svg = compose_logo_svg(
        brand=args.brand,
        en_name=args.en,
        subtitle=args.subtitle,
        style_id=args.style,
        palette_id=args.palette or None,
        primary_override=args.primary or None,
        secondary_override=args.secondary or None,
        font_pairing_id=args.font or None,
        layout_id=args.layout,
        mark_id=args.mark or None,
        mark_svg_path=args.mark_svg or None,
        mode=args.mode,
        outlined=not args.editable,
        seal_text=args.seal,
        year=args.year,
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(svg, encoding="utf-8")
    print(json.dumps({"out": str(out), "outlined": not args.editable, "mode": args.mode}, ensure_ascii=False))


if __name__ == "__main__":
    main()
