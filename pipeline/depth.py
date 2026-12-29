"""Depth maps for living pictures (free, on this computer): near things move against the background.

python pipeline/depth.py stories/<slug> [--format landscape] [--only s01,s03_2] [--chapter c1] [--force]
python pipeline/depth.py --setup        # fetch the model once (99 MB, Apache 2.0)

One grey map per still picture: depth/<format>/<shot>.png (white = near). render.py uses a map when it is there, so a
story without maps renders as before. About 1.5 s a picture. A redrawn picture gets a new map by itself.
Model: Depth Anything V2 Small, models/depth-anything-v2-small.onnx (not in git).
"""
from __future__ import annotations

import argparse
import hashlib
import os
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageFilter
from PIL.PngImagePlugin import PngInfo

from common import FORMATS, ROOT, die, load_story, own_pictures, parse_list, pick_ids, scene_animated, scene_shots, story_dir, story_formats

MODEL = ROOT / "models" / "depth-anything-v2-small.onnx"
URL = ("https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/"
       "4472b7362082ad9968fee890ca0f1e5aca36b93d/onnx/model.onnx")
SHA256 = "afb6a5c28f3b6bf1618c6e43f02073ef9dfdc70e937502d51603e57b0a1df10c"


def setup() -> None:
    if MODEL.exists():
        print(f"{MODEL} is there")
        return
    MODEL.parent.mkdir(exist_ok=True)
    part = MODEL.with_suffix(".part")
    urllib.request.urlretrieve(URL, part)
    if hashlib.sha256(part.read_bytes()).hexdigest() != SHA256:
        part.unlink()
        die("the downloaded depth model is not the expected file - try again")
    part.rename(MODEL)
    print(f"saved {MODEL}")


def session(threads: int):
    import onnxruntime as ort
    if not MODEL.exists():
        die("depth model missing - run: .venv/bin/python pipeline/depth.py --setup (99 MB, once)")
    so = ort.SessionOptions()
    so.intra_op_num_threads = threads
    return ort.InferenceSession(str(MODEL), so, providers=["CPUExecutionProvider"])


def depth_map(sess, picture: Path, out: Path) -> None:
    import numpy as np
    im = Image.open(picture).convert("RGB")
    k = 518 / min(im.size)
    w, h = (round(x * k / 14) * 14 for x in im.size)
    x = (np.asarray(im.resize((w, h), Image.BICUBIC), np.float32) / 255 - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    d = sess.run(None, {"pixel_values": x.transpose(2, 0, 1)[None].astype(np.float32)})[0].squeeze()
    lo, hi = np.percentile(d, [1, 99])
    d = np.clip((d - lo) / max(hi - lo, 1e-6), 0, 1)
    # what the middle of the picture shows stays put, everything else moves around it
    mid = d[int(h * .3):int(h * .8), int(w * .25):int(w * .75)]
    focus = float(np.percentile(mid, 65))
    m = Image.fromarray((d * 255).astype("uint8"))
    m = m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.2))  # edges of people move with the people
    info = PngInfo()
    info.add_text("focus", f"{focus:.3f}")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    m.save(tmp, "PNG", pnginfo=info)
    os.replace(tmp, out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story", nargs="?")
    ap.add_argument("--setup", action="store_true", help="download the depth model (once)")
    ap.add_argument("--format", default=None)
    ap.add_argument("--only", default=None, help="scene or shot ids")
    ap.add_argument("--chapter", default=None)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    if a.setup:
        return setup()
    if not a.story:
        ap.error("name a story, or use --setup")
    d = story_dir(a.story)
    s = load_story(d)
    only = pick_ids(s, a.only, a.chapter)
    todo = []
    for fmt in parse_list(a.format, list(FORMATS), story_formats(s)):
        used = {sh["image"] for sc in s["scenes"] for sh in scene_shots(sc)
                if not only or sc["id"] in only or sh["id"] in only
                if sh["of"] or not scene_animated(s, sc)}  # a clip needs no map, a view of its picture does
        for name in own_pictures(s):
            pic, out = d / "images" / fmt / f"{name}.png", d / "depth" / fmt / f"{name}.png"
            if name in used and pic.exists() and (a.force or not out.exists() or out.stat().st_mtime < pic.stat().st_mtime):
                todo.append((pic, out))
    if todo:
        workers = min(3, len(todo))
        sess = session(max(1, min(12, (os.cpu_count() or 4) - 2) // workers))
        with ThreadPoolExecutor(workers) as ex:
            list(ex.map(lambda t: depth_map(sess, *t), todo))
    print(f"Depth: {len(todo)} new maps")


if __name__ == "__main__":
    main()
