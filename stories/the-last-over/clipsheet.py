"""clipsheet.py out.jpg clip ... : one row per clip, 8 pictures from start to end (first and last included). Free."""
import sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, "pipeline")
from sync import ff
D = Path(__file__).resolve().parent; out, *ids = sys.argv[1:]; W, H, C = 320, 180, 8
def one(i):
    r = Image.new("RGB", (W * C, H)); p = D / f"clips/landscape/{i}.mp4"
    if not p.exists(): ImageDraw.Draw(r).text((5, 5), i + " MISSING", fill="red"); return r
    with tempfile.TemporaryDirectory() as t:
        ff("-i", p, "-vf", f"scale={W}:{H}", "-q:v", 2, f"{t}/%04d.jpg"); f = sorted(Path(t).glob("*.jpg"))
        for k in range(C):
            j = round(k * (len(f) - 1) / (C - 1)); r.paste(Image.open(f[j]).convert("RGB"), (k * W, 0)); ImageDraw.Draw(r).text((k * W + 5, 3), f"{i} {j / 24:.1f}s", fill="yellow", stroke_width=2, stroke_fill="black", font_size=18)
    return r
with ThreadPoolExecutor(10) as ex: rows = list(ex.map(one, ids))
sh = Image.new("RGB", (W * C, H * len(rows)))
for k, r in enumerate(rows): sh.paste(r, (0, k * H))
sh.save(D / "build" / out, quality=88); print("saved", out)
