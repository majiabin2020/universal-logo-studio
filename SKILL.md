---
name: universal-logo-studio
description: 通用“哇哈级”创意 Logo 设计工坊 V12（强制 AI 生图造灵魂 · 严禁代码手写丑 SVG · 无损全格式印刷交付）。默认必须调用宿主 AI 生图工具（HY-Image 3.5 / ImageGen / Nano Banana）产出真正有灵气、专业、大气的创意视觉稿与定制字标，再用内置 Python 工具链做切格、去底精追矢量化、实图 3 选 1 配色预览、一键手绘化与分层无损交付包（SVG/CMYK PDF/AI/EPS/DXF/CDR/VI 规范卡）。内置 27 款免费可商用 SIL OFL 字体。
---

# Universal Logo Studio V12（强制 AI 生图 · 零手写丑 SVG · 无损印刷交付）

> ## ★ 三条绝对不可逾越的红线（违者直接失败！）
> 1. **严禁手写 SVG 代码画图形！** 绝对禁止用 Python/脚本写 `<polygon>`、`<circle>`、`<ellipse>`、`<path>` 凭空拼动物、人物、火焰、建筑、食物或任何 Logo 图形（**就算你觉得“很简单的轮廓”也不准画** — AI 手写 SVG 坐标必成儿童简笔画垃圾！）。
> 2. **默认必须调用 AI 生图工具（如 HY-Image 3.5 / ImageGen）！** 创意主稿、双元素融合 `2×3`、Lettermark `2×2`、以及定制字标**一律必须走生图工具产出真实 `.png` 原图**（推荐 `2560x1440` 或 `1920x1920`），再用 `slice_grid.py` / `clean_and_vectorize.py` / `vectorize_logo.py` 矢量化。**禁止**以“省积分”“更可控”“怕写错字”为借口跳过生图！
> 3. **如果当前环境确实没有任何生图工具：** 立即停下来诚实告诉用户 *“当前工具未开启 AI 生图，无法保证专业图形质感”*，并把编好的 Prompt 给用户去生图工具跑图再发回来；**只有在用户明确回复「不用生图 / 只要内置纯几何标」时**，才允许使用 `vector_marks.py`。

---

## 分工原则（AI 造灵魂 · Python 做工程）
- **AI 生图工具**：负责 **灵气、审美、有机曲线、A×B 融合脑洞、定制书法/创意字标、真实质感**。
- **Python 本地工具**：只负责 **后处理与无损交付**：`slice_grid.py`（切格编号）、`clean_and_vectorize.py`（去底提纯矢量化）、`vectorize_logo.py`（图文一体高精度转矢量）、`compare_concepts.py`（提案板）、`palette_preview.py`（实图 3 选 1 配色）、`handdrawn_roughen.py`（一键『抖/歪/断』手绘化）、`export_bundle.py`（分层 SVG / 真 CMYK 出血 PDF / AI 兼容 / EPS / DXF / CDR 脚本 / VI 规范卡）。

---

## 首次安装 / 新手欢迎引导
用户刚装好本 Skill 或问“怎么用 / 有什么字体”时，先跑 `python3 bootstrap.py`（缺依赖跑 `python3 bootstrap.py --install`），再用亲切大白话告诉用户：
1. **能做什么**：只需 1 句话（品牌名 + 做什么），先出 4 行大白话方向卡确认，再用 AI 生图出惊艳方案（自带打分与实图配色板），定稿打包 28–31 个无损印刷/设计文件。
2. **27 款免费可商用字体（SIL OFL 1.1 · 19 组搭配）**：展示 [references/font_specimen_sheet.png](references/font_specimen_sheet.png)（含思源黑/宋、得意黑、站酷黄油/小薇/快乐、马善政/志莽/流江毛草及 16 款英文；支持 `python3 scripts/font_catalog.py --specimen work/my_fonts.png --zh "品牌名"` 实时试字）。
3. **怎么开始**：只需告诉 ① 品牌名 ② 做什么 ③ 想要什么感觉（可不填）。
4. **怎么修改**：直接说人话——「再换 3 个方向」「第 2 个字写错了重画」「太复杂了做减法」「换得意黑/毛笔字」「换墨绿配金」「改成手绘版画风」「出一张门头/包装效果图」。

---

## 4 大 AI 生图创作模式（按需求选 1 个，均强制调生图！）

1. **模式 1（默认首选 · 脑洞炸裂）`A × B 双元素共形融合 · 2×3 六宫格`**
   - 拆出 2 个谐音/轮廓同构的具体元素（如：`老马烧烤 = 奔腾骏马 × 炭火串签`、`茶狐 = 狐狸 × 茶壶`、`鲸书 = 鲸鱼 × 翻开的书`）。
   - 调用 AI 生图工具出 **1 张 `16:9`（`2560x1440`）纯白底无文字 `2×3` 六宫格**（支持用户传 2 张素材图 + 1 张风格参考图用 `prompt_three_image_upload_zh`，或纯文生图用 `prompt_text_to_2x3_grid`）→ `slice_grid.py` 切格编号 → 挑最神仙 1 格 → `clean_and_vectorize.py` 转矢量 → 搭 27 款商用字体（`split_sandwich` / `horizontal_right` / `horizontal` / `stacked`）！
2. **模式 2（餐饮/国潮/品牌字标绝配！）`字即 Logo · 图文一体 AI 直出`**
   - 用 `prompt_compiler.py` 输出的 `proposals[0..2].integrated_logo_prompt` **直接调 AI 生图（`1920x1920`）**，让品牌名本身拥有定制手写/书法/折射/共形灵魂 → 亲自看图确认每一个笔画 100% 正确 → **`export_bundle.py --integrated-png`** 直接色度分离高精度转矢量！
3. **模式 3（有照片必用）`照片秒变 Logo` & `四要素食谱组装`**
   - 先用 4 条红线帮用户把关选图（避开遮挡 / 杂乱多主体 / 复杂花纹 / 他人版权 IP）。
   - 再用 `prompt_two_image_style_transfer_zh`（图 1 取主体特征，图 2 只借画法规则）或 `--action` / `--outfit` / `--anthropomorphic` 四要素食谱调 AI 生图！
4. **模式 4（科技/字母/极简国际感）`Lettermark 2×2 黑白几何`**
   - 调用 AI 生图工具（`2560x1440`）按 `step3_lettermark_2x2_en` 出 4 个纯黑白国际几何字母符号 → `slice_grid.py` 切格 → `clean_and_vectorize.py` 精追矢量！

---

## 7 步“严苛甲方”控场流（对小白极简，零废稿！）

1. **Step 1 · 4 行轻品牌卡（0 积分，不拷问小白！）**：即使只说「老马烧烤，卖烤串」，**禁止甩专业策略问卷**，直接补全 4 行大白话草稿（`一句话定位 / 3 个想要的感觉 / 2 个不想像什么反向词 / 常用场景`），请用户回「行」或微调。
2. **Step 2 · 生图前 4 方向确认表（0 积分）**：跑 `scripts/prompt_compiler.py`（`--brand --industry --elem-a --elem-b --letter --motif --out work/proposals.json`），列出拉黑的 3 个第一联想 + 4 行方向表 + 推荐理由，确认后再调生图。
3. **Step 3 · 调用 AI 生图出提案板（必须调生图工具！）**：
   - 生成 `work/fusion_2x3.png`（`2560x1440`）或 `work/concept_A/B/C.png`（`1920x1920`）；
   - 六宫格先 `python3 scripts/slice_grid.py --input work/fusion_2x3.png --out-dir work/cells --rows 2 --cols 3`；
   - 拼板展示：`compare_concepts.py --grid2x2`（橙标 A/B/C/D，支持只重绘单格！）或 `compare_concepts.py`（1×3 含黑白缩小预览）。
   - **亲自看图苛刻打分（满分 100，≥82 才过关！）**：凡平庸俗套、像儿童简笔画、或任何 1 个笔画/字母错误，**必须重写 Refine Prompt 重调 AI 生图**！
4. **Step 4 · 定制字标（优先 AI 生图，长名/连错 2 次再回退 OFL 字体）**：
   - 若选图文一体稿（模式 2）跳过此步；若选纯图形格（模式 1/3/4），可调 AI 生图按 `step4_wordmark_7d_en`（7 维字体拆解）定制字标，或搭配内置 27 款免费商用字体（`--font <pairing_id>`）。
5. **Step 5 · 图文组合定稿**：确定横版/竖版/半包围（`split_sandwich`）/左字右图（`horizontal_right`）或双标志系统（紧凑图形做头像，展开横版做门头）。
6. **Step 6 · 实图 3 选 1 配色预览板（0 积分）**：运行 `palette_preview.py` 在定稿 Logo 上秒出 `1×3` 实图配色对比（浅底或深底，附 HEX/CMYK）。
7. **Step 7 · 无损分层交付 + 人话版释义 + 可选场景样机**：
   - **模式 2（AI 图文一体主稿）**：`python3 scripts/export_bundle.py --brand "..." --style "<id>" --integrated-png "work/concept_X.png" --rationale "30-60字人话释义" --out "output/<品牌>_Logo_Delivery"`
   - **模式 1/3/4（AI 图形格 + OFL 字体）**：先跑 `clean_and_vectorize.py --input "work/cells/cell_0X.png" --out-svg "work/mark_clean.svg" --mode color --max-colors 2`（自动生成 `.palette.json` 和 `_mono.svg`），需要手绘风再跑 `handdrawn_roughen.py --preset woodcut|marker|gentle`，最后跑 `export_bundle.py --mark-svg "work/mark_clean.svg" --rationale "..."`！
   - 定稿后若用户想看落地效果，用 `lightweight_brand_card.optional_mockup_sheet_prompt_en` 调 AI 生图出 **1 张 `16:9` `2×3` 真实场景样机拼图**（招牌/包装/衣服/手机/官网）。
   - 交付时必须向用户展示：提案板、`Brand_Spec_Sheet.png`、`logo_qa_test_sheet.png`、`.zip` 路径，并诚实说明 `.ai` 为 PDF 兼容真矢量、`.cdr` 提供无损 PDF/EPS/SVG + Windows COM 脚本（复杂描边可在 AI/CDR 顺手微调 2–3 个锚点）。

---

## 常用脚本速查
```bash
python3 bootstrap.py                                                          # 环境自检 + 欢迎指南
python3 scripts/font_catalog.py --specimen work/fonts.png --zh "品牌名"        # 专属 19 组试字图鉴
python3 scripts/prompt_compiler.py --brand "品牌名" --industry "行业" --elem-a "A" --elem-b "B" --out work/proposals.json
python3 scripts/slice_grid.py --input work/fusion_2x3.png --out-dir work/cells --rows 2 --cols 3
python3 scripts/clean_and_vectorize.py --input work/cells/cell_02.png --out-svg work/mark_clean.svg --mode color --max-colors 2
python3 scripts/compare_concepts.py --grid2x2 --brand "品牌名" --item "work/cells/cell_01.png|方案1|技法1" ... --out work/proposal_2x2.png
python3 scripts/palette_preview.py --brand "品牌名" --mark-svg work/mark_clean.svg --palettes "ink_vermilion,emerald_brass,cobalt_pulse" --out work/palette_3up.png
python3 scripts/handdrawn_roughen.py --input work/mark_clean.svg --out-svg work/mark_hd.svg --preset woodcut --preview work/hd.png
python3 scripts/export_bundle.py --brand "品牌名" --integrated-png work/concept_A.png --rationale "人话释义" --out output/品牌_Logo_Delivery
```
