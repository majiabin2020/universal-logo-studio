#!/usr/bin/env python3
"""V5 Black-Pencil Creative Leap Prompt Compiler.

Universal across EVERY industry, style, and brand — kills the safe "centered icon + divider line
+ plain text" skeleton and kills the first 3 obvious clichés!
Compiles 3 genuinely surprising, compositionally DIFFERENT concepts:
  - A: Physics Intervention / Pure Type Theater (ZERO separate floating icon!)
  - B: Absence, Shadow & Trace / Bistable Paradox (don't draw the literal object — draw the imagination!)
  - C: Deadpan Surreal Minimal Mashup / Radical Framing / Expressive Physical Interlock
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (
    derive_monogram_letters,
    get_font_pairings,
    get_industries,
    get_layouts,
    get_model_profiles,
    get_palettes,
    get_styles,
    load_json,
    match_industry,
)


def _auto_leap_scenarios(brand: str, industry_text: str, vibe: str, motif: str) -> tuple[list[str], list[dict]]:
    """Generate 3 surprising, cliché-free creative leaps when caller doesn't pass custom --leap-* shots."""
    t = f"{brand} {industry_text} {vibe} {motif}".lower()

    if any(k in t for k in ["建筑", "空间", "设计", "折", "arch", "interior", "fold", "studio"]):
        bans = ["triangle house roof", "box skyscraper skyline", "origami door frame stacked above text"]
        leaps = [
            {
                "slot": "A", "label": "光学折射字标剧场", "op": "physics_intervention",
                "skeleton": "pure_type_theater", "grammar": "japanese_poster_poise",
                "craft": "one horizontal stroke sliced and shifted slightly along an optical refraction line",
                "leap_action": f"sliced cleanly across its center by a crisp 28-degree diagonal invisible glass prism plane, shifting the right segment upward so the cut itself reveals a razor-thin warm brass light refraction edge — zero house, zero roof, zero separate icon",
                "color_mood": "deep obsidian charcoal ink (#1B1C1A) with ONE whisper-thin warm champagne-brass refraction sliver (#C29A5B) on pure white",
            },
            {
                "slot": "B", "label": "只画光影不画建筑", "op": "invisible_object_shadow",
                "skeleton": "asymmetric_void_canvas", "grammar": "d_and_ad_wit",
                "craft": "dramatic 8:1 thick-to-hairline contrast inside the same character",
                "leap_action": "a bold diagonal trapezoid of afternoon sunlight falling across an empty white floor cast by an unseen doorway outside the frame, its sharp corner subtly turning into the vertical pillar edge of a minimalist cantilevered shadow",
                "color_mood": "warm stone umber (#4A4035) and soft sunlit sand-gold (#C8A977) flat solid shapes with 72% pure white silence",
            },
            {
                "slot": "C", "label": "埃舍尔双稳态空间", "op": "perceptual_paradox",
                "skeleton": "monumental_edge_bleed", "grammar": "fukuda_paradox",
                "craft": "two neighboring glyphs sharing one continuous structural vertical or horizontal stem",
                "leap_action": "two stark flat interlocking right-angle ink beams forming an impossible staircase/courtyard corner that simultaneously flips between looking straight down into a quiet skylight and looking up at a soaring concrete corner",
                "color_mood": "2 crisp flat tones only — deep ink slate (#1C2228) and muted warm bronze (#A98C62) on pure white",
            },
        ]
        return bans, leaps

    if any(k in t for k in ["烘", "面包", "甜", "夜", "月", "咖啡", "bake", "bread", "croissant", "cafe", "lunar", "night"]):
        bans = ["moon literally cut into a croissant", "wheat ear beside plain font", "chef hat or rolling pin icon"]
        leaps = [
            {
                "slot": "A", "label": "凌晨暖光字标剧场", "op": "physics_intervention",
                "skeleton": "pure_type_theater", "grammar": "japanese_poster_poise",
                "craft": "soft organic bite-mark or shadow silhouette curving naturally out of a letter edge",
                "leap_action": f"crafted in serene deep midnight-blue rounded bold ink where a tiny playful glowing amber corner crescent quietly lights up inside the closed hollow counter of one character like a warm 3AM bakery oven window shining across a sleeping street — zero separate icon",
                "color_mood": "deep midnight indigo (#122244) with ONE glowing warm honey-amber aperture (#EBA834) on pure white",
            },
            {
                "slot": "B", "label": "一口月食与香气余温", "op": "invisible_object_shadow",
                "skeleton": "peek_aperture_window", "grammar": "noma_bar_surreal",
                "craft": "one circular counter glowing/opened like a serene aperture, lens, or doorway",
                "leap_action": "a bold circular midnight full moon taken with ONE unmistakable playful flaky pastry bite out of its upper-right rim, while two ultra-minimal crisp rising warm steam lines drift softly off the bite mark like a freshly baked moon just pulled from the oven",
                "color_mood": "midnight navy (#102347) and golden butter-crust amber (#E8A236) flat shapes only, pure white background",
            },
            {
                "slot": "C", "label": "超现实烤盘月窗", "op": "surreal_minimal_mashup",
                "skeleton": "poster_asymmetric_lockup", "grammar": "noma_bar_surreal",
                "craft": "a tiny section of a glyph deliberately folded like paper corner revealing one warm accent underside",
                "leap_action": "a calm arched dark oven doorway seen dead-on whose glowing warm inner light floor curves gently upward into the smiling underside of a rising butter-gold crescent horizon — no literal bread icon, yet you can smell warm yeast at midnight",
                "color_mood": "deep espresso-navy (#162038) and toasted brioche gold (#E4A545) with generous pure white margin",
            },
        ]
        return bans, leaps

    if any(k in t for k in ["诊所", "医", "口腔", "眼", "光", "晴", "clinic", "dental", "optical", "medical", "lumen"]):
        bans = ["medical red cross", "cartoon tooth", "eye with stick-figure sun rays stacked above text"]
        leaps = [
            {
                "slot": "A", "label": "失焦到清澈五感通感", "op": "sensory_synesthesia",
                "skeleton": "diagonal_or_kinetic_flow", "grammar": "d_and_ad_wit",
                "craft": "one circular counter glowing/opened like a serene aperture, lens, or doorway",
                "leap_action": "three calm overlapping translucent-look flat tonal circles on the left softly snapping inward toward the right into ONE razor-sharp solid diamond-bright focal point — expressing the miraculous instant blur becomes crystal clarity, paired asymmetrically beside crisp modern custom lettering",
                "color_mood": "serene deep forest-teal (#0D423E) with ONE crisp soft sunlit gold dot (#D3B26F) on pure white, zero red cross",
            },
            {
                "slot": "B", "label": "光线破暗字标剧场", "op": "physics_intervention",
                "skeleton": "pure_type_theater", "grammar": "japanese_poster_poise",
                "craft": "deliberate broken-stroke negative-space breathing gaps",
                "leap_action": f"carved cleanly so a single crisp horizontal ray of pure white dawn light glides smoothly across the upper half of the bespoke characters, brightening the inner eye-like counter with zero extra icon or cluttered ring",
                "color_mood": "deep calm pine-emerald (#0E3B33) and whisper-warm champagne gold (#C5A56A) only on pure white",
            },
            {
                "slot": "C", "label": "日食破晓双稳态", "op": "perceptual_paradox",
                "skeleton": "monumental_edge_bleed", "grammar": "fukuda_paradox",
                "craft": "dramatic 8:1 thick-to-hairline contrast inside the same character",
                "leap_action": "one breathtaking minimal eclipse circle where a sleek warm gold crescent sliver hugs the bottom rim so cleanly that it flips instantaneously between a rising dawn sun, a calm precision optical lens, and a gentle reassuring smile — zero lines, zero rays, radical subtraction",
                "color_mood": "deep obsidian teal (#103532) and luminous muted gold (#CFA964) with 75% pure white calm",
            },
        ]
        return bans, leaps

    if any(k in t for k in ["猫", "狗", "宠", "萌", "零食", "潮玩", "玩具", "pet", "cat", "dog", "cute", "toy"]):
        bans = ["bare floating static animal head", "plain computer font below sticker", "generic paw print icon"]
        leaps = [
            {
                "slot": "A", "label": "角色吃掉字标物理互动", "op": "character_type_interlock",
                "skeleton": "interlocked_emblem_word", "grammar": "retail_joy_craft",
                "craft": "chunky hand-drawn tilted rounded lettering physically hugged by the character with crisp white die-cut keyline",
                "leap_action": f"a cheeky plump mascot ({motif}) literally taking a happy chomp or hugging tightly around one end of the bouncy custom-drawn letters \"{brand}\", paws overlapping across the strokes, unified by a crisp white die-cut sticker silhouette and tiny flat offset shadow",
                "color_mood": "rich cocoa outline (#3F2112), warm tangerine, cream yellow, and one crisp mint-teal pop accent",
            },
            {
                "slot": "B", "label": "只画背影/尾痕双关", "op": "invisible_object_shadow",
                "skeleton": "peek_aperture_window", "grammar": "noma_bar_surreal",
                "craft": "soft organic bite-mark or shadow silhouette curving naturally out of a letter edge",
                "leap_action": f"minimalist charming deadpan silhouette showing ONLY the playful curling tail and peeking ear tips of {motif} emerging from a crisp curved gap inside a bold letterform or circular aperture — irresistible witty warmth in just 2 flat colors",
                "color_mood": "deep espresso ink and one sunny butter-orange accent with huge clean pure white space",
            },
            {
                "slot": "C", "label": "字形变形变宠物道具", "op": "surreal_minimal_mashup",
                "skeleton": "pure_type_theater", "grammar": "retail_joy_craft",
                "craft": "one circular counter glowing/opened like a serene aperture, lens, or doorway",
                "leap_action": f"zero separate floating illustration — the bold rounded Chinese characters \"{brand}\" themselves playfully sprout cute tiny ears, a curled whisker stroke, and a tiny fish/bone shape tucked cleanly inside one negative-space counter",
                "color_mood": "deep cocoa brown, playful apricot orange, and cream on pure white",
            },
        ]
        return bans, leaps

    # Completely universal Black-Pencil fallback for ANY brand/industry in the universe!
    core = (motif or "").strip() or f"the essence of {industry_text or brand}"
    bans = [
        "literal stock-icon depiction of the industry object",
        "centered icon stacked above plain font with horizontal divider (— ◆ —)",
        "glowing 3D globe, gear, crown, lightbulb, or rainbow gradient",
    ]
    leaps = [
        {
            "slot": "A", "label": "物理事件字标剧场", "op": "physics_intervention",
            "skeleton": "pure_type_theater", "grammar": "japanese_poster_poise",
            "craft": "one horizontal stroke sliced and shifted slightly along an optical refraction line",
            "leap_action": f"undergoing a single unforgettable physical or optical moment inspired by {core} (such as a clean diagonal fold, light refraction shift, gentle ripple, or poised corner peel) — zero separate icon, pure typographic genius",
            "color_mood": "one deep rich ink color paired with ONE decisive restrained focal accent on pure white",
        },
        {
            "slot": "B", "label": "只画影迹/缺口留白", "op": "invisible_object_shadow",
            "skeleton": "asymmetric_void_canvas", "grammar": "d_and_ad_wit",
            "craft": "dramatic 8:1 thick-to-hairline contrast inside the same character",
            "leap_action": f"the subtle poetic shadow, imprint, wake, bite-mark, or cast light left behind by {core} (do NOT draw the literal object itself!), asymmetrically balanced against whisper-clean custom lettering \"{brand}\"",
            "color_mood": "2 calm museum-grade flat colors with 70% breathtaking pure white space",
        },
        {
            "slot": "C", "label": "双稳态脑洞/超现实嫁接", "op": "perceptual_paradox",
            "skeleton": "monumental_edge_bleed", "grammar": "fukuda_paradox",
            "craft": "two neighboring glyphs sharing one continuous structural vertical or horizontal stem",
            "leap_action": f"a calm deadpan 2-color bistable visual paradox merging {core} with an unexpected opposite scale or shape so the viewer's brain flips delightfully between two readings in one glance",
            "color_mood": "bold confident dark charcoal/navy with ONE unforgettable flat accent color on pure white",
        },
    ]
    return bans, leaps


def _build_v5_prompt(brand: str, en_name: str, leap: dict, dp: dict, bans: list[str], extra_note: str = "") -> str:
    ops = {o["id"]: o for o in dp["black_pencil_leap_operators"]}
    op = ops[leap["op"]]
    grammar = dp["master_reference_grammar"][leap["grammar"]]
    directive = op["film_shot_directive"].replace("{brand}", brand).replace("{leap_action}", leap["leap_action"])
    en_clause = f' Subtle tiny wide-tracked English "{en_name}" integrated cleanly with the composition (never under a generic divider line).' if en_name else ""
    extra = f" Extra creative direction: {extra_note}." if extra_note else ""
    ban_str = ", ".join(bans[:4])
    return (
        f"D&AD Black Pencil caliber flat vector brand identity logo on pure solid white background. "
        f"{directive}. "
        f"Wordmark craft: {leap['craft']}.{en_clause} "
        f"Visual spirit: {grammar}. "
        f"Color discipline: {leap['color_mood']}.{extra} "
        f"HARD BANS: {dp['anti_safe_skeleton_ban']}, NO {ban_str}, NO 3D glossy bevel, NO gradient glow, "
        f"NO mockup, NO paper grain, NO color swatch bar, NO hex code, NO watermark, NO random decorative sparkles."
    )


def _suggest_dual_elements(brand: str, industry_text: str, elem_a: str = "", elem_b: str = "") -> tuple[str, str, str]:
    """Suggest witty A×B dual elements + style baseline if user didn't supply them explicitly."""
    if elem_a and elem_b:
        return elem_a.strip(), elem_b.strip(), "bold uniform flat vector outline, 2-3 solid colors, iconic playful simplicity"
    t = f"{brand} {industry_text}".lower()
    if any(k in t for k in ["茶", "tea"]):
        return ("a clever smiling fox head with tall pointed ears and curling fluffy tail",
                "a classic rounded ceramic teapot with graceful spout and lid",
                "clean minimal bold monoline vector mark, 1-2 flat heritage colors (deep teal or warm vermilion), crisp icon silhouette")
    if any(k in t for k in ["书", "阅读", "book", "read", "教育"]):
        return ("a serene breaching whale with sweeping curved back and forked tail",
                "an open hardcover book with crisp fluttering pages and spine",
                "minimalist editorial flat vector mark, bold clean shapes, deep midnight blue and pure white negative space")
    if any(k in t for k in ["猫", "宠", "cat", "pet", "零食"]):
        return ("a chubby cheeky cat face with upright triangular ears and curled tail",
                "a cozy plump fish biscuit or rounded food bowl",
                "charming thick uniform rounded dark outline, 2 flat warm colors, clean minimal mascot icon")
    if any(k in t for k in ["咖", "coffee", "cafe", "烘", "bake"]):
        return ("a sleepy cozy crescent moon or smiling owl",
                "a warm steaming espresso cup or plump flaky croissant",
                "minimal smooth rounded monoline vector mark, 2 flat warm tones (espresso brown and amber), clean silhouette")
    if any(k in t for k in ["酒", "餐", "烧烤", "饺", "面", "food", "grill", "bbq"]):
        return ("a charming friendly animal or playful flame mascot",
                "a signature dumpling, steaming bowl, or skewered grill utensil",
                "bold thick-line flat emblem, appetizing 2 flat spot colors (vermilion red & ink), crisp icon")
    if any(k in t for k in ["设计", "创意", "ai", "科技", "studio", "tech"]):
        return ("a clever agile chameleon with curled tail and expressive round eye",
                "a crisp geometric lightbulb or prism spark",
                "clean bold modern geometric lineart, 2 flat punchy colors, ultra-memorable iconic symbol")
    if any(k in t for k in ["建筑", "空间", "arch", "interior"]):
        return ("a graceful folded paper crane or geometric origami plane",
                "a calm minimalist arched doorway with crisp light beam",
                "architectural flat geometric vector mark, 2 restrained solid colors, razor-clean Swiss precision")
    return ("an expressive iconic animal or natural silhouette matching the brand name",
            "a crisp recognizable object symbolizing the core product or service",
            "bold clean flat vector mark, uniform rounded stroke weight, 1-2 solid colors, crisp silhouette")


def _build_fusion_2x3_prompts(elem_a: str, elem_b: str, style_ref_desc: str, dp: dict) -> dict:
    zh_3img = dp["dual_element_fusion_engine"]["three_image_upload_prompt_zh"]
    en_2x3 = (
        f"Clean 16:9 horizontal presentation sheet divided strictly into an equal 2x3 grid of 6 distinct "
        f"original logo concepts on a pure solid white background, NO text, NO letters, NO numbers, NO grid lines, "
        f"NO labels, generous uniform margin around each centered mark. "
        f"Extract the 1-2 most unmistakable silhouette features of ELEMENT A ({elem_a}) and ELEMENT B ({elem_b}). "
        f"Unify all 6 marks under one style baseline: {style_ref_desc}. "
        f"Each of the 6 cells MUST use a DIFFERENT clever visual-fusion method so the SAME shape reads as BOTH elements at once: "
        f"Cell 1 (top-left): shared contour morph where one curve belongs simultaneously to both A and B; "
        f"Cell 2 (top-middle): bold negative-space cutout hiding A cleanly inside B's solid silhouette; "
        f"Cell 3 (top-right): symmetrical half-and-half split face/emblem mirroring A on the left and B on the right; "
        f"Cell 4 (bottom-left): continuous single-stroke line morph turning A's ears/tail smoothly into B's handle/loop (like an infinity curve); "
        f"Cell 5 (bottom-middle): playful part-swap crowning or replacing A's top with B; "
        f"Cell 6 (bottom-right): compact hugging/nesting lockup sharing one tight outer silhouette. "
        f"Every mark must look instantly iconic, crisp, flat, minimal, readable at 32px — NO photorealism, NO 3D shading, NO glowing effects, NO cluttered rays or sparkles."
    )
    return {"zh_three_image_upload": zh_3img, "en_text_to_2x3_grid": en_2x3}


def _build_photo_to_logo_prompts(
    brand: str,
    motif: str,
    action: str,
    outfit: str,
    anthropomorphic: bool,
    style_ref: str,
    dp: dict,
) -> dict:
    pe = dp["photo_to_logo_engine"]
    zh_2img = pe["two_image_style_transfer_prompt_zh"]
    if anthropomorphic:
        zh_2img += " 额外要求：为该主体赋予轻松可爱的拟人化表情（如闭眼微笑或圆头短线眼睛，避免油腻模板化的 AI 式假笑）。"

    recipe_parts = [f"subject={motif or brand}"]
    if action:
        recipe_parts.append(f"action/pose={action}")
    if outfit:
        recipe_parts.append(f"outfit/prop={outfit}")
    recipe_parts.append(f"style rules={style_ref or 'bold clean uniform outline, flat 2-3 solid colors, crisp logo silhouette'}")

    zh_recipe = (
        f"按多图/多要素食谱组装一枚干净的扁平 Logo 图形（纯白底、无文字）："
        f"主角特征来自图1（{motif or brand}）"
        + (f"，动作姿态参考：{action}" if action else "")
        + (f"，服饰/道具参考：{outfit}" if outfit else "")
        + ("，加入放松可爱的拟人化表情（避开模板化 AI 假笑）" if anthropomorphic else "")
        + f"。严格只借鉴风格参考的造型规则（线面关系、粗细端点、色块比例、细节密度），"
        f"删除背景与多余纹理高光，整体紧凑、重心稳定、缩至 32px 依然清晰。"
    )
    en_recipe = (
        "Clean flat vector brand logo mark on pure solid white background, NO text, NO letters, NO watermark. "
        f"Synthesize explicitly: {'; '.join(recipe_parts)}. "
        + ("Add relaxed charming anthropomorphic expression (calm closed-eye smile or simple rounded dots, avoid generic AI grin). " if anthropomorphic else "")
        + "Keep ONLY the 2-3 most recognizable silhouette traits, delete all background/texture/unneeded detail, "
        "borrow ONLY visual rules (stroke weight, curve geometry, flat color ratio, detail density) from the style reference — "
        "never copy its original subject or text. Compact balanced silhouette, zero 3D shading or glow."
    )
    return {
        "bad_photo_red_lines": pe["bad_photo_red_lines"],
        "prompt_two_image_style_transfer_zh": zh_2img,
        "prompt_multi_element_recipe_zh": zh_recipe,
        "prompt_multi_element_recipe_en": en_recipe,
        "designer_cleanup_checklist": pe["designer_cleanup_checklist"],
    }


def _build_bbkt_stage_prompts(
    brand: str,
    en_name: str,
    industry_text: str,
    letter: str,
    monogram: str,
    font_ref_desc: str,
    dp: dict,
) -> dict:
    bp = dp["bbkt_7step_protocol"]
    eff_letter = (letter or monogram or brand[:1]).strip().upper()
    lm_zh = bp["lettermark_2x2_prompt_zh"].replace("{letter}", eff_letter)
    lm_en = (
        f"Minimalist flat monochrome black-and-white 16:9 horizontal presentation sheet divided strictly into "
        f"a 2x2 standard grid of 4 DISTINCT original geometric lettermark logo symbols for the letter(s) '{eff_letter}' "
        f"({brand}, {industry_text or 'modern brand'}). Pure solid white background, NO text labels, NO numbers, "
        f"NO grid lines, uniform visual scale, generous margin and centered balance in every cell. "
        f"Borrow ONLY the structural design language of the style reference (e.g. parallel ribbon lines, bold modular "
        f"geometry, crisp diagonal cuts, negative-space interlocking). Ultra-clean, restrained, timeless, international, "
        f"vector-friendly — STRICTLY NO figurative illustration, NO gradients, NO shadows, NO glow, NO 3D bevel, NO texture."
    )
    wm_zh = bp["wordmark_7d_prompt_zh"].replace("{brand}", f"{brand} {en_name}".strip())
    if font_ref_desc:
        wm_zh += f" 额外字体气质指定：{font_ref_desc}。"
    wm_en = (
        f"Clean flat monochrome pure black custom brand wordmark sheet on pure solid white background, showing 3 "
        f"distinct bespoke logotype directions for '{brand}'"
        + (f" / '{en_name}'" if en_name else "")
        + ": (1) wide chamfered geometric sans, (2) continuous linked stroke rhythm, (3) bold negative-space modular cuts. "
        + (f"Extra typographic cues: {font_ref_desc}. " if font_ref_desc else "")
        + "Control strictly across 7 dimensions: stroke weight, stroke terminals, curve tension, structural width/proportion, "
        "ligature connection, intentional glyph morphing, and overall brand attitude. 100% exact spelling and strokes. "
        "NO icons, NO gradients, NO shadows, NO mockups, NO random decoration."
    )
    return {
        "lettermark_target": eff_letter,
        "recommended_grid_size": "2560x1440",
        "step2_pre_gen_brief_note": bp["steps"][1]["rule"],
        "step3_lettermark_2x2_zh": lm_zh,
        "step3_lettermark_2x2_en": lm_en,
        "step3_single_slot_reroll_zh": bp["single_slot_reroll_prompt_zh"],
        "step4_wordmark_7d_zh": wm_zh,
        "step4_wordmark_7d_en": wm_en,
        "step6_palette_preview_command": (
            f'python3 scripts/palette_preview.py --brand "{brand}" --en "{en_name}" '
            f'--mark-svg "work/mark_clean.svg" --palettes "ink_vermilion,emerald_brass,cobalt_pulse" '
            f'--bg-mode light --out "work/palette_preview_3up.png"'
        ),
        "step3_board_command": (
            f'python3 scripts/compare_concepts.py --grid2x2 --brand "{brand}" --subtitle "四选一图形提案" '
            f'--item "work/cell_A.png|方案A|构成方式A" --item "work/cell_B.png|方案B|构成方式B" '
            f'--item "work/cell_C.png|方案C|构成方式C" --item "work/cell_D.png|方案D|构成方式D" '
            f'--out "work/proposal_2x2.png"'
        ),
    }


def compile_proposals(
    brand: str,
    industry_text: str = "",
    en_name: str = "",
    subtitle: str = "",
    motif: str = "",
    secondary_cue: str = "",
    vibe: str = "",
    elem_a: str = "",
    elem_b: str = "",
    style_ref: str = "",
    action: str = "",
    outfit: str = "",
    anthropomorphic: bool = False,
    letter: str = "",
    font_ref_desc: str = "",
    style_override: str | None = None,
    palette_override: str | None = None,
    leap_override: str | None = None,
    custom_shots: list[str] | None = None,
    extra_bans: list[str] | None = None,
    profile_id: str = "weak_hy_image_35",
) -> dict:
    dp = load_json("design_principles.json")
    industries = get_industries()
    styles = get_styles()
    palettes = get_palettes()
    fonts = get_font_pairings()
    profiles = get_model_profiles()

    profile = profiles.get(profile_id, profiles["weak_hy_image_35"])
    ind_id = industry_text if industry_text in industries else match_industry(industry_text)
    ind = industries[ind_id]
    eff_motif = (motif or "").strip() or ind["default_motif"]
    eff_sub = (subtitle or "").strip() or ind["name_zh"].split("/")[0].strip()
    eff_en = (en_name or "").strip() or ind["en_subtitle"]
    monogram = derive_monogram_letters(brand, en_name)

    bans, leaps = _auto_leap_scenarios(brand, industry_text, vibe, eff_motif)
    if extra_bans:
        bans = list(extra_bans) + bans
    if custom_shots:
        for i, shot in enumerate(custom_shots[:3]):
            if shot.strip():
                leaps[i]["leap_action"] = shot.strip()
    if leap_override and any(o["id"] == leap_override for o in dp["black_pencil_leap_operators"]):
        leaps[0]["op"] = leap_override

    ops_map = {o["id"]: o for o in dp["black_pencil_leap_operators"]}
    raw_proposals = ind["proposals"]

    compiled = []
    for idx, leap in enumerate(leaps):
        p = raw_proposals[min(idx, len(raw_proposals) - 1)]
        st = styles[style_override if (style_override and style_override in styles and idx == 0) else p["style"]]
        pal = palettes.get(palette_override or p["palette"], palettes[st["default_palette"]])
        fp = fonts.get(st["default_font_pairing"], fonts["modern_sans"])
        op = ops_map[leap["op"]]

        prompt = _build_v5_prompt(brand, en_name, leap, dp, bans)
        # Keep V2 icon-only fallback safe
        icon_tpl = st["weak_prompt"]
        overhead = len(icon_tpl.replace("{motif}", ""))
        safe_motif = eff_motif[: max(24, profile["max_prompt_chars"] - overhead)].rsplit(" ", 1)[0] if len(eff_motif) > max(24, profile["max_prompt_chars"] - overhead) else eff_motif
        icon_only_prompt = icon_tpl.replace("{motif}", safe_motif).strip()

        compiled.append(
            {
                "slot": leap["slot"],
                "label": leap["label"],
                "leap_operator_id": op["id"],
                "leap_operator_name_zh": op["name_zh"],
                "skeleton": leap["skeleton"],
                "aha_formula": op["aha_formula"],
                "wordmark_craft_move": leap["craft"],
                "style_id": st["id"],
                "recommended_primary_route": (
                    "integrated_ai_then_vectorize"
                    if len(brand.strip()) <= 5
                    else "ai_icon_then_compose"
                ),
                "fallback_route": "vector_only",
                "recommended_ai_size": profile["recommended_size"],
                "fallback_vector_mark": p.get("mark") or st["default_vector_mark"],
                "monogram_letters": monogram,
                "layout_id": p["layout"],
                "palette_id": pal["id"],
                "font_pairing_id": fp["id"],
                "integrated_logo_prompt": prompt,
                "ai_prompt_icon_only": icon_only_prompt,
                "integrated_export_command": (
                    f'python3 scripts/export_bundle.py --brand "{brand}" --en "{eff_en}" '
                    f'--subtitle "{eff_sub}" --style "{st["id"]}" --integrated-png "work/concept_{leap["slot"]}.png" '
                    f'--out "output/{brand}_Logo_Delivery"'
                ),
                "compose_command": (
                    f'python3 scripts/export_bundle.py --brand "{brand}" --en "{eff_en}" '
                    f'--subtitle "{eff_sub}" --style "{st["id"]}" --palette "{pal["id"]}" '
                    f'--layout "{p["layout"]}" --font "{fp["id"]}" --mark "{p.get("mark") or st["default_vector_mark"]}" '
                    f'--out "output/{brand}_Logo_Delivery"'
                ),
            }
        )

    ea, eb, sref_default = _suggest_dual_elements(brand, industry_text, elem_a, elem_b)
    eff_sref = (style_ref or "").strip() or sref_default
    fusion_2x3 = _build_fusion_2x3_prompts(ea, eb, eff_sref, dp)
    photo_engine = _build_photo_to_logo_prompts(brand, eff_motif, action, outfit, anthropomorphic, eff_sref, dp)
    bbkt_prompts = _build_bbkt_stage_prompts(brand, eff_en, industry_text, letter, monogram, font_ref_desc, dp)

    lb = dp["lightweight_brand_thinking"]
    mockup_prompt = (
        lb["optional_mockup_sheet_prompt_en"]
        .replace("{brand}", brand)
        .replace("{industry}", industry_text or ind["name_zh"].split("/")[0].strip())
    )
    zh_avoid_map = {
        "tech": "不要烂大街地球网格 / 不要太科幻浮夸",
        "cute": "不要幼稚杂乱 / 不要油腻模板化假笑",
        "food": "不要俗套餐具堆砌 / 不要廉价花哨配色",
        "tea": "不要老气刻板茶壶 / 不要过多装饰碎纹",
    }
    it_low = f"{ind_id} {industry_text}".lower()
    if any(k in it_low for k in ["tech", "ai", "saas", "科技"]):
        zh_avoid_default = zh_avoid_map["tech"]
    elif any(k in it_low for k in ["pet", "cat", "toy", "萌", "宠", "潮玩"]):
        zh_avoid_default = zh_avoid_map["cute"]
    elif any(k in it_low for k in ["tea", "茶"]):
        zh_avoid_default = zh_avoid_map["tea"]
    elif any(k in it_low for k in ["food", "bake", "cafe", "餐", "烘", "咖"]):
        zh_avoid_default = zh_avoid_map["food"]
    else:
        zh_avoid_default = "不要太花哨 / 不要俗套行业图标 / 不要死板居中排排坐"
    lightweight_card = {
        "rule": lb["beginner_rule"],
        "draft_4_lines": [
            f"一句话定位：{brand} —— 面向{ind['name_zh'].split('/')[0].strip()}相关用户的品牌标识",
            f"想留下的印象：{vibe or '清晰好记 / 有巧思 / 高级耐看'}",
            f"尽量避开的感觉：{zh_avoid_default}",
            "常用场景：微信头像 / 门头招牌 / 包装物料 / 宣传图",
        ],
        "ask_user_line": "以上是我先替你补的草稿，回个「行」我就开画，想改哪句直接说～",
        "human_rationale_rule": lb["human_rationale_rule"],
        "optional_mockup_sheet_prompt_en": mockup_prompt,
        "recommended_mockup_size": "2560x1440",
    }

    return {
        "version": "11.0.0",
        "execution_policy": "AI_IMAGE_FIRST: 默认必须调用宿主 AI 生图工具（如 HY-Image 3.5）生成视觉主稿，严禁在用户未要求『0积分/纯几何矢量』时偷懒用 Python 手写 SVG 圆形方框交差！Python 仅负责切格、去底精追矢量化、配色预览、手绘化与印刷无损打包。",
        "brand": brand,
        "en_name": eff_en,
        "subtitle": eff_sub,
        "industry_id": ind_id,
        "vibe": vibe,
        "monogram": monogram,
        "lightweight_brand_card": lightweight_card,
        "bbkt_7step_and_lettermark": bbkt_prompts,
        "handdrawn_3chars_toolkit": {
            "three_characteristics": dp["handdrawn_3chars_toolkit"]["three_characteristics"],
            "prompt_direct_handdrawn_zh": dp["handdrawn_3chars_toolkit"]["prompt_direct_handdrawn_zh"].replace("{motif}", eff_motif).replace("{industry}", industry_text or ind["name_zh"]),
            "prompt_element_to_handdrawn_zh": dp["handdrawn_3chars_toolkit"]["prompt_element_to_handdrawn_zh"].replace("{motif}", eff_motif),
            "lazy_roughen_command": 'python3 scripts/handdrawn_roughen.py --input "work/mark_clean.svg" --out-svg "work/mark_handdrawn.svg" --preset gentle --preview "work/handdrawn_preview.png"',
            "presets": ["gentle (微抖治愈风)", "marker (粗马克笔手搓风)", "woodcut (复古版画斑驳风)"],
        },
        "dual_element_fusion_2x3": {
            "elem_a": ea,
            "elem_b": eb,
            "style_baseline": eff_sref,
            "recommended_grid_size": "2560x1440",
            "prompt_text_to_2x3_grid": fusion_2x3["en_text_to_2x3_grid"],
            "prompt_three_image_upload_zh": fusion_2x3["zh_three_image_upload"],
            "slice_command": 'python3 scripts/slice_grid.py --input "work/fusion_2x3.png" --out-dir "work/cells" --rows 2 --cols 3',
            "post_pick_note": dp["dual_element_fusion_engine"]["post_selection_cleanup_rule"],
            "recommended_layouts": ["split_sandwich", "horizontal_right", "horizontal", "stacked"],
        },
        "photo_to_logo_and_recipe": photo_engine,
        "killed_first_3_cliches": bans[:4],
        "anti_safe_skeleton_ban": dp["anti_safe_skeleton_ban"],
        "critique_pass_threshold": dp["critique_rubric"]["pass_threshold"],
        "critique_wow_threshold": dp["critique_rubric"]["wow_threshold"],
        "one_vote_veto_rules": dp["critique_rubric"]["one_vote_veto_rules"],
        "proposals": compiled,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="V10 Universal Logo Compiler (Lightweight Brand Card + 5 Modes + BBKT 7-Step + Hand-Drawn).")
    ap.add_argument("--brand", required=True)
    ap.add_argument("--industry", default="general")
    ap.add_argument("--vibe", default="")
    ap.add_argument("--en", default="")
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--motif", default="")
    ap.add_argument("--letter", default="", help="模式 5 Lettermark 目标字母（如 M、SB，留空自动提取）")
    ap.add_argument("--font-ref-desc", default="", help="Step 4 字体参考 7 维气质补充描述")
    ap.add_argument("--elem-a", default="", help="A×B 共形融合：具体元素 A")
    ap.add_argument("--elem-b", default="", help="A×B 共形融合：具体元素 B")
    ap.add_argument("--style-ref", default="", help="风格规则基准描述（线宽/端点/配色/细节密度）")
    ap.add_argument("--action", default="", help="多图食谱：动作姿态（如 flying pose raising one fist）")
    ap.add_argument("--outfit", default="", help="多图食谱：服饰/道具（如 retro white spacesuit）")
    ap.add_argument("--anthropomorphic", action="store_true", help="为植物/器物增加放松拟人化表情（去 AI 味）")
    ap.add_argument("--secondary-cue", default="")
    ap.add_argument("--style", default="")
    ap.add_argument("--palette", default="")
    ap.add_argument("--leap", default="")
    ap.add_argument("--shot", action="append", default=[])
    ap.add_argument("--ban-cliche", action="append", default=[])
    ap.add_argument("--profile", default="weak_hy_image_35")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    res = compile_proposals(
        brand=args.brand,
        industry_text=args.industry,
        en_name=args.en,
        subtitle=args.subtitle,
        motif=args.motif,
        secondary_cue=args.secondary_cue,
        vibe=args.vibe,
        elem_a=args.elem_a,
        elem_b=args.elem_b,
        style_ref=args.style_ref,
        action=args.action,
        outfit=args.outfit,
        anthropomorphic=args.anthropomorphic,
        letter=args.letter,
        font_ref_desc=args.font_ref_desc,
        style_override=args.style or None,
        palette_override=args.palette or None,
        leap_override=args.leap or None,
        custom_shots=args.shot or None,
        extra_bans=args.ban_cliche or None,
        profile_id=args.profile,
    )
    txt = json.dumps(res, ensure_ascii=False, indent=2)
    if args.out:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
