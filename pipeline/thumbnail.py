#!/usr/bin/env python3
"""Free thumbnail from a finished scene picture with correctly shaped Indic text.

  thumbnail.py STORY --scene s01 --top "బంగారు మామిడి" --bottom "ఎవరు?" [--middle "..."] [--lang te]

A series with "thumbnail" in its series.json: its name stands on every thumbnail by itself, large at the bottom, --bottom is the smaller
line under it (episode) and --top the word in the free sky. Without --scene the series' own picture with its two main characters is used:
  thumbnail.py STORY --format landscape --top "TRAILER" --bottom "ఎపిసోడ్ 1: ..." [--lang te]
"""
import argparse
import re
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, features

import titles
from common import FORMATS, ROOT, die, load_series, load_story, story_dir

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
    ap.add_argument("--scene", default=None, help="default s01, or the series' own thumbnail picture")
    ap.add_argument("--top", default="")
    ap.add_argument("--middle", default="", help="smaller white line just above --bottom")
    ap.add_argument("--bottom", default="")
    ap.add_argument("--lang", default="te", choices=list(FONTS))
    ap.add_argument("--format", default="portrait", choices=list(FORMATS))
    ap.add_argument("--reel", action="store_true", help="Instagram: --middle and --bottom sit higher, inside the 3:4 part that the profile grid shows")
    ap.add_argument("--x", type=float, default=50, help="gold letters: middle of the words in percent of the width, to keep faces free")
    ap.add_argument("--out")
    a = ap.parse_args()
    if not features.check("raqm"):
        die("Pillow has no raqm support, so Telugu/Hindi/Tamil letters would be broken")
    d = story_dir(a.story)
    w, h = FORMATS[a.format]["width"], FORMATS[a.format]["height"]
    story = load_story(d)
    sd, series = load_series(story["series"]) if story.get("series") else (None, {})
    brand = series.get("thumbnail") or {}
    if brand and not a.scene and not brand.get(a.format):
        die(f"the series has no {a.format} thumbnail picture yet: make one (like {sd / 'make_thumbnail_picture.py'}) or name a --scene that shows its main characters")
    picture = sd / brand[a.format] if brand and not a.scene else d / "images" / a.format / f"{a.scene or 's01'}.png"
    m = Image.open(picture).convert("RGB")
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
    rows = [(a.top, .11, .15), (a.middle, .67 if a.reel else .73, .115), (a.bottom, .785 if a.reel else .865, .17)]
    titles.choose(story)
    if story.get("titleStyle") == "gold":  # the same metallic letters as in the video
        bad = titles.misspelled(" ".join(r[0] for r in rows))
        if bad:
            die(f"wrong letters: {', '.join(bad)}")
        shade = Image.new("L", (1, h))
        shade.putdata([round(150 * max((1 - y / h / .3) if a.top else 0, ((y / h - .6) / .4) * (1.5 if brand else 1) if a.bottom or a.middle or brand else 0, 0)) for y in range(h)])
        m.paste(Image.new("RGB", m.size, (10, 6, 26)), (0, 0), shade.resize(m.size))
        if brand:  # series name on every thumbnail; the last line stays left of the place where YouTube shows the length
            word = titles.gold((w, h), [(a.top, .12, round(unit * .16))], a.lang, .345, brand.get("topX", 50) / 100) if a.top else None
            g = titles.gold((w, h), [(brand["title"], .845, round(unit * .16))] + ([(a.bottom, .95, round(unit * .068))] if a.bottom else []), a.lang, .94)
            g = Image.alpha_composite(g, word) if word else g
        else:
            g = titles.gold((w, h), [(t, cy, round(unit * s)) for t, cy, s in rows if t], a.lang, .9 - abs(1 - a.x / 50) * .5, a.x / 100)
        m.paste(g, (0, 0), g)
        a.top = a.middle = a.bottom = ""
    text(a.top, h * 0.085, unit * 0.15, "#fff" if a.bottom else "#ffd400")
    text(a.middle, h * (0.7 if a.reel else 0.77), unit * 0.115, "#fff")
    text(a.bottom, h * (0.785 if a.reel else 0.87), unit * 0.18, "#ffd400")
    out = Path(a.out) if a.out else d / "out" / f"{d.name}_{a.lang}_thumbnail.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    m.save(out, quality=92)
    print(out, m.size, f"{out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
