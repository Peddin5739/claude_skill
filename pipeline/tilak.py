"""Paint a missing forehead mark (bottu, tilak, vibhuti) onto a finished picture or clip: free, no new picture needed.

Best is a picture that was drawn with the mark ("mark" of a character in series.json is the first thing every prompt says).
When a drawing comes without it, a small script in the story gives the places and this file paints them:

    from tilak import Marks
    m = Marks(Image.open("s03_1.png"), skin=(176, 116, 84))      # skin: the character's colour in plain daylight
    m.recolor([[(x, y), ...]], BLUE)                              # brown skin inside these outlines becomes Rama's blue
    m.namam((1338, 440), (1334, 335), 22, 16)                     # Rama: between the brows, hairline, half width left and right
    m.vibhuti([[(1475, 396), (1575, 400), (1722, 386)], ...], 13) # Vasistha: three curves (left, middle, right), thickness
    m.bottu((1560, 484), 11)                                      # round red mark: middle, radius (or two radii)
    m.image.save(...)

The paint takes the light of the skin under it, and drawn lines (wrinkles, hair) stay on top. Read the pixel places from an
enlarged crop. For a clip: `track(frames, box)` follows the forehead and returns one matrix per frame, `warp` moves the paint."""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

CHANDAN, KUMKUM, ASH = (246, 214, 150), (196, 22, 26), (240, 236, 226)
WHITE, GOLD = (250, 250, 246), (240, 180, 56)
# Rama's skin, from dark to light: brightness of the old skin -> new colour (middle tone (98, 150, 172), as in the owner's picture)
BLUE = [(0, (6, 10, 18)), (.13, (22, 36, 58)), (.28, (50, 84, 112)), (.5, (98, 150, 172)), (.7, (148, 198, 212)), (1, (226, 246, 250))]
S = 4  # drawn four times larger, then reduced: smooth edges


def curve(points, n=60):
    """A smooth line through left, middle and right."""
    a, m, b = (np.array(p, float) for p in points)
    u = np.linspace(0, 1, n)[:, None]
    c = 2 * m - (a + b) / 2
    return (1 - u) ** 2 * a + 2 * u * (1 - u) * c + u ** 2 * b


class Marks:
    def __init__(self, image: Image.Image, skin=(176, 116, 84), on_skin: bool = True):
        self.image, self.skin, self.on_skin = image.convert("RGB"), np.array(skin, float), on_skin

    def recolor(self, outlines, ramp=BLUE, skip=(), beads=(), red=(.25, .3), warm=.4, soft=1.2):
        """Brown skin inside the outlines gets the colours of the ramp; light, shadow and drawn lines stay. Cloth and hair are
        not red enough to be taken. skip: outlines to leave alone; beads: outlines where only light skin counts, not dark beads.
        red=None: everything inside the outlines (a face in coloured light); soft: how soft the outlines are."""
        def area(polys):
            m = Image.new("L", self.image.size)
            for q in polys:
                ImageDraw.Draw(m).polygon([tuple(v) for v in q], fill=255)
            return np.asarray(m.filter(ImageFilter.GaussianBlur(soft)), float) / 255
        p = np.asarray(self.image, float)
        r, g, b = p[..., 0], p[..., 1], p[..., 2]
        a = area(outlines)
        if red:
            q = np.clip(((r - g) / (r + 8) - red[0]) / (red[1] - red[0]), 0, 1) * np.clip((r - b) / 12, 0, 1)
            q = Image.fromarray((q * 255).astype("uint8")).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.MaxFilter(3))
            a = a * np.asarray(q.filter(ImageFilter.GaussianBlur(.8)), float) / 255
        if skip:
            a = a * (1 - area(skip))
        lum = (r * .3 + g * .59 + b * .11) / 255
        if beads:
            a = a * (1 - area(beads) * np.clip((.27 - lum) / .05, 0, 1))
        new = np.stack([np.interp(lum, [k for k, _ in ramp], [c[i] for _, c in ramp]) for i in range(3)], -1)
        glow = (np.clip((lum - .55) / .2, 0, 1) * warm)[..., None]  # lamp light on the edge of the body stays warm
        new = new * (1 - glow) + p * glow
        a = a[..., None]
        self.image = Image.fromarray(np.clip(p * (1 - a) + new * a, 0, 255).astype("uint8"))
        self.skin, self.on_skin = np.array([c for k, c in ramp if k == .5][0], float), False

    def _paint(self, shape, color, strength, box):
        """shape(draw, to) draws in white; to() turns picture places into places on the enlarged canvas."""
        x0, y0, x1, y1 = (int(v) for v in box)
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(self.image.width, x1), min(self.image.height, y1)
        size = (x1 - x0, y1 - y0)
        mask = Image.new("L", (size[0] * S, size[1] * S))
        shape(ImageDraw.Draw(mask), lambda p: ((p[0] - x0) * S, (p[1] - y0) * S))
        a = np.asarray(mask.resize(size, Image.LANCZOS), float)[..., None] / 255 * strength
        crop = self.image.crop((x0, y0, x1, y1))
        p = np.asarray(crop, float)
        r = max(2, min(size) // 14)
        soft = np.asarray(crop.filter(ImageFilter.MedianFilter(2 * min(r, 6) + 1)).filter(ImageFilter.GaussianBlur(r)), float)
        light = np.clip(soft / self.skin, 0, 1.35)                      # how the scene lights this skin
        lines = np.clip(p.mean(2) / (soft.mean(2) + 1), 0, 1)[..., None] ** 1.3  # wrinkles and hair stay visible
        if self.on_skin:  # never on hair, sky or outline
            a = a * np.clip((p[..., :1] - p[..., 2:] * 1.12) / 18, 0, 1) * np.clip((lines - .45) / .2, 0, 1)
        new = np.clip(np.array(color, float) * light, 0, 255) * lines
        self.image.paste(Image.fromarray(np.clip(p * (1 - a) + new * a, 0, 255).astype("uint8")), (x0, y0))

    def _line(self, pts, widths, color, strength):
        """A brush stroke: thickness changes along the way."""
        pts, w = np.asarray(pts, float), np.asarray(widths, float)
        m = w.max() + 6

        def draw(d, to):
            for (x, y), r in zip(pts, w / 2):
                X, Y = to((x, y))
                d.ellipse((X - r * S, Y - r * S, X + r * S, Y + r * S), fill=255)
        self._paint(draw, color, strength, (pts[:, 0].min() - m, pts[:, 1].min() - m, pts[:, 0].max() + m, pts[:, 1].max() + m))

    def tilak(self, low, high, width, strength=.92):
        """Upright chandan stroke with a thin kumkum line inside, from between the brows towards the hairline."""
        low, high = np.array(low, float), np.array(high, float)
        n = max(40, int(np.hypot(*(high - low)) * 2))
        u = np.linspace(0, 1, n)
        line = low + (high - low) * u[:, None]
        shape = np.clip(np.sin(np.pi * np.clip(u * .86 + .12, 0, 1)) * 1.15, 0, 1) ** .6
        self._line(line, width * shape, CHANDAN, strength)
        inner = (u > .1) & (u < .84)
        k = (u[inner] - .1) / .74
        self._line(line[inner], width * .36 * np.clip(np.sin(np.pi * (k * .8 + .14)) * 1.2, .3, 1), KUMKUM, .95)

    def namam(self, low, high, left, right=None, strength=.96, thick=None):
        """Rama's mark, as in the owner's picture: two white upright lines that meet in a V between the brows, a red drop between
        them (thin above, round below), a small gold dot where the lines meet. low: the dot; high: top of the lines."""
        low, high = np.array(low, float), np.array(high, float)
        right = left if right is None else right
        up = high - low
        side = np.array([-up[1], up[0]]) / np.hypot(*up)
        if side[0] < 0 or (abs(side[0]) < 1e-6 and side[1] < 0):
            side = -side  # "right" is the right side of the picture (or the lower one, when he lies down)
        long, thick = np.hypot(*up), thick or max(1.6, (left + right) * .125)
        at = lambda v, s: low + up * v + side * s  # noqa: E731
        for s in (-left, right):
            path = [at(.05, s * .1), at(.29, s * .93), at(.36, s), at(1, s * 1.02)]
            pts = np.concatenate([np.linspace(a, b, max(12, int(long))) for a, b in zip(path, path[1:])])
            u = np.linspace(0, 1, len(pts))
            self._line(pts, thick * np.clip(np.minimum(u / .12 + .45, (1 - u) / .25 + .4), 0, 1), WHITE, strength)
        u = np.linspace(0, 1, max(40, int(long * 2)))
        mid = (right - left) / 2
        drop = low + up * (.31 + .62 * u)[:, None] + side * mid * .9
        self._line(drop, (left + right) * .27 * np.sqrt(np.clip(1 - ((u - .14) / np.where(u < .14, .14, .86)) ** 2, .02, 1)) * (1 - .45 * u), KUMKUM, .97)
        self.bottu(tuple(low), max(1.5, (left + right) * .1), color=GOLD, ring=False)

    def vibhuti(self, rows, thick, strength=.72):
        """Ash lines across the forehead, thin at both ends."""
        for row in rows:
            pts = curve(row, max(60, int(abs(row[2][0] - row[0][0]) * 1.5)))
            u = np.linspace(0, 1, len(pts))
            self._line(pts, thick * (.35 + .65 * np.clip(np.sin(np.pi * u) * 1.9, 0, 1)), ASH, strength)

    def bottu(self, at, radius, strength=.95, color=KUMKUM, ring=True):
        """Round kumkum mark, with a thin chandan edge."""
        rx, ry = radius if isinstance(radius, tuple) else (radius, radius)

        def dot(k):
            return lambda d, to: d.ellipse((*to((at[0] - rx * k, at[1] - ry * k)), *to((at[0] + rx * k, at[1] + ry * k))), fill=255)
        box = (at[0] - rx * 2 - 4, at[1] - ry * 2 - 4, at[0] + rx * 2 + 4, at[1] + ry * 2 + 4)
        if ring:
            self._paint(dot(1.38), CHANDAN, strength * .9, box)
        self._paint(dot(1), color, strength, box)


# ---- clips: follow the forehead -------------------------------------------------------------------------------------------

def sample(img, xs, ys):
    """Bilinear values of a grey or colour picture at any places."""
    h, w = img.shape[:2]
    xs, ys = np.clip(xs, 0, w - 1.001), np.clip(ys, 0, h - 1.001)
    x, y = xs.astype(int), ys.astype(int)
    fx, fy = xs - x, ys - y
    if img.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    return (img[y, x] * (1 - fx) + img[y, x + 1] * fx) * (1 - fy) + (img[y + 1, x] * (1 - fx) + img[y + 1, x + 1] * fx) * fy


def track(frames: list[np.ndarray], box, rounds: int = 25) -> tuple[list[np.ndarray], list[float]]:
    """Where the pixels of `box` (x0, y0, x1, y1) in frame 0 are in every frame: 2x3 matrices, and how well each fits (1 = exact).
    Every frame is compared with frame 0 itself, starting from the place found one frame earlier, so errors do not add up."""
    x0, y0, x1, y1 = box
    gy, gx = np.mgrid[y0:y1:2, x0:x1:2].astype(float)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    u, v = (gx - cx).ravel(), (gy - cy).ravel()
    first = sample(frames[0], gx, gy).ravel()
    first = (first - first.mean()) / (first.std() + 1e-6)
    p = np.array([1, 0, cx, 0, 1, cy], float)
    out, fit = [], []
    for img in frames:
        for _ in range(rounds):
            xs, ys = p[0] * u + p[1] * v + p[2], p[3] * u + p[4] * v + p[5]
            now = sample(img, xs, ys)
            sd = now.std() + 1e-6
            err = first - (now - now.mean()) / sd
            dx = (sample(img, xs + 1, ys) - sample(img, xs - 1, ys)) / 2 / sd
            dy = (sample(img, xs, ys + 1) - sample(img, xs, ys - 1)) / 2 / sd
            w = 1 / (1 + (err / .5) ** 2)  # a blinking eye or a passing ember counts little
            J = np.stack([dx * u, dx * v, dx, dy * u, dy * v, dy], 1)
            H = (J * w[:, None]).T @ J + np.diag([40, 40, .01, 40, 40, .01])
            step = np.linalg.solve(H, (J * w[:, None]).T @ err)
            p = p + step
            if np.abs(step[[2, 5]]).max() < .01 and np.abs(step[[0, 1, 3, 4]]).max() < 1e-4:
                break
        now = sample(img, p[0] * u + p[1] * v + p[2], p[3] * u + p[4] * v + p[5])
        fit.append(float(np.corrcoef(first, now)[0, 1]))
        A = p.reshape(2, 3).copy()
        A[:, 2] -= A[:, 0] * cx + A[:, 1] * cy  # in picture places instead of places around the middle of the box
        out.append(A)
    return out, fit


def move(points, A):
    """Places of frame 0 in the frame with matrix A."""
    p = np.asarray(points, float)
    return p @ A[:, :2].T + A[:, 2]
