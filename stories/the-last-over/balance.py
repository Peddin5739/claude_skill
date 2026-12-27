"""balance.py [te] [hi] [scene ids] [--fix] : how many dB every spoken line stands above music and effects, compared in the range of speech (250 to 5000 Hz; a deep rumble does not cover words). --fix lowers the effects under the lines that are too close (events.json). Free."""
import json, sys, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
sys.path.insert(0, "pipeline")
from common import load_story
from dub import SR, read
from render import build
D = Path(__file__).resolve().parent; s = load_story(D); db = lambda x: 10 * np.log10(np.mean(x ** 2) + 1e-12)
FIX = "--fix" in sys.argv; A = [x for x in sys.argv[1:] if x != "--fix"]; NEED = 14; J2 = json.loads((D / "events.json").read_text()); low = {}
only = [x for x in A if x not in ("te", "hi")]
def band(x, r): f = np.fft.rfft(x); q = np.fft.rfftfreq(len(x), 1 / r); f[(q < 250) | (q > 5000)] = 0; return np.fft.irfft(f, len(x))
for l in [x for x in A if x in ("te", "hi")] or ("te", "hi"):
    p, _ = build(D, s, l, "landscape", False, None)
    with wave.open(str(D / f"sfx_{l}.wav")) as h: R = h.getframerate(); y = np.frombuffer(h.readframes(h.getnframes()), "<i2").reshape(-1, 2).mean(1) / 32768; y = band(y, R)
    t, J = 0.0, []
    for x in p["scenes"]:
        if x["words"] and (not only or x["id"] in only): J.append((x["id"], t + x["audioStartFrame"] / p["fps"], D / x["audio"]))
        t += (x["durationInFrames"] - x["transitionFrames"]) / p["fps"]
    def one(j):
        i, a, f = j; v = band(read(f), SR); w = SR // 20; e = (v[:len(v) // w * w].reshape(-1, w) ** 2).mean(1); on = np.flatnonzero(e > e.max() * .02); b = np.concatenate([y[int((a + k / 20) * R):int((a + (k + 1) / 20) * R)] for k in on])
        return i, round(10 * np.log10(e[on].mean()), 1), round(db(b), 1)
    with ThreadPoolExecutor(3) as ex: r = list(ex.map(one, J))
    print(l, "voice level", min(q[1] for q in r), "to", max(q[1] for q in r), "dB; lines less than 14 dB above the bed:", [(i, float(v), round(float(v - b), 1)) for i, v, b in r if v - b < NEED])
    for i, v, b in r: low[i] = min(low.get(i, 99), v - b)

if FIX:
    for i, d in low.items():
        if d < NEED: J2["under"][i] = round(max(.1, J2["under"].get(i, .5) * 10 ** ((d - NEED - .5) / 20)), 2)
    (D / "events.json").write_text(json.dumps(J2, indent=1)); print("lowered under the voice:", {i: J2["under"][i] for i, d in low.items() if d < NEED})
