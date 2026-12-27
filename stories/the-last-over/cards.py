"""cards.py : the black cards (red warning, the two rules, last black), made free with PIL and ffmpeg. Text fades in; one clip per language."""
import subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, "pipeline")
from common import ENGINE_DIR
from gen_voice import ffmpeg_cmd
from thumbnail import font_file
D = Path(__file__).resolve().parent; W, H, FPS = 1920, 1080, 24
CARDS = {"c01": (4, .5, "#c81414", 150, {"te": "హెచ్చరిక\nఒంటరిగా చూడకండి", "hi": "चेतावनी\nअकेले मत देखिए"}),
         "e01": (8, .5, "#f0f0f0", 92, {"te": "1. దొరికిన వింత వస్తువుని\nఎప్పుడూ ముట్టుకోకండి.\n\n2. కాళ్ళు కడుక్కున్నాకే\nఇంట్లోకి రండి.", "hi": "1. पड़ी हुई अनजान चीज़\nकभी मत उठाइए।\n\n2. पैर धोकर ही\nघर के अंदर आइए।"}), "e05": (4, 0, "", 0, {})}
def picture(text, lang, col, size):
    m = Image.new("RGB", (W, H), "#000")
    if text:
        f = ImageFont.truetype(str(font_file(lang)), size, layout_engine=ImageFont.Layout.RAQM); kw = dict(font=f, anchor="mm", align="center", language=lang, spacing=26)
        g = Image.new("RGB", (W, H), "#000"); ImageDraw.Draw(g).multiline_text((W // 2, H // 2), text, fill=col, **kw); m = Image.blend(m, g.filter(ImageFilter.GaussianBlur(26)), .8); ImageDraw.Draw(m).multiline_text((W // 2, H // 2), text, fill=col, **kw)
    return m
for i, (sec, at, col, size, texts) in CARDS.items():
    (D / "images/landscape").mkdir(parents=True, exist_ok=True); (D / "clips/landscape").mkdir(parents=True, exist_ok=True); Image.new("RGB", (W, H), "#000").save(D / f"images/landscape/{i}.png")
    for l in ("te", "hi"):
        full, black = picture(texts.get(l), l, col, size), Image.new("RGB", (W, H), "#000")
        with tempfile.TemporaryDirectory() as t:
            for k in range(sec * FPS):
                u = k / FPS; a = max(0, min(1, (u - at) / 1.6)) if texts else 0; a *= 1 - .12 * ((k // 5) % 7 == 3)   # slow fade, a faint flicker
                Image.blend(black, full, a).save(f"{t}/{k:04d}.jpg", quality=96)
            subprocess.run([*ffmpeg_cmd(), "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{t}/%04d.jpg", "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", str(D / f"clips/landscape/{i}_{l}.mp4")], cwd=ENGINE_DIR, check=True)
        if texts: full.resize((960, 540)).save(D / f"build/card_{i}_{l}.jpg")
import shutil
for i in CARDS: shutil.copy2(D / f"clips/landscape/{i}_te.mp4", D / f"clips/landscape/{i}.mp4")   # render.py asks for a general clip too; the one of the language is what it shows
print("cards done")
