"""Cross-platform SVG -> PNG renderer with graceful fallback chain.

Order: resvg_py (bundled Rust wheel, zero OS libs) -> rsvg-convert -> cairosvg -> inkscape.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

try:
    import resvg_py

    HAS_RESVG = True
except Exception:
    HAS_RESVG = False

try:
    import cairosvg

    HAS_CAIROSVG = True
except Exception:
    HAS_CAIROSVG = False


def detect_raster_backend() -> str:
    if HAS_RESVG:
        return "resvg-py"
    if shutil.which("rsvg-convert"):
        return "rsvg-convert"
    if HAS_CAIROSVG:
        return "cairosvg"
    if shutil.which("inkscape"):
        return "inkscape"
    return "none"


def render_svg_to_png(
    svg_path: str | Path,
    png_path: str | Path,
    width: int | None = None,
    height: int | None = None,
    background: str | None = None,
) -> str:
    """Render an SVG file to PNG. Returns backend name used."""
    svg_path = Path(svg_path)
    png_path = Path(png_path)
    png_path.parent.mkdir(parents=True, exist_ok=True)
    svg_text = svg_path.read_text(encoding="utf-8")

    # 1. resvg-py (preferred: fast Rust renderer, identical across macOS/Windows/Linux)
    if HAS_RESVG:
        kwargs = {}
        if width:
            kwargs["width"] = int(width)
        if height:
            kwargs["height"] = int(height)
        if background and background != "transparent":
            kwargs["background"] = background
        png_bytes = resvg_py.svg_to_bytes(svg_string=svg_text, **kwargs)
        png_path.write_bytes(png_bytes)
        return "resvg-py"

    # 2. rsvg-convert CLI
    rsvg = shutil.which("rsvg-convert")
    if rsvg:
        cmd = [rsvg, "-f", "png", "-o", str(png_path)]
        if width:
            cmd += ["-w", str(int(width))]
        if height:
            cmd += ["-h", str(int(height))]
        if background and background != "transparent":
            cmd += ["-b", background]
        cmd.append(str(svg_path))
        subprocess.run(cmd, check=True, capture_output=True)
        return "rsvg-convert"

    # 3. cairosvg
    if HAS_CAIROSVG:
        kwargs = {}
        if width:
            kwargs["output_width"] = int(width)
        if height:
            kwargs["output_height"] = int(height)
        if background and background != "transparent":
            kwargs["background_color"] = background
        cairosvg.svg2png(url=str(svg_path), write_to=str(png_path), **kwargs)
        return "cairosvg"

    # 4. inkscape
    inkscape = shutil.which("inkscape")
    if inkscape:
        cmd = [inkscape, str(svg_path), "--export-type=png", f"--export-filename={png_path}"]
        if width:
            cmd += ["-w", str(int(width))]
        if height:
            cmd += ["-h", str(int(height))]
        subprocess.run(cmd, check=True, capture_output=True)
        return "inkscape"

    raise RuntimeError(
        "No SVG->PNG backend found. Install resvg-py (`pip install resvg-py`) or rsvg-convert/inkscape."
    )
