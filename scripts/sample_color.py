#!/usr/bin/env python3
"""
对参考图关键区域聚类取典型色，输出 HEX（暗部 / 中位 / 亮部 / 高饱和）。

用法:
    python sample_color.py <图片路径>

区域坐标在下方 REGIONS 中按 0-1000 归一化修改：(中心X, 中心Y, 宽, 高)。
仅依赖 Pillow，不需要 numpy。
"""

import sys
import colorsys
from pathlib import Path

from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# 采样区域：键名即输出标签；坐标为归一化 0-1000。按参考图实际内容增删。
REGIONS = {
    "背景主底": (120, 300, 150, 150),
    "背景墙面": (600, 430, 180, 120),
    "标题深色字": (185, 150, 150, 150),
    "标题浅色字": (720, 140, 260, 140),
    "副标题字": (670, 372, 300, 80),
    "光效外层": (880, 500, 180, 150),
    "光效中层": (280, 300, 160, 130),
    "光效焰心": (470, 235, 150, 110),
    "主角服装": (400, 830, 170, 240),
    "对手服装": (880, 640, 190, 130),
    "道具/材质": (180, 730, 230, 120),
    "地面": (480, 930, 250, 50),
}


def hexc(rgb):
    return "#%02X%02X%02X" % rgb


def sample_region(px, W, H, box):
    cx, cy, w, h = box
    x0 = max(0, int((cx - w / 2) / 1000 * W))
    x1 = min(W, int((cx + w / 2) / 1000 * W))
    y0 = max(0, int((cy - h / 2) / 1000 * H))
    y1 = min(H, int((cy + h / 2) / 1000 * H))

    pix = []
    for y in range(y0, y1, 2):
        for x in range(x0, x1, 2):
            r, g, b = px[x, y]
            _, ss, vv = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            pix.append((r, g, b, ss, vv))
    if not pix:
        return None

    pix.sort(key=lambda t: (t[0] + t[1] + t[2]) / 3)
    dark = pix[len(pix) // 10]
    med = pix[len(pix) // 2]
    bright = pix[len(pix) * 9 // 10]
    sat = [t for t in pix if t[3] > 0.25]
    sat.sort(key=lambda t: t[4])
    satmed = sat[len(sat) // 2] if sat else med
    return {
        "dark": hexc(dark[:3]),
        "med": hexc(med[:3]),
        "bright": hexc(bright[:3]),
        "sat": hexc(satmed[:3]),
    }


def main():
    if len(sys.argv) < 2:
        print("用法: python sample_color.py <图片路径>")
        sys.exit(1)

    img_path = Path(sys.argv[1])
    im = Image.open(img_path).convert("RGB")
    W, H = im.size
    px = im.load()
    print("画布 %dx%d" % (W, H))

    for name, box in REGIONS.items():
        res = sample_region(px, W, H, box)
        if res is None:
            print("%s: 区域为空，检查坐标是否越界" % name)
            continue
        print("%s: 暗=%s 中=%s 亮=%s 饱和=%s" % (
            name, res["dark"], res["med"], res["bright"], res["sat"]))


if __name__ == "__main__":
    main()
