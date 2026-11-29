"""Regenerate the checked-in product mark and Inno illustrations (maintainers: Pillow)."""
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MINT = "#94ddcf"
INK = "#10191f"
PANEL = "#18262d"
LINE = "#34454e"


def mark(size):
    # A viewfinder and iris: leave enough stroke width to read at 16 px.
    im = Image.new("RGBA", (256, 256))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 8, 247, 247), radius=55, fill=MINT)
    for x, y, dx, dy in ((55, 65, 1, 1), (200, 65, -1, 1),
                          (55, 191, 1, -1), (200, 191, -1, -1)):
        d.line([(x, y + dy * 26), (x, y), (x + dx * 29, y)], fill=INK, width=11)
    d.ellipse((79, 94, 176, 162), fill=INK)
    d.ellipse((112, 112, 144, 144), fill=MINT)
    return im.resize((size, size), Image.Resampling.LANCZOS)


def main():
    out = HERE / "art"
    out.mkdir(exist_ok=True)
    logo = mark(256)
    mark(128).save(ROOT / "web/mentor-mark.png")
    logo.save(out / "mentor.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
    for w, h, name in ((328, 628, "wizard"), (128, 128, "wizard-small")):
        im = Image.new("RGB", (w, h), INK)
        d = ImageDraw.Draw(im)
        if name == "wizard":
            for x in range(0, w, 32):
                d.line((x, 0, x, h), fill=PANEL, width=1)
            for y in range(0, h, 32):
                d.line((0, y, w, y), fill=PANEL, width=1)
            for r in (124, 170, 220):
                d.ellipse((w//2-r, h//2-r, w//2+r, h//2+r), outline=LINE, width=2)
        icon = mark(136 if name == "wizard" else 96)
        im.paste(icon, ((w-icon.width)//2, (h-icon.height)//2), icon)
        im.save(out / (name + ".png"))


if __name__ == "__main__":
    main()
