"""grid.py : six bedrooms in one picture from the clips g1 to g6 (free). n04_1 = all eyes snap open together, n05_1 = a shadow stands at every bed."""
import tempfile
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image
sys.path.insert(0, "pipeline")
from sync import ff
D = Path(__file__).resolve().parent; C = D / "clips/landscape"; G = 8
# columns, rows and the part of the bedroom that is shown (left, top, width as a share of the picture): close on the faces, then wide enough for face and shadow
LAY = {"n04_1": (3, 2, [(0, .07)] * 6, .63), "n05_1": (2, 3, [(.0, .17), (.0, .13), (.0, .13), (.0, .10), (.0, .13), (.0, .13)], .955)}
OPEN = [1.15, 1.06, 1.10, 1.06, 1.15, 1.08]   # second at which the eyes open, per room
def src(j, t):   # n04_1: eyes open at 1.1 s of the picture, then a long rigid stare (slow, stops before any shadow shows)
    o = OPEN[j]; return max(0, o - 1.1 + t) if t < 1.45 else o + .35 + min(.17, (t - 1.45) * .08)
def job(a):
    name, n, t0, f, t = a; o = Image.new("RGB", (1920, 1080), (0, 0, 0)); c, r, P, wide = LAY[name]; W, H = (1920 - (c - 1) * G) // c, (1080 - (r - 1) * G) // r; push = 1 - .05 * t / 4
    for j in range(6):
        s = f(j, t) if callable(f) else t0 + t; k = s * 24; p = int(k); w = k - p
        a_, b_ = (Image.open(FR[j][min(x, len(FR[j]) - 1)]).convert("RGB") for x in (p, p + 1)); m = Image.blend(a_, b_, w) if w > .02 else a_
        x, y = m.size; ww = wide * x * push; hh = ww * H / W; q, v = P[j]; q = q * x + (wide * x - ww) * .3; v = v * y + (wide * x * H / W - hh) * .5
        o.paste(m.resize((W, H), Image.LANCZOS, box=(q, v, q + ww, min(y, v + hh))), (j % c * (W + G), j // c * (H + G)))
    o.save(f"{T}/{name}_{n:04d}.png", compress_level=1)
with tempfile.TemporaryDirectory() as T:
    for j in range(6): Path(f"{T}/{j}").mkdir(); ff("-i", C / f"g{j + 1}.mp4", f"{T}/{j}/%04d.png")
    FR = [sorted(Path(f"{T}/{j}").glob("*.png")) for j in range(6)]
    jobs = [("n04_1", n, 0, src, n / 24) for n in range(96)] + [("n05_1", n, 2.5, None, n / 24) for n in range(72)]
    with ProcessPoolExecutor(8) as ex: list(ex.map(job, jobs, chunksize=4))
    for name, k in (("n04_1", 60), ("n05_1", 45)):
        ff("-framerate", 24, "-i", f"{T}/{name}_%04d.png", "-c:v", "libx264", "-crf", 14, "-preset", "medium", "-pix_fmt", "yuv420p", C / f"{name}.mp4"); Image.open(f"{T}/{name}_{k:04d}.png").save(D / f"images/landscape/{name}.png")
print("n04_1 and n05_1 made")
