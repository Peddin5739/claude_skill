"""Rama and Vasistha together, the picture under every thumbnail of the series (free, from two pictures of the trailer):
Rama looks up at the universe in Vasistha's hand.   python series/vasistha-multiverse/make_thumbnail_picture.py"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

HERE = Path(__file__).resolve().parent
T = HERE.parent.parent / "stories" / "vasistha-trailer"
W, H = 1920, 1080


def box(a: np.ndarray, r: int) -> np.ndarray:
    """Mean over (2r+1) x (2r+1) pixels."""
    for ax in (0, 1):
        n = a.shape[ax]
        c = np.concatenate([np.zeros_like(a.take([0], ax)), a.cumsum(ax)], ax)
        lo, hi = np.clip(np.arange(n) - r, 0, n), np.clip(np.arange(n) + r + 1, 0, n)
        a = (c.take(hi, ax) - c.take(lo, ax)) / (hi - lo).reshape(-1, 1) if ax == 0 else (c.take(hi, ax) - c.take(lo, ax)) / (hi - lo)
    return a


def rama() -> Image.Image:
    im = Image.open(T / "images" / "landscape" / "s02.png").convert("RGB")
    depth = Image.open(T / "depth" / "landscape" / "s02.png").convert("L").resize(im.size, Image.BICUBIC)
    b = (440, 400, 1240, 1400)
    im, near = im.crop(b), np.asarray(depth.crop(b), float)
    near = np.clip((near - 138) / 16, 0, 1)
    g = np.asarray(im.convert("L"), float) / 255
    r, eps = 9, 2e-4  # the soft edge of the depth map moves onto the drawn outline (guided filter)
    mi, mp = box(g, r), box(near, r)
    k = (box(g * near, r) - mi * mp) / (box(g * g, r) - mi * mi + eps)
    a = np.clip(box(k, r) * g + box(mp - k * mi, r), 0, 1)
    a = np.clip((a - .5) / .3, 0, 1)
    out = im.convert("RGBA")
    out.putalpha(Image.fromarray((a * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(.7)))
    return out


def main() -> None:
    s, shift = .8, 215  # Vasistha stands to the right, the pillar on the left goes on behind Rama
    base = Image.open(T / "images" / "landscape" / "s04_1.png").convert("RGB")
    base = base.resize((round(base.width * s), round(base.height * s)), Image.LANCZOS)
    m = Image.new("RGB", (W, H))
    m.paste(ImageOps.mirror(base.crop((0, 0, shift, H))), (0, 0))
    m.paste(base.crop((0, 0, W - shift, H)), (shift, 0))
    z = 1.3
    r = rama()
    r = r.resize((round(r.width * z), round(r.height * z)), Image.LANCZOS).rotate(-7, Image.BICUBIC, expand=True)
    at = (-105, 95)
    dark = Image.new("L", (W, H))
    dark.paste(r.getchannel("A"), (at[0] + 14, at[1] + 10))
    m.paste(Image.new("RGB", (W, H), (6, 6, 22)), (0, 0), dark.filter(ImageFilter.GaussianBlur(22)).point(lambda v: v * .55))
    m.paste(r, at, r)
    m.save(HERE / "thumbnail_landscape.png")
    print(HERE / "thumbnail_landscape.png", m.size)


if __name__ == "__main__":
    main()
