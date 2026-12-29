#!/usr/bin/env python3
"""Offline-friendly environment check & bootstrap installer for universal-logo-studio."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

REQUIRED = ["PIL", "numpy", "fontTools", "vtracer", "resvg_py"]
ROOT = Path(__file__).resolve().parent


def check_packages() -> list[str]:
    missing = []
    for mod in REQUIRED:
        try:
            __import__(mod)
        except Exception:
            missing.append(mod)
    return missing


def print_welcome_guide() -> None:
    specimen = ROOT / "references" / "font_specimen_sheet.png"
    print(
        "\n========================================\n"
        "  Universal Logo Studio V11（AI生图造灵魂 · 无损矢量交付）已就绪！\n"
        "========================================\n"
        "【内置 27 款免费可商用字体（SIL OFL 1.1 · 19 组搭配）】\n"
        "  · 科技/现代/极客：思源黑体(Regular/Bold/Black)、得意黑 + Inter/Montserrat/SpaceGrotesk/Syne/JetBrainsMono\n"
        "  · 高端/奢华/美妆：思源宋体Bold、站酷小薇体 + Cinzel/CormorantGaramond/PlayfairDisplay/DMSerifDisplay\n"
        "  · 可爱/萌系/零售：站酷庆科黄油体、站酷快乐体 + Fredoka/Caveat\n"
        "  · 国风/餐饮/烘焙：马善政楷书、志莽行书、流江毛草 + BebasNeue/Oswald/AbrilFatface/Pacifico\n"
        f"  · 字体图鉴：{specimen}\n"
        "  · 专属试字：python3 scripts/font_catalog.py --specimen work/my_fonts.png --zh \"你的品牌名\"\n\n"
        "【快速开始：对 Agent 说这 3 件事即可】\n"
        "  1. 品牌名（中文/英文/副标）  2. 行业或产品  3. 想要的感觉（可不填）\n"
        "  示例：\"帮我的深夜烘焙品牌『夜月』设计 Logo，英文 LUNAR BAKE，先出 3 个不同创意方向给我挑\"\n\n"
        "【后续怎么修改完善？直接说人话】\n"
        "  · 换创意/精修：\"再给3个新方向\" / \"第2张太复杂，保留构图做减法\" / \"第2个字写错了重画\"\n"
        "  · 换字体/配色：\"换成得意黑/小薇体/黄油体/流江毛草\" / \"换成墨绿配香槟金\"\n"
        "  · 换版式/导出：\"出横版门头 / 圆形头像 / 加单字印章 / 可编辑文字版 / 打包给印刷厂\"\n"
        "========================================\n"
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="Check/install offline dependencies for universal-logo-studio.")
    ap.add_argument("--install", action="store_true", help="自动安装缺失依赖到本机 .venv 或当前 Python")
    ap.add_argument("--wheelhouse", default="", help="离线 wheels 目录（完全断网安装）")
    args = ap.parse_args()

    missing = check_packages()
    fonts_count = len(list((ROOT / "fonts").glob("*.[to]tf")))
    rsvg = shutil.which("rsvg-convert")
    print(f"Python: {sys.executable} ({sys.version.split()[0]})")
    print(f"Bundled OFL fonts: {fonts_count}")
    print(f"Optional rsvg-convert: {rsvg or 'not installed (resvg-py will be used)'}")
    print(f"Missing Python packages: {missing or 'NONE - Ready!'}")

    if missing and args.install:
        req = ROOT / "requirements.txt"
        cmd = [sys.executable, "-m", "pip", "install", "-r", str(req)]
        if args.wheelhouse:
            cmd += ["--no-index", "--find-links", args.wheelhouse]
        print("Running:", " ".join(cmd))
        subprocess.run(cmd, check=True)
        missing2 = check_packages()
        print("Post-install missing:", missing2 or "NONE - Ready!")
        if not missing2:
            print_welcome_guide()
        sys.exit(0 if not missing2 else 1)

    if missing:
        print("\n提示：运行 `python3 bootstrap.py --install` 自动安装（约 16MB，零系统库依赖）。")
        print("离线机器可使用：`python3 bootstrap.py --install --wheelhouse ./wheels`")
        sys.exit(1)

    print_welcome_guide()


if __name__ == "__main__":
    main()
