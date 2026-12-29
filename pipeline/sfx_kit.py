"""Original, royalty-free sound beds made from maths: a small kit for each story's sfx.wav.

    from sfx_kit import Bed
    b = Bed(56.5)                                  # length of the video in seconds
    b.pad([110, 165, 220], 0, 6.8, .04)            # soft drone: notes in Hz, start, end, loudness
    b.sneak(2.3, 6.5, .03)                         # tiptoe plucks (comedy, theft)
    b.crack(32.4); b.shimmer(62.4); b.lock(28.9); b.splat(47.1)   # hits on exact moments
    b.save("stories/<slug>/sfx.wav")               # story.json: "music": "sfx.wav", "musicVolume": 1

Not for calm or sacred videos: the owner hates quick "ta ta ta" sounds (shimmer, pluck runs, splash, drum loops). Use real music there.
Get scene starts from `sync.py times STORY`. Keep beds quiet (0.01-0.06): the voice always wins.
"""
import wave

import numpy as np

R = 44100


class Bed:
    def __init__(self, seconds: float, seed: int = 5):
        self.seconds, self.n = seconds, int(R * (seconds + 0.5))
        self.left, self.right = np.zeros(self.n), np.zeros(self.n)
        self.rng = np.random.default_rng(seed)

    # building blocks
    def put(self, x, at, gain=1.0, pan=0.0):
        i = int(at * R)
        n = min(len(x), self.n - i)
        if i >= 0 and n > 0:
            self.left[i:i + n] += x[:n] * gain * (1 - pan * .5)
            self.right[i:i + n] += x[:n] * gain * (1 + pan * .5)

    def noise(self, seconds, lo, hi):
        n = int(seconds * R)
        f = np.fft.rfft(self.rng.normal(size=n))
        q = np.fft.rfftfreq(n, 1 / R)
        f[(q < lo) | (q > hi)] = 0
        x = np.fft.irfft(f, n)
        return x / (np.abs(x).max() + 1e-9)

    @staticmethod
    def _u(seconds):
        return np.arange(int(seconds * R)) / R

    @staticmethod
    def _fade(u, a, r):
        return np.clip(u / a, 0, 1) * np.clip((u[-1] - u) / r, 0, 1)

    def slide(self, f0, f1, seconds, at, gain, pan=0.0):
        f = np.geomspace(f0, f1, len(self._u(seconds)))
        self.put(np.sin(2 * np.pi * np.cumsum(f) / R) * np.sin(np.pi * self._u(seconds) / seconds) ** .5, at, gain, pan)

    # beds
    def air(self, start, end, gain, lo=200, hi=1000, fade=.4):
        """Wind (200-900), river (250-1400), rain (1200-9000), market murmur (180-1100)."""
        u = self._u(end - start)
        self.put(self.noise(end - start, lo, hi)[:len(u)] * (.7 + .3 * np.sin(2 * np.pi * u / 4.7)) * self._fade(u, fade, fade), start, gain)

    def pad(self, notes, start, end, gain, fade_in=.8, fade_out=.8):
        u = self._u(end - start)
        x = sum(np.sin(2 * np.pi * f * h * u + self.rng.uniform(0, 6)) / h ** 1.7 for f in notes for h in (1, 2, 3)) / len(notes)
        self.put(x * self._fade(u, fade_in, fade_out), start, gain)

    def crickets(self, start, end, gain=.013):
        u = self._u(end - start)
        self.put(np.sin(2 * np.pi * 4400 * u) * (.5 + .5 * np.sin(2 * np.pi * 27 * u)) ** 2 * ((u % 1.4) < .5) * self._fade(u, .3, .3), start, gain)

    def rise(self, start, end, gain=.035):
        """Suspense that grows and stops dead at `end`."""
        u = self._u(end - start)
        self.put((np.sin(2 * np.pi * 110 * u) + np.sin(2 * np.pi * 116.5 * u)) * (u / u[-1]) ** 1.5, start, gain)

    # notes
    def pluck(self, f, at, gain=.03, decay=.5, pan=0.0):
        u = self._u(decay * 4)
        self.put(sum(np.sin(2 * np.pi * f * h * u) * np.exp(-u * h / decay) / h for h in (1, 2, 3, 4)) * np.minimum(u / .003, 1), at, gain, pan)

    def tune(self, notes, start, step, gain=.032, decay=.5):
        for i, f in enumerate(notes):
            self.pluck(f, start + i * step, gain, decay, (-1) ** i * .3)

    def sneak(self, start, end, gain=.045, transpose=1.0, step=.27):
        t, k, m = start, 0, [147, 0, 175, 0, 196, 0, 175, 165]
        while t < end - .1:
            if m[k % 8]:
                self.pluck(m[k % 8] * transpose, t, gain, .13, (-1) ** k * .2)
            t += step
            k += 1

    def bell(self, f, at, gain=.05):
        u = self._u(4)
        self.put(sum(a * np.sin(2 * np.pi * f * r * u) * np.exp(-u / d) for r, a, d in
                     ((1, 1, 1.4), (2.01, .6, .9), (2.76, .4, .6), (5.4, .2, .3))) * np.minimum(u / .004, 1), at, gain)

    def tanpura(self, start, end, gain=.05, sa=130.8, step=1.05):
        """Plucked tanpura: Pa, Sa, Sa, low Sa, again and again; the overtones open one after the other (jivari)."""
        u, t, k = self._u(5), start, 0
        while t < end - .3:
            f = (sa * .75, sa, sa * 1.002, sa / 2)[k % 4]
            x = sum(np.sin(2 * np.pi * f * h * (1 + 4e-5 * h * h) * u) * np.exp(-u / (2.6 / h ** .35)) * (.25 + np.exp(-((u - .045 * h) / .35) ** 2)) / h ** .75
                    for h in range(1, 15))
            left = min(len(u), int((end - t) * R))
            x = x[:left] * np.minimum(u[:left] / .008, 1) * np.clip((left / R - u[:left]) / .8, 0, 1)
            self.put(x / 4, t, gain, (-.35, .2, -.1, .35)[k % 4])
            t, k = t + step, k + 1

    def flute(self, notes, at, gain=.04):
        """Bansuri: [(Hz, seconds), ...] in one breath, gliding from note to note, with a little air and vibrato."""
        f = np.concatenate([np.full(int(s * R), float(hz)) for hz, s in notes])
        w = int(.09 * R)
        f = np.convolve(np.pad(f, (w, w), "edge"), np.hanning(2 * w + 1) / np.hanning(2 * w + 1).sum(), "valid")[:len(f)]
        u = np.arange(len(f)) / R
        f = f * (1 + .006 * np.sin(2 * np.pi * 5.2 * u) * np.clip(u - .3, 0, 1))
        ph = 2 * np.pi * np.cumsum(f) / R
        air = self.noise(len(f) / R + .01, 900, 5000)[:len(f)]
        x = np.sin(ph) + .28 * np.sin(2 * ph) + .1 * np.sin(3 * ph) + .07 * air
        self.put(x * np.minimum(u / .12, 1) * np.clip((u[-1] - u) / .45, 0, 1), at, gain)

    # hits
    def drum(self, at, gain=.15, f=60):
        u = self._u(.6)
        self.put(np.sin(2 * np.pi * (f * u + 2.4 * (1 - np.exp(-u * 30)))) * np.exp(-u / .16), at, gain)
        self.put(self.noise(.05, 300, 2500) * np.exp(-self._u(.05) / .012), at, gain * .35)

    def shimmer(self, at, gain=.045):
        for i, f in enumerate((587, 740, 880, 1175, 1480, 1760)):
            self.pluck(f, at + i * .06, gain, .7, i * .2 - .5)

    def crack(self, at, gain=.24):
        for i in range(5):
            self.put(self.noise(.05, 500, 6000) * np.exp(-self._u(.05) / .01), at + i * .022, gain * (1 - i * .15))

    def lock(self, at, gain=.3):
        self.put(self.noise(.05, 1500, 7000) * np.exp(-self._u(.05) / .008), at, gain)
        self.put(self.noise(.05, 800, 5000) * np.exp(-self._u(.05) / .01), at + .09, gain * .7)
        self.bell(1480, at + .09, gain * .12)
        self.drum(at, gain * .65)

    def splat(self, at, gain=.34):
        u = self._u(.55)
        self.put(self.noise(.55, 120, 1800) * np.exp(-u / .13) * (.6 + .4 * np.sin(2 * np.pi * 23 * u)), at, gain)
        self.slide(300, 70, .4, at, gain * .5)

    def splash(self, at, seconds=1.5, gain=.035):
        self.put(self.noise(seconds, 900, 6000) * np.sin(np.pi * self._u(seconds) / seconds) ** .6, at, gain)
        for _ in range(int(seconds * 9)):
            self.slide(self.rng.uniform(500, 900), self.rng.uniform(1100, 1700), .05, at + self.rng.uniform(0, seconds - .06), gain * .5)

    def save(self, path, peak=.5):
        u = np.arange(self.n) / R
        x = np.stack([self.left, self.right], 1) * (np.clip(u / .03, 0, 1) * np.clip((self.seconds + .1 - u) / .5, 0, 1))[:, None]
        top = float(np.abs(x).max())
        if top > peak:
            x *= peak / top
        with wave.open(str(path), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(R)
            w.writeframes((x * 32767).astype("<i2").tobytes())
        print(f"{path}: {self.seconds:.1f}s, peak {min(top, peak):.2f}")
