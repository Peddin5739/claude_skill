"""sheet.py out.jpg width cols clip:frame,frame,... [clip:...@x0,y0,x1,y1] : chosen frames of clips side by side. Free."""
import sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, "pipeline")
from sync import ff
D = Path(__file__).resolve().parent; out, W, C, *q = sys.argv[1:]; W, C = int(W), int(C)
def one(j):
    j, _, box = j.partition("@"); i, ks = j.split(":"); box = tuple(map(float, box.split(","))) if box else (0, 0, 1, 1)
    with tempfile.TemporaryDirectory() as t:
        ff("-i", D / f"clips/{i if '/' in i else 'landscape/' + i}.mp4", "-q:v", 2, f"{t}/%04d.jpg"); fs = sorted(Path(t).glob("*.jpg")); r = []
        for k in map(int, ks.split(",")): m = Image.open(fs[min(k, len(fs) - 1)]).convert("RGB"); m = m.crop(tuple(round(b * s) for b, s in zip(box, m.size * 2))); m = m.resize((W, round(W * m.height / m.width))); ImageDraw.Draw(m).text((4, 2), f"{i} {k}/{len(fs)}", fill="yellow", font_size=20, stroke_width=2, stroke_fill="black"); r.append(m)
        return r
with ThreadPoolExecutor(3) as ex: R = [m for r in ex.map(one, q) for m in r]
H = max(m.height for m in R); o = Image.new("RGB", (W * C, H * -(-len(R) // C))); [o.paste(m, (k % C * W, k // C * H)) for k, m in enumerate(R)]; o.save(D / "build" / out, quality=88)
