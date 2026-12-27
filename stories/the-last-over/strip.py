"""strip.py out.jpg clip:from ... : 16 pictures from that second on, one every 1/8 s, to read the moment of a hit. Free."""
import sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, "pipeline")
from sync import ff
D = Path(__file__).resolve().parent; out, *q = sys.argv[1:]; W, H = 160, 90
def one(s):
    i, a = s.split(":"); a = float(a); r = Image.new("RGB", (W * 16, H))
    with tempfile.TemporaryDirectory() as t:
        ff("-ss", a, "-i", D / f"clips/landscape/{i}.mp4", "-t", 2, "-r", 8, "-s", f"{W}x{H}", "-q:v", 2, f"{t}/%03d.jpg")
        for k, f in enumerate(sorted(Path(t).glob("*.jpg"))[:16]): r.paste(Image.open(f), (k * W, 0)); ImageDraw.Draw(r).text((k * W + 3, 2), f"{i if not k else ''} {a + k / 8:.2f}", fill="yellow", stroke_width=2, stroke_fill="black", font_size=14)
    return r
with ThreadPoolExecutor(10) as ex: R = list(ex.map(one, q))
sh = Image.new("RGB", (W * 16, H * len(R)))
for k, r in enumerate(R): sh.paste(r, (0, k * H))
sh.save(D / "build" / out, quality=90)
