"""bell_test.py : three versions of the ankle bell alone; a listener says what it hears. Free sounds, listening under a cent."""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
sys.path.insert(0, "pipeline")
from check import listen
from sfx_kit import Bed, R
from sync import ff
D = Path(__file__).resolve().parent / "build"; rng = np.random.default_rng(3)
def ghungroo(hits, length, tone, spread, knock):   # several thick silver pellet bells on one cord: every shake is a burst of tiny pellet knocks, each bell with its own fixed crooked overtones
    n = int((length + .8) * R); x = np.zeros(n); u = np.arange(int(.5 * R)) / R
    bells = [[(tone * (1 + spread * rng.uniform(-1, 1)) * o * rng.uniform(.99, 1.01), d, g) for o, d, g in ((1, .16, .5), (1.47, .12, .9), (1.94, .09, 1), (2.41, .06, .9), (2.77, .05, .8), (3.39, .035, .6))] for _ in range(5)]
    for burst in (0, length * .32, length * .62):
        for q in burst + rng.uniform(0, length * .22, hits // 3):
            w = (1 - .55 * q / length) * rng.uniform(.25, 1); bl = bells[rng.integers(5)]; s = sum(np.sin(2 * np.pi * f * u) * np.exp(-u / (d * rng.uniform(.4, 1))) * g for f, d, g in bl) / 5
            k = rng.normal(size=300) * np.exp(-np.arange(300) / 40); s[:300] += np.diff(k, prepend=0) * knock; i = int(q * R); m = min(len(u), n - i); x[i:i + m] += s[:m] * w
    return x / np.abs(x).max()
V = {"a": (36, .7, 2300, .12, .5), "b": (48, .8, 1700, .15, .8), "c": (60, .9, 2900, .18, 1.0), "d": (45, .6, 3600, .2, 1.4)}
Q = "What object makes this sound? Answer in one line: the most likely object, then two other guesses. Then: how much does it sound like Indian dancer ankle bells (ghungroo) shaken, 0-10?"
def one(k):
    b = Bed(6, 3)
    for at in (.3, 1.3, 2.1):
        y = ghungroo(*V[k]); h = rng.normal(size=int(2.4 * R)) * np.exp(-np.arange(int(2.4 * R)) / R / .5); m = 1 << 18; w = np.fft.irfft(np.fft.rfft(y, m) * np.fft.rfft(h, m), m)[:len(y) + len(h)]; b.put(np.pad(y, (0, len(h))) + .35 * w / np.abs(w).max(), at, .5)
    f = D / f"bell_{k}.wav"; b.save(str(f), peak=.6); ff("-i", f, "-b:a", "160k", D / f"bell_{k}.mp3"); return k, listen((D / f"bell_{k}.mp3").read_bytes(), "audio/mpeg", Q)
def old(): ff("-ss", 151.8, "-i", D.parent / "sfx_te.wav", "-t", 5, "-b:a", "160k", D / "bell_old.mp3"); return "old", listen((D / "bell_old.mp3").read_bytes(), "audio/mpeg", Q)
def warn(f): return f, listen((D.parent / f"music/{f}.mp3").read_bytes(), "audio/mpeg", "Describe this music in two lines: instruments, and seconds in which there is a clear drum beat or groove. Does it suit a slow, dreadful horror story told by a whispering old man, 0-10?")
with ThreadPoolExecutor(10) as ex:
    for r in [ex.submit(one, k) for k in V] + [ex.submit(warn, f) for f in ("warning", "creep", "terror")]: print(*r.result(), "\n")
