"""Pure-Python lossless vector exporter (ZERO external C libraries!).

Reads outlined SVG files (paths + basic primitives + transforms + colors) and writes:
  1. Print PDF 1.4 (RGB or native DeviceCMYK with optional bleed + crop marks!)
  2. PDF-compatible Adobe Illustrator `.ai` (editable vector AI format)
  3. Encapsulated PostScript `.eps` (Level 3, RGB or CMYK)
  4. AutoCAD `.dxf` (R12 AC1009 ASCII polylines in mm for signage / laser / CNC)

Note: Uses exact cubic Bezier conversion for SVG commands including arcs (A/a).
For full compatibility, always pass outlined SVGs (text already converted to <path>).
"""

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from _common import hex_to_cmyk, hex_to_rgb, normalize_hex

# Regex for SVG path tokenizer
_CMD_RE = re.compile(r"[MmZzLlHhVvCcSsQqTtAa]|[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?")
_TF_RE = re.compile(r"(matrix|translate|scale|rotate|skewX|skewY)\s*\(([^)]*)\)")


def _strip_ns(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _parse_style(attr: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for item in (attr or "").split(";"):
        if ":" in item:
            k, v = item.split(":", 1)
            out[k.strip().lower()] = v.strip()
    return out


def _mat_mul(a: tuple[float, ...], b: tuple[float, ...]) -> tuple[float, ...]:
    """Multiply 2D affine matrices (a, b, c, d, e, f)."""
    return (
        a[0] * b[0] + a[2] * b[1],
        a[1] * b[0] + a[3] * b[1],
        a[0] * b[2] + a[2] * b[3],
        a[1] * b[2] + a[3] * b[3],
        a[0] * b[4] + a[2] * b[5] + a[4],
        a[1] * b[4] + a[3] * b[5] + a[5],
    )


def _mat_pt(m: tuple[float, ...], x: float, y: float) -> tuple[float, float]:
    return (m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5])


def _parse_transform(tf_str: str) -> tuple[float, ...]:
    m = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
    if not tf_str:
        return m
    for name, raw in _TF_RE.findall(tf_str):
        vals = [float(v) for v in re.findall(r"[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?", raw)]
        if name == "matrix" and len(vals) == 6:
            t = tuple(vals)
        elif name == "translate":
            tx = vals[0]
            ty = vals[1] if len(vals) > 1 else 0.0
            t = (1.0, 0.0, 0.0, 1.0, tx, ty)
        elif name == "scale":
            sx = vals[0]
            sy = vals[1] if len(vals) > 1 else sx
            t = (sx, 0.0, 0.0, sy, 0.0, 0.0)
        elif name == "rotate":
            ang = math.radians(vals[0])
            c, s = math.cos(ang), math.sin(ang)
            if len(vals) == 3:
                cx, cy = vals[1], vals[2]
                t = _mat_mul(_mat_mul((1, 0, 0, 1, cx, cy), (c, s, -s, c, 0, 0)), (1, 0, 0, 1, -cx, -cy))
            else:
                t = (c, s, -s, c, 0.0, 0.0)
        elif name == "skewX":
            t = (1.0, 0.0, math.tan(math.radians(vals[0])), 1.0, 0.0, 0.0)
        elif name == "skewY":
            t = (1.0, math.tan(math.radians(vals[0])), 0.0, 1.0, 0.0, 0.0)
        else:
            continue
        m = _mat_mul(m, t)
    return m


def _arc_to_beziers(
    x1: float, y1: float, rx: float, ry: float, phi_deg: float, fA: int, fS: int, x2: float, y2: float
) -> list[tuple[float, float, float, float, float, float]]:
    """Convert SVG elliptical arc to cubic Bezier segments per W3C SVG spec."""
    if abs(x1 - x2) < 1e-9 and abs(y1 - y2) < 1e-9:
        return []
    rx, ry = abs(rx), abs(ry)
    if rx < 1e-9 or ry < 1e-9:
        return [(x1, y1, x2, y2, x2, y2)]

    phi = math.radians(phi_deg % 360.0)
    cos_p, sin_p = math.cos(phi), math.sin(phi)
    dx2, dy2 = (x1 - x2) / 2.0, (y1 - y2) / 2.0
    x1p = cos_p * dx2 + sin_p * dy2
    y1p = -sin_p * dx2 + cos_p * dy2

    # Ensure radii are large enough
    rx2, ry2 = rx * rx, ry * ry
    x1p2, y1p2 = x1p * x1p, y1p * y1p
    lam = x1p2 / rx2 + y1p2 / ry2
    if lam > 1.0:
        s = math.sqrt(lam)
        rx *= s
        ry *= s
        rx2, ry2 = rx * rx, ry * ry

    sign = -1.0 if fA == fS else 1.0
    num = max(0.0, rx2 * ry2 - rx2 * y1p2 - ry2 * x1p2)
    den = rx2 * y1p2 + ry2 * x1p2
    coef = sign * math.sqrt(num / den) if den > 1e-12 else 0.0
    cxp = coef * (rx * y1p / ry)
    cyp = coef * (-ry * x1p / rx)

    cx = cos_p * cxp - sin_p * cyp + (x1 + x2) / 2.0
    cy = sin_p * cxp + cos_p * cyp + (y1 + y2) / 2.0

    def _angle(ux: float, uy: float, vx: float, vy: float) -> float:
        dot = ux * vx + uy * vy
        mag = math.sqrt((ux * ux + uy * uy) * (vx * vx + vy * vy))
        if mag < 1e-12:
            return 0.0
        ang = math.acos(max(-1.0, min(1.0, dot / mag)))
        return -ang if (ux * vy - uy * vx) < 0 else ang

    vx, vy = (x1p - cxp) / rx, (y1p - cyp) / ry
    wx, wy = (-x1p - cxp) / rx, (-y1p - cyp) / ry
    theta1 = _angle(1.0, 0.0, vx, vy)
    dtheta = _angle(vx, vy, wx, wy)
    if fS == 0 and dtheta > 0:
        dtheta -= 2 * math.pi
    elif fS == 1 and dtheta < 0:
        dtheta += 2 * math.pi

    segs = max(1, int(math.ceil(abs(dtheta) / (math.pi / 2.0))))
    step = dtheta / segs
    out = []
    for i in range(segs):
        t0 = theta1 + i * step
        t1 = t0 + step
        alpha = (4.0 / 3.0) * math.tan((t1 - t0) / 4.0)
        ct0, st0 = math.cos(t0), math.sin(t0)
        ct1, st1 = math.cos(t1), math.sin(t1)

        p1x, p1y = ct0 - alpha * st0, st0 + alpha * ct0
        p2x, p2y = ct1 + alpha * st1, st1 - alpha * ct1
        ex, ey = ct1, st1

        def _map(px: float, py: float) -> tuple[float, float]:
            sx, sy = rx * px, ry * py
            return (cos_p * sx - sin_p * sy + cx, sin_p * sx + cos_p * sy + cy)

        c1 = _map(p1x, p1y)
        c2 = _map(p2x, p2y)
        ep = _map(ex, ey)
        out.append((c1[0], c1[1], c2[0], c2[1], ep[0], ep[1]))
    return out


def _parse_path_d(d: str) -> list[tuple]:
    """Parse SVG path data into normalized absolute commands: M, L, C, Z."""
    tokens = _CMD_RE.findall(d or "")
    cmds: list[tuple] = []
    i = 0
    cmd = ""
    cx = cy = sx = sy = 0.0
    last_ctrl_x = last_ctrl_y = 0.0
    prev_cmd = ""

    def _is_cmd(tok: str) -> bool:
        return len(tok) == 1 and tok.isalpha()

    while i < len(tokens):
        if _is_cmd(tokens[i]):
            cmd = tokens[i]
            i += 1
        elif not cmd:
            break

        if cmd in ("M", "m"):
            first = True
            while i + 1 < len(tokens) and not _is_cmd(tokens[i]):
                x, y = float(tokens[i]), float(tokens[i + 1])
                i += 2
                if cmd == "m":
                    x += cx
                    y += cy
                if first:
                    cmds.append(("M", x, y))
                    sx, sy = x, y
                    first = False
                else:
                    cmds.append(("L", x, y))
                cx, cy = x, y
            prev_cmd = cmd
            cmd = "l" if cmd == "m" else "L"

        elif cmd in ("L", "l"):
            while i + 1 < len(tokens) and not _is_cmd(tokens[i]):
                x, y = float(tokens[i]), float(tokens[i + 1])
                i += 2
                if cmd == "l":
                    x += cx
                    y += cy
                cmds.append(("L", x, y))
                cx, cy = x, y
            prev_cmd = cmd

        elif cmd in ("H", "h"):
            while i < len(tokens) and not _is_cmd(tokens[i]):
                x = float(tokens[i])
                i += 1
                if cmd == "h":
                    x += cx
                cmds.append(("L", x, cy))
                cx = x
            prev_cmd = cmd

        elif cmd in ("V", "v"):
            while i < len(tokens) and not _is_cmd(tokens[i]):
                y = float(tokens[i])
                i += 1
                if cmd == "v":
                    y += cy
                cmds.append(("L", cx, y))
                cy = y
            prev_cmd = cmd

        elif cmd in ("C", "c"):
            while i + 5 < len(tokens) and not _is_cmd(tokens[i]):
                x1, y1, x2, y2, x, y = (float(tokens[i + k]) for k in range(6))
                i += 6
                if cmd == "c":
                    x1 += cx; y1 += cy; x2 += cx; y2 += cy; x += cx; y += cy
                cmds.append(("C", x1, y1, x2, y2, x, y))
                last_ctrl_x, last_ctrl_y = x2, y2
                cx, cy = x, y
            prev_cmd = cmd

        elif cmd in ("S", "s"):
            while i + 3 < len(tokens) and not _is_cmd(tokens[i]):
                x2, y2, x, y = (float(tokens[i + k]) for k in range(4))
                i += 4
                if cmd == "s":
                    x2 += cx; y2 += cy; x += cx; y += cy
                if prev_cmd in ("C", "c", "S", "s"):
                    x1, y1 = 2 * cx - last_ctrl_x, 2 * cy - last_ctrl_y
                else:
                    x1, y1 = cx, cy
                cmds.append(("C", x1, y1, x2, y2, x, y))
                last_ctrl_x, last_ctrl_y = x2, y2
                cx, cy = x, y
                prev_cmd = cmd

        elif cmd in ("Q", "q"):
            while i + 3 < len(tokens) and not _is_cmd(tokens[i]):
                qx, qy, x, y = (float(tokens[i + k]) for k in range(4))
                i += 4
                if cmd == "q":
                    qx += cx; qy += cy; x += cx; y += cy
                c1x = cx + (2.0 / 3.0) * (qx - cx)
                c1y = cy + (2.0 / 3.0) * (qy - cy)
                c2x = x + (2.0 / 3.0) * (qx - x)
                c2y = y + (2.0 / 3.0) * (qy - y)
                cmds.append(("C", c1x, c1y, c2x, c2y, x, y))
                last_ctrl_x, last_ctrl_y = qx, qy
                cx, cy = x, y
                prev_cmd = cmd

        elif cmd in ("T", "t"):
            while i + 1 < len(tokens) and not _is_cmd(tokens[i]):
                x, y = float(tokens[i]), float(tokens[i + 1])
                i += 2
                if cmd == "t":
                    x += cx; y += cy
                if prev_cmd in ("Q", "q", "T", "t"):
                    qx, qy = 2 * cx - last_ctrl_x, 2 * cy - last_ctrl_y
                else:
                    qx, qy = cx, cy
                c1x = cx + (2.0 / 3.0) * (qx - cx)
                c1y = cy + (2.0 / 3.0) * (qy - cy)
                c2x = x + (2.0 / 3.0) * (qx - x)
                c2y = y + (2.0 / 3.0) * (qy - y)
                cmds.append(("C", c1x, c1y, c2x, c2y, x, y))
                last_ctrl_x, last_ctrl_y = qx, qy
                cx, cy = x, y
                prev_cmd = cmd

        elif cmd in ("A", "a"):
            while i + 6 < len(tokens) and not _is_cmd(tokens[i]):
                rx, ry, phi = float(tokens[i]), float(tokens[i + 1]), float(tokens[i + 2])
                fa, fs = int(float(tokens[i + 3])), int(float(tokens[i + 4]))
                x, y = float(tokens[i + 5]), float(tokens[i + 6])
                i += 7
                if cmd == "a":
                    x += cx; y += cy
                for seg in _arc_to_beziers(cx, cy, rx, ry, phi, fa, fs, x, y):
                    cmds.append(("C", *seg))
                cx, cy = x, y
            prev_cmd = cmd

        elif cmd in ("Z", "z"):
            cmds.append(("Z",))
            cx, cy = sx, sy
            prev_cmd = cmd
        else:
            break
    return cmds


def _rect_d(x: float, y: float, w: float, h: float, rx: float = 0.0, ry: float = 0.0) -> str:
    rx = min(rx, w / 2.0)
    ry = min(ry if ry > 0 else rx, h / 2.0)
    if rx <= 0 or ry <= 0:
        return f"M {x} {y} L {x+w} {y} L {x+w} {y+h} L {x} {y+h} Z"
    return (
        f"M {x+rx} {y} L {x+w-rx} {y} A {rx} {ry} 0 0 1 {x+w} {y+ry} "
        f"L {x+w} {y+h-ry} A {rx} {ry} 0 0 1 {x+w-rx} {y+h} "
        f"L {x+rx} {y+h} A {rx} {ry} 0 0 1 {x} {y+h-ry} "
        f"L {x} {y+ry} A {rx} {ry} 0 0 1 {x+rx} {y} Z"
    )


def _ellipse_d(cx: float, cy: float, rx: float, ry: float) -> str:
    k = 0.5522847498307936
    kx, ky = rx * k, ry * k
    return (
        f"M {cx+rx} {cy} "
        f"C {cx+rx} {cy+ky} {cx+kx} {cy+ry} {cx} {cy+ry} "
        f"C {cx-kx} {cy+ry} {cx-rx} {cy+ky} {cx-rx} {cy} "
        f"C {cx-rx} {cy-ky} {cx-kx} {cy-ry} {cx} {cy-ry} "
        f"C {cx+kx} {cy-ry} {cx+rx} {cy-ky} {cx+rx} {cy} Z"
    )


@dataclass
class DrawItem:
    cmds: list[tuple]
    fill: str | None = None
    stroke: str | None = None
    stroke_width: float = 1.0
    linecap: str = "butt"
    linejoin: str = "miter"
    fill_rule: str = "nonzero"
    opacity: float = 1.0
    fill_opacity: float = 1.0
    stroke_opacity: float = 1.0


@dataclass
class ParsedSVG:
    vx: float
    vy: float
    vw: float
    vh: float
    items: list[DrawItem] = field(default_factory=list)


def _norm_color(val: str | None) -> str | None:
    if not val:
        return None
    s = val.strip().lower()
    if s in ("none", "transparent"):
        return None
    named = {"black": "#000000", "white": "#FFFFFF", "red": "#FF0000", "green": "#008000", "blue": "#0000FF", "gray": "#808080", "grey": "#808080"}
    if s in named:
        return named[s]
    if s.startswith("rgb("):
        nums = [int(float(v)) for v in re.findall(r"[\d.]+", s)[:3]]
        if len(nums) == 3:
            return f"#{nums[0]:02X}{nums[1]:02X}{nums[2]:02X}"
    if s.startswith("#"):
        return normalize_hex(s)
    return None


def parse_svg_file(svg_path: str | Path) -> ParsedSVG:
    tree = ET.parse(str(svg_path))
    root = tree.getroot()
    vb = root.get("viewBox")
    if vb:
        vals = [float(v) for v in re.findall(r"[-+]?(?:\d*\.\d+|\d+)", vb)]
        vx, vy, vw, vh = vals[0], vals[1], vals[2], vals[3]
    else:
        vx, vy = 0.0, 0.0
        vw = float(re.sub(r"[a-zA-Z%]+", "", root.get("width", "1000")) or 1000)
        vh = float(re.sub(r"[a-zA-Z%]+", "", root.get("height", "1000")) or 1000)

    items: list[DrawItem] = []

    def _walk(node: ET.Element, mat: tuple[float, ...], inh: dict[str, str]) -> None:
        tag = _strip_ns(node.tag)
        if tag in ("defs", "title", "desc", "metadata", "style", "clipPath"):
            return
        style = dict(inh)
        for k in ("fill", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin", "fill-rule", "opacity", "fill-opacity", "stroke-opacity"):
            if node.get(k) is not None:
                style[k] = node.get(k)  # type: ignore[assignment]
        for k, v in _parse_style(node.get("style", "")).items():
            style[k] = v

        # Multiply group/element opacity
        op_parent = float(inh.get("_eff_opacity", "1"))
        op_node = float(style.get("opacity", "1")) if style.get("opacity") not in (None, "") else 1.0
        if "opacity" in node.attrib or "opacity" in _parse_style(node.get("style", "")):
            eff_op = op_parent * op_node
        else:
            eff_op = op_parent
        style["_eff_opacity"] = str(eff_op)

        tf = _parse_transform(node.get("transform", ""))
        cur_mat = _mat_mul(mat, tf)

        if tag in ("svg", "g", "a"):
            for child in node:
                _walk(child, cur_mat, style)
            return

        d_str = None
        if tag == "path":
            d_str = node.get("d", "")
        elif tag == "rect":
            rx = float(node.get("rx", "0") or 0)
            ry = float(node.get("ry", "0") or 0)
            d_str = _rect_d(
                float(node.get("x", "0") or 0),
                float(node.get("y", "0") or 0),
                float(node.get("width", "0") or 0),
                float(node.get("height", "0") or 0),
                rx,
                ry,
            )
        elif tag == "circle":
            cx = float(node.get("cx", "0") or 0)
            cy = float(node.get("cy", "0") or 0)
            r = float(node.get("r", "0") or 0)
            if r > 0:
                d_str = _ellipse_d(cx, cy, r, r)
        elif tag == "ellipse":
            cx = float(node.get("cx", "0") or 0)
            cy = float(node.get("cy", "0") or 0)
            rx = float(node.get("rx", "0") or 0)
            ry = float(node.get("ry", "0") or 0)
            if rx > 0 and ry > 0:
                d_str = _ellipse_d(cx, cy, rx, ry)
        elif tag == "line":
            x1 = float(node.get("x1", "0") or 0)
            y1 = float(node.get("y1", "0") or 0)
            x2 = float(node.get("x2", "0") or 0)
            y2 = float(node.get("y2", "0") or 0)
            d_str = f"M {x1} {y1} L {x2} {y2}"
        elif tag in ("polyline", "polygon"):
            nums = [float(v) for v in re.findall(r"[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?", node.get("points", ""))]
            if len(nums) >= 4:
                pairs = [f"{nums[j]} {nums[j+1]}" for j in range(0, len(nums) - 1, 2)]
                d_str = "M " + " L ".join(pairs) + (" Z" if tag == "polygon" else "")

        if not d_str:
            return

        raw_cmds = _parse_path_d(d_str)
        if not raw_cmds:
            return

        # Apply affine matrix directly to coordinates
        tcmds: list[tuple] = []
        for c in raw_cmds:
            op = c[0]
            if op in ("M", "L"):
                px, py = _mat_pt(cur_mat, c[1], c[2])
                tcmds.append((op, px, py))
            elif op == "C":
                p1 = _mat_pt(cur_mat, c[1], c[2])
                p2 = _mat_pt(cur_mat, c[3], c[4])
                p3 = _mat_pt(cur_mat, c[5], c[6])
                tcmds.append(("C", p1[0], p1[1], p2[0], p2[1], p3[0], p3[1]))
            else:
                tcmds.append(c)

        scale_avg = math.sqrt(abs(cur_mat[0] * cur_mat[3] - cur_mat[1] * cur_mat[2])) or 1.0
        sw = float(style.get("stroke-width", "1") or 1) * scale_avg
        fill = _norm_color(style.get("fill", "#000000"))
        stroke = _norm_color(style.get("stroke", "none"))
        if not fill and not stroke:
            return

        items.append(
            DrawItem(
                cmds=tcmds,
                fill=fill,
                stroke=stroke,
                stroke_width=sw,
                linecap=style.get("stroke-linecap", "butt"),
                linejoin=style.get("stroke-linejoin", "miter"),
                fill_rule=style.get("fill-rule", "nonzero"),
                opacity=eff_op,
                fill_opacity=float(style.get("fill-opacity", "1") or 1),
                stroke_opacity=float(style.get("stroke-opacity", "1") or 1),
            )
        )

    _walk(root, (1.0, 0.0, 0.0, 1.0, 0.0, 0.0), {"fill": "#000000", "stroke": "none", "_eff_opacity": "1"})
    return ParsedSVG(vx=vx, vy=vy, vw=vw, vh=vh, items=items)


def _lookup_cmyk(hex_col: str, cmyk_map: dict[str, tuple[float, float, float, float]] | None) -> tuple[float, float, float, float]:
    h = normalize_hex(hex_col)
    if cmyk_map and h in cmyk_map:
        c, m, y, k = cmyk_map[h]
        return (c / 100.0, m / 100.0, y / 100.0, k / 100.0)
    c, m, y, k = hex_to_cmyk(h)
    return (c / 100.0, m / 100.0, y / 100.0, k / 100.0)


def _blend_alpha_rgb(hex_col: str, alpha: float, bg_hex: str = "#FFFFFF") -> tuple[float, float, float]:
    r, g, b = hex_to_rgb(hex_col)
    br, bg, bb = hex_to_rgb(bg_hex)
    a = max(0.0, min(1.0, alpha))
    return (
        (r * a + br * (1 - a)) / 255.0,
        (g * a + bg * (1 - a)) / 255.0,
        (b * a + bb * (1 - a)) / 255.0,
    )


def export_pdf(
    svg_path: str | Path,
    pdf_path: str | Path,
    width_mm: float = 120.0,
    color_mode: str = "CMYK",
    bleed_mm: float = 0.0,
    crop_marks: bool = False,
    cmyk_map: dict[str, tuple[float, float, float, float]] | None = None,
    ai_compatible: bool = False,
    title: str = "Vector Logo",
) -> None:
    """Export lossless vector PDF 1.4 (or PDF-compatible Adobe Illustrator .ai)."""
    parsed = parse_svg_file(svg_path)
    mm_to_pt = 72.0 / 25.4
    aspect = parsed.vh / parsed.vw if parsed.vw else 1.0
    trim_w_mm = width_mm
    trim_h_mm = width_mm * aspect
    margin_mm = (bleed_mm + (6.0 if crop_marks else 0.0)) if (bleed_mm > 0 or crop_marks) else 0.0

    page_w = (trim_w_mm + 2 * margin_mm) * mm_to_pt
    page_h = (trim_h_mm + 2 * margin_mm) * mm_to_pt
    ox = margin_mm * mm_to_pt
    oy = margin_mm * mm_to_pt
    draw_w = trim_w_mm * mm_to_pt
    draw_h = trim_h_mm * mm_to_pt
    scale = draw_w / parsed.vw if parsed.vw else 1.0

    def _px(x: float) -> float:
        return ox + (x - parsed.vx) * scale

    def _py(y: float) -> float:
        # Flip Y axis from SVG (top-down) to PDF (bottom-up)
        return oy + draw_h - (y - parsed.vy) * scale

    lines: list[str] = ["q"]
    extgstates: dict[str, float] = {}

    def _register_alpha(alpha: float) -> str | None:
        a = round(max(0.0, min(1.0, alpha)), 2)
        if a >= 0.99:
            return None
        name = f"GS{int(a * 100)}"
        extgstates[name] = a
        return name

    # Optional white background for bleed zone in print PDF
    if bleed_mm > 0 or crop_marks:
        if color_mode == "CMYK":
            lines.append("0 0 0 0 k")
        else:
            lines.append("1 1 1 rg")
        lines.append(f"0 0 {page_w:.2f} {page_h:.2f} re f")

    # Clip strictly to TrimBox + BleedBox
    bleed_pt = bleed_mm * mm_to_pt
    lines.append(f"{ox - bleed_pt:.2f} {oy - bleed_pt:.2f} {draw_w + 2*bleed_pt:.2f} {draw_h + 2*bleed_pt:.2f} re W n")

    cap_map = {"butt": 0, "round": 1, "square": 2}
    join_map = {"miter": 0, "round": 1, "bevel": 2}

    for item in parsed.items:
        eff_fill_a = item.opacity * item.fill_opacity
        eff_stroke_a = item.opacity * item.stroke_opacity
        if not item.fill and not item.stroke:
            continue

        lines.append("q")
        gs_name = _register_alpha(eff_fill_a if item.fill else eff_stroke_a)
        if gs_name:
            lines.append(f"/{gs_name} gs")

        if item.fill:
            if color_mode == "CMYK":
                c, m, y, k = _lookup_cmyk(item.fill, cmyk_map)
                lines.append(f"{c:.4f} {m:.4f} {y:.4f} {k:.4f} k")
            else:
                r, g, b = hex_to_rgb(item.fill)
                lines.append(f"{r/255:.4f} {g/255:.4f} {b/255:.4f} rg")

        if item.stroke:
            if color_mode == "CMYK":
                c, m, y, k = _lookup_cmyk(item.stroke, cmyk_map)
                lines.append(f"{c:.4f} {m:.4f} {y:.4f} {k:.4f} K")
            else:
                r, g, b = hex_to_rgb(item.stroke)
                lines.append(f"{r/255:.4f} {g/255:.4f} {b/255:.4f} RG")
            lines.append(f"{max(0.1, item.stroke_width * scale):.3f} w")
            lines.append(f"{cap_map.get(item.linecap, 0)} J {join_map.get(item.linejoin, 0)} j")

        for c in item.cmds:
            op = c[0]
            if op == "M":
                lines.append(f"{_px(c[1]):.3f} {_py(c[2]):.3f} m")
            elif op == "L":
                lines.append(f"{_px(c[1]):.3f} {_py(c[2]):.3f} l")
            elif op == "C":
                lines.append(
                    f"{_px(c[1]):.3f} {_py(c[2]):.3f} "
                    f"{_px(c[3]):.3f} {_py(c[4]):.3f} "
                    f"{_px(c[5]):.3f} {_py(c[6]):.3f} c"
                )
            elif op == "Z":
                lines.append("h")

        eo = item.fill_rule == "evenodd"
        if item.fill and item.stroke:
            lines.append("B*" if eo else "B")
        elif item.fill:
            lines.append("f*" if eo else "f")
        else:
            lines.append("S")
        lines.append("Q")

    lines.append("Q")  # Release clip

    # Add print crop marks & hairline trim guides outside bleed
    if crop_marks:
        ml = 4.0 * mm_to_pt
        gap = max(1.5, bleed_mm) * mm_to_pt
        if color_mode == "CMYK":
            lines.append("0 0 0 1 K")
        else:
            lines.append("0 0 0 RG")
        lines.append("0.35 w")
        # 4 corners
        corners = [
            (ox, oy, -1, -1),
            (ox + draw_w, oy, 1, -1),
            (ox, oy + draw_h, -1, 1),
            (ox + draw_w, oy + draw_h, 1, 1),
        ]
        for cx, cy, sx, sy in corners:
            lines.append(f"{cx + sx * gap:.2f} {cy:.2f} m {cx + sx * (gap + ml):.2f} {cy:.2f} l S")
            lines.append(f"{cx:.2f} {cy + sy * gap:.2f} m {cx:.2f} {cy + sy * (gap + ml):.2f} l S")

    stream_bytes = ("\n".join(lines) + "\n").encode("ascii")

    # Build minimal valid PDF 1.4 object table
    gs_dict = ""
    objs: list[bytes] = []

    def _add_obj(body: bytes) -> int:
        objs.append(body)
        return len(objs)

    # 1: Catalog
    _add_obj(b"<< /Type /Catalog /Pages 2 0 R >>")
    # 2: Pages
    _add_obj(b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>")

    # Optional ExtGState objects start at 6
    gs_entries = []
    gs_objs_start = 6
    for idx, (name, alpha) in enumerate(sorted(extgstates.items())):
        obj_id = gs_objs_start + idx
        gs_entries.append(f"/{name} {obj_id} 0 R")
    if gs_entries:
        gs_dict = "/ExtGState << " + " ".join(gs_entries) + " >>"

    trim_box = f"[{ox:.2f} {oy:.2f} {ox + draw_w:.2f} {oy + draw_h:.2f}]"
    bleed_box = f"[{ox - bleed_pt:.2f} {oy - bleed_pt:.2f} {ox + draw_w + bleed_pt:.2f} {oy + draw_h + bleed_pt:.2f}]"
    media_box = f"[0 0 {page_w:.2f} {page_h:.2f}]"

    # 3: Page
    _add_obj(
        (
            f"<< /Type /Page /Parent 2 0 R /MediaBox {media_box} "
            f"/BleedBox {bleed_box} /TrimBox {trim_box} "
            f"/Resources << {gs_dict} >> /Contents 4 0 R >>"
        ).encode("ascii")
    )
    # 4: Content stream
    _add_obj(f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii") + stream_bytes + b"endstream")
    # 5: Info
    creator = "Universal Logo Studio (PDF-Compatible Vector AI)" if ai_compatible else "Universal Logo Studio Vector Engine"
    safe_title = title.encode("ascii", errors="ignore").decode("ascii") or "Vector Logo"
    _add_obj(
        (
            f"<< /Title ({safe_title}) /Creator ({creator}) "
            f"/Producer (Universal Logo Studio Pure-Python Vector PDF 1.4 {color_mode}) >>"
        ).encode("ascii")
    )
    # ExtGState objects
    for _name, alpha in sorted(extgstates.items()):
        _add_obj(f"<< /Type /ExtGState /ca {alpha:.2f} /CA {alpha:.2f} >>".encode("ascii"))

    # Write PDF file with exact xref offsets
    out = bytearray()
    out.extend(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for i, body in enumerate(objs, start=1):
        offsets.append(len(out))
        out.extend(f"{i} 0 obj\n".encode("ascii"))
        out.extend(body)
        out.extend(b"\nendobj\n")

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objs) + 1}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    out.extend(
        (
            f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R /Info 5 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("ascii")
    )

    pdf_path = Path(pdf_path)
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    pdf_path.write_bytes(bytes(out))


def export_eps(
    svg_path: str | Path,
    eps_path: str | Path,
    width_mm: float = 120.0,
    color_mode: str = "CMYK",
    cmyk_map: dict[str, tuple[float, float, float, float]] | None = None,
) -> None:
    """Export lossless Encapsulated PostScript (EPS Level 3)."""
    parsed = parse_svg_file(svg_path)
    mm_to_pt = 72.0 / 25.4
    aspect = parsed.vh / parsed.vw if parsed.vw else 1.0
    w_pt = width_mm * mm_to_pt
    h_pt = w_pt * aspect
    scale = w_pt / parsed.vw if parsed.vw else 1.0

    def _px(x: float) -> float:
        return (x - parsed.vx) * scale

    def _py(y: float) -> float:
        return h_pt - (y - parsed.vy) * scale

    lines = [
        "%!PS-Adobe-3.0 EPSF-3.0",
        f"%%BoundingBox: 0 0 {int(math.ceil(w_pt))} {int(math.ceil(h_pt))}",
        f"%%HiResBoundingBox: 0.00 0.00 {w_pt:.2f} {h_pt:.2f}",
        "%%Creator: Universal Logo Studio",
        "%%LanguageLevel: 3",
        "%%EndComments",
        "gsave",
    ]
    cap_map = {"butt": 0, "round": 1, "square": 2}
    join_map = {"miter": 0, "round": 1, "bevel": 2}

    for item in parsed.items:
        eff_a = item.opacity * item.fill_opacity
        if item.fill:
            lines.append("newpath")
            for c in item.cmds:
                op = c[0]
                if op == "M":
                    lines.append(f"{_px(c[1]):.3f} {_py(c[2]):.3f} moveto")
                elif op == "L":
                    lines.append(f"{_px(c[1]):.3f} {_py(c[2]):.3f} lineto")
                elif op == "C":
                    lines.append(
                        f"{_px(c[1]):.3f} {_py(c[2]):.3f} "
                        f"{_px(c[3]):.3f} {_py(c[4]):.3f} "
                        f"{_px(c[5]):.3f} {_py(c[6]):.3f} curveto"
                    )
                elif op == "Z":
                    lines.append("closepath")
            if color_mode == "CMYK":
                c, m, y, k = _lookup_cmyk(item.fill, cmyk_map)
                if eff_a < 0.99:
                    c, m, y, k = c * eff_a, m * eff_a, y * eff_a, k * eff_a
                lines.append(f"{c:.4f} {m:.4f} {y:.4f} {k:.4f} setcmykcolor")
            else:
                r, g, b = _blend_alpha_rgb(item.fill, eff_a)
                lines.append(f"{r:.4f} {g:.4f} {b:.4f} setrgbcolor")
            lines.append("eofill" if item.fill_rule == "evenodd" else "fill")

        if item.stroke:
            lines.append("newpath")
            for c in item.cmds:
                op = c[0]
                if op == "M":
                    lines.append(f"{_px(c[1]):.3f} {_py(c[2]):.3f} moveto")
                elif op == "L":
                    lines.append(f"{_px(c[1]):.3f} {_py(c[2]):.3f} lineto")
                elif op == "C":
                    lines.append(
                        f"{_px(c[1]):.3f} {_py(c[2]):.3f} "
                        f"{_px(c[3]):.3f} {_py(c[4]):.3f} "
                        f"{_px(c[5]):.3f} {_py(c[6]):.3f} curveto"
                    )
                elif op == "Z":
                    lines.append("closepath")
            if color_mode == "CMYK":
                c, m, y, k = _lookup_cmyk(item.stroke, cmyk_map)
                lines.append(f"{c:.4f} {m:.4f} {y:.4f} {k:.4f} setcmykcolor")
            else:
                r, g, b = _blend_alpha_rgb(item.stroke, item.opacity * item.stroke_opacity)
                lines.append(f"{r:.4f} {g:.4f} {b:.4f} setrgbcolor")
            lines.append(f"{max(0.1, item.stroke_width * scale):.3f} setlinewidth")
            lines.append(f"{cap_map.get(item.linecap, 0)} setlinecap {join_map.get(item.linejoin, 0)} setlinejoin")
            lines.append("stroke")

    lines.extend(["grestore", "showpage", "%%EOF"])
    eps_path = Path(eps_path)
    eps_path.parent.mkdir(parents=True, exist_ok=True)
    eps_path.write_text("\n".join(lines) + "\n", encoding="ascii")


def export_dxf(
    svg_path: str | Path,
    dxf_path: str | Path,
    width_mm: float = 200.0,
    flatten_steps: int = 12,
    skip_background_rect: bool = True,
) -> None:
    """Export DXF R12 (AC1009) ASCII polylines in millimeters for CNC/laser/signage."""
    parsed = parse_svg_file(svg_path)
    scale = width_mm / parsed.vw if parsed.vw else 1.0
    h_mm = parsed.vh * scale

    def _pt(x: float, y: float) -> tuple[float, float]:
        return ((x - parsed.vx) * scale, h_mm - (y - parsed.vy) * scale)

    entities: list[str] = []

    def _emit_poly(pts: list[tuple[float, float]], closed: bool, layer: str = "LOGO") -> None:
        if len(pts) < 2:
            return
        entities.extend([
            "0", "POLYLINE", "8", layer, "66", "1", "70", "1" if closed else "0",
        ])
        for px, py in pts:
            entities.extend([
                "0", "VERTEX", "8", layer,
                "10", f"{px:.4f}", "20", f"{py:.4f}", "30", "0.0",
            ])
        entities.extend(["0", "SEQEND", "8", layer])

    for idx, item in enumerate(parsed.items):
        # Skip huge full-canvas background rectangle so laser cutters don't cut a giant square
        if skip_background_rect and idx == 0 and item.fill and not item.stroke:
            xs = [c[1] for c in item.cmds if c[0] in ("M", "L")]
            ys = [c[2] for c in item.cmds if c[0] in ("M", "L")]
            if xs and ys and (max(xs) - min(xs)) >= parsed.vw * 0.96 and (max(ys) - min(ys)) >= parsed.vh * 0.96:
                continue

        cur_poly: list[tuple[float, float]] = []
        cx = cy = 0.0
        for c in item.cmds:
            op = c[0]
            if op == "M":
                if len(cur_poly) >= 2:
                    _emit_poly(cur_poly, False)
                cx, cy = c[1], c[2]
                cur_poly = [_pt(cx, cy)]
            elif op == "L":
                cx, cy = c[1], c[2]
                cur_poly.append(_pt(cx, cy))
            elif op == "C":
                x0, y0 = cx, cy
                x1, y1, x2, y2, x3, y3 = c[1], c[2], c[3], c[4], c[5], c[6]
                for s in range(1, flatten_steps + 1):
                    t = s / flatten_steps
                    mt = 1.0 - t
                    bx = mt**3 * x0 + 3 * mt**2 * t * x1 + 3 * mt * t**2 * x2 + t**3 * x3
                    by = mt**3 * y0 + 3 * mt**2 * t * y1 + 3 * mt * t**2 * y2 + t**3 * y3
                    cur_poly.append(_pt(bx, by))
                cx, cy = x3, y3
            elif op == "Z":
                if len(cur_poly) >= 2:
                    _emit_poly(cur_poly, True)
                cur_poly = []
        if len(cur_poly) >= 2:
            _emit_poly(cur_poly, False)

    dxf_lines = [
        "0", "SECTION", "2", "HEADER",
        "9", "$ACADVER", "1", "AC1009",
        "9", "$INSUNITS", "70", "4",  # millimeters
        "0", "ENDSEC",
        "0", "SECTION", "2", "ENTITIES",
        *entities,
        "0", "ENDSEC",
        "0", "EOF",
    ]
    dxf_path = Path(dxf_path)
    dxf_path.parent.mkdir(parents=True, exist_ok=True)
    dxf_path.write_text("\n".join(dxf_lines) + "\n", encoding="ascii")
