"""Generates the PocketBook app icons from docs/brand/tutti-icon-512.png.

    python tools/gen_pb_icons.py

Writes docs/brand/pocketbook/tutti.bmp (normal: glyph in a rounded frame) and
tutti_f.bmp (focused: inverted), 122 x 122 px like the firmware's own icons,
8-bit uncompressed BMP in the 16 grey levels of the e-ink panel.
"""
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "brand" / "tutti-icon-512.png"
OUT = ROOT / "docs" / "brand" / "pocketbook"
SIZE = 122


def glyph_mask() -> Image.Image:
    src = Image.open(SRC).convert("RGBA")
    bright = src.convert("L").point(lambda v: 255 if v > 140 else 0)  # white "i" and mustard note
    return ImageChops.multiply(bright, src.getchannel("A"))


def render(glyph: Image.Image, focused: bool) -> Image.Image:
    big = Image.new("L", glyph.size, 255)
    d = ImageDraw.Draw(big)
    if focused:
        d.rounded_rectangle([8, 8, 503, 503], radius=96, fill=0)
        big.paste(255, (0, 0), glyph)
    else:
        d.rounded_rectangle([14, 14, 497, 497], radius=92, outline=0, width=22)
        big.paste(0, (0, 0), glyph)
    small = big.resize((SIZE, SIZE), Image.LANCZOS).point(lambda v: (v >> 4) * 17)
    return small.convert("P", palette=Image.ADAPTIVE, colors=16)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    glyph = glyph_mask()
    render(glyph, False).save(OUT / "tutti.bmp")
    render(glyph, True).save(OUT / "tutti_f.bmp")
    print(f"{OUT.relative_to(ROOT)}: tutti.bmp, tutti_f.bmp ({SIZE} px)")


if __name__ == "__main__":
    main()
