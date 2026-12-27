"""retime.py [id ...] : free repairs of clips. Uses only the good part of a clip, slowed with blended in-between pictures (FIX), or pushes in so that a fault stays outside the picture (PUSH).
The original stays in clips/raw and is always the source."""
import shutil, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image
sys.path.insert(0, "pipeline")
from sync import ff
D = Path(__file__).resolve().parent; C = D / "clips/landscape"; W = D / "clips/raw"; W.mkdir(exist_ok=True)
FIX = {"n15": (0, 112, 6.7), "n18": (0, 96, 6.6), "h08_1": (52, 84, 3.5)}   # id: first frame, last frame, new length in seconds
SHIRT = {"u04": (20, [(312, 146, 368, 214), (464, 168, 512, 220)])}   # id: frame with the right colours, boxes (in a picture 800 wide) whose shirts drift to another colour
PUSH = {"u01": lambda t: min(.172, .0463 * t)}   # id: how much of the left side is cut at second t
def one(i):
    src = W / f"{i}.mp4"
    if not src.exists(): shutil.copy2(C / f"{i}.mp4", src)
    out = C / f"{i}.mp4"; x = ("-an", "-c:v", "libx264", "-crf", 14, "-preset", "medium", "-pix_fmt", "yuv420p")
    with tempfile.TemporaryDirectory() as t:
        ff("-i", src, f"{t}/i%04d.png"); F = sorted(Path(t).glob("i*.png"))
        if i in FIX:
            a, z, n = FIX[i]; N = round(n * 24)
            for k in range(N):
                s = a + k * (z - 1 - a) / (N - 1); p = int(s); w = s - p; m = Image.open(F[p]).convert("RGB")
                (Image.blend(m, Image.open(F[p + 1]).convert("RGB"), w) if w > .02 else m).save(f"{t}/o{k:04d}.png", compress_level=1)
        elif i in SHIRT:
            import numpy as np
            k0, B = SHIRT[i]; q = 1920 / 800; ref = {}
            def lum(p): return np.clip((p.min(axis=2) * .5 + p.max(axis=2) * .5 - 78) / 40, 0, 1) * np.clip((p[..., 2] - p[..., 0] + 22) / 14, 0, 1)
            for k in [k0, *range(len(F))]:
                m = np.asarray(Image.open(F[k]).convert("RGB").resize((1920, 1080), Image.LANCZOS)).astype("float32").copy()
                for n, b in enumerate(B):
                    x0, y0, x1, y1 = (round(v * q) for v in b); p = m[y0:y1, x0:x1]; w = lum(p); c = (p * w[..., None]).sum((0, 1)) / max(1, w.sum())
                    if n not in ref: ref[n] = c
                    yy, xx = np.mgrid[0:p.shape[0], 0:p.shape[1]]; e = np.clip(np.minimum.reduce([yy, xx, p.shape[0] - 1 - yy, p.shape[1] - 1 - xx]) / 8, 0, 1); a = (w * e)[..., None]; m[y0:y1, x0:x1] = p * (1 - a) + np.clip(p * np.clip(ref[n] / c, .6, 1.4), 0, 255) * a
                Image.fromarray(m.round().astype("uint8")).save(f"{t}/o{k:04d}.png", compress_level=1)
        else:
            for k, f in enumerate(F): m = Image.open(f).convert("RGB"); w, h = m.size; c = PUSH[i](k / 24); m.resize((1920, 1080), Image.LANCZOS, box=(c * w, c * h * .55, w, h - c * h * .45)).save(f"{t}/o{k:04d}.png", compress_level=1)
        ff("-framerate", 24, "-i", f"{t}/o%04d.png", *x, out)
    return i
if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex: print("repaired", *ex.map(one, sys.argv[1:] or [*FIX, *SHIRT, *PUSH]))
