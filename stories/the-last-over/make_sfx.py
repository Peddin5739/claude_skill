"""Horror sound of The Last Over, 24 pictures a second: make_sfx.py [te] [hi] (both at once without arguments). Free.
Owner's rule: nothing cheerful anywhere. The sunny opening has only natural sounds over an uneasy hum; no melody in the whole film.
EV = seconds of events INSIDE the clips, read from their frames (events.json overrides them). OWN = clips whose own natural sound is used, with its loudness."""
import json, sys, tempfile, wave
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
import numpy as np
sys.path.insert(0, "pipeline")
from common import load_story
from render import build
from sfx_kit import Bed, R
from sync import ff, speech_spans
D = Path(__file__).resolve().parent; FPS = 24
J = json.loads((D / "events.json").read_text()); EV = J["at"]; OWN = J["own"]
def smooth(x, k): c = np.cumsum(np.pad(x, (k // 2 + 1, k - k // 2 - 1), "edge")); return np.concatenate([[c[k - 1]], c[k:] - c[:-k]])[:len(x)] / k   # moving average, fast
def run(l):
    props, _ = build(D, load_story(D), l, "landscape", False, None)
    a, z, frm, voice, t = {}, {}, {}, [], 0.0
    def sp(s):   # kept until the voice file changes
        f = D / s["audio"]; c = D / f"build/spans/{l}_{s['id']}_{f.stat().st_mtime_ns}.json"
        if not c.exists(): c.parent.mkdir(parents=True, exist_ok=True); c.write_text(json.dumps(speech_spans(f, gap=.3)))
        return s["id"], json.loads(c.read_text())
    with ThreadPoolExecutor(5) as ex: SP = dict(ex.map(sp, [s for s in props["scenes"] if s["words"]]))
    for s in props["scenes"]:
        i, n = s["id"], s["durationInFrames"] / FPS; a[i], z[i], x = t, t + n, t
        for q in s["shots"]: a[q["id"]] = x; x += q["durationInFrames"] / FPS; z[q["id"]] = x; frm[q["id"]] = q.get("clipFrom", 0) or 0; frm.setdefault(i, q.get("clipFrom", 0) or 0)
        if s["words"]: voice += [(t + s["audioStartFrame"] / FPS + p, t + s["audioStartFrame"] / FPS + e, i) for p, e in SP[i]]
        t += (s["durationInFrames"] - s["transitionFrames"]) / FPS
    b = Bed(t, 7); cache = {}; rng = np.random.default_rng(11)
    def load(f):
        if f not in cache:
            with tempfile.TemporaryDirectory() as tmp:
                w = Path(tmp) / "a.wav"; ff("-i", Path(f).resolve(), "-vn", "-ac", 2, "-ar", R, w)
                with wave.open(str(w)) as h: cache[f] = np.frombuffer(h.readframes(h.getnframes()), "<i2").reshape(-1, 2).T / 32768
        return cache[f]
    def put2(x, at, g):
        i = int(max(0, at) * R); n = min(x.shape[1], b.n - i)
        if n > 0: b.left[i:i + n] += x[0, :n] * g; b.right[i:i + n] += x[1, :n] * g
    def hall(x, sec=2.2, wet=.7, lo=150, hi=4500):   # wide stone echo, stereo
        n = int(sec * R); m = 1 << int(np.ceil(np.log2(len(x) + n))); X = np.fft.rfft(x, m); o = []
        for _ in range(2):
            h = rng.normal(size=n) * np.exp(-np.arange(n) / R / (sec / 5)); h[:int(.015 * R)] = 0; H = np.fft.rfft(h, m); q = np.fft.rfftfreq(m, 1 / R); H[(q < lo) | (q > hi)] = 0
            w = np.fft.irfft(X * H, m)[:len(x) + n]; o.append(np.pad(x, (0, n)) + wet * w * (np.abs(x).max() / (np.abs(w).max() + 1e-9)))
        return np.stack(o)
    def solo(make, dur, **k):   # one sound alone, with echo
        c = Bed(dur, int(rng.integers(1e6))); make(c); return hall(c.left[:int(dur * R)], **k)
    duck = np.ones(b.n)   # music steps back while somebody speaks
    for p, e, _ in voice: duck[int(max(0, p - .15) * R):int((e + .12) * R)] = 0
    k = int(.25 * R); duck = smooth(duck, k)
    def music(name, start, end, loud=.075, under=.03, off=0.0, i=.6, o=.8):
        y = load(D / f"music/{name}.mp3"); need = int((end - start) * R); x = y[:, int(off * R):int(off * R) + need].copy(); w = int(1.2 * R)
        while x.shape[1] < need: u = np.linspace(0, 1, w); q = y[:, int(2.0 * R):]; x = np.concatenate([x[:, :-w], x[:, -w:] * (1 - u) + q[:, :w] * u, q[:, w:]], 1)[:, :need]
        u = np.arange(x.shape[1]) / R; x = x / np.sqrt((y ** 2).mean()) * np.clip(u / i, 0, 1) * np.clip((u[-1] - u) / o, 0, 1); p = int(start * R); d = duck[p:p + x.shape[1]]; x = x[:, :len(d)]
        put2(np.tanh(x * (under + (loud - under) * d) * 1.5) / 1.5, start, 1)
    N = lambda s, lo, hi: b.noise(s, lo, hi); U = b._u; E = lambda k, i=None: a[i or k] + EV[k] - frm[i or k]
    def drip(at, g=.12):
        def m(c): c.slide(700 + rng.uniform(-60, 60), 1500, .045, .02, 1); c.slide(420, 900, .05, .05, .5)
        put2(solo(m, .2, sec=2.6, wet=.75), at, g)
    def boom(at, g=.5, f=38):   # huge blow against wood
        def m(c): c.drum(.01, 1, f); c.drum(.03, .7, f * 1.9); c.put(c.noise(.35, 60, 900) * np.exp(-c._u(.35) / .07), .01, .8); c.put(c.noise(.2, 900, 5000) * np.exp(-c._u(.2) / .03), .02, .3)
        put2(solo(m, .8, sec=1.6, wet=.45, lo=40), at, g)
    def clang(at, g=.2, f=310, wet=.6):   # iron
        def m(c):
            for r, q, d in ((1, 1, .9), (1.47, .8, .7), (2.09, .7, .5), (2.93, .5, .35), (4.21, .4, .2), (5.8, .3, .12)): u = c._u(1.6); c.put(np.sin(2 * np.pi * f * r * u) * np.exp(-u / d) * np.minimum(u / .001, 1), .01, q * .35)
            c.put(c.noise(.06, 1500, 9000) * np.exp(-c._u(.06) / .01), .01, .9)
        put2(solo(m, 1.8, sec=2, wet=wet), at, g)
    def heart(start, end, g=.17, beat=1.0):
        u = start
        while u < end - .35: b.drum(u, g, 42); b.drum(u + .24, g * .65, 38); u += beat
    def step(at, g=.07):   # sandal on dry leaves
        for _ in range(7): d = rng.uniform(.012, .035); b.put(N(d, 1500, 9000) * np.exp(-U(d) / (d / 3)), at + rng.uniform(0, .16), g * rng.uniform(.4, 1), rng.uniform(-.4, .4))
        b.drum(at + .02, g * .5, 90)
    def slap(at, g=.25):   # wet hand on stone
        def m(c): c.put(c.noise(.12, 200, 3500) * np.exp(-c._u(.12) / .025), .01, 1); c.slide(260, 80, .1, .01, .6); c.put(c.noise(.25, 900, 5000) * np.exp(-c._u(.25) / .08), .03, .2)
        put2(solo(m, .4, sec=1.4, wet=.5), at, g)
    def scrape(start, end, g=.06, lo=700, hi=3800, f=520):   # iron over stone
        n = end - start; u = U(n); w = np.interp(u, np.linspace(0, n, 40), rng.uniform(.3, 1, 40)); w[: len(u) // 12] *= np.linspace(0, 1, len(u) // 12); w[-len(u) // 10:] *= np.linspace(1, 0, len(w[-len(u) // 10:]))
        v = f * (1 + .05 * np.interp(u, np.linspace(0, n, 60), rng.normal(size=60))); s = sum(np.sin(2 * np.pi * r * np.cumsum(v) / R) / k for k, r in enumerate((1, 1.52, 2.41, 3.37), 1)); put2(hall((N(n, lo, hi)[:len(u)] * .8 + s * .25) * w, 1.6, .4), start, g)
    def breath(start, end, g=.2):   # the well breathes in
        n = end - start; u = U(n); e = (u / n) ** 1.6 * np.clip((n - u) / .12, 0, 1); x = N(n, 180, 900)[:len(u)] + .5 * N(n, 900, 2600)[:len(u)]; put2(hall(x * e, 2.4, .5, 90), start, g); b.slide(38, 62, n, start, g * .8)
    def whoosh(at, d=.5, g=.12, lo=200, hi=3000): b.put(N(d, lo, hi) * np.sin(np.pi * U(d) / d) ** 2, at, g)
    def sting(at, g=.2):   # strings like a scream
        u = U(1.6); x = sum(np.sin(2 * np.pi * f * u * (1 + .004 * np.sin(2 * np.pi * 7 * u + k))) for k, f in enumerate((1245, 1319, 1397, 1865, 1976))) / 5; b.put(x * np.minimum(u / .008, 1) * np.exp(-u / .5), at, g); boom(at, g * 1.6, 34)
    def low(start, end, g=.05, f=36.7, i=1.2, o=1.0): b.pad([f, f * 1.06, f * 2.02], start, end, g, i, o)
    def chhan(at, g=.3, far=0.0, dark=1.0):   # the ghungroo: several thick old silver pellet bells on one cord, each with its own crooked overtones, with a long cold echo and a low hum below it
        tone, length = 1600 * dark, .85; n = int((length + .8) * R); x = np.zeros(n); u = np.arange(int(.5 * R)) / R
        bells = [[(tone * (1 + .15 * rng.uniform(-1, 1)) * o * rng.uniform(.99, 1.01), d, w) for o, d, w in ((1, .16, .5), (1.47, .12, .9), (1.94, .09, 1), (2.41, .06, .9), (2.77, .05, .8), (3.39, .035, .6))] for _ in range(5)]
        for burst in (0, length * .32, length * .62):
            for q in burst + rng.uniform(0, length * .22, 16):
                w = (1 - .55 * q / length) * rng.uniform(.25, 1); s = sum(np.sin(2 * np.pi * f * u) * np.exp(-u / (d * rng.uniform(.4, 1))) * v for f, d, v in bells[rng.integers(5)]) / 5
                s[:300] += np.diff(rng.normal(size=300) * np.exp(-np.arange(300) / 40), prepend=0) * .8; i = int(q * R); m_ = min(len(u), n - i); x[i:i + m_] += s[:m_] * w
        v = np.arange(n) / R; x = x / np.abs(x).max() + .22 * (np.sin(2 * np.pi * 103 * dark * v) + .7 * np.sin(2 * np.pi * 109.5 * dark * v)) * np.exp(-v / .7)
        put2(hall(x * .8, 3.4, .5 + far, hi=5200 - 2600 * min(far, 1)), at, g)
    def pat(at, g=.12, wet=.35):   # bare foot of ash on the ground: soft, dry, close
        def m(c): c.drum(.01, .8, 70); c.put(c.noise(.09, 250, 2400) * np.exp(-c._u(.09) / .02), .01, .8); c.put(c.noise(.2, 1500, 6000) * np.exp(-c._u(.2) / .05), .03, .22)
        put2(solo(m, .4, sec=1.0, wet=wet), at, g)
    def bones(at, d=.8, g=.12, n=14):   # joints cracking
        for q in np.sort(rng.uniform(0, d, n)): b.put(N(.012, 700, 5200) * np.exp(-U(.012) / .0025), at + q, g * rng.uniform(.4, 1), rng.uniform(-.5, .5))
    def creak(at, d=1.1, g=.07, f=190):   # old wood or a neck turning
        u = U(d); v = f * (1 + .5 * u / d + .06 * np.interp(u, np.linspace(0, d, 24), rng.normal(size=24))); x = np.sign(np.sin(2 * np.pi * np.cumsum(v / 9) / R)) * .5 + .5; y = sum(np.sin(2 * np.pi * k * np.cumsum(v) / R) / k for k in (1, 2.3, 3.7)); put2(hall(y * x * np.sin(np.pi * u / d) ** .7, 1.2, .5), at, g)
    def whisper(start, end, g=.05, n=6):   # the storyteller's own takes without any tone: six mouths in six directions, no word can be understood
        take = [p for p in sorted((D / "audio" / l).glob("n*.mp3"))][:n + 2]; need = int((end - start) * R)
        for k in range(n):
            y = load(take[k % len(take)]).mean(0); y = np.tile(y, 1 + need // max(1, len(y)))[:need]; w = 1024; h = w // 4; win = np.hanning(w); o = np.zeros(need + w)
            for i in range(0, need - w, h): o[i:i + w] += np.fft.irfft(np.abs(np.fft.rfft(y[i:i + w] * win)) * np.exp(2j * np.pi * rng.random(w // 2 + 1)), w) * win
            f = np.fft.rfft(o[:need]); q = np.fft.rfftfreq(need, 1 / R); f *= np.clip((q - 700) / 900, 0, 1); o = np.fft.irfft(f, need); o = np.roll(o, int(rng.uniform(0, need))); o /= np.sqrt((o ** 2).mean()) + 1e-9; u = np.arange(need) / R; o *= np.clip(u / .5, 0, 1) * np.clip((u[-1] - u) / .25, 0, 1)
            pan = -1 + 2 * k / max(1, n - 1); s = int(start * R); m_ = min(need, b.n - s); b.left[s:s + m_] += o[:m_] * g * (1 - pan) / 2; b.right[s:s + m_] += o[:m_] * g * (1 + pan) / 2
    def drop(at, g=.35): b.slide(85, 26, 2.2, at, g)   # the ground falls away
    def ring(start, end, g=.012): u = U(end - start); b.put((np.sin(2 * np.pi * 6100 * u) + .6 * np.sin(2 * np.pi * 6137 * u)) * np.clip(u / .2, 0, 1) * np.clip((u[-1] - u) / .3, 0, 1), start, g)
    def own(i):   # natural sound of the clip itself
        if i in OWN and i in a and (next(p for p in (D / f"clips/raw/{i}.mp4", D / f"clips/landscape/{i}.mp4") if p.exists())).exists():
            x = load(next(p for p in (D / f"clips/raw/{i}.mp4", D / f"clips/landscape/{i}.mp4") if p.exists()))[:, int(frm.get(i, 0) * R):][:, :int((z[i] - a[i]) * R)]; r = np.sqrt((x ** 2).mean()) + 1e-6; n = x.shape[1]; u = np.arange(n) / R; put2(np.tanh(x * min(14, .05 / r) * np.clip(u / .06, 0, 1) * np.clip((u[-1] - u) / .08, 0, 1) * 4) / 4, a[i], OWN[i])
    for i in list(a): own(i)
    def birds(start, end, g=.012):   # far, thin, nervous sparrows: the sound that later dies
        t_ = start + .3
        while t_ < end - .15:
            for _ in range(rng.integers(1, 3)): f = rng.uniform(3300, 4300); (t_ < end - .1) and b.slide(f * 1.12, f * .86, .06, t_, g, rng.uniform(-.8, .8)); t_ += .11
            t_ += rng.uniform(.7, 1.7)
    exec(compile((D / "sounds.py").read_text(), "sounds.py", "exec"), {**globals(), **locals()})
    soft = np.ones(b.n)   # effects step back under every word; between the words they are at full strength
    for p, e, i in voice: soft[int(max(0, p - .1) * R):int((e + .1) * R)] = J["under"].get(i, .5)
    k = int(.18 * R); soft = smooth(soft, k); b.left *= soft; b.right *= soft
    b.left, b.right = (.7 * np.tanh(x / .7) for x in (b.left, b.right)); b.save(str(D / f"sfx_{l}.wav"), peak=.75); return f"{l} {t:.1f}s"
if __name__ == "__main__":
    with ProcessPoolExecutor(2) as ex: print(*ex.map(run, sys.argv[1:] or ["te", "hi"]))
