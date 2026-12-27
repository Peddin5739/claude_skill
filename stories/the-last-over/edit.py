"""edit.py FILE.json : one correction per picture, the rest of the picture stays ($0.05 each, 8 at a time). {"h01": "text", "n01": {"src": "u07_2", "ref": ["characters/bell"], "do": "text"}}
"new": true = a new picture that only takes place and people from src. The picture before it stays in build/before_edit. Prints build/edits_<file>.jpg"""
import json, shutil, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, "pipeline")
import gen_images as g
from common import load_story
D = Path(__file__).resolve().parent; I = D / "images/landscape"; B = D / "build/before_edit"; B.mkdir(exist_ok=True); g.GEMINI_MODEL = g.MIXED_MODEL; s = load_story(D)
E = json.loads(Path(sys.argv[1]).read_text())
def one(i):
    e = E[i] if isinstance(E[i], dict) else {"do": E[i]}; src = I / f"{e.get('src', i)}.png"
    if (I / f"{i}.png").exists():
        n = 1
        while (B / f"{i}_{n}.png").exists(): n += 1
        shutil.copy(I / f"{i}.png", B / f"{i}_{n}.png")
        if src == I / f"{i}.png": src = B / f"{i}_{n}.png"
    refs = [src] + [D / f"{r}.png" for r in e.get("ref", [])]
    more = "".join(f" Reference image {k}: {r.split('/')[-1]}, copy its look exactly." for k, r in enumerate(e.get("ref", []), 2))
    p = (f"{s['style']}. Reference image 1 shows the place, light and people. Draw a new picture in exactly this place and look: " if e.get("new") else "Reproduce reference image 1 exactly with only this correction. ") + e["do"] + more
    p += " Every person has exactly two arms and two hands, no person appears twice. Wide 16:9 full-bleed picture, clearly stylized 3D animation, no text, no letters." + ("" if e.get("new") else " Everything else stays identical: framing, place, light, colours, faces, clothes.")
    for a in range(3):
        try: g.save_png(g.gemini_image(p, refs, "16:9"), I / f"{i}.png"); return
        except BaseException as x: print("again", i, str(x)[:160])
with ThreadPoolExecutor(8) as ex: list(ex.map(one, E))
ids = list(E); C = 3; w, h = 820, 461; sh = Image.new("RGB", (w * min(C, len(ids)), -(-len(ids) // C) * h))
for k, i in enumerate(ids): sh.paste(Image.open(I / f"{i}.png").convert("RGB").resize((w, h), Image.LANCZOS), (k % C * w, k // C * h)); ImageDraw.Draw(sh).text((k % C * w + 6, k // C * h + 6), i, fill="yellow", stroke_width=3, stroke_fill="black", font_size=28)
sh.save(D / f"build/edits_{Path(sys.argv[1]).stem}.jpg", quality=88)
