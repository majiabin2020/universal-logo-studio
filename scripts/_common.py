"""Shared helpers for universal-logo-studio (stdlib only)."""

from __future__ import annotations

import json
import os
import re
import xml.sax.saxutils as saxutils
from pathlib import Path
from typing import Any

SKILL_ROOT = Path(__file__).resolve().parent.parent
REF_DIR = SKILL_ROOT / "references"
FONTS_DIR = SKILL_ROOT / "fonts"


def load_json(name: str) -> dict[str, Any]:
    path = REF_DIR / name
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def get_styles() -> dict[str, dict[str, Any]]:
    data = load_json("styles.json")
    return {s["id"]: s for s in data["styles"]}


def get_palettes() -> dict[str, dict[str, Any]]:
    data = load_json("palettes.json")
    return {p["id"]: p for p in data["palettes"]}


def get_font_pairings() -> dict[str, dict[str, Any]]:
    data = load_json("fonts.json")
    return {p["id"]: p for p in data["pairings"]}


def get_industries() -> dict[str, dict[str, Any]]:
    return load_json("industries.json")["industries"]


def get_layouts() -> dict[str, dict[str, Any]]:
    return load_json("layouts.json")["layouts"]


def get_model_profiles() -> dict[str, dict[str, Any]]:
    return load_json("model_profiles.json")["profiles"]


def xml_escape(text: str) -> str:
    return saxutils.escape(text or "", {'"': "&quot;", "'": "&apos;"})


def slugify(text: str) -> str:
    cleaned = re.sub(r"[^\w\u4e00-\u9fff-]+", "_", (text or "brand").strip())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    return cleaned or "brand"


def normalize_hex(color: str, fallback: str = "#1A1A1A") -> str:
    if not color:
        return fallback
    s = color.strip().lstrip("#")
    if len(s) == 3 and all(c in "0123456789abcdefABCDEF" for c in s):
        s = "".join(c * 2 for c in s)
    if len(s) == 6 and all(c in "0123456789abcdefABCDEF" for c in s):
        return "#" + s.upper()
    return fallback


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = normalize_hex(hex_color).lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{max(0, min(255, int(round(r)))):02X}{max(0, min(255, int(round(g)))):02X}{max(0, min(255, int(round(b)))):02X}"


def hex_to_cmyk(hex_color: str) -> tuple[float, float, float, float]:
    """Convert HEX color to normalized CMYK (0..100 integers as floats)."""
    r, g, b = hex_to_rgb(hex_color)
    rf, gf, bf = r / 255.0, g / 255.0, b / 255.0
    k = 1.0 - max(rf, gf, bf)
    if k >= 0.9999:
        return (0.0, 0.0, 0.0, 100.0)
    c = (1.0 - rf - k) / (1.0 - k)
    m = (1.0 - gf - k) / (1.0 - k)
    y = (1.0 - bf - k) / (1.0 - k)
    return (round(c * 100, 1), round(m * 100, 1), round(y * 100, 1), round(k * 100, 1))


def relative_luminance(hex_color: str) -> float:
    def _lin(v: int) -> float:
        x = v / 255.0
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4

    r, g, b = hex_to_rgb(hex_color)
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast_ratio(fg_hex: str, bg_hex: str) -> float:
    l1 = relative_luminance(fg_hex)
    l2 = relative_luminance(bg_hex)
    hi, lo = max(l1, l2), min(l1, l2)
    return round((hi + 0.05) / (lo + 0.05), 2)


def is_cjk(ch: str) -> bool:
    cp = ord(ch)
    return (
        0x4E00 <= cp <= 0x9FFF
        or 0x3400 <= cp <= 0x4DBF
        or 0x3000 <= cp <= 0x303F
        or 0xFF00 <= cp <= 0xFFEF
        or 0x3040 <= cp <= 0x30FF
        or 0xAC00 <= cp <= 0xD7AF
    )


def has_cjk(text: str) -> bool:
    return any(is_cjk(c) for c in (text or ""))


def resolve_font_path(filename: str | None, fallbacks: list[str] | None = None) -> Path | None:
    """Resolve a bundled OFL font first, then search standard OS font paths."""
    if filename:
        bundled = FONTS_DIR / filename
        if bundled.exists() and bundled.stat().st_size > 10_000:
            return bundled

    search_dirs = [
        Path("/System/Library/Fonts"),
        Path("/System/Library/Fonts/Supplemental"),
        Path("/Library/Fonts"),
        Path.home() / "Library/Fonts",
        Path("/usr/share/fonts"),
        Path("/usr/local/share/fonts"),
        Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts",
    ]
    targets = [Path(filename).stem.lower()] if filename else []
    for fb in fallbacks or []:
        t = fb.lower().replace(" ", "")
        if t not in ("sans-serif", "serif", "monospace"):
            targets.append(t)

    for target in targets:
        for d in search_dirs:
            if not d.exists():
                continue
            for root, _dirs, files in os.walk(d):
                for fn in files:
                    low = fn.lower()
                    if not low.endswith((".ttf", ".otf", ".ttc")):
                        continue
                    norm = low.replace(" ", "").replace("-", "").replace("_", "")
                    if target.replace("-", "").replace("_", "") in norm:
                        return Path(root) / fn
    return None


def resolve_palette(
    palette_id: str | None = None,
    primary_override: str | None = None,
    secondary_override: str | None = None,
) -> dict[str, Any]:
    palettes = get_palettes()
    base = dict(palettes.get(palette_id or "obsidian_gold", palettes["obsidian_gold"]))
    if primary_override:
        p = normalize_hex(primary_override, base["primary"])
        base["primary"] = p
        base["text_dark"] = p if relative_luminance(p) < 0.25 else base["text_dark"]
        base["cmyk_primary"] = list(hex_to_cmyk(p))
    if secondary_override:
        s = normalize_hex(secondary_override, base["secondary"])
        base["secondary"] = s
        base["accent"] = s
        base["cmyk_secondary"] = list(hex_to_cmyk(s))
    return base


def match_industry(user_text: str) -> str:
    """Simple keyword router mapping Chinese/English industry text to industry preset ID."""
    t = (user_text or "").lower()
    rules = [
        ("cafe_bakery", ["咖啡", "烘焙", "面包", "甜品", "蛋糕", "cafe", "coffee", "bakery", "pastry", "dessert"]),
        ("wine_tea", ["茶", "香氛", "香水", "乌龙", "酒业", "红酒", "tea", "fragrance", "scent", "wine", "perfume"]),
        ("fine_dining", ["西餐", "法餐", "日料omakase", "酒吧", "私房菜", "fine dining", "bistro", "bar", "lounge"]),
        ("food_beverage", ["餐", "烧烤", "火锅", "面", "粉", "小吃", "卤味", "奶茶", "冰室", "茶餐厅", "居酒屋", "日料", "寿司", "食堂", "food", "restaurant", "noodle", "bbq", "ramen"]),
        ("tech_saas", ["科技", "ai", "软件", "saas", "互联网", "数据", "云", "芯片", "智能", "tech", "software", "app", "digital", "cyber", "matrix"]),
        ("architecture", ["建筑", "室内", "家居", "家具", "空间", "软装", "建材", "arch", "interior", "furniture", "home"]),
        ("hotel_homestay", ["酒店", "民宿", "文旅", "度假", "旅宿", "露营", "hotel", "resort", "homestay", "villa", "travel"]),
        ("beauty_fashion", ["美妆", "护肤", "服装", "女装", "男装", "珠宝", "饰品", "高定", "穿搭", "医美", "fashion", "beauty", "jewelry", "skincare", "atelier"]),
        ("finance_legal", ["金融", "投资", "基金", "银行", "律所", "律师", "咨询", "财税", "会计", "finance", "law", "legal", "capital", "consulting"]),
        ("medical", ["医疗", "诊所", "口腔", "牙科", "康养", "中医", "心理", "生物", "健康", "medical", "clinic", "dental", "health", "wellness"]),
        ("education", ["教育", "培训", "学校", "书店", "图书", "课程", "研学", "edu", "academy", "book", "school"]),
        ("pet_kids", ["宠物", "猫", "狗", "母婴", "儿童", "早教", "玩具", "零食", "潮玩", "pet", "cat", "dog", "kids", "toy", "baby"]),
        ("fitness_sports", ["健身", "体育", "运动", "拳击", "瑜伽", "户外", "电竞", "汽车", "fitness", "gym", "sport", "auto", "esport"]),
        ("personal_brand", ["摄影", "个人", "主理人", "工作室", "博主", "自媒体", "顾问", "设计工作室", "photo", "studio", "creator", "founder"]),
        ("retail_craft", ["文创", "杂货", "手作", "陶艺", "花艺", "花店", "选物", "礼品", "工艺", "craft", "ceramic", "flower", "gift", "shop"]),
    ]
    for ind_id, kws in rules:
        if any(k in t for k in kws):
            return ind_id
    return "general"


def derive_monogram_letters(brand_name: str, en_name: str = "") -> str:
    """Derive 1-2 clean monogram letters from EN name or brand name."""
    en_clean = re.sub(r"[^A-Za-z ]+", " ", (en_name or "")).strip()
    if en_clean:
        words = [w for w in en_clean.split() if len(w) > 0]
        if len(words) >= 2:
            return (words[0][0] + words[1][0]).upper()
        return words[0][:2].upper() if len(words[0]) >= 2 else words[0][0].upper()

    ascii_part = re.sub(r"[^A-Za-z]+", "", brand_name or "")
    if ascii_part:
        return ascii_part[:2].upper()
    s = (brand_name or "A").strip()
    return s[0]
