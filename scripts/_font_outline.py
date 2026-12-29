"""True TTF/OTF/TTC glyph-to-SVG-<path> outliner via fontTools.

Converts Chinese & English text into exact Bezier SVG <path> elements so that
SVG / PDF / EPS / AI / DXF outputs never suffer from missing fonts.
"""

from __future__ import annotations

import functools
from pathlib import Path
from typing import Any

from _common import is_cjk, resolve_font_path

try:
    from fontTools.pens.boundsPen import BoundsPen
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.ttLib import TTCollection, TTFont
    from fontTools.varLib.instancer import instantiateVariableFont

    HAS_FONTTOOLS = True
except Exception:
    HAS_FONTTOOLS = False


@functools.lru_cache(maxsize=16)
def _load_font_cached(path_str: str, target_wght: int | None = None) -> tuple[Any, Any, int, int, int]:
    """Load TTFont (instantiating variable font wght axis if present)."""
    p = Path(path_str)
    if p.suffix.lower() == ".ttc":
        font = TTCollection(str(p)).fonts[0]
    else:
        font = TTFont(str(p))

    # Instantiate variable font weight cleanly for consistent bold/regular outlines
    if target_wght is not None and "fvar" in font:
        try:
            axes = {a.axisTag: a for a in font["fvar"].axes}
            if "wght" in axes:
                wmin, wmax = axes["wght"].minValue, axes["wght"].maxValue
                clamped = max(wmin, min(wmax, float(target_wght)))
                loc = {"wght": clamped}
                if "opsz" in axes:
                    loc["opsz"] = axes["opsz"].defaultValue
                if "wdth" in axes:
                    loc["wdth"] = axes["wdth"].defaultValue
                font = instantiateVariableFont(font, loc, inplace=False)
        except Exception:
            pass

    glyph_set = font.getGlyphSet()
    cmap = font.getBestCmap() or {}
    upm = font["head"].unitsPerEm
    os2 = font.get("OS/2")
    asc = os2.sTypoAscender if os2 else font["hhea"].ascent
    desc = os2.sTypoDescender if os2 else font["hhea"].descent
    return font, glyph_set, cmap, upm, asc - desc


def _infer_wght_from_name(filename: str | None) -> int | None:
    if not filename:
        return None
    low = filename.lower()
    if "extrabold" in low or "black" in low:
        return 800
    if "bold" in low and "semi" not in low:
        return 700
    if "semibold" in low or "demi" in low:
        return 600
    if "medium" in low:
        return 500
    if "light" in low:
        return 300
    return 400


def _pick_font_for_char(
    ch: str,
    zh_font_info: tuple[Any, ...] | None,
    en_font_info: tuple[Any, ...] | None,
    fallback_info: tuple[Any, ...] | None,
) -> tuple[Any, ...] | None:
    cp = ord(ch)
    order = [zh_font_info, en_font_info, fallback_info] if is_cjk(ch) else [en_font_info, zh_font_info, fallback_info]
    for info in order:
        if info is not None and cp in info[2]:
            return info
    return None


def _get_font_info(
    filename: str | None,
    fallbacks: list[str] | None = None,
    weight_override: int | None = None,
) -> tuple[Any, ...] | None:
    if not HAS_FONTTOOLS:
        return None
    p = resolve_font_path(filename, fallbacks)
    if p is None:
        return None
    try:
        wght = weight_override if weight_override is not None else _infer_wght_from_name(filename)
        return _load_font_cached(str(p), wght)
    except Exception:
        return None


def layout_text_to_paths(
    text: str,
    font_size: float,
    x: float,
    y: float,
    fill: str,
    pairing: dict[str, Any],
    role: str = "title",
    align: str = "middle",
    tracking_em: float | None = None,
    max_width: float | None = None,
    opacity: float = 1.0,
    stroke_boost_em: float = 0.0,
) -> dict[str, Any]:
    """Convert text string into positioned SVG <path> elements.

    Returns dict with:
      - paths: list[str] (SVG <path .../> strings)
      - font_size: actual font_size after max_width auto-fit
      - bbox: (minx, miny, maxx, maxy)
      - width, height: visual dimensions
      - outlined: bool (False if fontTools unavailable)
    """
    text = (text or "").strip()
    if not text:
        return {"paths": [], "font_size": font_size, "bbox": (x, y, x, y), "width": 0.0, "height": 0.0, "outlined": True}

    en_wght_ovr: int | None = None
    if role == "title":
        zh_file, en_file = pairing.get("zh_file"), pairing.get("en_file")
        en_wght_ovr = pairing.get("en_wght")
        trk = tracking_em if tracking_em is not None else float(pairing.get("title_tracking", 0.08))
    elif role == "en":
        zh_file, en_file = pairing.get("zh_sub_file"), pairing.get("en_file")
        en_wght_ovr = pairing.get("en_wght")
        trk = tracking_em if tracking_em is not None else float(pairing.get("en_tracking", 0.18))
    elif role == "monogram":
        zh_file, en_file = pairing.get("zh_file"), pairing.get("en_file")
        en_wght_ovr = pairing.get("en_wght")
        trk = tracking_em if tracking_em is not None else 0.02
    else:
        zh_file, en_file = pairing.get("zh_sub_file"), pairing.get("en_sub_file")
        en_wght_ovr = pairing.get("en_sub_wght")
        trk = tracking_em if tracking_em is not None else float(pairing.get("sub_tracking", 0.18))

    if not HAS_FONTTOOLS:
        # Fallback estimate if fontTools missing
        est_w = sum(font_size * (1.0 if is_cjk(c) else 0.62) for c in text) + font_size * trk * max(0, len(text) - 1)
        scale = min(1.0, max_width / est_w) if max_width and est_w > max_width else 1.0
        fs = font_size * scale
        return {
            "paths": [],
            "font_size": fs,
            "bbox": (x - est_w * scale / 2, y - fs * 0.8, x + est_w * scale / 2, y + fs * 0.15),
            "width": est_w * scale,
            "height": fs * 0.95,
            "outlined": False,
        }

    zh_info = _get_font_info(zh_file, pairing.get("os_fallback_zh"))
    en_info = _get_font_info(en_file, pairing.get("os_fallback_en"), weight_override=en_wght_ovr)
    fb_info = _get_font_info("NotoSansSC-Regular.otf", ["Arial Unicode", "Hiragino Sans GB", "Microsoft YaHei", "DejaVu Sans"])

    def _measure_at_size(fs: float) -> tuple[list[dict[str, Any]], float, tuple[float, float, float, float] | None]:
        cursor = 0.0
        glyphs = []
        minx = miny = float("inf")
        maxx = maxy = float("-inf")
        for idx, ch in enumerate(text):
            info = _pick_font_for_char(ch, zh_info, en_info, fb_info)
            if info is None:
                cursor += fs * (0.9 if is_cjk(ch) else 0.35)
                continue
            font, glyph_set, cmap, upm, _vh = info
            gname = cmap[ord(ch)]
            glyph = glyph_set[gname]
            adv = font["hmtx"][gname][0] * (fs / upm)
            scale = fs / upm

            if ch != " ":
                pen = SVGPathPen(glyph_set)
                tpen = TransformPen(pen, (scale, 0, 0, -scale, cursor, 0))
                glyph.draw(tpen)
                d = pen.getCommands()
                if d:
                    bpen = BoundsPen(glyph_set)
                    btpen = TransformPen(bpen, (scale, 0, 0, -scale, cursor, 0))
                    glyph.draw(btpen)
                    if bpen.bounds:
                        bx0, by0, bx1, by1 = bpen.bounds
                        minx = min(minx, bx0)
                        miny = min(miny, by0)
                        maxx = max(maxx, bx1)
                        maxy = max(maxy, by1)
                    glyphs.append({"d": d})

            cursor += adv
            if idx < len(text) - 1:
                cursor += fs * trk

        if minx == float("inf"):
            return [], cursor, None
        return glyphs, cursor, (minx, miny, maxx, maxy)

    glyphs, advance, bounds = _measure_at_size(font_size)
    if bounds is None:
        return {"paths": [], "font_size": font_size, "bbox": (x, y, x, y), "width": 0.0, "height": 0.0, "outlined": True}

    raw_w = bounds[2] - bounds[0]
    actual_fs = font_size
    if max_width and raw_w > max_width and raw_w > 0:
        actual_fs = font_size * (max_width / raw_w)
        glyphs, advance, bounds = _measure_at_size(actual_fs)
        if bounds is None:
            return {"paths": [], "font_size": actual_fs, "bbox": (x, y, x, y), "width": 0.0, "height": 0.0, "outlined": True}

    bx0, by0, bx1, by1 = bounds
    vw = bx1 - bx0
    vh = by1 - by0

    if align == "middle":
        dx = x - (bx0 + bx1) / 2.0
    elif align == "end":
        dx = x - bx1
    else:
        dx = x - bx0

    # Place visual baseline relative to y cleanly (y is nominal baseline)
    dy = y

    op_attr = f' fill-opacity="{opacity:.2f}"' if opacity < 0.999 else ""
    stroke_attr = ""
    if stroke_boost_em > 0.001:
        sw = actual_fs * stroke_boost_em
        stroke_attr = f' stroke="{fill}" stroke-width="{sw:.2f}" stroke-linejoin="round" stroke-linecap="round"'
    paths = [
        f'<path d="{g["d"]}" transform="translate({dx:.2f},{dy:.2f})" fill="{fill}"{op_attr}{stroke_attr}/>'
        for g in glyphs
    ]
    return {
        "paths": paths,
        "font_size": round(actual_fs, 2),
        "bbox": (bx0 + dx, by0 + dy, bx1 + dx, by1 + dy),
        "width": round(vw, 2),
        "height": round(vh, 2),
        "outlined": True,
    }


def make_centered_outlined_text(
    text: str,
    cx: float,
    cy: float,
    target_size: float,
    fill: str,
    pairing: dict[str, Any],
    role: str = "monogram",
    max_width: float | None = None,
) -> list[str]:
    """Outline text visually centered at both cx and cy."""
    res = layout_text_to_paths(
        text=text,
        font_size=target_size,
        x=cx,
        y=cy,
        fill=fill,
        pairing=pairing,
        role=role,
        align="middle",
        max_width=max_width,
    )
    if not res["paths"]:
        return []
    _x0, y0, _x1, y1 = res["bbox"]
    shift_y = cy - (y0 + y1) / 2.0
    if abs(shift_y) < 0.05:
        return res["paths"]
    return [f'<g transform="translate(0,{shift_y:.2f})">{"".join(res["paths"])}</g>']
