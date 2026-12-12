#!/usr/bin/env python3
"""
测量封面标题行带、字高、行距、左右边距与上下分区比例。

用法:
    python measure_layout.py <图片路径>

文字掩膜默认识别亮白字 + 高饱和红字；若参考图标题主色不是红，
调整下方 is_text 中的颜色阈值。仅依赖 Pillow，不需要 numpy。
"""

import sys
from pathlib import Path

from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def is_text(r, g, b):
    """亮白字 或 高饱和红字。按标题主色修改阈值。"""
    white = r > 170 and g > 170 and b > 160
    red = r > 150 and g < 105 and b < 95
    return white or red


def white_word(r, g, b):
    """白字：三通道接近且亮，用于排除橙黄火焰干扰。"""
    return r > 165 and g > 160 and b > 150 and max(r, g, b) - min(r, g, b) < 28


def row_bands(px, W, H, y_start=0, y_end=None, fn=is_text, row_ratio=0.04):
    y_end = y_end or H
    rows = []
    for y in range(y_start, y_end):
        c = sum(1 for x in range(W) if fn(*px[x, y]))
        rows.append(c)

    bands, in_band, start = [], False, 0
    for i, v in enumerate(rows):
        y = y_start + i
        if v > W * row_ratio and not in_band:
            start, in_band = y, True
        elif v <= W * row_ratio and in_band:
            bands.append((start, y))
            in_band = False
    if in_band:
        bands.append((start, y_end))
    return bands


def col_bounds(px, y0, y1, W, fn, col_ratio=0.08):
    hit = [0] * W
    for y in range(y0, y1):
        for x in range(W):
            if fn(*px[x, y]):
                hit[x] += 1
    xs = [x for x, v in enumerate(hit) if v > (y1 - y0) * col_ratio]
    return (min(xs), max(xs)) if xs else None


def main():
    if len(sys.argv) < 2:
        print("用法: python measure_layout.py <图片路径>")
        sys.exit(1)

    im = Image.open(Path(sys.argv[1])).convert("RGB")
    W, H = im.size
    px = im.load()
    print("画布 %dx%d" % (W, H))

    top = int(H * 0.35)
    main_bands = row_bands(px, W, H, 0, top, fn=is_text)
    if not main_bands:
        print("未检测到主标题行带，检查 is_text 阈值。")
        sys.exit(0)

    main_band = main_bands[0]
    main_h = main_band[1] - main_band[0]
    print("主标题行带 y0=%d y1=%d 高=%dpx，占画面高 %.1f%%" % (
        main_band[0], main_band[1], main_h, main_h / H * 100))
    main_bounds = col_bounds(px, *main_band, W, is_text)
    if main_bounds:
        l, r = main_bounds
        print("主标题左右 x=(%d,%d)，左边距 %dpx(%.1f%%)，右边距 %dpx(%.1f%%)" % (
            l, r, l, l / W * 100, W - r, (W - r) / W * 100))

    # 副标题在主标题下方，用白字掩膜重新分段，排除橙黄火焰干扰
    sub_bands = row_bands(px, W, H, main_band[1], top, fn=white_word, row_ratio=0.05)
    if sub_bands:
        sub_band = sub_bands[0]
        sub_h = sub_band[1] - sub_band[0]
        gap = sub_band[0] - main_band[1]
        sub_bounds = col_bounds(px, sub_band[0], sub_band[1], W, white_word)
        print("副标题行带 y0=%d y1=%d 高=%dpx，为主标题 %.1f%%" % (
            sub_band[0], sub_band[1], sub_h, sub_h / main_h * 100))
        print("主副题间距 %dpx，为主标题字高 %.1f%%" % (gap, gap / main_h * 100))
        if sub_bounds:
            l, r = sub_bounds
            print("副标题左右 x=(%d,%d)，左距 %.1f%%，右距 %.1f%%" % (
                l, r, l / W * 100, (W - r) / W * 100))
        title_bottom = sub_band[1]
        print("标题区底边 y=%d，标题区占高 %.1f%%，叙事区 %.1f%%" % (
            title_bottom, title_bottom / H * 100, (H - title_bottom) / H * 100))
    else:
        print("未检测到副标题行带（可能无副标题或阈值需调整）。")


if __name__ == "__main__":
    main()
