"""fine.py te|hi out.jpg id,id,... [step] : the finished video, every 4th frame of the given scenes, small, so that faults shorter than half a second show. Free."""
import re, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, "pipeline")
from sync import ff
D = Path(__file__).resolve().parent; l, out, ids = sys.argv[1:4]; st = int(sys.argv[4]) if len(sys.argv) > 4 else 4; W, C = 320, 8
T = {}
for m in re.finditer(r"^(\w+)\s+(\d+):([\d.]+)-(\d+):([\d.]+)", (D / f"build/fr_{l}.txt").read_text(), re.M): T[m[1]] = (int(m[2]) * 60 + float(m[3]), int(m[4]) * 60 + float(m[5]))
def one(i):
    a, z = T[i]
    with tempfile.TemporaryDirectory() as t:
        ff("-ss", f"{a:.2f}", "-i", D / f"out/the-last-over_{l}_landscape.mp4", "-t", f"{z - a:.2f}", "-vf", f"scale={W}:-2", "-q:v", 3, f"{t}/%04d.jpg"); r = []
        for k, f in enumerate(sorted(Path(t).glob("*.jpg"))[::st]): m = Image.open(f).convert("RGB"); ImageDraw.Draw(m).text((3, 1), f"{i} +{k * st / 24:.1f}", fill="yellow", font_size=15, stroke_width=2, stroke_fill="black"); r.append(m)
        return r
with ThreadPoolExecutor(5) as ex: R = [m for r in ex.map(one, ids.split(",")) for m in r]
o = Image.new("RGB", (W * C, 180 * -(-len(R) // C))); [o.paste(m, (k % C * W, k // C * 180)) for k, m in enumerate(R)]; o.save(D / "build" / out, quality=85); print(len(R), o.size)
