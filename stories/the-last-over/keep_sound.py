"""keep_sound.py: after make_sfx.py. New sound for the shorter opening; from scene h01 on, the sound of the first version that was already checked, sample for sample. Free."""
import json, sys, wave
from pathlib import Path
import numpy as np
sys.path.insert(0, "pipeline")
from render import build
from common import load_story
D = Path(__file__).resolve().parent; O = D / "build/old_opening"
def start(story, l, i="h01"):
    p, _ = build(D, story, l, "landscape", False, None); t = 0
    for s in p["scenes"]:
        if s["id"] == i: return t / p["fps"]
        t += s["durationInFrames"] - s["transitionFrames"]
def rd(f):
    with wave.open(str(f)) as h: return h.getparams(), np.frombuffer(h.readframes(h.getnframes()), "<i2").reshape(-1, h.getnchannels()).astype(float)
rms = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) / 32768 + 1e-9)
new, old = load_story(D), json.loads((O / "story.json").read_text())
for l in ("te", "hi"):
    P, n = rd(D / f"sfx_{l}.wav"); _, o = rd(O / f"sfx_{l}.wav"); R = P.framerate; a, b = (int(round(start(s, l) * R)) for s in (new, old)); k = int(.12 * R)
    print(l, f"opening {b / R:.2f} -> {a / R:.2f} s, length {len(o) / R:.2f} -> {len(n) / R:.2f} s; after h01 new mix {rms(n[a:]):.1f} dB, checked mix {rms(o[b:]):.1f} dB; at the join {rms(n[a - k:a]):.1f} / {rms(o[b - k:b]):.1f} dB")
    m = min(len(n) - a, len(o) - b); assert abs((len(n) - a) - (len(o) - b)) < R * .05
    y = n.copy(); w = np.linspace(0, 1, k)[:, None]; y[a:a + m] = o[b:b + m]; y[a - k:a] = n[a - k:a] * (1 - w) + o[b - k:b] * w
    with wave.open(str(D / f"sfx_{l}.wav"), "wb") as h: h.setparams(P); h.writeframes(np.clip(np.rint(y), -32768, 32767).astype("<i2").tobytes())
    q = int(R); print("  opening, dB per second:", *(f"{rms(y[i:i + q]):.0f}" for i in range(0, a + 2 * q, q)))
