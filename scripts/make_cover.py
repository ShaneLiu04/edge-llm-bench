# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""Generate assets/cover.png + assets/cover.svg (1280x640 social preview).

Dev-only tool (Pillow is a dev dependency; the runtime package stays
zero-dependency). The generated artifacts are committed, so nobody else
needs to run this. One draw list, two backends — the PNG is the artifact
you upload as the GitHub social preview; the SVG is the crisp README copy.
"""
import os

W, H = 1280, 640
BG = "#0d1117"
PANEL = "#161b22"
BORDER = "#30363d"
RULE = "#21262d"
FG = "#e6edf3"
DIM = "#8b949e"
FAINT = "#6e7681"
GREEN = "#3fb950"
RED = "#f85149"
AMBER = "#d29922"
BLUE = "#58a6ff"

CHAR_W = 0.55  # Consolas advance width, in em


def text_w(s, size):
    return CHAR_W * size * len(s)


ops = []


def rect(x, y, w, h, rx=0, fill=None, stroke=None):
    ops.append(("rect", x, y, w, h, rx, fill, stroke))


def text(x, y, s, size, fill, bold=False):
    ops.append(("text", x, y, s, size, fill, bold))


def line(x1, y1, x2, y2, color, width=1):
    ops.append(("line", x1, y1, x2, y2, color, width))


def chip(x, y, label, color, size=17, pad=16, h=36):
    w = text_w(label, size) + 2 * pad
    rect(x, y, w, h, rx=h // 2, fill=PANEL, stroke=BORDER)
    baseline = y + h / 2 + size * 0.36
    text(x + pad, baseline, label, size, color)
    return w


# ---------------------------------------------------------------- layout
TITLE = "edge-llm-bench"
title_size = 56
text(80, 128, TITLE, title_size, FG, bold=True)
cursor_x = 80 + text_w(TITLE, title_size) + 14
rect(cursor_x, 90, 14, 46, fill=GREEN)  # terminal cursor

text(80, 170, "every number carries its provenance.", 25, DIM)

# report card
card_x, card_y, card_w, card_h = 80, 214, 1120, 270
rect(card_x, card_y, card_w, card_h, rx=14, fill=PANEL, stroke=BORDER)

text(112, 252, "results/run-01/REPORT.md", 18, FAINT)
right = "protocol v2 · n=100 · 0 failures"
text(1168 - text_w(right, 18), 252, right, 18, FAINT)

text(112, 292, "model", 19, DIM)
text(560, 292, "wall P50 / P95 / P99", 19, DIM)
text(1000, 292, "peak RSS", 19, DIM)
line(112, 308, 1168, 308, RULE)

text(112, 348, "qwen2.5-0.5b-instruct q4_k_m", 23, FG)
text(560, 348, "793 / 868 / 887 ms", 23, FG)
text(1000, 348, "864 MiB", 23, FG)

text(112, 392, "qwen2.5-0.5b-instruct q8_0", 23, FG)
text(560, 392, "849 / 968 / 1101 ms", 23, FG)
text(1000, 392, "961 MiB", 23, RED)

text(112, 436, "» all latency deltas WITHIN NOISE - P50 +5.8% vs 6.0% floor", 19, AMBER)
text(112, 466, "» peak RSS +11.2% (floor 0.1%) - the only delta that replicates", 19, RED)

# chips
cx = 80
cx += chip(cx, 556, "wall-clock only", BLUE) + 16
cx += chip(cx, 556, "P50 / P95 / P99", GREEN) + 16
cx += chip(cx, 556, "every request -> samples.jsonl", FG) + 16
chip(cx, 556, "--compare: noise-floor verdicts", AMBER)

text(80, 610, "engine sha256 db69952fae5b · Xeon Gold 6234 · llama.cpp b80ec40 · three full runs",
     16, FAINT)
mit = "MIT"
text(1200 - text_w(mit, 16), 610, mit, 16, FAINT)


# ---------------------------------------------------------------- renderers
def render_png(path):
    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    def font(size, bold):
        name = "consolab.ttf" if bold else "consola.ttf"
        try:
            return ImageFont.truetype(os.path.join("C:/Windows/Fonts", name), size)
        except OSError:
            return ImageFont.load_default()

    for op in ops:
        if op[0] == "rect":
            _, x, y, w, h, rx, fill, stroke = op
            d.rounded_rectangle([x, y, x + w, y + h], radius=rx,
                                fill=fill, outline=stroke, width=1)
        elif op[0] == "text":
            _, x, y, s, size, fill, bold = op
            d.text((x, y), s, font=font(size, bold), fill=fill, anchor="ls")
        elif op[0] == "line":
            _, x1, y1, x2, y2, color, lw = op
            d.line([x1, y1, x2, y2], fill=color, width=lw)
    img.save(path, optimize=True)


def render_svg(path):
    def esc(s):
        return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    out = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" '
        f'font-family="Consolas, \'Cascadia Mono\', Menlo, monospace">',
        f'<rect width="{W}" height="{H}" fill="{BG}"/>',
    ]
    for op in ops:
        if op[0] == "rect":
            _, x, y, w, h, rx, fill, stroke = op
            attrs = f'x="{x}" y="{y}" width="{w}" height="{h}"'
            if rx:
                attrs += f' rx="{rx}"'
            if fill:
                attrs += f' fill="{fill}"'
            if stroke:
                attrs += f' stroke="{stroke}" stroke-width="1"'
            out.append(f'<rect {attrs}/>')
        elif op[0] == "text":
            _, x, y, s, size, fill, bold = op
            weight = ' font-weight="bold"' if bold else ""
            length = f' textLength="{text_w(s, size):.1f}"' if len(s) > 1 else ""
            out.append(
                f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}"'
                f'{weight} xml:space="preserve"{length}>{esc(s)}</text>'
            )
        elif op[0] == "line":
            _, x1, y1, x2, y2, color, lw = op
            out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
                       f'stroke="{color}" stroke-width="{lw}"/>')
    out.append("</svg>")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")


if __name__ == "__main__":
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    assets = os.path.join(here, "assets")
    os.makedirs(assets, exist_ok=True)
    render_png(os.path.join(assets, "cover.png"))
    render_svg(os.path.join(assets, "cover.svg"))
    print("written: assets/cover.png + assets/cover.svg")
