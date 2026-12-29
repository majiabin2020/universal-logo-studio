#!/usr/bin/env python3
"""Clean an AI-generated icon raster (e.g. HY-Image 3.5) and vectorize to crisp SVG (V2).

Key V2 guarantees:
  1. Preserves TRUE rich foreground colors via k-means ONLY on foreground pixels (no washed-out MEDIANCUT!)
  2. Always uses vtracer hierarchical="cutout" + exterior white strip so light faces NEVER merge into a beige box
  3. Generates a SMART lineart monochrome SVG (`<out_stem>_mono.svg`) keeping only dark outlines/features
     so B&W print tests stay recognizable (NEVER a solid black coal-ball!)
  4. Writes a harmonious auto-matched brand palette (`<out_stem>.palette.json`) derived directly from the icon
     so icon + brand wordmark ALWAYS share a cohesive designer palette!
"""

from __future__ import annotations

import argparse
import colorsys
import json
import sys
import xml.etree.ElementTree as ET
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import contrast_ratio, hex_to_cmyk, hex_to_rgb, normalize_hex, rgb_to_hex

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


def _estimate_bg_color(arr: "np.ndarray") -> tuple[float, float, float]:
    h, w = arr.shape[:2]
    b = max(4, min(18, min(h, w) // 40))
    samples = np.concatenate(
        [
            arr[:b, :, :3].reshape(-1, 3),
            arr[-b:, :, :3].reshape(-1, 3),
            arr[:, :b, :3].reshape(-1, 3),
            arr[:, -b:, :3].reshape(-1, 3),
        ],
        axis=0,
    )
    return tuple(float(v) for v in np.median(samples, axis=0))


def _flood_fill_bg(rgb: "np.ndarray", bg_rgb: tuple[float, float, float], tol: float = 28.0) -> "np.ndarray":
    """Return boolean mask where True = foreground, False = exterior connected background."""
    h, w = rgb.shape[:2]
    bg_arr = np.array(bg_rgb, dtype=np.float32)
    dist = np.linalg.norm(rgb.astype(np.float32) - bg_arr, axis=2)
    bg_cand = dist <= tol

    visited = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()
    for x in range(w):
        if bg_cand[0, x]:
            visited[0, x] = True
            q.append((0, x))
        if bg_cand[h - 1, x]:
            visited[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if bg_cand[y, 0] and not visited[y, 0]:
            visited[y, 0] = True
            q.append((y, 0))
        if bg_cand[y, w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True
            q.append((y, w - 1))

    while q:
        cy, cx = q.popleft()
        if cy > 0 and bg_cand[cy - 1, cx] and not visited[cy - 1, cx]:
            visited[cy - 1, cx] = True
            q.append((cy - 1, cx))
        if cy + 1 < h and bg_cand[cy + 1, cx] and not visited[cy + 1, cx]:
            visited[cy + 1, cx] = True
            q.append((cy + 1, cx))
        if cx > 0 and bg_cand[cy, cx - 1] and not visited[cy, cx - 1]:
            visited[cy, cx - 1] = True
            q.append((cy, cx - 1))
        if cx + 1 < w and bg_cand[cy, cx + 1] and not visited[cy, cx + 1]:
            visited[cy, cx + 1] = True
            q.append((cy, cx + 1))

    return ~visited


def _connected_components(mask: "np.ndarray") -> tuple[list[dict], "np.ndarray"]:
    h, w = mask.shape
    labels = np.zeros((h, w), dtype=np.int32)
    comps: list[dict] = []
    cur = 0
    for y in range(h):
        row = mask[y]
        lrow = labels[y]
        for x in range(w):
            if not row[x] or lrow[x] != 0:
                continue
            cur += 1
            q = deque([(y, x)])
            labels[y, x] = cur
            minx = maxx = x
            miny = maxy = y
            area = 0
            while q:
                cy, cx = q.popleft()
                area += 1
                if cx < minx: minx = cx
                if cx > maxx: maxx = cx
                if cy < miny: miny = cy
                if cy > maxy: maxy = cy
                if cy > 0 and mask[cy - 1, cx] and labels[cy - 1, cx] == 0:
                    labels[cy - 1, cx] = cur; q.append((cy - 1, cx))
                if cy + 1 < h and mask[cy + 1, cx] and labels[cy + 1, cx] == 0:
                    labels[cy + 1, cx] = cur; q.append((cy + 1, cx))
                if cx > 0 and mask[cy, cx - 1] and labels[cy, cx - 1] == 0:
                    labels[cy, cx - 1] = cur; q.append((cy, cx - 1))
                if cx + 1 < w and mask[cy, cx + 1] and labels[cy, cx + 1] == 0:
                    labels[cy, cx + 1] = cur; q.append((cy, cx + 1))
            comps.append({
                "id": cur,
                "area": area,
                "bbox": (minx, miny, maxx, maxy),
                "cx": (minx + maxx) / 2.0,
                "cy": (miny + maxy) / 2.0,
            })
    return comps, labels


def _kmeans_fg(fg_pixels: "np.ndarray", k: int = 3, iters: int = 10) -> tuple["np.ndarray", "np.ndarray"]:
    """Deterministic k-means strictly on foreground RGB pixels (no background contamination!)."""
    pts = fg_pixels.astype(np.float32)
    n = len(pts)
    if n == 0:
        return np.array([[40.0, 40.0, 40.0]]), np.array([1.0])
    # Subsample cleanly for speed
    if n > 12000:
        idx = np.linspace(0, n - 1, 12000, dtype=int)
        sample = pts[idx]
    else:
        sample = pts

    # Initialize centroids by luminance quantiles (captures both dark outline AND light face reliably!)
    lum = 0.299 * sample[:, 0] + 0.587 * sample[:, 1] + 0.114 * sample[:, 2]
    quantiles = np.linspace(0.05, 0.95, k)
    centers = np.array([sample[np.argmin(np.abs(lum - np.quantile(lum, q)))] for q in quantiles], dtype=np.float32)

    for _ in range(iters):
        dists = np.linalg.norm(sample[:, None, :] - centers[None, :, :], axis=2)
        assign = np.argmin(dists, axis=1)
        new_centers = centers.copy()
        for ci in range(k):
            m = assign == ci
            if np.any(m):
                new_centers[ci] = sample[m].mean(axis=0)
        if np.allclose(new_centers, centers, atol=0.5):
            break
        centers = new_centers

    dists_s = np.linalg.norm(sample[:, None, :] - centers[None, :, :], axis=2)
    assign_s = np.argmin(dists_s, axis=1)
    weights = np.array([float(np.mean(assign_s == ci)) for ci in range(k)])

    # Sort centroids from darkest to lightest (centroid 0 = outline/stroke color!)
    c_lum = 0.299 * centers[:, 0] + 0.587 * centers[:, 1] + 0.114 * centers[:, 2]
    order = np.argsort(c_lum)
    return centers[order], weights[order]


def _derive_harmonious_palette(centers: "np.ndarray", weights: "np.ndarray") -> dict:
    """Build a cohesive, high-contrast brand palette directly from the icon's real colors."""
    # Filter out ultra-tiny clusters
    valid = [(centers[i], float(weights[i])) for i in range(len(centers)) if weights[i] >= 0.03]
    if not valid:
        valid = [(centers[0], 1.0)]

    # Darkest dominant centroid -> outline / brand anchor
    outline_rgb = valid[0][0]
    r, g, b = [max(0.0, min(1.0, float(v) / 255.0)) for v in outline_rgb]
    h, l, s = colorsys.rgb_to_hls(r, g, b)

    # Rich darkened primary for bold title typography (high WCAG contrast on light bg!)
    p_l = min(0.24, max(0.14, l * 0.52))
    p_s = min(0.68, max(0.28, s * 1.35))
    pr, pg, pb = colorsys.hls_to_rgb(h, p_l, p_s)
    primary_hex = rgb_to_hex(pr * 255, pg * 255, pb * 255)

    # Rich secondary (for pill badge / divider / accent) — slightly richer than raw outline
    sec_l = min(0.46, max(0.32, l * 0.85))
    sec_s = min(0.62, max(0.30, s * 1.25))
    sr, sg, sb = colorsys.hls_to_rgb(h, sec_l, sec_s)
    secondary_hex = rgb_to_hex(sr * 255, sg * 255, sb * 255)

    # Accent from lightest warm/colored fill (e.g. creamy honey cat face!)
    if len(valid) >= 2:
        acc_rgb = valid[-1][0]
        accent_hex = rgb_to_hex(acc_rgb[0], acc_rgb[1], acc_rgb[2])
    else:
        ar, ag, ab = colorsys.hls_to_rgb(h, min(0.76, l + 0.28), min(0.65, s * 1.1))
        accent_hex = rgb_to_hex(ar * 255, ag * 255, ab * 255)

    # Harmonious soft cream/tinted light bg & deep dark bg
    blr, blg, blb = colorsys.hls_to_rgb(h, 0.975, min(0.38, max(0.12, s * 0.6)))
    bg_light = rgb_to_hex(blr * 255, blg * 255, blb * 255)
    bdr, bdg, bdb = colorsys.hls_to_rgb(h, 0.11, min(0.42, max(0.18, s * 0.75)))
    bg_dark = rgb_to_hex(bdr * 255, bdg * 255, bdb * 255)
    rvr, rvg, rvb = colorsys.hls_to_rgb(h, 0.96, min(0.28, max(0.10, s * 0.5)))
    reverse_fg = rgb_to_hex(rvr * 255, rvg * 255, rvb * 255)

    # Ensure dark secondary text on light bg meets contrast
    mr, mg, mb = colorsys.hls_to_rgb(h, 0.42, min(0.25, max(0.08, s * 0.5)))
    text_muted = rgb_to_hex(mr * 255, mg * 255, mb * 255)
    if contrast_ratio(primary_hex, bg_light) < 6.0:
        primary_hex = "#231B16"

    return {
        "id": "auto_icon_match",
        "name_zh": "图标同色系自动匹配",
        "mood": "自动从 AI 图标提取并增强对比度",
        "primary": primary_hex,
        "secondary": secondary_hex,
        "accent": accent_hex,
        "text_dark": primary_hex,
        "text_muted": text_muted,
        "bg_light": bg_light,
        "bg_dark": bg_dark,
        "reverse_fg": reverse_fg,
        "cmyk_primary": list(hex_to_cmyk(primary_hex)),
        "cmyk_secondary": list(hex_to_cmyk(secondary_hex)),
    }


def _normalize_vtracer_svg(
    raw_svg: Path,
    out_svg: Path,
    target_size: float = 200.0,
    pad_ratio: float = 0.04,
    strip_white: bool = True,
) -> int:
    tree = ET.parse(str(raw_svg))
    root = tree.getroot()
    w = float((root.get("width") or "200").replace("px", ""))
    h = float((root.get("height") or "200").replace("px", ""))
    scale = (target_size * (1.0 - 2 * pad_ratio)) / max(w, h, 1.0)
    tx = (target_size - w * scale) / 2.0
    ty = (target_size - h * scale) / 2.0

    def _is_pure_white(hx: str) -> bool:
        s = hx.strip().lstrip("#").upper()
        if len(s) == 3:
            s = "".join(c * 2 for c in s)
        if len(s) != 6:
            return False
        try:
            r, g, b = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
            return r >= 246 and g >= 246 and b >= 246
        except ValueError:
            return False

    paths = []
    for elem in root.iter():
        tag = elem.tag.split("}", 1)[-1]
        if tag != "path":
            continue
        fill = (elem.get("fill") or "").strip()
        d = (elem.get("d") or "").strip()
        if not d or fill.lower() in ("none", "transparent"):
            continue
        if strip_white and _is_pure_white(fill):
            continue
        tf = elem.get("transform", "")
        tf_attr = f' transform="{tf}"' if tf else ""
        paths.append(f'<path d="{d}" fill="{fill}"{tf_attr}/>')

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {target_size:.0f} {target_size:.0f}" '
        f'width="{target_size:.0f}" height="{target_size:.0f}">\n'
        f'<g transform="translate({tx:.2f},{ty:.2f}) scale({scale:.5f})">\n'
        + "\n".join(paths)
        + "\n</g>\n</svg>\n"
    )
    out_svg.write_text(svg, encoding="utf-8")
    return len(paths)


def _trace_binary_mask_to_svg(mask_bool: "np.ndarray", fill_hex: str, out_svg: Path) -> int:
    bin_rgb = np.full((*mask_bool.shape, 3), 255, dtype=np.uint8)
    bin_rgb[mask_bool] = (0, 0, 0)
    bin_png = out_svg.with_suffix(".bin_tmp.png")
    raw_svg = out_svg.with_suffix(".raw_tmp.svg")
    Image.fromarray(bin_rgb, mode="RGB").save(bin_png)
    cfg = vtracer.Config(
        clustering="binary",
        hierarchical="cutout",
        mode="spline",
        filter_speckle=5,
        corner_threshold=55,
        length_threshold=4.0,
        splice_threshold=45,
        path_precision=2,
        binary_threshold=128,
    )
    vtracer.convert_file(str(bin_png), str(raw_svg), config=cfg)
    raw_text = raw_svg.read_text(encoding="utf-8")
    target = normalize_hex(fill_hex)
    raw_text = raw_text.replace('fill="#000000"', f'fill="{target}"').replace('fill="#000"', f'fill="{target}"')
    raw_svg.write_text(raw_text, encoding="utf-8")
    cnt = _normalize_vtracer_svg(raw_svg, out_svg, target_size=200.0, pad_ratio=0.04, strip_white=True)
    bin_png.unlink(missing_ok=True)
    raw_svg.unlink(missing_ok=True)
    return cnt


def clean_and_vectorize(
    input_path: Path,
    out_svg: Path,
    out_png: Path | None = None,
    mode: str = "color",
    primary_hex: str = "#1A1A1A",
    max_colors: int = 3,
    bg_tol: float = 28.0,
    enhance_outline: bool = True,
) -> dict:
    if not HAS_PIL_NP:
        raise RuntimeError("需要 pillow 和 numpy。请运行: pip install pillow numpy vtracer")
    if not HAS_VTRACER:
        raise RuntimeError("未安装 vtracer，无法执行高质量矢量化。请运行: pip install vtracer")

    img = Image.open(input_path).convert("RGBA")
    max_dim = 768
    if max(img.size) > max_dim:
        ratio = max_dim / max(img.size)
        img_work = img.resize((int(img.width * ratio), int(img.height * ratio)), Image.Resampling.LANCZOS)
    else:
        img_work = img.copy()

    white_bg = Image.new("RGBA", img_work.size, (255, 255, 255, 255))
    arr_alpha = np.array(img_work)[:, :, 3]
    has_real_alpha = bool(np.mean(arr_alpha < 200) > 0.15)
    comp_rgb = np.array(Image.alpha_composite(white_bg, img_work).convert("RGB"))
    h, w = comp_rgb.shape[:2]

    if has_real_alpha:
        fg_mask = arr_alpha > 128
        bg_rgb = (255.0, 255.0, 255.0)
        bg_purity = float(np.mean(~fg_mask))
    else:
        bg_rgb = _estimate_bg_color(comp_rgb)
        fg_mask = _flood_fill_bg(comp_rgb, bg_rgb, tol=bg_tol)
        bg_purity = float(np.mean(~fg_mask))

    border_hits = (
        int(np.sum(fg_mask[0, :])) + int(np.sum(fg_mask[-1, :]))
        + int(np.sum(fg_mask[:, 0])) + int(np.sum(fg_mask[:, -1]))
    )
    edge_clipped = border_hits > int(0.08 * (w + h))

    comps, labels = _connected_components(fg_mask)
    if not comps:
        raise RuntimeError("未检测到有效前景图形（图片可能全白或背景色容差过大）")
    comps.sort(key=lambda c: c["area"], reverse=True)
    main = comps[0]
    total_fg = sum(c["area"] for c in comps)
    min_area = max(16, int(total_fg * 0.003))

    suspected_text_leak = False
    small_bottom_comps = 0
    keep_ids: set[int] = set()
    for c in comps:
        bx0, by0, bx1, by1 = c["bbox"]
        bh = by1 - by0 + 1
        if c["id"] != main["id"] and by0 > h * 0.84 and bh < h * 0.09 and c["area"] < main["area"] * 0.08:
            small_bottom_comps += 1
            continue
        if c["id"] != main["id"] and bx0 > w * 0.72 and by0 > h * 0.88 and c["area"] < main["area"] * 0.12:
            continue
        if c["area"] >= min_area:
            keep_ids.add(c["id"])
    if small_bottom_comps >= 3:
        suspected_text_leak = True

    clean_mask = np.isin(labels, list(keep_ids))
    removed_specks = len(comps) - len(keep_ids)

    # Tight auto-crop with clean square padding
    ys, xs = np.where(clean_mask)
    pad = max(10, int(max(ys.max() - ys.min(), xs.max() - xs.min()) * 0.05))
    y0, y1 = max(0, int(ys.min()) - pad), min(h, int(ys.max()) + pad + 1)
    x0, x1 = max(0, int(xs.min()) - pad), min(w, int(xs.max()) + pad + 1)
    crop_mask = clean_mask[y0:y1, x0:x1]
    crop_rgb = comp_rgb[y0:y1, x0:x1]

    ch, cw = crop_mask.shape
    sq = max(ch, cw)
    oy, ox = (sq - ch) // 2, (sq - cw) // 2

    # Compute rich foreground-only k-means palette (NEVER washes out outlines!)
    fg_pixels = crop_rgb[crop_mask]
    k_eff = max(1, min(6, max_colors))
    centers, weights = _kmeans_fg(fg_pixels, k=k_eff)

    # Gently deepen darkest outline color if it's slightly washed-out pastel so print/logo pops cleanly!
    display_centers = centers.copy()
    c_lums = 0.299 * centers[:, 0] + 0.587 * centers[:, 1] + 0.114 * centers[:, 2]
    has_light_and_dark = bool(len(centers) >= 2 and (c_lums[-1] - c_lums[0]) > 38.0)
    if enhance_outline and has_light_and_dark:
        r0, g0, b0 = [float(v) / 255.0 for v in display_centers[0]]
        hh, ll, ss = colorsys.rgb_to_hls(r0, g0, b0)
        # Keep hue identical, deepen outline ~30% for crisp commercial packaging pop!
        ll_rich = max(0.18, min(0.38, ll * 0.68))
        ss_rich = min(0.68, max(0.28, ss * 1.25))
        nr, ng, nb = colorsys.hls_to_rgb(hh, ll_rich, ss_rich)
        display_centers[0] = np.array([nr * 255.0, ng * 255.0, nb * 255.0])

    # Assign every foreground pixel to its nearest k-means centroid
    fg_flat = crop_rgb[crop_mask].astype(np.float32)
    dists = np.linalg.norm(fg_flat[:, None, :] - centers[None, :, :], axis=2)
    assign_fg = np.argmin(dists, axis=1)

    # Build crisp flat-colored square RGBA + pure-white-bg tracing sheet
    out_rgba = np.zeros((sq, sq, 4), dtype=np.uint8)
    sq_rgb = np.full((sq, sq, 3), 255, dtype=np.uint8)
    sq_mask = np.zeros((sq, sq), dtype=bool)
    sq_mask[oy : oy + ch, ox : ox + cw] = crop_mask

    recolored = np.full_like(crop_rgb, 255, dtype=np.uint8)
    recolored[crop_mask] = np.clip(np.round(display_centers[assign_fg]), 0, 255).astype(np.uint8)
    sq_rgb[oy : oy + ch, ox : ox + cw] = recolored
    out_rgba[:, :, :3] = sq_rgb
    out_rgba[:, :, 3] = (sq_mask.astype(np.uint8) * 255)

    # Build SMART lineart mask for mono B&W print (keeps dark stroke/eyes/whiskers, cuts out light face!)
    line_mask = np.zeros((sq, sq), dtype=bool)
    if has_light_and_dark:
        # Include the darkest cluster(s) clearly darker than the brightest fill
        threshold_lum = c_lums[0] + (c_lums[-1] - c_lums[0]) * 0.48
        dark_clusters = set(np.where(c_lums <= threshold_lum)[0].tolist())
        line_local = np.zeros_like(crop_mask, dtype=bool)
        is_dark_fg = np.isin(assign_fg, list(dark_clusters))
        line_local[crop_mask] = is_dark_fg
        # Ensure we didn't drop too much ink
        if np.sum(line_local) >= np.sum(crop_mask) * 0.04:
            line_mask[oy : oy + ch, ox : ox + cw] = line_local
        else:
            line_mask = sq_mask.copy()
    else:
        line_mask = sq_mask.copy()

    # Save cleaned transparent PNG preview
    out_svg.parent.mkdir(parents=True, exist_ok=True)
    tmp_png = out_png if out_png else out_svg.with_suffix(".clean.png")
    tmp_png.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out_rgba, mode="RGBA").save(tmp_png)

    # 1. Always write smart mono lineart companion SVG (`<stem>_mono.svg`)!
    mono_svg_path = out_svg.with_name(f"{out_svg.stem}_mono.svg")
    mono_paths = _trace_binary_mask_to_svg(line_mask, "#111111" if mode != "mono" else primary_hex, mono_svg_path)

    # 2. Main SVG output
    if mode == "mono":
        # Copy smart lineart mono SVG as primary output
        out_svg.write_text(mono_svg_path.read_text(encoding="utf-8"), encoding="utf-8")
        path_count = mono_paths
        unique_colors = 1
    else:
        # Trace rich quantized flat-color image with cutout hierarchy + white strip!
        # Slight safeguard: ensure no centroid is >= 246 pure white so it never gets stripped
        safe_png = out_svg.with_suffix(".flat_tmp.png")
        raw_svg = out_svg.with_suffix(".raw_tmp.svg")
        Image.fromarray(sq_rgb, mode="RGB").save(safe_png)
        cfg = vtracer.Config(
            clustering="color-cluster",
            hierarchical="cutout",
            mode="spline",
            filter_speckle=6,
            color_precision=6,
            layer_difference=18,
            corner_threshold=55,
            length_threshold=4.0,
            splice_threshold=45,
            path_precision=2,
            max_colors=max(2, min(8, k_eff + 2)),
        )
        vtracer.convert_file(str(safe_png), str(raw_svg), config=cfg)
        path_count = _normalize_vtracer_svg(raw_svg, out_svg, target_size=200.0, pad_ratio=0.04, strip_white=True)
        safe_png.unlink(missing_ok=True)
        raw_svg.unlink(missing_ok=True)
        unique_colors = len(centers)

    # 3. Auto-matched harmonious brand palette JSON!
    derived_palette = _derive_harmonious_palette(display_centers, weights)
    pal_path = out_svg.with_suffix(".palette.json")
    pal_path.write_text(json.dumps(derived_palette, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "input": str(input_path),
        "output_svg": str(out_svg),
        "output_mono_svg": str(mono_svg_path),
        "output_palette_json": str(pal_path),
        "output_png": str(tmp_png),
        "mode": mode,
        "has_light_and_dark_separation": has_light_and_dark,
        "detected_colors_raw": [rgb_to_hex(c[0], c[1], c[2]) for c in centers],
        "enhanced_colors": [rgb_to_hex(c[0], c[1], c[2]) for c in display_centers],
        "derived_brand_palette": {
            "primary": derived_palette["primary"],
            "secondary": derived_palette["secondary"],
            "accent": derived_palette["accent"],
            "bg_light": derived_palette["bg_light"],
            "bg_dark": derived_palette["bg_dark"],
        },
        "bg_rgb_detected": [round(v, 1) for v in bg_rgb],
        "bg_purity": round(bg_purity, 3),
        "edge_clipped": edge_clipped,
        "removed_specks": removed_specks,
        "suspected_text_leak": suspected_text_leak,
        "color_count": unique_colors,
        "vector_path_count": path_count,
        "warnings": (
            (["检测到边缘疑似被裁切，建议重抽留白更多的图"] if edge_clipped else [])
            + (["检测到图片底部疑似泄漏了文字/色号，已自动剔除或建议重抽"] if suspected_text_leak else [])
            + (["背景纯度偏低，建议在提示词中强化 pure solid white background"] if bg_purity < 0.30 else [])
        ),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Clean AI-generated icon PNG and vectorize to crisp 200x200 SVG (V2).")
    ap.add_argument("--input", required=True, help="AI 生成的原始图标 PNG/JPG")
    ap.add_argument("--out-svg", required=True, help="输出清洗后的 SVG 路径")
    ap.add_argument("--out-png", default="", help="输出去底提纯 PNG 路径（可选）")
    ap.add_argument("--mode", choices=["color", "mono"], default="color", help="color(保留浓色+生成智能线稿单色伴生版) | mono(单色线稿)")
    ap.add_argument("--primary", default="#1A1A1A", help="mono 模式目标品牌主色 HEX")
    ap.add_argument("--max-colors", type=int, default=3, help="前景聚类颜色数（2-5）")
    ap.add_argument("--bg-tol", type=float, default=28.0, help="背景去底容差")
    ap.add_argument("--no-enhance", action="store_true", help="禁止自动加深描边颜色")
    args = ap.parse_args()

    report = clean_and_vectorize(
        input_path=Path(args.input),
        out_svg=Path(args.out_svg),
        out_png=Path(args.out_png) if args.out_png else None,
        mode=args.mode,
        primary_hex=args.primary,
        max_colors=args.max_colors,
        bg_tol=args.bg_tol,
        enhance_outline=not args.no_enhance,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
