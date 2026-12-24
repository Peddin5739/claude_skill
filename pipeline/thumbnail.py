#!/usr/bin/env python3
"""Free thumbnail from a finished scene picture with correctly shaped Indic text.

  thumbnail.py STORY --scene s01 --top "బంగారు మామిడి" --bottom "ఎవరు?" [--middle "..."] [--lang te]
"""
import argparse
import re
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, features

from common import FORMATS, ROOT, die, story_dir

FONTS = {"te": "Ramabhadra", "hi": "Baloo 2:wght@800", "ta": "Baloo Thambi 2:wght@800", "en": "Baloo 2:wght@800"}


def font_file(lang: str) -> Path:
    f = ROOT / "engine" / "build" / "fonts" / f"{lang}.ttf"  # gitignored cache
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        css = urllib.request.urlopen("https://fonts.googleapis.com/css2?family=" + FONTS[lang].replace(" ", "+"), timeout=20).read().decode()
        f.write_bytes(urllib.request.urlopen(re.search(r"url\((https://[^)]+\.ttf)\)", css).group(1), timeout=20).read())
    return f


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story")
    ap.add_argument("--scene", default="s01")
    ap.add_argument("--top", default="")
    ap.add_argument("--middle", default="", help="smaller white line just above --bottom")
    ap.add_argument("--bottom", default="")
    ap.add_argument("--lang", default="te", choices=list(FONTS))
    ap.add_argument("--format", default="portrait", choices=list(FORMATS))
    ap.add_argument("--out")
    a = ap.parse_args()
    if not features.check("raqm"):
        die("Pillow has no raqm support, so Telugu/Hindi/Tamil letters would be broken")
    d = story_dir(a.story)
    w, h = FORMATS[a.format]["width"], FORMATS[a.format]["height"]
    m = Image.open(d / "images" / a.format / f"{a.scene}.png").convert("RGB")
    k = max(w / m.width, h / m.height)
    m = m.resize((round(m.width * k), round(m.height * k)), Image.LANCZOS)
    x, y = (m.width - w) // 2, (m.height - h) // 2
    m = ImageEnhance.Color(ImageEnhance.Brightness(m.crop((x, y, x + w, y + h))).enhance(1.05)).enhance(1.18)
    font = str(font_file(a.lang))

    def text(t: str, cy: float, size: float, color: str) -> None:
        if not t:
            return
        size = int(size)
        f = ImageFont.truetype(font, size, layout_engine=ImageFont.Layout.RAQM)
        while f.getlength(t, language=a.lang) > w * 0.9:
            size -= 4
            f = ImageFont.truetype(font, size, layout_engine=ImageFont.Layout.RAQM)
        st = max(8, size // 12)
        shadow = Image.new("RGBA", m.size)
        ImageDraw.Draw(shadow).text((w // 2, cy + 8), t, font=f, anchor="mm", fill="#000a", stroke_width=st + 4,
                                    stroke_fill="#000a", language=a.lang)
        shadow = shadow.filter(ImageFilter.GaussianBlur(9))
        m.paste(shadow, (0, 0), shadow)
        ImageDraw.Draw(m).text((w // 2, cy), t, font=f, anchor="mm", fill=color, stroke_width=st, stroke_fill="#000", language=a.lang)

    unit = min(w, h)
    text(a.top, h * 0.085, unit * 0.15, "#fff" if a.bottom else "#ffd400")
    text(a.middle, h * 0.77, unit * 0.115, "#fff")
    text(a.bottom, h * 0.87, unit * 0.18, "#ffd400")
    out = Path(a.out) if a.out else d / "out" / f"{d.name}_{a.lang}_thumbnail.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    m.save(out, quality=92)
    print(out, m.size, f"{out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
