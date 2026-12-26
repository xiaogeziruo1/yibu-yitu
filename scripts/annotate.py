# -*- coding: utf-8 -*-
"""Annotate a screenshot for step-by-step GUI tutoring.

Usage:
    python annotate.py <config.json>
    python annotate.py --input a.png --output step01.png --box 100,50,80,40:1 \
        --tag "第 1 步" --banner "点击右上角按钮"

Config JSON schema (see references/config-format.md):
{
  "input": "absolute path to source screenshot",
  "output": "absolute path to annotated screenshot",
  "boxes": [{"x": 100, "y": 50, "w": 80, "h": 40, "num": "1"}],
  "arrows": [{"from": [x, y], "to": [x, y]}],
  "tag": "第 1 步",
  "banner": "点击这里…",
  "banner_rect": [x1, y1, x2, y2],   # optional, use when target sits near bottom
  "banner_h": 84                      # optional, default 84
}
"""
import argparse
import json
import math
import os
import sys

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Pillow is required: pip install Pillow")

RED = (225, 29, 72, 255)
RED_SOFT = (225, 29, 72, 38)
NAVY = (15, 23, 42, 242)
WHITE = (255, 255, 255, 255)

WIN_FONTS = os.path.join(os.environ.get("WINDIR", "Windows"), "Fonts")

FONT_CANDIDATES_BOLD = [
    os.path.join(WIN_FONTS, "msyhbd.ttc"),
    os.path.join(WIN_FONTS, "simhei.ttf"),
    "/System/Library/Fonts/PingFang.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
FONT_CANDIDATES_REG = [
    os.path.join(WIN_FONTS, "msyh.ttc"),
    os.path.join(WIN_FONTS, "simhei.ttf"),
    "/System/Library/Fonts/PingFang.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def load_font(bold, size):
    for path in (FONT_CANDIDATES_BOLD if bold else FONT_CANDIDATES_REG):
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def fit_font(draw, text, max_width, start_size, min_size=14, bold=True):
    size = start_size
    while size > min_size:
        font = load_font(bold, size)
        if draw.textbbox((0, 0), text, font=font)[2] <= max_width:
            return font
        size -= 1
    return load_font(bold, min_size)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config", nargs="?", help="Path to JSON config file")
    ap.add_argument("--input", help="Source screenshot path")
    ap.add_argument("--output", help="Output annotated screenshot path")
    ap.add_argument("--box", action="append", default=[],
                    help="Repeatable: x,y,w,h or x,y,w,h:num")
    ap.add_argument("--arrow", action="append", default=[],
                    help="Repeatable: x1,y1,x2,y2")
    ap.add_argument("--tag", default=None, help="Banner tag, e.g. 第 1 步")
    ap.add_argument("--banner", help="Banner instruction text")
    ap.add_argument("--banner-rect", help="x1,y1,x2,y2 for custom banner placement")
    args = ap.parse_args()

    cfg = {}
    if args.config:
        with open(args.config, "r", encoding="utf-8") as f:
            cfg = json.load(f)

    src = args.input or cfg.get("input")
    dst = args.output or cfg.get("output")
    if not src or not dst:
        sys.exit("Missing --input / --output (or config fields input/output)")

    boxes = list(cfg.get("boxes", []))
    for raw in args.box:
        parts = raw.split(":")
        nums = [int(v) for v in parts[0].split(",")]
        if len(nums) != 4:
            sys.exit("Invalid --box: " + raw)
        box = {"x": nums[0], "y": nums[1], "w": nums[2], "h": nums[3]}
        if len(parts) > 1:
            box["num"] = parts[1]
        boxes.append(box)

    arrows = list(cfg.get("arrows", []))
    for raw in args.arrow:
        nums = [int(v) for v in raw.split(",")]
        if len(nums) != 4:
            sys.exit("Invalid --arrow: " + raw)
        arrows.append({"from": [nums[0], nums[1]], "to": [nums[2], nums[3]]})

    tag = args.tag or cfg.get("tag", "下一步")
    banner = args.banner or cfg.get("banner")
    if args.banner_rect:
        banner_rect = [int(v) for v in args.banner_rect.split(",")]
    else:
        banner_rect = cfg.get("banner_rect")

    im = Image.open(src).convert("RGBA")
    W, H = im.size
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    for b in boxes:
        x, y, w, h = b["x"], b["y"], b["w"], b["h"]
        color = RED
        d.rounded_rectangle([x, y, x + w, y + h], radius=10,
                            fill=RED_SOFT, outline=color, width=5)
        if b.get("num"):
            cx, cy = x + w, y
            r = 18
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
            fn = load_font(True, 20)
            txt = str(b["num"])
            bb = d.textbbox((0, 0), txt, font=fn)
            d.text((cx - (bb[2] - bb[0]) / 2, cy - (bb[3] - bb[1]) / 2 - 2),
                   txt, font=fn, fill=WHITE)

    for a in arrows:
        x1, y1 = a["from"]
        x2, y2 = a["to"]
        d.line([x1, y1, x2, y2], fill=RED, width=5)
        ang = math.atan2(y2 - y1, x2 - x1)
        L = 16
        p1 = (x2 - L * math.cos(ang - 0.5), y2 - L * math.sin(ang - 0.5))
        p2 = (x2 - L * math.cos(ang + 0.5), y2 - L * math.sin(ang + 0.5))
        d.polygon([(x2, y2), p1, p2], fill=RED)

    if banner:
        margin = 20
        bh = cfg.get("banner_h", 84)
        if banner_rect:
            x1, y1, x2, y2 = banner_rect
        else:
            x1, y1, x2, y2 = margin, H - bh - margin, W - margin, H - margin
        d.rounded_rectangle([x1, y1, x2, y2], radius=14, fill=NAVY)
        ftag = load_font(True, 26)
        tw = d.textbbox((0, 0), tag, font=ftag)[2]
        tx1, ty1, tx2, ty2 = x1 + 16, y1 + 16, x1 + 16 + tw + 28, y2 - 16
        d.rounded_rectangle([tx1, ty1, tx2, ty2], radius=8, fill=RED)
        d.text((tx1 + 14, (y1 + y2 - 30) / 2 - 2), tag, font=ftag, fill=WHITE)
        text_x = tx2 + 20
        max_w = x2 - 16 - text_x
        ftext = fit_font(d, banner, max_w, 25)
        d.text((text_x, (y1 + y2 - 30) / 2 - 2), banner, font=ftext, fill=WHITE)

    out = Image.alpha_composite(im, overlay).convert("RGB")
    out.save(dst)
    print(json.dumps({"output": dst, "size": list(out.size),
                      "boxes": len(boxes), "arrows": len(arrows)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
