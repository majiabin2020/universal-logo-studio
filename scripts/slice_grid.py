#!/usr/bin/env python3
"""Slice a 2x3 (6-concept) or 2x2 (4-concept) logo grid sheet into crisp individual PNGs.

Also renders a numbered picker preview (`grid_numbered.png`) labeled 01..06 so users can
easily say "pick #02" or "use #04"!
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    import numpy as np
    from PIL import Image, ImageDraw

    HAS_PIL = True
except Exception:
    HAS_PIL = False

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import get_font_pairings
from _font_outline import layout_text_to_paths
from _raster_render import render_svg_to_png


def slice_grid(
    input_path: Path,
    out_dir: Path,
    rows: int = 2,
    cols: int = 3,
    trim_ratio: float = 0.03,
) -> dict:
    if not HAS_PIL:
        raise RuntimeError("需要 pillow 和 numpy")

    im = Image.open(input_path).convert("RGB")
    w, h = im.size
    out_dir.mkdir(parents=True, exist_ok=True)

    cell_w = w / cols
    cell_h = h / rows
    cells = []

    numbered = im.copy()
    draw = ImageDraw.Draw(numbered)
    pairing = get_font_pairings()["modern_sans"]

    idx = 0
    for r in range(rows):
        for c in range(cols):
            idx += 1
            x0 = int(round(c * cell_w + cell_w * trim_ratio))
            x1 = int(round((c + 1) * cell_w - cell_w * trim_ratio))
            y0 = int(round(r * cell_h + cell_h * trim_ratio))
            y1 = int(round((r + 1) * cell_h - cell_h * trim_ratio))
            sub = im.crop((x0, y0, x1, y1))

            # Tightly auto-crop around non-white foreground inside this cell with balanced padding
            arr = np.array(sub)
            lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
            mask = lum < 245
            if np.any(mask):
                ys, xs = np.where(mask)
                cw_fg = int(xs.max() - xs.min() + 1)
                ch_fg = int(ys.max() - ys.min() + 1)
                pad = max(18, int(max(cw_fg, ch_fg) * 0.14))
                cx0 = max(0, int(xs.min()) - pad)
                cx1 = min(sub.width, int(xs.max()) + pad + 1)
                cy0 = max(0, int(ys.min()) - pad)
                cy1 = min(sub.height, int(ys.max()) + pad + 1)
                cropped = sub.crop((cx0, cy0, cx1, cy1))
                # Center onto clean square pure-white canvas
                sq = max(cropped.width, cropped.height)
                canvas = Image.new("RGB", (sq, sq), (255, 255, 255))
                canvas.paste(cropped, ((sq - cropped.width) // 2, (sq - cropped.height) // 2))
                sub_out = canvas
            else:
                sub_out = sub

            out_cell = out_dir / f"cell_{idx:02d}.png"
            sub_out.save(out_cell)
            cells.append({"index": idx, "row": r + 1, "col": c + 1, "path": str(out_cell), "size": list(sub_out.size)})

            # Draw clean crisp numbered badge onto overview sheet
            bx, by = int(round(c * cell_w + 18)), int(round(r * cell_h + 18))
            draw.rounded_rectangle((bx, by, bx + 62, by + 38), radius=10, fill=(24, 24, 22))
            draw.rectangle((int(round(c * cell_w)), int(round(r * cell_h)), int(round((c + 1) * cell_w)) - 1, int(round((r + 1) * cell_h)) - 1), outline=(228, 224, 216), width=2)
            svg_badge = (
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 62 38" width="62" height="38">'
                + "".join(layout_text_to_paths(f"{idx:02d}", 20, 31, 26, "#FFFFFF", pairing, role="en", align="middle")["paths"])
                + "</svg>"
            )
            ts = out_dir / f"_b{idx}.svg"
            tp = out_dir / f"_b{idx}.png"
            ts.write_text(svg_badge, encoding="utf-8")
            render_svg_to_png(ts, tp, width=62)
            bim = Image.open(tp).convert("RGBA")
            numbered.paste(bim, (bx, by), bim)
            ts.unlink(missing_ok=True)
            tp.unlink(missing_ok=True)

    numbered_path = out_dir / "grid_numbered.png"
    numbered.save(numbered_path)
    return {"input": str(input_path), "rows": rows, "cols": cols, "grid_numbered": str(numbered_path), "cells": cells}


def main() -> None:
    ap = argparse.ArgumentParser(description="Slice a 2x3 or 2x2 logo fusion sheet into individual PNGs.")
    ap.add_argument("--input", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--rows", type=int, default=2)
    ap.add_argument("--cols", type=int, default=3)
    ap.add_argument("--trim-ratio", type=float, default=0.03)
    args = ap.parse_args()
    print(json.dumps(slice_grid(Path(args.input), Path(args.out_dir), args.rows, args.cols, args.trim_ratio), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
