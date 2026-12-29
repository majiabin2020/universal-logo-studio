"""Designer-grade procedural SVG logo marks (normalized to 200x200 viewBox).

Each mark returns pure SVG primitives (zero text unless explicitly outlined
via fontTools) so outputs stay razor-sharp at any scale and 100% lossless.
"""

from __future__ import annotations

import math
from typing import Any

from _font_outline import make_centered_outlined_text


def _arc_points(cx: float, cy: float, r: float, a0_deg: float, a1_deg: float, steps: int = 24) -> list[tuple[float, float]]:
    pts = []
    for i in range(steps + 1):
        a = math.radians(a0_deg + (a1_deg - a0_deg) * i / steps)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _hex_points(cx: float, cy: float, r: float, rot_deg: float = -90.0) -> str:
    pts = []
    for i in range(6):
        a = math.radians(rot_deg + i * 60.0)
        pts.append(f"{cx + r * math.cos(a):.2f},{cy + r * math.sin(a):.2f}")
    return " ".join(pts)


def render_mark(
    mark_id: str,
    primary: str,
    secondary: str,
    accent: str,
    bg: str,
    monogram_letters: str = "A",
    pairing: dict[str, Any] | None = None,
) -> str:
    """Return SVG inner markup in 0..200 coordinate space."""
    p, s, a = primary, secondary, accent
    m = mark_id or "arch_portal"

    if m == "arch_portal":
        # Architectural portal with refined negative-space arch & warm keystone
        return (
            f'<path d="M40 170 L40 84 A60 60 0 0 1 160 84 L160 170 L128 170 L128 96 '
            f'A28 28 0 0 0 72 96 L72 170 Z" fill="{p}"/>'
            f'<path d="M88 170 L88 114 A12 12 0 0 1 112 114 L112 170 Z" fill="{s}"/>'
            f'<circle cx="100" cy="54" r="8" fill="{s}"/>'
            f'<rect x="28" y="166" width="144" height="10" rx="2" fill="{p}"/>'
        )

    if m == "diamond_star":
        # Minimalist luxury celestial four-point star inside delicate diamond frame
        return (
            f'<polygon points="100,18 182,100 100,182 18,100" fill="none" stroke="{s}" stroke-width="4.5"/>'
            f'<polygon points="100,36 164,100 100,164 36,100" fill="none" stroke="{p}" stroke-width="2"/>'
            f'<path d="M100 44 C104 82 118 96 156 100 C118 104 104 118 100 156 '
            f'C96 118 82 104 44 100 C82 96 96 82 100 44 Z" fill="{p}"/>'
            f'<circle cx="100" cy="100" r="9" fill="{s}"/>'
        )

    if m == "monogram_hex":
        # Architectural double-outline hexagon crest with crisp fontTools-outlined monogram
        letters = (monogram_letters or "A")[:2].upper()
        letter_svg = ""
        if pairing is not None:
            size = 76 if len(letters) == 1 else 58
            parts = make_centered_outlined_text(letters, 100, 100, size, p, pairing, role="monogram", max_width=102)
            letter_svg = "".join(parts)
        if not letter_svg:
            letter_svg = (
                f'<path d="M100 62 L134 134 L120 134 L112 116 L88 116 L80 134 L66 134 Z '
                f'M100 84 L92 104 L108 104 Z" fill="{p}" fill-rule="evenodd"/>'
            )
        return (
            f'<polygon points="{_hex_points(100, 100, 84)}" fill="none" stroke="{p}" stroke-width="7"/>'
            f'<polygon points="{_hex_points(100, 100, 70)}" fill="none" stroke="{s}" stroke-width="2.5"/>'
            f'{letter_svg}'
            f'<circle cx="100" cy="16" r="5" fill="{s}"/>'
            f'<circle cx="100" cy="184" r="5" fill="{s}"/>'
        )

    if m == "prism_orbit":
        # Modern SaaS layered isometric prism / kinetic chevron mark
        return (
            f'<path d="M36 74 L100 32 L164 74 L100 116 Z" fill="{p}"/>'
            f'<path d="M36 106 L100 148 L164 106 L164 126 L100 168 L36 126 Z" fill="{s}"/>'
            f'<circle cx="100" cy="74" r="14" fill="{bg}"/>'
            f'<circle cx="100" cy="74" r="6" fill="{a}"/>'
        )

    if m == "modular_grid":
        # Swiss 3x3 precision modular grid with crisp negative-space river diagonal
        cells = []
        gap = 12
        cell = 44
        start = 22
        accent_cells = {(0, 2), (1, 1), (2, 0)}
        skip_cells = {(0, 1), (2, 1)}
        for r in range(3):
            for c in range(3):
                if (r, c) in skip_cells:
                    continue
                x = start + c * (cell + gap)
                y = start + r * (cell + gap)
                col = s if (r, c) in accent_cells else p
                rad = 10 if (r, c) == (1, 1) else 5
                cells.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="{rad}" fill="{col}"/>')
        # Add clean crisp diagonal bridge connecting center
        cells.append(f'<rect x="78" y="22" width="44" height="44" rx="22" fill="{p}" fill-opacity="0.22"/>')
        cells.append(f'<rect x="78" y="134" width="44" height="44" rx="22" fill="{p}" fill-opacity="0.22"/>')
        return "".join(cells)

    if m == "nexus_hex":
        # Interlocking dual hexagon ribbon (AI / consulting / network)
        return (
            f'<path d="M100 22 L162 58 L162 108 L138 94 L138 72 L100 50 L62 72 L62 128 L100 150 L100 178 '
            f'L38 142 L38 58 Z" fill="{p}"/>'
            f'<path d="M100 178 L162 142 L162 118 L100 154 L100 178 Z" fill="{s}"/>'
            f'<path d="M100 66 L138 88 L138 128 L100 150 L100 122 L114 114 L114 102 L100 94 Z" fill="{s}"/>'
            f'<circle cx="100" cy="100" r="10" fill="{a}"/>'
        )

    if m == "pillar_balance":
        # Classical modern twin pillar / balanced axis (finance, legal, advisory)
        return (
            f'<rect x="34" y="34" width="132" height="14" rx="3" fill="{p}"/>'
            f'<rect x="34" y="154" width="132" height="14" rx="3" fill="{p}"/>'
            f'<rect x="46" y="60" width="24" height="82" rx="2" fill="{p}"/>'
            f'<rect x="130" y="60" width="24" height="82" rx="2" fill="{p}"/>'
            f'<polygon points="100,58 118,101 100,144 82,101" fill="{s}"/>'
            f'<circle cx="100" cy="101" r="6" fill="{bg}"/>'
        )

    if m == "zen_mountain_seal":
        # Serene neo-Chinese twin peaks (true evenodd negative-space snowcaps!) + water arc + vermilion seal dot
        return (
            f'<circle cx="100" cy="96" r="76" fill="none" stroke="{p}" stroke-width="4.5"/>'
            f'<path d="M36 124 L76 66 L104 106 L128 74 L164 124 Z '
            f'M76 72 L86 86 L74 94 L66 84 Z M128 80 L136 90 L126 95 L120 88 Z" '
            f'fill="{p}" fill-rule="evenodd"/>'
            f'<path d="M44 138 Q100 154 156 138" fill="none" stroke="{s}" stroke-width="5" stroke-linecap="round"/>'
            f'<rect x="128" y="42" width="16" height="16" rx="2" fill="{s}"/>'
        )

    if m == "horizon_wave":
        # Minimal rising sun over gentle wave inside clean circle
        return (
            f'<circle cx="100" cy="78" r="30" fill="{s}"/>'
            f'<path d="M26 112 C56 88 86 136 118 112 C142 94 158 106 174 100 L174 128 '
            f'C152 138 136 124 114 138 C82 158 54 116 26 138 Z" fill="{p}"/>'
            f'<path d="M36 150 C68 130 100 172 136 148 C150 139 160 144 168 142 L168 158 '
            f'C152 164 140 160 124 168 C94 182 64 152 36 168 Z" fill="{p}" fill-opacity="0.45"/>'
        )

    if m == "botanical_leaf":
        # Symmetrical sculpted lotus/leaf emblem (medical, skincare, wellness, floral)
        return (
            f'<path d="M100 28 C126 62 130 112 100 168 C70 112 74 62 100 28 Z" fill="{p}"/>'
            f'<path d="M100 168 C58 152 34 118 32 76 C68 82 90 112 100 168 Z" fill="{s}"/>'
            f'<path d="M100 168 C142 152 166 118 168 76 C132 82 110 112 100 168 Z" fill="{s}"/>'
            f'<path d="M100 58 L100 158" stroke="{bg}" stroke-width="3.5" stroke-linecap="round"/>'
            f'<circle cx="100" cy="176" r="5" fill="{p}"/>'
        )

    if m == "apex_shield":
        # Bold athletic / automotive / esports shield with layered mountain chevron
        return (
            f'<path d="M100 18 L168 44 L160 118 C154 150 130 172 100 184 '
            f'C70 172 46 150 40 118 L32 44 Z" fill="{p}"/>'
            f'<path d="M100 32 L154 53 L148 114 C143 141 124 159 100 170 '
            f'C76 159 57 141 52 114 L46 53 Z" fill="{bg}"/>'
            f'<path d="M100 46 L142 126 L120 126 L100 86 L80 126 L58 126 Z" fill="{p}"/>'
            f'<path d="M74 138 L100 118 L126 138 L100 156 Z" fill="{s}"/>'
        )

    if m == "brush_enso":
        # Dynamic tapered calligraphic enso open ring + vermilion accent stamp
        outer = _arc_points(100, 100, 74, -30, 290, 48)
        inner = []
        for i in range(49):
            t = i / 48.0
            ang = math.radians(290 - 320 * t)
            # Taper smoothly at both ends
            thickness = 22.0 * math.sin(math.pi * t) ** 0.72 + 4.0
            inner.append((100 + (74 - thickness) * math.cos(ang), 100 + (74 - thickness) * math.sin(ang)))
        pts = outer + inner
        d = "M " + " L ".join(f"{x:.2f} {y:.2f}" for x, y in pts) + " Z"
        return (
            f'<path d="{d}" fill="{p}"/>'
            f'<circle cx="144" cy="54" r="14" fill="{s}"/>'
            f'<circle cx="100" cy="100" r="16" fill="{s}" fill-opacity="0.18"/>'
        )

    if m == "heritage_arch":
        # Refined Chinese retro geometric emblem medallion with rays & clean central diamond
        rays = []
        for i in range(12):
            ang = math.radians(i * 30.0)
            x1, y1 = 100 + 62 * math.cos(ang), 100 + 62 * math.sin(ang)
            x2, y2 = 100 + 76 * math.cos(ang), 100 + 76 * math.sin(ang)
            rays.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{s}" stroke-width="5" stroke-linecap="round"/>')
        return (
            f'<circle cx="100" cy="100" r="84" fill="none" stroke="{p}" stroke-width="6"/>'
            f'{"".join(rays)}'
            f'<circle cx="100" cy="100" r="52" fill="{p}"/>'
            f'<polygon points="100,62 134,100 100,138 66,100" fill="{bg}"/>'
            f'<circle cx="100" cy="100" r="16" fill="{s}"/>'
        )

    if m == "cup_smile":
        # Ultra-minimal cute rounded cup silhouette with steam & calm expression
        return (
            f'<path d="M78 44 Q72 30 82 22" fill="none" stroke="{s}" stroke-width="6" stroke-linecap="round"/>'
            f'<path d="M104 42 Q98 28 108 18" fill="none" stroke="{s}" stroke-width="6" stroke-linecap="round"/>'
            f'<path d="M138 78 A22 22 0 0 1 138 122" fill="none" stroke="{p}" stroke-width="14" stroke-linecap="round"/>'
            f'<path d="M44 64 L144 64 L138 128 A38 38 0 0 1 100 166 L88 166 A38 38 0 0 1 50 128 Z" fill="{p}"/>'
            f'<ellipse cx="94" cy="64" rx="46" ry="9" fill="{s}"/>'
            f'<circle cx="76" cy="110" r="6" fill="{bg}"/>'
            f'<circle cx="112" cy="110" r="6" fill="{bg}"/>'
            f'<path d="M84 126 Q94 136 104 126" fill="none" stroke="{bg}" stroke-width="5.5" stroke-linecap="round"/>'
        )

    if m == "spark_smile":
        # Playful rounded squircle badge with bold minimal smile & spark accent
        return (
            f'<rect x="30" y="34" width="140" height="136" rx="52" fill="{p}"/>'
            f'<circle cx="76" cy="92" r="10" fill="{bg}"/>'
            f'<circle cx="124" cy="92" r="10" fill="{bg}"/>'
            f'<path d="M72 118 Q100 144 128 118" fill="none" stroke="{bg}" stroke-width="9" stroke-linecap="round"/>'
            f'<path d="M158 18 C160 32 168 40 182 42 C168 44 160 52 158 66 '
            f'C156 52 148 44 134 42 C148 40 156 32 158 18 Z" fill="{s}"/>'
        )

    if m == "bowl_steam":
        # Clean artisan food bowl with chopsticks & twin rising steam arcs
        return (
            f'<path d="M76 58 Q68 42 78 30" fill="none" stroke="{s}" stroke-width="6" stroke-linecap="round"/>'
            f'<path d="M104 52 Q96 36 106 24" fill="none" stroke="{s}" stroke-width="6" stroke-linecap="round"/>'
            f'<line x1="112" y1="84" x2="170" y2="36" stroke="{s}" stroke-width="8" stroke-linecap="round"/>'
            f'<line x1="126" y1="86" x2="176" y2="54" stroke="{p}" stroke-width="8" stroke-linecap="round"/>'
            f'<path d="M26 88 L174 88 A74 68 0 0 1 100 156 A74 68 0 0 1 26 88 Z" fill="{p}"/>'
            f'<rect x="64" y="158" width="72" height="14" rx="5" fill="{p}"/>'
            f'<rect x="38" y="102" width="124" height="6" rx="3" fill="{bg}" fill-opacity="0.35"/>'
        )

    # Safe fallback: arch_portal
    return render_mark("arch_portal", primary, secondary, accent, bg, monogram_letters, pairing)


MARK_CATALOG = [
    "arch_portal",
    "diamond_star",
    "monogram_hex",
    "prism_orbit",
    "modular_grid",
    "nexus_hex",
    "pillar_balance",
    "zen_mountain_seal",
    "horizon_wave",
    "botanical_leaf",
    "apex_shield",
    "brush_enso",
    "heritage_arch",
    "cup_smile",
    "spark_smile",
    "bowl_steam",
]
