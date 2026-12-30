"""Golden on-screen words as transparent pictures, with correctly shaped Telugu, Hindi and Tamil letters ("titleStyle": "gold").

  titles.py STORY [--lang te]      free: draws every "text" of the story and one sheet to read them (build/titles/sheet_<lang>.png)

render.py calls draw() by itself. The letters are Noto Serif: thin inner strokes stay visible, so ష never looks like ప as it did
in the fat rounded font. Shaping is done by raqm (HarfBuzz); ffmpeg's drawtext breaks these scripts and is never used."""
from __future__ import annotations

import argparse
import os
import re
import sys
import threading
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, features

from common import FORMATS, ROOT, die, load_story, story_dir, story_formats, story_langs

FONTS = {"te": ("NotoSerifTelugu-Bold", "Noto Serif Telugu:wght@700"), "hi": ("NotoSerifDevanagari-Bold", "Noto Serif Devanagari:wght@700"),
         "ta": ("NotoSerifTamil-Bold", "Noto Serif Tamil:wght@700"), "en": ("NotoSerifDisplay-Bold", "Noto Serif Display:wght@700")}
SANS = {k: (n.replace("NotoSerifDisplay", "NotoSans").replace("NotoSerif", "NotoSans"), w.replace("Noto Serif Display", "Noto Sans").replace("Noto Serif", "Noto Sans"))
        for k, (n, w) in FONTS.items()}  # "titleFont": "sans" in story.json
SERIF = dict(FONTS)
INDIC = re.compile(r"[\u0900-\u0d7f\u200c\u200d]+")
GOLD = [(0, (255, 246, 206)), (.3, (247, 212, 118)), (.5, (214, 158, 52)), (.56, (255, 236, 168)), (.78, (226, 172, 68)), (1, (142, 92, 26))]
# words that were read wrongly once, or that one wrong stroke turns into another word: wrong -> right
WRONG = {"నిమిప": "నిమిష", "పేర్ ": "షేర్ ", "పేర్ చేయ": "షేర్ చేయ", "వసిప్ఠ": "వసిష్ఠ", "వశిష్ట": "వసిష్ఠ", "సబ్స్క్రై": "సబ్‌స్క్రై"}


def choose(story: dict) -> None:
    """The letters this story uses: Noto Serif, or Noto Sans with "titleFont": "sans"."""
    FONTS.update(SANS if story.get("titleFont") == "sans" else SERIF)


def font(lang: str, size: int) -> ImageFont.FreeTypeFont:
    name, web = FONTS[lang]
    for f in (Path("/usr/share/fonts/truetype/noto") / f"{name}.ttf", ROOT / "engine" / "build" / "fonts" / f"{name}.ttf"):
        if f.exists():
            break
    else:
        f.parent.mkdir(parents=True, exist_ok=True)
        css = urllib.request.urlopen("https://fonts.googleapis.com/css2?family=" + web.replace(" ", "+"), timeout=20).read().decode()
        f.write_bytes(urllib.request.urlopen(re.search(r"url\((https://[^)]+\.ttf)\)", css).group(1), timeout=20).read())
    return ImageFont.truetype(str(f), size, layout_engine=ImageFont.Layout.RAQM)


def runs(line: str, lang: str) -> list[tuple[str, str]]:
    """Indic words in their own font, Latin letters, digits and dots in the Latin serif."""
    out, at = [], 0
    for m in INDIC.finditer(line):
        if m.start() > at:
            out.append((line[at:m.start()], "en"))
        out.append((m.group(), lang if lang != "en" else "te"))
        at = m.end()
    return out + ([(line[at:], "en")] if at < len(line) else [])


def misspelled(text: str) -> list[str]:
    return [f"{w} -> {r}" for w, r in WRONG.items() if w in text + " "]


def line_mask(line: str, lang: str, size: int) -> tuple[Image.Image, int]:
    """White letters on black, and the height of the baseline."""
    parts = [(t, l, font(l, size)) for t, l in runs(line, lang)]
    pad, width = size, sum(f.getlength(t, language=l) for t, l, f in parts)
    im = Image.new("L", (int(width) + 2 * pad, int(size * 2.4)))
    d, x, base = ImageDraw.Draw(im), pad, int(size * 1.4)
    for t, l, f in parts:
        d.text((x, base), t, font=f, anchor="ls", fill=255, language=l)
        x += f.getlength(t, language=l)
    return im, base


def gold(size: tuple[int, int], lines: list[tuple[str, float, int]], lang: str, max_width: float = .86, center: float = .5) -> Image.Image:
    """lines: (words, middle height of the letters as a part of the picture, letter size in pixels)."""
    if not features.check("raqm"):
        die("Pillow has no raqm support, so Telugu/Hindi/Tamil letters would be broken")
    w, h = size
    letters, metal = Image.new("L", size), np.zeros((h, w, 3))
    for words, cy, px in lines:
        m, base = line_mask(words, lang, px)
        while m.width - 2 * px > w * max_width:
            px = int(px * .95)
            m, base = line_mask(words, lang, px)
        x, y = round(w * center - m.width / 2), round(h * cy - base + px * .34)
        letters.paste(m, (x, y), m)
        top, low = y + base - px * .86, y + base + px * .3  # the shine runs over one line of letters
        v = np.clip((np.arange(h) - top) / (low - top), 0, 1)
        band = (np.arange(h) >= y) & (np.arange(h) < y + m.height)
        ramp = np.stack([np.interp(v, [k for k, _ in GOLD], [c[i] for _, c in GOLD]) for i in range(3)], 1)
        metal[band] = ramp[band][:, None]
    px = max(p for _, _, p in lines)
    a = np.asarray(letters, float) / 255
    soft = np.asarray(letters.filter(ImageFilter.GaussianBlur(max(1, px / 40))), float) / 255
    edge = np.clip(soft - np.roll(soft, (max(1, px // 40),) * 2, (0, 1)), -1, 1)[..., None]  # light from the top left
    face = np.clip(metal + edge * 150, 0, 255)

    def layer(mask, color, strength):
        z = np.zeros((h, w, 4))
        z[..., :3], z[..., 3] = color, np.clip(np.asarray(mask, float) * strength, 0, 255)
        return Image.fromarray(z.astype("uint8"), "RGBA")
    grown = letters.filter(ImageFilter.MaxFilter(2 * max(1, px // 34) + 1))
    out = layer(letters.filter(ImageFilter.GaussianBlur(px / 3.2)), (255, 190, 80), .75)                                    # glow
    shadow = Image.new("L", size)
    shadow.paste(grown, (round(px * .04), round(px * .07)))
    out = Image.alpha_composite(out, layer(shadow.filter(ImageFilter.GaussianBlur(px / 13)), (8, 4, 14), 1.25))             # drop shadow
    out = Image.alpha_composite(out, layer(grown, (52, 26, 8), 1))                                                          # thin dark edge
    out = Image.alpha_composite(out, Image.fromarray(np.dstack([face, a * 255]).astype("uint8"), "RGBA"))
    return out


def draw(d: Path, sc: dict, lang: str, fmt: str) -> str | None:
    """The scene's words as one picture as large as the video; returns its place in the story folder."""
    t = sc.get("text") or {}
    if not t.get(lang) or t.get("style", "bold") == "note":
        return None
    bad = misspelled(t[lang])
    if bad:
        die(f"{sc['id']}: wrong letters in the {lang} text: {', '.join(bad)}")
    w, h = FORMATS[fmt]["width"], FORMATS[fmt]["height"]
    words, unit = t[lang].split("\n"), min(w, h) * .062 * float(t.get("size", 1))
    sizes = [unit * (1.3 if i == 0 and len(words) > 1 else .74 if i > 1 else 1) for i in range(len(words))]
    gaps = [0.0, *((a + b) * .5 * 1.62 for a, b in zip(sizes, sizes[1:]))]
    total = sum(gaps)
    y = {"top": h * .1, "middle": h * float(t.get("y", 50)) / 100 - total / 2, "bottom": h * (.9 if w > h else .74) - total}[t.get("position", "top")]
    lines = []
    for line, px, gap in zip(words, sizes, gaps):
        y += gap
        lines.append((line.strip(), y / h, round(px)))
    out = d / "build" / "titles" / f"{sc['id']}_{lang}_{fmt}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_name(f".{out.stem}_{os.getpid()}_{threading.get_ident()}.png")
    gold((w, h), lines, lang, center=float(t.get("x", 50)) / 100).save(part)
    part.replace(out)  # in one step: a render or a check that reads it at this moment never sees half a picture
    return out.relative_to(d).as_posix()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story")
    ap.add_argument("--lang")
    a = ap.parse_args()
    d = story_dir(a.story)
    s = load_story(d)
    choose(s)
    fmt = story_formats(s)[0]
    for lang in a.lang.split(",") if a.lang else story_langs(s):
        made = [d / p for sc in s["scenes"] if (p := draw(d, sc, lang, fmt))]
        if not made:
            print(f"{lang}: no on-screen words")
            continue
        crops = [(im := Image.open(p)).crop(im.getchannel("A").point(lambda v: 255 * (v > 60)).getbbox()) for p in made]
        sheet = Image.new("RGB", (max(c.width for c in crops) + 40, sum(c.height + 30 for c in crops) + 20), (34, 30, 70))
        y = 20
        for c in crops:
            sheet.paste(c, (20, y), c)
            y += c.height + 30
        out = d / "build" / "titles" / f"sheet_{lang}.png"
        sheet.save(out)
        print(out)


if __name__ == "__main__":
    sys.exit(main())
