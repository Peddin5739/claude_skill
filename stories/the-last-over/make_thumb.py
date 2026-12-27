"""make_thumb.py : YouTube thumbnails (te, hi). Free, from the pictures n14 (the backward foot with the ghungroo in the ash ring) and h10 (the lost ball lies at the same spot).
Night, cold mist, the ring glows red like embers. No ghost face (owner's wish)."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, "pipeline")
from thumbnail import font_file
D = Path(__file__).resolve().parent; W, H = 1920, 1080; X0, Y0, Z = .235, .215, .765   # part of the picture that is used
def crop(n): m = Image.open(D / f"images/landscape/{n}.png").convert("RGB"); return np.asarray(m.resize((W, H), Image.LANCZOS, box=(X0 * m.width, Y0 * m.height, (X0 + Z) * m.width, (Y0 + Z) * m.height))).astype(float) / 255
at = lambda x, y: ((x - X0) / Z * W, (y - Y0) / Z * H); yy, xx = np.mgrid[0:H, 0:W].astype(float)
blur = lambda q, r: np.asarray(Image.fromarray((np.clip(q, 0, 1) * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(r))).astype(float) / 255
smooth = lambda q, lo, hi: np.clip((q - lo) / (hi - lo), 0, 1) ** 2 * (3 - 2 * np.clip((q - lo) / (hi - lo), 0, 1))
a, h = crop("n14"), crop("h10")
# the lost tennis ball from h10, moved a little to the left of the foot, with its shadow
bx, by = at(.4765, .616); r = .0345 / Z * W; dx, dy = int(-.040 / Z * W), int(.075 / Z * H)
disc = smooth(1 - np.sqrt((xx - bx) ** 2 + (yy - by) ** 2) / r, 0, .05); disc = np.roll(disc, (dy, dx), (0, 1))[..., None]; ball = np.roll(h, (dy, dx), (0, 1)) * [.62, .74, .66]
sh = np.exp(-(((xx - bx - dx - 14) / (r * 1.25)) ** 2 + ((yy - by - dy - r * .86) / (r * .33)) ** 2) * 1.4)[..., None]; a = a * (1 - .75 * sh); a = a * (1 - disc) + ball * disc
L = a @ [.35, .45, .2]
# brighter moonlight on foot and bell, cold shadows
out = a ** .82 * [.92, 1.06, 1.18]; fx, fy = at(.507, .40); moon = np.exp(-(((xx - fx) / 250) ** 2 + ((yy - fy) / 520) ** 2)); out *= (1 + .75 * moon * smooth(L, .15, .5))[..., None]
# the ring of ash glows like embers
cx, cy = at(.4995, .683); ex, ey = .160 / Z * W, .128 / Z * H; e = np.sqrt(((xx - cx) / ex) ** 2 + ((yy - cy) / ey) ** 2); band = np.exp(-((e - .93) / .085) ** 2)
mk = Image.new("L", (W, H)); d_ = ImageDraw.Draw(mk)   # foot and bell stand in front of the ring
d_.polygon([(622, 0), (750, 0), (722, 260), (722, 400), (714, 470), (724, 560), (742, 632), (798, 665), (794, 692), (700, 698), (612, 684), (610, 540), (584, 508), (566, 462), (572, 415), (612, 372), (626, 260)], fill=255); d_.ellipse((718, 430, 834, 546), fill=255)
foot = np.asarray(mk.filter(ImageFilter.GaussianBlur(2.2))).astype(float) / 255; keep = 1 - np.clip(foot + disc[..., 0], 0, 1)
dark = smooth(.25 - blur(L, 1.2), 0, .12) * band * keep; rng = np.random.default_rng(4); spark = blur((rng.random((H, W)) > .985).astype(float), 1.6) * 6
out += dark[..., None] * np.array([1.0, .13, .04]) * (.55 + .8 * np.clip(spark, 0, 1))[..., None]
glow = blur(np.clip(band * keep, 0, 1), 34); out += glow[..., None] * np.array([.80, .07, .03]) * (.35 + L)[..., None] * .95; up = np.exp(-((xx - cx) / 330) ** 2) * smooth(cy + 60 - yy, 0, 80) * np.clip(1 - (cy - yy) / 640, 0, 1) ** 1.6; out += up[..., None] * np.array([.42, .035, .02]) * .55
# calm dark area for the title, dark corners
t = smooth(xx, 960, 1330)[..., None]; out = out * (1 - .62 * t) + np.array([.006, .012, .022]) * t; v = 1 - .55 * smooth(np.sqrt(((xx - cx - 60) / 1250) ** 2 + ((yy - 560) / 800) ** 2), .45, 1.1); out *= v[..., None]
base = Image.fromarray((np.clip(out, 0, 1) * 255).astype("uint8"))
def make(l, lines):
    c = base.copy(); font = str(font_file(l)); s = Image.new("RGBA", c.size); f = lambda n: ImageFont.truetype(font, n, layout_engine=ImageFont.Layout.RAQM)
    for t, x, y, n, _ in lines: ImageDraw.Draw(s).text((x, y + 6), t, font=f(n), anchor="mm", fill="#000", stroke_width=n // 12 + 14, stroke_fill="#000", language=l)
    s = s.filter(ImageFilter.GaussianBlur(20)); c.paste(s, (0, 0), s)
    for t, x, y, n, q in lines: ImageDraw.Draw(c).text((x, y), t, font=f(n), anchor="mm", fill=q, stroke_width=n // 13, stroke_fill="#000", language=l)
    (D / "out").mkdir(exist_ok=True); c.save(D / f"out/the-last-over_{l}_thumbnail.jpg", quality=94, subsampling=0); return c
te = make("te", [("చివరి", 1500, 320, 375, "#fff"), ("ఓవర్", 1500, 740, 410, "#ff2020")]); hi = make("hi", [("आख़िरी", 1478, 340, 250, "#fff"), ("ओवर", 1478, 700, 345, "#ff2020")])
s = Image.new("RGB", (1920, 1080 + 250)); s.paste(te.resize((960, 540)), (0, 0)); s.paste(hi.resize((960, 540)), (960, 0)); s.paste(base.crop((500, 330, 1140, 860)), (0, 545)); s.paste(hi.resize((444, 250), Image.LANCZOS), (0, 1080)); s.paste(te.resize((336, 189), Image.LANCZOS), (480, 1110)); s.paste(hi.resize((336, 189), Image.LANCZOS), (840, 1110)); s.save(D / "build/thumbs.jpg", quality=92)
