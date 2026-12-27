"""same.py te|hi : is the new video, from scene h01 on, picture for picture and sound for sound the version that was checked before? Free."""
import subprocess, sys, tempfile, wave
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, "pipeline")
from sync import ff
l = sys.argv[1]; D = Path(__file__).resolve().parent; new, old = (p / f"the-last-over_{l}_landscape.mp4" for p in (D / "out", D / "build/old_opening")); W, H = 96, 54
def get(f):
    with tempfile.TemporaryDirectory() as t:
        ff("-i", f, "-map", "0:v", "-vf", f"scale={W}:{H}", "-q:v", 2, "-fps_mode", "passthrough", f"{t}/%05d.jpg", "-map", "0:a", "-ac", 1, "-ar", 24000, f"{t}/a.wav")
        with wave.open(f"{t}/a.wav") as h: s = np.frombuffer(h.readframes(h.getnframes()), "<i2") / 32768
        return np.stack([np.asarray(Image.open(q).convert("L"), np.int16) for q in sorted(Path(t).glob("*.jpg"))]), s
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(2) as ex: (vn, an), (vo, ao) = ex.map(get, (new, old))
from render import build
from common import load_story
p, _ = build(D, load_story(D), l, "landscape", False, None); st, t = {}, 0
for s in p["scenes"]: st[s["id"]] = t; t += s["durationInFrames"] - s["transitionFrames"]
h = st["h01"]; off = len(vo) - len(vn); d = np.abs(vn[h:] - vo[h + off:]).mean((1, 2)); e = np.abs(vn[:st["c05"]] - vo[:st["c05"]]).mean((1, 2)); c = np.abs(vn[st["c05"]:h] - vo[st["c05"] + off:h + off]).mean((1, 2))
db = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9); k = 1000; x, y = an[h * k:], ao[(h + off) * k:]; m = min(len(x), len(y)); x, y = x[:m], y[:m]
sec = [i for i in range(0, m - 24000, 24000) if db(y[i:i + 24000]) > -50]; w = max(db(x[i:i + 24000] - y[i:i + 24000]) - db(y[i:i + 24000]) for i in sec)
print(l, f"{len(vn)} frames = {len(vn) / 24:.2f} s, sound {len(an) / 24000:.2f} s, {off} frames cut; scenes start", {i: round(st[i] / 24, 2) for i in ("c01", "c02", "c05", "h01")})
print(f"  biggest picture difference (0-255): warning + old man {e.max():.2f}, six boys {c.max():.2f}, from the match to the end {d.max():.2f}; sound from the match on: worst second differs by {w:.0f} dB; loudness {db(an):.1f} (before {db(ao):.1f}); peak {np.abs(an).max():.2f}")
print("  black frames in the opening after the warning:", int((vn[st["c02"] + 3:h].mean((1, 2)) < 4).sum()))
print("  frames compared after h01:", len(d), "bit-identical:", int((d == 0).sum()), "| control, shifted by 2 frames:", round(float(np.abs(vn[h + 2:] - vo[h + off:-2]).mean()), 2), "| opening max at frames", int(e.argmax()), int(c.argmax()) + st["c05"], "opening median", round(float(np.median(np.r_[e, c])), 2))
L = [(round(db(x[i:i + 24000]) - db(y[i:i + 24000]), 2), i // 24000) for i in sec]; print("  loudness per second, new minus old: from", min(L), "to", max(L))
r = sorted(((db(x[i:i + 24000] - y[i:i + 24000]) - db(y[i:i + 24000]), i // 24000, round(db(y[i:i + 24000]))) for i in sec), reverse=True); print("  worst seconds (difference dB, second after h01, loudness):", [(round(float(q[0])), q[1], q[2]) for q in r[:6]], "median", round(float(np.median([q[0] for q in r]))))
i = r[0][1] * 24000; A, B = x[i:i + 24000], y[i:i + 24000]; q = [float((A[60:-60] * np.roll(B, z)[60:-60]).sum()) for z in range(-50, 51)]; print("  shift in the worst second:", int(np.argmax(q)) - 50, "samples of 24000, match", round(max(q) / float(np.sqrt((A[60:-60] ** 2).sum() * (B[60:-60] ** 2).sum())), 3))
