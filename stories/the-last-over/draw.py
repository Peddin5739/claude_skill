"""draw.py [id ...] [--force] : pictures in parallel, each one after the pictures it copies its place from ("like"). $0.05 each. Prints a sheet: build/draw.jpg"""
import re, sys, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, "pipeline")
import gen_images as g
from common import load_story, scene_animated, scene_shots, style_text
D = Path(__file__).resolve().parent; s = load_story(D); g.GEMINI_MODEL = g.image_model(s); force = "--force" in sys.argv; want = [a for a in sys.argv[1:] if a[0] != "-"]
chars = {c["id"]: c for c in s["characters"]}; I = D / "images/landscape"
GRID = {f"{x['id']}_{k}" for x in s["scenes"] for k, h in enumerate(x.get("shots", []), 1) if h.get("grid")}
ALL = [h for x in s["scenes"] if not x.get("card") for h in scene_shots(x) if h["id"] not in GRID] + [{**r, "characters": [], "like": []} for r in s["rooms"]]
shots = {h["id"]: h for h in ALL if not want or h["id"] in want or h["id"].split("_")[0] in want}
todo = {i: h for i, h in shots.items() if force or not (I / f"{i}.png").exists()}; done = {i: threading.Event() for i in todo}
def one(i):
    h = todo[i]
    try:
        for p in h["like"]:
            if p in done: done[p].wait(400)
        cs = [chars[c] for c in h["characters"]]; like = [I / f"{p}.png" for p in h["like"] if (I / f"{p}.png").exists()]
        g.save_png(g.generate("gemini", g.scene_prompt(style_text(s), h, cs, "landscape", False, not re.search("no people|nobody there|no hands", h["visual"].lower()), len(like)), [Path(c["sheet"]) for c in cs] + like, "landscape", i), I / f"{i}.png")
    except BaseException as e: print("FAILED", i, str(e)[:200])
    finally: done[i].set()
with ThreadPoolExecutor(12) as ex: list(ex.map(one, todo))
ids = list(shots); C = 4; w, h = 620, 349; sh = Image.new("RGB", (w * C, -(-len(ids) // C) * h))
for k, i in enumerate(ids):
    if (I / f"{i}.png").exists(): sh.paste(Image.open(I / f"{i}.png").convert("RGB").resize((w, h), Image.LANCZOS), (k % C * w, k // C * h)); ImageDraw.Draw(sh).text((k % C * w + 6, k // C * h + 6), i, fill="yellow", stroke_width=3, stroke_fill="black", font_size=26)
sh.save(D / "build" / ("draw_" + (want[0] if want else "all") + ".jpg"), quality=88); print(len(todo), "drawn")
