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


def chip(x, y, label, color, size=17, pad=16, h=36):
    w = text_w(label, size) + 2 * pad
    rect(x, y, w, h, rx=h // 2, fill=PANEL, stroke=BORDER)
    baseline = y + h / 2 + size * 0.36
    text(x + pad, baseline, label, size, color)
    return w


# ---------------------------------------------------------------- layout
TITLE = "gguf-verify"
title_size = 56
text(80, 128, TITLE, title_size, FG, bold=True)
cursor_x = 80 + text_w(TITLE, title_size) + 14
rect(cursor_x, 90, 14, 46, fill=GREEN)  # terminal cursor

text(80, 170, "catch silent corruption before it catches you.", 25, DIM)

CMD = "gguf-verify verify --file model.gguf --manifest model.gguf.pin.json"

# card A: the healthy case
rect(80, 214, 1120, 130, rx=14, fill=PANEL, stroke=BORDER)
text(112, 252, "$", 19, GREEN)
text(112 + text_w("$ ", 19), 252, CMD, 19, DIM)
text(112, 292, "[ ok ] sha256 matches record: 4090835042df8452...", 21, GREEN)
text(112, 322, "exit 0 - verified", 17, FAINT)

# card B: the same command after one byte flips on disk
rect(80, 364, 1120, 170, rx=14, fill=PANEL, stroke=BORDER)
text(112, 402, "$", 19, GREEN)
text(112 + text_w("$ ", 19), 402, CMD, 19, DIM)
text(112, 442, "[FAIL] sha256 mismatch: record says 4090835042df..., file is 7f7687c0...",
     21, RED)
text(112, 472, "one flipped byte at offset 70000000 - silent corruption, caught", 17, FAINT)
text(112, 500, "exit 1 - verification failed", 17, FAINT)

# chips
cx = 80
cx += chip(cx, 556, "Ed25519 - RFC 8032", BLUE) + 16
cx += chip(cx, 556, "pin / TOFU", GREEN) + 16
cx += chip(cx, 556, "5/5 official test vectors", FG) + 16
chip(cx, 556, "zero third-party deps", AMBER)

text(80, 610, "pure Python - stdlib SHA-256/512 - streaming 1 MiB chunks - GGUF magic checked",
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
