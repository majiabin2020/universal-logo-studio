---
name: universal-logo-studio
description: 通用“哇哈级”创意 Logo 设计工坊 V11（AI 生图造灵魂 · 无损矢量做交付）。强制默认调用宿主 AI 生图模型（如 HY-Image 3.5 / ImageGen / Nano Banana）产出真正有灵气、有设计感、不生硬的创意视觉稿，再用内置 Python 工具链完成自动切格、去底精追矢量化、配色预览、一键手绘化与全格式无损印刷包交付（SVG/CMYK PDF/AI/EPS/DXF/CDR/VI 规范卡）。严禁未经用户同意偷偷用代码画几何 SVG 凑数。
---

# Universal Logo Studio V11（AI 生图造灵魂 · 无损矢量做交付）

> ## ★ 最高铁律：默认必须调用 AI 生图（严禁偷懒用代码手写 SVG 几何凑数！）
> - **分工非常明确**：
>   - **AI 生图模型（如 WorkBuddy 内置 HY-Image 3.5 / ImageGen）** = 负责 **灵气、审美、曲线张力、A×B 融合脑洞、定制手绘字标、真实质感**（凡出创意图形、Lettermark、定制字标，**默认必须调生图工具**！）。
>   - **Python 本地脚本（`slice_grid` / `clean_and_vectorize` / `vectorize_logo` / `palette_preview` / `handdrawn_roughen` / `export_bundle`）** = 只负责 **后处理与无损交付**（切格、去底矢量化、实图配色预览、手绘化、分层 SVG/CMYK PDF/AI/EPS/DXF/VI 规范打包）。
> - **严禁行为**：在用户**没有明确说**「不用生图 / 0 积分 / 纯几何矢量」且当前 Agent **有生图工具**的前提下，**绝对禁止**以“省积分”“几何线条更可控”“怕拼写错”为借口跳过 HY-Image 3.5、直接用 Python 写 `<circle>`/`<rect>`/`<path>` 或调用 `vector_marks.py` 硬画生硬 Logo 交差！
> - **何时才允许回退本地纯矢量（备用模式 5）**：① 用户明确要求「0 积分 / 不要 AI 生图 / 纯代码几何」；② 当前环境**确实没有**任何生图工具；③ 品牌名超过 5 个字或连错 2 次后，**仅把文字部分**回退到内置 27 款免费商用 OFL 字体排版（图标仍优先用 AI 生图！）。

核心突破：**普通小白当“严苛甲方”最稳的打法 = AI 生图 4 大创作王牌 × 7 步分阶段把关（先文字确认省废稿 → 调生图出灵魂 → 选稿精追矢量化 → 实图挑色 → 分层无损交付）！**

V11 创作引擎（前 4 种**均强制调用 AI 生图**，第 5 种仅作兜底）：

- **王牌模式 1（默认首选 · 脑洞炸裂）：`A × B 双元素共形融合 · 2×3 六宫格赛马法`**
  1. 从品牌名拆解/谐音或**轮廓同构**挑 2 个具体元素 A 和 B（如：`奇想龙 = 变色龙 × 灯泡`、`羊小饺 = 绵羊 × 饺子`、`兔剪 = 兔子双耳 × 张开的剪刀`、`茶狐 = 狐狸 × 茶壶`、`鲸书 = 鲸鱼 × 翻开的书`）。
  2. **支持用户上传 3 张图（2 张素材图 + 1 张风格参考图）**，也支持**零图纯文生图一句话直出**！
  3. **只花 1 张图积分（16:9，推荐 `2560x1440`），一次产出 `2×3` 共 6 种完全不同的融合技法**：
     - `01 共用轮廓`（最高级：一根曲线同时属于 A 和 B）
     - `02 负空间嵌入`（A 藏在 B 的留白剪影里）
     - `03 左右半拼`（中轴对称左 A 右 B）
     - `04 一笔共形贯穿`（如兔耳→刀刃→∞把手）
     - `05 局部替换/穿戴`（如圣诞树扣八爪鱼头）
     - `06 抱持互动嵌套`（紧凑共享同一外轮廓）
  4. `slice_grid.py` 自动切出 6 张独立单图并生成带 `01..06` 编号的挑图板 → 选中最巧妙 1 格 → **`clean_and_vectorize.py` 去杂精修矢量化**（去掉多余光芒线/碎纹/阴影/多余双线！）→ 搭配 **27 款免费商用字体** 与多元版式（**`split_sandwich` 半包围如 `幻🐺狼`、`horizontal_right` 左字右图如 `Chamelo 奇想龙`、`stacked`、`horizontal`**）+ 一句灵魂 Slogan！
- **王牌模式 2（字即 Logo · 东方/现代/极简绝配）：`纯字体创意剧场` + 黑铅笔跃迁**
  不额外挂独立图标，让品牌名笔画本身发生共构、折射、飞白、负空间缺口或双稳态翻转（见 `references/design_principles.json`），直接经 `vectorize_logo.py` 高精度无损转矢量！
- **王牌模式 3（有照片必用！）：`照片秒变 Logo` & `多图四要素食谱组装`**（融汇胡晓波工作室《用AI，把照片秒变LOGO！》精髓）：
  - **选图 4 条红线**（先帮用户把关！）：① 避免遮挡严重/特征不清；② 避免主体过多画面杂乱；③ 避免主要靠复杂花纹纹理（如青花瓷盘）；④ 严禁使用他人原创 IP / 受版权保护角色。
  - **双图风格规则解耦法则**：*“图 1 提供主体最关键的 2–3 个特征与姿态，图 2 只借视觉规则（线面关系、粗细端点、曲线特点、色块比例、细节密度），严禁沿用图 2 的原有主体、轮廓或文字！”*（提示词在 `prompt_compiler.py` 输出的 `photo_to_logo_and_recipe.prompt_two_image_style_transfer_zh`）
  - **四要素食谱控制（`--action` / `--outfit` / `--anthropomorphic`）**：像炒菜写食谱一样分别指定 **主角长相 + 动作姿态 + 服饰道具 + 风格画法**（如：`猫咪 + 举拳飞行 + 宇航服 + 粗描边卡通`）；植物/器物可开 `--anthropomorphic` 增加放松拟人化闭眼微笑（去 AI 味假笑）！
  - **二次设计师减法精修**：初稿≠终稿！删多余背景色块、合并近距离双线（能共用一条线绝不画两条）、对齐平行拱门柱脚、替换太 AI 味的常规表情。
- **王牌模式 4（字母/国际极简必用！**必须调 AI 生图**）：`Lettermark 2×2` 黑白几何字母标**（源自胡晓波工作室 `BBKT-logo` / `MENOVE` / `SENBAO`）：
  **必须用 AI 生图（如 HY-Image 3.5，`2560x1440`）** 生成！锁定「平行线起伏 / 粗壮单体几何 / 斜切负空间」，**首轮纯黑白排除色彩干扰**，1 张 `16:9` 图出 4 个真正大师级、绝不生硬的几何字母符号（`--letter "M"` 或 `"SB"`）→ `slice_grid.py` 切格 → `clean_and_vectorize.py` 精追转矢量！（**禁止**用 Python 手写 `<circle>`/`<path>` 凑数！）
- **备用模式 5（仅限无生图工具 / 用户明确要求“0 积分不用生图”时启用！）：纯矢量几何兜底**（16 枚参数化几何标 + 27 款免费商用字体）。

---

## ★ V11 黄金控场流：BBKT 7 步“严苛甲方”分阶段审批（AI 生图造灵魂！）

> 来自 `BBKT-logo` 实战核心：**不要把结构、字体、颜色搅在一锅里瞎赌积分！** 像真正的设计总监一样分步向用户交稿拍板（**Step 3 和 Step 4 默认必须调用 AI 生图，省废稿≠不生图！**）：
> 1. **Step 1 需求 + 可选参考图**（0 积分 · **绝不拷问小白！**）：哪怕用户只给「品牌名 + 做什么」，**严禁甩出专业策略问卷**；由 Agent 默默补全 **4 行大白话轻品牌卡**（一句话定位 / 3 个想要的感觉 / **2 个不想像什么反向词** / 常用场景），补一句“回个「行」我就继续，想改哪句直接说～”。
> 2. **Step 2 生图前 4 方向确认表**（0 积分！）：**先别急着盲烧废稿！** 向用户展示『暂定创意假设 + 参考图共同语言提炼 + 4 行表格（方向 / 主体元素 / 构成方式 / 代表含义）+ 我的判断推荐』，等用户点头或调整（如“两个纯 S、两个 S+B”）后再**正式调用 AI 生图**！
> 3. **Step 3 AI 生图图形提案板（`2×2` 或 `2×3` · 必须调生图工具！）**：几何/字母类用 `step3_lettermark_2x2_en`（`2560x1440` 纯黑白），双元素融合类用 `dual_element_fusion_2x3.prompt_text_to_2x3_grid`（`2560x1440`），卡通/IP 直接扁平彩稿。生成后用 `slice_grid.py` 切出单图，再用 `compare_concepts.py --grid2x2` 拼成橙标 `A/B/C/D` 客户提案板；若某格太普通（如“方案 A 老虎不够夸张”），**只单独再调 1 次 AI 生图重绘那一格并替换进板子**！
> 4. **Step 4 AI 定制品牌字标（7 维拆解 · 优先 AI 生图！）**：选定图形后，**优先调用 AI 生图工具**按 `bbkt_7step_and_lettermark.step4_wordmark_7d_en` 单独生成 3 款真正有定制感的字标（宽体切角 / 连续链路 / 负空间模块，可把品牌特征藏进笔画负形，如“闪”字人部→闪电），生成后亲自看图验字（硬闸门）。**只有**当生图连错 2 次或品牌名超过 5 字时，才回退使用内置 27 款免费商用 OFL 字体精排！
> 5. **Step 5 图文组合与双标志系统定稿**：出横版/竖版对比，必要时给『双标志系统』建议（紧凑图形做 App 图标/头像，展开横版做官网/门头）。
> 6. **Step 6 色彩计划 3 选 1 实图预览（0 积分！）**：绝不干巴巴报 HEX！直接运行 `scripts/palette_preview.py` 在定稿 Logo 上渲染 **浅底或深底 `1×3` 实图配色提案板**（附 HEX/CMYK），让小白看图挑色！
> 7. **Step 7 分层可编辑矢量交付 + 人话版标志释义 + 可选场景样机**：每个方案必附 **30–60 字大白话标志释义**（并传入 `export_bundle.py --rationale "..."` 自动写入交付说明，小白可直接发朋友圈/汇报）；交付带语义图层（`Background / Icon / Wordmark_CN / Wordmark_EN / Subtitle`）的 SVG / `.ai` + 独立图形/字标 SVG + 全套印刷格式。定稿后用户若想看实际效果，可再用 `lightweight_brand_card.optional_mockup_sheet_prompt_en` 一键出 **1 张 `2×3` 真实场景样机拼图**（手机 / 招牌 / 包装 / 衣服 / 官网）！若源稿含复杂手绘描边，主动诚实提醒用户在 AI/CDR 顺手微调 2–3 个锚点或细描边即可，**把 Token 花在创意上，别死磕自动锚点！**

```bash
# Step 3: 橙标 2×2 四宫格提案板（支持只替换 cell_A.png 重跑单格重绘！）
python3 scripts/compare_concepts.py --grid2x2 --brand "品牌名" --subtitle "四选一图形提案" \
  --item "work/cell_A.png|方案A|构成方式A" --item "work/cell_B.png|方案B|构成方式B" \
  --item "work/cell_C.png|方案C|构成方式C" --item "work/cell_D.png|方案D|构成方式D" \
  --out "work/proposal_2x2.png"

# Step 6: 0 积分实图 3 选 1 配色提案板（支持 --bg-mode dark 或 --custom "AI紫曜:#7B4DFF:#F0E8FF:#7B4DFF:#140B2D"）
python3 scripts/palette_preview.py --brand "品牌名" --en "BRAND EN" \
  --mark-svg "work/mark_clean.svg" --palettes "ink_vermilion,emerald_brass,cobalt_pulse" \
  --bg-mode light --out "work/palette_preview_3up.png"

# 可选手绘风神器（零积分！建议只对图形标 icon_only 运行，再搭配快乐体/志莽行书/Caveat 排版，避免极细副标小字失真！）
python3 scripts/handdrawn_roughen.py --input "work/mark_clean.svg" \
  --out-svg "work/mark_handdrawn.svg" --preset woodcut --preview "work/handdrawn_preview.png"
```

---

## 首次安装 / 用户问“怎么用”时的欢迎引导（直接按此结构回复用户！）

当用户刚安装完本 Skill、询问“有什么功能 / 有什么字体 / 怎么用 / 怎么开始”，或只说了一句“帮我设计个 Logo”但没给具体信息时，**先运行 `python3 bootstrap.py` 自检环境，然后用亲切、无技术术语的口吻告诉用户下面 4 件事**（**不要**甩给用户一堆命令行参数！）：

1. **我能帮你做什么**：
   - 不限行业与风格，一次给 **3 套创意完全不同的 Logo 方案**（自带 8 维打分 + 黑白缩小测试板），并支持持续迭代微调；
   - 选定后一键交付 **31 个无损文件压缩包**：高清 PNG（浅/深/透明/横版/头像）、SVG（可编辑+全转曲）、**真 CMYK 3mm 出血裁切印刷 PDF**、PDF 兼容 `.ai`、CMYK `.eps`、发光字/激光切割 `.dxf`、CorelDRAW 直开指南与转换脚本、以及一页 VI 品牌视觉规范卡。
2. **有哪些免费可商用字体（内置 27 款 SIL OFL 1.1 · 19 组搭配，无需联网）**：
   - **现代科技 / 企业 / 极客**：思源黑体（Regular/Bold/Black）、**得意黑（斜体先锋）** + Inter / Montserrat / Space Grotesk / Syne / JetBrains Mono
   - **高端奢华 / 建筑 / 美妆 / 花艺**：思源宋体 Bold、**站酷小薇体** + Cinzel / Cormorant Garamond / Playfair Display / DM Serif Display
   - **可爱萌系 / 零食 / 宠物 / 新消费**：**站酷庆科黄油体**、站酷快乐体、饱满圆润黑体 + Fredoka / Caveat
   - **国风 / 茶饮 / 日料 / 烧烤 / 烘焙**：**马善政楷书、志莽行书、流江毛草** + Bebas Neue / Oswald / Abril Fatface / Pacifico
   - 直接展示 [references/font_specimen_sheet.png](references/font_specimen_sheet.png) 给用户挑，并告诉用户：**“如果想看你自己的品牌名在不同字体下的效果，说一声我立刻帮你生成专属 19 组字体对比图！”**
3. **怎么快速开始（只需告诉我 3 件事，直接照着发就行）**：
   - ① **品牌叫什么**（中文名；如有英文名/副标/创立年份一起带上）
   - ② **做什么业务 / 给谁看**
   - ③ **想要什么感觉**（没想法可以不填，我帮你出 3 个不同方向！）
   - 附 3 句可直接抄的开场白：
     - *「帮我的宠物零食品牌『喵呜一口』设计 Logo，英文 MEOW BITE，可爱吸睛一点，先出 3 个方向给我挑」*
     - *「给我的建筑空间工作室『折光』做极简高端 Logo，要国际感、有巧思，不要俗套楼房」*
     - *「帮我的社区咖啡馆『山谷烘焙』做治愈有温度的 Logo，想看用我品牌名渲染的字体图鉴」*
4. **后续怎么优化、修改、完善 Logo（随时说人话调整）**：
   - **嫌创意不够惊艳 / 想换思路** → 说「再给我 3 个完全不同的方向」或「第 2 张思路很好，但太复杂了，帮我做极简减法再出一版」
   - **局部精修 / 写错字** → 说「第 2 个字笔画不对，保留整体构图重新画」或「把装饰小星星去掉」
   - **换字体** → 说「太硬了，换成站酷小薇体 / 黄油体 / 得意黑 / 流江毛草」或「给我出 19 组字体对比图」
   - **换配色** → 说「换成墨绿配香槟金」「把主色改暖一点」「看看深底反白好不好看」
   - **换版式与质感** → 说「帮我出横版做门头 / 圆形做头像 / 纯图形做 App 图标 / 加个单字印章 / **改成手绘治愈感 / 粗马克笔风 / 复古版画斑驳风** / **帮我出一张印在招牌、包装和衣服上的效果图** / 换成可编辑文字版」
   - **送印与专业软件** → 交付包里的 `03_印刷与专业软件直开/` 可直接发印刷厂、广告店、Illustrator 与 CorelDRAW（Windows 装有 CorelDRAW 时可运行包内 `convert_to_native_cdr.ps1` 一键另存真 `.cdr`）。

### 极简执行速查（A×B 双元素 2×3 六宫格赛马法 · 省 6 倍积分！）
```bash
# 1. 编译 A×B 六宫格融合提示词（也输出字即 Logo 的 V5 黑铅笔提示词）
python3 scripts/prompt_compiler.py \
  --brand "品牌名" --industry "行业" \
  --elem-a "元素A(英文更稳)" --elem-b "元素B(英文更稳)" \
  --out "work/proposals.json"

# 2. 用生图工具生成 1 张 16:9 (2560x1440) 的 2×3 六宫格（纯白底、无文字），保存 work/fusion_2x3.png
#    （若用户上传了 2 张素材图 + 1 张风格参考图，优先原样使用 prompt_three_image_upload_zh！）

# 3. 自动切成 6 张独立单图 + 带 01..06 编号挑图板
python3 scripts/slice_grid.py --input "work/fusion_2x3.png" --out-dir "work/cells" --rows 2 --cols 3

# 4. 选定最巧妙的 1 格（如 cell_02.png）去底去杂矢量化精修（自动提取同色系 .palette.json + 清晰黑白线稿 _mono.svg）
python3 scripts/clean_and_vectorize.py --input "work/cells/cell_02.png" --out-svg "work/mark_clean.svg" --mode color --max-colors 2

# 5. 搭配 27 款免费商用字体 + 多元版式（split_sandwich 半包围 / horizontal_right 左字右图 / horizontal / stacked）一键出 28–31 文件无损包！
python3 scripts/export_bundle.py \
  --brand "品牌名" --en "BRAND EN" --subtitle "一句话灵魂Slogan" \
  --layout "split_sandwich" --font "cute_butter" \
  --mark-svg "work/mark_clean.svg" --out "output/<品牌名>_Logo_Delivery"
```
> 若走 **王牌模式 2（字即 Logo · 纯字体创意）**，则直接使用 `proposals[0..2].integrated_logo_prompt` 生成 `1920x1920`，验字后跑 `export_bundle.py --integrated-png`。
> 若走 **王牌模式 3（照片秒变 Logo / 多图四要素食谱）**，运行：
> ```bash
> python3 scripts/prompt_compiler.py \
>   --brand "品牌名" --industry "行业" --motif "主体关键特征" \
>   --action "动作姿态(可选)" --outfit "服饰/道具(可选)" --anthropomorphic \
>   --out "work/proposals.json"
> ```
> 先按 `photo_to_logo_and_recipe.bad_photo_red_lines` 帮用户把关选图，再使用 `prompt_two_image_style_transfer_zh`（2 图解耦）或 `prompt_multi_element_recipe_zh / _en`（四要素食谱）生图，精修后走 `clean_and_vectorize.py` + `export_bundle.py --mark-svg`。

---

## 前置检查（首次运行一次）

```bash
python3 bootstrap.py
```

缺少依赖（`pillow / numpy / fonttools / vtracer / resvg-py`，约 16MB，零系统 C 库）时执行 `python3 bootstrap.py --install`（离线包加 `--wheelhouse wheels`）。

---

## 通用 4 步大师级工作流

### 第 1 步：语义解构（只问最少 3 个问题）
向用户确认（已有不重复问）：
1. **品牌叫什么**（中文名；英文名 / slogan 可选）
2. **做什么业务 / 给谁看**（任意新奇行业都行）
3. **想传达什么感觉**（可选；没想法则直接给 3 种差异化方向）

在运行编译器前，**先替用户完成 1 句大师级隐喻转译（Metaphor > Literal Cliché）**：
- 例：口腔/光学诊所 → ❌ 蓝十字 / 牙齿 → ✅ `a subtle folded beam of light forming a calm protective crescent`
- 例：建筑事务所 → ❌ 摩天大楼 → ✅ `two razor-clean origami paper planes casting a crisp architectural shadow slit`
- 例：夜间烘焙 → ❌ 麦穗面包 → ✅ `a serene crescent moon seamlessly becoming a warm croissant silhouette`

运行 V8 通用创意总监编译器（**0 Token**，同时输出 5 大模式 Prompt 与 BBKT 7 步速查）：
```bash
python3 scripts/prompt_compiler.py \
  --brand "品牌名" \
  --industry "任意行业描述" \
  --vibe "气质关键词(可选)" \
  --en "ENGLISH NAME(可选)" \
  --subtitle "品类副标(可选)" \
  --motif "英文隐喻核心意象（务必避免俗套物品直译！）" \
  --secondary-cue "可选：负空间/双关读出的第二层含义" \
  --out "work/proposals.json"
```
输出 **A / B / C 三套修辞完全不同的大师级 `integrated_logo_prompt`**（例如：`笔画共构` vs `负空间双关` vs `折面错觉` / `物理叠压贴纸`），并同步保留兜底用的 `ai_prompt_icon_only`。

---

### 第 2 步：三案真发散生图（Round 1，1920×1920）

用内置生图工具（如 WorkBuddy 默认 HY-Image 3.5），分别严格复制 A / B / C 三条 **`integrated_logo_prompt`**（若用户想省积分只想先看 1 张，则优先跑 `Slot A`），保存为：
- `work/concept_A.png`
- `work/concept_B.png`
- `work/concept_C.png`

立刻拼出专业创意提案对比板（含黑白缩略图检验）：
```bash
python3 scripts/compare_concepts.py \
  --brand "品牌名" --subtitle "副标" \
  --item "work/concept_A.png|巧思共构|笔画意象共构|A案" \
  --item "work/concept_B.png|极简符号|负空间/折面|B案" \
  --item "work/concept_C.png|张力破局|图底/叠压/切片|C案" \
  --out "work/proposal_board.png"
```

---

### 第 3 步：★ “平庸刺客”一票否决自审 + 验字硬闸门 + 精修（Round 2）★

**Agent 必须亲自看图**（绝不盲目交差！），对照 `references/design_principles.json` 的 **`critique_rubric`（满分 100）** 对每张候选稿苛刻打分：

**一票否决红线（触碰任一条直接打回重绘！）：**
- ❌ 长成「居中图标 + 普通字体 + 横线◆ + 散排英文」安全四段式模板 → 创意分锁死 10/25！
- ❌ 核心隐喻属于“搜图第一页常见第一联想”（如月亮可颂、折纸三角门、红十字、蓝地球）→ 直扣 8 分！
- ❌ 任意 1 个中文笔画或英文字母错误 → 0 分重绘！

**7 维评分（总分 100）**：
1. 哇塞想象力与意外感（25）：有没有让人愣一秒想说“卧槽这也能这么想？”？
2. 构图破局感（15）：有没有砸碎安全四段式、做出留白/非对称/字标剧场/叠压张力？
3. 定制字标工艺（15）：文字本身是否经历了创意物理动作或手绘灵魂？
4. 中英文准确率（15 · 硬闸门）：每一笔都 100% 正确？
5. 32px 缩小与黑白存活（10）：去色缩成微信头像灵魂创意还在吗？
6. 色彩克制与高级感（10）：60-30-10、无脏色/假 3D 廉价渐变？
7. 极致减法纯净度（10）：删无可删、无多余碎星废框色号？

> 若 Agent 发现 `prompt_compiler.py` 的默认镜头还不够狂野，**允许直接传 `--ban-cliche "..."` 与 3 条自己脑洞出来的 `--shot "<电影镜头级动作>"` 覆盖 A/B/C**！

**决策规则**：
- 存在 **≥ 82 分且字 100% 正确** 的作品 → 把 `proposal_board.png` + 打分点评展示给用户，让用户挑中（或按最高分直出交付包）。
- 若 **全部 < 82 分** 或 **最惊艳那张有 1 个小瑕疵**（如某个字微歪、多了多余装饰、比例稍松）→ **写 1 条精确的 Refine Prompt（保留赢的修辞与构图，只动刀修 1–2 个弱点！）再生成 1 张**；
- 若品牌名过长/生僻字导致连错 2 次 → 优雅降级走 **图字分离兜底线**（`ai_prompt_icon_only` → `clean_and_vectorize.py` → `export_bundle.py --mark-svg`），或纯矢量线（`compose_command`）。

---

### 第 4 步：高精度无损矢量化与 31 文件专业交付

选定胜出稿后一条命令直出全格式（自动识别 **2 色水墨/专色色度分离零杂边** 或 **多色贴纸高分辨率保留白边** + 智能深底反白 + 清晰黑白线稿版 + 真 CMYK 出血裁切 PDF + PDF 兼容 `.ai` + EPS Level 3 + DXF + CDR 指南与脚本 + 一页矢量 VI 规范卡）：

```bash
python3 scripts/export_bundle.py \
  --brand "品牌名" --en "ENGLISH NAME" --subtitle "品类副标" \
  --style "<style_id>" --integrated-png "work/concept_X.png" \
  --out "output/<品牌名>_Logo_Delivery"
```

交付时必须展示：
1. `work/proposal_board.png`（若生成了 3 案）
2. `04_品牌视觉规范与场景预览/Brand_Spec_Sheet.png`
3. `01_高清预览图_PNG/logo_qa_test_sheet.png`
并附上 `.zip` 路径，以及如实说明 `.ai` 为 PDF 兼容真矢量 AI、`.cdr` 提供无损直开 PDF/EPS/SVG + Windows COM 转换脚本。

---

## 内置免费可商用字体库（27 款 SIL OFL 1.1 · 19 组行业搭配）

已全部离线打包在 `fonts/` 目录，覆盖科技/建筑/奢华/美妆/茶饮/餐饮/烧烤/日料/宠物/零食/烘焙/潮玩/极客/文创/医疗等全行业（详表见 `references/fonts.json` 与 `fonts/LICENSES.md`）。当用户想先挑字体时，运行：
```bash
python3 scripts/font_catalog.py --list
python3 scripts/font_catalog.py --specimen "work/font_specimen_sheet.png" --zh "用户的品牌名" --en "BRAND EN"
```
在图字分离 / 纯矢量兜底线中，传 `--font <pairing_id>` 即可一键切换（如 `heavy_impact`、`geometric_avant` 得意黑、`graceful_xiaowei` 小薇体、`cute_butter` 黄油体、`wild_brush` 流江毛草、`literary_xing` 志莽行书、`editorial_playfair`、`tech_mono`、`sweet_bakery` 等）。
