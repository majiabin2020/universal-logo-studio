# Universal Logo Studio V12（强制 AI 生图 · 零手写丑 SVG · 无损印刷交付）

一个面向普通小白和通用 Agent（WorkBuddy、Claude Code、Codex、Antigravity 等）的**离线优先、全场景、无损矢量 Logo 设计 Skill**。

## 解决什么核心痛点？（V8 五模式 × BBKT 7 步控场流）

1. **普通 Agent + 弱生图模型（如 HY-Image 3.5）也能做出“哇哈级”创意**：
   - **模式 1 · `A × B` 双元素共形融合（`2×3` 六宫格赛马法）**：找两个谐音/拆字/轮廓同构的元素（支持上传 3 图或纯文生图），只花 **1 张 16:9 图** 一次发散 6 种融合技法，`slice_grid.py` 自动切格编号挑最优解。
   - **模式 2 · 字即 Logo（纯字体创意剧场 + 黑铅笔跃迁）**：拒绝“居中图标 + 横线◆ + 普通字”安全四段式，让品牌名本身经历物理事件、共形变形、光影缺口或双稳态翻转。
   - **模式 3 · 照片秒变 Logo & 多图四要素食谱组装**：先过 **选图 4 条红线**（避开遮挡/杂乱多主体/复杂花纹/他人版权 IP），再把 **主体特征** 与 **风格规则** 彻底解耦，并支持 `--action` / `--outfit` / `--anthropomorphic`（放松拟人化去 AI 假笑）四要素精准组装。
   - **模式 4 · 字母 `Lettermark 2×2` 黑白几何**：针对国际感/科技/现代品牌，先用纯黑白排除色彩干扰，1 张 `16:9` 图出 4 款极简矢量友好字母符号（`--letter "M"` / `"SB"`）。
   - **核心铁律（AI 生图优先）**：默认**必须调用宿主 AI 生图模型**（如 HY-Image 3.5 / ImageGen / Nano Banana）产出有灵气、不生硬的创意主稿与定制字标；Python 脚本只做切格、去底精追矢量化、配色预览、手绘化与无损印刷交付（**绝不**偷懒手写死板几何 SVG 凑数！）。
   - **备用模式 5（仅限无生图工具 / 用户明确要求 0 积分时启用）**：16 枚参数化几何标 + 27 款免费商用字体直出可编辑 `<text>` 与转曲矢量。
2. **BBKT 7 步“严苛甲方”分阶段审批（省积分、稳审美）**：
   - **零问卷轻品牌补全**：小白只需说「品牌名 + 做什么」，Agent 自动补全 4 行大白话方向卡（含 2 个“不要什么”反向避坑词），每个方案附 30–60 字可复制的**人话版标志释义**（支持 `--rationale` 写入交付说明），定稿后还能一键生成 1 张 **`2×3` 真实场景样机拼图**！
   - **生图前先出 4 方向文字表确认**（0 积分）→ **橙标 `2×2` 提案板**（`compare_concepts.py --grid2x2`，支持单格定标重绘）→ **7 维拆解单独定制字标** → **0 积分实图 `1×3` 配色预览板**（`palette_preview.py`，支持浅底/深底/自定义色板）→ **一键『抖/歪/断』有机手绘化**（`handdrawn_roughen.py`：`gentle` 微抖治愈 / `marker` 粗马克笔 / `woodcut` 复古版画斑驳）→ **Illustrator 分层可编辑 SVG/`.ai`**（`Background / Icon / Wordmark_CN / Wordmark_EN / Subtitle` + 独立图形/独立字标 SVG）。
2. **零版权隐患**：内置 **27 款 SIL Open Font License 1.1 免费可商用开源字体**（11 款全字库中文 + 16 款英文，组成 **19 组行业搭配**），含思源黑 Regular/Bold/Black、思源宋体、得意黑、站酷庆科黄油体、站酷小薇体、站酷快乐体、马善政楷书、志莽行书、流江毛草，以及 Inter、Montserrat、Space Grotesk、Syne、Archivo Black、Bebas Neue、Oswald、Cinzel、Cormorant Garamond、Playfair Display、DM Serif Display、Abril Fatface、Fredoka、Pacifico、Caveat、JetBrains Mono。全部文字由 `fontTools` 转换为真实无损 Bezier `<path>` 轮廓。可用 `python3 scripts/font_catalog.py --specimen fonts_preview.png` 一键生成可视化字体图鉴。
3. **纯 Python 真无损导出（无需安装 Inkscape / Ghostscript / Cairo）**：
   - **PNG**：2048px 浅底 / 透明底 / 深底反白 / 横版 2400px / 圆形头像 / 单色黑 / 质检表
   - **SVG**：可编辑文字版 + 全转曲路径版
   - **PDF**：原生 DeviceCMYK 印刷版（含 3mm 出血与裁切线）+ 数字 RGB 版
   - **AI**：PDF 兼容真矢量 `.ai`（Adobe Illustrator 直开可编辑矢量路径）
   - **EPS**：EPS Level 3（CorelDRAW / 印前 / 刻绘通用）
   - **DXF**：R12 毫米单位轮廓（门店发光字 / 激光切割 / CNC）
   - **CDR**：诚实提供 CorelDRAW X7+ 原生无损直开的转曲 PDF/EPS/SVG 方案 + Windows 本机装有 CorelDRAW 时可一键另存真 `.cdr` 的 PowerShell COM 脚本
   - **VI 规范卡**：`Brand_Spec_Sheet.svg / .pdf / .png / .html`（含色值 HEX/RGB/CMYK、名片/门头/头像预览）

## 离线安装与运行

将本目录解压到 Agent 的 skills 目录（例如 `~/.workbuddy/skills/universal-logo-studio/`），然后运行：

```bash
python3 bootstrap.py
```

### 完全离线部署给小白（可选预打包 wheels）
如果你希望在**完全断网**的电脑上双击安装，可在联网机执行：
```bash
mkdir -p wheels
pip download -r requirements.txt -d wheels
```
然后把 `wheels/` 一起打包进 zip。小白电脑只需执行：
```bash
python3 bootstrap.py --wheelhouse wheels
```

## 新手 1 分钟快速上手（装完先看这里）

### 1. 我有哪些免费可商用字体？
解压即带 **27 款 SIL OFL 1.1 免费可商用字体（19 组搭配）**，直接打开 [references/font_specimen_sheet.png](references/font_specimen_sheet.png) 看图挑号，或让 Agent 用你自己的品牌名实时渲染对比图：
```bash
python3 scripts/font_catalog.py --specimen work/my_fonts.png --zh "你的品牌名" --en "BRAND NAME"
```
- **科技 / 企业 / 极客**：思源黑体（Regular/Bold/Black）、**得意黑** + Inter / Montserrat / Space Grotesk / Syne / JetBrains Mono
- **奢华 / 建筑 / 美妆 / 花艺**：思源宋体 Bold、**站酷小薇体** + Cinzel / Cormorant Garamond / Playfair Display / DM Serif Display
- **可爱 / 萌系 / 宠物 / 新消费**：**站酷庆科黄油体**、站酷快乐体 + Fredoka / Caveat
- **国风 / 茶饮 / 烧烤 / 烘焙**：**马善政楷书、志莽行书、流江毛草** + Bebas Neue / Oswald / Abril Fatface / Pacifico

### 2. 怎么快速开始设计？
装好后直接跟 Agent（如 WorkBuddy）说 **3 句话**就行：
1. **品牌叫什么**（中文名；英文名 / 副标 / 创立年份可选）
2. **做什么业务 / 给谁看**
3. **想要什么感觉**（没想法可以不填，Agent 会自动给你 3 个完全不同的创意方向！）

可以直接抄这几句开场：
- `帮我的宠物零食品牌「喵呜一口」设计 Logo，英文 MEOW BITE，可爱吸睛一点，先出 3 个方向给我挑`
- `给我的建筑工作室「折光」做极简高端 Logo，要国际感、有巧思，不要俗套楼房`
- `帮我的咖啡馆「山谷烘焙」先出 19 组免费商用字体试字图鉴，再设计 Logo`

### 3. 后续怎么优化、修改、完善 Logo？
不用懂任何设计术语，直接说人话：

| 你想怎么改 | 直接对 Agent 说 |
| --- | --- |
| 觉得不够惊艳 / 想换创意 | “再给我 3 个完全不同的创意方向” |
| 喜欢方向但想更精致 | “第 2 张思路很好，去掉多余装饰再极简一点” |
| 某个字写错了 | “第 2 个字笔画不对，保留整体构图重新画” |
| 换字体 | “换成站酷小薇体 / 黄油体 / 得意黑 / 流江毛草”，或“出 19 组字体对比图” |
| 换颜色 | “换成墨绿配香槟金” / “主色再暖一点” / “帮我检查深底反白好不好看” |
| 换版式 / 用途 | “出横版做门头 / 圆形做头像 / 纯图形做 App 图标 / 加单字小印章” |
| 以后可能要改品牌名 | “同时给我一版可编辑文字的 SVG” |
| 送印刷厂 / 广告店 / 刻字 | 直接发交付包里的 `03_印刷与专业软件直开/`（含 CMYK 出血 PDF / AI / EPS / DXF / CDR 脚本） |

---

## 快速命令行体验

```bash
# 1. 根据极简需求生成 3 套差异化方案 + HY-Image 3.5 防泄漏短 Prompt
python3 scripts/prompt_compiler.py --brand "山外" --industry "乌龙茶" --en "SHAN WAI" --subtitle "高山乌龙茶"

# 2. 一键输出完整无损交付包 + zip（纯矢量高端线，0 生图积分）
python3 scripts/export_bundle.py \
  --brand "山外" --en "SHAN WAI" --subtitle "高山乌龙茶" \
  --style neo_chinese_minimal --palette ink_vermilion \
  --layout stacked --mark zen_mountain_seal --out output/山外_Logo_Delivery

# 3. 如果用了 HY-Image 3.5 生了图标，先提纯矢量化，再加 --mark-svg 合成！
python3 scripts/clean_and_vectorize.py --input ai_icon.png --out-svg work/icon.svg --mode mono --primary "#0F3D33"
python3 scripts/export_bundle.py --brand "青屿" --en "QING YU" --mark-svg work/icon.svg --out output/青屿_Logo_Delivery
```

## 开源协议与致谢

- 本项目的代码、脚本、提示词模板与文档采用 **[MIT License](LICENSE)** 开源，版权归 **majiabin2020** 所有。
- `fonts/` 目录下内置的 27 款开源字体遵循各自的 **SIL Open Font License 1.1 (OFL-1.1)** 协议（支持免费商用），详表见 [`fonts/LICENSES.md`](fonts/LICENSES.md)。
- 提示词与设计工作流借鉴了开源字体生态与公开分享的品牌设计方法论（已按普通用户零门槛使用重新整理与工程化实现）。
